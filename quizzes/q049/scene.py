import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #49 - tilting train: a high-speed train leans into a bend (Pendolino-style active tilt)
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 10.2), "B": (10.2, 19.6), "C": (19.6, 27.4), "D": (27.4, 33.6)}
END = SHOTS["D"][1]
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(49)

def principled(name, color, rough=0.4, metal=0.0, coat=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m
def obj(name, me, mat=None, smooth=True):
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    if mat: o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o
def bx(name, loc, size, mat, parent=None, bev=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts); bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    if bev > 0: bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=bev, segments=2, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = obj(name, me, mat, bev > 0)
    if parent: o.parent = parent
    return o

# ------------------------------------------------------------------ track path: straight along +x, then a left-hand bend
R = 1100.0; ANG = math.radians(95); LC = R*ANG
ZR = 1.3                     # rail top above flat ground
def P(s):
    if s < 0: return Vector((s, 0.0, ZR))
    if s <= LC: return Vector((R*math.sin(s/R), R*(1 - math.cos(s/R)), ZR))
    e = P(LC); h = ANG; return e + Vector((math.cos(h), math.sin(h), 0))*(s - LC)
def head(s): return max(0.0, min(ANG, s/R))
def left(s): h = head(s); return Vector((-math.sin(h), math.cos(h), 0))
CANT = math.radians(3.5); TILT = math.radians(8.0); TRANS = 90.0
def cant(s): return CANT*ease(s/TRANS)
def tilt(s): return TILT*ease((s - 15)/TRANS)
def frame(s, roll=0.0, piv=1.6):
    """local frame at s: x forward, y left, z up; cant (+ optional extra roll about a pivot piv above rail)"""
    return (Matrix.Translation(P(s)) @ Matrix.Rotation(head(s), 4, 'Z') @ Matrix.Rotation(-cant(s), 4, 'X')
            @ Matrix.Translation((0, 0, piv)) @ Matrix.Rotation(-roll, 4, 'X') @ Matrix.Translation((0, 0, -piv)))
def dist_track(x, y):
    d = abs(y) if x < 0 else 1e9
    a = math.atan2(x, R - y)
    if 0 <= a <= ANG: d = min(d, abs(math.hypot(x, y - R) - R))
    e = P(LC); d = min(d, (Vector((x, y, ZR)) - e).length)
    return d

# ------------------------------------------------------------------ extrusions along the path
def extrude(name, prof, s0, s1, ds, mat, smooth=False):
    """prof: list of (lateral, dz) relative to the rail-top centre, banked with the cant"""
    bm = bmesh.new(); rings = []
    n = int((s1 - s0)/ds) + 1
    for j in range(n + 1):
        s = s0 + (s1 - s0)*j/n; M = frame(s)
        rings.append([bm.verts.new(M @ Vector((0, la, dz))) for (la, dz) in prof])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(len(prof) - 1): bm.faces.new([a[i], a[i+1], b[i+1], b[i]])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return obj(name, me, mat, smooth)
S0, S1 = -1400.0, LC + 600
M_BAL = bpy.data.materials.new("ballast"); M_BAL.use_nodes = True
nt = M_BAL.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 18
nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.05, 0.045, 0.04, 1); rp.color_ramp.elements[1].color = (0.22, 0.2, 0.18, 1)
nt.links.new(vo.outputs["Distance"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
bpn = nt.nodes.new("ShaderNodeBump"); bpn.inputs["Strength"].default_value = 0.8; bpn.inputs["Distance"].default_value = 0.05
nt.links.new(vo.outputs["Distance"], bpn.inputs["Height"]); nt.links.new(bpn.outputs["Normal"], b.inputs["Normal"])
extrude("ballast", [(-7.5, -ZR - 0.2), (-3.6, -0.35), (-1.9, -0.25), (1.9, -0.25), (3.6, -0.35), (7.5, -ZR - 0.2)], S0, S1, 8.0, M_BAL)
M_RAIL = principled("rail", (0.55, 0.52, 0.5), 0.25, 0.95)
M_RAILS = principled("railside", (0.16, 0.09, 0.05), 0.7, 0.3)
for g in (-0.7175, 0.7175):
    extrude("railtop", [(g - 0.036, 0.0), (g + 0.036, 0.0)], S0, S1, 4.0, M_RAIL)
    extrude("railweb", [(g - 0.036, -0.17), (g - 0.036, 0.0), (g + 0.036, 0.0), (g + 0.036, -0.17)], S0, S1, 4.0, M_RAILS)
M_CONC = principled("sleeper", (0.33, 0.32, 0.3), 0.85)
sl = bx("sleeper", (0, 0, -0.27), (0.28, 2.6, 0.2), M_CONC)
s = -900.0
while s < LC + 300:
    d = sl.copy(); d.matrix_world = frame(s); coll.objects.link(d); s += 0.65
bpy.data.objects.remove(sl)
# catenary: masts on the outside of the bend, contact wire above the track
M_GREY = principled("grey", (0.32, 0.33, 0.34), 0.45, 0.6)
M_DARK = principled("dark", (0.02, 0.02, 0.022), 0.6)
s = -1300.0
while s < LC + 500:
    M = frame(s); base = P(s) - left(s)*4.2
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.16, depth=8.0, location=(base.x, base.y, 4.0))
    o = bpy.context.object; o.data.materials.append(M_GREY)
    arm = bx("arm", (0, 0, 0), (0.12, 4.6, 0.12), M_GREY)
    mid = P(s) - left(s)*2.0; arm.location = (mid.x, mid.y, ZR + 6.6); arm.rotation_euler = (0, 0, head(s))
    s += 55.0
extrude("wire", [(0.0, 5.3), (0.0, 5.33)], S0, S1, 10.0, M_DARK)
extrude("wire2", [(0.0, 6.5), (0.0, 6.53)], S0, S1, 10.0, M_DARK)

# ------------------------------------------------------------------ train (Pendolino-style: silver body, dark window band, red stripe)
def livery():
    m = bpy.data.materials.new("livery"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.25; b.inputs["Metallic"].default_value = 0.35; b.inputs["Coat Weight"].default_value = 0.7; b.inputs["Coat Roughness"].default_value = 0.06
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = 4.4
    nt.links.new(sep.outputs["Z"], mr.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); cr = rp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.05, 0.055, 0.06, 1)           # dark skirt
    cr.elements[1].position = 0.30; cr.elements[1].color = (0.62, 0.64, 0.66, 1)           # silver body
    for pos, col in ((0.40, (0.42, 0.03, 0.03)), (0.43, (0.62, 0.64, 0.66)), (0.52, (0.035, 0.045, 0.07)), (0.70, (0.62, 0.64, 0.66)), (0.86, (0.75, 0.76, 0.77))):
        e = cr.elements.new(pos); e.color = (*col, 1)
    nt.links.new(mr.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    return m
M_LIV = livery()
M_GLASS = principled("glass", (0.01, 0.012, 0.015), 0.04, coat=1.0)
HW, ZB, ZT = 1.42, 0.95, 4.05
NOSE = 7.5
def section(u):
    hw = HW*math.sqrt(max(0.0, 1 - u**2.4))*0.96 + 0.04
    top = ZB + 0.6 + (ZT - ZB - 0.6)*(1 - ease(u**0.9))
    top += 0.25*math.exp(-((u - 0.3)/0.14)**2)*(1 - u)
    top = min(top, ZT)
    bot = ZB + 0.3*u**2
    return hw, bot, max(top, bot + 0.1)
def car_mesh(name, L, nose_front=False):
    bm = bmesh.new(); NS = 40; rings = []
    xs = [-L/2 + L*j/12 for j in range(13)]
    if nose_front: xs += [L/2 + NOSE*j/30 for j in range(1, 31)]
    for x in xs:
        u = (x - L/2)/NOSE if x > L/2 else 0.0
        hw, bot, top = section(u)
        # body tapers inward above the waist (tilting trains have a narrow, sloped upper body)
        h = (top - bot)/2; zc = (top + bot)/2; ring = []
        for i in range(NS):
            a = 2*math.pi*i/NS; c, s_ = math.cos(a), math.sin(a)
            px = hw*math.copysign(abs(c)**(2/3.4), c); pz = zc + h*math.copysign(abs(s_)**(2/3.4), s_)
            if pz > zc: px *= 1 - 0.13*((pz - zc)/h)**1.5
            ring.append(bm.verts.new((x, px, pz)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(NS): bm.faces.new([rings[j][i], rings[j+1][i], rings[j+1][(i+1) % NS], rings[j][(i+1) % NS]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = obj(name, me, M_LIV); o.modifiers.new("wn", 'WEIGHTED_NORMAL')
    return o
CARL = 25.0; LEADL = 19.0
CARS = []          # (body, bogie_root, offset of car centre behind the tip, length)
def add_car(k, L, lead=False):
    body = car_mesh(f"car{k}", L, lead)
    # windows: dark strips (in the dark band) + doors
    for side in (1, -1):
        o = bx("win", (0, side*(HW*0.995), 2.75), (L - (4.0 if not lead else 6.0), 0.05, 0.62), M_GLASS); o.parent = body
        if lead: o.location.x = -1.0
    if lead:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(L/2 + 0.30*NOSE, 0, section(0.3)[2] - 0.38))
        ws = bpy.context.object; ws.scale = (1.5, 1.1, 0.42); ws.rotation_euler = (0, math.radians(-14), 0)
        ws.data.materials.append(M_GLASS); [setattr(p, "use_smooth", True) for p in ws.data.polygons]; ws.parent = body
        M_HL = principled("hl", (1, 1, 1), emit=(1, 0.95, 0.85), estr=30)
        for sd in (1, -1):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(L/2 + 0.8*NOSE, sd*0.45, section(0.8)[1] + 0.35))
            o = bpy.context.object; o.scale = (1.4, 1, 0.6); o.data.materials.append(M_HL); o.parent = body
    root = bpy.data.objects.new(f"bog{k}", None); coll.objects.link(root)
    for bxp in (-L/2 + 3.2, L/2 - 3.2):
        bx("bogie", (bxp, 0, 0.55), (3.4, 2.3, 0.55), M_DARK, root, 0.05)
        for wx in (-1.25, 1.25):
            for sd in (1, -1):
                bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.46, depth=0.14, location=(bxp + wx, sd*0.72, 0.46), rotation=(math.pi/2, 0, 0))
                w = bpy.context.object; w.data.materials.append(M_GREY); w.parent = root
        # hydraulic tilt pistons between bogie and body (two per side)
        for sd in (1, -1):
            bx("pist", (bxp, sd*1.0, 0.95), (0.18, 0.18, 0.5), M_GREY, root)
    CARS.append((body, root, L))
add_car(0, LEADL, True)
for k in range(1, 5): add_car(k, CARL)
# pantograph on car 2 (mounted on the non-tilting frame, as on real tilting trains)
PANT = bpy.data.objects.new("pant", None); coll.objects.link(PANT)
bx("pbase", (0, 0, ZT + 0.1), (1.6, 1.0, 0.15), M_GREY, PANT)
o = bx("parm", (-0.4, 0, ZT + 0.75), (0.07, 0.07, 1.3), M_GREY, PANT); o.rotation_euler = (0, math.radians(35), 0)
bx("phead", (0.05, 0, ZT + 1.2), (0.22, 1.6, 0.05), M_GREY, PANT)
GAP = 1.0
OFFS = []
x = 0.0
for k, (body, root, L) in enumerate(CARS):
    if k == 0: c = NOSE + L/2
    else: c = x + GAP + L/2
    OFFS.append(c); x = c + L/2
V = 58.0                              # ~210 km/h
T_IN = 10.6                           # tip reaches the start of the bend
def tip_s(t): return V*(t - T_IN)
TILT_ON = float(os.environ.get("TILTON", "1"))
def place_train(t):
    tip = tip_s(t)
    for k, (body, root, L) in enumerate(CARS):
        sc_ = tip - OFFS[k]
        root.matrix_world = frame(sc_)
        body.matrix_world = frame(sc_, tilt(sc_)*TILT_ON)
        if k == 2: PANT.matrix_world = frame(sc_)

# ------------------------------------------------------------------ terrain: Tuscan hills, fields, cypresses
def hills(x, y):
    h = 55*max(0.0, mnoise.noise(Vector((x*0.0016, y*0.0016, 0.3))) + 0.25) + 14*mnoise.noise(Vector((x*0.005, y*0.005, 2.0)))
    return h
def terrain_h(x, y):
    d = dist_track(x, y)
    return hills(x, y)*ease((d - 25)/220.0)
bm = bmesh.new(); NX, NY = 240, 240
X0, X1, Y0, Y1 = -2600, 2600, -2200, 3200
vs = [[bm.verts.new((X0 + (X1 - X0)*i/NX, Y0 + (Y1 - Y0)*j/NY, terrain_h(X0 + (X1 - X0)*i/NX, Y0 + (Y1 - Y0)*j/NY))) for j in range(NY + 1)] for i in range(NX + 1)]
for i in range(NX):
    for j in range(NY): bm.faces.new([vs[i][j], vs[i+1][j], vs[i+1][j+1], vs[i][j+1]])
me = bpy.data.meshes.new("terrain"); bm.to_mesh(me); bm.free()
M_GROUND = bpy.data.materials.new("ground"); M_GROUND.use_nodes = True
nt = M_GROUND.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
tc = nt.nodes.new("ShaderNodeTexCoord")
vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.006; vor.feature = 'F1'
nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
rp = nt.nodes.new("ShaderNodeValToRGB"); cr = rp.color_ramp; cr.interpolation = 'CONSTANT'
cr.elements[0].position = 0.0; cr.elements[0].color = (0.30, 0.22, 0.09, 1)           # golden stubble
cr.elements[1].position = 0.55; cr.elements[1].color = (0.12, 0.14, 0.05, 1)          # green
e = cr.elements.new(0.30); e.color = (0.22, 0.13, 0.07, 1)                             # ploughed brown
e = cr.elements.new(0.78); e.color = (0.34, 0.27, 0.11, 1)
nt.links.new(vor.outputs["Color"], rp.inputs[0])
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.08; n1.inputs["Detail"].default_value = 10
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs["Factor"].default_value = 0.6
nt.links.new(rp.outputs[0], mx.inputs[6]); nt.links.new(n1.outputs["Color"], mx.inputs[7])
nt.links.new(mx.outputs[2], b.inputs["Base Color"])
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4; bump.inputs["Distance"].default_value = 0.5
n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 1.5; n2.inputs["Detail"].default_value = 8
nt.links.new(tc.outputs["Object"], n2.inputs["Vector"]); nt.links.new(n2.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
obj("terrain", me, M_GROUND)
M_TREE = principled("tree", (0.012, 0.03, 0.012), 0.9)
M_OLIVE = principled("olive", (0.05, 0.07, 0.035), 0.9)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=1.0, radius2=0.15, depth=1.0); cyp = bpy.context.object
for v in cyp.data.vertices: v.co.z += 0.5; v.co.x *= 1 + 0.6*math.sin(v.co.z*math.pi); v.co.y *= 1 + 0.6*math.sin(v.co.z*math.pi)
cyp.data.materials.append(M_TREE); [setattr(p, "use_smooth", True) for p in cyp.data.polygons]; cyp.location = (0, 0, -500)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0); oli = bpy.context.object
for v in oli.data.vertices: v.co += Vector((mnoise.noise(v.co*1.3), mnoise.noise(v.co*1.3 + Vector((5, 0, 0))), mnoise.noise(v.co*1.3 + Vector((0, 9, 0)))))*0.35
oli.data.materials.append(M_OLIVE); oli.location = (0, 0, -500)
def plant(src, x, y, sx, sz):
    if dist_track(x, y) < 18: return
    d = src.copy(); d.location = (x, y, terrain_h(x, y) - 0.3); d.scale = (sx, sx, sz); coll.objects.link(d)
# cypress rows along farm roads + scattered cypresses and olive groves
for r_ in range(26):
    x = rnd.uniform(-2200, 2200); y = rnd.uniform(-1800, 2800); a = rnd.uniform(0, math.pi); n = rnd.randint(8, 22)
    for k in range(n): plant(cyp, x + math.cos(a)*k*9, y + math.sin(a)*k*9, rnd.uniform(1.6, 2.1), rnd.uniform(14, 20))
for k in range(900): plant(cyp, rnd.uniform(-2400, 2400), rnd.uniform(-2000, 3000), rnd.uniform(1.4, 2.2), rnd.uniform(10, 19))
for g in range(40):
    cx, cy = rnd.uniform(-2000, 2000), rnd.uniform(-1600, 2600)
    for k in range(60): plant(oli, cx + (k % 10)*9 + rnd.uniform(-1, 1), cy + (k//10)*9 + rnd.uniform(-1, 1), rnd.uniform(2.4, 3.2), rnd.uniform(1.8, 2.4))
# a few farmhouses on hilltops
M_HOUSE = principled("house", (0.55, 0.4, 0.26), 0.8); M_ROOF = principled("roof", (0.38, 0.12, 0.06), 0.8)
for k in range(14):
    x, y = rnd.uniform(-2000, 2200), rnd.uniform(-1500, 2700)
    if dist_track(x, y) < 120: continue
    h = terrain_h(x, y); w_, l_ = rnd.uniform(8, 14), rnd.uniform(12, 22)
    o = bx("house", (x, y, h + 3.5), (l_, w_, 8.0), M_HOUSE); o.rotation_euler = (0, 0, rnd.uniform(0, 3))
    r_ = bx("roof", (x, y, h + 7.9), (l_ + 1, w_ + 1, 0.8), M_ROOF); r_.rotation_euler = o.rotation_euler

# ------------------------------------------------------------------ sky, sun
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "300")); SUNEL = float(os.environ.get("SUNEL", "8"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 100
sky.aerosol_density = 2.5; sky.sun_intensity = 0.45; bg.inputs[1].default_value = 0.18
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.angle = math.radians(0.8); sun_d.energy = 5.0; sun_d.color = (1.0, 0.7, 0.45)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(SUNROT + 90)))

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 20000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.0):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.0):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

def pose(t):
    place_train(t)
    tip = tip_s(t)
    if SHOT == "A":
        # drone tracking alongside at the front quarter: the train races towards the bend
        k = ease(t/10.2); cam_d.lens = lerp(30, 34, k)
        sa = tip + lerp(16, 6, k)
        c = P(sa) + left(sa)*lerp(24, 19, k) + Vector((0, 0, lerp(10, 7.5, k)))
        aim(c, P(tip - lerp(12, 18, k)) + Vector((0, 0, 1.6)), t, math.radians(0.12), 2.5)
    elif SHOT == "B":
        # long lens, almost head-on, from the outside of the bend: the carriages lean one after another
        k = ease((t - 10.2)/9.4); cam_d.lens = lerp(150, 175, k)
        cam_d.lens = lerp(48, 54, k)
        sa = tip + lerp(36, 30, k)
        c = P(sa) + left(sa)*lerp(6.5, 5.5, k) + Vector((0, 0, lerp(3.6, 3.2, k)))
        aim(c, P(tip - 18) + Vector((0, 0, 2.6)), t, math.radians(0.12), 3.0)
    elif SHOT == "C":
        # tracking shot from the inside of the bend, low: bodies lean towards us, bogies stay on the rails
        k = ease((t - 19.6)/7.8); cam_d.lens = lerp(30, 34, k)
        sa = tip - lerp(14, 26, k)
        c = P(sa) + left(sa)*10.5 + Vector((0, 0, 1.4))
        aim(c, P(sa - 22) + Vector((0, 0, 2.2)), t, math.radians(0.25), 4.0)
    else:
        # high drone shot: the whole train sweeping around the bend
        k = ease((t - 27.4)/6.2); cam_d.lens = lerp(58, 64, k)
        sa = tip - 60
        c = P(sa + 60) - left(sa + 60)*95 + Vector((0, 0, lerp(60, 66, k)))
        aim(c, P(sa) + Vector((0, 0, 2)), t, math.radians(0.04))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.3"))

def screen(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return (v.x*RES[0], (1-v.y)*RES[1], v.z)
def shot_for(t):
    for k, (a, b) in SHOTS.items():
        if a <= t < b: return k
    return "D"
def setup(t):
    global SHOT
    SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(t); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS), 3):
        t = i/FPS; setup(t); tip = tip_s(t)
        b1 = CARS[1][0].matrix_world; g1 = CARS[1][1].matrix_world
        meta[i] = {"tip": screen(P(tip) + Vector((0, 0, 2))), "lead": screen(P(tip - OFFS[0]) + Vector((0, 0, 3))),
                   "roof1": screen(b1 @ Vector((0, 0, ZT))), "bog1": screen(g1 @ Vector((CARL/2 - 3.2, 0, 0.6))),
                   "car1": screen(b1 @ Vector((0, 0, 2.5))), "tiltdeg": math.degrees(tilt(tip - OFFS[1])), "train": screen(P(tip - 60) + Vector((0, 0, 3)))}
        meta[i + 1] = meta[i]; meta[i + 2] = meta[i]
    json.dump(meta, open(f"{OUT}/meta.json", "w"))
else:
    import time as _tm
    os.makedirs(f"{OUT}/frames", exist_ok=True)
    step = int(os.environ.get("STEP", "2"))
    i0 = int(os.environ.get("IFROM", "0")); i1 = int(os.environ.get("ITO", int(END*FPS)))
    for i in range(i0, i1, step):
        out = f"{OUT}/frames/f{i:04d}.png"
        if os.path.exists(out): continue
        _t0 = _tm.time(); setup(i/FPS)
        sc.render.filepath = out; bpy.ops.render.render(write_still=True)
        print(f"TIMING f{i} {_tm.time()-_t0:.1f}s", flush=True)

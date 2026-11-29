import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 8.0), "B": (8.0, 13.6), "C": (13.6, 23.6), "D": (23.6, 28.6)}

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(36)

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
def box(name, loc, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = name
    o.scale = size; o.data.materials.append(mat); return o

DECK = 12.0          # top of the viaduct deck
TRY = -2.4           # centreline of the train's track
X_P = 600.0          # tunnel portal (train enters here)

# ------------------------------------------------------------------ train
def livery():
    m = bpy.data.materials.new("livery"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.22; b.inputs["Coat Weight"].default_value = 0.8; b.inputs["Coat Roughness"].default_value = 0.05
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = 3.8
    nt.links.new(sep.outputs["Z"], mr.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); cr = rp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.85, 0.86, 0.87, 1)
    cr.elements[1].position = 0.545; cr.elements[1].color = (0.75, 0.25, 0.42, 1)      # thin pink line
    e = cr.elements.new(0.565); e.color = (0.04, 0.3, 0.2, 1)                           # green upper body
    nt.links.new(mr.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    return m
M_LIV = livery()
M_GLASS = principled("glass", (0.01, 0.012, 0.015), 0.04, coat=1.0)
M_DARKT = principled("under", (0.03, 0.03, 0.035), 0.6)
M_GREY = principled("grey", (0.35, 0.36, 0.38), 0.5, 0.4)

HW, ZB, ZT = 1.67, 0.35, 3.65       # half width, bottom, top of the car body (relative to rail top)
NOSE = 15.0
def section(u):
    """nose profile at u (0 = body, 1 = tip): half width, bottom z, top z"""
    hw = HW*math.sqrt(max(0.0, 1 - u**2.6))*0.97 + 0.03
    top = ZB + 0.25 + (ZT - ZB - 0.25)*(1 - ease(u**0.85))
    top += 0.55*math.exp(-((u - 0.27)/0.11)**2)*(1 - u)          # cockpit canopy bulge
    top = min(top, ZT)
    bot = ZB + 0.25*u**3
    return hw, bot, max(top, bot + 0.1)
def car_mesh(name, L, nose_front=False, nose_back=False):
    bm = bmesh.new(); NS = 40; rings = []
    xs = []
    if nose_back:
        xs += [-L/2 - NOSE*(1 - j/20) for j in range(0, 20)]
    xs += [-L/2 + L*j/12 for j in range(13)]
    if nose_front:
        xs += [L/2 + NOSE*j/30 for j in range(1, 31)]
    for x in xs:
        if x > L/2: u = (x - L/2)/NOSE
        elif x < -L/2: u = (-L/2 - x)/NOSE
        else: u = 0.0
        hw, bot, top = section(u)
        h = (top - bot)/2; zc = (top + bot)/2
        ring = []
        for i in range(NS):
            a = 2*math.pi*i/NS
            c, s_ = math.cos(a), math.sin(a)
            px = hw*math.copysign(abs(c)**(2/3.2), c)
            pz = zc + h*math.copysign(abs(s_)**(2/3.2), s_)
            ring.append(bm.verts.new((x, px, pz)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(NS):
            bm.faces.new([rings[j][i], rings[j+1][i], rings[j+1][(i+1) % NS], rings[j][(i+1) % NS]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = obj(name, me, M_LIV)
    o.modifiers.new("wn", 'WEIGHTED_NORMAL')
    return o
TRAIN = bpy.data.objects.new("train", None); coll.objects.link(TRAIN)
CARL = 25.0
lead = car_mesh("lead", 11.5, nose_front=True); lead.parent = TRAIN; lead.location = (-5.75, 0, 0)
# lead car: rear of nose at x=0, tip at x=+15 ; body from -11.5..0
CARS = [lead]
x0 = -11.5 - 0.8
for k in range(5):
    c = car_mesh(f"car{k}", CARL); c.parent = TRAIN; c.location = (x0 - CARL/2, 0, 0); CARS.append(c)
    # bellows
    b_ = box(f"bel{k}", (x0 + 0.4, 0, 2.0), (0.9, 2.9, 3.0), M_DARKT); b_.parent = TRAIN
    x0 -= CARL + 0.8
# windscreen: dark glass blob on the canopy
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(0.27*NOSE + 0.2, 0, section(0.27)[2] - 0.32))
ws = bpy.context.object; ws.scale = (1.4, 0.8, 0.27); ws.rotation_euler = (0, math.radians(-9), 0)
ws.data.materials.append(M_GLASS); [setattr(p, "use_smooth", True) for p in ws.data.polygons]; ws.parent = TRAIN
# side windows: thin dark strips along every car
def window_strip(xc, L):
    for side in (1, -1):
        o = box("win", (xc, side*(HW - 0.005), 2.35), (L, 0.04, 0.5), M_GLASS); o.parent = TRAIN
window_strip(-5.5, 9.5)
for c in CARS[1:]:
    window_strip(c.location.x, CARL - 3.0)
# headlights
M_HL = principled("hl", (1, 1, 1), emit=(1, 0.95, 0.85), estr=25)
for side in (1, -1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(0.78*NOSE, side*0.55, section(0.78)[2] - 0.12))
    o = bpy.context.object; o.scale = (1.6, 1, 0.6); o.data.materials.append(M_HL); o.parent = TRAIN
# skirts / bogies (dark) under every car
for c in CARS:
    L = 11.5 if c is lead else CARL
    o = box("skirt", (c.location.x, 0, 0.25), (L, 3.1, 0.5), M_DARKT); o.parent = TRAIN
# pantograph on car 2
pc = CARS[3].location.x
o = box("pbase", (pc, 0, ZT + 0.12), (2.0, 1.2, 0.2), M_GREY); o.parent = TRAIN
o = box("parm", (pc - 0.3, 0, ZT + 0.9), (0.08, 0.08, 1.5), M_GREY); o.rotation_euler = (0, math.radians(35), 0); o.parent = TRAIN
o = box("phead", (pc + 0.15, 0, ZT + 1.55), (0.25, 1.8, 0.06), M_GREY); o.parent = TRAIN
NOSE_PTS = [Vector((NOSE, 0, 0.7)), Vector((0, 0, 2.0))]

# ------------------------------------------------------------------ viaduct, rails, poles, wire
M_CONC = bpy.data.materials.new("concrete"); M_CONC.use_nodes = True
nt = M_CONC.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.5; nz.inputs["Detail"].default_value = 10
nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.1, 0.1, 0.095, 1); rp.color_ramp.elements[1].color = (0.19, 0.185, 0.175, 1)
nt.links.new(nz.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
XA, XB = -2600.0, X_P
box("deck", ((XA + XB)/2, 0, DECK - 1.2), (XB - XA, 11.4, 2.4), M_CONC)
for side in (1, -1):
    box("wall", ((XA + XB)/2, side*5.5, DECK + 0.55), (XB - XA, 0.3, 1.1), M_CONC)
M_RAIL = principled("rail", (0.5, 0.48, 0.46), 0.3, 0.9)
for ty in (TRY, -TRY):
    box("slab", ((XA + XB)/2, ty, DECK + 0.15), (XB - XA, 2.6, 0.3), M_CONC)
    for r_ in (-0.72, 0.72):
        box("rail", ((XA + XB)/2, ty + r_, DECK + 0.38), (XB - XA, 0.08, 0.16), M_RAIL)
# piers (linked duplicates)
bpy.ops.mesh.primitive_cube_add(size=1); pier = bpy.context.object; pier.scale = (2.2, 6.5, DECK - 2.4)
pier.location = (XA, 0, (DECK - 2.4)/2 - 3); pier.data.materials.append(M_CONC)
x = XA + 30
while x < XB - 20:
    d = pier.copy(); d.location = (x, 0, (DECK - 2.4)/2 - 3); coll.objects.link(d); x += 30
# catenary masts every 50 m
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.2, depth=8.0); mast = bpy.context.object
mast.data.materials.append(M_GREY); mast.location = (XA, -5.2, DECK + 4.0)
bpy.ops.mesh.primitive_cube_add(size=1); arm = bpy.context.object; arm.scale = (0.15, 5.0, 0.15); arm.data.materials.append(M_GREY)
arm.location = (XA, -2.9, DECK + 7.3)
x = XA + 50
while x < XB:
    for o_ in (mast, arm):
        d = o_.copy(); d.location.x = x; coll.objects.link(d)
    x += 50
for ty in (TRY,):
    box("wire", ((XA + XB)/2, ty, DECK + 5.3), (XB - XA, 0.03, 0.03), M_DARKT)
    box("mess", ((XA + XB)/2, ty, DECK + 6.6), (XB - XA, 0.03, 0.03), M_DARKT)

# ------------------------------------------------------------------ terrain: fields + forested mountain with the portal
def terrain_h(x, y):
    h = 0.0
    # mountain rising towards +X around the portal, ridge running along Y
    u = (x - X_P)/45.0
    face = ease(u)*45 + max(0.0, x - (X_P + 20))*0.45      # steep face at the portal, then climbing slope
    face *= (0.8 + 0.2*math.sin(y*0.012)) * math.exp(-(max(0, abs(y) - 300)/700)**2)
    h += min(face, 190)
    h += 6*mnoise.noise(Vector((x*0.004, y*0.004, 0)))
    if x < X_P - 100: h += 30*max(0, mnoise.noise(Vector((x*0.0015, y*0.0015, 1.0))))*min(1, abs(y)/250)
    return h
bm = bmesh.new(); NX, NY = 220, 160
gx = [-3200 + (X_P + 1400 + 3200)*i/NX for i in range(NX + 1)]
gy = [-2600 + 5200*j/NY for j in range(NY + 1)]
vs = [[bm.verts.new((x, y, terrain_h(x, y) - 3)) for y in gy] for x in gx]
for i in range(NX):
    for j in range(NY):
        bm.faces.new([vs[i][j], vs[i+1][j], vs[i+1][j+1], vs[i][j+1]])
me = bpy.data.meshes.new("terrain"); bm.to_mesh(me); bm.free()
M_GROUND = bpy.data.materials.new("ground"); M_GROUND.use_nodes = True
nt = M_GROUND.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.012; n1.inputs["Detail"].default_value = 12
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.02
nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
rp = nt.nodes.new("ShaderNodeValToRGB"); cr = rp.color_ramp
cr.elements[0].color = (0.05, 0.07, 0.025, 1); cr.elements[1].color = (0.16, 0.13, 0.05, 1)
e = cr.elements.new(0.5); e.color = (0.08, 0.1, 0.035, 1)
nt.links.new(vor.outputs["Distance"], rp.inputs[0])
forest = nt.nodes.new("ShaderNodeValToRGB"); forest.color_ramp.elements[0].color = (0.03, 0.07, 0.03, 1); forest.color_ramp.elements[1].color = (0.08, 0.13, 0.05, 1)
nt.links.new(n1.outputs["Fac"], forest.inputs[0])
hm = nt.nodes.new("ShaderNodeMapRange"); hm.inputs[1].default_value = 8; hm.inputs[2].default_value = 22
nt.links.new(sep.outputs["Z"], hm.inputs[0])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'
nt.links.new(hm.outputs[0], mx.inputs["Factor"]); nt.links.new(rp.outputs[0], mx.inputs[6]); nt.links.new(forest.outputs[0], mx.inputs[7])
nt.links.new(mx.outputs[2], b.inputs["Base Color"])
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 2.0
n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 0.4; n2.inputs["Detail"].default_value = 8
nt.links.new(tc.outputs["Object"], n2.inputs["Vector"]); nt.links.new(n2.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
terr = obj("terrain", me, M_GROUND)
# trees on the mountain and scattered in the fields (shared mesh, cheap)
M_TREE = principled("tree", (0.012, 0.03, 0.012), 0.9)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=2.3); tree = bpy.context.object; tree.scale = (1, 1, 1.5)
bpy.ops.object.transform_apply(scale=True)
for v in tree.data.vertices: v.co += Vector((mnoise.noise(v.co*0.7), mnoise.noise(v.co*0.7 + Vector((5,0,0))), mnoise.noise(v.co*0.7 + Vector((0,9,0)))))*0.9; tree.data.materials.append(M_TREE)
tree.location = (0, 0, -500)
for n_ in range(9000):
    x = rnd.uniform(X_P - 10, X_P + 450); y = rnd.uniform(-450, 450)
    if abs(y) < 14 and x < X_P + 10: continue
    h = terrain_h(x, y) - 3
    if h < 8: continue
    d = tree.copy(); d.location = (x, y, h + 4.5); s_ = rnd.uniform(0.7, 1.4); d.scale = (s_, s_, s_*rnd.uniform(0.9, 1.3)); coll.objects.link(d)
for n_ in range(900):
    x = rnd.uniform(-2600, X_P - 100); y = rnd.choice([-1, 1])*rnd.uniform(40, 1400)
    if rnd.random() < 0.7 and abs(mnoise.noise(Vector((x*0.01, y*0.01, 3)))) < 0.25: continue
    h = terrain_h(x, y) - 3
    d = tree.copy(); d.location = (x, y, h + 4.5); s_ = rnd.uniform(0.6, 1.2); d.scale = (s_, s_, s_); coll.objects.link(d)
# portal: concrete hood with a dark opening, set into the hillside
hood = box("hood", (X_P + 10, 0, DECK + 4.6), (24, 13.5, 10.0), M_CONC)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5.3, depth=30, location=(X_P + 8, 0, DECK + 3.0), rotation=(0, math.pi/2, 0))
cut = bpy.context.object
bl = hood.modifiers.new("cut", 'BOOLEAN'); bl.object = cut; bl.operation = 'DIFFERENCE'
bpy.context.view_layer.objects.active = hood; bpy.ops.object.modifier_apply(modifier="cut")
bpy.data.objects.remove(cut)
M_VOID = principled("void", (0.0, 0.0, 0.0), 1.0)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5.4, depth=0.2, location=(X_P + 16, 0, DECK + 3.0), rotation=(0, math.pi/2, 0))
bpy.context.object.data.materials.append(M_VOID)
box("tdeck", (X_P + 10, 0, DECK + 0.1), (24, 10.6, 0.2), M_CONC)
# side openings in the hood (real hoods have them)
for k_ in range(3):
    box("hwin", (X_P + 2 + k_*6.5, -6.76, DECK + 3.2), (2.6, 0.05, 2.2), M_VOID)

# ------------------------------------------------------------------ sky, sun
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
sky.sun_elevation = math.radians(7); sky.sun_rotation = math.radians(310); sky.altitude = 50
sky.aerosol_density = 2.5; sky.sun_intensity = 0.4; bg.inputs[1].default_value = 0.2
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.angle = math.radians(0.8); sun_d.energy = 4.0; sun_d.color = (1.0, 0.68, 0.42)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - 7), 0, math.radians(310 + 90)))
# atmospheric haze volume would be expensive: fake it with mist in the grade

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 20000; cam_d.clip_start = 0.05
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.5):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.5):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

V = 88.0      # 320 km/h in m/s
def pose(t):
    z = DECK + 0.46
    if SHOT == "A":
        # telephoto, train racing towards the camera along the viaduct
        tip = -1150 + V*t
        TRAIN.location = (tip - NOSE, TRY, z)
        cam_d.lens = lerp(200, 230, ease(t/8.0))
        loc = (-380, -30, DECK + 6)
        aim(loc, (tip - 60, TRY, DECK + 1.5), t, math.radians(0.05), 2.0)
    elif SHOT == "B":
        k = ease((t - 8.0)/5.6)
        tip = -900 + V*(t - 8.0)
        TRAIN.location = (tip - NOSE, TRY, z)
        cam_d.lens = lerp(26, 27, k)
        # tracking alongside: slide from the tip back towards the cab
        loc = (tip + lerp(-4, -10, k), TRY - 24.0, DECK + 10.0)
        tgt = (tip + lerp(-7.0, -8.5, k), TRY, DECK + 1.2)
        aim(loc, tgt, t, math.radians(0.25), 4.0)
    elif SHOT == "C":
        k = ease((t - 13.6)/10.0)
        tip = -600 + V*(t - 13.6)
        TRAIN.location = (tip - NOSE, TRY, z)
        cam_d.lens = lerp(26, 30, k)
        # tracking ahead of the nose, low, three-quarter front
        loc = (tip + lerp(16, 12, k), TRY - lerp(6.5, 5.5, k), DECK + lerp(2.6, 3.2, k))
        tgt = (tip - lerp(8, 6, k), TRY, DECK + 1.8)
        aim(loc, tgt, t, math.radians(0.3), 5.0)
    else:
        # wide: the train dives into the hood in the mountainside
        k = ease((t - 23.6)/5.0)
        tip = X_P - 300 + V*(t - 23.6)
        TRAIN.location = (tip - NOSE, TRY, z)
        cam_d.lens = lerp(46, 50, k)
        loc = (X_P - 135, -60, DECK + 13)
        aim(loc, (X_P - 14, 0, DECK + 5.0), t, math.radians(0.06), 2.0)

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("EXPO", "0.0"))

def screen(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return (v.x*RES[0], (1-v.y)*RES[1], v.z)
def shot_for(t):
    for k, (a, b) in SHOTS.items():
        if a <= t < b: return k
    return "D"
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
END = SHOTS["D"][1]
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
        sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS)):
        t = i/FPS; SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
        mw = TRAIN.matrix_world
        meta[i] = {"tip": screen(mw @ Vector((NOSE, 0, 0.6))), "root": screen(mw @ Vector((0, 0, 0.6))),
                   "mid": screen(mw @ Vector((NOSE*0.5, 0, 1.6)))}
    json.dump(meta, open(f"{OUT}/meta.json", "w"))
else:
    os.makedirs(f"{OUT}/frames", exist_ok=True)
    step = int(os.environ.get("STEP", "2"))
    i0 = int(os.environ.get("IFROM", "0")); i1 = int(os.environ.get("ITO", int(END*FPS)))
    for i in range(i0, i1, step):
        out = f"{OUT}/frames/f{i:04d}.png"
        if os.path.exists(out): continue
        t = i/FPS; SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
        sc.render.filepath = out; bpy.ops.render.render(write_still=True)

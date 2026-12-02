import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #41 - sparks under a Formula One car (titanium skid blocks in the plank). Dusk, main straight, motion blur.
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, noise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 8.2), "B": (8.2, 15.8), "C": (15.8, 23.8), "D": (23.8, 31.6)}
END = SHOTS["D"][1]
V = 86.0             # m/s  (~310 km/h)
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(41)

def principled(name, color, rough=0.5, metal=0.0, coat=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m
def grime(m, scale=0.08, amt=0.25, dark=0.55):
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    col = tuple(b.inputs["Base Color"].default_value)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[0].color = (col[0]*dark, col[1]*dark, col[2]*dark, 1)
    cr.color_ramp.elements[1].position = 0.35 + 0.6*(1-amt); cr.color_ramp.elements[1].color = col
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    return m

def mesh_obj(name, bm, mat, smooth=True, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def prim(op, mat, parent, smooth=True, **kw):
    op(**kw); o = bpy.context.object; o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    o.parent = parent; return o

# ------------------------------------------------------------------ car (local frame: +Y forward, X right, Z up, ground z=0)
M_BODY = principled("body", (0.035, 0.04, 0.05), 0.22, 0.6, 1.0)        # dark gunmetal
M_ACC = principled("accent", (0.95, 0.38, 0.05), 0.3, 0.0, 1.0)          # orange accent
M_CARB = grime(principled("carbon", (0.012, 0.012, 0.014), 0.35, 0.2, 0.6), 30, 0.3, 0.6)
M_TYRE = grime(principled("tyre", (0.018, 0.018, 0.018), 0.75), 6, 0.3, 0.7)
M_RIM = principled("rim", (0.05, 0.05, 0.055), 0.3, 0.8)
M_STRIPE = principled("stripe", (0.9, 0.85, 0.2), 0.5)
M_PLANK = principled("plank", (0.25, 0.15, 0.08), 0.7)
M_TI = principled("ti", (0.55, 0.55, 0.57), 0.3, 1.0)
M_HELM = principled("helmet", (0.92, 0.92, 0.9), 0.2, 0.0, 1.0)
M_VISOR = principled("visor", (0.01, 0.01, 0.015), 0.05, 0.3, 1.0)

CAR = bpy.data.objects.new("car", None); coll.objects.link(CAR)
BODY = bpy.data.objects.new("bodyroot", None); coll.objects.link(BODY); BODY.parent = CAR

def chassis():
    # (y, half-width, z-bottom, z-top) lofted rounded-rect rings
    prof = [(2.95, 0.05, 0.16, 0.24), (2.7, 0.11, 0.13, 0.30), (2.3, 0.15, 0.13, 0.40), (1.8, 0.19, 0.12, 0.50),
            (1.2, 0.26, 0.10, 0.60), (0.7, 0.33, 0.08, 0.66), (0.35, 0.36, 0.08, 0.63), (-0.2, 0.36, 0.08, 0.66),
            (-0.6, 0.30, 0.08, 0.80), (-1.1, 0.24, 0.10, 0.74), (-1.6, 0.17, 0.14, 0.62), (-2.05, 0.10, 0.20, 0.50), (-2.3, 0.05, 0.26, 0.40)]
    bm = bmesh.new(); seg = 28; rings = []
    for y, hw, zb, zt in prof:
        zc = (zb + zt)/2; hh = (zt - zb)/2; ring = []
        for i in range(seg):
            a = 2*math.pi*i/seg; c, s = math.cos(a), math.sin(a)
            x = hw*math.copysign(abs(c)**0.55, c); z = zc + hh*math.copysign(abs(s)**0.55, s)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg): bm.faces.new([a[i], a[(i+1) % seg], b[(i+1) % seg], b[i]])
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return bm
ch = mesh_obj("chassis", chassis(), M_BODY, True, BODY)
# cockpit opening (dark) + helmet + halo
prim(bpy.ops.mesh.primitive_cube_add, M_CARB, BODY, size=1, location=(0, 0.25, 0.64)); bpy.context.object.scale = (0.5, 0.8, 0.06)
prim(bpy.ops.mesh.primitive_uv_sphere_add, M_HELM, BODY, segments=24, ring_count=16, radius=0.15, location=(0, -0.02, 0.76))
prim(bpy.ops.mesh.primitive_cube_add, M_VISOR, BODY, size=1, location=(0, 0.11, 0.78)); bpy.context.object.scale = (0.22, 0.06, 0.06)
prim(bpy.ops.mesh.primitive_torus_add, M_CARB, BODY, major_radius=0.36, minor_radius=0.03, major_segments=40, minor_segments=10, location=(0, 0.0, 0.92))
bpy.context.object.scale = (1.0, 1.25, 1.0)
prim(bpy.ops.mesh.primitive_cylinder_add, M_CARB, BODY, vertices=12, radius=0.03, depth=0.45, location=(0, 0.52, 0.75), rotation=(math.radians(-55), 0, 0))
# airbox/roll hoop over the driver's head
prim(bpy.ops.mesh.primitive_cube_add, M_BODY, BODY, size=1, location=(0, -0.55, 0.88)); bpy.context.object.scale = (0.22, 0.5, 0.2)
bpy.context.object.modifiers.new("b", 'BEVEL').width = 0.06
prim(bpy.ops.mesh.primitive_cylinder_add, M_CARB, BODY, vertices=20, radius=0.08, depth=0.05, location=(0, -0.29, 0.92), rotation=(math.pi/2, 0, 0))
# engine cover fin
fin = bpy.data.meshes.new("fin"); fin.from_pydata([(0, -0.7, 0.85), (0, -2.1, 0.5), (0, -2.1, 0.85), (0, -0.9, 0.98)], [], [[0, 1, 2, 3]])
fo = bpy.data.objects.new("fin", fin); coll.objects.link(fo); fo.parent = BODY; fo.data.materials.append(M_BODY)
fo.modifiers.new("s", 'SOLIDIFY').thickness = 0.02
# sidepods
for s in (-1, 1):
    o = prim(bpy.ops.mesh.primitive_cube_add, M_BODY, BODY, size=1, location=(s*0.62, -0.4, 0.34)); o.scale = (0.5, 1.9, 0.42)
    o.modifiers.new("b", 'BEVEL').width = 0.14; o.modifiers["b"].segments = 4
    o = prim(bpy.ops.mesh.primitive_cube_add, M_CARB, BODY, size=1, location=(s*0.62, 0.56, 0.36)); o.scale = (0.44, 0.04, 0.3)   # inlet
    o = prim(bpy.ops.mesh.primitive_cube_add, M_ACC, BODY, size=1, location=(s*0.87, -0.3, 0.44)); o.scale = (0.01, 1.4, 0.05)    # accent line
# floor + plank + titanium skids
fl = bmesh.new()
pts = [(-0.78, 1.25), (0.78, 1.25), (0.9, -1.8), (-0.9, -1.8)]
vs = [fl.verts.new((x, y, 0.07)) for x, y in pts]; fl.faces.new(vs)
fo = mesh_obj("floor", fl, M_CARB, False, BODY); fo.modifiers.new("s", 'SOLIDIFY').thickness = 0.025
o = prim(bpy.ops.mesh.primitive_cube_add, M_PLANK, BODY, False, size=1, location=(0, -0.2, 0.05)); o.scale = (0.3, 2.9, 0.02)
SKIDS = [-1.0, 0.0, 0.9]
for y in SKIDS:
    o = prim(bpy.ops.mesh.primitive_cube_add, M_TI, BODY, False, size=1, location=(0, y, 0.037)); o.scale = (0.2, 0.32, 0.008)
# front wing (3 elements + endplates)
for k, (yy, zz, ch_) in enumerate([(2.85, 0.09, 0.30), (2.62, 0.14, 0.22), (2.45, 0.19, 0.16)]):
    o = prim(bpy.ops.mesh.primitive_cube_add, M_CARB if k else M_BODY, BODY, size=1, location=(0, yy, zz)); o.scale = (1.95, ch_, 0.018)
    o.rotation_euler = (math.radians(-8 - 8*k), 0, 0)
for s in (-1, 1):
    o = prim(bpy.ops.mesh.primitive_cube_add, M_ACC, BODY, size=1, location=(s*0.98, 2.68, 0.16)); o.scale = (0.015, 0.5, 0.2)
# rear wing
for k, (yy, zz) in enumerate([(-2.3, 0.82), (-2.42, 0.95)]):
    o = prim(bpy.ops.mesh.primitive_cube_add, M_CARB if k else M_BODY, BODY, size=1, location=(0, yy, zz)); o.scale = (1.0, 0.3 - 0.1*k, 0.02)
    o.rotation_euler = (math.radians(12 + 15*k), 0, 0)
for s in (-1, 1):
    o = prim(bpy.ops.mesh.primitive_cube_add, M_BODY, BODY, size=1, location=(s*0.5, -2.35, 0.75)); o.scale = (0.015, 0.55, 0.45)
    o = prim(bpy.ops.mesh.primitive_cube_add, M_ACC, BODY, size=1, location=(s*0.508, -2.35, 0.88)); o.scale = (0.006, 0.5, 0.06)
o = prim(bpy.ops.mesh.primitive_cube_add, M_CARB, BODY, size=1, location=(0, -2.15, 0.6)); o.scale = (0.03, 0.15, 0.4)
# diffuser + rain light
o = prim(bpy.ops.mesh.primitive_cube_add, M_CARB, BODY, size=1, location=(0, -2.0, 0.14)); o.scale = (1.0, 0.4, 0.12); o.rotation_euler = (math.radians(14), 0, 0)
RAIN = principled("rain", (1, 0.05, 0.03), emit=(1, 0.05, 0.02), estr=25)
prim(bpy.ops.mesh.primitive_cube_add, RAIN, BODY, size=1, location=(0, -2.27, 0.3)); bpy.context.object.scale = (0.12, 0.03, 0.05)
# wheels + suspension arms
WHEELS = []
def wheel(x, y, w):
    piv = bpy.data.objects.new("wh", None); coll.objects.link(piv); piv.parent = CAR; piv.location = (x, y, 0.36)
    sp = bpy.data.objects.new("whs", None); coll.objects.link(sp); sp.parent = piv
    t = prim(bpy.ops.mesh.primitive_torus_add, M_TYRE, sp, major_radius=0.26, minor_radius=0.1, major_segments=48, minor_segments=16, location=(0, 0, 0), rotation=(0, math.pi/2, 0))
    t.scale = (1, 1, w/0.2)
    prim(bpy.ops.mesh.primitive_cylinder_add, M_TYRE, sp, vertices=48, radius=0.31, depth=w*0.98, location=(0, 0, 0), rotation=(0, math.pi/2, 0))
    for sgn in (-1, 1):
        prim(bpy.ops.mesh.primitive_cylinder_add, M_RIM, sp, vertices=40, radius=0.23, depth=0.01, location=(sgn*w*0.5, 0, 0), rotation=(0, math.pi/2, 0))
        prim(bpy.ops.mesh.primitive_torus_add, M_STRIPE, sp, major_radius=0.29, minor_radius=0.008, major_segments=48, minor_segments=6, location=(sgn*w*0.5, 0, 0), rotation=(0, math.pi/2, 0))
        # spokes/marks so the rotation is visible
        for j in range(5):
            a = 2*math.pi*j/5
            o = prim(bpy.ops.mesh.primitive_cube_add, M_CARB, sp, False, size=1, location=(sgn*w*0.51, 0.13*math.cos(a), 0.13*math.sin(a)))
            o.scale = (0.006, 0.05, 0.16); o.rotation_euler = (a + math.pi/2, 0, 0)
    WHEELS.append(sp)
    # wishbones to the body
    for dz in (0.12, -0.08):
        for dy in (0.25, -0.25):
            p0 = Vector((x, y, 0.36 + dz)); p1 = Vector((math.copysign(0.25, x), y + dy*1.6, 0.36 + dz*0.6 + 0.08))
            d = p1 - p0; c = (p0 + p1)/2
            o = prim(bpy.ops.mesh.primitive_cylinder_add, M_CARB, CAR, vertices=8, radius=0.018, depth=d.length, location=c)
            o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
for s in (-1, 1):
    wheel(s*0.83, 1.8, 0.30); wheel(s*0.80, -1.75, 0.40)

# ------------------------------------------------------------------ track: long straight along +Y
TL = 6000.0
def plane(name, x0, x1, y0, y1, z, mat):
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]]; bm.faces.new(vs)
    return mesh_obj(name, bm, mat, False)
M_ASPH = bpy.data.materials.new("asphalt"); M_ASPH.use_nodes = True
nt = M_ASPH.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.78
tc = nt.nodes.new("ShaderNodeTexCoord")
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.05; n1.inputs["Detail"].default_value = 8
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[0].color = (0.035, 0.035, 0.037, 1)
cr.color_ramp.elements[1].position = 0.7; cr.color_ramp.elements[1].color = (0.075, 0.073, 0.07, 1)
nt.links.new(n1.outputs["Fac"], cr.inputs[0])
# darker rubbered racing line in the middle
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
ab = nt.nodes.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'; nt.links.new(sep.outputs["X"], ab.inputs[0])
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 1.0; mr.inputs[2].default_value = 3.5; mr.inputs[3].default_value = 0.55; mr.inputs[4].default_value = 1.0
nt.links.new(ab.outputs[0], mr.inputs[0])
mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1.0
nt.links.new(cr.outputs[0], mm.inputs[6]); nt.links.new(mr.outputs[0], mm.inputs[7])
nt.links.new(mm.outputs[2], b.inputs["Base Color"])
n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 60; n2.inputs["Detail"].default_value = 4
nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
plane("asphalt", -7.5, 7.5, -800, TL, 0.0, M_ASPH)
M_LINE = principled("line", (0.75, 0.75, 0.72), 0.6)
for s in (-1, 1):
    plane(f"edge{s}", s*7.1 - 0.12, s*7.1 + 0.12, -800, TL, 0.004, M_LINE)
# run-off: green-painted tarmac band + grass
M_RUN = grime(principled("runoff", (0.03, 0.12, 0.06), 0.6), 0.3, 0.3, 0.7)
M_GRASS = grime(principled("grass", (0.03, 0.06, 0.015), 0.95), 0.08, 0.5, 0.5)
for s in (-1, 1):
    plane(f"run{s}", min(s*7.5, s*14), max(s*7.5, s*14), -800, TL, -0.005, M_RUN)
    plane(f"grass{s}", min(s*14, s*400), max(s*14, s*400), -800, TL, -0.02, M_GRASS)
# barriers (concrete wall with catch fence posts) on both sides + pit wall
M_WALL = grime(principled("wall", (0.55, 0.55, 0.53), 0.8), 0.5, 0.4, 0.6)
M_POST = principled("post", (0.3, 0.3, 0.32), 0.4, 0.8)
for s in (-1, 1):
    o = prim(bpy.ops.mesh.primitive_cube_add, M_WALL, None, False, size=1, location=(s*15.0, (TL - 800)/2, 0.5)); o.scale = (0.4, TL + 800, 1.0)
    bm = bmesh.new()
    for k in range(-40, int(TL/8)):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.06, radius2=0.06, depth=4.0,
                              matrix=__import__('mathutils').Matrix.Translation((s*15.1, k*8.0, 2.8)))
    mesh_obj(f"posts{s}", bm, M_POST, False)
M_TREE = principled("tree", (0.015, 0.03, 0.012), 0.9)
from mathutils import Matrix
bm = bmesh.new()
for k in range(520):
    x = rnd.choice((-1, 1))*rnd.uniform(40, 260); y = rnd.uniform(-600, TL); r = rnd.uniform(4, 9)
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
        matrix=Matrix.Translation((x, y, rnd.uniform(3, 7))) @ Matrix.Diagonal((r, r, r*rnd.uniform(1.0, 1.6), 1)))
mesh_obj("trees", bm, M_TREE, True)

# ------------------------------------------------------------------ sparks
M_SPARK = principled("spark", (1.0, 0.8, 0.5), 0.5, emit=(1.0, 0.72, 0.38), estr=140)
POOL = 300
SPK = []
for j in range(POOL):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=4, radius=0.011, location=(0, 0, -50))
    o = bpy.context.object; o.data.materials.append(M_SPARK); o.visible_shadow = False; SPK.append(o)
# bottoming windows (t0, t1, intensity) - mostly at top speed on the straights
BURSTS = [(3.2, 4.4, 1.0), (5.6, 6.3, 0.6), (9.0, 11.2, 1.0), (12.4, 13.6, 0.8), (14.4, 15.2, 0.5),
          (17.0, 18.6, 1.0), (20.2, 21.6, 0.8), (25.0, 26.6, 1.0), (28.0, 29.6, 0.9)]
def bump(t):
    """how hard the car is pressed onto the road (0..1) - drives the heave and the spark rate"""
    v = 0.0
    for a, b_, k in BURSTS:
        v = max(v, k*ease((t - a)/0.15)*(1 - ease((t - b_)/0.15)))
    return v
births = []
_r = random.Random(4141)
t_ = 0.0
while t_ < END:
    b_ = bump(t_)
    if b_ > 0.05:
        # bursty: clumps of sparks when a skid touches
        if _r.random() < 0.38*b_:
            n = _r.randint(3, 9)
            sy = _r.choice(SKIDS)
            for _ in range(n):
                births.append(dict(tb=t_ + _r.uniform(0, 0.012), y0=sy + _r.uniform(-0.15, 0.15), x0=_r.uniform(-0.1, 0.1),
                                   vy=V*_r.uniform(0.55, 0.85), vx=_r.uniform(-7.0, 7.0), vz=_r.uniform(0.3, 3.2), life=_r.uniform(0.22, 0.55),
                                   bright=_r.uniform(0.5, 1.3)))
    t_ += 1/240
births.sort(key=lambda b: b["tb"])
for k, b in enumerate(births): b["slot"] = k % POOL
SLOTS = [[] for _ in range(POOL)]
for b in births: SLOTS[b["slot"]].append(b)

def car_y(t):
    # each shot gets its own stretch of the straight; car runs at constant speed
    return V*t
def car_state(t):
    y = car_y(t); bm = bump(t)
    heave = -0.022*bm + 0.004*math.sin(t*37) + 0.003*noise.noise(Vector((t*9, 0, 0)))
    return y, heave
def spark_pos(b, t):
    """world position of spark b at time t (assumes tb <= t <= tb+life)"""
    yc = car_y(b["tb"]) + b["y0"]
    dt = t - b["tb"]
    x = b["x0"] + b["vx"]*dt
    y = yc + b["vy"]*dt
    z = 0.02 + b["vz"]*dt - 4.9*dt*dt
    if z < 0.01:   # bounce once, flatter
        tb2 = 2*b["vz"]/9.8; dd = dt - tb2
        z = 0.01 + max(0.0, b["vz"]*0.35*dd - 4.9*dd*dd)
    return Vector((x, y, z))

# ------------------------------------------------------------------ sky + sun (sunset, low behind the far end of the straight)
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "-20")); SUNEL = float(os.environ.get("SUNEL", "2.0"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 0; sky.aerosol_density = 2.2; sky.sun_intensity = 0.5
bg.inputs[1].default_value = 0.28
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 2.6; sun_d.color = (1.0, 0.58, 0.32); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(180 - SUNROT)))
# soft fill so the dark car isn't a silhouette
fill_d = bpy.data.lights.new("fill", 'AREA'); fill_d.energy = 0; fill_d.size = 10
fill = bpy.data.objects.new("fill", fill_d); coll.objects.link(fill); fill.visible_camera = False

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 20000; cam_d.clip_start = 0.05
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=1.6):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=1.6):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

def pose(t):
    y, hv = car_state(t)
    CAR.location = (0.6, y, 0); BODY.location = (0, 0, hv); BODY.rotation_euler = (0.004*bump(t), 0, 0)
    for w in WHEELS: w.rotation_euler = (-(y/0.36), 0, 0)
    vib = 0.006*math.sin(t*61) + 0.004*math.sin(t*43)
    if SHOT == "A":
        # camera car ahead, looking back at the nose (sun behind the camera lights the car)
        k = ease(t/8.2); cam_d.lens = lerp(38, 48, k)
        aim((0.6 + lerp(3.4, 2.2, k), y + lerp(13.0, 10.5, k), lerp(2.3, 1.7, k) + vib), (0.6, y - 2.2, 0.2), t, math.radians(0.2), 2.5)
    elif SHOT == "B":
        # low, chasing from behind - sparks fly at the lens
        k = ease((t - 8.2)/7.6); cam_d.lens = lerp(30, 34, k)
        off = lerp(-7.5, -6.2, k)
        aim((0.6 + lerp(-1.3, -0.7, k), y + off, 0.55 + vib), (0.6, y + 2.0, 0.3), t, math.radians(0.25), 3.0)
    elif SHOT == "C":
        # side tracking at road level, looking at the floor edge
        k = ease((t - 15.8)/8.0); cam_d.lens = lerp(40, 46, k)
        aim((0.6 - 5.6, y + lerp(1.8, -0.8, k), 0.6 + vib), (0.6, y + lerp(-0.3, -0.9, k), 0.12), t, math.radians(0.25), 3.0)
    else:
        # high shot from behind: car runs away into the sunset
        k = ease((t - 23.8)/7.8); cam_d.lens = lerp(70, 80, k)
        aim((lerp(-4, -3, k), y - lerp(26, 34, k), lerp(7.5, 6.0, k)), (0.6, y + 6, 0.2), t, math.radians(0.05))
    # fill light follows the car (sky bounce on the dark bodywork)
    fill.location = (cam.location.x*0.5 + 0.3, y, 6.0)
    fill.rotation_euler = (Vector((0.6, y, 0.4)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
    fill_d.energy = 0

def place_sparks(t):
    """for frame time t: pick per slot the birth alive within [t-SHUT, t+SHUT], position at clamp(t)."""
    for j, o in enumerate(SPK):
        cand = None
        for b in SLOTS[j]:
            if b["tb"] <= t + 0.02 and b["tb"] + b["life"] >= t - 0.02: cand = b; break
            if b["tb"] > t + 0.02: break
        if cand is None:
            o.location = (0, -2000, -50); o.scale = (0.001, 0.001, 0.001); continue
        tt = min(max(t, cand["tb"]), cand["tb"] + cand["life"])
        o.location = spark_pos(cand, tt)
        alive = cand["tb"] <= t <= cand["tb"] + cand["life"]
        fade = 1 - ((t - cand["tb"])/cand["life"])**2 if alive else 0.0
        s = max(0.001, cand["bright"]*fade)
        o.scale = (s, s, s)

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.render.fps = FPS
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("EXPO", "0.0"))

ANIM = [CAR, BODY, cam, fill] + WHEELS + SPK
def screen(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return (v.x*RES[0], (1-v.y)*RES[1], v.z)
def shot_for(t):
    for k, (a, b) in SHOTS.items():
        if a <= t < b: return k
    return "D"
def setup_at(t):
    pose(t); place_sparks(t)
def setup(i):
    """keyframe i-0.25, i, i+0.25 (motion blur window) with the shot of frame i, then go to frame i"""
    global SHOT
    SHOT = shot_for(i/FPS)
    for o in ANIM: o.animation_data_clear()
    for df in (-0.25, 0.0, 0.25):
        f = i + df; setup_at(f/FPS)
        for o in ANIM:
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
            if o in SPK: o.keyframe_insert("scale", frame=f)
        cam_d.keyframe_insert("lens", frame=f)
    sc.frame_set(i); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(int(round(t*FPS))); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    sc.render.use_motion_blur = False
    for i in range(0, int(END*FPS)):
        t = i/FPS
        SHOT = shot_for(t); setup_at(t); bpy.context.view_layer.update()
        y = car_y(t)
        meta[i] = {"under": screen((0.6, y - 0.6, 0.05)), "car": screen((0.6, y, 0.5)), "front": screen((0.6, y + 2.6, 0.2)),
                   "back": screen((0.6, y - 2.2, 0.2)), "spark": screen((0.6, y - 5.0, 0.05))}
    json.dump(meta, open(f"{OUT}/meta.json", "w"))
else:
    import time as _tm
    os.makedirs(f"{OUT}/frames", exist_ok=True)
    step = int(os.environ.get("STEP", "2"))
    i0 = int(os.environ.get("IFROM", "0")); i1 = int(os.environ.get("ITO", int(END*FPS)))
    for i in range(i0, i1, step):
        out = f"{OUT}/frames/f{i:04d}.png"
        if os.path.exists(out): continue
        _t0 = _tm.time(); setup(i)
        sc.render.filepath = out; bpy.ops.render.render(write_still=True)
        print(f"TIMING f{i} {_tm.time()-_t0:.1f}s", flush=True)

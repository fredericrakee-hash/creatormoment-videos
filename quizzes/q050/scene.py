import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #50 - why manhole covers are round: a city street at golden hour, a bus rolls over a cast-iron lid
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 10.4), "B": (10.4, 18.8), "C": (18.8, 26.4), "D": (26.4, 31.8)}
END = SHOTS["D"][1]
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(50)

def principled(name, color, rough=0.5, metal=0.0, coat=0.0, emit=None, estr=0.0):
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
def bx(name, loc, size, mat, parent=None, bev=0.0, seg=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts); bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    if bev > 0: bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=bev, segments=seg, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = obj(name, me, mat, bev > 0)
    if parent: o.parent = parent
    return o
def cyl(name, loc, r, depth, mat, rot=(0, 0, 0), verts=32, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o

# ------------------------------------------------------------------ street: road along +y, x = 0 centre line
RW = 7.0          # half road width
SW = 4.5          # sidewalk width
Y0, Y1 = -60.0, 900.0
def asphalt():
    m = bpy.data.materials.new("asphalt"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.35; n1.inputs["Detail"].default_value = 8
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 160; n2.inputs["Detail"].default_value = 4
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 90
    for n_ in (n1, n2, vo): nt.links.new(tc.outputs["Object"], n_.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.025, 0.025, 0.027, 1); rp.color_ramp.elements[1].color = (0.075, 0.072, 0.07, 1)
    nt.links.new(n1.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.45; rr.inputs[4].default_value = 0.85
    nt.links.new(n1.outputs["Fac"], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.004
    nt.links.new(vo.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
M_ASP = asphalt()
bx("road", (0, (Y0 + Y1)/2, -0.1), (2*RW, Y1 - Y0, 0.2), M_ASP)
M_SIDE = principled("sidewalk", (0.32, 0.31, 0.29), 0.8)
_ns = M_SIDE.node_tree; _b = _ns.nodes["Principled BSDF"]
_tc = _ns.nodes.new("ShaderNodeTexCoord"); _br = _ns.nodes.new("ShaderNodeTexBrick"); _br.inputs["Scale"].default_value = 0.6
_br.inputs["Color1"].default_value = (0.33, 0.32, 0.30, 1); _br.inputs["Color2"].default_value = (0.28, 0.27, 0.26, 1); _br.inputs["Mortar"].default_value = (0.12, 0.12, 0.12, 1)
_br.inputs["Mortar Size"].default_value = 0.01; _br.offset = 0.0; _br.squash = 1.0
_ns.links.new(_tc.outputs["Object"], _br.inputs["Vector"]); _ns.links.new(_br.outputs["Color"], _b.inputs["Base Color"])
M_CURB = principled("curb", (0.4, 0.39, 0.37), 0.7)
for s in (-1, 1):
    bx(f"walk{s}", (s*(RW + SW/2), (Y0 + Y1)/2, 0.0), (SW, Y1 - Y0, 0.3), M_SIDE)
    bx(f"curb{s}", (s*(RW + 0.12), (Y0 + Y1)/2, 0.02), (0.24, Y1 - Y0, 0.3), M_CURB)
# markings: double yellow centre line, dashed white lane lines
M_YEL = principled("yellow", (0.75, 0.5, 0.04), 0.6)
M_WHT = principled("white", (0.8, 0.8, 0.78), 0.6)
for dx in (-0.12, 0.12): bx("cl", (dx, (Y0 + Y1)/2, 0.002), (0.1, Y1 - Y0, 0.01), M_YEL)
y = Y0
while y < Y1:
    for s in (-1, 1): bx("dash", (s*3.5, y, 0.002), (0.12, 3.0, 0.01), M_WHT)
    y += 9.0
# crosswalk
for k in range(10): bx("zebra", (-RW + 0.7 + k*1.4, 3.0, 0.002), (0.7, 3.2, 0.01), M_WHT)

# ------------------------------------------------------------------ manhole covers (cast iron with a raised pattern)
def iron_mat():
    m = bpy.data.materials.new("iron"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = 0.75
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    def mth(op, a, b_=None, v=None):
        n_ = nt.nodes.new("ShaderNodeMath"); n_.operation = op
        nt.links.new(a, n_.inputs[0])
        if v is not None and not isinstance(v, (int, float)): b_, v = v, None
        if b_ is not None: nt.links.new(b_, n_.inputs[1])
        elif v is not None: n_.inputs[1].default_value = v
        return n_.outputs[0]
    x, y = sep.outputs["X"], sep.outputs["Y"]
    r = mth('SQRT', mth('ADD', mth('MULTIPLY', x, x), mth('MULTIPLY', y, y)))
    # concentric raised rings near the rim
    rings = mth('GREATER_THAN', mth('SINE', mth('MULTIPLY', r, v=160.0)), v=0.35)
    rimband = mth('MULTIPLY', rings, mth('GREATER_THAN', r, v=0.25))
    # diamond grid in the middle
    gx = mth('ABSOLUTE', mth('SUBTRACT', mth('FRACT', mth('MULTIPLY', mth('ADD', x, y), v=14.0)), v=0.5))
    gy = mth('ABSOLUTE', mth('SUBTRACT', mth('FRACT', mth('MULTIPLY', mth('SUBTRACT', x, y), v=14.0)), v=0.5))
    grid = mth('GREATER_THAN', mth('MINIMUM', gx, gy), v=0.13)
    centre = mth('MULTIPLY', grid, mth('LESS_THAN', r, v=0.21))
    band = mth('MULTIPLY', mth('GREATER_THAN', r, v=0.215), mth('LESS_THAN', r, v=0.245))
    h = mth('MAXIMUM', mth('MAXIMUM', rimband, centre), band)
    # colour: polished raised tops, rusty dark grooves
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 30; nz.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rust = nt.nodes.new("ShaderNodeValToRGB"); rust.color_ramp.elements[0].color = (0.035, 0.03, 0.028, 1); rust.color_ramp.elements[1].color = (0.16, 0.07, 0.03, 1)
    nt.links.new(nz.outputs["Fac"], rust.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; nt.links.new(h, mx.inputs["Factor"])
    nt.links.new(rust.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (0.30, 0.29, 0.28, 1)
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.75; rr.inputs[4].default_value = 0.28
    nt.links.new(h, rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.006
    nt.links.new(h, bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
M_IRON = iron_mat()
M_FRAME = principled("frame", (0.06, 0.055, 0.05), 0.55, 0.7)
M_VOID = principled("void", (0, 0, 0), 1.0)
RC = 0.33
COVERS = []
def manhole(x, y):
    fr = cyl("frame", (x, y, -0.005), RC + 0.09, 0.02, M_FRAME, verts=64)
    gap = cyl("gap", (x, y, -0.006), RC + 0.012, 0.024, M_VOID, verts=64)
    lid = cyl("lid", (x, y, 0.004), RC, 0.02, M_IRON, verts=96)
    COVERS.append(lid); return lid
CX, CY = 4.0, 20.0
LID = manhole(CX, CY)
for (x, y) in ((-3.0, 46.0), (3.2, 78.0), (-2.6, 112.0), (3.6, 150.0), (-3.4, 190.0)): manhole(x, y)

# ------------------------------------------------------------------ buildings (brick and stone with window grids)
def facade(name, base, glow):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    def mth(op, a, v=None, b_=None):
        n_ = nt.nodes.new("ShaderNodeMath"); n_.operation = op; nt.links.new(a, n_.inputs[0])
        if v is not None and not isinstance(v, (int, float)): b_, v = v, None
        if b_ is not None: nt.links.new(b_, n_.inputs[1])
        elif v is not None: n_.inputs[1].default_value = v
        return n_.outputs[0]
    u = mth('ADD', sep.outputs["X"], b_=sep.outputs["Y"])
    wx = mth('FRACT', mth('MULTIPLY', u, v=1/3.2)); wz = mth('FRACT', mth('MULTIPLY', sep.outputs["Z"], v=1/3.6))
    win = mth('MULTIPLY', mth('MULTIPLY', mth('GREATER_THAN', wx, v=0.25), mth('LESS_THAN', wx, v=0.75)),
              mth('MULTIPLY', mth('GREATER_THAN', wz, v=0.3), mth('LESS_THAN', wz, v=0.82)))
    win = mth('MULTIPLY', win, mth('GREATER_THAN', sep.outputs["Z"], v=4.0))
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    wall = nt.nodes.new("ShaderNodeValToRGB"); wall.color_ramp.elements[0].color = (base[0]*0.6, base[1]*0.6, base[2]*0.6, 1); wall.color_ramp.elements[1].color = (*base, 1)
    nt.links.new(nz.outputs["Fac"], wall.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; nt.links.new(win, mx.inputs["Factor"])
    nt.links.new(wall.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (0.01, 0.012, 0.016, 1)
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.85; rr.inputs[4].default_value = 0.08
    nt.links.new(win, rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    # a few windows glow warm
    cell = nt.nodes.new("ShaderNodeTexWhiteNoise"); cell.noise_dimensions = '3D'
    fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = 'FLOOR'
    sc_ = nt.nodes.new("ShaderNodeVectorMath"); sc_.operation = 'MULTIPLY'; sc_.inputs[1].default_value = (1/3.2, 1/3.2, 1/3.6)
    nt.links.new(tc.outputs["Object"], sc_.inputs[0]); nt.links.new(sc_.outputs[0], fl.inputs[0]); nt.links.new(fl.outputs[0], cell.inputs["Vector"])
    lit = mth('MULTIPLY', win, b_=mth('GREATER_THAN', cell.outputs["Value"], v=1 - glow))
    b.inputs["Emission Color"].default_value = (1.0, 0.62, 0.3, 1)
    es = mth('MULTIPLY', lit, v=3.0); nt.links.new(es, b.inputs["Emission Strength"])
    return m
FAC = [facade("brick1", (0.30, 0.12, 0.07), 0.12), facade("brick2", (0.36, 0.2, 0.12), 0.1), facade("stone", (0.45, 0.4, 0.33), 0.08), facade("dark", (0.16, 0.15, 0.15), 0.15)]
for s in (-1, 1):
    y = Y0
    while y < Y1:
        L = rnd.uniform(16, 34); h = rnd.choice([rnd.uniform(14, 30), rnd.uniform(30, 70)])
        if y > 300: h = rnd.uniform(25, 120)
        o = bx("bld", (s*(RW + SW + 12), y + L/2, h/2), (24, L - 0.4, h), rnd.choice(FAC))
        # cornice
        bx("corn", (s*(RW + SW + 0.3), y + L/2, h - 0.3), (0.7, L - 0.4, 0.6), M_CURB)
        y += L
# shopfront awnings + street lamps + traffic lights
M_POLE = principled("pole", (0.03, 0.035, 0.035), 0.5, 0.6)
M_LAMP = principled("lamp", (1, 1, 1), emit=(1.0, 0.75, 0.45), estr=6)
for s in (-1, 1):
    for k in range(-1, 30):
        yy = k*30 + (8 if s > 0 else 23)
        cyl("lp", (s*(RW + 0.6), yy, 4.0), 0.09, 8.0, M_POLE, verts=12)
        bx("la", (s*(RW - 0.4), yy, 7.9), (2.2, 0.12, 0.12), M_POLE)
        bx("lh", (s*(RW - 1.4), yy, 7.8), (0.7, 0.3, 0.15), M_LAMP)
for s in (-1, 1):
    cyl("tl", (s*(RW + 0.7), 1.0, 2.8), 0.1, 5.6, M_POLE, verts=12)
    bx("tlb", (s*(RW + 0.7), 1.0, 5.2), (0.35, 0.35, 1.0), M_POLE)

# ------------------------------------------------------------------ parked cars (simple, mostly seen against the light)
CARCOL = [(0.02, 0.02, 0.025), (0.35, 0.36, 0.38), (0.15, 0.02, 0.02), (0.6, 0.6, 0.6), (0.03, 0.05, 0.1), (0.75, 0.55, 0.05)]
M_TIRE = principled("tire", (0.015, 0.015, 0.015), 0.8)
M_RIM = principled("rim", (0.5, 0.5, 0.52), 0.3, 0.9)
M_GL = principled("glass", (0.01, 0.012, 0.015), 0.05, coat=1.0)
def car(x, y, col, rot=0.0):
    root = bpy.data.objects.new("car", None); coll.objects.link(root); root.location = (x, y, 0); root.rotation_euler = (0, 0, rot)
    m = principled("paint", col, 0.25, 0.4, coat=0.8)
    bx("cb", (0, 0, 0.72), (1.8, 4.6, 0.75), m, root, 0.25, 3)
    bx("ct", (0, -0.3, 1.3), (1.6, 2.4, 0.6), M_GL, root, 0.22, 3)
    for sx in (-0.82, 0.82):
        for sy in (-1.45, 1.45):
            cyl("t", (sx, sy, 0.33), 0.33, 0.22, M_TIRE, rot=(0, math.pi/2, 0), verts=20, parent=root)
    return root
for s in (-1, 1):
    y = -10.0 if s > 0 else 2.0
    while y < 320:
        if not (s > 0 and 12 < y < 30): car(s*(RW - 1.2), y, rnd.choice(CARCOL))
        y += rnd.uniform(5.6, 8.5) + (14 if rnd.random() < 0.15 else 0)

# ------------------------------------------------------------------ the city bus that rolls over the lid
BUS = bpy.data.objects.new("bus", None); coll.objects.link(BUS)
M_BUS = principled("buswhite", (0.78, 0.79, 0.8), 0.3, 0.1, coat=0.6)
M_BLUE = principled("busblue", (0.03, 0.12, 0.42), 0.3, 0.1, coat=0.6)
bx("bb", (0, 0, 1.75), (2.55, 12.0, 2.9), M_BUS, BUS, 0.18, 3)
bx("bstripe", (0, 0, 0.75), (2.57, 11.9, 0.35), M_BLUE, BUS)
for s in (-1, 1): bx("bw", (s*1.28, 0.3, 2.2), (0.04, 10.6, 1.2), M_GL, BUS)
bx("bwf", (0, 6.0, 2.1), (2.3, 0.04, 1.6), M_GL, BUS)
BUS_WHEELS = []
for wy in (3.9, -3.2):
    for sx in (-1.0, 1.0):
        t_ = cyl("bt", (sx*1.0, wy, 0.5), 0.5, 0.32, M_TIRE, rot=(0, math.pi/2, 0), verts=32, parent=BUS)
        rm = cyl("br", (sx*1.17, wy, 0.5), 0.3, 0.02, M_RIM, rot=(0, math.pi/2, 0), verts=24, parent=BUS)
        BUS_WHEELS.append((t_, rm, sx, wy))
bx("bunder", (0, 0, 0.55), (2.2, 11.0, 0.5), M_POLE, BUS)
for s_ in (-1, 1):
    yy = -4.8
    while yy < 5.6:
        bx("pillar", (s_*1.29, yy, 2.2), (0.05, 0.12, 1.25), M_BUS, BUS); yy += 1.45
    for wy in (3.9, -3.2):
        cyl("arch", (s_*1.25, wy, 0.55), 0.68, 0.06, M_POLE, rot=(0, math.pi/2, 0), verts=32, parent=BUS)
    bx("door", (s_*1.29, 4.9, 1.6), (0.05, 1.1, 2.3), M_GL, BUS)
    bx("roofac", (0, -1.0, 3.3), (1.8, 3.0, 0.35), M_BUS, BUS, 0.1)
M_RED = principled("tail", (0.5, 0.02, 0.01), 0.3, emit=(1.0, 0.05, 0.02), estr=4)
M_HEAD = principled("head", (1, 1, 1), 0.3, emit=(1.0, 0.9, 0.75), estr=8)
for s_ in (-1, 1):
    bx("tail", (s_*1.05, -6.02, 1.1), (0.3, 0.06, 0.5), M_RED, BUS)
    bx("headl", (s_*0.95, 6.02, 0.95), (0.35, 0.06, 0.18), M_HEAD, BUS)
bx("rearwin", (0, -6.02, 2.3), (2.1, 0.05, 1.0), M_GL, BUS)
bx("bump", (0, -6.05, 0.6), (2.5, 0.12, 0.3), M_POLE, BUS)
bx("bumpf", (0, 6.05, 0.6), (2.5, 0.12, 0.3), M_POLE, BUS)
bx("sign", (0, 6.02, 2.95), (1.9, 0.06, 0.3), principled("sign", (0.1, 0.1, 0.1), 0.4, emit=(1.0, 0.65, 0.1), estr=3), BUS)
BUS_X = CX - 1.03          # its right-hand wheels run straight over the lid
BV = 8.5                   # m/s
T_HIT = 13.9               # front right wheel on the lid
def bus_y(t): return CY - 3.9 + BV*(t - T_HIT)
def place_bus(t):
    yb = bus_y(t)
    if t < 10.4 or t > 18.8: BUS.location = (100, 0, -50); return
    BUS.location = (BUS_X, yb, 0.0)
    for (tw, rm, sx, wy) in BUS_WHEELS:
        ang = (yb/0.5)
        tw.rotation_euler = (ang, math.pi/2, 0); rm.rotation_euler = (ang, math.pi/2, 0)
def place_lid(t):
    z = 0.004; rx = ry = 0.0
    if 10.4 <= t <= 18.8:
        for wy in (3.9, -3.2):
            dy = bus_y(t) + wy - CY
            if abs(dy) < 0.45:
                w = 1 - abs(dy)/0.45
                z = 0.004 - 0.004*w + 0.003*math.sin(t*90)*w; rx = math.radians(0.8)*math.sin(t*70)*w; ry = math.radians(0.5)*math.sin(t*55)*w
            elif 0.45 <= abs(dy) < 1.4:          # ring-down after the wheel leaves
                w = (1.4 - abs(dy))/0.95*0.4
                z = 0.004 + 0.002*math.sin(t*80)*w; rx = math.radians(0.5)*math.sin(t*65)*w
    LID.location.z = z; LID.rotation_euler = (rx, ry, 0)

# ------------------------------------------------------------------ sky + sun straight down the street (golden hour)
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "0.6")); SUNEL = float(os.environ.get("SUNEL", "4.5"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 50; sky.aerosol_density = 3.0; sky.sun_intensity = 0.5
bg.inputs[1].default_value = 0.3
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 5.0; sun_d.color = (1.0, 0.66, 0.4); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(SUNROT + 90)))

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 5000; cam_d.clip_start = 0.02
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=1.6):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, fstop=None, fdist=None, rate=1.6):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e
    if fstop:
        cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = fstop
        cam_d.dof.focus_distance = fdist or (Vector(tgt) - Vector(loc)).length
    else: cam_d.dof.use_dof = False

LIDP = Vector((CX, CY, 0.01))
def pose(t):
    place_bus(t); place_lid(t)
    if SHOT == "A":
        # low, down the street into the sun, the lid in the foreground
        k = ease(t/10.4); cam_d.lens = lerp(24, 30, k)
        c = Vector((CX + lerp(0.6, 0.45, k), CY - lerp(3.2, 2.4, k), lerp(0.55, 0.42, k)))
        aim(c, LIDP + Vector((-0.3, 6.0, 0.9)), t, math.radians(0.08), fstop=4.0, fdist=(c - LIDP).length)
    elif SHOT == "B":
        # from the kerb, at wheel height: the bus rolls right over the lid
        k = ease((t - 10.4)/8.4); cam_d.lens = lerp(28, 30, k)
        c = Vector((RW - 0.4, CY - lerp(2.8, 2.4, k), 1.25))
        aim(c, LIDP + Vector((-0.5, 0.9, 0.35)), t, math.radians(0.12), fstop=5.6, fdist=(c - LIDP).length)
    elif SHOT == "C":
        # drone straight above the street, rising: round lids, one after another
        k = ease((t - 18.8)/7.6); cam_d.lens = lerp(30, 30, k)
        c = Vector((0.6, lerp(34, 50, k), lerp(17, 40, k)))
        aim(c, (0.3, lerp(50, 80, k), 0), t, math.radians(0.03))
    else:
        # slow orbit close to the lid
        k = ease((t - 26.4)/5.4); cam_d.lens = 45
        a = math.radians(lerp(-120, -70, k)); r_ = lerp(1.8, 1.5, k)
        c = LIDP + Vector((r_*math.cos(a), r_*math.sin(a), lerp(1.15, 0.95, k)))
        aim(c, LIDP + Vector((0, 0.05, 0)), t, math.radians(0.05), fstop=3.2)

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.2"))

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
        t = i/FPS; setup(t)
        meta[i] = {"lid": screen(LIDP), "covers": [screen(o.location) for o in COVERS], "bus": screen(BUS.location + Vector((1.0, 3.9, 0.5)))}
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

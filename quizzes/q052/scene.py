import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #52 - lift axle: a semi-trailer drives with its first axle raised off the road, then lowers it
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix, noise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 7.2), "B": (7.2, 13.2), "C": (13.2, 19.6), "D": (19.6, 31.0), "E": (31.0, 35.8)}
END = SHOTS["E"][1]
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)
def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(52)

HAZE = (1.0, 0.72, 0.50)
def add_haze(m, dist=1800.0, amt=0.85, col=HAZE, strength=0.5):
    nt = m.node_tree; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    src = out.inputs["Surface"].links[0].from_socket
    cd = nt.nodes.new("ShaderNodeCameraData")
    mth = nt.nodes.new("ShaderNodeMath"); mth.operation = 'DIVIDE'; mth.inputs[1].default_value = -dist
    nt.links.new(cd.outputs["View Distance"], mth.inputs[0])
    ex = nt.nodes.new("ShaderNodeMath"); ex.operation = 'EXPONENT'; nt.links.new(mth.outputs[0], ex.inputs[0])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(ex.outputs[0], inv.inputs[1])
    sc_ = nt.nodes.new("ShaderNodeMath"); sc_.operation = 'MULTIPLY'; sc_.inputs[1].default_value = amt; nt.links.new(inv.outputs[0], sc_.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(sc_.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m

def principled(name, color, rough=0.5, metal=0.0, coat=0.0, haze=True, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1); b.inputs["Emission Strength"].default_value = emit[1]
    return add_haze(m) if haze else m
def mesh_obj(name, bm, mat, smooth=True, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def box(name, x0, x1, y0, y1, z0, z1, mat, parent=None, bev=0.04, seg=2):
    bm = bmesh.new(); g = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1-x0, y1-y0, z1-z0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), verts=bm.verts)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=bev, segments=seg, affect='EDGES', profile=0.5)
    o = mesh_obj(name, bm, mat, smooth=bev > 0, parent=parent)
    return o
def cyl(name, loc, r, depth, axis, mat, parent=None, verts=24):
    rot = {"x": (0, math.pi/2, 0), "y": (math.pi/2, 0, 0), "z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o

# ------------------------------------------------------------------ terrain: farmland, road along +x at y=0
def terrain(x, y):
    d = abs(y)
    n1 = noise.fractal(Vector((x/260, y/260, 0.3)), 0.6, 2.0, 5)
    h = -0.08 + clamp((d - 9)/40)*(4.0*n1 + 0.01*(d - 9))
    far = clamp((d - 500)/600)
    h += far*(180*max(0.0, noise.fractal(Vector((x/900, y/900, 1.1)), 0.55, 2.0, 5) + 0.3))
    if d < 6.5: h = -0.05
    return h
def axis(a, b, da, ia, ib, db):
    out = []; v = a
    while v < b:
        out.append(v); v += da if (v < ia or v > ib) else db
    return out
XS = axis(-2500, 3500, 40.0, -300, 1300, 4.0)
YS = axis(-2600, 2600, 40.0, -160, 160, 2.0)
bm = bmesh.new(); vs = []
for y in YS: vs.append([bm.verts.new((x, y, terrain(x, y))) for x in XS])
for j in range(len(YS) - 1):
    for i in range(len(XS) - 1):
        bm.faces.new([vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]])
def ground_mat():
    m = bpy.data.materials.new("ground"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.92; b.inputs["Specular IOR Level"].default_value = 0.2
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.012; nz.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.05, 0.075, 0.02, 1); cr.color_ramp.elements[1].color = (0.22, 0.17, 0.06, 1)
    cr.color_ramp.elements[0].position = 0.4; cr.color_ramp.elements[1].position = 0.62
    nt.links.new(nz.outputs["Fac"], cr.inputs[0])
    # field stripes (harvested rows)
    w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 0.08; w.inputs["Distortion"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.25
    nt.links.new(cr.outputs[0], mx.inputs[6]); nt.links.new(w.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 4.0; nz2.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
    nt.links.new(nz2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return add_haze(m)
mesh_obj("terrain", bm, ground_mat())

def asphalt():
    m = bpy.data.materials.new("asphalt"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.72
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.4; nz.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.035, 0.035, 0.037, 1); cr.color_ramp.elements[1].color = (0.08, 0.077, 0.074, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 140; nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.004
    nt.links.new(vo.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return add_haze(m)
M_ASPH = asphalt()
M_WLINE = principled("wline", (0.75, 0.75, 0.72), 0.6)
def quad(name, x0, x1, y0, y1, z, mat):
    bm = bmesh.new(); bm.faces.new([bm.verts.new(v) for v in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))])
    return mesh_obj(name, bm, mat, smooth=False)
quad("road", -2500, 3500, -4.2, 4.2, 0.0, M_ASPH)
M_SHOULDER = principled("shoulder", (0.12, 0.10, 0.08), 0.95)
for s in (-1, 1): quad("sh", -2500, 3500, min(s*4.2, s*5.6), max(s*4.2, s*5.6), -0.02, M_SHOULDER)
for s in (-1, 1): quad("edge", -1000, 2500, min(s*3.85, s*3.7), max(s*3.85, s*3.7), 0.006, M_WLINE)
x = -1000.0
while x < 2500:
    quad("cl", x, x + 3.0, -0.07, 0.07, 0.006, M_WLINE); x += 12.0
# delineator posts + a few road signs
M_POST = principled("post", (0.8, 0.8, 0.78), 0.5)
M_REFL = principled("refl", (0.8, 0.3, 0.05), 0.3, emit=((1.0, 0.4, 0.05), 0.5))
for k in range(-20, 120):
    for s in (-1, 1):
        x = k*50.0 + (25 if s > 0 else 0)
        box("dp", x - 0.06, x + 0.06, s*6.2 - 0.06, s*6.2 + 0.06, 0, 1.0, M_POST, bev=0)
        box("dr", x - 0.065, x + 0.065, s*6.2 - 0.065, s*6.2 + 0.065, 0.78, 0.9, M_REFL, bev=0)
# trees: rows of round deciduous trees + conifer clumps
M_LEAF = principled("leaf", (0.035, 0.05, 0.015), 0.85)
M_LEAF2 = principled("leaf2", (0.06, 0.06, 0.02), 0.85)
M_BARK = principled("bark", (0.06, 0.045, 0.035), 0.9)
tree_me = []
for k in range(4):
    bm = bmesh.new()
    g_ = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in g_["verts"]:
        v.co *= 1 + 0.22*noise.noise(v.co*1.6 + Vector((k*2.7, 0, 0))); v.co.z = v.co.z*0.85 + 2.6
    me = bpy.data.meshes.new(f"tr{k}"); bm.to_mesh(me); bm.free(); me.materials.append(M_LEAF if k % 2 else M_LEAF2)
    for p in me.polygons: p.use_smooth = True
    tree_me.append(me)
bm = bmesh.new()
g_ = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.18, radius2=0.1, depth=2.4); bmesh.ops.translate(bm, verts=g_["verts"], vec=(0, 0, 1.2))
trunk_me = bpy.data.meshes.new("trunk"); bm.to_mesh(trunk_me); bm.free(); trunk_me.materials.append(M_BARK)
NT = int(os.environ.get("NTREES", "2600")); k = 0; tries = 0
while k < NT and tries < NT*10:
    tries += 1
    x = rnd.uniform(-700, 1900); y = rnd.uniform(-700, 700)
    if abs(y) < 16: continue
    row = abs((abs(y) % 120) - 60) < 5 or abs(y) < 40
    dens = (0.35 + 0.5*noise.noise(Vector((x/200, y/200, 1.7)))) + (0.5 if row else -0.2)
    if rnd.random() > dens: continue
    s = rnd.uniform(2.2, 4.0)
    z = terrain(x, y) - 0.2
    o = bpy.data.objects.new("t", tree_me[k % 4]); coll.objects.link(o); o.location = (x, y, z); o.scale = (s, s, s*rnd.uniform(0.9, 1.3)); o.rotation_euler.z = rnd.uniform(0, 6.28)
    if abs(y) < 80:
        o2 = bpy.data.objects.new("tk", trunk_me); coll.objects.link(o2); o2.location = (x, y, z); o2.scale = (s*0.6, s*0.6, s*0.6)
    k += 1
# a farm with a silo, far right
M_BARN = principled("barn", (0.25, 0.06, 0.04), 0.8)
M_SILO = principled("silo", (0.5, 0.5, 0.5), 0.4, 0.6)
box("barn", 420, 450, -260, -240, 0, 9, M_BARN, bev=0); box("roof", 419, 451, -261, -239, 9, 11, M_DARK if False else principled("roofm", (0.1, 0.1, 0.1), 0.6), bev=0)
cyl("silo", (460, -250, 9), 3.5, 18, "z", M_SILO)

# ------------------------------------------------------------------ truck (tractor from q019, trailer with a lift axle)
M_PAINT = principled("paint", (0.015, 0.05, 0.16), 0.25, 0.4, coat=1.0)
M_CHROME = principled("chrome", (0.85, 0.85, 0.86), 0.08, 1.0)
M_DARK = principled("dark", (0.025, 0.025, 0.027), 0.6, 0.2)
M_TIRE = principled("tire", (0.018, 0.018, 0.018), 0.85)
M_RIM = principled("rim", (0.7, 0.7, 0.72), 0.25, 1.0)
M_GLASS = principled("glass", (0.01, 0.012, 0.015), 0.04, 0.0, coat=1.0)
M_TRAIL = principled("trailer", (0.70, 0.70, 0.68), 0.4, 0.1)
M_HEAD = principled("headlamp", (1, 0.95, 0.85), 0.2, emit=((1.0, 0.92, 0.78), 25.0))
M_AMBER = principled("amber", (1, 0.5, 0.1), 0.3, emit=((1.0, 0.45, 0.08), 8.0))
M_RED = principled("redtape", (0.5, 0.02, 0.02), 0.4)
M_BAG = principled("airbag", (0.03, 0.03, 0.032), 0.55)
STEER, DRIVES = 4.6, (0.65, -0.65)
tractor = bpy.data.objects.new("tractor", None); coll.objects.link(tractor)
trailer = bpy.data.objects.new("trailer", None); coll.objects.link(trailer)
P = tractor
box("frame", -1.7, 5.6, -0.5, 0.5, 0.72, 1.05, M_DARK, P, 0.02)
box("bumper", 5.55, 5.85, -1.25, 1.25, 0.5, 0.95, M_CHROME, P, 0.06)
box("hood", 3.2, 5.6, -1.02, 1.02, 1.05, 2.15, M_PAINT, P, 0.18, 4)
box("grille", 5.5, 5.68, -0.55, 0.55, 1.0, 2.05, M_CHROME, P, 0.03)
for k in range(9):
    box(f"gs{k}", 5.66, 5.7, -0.5, 0.5, 1.08 + k*0.105, 1.12 + k*0.105, M_DARK, P, 0)
for s in (-1, 1):
    box(f"fender{s}", 3.55, 5.5, s*0.95 - 0.32, s*0.95 + 0.32, 0.95, 1.45, M_PAINT, P, 0.15, 3)
    box(f"head{s}", 5.5, 5.62, s*0.95 - 0.22, s*0.95 + 0.22, 1.25, 1.42, M_HEAD, P, 0.02)
    box(f"amb{s}", 5.45, 5.6, s*1.2 - 0.06, s*1.2 + 0.06, 1.5, 1.58, M_AMBER, P, 0.01)
    box(f"step{s}", 1.6, 3.1, s*1.2 - 0.1, s*1.2 + 0.1, 0.6, 0.72, M_CHROME, P, 0.02)
    cyl(f"tank{s}", (1.75, s*1.02, 0.95), 0.34, 1.7, "x", M_CHROME, P)
    cyl(f"stack{s}", (1.15, s*1.18, 2.55), 0.1, 3.0, "z", M_CHROME, P, 16)
    box(f"mirror{s}", 3.0, 3.12, s*1.55 - 0.1, s*1.55 + 0.1, 2.05, 2.65, M_DARK, P, 0.03)
    box(f"marm{s}", 3.0, 3.06, s*1.2, s*1.5, 2.3, 2.34, M_CHROME, P, 0)
    box(f"swin{s}", 2.0, 3.0, s*1.2 - 0.02, s*1.2 + 0.02, 2.15, 2.85, M_GLASS, P, 0)
box("cab", 1.3, 3.25, -1.2, 1.2, 1.0, 3.05, M_PAINT, P, 0.12, 3)
bm = bmesh.new()
for v in ((3.27, -1.08, 2.15), (3.27, 1.08, 2.15), (3.0, 1.05, 2.95), (3.0, -1.05, 2.95)): bm.verts.new(v)
bm.faces.new(bm.verts[:]); mesh_obj("wshield", bm, M_GLASS, smooth=False, parent=P)
box("sleeper", -0.9, 1.35, -1.2, 1.2, 1.05, 3.45, M_PAINT, P, 0.15, 3)
box("visor", 3.15, 3.45, -1.15, 1.15, 2.98, 3.05, M_DARK, P, 0.02)
box("fifth", -1.6, 0.2, -0.9, 0.9, 1.05, 1.18 + 0.25, M_DARK, P, 0.02)
for k, x in enumerate((0.9, 1.2, 1.5, 1.8, 2.1)):
    box(f"cabl{k}", x, x + 0.1, -0.06, 0.06, 3.05, 3.1, M_AMBER, P, 0)
WHEELS = []   # (empty, radius, is_lift)
def wheel(name, x, y, r, w, parent, lift=False):
    e = bpy.data.objects.new(name, None); coll.objects.link(e); e.parent = parent; e.location = (x, y, r)
    cyl(name + "t", (0, 0, 0), r, w, "y", M_TIRE, e, 32)
    cyl(name + "r", (0, (0.01 if y > 0 else -0.01), 0), r*0.58, w + 0.02, "y", M_RIM, e, 24)
    for k in range(6):
        a = k*math.pi/3
        cyl(name + f"n{k}", (r*0.3*math.cos(a), (w/2 + 0.02)*(1 if y > 0 else -1), r*0.3*math.sin(a)), 0.035, 0.04, "y", M_CHROME, e, 8)
    # a painted mark on the rim so you can see whether it turns
    box(name + "mk", -0.03, 0.03, (w/2 + 0.015)*(1 if y > 0 else -1) - 0.01, (w/2 + 0.015)*(1 if y > 0 else -1) + 0.01, r*0.36, r*0.56, M_RED, e, 0)
    WHEELS.append((e, r, lift))
    return e
R_W = 0.52
for s in (-1, 1):
    wheel(f"ws{s}", STEER, s*1.02, R_W, 0.32, P)
    for k, ax in enumerate(DRIVES): wheel(f"wd{k}{s}", ax, s*0.92, R_W, 0.6, P)
T = trailer
box("tbox", -15.2, 0.9, -1.3, 1.3, 1.3, 4.1, M_TRAIL, T, 0.05)
box("tbase", -15.2, 0.9, -1.27, 1.27, 1.12, 1.32, M_DARK, T, 0.02)
for k in range(32):
    x = -15.0 + k*0.5
    box(f"rib{k}", x, x + 0.05, -1.32, 1.32, 1.3, 4.1, M_TRAIL, T, 0)
for s in (-1, 1):
    box(f"tape{s}", -15.1, 0.8, s*1.31 - 0.01, s*1.31 + 0.01, 1.42, 1.5, M_RED, T, 0)
    box(f"leg{s}", -0.9, -0.75, s*0.9 - 0.06, s*0.9 + 0.06, 0.25, 1.12, M_DARK, T, 0.01)
box("tframe", -14.5, 0.0, -0.5, 0.5, 0.85, 1.12, M_DARK, T, 0.01)
box("bumpbar", -15.0, -14.8, -1.15, 1.15, 0.5, 0.65, M_DARK, T, 0.01)
for s in (-1, 1):
    box(f"tl{s}", -15.25, -15.2, s*1.05 - 0.1, s*1.05 + 0.1, 1.45, 1.6, principled(f"tlm{s}", (0.6, 0.02, 0.02), 0.3, emit=((1, 0.05, 0.02), 6.0)), T, 0)
AXL = (-10.6, -11.9, -13.2)     # first one is the lift axle
LIFT = 0.30
RAISE = 0.25
for o in list(T.children): o.location.z += RAISE
# fixed axles: beams + air bags + hangers
for ax in AXL[1:]:
    cyl(f"beam{ax}", (ax, 0, R_W), 0.07, 1.7, "y", M_DARK, T, 12)
    for s in (-1, 1):
        wheel(f"wt{ax}{s}", ax, s*0.92, R_W, 0.6, T)
        box(f"hang{ax}{s}", ax + 0.35, ax + 0.55, s*0.55 - 0.06, s*0.55 + 0.06, 0.6, 1.37, M_DARK, T, 0.01)
        cyl(f"bag{ax}{s}", (ax - 0.45, s*0.55, 1.0), 0.17, 0.4, "z", M_BAG, T, 20)
# lift axle: its own parent so it can be raised
LIFTP = bpy.data.objects.new("liftaxle", None); coll.objects.link(LIFTP); LIFTP.parent = T; LIFTP.location = (0, 0, 0)
cyl("lbeam", (AXL[0], 0, R_W), 0.07, 1.7, "y", M_DARK, LIFTP, 12)
LBAGS, LIFTBAGS = [], []
for s in (-1, 1):
    wheel(f"wl{s}", AXL[0], s*0.92, R_W, 0.6, LIFTP, lift=True)
    box(f"lhang{s}", AXL[0] - 0.75, AXL[0] - 0.55, s*0.55 - 0.06, s*0.55 + 0.06, 0.55, 1.37, M_DARK, T, 0.01)
    box(f"larm{s}", AXL[0] - 0.7, AXL[0] + 0.85, s*0.55 - 0.06, s*0.55 + 0.06, R_W - 0.07, R_W + 0.07, M_DARK, LIFTP, 0.01)
    box(f"lplate{s}", AXL[0] + 0.45, AXL[0] + 0.85, s*0.55 - 0.2, s*0.55 + 0.2, R_W + 0.07, R_W + 0.11, M_DARK, LIFTP, 0.01)
    b_ = cyl(f"lbag{s}", (AXL[0] + 0.65, s*0.55, 1.0), 0.19, 0.4, "z", M_BAG, T, 24); LBAGS.append(b_)
    lb = cyl(f"liftbag{s}", (AXL[0] - 0.25, s*0.22, 1.05), 0.14, 0.3, "z", M_BAG, T, 20); LIFTBAGS.append(lb)
_fl = bpy.data.lights.new("fill", 'POINT'); _fl.energy = float(os.environ.get("FILL", "90")); _fl.color = (1.0, 0.8, 0.6); _fl.shadow_soft_size = 0.8
_fo = bpy.data.objects.new("fill", _fl); coll.objects.link(_fo); _fo.parent = T; _fo.location = (AXL[0] + 1.8, -2.2, 0.5)
for s in (-1, 1):       # mud flaps behind the last axle
    box(f"flap{s}", -13.95, -13.9, s*0.92 - 0.32, s*0.92 + 0.32, 0.25, 1.1, M_DARK, T, 0)

# ------------------------------------------------------------------ motion
V = 14.0; X_START = 40.0
T_LOW0, T_LOW1 = 27.6, 28.8
def tx(t): return X_START + V*t
def lift_amt(t): return LIFT*(1 - ease((t - T_LOW0)/(T_LOW1 - T_LOW0)))
LANE = -1.85
def place_truck(t):
    x = tx(t); bob = 0.006*math.sin(t*7.3)
    tractor.location = (x, LANE, bob); tractor.rotation_euler = (0, 0, 0)
    trailer.location = (x + 0.3, LANE, bob*0.6); trailer.rotation_euler = (0, 0, 0)
    L = lift_amt(t); LIFTP.location.z = L
    for b_ in LBAGS:      # load bags: squashed while lifted
        bot = R_W + 0.11 + L; top = 1.1; h_ = top - bot
        b_.scale = (1 + 0.25*(1 - L/LIFT), 1 + 0.25*(1 - L/LIFT), h_/0.4); b_.location.z = (top + bot)/2
    for b_ in LIFTBAGS:   # lift bags: fat while lifted
        k = L/LIFT; b_.scale = (0.75 + 0.35*k, 0.75 + 0.35*k, 0.6 + 0.5*k)
    ang = (x - X_START)/R_W
    # lifted wheels stopped long ago; they start spinning when they touch the road
    t_touch = T_LOW1 - 0.25
    lang = 1.3 if t < t_touch else 1.3 + V*(t - t_touch)/R_W
    for e, r, lf in WHEELS: e.rotation_euler = (0, lang if lf else ang, 0)

# ------------------------------------------------------------------ sky + sun
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "-70")); SUNEL = float(os.environ.get("SUNEL", "5"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 0; sky.aerosol_density = 2.0; sky.sun_intensity = 0.5
bg.inputs[1].default_value = 0.3
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 4.0; sun_d.color = (1.0, 0.66, 0.42); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(SUNROT + 90)))

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 20000; cam_d.clip_start = 0.05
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
def liftwheel(t, s=-1):
    return Vector((tx(t) + 0.3 + AXL[0], LANE + s*0.92, R_W + lift_amt(t)))
def pose(t):
    place_truck(t)
    x = tx(t); LW = liftwheel(t)
    if SHOT == "A":
        # long lens from the field, panning with the truck
        k = ease(t/7.2); cam_d.lens = lerp(150, 60, ease(t/6.8))
        loc = Vector((X_START + 104, -9.0, 1.1))
        aim(loc, Vector((x - lerp(1.0, 7.0, k), LANE, lerp(2.2, 1.8, k))), t, math.radians(0.03))
    elif SHOT == "B":
        # tracking alongside the trailer: three axles, the first one raised
        k = ease((t - 7.2)/6.0); cam_d.lens = lerp(32, 36, k)
        loc = LW + Vector((lerp(2.6, 1.6, k), -lerp(6.8, 6.2, k), lerp(-0.25, -0.35, k)))
        tgt = LW + Vector((-1.3, 0.9, -0.05))
        aim(loc, tgt, t, math.radians(0.10), rate=2.2, fstop=5.6, fdist=(loc - LW).length)
    elif SHOT == "C":
        # low, just above the asphalt: daylight under the raised tyres
        k = ease((t - 13.2)/6.4); cam_d.lens = lerp(24, 27, k)
        loc = LW + Vector((lerp(3.2, 2.6, k), -lerp(2.0, 1.8, k), -lerp(0.32, 0.36, k)))
        tgt = LW + Vector((-1.6, 0.4, -0.35))
        aim(loc, tgt, t, math.radians(0.12), rate=2.6, fstop=4.0, fdist=(loc - LW).length)
    elif SHOT == "D":
        # the air bags above the lift axle; at the switch the wheels drop down
        k = ease((t - 19.6)/11.4); cam_d.lens = lerp(26, 30, k)
        loc = Vector((LW.x + lerp(2.7, 2.3, k), LANE - lerp(2.3, 2.0, k), 0.32))
        tgt = Vector((LW.x + 0.35, LANE - 0.5, 0.85))
        aim(loc, tgt, t, math.radians(0.10), rate=2.2, fstop=4.0, fdist=(loc - tgt).length)
    else:
        # drone behind, rising: the truck heads off towards the sunset
        k = ease((t - 31.0)/4.8); cam_d.lens = 35
        loc = Vector((x - lerp(30, 42, k), -lerp(16, 22, k), lerp(9, 22, k)))
        aim(loc, Vector((x + 2, LANE, 1.5)), t, math.radians(0.03))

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
    return "E"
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
        t = i/FPS; setup(t); x0 = tx(t) + 0.3
        meta[i] = {"lift": screen(liftwheel(t)), "ax2": screen((x0 + AXL[1], LANE - 0.92, R_W)), "ax3": screen((x0 + AXL[2], LANE - 0.92, R_W)),
                   "gap": screen((x0 + AXL[0], LANE - 0.92, lift_amt(t)*0.5)), "bag": screen((x0 + AXL[0] + 0.65, LANE - 0.55, 1.0)),
                   "truck": screen((tx(t) - 5, LANE, 4.4))}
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

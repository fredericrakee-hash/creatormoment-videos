import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #59 - main battle tank covered in explosive reactive armour (ERA) bricks, sunrise on a training ground.
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 5.6), "B": (5.6, 15.0), "C": (15.0, 24.5), "D": (24.5, 33.4)}
END = SHOTS["D"][1]
V = 4.5                                   # m/s
X0 = -40.0
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(59)

def principled(name, color, rough=0.5, metal=0.0, coat=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m
def noisy(name, c1, c2, scale=2.0, rough=0.8, metal=0.0, bump=0.3, coord="Object"):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs[coord], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (*c1, 1); rp.color_ramp.elements[1].color = (*c2, 1)
    rp.color_ramp.elements[0].position = 0.3; rp.color_ramp.elements[1].position = 0.7
    nt.links.new(nz.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m
def obj_from_bm(name, bm, mat=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    if mat:
        for m_ in (mat if isinstance(mat, list) else [mat]): o.data.materials.append(m_)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def box(name, size, loc, mat, parent=None, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size; o.data.materials.append(mat)
    if rot: o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def cyl(name, r, depth, loc, mat, rot=(0, 0, 0), parent=None, verts=32, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def prism(name, pts_xz, y0, y1, mat, parent=None, bevel=0.04):
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for (x, z) in pts_xz]; b_ = [bm.verts.new((x, y1, z)) for (x, z) in pts_xz]
    n = len(pts_xz)
    bm.faces.new(a); bm.faces.new(list(reversed(b_)))
    for i in range(n):
        bm.faces.new([a[i], a[(i+1) % n], b_[(i+1) % n], b_[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, mat, parent=parent)
    if bevel:
        bv = o.modifiers.new("bv", 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o

# ------------------------------------------------------------------ terrain (dusty training ground)
def low(x, y):
    return 1.6*math.sin(x*0.011 + 0.4)*math.cos(y*0.02)
def hgt(x, y):
    h = 0.30*math.sin(x*0.42 + 0.3) + 0.22*math.sin(x*0.23 + 1.7) + 0.10*math.sin(x*0.91 + 0.8)
    h *= 0.15 + 0.85*math.exp(-(y/5.0)**2)
    return h + low(x, y) + 0.04*math.sin(y*1.3+x*0.7)
M_DIRT = noisy("dirt", (0.16, 0.11, 0.065), (0.40, 0.31, 0.20), 0.6, 0.95, 0.0, 0.5)
nt = M_DIRT.node_tree; b = nt.nodes["Principled BSDF"]; old = b.inputs["Base Color"].links[0].from_socket
tc = nt.nodes.new("ShaderNodeTexCoord"); nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.06; nz2.inputs["Detail"].default_value = 6
nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
rp2 = nt.nodes.new("ShaderNodeValToRGB"); rp2.color_ramp.elements[0].position = 0.52; rp2.color_ramp.elements[1].position = 0.64
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'
nt.links.new(nz2.outputs["Fac"], rp2.inputs[0]); nt.links.new(rp2.outputs[0], mx.inputs["Factor"])
nt.links.new(old, mx.inputs[6]); mx.inputs[7].default_value = (0.13, 0.12, 0.045, 1)
nt.links.new(mx.outputs[2], b.inputs["Base Color"])
XA, XB = -120, 260
NX, NY = int((XB-XA)/0.6), 80
YA, YB = -70, 70
bm = bmesh.new(); grid = []
for i in range(NX+1):
    x = XA + (XB-XA)*i/NX; row = []
    for j in range(NY+1):
        y = YA + (YB-YA)*j/NY
        row.append(bm.verts.new((x, y, hgt(x, y))))
    grid.append(row)
for i in range(NX):
    for j in range(NY):
        bm.faces.new([grid[i][j], grid[i+1][j], grid[i+1][j+1], grid[i][j+1]])
ground = obj_from_bm("ground", bm, M_DIRT, smooth=True)
bpy.ops.mesh.primitive_plane_add(size=20000, location=(0, 0, -2.2)); bpy.context.object.data.materials.append(M_DIRT)
M_BUSH = noisy("bush", (0.05, 0.06, 0.02), (0.20, 0.17, 0.06), 1.5, 0.9, 0.0, 0.5)
for k in range(260):
    x = rnd.uniform(XA, XB); y = rnd.choice([-1, 1])*rnd.uniform(8, 70)
    if -34 < y < -14 and x < 20: continue
    if abs(y) < 14 and x > 150: continue
    s = rnd.uniform(0.4, 1.4)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(x, y, hgt(x, y) + s*0.2))
    o = bpy.context.object; o.name = f"bush{k}"; o.scale = (s*1.3, s*1.1, s*0.7); o.data.materials.append(M_BUSH)
for k in range(10):
    a = rnd.uniform(-1.2, 2.2); dist = rnd.uniform(1400, 2600)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(math.cos(a)*dist+200, math.sin(a)*dist, -60))
    hl = bpy.context.object; hl.scale = (rnd.uniform(500, 900), rnd.uniform(500, 900), rnd.uniform(110, 230)); hl.data.materials.append(M_BUSH)

# ------------------------------------------------------------------ tank (same base model as Quiz #6, desert-olive)
def camo_mat(name, c1, c2, c3, dustamt=0.55):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.72
    tc = nt.nodes.new("ShaderNodeTexCoord"); n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.35; n1.inputs["Detail"].default_value = 2
    n1.inputs["Distortion"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); cr = rp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (*c1, 1)
    cr.elements[1].position = 0.42; cr.elements[1].color = (*c2, 1)
    e = cr.elements.new(0.58); e.color = (*c3, 1)
    nt.links.new(n1.outputs["Fac"], rp.inputs[0])
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value = 3.0; nd.inputs["Detail"].default_value = 12
    nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
    dust = nt.nodes.new("ShaderNodeMix"); dust.data_type = 'RGBA'
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.45; mr.inputs[2].default_value = 0.75; mr.inputs[4].default_value = dustamt
    nt.links.new(nd.outputs["Fac"], mr.inputs[0]); nt.links.new(mr.outputs[0], dust.inputs["Factor"])
    nt.links.new(rp.outputs[0], dust.inputs[6]); dust.inputs[7].default_value = (0.32, 0.26, 0.17, 1)
    nt.links.new(dust.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
    nt.links.new(nd.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m
M_CAMO = camo_mat("camo", (0.035, 0.045, 0.03), (0.075, 0.085, 0.045), (0.10, 0.068, 0.04))
M_ERA = camo_mat("era", (0.045, 0.055, 0.032), (0.085, 0.092, 0.05), (0.11, 0.075, 0.045), 0.7)
M_NEW = principled("eranew", (0.06, 0.085, 0.038), 0.45, 0.0, 0.15)       # freshly swapped brick: clean paint
M_BOLT = principled("bolt", (0.09, 0.085, 0.07), 0.45, 0.7)
M_TRACK = noisy("track", (0.02, 0.02, 0.02), (0.10, 0.085, 0.07), 9, 0.65, 0.6, 0.6)
M_RUB = principled("rubber", (0.025, 0.025, 0.025), 0.8)
M_DARK = principled("darkmetal", (0.03, 0.03, 0.03), 0.4, 0.6)
M_GLASS = principled("glass", (0.01, 0.015, 0.02), 0.05, coat=1.0)

tank = bpy.data.objects.new("tank", None); coll.objects.link(tank); tank.rotation_mode = 'XYZ'
hullE = bpy.data.objects.new("hullE", None); coll.objects.link(hullE); hullE.parent = tank
prism("lowhull", [(-3.7, 0.45), (3.3, 0.45), (3.95, 1.05), (3.9, 1.3), (-3.75, 1.3)], -1.2, 1.2, M_CAMO, hullE)
prism("uphull", [(-3.85, 1.25), (3.95, 1.25), (4.0, 1.36), (1.6, 1.82), (-3.7, 1.82), (-3.9, 1.6)], -1.86, 1.86, M_CAMO, hullE)
for s in (-1, 1):
    box(f"skirt{s}", (7.3, 0.06, 0.62), (0.15, s*1.83, 1.0), M_CAMO, hullE)
    box(f"fender{s}", (0.9, 0.5, 0.05), (3.75, s*1.6, 1.33), M_CAMO, hullE, rot=(0, 0.25, 0))
    cyl(f"light{s}", 0.09, 0.08, (3.92, s*1.45, 1.42), principled("lamp", (1, 1, 1), 0.2, emit=(1, 0.85, 0.6), estr=6), rot=(0, math.pi/2, 0), parent=hullE)
box("driverhatch", (0.7, 0.6, 0.1), (2.2, 0.0, 1.84), M_CAMO, hullE)
for k in range(3):
    box(f"periscope{k}", (0.12, 0.18, 0.08), (2.6, -0.25 + k*0.25, 1.86), M_GLASS, hullE)
for s in (-1, 1):
    box(f"stow{s}", (1.4, 0.45, 0.4), (-3.1, s*1.35, 2.0), M_CAMO, hullE)
box("engdeck", (2.8, 3.1, 0.06), (-2.3, 0, 1.84), M_DARK, hullE)
for s in (-1, 1):
    pts = []
    for k in range(24):
        a = math.pi/2 + math.pi*k/23
        pts.append((-3.55 + 0.42*math.cos(a), 0.47 + 0.42*math.sin(a)))
    for k in range(24):
        a = -math.pi/2 + math.pi*k/23
        pts.append((3.45 + 0.45*math.cos(a), 0.62 + 0.45*math.sin(a)*1.05))
    prism(f"track{s}", pts, s*1.18, s*1.80, M_TRACK, tank, bevel=0.03)
    for k in range(7):
        cyl(f"rw{s}{k}", 0.34, 0.5, (-2.85 + k*0.95, s*1.5, 0.4), M_RUB, rot=(math.pi/2, 0, 0), parent=tank)
turret = bpy.data.objects.new("turret", None); coll.objects.link(turret); turret.parent = hullE; turret.location = (-0.35, 0, 1.82)
bm = bmesh.new()
TPOLY = [(2.0, -0.6), (1.75, -1.55), (-1.6, -1.65), (-2.3, -1.3), (-2.3, 1.3), (-1.6, 1.65), (1.75, 1.55), (2.0, 0.6)]
lo = [bm.verts.new((x, y, 0.0)) for (x, y) in TPOLY]; hi = [bm.verts.new((x*0.96, y*0.93, 0.82)) for (x, y) in TPOLY]
bm.faces.new(list(reversed(lo))); bm.faces.new(hi)
for i in range(len(TPOLY)):
    bm.faces.new([lo[i], lo[(i+1) % len(TPOLY)], hi[(i+1) % len(TPOLY)], hi[i]])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
tb = obj_from_bm("turretbody", bm, M_CAMO, parent=turret); bv = tb.modifiers.new("bv", 'BEVEL'); bv.width = 0.05; bv.segments = 2
box("bustle", (1.0, 2.6, 0.55), (-2.65, 0, 0.42), M_CAMO, turret)
box("cmdsight", (0.45, 0.45, 0.42), (-0.4, 0.95, 1.0), M_CAMO, turret)
box("cmdsightwin", (0.05, 0.3, 0.2), (-0.17, 0.95, 1.05), M_GLASS, turret)
cyl("hatch", 0.38, 0.08, (-0.9, 0.7, 0.86), M_CAMO, parent=turret)
cyl("hatch2", 0.36, 0.08, (-0.9, -0.75, 0.86), M_CAMO, parent=turret)
cyl("mg", 0.03, 1.0, (-0.6, -0.7, 1.05), M_DARK, rot=(0, math.pi/2, 0), parent=turret, verts=12)
for s in (-1, 1):
    for k in range(4):
        cyl(f"smoke{s}{k}", 0.055, 0.25, (-0.2 - k*0.17, s*1.62, 0.65), M_DARK, rot=(s*0.6, -0.4, 0), parent=turret, verts=12)
cyl("ant1", 0.008, 2.4, (-2.4, 1.1, 1.85), M_DARK, parent=turret, verts=6)
cyl("ant2", 0.008, 2.0, (-2.4, -1.1, 1.65), M_DARK, parent=turret, verts=6)
gun = bpy.data.objects.new("barrelpivot", None); coll.objects.link(gun); gun.parent = turret; gun.location = (1.7, 0, 0.45)
box("mantlet", (0.55, 0.85, 0.6), (0.1, 0, 0), M_CAMO, gun)
cyl("barrel", 0.105, 3.0, (1.85, 0, 0), M_CAMO, rot=(0, math.pi/2, 0), parent=gun)
cyl("barrel2", 0.09, 2.6, (4.6, 0, 0), M_CAMO, rot=(0, math.pi/2, 0), parent=gun)
cyl("evac", 0.16, 0.6, (3.1, 0, 0), M_CAMO, rot=(0, math.pi/2, 0), parent=gun)
cyl("muzzleref", 0.1, 0.12, (5.95, 0, 0), M_DARK, rot=(0, math.pi/2, 0), parent=gun)

# ------------------------------------------------------------------ the bricks (flat boxes with 4 bolts each), merged per surface
BW, BH, BT = 0.40, 0.26, 0.085
NEW_KEY = ("skirt", 1, 2, 1)       # one freshly replaced brick on the left skirt
def add_brick(bm, c, u, v, n, tilt=0.0, w=BW, h=BH, t=BT, mi=0):
    """box centred on c (on the surface), local axes u (width), v (height), n (out); tilt rotates about u"""
    if tilt:
        v2 = v*math.cos(tilt) + n*math.sin(tilt); n = n*math.cos(tilt) - v*math.sin(tilt); v = v2
    base = c + n*(0.012 + t/2)
    vs = []
    for sz in (-1, 1):
        for sy in (-1, 1):
            for sx in (-1, 1):
                vs.append(bm.verts.new(base + u*(sx*w/2) + v*(sy*h/2) + n*(sz*t/2)))
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for f in idx:
        fc = bm.faces.new([vs[i] for i in f]); fc.material_index = mi
    for sx in (-1, 1):                # bolt heads on the front face
        for sy in (-1, 1):
            bc = base + n*(t/2 + 0.012) + u*(sx*(w/2 - 0.04)) + v*(sy*(h/2 - 0.04))
            bv_ = []
            for k in range(6):
                a = k*math.pi/3
                for dz in (-0.012, 0.012):
                    bv_.append(bm.verts.new(bc + u*(0.018*math.cos(a)) + v*(0.018*math.sin(a)) + n*dz))
            top = [bv_[2*k+1] for k in range(6)]; fc = bm.faces.new(top); fc.material_index = 2
            for k in range(6):
                fc = bm.faces.new([bv_[2*k], bv_[(2*k+2) % 12], bv_[(2*k+3) % 12], bv_[2*k+1]]); fc.material_index = 2
def finish(name, bm, parent):
    o = obj_from_bm(name, bm, [M_ERA, M_NEW, M_BOLT], False, parent)
    bv = o.modifiers.new("bv", 'BEVEL'); bv.width = 0.012; bv.segments = 1; bv.limit_method = 'ANGLE'
    return o
# glacis: plane from (3.95, y, 1.36) up to (1.6, y, 1.82)
bm = bmesh.new()
p0 = Vector((3.98, 0, 1.36)); p1 = Vector((1.62, 0, 1.82)); vv = (p1 - p0).normalized(); uu = Vector((0, 1, 0)); nn = uu.cross(vv)
if nn.z < 0: nn = -nn
L = (p1 - p0).length; nv = int(L/(BH + 0.03))
for j in range(nv):
    for i in range(-4, 4):
        c = p0 + vv*((j + 0.5)*(L/nv)) + uu*((i + 0.5)*(BW + 0.035))
        add_brick(bm, c, uu, vv, nn)
# lower front plate (3.3, 0.45) -> (3.95, 1.05)
q0 = Vector((3.34, 0, 0.5)); q1 = Vector((3.93, 0, 1.03)); vv2 = (q1 - q0).normalized(); nn2 = uu.cross(vv2)
if nn2.x < 0: nn2 = -nn2
for j in range(2):
    for i in range(-4, 4):
        add_brick(bm, q0 + vv2*(0.2 + j*0.34) + uu*((i + 0.5)*(BW + 0.035)), uu, vv2, nn2, h=0.24)
finish("era_glacis", bm, hullE)
# skirts: two rows along the front 5 m, angled slightly
for s in (-1, 1):
    bm = bmesh.new(); u = Vector((1, 0, 0)); v = Vector((0, 0, 1)); n = Vector((0, s, 0))
    for j in range(2):
        for i in range(12):
            c = Vector((3.55 - (i + 0.5)*(BW + 0.03), s*1.86, 0.82 + j*0.30))
            mi = 1 if ("skirt", s, i, j) == NEW_KEY else 0
            add_brick(bm, c, u, v, n, tilt=s*0.0, mi=mi)
    finish(f"era_skirt{s}", bm, hullE)
# turret: front cheeks + front half of the sides (2 rows) + roof front (chevron of bricks)
bm = bmesh.new()
for s in (-1, 1):
    segs = [(TPOLY[0 if s < 0 else 7], TPOLY[1 if s < 0 else 6], 4), (TPOLY[1 if s < 0 else 6], (0.2, s*1.6), 4)]
    for (a, b_, cnt) in segs:
        A = Vector((a[0], a[1], 0)); B = Vector((b_[0], b_[1], 0)); u = (B - A).normalized(); n = Vector((0, 0, 1)).cross(u)
        if n.dot(Vector((A.x + B.x, A.y + B.y, 0))) < 0: n = -n
        Lb = (B - A).length; cnt = max(1, int(Lb/(BW + 0.03)))
        for i in range(cnt):
            for j in range(2):
                c = A + u*((i + 0.5)*Lb/cnt) + Vector((0, 0, 0.22 + j*0.32)) + n*0.0
                add_brick(bm, c, u, Vector((0, 0, 1)), n, tilt=-0.0)
for s in (-1, 1):
    for i in range(3):
        for j in range(2):
            c = Vector((1.55 - j*0.32, s*(0.55 + i*0.32), 0.83))
            add_brick(bm, c, Vector((0, s, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)), w=0.30, h=0.28, t=0.07)
finish("era_turret", bm, turret)

def tank_state(t):
    x = X0 + V*t
    zf = hgt(x+2.6, -1.5)*0.5 + hgt(x+2.6, 1.5)*0.5; zr = hgt(x-2.6, -1.5)*0.5 + hgt(x-2.6, 1.5)*0.5
    zl = hgt(x, 1.5); zr_ = hgt(x, -1.5)
    pitch = math.atan2(zf-zr, 5.2); roll = math.atan2(zl-zr_, 3.0)
    return Vector((x, 0, (zf+zr)/2)), pitch, roll
TURRET_YAW = math.radians(-6)
def pose(t):
    loc, pitch, roll = tank_state(t)
    _, p2, r2 = tank_state(t-0.15)
    tank.location = loc; tank.rotation_euler = (roll, -pitch, 0)
    hullE.rotation_euler = (0.4*(r2-roll), -0.5*(p2-pitch) - 0.006*math.sin(t*9), 0); hullE.location = (0, 0, 0.02*math.sin(t*8))
    turret.rotation_euler = (0, 0, (math.radians(28) if SHOT == "D" else TURRET_YAW) + math.radians(4)*math.sin(t*0.15))
    gun.rotation_euler = (0, math.radians(-1.5), 0)

# ------------------------------------------------------------------ sunrise sky
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUN_ROT = float(os.environ.get("SUNROT", "25")); SUN_EL = float(os.environ.get("SUNEL", "6"))
sky.sun_elevation = math.radians(SUN_EL); sky.sun_rotation = math.radians(SUN_ROT); sky.altitude = 0; sky.aerosol_density = 2.2; sky.sun_intensity = 0.5
bg.inputs[1].default_value = 0.2
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 3.6; sun_d.color = (1.0, 0.66, 0.42); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUN_EL), 0, math.radians(SUN_ROT+90)))

cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 100000; cam_d.clip_start = 0.05
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.0):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, fstop=None):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp); e.x += sx; e.z += sy; cam.rotation_euler = e
    if fstop:
        cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = fstop; cam_d.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
    else: cam_d.dof.use_dof = False

def cam_pose(t):
    x = X0 + V*t
    if SHOT == "A":
        k = ease(t/5.6); cam_d.lens = lerp(70, 60, k)
        loc = Vector((x + lerp(-8, 2, k), -34, low(x, -34) + 2.4))
        tgt = Vector((x + 0.5, 0, low(x, 0) + 1.7))
        aim(loc, tgt, t, math.radians(0.08))
    elif SHOT == "B":
        k = ease((t - 5.6)/9.4); cam_d.lens = lerp(26, 30, k)
        tl, _, _ = tank_state(t)
        loc = tl + Vector((lerp(7.5, 4.0, k), lerp(-4.2, -4.6, k), lerp(2.6, 3.5, k)))
        tgt = tl + Vector((lerp(3.0, 1.0, k), lerp(-0.2, -0.9, k), lerp(1.45, 2.3, k)))
        aim(loc, tgt, t, math.radians(0.1))
    elif SHOT == "C":
        k = ease((t - 15.0)/9.5); cam_d.lens = 40
        tl, _, _ = tank_state(t)
        loc = tl + Vector((lerp(3.6, 0.6, k), 3.3, 1.45))
        tgt = tl + Vector((lerp(2.4, -0.6, k), 1.86, 1.0))
        aim(loc, tgt, t, math.radians(0.07), fstop=4.0)
    else:
        k = ease((t - 24.5)/8.9); cam_d.lens = lerp(50, 58, k)
        xe = X0 + V*END
        loc = Vector((xe + 22, -5, low(xe + 22, -5) + 1.0))
        tl, _, _ = tank_state(t)
        tgt = tl + Vector((0.5, 0, 1.9))
        aim(loc, tgt, t, math.radians(0.04))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "12")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 6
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
    SHOT = shot_for(t); pose(t); bpy.context.view_layer.update(); cam_pose(t); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(t); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS)):
        t = i/FPS; setup(t); hw = hullE.matrix_world; tw = turret.matrix_world
        meta[i] = {"glacis": screen(hw @ Vector((2.8, -0.4, 1.75))), "turret": screen(tw @ Vector((1.6, -0.9, 0.5))),
                   "skirt": screen(hw @ Vector((3.55 - 2.5*(BW + 0.03), 1.95, 1.12))), "tank": screen(hw @ Vector((0, 0, 1.8)))}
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

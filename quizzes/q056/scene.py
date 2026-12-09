import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #56 - aircraft de-icing: two trucks spray a jumbo jet with hot orange fluid on a winter dawn
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 5.7), "B": (5.7, 11.6), "C": (11.6, 19.4), "D": (19.4, 26.8), "E": (26.8, 34.1)}
END = SHOTS["E"][1]
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k
def vlerp(a, b, k): return Vector(a).lerp(Vector(b), k)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(56)
exec(open(os.path.join(QDIR, "lib_air.py")).read())

JZ = 4.35
JET = make_airliner("JET", (0.08, 0.16, 0.36), engines=True)
JET.location = (0, 0, JZ)
def bx(name, loc, size, mat, parent=None, rot=(0, 0, 0), bev=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bev > 0: bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=bev, segments=2, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat)
    if bev > 0:
        for p in o.data.polygons: p.use_smooth = True
    o.location = loc; o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def cyl(name, loc, r, depth, mat, rot=(0, 0, 0), verts=16, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def rod(name, p, q, r, mat, verts=10, parent=None):
    p, q = Vector(p), Vector(q); d = q - p
    o = cyl(name, (p + q)/2, r, d.length, mat, verts=verts, parent=parent)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o
def orient(o, p, q):
    p, q = Vector(p), Vector(q); d = q - p
    o.location = (p + q)/2; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.scale = (1, 1, d.length)

M_RUB = principled("rubber", (0.018, 0.018, 0.019), 0.82)
M_STRUT = principled("strut", (0.62, 0.63, 0.65), 0.22, 0.95)
M_DARK = principled("gdark", (0.03, 0.03, 0.035), 0.5, 0.3)
# simple landing gear
def gear(x, y, n):
    cyl("gs", (x, y, JZ - 3.4/2 - 0.6), 0.16, 2.8, M_STRUT)
    for k in range(n):
        dx = ((k // 2)*1.48 - 0.74) if n == 4 else 0.0; dy = (0.55 if k % 2 else -0.55)
        cyl("tyre", (x + dx, y + dy, 0.62), 0.62, 0.42, M_RUB, rot=(math.pi/2, 0, 0), verts=32)
        cyl("rim", (x + dx, y + dy*1.02, 0.62), 0.36, 0.43, M_STRUT, rot=(math.pi/2, 0, 0), verts=24)
for s in (1, -1): gear(-3.0, s*2.0, 4); gear(-1.0, s*5.5, 4)
gear(24.5, 0, 2)
# warm lit cabin windows
gl = bpy.data.materials["JET_glass"].node_tree.nodes["Principled BSDF"]
gl.inputs["Emission Color"].default_value = (1.0, 0.75, 0.45, 1); gl.inputs["Emission Strength"].default_value = 2.5

# ------------------------------------------------------------------ frost on the wings + orange wetness that spreads from the spray spot
IMP_L = Vector((-6.5, -14.5, 0.0))        # spray impact in jet-local coordinates (left wing, camera side)
wm = bpy.data.materials["JET_wing"]; nt = wm.node_tree; wb = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord")
dist = nt.nodes.new("ShaderNodeVectorMath"); dist.operation = 'DISTANCE'; dist.inputs[1].default_value = IMP_L
nt.links.new(tc.outputs["Object"], dist.inputs[0])
RAD = nt.nodes.new("ShaderNodeValue"); RAD.outputs[0].default_value = 0.0
addr = nt.nodes.new("ShaderNodeMath"); addr.operation = 'ADD'; addr.inputs[1].default_value = 2.5; nt.links.new(RAD.outputs[0], addr.inputs[0])
nzw = nt.nodes.new("ShaderNodeTexNoise"); nzw.inputs["Scale"].default_value = 0.6; nzw.inputs["Detail"].default_value = 6
nt.links.new(tc.outputs["Object"], nzw.inputs["Vector"])
dj = nt.nodes.new("ShaderNodeMath"); dj.operation = 'MULTIPLY_ADD'; dj.inputs[1].default_value = 3.0; dj.inputs[2].default_value = -1.5
nt.links.new(nzw.outputs["Fac"], dj.inputs[0])
dd = nt.nodes.new("ShaderNodeMath"); dd.operation = 'ADD'; nt.links.new(dist.outputs["Value"], dd.inputs[0]); nt.links.new(dj.outputs[0], dd.inputs[1])
mr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(dd.outputs[0], mr.inputs[0]); nt.links.new(RAD.outputs[0], mr.inputs[1]); nt.links.new(addr.outputs[0], mr.inputs[2])
# mr = 0 inside the cleaned area, 1 outside
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Normal"], sep.inputs[0])
up = nt.nodes.new("ShaderNodeMapRange"); up.inputs[1].default_value = 0.3; up.inputs[2].default_value = 0.8; nt.links.new(sep.outputs["Z"], up.inputs[0])
nzf = nt.nodes.new("ShaderNodeTexNoise"); nzf.inputs["Scale"].default_value = 2.5; nzf.inputs["Detail"].default_value = 10
nt.links.new(tc.outputs["Object"], nzf.inputs["Vector"])
fr = nt.nodes.new("ShaderNodeMapRange"); fr.inputs[1].default_value = 0.35; fr.inputs[2].default_value = 0.6; fr.inputs[3].default_value = 0.55; nt.links.new(nzf.outputs["Fac"], fr.inputs[0])
f1 = nt.nodes.new("ShaderNodeMath"); f1.operation = 'MULTIPLY'; nt.links.new(mr.outputs[0], f1.inputs[0]); nt.links.new(up.outputs[0], f1.inputs[1])
frost = nt.nodes.new("ShaderNodeMath"); frost.operation = 'MULTIPLY'; nt.links.new(f1.outputs[0], frost.inputs[0]); nt.links.new(fr.outputs[0], frost.inputs[1])
wet = nt.nodes.new("ShaderNodeMath"); wet.operation = 'SUBTRACT'; wet.inputs[0].default_value = 1.0; nt.links.new(mr.outputs[0], wet.inputs[1])
WETAMT = nt.nodes.new("ShaderNodeMath"); WETAMT.operation = 'MULTIPLY'; WETAMT.inputs[1].default_value = 0.0; nt.links.new(wet.outputs[0], WETAMT.inputs[0])
FLC = nt.nodes.new("ShaderNodeRGB"); FLC.outputs[0].default_value = (0.75, 0.22, 0.02, 1)
m1 = nt.nodes.new("ShaderNodeMix"); m1.data_type = 'RGBA'; m1.inputs[6].default_value = (0.62, 0.64, 0.67, 1)
nt.links.new(WETAMT.outputs[0], m1.inputs[0]); nt.links.new(FLC.outputs[0], m1.inputs[7])
m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = 'RGBA'; m2.inputs[7].default_value = (0.85, 0.88, 0.92, 1)
nt.links.new(frost.outputs[0], m2.inputs[0]); nt.links.new(m1.outputs[2], m2.inputs[6]); nt.links.new(m2.outputs[2], wb.inputs["Base Color"])
rg = nt.nodes.new("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.4; rg.inputs[4].default_value = 0.9
nt.links.new(frost.outputs[0], rg.inputs[0])
rw = nt.nodes.new("ShaderNodeMath"); rw.operation = 'MULTIPLY_ADD'; rw.inputs[1].default_value = -0.35; nt.links.new(WETAMT.outputs[0], rw.inputs[0]); nt.links.new(rg.outputs[0], rw.inputs[2])
nt.links.new(rw.outputs[0], wb.inputs["Roughness"])
# snow on the fuselage roof + stabiliser (static, light dusting)
for mn in ("JET_paint",):
    m = bpy.data.materials[mn]; n2 = m.node_tree; pb = n2.nodes["Principled BSDF"]
    src = pb.inputs["Base Color"].links[0].from_socket
    tc2 = n2.nodes.new("ShaderNodeTexCoord"); sp2 = n2.nodes.new("ShaderNodeSeparateXYZ"); n2.links.new(tc2.outputs["Normal"], sp2.inputs[0])
    u2 = n2.nodes.new("ShaderNodeMapRange"); u2.inputs[1].default_value = 0.75; u2.inputs[2].default_value = 0.95; u2.inputs[4].default_value = 0.85
    n2.links.new(sp2.outputs["Z"], u2.inputs[0])
    mx2 = n2.nodes.new("ShaderNodeMix"); mx2.data_type = 'RGBA'; mx2.inputs[7].default_value = (0.9, 0.92, 0.95, 1)
    n2.links.new(u2.outputs[0], mx2.inputs[0]); n2.links.new(src, mx2.inputs[6]); n2.links.new(mx2.outputs[2], pb.inputs["Base Color"])

# ------------------------------------------------------------------ de-icing trucks
M_TRK = principled("truck", (0.62, 0.42, 0.03), 0.4, coat=0.5)
M_TRK2 = principled("truckw", (0.75, 0.76, 0.78), 0.4, coat=0.5)
M_TGL = principled("tglass", (0.02, 0.025, 0.03), 0.05, coat=1.0)
M_BEA = principled("beacon", (1, 0.5, 0.05), emit=(1.0, 0.45, 0.02), estr=0.0)
BEA_EM = M_BEA.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
M_HEAD = principled("head", (1, 1, 1), emit=(1.0, 0.93, 0.8), estr=40)
TRUCKS = []
def make_truck(name, body_mat):
    r = bpy.data.objects.new(name, None); coll.objects.link(r)
    bx("chassis", (0, 0, 0.9), (9.0, 2.5, 0.5), M_DARK, r)
    bx("cab", (3.4, 0, 2.2), (2.2, 2.5, 2.2), body_mat, r, bev=0.15)
    bx("ws", (4.52, 0, 2.6), (0.05, 2.2, 1.0), M_TGL, r)
    bx("tank", (-1.4, 0, 2.3), (5.6, 2.5, 2.4), body_mat, r, bev=0.2)
    for x in (2.8, -0.8, -2.6):
        for s in (-1, 1): cyl("tw", (x, s*1.15, 0.55), 0.55, 0.4, M_RUB, rot=(math.pi/2, 0, 0), verts=24, parent=r)
    cyl("bea", (3.4, 0, 3.45), 0.14, 0.2, M_BEA, verts=12, parent=r)
    for s in (-1, 1): cyl("hl", (4.55, s*0.9, 1.3), 0.16, 0.06, M_HEAD, rot=(0, math.pi/2, 0), verts=12, parent=r)
    # turret + boom (two pieces) + operator basket with nozzle
    tur = bpy.data.objects.new(name + "tur", None); coll.objects.link(tur); tur.parent = r; tur.location = (-3.2, 0, 3.6)
    cyl("turret", (0, 0, 0.0), 0.7, 0.5, M_DARK, verts=24, parent=tur)
    b1 = bx("boom1", (0, 0, 0), (0.45, 0.45, 1.0), body_mat, None)
    b2 = bx("boom2", (0, 0, 0), (0.32, 0.32, 1.0), M_STRUT, None)
    bk = bpy.data.objects.new(name + "bk", None); coll.objects.link(bk)
    bx("basket", (0, 0, 0), (1.5, 1.3, 1.3), body_mat, bk, bev=0.1)
    bx("bglass", (0.0, 0, 0.35), (1.52, 1.32, 0.6), M_TGL, bk)
    bx("roof", (0, 0, 0.72), (1.6, 1.4, 0.08), body_mat, bk)
    noz = bpy.data.objects.new(name + "noz", None); coll.objects.link(noz)
    cyl("nozzle", (0, 0, 0.5), 0.07, 1.0, M_STRUT, verts=10, parent=noz)
    TRUCKS.append({"root": r, "tur": tur, "b1": b1, "b2": b2, "bk": bk, "noz": noz})
make_truck("T1", M_TRK); make_truck("T2", M_TRK2)
T1_PARK = Vector((-9.0, -24.0, 0)); T2_PARK = Vector((-24.0, -9.0, 0))
def place_truck(T, park, heading, t_arrive, basket_target, t_up, t):
    r = T["root"]
    k = ease((t - (t_arrive - 6.0))/6.0)
    d = Vector((math.cos(heading), math.sin(heading), 0))
    r.location = park - d*lerp(60, 0, k); r.rotation_euler = (0, 0, heading)
    bpy.context.view_layer.update()
    piv = r.matrix_world @ Vector((-3.2, 0, 3.9))
    u = ease((t - t_up)/4.0)
    rest = r.matrix_world @ Vector((3.5, 0, 4.0))
    tgt = vlerp(rest, basket_target, u)
    elbow = piv.lerp(tgt, 0.5) + Vector((0, 0, lerp(0.3, 1.5, u)))
    orient(T["b1"], piv, elbow); orient(T["b2"], elbow, tgt)
    T["bk"].location = tgt + Vector((0, 0, 0.7)); T["bk"].rotation_euler = (0, 0, heading)
    BEA_EM.default_value = 30.0 if int(t*2.2) % 2 == 0 else 0.5
    return tgt + Vector((0, 0, 0.0))

# ------------------------------------------------------------------ spray stream: translucent cone + droplets + steam
def fluid_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pb = nt.nodes.new("ShaderNodeBsdfPrincipled"); pb.inputs["Roughness"].default_value = 0.15
    pb.inputs["Emission Strength"].default_value = 0.6
    col = nt.nodes.new("ShaderNodeRGB"); col.name = "col"; col.outputs[0].default_value = (1.0, 0.33, 0.02, 1)
    nt.links.new(col.outputs[0], pb.inputs["Base Color"]); nt.links.new(col.outputs[0], pb.inputs["Emission Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.name = "flow"; mp.inputs["Scale"].default_value = (3.0, 3.0, 0.6)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = 0.7
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.42; rp.color_ramp.elements[1].position = 0.7
    nt.links.new(nz.outputs["Fac"], rp.inputs[0])
    am = nt.nodes.new("ShaderNodeMath"); am.operation = 'MULTIPLY'; am.name = "amt"; am.inputs[1].default_value = 0.85
    nt.links.new(rp.outputs[0], am.inputs[0])
    nt.links.new(am.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(pb.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m
M_FL = fluid_mat("fluid")
M_DROP = principled("drop", (1.0, 0.35, 0.03), 0.1, emit=(1.0, 0.35, 0.03), estr=1.0)
def set_fluid_col(c):
    M_FL.node_tree.nodes["col"].outputs[0].default_value = (*c, 1)
    b_ = M_DROP.node_tree.nodes["Principled BSDF"]; b_.inputs["Base Color"].default_value = (*c, 1); b_.inputs["Emission Color"].default_value = (*c, 1)
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.06, radius2=1.0, depth=1.0, end_fill_type='NOTHING', location=(0, 0, 0))
STREAM = bpy.context.object; STREAM.data.materials.append(M_FL); STREAM.visible_shadow = False
for v in STREAM.data.vertices: v.co.z += 0.5      # base (narrow) at z=0, wide end at z=1
# cone_add puts radius1 at -z: narrow at z=0 after shift; scale z = length
for p in STREAM.data.polygons: p.use_smooth = True
DROPS = []
for k in range(140):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, -500))
    o = bpy.context.object; o.data.materials.append(M_DROP); o.visible_shadow = False
    DROPS.append((o, rnd.random(), rnd.uniform(0, 2*math.pi), rnd.random()**0.5, rnd.uniform(0.025, 0.06)))
M_STEAM = bpy.data.materials.new("steam"); M_STEAM.use_nodes = True; _nt = M_STEAM.node_tree
for n_ in list(_nt.nodes): _nt.nodes.remove(n_)
_o = _nt.nodes.new("ShaderNodeOutputMaterial"); _v = _nt.nodes.new("ShaderNodeVolumePrincipled")
_v.inputs["Color"].default_value = (0.9, 0.9, 0.92, 1); _v.inputs["Density"].default_value = 0.0
_nt.links.new(_v.outputs[0], _o.inputs["Volume"]); STEAM_D = _v.inputs["Density"]
STEAM = []
for k in range(8):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, -500))
    o = bpy.context.object; o.data.materials.append(M_STEAM); STEAM.append(o)
def spray(nozzle, impact, t, on):
    if on <= 0.01:
        STREAM.location = (0, 0, -500); [setattr(d[0], "location", (0, 0, -500)) for d in DROPS]; STEAM_D.default_value = 0.0
        for o in STEAM: o.location = (0, 0, -500)
        return
    n = Vector(nozzle); i = Vector(impact); d = i - n; L = d.length
    STREAM.location = n; STREAM.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    STREAM.scale = (1.1, 1.1, L*on)
    M_FL.node_tree.nodes["flow"].inputs["Location"].default_value = (0, 0, -t*4.0)
    q = d.to_track_quat('Z', 'Y').to_matrix()
    for (o, ph, ang, rr, sz) in DROPS:
        u = (t*1.6 + ph) % 1.0
        if u > on: o.location = (0, 0, -500); continue
        rad = 0.06 + u*1.0*rr + (0.4*u*u if u > 0.85 else 0)
        loc = n + d*u + q @ Vector((math.cos(ang + t)*rad, math.sin(ang + t)*rad, 0)) + Vector((0, 0, -0.6*u*u))
        o.location = loc; o.scale = (sz, sz, sz*2.2); o.rotation_euler = STREAM.rotation_euler
    STEAM_D.default_value = 0.06*on
    for k, o in enumerate(STEAM):
        a = ((t*0.25 + k/len(STEAM)) % 1.0)
        o.location = i + Vector((math.cos(k*2.1)*1.2 - a*2.0, math.sin(k*2.1)*1.2, 0.3 + a*4.0))
        r = 0.8 + a*2.2; o.scale = (r, r, r*0.8)

# ------------------------------------------------------------------ apron: snowy ground, wet de-icing pad, lights, terminal
def ground_mat():
    m = bpy.data.materials.new("snowground"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.7
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.05; nz.inputs["Detail"].default_value = 12
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.04, 0.04, 0.045, 1); cr.color_ramp.elements[1].color = (0.75, 0.77, 0.8, 1)
    cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[1].position = 0.62
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs[1].default_value = 0.45; rr.inputs[2].default_value = 0.62; rr.inputs[3].default_value = 0.12; rr.inputs[4].default_value = 0.8
    nt.links.new(nz.outputs["Fac"], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 2.0; n2.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.2; nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, 0)); bpy.context.object.data.materials.append(ground_mat())
M_PAINT = principled("ypaint", (0.7, 0.5, 0.03), 0.5)
for k in range(-6, 7):
    bx("line", (k*6.0 - 40, 0, 0.01), (3.0, 0.3, 0.02), M_PAINT)
bx("line2", (0, -40, 0.01), (200, 0.3, 0.02), M_PAINT)
# floodlight masts with warm lamps
M_POLE = principled("pole", (0.25, 0.25, 0.26), 0.5, 0.5)
M_LAMP = principled("lamp", (1, 1, 1), emit=(1.0, 0.75, 0.45), estr=60)
for (x, y) in ((-60, -70), (30, -80), (-110, 40), (60, 60)):
    cyl("lpole", (x, y, 15), 0.4, 30, M_POLE, verts=10)
    bx("lamph", (x, y, 30.3), (3.0, 1.0, 0.6), M_LAMP)
    ld = bpy.data.lights.new("fl", 'SPOT'); ld.energy = 300000; ld.color = (1.0, 0.75, 0.48); ld.spot_size = math.radians(70); ld.shadow_soft_size = 1.5
    lo = bpy.data.objects.new("fl", ld); coll.objects.link(lo); lo.location = (x, y, 29.5)
    lo.rotation_euler = (Vector((0, 0, 4)) - Vector((x, y, 29.5))).to_track_quat('-Z', 'Y').to_euler()
M_TERM = principled("term", (0.16, 0.17, 0.19), 0.4, 0.3)
M_TWIN = principled("twin", (0.5, 0.4, 0.3), 0.2, emit=(1.0, 0.8, 0.55), estr=1.2)
bx("terminal", (60, 260, 14), (520, 60, 28), M_TERM)
for k in range(30): bx("twin", (-190 + k*17, 229.8, 14), (12, 0.3, 6), M_TWIN)
bx("snowroof", (60, 260, 28.2), (522, 62, 0.4), principled("sroof", (0.85, 0.87, 0.9), 0.7))
cyl("tower", (-150, 300, 30), 6, 60, M_TERM, verts=16)
cyl("towercab", (-150, 300, 63), 10, 8, principled("tcab", (0.05, 0.06, 0.07), 0.05, coat=1.0, emit=(0.4, 0.6, 0.5), estr=0.6), verts=16)
M_TREE = principled("strees", (0.25, 0.27, 0.3), 0.9)
for k in range(70):
    ang = rnd.uniform(-math.pi*0.9, -math.pi*0.1); d = rnd.uniform(800, 1400)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1, location=(d*math.cos(ang), d*math.sin(ang), 4))
    o = bpy.context.object; o.scale = (rnd.uniform(40, 100), rnd.uniform(30, 70), rnd.uniform(14, 24)); o.data.materials.append(M_TREE)
# a second parked jet in the background (tail sticking up) for depth
J2 = make_airliner("J2", (0.5, 0.06, 0.05), engines=False); J2.location = (-120, 140, JZ); J2.rotation_euler = (0, 0, math.radians(200))

# ------------------------------------------------------------------ sky + sun (winter dawn) + falling flakes in the air (light)
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "100")); SUNEL = float(os.environ.get("SUNEL", "2.0"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 0; sky.aerosol_density = 3.0; sky.sun_intensity = 0.4
bg.inputs[1].default_value = 0.22
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 2.2; sun_d.color = (1.0, 0.62, 0.45); sun_d.angle = math.radians(1.5)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(SUNROT + 90)))

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 20000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=1.8):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp); e.x += sx; e.z += sy; cam.rotation_euler = e

IMP_W = Vector((IMP_L.x, IMP_L.y, JZ - 1.4 + (abs(IMP_L.y) - 2.2)/28.8*2.4 + 0.32))
BK1 = Vector((-12.0, -20.5, 10.5))         # basket of truck 1 (beside/above the left wing)
BK2 = Vector((-24.5, -4.0, 12.0))          # basket of truck 2 (behind the wing root, sprays the fuselage/tail area)
IMP2 = Vector((-17.0, -6.0, JZ + 1.6))
def pose(t):
    # truck 1 arrives in B, boom up in C, sprays orange C..D, green in E
    n1 = place_truck(TRUCKS[0], T1_PARK, math.radians(90), 10.5, BK1, 11.8, t)
    n2 = place_truck(TRUCKS[1], T2_PARK, math.radians(0), 12.5, BK2, 13.5, t)
    TRUCKS[0]["noz"].location = n1 + Vector((0, 0, 0.6)); TRUCKS[1]["noz"].location = n2 + Vector((0, 0, 0.6))
    for T, tgt in ((TRUCKS[0], IMP_W), (TRUCKS[1], IMP2)):
        dvec = tgt - T["noz"].location; T["noz"].rotation_euler = dvec.to_track_quat('Z', 'Y').to_euler()
    on = ease((t - 15.2)/0.6)
    green = t >= SHOTS["E"][0]
    set_fluid_col((0.05, 0.55, 0.12) if green else (1.0, 0.33, 0.02))
    spray(TRUCKS[0]["noz"].location + (IMP_W - TRUCKS[0]["noz"].location).normalized()*0.9, IMP_W, t, on)
    RAD.outputs[0].default_value = lerp(0.0, 22.0, ease((t - 15.6)/14.0))
    WETAMT.inputs[1].default_value = 0.45*ease((t - 15.6)/2.0)
    FLC.outputs[0].default_value = (0.75, 0.22, 0.02, 1) if not green else (0.35, 0.3, 0.05, 1)
    if SHOT == "A":
        k = ease(t/5.7); cam_d.lens = lerp(30, 33, k)
        aim(Vector((lerp(52, 47, k), lerp(-44, -40, k), 2.6)), Vector((0, -4, 9.0)), t, math.radians(0.05))
    elif SHOT == "B":
        k = ease((t - 5.7)/5.9); cam_d.lens = lerp(40, 46, k)
        aim(Vector((lerp(36, 32, k), -20, 2.0)), Vector((lerp(12, 8, k), -2.6, 5.2)), t, math.radians(0.08))
    elif SHOT == "C":
        k = ease((t - 11.6)/7.8); cam_d.lens = lerp(30, 33, k)
        aim(Vector((lerp(-48, -44, k), lerp(-52, -48, k), 4.0)), Vector((-8, -16, lerp(6.0, 7.5, k))), t, math.radians(0.06))
    elif SHOT == "D":
        k = ease((t - 19.4)/7.4); cam_d.lens = lerp(50, 58, k)
        aim(Vector((lerp(-24, -22, k), lerp(-36, -34, k), 9.5)), IMP_W + Vector((-1.0, 1.0, 1.6)), t, math.radians(0.1))
    else:
        k = ease((t - 26.8)/7.3); cam_d.lens = lerp(32, 35, k)
        aim(Vector((lerp(30, 24, k), lerp(-62, -58, k), lerp(16, 14, k))), Vector((-8, -8, 4.5)), t, math.radians(0.05))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
sc.cycles.volume_bounces = 0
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
    for i in range(0, int(END*FPS)):
        t = i/FPS; setup(t)
        meta[i] = {"jet": screen(Vector((5, 0, JZ + 1))), "imp": screen(IMP_W), "noz": screen(TRUCKS[0]["noz"].location),
                   "truck1": screen(TRUCKS[0]["root"].location + Vector((0, 0, 3))), "truck2": screen(TRUCKS[1]["root"].location + Vector((0, 0, 3))),
                   "wing": screen(Vector((-12, -24, JZ + 0.5))), "win": screen(Vector((12, -2.6, JZ + 0.6)))}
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

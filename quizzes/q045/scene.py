import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

# ================= Quiz #45 - helicopter wire strike protection system (cutters above/below the cockpit) =================
FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOTS = json.load(open(f"{QDIR}/shots.json")) if os.path.exists(f"{QDIR}/shots.json") else {"A": (0.0, 6.6), "B": (6.6, 13.0), "C": (13.0, 19.4), "D": (19.4, 27.4), "E": (27.4, 32.4)}
END = max(b for a, b in SHOTS.values())
SHOT = "A"

def ease(x):
    x = max(0, min(1, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rnd = random.Random(45)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'

def principled(name, color, rough=0.3, metal=0.0, coat=0.0, emit=None, estr=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    return m

def olive_paint():
    m = bpy.data.materials.new("olive"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.62
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB"); cr = r.color_ramp
    cr.elements[0].position = 0.3; cr.elements[0].color = (0.045, 0.055, 0.03, 1)
    cr.elements[1].position = 0.7; cr.elements[1].color = (0.09, 0.1, 0.055, 1)
    nt.links.new(n.outputs["Fac"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
    # panel lines
    w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 0.9; w.wave_profile = 'SAW'
    w.inputs["Distortion"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08; bp.inputs["Distance"].default_value = 0.01
    nt.links.new(w.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

M_OL = olive_paint()
M_GLASS = principled("glass", (0.012, 0.016, 0.02), 0.03, coat=1.0)
M_DARK = principled("dark", (0.015, 0.015, 0.016), 0.5)
M_STEEL = principled("steel", (0.62, 0.63, 0.64), 0.22, 1.0)
M_BLADE = principled("rblade", (0.03, 0.033, 0.03), 0.45)
M_TIP = principled("rtip", (0.75, 0.7, 0.12), 0.5)
M_TIRE = principled("tire", (0.02, 0.02, 0.02), 0.8)

def smooth(ob):
    for p in ob.data.polygons: p.use_smooth = True

# ---------------- helicopter (nose at +X, cabin floor z=0) ----------------
H = bpy.data.objects.new("H", None); sc.collection.objects.link(H)
def kid(ob, m=None, sm=True):
    if m: ob.data.materials.append(m)
    if sm: smooth(ob)
    ob.parent = H; return ob

PROF = [(-10.2, 0.16, 1.05, 1.35), (-8.0, 0.24, 0.95, 1.45), (-5.5, 0.34, 0.8, 1.55), (-3.4, 0.55, 0.5, 1.75),
        (-2.4, 0.95, 0.1, 1.95), (-1.6, 1.18, 0.0, 2.02), (1.6, 1.2, 0.0, 2.02), (2.4, 1.17, 0.04, 1.97),
        (2.9, 1.12, 0.1, 1.86), (3.35, 1.02, 0.18, 1.68), (3.75, 0.86, 0.3, 1.43), (4.05, 0.64, 0.45, 1.18),
        (4.25, 0.38, 0.58, 0.96), (4.36, 0.08, 0.68, 0.8)]
EXP = 3.2
def ring_pt(x, hw, zb, zt, a):
    c, s = math.cos(a), math.sin(a)
    y = hw*math.copysign(abs(c)**(2/EXP), c)
    zc, hh = (zb + zt)/2, (zt - zb)/2
    return Vector((x, y, zc + hh*math.copysign(abs(s)**(2/EXP), s)))
def fus_top(x):
    for (x0, _, _, t0), (x1, _, _, t1) in zip(PROF[:-1], PROF[1:]):
        if x0 <= x <= x1: return lerp(t0, t1, (x - x0)/(x1 - x0))
    return 1.0
def fus_bot(x):
    for (x0, _, b0, _), (x1, _, b1, _) in zip(PROF[:-1], PROF[1:]):
        if x0 <= x <= x1: return lerp(b0, b1, (x - x0)/(x1 - x0))
    return 1.0

# densify the profile
prof = []
for p, q in zip(PROF[:-1], PROF[1:]):
    n = max(1, int((q[0] - p[0])/0.18))
    for k in range(n):
        u = k/n; prof.append(tuple(lerp(p[j], q[j], u) for j in range(4)))
prof.append(PROF[-1])
bm = bmesh.new(); SEG = 56; rings = []
for (x, hw, zb, zt) in prof:
    rings.append([bm.verts.new(ring_pt(x, hw, zb, zt, 2*math.pi*i/SEG)) for i in range(SEG)])
for j in range(len(rings)-1):
    for i in range(SEG):
        f = bm.faces.new([rings[j][i], rings[j][(i+1) % SEG], rings[j+1][(i+1) % SEG], rings[j+1][i]])
        c = f.calc_center_median()
        glass = False
        # windshield + chin windows + cockpit side windows
        if c.x > 2.55 and c.z > 0.98 and c.z < fus_top(c.x) - 0.05 and abs(c.y) < 1.0: glass = True
        if 1.75 < c.x < 2.75 and 0.95 < c.z < 1.75 and abs(c.y) > 0.9: glass = True
        if 3.3 < c.x < 4.0 and 0.45 < c.z < 0.85 and 0.15 < abs(c.y) < 0.7: glass = True
        # cabin windows
        for wx in (-0.9, 0.45):
            if wx < c.x < wx + 0.95 and 1.15 < c.z < 1.7 and abs(c.y) > 1.0: glass = True
        f.material_index = 1 if glass else 0
bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
me = bpy.data.meshes.new("fus"); bm.to_mesh(me); bm.free()
fus = bpy.data.objects.new("fus", me); sc.collection.objects.link(fus)
fus.data.materials.append(M_OL); fus.data.materials.append(M_GLASS); kid(fus)
fus.modifiers.new("wn", 'WEIGHTED_NORMAL')

def box(loc, scale, m, bevel=0.08, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = scale
    bv = o.modifiers.new("b", 'BEVEL'); bv.width = bevel; bv.segments = 3
    return kid(o, m)
def cyl(loc, r, d, m, rot=(0, 0, 0), v=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot)
    return kid(bpy.context.object, m)

# engine / transmission fairing on the roof, exhausts, door frames
box((-0.4, 0, 2.3), (3.6, 1.6, 0.62), M_OL, 0.22)
box((-1.9, 0, 2.18), (1.6, 1.1, 0.4), M_OL, 0.15)
for s in (-1, 1):
    cyl((-1.9, s*0.82, 2.35), 0.2, 0.9, M_DARK, rot=(0, math.pi/2, 0))
    box((0.35, s*1.205, 0.95), (2.6, 0.02, 1.7), M_OL, 0.02)        # sliding cabin door outline
    box((-2.2, s*0.62, 2.35), (0.6, 0.35, 0.25), M_OL, 0.08)      # exhaust housing
# mast + hub
cyl((0.2, 0, 2.85), 0.16, 0.7, M_STEEL)
# tail: vertical fin (swept, slightly canted), stabilator
me = bpy.data.meshes.new("fin")
me.from_pydata([Vector(p) for p in [(-8.4, 0, 1.3), (-10.3, 0, 1.25), (-11.4, 0, 3.4), (-10.5, 0, 3.4)]], [], [[0, 1, 2, 3]])
fin = bpy.data.objects.new("fin", me); sc.collection.objects.link(fin)
s_ = fin.modifiers.new("s", 'SOLIDIFY'); s_.thickness = 0.22; s_.offset = 0
b_ = fin.modifiers.new("b", 'BEVEL'); b_.width = 0.08; b_.segments = 2
kid(fin, M_OL)
me = bpy.data.meshes.new("stab")
me.from_pydata([Vector(p) for p in [(-9.2, -2.2, 1.25), (-10.1, -2.2, 1.25), (-10.1, 2.2, 1.25), (-9.2, 2.2, 1.25)]], [], [[0, 1, 2, 3]])
stb = bpy.data.objects.new("stab", me); sc.collection.objects.link(stb)
s_ = stb.modifiers.new("s", 'SOLIDIFY'); s_.thickness = 0.12; s_.offset = 0
kid(stb, M_OL)
# landing gear
for s in (-1, 1):
    cyl((1.4, s*1.45, -0.25), 0.33, 0.24, M_TIRE, rot=(math.pi/2, 0, 0))
    box((1.4, s*1.25, 0.05), (0.18, 0.5, 0.12), M_DARK, 0.03, rot=(math.radians(-25*s), 0, 0))
cyl((-8.6, 0, 0.62), 0.18, 0.12, M_TIRE, rot=(math.pi/2, 0, 0))
# nose antenna bumps / pitot tubes
for s in (-1, 1):
    cyl((3.95, s*0.55, 1.3), 0.025, 0.9, M_STEEL, rot=(0, math.pi/2, 0), v=8)
# anti-collision beacon (red) on the tail fin top, belly
BEAC = []
for loc in ((-11.0, 0, 3.45), (0.6, 0, -0.03)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=loc)
    o = bpy.context.object; m = principled("beac%d" % len(BEAC), (1, 0.05, 0.02), emit=(1, 0.05, 0.02), estr=2); kid(o, m); BEAC.append(m)

# ---- wire strike protection: upper cutter on the roof, lower cutter under the chin, deflector bar on the windshield
def serrated_blade(name, base0, base1, tip, nteeth, depth, thick):
    """flat blade in the XZ plane: base0->tip is the serrated front edge, tip->base1 the back edge"""
    pts = [Vector(base0)]
    for k in range(1, nteeth*2):
        u = k/(nteeth*2); p = Vector(base0).lerp(Vector(tip), u)
        d = Vector(tip) - Vector(base0); nrm = Vector((d.z, 0, -d.x)).normalized()
        if k % 2 == 1: p = p + nrm*depth
        pts.append(p)
    pts += [Vector(tip), Vector(base1)]
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [], [list(range(len(pts)))])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    s = o.modifiers.new("s", 'SOLIDIFY'); s.thickness = thick; s.offset = 0
    b = o.modifiers.new("b", 'BEVEL'); b.width = thick*0.3; b.segments = 1
    o.data.materials.append(M_STEEL); o.parent = H
    return o
zt = fus_top(2.35)
UP_TIP = (3.15, 0, zt + 0.95)
serrated_blade("upcut", (2.05, 0, zt + 0.02), (1.55, 0, zt + 0.02), UP_TIP, 6, 0.045, 0.06)
box((1.85, 0, zt + 0.06), (0.75, 0.16, 0.12), M_OL, 0.03)       # mounting base
zb = fus_bot(3.2)
LO_TIP = (4.15, 0, zb - 0.75)
serrated_blade("locut", (3.1, 0, zb + 0.02), (2.5, 0, zb + 0.02), LO_TIP, 6, -0.045, 0.06)
box((2.8, 0, zb + 0.0), (0.7, 0.16, 0.1), M_OL, 0.03)
# deflector bar down the middle of the windshield
pts = [(2.45, fus_top(2.45) + 0.06), (2.9, fus_top(2.9) + 0.06), (3.35, fus_top(3.35) + 0.06), (3.75, fus_top(3.75) + 0.06), (4.0, 1.22)]
for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
    L = math.hypot(x1 - x0, z1 - z0); a = math.atan2(z1 - z0, x1 - x0)
    cyl(((x0 + x1)/2, 0, (z0 + z1)/2), 0.028, L + 0.02, M_STEEL, rot=(0, math.pi/2 - a, 0), v=10)
UPC = Vector((2.7, 0, zt + 0.5)); LOC = Vector((3.55, 0, zb - 0.38)); BAR = Vector((3.3, 0, fus_top(3.3)))

# ---- main rotor (4 blades) + tail rotor
ROT = bpy.data.objects.new("rotor", None); sc.collection.objects.link(ROT); ROT.parent = H; ROT.location = (0.2, 0, 3.2)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.45, depth=0.32, location=(0, 0, 0))
o = bpy.context.object; o.data.materials.append(M_DARK); o.parent = ROT
RB = 8.1
for j in range(4):
    a = math.pi/2*j
    bm = bmesh.new()
    c = [(0.0, -0.27), (0.12, -0.05), (0.0, 0.27), (-0.03, 0.0)]
    rr = []
    for r in (0.4, RB - 0.4, RB):
        sw = 0.18 if r == RB else 0.0
        rr.append([bm.verts.new((r, cx + sw, cz*0.18)) for (cz, cx) in c])
    for r0, r1 in zip(rr[:-1], rr[1:]):
        for i in range(4): bm.faces.new([r0[i], r0[(i+1) % 4], r1[(i+1) % 4], r1[i]])
    bm.faces.new(rr[-1]); bm.faces.new(rr[0][::-1])
    me = bpy.data.meshes.new("bl"); bm.to_mesh(me); bm.free()
    bl = bpy.data.objects.new("bl", me); sc.collection.objects.link(bl); bl.parent = ROT
    bl.data.materials.append(M_BLADE); bl.rotation_euler = (0, math.radians(-2), a)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(RB - 0.25, 0.09, 0)); t_ = bpy.context.object
    t_.scale = (0.5, 0.55, 0.06); t_.data.materials.append(M_TIP); t_.parent = bl
TR = bpy.data.objects.new("trotor", None); sc.collection.objects.link(TR); TR.parent = H; TR.location = (-10.9, -0.25, 2.75)
for j in range(4):
    a = math.pi/2*j
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.8*math.cos(a), 0, 0.8*math.sin(a)))
    o = bpy.context.object; o.scale = (0.2, 0.03, 1.5) if j % 2 == 0 else (1.5, 0.03, 0.2); o.data.materials.append(M_BLADE); o.parent = TR
for c_ in [ROT, TR] + list(ROT.children_recursive) + list(TR.children_recursive):
    c_.cycles.use_motion_blur = True

# ---------------- terrain: forested valley along +X ----------------
V = 38.0          # m/s
ALT = 27.0        # m above the valley floor
def hgt(x, y):
    d = abs(y + 60*math.sin(x/700.0))
    base = max(0, d - 90)*0.22 + max(0, d - 600)*0.25
    n = mnoise.fractal(Vector((x/380.0, y/380.0, 0.3)), 0.55, 2.0, 5)
    n2 = mnoise.fractal(Vector((x/1400.0, y/1400.0, 2.1)), 0.5, 2.0, 3)
    n3 = mnoise.fractal(Vector((x/60.0, y/60.0, 5.1)), 0.5, 2.0, 2)
    fl = min(1, max(0, d - 14)/40.0)
    return (base + n*min(1, d/150)*25 + n2*min(1, d/300)*90 + n3*1.5)*fl + (1 - fl)*(-1.5) + 1.0*fl
bm = bmesh.new(); N = 240; S = 6000.0; vs = []
for j in range(N+1):
    row = []
    for i in range(N+1):
        u = (i/N)*2 - 1; v = (j/N)*2 - 1
        x = math.copysign(abs(u)**1.5, u)*S/2 + 1400; y = math.copysign(abs(v)**1.6, v)*S/2
        row.append(bm.verts.new((x, y, hgt(x, y))))
    vs.append(row)
for j in range(N):
    for i in range(N): bm.faces.new([vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]])
me = bpy.data.meshes.new("terrain"); bm.to_mesh(me); bm.free()
terr = bpy.data.objects.new("terrain", me); sc.collection.objects.link(terr); smooth(terr)
M_T = bpy.data.materials.new("forest"); M_T.use_nodes = True; nt = M_T.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
tc = nt.nodes.new("ShaderNodeTexCoord")
vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.22
nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
gn = nt.nodes.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 0.004; gn.inputs["Detail"].default_value = 5
nt.links.new(tc.outputs["Object"], gn.inputs["Vector"])
gr = nt.nodes.new("ShaderNodeValToRGB"); cr = gr.color_ramp
cr.elements[0].position = 0.35; cr.elements[0].color = (0.05, 0.065, 0.02, 1)
cr.elements[1].position = 0.7; cr.elements[1].color = (0.17, 0.13, 0.05, 1)
nt.links.new(gn.outputs["Fac"], gr.inputs[0])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (0.015, 0.025, 0.01, 1)
nt.links.new(vor.outputs["Distance"], mx.inputs["Factor"]); nt.links.new(gr.outputs[0], mx.inputs[6])
nt.links.new(mx.outputs[2], b.inputs["Base Color"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 2.0
nt.links.new(vor.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
terr.data.materials.append(M_T)
# 3D trees (conifers + round broadleaf) along the flight corridor, merged into one mesh
M_TREE = bpy.data.materials.new("tree"); M_TREE.use_nodes = True; nt = M_TREE.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
oi = nt.nodes.new("ShaderNodeObjectInfo"); att = nt.nodes.new("ShaderNodeAttribute"); att.attribute_name = "tint"
gr = nt.nodes.new("ShaderNodeValToRGB"); cr = gr.color_ramp
cr.elements[0].color = (0.012, 0.026, 0.01, 1); cr.elements[1].color = (0.045, 0.055, 0.02, 1)
nt.links.new(att.outputs["Fac"], gr.inputs[0]); nt.links.new(gr.outputs[0], b.inputs["Base Color"])
tn = nt.nodes.new("ShaderNodeTexNoise"); tn.inputs["Scale"].default_value = 3.0; tn.inputs["Detail"].default_value = 4
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.9
nt.links.new(tn.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
bm = bmesh.new(); tints = []
lay = bm.verts.layers.float.new("tint")
cnt = 0
for k in range(15000):
    x = rnd.uniform(-400, 1700); y = rnd.uniform(-240, 240)
    yc = -60*math.sin(x/700.0)
    if abs(y - yc) < 12: continue
    if mnoise.noise(Vector((x/90.0, y/90.0, 0.7))) < -0.25: continue
    z = hgt(x, y); hgt_ = rnd.uniform(9, 17); r = hgt_*rnd.uniform(0.2, 0.28); tint = rnd.random()
    if rnd.random() < 0.65:
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r, radius2=0.0, depth=hgt_*0.85)
        off = Vector((x, y, z + hgt_*0.15 + hgt_*0.425))
    else:
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r*1.25)
        off = Vector((x, y, z + hgt_*0.55))
    for v in res["verts"]:
        v.co = v.co + off; v[lay] = tint
    cnt += 1
me = bpy.data.meshes.new("trees"); bm.to_mesh(me); bm.free()
# move bmesh float layer into a mesh attribute named "tint"
trees = bpy.data.objects.new("trees", me); sc.collection.objects.link(trees); trees.data.materials.append(M_TREE); smooth(trees)
print("trees", cnt)

# ---------------- sky + sun ----------------
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
SUNEL = float(os.environ.get("SUNEL", "10.0")); SUNROT = float(os.environ.get("SUNROT", "140"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT)
sky.altitude = 300; sky.air_density = 1.0; sky.aerosol_density = 3.2; sky.sun_intensity = 0.6
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.5
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 5.0; sun_d.color = (1.0, 0.68, 0.42); sun_d.angle = math.radians(0.8)
sun = bpy.data.objects.new("sun", sun_d); sc.collection.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90-SUNEL), 0, math.radians(180-SUNROT)))
# aerial haze (volume) is too slow - use mist via a large emissive-less volume? keep it in the grade instead.

# ---------------- camera ----------------
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 20000; cam_d.clip_start = 0.05
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.5):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.5):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

W_MAIN = 1.55     # rev/s shown (real ~4.3; slowed so the blades read on camera at 30 fps)
W_TAIL = 2.2
def heli_loc(t):
    x = V*t; y = -60*math.sin(x/700.0)
    return Vector((x, y, ALT + 0.0))
def pose(t):
    p = heli_loc(t); p2 = heli_loc(t + 0.2)
    yaw = math.atan2(p2.y - p.y, p2.x - p.x)
    bank = -math.radians(6)*math.cos(V*t/700.0)*0 + math.radians(2.0*math.sin(t*0.7))
    H.location = p; H.rotation_euler = (bank, math.radians(5.5), yaw)      # nose-down in fast forward flight
    ROT.rotation_euler = (0, 0, 2*math.pi*W_MAIN*t)
    TR.rotation_euler = (0, 2*math.pi*W_TAIL*t, 0)
    on = (t % 1.1) < 0.1
    for m in BEAC: m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 60 if on else 2
    bpy.context.view_layer.update(); mw = H.matrix_world.copy()
    T0, T1 = SHOTS[SHOT]; k = ease((t - T0)/(T1 - T0))
    if SHOT == "A":
        # air-to-air from the front left: the whole helicopter low over the treetops, valley behind
        cam_d.lens = lerp(38, 44, k)
        aim(mw @ Vector((lerp(19, 16, k), lerp(-17, -14, k), lerp(6.0, 4.5, k))), mw @ Vector((lerp(-1.0, 0.0, k), 0, 1.6)), t, math.radians(0.12), 2.2)
    elif SHOT == "B":
        # close on the nose from the front left, a bit above: roof blade + windshield
        cam_d.lens = lerp(30, 34, k)
        aim(mw @ Vector((lerp(10.5, 9.6, k), lerp(-4.6, -4.0, k), lerp(3.6, 3.3, k))), mw @ Vector((lerp(2.4, 2.8, k), 0, lerp(2.1, 1.9, k))), t, math.radians(0.25), 3.5)
    elif SHOT == "C":
        # low, in front and below: the chin blade and the bar down the glass
        cam_d.lens = lerp(28, 32, k)
        aim(mw @ Vector((lerp(10.0, 9.2, k), lerp(3.6, 3.0, k), lerp(-1.2, -0.9, k))), mw @ Vector((3.2, 0, lerp(0.8, 1.1, k))), t, math.radians(0.25), 3.5)
    elif SHOT == "D":
        # head-on, slow push in: both blades and the bar in one line
        cam_d.lens = lerp(50, 62, k)
        aim(mw @ Vector((lerp(32, 26, k), lerp(-2.0, -1.2, k), lerp(1.8, 1.6, k))), mw @ Vector((2.6, 0, 1.3)), t, math.radians(0.15), 2.5)
    else:
        # wide from behind and to the right: it races on down the valley into the sunset
        cam_d.lens = lerp(36, 40, k)
        aim(mw @ Vector((lerp(-24, -34, k), lerp(17, 21, k), lerp(7, 9, k))), mw @ Vector((lerp(4, 10, k), 0, 1.0)), t, math.radians(0.1), 2.0)

# ---------------- render ----------------
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_motion_blur = os.environ.get("MB", "1") == "1"; sc.render.motion_blur_shutter = float(os.environ.get("SHUT", "0.35")); sc.render.fps = FPS
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.25"))
# only the rotors get motion blur


ANIM = [H, cam, ROT, TR]
def screen(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return (v.x*RES[0], (1-v.y)*RES[1], v.z)
def shot_for(t):
    for k, (a, b) in SHOTS.items():
        if a <= t < b: return k
    return list(SHOTS)[-1]
def setup(i):
    global SHOT
    SHOT = shot_for(i/FPS)
    for o in ANIM: o.animation_data_clear()
    cam_d.animation_data_clear()
    for df in (-0.5, 0.0, 0.5):
        f = i + df; pose(f/FPS); bpy.context.view_layer.update()
        for o in ANIM:
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        cam_d.keyframe_insert("lens", frame=f)
    pose(i/FPS)
    sc.frame_set(i); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(int(round(t*FPS))); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS)):
        t = i/FPS; SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
        mw = H.matrix_world
        meta[i] = {"heli": screen(mw @ Vector((0, 0, 1))), "up": screen(mw @ UPC), "lo": screen(mw @ LOC), "bar": screen(mw @ BAR)}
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

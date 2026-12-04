import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

# ================= Quiz #46 - Space Shuttle external tank is orange because it's unpainted foam =================
FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOTS = {k: tuple(v) for k, v in json.load(open(f"{QDIR}/shots.json")).items()}
TIMES = json.load(open(f"{QDIR}/times.json"))      # T_SSME, T_LIFT, T_SEP, T_WHITE0, T_WHITE1
END = max(b for a, b in SHOTS.values())
SHOT = "A"

def ease(x):
    x = max(0, min(1, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rnd = random.Random(46)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'

def principled(name, color, rough=0.4, metal=0.0, coat=0.0, emit=None, estr=0):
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
def smooth(ob):
    for p in ob.data.polygons: p.use_smooth = True

STK = bpy.data.objects.new("STK", None); sc.collection.objects.link(STK)
def kid(ob, m=None, sm=True, parent=None):
    if m: ob.data.materials.append(m)
    if sm: smooth(ob)
    ob.parent = parent or STK; return ob

def lathe(name, prof, seg=64, cx=0.0, cy=0.0):
    bm = bmesh.new(); rings = []
    for (z, r) in prof:
        rings.append([bm.verts.new((cx + r*math.cos(2*math.pi*i/seg), cy + r*math.sin(2*math.pi*i/seg), z)) for i in range(seg)])
    for j in range(len(rings)-1):
        for i in range(seg):
            bm.faces.new([rings[j][i], rings[j][(i+1) % seg], rings[j+1][(i+1) % seg], rings[j+1][i]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

# ---- external tank foam: orange (with white crossfade for STS-1 look)
M_ET = bpy.data.materials.new("foam"); M_ET.use_nodes = True; nt = M_ET.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
tc = nt.nodes.new("ShaderNodeTexCoord")
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.35; n1.inputs["Detail"].default_value = 8
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
r1 = nt.nodes.new("ShaderNodeValToRGB"); cr = r1.color_ramp
cr.elements[0].position = 0.3; cr.elements[0].color = (0.36, 0.11, 0.025, 1)
cr.elements[1].position = 0.75; cr.elements[1].color = (0.55, 0.19, 0.05, 1)
nt.links.new(n1.outputs["Fac"], r1.inputs[0])
WMIX = nt.nodes.new("ShaderNodeMix"); WMIX.data_type = 'RGBA'; WMIX.inputs["Factor"].default_value = 0.0
WMIX.inputs[7].default_value = (0.78, 0.78, 0.76, 1)
nt.links.new(r1.outputs[0], WMIX.inputs[6]); nt.links.new(WMIX.outputs[2], b.inputs["Base Color"])
n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 9.0; n2.inputs["Detail"].default_value = 6
nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.02
nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

M_WHITE = principled("white", (0.8, 0.8, 0.78), 0.45)
M_SRB = principled("srb", (0.78, 0.78, 0.76), 0.5)
M_BLACK = principled("tiles", (0.025, 0.025, 0.027), 0.7)
M_GREY = principled("grey", (0.25, 0.25, 0.26), 0.5)
M_GLASS = principled("glass", (0.01, 0.01, 0.012), 0.05, coat=1.0)
M_METAL = principled("metal", (0.55, 0.55, 0.56), 0.3, 1.0)
M_BELL = principled("bell", (0.35, 0.33, 0.32), 0.35, 1.0)

# ---- external tank (axis z, centre x=0,y=0) bottom z=5, 46.9 m long, r 4.2
ETR = 4.2; ET0 = 5.0; ET1 = ET0 + 46.9
prof = [(ET0 - 0.6, 0.3), (ET0 - 0.5, 2.6), (ET0 - 0.25, 3.7), (ET0, 4.15), (ET0 + 0.3, ETR)]
zc = ET0 + 31.0
for k in range(17):
    u = k/16; z = zc + u*(ET1 - zc)
    r = ETR*math.sqrt(max(0, 1 - u**1.6))*0.98 + 0.25*u
    prof.append((z, max(r, 0.3)))
et = lathe("et", [(z, r) for z, r in prof], 72)
ET = bpy.data.objects.new("ETroot", None); sc.collection.objects.link(ET); ET.parent = STK
kid(et, M_ET, parent=ET)
# intertank (ribbed, a bit darker) + nose spike + feed line + bipod
M_IT = bpy.data.materials.new("intertank"); M_IT.use_nodes = True; nt = M_IT.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8
tcI = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1.6; wv.wave_type = 'RINGS'
nt.links.new(tcI.outputs["Object"], wv.inputs["Vector"])
mI = nt.nodes.new("ShaderNodeMix"); mI.data_type = 'RGBA'
mI.inputs[6].default_value = (0.3, 0.09, 0.02, 1); mI.inputs[7].default_value = (0.62, 0.62, 0.6, 1)
nt.links.new(WMIX.outputs[2] if False else wv.outputs["Fac"], b.inputs["Roughness"])
IT_MIX = mI; nt.links.new(mI.outputs[2], b.inputs["Base Color"])
bpI = nt.nodes.new("ShaderNodeBump"); bpI.inputs["Strength"].default_value = 0.5
nt.links.new(wv.outputs["Fac"], bpI.inputs["Height"]); nt.links.new(bpI.outputs["Normal"], b.inputs["Normal"])
bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=ETR + 0.04, depth=6.8, location=(0, 0, ET0 + 26.5))
kid(bpy.context.object, M_IT, parent=ET)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.3, radius2=0.03, depth=1.6, location=(0, 0, ET1 + 0.7))
kid(bpy.context.object, M_METAL, parent=ET)
for (x, y) in ((2.6, 3.4),):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.28, depth=24, location=(x, y, ET0 + 14))
    kid(bpy.context.object, M_ET, parent=ET)
# ---- solid rocket boosters at y = +-6.75
SRBS = []
for s in (-1, 1):
    y = s*6.75
    prof = [(0.0, 2.65), (0.6, 2.55), (3.6, 1.93), (4.0, 1.86)]
    for z in (8, 14, 20, 26, 32, 38): prof += [(z - 0.15, 1.86), (z, 1.9), (z + 0.15, 1.86)]
    prof += [(39.6, 1.86), (41.0, 1.6), (42.6, 1.1), (44.0, 0.55), (45.0, 0.2), (45.5, 0.05)]
    o = lathe(f"srb{s}", prof, 56, 0, y); kid(o, M_SRB)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.25, depth=1.2, location=(0, y, -0.4))
    kid(bpy.context.object, M_BELL); SRBS.append(bpy.context.object)
    SRBS.append(o)
    for z in (9.0, 40.0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, s*4.9, z)); c = bpy.context.object; c.scale = (0.4, 1.6, 0.4); kid(c, M_METAL); SRBS.append(c)

# ---- orbiter on the +X side, belly toward the tank, nose up (+z)
ORB = bpy.data.objects.new("ORB", None); sc.collection.objects.link(ORB); ORB.parent = STK
XB = 5.4; HD = 2.75; HW = 2.6; XC = XB + HD
OP = [(5.2, 2.55, 2.7, 0.0), (8, HW, HD, 0), (30.0, HW, HD, 0), (32.5, 2.52, 2.68, -0.05), (34.5, 2.35, 2.45, -0.15),
      (36.0, 2.05, 2.1, -0.3), (37.2, 1.62, 1.62, -0.45), (38.1, 1.1, 1.1, -0.62), (38.7, 0.55, 0.62, -0.8), (39.0, 0.12, 0.2, -0.95)]
EXO = 3.0
prof = []
for p, q in zip(OP[:-1], OP[1:]):
    n = max(1, int((q[0] - p[0])/0.35))
    for k in range(n): prof.append(tuple(lerp(p[j], q[j], k/n) for j in range(4)))
prof.append(OP[-1])
bm = bmesh.new(); SEG = 56; rings = []
for (z, hw, hd, dx) in prof:
    ring = []
    for i in range(SEG):
        a = 2*math.pi*i/SEG; c, s_ = math.cos(a), math.sin(a)
        x = XC + dx + hd*math.copysign(abs(c)**(2/EXO), c); y = hw*math.copysign(abs(s_)**(2/EXO), s_)
        ring.append(bm.verts.new((x, y, z)))
    rings.append(ring)
for j in range(len(rings)-1):
    for i in range(SEG):
        f = bm.faces.new([rings[j][i], rings[j][(i+1) % SEG], rings[j+1][(i+1) % SEG], rings[j+1][i]])
        c = f.calc_center_median(); z = c.z
        dx = 0
        idx = 0
        if c.x < XC - HD*0.3: idx = 1                                   # black belly / lower sides
        if 34.3 < z < 36.6 and c.x > XC + 0.6 and abs(c.y) < 1.9: idx = 2  # cockpit windows
        if z > 38.2: idx = 3                                            # grey nose cap
        f.material_index = idx
bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
me = bpy.data.meshes.new("orb"); bm.to_mesh(me); bm.free()
orb = bpy.data.objects.new("orb", me); sc.collection.objects.link(orb)
for m in (M_WHITE, M_BLACK, M_GLASS, M_GREY): orb.data.materials.append(m)
kid(orb, parent=ORB)
# payload bay door seam
bpy.ops.mesh.primitive_cube_add(size=1, location=(XC + HD + 0.01, 0, 19)); c = bpy.context.object; c.scale = (0.03, 0.08, 21); kid(c, M_GREY, parent=ORB)
def plate(name, pts2d, x, thick, m, plane="YZ"):
    vs = [Vector((x, p[0], p[1])) if plane == "YZ" else Vector((p[0], 0, p[1])) for p in pts2d]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], [list(range(len(vs)))])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    sd = o.modifiers.new("s", 'SOLIDIFY'); sd.thickness = thick; sd.offset = 0
    bv = o.modifiers.new("b", 'BEVEL'); bv.width = thick*0.4; bv.segments = 2
    o.data.materials.append(m); return kid(o, parent=ORB)
for s in (-1, 1):
    wing = [(s*2.4, 27.5), (s*3.3, 21.0), (s*11.9, 8.6), (s*11.9, 6.6), (s*11.2, 5.6), (s*2.4, 5.6)]
    plate(f"wingb{s}", wing, XB + 0.45, 0.7, M_BLACK)
    plate(f"wingw{s}", [(p[0]*0.98, p[1] - 0.1) for p in wing], XB + 0.83, 0.06, M_WHITE)
    # wing leading edge (grey RCC)
    a, b2 = Vector((XB + 0.45, s*3.3, 21.0)), Vector((XB + 0.45, s*11.9, 8.6))
    mid = (a + b2)/2; L = (b2 - a).length
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.38, depth=L, location=mid)
    o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (b2 - a).to_track_quat('Z', 'X'); kid(o, M_GREY, parent=ORB)
    # OMS pods
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(XC + 2.0, s*1.75, 9.0))
    o = bpy.context.object; o.scale = (0.95, 0.95, 4.2); kid(o, M_WHITE, parent=ORB)
# vertical tail (sticks out +X, at the aft end)
plate("fin", [(XC + HD - 0.2, 4.2), (XC + HD - 0.2, 13.5), (XC + HD + 7.4, 7.6), (XC + HD + 7.4, 5.1), (XC + HD + 0.5, 3.8)], 0, 0.55, M_WHITE, plane="XZ")
# body flap + 3 main engines + OMS nozzles
bpy.ops.mesh.primitive_cube_add(size=1, location=(XB + 0.8, 0, 4.5)); c = bpy.context.object; c.scale = (0.5, 5.0, 2.2); kid(c, M_BLACK, parent=ORB)
SSME = [(XC + 1.6, 0.0), (XC - 0.6, -1.35), (XC - 0.6, 1.35)]
for (x, y) in SSME:
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.15, radius2=0.45, depth=3.0, end_fill_type='NOTHING', location=(x, y, 3.8))
    o = bpy.context.object; sd = o.modifiers.new("s", 'SOLIDIFY'); sd.thickness = 0.05; kid(o, M_BELL, parent=ORB)
for s in (-1, 1):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.5, radius2=0.25, depth=1.0, end_fill_type='NOTHING', location=(XC + 2.0, s*1.75, 4.3))
    kid(bpy.context.object, M_BELL, parent=ORB)
# attach struts orbiter <-> tank
for (y, z) in ((-1.3, 8.0), (1.3, 8.0), (0, 33.5)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.16, depth=1.6, location=(ETR + 0.6, y, z), rotation=(0, math.pi/2, 0))
    kid(bpy.context.object, M_METAL, parent=ET)

# ---- engine flames (3 SSMEs: bluish, SRBs: blinding orange-white) - emission, transparent edges
def flame_mat(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em.inputs["Color"].default_value = (*col, 1); em.inputs["Strength"].default_value = strength
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.55
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"]); return m, em
M_FS, EM_S = flame_mat("fl_ssme", (0.75, 0.6, 1.0), 0.0)
M_FB, EM_B = flame_mat("fl_srb", (1.0, 0.55, 0.22), 0.0)
FLAMES = []
for (x, y) in SSME:
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.7, radius2=1.05, depth=9.0, location=(x, y, 2.3 - 4.5))
    o = bpy.context.object; kid(o, M_FS, parent=ORB); o.visible_shadow = False; FLAMES.append(o)
for s in (-1, 1):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.9, radius2=3.2, depth=44.0, location=(0, s*6.75, -1.0 - 22.0))
    o = bpy.context.object; kid(o, M_FB); o.visible_shadow = False; FLAMES.append(o)
FL_LIGHT = bpy.data.lights.new("flame", 'POINT'); FL_LIGHT.energy = 0; FL_LIGHT.color = (1.0, 0.6, 0.3); FL_LIGHT.shadow_soft_size = 6
FLL = bpy.data.objects.new("flameL", FL_LIGHT); sc.collection.objects.link(FLL); FLL.parent = STK; FLL.location = (0, 0, -14)

# ---------------- launch pad ----------------
PAD = []
def pbox(loc, scale, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = scale
    if bevel: bv = o.modifiers.new("b", 'BEVEL'); bv.width = bevel
    o.data.materials.append(m); PAD.append(o); return o
M_MLP = principled("mlp", (0.22, 0.22, 0.23), 0.8)
M_CONC = principled("concrete", (0.5, 0.48, 0.44), 0.85)
M_TOWER = principled("tower", (0.38, 0.14, 0.07), 0.6, 0.3)
M_GROUND = bpy.data.materials.new("ground"); M_GROUND.use_nodes = True; nt = M_GROUND.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
tcG = nt.nodes.new("ShaderNodeTexCoord"); gn = nt.nodes.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 0.02; gn.inputs["Detail"].default_value = 10
nt.links.new(tcG.outputs["Object"], gn.inputs["Vector"])
gr = nt.nodes.new("ShaderNodeValToRGB"); cr = gr.color_ramp
cr.elements[0].position = 0.4; cr.elements[0].color = (0.05, 0.07, 0.025, 1); cr.elements[1].position = 0.65; cr.elements[1].color = (0.2, 0.18, 0.09, 1)
nt.links.new(gn.outputs["Fac"], gr.inputs[0]); nt.links.new(gr.outputs[0], b.inputs["Base Color"])
# mobile launcher platform (top at z=-1), pedestals, pad hardstand
pbox((0, 0, -4.8), (49, 41, 7.6), M_MLP, 0.2)
for s in (-1, 1):
    pbox((0, s*6.75, -0.6), (6, 6, 0.8), M_MLP)
pbox((0, 0, -13.5), (120, 120, 10), M_CONC, 0.5)
bpy.ops.mesh.primitive_plane_add(size=30000, location=(0, 0, -18)); g = bpy.context.object; g.data.materials.append(M_GROUND); PAD.append(g)
bpy.ops.mesh.primitive_plane_add(size=60000, location=(18000, 0, -18.3)); g = bpy.context.object; g.data.materials.append(principled("sea", (0.02, 0.04, 0.06), 0.08, coat=0.6)); PAD.append(g)
# fixed service structure: lattice tower on the -X side behind the tank, with crew access arm
TX, TY = -14.0, 0.0
def beam(p, q, r, m):
    p, q = Vector(p), Vector(q); L = (q - p).length
    bpy.ops.mesh.primitive_cube_add(size=1, location=(p + q)/2); o = bpy.context.object
    o.scale = (r, r, L); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (q - p).to_track_quat('Z', 'X')
    o.data.materials.append(m); PAD.append(o); return o
TW = 12.0; TH = 75.0
cs = [(TX - TW/2, TY - TW/2), (TX + TW/2, TY - TW/2), (TX + TW/2, TY + TW/2), (TX - TW/2, TY + TW/2)]
for (x, y) in cs: beam((x, y, -1), (x, y, TH), 0.7, M_TOWER)
lv = list(range(0, int(TH) + 1, 6))
for z in lv:
    for a_, b_ in zip(cs, cs[1:] + cs[:1]): beam((a_[0], a_[1], z), (b_[0], b_[1], z), 0.45, M_TOWER)
for z0, z1 in zip(lv[:-1], lv[1:]):
    for k, (a_, b_) in enumerate(zip(cs, cs[1:] + cs[:1])):
        if (z0//6 + k) % 2: beam((a_[0], a_[1], z0), (b_[0], b_[1], z1), 0.3, M_TOWER)
        else: beam((b_[0], b_[1], z0), (a_[0], a_[1], z1), 0.3, M_TOWER)
beam((TX, TY, TH), (TX, TY, TH + 24), 0.6, M_TOWER)                         # lightning mast
for z in (18, 42, 60):
    pbox((TX, TY, z + 3), (TW - 1, TW - 1, 0.4), M_MLP)                      # floors
ARM = beam((TX + TW/2, TY - 3.5, 36.5), (XC + 1.0 - 1.0, -3.5, 36.5), 1.6, M_GREY)   # crew access arm to the hatch
pbox((TX - TW/2 - 3, TY, 30), (4, 6, 60), M_MLP)                             # elevator / utility shaft

# ---- exhaust clouds (opaque billows, grow after SRB ignition)
M_SMK = bpy.data.materials.new("smoke"); M_SMK.use_nodes = True; nt = M_SMK.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.5, 0.48, 0.46, 1); b.inputs["Roughness"].default_value = 1.0
b.inputs["Subsurface Weight"].default_value = 0.15
tcS = nt.nodes.new("ShaderNodeTexCoord"); nS = nt.nodes.new("ShaderNodeTexNoise"); nS.inputs["Scale"].default_value = 6.0; nS.inputs["Detail"].default_value = 10; nS.inputs["Roughness"].default_value = 0.65
nt.links.new(tcS.outputs["Object"], nS.inputs["Vector"])
bS = nt.nodes.new("ShaderNodeBump"); bS.inputs["Strength"].default_value = 0.9; bS.inputs["Distance"].default_value = 0.15
nt.links.new(nS.outputs["Fac"], bS.inputs["Height"]); nt.links.new(bS.outputs["Normal"], b.inputs["Normal"])
rS = nt.nodes.new("ShaderNodeValToRGB"); rS.color_ramp.elements[0].color = (0.28, 0.27, 0.26, 1); rS.color_ramp.elements[1].color = (0.62, 0.6, 0.58, 1)
nt.links.new(nS.outputs["Fac"], rS.inputs[0]); nt.links.new(rS.outputs[0], b.inputs["Base Color"])
tex = bpy.data.textures.new("cl", 'CLOUDS'); tex.noise_scale = 0.28; tex.noise_depth = 3
PUFFS = []
for k in range(110):
    side = 1 if k % 2 else -1
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0, 0, -500))
    o = bpy.context.object; d = o.modifiers.new("d", 'DISPLACE'); d.texture = tex; d.strength = 0.6
    o.data.materials.append(M_SMK); smooth(o)
    PUFFS.append((o, side, rnd.uniform(0, 2.4), rnd.uniform(-0.45, 0.45), rnd.uniform(0.6, 1.4)))

# ---- Earth (spherical cap) for the space shot
RE = 6371000.0; ALT_SP = 110000.0
bm = bmesh.new(); NG = 160; CAP = 1700000.0; vs = []
for j in range(NG + 1):
    row = []
    for i in range(NG + 1):
        u = (i/NG*2 - 1); v = (j/NG*2 - 1)
        x = math.copysign(abs(u)**1.4, u)*CAP; y = math.copysign(abs(v)**1.4, v)*CAP
        d = Vector((x, y, 0)); a = d.length/RE
        if d.length > 0: d.normalize()
        p = Vector((d.x*RE*math.sin(a), d.y*RE*math.sin(a), RE*math.cos(a) - RE - ALT_SP))
        row.append(bm.verts.new(p))
    vs.append(row)
for j in range(NG):
    for i in range(NG): bm.faces.new([vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]])
me = bpy.data.meshes.new("earth"); bm.to_mesh(me); bm.free()
EARTH = bpy.data.objects.new("earth", me); sc.collection.objects.link(EARTH); smooth(EARTH)
M_E = bpy.data.materials.new("earthm"); M_E.use_nodes = True; nt = M_E.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.6
tcE = nt.nodes.new("ShaderNodeTexCoord"); cn = nt.nodes.new("ShaderNodeTexNoise"); cn.inputs["Scale"].default_value = 6e-6; cn.inputs["Detail"].default_value = 12; cn.inputs["Roughness"].default_value = 0.62
nt.links.new(tcE.outputs["Object"], cn.inputs["Vector"])
cR = nt.nodes.new("ShaderNodeValToRGB"); cr = cR.color_ramp
cr.elements[0].position = 0.5; cr.elements[0].color = (0.01, 0.035, 0.09, 1); cr.elements[1].position = 0.62; cr.elements[1].color = (0.9, 0.9, 0.92, 1)
nt.links.new(cn.outputs["Fac"], cR.inputs[0]); nt.links.new(cR.outputs[0], b.inputs["Base Color"])
EARTH.data.materials.append(M_E)
# atmosphere limb: thin emissive shell
bm = bmesh.new(); vs = []
for j in range(NG + 1):
    row = []
    for i in range(NG + 1):
        u = (i/NG*2 - 1); v = (j/NG*2 - 1)
        x = math.copysign(abs(u)**1.4, u)*CAP*1.02; y = math.copysign(abs(v)**1.4, v)*CAP*1.02
        d = Vector((x, y, 0)); a = d.length/(RE + 60000)
        if d.length > 0: d.normalize()
        row.append(bm.verts.new(Vector((d.x*(RE + 60000)*math.sin(a), d.y*(RE + 60000)*math.sin(a), (RE + 60000)*math.cos(a) - RE - ALT_SP))))
    vs.append(row)
for j in range(NG):
    for i in range(NG): bm.faces.new([vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]])
me = bpy.data.meshes.new("atmo"); bm.to_mesh(me); bm.free()
ATMO = bpy.data.objects.new("atmo", me); sc.collection.objects.link(ATMO); smooth(ATMO)
M_A = bpy.data.materials.new("atmom"); M_A.use_nodes = True; nt = M_A.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.25, 0.5, 1.0, 1); em.inputs["Strength"].default_value = 1.6
tr = nt.nodes.new("ShaderNodeBsdfTransparent"); lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.06
pw = nt.nodes.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0
nt.links.new(lw.outputs["Facing"], pw.inputs[0])
mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(pw.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], out.inputs["Surface"]); ATMO.data.materials.append(M_A)
ATMO.visible_shadow = False

# ---------------- sky / sun ----------------
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True; nt = wo.node_tree
bg = nt.nodes["Background"]
sky = nt.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
SUNEL = float(os.environ.get("SUNEL", "3.5")); SUNROT = float(os.environ.get("SUNROT", "100"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT)
sky.altitude = 100; sky.air_density = 1.0; sky.aerosol_density = 4.5; sky.sun_intensity = 0.6
SKYMIX = nt.nodes.new("ShaderNodeMix"); SKYMIX.data_type = 'RGBA'; SKYMIX.inputs[7].default_value = (0.0, 0.0, 0.0, 1)
nt.links.new(sky.outputs[0], SKYMIX.inputs[6]); nt.links.new(SKYMIX.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 0.5
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 3.6; sun_d.color = (1.0, 0.7, 0.46); sun_d.angle = math.radians(0.7)
sun = bpy.data.objects.new("sun", sun_d); sc.collection.objects.link(sun)
def set_sun(el, rot):
    sky.sun_elevation = math.radians(el); sky.sun_rotation = math.radians(rot)
    sun.rotation_euler = Euler((math.radians(90 - el), 0, math.radians(180 - rot)))
set_sun(SUNEL, SUNROT)

# ---------------- camera ----------------
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 4e6; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.5):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.5):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

T_SSME, T_LIFT, T_SEP = TIMES["T_SSME"], TIMES["T_LIFT"], TIMES["T_SEP"]
T_W0, T_W1 = TIMES["T_WHITE0"], TIMES["T_WHITE1"]
SPACE_ROT = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_4x4()   # local X -> world Z (orbiter on top), local Z -> world Y
def pose(t):
    T0, T1 = SHOTS[SHOT]; k = ease((t - T0)/(T1 - T0))
    space = SHOT == "C"
    for o in PAD: o.hide_render = space
    EARTH.hide_render = ATMO.hide_render = not space
    for s_ in SRBS: s_.hide_render = space
    SKYMIX.inputs["Factor"].default_value = 1.0 if space else 0.0
    bg.inputs[1].default_value = 0.5
    # tank colour (white only in shot D before the switch)
    WMIX.inputs["Factor"].default_value = (1 - ease((t - T_W0)/(T_W1 - T_W0))) if SHOT == "D" else 0.0
    IT_MIX.inputs["Factor"].default_value = WMIX.inputs["Factor"].default_value
    ET.location = (0, 0, 0); ET.rotation_euler = (0, 0, 0)
    for o, *_ in PUFFS: o.hide_render = True
    lift = 0.0; ign_s = ign_b = 0.0
    if space:
        set_sun(40, 160); sun_d.color = (1, 0.97, 0.93); sun_d.energy = 4.5
        STK.matrix_world = SPACE_ROT; STK.location = (0, 0, 0)
        ds = max(0.0, t - T_SEP)
        ET.location = (-0.55*ds - 0.12*ds*ds, 0, 0.35*ds); ET.rotation_euler = (0, math.radians(-1.2*ds), math.radians(0.6*ds))
        ign_s = 0.0
        sky.sun_intensity = 0.0
    else:
        set_sun(SUNEL, SUNROT); sun_d.color = (1.0, 0.6, 0.36); sun_d.energy = 3.8; sky.sun_intensity = 0.6
        STK.matrix_world = Matrix.Identity(4)
        if SHOT == "B":
            ign_s = ease((t - T_SSME)/0.6); ign_b = ease((t - T_LIFT)/0.25)
            dl = max(0, t - T_LIFT); lift = 0.5*5.5*dl*dl
            STK.location = (0, 0, lift)
            for j, (o, side, delay, spread, sz) in enumerate(PUFFS):
                age = t - T_LIFT - delay*0.35
                if age <= 0: continue
                o.hide_render = False
                d_out = 14 + 46*(1 - math.exp(-age*0.45)) * (0.6 + 0.4*sz)
                o.location = (spread*30 + 8*math.sin(j), side*(18 + d_out), -10 + age*2.8*sz + 6*sz)
                r = (5 + age*4.5)*sz; o.scale = (r, r, r*0.8)
    EM_S.inputs["Strength"].default_value = 8*ign_s*(0.9 + 0.1*math.sin(t*40))
    EM_B.inputs["Strength"].default_value = 14*ign_b*(0.9 + 0.1*math.sin(t*53))
    for f in FLAMES: f.hide_render = (ign_s + ign_b) <= 0.001
    FL_LIGHT.energy = 6.0e6*ign_b + 2.0e5*ign_s
    bpy.context.view_layer.update()
    if SHOT == "A":
        # low and wide from the south-east: the whole stack and the tower in the evening light
        cam_d.lens = lerp(42, 50, k)
        aim(Vector((lerp(150, 135, k), lerp(140, 125, k), lerp(-8, -9, k))), Vector((0, 0, lerp(30, 28, k))), t, math.radians(0.05), 1.5)
    elif SHOT == "B":
        # long lens from the perimeter, tilting up with the climbing stack
        cam_d.lens = lerp(55, 48, k)
        tz = 26 + lift*0.92
        aim(Vector((210, 190, -9)), Vector((0, 0, tz)), t, math.radians(0.06 + 0.25*ign_b*math.exp(-max(0, t - T_LIFT - 0.5)*0.6)), 6.0)
    elif SHOT == "C":
        # orbiting in space beside the stack, tank falls away below
        cam_d.lens = lerp(30, 34, k)
        aim(Vector((lerp(46, 52, k), lerp(-30, -22, k), lerp(16, 12, k))), Vector((0, lerp(18, 20, k), lerp(2, -2, k))), t, math.radians(0.05), 1.2)
    else:
        # back on the pad: close on the tank (white -> orange), slow push in
        cam_d.lens = lerp(40, 48, k)
        aim(Vector((lerp(74, 64, k), lerp(-100, -88, k), lerp(-6, -4, k))), Vector((0, 0, lerp(30, 33, k))), t, math.radians(0.05), 1.5)

# ---------------- render ----------------
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_motion_blur = False; sc.render.fps = FPS
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.75"))

def screen(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return (v.x*RES[0], (1-v.y)*RES[1], v.z)
def shot_for(t):
    for k, (a, b) in SHOTS.items():
        if a <= t < b: return k
    return list(SHOTS)[-1]
def setup(i):
    global SHOT
    SHOT = shot_for(i/FPS); pose(i/FPS); sc.frame_set(i); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(int(round(t*FPS))); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS)):
        t = i/FPS; SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
        meta[i] = {"tank": screen(ET.matrix_world @ Vector((0, 0, 30))), "orb": screen(ORB.matrix_world @ Vector((XC, 0, 22))),
                   "top": screen(ET.matrix_world @ Vector((0, 0, ET1)))}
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

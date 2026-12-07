import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #51 - shock diamonds in a fighter's afterburner plume: dusk, runway, twin-engine jet goes to full afterburner
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 6.6), "B": (6.6, 16.6), "C": (16.6, 29.0), "D": (29.0, 34.0)}
END = SHOTS["D"][1]
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)
GEARH = 1.75
HOOK_DX = -5.2
def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(51)
def principled(name, color, rough=0.5, metal=0.0, coat=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
def box(name, size, loc, mat, parent=None, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size; o.data.materials.append(mat)
    if rot: o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def noisy(name, col, rough, scale=0.3, amt=0.35, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if rough > 0.9: b.inputs["Specular IOR Level"].default_value = 0.15
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs["Factor"].default_value = amt
    mix.inputs[6].default_value = (*col, 1); nt.links.new(nz.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    return m

# ------------------------------------------------------------------ fighter jet (nose at +X, origin = main gear contact point raised by GEARH)
M_JET = noisy("jetpaint", (0.16, 0.175, 0.19), 0.45, scale=1.2, amt=0.22)
M_JETD = principled("jetdark", (0.14, 0.15, 0.17), 0.5)
M_GLASS = principled("canopy", (0.02, 0.025, 0.03), 0.04, coat=1.0)
M_NOZ = principled("nozzle", (0.12, 0.11, 0.10), 0.35, 0.9)
M_TIRE = principled("tire", (0.02, 0.02, 0.02), 0.8)
M_STRUT = principled("strut", (0.75, 0.75, 0.76), 0.3, 0.8)
M_HOOK = principled("hook", (0.8, 0.8, 0.78), 0.4, 0.6)
GLOWS = []
def glow_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.name = "em"
    em.inputs["Color"].default_value = (1.0, 0.42, 0.12, 1); em.inputs["Strength"].default_value = 5
    nt.links.new(em.outputs[0], out.inputs[0]); return m
def plume_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.name = "em"; em.inputs["Color"].default_value = (1.0, 0.38, 0.1, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sp.inputs[0])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.5
    nt.links.new(sp.outputs["Z"], pw.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.name = "k"; mul.inputs[1].default_value = 1.0
    nt.links.new(pw.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs[0])
    return m
M_GLOW = glow_mat("glow"); M_PLUME = plume_mat("plume")

def make_jet(name, hook=True, gear=True, plume=True):
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    def add(o, m, sm=True):
        o.data.materials.append(m); o.parent = root
        if sm: smooth(o)
        return o
    # fuselage loft: (x, half-width, half-height, zc)
    prof = [(9.6, 0.05, 0.05, 0.55), (9.0, 0.30, 0.28, 0.50), (8.0, 0.55, 0.50, 0.50), (6.5, 0.72, 0.70, 0.55),
            (4.5, 0.90, 0.95, 0.65), (2.5, 1.40, 0.95, 0.6), (0.0, 1.5, 0.95, 0.55), (-3.0, 1.5, 0.90, 0.55),
            (-5.5, 1.38, 0.78, 0.5), (-7.0, 1.22, 0.66, 0.5), (-7.6, 1.15, 0.6, 0.5)]
    bm = bmesh.new(); seg = 32; rings = []
    for x, hw, hh, zc in prof:
        ring = []
        for i in range(seg):
            a = 2*math.pi*i/seg; c, s = math.cos(a), math.sin(a)
            # squarish cross-section
            sx = math.copysign(abs(c)**0.7, c); sz = math.copysign(abs(s)**0.85, s)
            ring.append(bm.verts.new((x, hw*sx, zc + hh*sz)))
        rings.append(ring)
    for j in range(len(rings)-1):
        for i in range(seg):
            bm.faces.new([rings[j][i], rings[j][(i+1) % seg], rings[j+1][(i+1) % seg], rings[j+1][i]])
    bm.faces.new(rings[0]); bm.faces.new(list(reversed(rings[-1])))
    me = bpy.data.meshes.new(name+"_fus"); bm.to_mesh(me); bm.free()
    fus = bpy.data.objects.new(name+"_fus", me); coll.objects.link(fus); add(fus, M_JET)
    # canopy
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(4.6, 0, 1.35))
    c = bpy.context.object; c.scale = (2.0, 0.6, 0.75); add(c, M_GLASS)
    # radome tip darker
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.32, radius2=0.04, depth=0.9, location=(9.3, 0, 0.53), rotation=(0, math.radians(90), 0))
    add(bpy.context.object, M_JETD)
    # wings / LEX / stabs as thin extruded polygons
    def plate(pts, z, thick, m, nm, mirror=True, rotx=0.0):
        for s in ((1, -1) if mirror else (1,)):
            bm = bmesh.new()
            top = [bm.verts.new((x, s*y, z+thick/2)) for x, y in pts]
            bot = [bm.verts.new((x, s*y, z-thick/2)) for x, y in pts]
            bm.faces.new(top if s > 0 else list(reversed(top))); bm.faces.new(list(reversed(bot)) if s > 0 else bot)
            n = len(pts)
            for i in range(n):
                f = [top[i], bot[i], bot[(i+1) % n], top[(i+1) % n]]
                bm.faces.new(f if s > 0 else list(reversed(f)))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
            o = bpy.data.objects.new(nm, me); coll.objects.link(o); add(o, m, sm=False)
            if rotx: o.rotation_euler = (s*rotx, 0, 0)
    plate([(2.0, 1.2), (-3.6, 1.2), (-4.6, 6.2), (-3.4, 6.2)], 0.45, 0.14, M_JET, name+"_wing")
    plate([(6.5, 0.6), (2.0, 1.25), (-0.5, 1.3), (0.5, 0.6)], 0.62, 0.08, M_JET, name+"_lex")
    plate([(-5.6, 1.0), (-7.9, 1.0), (-8.4, 3.4), (-7.6, 3.4)], 0.35, 0.09, M_JET, name+"_stab")
    # twin canted fins
    for s in (1, -1):
        bm = bmesh.new()
        pts = [(-3.2, 0.0), (-6.9, 0.0), (-7.6, 3.4), (-6.3, 3.4)]
        th = 0.08
        top = [bm.verts.new((x, th/2, z)) for x, z in pts]; bot = [bm.verts.new((x, -th/2, z)) for x, z in pts]
        bm.faces.new(top); bm.faces.new(list(reversed(bot)))
        for i in range(4): bm.faces.new([top[i], bot[i], bot[(i+1) % 4], top[(i+1) % 4]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name+"_fin"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name+"_fin", me); coll.objects.link(o); add(o, M_JET, sm=False)
        o.location = (0, s*1.0, 1.15); o.rotation_euler = (s*math.radians(-20), 0, 0)
    # intakes
    for s in (1, -1):
        box(name+"_intake", (2.2, 0.55, 0.75), (1.4, s*1.55, 0.05), M_JETD, root)
    # nozzles + glow + plume
    for s in (1, -1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.48, depth=1.0, location=(-8.0, s*0.55, 0.45), rotation=(0, math.radians(90), 0))
        add(bpy.context.object, M_NOZ)
        bpy.ops.mesh.primitive_circle_add(vertices=24, radius=0.40, fill_type='NGON', location=(-8.45, s*0.55, 0.45), rotation=(0, math.radians(-90), 0))
        add(bpy.context.object, M_GLOW, sm=False)
        if plume:
            bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.15, radius2=0.42, depth=4.5, location=(-10.7, s*0.55, 0.45), rotation=(0, math.radians(-90), 0))
            p = bpy.context.object; p.name = name+"_plume"; add(p, M_PLUME)
    # gear
    if gear:
        for (x, y, r, w) in ((-0.6, 1.6, 0.52, 0.36), (-0.6, -1.6, 0.52, 0.36), (6.6, 0.0, 0.36, 0.26)):
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=w, location=(x, y, -GEARH + r), rotation=(math.radians(90), 0, 0))
            add(bpy.context.object, M_TIRE)
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.13, depth=GEARH - r + 0.4, location=(x, y*0.85, (-GEARH + r)/2 + 0.1))
            add(bpy.context.object, M_STRUT, sm=False)
    hk = None
    if hook:
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.07, depth=1.0, location=(0, 0, 0))
        hk = bpy.context.object; hk.name = name+"_hook"; add(hk, M_HOOK, sm=False)
        a = Vector((-6.2, 0, -0.2)); b = Vector((HOOK_DX, 0, -GEARH + 0.05))
        hk.location = (a+b)/2; hk.scale = (1, 1, (b-a).length)
        hk.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler()
    return root, hk

JET, _ = make_jet("jet", hook=False, gear=True, plume=False)
NOZ = [Vector((-8.5, s*0.55, 0.45)) for s in (1, -1)]

# ------------------------------------------------------------------ afterburner flame + diamonds (local to the jet, extend along -X)
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    return m, nt
def M(nt, op, a, b=None):
    n_ = nt.nodes.new("ShaderNodeMath"); n_.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n_.inputs[i].default_value = v
        else: nt.links.new(v, n_.inputs[i])
    return n_.outputs[0]
FL = 9.0      # flame length
SP = 1.05     # diamond spacing
D0 = 0.75     # first diamond behind the nozzle exit
def flame_mat():
    m, nt = node_mat("flame")
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
    d = M(nt, 'MULTIPLY', sp.outputs["X"], -1.0/FL)                       # 0 at nozzle, 1 at tip
    ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
    cr.elements[0].color = (1.0, 0.55, 0.24, 1); cr.elements[1].color = (0.55, 0.30, 0.65, 1); cr.elements[1].position = 1.0
    e = cr.elements.new(0.3); e.color = (1.0, 0.40, 0.28, 1)
    nt.links.new(d, ramp.inputs[0]); nt.links.new(ramp.outputs[0], em.inputs["Color"])
    fall = M(nt, 'POWER', M(nt, 'MAXIMUM', M(nt, 'SUBTRACT', 1.0, d), 0.0), 1.6)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    core = M(nt, 'POWER', M(nt, 'SUBTRACT', 1.0, lw.outputs["Facing"]), 2.2)
    # faint banding that follows the diamond pattern
    ph = M(nt, 'MULTIPLY', M(nt, 'SUBTRACT', M(nt, 'MULTIPLY', sp.outputs["X"], -1.0), D0), 2*math.pi/SP)
    band = M(nt, 'ADD', 0.75, M(nt, 'MULTIPLY', M(nt, 'POWER', M(nt, 'MAXIMUM', M(nt, 'COSINE', ph), 0.0), 4.0), 0.6))
    s_ = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', fall, core), band)
    k = nt.nodes.new("ShaderNodeValue"); k.name = "K"; k.outputs[0].default_value = 0.0
    nt.links.new(M(nt, 'MULTIPLY', s_, k.outputs[0]), em.inputs["Strength"])
    nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs[0])
    return m
def diamond_mat():
    m, nt = node_mat("diamond")
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.72, 0.42, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    core = M(nt, 'POWER', M(nt, 'SUBTRACT', 1.0, lw.outputs["Facing"]), 3.0)
    oi = nt.nodes.new("ShaderNodeObjectInfo"); sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(oi.outputs["Color"], sep.inputs[0])
    k = nt.nodes.new("ShaderNodeValue"); k.name = "K"; k.outputs[0].default_value = 0.0
    nt.links.new(M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', core, sep.outputs[0]), k.outputs[0]), em.inputs["Strength"])
    nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs[0])
    return m
M_FLAME = flame_mat(); M_DIA = diamond_mat()
def lathe(name, prof, mat, parent, loc, seg=40):
    bm = bmesh.new(); rings = []
    for d, r in prof:
        rings.append([bm.verts.new((-d, r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg))) for i in range(seg)])
    for j in range(len(rings) - 1):
        for i in range(seg):
            bm.faces.new([rings[j][i], rings[j][(i+1) % seg], rings[j+1][(i+1) % seg], rings[j+1][i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    o.parent = parent; o.location = loc; return o
FLAMES, DIAS, LIGHTS = [], [], []
for n in NOZ:
    prof = []
    for j in range(41):
        d = FL*j/40; r = 0.39*(1 - 0.22*min(d/1.6, 1)) + 0.035*d
        r *= max(0.0, 1 - (d/FL)**3)**0.5
        r *= 1 + 0.06*max(0, math.cos(2*math.pi*(d - D0)/SP))**2
        prof.append((d, max(r, 0.01)))
    FLAMES.append(lathe("flame", prof, M_FLAME, JET, n))
    for k in range(7):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(0, 0, 0))
        o = bpy.context.object; o.name = f"dia{k}"; o.data.materials.append(M_DIA)
        for p in o.data.polygons: p.use_smooth = True
        o.parent = JET; o.location = n + Vector((-(D0 + k*SP), 0, 0))
        rr = 0.27*(1 - 0.06*k); o.scale = (0.17, rr, rr)
        o.color = (max(0.0, 1.0 - 0.13*k)**1.3, 0, 0, 1)
        DIAS.append(o)
    ld = bpy.data.lights.new("abl", 'POINT'); ld.color = (1.0, 0.55, 0.28); ld.shadow_soft_size = 1.0; ld.energy = 0
    lo = bpy.data.objects.new("abl", ld); coll.objects.link(lo); lo.parent = JET; lo.location = n + Vector((-2.5, 0, 0)); LIGHTS.append(lo)
GLOWNODE = bpy.data.materials["glow"].node_tree.nodes["em"]

# ------------------------------------------------------------------ runway (along X), grass, lights, hangars
RL = 3000.0; HW = 22.5; X0 = -RL/2
def asphalt_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.75
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 12
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.035, 0.035, 0.036, 1); cr.color_ramp.elements[1].color = (0.09, 0.088, 0.085, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 120; nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; bp.inputs["Distance"].default_value = 0.01
    nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
def quad(name, pts, mat):
    bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in pts])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat); return o
M_ASP = asphalt_mat("asphalt"); M_PAINT = principled("paint", (0.72, 0.72, 0.70), 0.6)
quad("rw", [(X0 - 60, -HW, 0), (-X0, -HW, 0), (-X0, HW, 0), (X0 - 60, HW, 0)], M_ASP)
x = X0 + 150
while x < -X0 - 40:
    quad("cl", [(x, -0.45, 0.01), (x + 36, -0.45, 0.01), (x + 36, 0.45, 0.01), (x, 0.45, 0.01)], M_PAINT); x += 60
for s in (-1, 1):
    quad("edge", [(X0, s*(HW - 1.2), 0.01), (-X0, s*(HW - 1.2), 0.01), (-X0, s*(HW - 0.3), 0.01), (X0, s*(HW - 0.3), 0.01)], M_PAINT)
    for k in range(4):
        y0 = s*(3.0 + k*3.6)
        quad("key", [(X0 + 6, y0, 0.01), (X0 + 36, y0, 0.01), (X0 + 36, y0 + s*1.8, 0.01), (X0 + 6, y0 + s*1.8, 0.01)], M_PAINT)
def grass_mat():
    m = bpy.data.materials.new("grass"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.02; nz.inputs["Detail"].default_value = 14
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.04, 0.055, 0.02, 1); cr.color_ramp.elements[1].color = (0.13, 0.12, 0.05, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 3.0; nz2.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5
    nt.links.new(nz2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
bpy.ops.mesh.primitive_plane_add(size=40000, location=(0, 0, -0.04)); bpy.context.object.data.materials.append(grass_mat())
def cyl(name, loc, r, depth, mat, verts=8):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat); return o
M_EDGE = principled("edgel", (1, 1, 1), emit=(1.0, 0.85, 0.6), estr=30)
for xx in range(int(X0), int(-X0) + 1, 60):
    for s in (-1, 1): cyl("el", (xx, s*(HW + 1.5), 0.25), 0.12, 0.5, M_EDGE)
M_THR = principled("thrl", (0.1, 1, 0.2), emit=(0.2, 1.0, 0.3), estr=30)
for k in range(-9, 10): cyl("th", (X0 - 0.8, k*2.4, 0.15), 0.15, 0.3, M_THR)
M_TWY = principled("twyl", (0.1, 0.3, 1), emit=(0.15, 0.35, 1.0), estr=20)
for k in range(12):
    for s in (-1, 1): cyl("tw", (X0 + 40 + s*12, -HW - 10 - k*12, 0.15), 0.1, 0.3, M_TWY)
quad("twy", [(X0 + 28, -HW, 0.0), (X0 + 52, -HW, 0.0), (X0 + 52, -200, 0.0), (X0 + 28, -200, 0.0)], M_ASP)
M_TREE = principled("trees", (0.025, 0.035, 0.02), 0.9)
for k in range(70):
    ang = rnd.uniform(0, 2*math.pi); d = rnd.uniform(1700, 2600)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1, location=(d*math.cos(ang)*1.3, d*math.sin(ang), 4))
    o = bpy.context.object; o.scale = (rnd.uniform(60, 140), rnd.uniform(40, 90), rnd.uniform(18, 30)); o.data.materials.append(M_TREE)
M_HANG = principled("hangar", (0.2, 0.21, 0.23), 0.5, 0.4)
M_HLIT = principled("hlit", (1, 1, 1), emit=(1.0, 0.8, 0.55), estr=0.6)
for k in range(5):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-1300 + k*90, 380, 10)); o = bpy.context.object; o.scale = (70, 50, 20); o.data.materials.append(M_HANG)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-1300 + k*90, 354.8, 6)); o = bpy.context.object; o.scale = (50, 0.4, 10); o.data.materials.append(M_HLIT)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=5, depth=40, location=(-900, 480, 20)); bpy.context.object.data.materials.append(M_HANG)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=9, depth=7, location=(-900, 480, 43)); bpy.context.object.data.materials.append(principled("cab", (0.6, 0.5, 0.35), 0.1, emit=(1.0, 0.85, 0.6), estr=2))

# ------------------------------------------------------------------ dusk sky
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "20")); SUNEL = float(os.environ.get("SUNEL", "0.6"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 0; sky.aerosol_density = 2.0; sky.sun_intensity = 0.4
bg.inputs[1].default_value = float(os.environ.get("SKYS", "0.25"))
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 1.2; sun_d.color = (1.0, 0.55, 0.32); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(SUNROT + 90)))

# ------------------------------------------------------------------ motion + engine state
XS = X0 + 90.0            # brake-hold position
T_REL = 29.0
def jet_x(t):
    if t < 6.0: return XS - 0.5*1.2*(6.0 - t)**2      # rolling to a stop at the hold point
    if t < T_REL: return XS
    dt = t - T_REL; return XS + 0.5*8.0*dt*dt
def ab(t):
    return ease((t - 13.5)/0.6)
def dia(t):
    return ease((t - 13.9)/0.9)
def place(t):
    JET.location = (jet_x(t), 0, GEARH); JET.rotation_euler = (0, 0, 0)
    a = ab(t); dd = dia(t)
    fl = 1 + 0.08*math.sin(t*37.0) + 0.05*math.sin(t*61.0 + 1.3)
    M_FLAME.node_tree.nodes["K"].outputs[0].default_value = float(os.environ.get('FK','3.0'))*a*fl
    M_DIA.node_tree.nodes["K"].outputs[0].default_value = float(os.environ.get('DK','10.0'))*dd*(1 + 0.04*math.sin(t*53.0))
    grow = 0.25 + 0.75*ease((t - 13.5)/0.9)
    for f in FLAMES: f.scale = (grow*(1 + 0.03*math.sin(t*29)), 1, 1); f.hide_render = a <= 0.001
    for o in DIAS: o.hide_render = dd <= 0.001
    idle = ease((t - 9.5)/3.5)
    GLOWNODE.inputs["Strength"].default_value = 3.0 + 9.0*idle + 25.0*a
    GLOWNODE.inputs["Color"].default_value = (1.0, lerp(0.38, 0.55, a), lerp(0.12, 0.25, a), 1)
    for lo in LIGHTS: lo.data.energy = 1100.0*a*fl + 120*idle

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 60000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=1.8):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, fstop=None, fdist=None, rate=1.8):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e
    if fstop:
        cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = fstop
        cam_d.dof.focus_distance = fdist or (Vector(tgt) - Vector(loc)).length
    else: cam_d.dof.use_dof = False
def wpt(p, t=None):
    return Vector((jet_x(t), 0, GEARH)) + Vector(p)
def pose(t):
    place(t)
    jx = jet_x(t); J = Vector((jx, 0, GEARH))
    if SHOT == "A":
        # long lens from the side of the runway, the jet rolls up to the hold point
        k = ease(t/6.6); cam_d.lens = lerp(70, 85, k)
        loc = Vector((XS + 38, -62, 1.8))
        aim(loc, J + Vector((-1.5, 0, 0.3)), t, math.radians(0.04))
    elif SHOT == "B":
        # low rear three-quarter, close: the burners light up
        k = ease((t - 6.6)/10.0); cam_d.lens = lerp(30, 34, k)
        loc = Vector((XS - lerp(24, 21, k), lerp(-11.0, -10.0, k), 1.1))
        aw = clamp((t - 13.5)/0.4)*clamp((15.5 - t)/1.5)
        aim(loc, J + Vector((-10.5, 0, 0.6)), t, math.radians(0.06 + 0.18*aw), fstop=5.6, fdist=(loc - (J + Vector((-10, 0, 0.5)))).length, rate=1.8 + 4*aw)
    elif SHOT == "C":
        # side-on along the flames: the row of rings
        k = ease((t - 16.6)/12.4); cam_d.lens = lerp(34, 40, k)
        ang = math.radians(lerp(-152, -140, k)); R_ = lerp(15.5, 14.0, k)
        piv = J + Vector((-11.0, 0, 0.6))
        loc = piv + Vector((R_*math.cos(ang) + 6.0, R_*math.sin(ang), lerp(3.2, 2.6, k)))
        tgt = J + Vector((-lerp(9.5, 10.5, k), 0, 0.6))
        aim(loc, tgt, t, math.radians(0.07), rate=2.2, fstop=4.0, fdist=(loc - tgt).length)
    else:
        # brakes off: the jet accelerates away down the runway
        k = ease((t - 29.0)/5.0); cam_d.lens = lerp(35, 60, k)
        loc = Vector((XS - 30, -14, 1.4))
        aim(loc, J + Vector((-6, 0, 0.4)), t, math.radians(0.08), rate=2.5)

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 24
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
        t = i/FPS; setup(t); J = Vector((jet_x(t), 0, GEARH))
        meta[i] = {"jet": screen(J + Vector((0, 0, 1.0))), "noz": screen(J + NOZ[1]),
                   "d0": screen(J + NOZ[1] + Vector((-D0, 0, 0))), "d3": screen(J + NOZ[1] + Vector((-(D0 + 3*SP), 0, 0))),
                   "d6": screen(J + NOZ[1] + Vector((-(D0 + 6*SP), 0, 0)))}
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

import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #62 - the gold-tinted canopy of a stealth fighter (conductive film that keeps radar out of the cockpit)
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix, noise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 9.2), "B": (9.2, 17.2), "C": (17.2, 28.2), "D": (28.2, 36.0)}
END = SHOTS["D"][1]
GEARH = 1.75
HOOK_DX = -5.2
V = 150.0
ALT = 300.0
def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(62)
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

HAZE = (1.0, 0.55, 0.34)
def add_haze(m, dist=2500.0, amt=0.92, col=HAZE, strength=0.35):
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

def mesh_obj(name, bm, mat, smooth=True, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def gold_canopy():
    """thin conductive film: gold-tinted mirror on top of a dark see-through glass"""
    m = bpy.data.materials.new("goldcanopy"); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Color"].default_value = (1.0, 0.58, 0.16, 1); gl.inputs["Roughness"].default_value = 0.03
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.5, 0.36, 0.14, 1)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.55
    mp = nt.nodes.new("ShaderNodeMath"); mp.operation = 'MULTIPLY_ADD'; mp.inputs[1].default_value = 0.25; mp.inputs[2].default_value = 0.78
    nt.links.new(lw.outputs["Fresnel"], mp.inputs[0])
    cl = nt.nodes.new("ShaderNodeClamp"); nt.links.new(mp.outputs[0], cl.inputs[0])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cl.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m
# ------------------------------------------------------------------ fighter jet (nose at +X, origin = main gear contact point raised by GEARH)
M_JET = add_haze(noisy("jetpaint", (0.19, 0.205, 0.22), 0.42, scale=1.2, amt=0.18))
M_JETD = principled("jetdark", (0.14, 0.15, 0.17), 0.5)
M_GLASS = gold_canopy()
M_NOZ = principled("nozzle", (0.12, 0.11, 0.10), 0.35, 0.9)
M_TIRE = principled("tire", (0.02, 0.02, 0.02), 0.8)
M_STRUT = principled("strut", (0.75, 0.75, 0.76), 0.3, 0.8)
M_HOOK = principled("hook", (0.8, 0.8, 0.78), 0.4, 0.6)
GLOWS = []
def glow_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.name = "em"
    em.inputs["Color"].default_value = (1.0, 0.42, 0.12, 1); em.inputs["Strength"].default_value = 0.4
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

def sand():
    m = bpy.data.materials.new("sand"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.004; nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.30, 0.17, 0.08, 1); cr.color_ramp.elements[1].color = (0.52, 0.33, 0.17, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 0.6; wv.inputs["Distortion"].default_value = 6
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return add_haze(m)
def dune(x, y):
    h = 0.0
    h += 16*max(0.0, noise.noise(Vector((x/420, y/260, 0.5))))**1.3
    h += 6*noise.fractal(Vector((x/140, y/120, 2.1)), 0.6, 2.0, 3)
    h += 25*clamp((abs(y) - 1500)/2500)*(1 + noise.noise(Vector((x/900, 3.3, 0))))
    return h
NX, NY = 260, 200
bm = bmesh.new(); vs = []
for j in range(NY + 1):
    v_ = j/NY; y = math.copysign((abs(2*v_ - 1)**1.6)*6000, 2*v_ - 1); row = []
    for i in range(NX + 1):
        x = lerp(-3000, 6000, i/NX); row.append(bm.verts.new((x, y, dune(x, y))))
    vs.append(row)
for j in range(NY):
    for i in range(NX):
        bm.faces.new([vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]])
mesh_obj("desert", bm, sand())
bpy.ops.mesh.primitive_plane_add(size=400000, location=(0, 0, -3)); bpy.context.object.data.materials.append(sand())


# ------------------------------------------------------------------ jets (nose +X), pilots inside the canopies
M_HELMET = principled("helmet", (0.32, 0.33, 0.30), 0.45)
M_VISOR = principled("visor", (0.02, 0.02, 0.02), 0.08)
M_SEAT = principled("seat", (0.05, 0.05, 0.05), 0.7)
def pilot(root):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.17, location=(4.15, 0, 1.78))
    o = bpy.context.object; o.data.materials.append(M_HELMET); o.parent = root; smooth(o)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.15, location=(4.24, 0, 1.76))
    o = bpy.context.object; o.scale = (0.8, 0.95, 0.7); o.data.materials.append(M_VISOR); o.parent = root; smooth(o)
    box("seat", (0.25, 0.55, 0.9), (3.85, 0, 1.55), M_SEAT, root)
    box("shoulders", (0.3, 0.5, 0.25), (4.1, 0, 1.5), M_HELMET, root)
LEAD, _ = make_jet("lead", hook=False, gear=False, plume=False); pilot(LEAD)
WING, _ = make_jet("wing", hook=False, gear=False, plume=False); pilot(WING)
WOFF = Vector((-28.0, 34.0, 3.0))
def jet_pos(t):
    return Vector((V*t - 800.0, 0.0, ALT + 2.0*math.sin(t*0.4)))
def bank(t):
    return math.radians(-32)*ease((t - 30.0)/3.5) if SHOT == "D" else 0.0
def place(t):
    P = jet_pos(t); b = bank(t)
    LEAD.location = P; LEAD.rotation_euler = (b + math.radians(0.6)*math.sin(t*0.7), math.radians(-1.5) + math.radians(0.3)*math.sin(t*0.5), math.radians(8)*ease((t-30.0)/5.0) if SHOT == "D" else 0.0)
    W_ = P + WOFF + Vector((0.6*math.sin(t*0.33), 0.8*math.sin(t*0.27 + 1.0), 0.5*math.sin(t*0.41)))
    WING.location = W_; WING.rotation_euler = (b + math.radians(0.8)*math.sin(t*0.6 + 2), math.radians(-1.5), LEAD.rotation_euler.z)

# ------------------------------------------------------------------ sky
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
sky.altitude = 300; sky.aerosol_density = 2.2; sky.sun_intensity = 0.5
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
SUNEL, SUNROT = float(os.environ.get("SUNEL", "3.5")), float(os.environ.get("SUNROT", "200"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(SUNROT + 90)))
sun_d.energy = float(os.environ.get("SUNE", "2.4")); sun_d.color = (1.0, 0.62, 0.36); bg.inputs[1].default_value = float(os.environ.get("BGS", "0.12"))

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 1000000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=1.6):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp); e.x += sx; e.z += sy; cam.rotation_euler = e
CANOPY = Vector((4.4, 0, 1.75))
def pose(t):
    P = jet_pos(t)
    if SHOT == "A":     # air-to-air wide: both jets, desert below
        k = ease(t/9.2)
        cam_d.lens = lerp(42, 50, k)
        loc = P + Vector((lerp(10, -5, k), lerp(-62, -58, k), lerp(9, 12, k)))
        aim(loc, P + Vector((lerp(-6, -10, k), 14, lerp(-4, -2, k))), t, math.radians(0.12))
    elif SHOT == "B":   # canopy close-up from the side
        k = ease((t-9.2)/8.0)
        cam_d.lens = lerp(45, 52, k)
        loc = P + Vector((lerp(11.0, 8.5, k), lerp(-9.5, -8.0, k), lerp(4.2, 3.4, k)))
        aim(loc, P + CANOPY + Vector((lerp(0.6, 0.0, k), 0, -0.1)), t, math.radians(0.10))
    elif SHOT == "C":   # slow arc in front of the nose, golden reflection sliding across the glass
        k = ease((t-17.2)/11.0)
        cam_d.lens = lerp(32, 36, k)
        ang = math.radians(lerp(-40, 35, k))
        loc = P + CANOPY + Vector((14*math.cos(ang), 14*math.sin(ang), lerp(2.6, 1.8, k)))
        aim(loc, P + CANOPY + Vector((-1.5, 0, -0.4)), t, math.radians(0.10))
    else:               # long lens from far ahead/below: the pair banks away
        k = ease((t-28.2)/7.8)
        cam_d.lens = lerp(110, 125, k)
        loc = P + Vector((lerp(420, 380, k), lerp(-220, -200, k), -45))
        aim(loc, P + Vector((-8, 14, 1)), t, math.radians(0.02))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
sc.cycles.use_light_tree = True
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
    SHOT = shot_for(t); place(t); pose(t); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(t); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS)):
        setup(i/FPS)
        meta[i] = {"canopy": screen(LEAD.matrix_world @ CANOPY), "lead": screen(LEAD.matrix_world @ Vector((0, 0, 0))), "wing": screen(WING.matrix_world @ Vector((0, 0, 0)))}
    json.dump(meta, open(f"{OUT}/meta.json", "w"))
else:
    os.makedirs(f"{OUT}/frames", exist_ok=True)
    step = int(os.environ.get("STEP", "2"))
    i0 = int(os.environ.get("IFROM", "0")); i1 = int(os.environ.get("ITO", int(END*FPS)))
    for i in range(i0, i1, step):
        out = f"{OUT}/frames/f{i:04d}.png"
        if os.path.exists(out): continue
        setup(i/FPS); sc.render.filepath = out; bpy.ops.render.render(write_still=True)

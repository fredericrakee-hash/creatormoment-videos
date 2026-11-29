import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 3.6), "B": (3.6, 9.9), "C": (9.9, 20.0), "D": (20.0, 27.2)}

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(31)
exec(open(os.path.join(QDIR, "lib_air.py")).read())

P = make_airliner("JET", (0.55, 0.08, 0.06))

# ------------------------------------------------------------------ proper airfoil wings (replace the flat plates)
def wing_mat():
    m = bpy.data.materials.new("wingpanel"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value = 0.1; b.inputs["Roughness"].default_value = 0.42
    b.inputs["Coat Weight"].default_value = 0.2; b.inputs["Coat Roughness"].default_value = 0.1
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.1; br.inputs["Mortar Size"].default_value = 0.004
    br.inputs["Color1"].default_value = (0.60, 0.62, 0.65, 1); br.inputs["Color2"].default_value = (0.56, 0.58, 0.61, 1)
    br.inputs["Mortar"].default_value = (0.5, 0.51, 0.53, 1); br.offset = 0.5; br.squash = 1.0
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.8; nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs["Factor"].default_value = 0.15
    nt.links.new(br.outputs["Color"], mix.inputs[6]); nt.links.new(nz.outputs["Fac"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.01
    nt.links.new(br.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m
M_WING = wing_mat()
def te(y):   # trailing edge point of the right wing (y>0) at span y
    k = (y - 2.2)/28.8
    return Vector((lerp(-5.5, -17.5, k), y, lerp(-1.4, 1.0, k)))
def le(y):
    k = (y - 2.2)/28.8
    return Vector((lerp(7.0, -14.9, k), y, lerp(-1.4, 1.0, k)))
def airfoil_wing(s):
    bm = bmesh.new(); NC = 36; rings = []
    ys = [2.2 + 28.8*j/24 for j in range(25)]
    for y in ys:
        L, T = le(y), te(y); c = (L - T).length
        tc_ = lerp(0.12, 0.09, (y - 2.2)/28.8)
        ring = []
        for i in range(NC):
            u = 0.5*(1 - math.cos(math.pi*i/(NC - 1)))       # 0 = LE, 1 = TE
            th = 5*tc_*(0.2969*math.sqrt(u) - 0.126*u - 0.3516*u*u + 0.2843*u**3 - 0.1036*u**4)
            th = max(th, 0.0012/c)
            p = L + (T - L)*u
            ring.append((p.x, s*y, p.z + th*c + 0.012*c*math.sin(math.pi*u)))
        lower = []
        for i in range(NC - 2, 0, -1):
            u = 0.5*(1 - math.cos(math.pi*i/(NC - 1)))
            th = 5*tc_*(0.2969*math.sqrt(u) - 0.126*u - 0.3516*u*u + 0.2843*u**3 - 0.1036*u**4)
            th = max(th, 0.0012/c)
            p = L + (T - L)*u
            lower.append((p.x, s*y, p.z - th*c*0.85 + 0.012*c*math.sin(math.pi*u)))
        rings.append([bm.verts.new(v) for v in ring + lower])
    n = len(rings[0])
    for j in range(len(rings) - 1):
        for i in range(n):
            f = [rings[j][i], rings[j][(i+1) % n], rings[j+1][(i+1) % n], rings[j+1][i]]
            bm.faces.new(f if s > 0 else list(reversed(f)))
    bm.faces.new(rings[-1] if s > 0 else list(reversed(rings[-1])))
    me = bpy.data.meshes.new(f"afw{s}"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f"afw{s}", me); coll.objects.link(ob); ob.data.materials.append(M_WING)
    for p in ob.data.polygons: p.use_smooth = True
    ob.parent = P
    return ob
for o in list(P.children):
    if o.active_material and o.active_material.name == "JET_wing": o.hide_render = True
for s in (1, -1):
    airfoil_wing(s)

# ------------------------------------------------------------------ hide lib engines, hump, flat winglets
for o in list(P.children):
    L = o.location
    if "_wl" in o.name: o.hide_render = True
    if abs(abs(L.y) - 9.5) < 0.08 or abs(abs(L.y) - 17.5) < 0.08: o.hide_render = True
    if abs(o.scale.x - 12.5) < 0.01: o.hide_render = True
    if abs(L.z - 3.05) < 0.01 and L.x > 15: o.hide_render = True
for o in list(P.children):
    if o.type == 'MESH' and o.data.materials and ("_nav" in o.data.materials[0].name or "_strobe" in o.data.materials[0].name):
        if "_nav" in o.data.materials[0].name:
            o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6

# ------------------------------------------------------------------ high-bypass engine with chevron nozzles
def mat_cowl():
    m = bpy.data.materials.new("cowl"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.3; b.inputs["Coat Weight"].default_value = 0.5; b.inputs["Coat Roughness"].default_value = 0.08
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.0; nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.74, 0.75, 0.77, 1); rp.color_ramp.elements[1].color = (0.88, 0.89, 0.9, 1)
    nt.links.new(nz.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    return m
M_COWL = mat_cowl()
M_CMET = bpy.data.materials["JET_metal"]
def mat_hot():
    m = bpy.data.materials.new("hotmetal"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = 0.9; b.inputs["Roughness"].default_value = 0.45
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.22, 0.18, 0.15, 1); rp.color_ramp.elements[1].color = (0.5, 0.45, 0.4, 1)
    nt.links.new(nz.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    return m
M_HOT = mat_hot()
M_DARK = bpy.data.materials["JET_dark"]
M_INNER = principled("inner", (0.12, 0.12, 0.13), 0.5, 0.6)
def lathe(name, prof, mat, seg=96, edge=None, close=False):
    """prof: list of (x, r) from front to back. edge(theta)-> extra x offset for the LAST ring (chevrons)."""
    bm = bmesh.new(); rings = []
    for j, (x, r) in enumerate(prof):
        ring = []
        for i in range(seg):
            a = 2*math.pi*i/seg
            xx = x; rr = r
            if edge and j >= len(prof) - edge[0]:
                w = (j - (len(prof) - edge[0]) + 1)/edge[0]
                dx, dr = edge[1](a); xx = x + dx*w; rr = r + dr*w
            ring.append(bm.verts.new((xx, rr*math.cos(a), rr*math.sin(a))))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(seg):
            bm.faces.new([rings[j][i], rings[j][(i+1) % seg], rings[j+1][(i+1) % seg], rings[j+1][i]])
    if close: bm.faces.new(list(reversed(rings[-1])))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth = True
    return ob
def chev(N, depth, droop):
    def f(a):
        u = (a*N/(2*math.pi)) % 1.0
        tri = 1 - abs(2*u - 1)          # 0 at notch, 1 at tooth tip
        return (-depth*tri, -droop*tri)  # tips reach back and bend slightly into the jet
    return f
ENG = []
def engine(ex, ey, ez, R=1.35):
    root = bpy.data.objects.new("eng", None); coll.objects.link(root); root.location = (ex, ey, ez); root.parent = P
    L = 5.2
    # outer fan cowl: from intake lip (x=+L/2) to the chevron nozzle (x=-L/2)
    xs = [L/2 - 0.02, L/2 - 0.12, L/2 - 0.4, L/2 - 1.0, 0.6, -0.6, -1.6, -L/2 + 0.35, -L/2]
    rs = [R*0.9, R*0.97, R*1.0, R*1.0, R*0.985, R*0.95, R*0.89, R*0.83, R*0.8]
    seg = 128
    outer = lathe("fancowl", list(zip(xs, rs)), M_INNER, seg, edge=(3, chev(16, 0.3, 0.05)))
    inner = lathe("fanduct", list(zip(reversed(xs), [r - 0.06 for r in reversed(rs)])), M_DARK, seg)
    # inner duct must follow the same chevron edge: rebuild with edge on FIRST rings -> simpler: thin solidify on outer
    bpy.data.objects.remove(inner)
    sm = outer.modifiers.new("sol", 'SOLIDIFY'); sm.thickness = 0.05; sm.offset = 1; sm.use_even_offset = True
    outer.data.materials.append(M_COWL); sm.material_offset = 1; sm.material_offset_rim = 1
    outer.parent = root
    lip = lathe("lip", [(L/2 + 0.05, R*0.86), (L/2 + 0.02, R*0.92), (L/2 - 0.1, R*0.95)], M_CMET, seg); lip.parent = root
    # fan face
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=R*0.86, depth=0.05, location=(L/2 - 0.7, 0, 0), rotation=(0, math.pi/2, 0))
    o = bpy.context.object; o.data.materials.append(M_DARK); o.parent = root
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=R*0.32, radius2=0.02, depth=0.7, location=(L/2 - 0.35, 0, 0), rotation=(0, math.pi/2, 0))
    o = bpy.context.object; o.data.materials.append(M_CMET); o.parent = root
    # core cowl emerging behind the fan nozzle, with its own (smaller) chevrons
    cx = [-0.8, -L/2 + 0.2, -L/2 - 0.6, -L/2 - 1.3, -L/2 - 1.6]
    cr = [R*0.72, R*0.62, R*0.5, R*0.42, R*0.4]
    core = lathe("corecowl", list(zip(cx, cr)), M_INNER, 96, edge=(2, chev(14, 0.15, 0.02)))
    sm = core.modifiers.new("sol", 'SOLIDIFY'); sm.thickness = 0.04; sm.offset = 1
    core.data.materials.append(M_COWL); sm.material_offset = 1
    core.parent = root
    # exhaust plug
    plug = lathe("plug", [(-L/2 - 0.9, R*0.33), (-L/2 - 1.6, R*0.31), (-L/2 - 2.3, R*0.2), (-L/2 - 2.8, R*0.05), (-L/2 - 2.9, 0.01)], M_HOT, 64); plug.parent = root
    # dark gap inside the nozzles
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=R*0.78, depth=0.04, location=(-L/2 + 0.9, 0, 0), rotation=(0, math.pi/2, 0))
    o = bpy.context.object; o.data.materials.append(M_DARK); o.parent = root
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=R*0.42, depth=0.04, location=(-L/2 - 0.8, 0, 0), rotation=(0, math.pi/2, 0))
    o = bpy.context.object; o.data.materials.append(M_DARK); o.parent = root
    # pylon
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.6, 0, R + 0.35))
    o = bpy.context.object; o.scale = (4.6, 0.32, 0.8); o.data.materials.append(M_COWL); o.parent = root
    bv = o.modifiers.new("b", 'BEVEL'); bv.width = 0.12; bv.segments = 3
    ENG.append(root)
    return root
for s in (1, -1):
    engine(2.2, s*9.6, -2.75)
NOZ = Vector((2.2 - 2.6, 9.6, -2.75))   # fan nozzle centre (world, plane at origin)

# ------------------------------------------------------------------ world: sky mixed with cloud-grey
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
fogmix = wo.node_tree.nodes.new("ShaderNodeMix"); fogmix.data_type = 'RGBA'
wo.node_tree.links.new(sky.outputs[0], fogmix.inputs[6]); fogmix.inputs[7].default_value = (0.42, 0.45, 0.5, 1)
wo.node_tree.links.new(fogmix.outputs[2], bg.inputs[0])
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
def set_sun(el, rot, energy, color, bgs, fog=0.0):
    sky.sun_elevation = math.radians(el); sky.sun_rotation = math.radians(rot); sky.altitude = 1500
    sky.aerosol_density = 2.2; sky.sun_intensity = 0.5; bg.inputs[1].default_value = bgs
    fogmix.inputs["Factor"].default_value = fog
    sun_d.energy = energy; sun_d.color = color; sun.rotation_euler = Euler((math.radians(90 - el), 0, math.radians(rot + 90)))
deck = cloud_deck(-900) if False else None
bpy.ops.mesh.primitive_plane_add(size=600000, location=(0, 0, -2500))
deck = bpy.context.object
cm = bpy.data.materials.new("clouds"); cm.use_nodes = True; nt = cm.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 1.0
tc = nt.nodes.new("ShaderNodeTexCoord")
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.00025; n1.inputs["Detail"].default_value = 14
n1.inputs["Roughness"].default_value = 0.7; n1.inputs["Distortion"].default_value = 0.6
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
cr.elements[0].position = 0.42; cr.elements[0].color = (0.16, 0.18, 0.26, 1)
cr.elements[1].position = 0.56; cr.elements[1].color = (1.3, 1.2, 1.1, 1)
nt.links.new(n1.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0; bump.inputs["Distance"].default_value = 800
nt.links.new(n1.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
deck.data.materials.append(cm)

cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 200000; cam_d.clip_start = 0.02
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.5):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.5):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e
def strobes(t):
    st = t % 1.2; on_s = st < 0.05 or 0.12 < st < 0.17; on_b = (t % 1.0) < 0.12
    for o in P.children:
        if "strobe" in o.name: o.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 600 if on_s else 0
        if "beacon" in o.name: o.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 120 if on_b else 2

V = 230.0   # airspeed m/s -> scenery moves -X
def pose(t):
    strobes(t)
    deck.location = (-V*t % 20000, 0, -2500)
    set_sun(2.5, 30, 3.8, (1.0, 0.62, 0.38), 0.22)
    if SHOT == "A":
        k = ease(t/3.6)
        cam_d.lens = lerp(40, 46, k)
        loc = (lerp(-60, -54, k), lerp(42, 39, k), lerp(-10, -9, k))
        tgt = (lerp(-2, 0, k), lerp(7, 9, k), -2.0)
        aim(loc, tgt, t, math.radians(0.15))
    elif SHOT == "B":
        k = ease((t - 3.6)/6.3)
        cam_d.lens = lerp(32, 36, k)
        loc = (lerp(-11.5, -10.0, k), lerp(15.0, 14.2, k), lerp(-4.8, -4.4, k))
        tgt = (-0.6, 9.6, -2.75)
        aim(loc, tgt, t, math.radians(0.18), 4.0)
    elif SHOT == "C":
        k = ease((t - 9.9)/10.1)
        cam_d.lens = 30
        loc = (lerp(-6.8, -6.2, k), lerp(13.6, 12.4, k), lerp(-4.9, -3.9, k))
        tgt = (-0.9, lerp(10.2, 9.8, k), lerp(-3.1, -2.6, k))
        aim(loc, tgt, t, math.radians(0.2), 3.0)
    else:
        k = ease((t - 20.0)/7.2)
        cam_d.lens = lerp(32, 36, k)
        loc = (lerp(62, 56, k), lerp(52, 48, k), lerp(-16, -14, k))
        tgt = (-6, 5, -1.5)
        aim(loc, tgt, t, math.radians(0.15))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 6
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
        meta[i] = {"noz": screen(Vector((-0.75, 9.6, -2.75 - 1.06))), "eng": screen(Vector((2.2, 9.6, -2.75)))}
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

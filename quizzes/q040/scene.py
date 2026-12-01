import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #40 - wind turbine with one black blade (Smola, Norway). Coastal heath, golden hour, spinning rotors.
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, noise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 7.8), "B": (7.8, 13.8), "C": (13.8, 20.6), "D": (20.6, 28.2)}
END = SHOTS["D"][1]
OMEGA = 1.65      # rad/s (~16 rpm)
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(40)

def principled(name, color, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    return m
def grime(m, scale=0.08, amt=0.25, dark=0.55):
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    col = tuple(b.inputs["Base Color"].default_value)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 5.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[0].color = (col[0]*dark, col[1]*dark, col[2]*dark, 1)
    cr.color_ramp.elements[1].position = 0.35 + 0.6*(1-amt); cr.color_ramp.elements[1].color = col
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    return m

M_WHITE = grime(principled("tw", (0.78, 0.79, 0.78), 0.35, 0.0, 0.2), 0.6, 0.25, 0.85)
M_BLADE = grime(principled("blade", (0.80, 0.81, 0.80), 0.3, 0.0, 0.25), 0.8, 0.2, 0.88)
M_BLACK = principled("blackblade", (0.012, 0.012, 0.013), 0.32, 0.0, 0.25)
M_BASE = principled("base", (0.35, 0.35, 0.33), 0.8)
M_DOOR = principled("door", (0.25, 0.27, 0.28), 0.5, 0.6)

def mesh_obj(name, bm, mat, smooth=True, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o

HUB = 70.0; BL = 40.0
def tower_mesh():
    bm = bmesh.new(); seg = 40; rings = []
    for k in range(15):
        z = HUB*k/14 - (2.5 if k == 14 else 0); r = lerp(2.2, 1.35, k/14)
        rings.append([bm.verts.new((r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), z)) for i in range(seg)])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg): bm.faces.new([a[i], a[(i+1) % seg], b[(i+1) % seg], b[i]])
    bm.faces.new(rings[-1])
    return bm
def nacelle_mesh():
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(3.4, 10.5, 3.6), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 2.6, HUB + 0.6), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=0.7, segments=4, affect='EDGES', profile=0.5)
    return bm
def spinner_mesh():
    bm = bmesh.new(); seg = 32; rings = []
    for k in range(12):
        u = k/11; r = 1.75*math.sqrt(max(0.0, 1 - u**2)); y = -u*3.6
        if k == 11: break
        rings.append([bm.verts.new((r*math.cos(2*math.pi*i/seg), y, r*math.sin(2*math.pi*i/seg))) for i in range(seg)])
    tip = bm.verts.new((0, -3.6, 0))
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg): bm.faces.new([a[i], a[(i+1) % seg], b[(i+1) % seg], b[i]])
    for i in range(seg): bm.faces.new([rings[-1][i], rings[-1][(i+1) % seg], tip])
    back = [bm.verts.new((r_*math.cos(2*math.pi*i/seg), 1.2, r_*math.sin(2*math.pi*i/seg))) for i, r_ in [(i, 1.75) for i in range(seg)]]
    for i in range(seg): bm.faces.new([rings[0][(i+1) % seg], rings[0][i], back[i], back[(i+1) % seg]])
    return bm
def blade_mesh():
    """blade along +Z from the hub axis, chord in X, thin in Y, slight twist"""
    bm = bmesh.new(); prof_n = 16; rings = []
    sts = 22
    for k in range(sts + 1):
        u = k/sts; z = 1.6 + u*(BL - 1.6)
        if u < 0.08: ch = lerp(1.4, 2.9, u/0.08)
        else: ch = lerp(2.9, 0.55, ((u - 0.08)/0.92)**0.85)
        th = ch*lerp(0.32, 0.11, min(1, u*2.2)) if u > 0.02 else 1.3
        if u < 0.05: ch = max(ch, 1.4); th = max(th, ch*0.9)
        tw = math.radians(lerp(14, 0, u))
        ring = []
        for i in range(prof_n):
            a = 2*math.pi*i/prof_n
            x = 0.5*ch*math.cos(a) - 0.15*ch; y = 0.5*th*math.sin(a)*(1.0 if math.cos(a) < 0 else 0.6)
            xr = x*math.cos(tw) - y*math.sin(tw); yr = x*math.sin(tw) + y*math.cos(tw)
            ring.append(bm.verts.new((xr, yr, z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(prof_n): bm.faces.new([a[i], a[(i+1) % prof_n], b[(i+1) % prof_n], b[i]])
    tip = bm.verts.new((-0.05, 0, BL + 0.15))
    for i in range(prof_n): bm.faces.new([rings[-1][i], rings[-1][(i+1) % prof_n], tip])
    bm.faces.new(rings[0][::-1])
    return bm

ROTORS = []
def turbine(name, x, y, yaw, painted=False, phase=0.0):
    rt = bpy.data.objects.new(name, None); coll.objects.link(rt); rt.location = (x, y, 0); rt.rotation_euler = (0, 0, yaw)
    mesh_obj(name + "_tower", tower_mesh(), M_WHITE, True, rt)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=4.0, depth=1.2, location=(0, 0, 0.3)); o = bpy.context.object; o.data.materials.append(M_BASE); o.parent = rt
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -2.15, 1.9)); o = bpy.context.object; o.scale = (1.0, 0.2, 2.2); o.data.materials.append(M_DOOR); o.parent = rt
    mesh_obj(name + "_nac", nacelle_mesh(), M_WHITE, True, rt)
    hub = bpy.data.objects.new(name + "_hub", None); coll.objects.link(hub); hub.parent = rt; hub.location = (0, -2.9, HUB + 0.6)
    mesh_obj(name + "_spin", spinner_mesh(), M_WHITE, True, hub)
    for k in range(3):
        b = mesh_obj(f"{name}_b{k}", blade_mesh(), M_BLACK if (painted and k == 0) else M_BLADE, True, hub)
        b.rotation_euler = (0, 2*math.pi*k/3, 0)
    ROTORS.append((hub, phase))
    return rt
YAW = math.radians(28)
P = turbine("P", 0, 0, YAW, True, 0.4)
LAYOUT = [(-300, 190), (260, 280), (-560, 420), (520, -40), (-20, 520), (330, 760), (-380, 860), (780, 380), (-820, 120), (90, 1150), (-700, 1300), (650, 1100), (1050, 900), (-1150, 700)]
for k, (x, y) in enumerate(LAYOUT):
    turbine(f"T{k}", x, y, YAW + rnd.uniform(-0.05, 0.05), False, rnd.uniform(0, 6.3))

# ------------------------------------------------------------------ terrain: flat coastal heath with low rocks, sea to the north
def terrain():
    bm = bmesh.new(); N = 150; S = 6000.0; x0, y0 = -3000, -2500
    vs = []
    for j in range(N + 1):
        row = []
        for i in range(N + 1):
            x = x0 + S*i/N; y = y0 + S*j/N
            h = 5.0*noise.noise(Vector((x/600, y/600, 0.3))) + 1.2*noise.noise(Vector((x/90, y/90, 1.7))) + 2.5
            if y > 1700: h -= (y - 1700)*0.03
            if abs(x) < 60 and abs(y) < 60: h = 2.5
            row.append(bm.verts.new((x, y, h)))
        vs.append(row)
    for j in range(N):
        for i in range(N):
            bm.faces.new([vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]])
    return bm
M_GROUND = bpy.data.materials.new("heath"); M_GROUND.use_nodes = True
nt = M_GROUND.node_tree; bsdf = nt.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = 1.0; bsdf.inputs["Specular IOR Level"].default_value = 0.08
tc = nt.nodes.new("ShaderNodeTexCoord")
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.012; n1.inputs["Detail"].default_value = 12; n1.inputs["Roughness"].default_value = 0.7
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
cr = nt.nodes.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
el[0].position = 0.38; el[0].color = (0.012, 0.024, 0.010, 1); el[1].position = 0.62; el[1].color = (0.045, 0.040, 0.020, 1)
e2 = el.new(0.5); e2.color = (0.022, 0.040, 0.014, 1)
nt.links.new(n1.outputs["Fac"], cr.inputs[0])
n3 = nt.nodes.new("ShaderNodeTexNoise"); n3.inputs["Scale"].default_value = 3.0; n3.inputs["Detail"].default_value = 14; n3.inputs["Roughness"].default_value = 0.75
nt.links.new(tc.outputs["Object"], n3.inputs["Vector"])
cr3 = nt.nodes.new("ShaderNodeValToRGB"); cr3.color_ramp.elements[0].position = 0.3; cr3.color_ramp.elements[0].color = (0.35, 0.38, 0.30, 1); cr3.color_ramp.elements[1].position = 0.7; cr3.color_ramp.elements[1].color = (1.35, 1.25, 1.1, 1)
nt.links.new(n3.outputs["Fac"], cr3.inputs[0])
mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1.0
nt.links.new(cr.outputs[0], mm.inputs[6]); nt.links.new(cr3.outputs[0], mm.inputs[7]); nt.links.new(mm.outputs[2], bsdf.inputs["Base Color"])
n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 7.0; n2.inputs["Detail"].default_value = 10
nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0
nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
ground = mesh_obj("ground", terrain(), M_GROUND, True)
def gh(x, y):
    if abs(x) < 60 and abs(y) < 60: return 2.5
    return 5.0*noise.noise(Vector((x/600, y/600, 0.3))) + 1.2*noise.noise(Vector((x/90, y/90, 1.7))) + 2.5
for o in [o for o in coll.objects if o.type == 'EMPTY' and o.parent is None and (o.name == "P" or o.name.startswith("T"))]:
    o.location.z = gh(o.location.x, o.location.y) - 0.4
# scattered grey rocks
M_ROCK = grime(principled("rock", (0.20, 0.19, 0.17), 0.85), 2.0, 0.5, 0.5)
for k in range(260):
    x = rnd.uniform(-900, 900); y = rnd.uniform(-700, 1400)
    if abs(x) < 30 and abs(y) < 30: continue
    h = 5.0*noise.noise(Vector((x/600, y/600, 0.3))) + 1.2*noise.noise(Vector((x/90, y/90, 1.7))) + 2.5
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rnd.uniform(0.6, 2.4), location=(x, y, h - 0.4))
    o = bpy.context.object; o.scale = (1, rnd.uniform(0.7, 1.3), rnd.uniform(0.35, 0.6)); o.data.materials.append(M_ROCK)
# gravel service road to P
bpy.ops.mesh.primitive_plane_add(size=1, location=(-6, -300, 2.62)); road = bpy.context.object
road.scale = (5.0, 600, 1); road.rotation_euler = (0, 0, math.radians(-4))
road.data.materials.append(grime(principled("gravel", (0.17, 0.15, 0.12), 0.95), 0.5, 0.4, 0.7))
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=16, depth=0.3, location=(0, 0, 2.55)); bpy.context.object.data.materials.append(bpy.data.materials["gravel"])
# sea
bpy.ops.mesh.primitive_plane_add(size=200000, location=(0, 0, 0.0)); sea = bpy.context.object
ws = principled("sea", (0.006, 0.02, 0.03), 0.06); ws.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.33
_n = ws.node_tree; _tc = _n.nodes.new("ShaderNodeTexCoord"); _nz = _n.nodes.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 0.05; _nz.inputs["Detail"].default_value = 10
_n.links.new(_tc.outputs["Object"], _nz.inputs["Vector"]); _bp = _n.nodes.new("ShaderNodeBump"); _bp.inputs["Strength"].default_value = 0.15
_n.links.new(_nz.outputs["Fac"], _bp.inputs["Height"]); _n.links.new(_bp.outputs["Normal"], ws.node_tree.nodes["Principled BSDF"].inputs["Normal"])
sea.data.materials.append(ws)

# ------------------------------------------------------------------ sky + sun (golden hour) + light haze
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "-10")); SUNEL = float(os.environ.get("SUNEL", "5"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 0; sky.aerosol_density = 2.0; sky.sun_intensity = 0.5
bg.inputs[1].default_value = 0.25
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 3.6; sun_d.color = (1.0, 0.66, 0.42); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(SUNROT + 90)))
HZ = float(os.environ.get("HAZE", "0"))
if HZ > 0:
  vol = bpy.data.materials.new("haze"); vol.use_nodes = True; vn = vol.node_tree
  for n_ in list(vn.nodes): vn.nodes.remove(n_)
  vo = vn.nodes.new("ShaderNodeOutputMaterial"); pv = vn.nodes.new("ShaderNodeVolumePrincipled")
  pv.inputs["Density"].default_value = HZ; pv.inputs["Color"].default_value = (0.9, 0.8, 0.7, 1)
  vn.links.new(pv.outputs[0], vo.inputs["Volume"])
  bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 300)); hb = bpy.context.object; hb.scale = (12000, 12000, 600); hb.data.materials.append(vol)
  hb.visible_shadow = False

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 100000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=1.6):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp); e.x += sx; e.z += sy; cam.rotation_euler = e
    cam_d.dof.use_dof = False

def pose(t):
    for hub, ph in ROTORS: hub.rotation_euler = (0, ph + OMEGA*t, 0)
    if SHOT == "A":
        k = ease(t/7.8); cam_d.lens = lerp(52, 58, k)
        aim((lerp(-230, -200, k), -720, 9), (lerp(40, 60, k), 250, 52), t, math.radians(0.03))
    elif SHOT == "B":
        k = ease((t - 7.8)/6.0); cam_d.lens = lerp(26, 29, k)
        aim((lerp(70, 58, k), -110, 5.5), (0, 0, 62), t, math.radians(0.05))
    elif SHOT == "C":
        k = ease((t - 13.8)/6.8); cam_d.lens = lerp(80, 88, k)
        aim((lerp(-160, -140, k), -620, 18), (lerp(70, 80, k), 300, 66), t, math.radians(0.03))
    else:
        k = ease((t - 20.6)/7.6); cam_d.lens = lerp(45, 50, k)
        aim((lerp(420, 380, k), -900, 8), (-60, 300, 58), t, math.radians(0.03))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.volume_bounces = 0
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
    hubw = P.matrix_world @ Vector((0, -2.9, HUB + 0.6))
    for i in range(0, int(END*FPS)):
        t = i/FPS; setup(t)
        hub = ROTORS[0][0]; mw = hub.matrix_world
        meta[i] = {"hub": screen(mw @ Vector((0, 0, 0))), "black": screen(mw @ Vector((0, 0, BL*0.6))),
                   "base": screen(P.matrix_world @ Vector((0, 0, 10))), "white": screen(Vector((LAYOUT[0][0], LAYOUT[0][1], HUB)))}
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

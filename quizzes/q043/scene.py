import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

# ================= Quiz #43 - morning-glory spillway (Monticello Dam, Lake Berryessa) =================
FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 7.6), "B": (7.6, 12.8), "C": (12.8, 21.2), "D": (21.2, 29.6)}
END = SHOTS["D"][1]

def ease(x):
    x = max(0, min(1, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rnd = random.Random(43)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'

def principled(name, color, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    return m

# time value driving all flowing textures (set per frame)
TIME_NODES = []
def time_val(nt):
    v = nt.nodes.new("ShaderNodeValue"); TIME_NODES.append(v); return v

LIP_R = 11.0        # 22 m diameter at the lip
LIP_Z = 0.0         # top of the concrete lip
WL = 0.55           # lake level: water is running over the lip
# bell-mouth profile (r, z): outer wall (under water) -> lip -> inside, narrowing to the shaft
PROF = [(13.5, -6.0), (12.4, -1.5), (11.9, -0.35), (11.5, -0.05), (11.0, 0.0), (10.5, -0.12), (9.8, -0.6),
        (8.9, -1.6), (7.9, -3.2), (6.9, -5.4), (6.0, -8.2), (5.2, -11.8), (4.6, -16.0), (4.3, -22.0), (4.25, -40.0)]

def lathe(name, prof, seg=96, uv=True):
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        rings.append([bm.verts.new((r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), z)) for i in range(seg)])
    faces = []
    for j in range(len(rings)-1):
        for i in range(seg):
            f = bm.faces.new([rings[j][i], rings[j][(i+1) % seg], rings[j+1][(i+1) % seg], rings[j+1][i]])
            faces.append((f, j, i))
    bm.verts.index_update()
    if uv:
        lay = bm.loops.layers.uv.new("UVMap")
        # v = arc length along the profile (metres), u = angle (0..seg)
        L = [0.0]
        for (a, b) in zip(prof[:-1], prof[1:]): L.append(L[-1] + math.hypot(b[0]-a[0], b[1]-a[1]))
        for f, j, i in faces:
            for lp in f.loops:
                vi = lp.vert.index
                jj = vi // seg; ii = vi % seg
                uu = ii if not (ii == 0 and i == seg-1) else seg
                lp[lay].uv = (uu/seg*2*math.pi*8.0/4.0, L[jj])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    for p in ob.data.polygons: p.use_smooth = True
    return ob

# ---- concrete funnel
M_CON = bpy.data.materials.new("concrete"); M_CON.use_nodes = True; nt = M_CON.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.55
tc = nt.nodes.new("ShaderNodeTexCoord")
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.9; n1.inputs["Detail"].default_value = 10
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
r_ = nt.nodes.new("ShaderNodeValToRGB"); r_.color_ramp.elements[0].color = (0.16, 0.15, 0.13, 1); r_.color_ramp.elements[1].color = (0.42, 0.40, 0.36, 1)
nt.links.new(n1.outputs["Fac"], r_.inputs[0]); nt.links.new(r_.outputs[0], b.inputs["Base Color"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3
nt.links.new(n1.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
funnel = lathe("funnel", PROF); funnel.data.materials.append(M_CON)
# black pit far down the shaft
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=4.3, fill_type='NGON', location=(0, 0, -30))
pit = bpy.context.object; pit.data.materials.append(principled("pit", (0.0, 0.0, 0.0), 1.0))

# ---- water sheet pouring over the lip (follows the bell-mouth, 15-30 cm inside it)
WPROF = [(12.6, WL), (11.6, WL - 0.02), (11.05, WL - 0.12), (10.5, 0.18), (9.85, -0.35), (8.95, -1.38), (7.95, -3.0),
         (6.95, -5.2), (6.05, -8.0), (5.25, -11.6), (4.65, -15.8), (4.3, -22.0), (4.0, -30.0)]
M_W = bpy.data.materials.new("sheet"); M_W.use_nodes = True; nt = M_W.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.3; b.inputs["Coat Weight"].default_value = 0.3
uvn = nt.nodes.new("ShaderNodeUVMap")
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uvn.outputs[0], sep.inputs[0])
tv = time_val(nt)
# flow coordinates: u stretched, v advected downward with time (faster further down)
mv = nt.nodes.new("ShaderNodeMath"); mv.operation = 'MULTIPLY'; mv.inputs[1].default_value = 6.0
nt.links.new(tv.outputs[0], mv.inputs[0])
sub = nt.nodes.new("ShaderNodeMath"); sub.operation = 'SUBTRACT'
nt.links.new(sep.outputs["Y"], sub.inputs[0]); nt.links.new(mv.outputs[0], sub.inputs[1])
cmb = nt.nodes.new("ShaderNodeCombineXYZ")
mu = nt.nodes.new("ShaderNodeMath"); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 12.0
nt.links.new(sep.outputs["X"], mu.inputs[0]); nt.links.new(mu.outputs[0], cmb.inputs[0])
md = nt.nodes.new("ShaderNodeMath"); md.operation = 'MULTIPLY'; md.inputs[1].default_value = 0.22
nt.links.new(sub.outputs[0], md.inputs[0]); nt.links.new(md.outputs[0], cmb.inputs[1])
nt.links.new(tv.outputs[0], cmb.inputs[2])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 8; nz.inputs["Distortion"].default_value = 0.4
nt.links.new(cmb.outputs[0], nz.inputs["Vector"])
# foam amount grows with distance down the lip (v)
fo = nt.nodes.new("ShaderNodeMapRange"); fo.inputs[1].default_value = 0.3; fo.inputs[2].default_value = 1.8
fo.inputs[3].default_value = 0.0; fo.inputs[4].default_value = 1.0
nt.links.new(sep.outputs["Y"], fo.inputs[0])
fr = nt.nodes.new("ShaderNodeValToRGB"); cr = fr.color_ramp
cr.elements[0].position = 0.30; cr.elements[0].color = (0.11, 0.14, 0.10, 1)
cr.elements[1].position = 0.56; cr.elements[1].color = (0.9, 0.92, 0.9, 1)
nt.links.new(nz.outputs["Fac"], fr.inputs[0])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'
mx.inputs[6].default_value = (0.05, 0.09, 0.08, 1)
nt.links.new(fo.outputs[0], mx.inputs["Factor"]); nt.links.new(fr.outputs[0], mx.inputs[7])
# darken with depth into the shaft
dm = nt.nodes.new("ShaderNodeMapRange"); dm.inputs[1].default_value = 6.0; dm.inputs[2].default_value = 30.0
dm.inputs[3].default_value = 1.0; dm.inputs[4].default_value = 0.0
nt.links.new(sep.outputs["Y"], dm.inputs[0])
mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs["Factor"].default_value = 1.0
nt.links.new(mx.outputs[2], mul.inputs[6]); nt.links.new(dm.outputs[0], mul.inputs[7])
nt.links.new(mul.outputs[2], b.inputs["Base Color"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.08
nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
sheet = lathe("sheet", WPROF); sheet.data.materials.append(M_W)

# ---- lake surface (annulus with the hole cut out)
M_LAKE = bpy.data.materials.new("lake"); M_LAKE.use_nodes = True; nt = M_LAKE.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.02, 0.035, 0.028, 1)
b.inputs["Roughness"].default_value = 0.06; b.inputs["IOR"].default_value = 1.33
tc = nt.nodes.new("ShaderNodeTexCoord"); tv = time_val(nt)
cmb = nt.nodes.new("ShaderNodeCombineXYZ"); sepo = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Object"], sepo.inputs[0])
ad = nt.nodes.new("ShaderNodeMath"); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.6
nt.links.new(tv.outputs[0], ad.inputs[0]); nt.links.new(sepo.outputs["X"], ad.inputs[2])
nt.links.new(ad.outputs[0], cmb.inputs[0]); nt.links.new(sepo.outputs["Y"], cmb.inputs[1]); nt.links.new(tv.outputs[0], cmb.inputs[2])
w1 = nt.nodes.new("ShaderNodeTexNoise"); w1.inputs["Scale"].default_value = 0.35; w1.inputs["Detail"].default_value = 6
nt.links.new(cmb.outputs[0], w1.inputs["Vector"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.3
nt.links.new(w1.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
bm = bmesh.new(); seg = 96
radii = [12.55, 13.5, 15, 18, 24, 35, 60, 120, 250, 600, 1500, 4000]
rings = [[bm.verts.new((r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), WL)) for i in range(seg)] for r in radii]
for j in range(len(rings)-1):
    for i in range(seg): bm.faces.new([rings[j][i], rings[j][(i+1) % seg], rings[j+1][(i+1) % seg], rings[j+1][i]])
me = bpy.data.meshes.new("lake"); bm.to_mesh(me); bm.free()
lake = bpy.data.objects.new("lake", me); sc.collection.objects.link(lake); lake.data.materials.append(M_LAKE)
# current lines converging on the lip (subtle bright ring of foam right at the edge)
M_FOAM = principled("foamring", (0.8, 0.82, 0.8), 0.4)
bpy.ops.mesh.primitive_torus_add(major_radius=11.35, minor_radius=0.12, major_segments=96, minor_segments=8, location=(0, 0, WL - 0.05))
ring_ = bpy.context.object; ring_.scale = (1, 1, 0.5); ring_.data.materials.append(M_FOAM)

# ---- terrain: oak-dotted golden hills around a long lake, canyon below the dam (dam to the south, y<0)
DAM_Y = -150.0
def width(y):
    if y < DAM_Y: return 35.0
    return 80.0 + 0.6*(y - DAM_Y) + 40*math.sin(y/260.0)*min(1, (y - DAM_Y)/300.0)
def height(x, y):
    w = width(y); d = abs(x) - w
    n = mnoise.fractal(Vector((x/420.0, y/420.0, 0.3)), 0.55, 2.0, 5)
    if y < DAM_Y:
        base = -80 + max(0, d)*0.9
    else:
        base = -25 + 30*min(1, max(0, d)/40.0) + max(0, d)*0.16
        base = min(base, 220)
    hills = max(0, d)/250.0
    n2 = mnoise.fractal(Vector((x/1500.0, y/1500.0, 1.7)), 0.5, 2.0, 3)
    n3 = mnoise.fractal(Vector((x/120.0, y/120.0, 4.1)), 0.5, 2.0, 3)
    return base + n*min(1, hills)*55 + n2*min(1, hills)*120 + n3*min(1, hills*2)*12
bm = bmesh.new(); N = 260; S = 5200.0
vs = []
for j in range(N+1):
    row = []
    for i in range(N+1):
        # denser near the centre
        u = (i/N)*2 - 1; v = (j/N)*2 - 1
        x = math.copysign(abs(u)**1.6, u)*S/2; y = math.copysign(abs(v)**1.6, v)*S/2 + 900
        row.append(bm.verts.new((x, y, height(x, y))))
    vs.append(row)
for j in range(N):
    for i in range(N):
        bm.faces.new([vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]])
me = bpy.data.meshes.new("terrain"); bm.to_mesh(me); bm.free()
terr = bpy.data.objects.new("terrain", me); sc.collection.objects.link(terr)
for p in terr.data.polygons: p.use_smooth = True
M_T = bpy.data.materials.new("hills"); M_T.use_nodes = True; nt = M_T.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
tc = nt.nodes.new("ShaderNodeTexCoord")
oak = nt.nodes.new("ShaderNodeTexVoronoi"); oak.inputs["Scale"].default_value = 0.16
nt.links.new(tc.outputs["Object"], oak.inputs["Vector"])
on = nt.nodes.new("ShaderNodeTexNoise"); on.inputs["Scale"].default_value = 0.004; on.inputs["Detail"].default_value = 4
nt.links.new(tc.outputs["Object"], on.inputs["Vector"])
# trees where voronoi distance is small AND large-scale noise says "wooded"
thr = nt.nodes.new("ShaderNodeMapRange"); thr.inputs[1].default_value = 0.45; thr.inputs[2].default_value = 0.65
thr.inputs[3].default_value = 0.05; thr.inputs[4].default_value = 0.42
nt.links.new(on.outputs["Fac"], thr.inputs[0])
lt = nt.nodes.new("ShaderNodeMath"); lt.operation = 'LESS_THAN'
nt.links.new(oak.outputs["Distance"], lt.inputs[0]); nt.links.new(thr.outputs[0], lt.inputs[1])
gr = nt.nodes.new("ShaderNodeTexNoise"); gr.inputs["Scale"].default_value = 0.03; gr.inputs["Detail"].default_value = 8
nt.links.new(tc.outputs["Object"], gr.inputs["Vector"])
grr = nt.nodes.new("ShaderNodeValToRGB"); grr.color_ramp.elements[0].color = (0.32, 0.22, 0.09, 1); grr.color_ramp.elements[1].color = (0.6, 0.45, 0.2, 1)
nt.links.new(gr.outputs["Fac"], grr.inputs[0])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (0.04, 0.055, 0.025, 1)
nt.links.new(lt.outputs[0], mx.inputs["Factor"]); nt.links.new(grr.outputs[0], mx.inputs[6])
# wet dark rock band near the shoreline
sepz = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sepz.inputs[0])
sh = nt.nodes.new("ShaderNodeMapRange"); sh.inputs[1].default_value = WL - 1; sh.inputs[2].default_value = WL + 4
nt.links.new(sepz.outputs["Z"], sh.inputs[0])
mx2 = nt.nodes.new("ShaderNodeMix"); mx2.data_type = 'RGBA'; mx2.inputs[6].default_value = (0.13, 0.11, 0.09, 1)
nt.links.new(sh.outputs[0], mx2.inputs["Factor"]); nt.links.new(mx.outputs[2], mx2.inputs[7])
nt.links.new(mx2.outputs[2], b.inputs["Base Color"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 3.0
nt.links.new(lt.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
terr.data.materials.append(M_T)

# ---- concrete arch dam across the canyon (convex towards the lake), crest road
M_DAM = principled("dam", (0.62, 0.6, 0.55), 0.7)
bm = bmesh.new(); R = 230.0; cy = DAM_Y - R + 30
ang = [math.radians(a) for a in range(-26, 27, 2)]
top, bot = [], []
for a in ang:
    x = R*math.sin(a); y = cy + R*math.cos(a)
    top.append((x, y, WL + 7.0)); bot.append((x, y - 8, -95))
vt = [bm.verts.new(p) for p in top]; vb = [bm.verts.new(p) for p in bot]
vt2 = [bm.verts.new((p[0], p[1] - 4, p[2])) for p in top]
for i in range(len(ang)-1):
    bm.faces.new([vt[i], vt[i+1], vb[i+1], vb[i]])
    bm.faces.new([vt2[i+1], vt2[i], vt[i], vt[i+1]])
    bm.faces.new([vb[i], vb[i+1], vt2[i+1], vt2[i]])
me = bpy.data.meshes.new("dam"); bm.to_mesh(me); bm.free()
dam = bpy.data.objects.new("dam", me); sc.collection.objects.link(dam); dam.data.materials.append(M_DAM)
for p in dam.data.polygons: p.use_smooth = True
# small railing posts along the funnel? no - real lip is bare. A buoy line keeps boats away:
M_BUOY = principled("buoy", (0.85, 0.82, 0.78), 0.4, coat=0.5)
M_BUOYR = principled("buoyr", (0.75, 0.25, 0.06), 0.4, coat=0.5)
for k in range(40):
    a = 2*math.pi*k/40
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.35, location=(48*math.cos(a), 48*math.sin(a) + 14, WL + 0.1))
    o = bpy.context.object; o.scale = (1, 1, 0.75); o.data.materials.append(M_BUOYR if k % 4 == 0 else M_BUOY)

# ---------------- sky + sun ----------------
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
SUNEL = float(os.environ.get("SUNEL", "5.0")); SUNROT = float(os.environ.get("SUNROT", "200"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT)
sky.altitude = 200; sky.air_density = 1.0; sky.aerosol_density = 2.0; sky.sun_intensity = 0.5
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.5
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 3.8; sun_d.color = (1.0, 0.62, 0.36); sun_d.angle = math.radians(0.8)
sun = bpy.data.objects.new("sun", sun_d); sc.collection.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90-SUNEL), 0, math.radians(180-SUNROT)))

# ---------------- camera ----------------
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 20000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.0):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.0, roll=0.0):
    cam.location = Vector(loc)
    from mathutils import Quaternion
    q = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll)
    e = q.to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e
def orbit(r, a, z): return (r*math.cos(math.radians(a)), r*math.sin(math.radians(a)), z)

def pose(t):
    for v in TIME_NODES: v.outputs[0].default_value = t
    if SHOT == "A":
        # drone glides in over the lake towards the hole, dam off to the side
        k = ease(t/7.6); cam_d.lens = lerp(30, 34, k)
        aim(orbit(lerp(170, 95, k), lerp(70, 58, k), lerp(70, 48, k)), (lerp(-20, 0, k), lerp(-30, -5, k), 0), t, math.radians(0.12))
    elif SHOT == "B":
        # low across the lip: the hole is wider than a house
        k = ease((t - 7.6)/5.2); cam_d.lens = lerp(24, 26, k)
        aim(orbit(lerp(26, 22, k), lerp(115, 95, k), lerp(4.2, 5.0, k)), (lerp(-3, -1, k), lerp(-6, -4, k), -2.5), t, math.radians(0.22), 3.0)
    elif SHOT == "C":
        # straight down into the throat, slowly rotating and sinking towards it
        k = ease((t - 12.8)/8.4); cam_d.lens = lerp(22, 25, k)
        aim((0.3, 0.5, lerp(42, 30, k)), (0, 0, -20), t, math.radians(0.15), 2.0, roll=math.radians(lerp(0, 35, k)))
    else:
        # rise and pull back: the whole scene at sunset, dam and hills
        k = ease((t - 21.2)/8.4); cam_d.lens = lerp(28, 30, k)
        aim(orbit(lerp(60, 150, k), lerp(-30, -45, k) + 180, lerp(28, 85, k)), (lerp(0, -10, k), lerp(0, -60, k), lerp(-2, -10, k)), t, math.radians(0.1))

# ---------------- render ----------------
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 3; sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_motion_blur = False; sc.render.fps = FPS
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.4"))

def screen(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return (v.x*RES[0], (1-v.y)*RES[1], v.z)
def shot_for(t):
    for k, (a, b) in SHOTS.items():
        if a <= t < b: return k
    return "D"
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
        meta[i] = {"hole": screen((0, 0, 0)), "lip": screen((-LIP_R, 0, WL)), "lip2": screen((LIP_R, 0, WL)), "dam": screen((0, DAM_Y - 30, WL))}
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

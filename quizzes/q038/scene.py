import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 8.2), "B": (8.2, 17.4), "C": (17.4, 26.4), "D": (26.4, 35.2)}

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(38)

def principled(name, color, rough=0.4, metal=0.0, coat=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m
def noisy(name, c0, c1, scale, rough=0.6, bumpd=0.02):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (*c0, 1); rp.color_ramp.elements[1].color = (*c1, 1)
    rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[1].position = 0.65
    nt.links.new(nz.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; bp.inputs["Distance"].default_value = bumpd
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
    return o
def box(name, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; o.data.materials.append(mat); return o
def cyl(name, loc, r, depth, mat, v=48, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=depth, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(mat); return smooth(o)
def lathe(name, prof, mat, v=64):
    """prof: list of (z, r) bottom->top; revolved around Z"""
    bm = bmesh.new(); rings = []
    for z, r in prof:
        rings.append([bm.verts.new((r*math.cos(2*math.pi*i/v), r*math.sin(2*math.pi*i/v), z)) for i in range(v)])
    for j in range(len(rings)-1):
        for i in range(v):
            bm.faces.new([rings[j][i], rings[j][(i+1) % v], rings[j+1][(i+1) % v], rings[j+1][i]])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat); return smooth(o)

M_FOAM = noisy("foam", (0.42, 0.15, 0.04), (0.6, 0.25, 0.08), 1.2, rough=0.85, bumpd=0.05)
M_WHITE = noisy("white", (0.74, 0.75, 0.77), (0.82, 0.83, 0.85), 2.0, rough=0.45)
M_GOLDF = principled("goldfoil", (0.8, 0.55, 0.2), 0.35, 0.8)
M_DARK = principled("dark", (0.03, 0.03, 0.035), 0.5)
M_METAL = principled("metal", (0.5, 0.5, 0.52), 0.3, 0.9)
M_NOZ = principled("noz", (0.08, 0.07, 0.07), 0.35, 0.8)
M_STEEL = noisy("steel", (0.18, 0.19, 0.2), (0.28, 0.29, 0.3), 0.8, rough=0.55)
M_CONC = noisy("conc", (0.32, 0.31, 0.29), (0.45, 0.44, 0.41), 0.2, rough=0.9)

Z0 = 10.0       # mobile launcher deck
# ---------------- SLS ----------------
core = lathe("core", [(Z0+4.0, 4.2), (Z0+4.5, 4.2), (Z0+65.0, 4.2)], M_FOAM)
# stringer rings on the core (subtle)
for z in (Z0+8, Z0+30, Z0+52, Z0+64.5):
    lathe("ring", [(z-0.15, 4.23), (z+0.15, 4.23)], M_FOAM)
cyl("aft", (0, 0, Z0+3.0), 4.3, 2.0, M_DARK)
for k in range(4):
    a = math.pi/4 + k*math.pi/2
    lathe(f"rs25_{k}", [(Z0+0.2, 1.15), (Z0+1.6, 0.8), (Z0+2.4, 0.45)], M_NOZ, v=32).location = (1.8*math.cos(a), 1.8*math.sin(a), 0)
for s in (1, -1):
    b_ = lathe(f"srb{s}", [(Z0+0.0, 2.6), (Z0+3.5, 1.95), (Z0+4.0, 1.85), (Z0+50.5, 1.85), (Z0+52.0, 1.6), (Z0+55.5, 0.7), (Z0+57.0, 0.05)], M_WHITE)
    b_.location = (0, s*6.4, 0)
    for z in (Z0+12, Z0+20, Z0+28, Z0+36, Z0+44):
        lathe("seg", [(z-0.2, 1.88), (z+0.2, 1.88)], M_METAL).location = (0, s*6.4, 0)
    for z in (Z0+8, Z0+48):
        box("strut", (0, s*5.0, z), (0.6, 2.4, 0.6), M_METAL)
# LVSA cone, ICPS, Orion stage adapter, service module fairings
lathe("lvsa", [(Z0+65.0, 4.2), (Z0+71.0, 2.8), (Z0+72.0, 2.65)], M_WHITE)
lathe("icps", [(Z0+72.0, 2.55), (Z0+76.0, 2.55)], M_GOLDF)
lathe("osa", [(Z0+76.0, 2.6), (Z0+78.5, 2.6)], M_WHITE)
lathe("smfair", [(Z0+78.5, 2.6), (Z0+83.5, 2.6)], M_WHITE)
# LAS: ogive fairing over the capsule, then the tower
LB = Z0 + 83.5
lathe("lasfair", [(LB, 2.62), (LB+1.0, 2.5), (LB+2.4, 1.95), (LB+3.6, 1.25), (LB+4.5, 0.65)], M_WHITE)
lathe("jett", [(LB+4.4, 0.62), (LB+6.4, 0.62), (LB+6.6, 0.5)], M_WHITE)
for k in range(4):
    a = k*math.pi/2 + math.pi/4
    n = lathe(f"jn{k}", [(0, 0.18), (0.5, 0.12)], M_NOZ, v=16)
    n.location = (0.62*math.cos(a), 0.62*math.sin(a), LB+6.0); n.rotation_euler = (0, 0, 0)
    n.rotation_euler = Euler((math.radians(-35)*math.sin(a)*-1, math.radians(-35)*math.cos(a), 0))
lathe("abort", [(LB+6.5, 0.48), (LB+11.6, 0.48), (LB+11.8, 0.56)], M_WHITE)
for k in range(4):
    a = k*math.pi/2
    # reverse-flow abort nozzles near the top of the motor, pointing down and out
    n = lathe(f"an{k}", [(0.0, 0.22), (-0.5, 0.3), (-1.2, 0.5)], M_NOZ, v=24)
    n.location = (0.62*math.cos(a), 0.62*math.sin(a), LB+11.3)
    n.rotation_euler = Euler((math.radians(28)*math.sin(a)*-1, math.radians(28)*math.cos(a), 0))
    box(f"anm{k}", (0.55*math.cos(a), 0.55*math.sin(a), LB+11.4), (0.7, 0.6, 0.7), M_WHITE, rot=(0, 0, a))
lathe("acm", [(LB+11.8, 0.56), (LB+12.8, 0.56), (LB+13.0, 0.5)], M_WHITE)
for k in range(8):
    a = k*math.pi/4
    cyl(f"acmp{k}", (0.57*math.cos(a), 0.57*math.sin(a), LB+12.3), 0.09, 0.05, M_DARK, v=12, rot=(math.pi/2, 0, a + math.pi/2))
lathe("nose", [(LB+13.0, 0.5), (LB+14.0, 0.38), (LB+15.0, 0.18), (LB+15.6, 0.02)], M_WHITE)
LAS_TOP = LB + 15.6
# black stripes/markings on LAS fairing
lathe("lasband", [(LB+0.2, 2.6), (LB+0.5, 2.58)], M_DARK)

# ---------------- mobile launcher ----------------
box("mlbase", (-6, 0, Z0/2), (48, 40, Z0), M_STEEL)
box("flame", (0, 0, Z0-0.05), (12, 12, 0.2), M_DARK)
TX, TW = -18.0, 12.0
for cx in (TX-TW/2, TX+TW/2):
    for cy in (-TW/2, TW/2):
        box("col", (cx, cy, Z0+60), (0.9, 0.9, 120), M_STEEL)
for z in range(int(Z0)+6, int(Z0)+120, 6):
    for (p, sz) in [((TX, -TW/2, z), (TW, 0.5, 0.5)), ((TX, TW/2, z), (TW, 0.5, 0.5)), ((TX-TW/2, 0, z), (0.5, TW, 0.5)), ((TX+TW/2, 0, z), (0.5, TW, 0.5))]:
        box("beam", p, sz, M_STEEL)
    for cy in (-TW/2, TW/2):
        box("diag", (TX, cy, z+3), (0.3, 0.3, 8.5), M_STEEL, rot=(0, math.radians(55 if (z//6) % 2 else -55), 0))
    for cx in (TX-TW/2, TX+TW/2):
        box("diag", (cx, 0, z+3), (0.3, 0.3, 8.5), M_STEEL, rot=(math.radians(55 if (z//6) % 2 else -55), 0, 0))
box("crane", (TX, 0, Z0+121), (14, 2, 1.5), M_STEEL)
# umbilical arms reaching to the rocket (crew access arm at Orion level)
for z, L_ in ((Z0+40, 7.5), (Z0+62, 7.5), (Z0+74, 9.0), (LB-2.0, 9.5)):
    box("arm", (TX + TW/2 + L_/2, 0, z), (L_, 2.4, 2.2), M_STEEL)
box("caa", (TX + TW/2 + 4.7, -1.6, LB-0.6), (9.4, 1.8, 2.6), M_WHITE)

# ---------------- pad, ground, water, lightning towers ----------------
box("pad", (0, 0, -0.5), (400, 400, 1.0), M_CONC)
M_GRASS = noisy("grass", (0.06, 0.08, 0.03), (0.13, 0.12, 0.05), 0.02, rough=0.95, bumpd=0.5)
bpy.ops.mesh.primitive_plane_add(size=8000, location=(0, 0, -0.9)); g = bpy.context.object; g.data.materials.append(M_GRASS)
M_WATER = principled("water", (0.02, 0.035, 0.04), 0.06)
bpy.ops.mesh.primitive_plane_add(size=60000, location=(0, 0, -1.2)); w_ = bpy.context.object; w_.data.materials.append(M_WATER)
# cut a big island out of the water: just let the grass sit above it (water visible beyond 4 km)
for k, (lx, ly) in enumerate([(200, -260), (200, 260), (-320, 0)]):
    lathe(f"lt{k}", [(0, 1.6), (180, 0.7), (182, 0.5)], M_STEEL, v=12).location = (lx, ly, 0)
    box("mast", (lx, ly, 186), (0.3, 0.3, 8), M_STEEL)

# ---------------- sky, sun ----------------
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNEL, SUNROT = float(os.environ.get("SUNEL", "3.5")), float(os.environ.get("SUNROT", "250"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 30
sky.aerosol_density = 2.5; sky.sun_intensity = 0.4; bg.inputs[1].default_value = 0.22
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.angle = math.radians(0.8); sun_d.energy = 4.0; sun_d.color = (1.0, 0.66, 0.4)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(180 - SUNROT)))   # matches the Nishita sun direction (sin r, cos r)
bpy.context.view_layer.update()
SUNDIR = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()

# ---------------- camera ----------------
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 80000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.5):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.5):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

def side_dir():
    """horizontal direction with the sun at the camera's side-back (warm side light)"""
    h = Vector((SUNDIR.x, SUNDIR.y, 0)).normalized()
    return h
def pose(t):
    h = side_dir(); perp = Vector((-h.y, h.x, 0))
    if SHOT == "A":
        k = ease(t/8.2)
        cam_d.lens = lerp(150, 165, k)
        d = (h*0.3 + perp*0.95).normalized()
        loc = d*lerp(620, 600, k) + Vector((0, 0, 4))
        aim(loc, (0, 0, 57), t, math.radians(0.03), 2.0)
    elif SHOT == "B":
        k = ease((t-8.2)/9.2)
        cam_d.lens = lerp(190, 230, k)
        d = (h*0.45 + perp*0.9).normalized()
        loc = d*330 + Vector((0, 0, 3))
        aim(loc, (0, 0, lerp(52, LAS_TOP - 6.0, k)), t, math.radians(0.03), 2.5)
    elif SHOT == "C":
        k = ease((t-17.4)/9.0)
        cam_d.lens = lerp(40, 44, k)
        ang = math.atan2(h.y, h.x) + math.radians(lerp(65, 25, k))
        r = lerp(30, 27, k)
        loc = Vector((r*math.cos(ang), r*math.sin(ang), LB + lerp(4.0, 8.0, k)))
        aim(loc, (0, 0, LB + lerp(6.5, 8.0, k)), t, math.radians(0.12), 3.0)
    else:
        k = ease((t-26.4)/8.8)
        cam_d.lens = lerp(820, 880, k)
        loc = -h*1500 + perp*lerp(-10, 6, k) + Vector((0, 0, 2.0))
        aim(loc, (0, 0, LAS_TOP - 8.0), t, math.radians(0.006), 1.5)
    sc.view_settings.exposure = EXPO + (-1.6 if SHOT == "D" else 0.0)

# ---------------- render ----------------
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
EXPO = float(os.environ.get("EXPO", "0.0")); sc.view_settings.exposure = EXPO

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
        meta[i] = {"top": screen((0, 0, LAS_TOP)), "lasb": screen((0, 0, LB + 4.4)), "base": screen((0, 0, Z0)),
                   "motor": screen((0, 0, LB + 11.2)), "caps": screen((0, 0, LB + 1.5))}
    json.dump(meta, open(f"{OUT}/meta.json", "w"))
else:
    os.makedirs(f"{OUT}/frames", exist_ok=True)
    step = int(os.environ.get("STEP", "3"))
    i0 = int(os.environ.get("IFROM", "0")); i1 = int(os.environ.get("ITO", int(END*FPS)))
    for i in range(i0, i1, step):
        out = f"{OUT}/frames/f{i:04d}.png"
        if os.path.exists(out): continue
        t = i/FPS; SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
        sc.render.filepath = out; bpy.ops.render.render(write_still=True)

import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #61 - reentry radio blackout: a capsule returning from the Moon is wrapped in a glowing shock layer high above the Pacific
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 8.4), "B": (8.4, 17.4), "C": (17.4, 25.0), "D": (25.0, 33.6)}
END = SHOTS["D"][1]

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(61)

def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    return m, nt
def MATH(nt, op, a, b=None):
    n_ = nt.nodes.new("ShaderNodeMath"); n_.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n_.inputs[i].default_value = v
        else: nt.links.new(v, n_.inputs[i])
    return n_.outputs[0]
def principled(name, color, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m
def tiles(name, c0, c1, scale, rough=0.6, sq=6.0):
    """backshell tiles: noise colour variation + a fine square grid as bump"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[1].position = 0.7
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = sq; br.inputs["Mortar Size"].default_value = 0.015
    br.offset = 0.0; br.inputs["Brick Width"].default_value = 0.5; br.inputs["Row Height"].default_value = 0.5
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.01
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
    return o
def lathe(name, prof, mat, v=64, parent=None):
    """prof: list of (z, r) revolved around local Z"""
    bm = bmesh.new(); rings = []
    for z, r in prof:
        rings.append([bm.verts.new((r*math.cos(2*math.pi*i/v), r*math.sin(2*math.pi*i/v), z)) for i in range(v)])
    for j in range(len(rings)-1):
        for i in range(v):
            bm.faces.new([rings[j][i], rings[j][(i+1) % v], rings[j+1][(i+1) % v], rings[j+1][i]])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat)
    if parent: o.parent = parent
    return smooth(o)

# ------------------------------------------------------------------ capsule (local +Z = heat shield direction = flight direction)
CAP = bpy.data.objects.new("capsule", None); coll.objects.link(CAP)
M_BACK = tiles("backshell", (0.50, 0.51, 0.52), (0.66, 0.67, 0.68), 3.0, rough=0.55, sq=7.0)
M_SHIELD = principled("shield", (0.10, 0.07, 0.05), 0.85)
M_DARK = principled("dark", (0.04, 0.04, 0.045), 0.5)
M_RING = principled("ring", (0.30, 0.30, 0.31), 0.4, 0.7)
RB = 2.5     # base radius (5 m diameter)
# heat shield: shallow spherical cap facing +Z
cap_prof = []
Rs = 6.0
for k in range(0, 13):
    r = RB*k/12; z = math.sqrt(Rs*Rs - r*r) - math.sqrt(Rs*Rs - RB*RB)
    cap_prof.append((z, max(r, 0.001)))
lathe("shield", list(reversed(cap_prof)), M_SHIELD, parent=CAP)
lathe("shoulder", [(0.0, RB), (-0.12, RB+0.02), (-0.25, RB - 0.04)], M_RING, parent=CAP)
# conical back shell (towards -Z), ~32.5 deg half angle
H = 3.0
lathe("cone", [(-0.25, RB-0.04), (-H, RB - 0.04 - (H-0.25)*math.tan(math.radians(32.5)))], M_BACK, parent=CAP)
rt = RB - 0.04 - (H-0.25)*math.tan(math.radians(32.5))
lathe("top", [(-H, rt), (-H-0.25, rt*0.92), (-H-0.35, rt*0.6), (-H-0.38, 0.01)], M_BACK, parent=CAP)
# docking hatch ring + window + RCS pods
lathe("dock", [(-H-0.36, 0.55), (-H-0.55, 0.55), (-H-0.6, 0.45)], M_RING, parent=CAP)
for k in range(4):
    a = k*math.pi/2 + 0.3
    z0 = -1.6; r0 = RB - 0.04 - (abs(z0)-0.25)*math.tan(math.radians(32.5))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(r0*math.cos(a), r0*math.sin(a), z0))
    o = bpy.context.object; o.scale = (0.35, 0.35, 0.08); o.rotation_euler = Euler((0, math.radians(57.5), a)).to_matrix().to_euler()
    o.rotation_euler = (Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(math.radians(-57.5), 3, 'Y')).to_euler()
    o.data.materials.append(M_DARK); o.parent = CAP
for k in range(2):
    a = math.pi + (k-0.5)*0.5
    z0 = -1.15; r0 = RB - 0.02 - (abs(z0)-0.25)*math.tan(math.radians(32.5))
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.17, depth=0.05, location=(r0*math.cos(a), r0*math.sin(a), z0))
    o = bpy.context.object; o.rotation_euler = (Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(math.radians(-57.5) + math.pi/2, 3, 'Y')).to_euler()
    o.data.materials.append(principled("win", (0.01, 0.01, 0.012), 0.05)); o.parent = CAP

# ------------------------------------------------------------------ plasma: shock layer in front of the shield + wake trail behind
GLOWMATS = []
def shock_mat(name, col, base):
    m, nt = node_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = 0.65
    nz.name = "nz"; nz.noise_dimensions = '4D'
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ff = MATH(nt, 'ADD', 0.25, MATH(nt, 'POWER', lw.outputs["Facing"], 1.5))        # brighter at grazing angles (limb of the glow shell)
    turb = MATH(nt, 'ADD', 0.45, MATH(nt, 'MULTIPLY', nz.outputs["Fac"], 1.1))
    s = MATH(nt, 'MULTIPLY', MATH(nt, 'MULTIPLY', ff, turb), base)
    k = nt.nodes.new("ShaderNodeMath"); k.operation = 'MULTIPLY'; k.name = "k"; k.inputs[1].default_value = 1.0
    nt.links.new(s, k.inputs[0]); nt.links.new(k.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs[0])
    GLOWMATS.append(m); return m
def trail_mat(name, col, base, L):
    m, nt = node_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
    d = MATH(nt, 'MULTIPLY', sp.outputs["Z"], -1.0/L)            # 0 at capsule, 1 at tail end
    cr = nt.nodes.new("ShaderNodeValToRGB"); c = cr.color_ramp
    c.elements[0].color = (1.0, 0.55, 0.25, 1); c.elements[1].color = (0.65, 0.12, 0.22, 1); c.elements[1].position = 1.0
    e = c.elements.new(0.25); e.color = (1.0, 0.28, 0.10, 1)
    nt.links.new(d, cr.inputs[0]); nt.links.new(cr.outputs[0], em.inputs["Color"])
    fall = MATH(nt, 'POWER', MATH(nt, 'MAXIMUM', MATH(nt, 'SUBTRACT', 1.0, d), 0.0), 2.2)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    core = MATH(nt, 'POWER', lw.outputs["Facing"], 0.0)  # placeholder 1
    face = MATH(nt, 'SUBTRACT', 1.0, lw.outputs["Facing"])
    face = MATH(nt, 'POWER', face, 2.5)   # soft edges: dim at grazing angles
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 5
    nz.name = "nz"; nz.noise_dimensions = '4D'
    mp = nt.nodes.new("ShaderNodeMapping"); mp.name = "map"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    turb = MATH(nt, 'ADD', 0.25, MATH(nt, 'MULTIPLY', nz.outputs["Fac"], 1.5))
    s = MATH(nt, 'MULTIPLY', MATH(nt, 'MULTIPLY', MATH(nt, 'MULTIPLY', fall, face), turb), base)
    k = nt.nodes.new("ShaderNodeMath"); k.operation = 'MULTIPLY'; k.name = "k"; k.inputs[1].default_value = 1.0
    nt.links.new(s, k.inputs[0]); nt.links.new(k.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs[0])
    GLOWMATS.append(m); return m

PLASMA = bpy.data.objects.new("plasma", None); coll.objects.link(PLASMA); PLASMA.parent = CAP
M_SHOCK = shock_mat("shock", (1.0, 0.30, 0.12), 3.2)
M_SHOCK2 = shock_mat("shock2", (1.0, 0.55, 0.25), 1.6)
# bow-shock shell just ahead of the shield, sweeping back past the shoulder
sh = []
for k in range(0, 15):
    u = k/14
    r = lerp(0.01, RB*1.4, u); z = 0.95 - 1.6*(u**1.7) - 0.5*max(0, u-0.75)
    sh.append((z, r))
lathe("bow", sh, M_SHOCK, v=48, parent=PLASMA)
sh2 = [(z*0.8 + 0.1, r*0.85) for z, r in sh]
lathe("bow2", sh2, M_SHOCK2, v=48, parent=PLASMA)
# wake: long flaring cone of glowing gas behind the capsule
TL = 140.0
M_TRAIL = trail_mat("trail", (1, 0.5, 0.3), 1.6, TL)
lathe("trail", [(-0.5, RB*1.35), (-6, RB*1.3), (-25, RB*1.2), (-70, RB*1.35), (-TL, RB*1.7)], M_TRAIL, v=40, parent=PLASMA)
M_TRAIL2 = trail_mat("trail2", (1, 0.5, 0.3), 0.35, TL*1.6)
lathe("trail2", [(-1.0, RB*1.7), (-20, RB*1.9), (-90, RB*2.4), (-TL*1.6, RB*3.0)], M_TRAIL2, v=40, parent=PLASMA)
for o in PLASMA.children:
    o.visible_shadow = False
    o.visible_diffuse = False if o.name.startswith("trail") else True
# orange light from the glow onto the back shell
gl = bpy.data.lights.new("glow", 'POINT'); gl.color = (1.0, 0.5, 0.3); gl.shadow_soft_size = 2.5
GLOW = bpy.data.objects.new("glow", gl); coll.objects.link(GLOW); GLOW.parent = CAP; GLOW.location = (0, 0, 1.6)
gl2 = bpy.data.lights.new("glow2", 'POINT'); gl2.color = (1.0, 0.45, 0.35); gl2.shadow_soft_size = 4.0
GLOW2 = bpy.data.objects.new("glow2", gl2); coll.objects.link(GLOW2); GLOW2.parent = CAP; GLOW2.location = (0, 0, -9)

def glow_level(t):
    """0..1 intensity of the reentry glow over the story"""
    g = 0.12 + 0.88*ease((t - 1.0)/9.0)
    g *= 1.0 - 0.85*ease((t - 29.6)/3.4)
    return g
def flicker(t):
    return 1.0 + 0.10*math.sin(t*37.0) + 0.07*math.sin(t*23.3 + 1.0) + 0.05*math.sin(t*61.0)

def set_glow(t):
    g = glow_level(t)*flicker(t)
    for m in GLOWMATS:
        nt = m.node_tree; nt.nodes["k"].inputs[1].default_value = g * (1.0 if m.name.startswith("shock") else 0.9)
        if "map" in nt.nodes: nt.nodes["map"].inputs["Location"].default_value = (0, 0, t*14.0)
        nt.nodes["nz"].inputs["W"].default_value = t*0.8
    gl.energy = 1800*g; gl2.energy = 14000*g

# ------------------------------------------------------------------ flight path
ALT0 = 82000.0
VEL = Vector((-2600.0, 0.0, -160.0))      # visual speed (m/s); real speed is ~11 km/s, background is far away anyway
AOA = math.radians(-20)                    # heat shield tilted relative to velocity
def cap_pos(t):
    return Vector((0, 0, ALT0)) + VEL*t
def cap_rot(t):
    d = VEL.normalized()
    q = d.to_track_quat('Z', 'X')            # local +Z along velocity
    m = q.to_matrix() @ Matrix.Rotation(AOA, 3, 'X') @ Matrix.Rotation(t*0.15, 3, 'Z')
    return m.to_euler()
def place(t):
    CAP.location = cap_pos(t); CAP.rotation_euler = cap_rot(t)
    # wake follows the velocity, not the body: counter-rotate the plasma group
    bpy.context.view_layer.update()
    inv = CAP.matrix_world.to_3x3().inverted()
    q = VEL.normalized().to_track_quat('Z', 'X').to_matrix()
    PLASMA.rotation_euler = (inv @ q).to_euler()

# ------------------------------------------------------------------ Earth
R = 6371000.0
def earth_mat():
    m, nt = node_mat("earth")
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # clouds: big billowy noise in object space (meters)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.00004; nz.inputs["Detail"].default_value = 14; nz.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.0000025; nz2.inputs["Detail"].default_value = 3
    nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
    cl = MATH(nt, 'MULTIPLY', MATH(nt, 'ADD', nz.outputs["Fac"], MATH(nt, 'MULTIPLY', nz2.outputs["Fac"], 0.35)), 1.0)
    cr = nt.nodes.new("ShaderNodeValToRGB"); c = cr.color_ramp
    c.elements[0].color = (0.004, 0.012, 0.028, 1); c.elements[0].position = 0.6
    c.elements[1].color = (0.62, 0.63, 0.66, 1); c.elements[1].position = 0.86
    nt.links.new(cl, cr.inputs[0])
    # fake atmosphere: towards grazing angles blend into haze
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.08
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'
    nt.links.new(MATH(nt, 'POWER', lw.outputs["Facing"], 0.6), mx.inputs["Factor"])
    nt.links.new(cr.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (0.30, 0.30, 0.40, 1)
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    rr = MATH(nt, 'ADD', 0.08, MATH(nt, 'MULTIPLY', cr.outputs[0], -0.0))
    nt.links.new(b.outputs[0], out.inputs[0])
    return m
bpy.ops.mesh.primitive_uv_sphere_add(segments=512, ring_count=256, radius=R, location=(0, 0, -R))
EARTH = bpy.context.object; EARTH.rotation_euler = (math.pi/2, 0, 0); EARTH.data.materials.append(earth_mat()); smooth(EARTH)

# ------------------------------------------------------------------ sky + sun (dawn, sun just above the horizon ahead)
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNEL, SUNROT = float(os.environ.get("SUNEL", "5.0")), float(os.environ.get("SUNROT", "250"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 80000
sky.sun_intensity = 0.6; bg.inputs[1].default_value = float(os.environ.get("BGS", "0.35"))
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.angle = math.radians(0.6); sun_d.energy = float(os.environ.get("SUNE", "3.0")); sun_d.color = (1.0, 0.62, 0.42)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
SE = max(SUNEL, 2.0)
sun.rotation_euler = Euler((math.radians(90 - SE), 0, math.radians(180 - SUNROT)))
bpy.context.view_layer.update()
SUNDIR = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 3.0e6; cam_d.clip_start = 0.2
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.0):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.0):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

def pose(t):
    P = cap_pos(t)
    if SHOT == "A":     # wide: capsule small above the curved horizon, glow starting
        k = ease(t/8.4)
        cam_d.lens = lerp(60, 70, k)
        loc = P + Vector((lerp(-260, -200, k), lerp(-330, -300, k), lerp(25, 20, k)))
        aim(loc, P + Vector((lerp(40, 20, k), 0, lerp(-55, -45, k))), t, math.radians(0.05))
    elif SHOT == "B":   # 3/4 front: the shock layer brightening, wake streaming back
        k = ease((t-8.4)/9.0)
        cam_d.lens = lerp(38, 42, k)
        loc = P + Vector((lerp(10, 14, k), lerp(-26, -22, k), lerp(5, 6, k)))
        aim(loc, P + Vector((lerp(2, 4, k), 0, lerp(-2.5, -2, k))), t, math.radians(0.25), 3.0)
    elif SHOT == "C":   # close from behind/side: look along the back shell into the glow
        k = ease((t-17.4)/7.6)
        cam_d.lens = lerp(24, 27, k)
        loc = P + Vector((lerp(15, 12, k), lerp(-11, -10, k), lerp(4.0, 3.0, k)))
        aim(loc, P + Vector((lerp(-3, -4, k), 0, lerp(-0.6, -1.0, k))), t, math.radians(0.45), 4.0)
    else:               # far telephoto: the fireball streak across the dawn sky, fading
        k = ease((t-25.0)/8.6)
        cam_d.lens = lerp(85, 95, k)
        loc = P + Vector((lerp(200, 160, k), -1150, 480))
        aim(loc, P + Vector((lerp(120, 60, k), 0, -60)), t, math.radians(0.02), 1.5)

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 16
sc.cycles.use_light_tree = True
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
def setup(t):
    global SHOT
    SHOT = shot_for(t); place(t); set_glow(t); pose(t); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(t); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS)):
        setup(i/FPS)
        mw = CAP.matrix_world
        meta[i] = {"cap": screen(mw @ Vector((0, 0, -1.2))), "shield": screen(mw @ Vector((0, 0, 0.4)))}
    json.dump(meta, open(f"{OUT}/meta.json", "w"))
else:
    os.makedirs(f"{OUT}/frames", exist_ok=True)
    step = int(os.environ.get("STEP", "2"))
    i0 = int(os.environ.get("IFROM", "0")); i1 = int(os.environ.get("ITO", int(END*FPS)))
    for i in range(i0, i1, step):
        out = f"{OUT}/frames/f{i:04d}.png"
        if os.path.exists(out): continue
        setup(i/FPS); sc.render.filepath = out; bpy.ops.render.render(write_still=True)

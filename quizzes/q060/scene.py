import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #60 - a brand-new tire covered in tiny rubber "hairs" (vent spews) rolls through a tire shop toward the evening sun.
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 6.2), "B": (6.2, 14.3), "C": (14.3, 24.3), "D": (24.3, 32.2)}
END = SHOTS["D"][1]
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(60)

def principled(name, color, rough=0.5, metal=0.0, coat=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m
def noisy(name, c1, c2, scale=2.0, rough=0.8, metal=0.0, bump=0.3, coord="Object", det=10):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = det; nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs[coord], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (*c1, 1); rp.color_ramp.elements[1].color = (*c2, 1)
    rp.color_ramp.elements[0].position = 0.3; rp.color_ramp.elements[1].position = 0.7
    nt.links.new(nz.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m
def obj_from_bm(name, bm, mat=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    if mat:
        for m_ in (mat if isinstance(mat, list) else [mat]): o.data.materials.append(m_)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def box(name, size, loc, mat, parent=None, rot=None, bev=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size; o.data.materials.append(mat)
    if rot: o.rotation_euler = rot
    if parent: o.parent = parent
    if bev:
        m_ = o.modifiers.new("bv", 'BEVEL'); m_.width = bev; m_.segments = 2
    return o

# ------------------------------------------------------------------ materials
M_RUBBER = noisy("rubber", (0.018, 0.018, 0.019), (0.035, 0.034, 0.033), 60, 0.78, 0.0, 0.15)
M_RUBNEW = principled("rubnew", (0.011, 0.011, 0.012), 0.5)      # fresh, slightly sheeny mould surface
M_HAIR = principled("hair", (0.013, 0.013, 0.014), 0.45)
M_RIM = principled("rim", (0.62, 0.63, 0.65), 0.22, 1.0)
M_RIMD = principled("rimdark", (0.08, 0.085, 0.09), 0.3, 1.0)
M_DISC = noisy("disc", (0.20, 0.19, 0.18), (0.35, 0.33, 0.31), 30, 0.4, 1.0, 0.2)
M_PAINT = principled("paint", (0.05, 0.10, 0.17), 0.25, 0.6, 1.0)
M_GLASS = principled("glass", (0.008, 0.01, 0.012), 0.03, 0.0, 1.0)
M_TRIM = principled("trim", (0.012, 0.012, 0.012), 0.5)
M_LAMP = principled("lamp", (0.6, 0.6, 0.6), 0.1, emit=(1.0, 0.25, 0.15), estr=3.0)
M_ASPH = noisy("asphalt", (0.035, 0.035, 0.037), (0.11, 0.105, 0.10), 140, 0.85, 0.0, 0.25)
M_LINE = noisy("line", (0.55, 0.55, 0.52), (0.75, 0.74, 0.70), 50, 0.7, 0.0, 0.1)
M_WALL = noisy("wall", (0.30, 0.31, 0.32), (0.42, 0.43, 0.44), 3, 0.8, 0.0, 0.1)
M_INTERIOR = principled("interior", (0.3, 0.28, 0.25), 0.8, emit=(1.0, 0.78, 0.5), estr=1.2)
M_SIGN = principled("sign", (0.6, 0.05, 0.03), 0.4)

# ------------------------------------------------------------------ tire (axis = local y), R = 0.334 to the tread surface
R_TREAD = 0.334; R_BASE = 0.322; SW = 0.114
def build_wheel(name, side, hairs=True):
    """side = -1: outer face toward -y"""
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    spin = bpy.data.objects.new(name + "_spin", None); coll.objects.link(spin); spin.parent = root
    N = 128
    prof = [(0.236, 0.096), (0.25, 0.108), (0.27, 0.1135), (0.29, 0.1145), (0.305, 0.112), (0.316, 0.105), (0.3215, 0.094), (R_BASE, 0.08),
            (R_BASE, -0.08), (0.3215, -0.094), (0.316, -0.105), (0.305, -0.112), (0.29, -0.1145), (0.27, -0.1135), (0.25, -0.108), (0.236, -0.096), (0.232, -0.084), (0.262, -0.076), (0.300, -0.068), (0.309, 0.0), (0.300, 0.068), (0.262, 0.076), (0.232, 0.084)]
    bm = bmesh.new(); rings = []
    for k in range(N):
        a = 2*math.pi*k/N
        rings.append([bm.verts.new((r*math.sin(a), y, r*math.cos(a))) for (r, y) in prof])
    for k in range(N):
        A = rings[k]; B = rings[(k+1) % N]
        for i in range(len(prof)):
            j = (i+1) % len(prof)
            bm.faces.new([A[i], B[i], B[j], A[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj_from_bm(name + "_carcass", bm, M_RUBNEW, True, spin)
    # tread blocks: 2 shoulder rows (with lateral grooves) + 2 centre rows (blocks with angled sipes)
    bm = bmesh.new()
    NB = 58; pitch = 2*math.pi/NB
    cols = [(-0.083, 0.030, 0.75), (-0.031, 0.044, 0.82), (0.031, 0.044, 0.82), (0.083, 0.030, 0.75)]
    TOPS = []
    for k in range(NB):
        for ci, (yc, w, fill) in enumerate(cols):
            a0 = k*pitch + (pitch*0.5 if ci in (1, 2) else 0.0)
            da = pitch*fill
            vs = []
            for (rr, a, dy) in ((R_BASE - 0.002, a0, -w/2), (R_BASE - 0.002, a0 + da, -w/2), (R_BASE - 0.002, a0 + da, w/2), (R_BASE - 0.002, a0, w/2),
                                (R_TREAD, a0 + 0.004, -w/2 + 0.0015), (R_TREAD, a0 + da - 0.004, -w/2 + 0.0015), (R_TREAD, a0 + da - 0.004, w/2 - 0.0015), (R_TREAD, a0 + 0.004, w/2 - 0.0015)):
                sk = 0.0 if ci in (0, 3) else (dy/w)*0.02*(1 if ci == 1 else -1)   # slight chevron
                vs.append(bm.verts.new((rr*math.sin(a + sk), yc + dy, rr*math.cos(a + sk))))
            for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                bm.faces.new([vs[i] for i in f])
            TOPS.append((a0 + da/2, yc, w, da))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj_from_bm(name + "_tread", bm, M_RUBNEW, False, spin)
    # sidewall details: two thin raised rings + short radial ribs near the shoulder (no lettering)
    bm = bmesh.new()
    for s in (-1, 1):
        for rr in (0.262, 0.298):
            ring = []
            for k in range(N):
                a = 2*math.pi*k/N
                ring.append([bm.verts.new(((rr + d)*math.sin(a), s*(SW + 0.0012), (rr + d)*math.cos(a))) for d in (-0.0015, 0.0015)])
            for k in range(N):
                A = ring[k]; B = ring[(k+1) % N]; bm.faces.new([A[0], B[0], B[1], A[1]])
        for k in range(72):
            a = 2*math.pi*(k + 0.5)/72
            for (r0, r1) in ((0.306, 0.316),):
                c0 = Vector((r0*math.sin(a), s*(SW - 0.001), r0*math.cos(a))); c1 = Vector((r1*math.sin(a), s*(SW - 0.006), r1*math.cos(a)))
                t_ = Vector((math.cos(a), 0, -math.sin(a)))*0.0022
                q = [bm.verts.new(p) for p in (c0 - t_, c0 + t_, c1 + t_, c1 - t_)]
                bm.faces.new(q)
    obj_from_bm(name + "_sidedeco", bm, M_RUBNEW, False, spin)
    # hairs (vent spews): thin rubber whiskers, ~0.6 mm radius, 5-12 mm long
    if hairs:
        bm = bmesh.new()
        def hair(p, d, L, r=0.0006):
            d = d.normalized(); a_ = d.orthogonal().normalized(); b_ = d.cross(a_)
            base = []; tip = []
            for j in range(5):
                ang = 2*math.pi*j/5
                off = a_*math.cos(ang) + b_*math.sin(ang)
                base.append(bm.verts.new(p + off*r - d*0.001)); tip.append(bm.verts.new(p + d*L + off*r*0.55))
            for j in range(5):
                bm.faces.new([base[j], base[(j+1) % 5], tip[(j+1) % 5], tip[j]])
            bm.faces.new(tip)
        hr = random.Random(7)
        for (ac, yc, w, da) in TOPS:
            nh = hr.choice((1, 2, 2, 3))
            for _ in range(nh):
                a = ac + hr.uniform(-da*0.35, da*0.35); y = yc + hr.uniform(-w*0.35, w*0.35)
                p = Vector((R_TREAD*math.sin(a), y, R_TREAD*math.cos(a)))
                rad = Vector((math.sin(a), 0, math.cos(a)))
                d = rad + Vector((hr.uniform(-0.35, 0.35), hr.uniform(-0.35, 0.35), hr.uniform(-0.35, 0.35)))
                hair(p, d, hr.uniform(0.006, 0.014), 0.0008)
        for s in (-1, 1):
            for _ in range(420):
                a = hr.uniform(0, 2*math.pi); rr = hr.uniform(0.25, 0.318)
                # sidewall y at radius rr (follow the bulge)
                ys = 0.1135 if rr < 0.30 else lerp(0.112, 0.095, (rr - 0.30)/0.02)
                p = Vector((rr*math.sin(a), s*ys, rr*math.cos(a)))
                d = Vector((0, s, 0)) + Vector((math.sin(a), 0, math.cos(a)))*hr.uniform(-0.2, 0.6) + Vector((hr.uniform(-0.3, 0.3), 0, hr.uniform(-0.3, 0.3)))
                hair(p, d, hr.uniform(0.006, 0.014), 0.0009)
        obj_from_bm(name + "_hairs", bm, M_HAIR, True, spin)
    return root, spin

# ------------------------------------------------------------------ the new tire rolling through the workshop toward the open door (+x)
TIRE, SPIN = build_wheel("tire", -1, hairs=True)
X_START, SPEED = -3.4, 0.26
def tire_x(t): return X_START + SPEED*t
DOOR_X = 4.2
# ------------------------------------------------------------------ workshop
M_CONC = noisy("concrete", (0.20, 0.20, 0.20), (0.33, 0.33, 0.32), 1.5, 0.55, 0.0, 0.05)
M_RACK = principled("rack", (0.30, 0.08, 0.03), 0.5, 0.4)
bpy.ops.mesh.primitive_plane_add(size=1, location=(-3.0, 0, 0)); o = bpy.context.object; o.scale = (14.4, 12, 1); o.data.materials.append(M_CONC)
bpy.ops.mesh.primitive_plane_add(size=600, location=(DOOR_X + 300, 0, -0.001)); bpy.context.object.data.materials.append(M_ASPH)
for k in range(40):
    box(f"lane{k}", (3.0, 0.14, 0.004), (DOOR_X + 6 + 0, k*9.0 - 180, 0.002), M_LINE, rot=(0, 0, math.pi/2))
box("wall_x1a", (0.3, 3.6, 4.4), (DOOR_X + 0.15, -4.3, 2.2), M_WALL)
box("wall_x1b", (0.3, 3.6, 4.4), (DOOR_X + 0.15, 4.3, 2.2), M_WALL)
box("lintel", (0.3, 5.0, 1.0), (DOOR_X + 0.15, 0, 3.9), M_WALL)
box("doorframe", (0.32, 5.0, 0.12), (DOOR_X + 0.15, 0, 3.4), M_TRIM)
box("wall_back", (0.3, 12, 4.4), (-10.2, 0, 2.2), M_WALL)
box("wall_l", (14.4, 0.3, 4.4), (-3.0, -6.1, 2.2), M_WALL)
box("wall_r", (14.4, 0.3, 4.4), (-3.0, 6.1, 2.2), M_WALL)
box("ceiling", (14.4, 12.4, 0.2), (-3.0, 0, 4.5), M_WALL)
box("stripe", (14.4, 0.02, 0.25), (-3.0, -5.94, 1.1), M_SIGN)
# racks of new tires along the side walls (tori, standing upright)
for side in (-1, 1):
    for k in range(9):
        x = -8.6 + k*1.15
        if side < 0 and x > -2.5: continue
        for lvl in range(2):
            box(f"rk{side}{k}{lvl}", (1.05, 0.9, 0.04), (x, side*5.3, 0.25 + lvl*1.15), M_RACK)
            for j in range(4):
                bpy.ops.mesh.primitive_torus_add(major_radius=0.27, minor_radius=0.095, major_segments=48, minor_segments=16,
                                                 location=(x - 0.36 + j*0.24, side*5.3, 0.62 + lvl*1.15), rotation=(math.pi/2, 0, 0.12*j))
                t_ = bpy.context.object; t_.data.materials.append(M_RUBNEW)
                for pp in t_.data.polygons: pp.use_smooth = True
# lifting platform + workbench props (dark shapes for depth)
box("lift_a", (3.8, 0.35, 0.12), (-6.5, -1.6, 0.06), M_RACK); box("lift_b", (3.8, 0.35, 0.12), (-6.5, 1.6, 0.06), M_RACK)
box("bench", (2.2, 0.7, 0.95), (-8.8, -4.5, 0.475), M_TRIM)
box("balancer", (0.7, 0.6, 1.1), (-1.2, 4.2, 0.55), principled("bal", (0.08, 0.12, 0.2), 0.4))
fl = bpy.data.lights.new("fill", 'AREA'); fl.energy = 420; fl.size = 6; fl.color = (0.85, 0.9, 1.0)
flo = bpy.data.objects.new("fill", fl); coll.objects.link(flo); flo.location = (-4.0, 0, 4.3)
# outside: trees and a low building across the road, silhouettes against the sunset
M_LEAF = noisy("leaf", (0.02, 0.03, 0.012), (0.05, 0.06, 0.025), 1.2, 0.9, 0.0, 0.4)
M_BARK = principled("bark", (0.04, 0.03, 0.025), 0.9)
for k in range(30):
    x = DOOR_X + 28 + rnd.uniform(0, 40); y = -70 + k*4.8 + rnd.uniform(-1.5, 1.5); hh = rnd.uniform(5, 9)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.25, depth=hh*0.5, location=(x, y, hh*0.25)); bpy.context.object.data.materials.append(M_BARK)
    for j in range(4):
        r_ = rnd.uniform(1.6, 2.8)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r_, location=(x + rnd.uniform(-1.2, 1.2), y + rnd.uniform(-1.2, 1.2), hh*0.55 + rnd.uniform(0, hh*0.45)))
        bpy.context.object.data.materials.append(M_LEAF)
box("farbldg", (8, 30, 4), (DOOR_X + 22, 30, 2), M_WALL)

kl = bpy.data.lights.new("key", 'AREA'); kl.energy = 0.0; kl.size = 0.8; kl.color = (1.0, 0.86, 0.72)
KEY = bpy.data.objects.new("key", kl); coll.objects.link(KEY)
def pose(t):
    x = tire_x(t)
    TIRE.location = (x, 0, R_TREAD); TIRE.rotation_euler = (0, 0, math.radians(1.5)*math.sin(t*0.4))
    SPIN.rotation_euler = (0, (x - X_START)/R_TREAD, 0)
    # warm work-light raking across the sidewall for the sidewall close-up
    kl.energy = 38.0 if SHOT == "C" else 0.0
    KEY.location = (x + 0.9, -0.75, R_TREAD + 0.35)
    KEY.rotation_euler = (Vector((x, -0.11, R_TREAD + 0.2)) - Vector(KEY.location)).to_track_quat('-Z', 'Y').to_euler()

# ------------------------------------------------------------------ sky + sun (evening)
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUN_ROT = float(os.environ.get("SUNROT", "-12")); SUN_EL = float(os.environ.get("SUNEL", "4"))
sky.sun_elevation = math.radians(SUN_EL); sky.sun_rotation = math.radians(90 - SUN_ROT); sky.altitude = 0; sky.aerosol_density = 2.0; sky.sun_intensity = 0.5
bg.inputs[1].default_value = 0.25
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 3.4; sun_d.color = (1.0, 0.64, 0.40); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUN_EL), 0, math.radians(SUN_ROT + 90)))

cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 5000; cam_d.clip_start = 0.01
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=1.6):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, fstop=None):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp); e.x += sx; e.z += sy; cam.rotation_euler = e
    if fstop:
        cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = fstop; cam_d.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
    else: cam_d.dof.use_dof = False

def cam_pose(t):
    tc = Vector((tire_x(t), 0, R_TREAD))
    if SHOT == "A":
        k = ease(t/6.2); cam_d.lens = lerp(30, 38, k)
        aim(tc + Vector((lerp(2.2, 1.6, k), -0.9, 0.42 - tc.z)), tc + Vector((-0.5, 0.2, 0.08)), t, math.radians(0.07))
    elif SHOT == "B":
        k = ease((t - 6.2)/8.1); cam_d.lens = lerp(45, 55, k)
        loc = tc + Vector((lerp(-0.34, -0.26, k), -0.06, 0.40))
        tgt = tc + Vector((0.06, 0.0, R_TREAD + 0.004))
        aim(loc, tgt, t, math.radians(0.05), fstop=4.0)
    elif SHOT == "C":
        k = ease((t - 14.3)/10.0); cam_d.lens = 50
        loc = tc + Vector((lerp(0.20, -0.08, k), -0.31, 0.12))
        tgt = tc + Vector((lerp(0.10, -0.08, k), -0.115, 0.25))
        aim(loc, tgt, t, math.radians(0.05), fstop=3.5)
    else:
        k = ease((t - 24.3)/7.9); cam_d.lens = lerp(26, 34, k)
        loc = Vector((tire_x(24.3) - 2.2, -0.7, 0.32))
        aim(loc, tc + Vector((0.3, 0, 0.1)), t, math.radians(0.06))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "12")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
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
def setup(t):
    global SHOT
    SHOT = shot_for(t); pose(t); bpy.context.view_layer.update(); cam_pose(t); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(t); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS)):
        t = i/FPS; setup(t); tc = Vector((tire_x(t), 0, R_TREAD))
        meta[i] = {"tire": screen(tc + Vector((0, -0.12, 0.36))), "tread": screen(tc + Vector((0.02, 0, R_TREAD + 0.01))),
                   "side": screen(tc + Vector((0.0, -0.12, 0.27))), "center": screen(tc)}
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

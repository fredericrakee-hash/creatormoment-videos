import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #53 - helical strakes on a steel chimney
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix, noise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 10.2), "B": (10.2, 15.0), "C": (15.0, 19.6), "C2": (19.6, 22.2), "D": (22.2, 27.4), "E": (27.4, 37.0)}
END = SHOTS["E"][1]
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)
def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(53)

HAZE = (1.0, 0.72, 0.50)
def add_haze(m, dist=1800.0, amt=0.85, col=HAZE, strength=0.5):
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

def principled(name, color, rough=0.5, metal=0.0, coat=0.0, haze=True, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1); b.inputs["Emission Strength"].default_value = emit[1]
    return add_haze(m) if haze else m
def mesh_obj(name, bm, mat, smooth=True, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def box(name, x0, x1, y0, y1, z0, z1, mat, parent=None, bev=0.04, seg=2):
    bm = bmesh.new(); g = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1-x0, y1-y0, z1-z0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), verts=bm.verts)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=bev, segments=seg, affect='EDGES', profile=0.5)
    o = mesh_obj(name, bm, mat, smooth=bev > 0, parent=parent)
    return o
def cyl(name, loc, r, depth, axis, mat, parent=None, verts=24):
    rot = {"x": (0, math.pi/2, 0), "y": (math.pi/2, 0, 0), "z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o


# ------------------------------------------------------------------ ground + distant hills
def terrain(x, y):
    d = math.hypot(x, y)
    h = clamp((d - 260)/300)*(6.0*noise.fractal(Vector((x/300, y/300, 0.3)), 0.6, 2.0, 5))
    far = clamp((d - 900)/700)
    h += far*(160*max(0.0, noise.fractal(Vector((x/900, y/900, 1.1)), 0.55, 2.0, 5) + 0.3))
    return h
def axis(a, b, da, ia, ib, db):
    out = []; v = a
    while v < b:
        out.append(v); v += da if (v < ia or v > ib) else db
    return out
XS = axis(-3000, 3000, 50.0, -400, 400, 8.0)
bm = bmesh.new(); vs = []
for y in XS: vs.append([bm.verts.new((x, y, terrain(x, y))) for x in XS])
for j in range(len(XS) - 1):
    for i in range(len(XS) - 1):
        bm.faces.new([vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]])
def ground_mat():
    m = bpy.data.materials.new("ground"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.02; nz.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.035, 0.04, 0.025, 1); cr.color_ramp.elements[1].color = (0.09, 0.08, 0.05, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 3.0; nz2.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5
    nt.links.new(nz2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return add_haze(m, dist=2500)
mesh_obj("terrain", bm, ground_mat())

def steel_mat(name, base=(0.32, 0.31, 0.30), rust=0.35, soot_top=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value = 0.55; b.inputs["Roughness"].default_value = 0.55
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # vertical streaks: noise stretched along z
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3.0, 3.0, 0.4)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.0; nz.inputs["Detail"].default_value = 8
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (*base, 1)
    cr.color_ramp.elements[1].color = (base[0]*0.8 + 0.06*rust, base[1]*0.8 - 0.05*rust, base[2]*0.8 - 0.08*rust, 1)
    cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[1].position = 0.7
    nt.links.new(nz.outputs["Fac"], cr.inputs[0])
    col = cr.outputs[0]
    if soot_top:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = soot_top[0]; mr.inputs[2].default_value = soot_top[1]
        nt.links.new(sep.outputs[2], mr.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (0.03, 0.028, 0.026, 1)
        nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(col, mx.inputs[6]); col = mx.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 25.0; nz2.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
    nt.links.new(nz2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return add_haze(m, dist=2500)

# ------------------------------------------------------------------ the steel chimney with three helical strakes
R = 1.3; HGT = 60.0; Z0 = 40.0; PITCH = 13.0; SH = 0.27; ST = 0.03
M_STEEL = steel_mat("steel", base=(0.30, 0.31, 0.32), rust=0.0, soot_top=(56.0, 60.5))
M_STRAKE = steel_mat("strake", base=(0.24, 0.245, 0.25), rust=0.0)
M_DARK = principled("dark", (0.03, 0.03, 0.03), 0.6, 0.3)
M_CONC = principled("concrete", (0.42, 0.40, 0.37), 0.9)
cyl("shell", (0, 0, HGT/2), R, HGT, "z", M_STEEL, verts=96)
cyl("flange", (0, 0, 0.4), R + 0.35, 0.8, "z", M_DARK, verts=48)
cyl("plinth", (0, 0, -0.3), R + 1.6, 1.2, "z", M_CONC, verts=48)
cyl("toprim", (0, 0, HGT - 0.15), R + 0.06, 0.3, "z", M_DARK, verts=96)
# open top: dark disc just below the rim
cyl("hole", (0, 0, HGT - 0.02), R - 0.03, 0.05, "z", principled("sootin", (0.005, 0.005, 0.005), 0.9), verts=64)
for k in range(7):    # stiffener rings / weld seams
    z = 6 + k*5.2
    cyl(f"ring{k}", (0, 0, z), R + 0.025, 0.12, "z", M_STEEL, verts=96)
def strake(k):
    bm = bmesh.new(); n = 520; prev = None
    for i in range(n + 1):
        z = Z0 + (HGT - 0.4 - Z0)*i/n
        a = 2*math.pi*(z - Z0)/PITCH + k*2*math.pi/3
        c, s_ = math.cos(a), math.sin(a)
        # rectangle section: radial from R to R+SH, thickness ST along z
        pts = [(R - 0.01, -ST/2), (R + SH, -ST/2), (R + SH, ST/2), (R - 0.01, ST/2)]
        ring = [bm.verts.new((r*c, r*s_, z + dz)) for r, dz in pts]
        if prev:
            for j in range(4): bm.faces.new([prev[j], prev[(j+1) % 4], ring[(j+1) % 4], ring[j]])
        prev = ring
    return mesh_obj(f"strake{k}", bm, M_STRAKE, smooth=False)
for k in range(3): strake(k)
# a few small brackets: duct at the base
box("duct", 1.0, 9.0, -0.9, 0.9, 3.0, 4.8, M_STEEL, bev=0.05)
box("ductv", 8.2, 10.0, -0.9, 0.9, 0.0, 4.8, M_STEEL, bev=0.05)

# ------------------------------------------------------------------ big concrete chimney nearby (no fins)
CX, CY = 45.0, 120.0
bm = bmesh.new(); seg = 64; rings = []
for i in range(41):
    z = 150*i/40; r = lerp(6.5, 3.6, i/40)
    rings.append([bm.verts.new((CX + r*math.cos(2*math.pi*j/seg), CY + r*math.sin(2*math.pi*j/seg), z)) for j in range(seg)])
for i in range(40):
    for j in range(seg):
        bm.faces.new([rings[i][j], rings[i][(j+1) % seg], rings[i+1][(j+1) % seg], rings[i+1][j]])
def conc_band():
    m = bpy.data.materials.new("cchim"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.88
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # red/white aviation bands on the top 20 m
    md = nt.nodes.new("ShaderNodeMath"); md.operation = 'MODULO'; md.inputs[1].default_value = 10.0; nt.links.new(sep.outputs[2], md.inputs[0])
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 5.0; nt.links.new(md.outputs[0], gt.inputs[0])
    top = nt.nodes.new("ShaderNodeMath"); top.operation = 'GREATER_THAN'; top.inputs[1].default_value = 130.0; nt.links.new(sep.outputs[2], top.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; nt.links.new(gt.outputs[0], mul.inputs[0]); nt.links.new(top.outputs[0], mul.inputs[1])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.5; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.30, 0.29, 0.27, 1); cr.color_ramp.elements[1].color = (0.45, 0.43, 0.40, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (0.45, 0.06, 0.04, 1)
    nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(cr.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return add_haze(m, dist=2500)
mesh_obj("cchimney", bm, conc_band())

# ------------------------------------------------------------------ the plant: halls, tanks, pipe racks
M_HALL = principled("hall", (0.28, 0.30, 0.32), 0.6, 0.3)
M_HALL2 = principled("hall2", (0.40, 0.36, 0.30), 0.7, 0.1)
M_ROOF = principled("roof", (0.10, 0.10, 0.11), 0.7, 0.3)
M_TANK = principled("tank", (0.62, 0.62, 0.60), 0.35, 0.6)
M_PIPE = principled("pipe", (0.35, 0.33, 0.30), 0.4, 0.7)
M_YEL = principled("yel", (0.55, 0.38, 0.03), 0.5, 0.2)
M_LAMP = principled("lamp", (1, 0.8, 0.5), 0.3, emit=((1.0, 0.75, 0.4), 18.0))
halls = [(-45, -15, 12, 34, 0, 16, M_HALL), (20, 55, 12, 40, 0, 13, M_HALL2), (-35, -8, -45, -20, 0, 11, M_HALL), (30, 70, -40, -15, 0, 9, M_HALL2),
         (-110, -60, -30, 10, 0, 18, M_HALL), (80, 130, 20, 70, 0, 14, M_HALL)]
for k, (x0, x1, y0, y1, z0, z1, m) in enumerate(halls):
    box(f"hall{k}", x0, x1, y0, y1, z0, z1, m, bev=0.1)
    box(f"roof{k}", x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, z1, z1 + 0.6, M_ROOF, bev=0.05)
    for j in range(int((x1 - x0)/6)):
        x = x0 + 3 + j*6
        box(f"win{k}_{j}", x - 1.6, x + 1.6, y0 - 0.06, y0 + 0.05, z1*0.55, z1*0.8, principled(f"wm{k}{j}", (0.02, 0.025, 0.03), 0.1, 0.0, coat=1.0) if j == 0 else bpy.data.materials[f"wm{k}0"], bev=0)
for k, (x, y, r, h) in enumerate([(-15, -70, 9, 14), (8, -72, 9, 14), (31, -70, 9, 14), (-40, 60, 7, 18), (-22, 62, 7, 18), (60, -80, 12, 12)]):
    cyl(f"tank{k}", (x, y, h/2), r, h, "z", M_TANK, verts=64)
    cyl(f"tankr{k}", (x, y, h + 0.4), r*0.98, 0.8, "z", M_TANK, verts=64)
    box(f"stair{k}", x + r*0.7, x + r*0.7 + 0.8, y - r*0.7, y - r*0.7 + 0.8, 0, h, M_YEL, bev=0)
for k in range(6):   # pipe rack
    x = -10 + k*9
    for s in (-1, 1): box(f"prc{k}{s}", x - 0.2, x + 0.2, -50 + s*1.8 - 0.2, -50 + s*1.8 + 0.2, 0, 6.5, M_PIPE, bev=0)
    box(f"prb{k}", x - 0.2, x + 0.2, -52, -48, 6.3, 6.6, M_PIPE, bev=0)
for j, (yy_, r) in enumerate([(-51.2, 0.35), (-50.3, 0.5), (-49.2, 0.3), (-48.5, 0.25)]):
    cyl(f"pipe{j}", (12, yy_, 6.6 + r), r, 60, "x", M_PIPE, verts=16)
for k in range(8):   # lamp posts along the road
    x = -60 + k*22
    box(f"lp{k}", x - 0.1, x + 0.1, -28.1, -27.9, 0, 9, M_PIPE, bev=0)
    box(f"lh{k}", x - 0.4, x + 0.4, -28.3, -27.7, 8.8, 9.0, M_LAMP, bev=0)
# fence + road
M_ASPH = principled("asph", (0.05, 0.05, 0.05), 0.75)
bm = bmesh.new(); bm.faces.new([bm.verts.new(v) for v in ((-400, -32, 0.02), (400, -32, 0.02), (400, -24, 0.02), (-400, -24, 0.02))]); mesh_obj("road", bm, M_ASPH, smooth=False)
# distant tree belts and pylons
CAMA = (210.0, -160.0)
M_LEAF = principled("leaf", (0.035, 0.045, 0.015), 0.85)
for k in range(900):
    a = rnd.uniform(0, 2*math.pi); d = rnd.uniform(220, 650); x, y = d*math.cos(a), d*math.sin(a)
    if rnd.random() > 0.55 + 0.4*noise.noise(Vector((x/150, y/150, 0.5))): continue
    _u = max(0.0, min(1.0, (x*CAMA[0] + y*CAMA[1])/(CAMA[0]**2 + CAMA[1]**2)))
    if math.hypot(x - _u*CAMA[0], y - _u*CAMA[1]) < 40: continue
    s = rnd.uniform(3, 6)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=s, location=(x, y, terrain(x, y) + s*0.9))
    o = bpy.context.object; o.data.materials.append(M_LEAF); o.scale.z = 1.2

# ------------------------------------------------------------------ motion: nothing moves except the camera (and a slow orbit)

# ------------------------------------------------------------------ sky + sun
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "100")); SUNEL = float(os.environ.get("SUNEL", "4"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 0; sky.aerosol_density = 2.0; sky.sun_intensity = 0.5
bg.inputs[1].default_value = 0.3
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 4.0; sun_d.color = (1.0, 0.66, 0.42); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(SUNROT + 90)))

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 20000; cam_d.clip_start = 0.05
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=1.6):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, fstop=None, fdist=None, rate=1.6):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e
    if fstop:
        cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = fstop
        cam_d.dof.focus_distance = fdist or (Vector(tgt) - Vector(loc)).length
    else: cam_d.dof.use_dof = False

def orbit(t):
    return 0.0
def pose(t):
    if SHOT == "A":
        # long lens from across the fields: the plant at sunset, slow push in
        k = ease(t/SHOTS["A"][1]); cam_d.lens = lerp(80, 105, k)
        loc = Vector((*CAMA, 7))
        aim(loc, Vector((0, 0, lerp(26, 34, k))), t, math.radians(0.02))
    elif SHOT == "B":
        # at the foot of the chimney, tilting up along the smooth steel
        a, b = SHOTS["B"]; k = ease((t - a)/(b - a)); cam_d.lens = lerp(20, 18, k)
        loc = Vector((9.0, -13.0, 1.7))
        aim(loc, Vector((0, 0, lerp(8, 52, k))), t, math.radians(0.06), rate=1.4)
    elif SHOT == "C":
        # drone orbiting the top: three fins wind around like a screw thread
        a, b = 15.0, 22.2; k = (t - a)/(b - a); ang = math.radians(lerp(-80, -20, k)); cam_d.lens = 35
        rr = lerp(17, 14, ease(k)); z = lerp(47, 51, ease(k))
        loc = Vector((rr*math.cos(ang), rr*math.sin(ang), z))
        aim(loc, Vector((0, 0, z + 1.0)), t, math.radians(0.05), rate=1.2, fstop=8.0, fdist=rr)
    elif SHOT == "C2":
        # lower down: the fins end, below them the shell is smooth
        a, b = SHOTS["C2"]; k = ease((t - a)/(b - a)); cam_d.lens = 32
        ang = math.radians(lerp(-35, -25, k)); rr = 15.0; z = lerp(43, 37, k)
        loc = Vector((rr*math.cos(ang), rr*math.sin(ang), z))
        aim(loc, Vector((0, 0, z - 0.5)), t, math.radians(0.05), rate=1.2, fstop=8.0, fdist=rr)
    elif SHOT == "D":
        # close to the shell, looking up along the fins into the sky
        a, b = SHOTS["D"]; k = ease((t - a)/(b - a)); cam_d.lens = lerp(24, 28, k)
        ang = math.radians(lerp(-40, -55, k))
        loc = Vector((4.2*math.cos(ang), 4.2*math.sin(ang), lerp(40.5, 43.0, k)))
        aim(loc, Vector((0.4, 0.2, 58.0)), t, math.radians(0.07), rate=1.6)
    else:
        # wide drone: the thin steel chimney beside the huge concrete one
        a, b = SHOTS["E"]; k = ease((t - a)/(b - a)); cam_d.lens = lerp(30, 26, k)
        loc = Vector((lerp(120, 150, k), lerp(-90, -120, k), lerp(30, 45, k)))
        aim(loc, Vector((18, 50, 48)), t, math.radians(0.03))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 4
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
    return "E"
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
        t = i/FPS; setup(t)
        a = 2*math.pi*(52.0 - Z0)/PITCH
        meta[i] = {"strake": screen((0, 0, 52.0)), "top": screen((0, 0, HGT)), "smooth": screen((0, 0, 22.0)), "base": screen((0, 0, 2.0)),
                   "conc": screen((CX, CY, 140.0)), "steel": screen((0, 0, 50.0))}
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


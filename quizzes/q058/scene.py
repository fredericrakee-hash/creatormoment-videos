import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #58 - product tanker with two spinning rotor sails (Flettner rotors) at sunset.
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 7.8), "B": (7.8, 17.4), "C": (17.4, 25.3), "D": (25.3, 34.4)}
END = SHOTS["D"][1]
SPEED = 9.0       # m/s, water flows past the (static) ship
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(58)

def principled(name, color, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    return m
def grime(m, scale=0.08, amt=0.25, dark=0.55):
    """streaky weathering: multiply base colour by a noise"""
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    col = tuple(b.inputs["Base Color"].default_value)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 6.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 12; nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[0].color = (col[0]*dark, col[1]*dark, col[2]*dark, 1)
    cr.color_ramp.elements[1].position = 0.35 + 0.6*(1-amt); cr.color_ramp.elements[1].color = col
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    return m

M_HULL = grime(principled("hull", (0.16, 0.035, 0.03), 0.42, 0.1, 0.1), 0.05, 0.4, 0.6)
M_RED = principled("boot", (0.03, 0.03, 0.035), 0.5)
M_DECK = grime(principled("deck", (0.07, 0.11, 0.08), 0.7), 0.15, 0.5, 0.6)
M_DOME = grime(principled("dome", (0.78, 0.78, 0.76), 0.38, 0.0, 0.15), 0.06, 0.35, 0.82)
M_WHITE = grime(principled("white", (0.80, 0.80, 0.78), 0.4), 0.1, 0.3, 0.8)
M_PIPE = principled("pipe", (0.55, 0.55, 0.52), 0.45, 0.6)
M_YEL = principled("yel", (0.75, 0.50, 0.04), 0.5)
M_GLASS = principled("glass", (0.01, 0.012, 0.015), 0.05, 0.0, 1.0)
M_FUN = principled("funnel", (0.70, 0.70, 0.68), 0.4)
M_BLK = principled("blk", (0.01, 0.01, 0.01), 0.5)
M_BAND = principled("band", (0.02, 0.10, 0.28), 0.4)

def mesh_obj(name, bm, mat, smooth=True, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    if isinstance(mat, list):
        for m_ in mat: o.data.materials.append(m_)
    else: o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
root = bpy.data.objects.new("shipRoot", None); coll.objects.link(root)

# ------------------------------------------------------------------ hull (lofted sections). x: stern -144 .. bow +144; z=0 waterline
LS, LB = -144.0, 144.0; B = 24.5; ZK = -11.5; ZD = 16.0
def half_beam(x):
    if x > 70: u = (x - 70)/(LB - 70); return B*max(0.02, math.sqrt(max(0.0, 1 - u**1.9)))
    if x < -112: u = (-112 - x)/(-112 - LS); return B*(1 - 0.22*u**2)
    return B
def section(x):
    hb = half_beam(x); pts = []
    # starboard (-y) from deck edge down to keel, across, up to port deck edge (closed via deck)
    bil = min(3.5, hb*0.5)
    zk = ZK + (0 if x < 118 else (x - 118)*0.55)      # keel rises at the forefoot
    zk = min(zk, ZD - 2)
    prof = [(-hb, ZD), (-hb, zk + bil)]
    for k in range(1, 6):
        a = math.pi/2*k/6; prof.append((-hb + bil*(1 - math.sin(a)), zk + bil*(1 - math.cos(a))))
    prof += [(-hb + bil, zk), (0.0, zk), (hb - bil, zk)]
    for k in range(1, 6):
        a = math.pi/2*k/6; prof.append((hb - bil*(1 - math.cos(a)), zk + bil*(1 - math.sin(a))))
    prof += [(hb, zk + bil), (hb, ZD)]
    out = []
    for (y, z) in prof:
        xx = x
        if x > 125: xx = x + (z - ZD)*0.35*((x - 125)/(LB - 125))      # raked stem
        if x < -138: xx = x - (z - ZK)*0.0
        out.append((xx, y, z))
    return out
def build_hull():
    bm = bmesh.new()
    xs = [LS + k*2.0 for k in range(int((LB - LS)/2.0) + 1)]
    rings = [[bm.verts.new(p) for p in section(x)] for x in xs]
    n = len(rings[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n - 1):
            f = bm.faces.new([a[i], a[i+1], b[i+1], b[i]])
            zc = sum(v.co.z for v in f.verts)/4
            f.material_index = 1 if zc < 0.6 else 0
        bm.faces.new([a[-1], a[0], b[0], b[-1]]).material_index = 2       # deck
    bm.faces.new(rings[0][::-1]).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0
    bm.normal_update()
    o = mesh_obj("hull", bm, [M_HULL, M_RED, M_DECK], False, root)
    for p in o.data.polygons: p.use_smooth = p.material_index != 2
    return o
hull = build_hull()
# bulwark at the forecastle + raised forecastle deck
def box(name, x0, x1, y0, y1, z0, z1, mat, bev=0.15, parent=root):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1-x0, y1-y0, z1-z0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), verts=bm.verts)
    if bev > 0: bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=bev, segments=2, affect='EDGES', profile=0.5)
    return mesh_obj(name, bm, mat, True, parent)
def cyl(name, loc, r, depth, mat, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat); o.parent = root
    for p in o.data.polygons: p.use_smooth = True
    return o

# ------------------------------------------------------------------ rotor sails: 30 m tall, 5 m diameter, top end plate
M_ROT = grime(principled("rotor", (0.80, 0.80, 0.78), 0.35, 0.0, 0.2), 0.06, 0.3, 0.85)
M_STRIPE = principled("stripe", (0.02, 0.09, 0.26), 0.4)
M_SEAM = principled("seam", (0.35, 0.35, 0.35), 0.5)
ROTX = [78.0, 34.0]
ROTORS = []
def rotor(xc):
    box(f"found{xc}", xc - 4.0, xc + 4.0, -4.0, 4.0, ZD, ZD + 2.2, M_WHITE, 0.2)
    piv = bpy.data.objects.new(f"rot{xc}", None); coll.objects.link(piv); piv.parent = root; piv.location = (xc, 0, ZD + 2.2)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.5, depth=30.0, location=(0, 0, 15.0))
    o = bpy.context.object; o.data.materials.append(M_ROT); o.parent = piv
    for p in o.data.polygons: p.use_smooth = True
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=3.6, depth=0.35, location=(0, 0, 30.1))
    o = bpy.context.object; o.data.materials.append(M_ROT); o.parent = piv
    for p in o.data.polygons: p.use_smooth = True
    # markings so the spin is visible: one wide dark stripe, a thin seam opposite, and a ring band near the top
    for (ang, w, m_) in ((0.0, 1.1, M_STRIPE), (2.3, 0.18, M_SEAM), (3.9, 0.18, M_SEAM)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(2.5*math.cos(ang), 2.5*math.sin(ang), 15.0))
        o = bpy.context.object; o.scale = (0.06, w, 29.6); o.rotation_euler = (0, 0, ang); o.data.materials.append(m_); o.parent = piv
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.53, depth=1.6, location=(0, 0, 26.5))
    o = bpy.context.object; o.data.materials.append(M_STRIPE); o.parent = piv
    for p in o.data.polygons: p.use_smooth = True
    ROTORS.append(piv)
for x in ROTX: rotor(x)
# deck piping: long pipe rack along the starboard side + crossovers
for y in (-14.5, -15.4, -16.3):
    cyl(f"pipe{y}", (20, y, ZD + 1.2), 0.32, 170, M_PIPE, rot=(0, math.pi/2, 0), verts=16)
for x in range(-60, 104, 8):
    box(f"pst{x}", x - 0.2, x + 0.2, -16.8, -14.0, ZD, ZD + 1.0, M_YEL, 0.02)
for xc in range(-90, 110, 26):
    box(f"cross{xc}", xc - 0.8, xc + 0.8, -18.0, 18.0, ZD, ZD + 1.2, M_PIPE, 0.05)
# centre-line catwalk + tank hatches (product tanker deck)
box("catwalk", -105, 110, -1.2, 1.2, ZD + 2.4, ZD + 2.6, M_YEL, 0.02)
for x in range(-100, 110, 10):
    box(f"cwp{x}", x - 0.15, x + 0.15, -0.15, 0.15, ZD, ZD + 2.4, M_YEL, 0.0)
for x in range(-95, 108, 18):
    for yy in (-8, 8):
        cyl(f"hatch{x}{yy}", (x, yy, ZD + 0.5), 1.1, 1.0, M_PIPE, verts=16)
# manifold amidships (between domes 2 and 3)
box("manifold", 16, 24, -21, 21, ZD, ZD + 3.0, M_PIPE, 0.1)
box("manifold2", 17, 23, -21.5, -17, ZD, ZD + 5.5, M_YEL, 0.1)
box("manifold3", 17, 23, 17, 21.5, ZD, ZD + 5.5, M_YEL, 0.1)
# forecastle + mast
box("fcle", 112, 136, -18, 18, ZD, ZD + 3.0, M_HULL, 0.3)
cyl("fmast", (124, 0, ZD + 11), 0.5, 16, M_WHITE)
box("fmast_x", 123.8, 124.2, -2.5, 2.5, ZD + 15, ZD + 15.3, M_WHITE, 0.02)
# accommodation block at the stern + bridge + funnel
box("acc", -136, -108, -17, 17, ZD, ZD + 16, M_WHITE, 0.3)
box("acc2", -134, -110, -15, 15, ZD + 16, ZD + 22, M_WHITE, 0.3)
box("bridge", -116, -108, -24.0, 24.0, ZD + 22, ZD + 26.5, M_WHITE, 0.25)
box("bwin", -108.15, -107.9, -22, 22, ZD + 23.6, ZD + 25.6, M_GLASS, 0.0)
for k in range(7):
    z = ZD + 1.8 + k*3.1
    if z < ZD + 21: box(f"win{k}", -108.12, -107.95, -14, 14, z, z + 1.2, M_GLASS, 0.0)
box("wheel_top", -116, -110, -8, 8, ZD + 26.5, ZD + 28.0, M_WHITE, 0.1)
cyl("radarmast", (-113, 0, ZD + 31), 0.4, 6, M_WHITE)
box("radar", -113.4, -112.6, -3.0, 3.0, ZD + 34.0, ZD + 34.4, M_BLK, 0.02)
box("funnel", -136, -126, -5.5, 5.5, ZD + 22, ZD + 34, M_FUN, 0.6)
box("funtop", -136.1, -125.9, -5.6, 5.6, ZD + 32, ZD + 34.1, M_BLK, 0.3)
box("funband", -136.1, -125.9, -5.6, 5.6, ZD + 27, ZD + 29.2, M_BAND, 0.3)
# lifeboat (orange) on the side
M_OR = principled("orange", (0.85, 0.22, 0.02), 0.5)
for s in (1, -1): box(f"lb{s}", -128, -118, s*17.5 - 2, s*17.5 + 2, ZD + 9, ZD + 12, M_OR, 0.8)
# tiny crew figure for scale (orange coverall) on deck near dome 1
def person(x, y):
    p = bpy.data.objects.new("crew", None); coll.objects.link(p); p.parent = root; p.location = (x, y, ZD)
    for (nm, lc, r, d) in (("body", (0, 0, 1.05), 0.22, 0.75), ("legs", (0, 0, 0.42), 0.17, 0.85)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=d, location=lc); o = bpy.context.object; o.data.materials.append(M_OR); o.parent = p
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.15, location=(0, 0, 1.62)); o = bpy.context.object; o.data.materials.append(M_WHITE); o.parent = p
    return p
CREW = person(54.0, -8.0)

# ------------------------------------------------------------------ sea
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
sea = bpy.context.object; sea.name = "sea"
oc = sea.modifiers.new("ocean", 'OCEAN')
oc.geometry_mode = 'GENERATE'; oc.size = 1.0; oc.spatial_size = 90; oc.resolution = 14
oc.repeat_x = 14; oc.repeat_y = 14; oc.wave_scale = 1.0; oc.choppiness = 1.3; oc.wind_velocity = 11; oc.random_seed = 39
wm = bpy.data.materials.new("water"); wm.use_nodes = True
bw = wm.node_tree.nodes["Principled BSDF"]
bw.inputs["Base Color"].default_value = (0.004, 0.016, 0.022, 1); bw.inputs["Roughness"].default_value = 0.08; bw.inputs["IOR"].default_value = 1.33
_nt = wm.node_tree
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _mp = _nt.nodes.new("ShaderNodeMapping")
_nt.links.new(_tc.outputs["Object"], _mp.inputs["Vector"])
_nz = _nt.nodes.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 0.3; _nz.inputs["Detail"].default_value = 10; _nz.inputs["Roughness"].default_value = 0.6
_nt.links.new(_mp.outputs["Vector"], _nz.inputs["Vector"])
_bp = _nt.nodes.new("ShaderNodeBump"); _bp.inputs["Strength"].default_value = 0.3; _bp.inputs["Distance"].default_value = 0.4
_nt.links.new(_nz.outputs["Fac"], _bp.inputs["Height"]); _nt.links.new(_bp.outputs["Normal"], bw.inputs["Normal"])
sea.data.materials.append(wm)
SEA0 = (-630.0, -630.0)
sea.location = (*SEA0, 0)
bpy.ops.mesh.primitive_plane_add(size=200000, location=(0, 0, -0.4)); bpy.context.object.name = "seafar"; bpy.context.object.data.materials.append(wm)

def foam_mat(name, scale=0.12, lo=0.44, hi=0.58):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    df = nt.nodes.new("ShaderNodeBsdfPrincipled"); df.inputs["Base Color"].default_value = (0.92, 0.94, 0.95, 1); df.inputs["Roughness"].default_value = 0.85
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    tc = nt.nodes.new("ShaderNodeTexCoord"); mpn = nt.nodes.new("ShaderNodeMapping"); mpn.name = "flow"
    nt.links.new(tc.outputs["Object"], mpn.inputs["Vector"])
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = scale; n1.inputs["Detail"].default_value = 14; n1.inputs["Roughness"].default_value = 0.72
    nt.links.new(mpn.outputs["Vector"], n1.inputs["Vector"])
    gr = nt.nodes.new("ShaderNodeAttribute"); gr.attribute_name = "fade"; gr.attribute_type = "GEOMETRY"
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = lo; rp.color_ramp.elements[1].position = hi
    nt.links.new(n1.outputs["Fac"], rp.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
    nt.links.new(rp.outputs[0], mul.inputs[0]); nt.links.new(gr.outputs["Fac"], mul.inputs[1])
    nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(df.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m
def foam_strip(name, pts, mat):
    bm = bmesh.new(); prev = None; fades = []
    for (x, yi, yo, z, f) in pts:
        a = bm.verts.new((x, yi, z)); m_ = bm.verts.new((x, yi*0.6 + yo*0.4, z*0.5 + 0.15)); b_ = bm.verts.new((x, yo, 0.15)); fades += [f, f*0.8, f*0.1]
        if prev:
            bm.faces.new([prev[0], prev[1], m_, a]); bm.faces.new([prev[1], prev[2], b_, m_])
        prev = (a, m_, b_)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    at = me.attributes.new("fade", 'FLOAT', 'POINT')
    for k, v in enumerate(fades): at.data[k].value = v
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(mat)
    return o
FOAM = foam_mat("foam", lo=0.48, hi=0.62)
for s in (-1, 1):
    pts = []
    for k in range(90):
        x = LB + 1 - k*3.2
        hb = half_beam(min(x, LB - 0.5))*0.99
        spread = 1.0 + k*0.16
        pts.append((x, s*(hb + 0.05), s*(hb + spread), 0.5 + 2.2*math.exp(-k/5), max(0.0, 0.75 - k/70)))
    foam_strip(f"foam{s}", pts, FOAM)
pts = []
for k in range(80):
    x = LS - 1 - k*6
    w = 14 + k*1.1
    pts.append((x, -w, w, 0.2, max(0.0, 0.85 - k/80)))
foam_strip("wake", pts, FOAM)
def set_flow(t):
    FOAM.node_tree.nodes["flow"].inputs["Location"].default_value = (SPEED*t, 0, 0)

# ------------------------------------------------------------------ sky + sun (sunset)
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "-35")); SUNEL = float(os.environ.get("SUNEL", "3.2"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 0; sky.aerosol_density = 2.0; sky.sun_intensity = 0.5
bg.inputs[1].default_value = 0.22
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 3.6; sun_d.color = (1.0, 0.62, 0.38); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90 - SUNEL), 0, math.radians(SUNROT + 90)))
# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 100000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=1.6):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, fstop=None, fdist=None):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp); e.x += sx; e.z += sy; cam.rotation_euler = e
    if fstop:
        cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = fstop
        cam_d.dof.focus_distance = fdist or (Vector(tgt) - Vector(loc)).length
    else: cam_d.dof.use_dof = False

def pose(t):
    set_flow(t)
    oc.time = t*0.9
    sea.location = (SEA0[0] - (SPEED*t) % 90, SEA0[1], 0)
    root.location = (0, 0, 0.25*math.sin(t*0.5))
    root.rotation_euler = (math.radians(0.6)*math.sin(t*0.4 + 1), math.radians(0.25)*math.sin(t*0.3), 0)
    CREW.location = (54.0 - 0.9*(t - 17.4), -8.0, ZD)
    for k, r in enumerate(ROTORS): r.rotation_euler = (0, 0, 2*math.pi*0.55*t + k*1.7)
    if SHOT == "A":
        k = ease(t/7.8); cam_d.lens = lerp(62, 72, k)
        aim((lerp(520, 495, k), lerp(-330, -300, k), 95), (15, 0, 24), t, math.radians(0.05))
    elif SHOT == "B":
        k = ease((t - 7.8)/9.6); cam_d.lens = 32
        loc = Vector((lerp(-40, 60, k), -95, 40))
        tgt = Vector((lerp(0, 85, k), 0, ZD + 16))
        aim(loc, tgt, t, math.radians(0.07))
    elif SHOT == "C":
        k = ease((t - 17.4)/7.9); cam_d.lens = lerp(18, 20, k)
        loc = Vector((lerp(64, 62, k), -11.5, ZD + 2.8))
        tgt = Vector((78, 0, ZD + lerp(20, 24, k)))
        aim(loc, tgt, t, math.radians(0.06))
    else:
        k = ease((t - 25.3)/9.1); cam_d.lens = lerp(90, 100, k)
        aim((lerp(-430, -400, k), -580, 12), (lerp(15, 40, k), 0, 26), t, math.radians(0.04))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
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
    oc.show_viewport = False; oc.show_render = False
    meta = {}
    for i in range(0, int(END*FPS)):
        t = i/FPS; setup(t); mw = root.matrix_world
        meta[i] = {"rot1": screen(mw @ Vector((ROTX[0], 0, ZD + 33))), "rot2": screen(mw @ Vector((ROTX[1], 0, ZD + 33))),
                   "rot1m": screen(mw @ Vector((ROTX[0], -2.5, ZD + 17))), "rot1b": screen(mw @ Vector((ROTX[0], -2.5, ZD + 3))),
                   "crew": screen(mw @ Vector((CREW.location.x, -8.0, ZD + 1.8))), "ship": screen(mw @ Vector((0, 0, ZD)))}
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

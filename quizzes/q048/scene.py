import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #48 - bow thruster: a ferry slides sideways to the quay, water churning at the bow
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 7.2), "B": (7.2, 16.2), "C": (16.2, 24.6), "D": (24.6, 33.2)}
END = SHOTS["D"][1]
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(48)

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

M_HULL = grime(principled("hull", (0.012, 0.03, 0.075), 0.38, 0.1, 0.2), 0.05, 0.35, 0.6)
M_RED = principled("boot", (0.25, 0.025, 0.02), 0.5)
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

# ------------------------------------------------------------------ hull (ferry). x: stern -100 .. bow +100; z=0 waterline
LS, LB = -100.0, 100.0; B = 14.0; ZK = -6.5; ZD = 9.0
def half_beam(x):
    if x > 40: u = (x - 40)/(LB - 40); return B*max(0.02, math.sqrt(max(0.0, 1 - u**1.7)))
    if x < -85: u = (-85 - x)/(-85 - LS); return B*(1 - 0.12*u**2)
    return B
def section(x):
    hb = half_beam(x); pts = []
    bil = min(2.5, hb*0.5)
    zk = ZK + (0 if x < 80 else (x - 80)*0.45); zk = min(zk, ZD - 2)
    flare = 0.0 if x < 60 else 1.6*((x - 60)/(LB - 60))     # bow flare: wider at deck level
    prof = [(-hb - flare, ZD), (-hb, 0.0), (-hb, zk + bil)]
    for k in range(1, 6):
        a = math.pi/2*k/6; prof.append((-hb + bil*(1 - math.sin(a)), zk + bil*(1 - math.cos(a))))
    prof += [(-hb + bil, zk), (0.0, zk), (hb - bil, zk)]
    for k in range(1, 6):
        a = math.pi/2*k/6; prof.append((hb - bil*(1 - math.cos(a)), zk + bil*(1 - math.sin(a))))
    prof += [(hb, zk + bil), (hb, 0.0), (hb + flare, ZD)]
    out = []
    for (y, z) in prof:
        xx = x
        if x > 88: xx = x + (z - ZD)*0.5*((x - 88)/(LB - 88))
        out.append((xx, y, z))
    return out
def build_hull():
    bm = bmesh.new()
    xs = [LS + k*1.0 for k in range(int(LB - LS) + 1)]
    rings = [[bm.verts.new(p) for p in section(x)] for x in xs]
    n = len(rings[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n - 1):
            f = bm.faces.new([a[i], a[i+1], b[i+1], b[i]])
            zc = sum(v.co.z for v in f.verts)/4
            f.material_index = 1 if zc < 0.4 else 0
        bm.faces.new([a[-1], a[0], b[0], b[-1]]).material_index = 2
    bm.faces.new(rings[0][::-1]).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0
    bm.normal_update()
    o = mesh_obj("hull", bm, [M_HULL, M_RED, M_DECK], False, root)
    for p in o.data.polygons: p.use_smooth = p.material_index != 2
    return o
hull = build_hull()
def box(name, x0, x1, y0, y1, z0, z1, mat, bev=0.15, parent=root):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1-x0, y1-y0, z1-z0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), verts=bm.verts)
    if bev > 0: bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=bev, segments=2, affect='EDGES', profile=0.5)
    return mesh_obj(name, bm, mat, True, parent)
def cyl(name, loc, r, depth, mat, rot=(0, 0, 0), verts=24, parent=root):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat); o.parent = parent
    for p in o.data.polygons: p.use_smooth = True
    return o
# white hull band (upper hull, car decks) + superstructure decks with window bands
M_WH = grime(principled("whitehull", (0.80, 0.81, 0.80), 0.35, 0.0, 0.2), 0.08, 0.25, 0.85)
DK = 3.0
for k in range(6):
    z0 = ZD + k*DK
    xf = 64 - k*1.2 - (6.0 if k == 5 else 0.0)
    xa = -92 + (0 if k < 4 else (k - 3)*6)
    hb = B - 0.3 - (0.0 if k < 5 else 2.0)
    box(f"deck{k}", xa, xf, -hb, hb, z0, z0 + DK, M_WH, 0.35)
    # window band both sides + front
    if k >= 1:
        box(f"winL{k}", xa + 3, xf - 2, -hb - 0.06, -hb + 0.3, z0 + 1.0, z0 + 2.2, M_GLASS, 0.0)
        box(f"winR{k}", xa + 3, xf - 2, hb - 0.3, hb + 0.06, z0 + 1.0, z0 + 2.2, M_GLASS, 0.0)
        box(f"winF{k}", xf - 0.3, xf + 0.06, -hb + 1.5, hb - 1.5, z0 + 1.0, z0 + 2.2, M_GLASS, 0.0)
# bridge with wings
box("bridge", 44, 52, -B - 1.0, B + 1.0, ZD + 6*DK, ZD + 6*DK + 3.2, M_WH, 0.25)
box("bwin", 51.9, 52.15, -B, B, ZD + 6*DK + 1.0, ZD + 6*DK + 2.6, M_GLASS, 0.0)
# blue stripe along the white hull band
box("stripeL", -96, 88, -B - 0.08, -B + 0.4, ZD - 2.2, ZD - 1.2, M_BAND, 0.0)
box("stripeR", -96, 88, B - 0.4, B + 0.08, ZD - 2.2, ZD - 1.2, M_BAND, 0.0)
# funnel aft
box("funnel", -76, -62, -5.0, 5.0, ZD + 6*DK, ZD + 6*DK + 9, M_FUN, 1.2)
box("funtop", -76.1, -61.9, -5.1, 5.1, ZD + 6*DK + 7.4, ZD + 6*DK + 9.1, M_BLK, 0.8)
box("funband", -76.1, -61.9, -5.1, 5.1, ZD + 6*DK + 3.5, ZD + 6*DK + 5.5, M_BAND, 0.8)
cyl("mast", (40, 0, ZD + 6*DK + 7), 0.35, 8, M_WH)
box("radar", 39.6, 40.4, -3.0, 3.0, ZD + 6*DK + 9, ZD + 6*DK + 9.3, M_BLK, 0.02)
# lifeboats (orange) in a row on both sides
M_OR = principled("orange", (0.85, 0.22, 0.02), 0.5)
for s in (1, -1):
    for k in range(5):
        box(f"lb{s}{k}", -40 + k*14, -30 + k*14, s*(B - 0.4) - 1.6, s*(B - 0.4) + 1.6, ZD + 3*DK + 0.4, ZD + 3*DK + 2.8, M_OR, 0.7)
# foredeck: mooring winches + bollards
for s in (-1, 1):
    cyl(f"win{s}", (76, s*5, ZD + 0.8), 0.8, 1.6, M_PIPE, rot=(math.pi/2, 0, 0))
    for k in range(2): cyl(f"bol{s}{k}", (82 + k*3, s*8, ZD + 0.5), 0.35, 1.0, M_BLK)
# bow thruster tunnel openings on both sides (dark disc + grille bars)
XT = 84.0; ZT = -1.1; RT = 1.25
M_TUN = principled("tunnel", (0.004, 0.004, 0.005), 0.6)
for s in (-1, 1):
    hb = half_beam(XT)
    cyl(f"tun{s}", (XT, s*(hb + 0.02), ZT), RT, 0.08, M_TUN, rot=(math.pi/2, 0, 0), verts=40)
    for k in range(-2, 3):
        box(f"gr{s}{k}", XT + k*0.45 - 0.05, XT + k*0.45 + 0.05, s*(hb + 0.04) - 0.04, s*(hb + 0.04) + 0.04, ZT - RT*0.95, ZT + RT*0.95, M_PIPE, 0.0)
# ------------------------------------------------------------------ quay + harbour
QY = -18.0
M_CON = grime(principled("concrete", (0.42, 0.40, 0.37), 0.85), 0.1, 0.5, 0.7)
box("quay", -400, 400, QY - 60, QY, -9, 2.2, M_CON, 0.3, None)
M_FEND = principled("fender", (0.02, 0.02, 0.02), 0.8)
for k in range(-26, 27):
    cyl(f"fe{k}", (k*15.0, QY + 0.9, -0.3), 0.9, 3.6, M_FEND, parent=None)
    cyl(f"qb{k}", (k*15.0 + 7.0, QY - 1.6, 2.8), 0.4, 1.2, principled(f"bol{k}", (0.12, 0.12, 0.13), 0.5, 0.6), parent=None)
box("edge", -400, 400, QY - 0.6, QY, 2.2, 2.45, M_YEL, 0.05, None)
box("terminal", -120, 60, QY - 55, QY - 25, 2.2, 22, principled("term", (0.55, 0.57, 0.6), 0.4, 0.3), 0.6, None)
box("termglass", -118, 58, QY - 25.1, QY - 24.9, 6, 18, M_GLASS, 0.0, None)
box("gangway", 10, 40, QY - 8, QY - 4, 12, 15, principled("gw", (0.6, 0.6, 0.62), 0.4, 0.3), 0.3, None)
for k in range(3):
    x = 160 + k*40
    for dx in (-6, 6):
        box(f"cr{k}{dx}", x + dx - 0.8, x + dx + 0.8, QY - 40, QY - 38.4, 2.2, 45, principled(f"crane{k}{dx}", (0.6, 0.12, 0.05), 0.5, 0.3), 0.1, None)
    box(f"crb{k}", x - 7, x + 7, QY - 50, QY + 30, 45, 48, principled(f"crb{k}", (0.6, 0.12, 0.05), 0.5, 0.3), 0.2, None)
# lamp posts
for k in range(-6, 7):
    cyl(f"lp{k}", (k*40 + 20, QY - 6, 9), 0.18, 14, M_PIPE, parent=None)
# far shore / hills
M_HILL = principled("hills", (0.05, 0.07, 0.04), 0.9)
for k in range(14):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=(rnd.uniform(-2500, 2500), rnd.uniform(-1600, -1200), -10))
    o = bpy.context.object; o.scale = (rnd.uniform(250, 500), 200, rnd.uniform(60, 140)); o.data.materials.append(M_HILL)
# ------------------------------------------------------------------ water
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
sea = bpy.context.object; sea.name = "sea"
oc = sea.modifiers.new("ocean", 'OCEAN')
oc.geometry_mode = 'GENERATE'; oc.size = 1.0; oc.spatial_size = 60; oc.resolution = 12
oc.repeat_x = 12; oc.repeat_y = 12; oc.wave_scale = 0.5; oc.choppiness = 1.0; oc.wind_velocity = 6; oc.random_seed = 48
wm = bpy.data.materials.new("water"); wm.use_nodes = True
bw = wm.node_tree.nodes["Principled BSDF"]
bw.inputs["Base Color"].default_value = (0.006, 0.022, 0.026, 1); bw.inputs["Roughness"].default_value = 0.07; bw.inputs["IOR"].default_value = 1.33
_nt = wm.node_tree
_tc = _nt.nodes.new("ShaderNodeTexCoord")
_nz = _nt.nodes.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 0.4; _nz.inputs["Detail"].default_value = 10; _nz.inputs["Roughness"].default_value = 0.6
_nt.links.new(_tc.outputs["Object"], _nz.inputs["Vector"])
_bp = _nt.nodes.new("ShaderNodeBump"); _bp.inputs["Strength"].default_value = 0.25; _bp.inputs["Distance"].default_value = 0.3
_nt.links.new(_nz.outputs["Fac"], _bp.inputs["Height"]); _nt.links.new(_bp.outputs["Normal"], bw.inputs["Normal"])
sea.data.materials.append(wm)
sea.location = (-360, -360 + 0, 0)
bpy.ops.mesh.primitive_plane_add(size=200000, location=(0, 0, -0.25)); bpy.context.object.name = "seafar"; bpy.context.object.data.materials.append(wm)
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
# ------------------------------------------------------------------ churning water at the tunnel outlet (+y side)
def churn_mat():
    m = bpy.data.materials.new("churn"); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    df = nt.nodes.new("ShaderNodeBsdfPrincipled"); df.inputs["Base Color"].default_value = (0.85, 0.9, 0.9, 1); df.inputs["Roughness"].default_value = 0.6
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    tc = nt.nodes.new("ShaderNodeTexCoord"); mpn = nt.nodes.new("ShaderNodeMapping"); mpn.name = "flow"
    nt.links.new(tc.outputs["Object"], mpn.inputs["Vector"])
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.noise_dimensions = '4D'; n1.name = "n4"
    n1.inputs["Scale"].default_value = 1.3; n1.inputs["Detail"].default_value = 14; n1.inputs["Roughness"].default_value = 0.72; n1.inputs["Distortion"].default_value = 0.4
    nt.links.new(mpn.outputs["Vector"], n1.inputs["Vector"])
    gr = nt.nodes.new("ShaderNodeAttribute"); gr.attribute_name = "fade"; gr.attribute_type = "GEOMETRY"
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.40; rp.color_ramp.elements[1].position = 0.56
    nt.links.new(n1.outputs["Fac"], rp.inputs[0])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.noise_dimensions = '4D'; n2.name = "n4b"; n2.inputs["Scale"].default_value = 0.18; n2.inputs["Detail"].default_value = 3
    nt.links.new(mpn.outputs["Vector"], n2.inputs["Vector"])
    r2 = nt.nodes.new("ShaderNodeMapRange"); r2.inputs[1].default_value = 0.3; r2.inputs[2].default_value = 0.6
    nt.links.new(n2.outputs["Fac"], r2.inputs[0])
    g2 = nt.nodes.new("ShaderNodeMath"); g2.operation = 'MULTIPLY'
    nt.links.new(gr.outputs["Fac"], g2.inputs[0]); nt.links.new(r2.outputs[0], g2.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
    nt.links.new(rp.outputs[0], mul.inputs[0]); nt.links.new(g2.outputs[0], mul.inputs[1])
    am = nt.nodes.new("ShaderNodeMath"); am.operation = 'MULTIPLY'; am.name = "amt"; am.inputs[1].default_value = 0.0
    nt.links.new(mul.outputs[0], am.inputs[0])
    nt.links.new(am.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(df.outputs[0], mx.inputs[2])
    bpn = nt.nodes.new("ShaderNodeBump"); bpn.inputs["Strength"].default_value = 0.25
    nt.links.new(n1.outputs["Fac"], bpn.inputs["Height"]); nt.links.new(bpn.outputs["Normal"], df.inputs["Normal"])
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m
M_CH = churn_mat()
def churn_disc():
    bm = bmesh.new(); NR, NA = 14, 48; rows = []
    for j in range(NR + 1):
        r = j/NR; rows.append([bm.verts.new((r*math.cos(2*math.pi*i/NA), r*math.sin(2*math.pi*i/NA), 0.0)) for i in range(NA)])
    for j in range(NR):
        for i in range(NA): bm.faces.new([rows[j][i], rows[j][(i+1) % NA], rows[j+1][(i+1) % NA], rows[j+1][i]])
    me = bpy.data.meshes.new("churn"); bm.to_mesh(me); bm.free()
    at = me.attributes.new("fade", 'FLOAT', 'POINT')
    for k, v in enumerate(me.vertices):
        r = v.co.length; ang = math.atan2(v.co.y, v.co.x)
        at.data[k].value = max(0.0, 1 - r**1.6)*(0.55 + 0.45*max(0.0, math.sin(ang)))
    o = bpy.data.objects.new("churn", me); coll.objects.link(o); o.data.materials.append(M_CH); return o
CH = churn_disc(); CH.parent = root
HBT = half_beam(XT)
CH.location = (XT, HBT + 5.0, 0.12)
# boils: low white mounds right at the outlet
M_BOIL = principled("boil", (0.8, 0.85, 0.86), 0.5)
BOILS = []
for k in range(0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1, location=(0, 0, -50))
    o = bpy.context.object; o.data.materials.append(M_BOIL); o.parent = root
    for p in o.data.polygons: p.use_smooth = True
    d = o.modifiers.new("d", 'DISPLACE'); tx = bpy.data.textures.new(f"bt{k}", 'CLOUDS'); tx.noise_scale = 0.4; d.texture = tx; d.strength = 0.5
    BOILS.append((o, rnd.uniform(-2.2, 2.2), rnd.uniform(0.5, 4.5), rnd.uniform(0, 6.28), rnd.uniform(0.7, 1.3)))
T_ON = 8.3
def set_churn(t):
    a = ease((t - T_ON)/1.2)
    M_CH.node_tree.nodes["amt"].inputs[1].default_value = 2.2*a
    M_CH.node_tree.nodes["n4"].inputs["W"].default_value = t*1.4; M_CH.node_tree.nodes["n4b"].inputs["W"].default_value = t*0.5
    M_CH.node_tree.nodes["flow"].inputs["Location"].default_value = (0, -2.2*t, 0)
    s = lerp(3.0, 14.0, a)*(1 + 0.04*math.sin(t*3))
    CH.scale = (s*0.85, s, 1)
    CH.location = (XT, HBT + 1.0 + s*0.75, 0.15)
    for o, dx, dy, ph, sz in BOILS:
        if a <= 0.01: o.location = (0, 0, -50); continue
        r = a*sz*(1.1 + 0.35*math.sin(t*4.0 + ph))
        o.location = (XT + dx, HBT + dy*a, -0.1)
        o.scale = (r*1.3, r*1.1, r*0.4)

# ------------------------------------------------------------------ ship motion
Y0, Y1 = 46.0, QY + B + 3.2          # centreline y start / end
YAW0 = math.radians(7.0)
def ship_state(t):
    u = ease((t - 6.5)/27.0)
    x = lerp(-45.0, 0.0, 1 - (1 - min(1.0, t/14.0))**2)
    y = lerp(Y0, Y1, u*0.6)
    yaw = lerp(YAW0, 0.0, u)
    return x, y, yaw
PIV = Vector((-80.0, 0, 0))
def place_ship(t):
    x, y, yaw = ship_state(t)
    # rotate about a point near the stern so the bow does most of the sideways travel
    p = Vector((PIV.x*math.cos(yaw), PIV.x*math.sin(yaw), 0))
    root.location = (x + PIV.x - p.x, y - p.y, 0.15*math.sin(t*0.5))
    root.rotation_euler = (math.radians(0.3)*math.sin(t*0.4 + 1), math.radians(0.15)*math.sin(t*0.3), yaw)

# ------------------------------------------------------------------ sky + sun (late afternoon, golden)
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
SUNROT = float(os.environ.get("SUNROT", "30")); SUNEL = float(os.environ.get("SUNEL", "7"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT); sky.altitude = 0; sky.aerosol_density = 2.0; sky.sun_intensity = 0.5
bg.inputs[1].default_value = 0.25
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 3.8; sun_d.color = (1.0, 0.7, 0.45); sun_d.angle = math.radians(0.6)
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
    oc.time = t*0.8
    place_ship(t); set_churn(t); bpy.context.view_layer.update()
    mw = root.matrix_world
    bow = mw @ Vector((XT, HBT, 0))
    if SHOT == "A":
        k = ease(t/7.2); cam_d.lens = lerp(38, 44, k)
        aim((lerp(260, 240, k), lerp(230, 210, k), lerp(85, 75, k)), mw @ Vector((10, 0, 6)), t, math.radians(0.04))
    elif SHOT == "B":
        # standing on the quay ahead of the bow: the bow slides in toward us
        k = ease((t - 7.2)/9.0); cam_d.lens = lerp(30, 34, k)
        aim((lerp(150, 146, k), QY - 3.0, 4.2), (lerp(85, 88, k), lerp(14, 6, k), 7.5), t, math.radians(0.05))
    elif SHOT == "C":
        # from a small boat on the open-water side, close to the waterline at the bow
        k = ease((t - 16.2)/8.4); cam_d.lens = lerp(28, 32, k)
        cam_d.lens = lerp(34, 38, k)
        aim(bow + Vector((lerp(30, 26, k), lerp(32, 28, k), lerp(10.0, 9.0, k))), bow + Vector((-6.0, 7.0, 1.0)), t, math.radians(0.12))
    else:
        # drone straight down-ish: the ship closes the last gap to the quay, water churning at the bow
        k = ease((t - 24.6)/8.6); cam_d.lens = lerp(24, 27, k)
        aim((lerp(70, 62, k), lerp(60, 48, k), lerp(170, 160, k)), (lerp(48, 44, k), lerp(8, 2, k), 0), t, math.radians(0.03))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.3"))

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
        meta[i] = {"ship": screen(mw @ Vector((0, 0, ZD + 10))), "bow": screen(mw @ Vector((XT, HBT, 2.0))),
                   "churn": screen(mw @ Vector((XT, HBT + 6, 0))), "quay": screen((60, QY, 2.5)), "gapq": screen((92, QY, 0)), "gaps": screen(mw @ Vector((92, -half_beam(92), 0)))}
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

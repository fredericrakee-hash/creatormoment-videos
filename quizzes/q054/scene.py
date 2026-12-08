import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #54 - dazzle camouflage: a 1918 cargo steamer in wild stripes, seen from a U-boat periscope
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 5.0), "B": (5.0, 10.9), "C": (10.9, 19.2), "D": (19.2, 28.9), "E": (28.9, 32.4)}
END = SHOTS["E"][1]
SPEED = 5.5       # m/s, water flows past the (static) ship
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(54)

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

# ------------------------------------------------------------------ dazzle paint: random cells, each with its own stripe angle / width / palette
def dazzle_mat(name, scale=0.045, seed=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.6; b.inputs["Metallic"].default_value = 0.05
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
    cb = nt.nodes.new("ShaderNodeCombineXYZ"); L(sp.outputs[0], cb.inputs[0]); L(sp.outputs[2], cb.inputs[1]); cb.inputs[2].default_value = seed
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = '3D'; vo.inputs["Scale"].default_value = scale; vo.inputs["Randomness"].default_value = 0.9
    L(cb.outputs[0], vo.inputs["Vector"])
    sc_ = nt.nodes.new("ShaderNodeSeparateColor"); L(vo.outputs["Color"], sc_.inputs[0])
    ang = nt.nodes.new("ShaderNodeMath"); ang.operation = 'MULTIPLY'; ang.inputs[1].default_value = 3.14159; L(sc_.outputs[0], ang.inputs[0])
    vr = nt.nodes.new("ShaderNodeVectorRotate"); vr.rotation_type = 'Z_AXIS'; L(cb.outputs[0], vr.inputs["Vector"]); L(ang.outputs[0], vr.inputs["Angle"])
    wsc = nt.nodes.new("ShaderNodeMath"); wsc.operation = 'MULTIPLY_ADD'; wsc.inputs[1].default_value = 0.10; wsc.inputs[2].default_value = 0.035
    L(sc_.outputs[1], wsc.inputs[0])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.wave_profile = 'SAW'
    wv.inputs["Distortion"].default_value = 0.0; wv.inputs["Detail"].default_value = 0.0
    L(vr.outputs[0], wv.inputs["Vector"]); L(wsc.outputs[0], wv.inputs["Scale"])
    # palette A: black / white;  palette B: navy / pale blue-grey / mid blue
    ra = nt.nodes.new("ShaderNodeValToRGB"); ra.color_ramp.interpolation = 'CONSTANT'
    ra.color_ramp.elements[0].color = (0.012, 0.013, 0.016, 1); ra.color_ramp.elements[1].position = 0.5; ra.color_ramp.elements[1].color = (0.62, 0.63, 0.62, 1)
    rb = nt.nodes.new("ShaderNodeValToRGB"); rb.color_ramp.interpolation = 'CONSTANT'
    rb.color_ramp.elements[0].color = (0.015, 0.03, 0.07, 1); rb.color_ramp.elements[1].position = 0.38; rb.color_ramp.elements[1].color = (0.35, 0.42, 0.50, 1)
    e3 = rb.color_ramp.elements.new(0.7); e3.color = (0.07, 0.14, 0.26, 1)
    L(wv.outputs["Fac"], ra.inputs[0]); L(wv.outputs["Fac"], rb.inputs[0])
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.45; L(sc_.outputs[2], gt.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L(gt.outputs[0], mx.inputs[0]); L(ra.outputs[0], mx.inputs[6]); L(rb.outputs[0], mx.inputs[7])
    # weathering
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.4; nz.inputs["Detail"].default_value = 10; L(tc.outputs["Object"], nz.inputs["Vector"])
    gm = nt.nodes.new("ShaderNodeMapRange"); gm.inputs[3].default_value = 0.75; gm.inputs[4].default_value = 1.0; L(nz.outputs["Fac"], gm.inputs[0])
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
    L(mx.outputs[2], mul.inputs[6]); L(gm.outputs[0], mul.inputs[7]); L(mul.outputs[2], b.inputs["Base Color"])
    return m
M_HULL = dazzle_mat("dazzle")
M_DAZ2 = dazzle_mat("dazzle2", 0.07, 3.0)
M_RED = principled("boot", (0.16, 0.03, 0.02), 0.6)
M_DECK = grime(principled("deck", (0.16, 0.11, 0.07), 0.75), 0.15, 0.5, 0.6)
M_GREY = grime(principled("grey", (0.30, 0.32, 0.33), 0.55), 0.1, 0.3, 0.8)
M_GLASS = principled("glass", (0.01, 0.012, 0.015), 0.05, 0.0, 1.0)
M_BLK = principled("blk", (0.01, 0.01, 0.01), 0.5)
M_WOOD = principled("wood", (0.22, 0.14, 0.08), 0.7)
M_ROPE = principled("rope", (0.05, 0.045, 0.04), 0.8)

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

# ------------------------------------------------------------------ hull: 1910s cargo steamer, ~130 m. x: stern -65 .. bow +65; z=0 waterline
LS, LB = -65.0, 65.0; B = 8.6; ZK = -7.0; ZD = 6.0
def half_beam(x):
    if x > 18: u = (x - 18)/(LB - 18); return B*max(0.02, math.sqrt(max(0.0, 1 - u**1.7)))
    if x < -42: u = (-42 - x)/(-42 - LS); return B*(1 - 0.45*u**1.6)
    return B
def sheer(x):     # deck rises towards bow and stern
    return ZD + 0.0008*x*x
def section(x):
    hb = half_beam(x); zd = sheer(x); pts = []
    bil = min(2.2, hb*0.5)
    zk = ZK + (0 if x < 55 else (x - 55)*0.6)
    zk = min(zk, zd - 2)
    prof = [(-hb, zd), (-hb, zk + bil)]
    for k in range(1, 6):
        a = math.pi/2*k/6; prof.append((-hb + bil*(1 - math.sin(a)), zk + bil*(1 - math.cos(a))))
    prof += [(-hb + bil, zk), (0.0, zk), (hb - bil, zk)]
    for k in range(1, 6):
        a = math.pi/2*k/6; prof.append((hb - bil*(1 - math.cos(a)), zk + bil*(1 - math.sin(a))))
    prof += [(hb, zk + bil), (hb, zd)]
    out = []
    for (y, z) in prof:
        xx = x
        if x > 60: xx = x - (z - zd)*0.08*((x - 60)/(LB - 60))     # near-vertical straight stem
        if x < -60: xx = x + (z - zd)*0.25*((-60 - x)/(-60 - LS))  # counter stern overhang
        out.append((xx, y, z))
    return out
def build_hull():
    bm = bmesh.new()
    xs = [LS + k*1.0 for k in range(int((LB - LS)/1.0) + 1)]
    rings = [[bm.verts.new(p) for p in section(x)] for x in xs]
    n = len(rings[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n - 1):
            f = bm.faces.new([a[i], a[i+1], b[i+1], b[i]])
            zc = sum(v.co.z for v in f.verts)/4
            f.material_index = 1 if zc < 0.3 else 0
        bm.faces.new([a[-1], a[0], b[0], b[-1]]).material_index = 2
    bm.faces.new(rings[0][::-1]).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0
    bm.normal_update()
    o = mesh_obj("hull", bm, [M_HULL, M_RED, M_DECK], False, root)
    for p in o.data.polygons: p.use_smooth = p.material_index != 2
    return o
hull = build_hull()
def box(name, x0, x1, y0, y1, z0, z1, mat, bev=0.1, parent=root):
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
def rod(name, p, q, r, mat):
    p, q = Vector(p), Vector(q); d = q - p
    o = cyl(name, (p + q)/2, r, d.length, mat, verts=8)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o
# raised forecastle + poop, bulwarks
box("fcle", 50, 64, -6.5, 6.5, sheer(50), sheer(50) + 2.4, M_HULL, 0.15)
box("poop", -63, -50, -6.8, 6.8, sheer(-50), sheer(-50) + 2.4, M_HULL, 0.15)
# midship house + bridge + wheelhouse (dazzled too)
box("house", -14, 8, -7.2, 7.2, ZD, ZD + 3.0, M_DAZ2, 0.1)
box("house2", -10, 6, -6.0, 6.0, ZD + 3.0, ZD + 5.6, M_DAZ2, 0.1)
box("bridgew", 2.5, 5.5, -8.4, 8.4, ZD + 5.6, ZD + 6.0, M_WOOD, 0.05)
box("wheelh", 1.5, 5.5, -3.2, 3.2, ZD + 6.0, ZD + 8.4, M_DAZ2, 0.08)
box("wwin", 5.45, 5.6, -2.8, 2.8, ZD + 7.0, ZD + 7.9, M_GLASS, 0.0)
for s in (-1, 1):
    box(f"rail{s}", 2.6, 5.4, s*8.3 - 0.05, s*8.3 + 0.05, ZD + 6.0, ZD + 7.0, M_GREY, 0.0)
    for k in range(4): box(f"port{s}{k}", -9 + k*3.6, -8.4 + k*3.6, s*6.05 - 0.05, s*6.05 + 0.05, ZD + 3.9, ZD + 4.5, M_GLASS, 0.0)
    # lifeboats in davits
    for k, x in enumerate((-8.0, -2.5)):
        box(f"lb{s}{k}", x - 2.4, x + 2.4, s*5.4 - 0.9, s*5.4 + 0.9, ZD + 6.0, ZD + 6.9, M_GREY, 0.4)
        for dx in (-2.0, 2.0): rod(f"dav{s}{k}{dx}", (x + dx, s*5.6, ZD + 5.6), (x + dx, s*5.6, ZD + 8.0), 0.07, M_GREY)
# tall funnel with a slight rake + steam pipe
fun = cyl("funnel", (-4.0, 0, ZD + 10.5), 2.1, 10.0, M_DAZ2, verts=40); fun.rotation_euler = (0, math.radians(-6), 0)
ft = cyl("funtop", (-4.55, 0, ZD + 15.3), 2.15, 0.7, M_BLK, verts=40); ft.rotation_euler = (0, math.radians(-6), 0)
rod("steamp", (-2.0, 0.9, ZD + 5.6), (-2.6, 0.9, ZD + 16.0), 0.18, M_GREY)
# ventilator cowls
for k, (x, y) in enumerate([(9.5, -2.5), (9.5, 2.5), (-15.5, -3), (-15.5, 3)]):
    cyl(f"vent{k}", (x, y, ZD + 2.0), 0.35, 4.0, M_GREY, verts=16)
    c_ = cyl(f"cowl{k}", (x + 0.25, y, ZD + 4.1), 0.6, 0.9, M_GREY, verts=16); c_.rotation_euler = (0, math.radians(70), 0)
# cargo hatches
for k, x in enumerate((-40, -27, 20, 34)):
    box(f"hatch{k}", x - 4.5, x + 4.5, -3.8, 3.8, ZD, ZD + 1.2, M_GREY, 0.08)
    box(f"tarp{k}", x - 4.3, x + 4.3, -3.6, 3.6, ZD + 1.2, ZD + 1.35, principled(f"tarp{k}", (0.10, 0.10, 0.08), 0.9), 0.05)
# two masts with derricks + rigging
for nm, x in (("fore", 27.0), ("main", -33.5)):
    rod(nm + "mast", (x, 0, ZD), (x, 0, ZD + 24.0), 0.32, M_GREY)
    rod(nm + "top", (x, 0, ZD + 24.0), (x, 0, ZD + 30.0), 0.16, M_GREY)
    rod(nm + "cross", (x, -2.5, ZD + 16.0), (x, 2.5, ZD + 16.0), 0.1, M_GREY)
    for s in (-1, 1):
        rod(nm + f"der{s}", (x, s*0.6, ZD + 2.0), (x + (-9 if x > 0 else 9), s*1.4, ZD + 8.0), 0.15, M_GREY)
        for dx in (-1.6, 0.0, 1.6): rod(nm + f"shr{s}{dx}", (x + dx, s*7.8, ZD + 0.8), (x, s*0.3, ZD + 16.0), 0.035, M_ROPE)
rod("stay_f", (27.0, 0, ZD + 28), (63, 0, sheer(63) + 2.4), 0.04, M_ROPE)
rod("stay_m", (-33.5, 0, ZD + 28), (27.0, 0, ZD + 28.5), 0.04, M_ROPE)
rod("stay_a", (-33.5, 0, ZD + 28), (-62, 0, sheer(-62) + 2.4), 0.04, M_ROPE)
# anchor at the bow
for s in (-1, 1): box(f"anchor{s}", 58, 59.5, s*(half_beam(58.7) + 0.05) - 0.12, s*(half_beam(58.7) + 0.05) + 0.12, 3.2, 5.0, M_BLK, 0.05)
# smoke from the funnel: a few soft dark volume puffs drifting back
M_SMOKE = bpy.data.materials.new("smoke"); M_SMOKE.use_nodes = True
_nt = M_SMOKE.node_tree
for n_ in list(_nt.nodes): _nt.nodes.remove(n_)
_o = _nt.nodes.new("ShaderNodeOutputMaterial"); _v = _nt.nodes.new("ShaderNodeVolumePrincipled")
_v.inputs["Color"].default_value = (0.22, 0.21, 0.20, 1); _v.inputs["Density"].default_value = 0.035
_nt.links.new(_v.outputs[0], _o.inputs["Volume"])
PUFFS = []
for k in range(7):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, 0))
    o = bpy.context.object; o.data.materials.append(M_SMOKE); o.parent = root; PUFFS.append(o)
def smoke(t):
    for k, o in enumerate(PUFFS):
        a = ((t*0.35 + k/len(PUFFS)) % 1.0)
        o.location = (-5.2 - a*55, 0.5 + a*4, ZD + 16.0 + a*7)
        r = 1.6 + a*7; o.scale = (r*1.4, r, r*0.8)

# ------------------------------------------------------------------ sea
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
sea = bpy.context.object; sea.name = "sea"
oc = sea.modifiers.new("ocean", 'OCEAN')
oc.geometry_mode = 'GENERATE'; oc.size = 1.0; oc.spatial_size = 90; oc.resolution = 14
oc.repeat_x = 14; oc.repeat_y = 14; oc.wave_scale = 1.0; oc.choppiness = 1.3; oc.wind_velocity = 9; oc.random_seed = 54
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
    for k in range(60):
        x = LB + 0.5 - k*1.6
        hb = half_beam(min(x, LB - 0.5))*0.99
        spread = 0.6 + k*0.09
        pts.append((x, s*(hb + 0.05), s*(hb + spread), 0.4 + 1.4*math.exp(-k/5), max(0.0, 0.75 - k/50)))
    foam_strip(f"foam{s}", pts, FOAM)
pts = []
for k in range(80):
    x = LS - 1 - k*4
    w = 6 + k*0.7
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


def periscope(t, x0, y0, tgt, lens, amp=0.25):
    # the periscope sits still in the water (which flows past the static ship at SPEED): x moves back with the flow
    cam_d.lens = lens
    bob = 0.25*math.sin(t*1.3) + 0.12*math.sin(t*2.1 + 1)
    loc = Vector((x0 - SPEED*t, y0, 1.3 + bob))
    aim(loc, Vector(tgt), t, math.radians(amp))
def pose(t):
    set_flow(t); smoke(t)
    oc.time = t*0.9
    sea.location = (SEA0[0] - (SPEED*t) % 90, SEA0[1], 0)
    root.location = (0, 0, 0.18*math.sin(t*0.6))
    root.rotation_euler = (math.radians(1.2)*math.sin(t*0.45 + 1), math.radians(0.5)*math.sin(t*0.33), 0)
    if SHOT == "A":
        k = ease(t/5.0); cam_d.lens = lerp(55, 62, k)
        aim((lerp(160, 150, k), lerp(-330, -320, k), 22), (lerp(10, 0, k), 0, 9), t, math.radians(0.05))
    elif SHOT == "B":
        a = SHOTS["B"][0]; tt = t - a
        periscope(t, 200 + SPEED*a, -620, (lerp(40, 0, ease(tt/5.0)) - SPEED*0, 0, 8), 150)
    elif SHOT == "C":
        a, b = SHOTS["C"]; k = ease((t - a)/(b - a)); cam_d.lens = lerp(30, 34, k)
        loc = Vector((lerp(75, -15, k), -68, 9.0))
        tgt = Vector((lerp(35, -35, k), 0, 6.5))
        aim(loc, tgt, t, math.radians(0.07), fstop=8.0, fdist=70)
    elif SHOT == "D":
        a, b = SHOTS["D"]; k = ease((t - a)/(b - a)); cam_d.lens = lerp(26, 30, k)
        ang = math.radians(lerp(-40, -75, k)); rr = lerp(95, 80, k)
        loc = Vector((rr*math.cos(ang), rr*math.sin(ang), lerp(40, 30, k)))
        aim(loc, Vector((0, 0, 9)), t, math.radians(0.05))
    else:
        a = SHOTS["E"][0]
        periscope(t, 700 + SPEED*a, -1600, (60, 0, 10), 110, amp=0.15)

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
    return "E"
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
        meta[i] = {"ship": screen(mw @ Vector((0, 0, ZD + 3))), "hull": screen(mw @ Vector((10, -B, 3.0))), "funnel": screen(mw @ Vector((-4, -2, ZD + 12))),
                   "bow": screen(mw @ Vector((LB, 0, ZD))), "stern": screen(mw @ Vector((LS, 0, ZD)))}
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


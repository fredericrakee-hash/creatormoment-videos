import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
# Quiz #55 - catenary tensioning weights: a stack of discs on a pulley at a railway mast keeps the overhead wire taut
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, Matrix, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 6.3), "B": (6.3, 12.6), "C": (12.6, 19.2), "D": (19.2, 23.4), "E": (23.4, 27.0), "F": (27.0, 33.6)}
END = SHOTS["F"][1]
if "frames" in sys.argv:
    _st = int(os.environ.get("STEP", "2")); _a = int(os.environ.get("IFROM", "0")); _b = int(os.environ.get("ITO", int(END*FPS)))
    if all(os.path.exists(f"{OUT}/frames/f{i:04d}.png") for i in range(_a, _b, _st)): sys.exit(0)

def ease(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
rnd = random.Random(55)

def principled(name, color, rough=0.4, metal=0.0, coat=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m
def obj(name, me, mat=None, smooth=True):
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    if mat: o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o
def bx(name, loc, size, mat, parent=None, bev=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts); bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    if bev > 0: bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=bev, segments=2, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = obj(name, me, mat, bev > 0)
    if parent: o.parent = parent
    return o
def bxo(name, loc, size, mat, parent=None, rot=(0, 0, 0)):
    o = bx(name, (0, 0, 0), size, mat); o.location = loc; o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def cyl(name, loc, r, depth, mat, rot=(0, 0, 0), verts=16, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def rod(name, p, q, r, mat, verts=8):
    p, q = Vector(p), Vector(q); d = q - p
    o = cyl(name, (p + q)/2, r, d.length, mat, verts=verts)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o
def wire_mesh(name, pts, r, mat):
    """polyline tube via curve bevel"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 1
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p_, c in zip(sp.points, pts): p_.co = (*c, 1)
    o = bpy.data.objects.new(name, cu); coll.objects.link(o); cu.materials.append(mat); return o

# ------------------------------------------------------------------ materials
M_GREY = principled("galv", (0.42, 0.43, 0.44), 0.45, 0.7)
M_DARK = principled("dark", (0.02, 0.02, 0.022), 0.6)
M_COPPER = principled("copper", (0.45, 0.25, 0.14), 0.35, 0.9)
M_INS = principled("insul", (0.25, 0.08, 0.04), 0.3, coat=0.6)
M_WEIGHT = bpy.data.materials.new("weights"); M_WEIGHT.use_nodes = True
_nt = M_WEIGHT.node_tree; _b = _nt.nodes["Principled BSDF"]; _b.inputs["Roughness"].default_value = 0.85
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _nz = _nt.nodes.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 9.0; _nz.inputs["Detail"].default_value = 10
_nt.links.new(_tc.outputs["Object"], _nz.inputs["Vector"])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.16, 0.155, 0.15, 1); _cr.color_ramp.elements[1].color = (0.36, 0.35, 0.33, 1)
_nt.links.new(_nz.outputs["Fac"], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Base Color"])
_bp = _nt.nodes.new("ShaderNodeBump"); _bp.inputs["Strength"].default_value = 0.35; _nt.links.new(_nz.outputs["Fac"], _bp.inputs["Height"]); _nt.links.new(_bp.outputs["Normal"], _b.inputs["Normal"])

# ------------------------------------------------------------------ track: two straight tracks along x
ZR = 1.3
X0T, X1T = -1800.0, 2600.0
TRACKS = (0.0, 4.7)
SNOW = []      # (principled input, summer colour, snow colour)
M_BAL = bpy.data.materials.new("ballast"); M_BAL.use_nodes = True
nt = M_BAL.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 18
nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.05, 0.045, 0.04, 1); rp.color_ramp.elements[1].color = (0.22, 0.2, 0.18, 1)
nt.links.new(vo.outputs["Distance"], rp.inputs[0])
snowB = nt.nodes.new("ShaderNodeMix"); snowB.data_type = 'RGBA'; snowB.inputs[0].default_value = 0.0; snowB.inputs[7].default_value = (0.75, 0.78, 0.82, 1)
nt.links.new(rp.outputs[0], snowB.inputs[6]); nt.links.new(snowB.outputs[2], b.inputs["Base Color"])
SNOW.append(snowB.inputs[0])
bpn = nt.nodes.new("ShaderNodeBump"); bpn.inputs["Strength"].default_value = 0.8; bpn.inputs["Distance"].default_value = 0.05
nt.links.new(vo.outputs["Distance"], bpn.inputs["Height"]); nt.links.new(bpn.outputs["Normal"], b.inputs["Normal"])
def strip(name, prof, mat):
    bm = bmesh.new(); rings = []
    for x in (X0T, X1T):
        rings.append([bm.verts.new((x, y, z)) for (y, z) in prof])
    for i in range(len(prof) - 1): bm.faces.new([rings[0][i], rings[0][i+1], rings[1][i+1], rings[1][i]])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return obj(name, me, mat, False)
strip("ballast", [(-6.5, -0.05), (-3.2, ZR - 0.35), (-1.9, ZR - 0.25), (6.6, ZR - 0.25), (7.9, ZR - 0.35), (11.2, -0.05)], M_BAL)
M_RAIL = principled("rail", (0.55, 0.52, 0.5), 0.25, 0.95)
M_RAILS = principled("railside", (0.16, 0.09, 0.05), 0.7, 0.3)
for ty in TRACKS:
    for g in (-0.7175, 0.7175):
        strip("railtop", [(ty + g - 0.036, ZR), (ty + g + 0.036, ZR)], M_RAIL)
        strip("railweb", [(ty + g - 0.036, ZR - 0.17), (ty + g - 0.036, ZR), (ty + g + 0.036, ZR), (ty + g + 0.036, ZR - 0.17)], M_RAILS)
M_CONC = principled("sleeper", (0.33, 0.32, 0.3), 0.85)
# sleepers as one mesh (only near the camera area to save memory)
bm = bmesh.new()
for ty in TRACKS:
    x = -500.0
    while x < 900:
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((x, ty, ZR - 0.27)) @ Matrix.Diagonal((0.28, 2.6, 0.2, 1)))
        x += 0.65
me = bpy.data.meshes.new("sleepers"); bm.to_mesh(me); bm.free(); obj("sleepers", me, M_CONC, False)

# ------------------------------------------------------------------ catenary
ZC = ZR + 5.3; ZM = ZR + 6.6
SPAN = 60.0
MASTY = {0.0: -3.4, 4.7: 8.1}
def hbeam(name, x, y, h, w=0.32):
    bm = bmesh.new()
    for (sx, sy, ox, oy) in ((w, 0.03, 0, -w/2 + 0.015), (w, 0.03, 0, w/2 - 0.015), (0.03, w, 0, 0)):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((x + ox, y + oy, h/2)) @ Matrix.Diagonal((sx, sy, h, 1)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return obj(name, me, M_GREY, False)
for ty, my in MASTY.items():
    sgn = 1 if my < ty else -1          # direction from track to mast in y
    x = -1740.0
    while x < X1T - 20:
        if abs(x) > 1.0 and abs(x - 1200) > 1.0:
            hbeam("mast", x, my, ZM + 1.2)
            rod("cant1", (x, my, ZM + 0.2), (x, ty + sgn*0.0 - (0.3 if sgn < 0 else -0.3)*0, ZM + 0.2), 0.035, M_GREY)
            rod("cant2", (x, my, ZC - 0.5), (x, ty, ZM + 0.15), 0.03, M_GREY)
            rod("reg", (x, ty - 0.2*sgn, ZC + 0.5), (x, ty + 0.25*(1 if (int(x/SPAN) % 2) else -1), ZC + 0.02), 0.015, M_GREY)
            cyl("ins", (x, my - sgn*0.5, ZM + 0.2), 0.07, 0.5, M_INS, rot=(math.pi/2, 0, 0), verts=10)
        x += SPAN
    # contact wire (zig-zag stagger) + sagging messenger + droppers
    pts_c, pts_m = [], []
    x = -1740.0
    while x < X1T - 20:
        st = 0.25*(1 if (int(round(x/SPAN)) % 2) else -1)
        pts_c.append((x, ty + st, ZC))
        for j in range(10):
            u = j/10; pts_m.append((x + u*SPAN, ty + st*(1 - 2*u), ZM - 1.1*4*u*(1 - u)))
        x += SPAN
    wire_mesh("contact", pts_c, 0.012, M_COPPER)
    wire_mesh("messenger", pts_m, 0.01, M_DARK)
    bm = bmesh.new()
    for (xm, ym, zm) in pts_m:
        if zm > ZC + 0.3 and zm < ZM - 0.01:
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((xm, ym, (zm + ZC)/2)) @ Matrix.Diagonal((0.008, 0.008, zm - ZC, 1)))
    me = bpy.data.meshes.new("droppers"); bm.to_mesh(me); bm.free(); obj("droppers", me, M_DARK, False)

# ------------------------------------------------------------------ tensioning masts with pulley + weight stack (track 0 side)
TMY = -3.4; TMH = ZM + 3.2
PULL = []     # (wheel object, centre, x of tension mast)
STACKS = []   # (stack root, cable obj, top pulley z)
WR = 0.34
def tension_mast(x0):
    hbeam("tmast", x0, TMY, TMH, 0.4)
    # anchor wire from the track (out-of-running section rising from the overhead wires) to the wheel
    cz = TMH - 0.45
    wc = Vector((x0 + 0.05, TMY - 0.45, cz))
    rod("tbr", (x0, TMY, cz), (x0, TMY - 0.45, cz), 0.05, M_GREY)
    w = bpy.data.objects.new("wheelroot", None); coll.objects.link(w); w.location = wc
    cyl("wheel", (0, 0, 0), WR, 0.06, M_GREY, rot=(math.pi/2, 0, 0), verts=40, parent=w)
    bpy.ops.mesh.primitive_torus_add(major_radius=WR, minor_radius=0.035, major_segments=40, minor_segments=8, location=(0, 0, 0), rotation=(math.pi/2, 0, 0))
    t_ = bpy.context.object; t_.data.materials.append(M_GREY); t_.parent = w
    for k in range(5):
        a = 2*math.pi*k/5
        bxo("spoke", (math.cos(a)*WR*0.5, 0, math.sin(a)*WR*0.5), (WR*0.9, 0.035, 0.06), M_DARK, w, (0, -a, 0))
    cyl("hub", (0, 0, 0), 0.07, 0.12, M_DARK, rot=(math.pi/2, 0, 0), verts=16, parent=w)
    PULL.append((w, wc, x0))
    # incoming anchor wire: from the overhead line at +40 m, to the top of the wheel, insulators on the way
    far = Vector((x0 + 42, -0.3, ZM + 0.1)); top = wc + Vector((0.0, 0, WR))
    wire_mesh("anchorw", [far, top], 0.012, M_DARK)
    for f in (0.15, 0.22):
        p = top.lerp(far, f); d = far - top
        o = cyl("ains", p, 0.06, 0.45, M_INS, verts=10); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    # weights hang on the -x side of the wheel
    sr = bpy.data.objects.new("stack", None); coll.objects.link(sr)
    n = 22; th = 0.05
    for k in range(n):
        cyl(f"disc{k}", (0, 0, 0.06 + k*(th + 0.006)), 0.28, th, M_WEIGHT, verts=32, parent=sr)
    cyl("srod", (0, 0, 0.75), 0.025, 1.6, M_GREY, verts=8, parent=sr)
    bx("yoke", (0, 0, 1.55), (0.12, 0.12, 0.08), M_GREY, sr)
    cyl("sbase", (0, 0, 0.02), 0.29, 0.05, M_DARK, verts=32, parent=sr)
    STACKS.append((sr, wc, x0))
    # guide tube along the mast + a backstay to the ground
    rod("guide", (x0 - WR - 0.05, TMY - 0.75, 0.8), (x0 - WR - 0.05, TMY - 0.75, cz - 0.8), 0.03, M_GREY)
    for z in (1.4, cz - 1.0): rod("gbr", (x0, TMY, z), (x0 - WR - 0.05, TMY - 0.75, z), 0.025, M_GREY)
    rod("backstay", (x0, TMY, TMH - 0.2), (x0 - 9.0, TMY - 1.0, 0.1), 0.018, M_DARK)
    bx("foot", (x0 - 9.0, TMY - 1.0, 0.05), (0.8, 0.8, 0.3), M_CONC)
    bx("fnd", (x0, TMY, 0.15), (1.1, 1.1, 0.4), M_CONC)
tension_mast(0.0); tension_mast(1200.0)
CABLES = [None, None]
def stack_bottom(t):
    if SHOT == "D": return lerp(3.3, 2.35, ease((t - SHOTS["D"][0])/(SHOTS["D"][1] - SHOTS["D"][0])))
    if SHOT == "E": return lerp(2.35, 4.2, ease((t - SHOTS["E"][0])/(SHOTS["E"][1] - SHOTS["E"][0])))
    return 3.3
def place_stacks(t):
    zb = stack_bottom(t)
    for k, (sr, wc, x0) in enumerate(STACKS):
        swing = 0.012*math.sin(t*1.7 + k)
        sr.location = (wc.x - WR + swing, wc.y, zb);
        w = PULL[k][0]; w.rotation_euler = (0, (zb - 3.3)/WR, 0)
        top = Vector((wc.x - WR + swing, wc.y, zb + 1.6))
        if CABLES[k] is not None:
            cu = CABLES[k].data; sp = cu.splines[0]
            sp.points[0].co = (*top, 1); sp.points[1].co = (wc.x - WR, wc.y, wc.z, 1)
        else:
            CABLES[k] = wire_mesh(f"scable{k}", [top, Vector((wc.x - WR, wc.y, wc.z))], 0.012, M_DARK)

# ------------------------------------------------------------------ train (ICE-style: white body, red stripe, dark window band)
def livery():
    m = bpy.data.materials.new("livery"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.22; b.inputs["Coat Weight"].default_value = 0.8; b.inputs["Coat Roughness"].default_value = 0.05
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = 4.4
    nt.links.new(sep.outputs["Z"], mr.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); cr = rp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.06, 0.065, 0.07, 1)
    cr.elements[1].position = 0.27; cr.elements[1].color = (0.80, 0.81, 0.82, 1)
    for pos, col in ((0.36, (0.55, 0.02, 0.03)), (0.40, (0.80, 0.81, 0.82)), (0.52, (0.03, 0.035, 0.045)), (0.70, (0.80, 0.81, 0.82))):
        e = cr.elements.new(pos); e.color = (*col, 1)
    nt.links.new(mr.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    return m
M_LIV = livery()
M_GLASS = principled("glass", (0.01, 0.012, 0.015), 0.04, coat=1.0)
HW, ZB, ZT = 1.47, 0.95, 4.0
NOSE = 6.5
def section(u):
    hw = HW*math.sqrt(max(0.0, 1 - u**2.4))*0.96 + 0.04
    top = ZB + 0.6 + (ZT - ZB - 0.6)*(1 - ease(u**0.9))
    top = min(top, ZT); bot = ZB + 0.3*u**2
    return hw, bot, max(top, bot + 0.1)
def car_mesh(name, L, nose_front=False):
    bm = bmesh.new(); NS = 40; rings = []
    xs = [-L/2 + L*j/12 for j in range(13)]
    if nose_front: xs += [L/2 + NOSE*j/30 for j in range(1, 31)]
    for x in xs:
        u = (x - L/2)/NOSE if x > L/2 else 0.0
        hw, bot, top = section(u)
        h = (top - bot)/2; zc = (top + bot)/2; ring = []
        for i in range(NS):
            a = 2*math.pi*i/NS; c, s_ = math.cos(a), math.sin(a)
            px = hw*math.copysign(abs(c)**(2/3.6), c); pz = zc + h*math.copysign(abs(s_)**(2/3.6), s_)
            if pz > zc: px *= 1 - 0.06*((pz - zc)/h)**2
            ring.append(bm.verts.new((x, px, pz)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(NS): bm.faces.new([rings[j][i], rings[j+1][i], rings[j+1][(i+1) % NS], rings[j][(i+1) % NS]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = obj(name, me, M_LIV); o.modifiers.new("wn", 'WEIGHTED_NORMAL')
    return o
CARL = 25.0; LEADL = 19.0
CARS = []
def add_car(k, L, lead=False):
    body = car_mesh(f"car{k}", L, lead)
    for side in (1, -1):
        o = bx("win", (0, side*(HW*0.995), 2.75), (L - (4.0 if not lead else 6.0), 0.05, 0.6), M_GLASS); o.parent = body
        if lead: o.location.x = -1.0
    if lead:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(L/2 + 0.32*NOSE, 0, section(0.32)[2] - 0.36))
        ws = bpy.context.object; ws.scale = (1.4, 1.15, 0.42); ws.rotation_euler = (0, math.radians(-16), 0)
        ws.data.materials.append(M_GLASS); [setattr(p, "use_smooth", True) for p in ws.data.polygons]; ws.parent = body
        M_HL = principled("hl", (1, 1, 1), emit=(1, 0.95, 0.85), estr=40)
        for sd in (1, -1):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(L/2 + 0.78*NOSE, sd*0.5, section(0.78)[1] + 0.35))
            o = bpy.context.object; o.scale = (1.4, 1, 0.6); o.data.materials.append(M_HL); o.parent = body
    for bxp in (-L/2 + 3.2, L/2 - 3.2):
        bx("bogie", (bxp, 0, 0.55), (3.4, 2.3, 0.55), M_DARK, body, 0.05)
        for wx in (-1.25, 1.25):
            for sd in (1, -1):
                cyl("wh", (bxp + wx, sd*0.72, 0.46), 0.46, 0.14, M_GREY, rot=(math.pi/2, 0, 0), verts=20, parent=body)
    CARS.append((body, L))
add_car(0, LEADL, True)
for k in range(1, 7): add_car(k, CARL)
PANT = bpy.data.objects.new("pant", None); coll.objects.link(PANT)
PH = ZC - ZR - ZT     # pantograph working height above the roof
bx("pbase", (0, 0, ZT + 0.1), (1.8, 1.0, 0.15), M_GREY, PANT)
for (dx, ang) in ((-0.55, 40), (0.35, -40)):
    bxo("parm", (dx, 0, ZT + 0.2 + PH*0.32), (0.07, 0.07, PH*0.72), M_GREY, PANT, (0, math.radians(ang), 0))
bxo("parm2", (-0.1, 0, ZT + 0.2 + PH*0.72), (0.06, 0.06, PH*0.55), M_GREY, PANT, (0, math.radians(-25), 0))
bx("phead", (0.0, 0, ZT + PH - 0.03), (0.25, 1.9, 0.05), M_DARK, PANT)
for sd in (1, -1):
    bxo("phorn", (0.0, sd*1.05, ZT + PH - 0.1), (0.2, 0.3, 0.04), M_DARK, PANT, (math.radians(-30*sd), 0, 0))
GAP = 1.0
OFFS = []; x = 0.0
for k, (body, L) in enumerate(CARS):
    c = NOSE + L/2 if k == 0 else x + GAP + L/2
    OFFS.append(c); x = c + L/2
V = 80.0                            # ~290 km/h
def tip_x(t):
    if t < SHOTS["B"][0]: return -130 + V*t
    if t < SHOTS["C"][0]: return 300 + V*(t - SHOTS["B"][0])
    if t >= SHOTS["F"][0]: return 260 + V*(t - SHOTS["F"][0])
    return -5000
def place_train(t):
    tx = tip_x(t)
    for k, (body, L) in enumerate(CARS):
        body.location = (tx - OFFS[k], 0, ZR)
        if k == 2: PANT.location = (tx - OFFS[k] + 5.0, 0, ZR)

# ------------------------------------------------------------------ terrain: gentle farmland, tree lines, a village
def terrain_h(x, y):
    d = min(abs(y - 2.35) - 9.0, 1e9)
    hl = 30*max(0.0, mnoise.noise(Vector((x*0.0015, y*0.0015, 0.7))) + 0.2) + 6*mnoise.noise(Vector((x*0.006, y*0.006, 2.0)))
    return hl*ease(d/240.0) - 0.05
bm = bmesh.new(); NX, NY = 200, 160
GX0, GX1, GY0, GY1 = -2600, 3400, -2400, 2400
vs = [[bm.verts.new((GX0 + (GX1 - GX0)*i/NX, GY0 + (GY1 - GY0)*j/NY, terrain_h(GX0 + (GX1 - GX0)*i/NX, GY0 + (GY1 - GY0)*j/NY))) for j in range(NY + 1)] for i in range(NX + 1)]
for i in range(NX):
    for j in range(NY): bm.faces.new([vs[i][j], vs[i+1][j], vs[i+1][j+1], vs[i][j+1]])
me = bpy.data.meshes.new("terrain"); bm.to_mesh(me); bm.free()
M_GROUND = bpy.data.materials.new("ground"); M_GROUND.use_nodes = True
nt = M_GROUND.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
tc = nt.nodes.new("ShaderNodeTexCoord")
vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.007
nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
rp = nt.nodes.new("ShaderNodeValToRGB"); cr = rp.color_ramp; cr.interpolation = 'CONSTANT'
cr.elements[0].position = 0.0; cr.elements[0].color = (0.09, 0.12, 0.04, 1)
cr.elements[1].position = 0.6; cr.elements[1].color = (0.25, 0.2, 0.08, 1)
e = cr.elements.new(0.3); e.color = (0.14, 0.16, 0.05, 1)
nt.links.new(vor.outputs["Color"], rp.inputs[0])
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.08; n1.inputs["Detail"].default_value = 10
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs["Factor"].default_value = 0.6
nt.links.new(rp.outputs[0], mx.inputs[6]); nt.links.new(n1.outputs["Color"], mx.inputs[7])
snowG = nt.nodes.new("ShaderNodeMix"); snowG.data_type = 'RGBA'; snowG.inputs[0].default_value = 0.0; snowG.inputs[7].default_value = (0.82, 0.85, 0.9, 1)
nt.links.new(mx.outputs[2], snowG.inputs[6]); nt.links.new(snowG.outputs[2], b.inputs["Base Color"]); SNOW.append(snowG.inputs[0])
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4; bump.inputs["Distance"].default_value = 0.5
n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 1.5; n2.inputs["Detail"].default_value = 8
nt.links.new(tc.outputs["Object"], n2.inputs["Vector"]); nt.links.new(n2.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
obj("terrain", me, M_GROUND)
M_TREE = principled("tree", (0.02, 0.035, 0.015), 0.9)
SNOWTREE = principled("treesnow", (0.5, 0.52, 0.55), 0.9)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0); tree = bpy.context.object
for v in tree.data.vertices: v.co += Vector((mnoise.noise(v.co*1.3), mnoise.noise(v.co*1.3 + Vector((5, 0, 0))), mnoise.noise(v.co*1.3 + Vector((0, 9, 0)))))*0.3
tree.data.materials.append(M_TREE); tree.location = (0, 0, -500)
TREES = []
def plant(x, y, s, h):
    if abs(y - 2.35) < 22: return
    d = tree.copy(); d.location = (x, y, terrain_h(x, y) + h*0.6); d.scale = (s, s, h); coll.objects.link(d); TREES.append(d)
for r_ in range(30):
    x = rnd.uniform(-2200, 3000); y = rnd.choice([-1, 1])*rnd.uniform(60, 2000); a = rnd.uniform(0, math.pi); n = rnd.randint(10, 30)
    for k in range(n): plant(x + math.cos(a)*k*8, y + math.sin(a)*k*8, rnd.uniform(4, 6), rnd.uniform(5, 8))
for k in range(500): plant(rnd.uniform(-2400, 3200), rnd.uniform(-2200, 2200), rnd.uniform(3, 6), rnd.uniform(4, 8))
M_HOUSE = principled("house", (0.6, 0.55, 0.48), 0.8); M_ROOF = principled("roof", (0.3, 0.09, 0.05), 0.8)
for k in range(40):
    x, y = rnd.uniform(500, 1300), rnd.uniform(-700, -350)
    h = terrain_h(x, y); w_, l_ = rnd.uniform(8, 12), rnd.uniform(10, 16)
    o = bx("house", (x, y, h + 3.0), (l_, w_, 6.0), M_HOUSE); o.rotation_euler = (0, 0, rnd.uniform(0, 3))
    r_ = bx("roof", (x, y, h + 6.5), (l_ + 0.8, w_ + 0.8, 1.2), M_ROOF); r_.rotation_euler = o.rotation_euler
cyl("church", (900, -520, terrain_h(900, -520) + 16), 3.0, 32, M_HOUSE, verts=4)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=3.3, depth=12, location=(900, -520, terrain_h(900, -520) + 38)); bpy.context.object.data.materials.append(M_ROOF)

# ------------------------------------------------------------------ sky, sun
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0])
sky.altitude = 100; sky.aerosol_density = 2.2
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.angle = math.radians(0.8)
sun = bpy.data.objects.new("sun", sun_d); coll.objects.link(sun)
def set_sun(el, rot, energy, color, bgs, si=0.45):
    sky.sun_elevation = math.radians(el); sky.sun_rotation = math.radians(rot); sky.sun_intensity = si
    bg.inputs[1].default_value = bgs; sun_d.energy = energy; sun_d.color = color
    sun.rotation_euler = Euler((math.radians(90 - el), 0, math.radians(rot + 90)))
def set_snow(v):
    for s in SNOW: s.default_value = v
    for d in TREES: d.active_material = SNOWTREE if v > 0.5 else M_TREE
    tree.active_material = SNOWTREE if v > 0.5 else M_TREE

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 20000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.0):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.0):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

SUNROT = float(os.environ.get("SUNROT", "205")); SUNEL = float(os.environ.get("SUNEL", "5"))
def pose(t):
    place_train(t); place_stacks(t)
    if SHOT == "D":
        k = (t - SHOTS["D"][0])/(SHOTS["D"][1] - SHOTS["D"][0])
        set_sun(lerp(48, 58, k), lerp(150, 200, k), 4.2, (1.0, 0.92, 0.82), 0.3, 0.55); set_snow(0.0)
        sc.view_settings.exposure = -1.0
    elif SHOT == "E":
        k = (t - SHOTS["E"][0])/(SHOTS["E"][1] - SHOTS["E"][0])
        set_sun(lerp(3.0, 6.0, k), lerp(120, 140, k), 2.6, (0.85, 0.88, 1.0), 0.35, 0.35); set_snow(1.0)
        sc.view_settings.exposure = -0.4
    else:
        set_sun(SUNEL, SUNROT, 4.5, (1.0, 0.66, 0.42), 0.2); set_snow(0.0)
        sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.3"))
    if SHOT == "A":
        # long lens from beside the line: the train rushes towards us between the masts
        k = ease(t/6.3); cam_d.lens = lerp(120, 100, k)
        c = Vector((430, -13, 6.0))
        tx = tip_x(t)
        aim(c, Vector((lerp(tx - 20, tx - 8, k), 1.5, ZR + 2.8)), t, math.radians(0.03), 1.5)
    elif SHOT == "B":
        # tracking alongside the roof: the pantograph slides along the wire
        k = ease((t - 6.3)/6.3); cam_d.lens = lerp(32, 36, k)
        px = tip_x(t) - OFFS[2] + 5.0
        c = Vector((px + lerp(14, 8, k), -10.5, ZC + 1.6))
        aim(c, Vector((px, 0.2, ZC - 0.9)), t, math.radians(0.15), 3.0)
    elif SHOT == "C":
        k = ease((t - 12.6)/6.6); cam_d.lens = lerp(34, 42, k)
        c = Vector((lerp(-11.0, -8.5, k), lerp(-12.0, -9.5, k), lerp(1.4, 1.8, k)))
        aim(c, Vector((-0.3, -3.8, lerp(5.6, 6.0, k))), t, math.radians(0.05))
    elif SHOT in ("D", "E"):
        cam_d.lens = 44
        aim(Vector((-8.0, -9.0, 1.6)), Vector((-0.3, -3.8, 5.0)), t, 0.0)
    else:
        k = ease((t - 27.0)/6.6); cam_d.lens = lerp(40, 46, k)
        c = Vector((lerp(-120, -90, k), -95, lerp(55, 48, k)))
        aim(c, Vector((lerp(380, 420, k), 0, 0)), t, math.radians(0.04))

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'

def screen(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return (v.x*RES[0], (1-v.y)*RES[1], v.z)
def shot_for(t):
    for k, (a, b) in SHOTS.items():
        if a <= t < b: return k
    return "F"
def setup(t):
    global SHOT
    SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(t); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS)):
        t = i/FPS; setup(t)
        sr, wc, x0 = STACKS[0]; sr2, wc2, _ = STACKS[1]
        px = tip_x(t) - OFFS[2] + 5.0
        meta[i] = {"wheel": screen(wc), "stack": screen(sr.location + Vector((0, 0, 0.6))), "wire": screen(Vector((px - 18, 0.0, ZC))),
                   "pant": screen(Vector((px, 0, ZC - 0.1))), "tip": screen(Vector((tip_x(t), 0, ZR + 2.5))),
                   "tm1": screen(Vector((0, TMY, TMH))), "tm2": screen(Vector((1200, TMY, TMH))), "zb": stack_bottom(t)}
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

import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
RES = (1080, 1920)
OUT = os.environ.get("OUT", QDIR)
SHOT = "A"
SHOTS = {"A": (0.0, 7.6), "B": (7.6, 16.0), "C": (16.0, 24.4), "D": (24.4, 30.6)}

def ease(x):
    x = max(0, min(1, x)); return x*x*(3-2*x)
def lerp(a, b, k): return a + (b-a)*k

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rnd = random.Random(37)
# ---------------- materials ----------------
def principled(name, color, rough=0.3, metal=0.0, coat=0.0, emit=None, estr=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    return m

def livery(name, accent):
    """White fuselage, grey belly, accent cheatline + subtle panel noise."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.28; b.inputs["Coat Weight"].default_value = 0.6
    b.inputs["Coat Roughness"].default_value = 0.08
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -2.0; mr.inputs[2].default_value = 2.0
    nt.links.new(sep.outputs["Z"], mr.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = 'LINEAR'
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.42, 0.44, 0.48, 1)
    cr.elements[1].position = 0.27; cr.elements[1].color = (0.45, 0.47, 0.5, 1)
    for pos, col in [(0.29, (0.82, 0.83, 0.85, 1)), (0.40, (0.86, 0.87, 0.89, 1)), (0.405, (*accent, 1)),
                     (0.455, (*accent, 1)), (0.46, (0.86, 0.87, 0.89, 1)), (1.0, (0.88, 0.89, 0.91, 1))]:
        e = cr.elements.new(pos); e.color = col
    nt.links.new(mr.outputs[0], ramp.inputs[0])
    # subtle grime/panel variation
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs["Factor"].default_value = 0.12
    nt.links.new(ramp.outputs[0], mix.inputs[6]); nt.links.new(noise.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    return m

def smooth(ob):
    for p in ob.data.polygons: p.use_smooth = True

def link(ob, parent):
    ob.parent = parent; return ob

# ---------------- aircraft ----------------
def make_airliner(name, accent):
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    paint = livery(name+"_paint", accent)
    white = principled(name+"_white", (0.86, 0.87, 0.89), 0.3, coat=0.5)
    wingm = principled(name+"_wing", (0.62, 0.64, 0.67), 0.4, 0.2)
    metal = principled(name+"_metal", (0.7, 0.71, 0.73), 0.25, 0.9)
    dark = principled(name+"_dark", (0.02, 0.02, 0.025), 0.2)
    glass = principled(name+"_glass", (0.01, 0.012, 0.02), 0.03, coat=1.0)
    tailm = principled(name+"_tail", accent, 0.3, coat=0.5)

    # fuselage: lofted rings along X (nose at +X)
    prof = [(-24.0, 0.15, 1.1), (-22.5, 0.6, 1.0), (-20, 1.15, 0.85), (-17, 1.65, 0.55), (-13, 1.95, 0.25), (-9, 2.0, 0.0),
            (12, 2.0, 0.0), (14.5, 1.95, -0.05), (16.5, 1.8, -0.12), (18.0, 1.55, -0.2), (19.2, 1.2, -0.3),
            (20.0, 0.85, -0.38), (20.6, 0.45, -0.45), (20.9, 0.05, -0.5)]
    bm = bmesh.new(); seg = 40; rings = []
    for x, r, zc in prof:
        ring = []
        for i in range(seg):
            a = 2*math.pi*i/seg
            ring.append(bm.verts.new((x, r*math.cos(a), zc + r*1.04*math.sin(a))))
        rings.append(ring)
    for j in range(len(rings)-1):
        for i in range(seg):
            bm.faces.new([rings[j][i], rings[j][(i+1) % seg], rings[j+1][(i+1) % seg], rings[j+1][i]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name+"_fus"); bm.to_mesh(me); bm.free()
    fus = bpy.data.objects.new(name+"_fus", me); sc.collection.objects.link(fus)
    fus.data.materials.append(paint); smooth(fus)
    fus.modifiers.new("ws", 'WEIGHTED_NORMAL'); link(fus, root)

    def add(ob, m):
        sc.collection.objects.link(ob) if ob.name not in sc.collection.objects else None
        ob.data.materials.append(m); smooth(ob); return link(ob, root)

    # cockpit windows: thin dark band shaped by a scaled, flattened sphere intersecting nose
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(18.0, 0, 0.95))
    w = bpy.context.object; w.scale = (1.15, 1.42, 0.32); w.rotation_euler = (0, math.radians(14), 0)
    w.data.materials.append(glass); smooth(w); link(w, root)
    # cabin windows (both sides)
    for side in (-1, 1):
        for i in range(30):
            x = 13.0 - i*0.98
            if -1.5 < x < 0.2: continue   # over-wing exits gap
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.16, location=(x, side*1.995, 0.55))
            o = bpy.context.object; o.scale = (0.85, 0.25, 1.25); o.data.materials.append(glass); link(o, root)
        # doors outline hint
        bpy.ops.mesh.primitive_cube_add(size=1, location=(14.3, side*1.99, 0.35))
        o = bpy.context.object; o.scale = (0.9, 0.02, 1.8); o.data.materials.append(principled(name+f"_door{side}", (0.7, 0.71, 0.74), 0.4)); link(o, root)

    def wing(pts, thick, m, nm):
        me = bpy.data.meshes.new(nm); me.from_pydata([Vector(p) for p in pts], [], [list(range(len(pts)))])
        ob = bpy.data.objects.new(nm, me); sc.collection.objects.link(ob)
        s = ob.modifiers.new("s", 'SOLIDIFY'); s.thickness = thick; s.offset = 0
        b = ob.modifiers.new("b", 'BEVEL'); b.width = thick*0.45; b.segments = 3
        ob.data.materials.append(m); smooth(ob); return link(ob, root)

    for side in (-1, 1):
        s = side
        # main wing with sweep + dihedral
        wing([(5.0, s*1.6, -1.0), (-4.5, s*1.6, -1.0), (-11.2, s*17.0, 0.5), (-8.9, s*17.0, 0.5)], 0.55, wingm, f"{name}_wing{s}")
        # winglet
        wing([(-8.9, s*17.0, 0.5), (-11.2, s*17.0, 0.5), (-12.6, s*17.25, 3.0), (-11.6, s*17.25, 3.0)], 0.22, tailm, f"{name}_wl{s}")
        # flap track fairings
        for k, y in enumerate((4.5, 8.5, 12.5)):
            x0 = -4.5 - (y-1.6)/(17-1.6)*6.7
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.22, depth=2.2, location=(x0-0.6, s*y, -0.9 + (y-1.6)*0.1), rotation=(0, math.pi/2, 0))
            o = bpy.context.object; o.scale = (1, 1, 1); o.data.materials.append(wingm); smooth(o); link(o, root)
        # engine: nacelle + intake lip + fan + exhaust cone + pylon
        ey, ez, ex = s*6.0, -2.0, 1.8
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1.12, depth=4.6, location=(ex, ey, ez), rotation=(0, math.pi/2, 0))
        o = bpy.context.object; o.data.materials.append(white); smooth(o); link(o, root)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.05, minor_radius=0.14, major_segments=40, minor_segments=12, location=(ex+2.3, ey, ez), rotation=(0, math.pi/2, 0))
        o = bpy.context.object; o.data.materials.append(metal); smooth(o); link(o, root)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.98, depth=0.05, location=(ex+2.1, ey, ez), rotation=(0, math.pi/2, 0))
        o = bpy.context.object; o.data.materials.append(dark); link(o, root)
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.6, radius2=0.1, depth=1.6, location=(ex-3.0, ey, ez), rotation=(0, -math.pi/2, 0))
        o = bpy.context.object; o.data.materials.append(metal); smooth(o); link(o, root)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(ex-0.4, ey, ez+1.15))
        o = bpy.context.object; o.scale = (3.4, 0.35, 0.9); o.data.materials.append(white); link(o, root)
        # horizontal stabiliser
        wing([(-17.5, s*0.8, 1.0), (-21.5, s*0.8, 1.0), (-24.6, s*7.6, 1.9), (-23.0, s*7.6, 1.9)], 0.3, wingm, f"{name}_hs{s}")
        # nav light + strobe
        col = (0.1, 1, 0.25) if s == 1 else (1, 0.08, 0.05)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(-10.6, s*17.15, 0.6))
        o = bpy.context.object; o.data.materials.append(principled(f"{name}_nav{s}", col, emit=col, estr=40)); link(o, root)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(-11.4, s*17.15, 0.6))
        o = bpy.context.object; o.name = f"{name}_strobe{s}"
        sm = principled(f"{name}_strobe{s}", (1, 1, 1), emit=(1, 1, 1), estr=0); o.data.materials.append(sm); link(o, root)

    # vertical fin (in XZ plane) + rudder line
    me = bpy.data.meshes.new(name+"_fin")
    me.from_pydata([Vector(p) for p in [(-14.5, 0, 1.4), (-21.8, 0, 1.4), (-25.0, 0, 10.2), (-22.4, 0, 10.2)]], [], [[0, 1, 2, 3]])
    fin = bpy.data.objects.new(name+"_fin", me); sc.collection.objects.link(fin)
    m_ = fin.modifiers.new("s", 'SOLIDIFY'); m_.thickness = 0.45; m_.offset = 0
    m_ = fin.modifiers.new("b", 'BEVEL'); m_.width = 0.18; m_.segments = 3
    fin.data.materials.append(tailm); smooth(fin); link(fin, root)
    # red beacon on top + belly
    for zb in (2.05, -2.05):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(2.0, 0, zb))
        o = bpy.context.object; o.name = f"{name}_beacon{int(zb>0)}"
        o.data.materials.append(principled(f"{name}_beacon{int(zb>0)}", (1, 0.05, 0.02), emit=(1, 0.05, 0.02), estr=0)); link(o, root)
    return root

P = make_airliner("P", (0.05, 0.12, 0.32))     # dark navy airline
V = 245.0                                        # ~880 km/h ground speed in m/s
ENG = [(-1.6, s*6.0, -2.0) for s in (-1, 1)]      # exhaust exit of each engine (plane frame)

def set_lights(root, t, phase):
    st = ((t + phase) % 1.2)
    on_s = st < 0.05 or 0.12 < st < 0.17
    on_b = ((t + phase*0.7) % 1.0) < 0.12
    for o in root.children:
        if "strobe" in o.name:
            o.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 600 if on_s else 0
        if "beacon" in o.name:
            o.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 120 if on_b else 2

# ---------------- contrail material (alpha from start fade x edge softness x streaky noise) ----------------
MAPS = []
def trail_mat(name, gap0, gap1, dens=1.0, nscale=(0.012, 0.25, 0.25), world=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    out = nt.nodes["Material Output"]; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.95, 0.95, 0.97, 1); b.inputs["Roughness"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (0.55, 0.62, 0.8, 1); b.inputs["Emission Strength"].default_value = 0.12
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); tl.inputs[0].default_value = (1.0, 0.97, 0.94, 1)
    ad = nt.nodes.new("ShaderNodeMixShader"); ad.inputs[0].default_value = 0.45
    nt.links.new(b.outputs[0], ad.inputs[1]); nt.links.new(tl.outputs[0], ad.inputs[2])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(ad.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # start fade along -X (the gap behind the engine)
    # (from_min must be < from_max for the clamp to work: map gap1 -> 1 and gap0 -> 0)
    g = nt.nodes.new("ShaderNodeMapRange"); g.inputs[1].default_value = gap1; g.inputs[2].default_value = gap0
    g.inputs[3].default_value = 1.0; g.inputs[4].default_value = 0.0; nt.links.new(sep.outputs["X"], g.inputs[0])
    # soft edges from the viewing angle
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0
    nt.links.new(inv.outputs[0], pw.inputs[0])
    # streaky noise, scrolled with the air
    mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp.inputs[0])
    mp.inputs["Scale"].default_value = nscale; MAPS.append(mp)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 6
    nz.inputs["Roughness"].default_value = 0.6; nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    nr = nt.nodes.new("ShaderNodeMapRange"); nr.inputs[1].default_value = 0.3; nr.inputs[2].default_value = 0.7
    nr.inputs[3].default_value = 0.35; nr.inputs[4].default_value = 1.0; nt.links.new(nz.outputs["Fac"], nr.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'; nt.links.new(g.outputs[0], m1.inputs[0]); nt.links.new(pw.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'; nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(nr.outputs[0], m2.inputs[1])
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = dens; m3.use_clamp = True
    nt.links.new(m2.outputs[0], m3.inputs[0]); nt.links.new(m3.outputs[0], mix.inputs[0])
    return m

def tube(name, pts_r, mat, NS=20):
    """pts_r: list of (Vector point, radius) along the tube"""
    bm = bmesh.new(); rings = []
    for p, r in pts_r:
        ring = []
        for i in range(NS):
            a = 2*math.pi*i/NS
            ring.append(bm.verts.new((p.x, p.y + r*math.cos(a), p.z + r*0.8*math.sin(a))))
        rings.append(ring)
    for j in range(len(rings)-1):
        for i in range(NS):
            bm.faces.new([rings[j][i], rings[j][(i+1) % NS], rings[j+1][(i+1) % NS], rings[j+1][i]])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o

M_TRAIL = trail_mat("trail", -16.0, -62.0, dens=1.0, nscale=(0.02, 0.35, 0.35))
LEN = 4200.0
for k_, (ex, ey, ez) in enumerate(ENG):
    pts = []
    for j in range(90):
        d = 2.0 + (LEN)*(j/89)**2.2          # distance behind the nozzle
        r = 0.6 + 1.2*math.sqrt(d/12.0)**0.9
        r = min(r, 26.0)
        y = ey*(1 - 0.35*ease(d/2500)) + 3.0*math.sin(d/700 + k_)*min(1, d/600)
        pts.append((Vector((ex - d, y, ez - 0.012*d)), r))
    o = tube(f"trail{k_}", pts, M_TRAIL); o.parent = P

# old, spread-out trails left by earlier planes (static in the air), for the wide shot
M_OLD = trail_mat("oldtrail", 1e9, 1e9 + 1, dens=1.0, nscale=(0.0015, 0.01, 0.02))
# map range with equal huge bounds -> always 1 (no gap)
M_OLD.node_tree.nodes["Map Range"].inputs[1].default_value = 1e7 - 1; M_OLD.node_tree.nodes["Map Range"].inputs[2].default_value = 1e7
OLD = []
for k_, (cx, cy, cz, yaw, w) in enumerate([(5200, 1400, 700, 0.5, 160), (6400, 300, 1300, -0.4, 260), (4200, 2600, 350, 1.2, 110)]):
    pts = []
    for j in range(60):
        u = -1 + 2*j/59; s = u*9000
        p = Vector((cx + s*math.cos(yaw), cy + s*math.sin(yaw), cz + 60*math.sin(u*3 + k_)))
        pts.append((p, w*(0.8 + 0.3*math.sin(u*5 + k_))))
    o = tube(f"old{k_}", pts, M_OLD, NS=16); o.scale.z = 0.5; OLD.append(o)

# ---------------- environment ----------------
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
SUNEL = float(os.environ.get("SUNEL", "1.5")); SUNROT = float(os.environ.get("SUNROT", "30"))
sky.sun_elevation = math.radians(SUNEL); sky.sun_rotation = math.radians(SUNROT)
sky.altitude = 10000; sky.air_density = 1.0; sky.aerosol_density = 2.4; sky.sun_intensity = 0.5
wo.node_tree.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.45
sun_d = bpy.data.lights.new("sun", 'SUN'); sun_d.energy = 3.4; sun_d.color = (1.0, 0.7, 0.47); sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("sun", sun_d); sc.collection.objects.link(sun)
sun.rotation_euler = Euler((math.radians(90-SUNEL), 0, math.radians(180-SUNROT)))   # matches the Nishita sun direction (sin r, cos r)

bpy.ops.mesh.primitive_plane_add(size=120000, location=(0, 0, -2600))
deck = bpy.context.object
cm = bpy.data.materials.new("clouds"); cm.use_nodes = True; nt = cm.node_tree
b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 1.0
tc = nt.nodes.new("ShaderNodeTexCoord")
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.0009; n1.inputs["Distortion"].default_value = 0.6; n1.inputs["Detail"].default_value = 12; n1.inputs["Roughness"].default_value = 0.7
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
cr.elements[0].position = 0.40; cr.elements[0].color = (0.3, 0.33, 0.43, 1)
cr.elements[1].position = 0.58; cr.elements[1].color = (1.5, 1.45, 1.4, 1)
nt.links.new(n1.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0; bump.inputs["Distance"].default_value = 160
nt.links.new(n1.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
deck.data.materials.append(cm)

# ---------------- camera ----------------
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 150000; cam_d.clip_start = 0.1
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.5):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.5):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

def pose(t):
    px = V*t
    P.location = (px, 0, 1.5*math.sin(t*0.4)); P.rotation_euler = (math.radians(0.6*math.sin(t*0.3)), 0, 0)
    for mp in MAPS[:1]: mp.inputs["Location"].default_value = (V*t*0.012, 0, 0)
    set_lights(P, t, 0.3)
    pl = Vector(P.location)
    for o in OLD: o.hide_render = (SHOT == "B")
    if SHOT == "A":
        k = ease(t/7.6)
        cam_d.lens = lerp(150, 170, k)
        loc = pl + Vector((lerp(-260, -180, k), -820, -300))
        tgt = pl + Vector((lerp(-45, -25, k), 0, -10))
        aim(loc, tgt, t, math.radians(0.04), 2.0)
    elif SHOT == "B":
        k = ease((t-7.6)/8.4)
        cam_d.lens = lerp(24, 26, k)
        loc = pl + Vector((lerp(4, -4, k), lerp(-62, -58, k), lerp(-34, -31, k)))
        tgt = pl + Vector((lerp(-12, -18, k), -4.0, -1.0))
        aim(loc, tgt, t, math.radians(0.18), 4.0)
    elif SHOT == "C":
        k = ease((t-16.0)/8.4)
        cam_d.lens = lerp(24, 26, k)
        loc = Vector((V*16.0 - 300, -900, -800))
        tgt = pl + Vector((-200, 300, 250))
        aim(loc, tgt, t, math.radians(0.03), 1.5)
    else:
        k = ease((t-24.4)/6.2)
        cam_d.lens = lerp(38, 42, k)
        loc = pl + Vector((lerp(58, 40, k), lerp(-46, -44, k), lerp(-10, -9, k)))
        tgt = pl + Vector((lerp(-6, -14, k), 0, -1.0))
        aim(loc, tgt, t, math.radians(0.12), 3.0)

# ---------------- render ----------------
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 12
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
        mw = P.matrix_world
        meta[i] = {"plane": screen(mw @ Vector((0, 0, 0))),
                   "eng": screen(mw @ Vector(ENG[0])),
                   "start": screen(mw @ Vector((ENG[0][0] - 45, ENG[0][1], ENG[0][2]))),
                   "trail": screen(mw @ Vector((ENG[0][0] - 600, ENG[0][1]*0.95, ENG[0][2] - 7)))}
    json.dump(meta, open(f"{OUT}/meta.json", "w"))
else:
    os.makedirs(f"{OUT}/frames", exist_ok=True)
    step = int(os.environ.get("STEP", "2"))
    i0 = int(os.environ.get("IFROM", "0")); i1 = int(os.environ.get("ITO", int(END*FPS)))
    for i in range(i0, i1, step):
        out = f"{OUT}/frames/f{i:04d}.png"
        if os.path.exists(out): continue
        t = i/FPS; SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
        sc.render.filepath = out; bpy.ops.render.render(write_still=True)

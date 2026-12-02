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
rnd = random.Random(42)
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

# ================= Quiz #42 - ram air turbine (RAT) swings out of a gliding airliner =================
SHOTS = {"A": (0.0, 7.6), "B": (7.6, 14.4), "C": (14.4, 22.6), "D": (22.6, 30.0)}
END = SHOTS["D"][1]
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
P = make_airliner("P", (0.05, 0.12, 0.32))     # dark navy airline
V = 235.0                                        # m/s
SINK = 12.0                                      # m/s glide descent
ENG = [(1.8, s*6.0, -2.0) for s in (-1, 1)]

belly = principled("bellyp", (0.44, 0.46, 0.5), 0.35, coat=0.4)
dark = principled("cavity", (0.01, 0.01, 0.012), 0.6)
rat_m = principled("ratm", (0.55, 0.56, 0.58), 0.35, 0.8)
blade_m = principled("ratblade", (0.16, 0.165, 0.17), 0.35, 0.3, coat=0.3)
tipm = principled("rattip", (0.9, 0.75, 0.1), 0.4)
fanm = principled("fanblade", (0.35, 0.36, 0.38), 0.25, 0.9)

# ---- windmilling fan blades in both engines (engines are out: they turn slowly in the airflow)
FANS = []
for (ex, ey, ez) in ENG:
    f = bpy.data.objects.new("fan", None); sc.collection.objects.link(f); f.parent = P; f.location = (ex + 2.05, ey, ez)
    for j in range(22):
        a = 2*math.pi*j/22
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.52*math.cos(a), 0.52*math.sin(a)))
        o = bpy.context.object; o.scale = (0.05, 0.13, 0.86); o.rotation_euler = (a - math.pi/2, math.radians(35), 0)
        o.rotation_mode = 'XYZ'; o.data.materials.append(fanm); o.parent = f
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.3, radius2=0.02, depth=0.5, location=(0.25, 0, 0), rotation=(0, math.pi/2, 0))
    o = bpy.context.object; o.data.materials.append(principled("spin", (0.8, 0.8, 0.82), 0.3, 0.9)); o.parent = f
    FANS.append(f)

# ---- RAT bay on the left belly, ahead of the wing
HX0, HX1 = 7.6, 9.4            # bay length along X
BY, BZ = -0.95, -1.86           # bay position (left of centreline)
for x0, x1, y_, z_, m_ in [(HX0, HX1, BY, BZ + 0.01, dark)]:
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1)/2, y_, z_))
    o = bpy.context.object; o.scale = (x1 - x0, 0.62, 0.05); o.rotation_euler = (math.radians(-28), 0, 0)
    o.data.materials.append(m_); o.parent = P
# door: hinged along its outboard (left) edge, swings down
DOOR = bpy.data.objects.new("doorpiv", None); sc.collection.objects.link(DOOR); DOOR.parent = P
DOOR.location = ((HX0 + HX1)/2, BY - 0.3*math.cos(math.radians(28)), BZ - 0.3*math.sin(math.radians(28)) - 0.035)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.32, 0))
o = bpy.context.object; o.scale = (HX1 - HX0 + 0.05, 0.64, 0.025); o.data.materials.append(belly); o.parent = DOOR
DOOR_BASE = math.radians(-28)
# strut (pivot at the forward end of the bay), stowed pointing aft inside the bay
HINGE = Vector((HX1 - 0.1, BY, BZ + 0.15))
STRUT = bpy.data.objects.new("strutpiv", None); sc.collection.objects.link(STRUT); STRUT.parent = P; STRUT.location = HINGE
SL = 1.35
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.07, depth=SL, location=(-SL/2, 0, 0), rotation=(0, math.pi/2, 0))
o = bpy.context.object; o.data.materials.append(rat_m); o.parent = STRUT
for p in o.data.polygons: p.use_smooth = True
# gearbox / generator pod at the strut end
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.16, location=(-SL, 0, 0))
o = bpy.context.object; o.scale = (1.0, 1.0, 2.2); o.data.materials.append(rat_m); o.parent = STRUT
for p in o.data.polygons: p.use_smooth = True
# propeller: separate object, positioned at the pod nose each frame, spins about the plane's X axis
PROP = bpy.data.objects.new("prop", None); sc.collection.objects.link(PROP); PROP.parent = P
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.15, radius2=0.02, depth=0.32, location=(0.16, 0, 0), rotation=(0, math.pi/2, 0))
o = bpy.context.object; o.data.materials.append(rat_m); o.parent = PROP
for p in o.data.polygons: p.use_smooth = True
BLADE = 0.7
for j in range(2):
    a = math.pi*j
    bm = bmesh.new(); rings = []
    for k in range(9):
        u = k/8; r = 0.1 + u*(BLADE - 0.1); ch = lerp(0.22, 0.11, u); th = 0.025
        tw = math.radians(lerp(55, 20, u))
        ring = []
        for (cx, cz) in [(-ch/2, 0), (0, th), (ch/2, 0), (0, -th)]:
            # chord in the (X, tangential) plane, twisted
            x = cx*math.cos(tw) - cz*math.sin(tw); tg = cx*math.sin(tw) + cz*math.cos(tw)
            ring.append(bm.verts.new((x, tg, r)))
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(4): bm.faces.new([r0[i], r0[(i+1) % 4], r1[(i+1) % 4], r1[i]])
    bm.faces.new(rings[-1]); bm.faces.new(rings[0][::-1])
    me = bpy.data.meshes.new("bl"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("bl", me); sc.collection.objects.link(o); o.data.materials.append(blade_m); o.parent = PROP
    o.rotation_euler = (a, 0, 0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, BLADE - 0.05)); t_ = bpy.context.object
    t_.scale = (0.08, 0.03, 0.1); t_.data.materials.append(tipm); t_.parent = o

for c in [PROP] + list(PROP.children_recursive):
    c.cycles.use_motion_blur = False
# faint blur disc, fades in as the propeller spins up
DISC_M = bpy.data.materials.new("disc"); DISC_M.use_nodes = True
_b = DISC_M.node_tree.nodes["Principled BSDF"]; _b.inputs["Base Color"].default_value = (0.2, 0.2, 0.21, 1); _b.inputs["Alpha"].default_value = 0.0
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=BLADE, depth=0.01, location=(0, 0, 0), rotation=(0, math.pi/2, 0))
DISC = bpy.context.object; DISC.data.materials.append(DISC_M); DISC.parent = PROP; DISC.cycles.use_motion_blur = False; DISC.visible_shadow = False
T_DOOR = (8.6, 9.4); T_SWING = (9.3, 10.5); T_SPIN = 10.3
W_FAN0, W_FAN1 = 14.0, 1.6     # rev/s
W_RAT = 5.2                     # rev/s (shown slower than real so the blades read on camera; no wagon-wheel)
def door_ang(t): return DOOR_BASE - math.radians(95)*ease((t - T_DOOR[0])/(T_DOOR[1] - T_DOOR[0]))
def strut_ang(t):
    k = (t - T_SWING[0])/(T_SWING[1] - T_SWING[0])
    if k <= 0: return 0.0
    if k < 1: return math.radians(-100)*(k*k)      # falls out, accelerating
    d = t - T_SWING[1]
    return math.radians(-100) + math.radians(6)*math.exp(-d*5)*math.sin(d*28)   # locks with a small bounce
def rat_turns(t):
    # integral of W_RAT * ease((t-T_SPIN)/2.2)
    if t <= T_SPIN: return 0.0
    n = 60; dt = (t - T_SPIN)/n
    return sum(W_RAT*ease(((k + 0.5)*dt)/2.2) for k in range(n))*dt
def fan_turns(t):
    n = 40; dt = max(t, 1e-6)/n
    return sum(lerp(W_FAN0, W_FAN1, ease((k + 0.5)*dt/4.5)) for k in range(n))*dt
def prop_tip(t):
    th = strut_ang(t)
    d = Vector((-SL - 0.33, 0, 0)); d = Vector((d.x*math.cos(th), 0, -d.x*math.sin(th)))
    return HINGE + d

def set_lights(root, t, phase):
    st = ((t + phase) % 1.2)
    on_s = st < 0.05 or 0.12 < st < 0.17
    on_b = ((t + phase*0.7) % 1.0) < 0.12
    for o in root.children:
        if "strobe" in o.name:
            o.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 600 if on_s else 0
        if "beacon" in o.name:
            o.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 120 if on_b else 2


def plane_loc(t): return Vector((V*t, 0, -SINK*t))
# ---------------- environment ----------------
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
bg = wo.node_tree.nodes["Background"]
sky = wo.node_tree.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
SUNEL = float(os.environ.get("SUNEL", "1.2")); SUNROT = float(os.environ.get("SUNROT", "215"))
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
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_end = 150000; cam_d.clip_start = 0.05
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
SH = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(400)]
def shake(t, amp, rate=2.5):
    i = int(t*rate); f = t*rate - i; a, b_ = SH[i % 400], SH[(i+1) % 400]; f = f*f*(3-2*f)
    return (a[0]+(b_[0]-a[0])*f)*amp, (a[1]+(b_[1]-a[1])*f)*amp
def aim(loc, tgt, t, amp, rate=2.5):
    cam.location = loc
    e = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sx, sy = shake(t, amp, rate); e.x += sx; e.z += sy; cam.rotation_euler = e

STRUT_PARTS = list(STRUT.children) + list(PROP.children_recursive)
def pose(t):
    pl = plane_loc(t)
    P.location = pl; P.rotation_euler = (math.radians(0.5*math.sin(t*0.3)), math.radians(1.2), 0)   # slight nose-down glide
    set_lights(P, t, 0.3)
    for f in FANS: f.rotation_euler = (2*math.pi*fan_turns(t), 0, 0)
    DOOR.rotation_euler = (door_ang(t), 0, 0)
    STRUT.rotation_euler = (0, strut_ang(t), 0)
    PROP.location = prop_tip(t); PROP.rotation_euler = (-2*math.pi*rat_turns(t), 0, 0)
    hid = t < T_DOOR[0] + 0.5
    _b.inputs["Alpha"].default_value = 0.0*ease((t - T_SPIN - 0.5)/1.5)
    for o in STRUT_PARTS: o.hide_render = hid
    bpy.context.view_layer.update(); mw = P.matrix_world.copy()
    if SHOT == "A":
        # air-to-air from the left, slightly below: the whole airliner gliding, engines dark
        k = ease(t/7.6); cam_d.lens = lerp(58, 66, k)
        aim(mw @ Vector((lerp(-40, -22, k), -170, -30)), mw @ Vector((lerp(-2, 0, k), 0, -1.5)), t, math.radians(0.05), 2.0)
    elif SHOT == "B":
        # under the left wing root, looking up at the belly: hatch opens, propeller drops out
        k = ease((t - 7.6)/6.8); cam_d.lens = lerp(24, 27, k)
        aim(mw @ Vector((lerp(13.6, 13.0, k), lerp(-5.4, -4.9, k), lerp(-4.4, -4.6, k))), mw @ Vector((9.2, -0.95, lerp(-2.3, -2.8, k))), t, math.radians(0.25), 4.0)
    elif SHOT == "C":
        # close on the spinning propeller, the big (silent) engine behind it
        k = ease((t - 14.4)/8.2); cam_d.lens = lerp(24, 27, k)
        aim(mw @ Vector((lerp(12.8, 12.2, k), lerp(-1.6, -2.1, k), lerp(-4.9, -4.7, k))), mw @ Vector((lerp(8.8, 8.4, k), -1.0, -2.5)), t, math.radians(0.3), 4.5)
    else:
        # wide from below and behind: the airliner glides on over the clouds
        k = ease((t - 22.6)/7.4); cam_d.lens = lerp(40, 46, k)
        aim(mw @ Vector((lerp(-70, -80, k), lerp(-55, -60, k), lerp(-26, -30, k))), mw @ Vector((lerp(2, 6, k), 0, -2.0)), t, math.radians(0.05), 2.0)

# ---------------- render ----------------
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SPP", "10")); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = int(os.environ.get("PCT", "50"))
sc.render.use_motion_blur = os.environ.get("MB", "0") == "1"; sc.render.motion_blur_shutter = float(os.environ.get("SHUT", "0.2")); sc.render.fps = FPS
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.7"))

ANIM = [P, cam, DOOR, STRUT, PROP] + FANS
def screen(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return (v.x*RES[0], (1-v.y)*RES[1], v.z)
def shot_for(t):
    for k, (a, b) in SHOTS.items():
        if a <= t < b: return k
    return "D"
def setup(i):
    global SHOT
    SHOT = shot_for(i/FPS)
    for o in ANIM: o.animation_data_clear()
    cam_d.animation_data_clear()
    for df in (-0.25, 0.0, 0.25):
        f = i + df; pose(f/FPS); bpy.context.view_layer.update()
        for o in ANIM:
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        cam_d.keyframe_insert("lens", frame=f)
    pose(i/FPS)
    sc.frame_set(i); bpy.context.view_layer.update()
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "frames"
if mode == "test":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(int(round(t*FPS))); sc.render.filepath = f"{OUT}/test_{t}.png"; bpy.ops.render.render(write_still=True)
elif mode == "dbg":
    for t in [float(x) for x in os.environ.get("TT", "3").split(",")]:
        setup(int(round(t*FPS)))
        mw = P.matrix_world
        print("DBG", t, [(c.name, tuple(round(v,2) for v in c.matrix_world.translation), round(c.matrix_world.to_scale()[0],2), c.hide_render, len(c.data.vertices) if c.data else 0) for c in PROP.children], "prop", screen(PROP.matrix_world @ Vector((0,0,0))), "bay", screen(mw @ Vector(((HX0+HX1)/2, BY, BZ))), "cam", tuple(cam.location - mw.translation), "propL", tuple(PROP.location))
elif mode == "meta":
    meta = {}
    for i in range(0, int(END*FPS)):
        t = i/FPS; SHOT = shot_for(t); pose(t); bpy.context.view_layer.update()
        mw = P.matrix_world
        meta[i] = {"plane": screen(mw @ Vector((0, 0, 0))), "eng": screen(mw @ Vector((ENG[0][0] + 2.2, ENG[0][1], ENG[0][2]))),
                   "bay": screen(mw @ Vector(((HX0 + HX1)/2, BY, BZ - 0.1))), "prop": screen(PROP.matrix_world @ Vector((0, 0, 0)))}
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

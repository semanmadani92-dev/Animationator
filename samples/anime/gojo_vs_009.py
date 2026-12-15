"""Gojo vs SCP-009 "Red Ice" (vertical Short, ~32 s). SCP-009 is not a brawler: it is a red, water-like substance
with backwards thermal rules (liquid below 0 C, solid red ice above it, and heat drives a runaway freeze) that turns
any water it touches into more of itself. So the fight is built on its rules, never on punches:
  1. Cooler down: the tank leaks onto the wet floor. Red ice races through the water towards Gojo and stops on Infinity.
  2. Gojo fires Red at the tank. The blast heats it: the runaway reaction erupts into a forest of red spikes. Worse.
  3. The fire sprinklers come on. Every drop that lands on the ice turns red; the mass grows. Drops stop on Infinity
     and hang round him like a glass shell... then the red reaches the shell and converts it drop by drop.
  4. Hollow Purple: erasure, not heat. The tank and every spike are gone.
  5. Ending: a shell of red drops still hangs round him. If he lets Infinity drop, they touch him.
     "Guess Infinity stays on today." He walks off inside it.

  ~/blendervenv/bin/python gojo_vs_009.py -- preview|motion|final|check OUT JJK_MODELS [frames | a-b]
  JJK_MODELS holds gojo/gojo.fbx. Everything else is procedural.
"""
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vslib as K
import fightkit as fk
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
A = K.clips()
PI = math.pi
FACE_R, FACE_L = PI / 2, -PI / 2
BLUE, RED, PURPLE = (0.12, 0.38, 1.0), (1.0, 0.07, 0.04), (0.62, 0.16, 1.0)
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
rng = random.Random(9)

# ---------------------------------------------------------------- timing (30 fps)
LEAK = 0                       # the tank is already leaking (cold open on the red ice)
G_IN0, G_IN1 = 24, 78          # Gojo walks in
CREEP0, CREEP1 = 0, 186        # the red ice front: from the tank to Infinity
LINE1 = 96                     # "Red ice. Warm it up, and it only gets worse."
STOP0 = 190                    # the front reaches Infinity: ripples round his feet
LINE2 = 214                    # "It can't touch what it never reaches."
RED0, RORB, SHOOT_R = 262, 268, 290
RREL = SHOOT_R + 3; RHIT = RREL + 8          # Red hits the tank
ERUPT0, ERUPT1 = RHIT, RHIT + 34             # runaway freeze: spikes burst out of the tank
SPRINK = 372                   # sprinklers on
DOME0, DOME1 = 384, 520        # drops fall and stop on Infinity
GROW0, GROW1 = 400, 560        # the rain feeds the ice mass
CONV0, CONV1 = 548, 610        # the red reaches the shell and converts it, bottom to top
HP0, HP_BLUE, HP_RED, HP_SPIRAL, HP_MERGE = 618, 628, 642, 656, 682
LINE3 = 660                    # "Hollow Purple."
SHOOT_P = 704; LAUNCH = SHOOT_P + 3; PHIT = LAUNCH + 8
EXIT = 736
RAIN_OFF = 772                 # sprinklers stop
LOOK0 = 790                    # he looks at the red shell
BLIND = 826                    # hand to the blindfold
LINE4 = 852                    # "Guess Infinity stays on today."
GWALK0, GWALK1 = 896, 959      # he walks off inside the shell
END = 959
S.render.fps = 30; S.frame_start, S.frame_end = 0, END

GX = -1.3                      # where Gojo stands
GXW = GX + 1.4                 # where his walk-off ends (towards the camera's right, past where the tank was)
TX = 3.2                       # the tank
INF_R = 0.72                   # Infinity's reach round his body (horizontal), the shell is an ellipsoid round him


# ---------------------------------------------------------------- Gojo
G = K.Hero(os.path.join(MODELS, "gojo", "gojo.fbx"), 1.9, "Gojo")
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot"]
if "mixamorig:LeftHandMiddle2" in G.bname: TRACK.append("LeftHandMiddle2")
HB = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1),
      (L.clip(A["Walk_Loop"], G_IN0, loop=True), lambda t: env(t, G_IN0 - 2, G_IN0 + 3, G_IN1 - 5, G_IN1 + 2)),
      (L.clip(A["Spell_Simple_Enter"], RED0), lambda t: env(t, RED0 - 1, RED0 + 2, RED0 + 11, RED0 + 13)),
      (L.clip(A["Spell_Simple_Idle_Loop"], RED0 + 12, loop=True), lambda t: env(t, RED0 + 10, RED0 + 13, SHOOT_R, SHOOT_R + 2)),
      (L.clip(A["Spell_Simple_Shoot"], SHOOT_R), lambda t: env(t, SHOOT_R, SHOOT_R + 2, SHOOT_R + 12, SHOOT_R + 22)),
      (L.clip(A["Spell_Simple_Enter"], HP0), lambda t: env(t, HP0, HP0 + 2, HP0 + 11, HP0 + 13)),
      (L.clip(A["Spell_Simple_Idle_Loop"], HP0 + 12, loop=True), lambda t: env(t, HP0 + 10, HP0 + 13, SHOOT_P, SHOOT_P + 2)),
      (L.clip(A["Spell_Simple_Shoot"], SHOOT_P, speed=0.8), lambda t: env(t, SHOOT_P, SHOOT_P + 2, SHOOT_P + 17, SHOOT_P + 20)),
      (L.clip(A["Spell_Simple_Exit"], EXIT, speed=0.8), lambda t: env(t, EXIT, EXIT + 2, EXIT + 15, EXIT + 22)),
      (L.hold(A["Interact"], 22), lambda t: env(t, BLIND, BLIND + 10, GWALK0 - 8, GWALK0)),
      (L.clip(A["Walk_Loop"], GWALK0, loop=True), lambda t: env(t, GWALK0 - 3, GWALK0 + 3, END + 5, END + 6))]
LOOKS = ((LOOK0, LOOK0 + 14, FACE_R, FACE_R - 0.75), (LOOK0 + 22, LOOK0 + 36, FACE_R - 0.75, FACE_R))


def g_yaw(t):
    y = FACE_R
    for a, b, y0, y1 in LOOKS:
        if t >= a: y = lerp(y0, y1, sm((t - a) / (b - a)))
    return y


def g_path(t):
    x = lerp(-4.2, GX, sm((t - G_IN0) / (G_IN1 - G_IN0))) if t < G_IN1 else GX
    if t >= GWALK0: x = lerp(GX, GXW, clamp((t - GWALK0) / (GWALK1 - GWALK0)))
    return x, 0, 0, g_yaw(t)


G.drive(HB, g_path, END, track=TRACK)
GT = G.track; GH = GT["Head"]
FWD = lambda t: Vector((math.sin(g_yaw(t)), -math.cos(g_yaw(t)), 0))
_hand = GT["LeftHandMiddle2"] if "LeftHandMiddle2" in GT else GT["LeftHand"]
HAND = {t: _hand[t] + FWD(t) * (0.12 if "LeftHandMiddle2" in GT else 0.2) + Vector((0, 0, 0.02)) for t in range(END + 1)}
GX_ = lambda t: g_path(t)[0]
CEN = lambda t: Vector((GT["Hips"][t].x, GT["Hips"][t].y, 0.95))         # Infinity's centre (moves with him)


def shell_pt(t, d):
    """a point on Infinity's shell round Gojo at frame t, d = unit direction"""
    return CEN(t) + Vector((d.x * INF_R, d.y * INF_R, d.z * 1.3))


def drop_pos(t, d):
    """where a shell drop hangs: on the shell, pushed further out wherever a hand reaches towards it"""
    p = shell_pt(t, d)
    for h in (GT["LeftHand"][t], GT["RightHand"][t]):
        q = p - h
        if q.length < 0.26: p = p + d * (0.26 - q.length) * 1.6
    return p


# ---------------------------------------------------------------- set: a cold containment cell, a frosted steel tank, a wet floor
def build_set():
    conc = K.pbr("Concrete", (0.05, 0.052, 0.056), 0.5)
    V.mesh_obj("Floor", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30), conc, smooth=False)
    wall = K.pbr("Wall", (0.045, 0.05, 0.058), 0.85)
    cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
    w = V.mesh_obj("BackWall", cube, wall, smooth=False); w.location = (0, 3.4, 2.4); w.scale = (40, 0.2, 4.8)
    for k in range(-8, 9):
        r = V.mesh_obj(f"Rib{k}", cube, wall, smooth=False); r.location = (k * 2.6 + 1.0, 3.15, 2.4); r.scale = (0.35, 0.3, 4.8)
    ceil = V.mesh_obj("Ceiling", cube, wall, smooth=False); ceil.location = (0, 0, 4.6); ceil.scale = (40, 14, 0.2)
    steel = K.pbr("Steel", (0.42, 0.44, 0.47), 0.28); steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.85
    frost = K.pbr("Frost", (0.75, 0.8, 0.86), 0.6)
    tank = V.mesh_obj("Tank", cube, steel, smooth=False); tank.location = (TX, 0.9, 1.05); tank.scale = (2.0, 2.0, 2.1)
    lid = V.mesh_obj("TankFrost", cube, frost, smooth=False); lid.location = (TX, 0.9, 2.13); lid.scale = (2.06, 2.06, 0.08)
    for k, x in enumerate((TX + 1.45, TX + 2.15)):                               # cooling units, one dead
        u = V.mesh_obj(f"Cooler{k}", cube, steel, smooth=False); u.location = (x, 1.6, 0.7); u.scale = (0.55, 0.9, 1.4)
    pipe_m = K.pbr("Pipe", (0.3, 0.31, 0.33), 0.35)
    for y, rad in ((2.4, 0.12), (0.2, 0.07)):                                    # sprinkler pipes
        p = V.mesh_obj(f"Pipe{y}", lambda bm, rad=rad: bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=rad, radius2=rad, depth=40), pipe_m)
        p.location = (0, y, 4.25); p.rotation_euler = (0, PI / 2, 0)
    for x in (-3.0, -1.0, 1.0, 3.0):
        h = V.mesh_obj(f"Head{x}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.09, radius2=0.03, depth=0.12), pipe_m)
        h.location = (x, 0.2, 4.13)
    haz_y, haz_k = K.pbr("HazY", (0.6, 0.45, 0.03), 0.6), K.pbr("HazK", (0.02, 0.02, 0.02), 0.6)
    for k in range(-40, 41):
        s = V.mesh_obj(f"Haz{k}", cube, haz_y if k % 2 else haz_k, smooth=False); s.location = (k * 0.4, 3.28, 0.2); s.scale = (0.4, 0.02, 0.4)
        s.rotation_euler = (0, 0.6, 0)
    paint = K.pbr("Paint", (0.55, 0.42, 0.06), 0.7)
    for txt, x, z, size in (("SCP-009", TX, 3.0, 0.55), ("KEEP BELOW 0°C", TX, 2.5, 0.3), ("NO WATER WITHIN 30 M", -3.2, 2.6, 0.32)):
        cu = bpy.data.curves.new(txt, "FONT"); cu.body = txt; cu.size = size; cu.align_x = "CENTER"
        try: cu.font = bpy.data.fonts.load(K.FONT)
        except Exception: pass
        o = bpy.data.objects.new(txt, cu); S.collection.objects.link(o); o.location = (x, 3.29, z); o.rotation_euler = (PI / 2, 0, 0)
        o.data.materials.append(paint)
    # cold top light, a red alarm beacon that pulses once the cooler fails
    red_m, red_s = V.emit_mat("Beacon", (1.0, 0.1, 0.05))
    bo = V.mesh_obj("Beacon", V.sphere(0.12, 16), red_m); bo.location = (TX - 1.6, 3.15, 3.6)
    bl = bpy.data.lights.new("BeaconL", "POINT"); bl.color = (1.0, 0.12, 0.06); bl.shadow_soft_size = 0.3
    blo = bpy.data.objects.new("BeaconL", bl); S.collection.objects.link(blo); blo.location = (TX - 1.6, 2.7, 3.4)
    wd = bpy.data.worlds.new("W"); S.world = wd; wd.node_tree.nodes["Background"].inputs[0].default_value = (0.006, 0.007, 0.01, 1)
    for nm, loc, rot, e, c, size in (("Key", (-2.8, -3.8, 4.0), (45, 0, -30), 380, (0.8, 0.88, 1.0), 3),
                                     ("Top", (0.5, 0.4, 4.3), (0, 0, 0), 300, (0.85, 0.93, 1.0), 5),
                                     ("Fill", (3.4, -3.8, 2.2), (68, 0, 42), 120, (0.8, 0.85, 1.0), 4),
                                     ("Rim", (-1.0, 2.9, 3.0), (-60, 0, 180), 420, (0.55, 0.7, 1.0), 6)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c
        o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc
        o.rotation_euler = [math.radians(v) for v in rot]
        K.LIGHTS.append((ld, ld.energy))
    for t in range(END + 1):
        pulse = 0.5 + 0.5 * math.sin(t * 0.25)
        red_s.default_value = 2 + 8 * pulse; red_s.keyframe_insert("default_value", frame=t)
        bl.energy = 40 + 160 * pulse; bl.keyframe_insert("energy", frame=t)


build_set()

# ---------------------------------------------------------------- the wet floor: a film of water that the red front spreads through
water_m = bpy.data.materials.new("WaterFilm"); water_m.use_nodes = True
nt = water_m.node_tree; b = nt.nodes["Principled BSDF"]
b.inputs["Roughness"].default_value = 0.04; b.inputs["Base Color"].default_value = (0.05, 0.06, 0.07, 1)
tc = nt.nodes.new("ShaderNodeTexCoord")
ob = nt.nodes.new("ShaderNodeObjectInfo")
FRONT = nt.nodes.new("ShaderNodeValue"); FRONT.outputs[0].default_value = 0.0         # how far the red has spread (m from the tank)
ERASE = nt.nodes.new("ShaderNodeValue"); ERASE.outputs[0].default_value = 0.0         # 1 = erased by Hollow Purple
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
dx = nt.nodes.new("ShaderNodeMath"); dx.operation = "SUBTRACT"; dx.inputs[1].default_value = TX - 1.0
nt.links.new(sep.outputs["X"], dx.inputs[0])
ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; nt.links.new(dx.outputs[0], ab.inputs[0])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
nzm = nt.nodes.new("ShaderNodeMath"); nzm.operation = "MULTIPLY_ADD"; nzm.inputs[1].default_value = 0.7; nzm.inputs[2].default_value = -0.35
nt.links.new(nz.outputs["Fac"], nzm.inputs[0])
d = nt.nodes.new("ShaderNodeMath"); d.operation = "ADD"; nt.links.new(ab.outputs[0], d.inputs[0]); nt.links.new(nzm.outputs[0], d.inputs[1])
lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; nt.links.new(d.outputs[0], lt.inputs[0]); nt.links.new(FRONT.outputs[0], lt.inputs[1])
ner = nt.nodes.new("ShaderNodeMath"); ner.operation = "SUBTRACT"; ner.inputs[0].default_value = 1.0; nt.links.new(ERASE.outputs[0], ner.inputs[1])
msk = nt.nodes.new("ShaderNodeMath"); msk.operation = "MULTIPLY"; nt.links.new(lt.outputs[0], msk.inputs[0]); nt.links.new(ner.outputs[0], msk.inputs[1])
mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
mix.inputs["A"].default_value = (0.02, 0.022, 0.026, 1); mix.inputs["B"].default_value = (0.3, 0.004, 0.008, 1)
nt.links.new(msk.outputs[0], mix.inputs["Factor"]); nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
em = nt.nodes.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 0.12; nt.links.new(msk.outputs[0], em.inputs[0])
b.inputs["Emission Color"].default_value = (1.0, 0.05, 0.03, 1); nt.links.new(em.outputs[0], b.inputs["Emission Strength"])
film = V.mesh_obj("WaterFilm", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1), water_m, smooth=False)
film.location = (0.6, -0.1, 0.006); film.scale = (5.6, 1.9, 1)          # a 11 x 3.8 m sheet of water from the tank past Gojo


def front_at(t):
    """metres the red has spread from the tank's front edge (x = TX - 1) towards Gojo; stops at Infinity"""
    stop = (TX - 1.0) - (GX + INF_R) + 0.4
    return lerp(0.9, stop, sm((t - CREEP0) / (CREEP1 - CREEP0)) ** 0.9)


for t in range(END + 1):
    FRONT.outputs[0].default_value = front_at(t); FRONT.outputs[0].keyframe_insert("default_value", frame=t)
    ERASE.outputs[0].default_value = sm((t - PHIT) / 10) if t >= PHIT else 0.0; ERASE.outputs[0].keyframe_insert("default_value", frame=t)

# ---------------------------------------------------------------- red ice: spikes that grow (and are erased by Hollow Purple)
ice = bpy.data.materials.new("RedIce"); ice.use_nodes = True
ib = ice.node_tree.nodes["Principled BSDF"]
ib.inputs["Base Color"].default_value = (0.75, 0.02, 0.03, 1); ib.inputs["Roughness"].default_value = 0.12
ib.inputs["Transmission Weight"].default_value = 0.55; ib.inputs["IOR"].default_value = 1.31
ib.inputs["Coat Weight"].default_value = 0.6
ib.inputs["Emission Color"].default_value = (1.0, 0.06, 0.04, 1); ib.inputs["Emission Strength"].default_value = 0.6


def spike_mesh(name):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=1.0, radius2=0.0, depth=1.0, matrix=__import__("mathutils").Matrix.Translation((0, 0, 0.5)))
    bm.to_mesh(me); bm.free(); me.materials.append(ice); return me


SPIKE = spike_mesh("Spike")
SPIKES = []       # (object, birth, grow frames, final scale, base point, tip direction, erased at)


def add_spike(base, direction, length, width, birth, grow, erase_at=None):
    o = bpy.data.objects.new(f"Ice{len(SPIKES)}", SPIKE); S.collection.objects.link(o)
    o.location = base; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = direction.normalized().to_track_quat("Z", "Y")
    SPIKES.append([o, birth, grow, (width, width, length), Vector(base), direction.normalized(), erase_at])
    return o


# 1) the creep: spikes born where the front passes, along the water, a low wedge towards Gojo
x_start, x_stop = TX - 1.0, GX + INF_R
for k in range(110):
    x = rng.uniform(x_stop + 0.05, x_start + 0.3)
    y = rng.uniform(-0.9, 0.9) * (0.4 + 0.6 * (x - x_stop) / (x_start - x_stop)) + 0.15
    dist = (x_start - x)
    birth = next((t for t in range(CREEP0, END) if front_at(t) - 0.4 >= dist), CREEP1)
    if Vector((x - GX, y, 0)).length < INF_R + 0.08: continue
    L_ = rng.uniform(0.12, 0.42) * (0.6 + 0.4 * (x - x_stop) / (x_start - x_stop) + 0.4)
    add_spike(Vector((x, y, 0)), Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.3, 0.3), 1)), L_, rng.uniform(0.04, 0.09), birth, rng.randint(5, 9))
# the front stops on Infinity: a ring of spikes leaning at him, tips just short of the shell
STOP_RING = []
for k in range(14):
    a = PI * (-0.42 + 0.84 * k / 13)                         # the side facing the tank (+X), spread round his feet
    dvec = Vector((math.cos(a), math.sin(a), 0))
    base = Vector((GX, 0, 0)) + dvec * (INF_R + 0.32)
    tip_target = Vector((GX, 0, 0)) + dvec * (INF_R + 0.05) + Vector((0, 0, rng.uniform(0.15, 0.4)))
    dir_ = tip_target - base
    o = add_spike(base, dir_, dir_.length, rng.uniform(0.05, 0.08), STOP0 - 6 + k % 4, 8)
    STOP_RING.append(o)
# 2) the eruption out of the tank (runaway freeze after Red's heat): big spikes bursting out, some reaching for Gojo
ERUPT = []
for k in range(46):
    a = rng.uniform(-PI, PI); el = rng.uniform(0.05, 1.2)
    dvec = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el) * 0.7, math.sin(el)))
    if dvec.x < -0.2: dvec.x *= 0.4
    base = Vector((TX - 0.7 + rng.uniform(-0.3, 0.6), 0.9 + rng.uniform(-0.8, 0.5), rng.uniform(0.1, 1.8)))
    add_spike(base, dvec, rng.uniform(0.8, 2.3), rng.uniform(0.12, 0.26), ERUPT0 + rng.randint(0, 14), rng.randint(5, 10))
for k in range(5):                                           # the long ones that reach Infinity and stop on it
    dz = (-0.15, 0.1, 0.35, 0.55, 0.0)[k]; dy = (-0.25, 0.2, -0.05, 0.12, 0.35)[k]
    dn_ = Vector((1, dy, dz)).normalized(); target = shell_pt(ERUPT0 + 20, dn_) + dn_ * 0.1
    base = Vector((TX - 1.05, 0.9 + dy * 1.5 - 0.6, 0.6 + 0.3 * k))
    add_spike(base, target - base, (target - base).length, 0.11, ERUPT0 + 8 + 2 * k, 9)
# 3) the rain feeds the mass: more spikes, a red forest between the tank and Infinity
for k in range(70):
    x = rng.uniform(GX + INF_R + 0.25, TX - 0.6); y = rng.uniform(-1.0, 1.2)
    if Vector((x - GX, y, 0)).length < INF_R + 0.35: continue
    near = 1 - (x - GX) / (TX - GX)
    add_spike(Vector((x, y, 0)), Vector((rng.uniform(-0.6, 0.6) - 0.3 * near, rng.uniform(-0.3, 0.3), 1)), rng.uniform(0.4, 1.4) * (1.2 - near * 0.5),
              rng.uniform(0.07, 0.16), GROW0 + int((x - GX) / (TX - GX) * 0 + rng.randint(0, GROW1 - GROW0 - 20)), rng.randint(8, 14))

# every spike in front of Gojo is erased when Hollow Purple sweeps past (the purple front moves along +X)
P_SPEED = 0.55                                             # m per frame after it leaves his hand


def purple_x(t):
    return HAND[LAUNCH].x + (P_SPEED * (t - LAUNCH)) ** 1.0 if t >= LAUNCH else -99


for sp in SPIKES:
    o, birth, grow, sc, base, dvec, _ = sp
    tip = base + dvec * sc[2]
    x_hit = min(base.x, tip.x)
    sp[6] = next((t for t in range(LAUNCH, END + 1) if purple_x(t) >= x_hit - 0.4), END + 1)
    for t in range(END + 1):
        g = sm((t - birth) / grow) if t >= birth else 0.0
        g *= 1.0 + 0.12 * math.exp(-max(0, t - birth - grow) / 3) * (t >= birth + grow)        # a little overshoot as it snaps
        if t >= sp[6]: g = 0.0
        o.scale = (max(1e-4, sc[0] * g), max(1e-4, sc[1] * g), max(1e-4, sc[2] * g)); o.hide_render = g < 1e-3
        o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)
    K.constant(o)

# the tank is erased too (Hollow Purple), the frost lid with it
for nm in ("Tank", "TankFrost", "Cooler0"):
    o = bpy.data.objects[nm]
    for t in (0, PHIT + 2, PHIT + 3):
        o.hide_render = t >= PHIT + 3; o.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- water: sprinkler rain, and the drops that stop on Infinity
drop_m = bpy.data.materials.new("Drop"); drop_m.use_nodes = True
dn = drop_m.node_tree; db = dn.nodes["Principled BSDF"]
oi = dn.nodes.new("ShaderNodeObjectInfo")
mx = dn.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
mx.inputs["A"].default_value = (0.75, 0.85, 0.95, 1); mx.inputs["B"].default_value = (0.8, 0.02, 0.03, 1)
sx = dn.nodes.new("ShaderNodeSeparateColor"); dn.links.new(oi.outputs["Color"], sx.inputs[0])   # object colour R = how red the drop is
dn.links.new(sx.outputs[0], mx.inputs["Factor"]); dn.links.new(mx.outputs["Result"], db.inputs["Base Color"])
db.inputs["Roughness"].default_value = 0.05; db.inputs["Transmission Weight"].default_value = 0.8; db.inputs["IOR"].default_value = 1.33
db.inputs["Emission Color"].default_value = (1.0, 0.05, 0.03, 1)
emm = dn.nodes.new("ShaderNodeMath"); emm.operation = "MULTIPLY"; emm.inputs[1].default_value = 0.7
dn.links.new(sx.outputs[0], emm.inputs[0]); dn.links.new(emm.outputs[0], db.inputs["Emission Strength"])
DROP = bpy.data.meshes.new("DropMesh"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0); bm.to_mesh(DROP); bm.free()
for p in DROP.polygons: p.use_smooth = True
DROP.materials.append(drop_m)
TOP = 4.1


def fib(n):
    """n directions spread over the upper part of a sphere (and a little below the equator)"""
    out = []
    for i in range(n):
        z = 1 - 1.15 * (i + 0.5) / n
        r = math.sqrt(max(0.0, 1 - z * z)); a = i * PI * (3 - math.sqrt(5))
        out.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    return out


SHELL = []        # (object, direction, lands at, red from)
for i, dvec in enumerate(d_ for d_ in fib(360) if d_.y > -0.6):     # an open window towards the camera (-Y): no drops in front of his face
    land = DOME0 + int((i * 7919) % (DOME1 - DOME0))
    # red spreads up from the bottom on the tank side first
    k = (1 - dvec.z) * 0.6 + (1 - dvec.x) * 0.25
    red_at = CONV0 + int((1 - clamp(k / 1.2)) * (CONV1 - CONV0) * 0.9) + rng.randint(0, 6)
    o = bpy.data.objects.new(f"Shell{i}", DROP); S.collection.objects.link(o)
    SHELL.append((o, dvec, land, red_at))


def erased_shell(dvec, t):
    """the drops on Hollow Purple's line (in front of his hand, tank side) are erased with it"""
    return t >= LAUNCH and dvec.x > 0.55 and abs(dvec.z - 0.05) < 0.45 and abs(dvec.y) < 0.55


for o, dvec, land, red_at in SHELL:
    fall0 = land - 16
    for t in range(END + 1):
        p_shell = drop_pos(t, dvec)
        if t < fall0: p = Vector((p_shell.x, p_shell.y, TOP + 3)); s = 1e-4
        elif t < land:
            u = (t - fall0) / 16; p = Vector((p_shell.x, p_shell.y, lerp(TOP, p_shell.z, u * u))); s = 0.01
        else:
            wob = 0.004 * math.sin(t * 0.3 + dvec.x * 9)
            p = p_shell + dvec * wob; s = 0.015 + 0.003 * math.sin(t * 0.2 + dvec.y * 7)
        if erased_shell(dvec, t): s = 1e-4
        o.location = p; o.scale = (s, s, s * (1.8 if fall0 <= t < land else 1.0))
        o.color = (sm((t - red_at) / 8), 0, 0, 1)
        o.hide_render = s < 1e-3
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("color", frame=t)
        o.keyframe_insert("hide_render", frame=t)

RAIN = []
for i in range(130):
    x = rng.uniform(-4.5, 5.0); y = rng.uniform(-1.6, 2.6); ph = rng.uniform(0, 1); spd = rng.uniform(0.17, 0.23)
    if abs(x - GX) < INF_R + 0.15 and abs(y) < INF_R + 0.15: x += 1.6 * (1 if x >= GX else -1)
    o = bpy.data.objects.new(f"Rain{i}", DROP); S.collection.objects.link(o); RAIN.append(o)
    for t in range(END + 1):
        on = SPRINK <= t < RAIN_OFF + 30
        z = TOP - ((t - SPRINK) * spd + ph * TOP) % TOP if on else -5
        if t >= RAIN_OFF and z > TOP - (t - RAIN_OFF) * spd * 1.0: z = -5           # the last drops fall out after the stop
        o.location = (x, y, z); s = 0.005 if on and z > 0 else 1e-4
        o.scale = (s, s, s * 9); o.color = (0.0, 0, 0, 1); o.hide_render = s < 1e-3
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)
    o.keyframe_insert("color", frame=0)
    K.constant(o)                       # wraps from floor to ceiling: no blending, no streak across the room

# ---------------------------------------------------------------- Infinity ripples (where the ice stops, where drops land)
rings = []
for k in range(3):
    m, s_ = V.emit_mat(f"Ripple{k}", (0.7, 0.86, 1.0), transparent_edges=True)
    o = V.mesh_obj(f"Ripple{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=1.0, radius2=1.0, depth=0.012), m)
    rings.append((o, s_))
RIPS = [(STOP0, STOP0 + 34, Vector((1, 0, -0.62)).normalized()), (ERUPT0 + 18, ERUPT0 + 44, Vector((1, 0.05, 0.25)).normalized()),
        (CONV0 + 6, CONV1, Vector((0.8, -0.2, -0.3)).normalized())]
for t in range(END + 1):
    ev = next(((a, b, d) for a, b, d in RIPS if a <= t < b + 4), None)
    for k, (o, s_) in enumerate(rings):
        if ev:
            a, b, dv = ev; ph = ((t - a) / 11 + k / 3) % 1; fade = 1 - sm((t - b) / 4)
            o.location = shell_pt(t, dv); o.rotation_euler = dv.to_track_quat("Z", "Y").to_euler(); r = 0.08 + 0.4 * ph
            o.scale = (r, r, 1); s_.default_value = 2.4 * (1 - ph) * fade; o.hide_render = False
        else:
            o.scale = (1e-4,) * 3; s_.default_value = 0; o.hide_render = True
        o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_euler", frame=t); o.keyframe_insert("scale", frame=t)
        o.keyframe_insert("hide_render", frame=t); s_.keyframe_insert("default_value", frame=t)

# ---------------------------------------------------------------- Red and Hollow Purple (born at his hand)
red = V.Orb("Red", RED, light_w=250)
purple = V.Orb("Purple", PURPLE, plasma=True, light_w=900, core_strength=10)
hp_blue = V.Orb("HPBlue", BLUE, light_w=200)
hp_red = V.Orb("HPRed", RED, light_w=200)
TANK_HIT = Vector((TX - 1.0, 0.6, 1.2))
ORBS = {}
for t in range(END + 1):
    if t < RORB: p, r = HAND[t], 0.0
    elif t <= RREL: p, r = HAND[t], 0.04 + 0.07 * sm((t - RORB) / 14)
    elif t < RHIT: p, r = HAND[RREL].lerp(TANK_HIT, (t - RREL) / (RHIT - RREL)), 0.11
    else: p, r = TANK_HIT, 0.11 * (1 - sm((t - RHIT) / 3))
    red.key(t, p, r, 1.4); ORBS.setdefault("red", {})[t] = (p.copy(), r)
    P = HAND[t]
    for orb, t0, side in ((hp_blue, HP_BLUE, 1), (hp_red, HP_RED, -1)):
        grow = sm((t - t0) / 10); s_ = sm((t - HP_SPIRAL) / (HP_MERGE - HP_SPIRAL))
        rr = 0.4 * (1 - s_) ** 1.2; a = (0 if side > 0 else PI) + s_ * 4.5 * PI
        off = Vector((0, 0, 1)) * (rr * math.cos(a)) + Vector((0, -1, 0)) * (0.05 * (1 - s_) + rr * math.sin(a) * 0.5)
        rad = 0.065 * grow * (1 - sm((t - HP_MERGE + 2) / 3)) * (t < LAUNCH)
        orb.key(t, P + off, rad, 1.0 + 0.6 * s_); ORBS.setdefault("hp%d" % side, {})[t] = ((P + off).copy(), rad)
    if t < LAUNCH:
        rad = (0.05 + 0.17 * sm((t - HP_MERGE) / (SHOOT_P - HP_MERGE))) * (t >= HP_MERGE)
        pos = P.copy(); g = 1.0 + 2.5 * math.exp(-max(0, t - HP_MERGE) / 3) * (t >= HP_MERGE)
    else:
        pos = Vector((purple_x(t), HAND[LAUNCH].y, HAND[LAUNCH].z)); rad = min(0.9, 0.22 + 0.06 * (t - LAUNCH)); g = 1.6
        if pos.x > TX + 9: rad = 0.0
    purple.key(t, pos, rad, g); ORBS.setdefault("purple", {})[t] = (pos.copy(), rad)


def burst(name, color, at, t0, size, energy, dur=14):
    m, s_ = V.emit_mat(name, color, transparent_edges=True)
    o = V.mesh_obj(name, V.sphere(1.0, 32), m)
    ld = bpy.data.lights.new(name + "L", "POINT"); ld.color = color; ld.shadow_soft_size = 0.6
    lo = bpy.data.objects.new(name + "L", ld); S.collection.objects.link(lo); lo.location = at + Vector((0, -0.7, 0.2))
    o.location = at
    for t in range(END + 1):
        k = t - t0
        o.scale = ((0.15 + size * sm(k / (dur * 0.8))) if k >= 0 else 1e-4,) * 3; s_.default_value = 1.4 * (1 - sm(k / dur)) if k >= 0 else 0
        o.hide_render = not (0 <= k < dur + 2); ld.energy = energy * math.exp(-k / 3.5) if k >= 0 else 0
        o.keyframe_insert("scale", frame=t); s_.keyframe_insert("default_value", frame=t); o.keyframe_insert("hide_render", frame=t); ld.keyframe_insert("energy", frame=t)


burst("RedBurst", (1.0, 0.25, 0.1), TANK_HIT, RHIT, 1.4, 2500, 16)
burst("PurpleBurst", (0.75, 0.4, 1.0), Vector((TX - 0.5, 0.6, 1.2)), LAUNCH + int((TX - 0.5 - HAND[LAUNCH].x) / P_SPEED), 2.2, 9000, 18)
tm, trail_s = V.emit_mat("Trail", PURPLE, transparent_edges=True)
trail = V.mesh_obj("Trail", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=1, radius2=1, depth=2), tm)
P_L = HAND[LAUNCH]
for t in range(END + 1):
    if LAUNCH <= t < LAUNCH + 40:
        pos = ORBS["purple"][t][0]; tail = P_L + Vector((0.15, 0, 0))
        ln = max(0.01, (pos - tail).length); k = sm((t - LAUNCH - 14) / 22); thin = 0.3 * (1 - k) + 1e-4
        trail.location = (tail + pos) / 2; trail.rotation_euler = (pos - tail).to_track_quat("Z", "Y").to_euler(); trail.scale = (thin, thin, ln / 2)
        trail_s.default_value = 3.0 * (1 - k)
    else:
        trail.scale = (1e-4,) * 3; trail_s.default_value = 0
    trail.keyframe_insert("location", frame=t); trail.keyframe_insert("scale", frame=t); trail.keyframe_insert("rotation_euler", frame=t)
    trail_s.keyframe_insert("default_value", frame=t)

# ---------------------------------------------------------------- camera (always from the front, y < 0)
SHOTS = [  # (first frame, kind, lens, subjects to keep framed)
    (0,            "coldopen", 30, ""),
    (G_IN0 + 10,   "gin", 26, "G"),
    (LINE1 - 6,    "face", 34, "G"),
    (LINE1 + 40,   "creep", 24, "G"),
    (STOP0 - 4,    "feet", 30, ""),
    (LINE2 - 4,    "smirk", 32, "G"),
    (RED0 - 4,     "redhand", 30, "G"),
    (SHOOT_R - 2,  "redfire", 22, "G"),
    (ERUPT0 + 6,   "erupt", 20, ""),
    (ERUPT0 + 30,  "reach", 30, "G"),
    (SPRINK - 4,   "rain", 22, "G"),
    (DOME0 + 50,   "shell", 30, "G"),
    (GROW0 + 70,   "forest", 22, "G"),
    (CONV0 - 4,    "convert", 30, "G"),
    (HP0 - 2,      "hpface", 30, "G"),
    (HP_SPIRAL,    "hphand", 34, ""),
    (SHOOT_P - 4,  "hpfire", 20, "G"),
    (PHIT + 12,    "after", 24, "G"),
    (LOOK0 - 4,    "look", 32, "G"),
    (BLIND - 6,    "blind", 30, "G"),
    (GWALK0 - 8,   "final", 24, "G"),
]
HEADS = {"G": lambda t: GH[t] + Vector((0, 0, 0.06))}


def gpts(k): return [GH[k] + Vector((0, 0, 0.14)), GH[k] - Vector((0, 0, 0.8))]


def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]; g = GH[t]; gx = GX_(t)
    if kind == "coldopen":                                   # low over the floor: red ice racing through the water
        f = Vector((TX - 1.0 - front_at(t) + 0.4, 0.15, 0.12))
        return f + Vector((0.75 - 0.2 * u, -1.2, 0.3)), f + Vector((-0.45, 0, -0.02))
    if kind == "gin": return Vector((gx + 1.3, -2.6 + 0.1 * u, 1.4)), Vector((gx + 0.5, 0, 1.15))
    if kind == "face": return g + Vector((0.85, -1.25 + 0.1 * u, -0.15)), g + Vector((0.15, 0, -0.15))
    if kind == "creep": return Vector((GX + 2.4 - 0.4 * u, -2.6, 0.9)), Vector((GX + 0.9, 0.2, 0.6))
    if kind == "feet": c = Vector((GX + 0.55, 0, 0.2)); return c + Vector((0.55 - 0.1 * u, -1.25 + 0.1 * u, 0.35)), c
    if kind == "smirk": return g + Vector((0.95 - 0.5 * u, -1.35 + 0.25 * u, -0.1)), g + Vector((0.1, 0, -0.1))
    if kind == "redhand": h = HAND[t]; c = h.lerp(g, 0.5); return c + Vector((0.55, -1.7 + 0.2 * u, -0.05)), c
    if kind == "redfire": return fk.fit(fk.pool(t, lambda k: gpts(k) + [TANK_HIT], END, 9), lens, 0.45 - 0.1 * u, 0.2, dmin=2.4)
    if kind == "erupt": return Vector((TX - 1.0 - 0.6 * u, -4.6 + 0.4 * u, 1.5)), Vector((TX - 0.6, 0.6, 1.3))
    if kind == "reach": c = (g + Vector((GX + INF_R + 0.1, 0, 1.25))) / 2; return c + Vector((1.4 - 0.6 * u, -1.9 + 0.3 * u, 0.1 - 0.2 * u)), c + Vector((0.2, 0, -0.1))
    if kind == "rain": return Vector((gx + 1.2, -4.4 + 0.3 * u, 2.2)), Vector((gx + 1.2, 0.3, 1.3))
    if kind == "shell": return g + Vector((-0.9 + 0.3 * u, -2.6 + 0.2 * u, -0.25)), g + Vector((0.05, 0, -0.55))
    if kind == "forest": return Vector((gx + 3.4 - 0.4 * u, -3.4, 1.0)), Vector((gx + 0.4, 0.2, 1.0))
    if kind == "convert": return g + Vector((1.2 - 0.3 * u, -2.6 + 0.3 * u, -0.5)), g + Vector((0.2, 0, -0.65))
    if kind == "hpface": return g + Vector((0.95, -1.4 + 0.15 * u, -0.2)), g + Vector((0.2, 0, -0.2))
    if kind == "hphand": h = HAND[t]; c = h.lerp(g, 0.4); return c + Vector((0.5, -1.6 + 0.15 * u, 0.05)), c
    if kind == "hpfire": return fk.fit(fk.pool(t, lambda k: gpts(k) + [Vector((TX - 0.6, 0.6, 1.2))], END, 9), lens, 0.4 - 0.1 * u, 0.3, dmin=2.6)
    if kind == "after": return Vector((gx + 2.2 - 0.6 * u, -3.0 + 0.5 * u, 1.4)), Vector((gx + 0.6, 0, 1.1))
    if kind == "look": return g + Vector((0.8 - 0.2 * u, -1.3, -0.1)), g + Vector((0.1, 0, -0.2))
    if kind == "blind": return g + Vector((-0.75 + 0.15 * u, -1.35 + 0.2 * u, -0.12)), g + Vector((-0.05, 0, -0.18))
    if kind == "final": return Vector((gx + 0.2 + 0.4 * u, -3.2 + 0.3 * u, 1.45)), Vector((gx + 0.1, 0, 1.05))
    return loc, look


cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
avoid = lambda t: [(GT["Hips"][t], 0.55), (GH[t], 0.4)]
keep = lambda i, t: [HEADS[c](t) for c in SHOTS[i][3]]
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=keep)
for f in fixes: print("autocam", f)
cam = K.camera(cam_shots, END, override=ov, shakes=((STOP0, 0.01, 3), (RHIT, 0.05, 5), (ERUPT0 + 8, 0.03, 6), (CONV0 + 10, 0.01, 4),
                                                  (LAUNCH + 4, 0.06, 7)))

# ---------------------------------------------------------------- sound cues (for gojo_vs_009_sfx.py)
os.makedirs(OUT, exist_ok=True)
json.dump({"end": END, "fps": 30, "steps_in": [G_IN0, G_IN1], "steps_out": [GWALK0, END],
           "creep": [CREEP0, CREEP1], "stop": STOP0, "red": [RORB, SHOOT_R, RHIT], "erupt": [ERUPT0, ERUPT1],
           "sprink": [SPRINK, RAIN_OFF], "dome": [DOME0, DOME1], "grow": [GROW0, GROW1], "conv": [CONV0, CONV1],
           "hp": [HP_BLUE, HP_RED, HP_SPIRAL, HP_MERGE, SHOOT_P, LAUNCH], "erase": [s[6] for s in SPIKES if s[6] <= END],
           "spikes": sorted(s[1] for s in SPIKES), "cuts": [s[0] for s in SHOTS],
           "lines": [{"file": "gojo1.wav", "frame": LINE1}, {"file": "gojo2.wav", "frame": LINE2},
                     {"file": "gojo3.wav", "frame": LINE3}, {"file": "gojo4.wav", "frame": LINE4}]},
          open(os.path.join(OUT, "beats.json"), "w"), indent=1)


# ---------------------------------------------------------------- check: every glitch we can measure, before rendering
def check():
    bad = []
    S.render.resolution_x, S.render.resolution_y = 720, 1280
    body = {k: GT[k] for k in ("Head", "Spine2", "Hips", "LeftHand", "RightHand", "LeftFoot", "RightFoot")}
    # 1) Infinity: no ice tip and no drop ever touches him
    worst = 9
    for o, birth, grow, sc, base, dvec, er in SPIKES:
        tip = base + dvec * sc[2] * 1.12
        for t in range(birth, min(er, END + 1), 3):
            for k, tr in body.items():
                d = (tip - tr[t]).length; worst = min(worst, d)
                if d < 0.2: bad.append(f"ice {o.name} touches Gojo's {k} @{t} ({d:.2f} m)"); break
    print(f"  closest ice tip to Gojo: {worst:.2f} m")
    worst = 9
    for o, dvec, land, red_at in SHELL:
        for t in range(land, END + 1, 4):
            p = drop_pos(t, dvec)
            for k, tr in body.items():
                d = (p - tr[t]).length; worst = min(worst, d)
                if d < 0.12: bad.append(f"drop {o.name} touches Gojo's {k} @{t} ({d:.2f} m)"); break
    print(f"  closest shell drop to Gojo: {worst:.2f} m")
    # 2) the orbs come out of his hand
    for nm, f0, f1 in (("red", RORB, RREL + 1), ("hp1", HP_BLUE, HP_SPIRAL), ("purple", HP_MERGE, LAUNCH)):
        for t in range(f0, f1):
            p, r = ORBS[nm][t]
            if r > 0.005 and (p - HAND[t]).length > 0.45: bad.append(f"{nm} not at his hand @{t} ({(p - HAND[t]).length:.2f})")
    print(f"  red reaches the tank: {(ORBS['red'][RHIT][0] - TANK_HIT).length:.2f} m")
    # 3) Gojo: no teleports, feet on the floor
    bad += fk.teleports({"Gojo": GT["Hips"]}, END)
    bad += fk.feet("Gojo", GT["LeftFoot"], GT["RightFoot"], range(END + 1))
    # 4) framing, camera inside him or under the floor, still stretches
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], HEADS, END)
    bad += fk.camera_inside(S, cam, avoid, END)
    tracks = {k: GT[k] for k in TRACK}
    tracks["front"] = {t: Vector((front_at(t), 0, 0)) for t in range(END + 1)}
    tracks["rain"] = {t: Vector((0, 0, (t - SPRINK) * 0.2 if SPRINK <= t < RAIN_OFF else 0)) for t in range(END + 1)}
    bad += fk.still(S, cam, tracks, END)
    fk.report(bad)


if MODE == "check": check()
else:
    K.render(MODE, OUT, "g009", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

"""Goku vs SCP-457 (vertical Short, ~33 s). A man made of fire walks through the snow on a moonlit mountain.
Goku drops in and punches it, but every hit only makes it bigger. His Kamehameha feeds it until it splits
in two... and the two halves turn on each other. Goku punches the mountain: an avalanche buries them both.
One tiny flame pokes out of the snow. Goku crouches down and blows it out like a birthday candle.

  ~/blendervenv/bin/python goku_vs_457.py -- preview|final OUT ANIME_MODELS [frames | a-b]
  ANIME_MODELS holds goku/scene.gltf (python3 get_models.py ~/anime_models).
"""
import bpy, bmesh, sys, os, math, random, zlib
from mathutils import Vector, Matrix, Quaternion, noise
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vslib as K
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
rng = random.Random(457)

# ---------------------------------------------------------------- timing (30 fps): a beat every second or two
LAND = 60                         # Goku drops in front of it
LUNGE, PUNCH1 = 90, 100           # it lunges; his punch goes straight through it
HOOK = 124                        # it hits back: Goku is knocked across the snow
DASH, FLURRY0, FLURRY1 = 160, 176, 236     # he dashes back in: a flurry of punches, each one makes it bigger
JUMPB, LANDB = 236, 262           # it roars; Goku flips back
KCHARGE, FIRE, BEAM1 = 262, 318, 372      # Kamehameha: it drinks the beam and swells
SPLIT = 398                       # it splits in two
FIGHT0, LOOKUP, BURY = 418, 612, 652      # the two halves fight each other; they look up; buried
JUMPU, PUNCHM = 548, 592          # Goku leaps up the mountain and punches it
GLAND = 700                       # Goku lands back down
SPARK0, WALK0, CROUCH, BLOW, OUTF = 744, 772, 812, 846, 866     # the tiny flame; he walks over, crouches, blows
STAND, NOD, LEAVE, END = 884, 900, 930, 990
FIRE_C = (1.0, 0.42, 0.06)
BEAM_C = (0.45, 0.8, 1.0)
S.render.fps = 30; S.frame_start, S.frame_end = 0, END
A = K.clips()
Y457 = -0.35                      # where SCP-457 stands to fight
GY = 0.6                          # Goku's spot
GYB = 3.4                         # Goku's spot after the back flip
SLOPE0, SLOPE_K = -10.0, 0.6      # the mountain rises past y = -10


def ground_z(y):
    return 0.0 if y > SLOPE0 else (SLOPE0 - y) * SLOPE_K


# ---------------------------------------------------------------- fire material: flowing noise, holes that rise like flames
def fire_mat(name, strength=7.0):
    m, nt, out = V.nodes_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); mp.inputs["Scale"].default_value = (4.0, 4.0, 1.6)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 6
    nz.inputs["Distortion"].default_value = 0.4
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); el = ramp.color_ramp.elements
    el[0].position = 0.38; el[0].color = (0.1, 0.003, 0.0, 1); el[1].position = 0.8; el[1].color = (1.0, 0.38, 0.03, 1)
    mid = el.new(0.56); mid.color = (0.75, 0.06, 0.0, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(ramp.outputs[0], em.inputs["Color"])
    em.inputs["Strength"].default_value = strength
    cut = nt.nodes.new("ShaderNodeMath"); cut.operation = "SUBTRACT"; cut.inputs[1].default_value = 0.45
    nt.links.new(nz.outputs["Fac"], cut.inputs[0])
    k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 9; k.use_clamp = True
    nt.links.new(cut.outputs[0], k.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(k.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    for t in range(END + 1):                         # the noise flows upwards
        nz.inputs["W"].default_value = t * 0.09; mp.inputs["Location"].default_value = (0, 0, -t * 0.05)
        nz.inputs["W"].keyframe_insert("default_value", frame=t); mp.inputs["Location"].keyframe_insert("default_value", frame=t)
    return m, em.inputs["Strength"]


def fire_aura(name):
    """A volume of glowing heat haze with flame tongues rising through it (from Goku's aura in goku_vs_682)."""
    am, ant, aout = V.nodes_mat(name)
    tc = ant.nodes.new("ShaderNodeTexCoord"); gr = ant.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    ant.links.new(tc.outputs["Object"], gr.inputs["Vector"])
    mp = ant.nodes.new("ShaderNodeMapping"); ant.links.new(tc.outputs["Object"], mp.inputs["Vector"]); mp.inputs["Scale"].default_value = (3.0, 3.0, 0.7)
    nz = ant.nodes.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 3.4; nz.inputs["Detail"].default_value = 4
    ant.links.new(mp.outputs[0], nz.inputs["Vector"])
    pw = ant.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.4; ant.links.new(gr.outputs["Fac"], pw.inputs[0])
    ml = ant.nodes.new("ShaderNodeMath"); ml.operation = "MULTIPLY"; ant.links.new(pw.outputs[0], ml.inputs[0]); ant.links.new(nz.outputs["Fac"], ml.inputs[1])
    th = ant.nodes.new("ShaderNodeMath"); th.operation = "SUBTRACT"; th.inputs[1].default_value = 0.17; th.use_clamp = True; ant.links.new(ml.outputs[0], th.inputs[0])
    gk = ant.nodes.new("ShaderNodeMath"); gk.operation = "MULTIPLY"; ant.links.new(th.outputs[0], gk.inputs[0])
    vol = ant.nodes.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = 0.0; vol.inputs["Emission Color"].default_value = (1.0, 0.28, 0.02, 1)
    ant.links.new(gk.outputs[0], vol.inputs["Emission Strength"]); ant.links.new(vol.outputs[0], aout.inputs["Volume"])
    o = V.mesh_obj(name, V.sphere(1.0, 32), am)
    for t in range(END + 1):
        nz.inputs["W"].default_value = t * 0.12; mp.inputs["Location"].default_value = (0, 0, -t * 0.06)
        nz.inputs["W"].keyframe_insert("default_value", frame=t); mp.inputs["Location"].keyframe_insert("default_value", frame=t)
    return o, gk.inputs[1]


FIRE_M, FIRE_S = fire_mat("Fire457")
TONGUE_M, TONGUE_S = V.emit_mat("Tongue", (1.0, 0.32, 0.04), transparent_edges=True)


def tongue_build(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=1.0, radius2=0.0, depth=2.6, matrix=Matrix.Translation((0, 0, 1.3)))


# ---------------------------------------------------------------- SCP-457: two fire bodies (the second one only exists after the split)
def hits(t, times, tau=5.0):
    return sum(math.exp(-(t - h) / tau) for h in times if t >= h)


PUNCHES = [PUNCH1] + list(range(FLURRY0 + 6, FLURRY1 - 4, 7))        # every hit Goku lands
TWIN_HITS = list(range(FIGHT0 + 14, LOOKUP - 4, 15))                    # the two halves trading blows


def size457(t):
    """how big SCP-457 is (1 = a man)"""
    s = 1.0 + 0.22 * sm((t - PUNCH1) / 6) + 0.45 * sm((t - FLURRY0) / (FLURRY1 - FLURRY0)) + 0.9 * sm((t - FIRE - 6) / (BEAM1 - FIRE))
    s += 0.06 * hits(t, PUNCHES, 4)
    if t >= SPLIT: s = 1.55 + 1.0 * math.exp(-(t - SPLIT) / 4)
    return s


TW_A = [(L.clip(A["Walk_Loop"], 0, loop=True, speed=1.25), lambda t: 1),
        (L.clip(A["Sprint_Loop"], LUNGE - 4, loop=True), lambda t: env(t, LUNGE - 4, LUNGE, LUNGE + 6, LUNGE + 10)),
        (L.clip(A["Zombie_Idle_Loop"], 0, loop=True), lambda t: env(t, LUNGE + 6, LUNGE + 10)),
        (L.clip(A["Melee_Hook"], HOOK - 9, speed=1.3), lambda t: env(t, HOOK - 12, HOOK - 8, HOOK + 8, HOOK + 16)),
        (L.clip(A["Hit_Chest"], FLURRY0, loop=True, speed=2.2), lambda t: env(t, FLURRY0 + 4, FLURRY0 + 8, FLURRY1 - 6, FLURRY1)),
        (L.hold(A["Spell_Simple_Enter"], 14), lambda t: env(t, JUMPB - 2, JUMPB + 6, SPLIT, SPLIT + 6))]
def tremble(base, a, b, amt):
    def fn(t):
        p = L.pose_at(base, t)
        k = amt * env(t, a, a + 6, b - 6, b)
        if k <= 0: return p
        return {**p, "spine_03": (p["spine_03"][0], p["spine_03"][1] @ Quaternion((0, 1, 0), k * math.sin(t * 2.9)), p["spine_03"][2]),
                "Head": (p["Head"][0], p["Head"][1] @ Quaternion((1, 0, 0), -0.4 * k - 0.6 * k * math.sin(t * 1.7)), p["Head"][2])}
    return fn


def twin_fight(base, offset):
    """after the split: alternating hooks and crosses, then both look up at the avalanche"""
    lay = list(base)
    for k, h in enumerate(TWIN_HITS):
        if (k + offset) % 2: continue
        clip = A["Melee_Hook"] if (k // 2) % 2 else A["Punch_Cross"]
        lay.append((L.clip(clip, h - 9, speed=1.3), (lambda h: lambda t: env(t, h - 12, h - 8, h + 6, h + 12))(h)))
    look = lambda t: (lambda p: {**p, "neck_01": (p["neck_01"][0], p["neck_01"][1] @ Quaternion((1, 0, 0), -0.6), p["neck_01"][2]),
                                 "spine_03": (p["spine_03"][0], p["spine_03"][1] @ Quaternion((1, 0, 0), -0.25), p["spine_03"][2])})(L.clip(A["Idle_Loop"], 0, loop=True)(t))
    lay.append((look, lambda t: env(t, LOOKUP, LOOKUP + 8)))
    return lay


TW_A_FULL = TW_A + [(L.clip(A["Zombie_Idle_Loop"], 0, loop=True), lambda t: env(t, SPLIT, SPLIT + 8))]
TW_A_FULL = twin_fight(TW_A_FULL, 0)
TW_A_FULL = [(tremble(TW_A_FULL, FIRE + 4, SPLIT + 2, 0.12), lambda t: 1)]
TW_B = twin_fight([(L.clip(A["Zombie_Idle_Loop"], 7, loop=True), lambda t: 1)], 1)

GAP = 0.85                                         # each half's distance from the middle while they fight
def path_a(t):
    P = math.pi                                     # it faces +Y, towards Goku
    if t < LUNGE: return 0, -5.6 + (Y457 - 0.9 + 5.6) * (t / LUNGE), 0, P
    if t < LUNGE + 8: return 0, Y457 - 0.9 + 0.9 * sm((t - LUNGE) / 8), 0, P
    if t < FLURRY0: return 0, Y457, 0, P
    if t < SPLIT: return 0, Y457 - 0.3 * sm((t - FLURRY0) / (FLURRY1 - FLURRY0)), 0, P
    u = sm((t - SPLIT) / 14)
    sway = 0.12 * math.sin((t - FIGHT0) * 0.21) * (t > FIGHT0)
    return -GAP * u + sway, Y457 - 0.3, 0, math.pi + (K.face(1, 0) - math.pi) * u


def path_b(t):
    u = sm((t - SPLIT) / 14)
    sway = 0.12 * math.sin((t - FIGHT0) * 0.21 + 1.3) * (t > FIGHT0)
    return GAP * u + sway, Y457 - 0.3, 0, K.face(-1, 0)


TRACKB = ("Head", "neck_01", "spine_03", "pelvis", "hand_l", "hand_r", "lowerarm_l", "lowerarm_r", "upperarm_l", "upperarm_r", "calf_l", "calf_r")
BODIES = []
for nm, lay, path, born in (("SCP457", TW_A_FULL, path_a, 0), ("SCP457b", TW_B, path_b, SPLIT)):
    rig = K.mannequin(nm, FIRE_M)
    for o in rig.children: o.visible_shadow = False
    L.bake(rig, lay, 0, END); K.bake_path(rig, path, END)
    for t in range(END + 1):
        s = size457(t); rig.scale = (s,) * 3; rig.keyframe_insert("scale", frame=t)
        vis = born <= t < BURY
        for o in rig.children: o.hide_render = not vis; o.keyframe_insert("hide_render", frame=t)
    tr = {b: {} for b in TRACKB}
    for t in range(END + 1):
        S.frame_set(t)
        for b in TRACKB: tr[b][t] = rig.matrix_world @ rig.pose.bones[b].head
    BODIES.append((rig, tr, born))

# flame tongues licking up off the head, shoulders, arms and back; heat haze; a flickering light
for i, (rig, tr, born) in enumerate(BODIES):
    spots = [("Head", 0.07, 1.0), ("Head", 0.05, 0.8), ("neck_01", 0.09, 0.9), ("spine_03", 0.11, 1.1), ("spine_03", 0.1, 0.9),
             ("upperarm_l", 0.06, 0.7), ("upperarm_r", 0.06, 0.7), ("lowerarm_l", 0.05, 0.6), ("lowerarm_r", 0.05, 0.6),
             ("hand_l", 0.04, 0.55), ("hand_r", 0.04, 0.55), ("pelvis", 0.09, 0.8), ("calf_l", 0.05, 0.5), ("calf_r", 0.05, 0.5)]
    spots = []                                     # (the cone tongues read as crystals: the heat volume does the flames)
    tongues = []
    for j, (b, r, h) in enumerate(spots):
        o = V.mesh_obj(f"Tongue{i}_{j}", tongue_build, TONGUE_M, smooth=False)
        off = Vector((rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), rng.uniform(-0.02, 0.05)))
        tongues.append((o, b, r, h, off, rng.uniform(0, 6.28), rng.uniform(0.7, 1.3)))
    aura, aura_s = fire_aura(f"Heat{i}")
    ld = bpy.data.lights.new(f"Fire{i}", "POINT"); ld.color = FIRE_C; ld.shadow_soft_size = 0.4
    lo = bpy.data.objects.new(f"Fire{i}", ld); S.collection.objects.link(lo)
    for t in range(END + 1):
        s = size457(t); vis = born <= t < BURY
        flare = hits(t, PUNCHES, 5) + hits(t, TWIN_HITS, 5) + 2.5 * hits(t, [SPLIT], 6)
        for o, b, r, h, off, ph, sp in tongues:
            fl = 0.75 + 0.35 * math.sin(t * 0.9 * sp + ph) + 0.15 * math.sin(t * 2.3 * sp + 2 * ph)
            o.location = tr[b][t] + off * s
            o.scale = (0.8 * r * s * (0.8 + 0.2 * fl), 0.8 * r * s * (0.8 + 0.2 * fl), h * 0.15 * s * fl * (1 + 0.4 * min(flare, 1.5)))
            o.rotation_euler = (0.25 * math.sin(t * 0.5 * sp + ph), 0.25 * math.sin(t * 0.43 * sp + ph * 2), 0)
            o.hide_render = not vis
            for d in ("location", "scale", "rotation_euler", "hide_render"): o.keyframe_insert(d, frame=t)
        c = tr["spine_03"][t]
        aura.location = c + Vector((0, 0, 0.22 * s)); aura.scale = (0.5 * s, 0.5 * s, 1.3 * s); aura.hide_render = not vis
        aura_s.default_value = (2.4 + 0.5 * math.sin(t * 1.1 + i)) * (1 + 0.6 * min(flare, 2))
        lo.location = c + Vector((0, 0.35 * s, 0.25 * s))
        ld.energy = (110 * s * s * (0.85 + 0.15 * math.sin(t * 1.7 + i) + 0.1 * math.sin(t * 4.3))) * (1 + 0.8 * min(flare, 2)) * vis
        for o, d in ((aura, "location"), (aura, "scale"), (aura, "hide_render"), (lo, "location")): o.keyframe_insert(d, frame=t)
        aura_s.keyframe_insert("default_value", frame=t); ld.keyframe_insert("energy", frame=t)
for t in range(END + 1):
    FIRE_S.default_value = 1.5 * (1 + 0.5 * min(2, hits(t, PUNCHES, 5) + hits(t, TWIN_HITS, 5) + 3 * hits(t, [SPLIT], 6)))
    FIRE_S.keyframe_insert("default_value", frame=t)
    TONGUE_S.default_value = 5.0; TONGUE_S.keyframe_insert("default_value", frame=t)
TRA, TRB = BODIES[0][1], BODIES[1][1]

# ---------------------------------------------------------------- Goku
H = K.Hero(os.path.join(MODELS, "goku", "scene.gltf"), 1.75, "Goku")
for o in H.objs:
    if o.type == "MESH" and o.name.startswith("Icosphere"): o.hide_render = True
GUARD = L.hold(A["Punch_Cross"], 0)
blow = lambda t: (lambda p: {**p, "neck_01": (p["neck_01"][0], p["neck_01"][1] @ Quaternion((1, 0, 0), 0.35), p["neck_01"][2]),
                             "spine_03": (p["spine_03"][0], p["spine_03"][1] @ Quaternion((1, 0, 0), 0.3), p["spine_03"][2])})(L.clip(A["Crouch_Idle_Loop"], 0, loop=True)(t))
GB = [(L.clip(A["NinjaJump_Idle_Loop"], 0, loop=True), lambda t: 1),
      (L.clip(A["NinjaJump_Land"], LAND - 4), lambda t: env(t, LAND - 5, LAND - 3)),
      (GUARD, lambda t: env(t, LAND + 10, LAND + 18, PUNCH1 - 10, PUNCH1 - 8)),
      (L.clip(A["Punch_Cross"], PUNCH1 - 9), lambda t: env(t, PUNCH1 - 10, PUNCH1 - 8, PUNCH1 + 8, PUNCH1 + 14)),
      (L.clip(A["Hit_Head"], PUNCH1 + 8, speed=0.8), lambda t: env(t, PUNCH1 + 8, PUNCH1 + 14, HOOK - 2, HOOK)),     # shakes the burnt hand
      (L.clip(A["Hit_Knockback"], HOOK), lambda t: env(t, HOOK - 1, HOOK + 1, DASH - 6, DASH - 2)),
      (L.clip(A["Sprint_Loop"], DASH, loop=True, speed=1.3), lambda t: env(t, DASH - 4, DASH, FLURRY0 - 2, FLURRY0 + 2)),
      (L.clip(A["Punch_Jab"], FLURRY0, loop=True, speed=1.9), lambda t: env(t, FLURRY0 - 2, FLURRY0 + 2, FLURRY1 - 4, FLURRY1)),
      (L.clip(A["NinjaJump_Start"], JUMPB - 4), lambda t: env(t, JUMPB - 5, JUMPB - 3, JUMPB + 6, JUMPB + 10)),
      (L.clip(A["NinjaJump_Idle_Loop"], JUMPB + 6, loop=True), lambda t: env(t, JUMPB + 6, JUMPB + 10, LANDB - 6, LANDB - 3)),
      (L.clip(A["NinjaJump_Land"], LANDB - 4), lambda t: env(t, LANDB - 5, LANDB - 3, LANDB + 6, LANDB + 10)),
      (L.clip(A["Spell_Simple_Idle_Loop"], KCHARGE, loop=True), lambda t: env(t, LANDB + 4, LANDB + 10, FIRE - 2, FIRE)),
      (L.hold(A["Spell_Simple_Shoot"], 9), lambda t: env(t, FIRE - 2, FIRE + 1, BEAM1, BEAM1 + 8)),
      (L.clip(A["Hit_Chest"], SPLIT - 2, speed=0.7), lambda t: env(t, SPLIT - 3, SPLIT, SPLIT + 14, SPLIT + 22)),        # the blast of the split
      (L.clip(A["Idle_FoldArms_Loop"], 0, loop=True), lambda t: env(t, SPLIT + 16, SPLIT + 26, JUMPU - 8, JUMPU - 4)),
      (L.clip(A["NinjaJump_Start"], JUMPU - 4), lambda t: env(t, JUMPU - 5, JUMPU - 3, JUMPU + 6, JUMPU + 10)),
      (L.clip(A["NinjaJump_Idle_Loop"], JUMPU + 6, loop=True), lambda t: env(t, JUMPU + 6, JUMPU + 10, PUNCHM - 10, PUNCHM - 8)),
      (L.clip(A["Punch_Cross"], PUNCHM - 9), lambda t: env(t, PUNCHM - 10, PUNCHM - 8, PUNCHM + 8, PUNCHM + 14)),
      (L.clip(A["NinjaJump_Idle_Loop"], PUNCHM, loop=True), lambda t: env(t, PUNCHM + 8, PUNCHM + 14, GLAND - 6, GLAND - 3)),
      (L.clip(A["NinjaJump_Land"], GLAND - 4), lambda t: env(t, GLAND - 5, GLAND - 3, GLAND + 8, GLAND + 14)),
      (L.clip(A["Idle_Loop"], 0, loop=True), lambda t: env(t, GLAND + 8, GLAND + 14, WALK0 - 4, WALK0)),
      (L.clip(A["Walk_Loop"], WALK0, loop=True), lambda t: env(t, WALK0 - 4, WALK0, CROUCH - 8, CROUCH - 2)),
      (blow, lambda t: env(t, CROUCH - 8, CROUCH, STAND - 6, STAND)),
      (L.clip(A["Idle_Loop"], 0, loop=True), lambda t: env(t, STAND - 6, STAND)),
      (L.clip(A["Yes"], NOD), lambda t: env(t, NOD - 2, NOD + 2, LEAVE - 8, LEAVE - 2)),
      (L.clip(A["Walk_Loop"], LEAVE, loop=True), lambda t: env(t, LEAVE - 4, LEAVE + 2))]
GYW = 1.75                         # where he crouches in front of the tiny flame
G_PUNCHM = Vector((0, -11.0, ground_z(-11.0) + 0.5))      # Goku hangs in the air above the slope and punches down into it
P_PUNCHM = Vector((0, -11.7, ground_z(-11.7) + 1.0))


def goku_path(t):
    if t < LAND - 22: return 0, GY, 40, 0
    if t < LAND: return 0, GY, 7.0 * (1 - ((t - LAND + 22) / 22) ** 2) ** 1, 0
    if t < HOOK: return 0, GY - 0.25 * env(t, PUNCH1 - 8, PUNCH1, PUNCH1 + 4, PUNCH1 + 16), 0, 0
    if t < DASH: return 0, GY + 1.9 * (1 - (1 - (t - HOOK) / (DASH - HOOK)) ** 2.5), 0, 0
    if t < FLURRY0: return 0, GY + 1.9 - (1.9 + 0.15) * sm((t - DASH) / (FLURRY0 - DASH)), 0, 0
    if t < JUMPB: return 0, GY - 0.15 - 0.25 * sm((t - FLURRY0) / (FLURRY1 - FLURRY0)), 0, 0
    if t < LANDB:
        u = (t - JUMPB) / (LANDB - JUMPB); y0 = GY - 0.4
        return 0, y0 + (GYB - y0) * u, 1.7 * math.sin(math.pi * u), 0
    if t < JUMPU: return 0, GYB + 0.35 * env(t, SPLIT - 2, SPLIT + 4, SPLIT + 10, SPLIT + 30), 0, 0
    if t < PUNCHM:                                    # up the mountain, over the fight
        u = (t - JUMPU) / (PUNCHM - JUMPU)
        return 0, GYB + (G_PUNCHM.y - GYB) * sm(u), G_PUNCHM.z * u + 4.5 * math.sin(math.pi * u), 0
    if t < GLAND:                                     # back over the avalanche, landing where he started
        u = (t - PUNCHM) / (GLAND - PUNCHM)
        y0, z0 = G_PUNCHM.y, G_PUNCHM.z
        return 0, y0 + (GYB - y0) * sm(u), z0 * (1 - u) + 5.5 * math.sin(math.pi * u), 0
    if t < WALK0: return 0, GYB, 0, 0
    if t < CROUCH: return 0, GYB + (GYW - GYB) * ((t - WALK0) / (CROUCH - WALK0)), 0, 0
    if t < LEAVE: return 0, GYW, 0, 0
    u = (t - LEAVE) / (END - LEAVE)
    return 1.6 * u * u, GYW + 0.2 * u, 0, math.pi * 0.62 * sm(min(1, u * 3))      # turns and walks off, still grinning
H.drive(GB, goku_path, END, track=("LeftHand", "RightHand", "Hips", "Head"))
HANDS = {t: (H.track["LeftHand"][t] + H.track["RightHand"][t]) / 2 + Vector((0, -0.12, 0)) for t in range(END + 1)}
GHEAD, GHIPS, GRH = H.track["Head"], H.track["Hips"], H.track["RightHand"]

# ---------------------------------------------------------------- Kamehameha: the ball, then the beam that it swallows
ball = V.Orb("Kame", BEAM_C, light_w=250, core_strength=7)
cm, core_s = V.emit_mat("BeamCore", (0.85, 0.95, 1.0))
gm, glow_s = V.emit_mat("BeamGlow", BEAM_C, transparent_edges=True)
beam_core = V.mesh_obj("BeamCore", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=1, radius2=1, depth=2), cm)
beam_glow = V.mesh_obj("BeamGlow", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=1, radius2=1, depth=2), gm)
for b in (beam_core, beam_glow): b.rotation_euler.x = math.pi / 2
bfl = bpy.data.lights.new("BeamFlash", "POINT"); bfl.color = BEAM_C; bfl.shadow_soft_size = 1.0
bflash = bpy.data.objects.new("BeamFlash", bfl); S.collection.objects.link(bflash)
blights = []
for k in range(3):
    ld = bpy.data.lights.new(f"BeamL{k}", "POINT"); ld.color = BEAM_C; ld.shadow_soft_size = 0.5
    o = bpy.data.objects.new(f"BeamL{k}", ld); S.collection.objects.link(o); blights.append(o)
P_FIRE = HANDS[FIRE].copy()
for t in range(END + 1):
    k = t - FIRE
    rad = 0.05 + 0.12 * sm((t - KCHARGE - 8) / (FIRE - KCHARGE - 8)) + 0.01 * math.sin(t * 2.1) if KCHARGE + 8 <= t < FIRE + 2 else 0.0
    ball.key(t, HANDS[t] if t < FIRE else P_FIRE, rad, 1.2 + 0.8 * sm((t - KCHARGE) / 40))
    fade = 1 - sm((t - BEAM1 + 8) / 10)
    if k >= 0 and fade > 0:
        tip = TRA["spine_03"][t].y + 0.1                       # the beam ends inside it: it is drinking it
        reach = P_FIRE.y + (tip - P_FIRE.y) * sm(k / 5)
        width = (0.1 + 0.3 * sm(k / 4)) * fade * (1 + 0.07 * math.sin(t * 3.3)) + 1e-4
        length = max(0.01, P_FIRE.y - reach)
        mid = Vector((P_FIRE.x, P_FIRE.y - length / 2, P_FIRE.z))
        beam_core.location = mid; beam_core.scale = (width * 0.45, width * 0.45, length / 2)
        beam_glow.location = mid; beam_glow.scale = (width, width, length / 2)
        core_s.default_value = 5 * fade; glow_s.default_value = 1.6 * fade
        for j, o in enumerate(blights): o.location = P_FIRE + Vector((0, -(j + 0.5) * length / 3, 0)); o.data.energy = 120 * fade
    else:
        for b in (beam_core, beam_glow): b.scale = (1e-4,) * 3; b.location = (0, 0, -2)
        core_s.default_value = glow_s.default_value = 0
        for o in blights: o.data.energy = 0
    bflash.location = P_FIRE + Vector((0, -0.5, 0.2)); bfl.energy = 3000 * math.exp(-k / 3) if k >= 0 else 0
    for b in (beam_core, beam_glow): b.keyframe_insert("location", frame=t); b.keyframe_insert("scale", frame=t)
    core_s.keyframe_insert("default_value", frame=t); glow_s.keyframe_insert("default_value", frame=t); bfl.keyframe_insert("energy", frame=t)
    for o in blights: o.keyframe_insert("location", frame=t); o.data.keyframe_insert("energy", frame=t)


# ---------------------------------------------------------------- sparks and flashes on every hit
SPARK_M, SPARK_S = V.emit_mat("Sparks", (1.0, 0.7, 0.25))
def burst(name, t0, where, size=0.6, life=10, light=900, color=FIRE_C):
    o = V.mesh_obj(name, V.ring_of_sparks(26, 1.0, 0.035, zlib.crc32(name.encode()) % 997), SPARK_M, smooth=False)
    o.rotation_euler = (rng.uniform(0, 3), rng.uniform(0, 3), 0)
    ld = bpy.data.lights.new(name + "L", "POINT"); ld.color = color; ld.shadow_soft_size = 0.2
    lo = bpy.data.objects.new(name + "L", ld); S.collection.objects.link(lo)
    for t in range(max(0, t0 - 1), min(END, t0 + life + 1) + 1):
        k = t - t0; on = 0 <= k <= life
        o.location = where(t) if on else where(t0); lo.location = o.location
        o.scale = (max(1e-3, size * (0.25 + sm(k / life))),) * 3; o.hide_render = not on
        ld.energy = light * math.exp(-max(k, 0) / 2.5) * on
        for d in ("location", "scale", "hide_render"): o.keyframe_insert(d, frame=t)
        lo.keyframe_insert("location", frame=t); ld.keyframe_insert("energy", frame=t)
for k, h in enumerate(PUNCHES):
    burst(f"Hit{k}", h, lambda t: GRH[t].copy(), 0.45 if k else 0.7)
for k, h in enumerate(TWIN_HITS):
    burst(f"Clash{k}", h, lambda t: (TRA["spine_03"][t] + TRB["spine_03"][t]) / 2 + Vector((0, 0, 0.25)), 0.8, 12, 1600)
burst("HookHit", HOOK, lambda t: GHEAD[HOOK] + Vector((0, -0.15, -0.2)), 0.7, 10, 1400)
burst("SplitFlash", SPLIT, lambda t: TRA["spine_03"][SPLIT] + Vector((0, 0, 0.3)), 2.2, 16, 9000, (1.0, 0.85, 0.6))

# ---------------------------------------------------------------- the mountain: snowfield, a slope behind, pines, rocks, the moon
def snow_mat(name, bump=0.25):
    m, nt, out = V.nodes_mat(name)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (0.82, 0.88, 1.0, 1)
    b.inputs["Roughness"].default_value = 0.55; b.inputs["Subsurface Weight"].default_value = 0.0
    b.inputs["Subsurface Radius"].default_value = (0.4, 0.6, 1.0)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 6
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m
SNOW = snow_mat("Snow")


def terrain(bm):
    n, x0, x1, y0, y1 = 110, -40.0, 40.0, -42.0, 30.0
    vs = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n; y = y0 + (y1 - y0) * j / n
            z = ground_z(y) + 0.12 * noise.noise(Vector((x * 0.35, y * 0.35, 0.5)))
            z += 1.6 * max(0, abs(x) - 7) ** 1.1 * 0.12 * (1 + noise.noise(Vector((x * 0.1, y * 0.1, 3))))    # the valley sides rise
            if abs(x) < 3.5 and -3 < y < 5: z *= 0.3                                                         # flat where they fight
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(n):
        for i in range(n): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
V.mesh_obj("Terrain", terrain, SNOW)

bark = K.pbr("Bark", (0.05, 0.03, 0.02), 0.9); pine = K.pbr("Pine", (0.012, 0.035, 0.022), 0.8)
for k in range(46):
    side = 1 if k % 2 else -1
    x = side * rng.uniform(5.5, 16); y = rng.uniform(-26, 14); h = rng.uniform(3.0, 6.5)
    z0 = ground_z(y) + 1.6 * max(0, abs(x) - 7) ** 1.1 * 0.12 - 0.2
    V.mesh_obj(f"Trunk{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.12, radius2=0.08, depth=1.0), bark, smooth=False).location = (x, y, z0 + 0.5)
    for j in range(3):
        r = h * (0.3 - 0.07 * j); zz = z0 + 0.8 + j * h * 0.24
        c = V.mesh_obj(f"Pine{k}_{j}", lambda bm, r=r, h=h: bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=0, depth=h * 0.42), pine, smooth=False)
        c.location = (x, y, zz + h * 0.21)
        cap = V.mesh_obj(f"PineSnow{k}_{j}", lambda bm, r=r, h=h: bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r * 0.55, radius2=0, depth=h * 0.2), SNOW, smooth=False)
        cap.location = (x, y, zz + h * 0.34)
rock = K.pbr("Rock", (0.05, 0.05, 0.06), 0.85)
for k, (x, y, s) in enumerate(((-3.6, -4.5, 0.9), (4.2, -2.0, 1.2), (-4.4, 2.5, 0.7), (3.0, 6.5, 1.0), (-2.5, -8.5, 1.4), (5.0, -9.0, 1.6))):
    r = V.mesh_obj(f"Rock{k}", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0), rock, smooth=False)
    for v in r.data.vertices: v.co *= 1 + 0.3 * noise.noise(v.co * 1.7 + Vector((k, 0, 0)))
    r.location = (x, y, ground_z(y) + 0.1 * s); r.scale = (s, s * 0.8, s * 0.6)
    cap = V.mesh_obj(f"RockSnow{k}", V.sphere(1.0, 16), SNOW); cap.location = (x, y, ground_z(y) + 0.45 * s); cap.scale = (s * 0.85, s * 0.7, s * 0.25)

w = bpy.data.worlds.new("Night"); S.world = w
wn = w.node_tree.nodes; bg = wn["Background"]
grad = wn.new("ShaderNodeTexGradient"); tco = wn.new("ShaderNodeTexCoord")
sep = wn.new("ShaderNodeSeparateXYZ"); w.node_tree.links.new(tco.outputs["Generated"], sep.inputs[0])
ramp = wn.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (0.02, 0.035, 0.09, 1); ramp.color_ramp.elements[1].color = (0.003, 0.005, 0.018, 1)
ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[1].position = 0.6
w.node_tree.links.new(sep.outputs["Z"], ramp.inputs[0]); w.node_tree.links.new(ramp.outputs[0], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0
star_m, _ = V.emit_mat("Stars", (0.8, 0.85, 1.0))
def stars(bm):
    for k in range(260):
        a = rng.uniform(-1.2, 1.2); e = rng.uniform(0.12, 0.9)
        p = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * 90
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.06, 0.16), matrix=Matrix.Translation(p))
V.mesh_obj("Stars", stars, star_m, smooth=False)
moon_m, _ = V.emit_mat("MoonGlow", (0.85, 0.9, 1.0))
moon = V.mesh_obj("Moon", V.sphere(3.0, 24), moon_m); moon.location = (-22, -70, 38)
sun = bpy.data.lights.new("Moonlight", "SUN"); sun.energy = 0.9; sun.color = (0.62, 0.72, 1.0); sun.angle = math.radians(2)
so = bpy.data.objects.new("Moonlight", sun); S.collection.objects.link(so)
so.rotation_euler = (Vector((0, 0, 0)) - Vector((-22, -70, 38))).to_track_quat("-Z", "Y").to_euler()
for nm, loc, aim, e, c in (("RimBlue", (4, -8, 5), (0, 0, 1), 900, (0.55, 0.7, 1.0)), ("FillBlue", (-4, 7, 3), (0, 0, 1), 350, (0.6, 0.7, 1.0))):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = 4; ld.color = c
    o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

# falling snow: two stacked boxes of flakes sliding down forever
flake_m, _ = V.emit_mat("Flake", (0.75, 0.82, 1.0))
def flakes(bm):
    for k in range(1600):
        p = Vector((rng.uniform(-9, 9), rng.uniform(-14, 9), rng.uniform(0, 12)))
        bmesh.ops.create_icosphere(bm, subdivisions=0, radius=rng.uniform(0.008, 0.02), matrix=Matrix.Translation(p))
FL = [V.mesh_obj(f"Flakes{k}", flakes, flake_m, smooth=False) for k in range(2)]
for t in range(END + 1):
    z = -(t * 0.035) % 12
    for k, o in enumerate(FL):
        o.location = (0.3 * math.sin(t * 0.02 + k), 0, z + 12 * k - 0.5); o.keyframe_insert("location", frame=t)

# ---------------------------------------------------------------- snow kicked up: landings, the knockback, the split, the avalanche
SNOWPUFF = (0.8, 0.85, 0.95)
K.puff("LandPuff", (0, GY, 0.15), LAND, END, size=1.4, dens=1.6, rgb=SNOWPUFF, grow=12, fade=40)
K.puff("KnockPuff", (0, GY + 1.9, 0.15), DASH - 14, END, size=1.1, dens=1.4, rgb=SNOWPUFF, grow=10, fade=34)
K.puff("FlipPuff", (0, GYB, 0.15), LANDB, END, size=1.1, dens=1.4, rgb=SNOWPUFF, grow=10, fade=34)
K.puff("Steam", (0, Y457 - 0.3, 0.6), SPLIT, END, size=2.4, dens=1.2, rgb=(0.85, 0.85, 0.9), grow=10, fade=40, height=0.8)
K.puff("GLand2", (0, GYB, 0.15), GLAND, END, size=1.2, dens=1.4, rgb=SNOWPUFF, grow=10, fade=36)

# the punch into the mountain: a shockwave ring and a crack across the slope
ring_m, ring_s = V.emit_mat("Shock", (0.55, 0.8, 1.0), transparent_edges=True)
shock = V.mesh_obj("Shock", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=1.0, radius2=1.25, depth=0.05), ring_m)
SH_Y = GRH[PUNCHM].y - 0.4
shock.location = (0, SH_Y, ground_z(SH_Y) + 0.05); shock.rotation_euler = (math.atan(SLOPE_K), 0, 0)
for t in range(END + 1):
    k = t - PUNCHM
    shock.scale = (1e-4,) * 3; ring_s.default_value = 0
    shock.keyframe_insert("scale", frame=t); ring_s.keyframe_insert("default_value", frame=t)

# the avalanche: a rolling wall of snow with powder clouds at its front, then a mound over both of them
AV0, AV1 = PUNCHM + 8, BURY + 6
def av_y(t):
    u = (t - AV0) / (AV1 - AV0)
    return -15.0 + (Y457 + 0.9 + 15.0) * (u ** 1.3 if u > 0 else 0)
wave = V.mesh_obj("Wave", lambda bm: (bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=1.0, radius2=1.0, depth=1.0), bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)), SNOW, smooth=True)
wave.rotation_mode = "XYZ"
for v in wave.data.vertices: v.co += v.co.normalized() * 0.3 * noise.noise(v.co * 2.2) if v.co.length else Vector()
tail = V.mesh_obj("WaveTail", lambda bm: bmesh.ops.create_grid(bm, x_segments=10, y_segments=10, size=1.0), SNOW, smooth=True)
for v in tail.data.vertices: v.co.z = 0.25 * noise.noise(v.co * 4 + Vector((0, 0, 1)))
MOUND_C = Vector((0, Y457 - 0.3, 0))
mound = V.mesh_obj("Mound", V.sphere(1.0, 40), SNOW)
for v in mound.data.vertices: v.co *= 1 + 0.1 * noise.noise(v.co * 2.5)
MS = Vector((2.6, 2.2, 1.0))           # the mound's final size: sit the tiny flame exactly on its surface
bpy.context.view_layer.update()
_hit, _p, _n, _i = mound.ray_cast(Vector((0, 1.75 / 2.2, 3.0)), Vector((0, 0, -1)))
MOUND_TOP = _p.z * MS.z if _hit else 0.6
for t in range(END + 1):
    on = AV0 <= t
    y = av_y(min(t, AV1)); sink = sm((t - AV1) / 14)
    r = 1.4 + 0.9 * sm((t - AV0) / 30)
    wave.location = (0, y, ground_z(y) + r * 0.8 - 2.2 * sink); wave.scale = (r, r, 7); wave.rotation_euler = (0, math.pi / 2, 0)
    wave.hide_render = not on or sink >= 1
    ly = max(0.01, abs(-15 - y) / 2 + 1.0)
    tail.location = (0, (y - 15.5) / 2, (ground_z(y) + ground_z(-15.5)) / 2 + 0.3); tail.scale = (3.6, ly, 1)
    tail.rotation_euler = (math.atan2(ground_z(-15.5) - ground_z(y), abs(-15.5 - y)), 0, 0); tail.hide_render = not on or sink >= 1
    m = sm((t - BURY + 10) / 14)
    mound.location = MOUND_C; mound.scale = (2.6 * max(m, 1e-3), 2.2 * max(m, 1e-3), 1.0 * max(m, 1e-3)); mound.hide_render = m <= 0
    for o in (wave, tail, mound):
        for d in ("location", "scale", "rotation_euler", "hide_render"): o.keyframe_insert(d, frame=t)
for k in range(13):                                    # powder clouds at the front as it comes
    t0 = AV0 + 2 + k * 4; y = av_y(t0)
    K.puff(f"Powder{k}", (rng.uniform(-1.5, 1.5), y + 1.0, ground_z(y) + 1.6), t0, END, size=3.0 + 0.1 * k, dens=2.6, rgb=SNOWPUFF, grow=8, fade=40, height=0.9)
K.puff("BuryBlast", (0, Y457, 1.0), BURY - 2, END, size=3.6, dens=1.6, rgb=(0.88, 0.9, 0.95), grow=12, fade=50, height=0.7)     # snow + steam
K.puff("BurySteam", (0, Y457 - 0.6, 1.6), BURY + 6, END, size=2.0, dens=0.5, rgb=(0.9, 0.9, 0.92), grow=30, fade=70, height=1.4)

# ---------------------------------------------------------------- the last little flame: it pops out of the mound... and he blows it out
FLAME_P = Vector((0, MOUND_C.y + 1.75, 0.0))
fm, fs = V.emit_mat("TinyFlame", (1.0, 0.3, 0.03), transparent_edges=True)
FLAME_P.z = MOUND_TOP - 0.005
def teardrop(bm):
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
    for v in bm.verts:
        if v.co.z > 0: k = v.co.z; v.co.x *= (1 - k) ** 1.3; v.co.y *= (1 - k) ** 1.3; v.co.z *= 2.6
        v.co *= 0.028; v.co.z += 0.028
tiny = V.mesh_obj("TinyFlame", teardrop, fm)
tc_m, tc_s = V.emit_mat("TinyCore", (1.0, 0.75, 0.3))
tcore = V.mesh_obj("TinyCore", V.sphere(0.012, 12), tc_m, parent=tiny); tcore.location = (0, 0, 0.024)
tl = bpy.data.lights.new("TinyLight", "POINT"); tl.color = FIRE_C; tl.shadow_soft_size = 0.03
tlo = bpy.data.objects.new("TinyLight", tl); S.collection.objects.link(tlo); tlo.parent = tiny; tlo.location = (0, 0.06, 0.12)
for t in range(END + 1):
    grow = sm((t - SPARK0) / 10) * (1 - sm((t - BLOW - 4) / (OUTF - BLOW - 4)))
    lean = sm((t - BLOW) / 6) * (1 - sm((t - OUTF) / 6))
    fl = 1 + 0.25 * math.sin(t * 1.9) + 0.12 * math.sin(t * 4.7)
    hop = 0.03 * max(0, math.sin((t - SPARK0) * 0.35)) * (SPARK0 < t < WALK0 + 20)       # it bounces, cheeky
    tiny.location = FLAME_P + Vector((0, -0.03 * lean, hop)); tiny.rotation_euler = (-0.9 * lean + 0.12 * math.sin(t * 0.7), 0.1 * math.sin(t * 0.5), 0)
    sc = max(grow, 1e-3) * 1.4; tiny.scale = (sc * (1 - 0.3 * lean), sc * (1 - 0.3 * lean), sc * fl * (1 - 0.4 * lean))
    tiny.hide_render = grow <= 0.01
    fs.default_value = 3.5; tc_s.default_value = 1.6; tl.energy = 1.0 * grow * fl
    for d in ("location", "rotation_euler", "scale", "hide_render"): tiny.keyframe_insert(d, frame=t)
    tl.keyframe_insert("energy", frame=t)
K.puff("Breath", (0, GYW - 0.35, 0.82), BLOW - 4, END, size=0.22, dens=1.0, rgb=(0.9, 0.93, 1.0), grow=10, fade=26, height=0.8)
breath = bpy.data.objects["Breath"]
for t in range(END + 1):
    u = sm((t - BLOW + 4) / 16)
    breath.location = Vector((0, GYW - 0.3, 0.82)).lerp(FLAME_P + Vector((0, 0, 0.06)), u); breath.keyframe_insert("location", frame=t)
K.puff("Wisp", FLAME_P + Vector((0, -0.05, 0.12)), OUTF, END, size=0.25, dens=0.9, rgb=(0.4, 0.4, 0.42), grow=20, fade=60, height=1.8)

# ---------------------------------------------------------------- camera: a cut every second or so
HA = lambda t: TRA["Head"][t]
def ov(i, t, u, loc, look):
    tag = SHOT_TAGS.get(i)
    if tag == "fire_face": h = HA(t); return h + Vector((0.3, 1.5, 0.05)), h + Vector((0, 0, -0.05))
    if tag == "goku_face": h = GHEAD[t]; return h + Vector((0.2, -1.1, 0.02)), h
    if tag == "follow_up": h = GHIPS[t]; return h + Vector((3.2, 3.0, -0.6)), h
    if tag == "blow": m = (FLAME_P + GHEAD[t]) / 2; return m + Vector((2.3, -0.35, 0.1)), m
    if tag == "grin": h = GHEAD[t]; return h + Vector((0.15, -1.25, 0.0)), h + Vector((0, 0, -0.04))
    return loc, look
SHOTS = [
    (0,           (0.9, 1.6, 0.35), (0.8, 1.2, 0.4), (0, -4, 1.4), (0, -2.5, 1.3), 28),          # it walks at us through the snow
    (34,          (3.2, -1.0, 1.2), (3.0, -1.4, 1.3), (0, -3.6, 1.0), (0, -2.6, 1.0), 24),        # snow steaming off it
    (LAND - 14,   (1.8, 3.4, 0.5), (1.7, 3.2, 0.6), (0, GY, 3.0), (0, GY, 0.9), 20),              # Goku drops in
    (LAND + 10,   (0.6, 2.2, 1.65), (0.5, 2.0, 1.65), (0, -2.5, 1.3), (0, -1.0, 1.3), 24),       # over his shoulder
    (LUNGE - 2,   (3.4, 0.4, 1.2), (3.5, 0.2, 1.2), (0, -0.2, 1.1), (0, -0.2, 1.1), 18),          # it lunges; the punch
    (PUNCH1 + 3,  (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), 30),                                 # its face flares up
    (PUNCH1 + 14, (1.5, -0.9, 1.4), (1.4, -0.7, 1.45), (0, GY, 1.3), (0, GY, 1.3), 26),           # "ow ow ow" (hand)
    (HOOK - 6,    (-3.6, 1.0, 1.0), (-3.8, 1.6, 1.1), (0, 0.6, 1.0), (0, 2.0, 0.8), 16),          # the hook: thrown across the snow
    (DASH - 2,    (2.8, 3.6, 0.6), (2.4, 2.6, 0.7), (0, 1.6, 1.0), (0, 0.2, 1.1), 18),            # he dashes back
    (FLURRY0 + 4, (1.7, -0.2, 1.15), (1.75, 0.0, 1.25), (0, -0.4, 1.3), (0, -0.4, 1.5), 20),      # flurry...
    (FLURRY0 + 26, (-2.2, 2.2, 0.5), (-2.4, 2.4, 0.6), (0, -0.4, 1.4), (0, -0.4, 1.7), 18),       # ...it is getting bigger
    (JUMPB - 2,   (0.9, 4.6, 0.6), (1.0, 4.9, 0.8), (0, -0.6, 2.1), (0, -0.6, 2.5), 18),          # it roars; Goku flips back
    (LANDB + 2,   (1.3, GYB - 1.4, 1.3), (1.1, GYB - 1.3, 1.35), (0, GYB, 1.2), (0, GYB, 1.2), 24), # ka-me-ha-me...
    (FIRE - 4,    (4.6, 1.6, 1.4), (4.9, 1.2, 1.5), (0, 1.4, 1.2), (0, 0.4, 1.4), 15),           # HA
    (FIRE + 14,   (1.1, -3.2, 0.5), (1.3, -3.6, 0.5), (0, -0.6, 2.2), (0, -0.6, 2.8), 18),        # it drinks the beam, swelling
    (BEAM1 - 8,   (0.4, GYB + 1.0, 1.4), (0.35, GYB + 1.3, 1.45), (0, -0.6, 2.6), (0, -0.6, 2.8), 22),  # Goku: uh oh
    (SPLIT - 4,   (3.6, 3.0, 1.2), (3.9, 3.4, 1.3), (0, -0.6, 1.8), (0, -0.6, 1.6), 16),           # SPLIT
    (FIGHT0 + 6,  (0.3, 2.4, 1.3), (-0.3, 2.3, 1.3), (0, -0.6, 1.6), (0, -0.6, 1.6), 20),          # they turn on each other
    (FIGHT0 + 50, (2.8, -2.2, 0.7), (2.4, -2.6, 0.8), (0, -0.6, 1.7), (0, -0.6, 1.8), 18),         # clash
    (FIGHT0 + 88, (0.7, GYB - 1.3, 1.5), (0.6, GYB - 1.2, 1.55), (0, GYB, 1.45), (0, GYB, 1.45), 30),  # Goku watches, arms folded
    (FIGHT0 + 112, (-2.6, -2.0, 1.0), (-2.2, -2.4, 0.9), (0, -0.6, 1.7), (0, -0.6, 1.7), 18),      # clash
    (JUMPU - 2,   (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), 18),                                  # Goku leaps up the mountain
    (PUNCHM - 6,  (3.2, -7.0, 3.6), (3.4, -7.4, 3.7), tuple(P_PUNCHM), tuple(P_PUNCHM), 18),        # punch
    (PUNCHM + 6,  (1.5, 6.0, 1.2), (1.5, 6.4, 1.5), (0, -9.0, 3.5), (0, -6.0, 2.5), 20),           # the avalanche comes down
    (LOOKUP,      (0.9, 1.6, 0.6), (0.9, 1.8, 0.6), (0, -0.6, 2.2), (0, -0.6, 2.6), 18),           # they look up
    (BURY - 6,    (3.4, 7.5, 3.6), (3.5, 7.9, 3.9), (0, -2.0, 1.4), (0, -1.0, 1.0), 16),           # buried
    (GLAND - 10,  (3.0, GYB - 1.8, 0.9), (2.9, GYB - 1.9, 0.95), (0, GYB - 0.3, 1.2), (0, GYB - 0.5, 0.9), 18),  # Goku lands; steam rising
    (SPARK0 - 2,  (0.8, FLAME_P.y + 1.4, FLAME_P.z + 0.5), (0.7, FLAME_P.y + 1.2, FLAME_P.z + 0.42), tuple(FLAME_P), tuple(FLAME_P), 55),  # ...a tiny flame
    (WALK0 + 6,   (1.8, GYB + 1.4, 0.9), (1.7, GYB + 1.0, 0.9), (0, 1.6, 0.6), (0, 1.6, 0.6), 22),   # Goku walks over
    (BLOW - 16,   (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), 40),                                  # he blows
    (OUTF + 4,    (1.7, 0.3, 1.0), (1.6, 0.35, 1.0), (0, 1.25, 0.75), (0, 1.25, 0.8), 32),  # out
    (NOD - 6,     (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), 30),                                  # the grin
    (LEAVE + 10,  (0.4, -1.5, 1.7), (0.3, -1.8, 1.8), (0.6, GYW, 1.1), (1.4, GYW, 1.1), 22),         # he walks off past the mound
]
SHOT_TAGS = {5: "fire_face", 21: "follow_up", 29: "blow", 31: "grin"}
K.camera(SHOTS, END, override=ov, shakes=((LAND, 0.05, 5), (PUNCH1, 0.05, 4), (HOOK, 0.08, 5), *((h, 0.02, 3) for h in PUNCHES[1:]),
                                           (FIRE, 0.06, 8), (SPLIT, 0.12, 8), *((h, 0.04, 4) for h in TWIN_HITS), (PUNCHM, 0.1, 8),
                                           (AV0 + 20, 0.05, 30), (BURY, 0.12, 10), (GLAND, 0.05, 5)))
# render cost: few bounces (it is a night scene lit mostly by emitters), coarse volume steps
C = S.cycles; C.max_bounces = 4; C.diffuse_bounces = 2; C.glossy_bounces = 1; C.transmission_bounces = 2; C.transparent_max_bounces = 6
C.volume_bounces = 0; C.volume_max_steps = 48; C.use_light_tree = True
K.VOLUME_STEP = 8.0
K.render(MODE, OUT, "g457", END, args[3:], samples=10)

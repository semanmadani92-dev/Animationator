"""Megumi vs SCP-2521 "●●|●●●●●|●●|●" (built on megumi_vs_076.py + fightkit.py).

Lore (scp-wiki SCP-2521 by LurkD, CC BY-SA 3.0): its file is written only in pictures; it takes any text or speech that
describes it, together with whoever wrote or said it; pictures are safe; a black, thin creature with long arms; Keter.

An intercom reads the log: "SCP-2521 is a black, thin-" and two long black arms come out of the dark and take the
speaker. The thing steps out: tall, black, faceless, four long arms. Megumi makes the hand sign: the Divine Dogs bite its
arm and leg; its extra arms swat them back into the shadow. Megumi trades blows (it barely notices), then knocks it
down with a shadow blast. It just gets back up. Megumi: "What are you? Black... long arms..." He described it. All
four arms take him into the dark. Lights out. When they come back on, the hall is empty: only its picture is left.

  ~/blendervenv/bin/python megumi_vs_2521.py -- check|preview|motion|final OUT MODELS [frames | a-b]
  MODELS holds megumi/megumi.fbx and scp939.glb (the dogs reuse the 939 rig, recoloured).
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vslib as K
import fightkit as fk
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
A = K.clips()
PI = math.pi
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
AXIS = Vector((1, 0, 0))
FACE_R, FACE_L = PI / 2, -PI / 2
WALK_V = 0.039
SHADOW = (0.42, 0.16, 1.0)
MSCALE = 1.2                                     # SCP-2521: about 2.2 m tall

# ================================================================ BEAT SHEET
BEATS = [
    ("jab",    420, "H", "Punch_Jab",          5,  1.0, "LeftHand",      "Head",     "hk_react_face", 0.05),
    ("cross",  438, "H", "Punch_Cross",        7,  1.0, "RightHand",     "spine_03", "hk_react_gut",  0.15),
    ("claw",   488, "M", "Zombie_Scratch",     14, 1.0, "hand_l+hand_r", "Spine2",   "hk_block_hit",  0.3),
    ("hook",   528, "H", "Punch_Cross",        7,  0.8, "RightHand",     "Head",     "hk_react_face", 0.2),
    ("shadow", 620, "H", "Spell_Simple_Shoot", 3,  1.0, "HAND",          "spine_03", "Hit_Knockback", 1.6),
]
WAIT = {"jab": 368}                     # it holds its spot (the dogs) until this frame, then walks in
CHARGE, FLY = 30, 4
START_X, MID_X = 4.7, 2.7               # it starts in the dark, steps out to MID_X with the intercom
IN0, IN1 = 132, 190
END = 990
P_IC = Vector((2.3, 1.5, 1.45))         # the intercom, on its post
IC_CREEP, IC_REACH, IC_GRAB, IC_GONE = 34, 88, 101, 134   # fingers creep out of the dark, then snatch it on "thin-"
SIGN, RISE = 176, 204                   # Megumi's hand sign; the dogs rise out of his shadow
BITE_W, BITE_B = 268, 290
CUT_W, CUT_B = 334, 356                 # its extra arms swat the dogs: they sink back into the shadow
GETUP, RISEN = 682, 728
SPEAK = 736                             # Megumi describes it ("Black?" at +38, "long arms" ends at +89)
GRAB = 828                              # all four arms take him
BLACK0, BLACK1 = 898, 922               # lights out / back on: the hall is empty
SHOTS = [  # (first frame, kind, lens, subjects to keep in frame)
    (0,   "open",     26, "H"),
    (60,  "icgrab",   24, ""),
    (136, "reveal",   34, "M"),
    (172, "summon",   32, "H"),
    (204, "dogs",     24, "H"),
    (236, "chase",    22, "M"),
    (262, "bite",     26, "M"),
    (312, "swat",     24, "M"),
    (366, "walkin",   24, "HM"),
    (404, "ots",      24, "HM"),
    (470, "two",      26, "HM"),
    (512, "two2",     24, "HM"),
    (572, "charge",   30, "H"),
    (616, "impact",   20, "M"),
    (648, "down",     26, "M"),
    (676, "getup",    30, "M"),
    (728, "speak",    34, "H"),
    (772, "launch",   20, "HM"),
    (816, "taken",    26, "H"),
    (864, "drag",     22, "HM"),
    (BLACK1 - 6, "empty", 26, ""),
]
SHAKES = ((420, 0.012, 3), (438, 0.018, 3), (488, 0.025, 4), (528, 0.03, 4), (BITE_W, 0.02, 4), (BITE_B, 0.015, 3),
          (CUT_W, 0.03, 5), (CUT_B, 0.025, 4), (IC_GRAB, 0.02, 4), (620, 0.07, 7), (GRAB, 0.05, 6))
# ================================================================

S.render.fps = 30; S.frame_start, S.frame_end = 0, END
B = {b[0]: dict(zip(("name", "hit", "who", "clip", "peak", "speed", "bone", "target", "react", "push"), b)) for b in BEATS}
for b in B.values(): b["start"] = b["hit"] - round(b["peak"] / b["speed"])
FIN = BEATS[-1][0]; F_HIT = B[FIN]["hit"]
strip_s, bg = K.hall(strip_rgb=(0.9, 0.1, 0.08), key=0.75)
BLACK_ON = lambda t: 1.0 if (t < BLACK0 - 8 or t >= BLACK1) else 0.0
def light_level(t):
    if BLACK0 - 8 <= t < BLACK0: return (0.35, 1.0, 0.15, 0.8, 0.1, 0.5, 0.05, 0.0)[t - (BLACK0 - 8)]     # flicker, then out
    if BLACK0 <= t < BLACK1: return 0.0
    if BLACK1 <= t < BLACK1 + 6: return (0.4, 0.0, 0.7, 0.2, 0.9, 1.0)[t - BLACK1]
    return 1.0
K.key_lights(light_level, END, strip_s, 1.0)

# ---------------------------------------------------------------- the set: a dying red lamp in the dark, the intercom post, its picture-only poster
lamp = bpy.data.lights.new("RedLamp", "POINT"); lamp.color = (1.0, 0.15, 0.1); lamp.energy = 160
lo_ = bpy.data.objects.new("RedLamp", lamp); S.collection.objects.link(lo_); lo_.location = (6.6, 1.2, 2.6)
for t in range(END + 1):
    lamp.energy = 160 * light_level(t) * (0.8 + 0.2 * math.sin(t * 0.7) * math.sin(t * 0.23)); lamp.keyframe_insert("energy", frame=t)
metal = K.pbr("PostMetal", (0.09, 0.09, 0.1), 0.45)
post = V.mesh_obj("Post", lambda bm: bmesh.ops.create_cube(bm, size=1), metal, smooth=False)
post.location = (P_IC.x, P_IC.y + 0.05, 0.62); post.scale = (0.07, 0.07, 1.24)
ic = V.mesh_obj("Intercom", lambda bm: bmesh.ops.create_cube(bm, size=1), K.pbr("IntercomBox", (0.32, 0.31, 0.28), 0.5), smooth=False)
ic.scale = (0.22, 0.1, 0.3)
grille = V.mesh_obj("Grille", lambda bm: bmesh.ops.create_cube(bm, size=1), K.pbr("Grille", (0.02, 0.02, 0.02), 0.8), smooth=False)
grille.parent = ic; grille.location = (0, -0.52, 0.1); grille.scale = (0.75, 0.1, 0.5)
ledm, leds = V.emit_mat("IcLed", (1.0, 0.1, 0.05))
led = V.mesh_obj("IcLed", lambda bm: bmesh.ops.create_cube(bm, size=1), ledm, smooth=False)
led.parent = ic; led.location = (0.3, -0.55, -0.3); led.scale = (0.12, 0.1, 0.08)
paper = K.pbr("Poster", (0.7, 0.66, 0.55), 0.8); ink = K.pbr("Ink", (0.01, 0.01, 0.01), 0.9)
POSTER = Vector((0.2, 2.3, 1.7))
pst = V.mesh_obj("Poster", lambda bm: bmesh.ops.create_cube(bm, size=1), paper, smooth=False)
pst.location = POSTER; pst.scale = (1.1, 0.02, 0.8)
board = V.mesh_obj("Board", lambda bm: bmesh.ops.create_cube(bm, size=1), K.pbr("Board", (0.05, 0.05, 0.055), 0.8), smooth=False)
board.location = (0.2, 2.42, 1.7); board.scale = (4.0, 0.2, 3.4)
# ●●|●●●●●|●●|●  in ink on the poster (its file is written only in pictures)
glyph = "..|.....|..|."
x0 = POSTER.x - 0.46; step = 0.92 / (len(glyph) - 1)
for i, ch in enumerate(glyph):
    x = x0 + i * step
    if ch == ".":
        g = V.mesh_obj(f"Dot{i}", lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=0.032), ink, smooth=False)
        g.location = (x, POSTER.y - 0.015, POSTER.z + 0.12); g.rotation_euler = (PI / 2, 0, 0)
    else:
        g = V.mesh_obj(f"Bar{i}", lambda bm: bmesh.ops.create_cube(bm, size=1), ink, smooth=False)
        g.location = (x, POSTER.y - 0.015, POSTER.z + 0.12); g.scale = (0.012, 0.004, 0.13)
# a stick figure pointing at a black figure with long arms (the article's pictures), under the dots
for nm, (cx, cz, sx, sz) in {"FigBody": (0.05, -0.14, 0.02, 0.3), "FigArmA": (-0.02, -0.06, 0.16, 0.012), "FigArmB": (0.12, -0.06, 0.16, 0.012),
                             "FigLegA": (0.0, -0.33, 0.012, 0.14), "FigLegB": (0.1, -0.33, 0.012, 0.14),
                             "ManBody": (-0.32, -0.2, 0.012, 0.16), "ManArm": (-0.22, -0.16, 0.16, 0.01)}.items():
    g = V.mesh_obj(nm, lambda bm: bmesh.ops.create_cube(bm, size=1), ink, smooth=False)
    g.location = (POSTER.x + cx, POSTER.y - 0.016, POSTER.z + cz); g.scale = (sx, 0.004, sz)
    if nm in ("FigArmA", "FigArmB"): g.rotation_euler = (0, 0.5 if nm == "FigArmA" else -0.5, 0)

# ---------------------------------------------------------------- the hero
H = K.Hero(os.path.join(MODELS, "megumi", "megumi.fbx"), 1.75, "Megumi")
for m in bpy.data.materials:                     # the model points at a few textures it doesn't ship (the shoes: another model's file)
    if not m.node_tree or not m.name.startswith("Cartoon"): continue
    for n in list(m.node_tree.nodes):
        if n.type == "TEX_IMAGE" and n.image and not n.image.has_data:
            for ln in list(n.outputs[0].links): m.node_tree.links.remove(ln)
    if "xie" in m.name:
        for n in m.node_tree.nodes:
            for k in ("Base Color", "Color"):
                if k in n.inputs and not n.inputs[k].is_linked and n.inputs[k].type == "RGBA": n.inputs[k].default_value = (0.02, 0.02, 0.025, 1)
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot", "LeftArm", "RightArm"]
if "mixamorig:LeftHandMiddle2" in H.bname: TRACK.append("LeftHandMiddle2")
HB = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1),
      (L.clip(A["hk_sign_dog"], SIGN), lambda t: env(t, SIGN - 3, SIGN + 2, SIGN + 42, SIGN + 50))]
for b in B.values():
    if b["who"] == "H":
        a0, h = b["start"], b["hit"]
        if b["bone"] == "HAND":
            HB += [(L.clip(A["Spell_Simple_Enter"], h - CHARGE - 12), lambda t, h=h: env(t, h - CHARGE - 13, h - CHARGE - 10, h - CHARGE, h - CHARGE + 2)),
                   (L.clip(A["Spell_Simple_Idle_Loop"], h - CHARGE, loop=True), lambda t, h=h: env(t, h - CHARGE, h - CHARGE + 2, h - FLY - 4, h - FLY - 2)),
                   (L.clip(A[b["clip"]], h - FLY - b["peak"]), lambda t, h=h: env(t, h - FLY - 4, h - FLY - 2, h + 12, h + 24))]
        else:
            HB.append((L.clip(A[b["clip"]], a0, speed=b["speed"]), lambda t, a0=a0, h=h: env(t, a0 - 2, a0 + 1, h + 8, h + 16)))
    else:
        h = b["hit"]; HB.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1, h + 14, h + 24)))
HB += [(L.clip(A["hk_react_face"], SPEAK + 74), lambda t: env(t, SPEAK + 72, SPEAK + 76, GRAB - 2, GRAB + 2)),           # flinches as it turns
       (L.clip(A["hk_stagger"], GRAB), lambda t: env(t, GRAB - 1, GRAB + 1, GRAB + 16, GRAB + 24)),                        # yanked
       (L.clip(A["hk_x_block"], GRAB + 10, speed=0.25), lambda t: env(t, GRAB + 14, GRAB + 24, 2000, 2001))]               # braced, struggling
H_PUSH = [(b["hit"], b["push"]) for b in B.values() if b["who"] == "M"]
hx0 = lambda t: -sum(p * sm((t - h) / 8) for h, p in H_PUSH)
DRAG, LIFT = 1.15, 0.3
hx = lambda t: hx0(t) + DRAG * sm((t - GRAB - 6) / 60)
hz = lambda t: LIFT * sm((t - GRAB - 2) / 24)
H.drive(HB, lambda t: (hx(t), 0, hz(t), FACE_R), END, track=TRACK, cuts=range(GRAB, END + 1))
HT_ = H.track
_hand = HT_.get("LeftHandMiddle2", HT_["LeftHand"])
HAND = {t: _hand[t] + AXIS * (0.1 if "LeftHandMiddle2" in HT_ else 0.18) for t in range(END + 1)}

# ---------------------------------------------------------------- SCP-2521: tall, thin, black, faceless; long arms (+ two more below)
SKIN = K.pbr("Skin2521", (0.004, 0.0035, 0.0045), 0.9)
_bs = SKIN.node_tree.nodes["Principled BSDF"]           # matte black: no grey sheen from the area lights
for _k in ("Specular IOR Level", "Specular"):
    if _k in _bs.inputs: _bs.inputs[_k].default_value = 0.08
scp = K.mannequin("SCP2521", SKIN)
scp.scale = (MSCALE,) * 3
MB0 = [(L.clip(A["Zombie_Idle_Loop"], 0, loop=True), lambda t: 1)]
EXTRA_M = [("Hit_Chest", BITE_W, 0), ("Hit_Chest", BITE_B, 0)]
MBONES = ("pelvis", "spine_03", "Head", "hand_l", "hand_r", "foot_l", "foot_r", "calf_l", "upperarm_l", "upperarm_r")
MT = {k: {} for k in MBONES}
LONG = {"upperarm_l": 1.3, "upperarm_r": 1.3, "lowerarm_l": 1.35, "lowerarm_r": 1.35, "spine_03": 1.08, "neck_01": 1.25}


def m_plan(spots):
    keys = [(0, START_X), (IN0, START_X), (IN1, MID_X)]
    for b in BEATS:
        nm, h = b[0], b[1]
        if nm in WAIT: keys.append((WAIT[nm], keys[-1][1]))
        arrive = B[nm]["start"] - (CHARGE + 14 if B[nm]["bone"] == "HAND" else 4)
        keys.append((arrive, spots[nm])); keys.append((h, spots[nm]))
        if B[nm]["who"] == "H": keys.append((h + (22 if nm == FIN else 10), spots[nm] + B[nm]["push"]))
    xs, walks = {}, []
    for (a, xa), (b_, xb) in zip(keys, keys[1:]):
        b_ = max(b_, a + 1)
        is_walk = xb < xa - 0.03
        if is_walk: walks.append((a, b_, xa - xb))
        for t in range(a, b_ + 1):
            u = (t - a) / (b_ - a)
            xs[t] = xa + (xb - xa) * (u if is_walk else sm(u))
    last = keys[-1][1]
    for t in range(END + 1): xs.setdefault(t, last)
    return xs, walks


def bake_m(spots):
    xs, walks = m_plan(spots)
    layers = list(MB0)
    for a, b_, d in walks:
        spd = d / (b_ - a) / (WALK_V * MSCALE)
        layers.append((L.clip(A["Zombie_Walk_Fwd_Loop"], a, loop=True, speed=spd), lambda t, a=a, b_=b_: env(t, a - 3, a + 3, b_ - 3, b_ + 3)))
    for clip, h, peak in EXTRA_M:
        a0 = h - peak
        layers.append((L.clip(A[clip], a0), lambda t, a0=a0, h=h: env(t, a0 - 3, a0, h + 10, h + 20)))
    for b in B.values():
        h = b["hit"]
        if b["who"] == "M":
            layers.append((L.clip(A[b["clip"]], b["start"], speed=b["speed"]), lambda t, a0=b["start"], h=h: env(t, a0 - 4, a0, h + 14, h + 24)))
        elif b["name"] == FIN:
            layers.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1, GETUP, GETUP + 1)))
            layers.append((L.clip(A["LayToIdle"], GETUP, speed=0.8), lambda t: env(t, GETUP - 1, GETUP, RISEN, RISEN + 8)))
        else:
            layers.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1, h + 8, h + 16)))
    # it turns on him when he describes it: the head snaps round, the body leans in (Zombie scratch wind-up)
    layers.append((L.clip(A["Zombie_Scratch"], SPEAK + 40, speed=0.7), lambda t: env(t, SPEAK + 38, SPEAK + 44, GRAB + 30, GRAB + 60)))
    L.bake(scp, layers, 0, END)
    for bn, k in LONG.items():                                  # long thin limbs: stretch the bones (the keyed scale wins over the clips)
        pb = scp.pose.bones.get(bn)
        if pb: pb.scale = (0.85, k, 0.85); pb.keyframe_insert("scale", frame=0)
    hide_after = lambda t: -40.0 if BLACK0 + 2 <= t < 99999 else 0.0
    K.bake_path(scp, lambda t: (xs[t], 0, hide_after(t), FACE_L), END)
    for t in range(END + 1):
        S.frame_set(t); bpy.context.view_layer.update()
        for k in MBONES: MT[k][t] = scp.matrix_world @ scp.pose.bones[k].head
        MT["hand_l"][t] = scp.matrix_world @ scp.pose.bones["hand_l"].tail
        MT["hand_r"][t] = scp.matrix_world @ scp.pose.bones["hand_r"].tail
    return xs


def strike_pts(nm):
    b = B[nm]
    if b["who"] == "H":
        hands = [HAND] if b["bone"] == "HAND" else [HT_[k] for k in b["bone"].split("+")]
        return hands, [MT[b["target"]], MT["Head"], MT["spine_03"]]
    return [MT[k] for k in b["bone"].split("+")], [HT_[b["target"]], HT_["Head"], HT_["Spine2"], HT_["LeftArm"], HT_["RightArm"]]


def contact(nm):
    hands, body = strike_pts(nm); h = B[nm]["hit"]
    return min(fk.sweep_dist(hd, part, h - 2, h + 3) for hd in hands for part in body)


def measure(nm):
    b = B[nm]; hands, body = strike_pts(nm)
    if b["bone"] == "HAND": return (body[0][b["hit"]] - HAND[b["hit"] - FLY]).dot(AXIS) - 1.2
    if "+" in b["bone"]: return contact(nm) - 0.26 + GOAL
    axis = AXIS if b["who"] == "H" else -AXIS
    return min(fk.axis_miss(hd, part, b["hit"], axis) for hd in hands for part in body)


GOAL = -0.04
guess = {b[0]: 0.8 for b in BEATS}; guess[FIN] = 1.6; guess["claw"] = 1.1
SPOTS = fk.solve_spacing(guess, bake_m, measure, goal=GOAL, iters=6)
MX = bake_m(SPOTS)
FWD = -AXIS                                       # it faces -X

# ---------------------------------------------------------------- its extra arms (and fingers): tapered black curves, posed every frame
def shoulder(side, t):
    c = MT["spine_03"][t]; return c + Vector((0.02, 0.17 * side, -0.16 * MSCALE))


SHS = {}
for _sd in (-1, 1):                                # the hanging hands trail the body (a lagged shoulder): they swing, not snap
    _p = None
    for _t in range(END + 1):
        _q = shoulder(_sd, _t); _p = _q if _p is None else _p.lerp(_q, 0.3); SHS[(_sd, _t)] = _p.copy()


def rest_hand(side, t):
    s = SHS[(side, t)]
    return s + Vector((-0.12 + 0.05 * math.sin(t * 0.05 + side), side * (0.42 + 0.06 * math.sin(t * 0.07 + 2 * side)), -1.12))


def seg_target(keys, t):
    """keys: [(frame, point fn)] -> the point at t, eased between keys"""
    if t <= keys[0][0]: return keys[0][1](t)
    for (a, pa), (b_, pb) in zip(keys, keys[1:]):
        if t <= b_: return pa(t).lerp(pb(t), sm((t - a) / max(b_ - a, 1)))
    return keys[-1][1](t)


# the dogs' cut points (set before the dogs are baked): beside it, at chest height of a leaping dog
CUT_PT = {-1: lambda: Vector((MX[CUT_W] - 0.95, -0.55, 0.85)), 1: lambda: Vector((MX[CUT_B] - 0.9, 0.55, 0.8))}
CHEST_FRONT = lambda t: MT["spine_03"][t] + Vector((-0.25, 0, -0.1))
ICP = {}                                          # where the intercom is each frame


def arm_events(side):
    """(weight fn, target fn) per event, in order; the hand goes to the target by the weight"""
    ev = []
    if side == -1:                                # takes the intercom: reach, grab, pull it into its chest
        ev.append((lambda t: env(t, IC_CREEP - 10, IC_CREEP + 20, IC_GONE - 2, IC_GONE + 12),
                   lambda t: seg_target([(IC_CREEP + 20, lambda t: shoulder(-1, t) + Vector((-0.9, 0.5, 0.2))), (IC_REACH, lambda t: P_IC + Vector((0.45, 0.2, 0.3))), (IC_GRAB, lambda t: P_IC + Vector((0.1, 0.0, 0.05))),
                                         (IC_GONE, CHEST_FRONT)], t)))
    else:                                         # the other one twitches up, fingers spread, then falls back
        ev.append((lambda t: env(t, IC_REACH - 4, IC_GRAB, IC_GRAB + 6, IC_GONE + 10),
                   lambda t: shoulder(1, t) + Vector((-0.6, 0.7, 0.1))))
    cf = CUT_W if side == -1 else CUT_B; cp = CUT_PT[side]()
    wind = cp + Vector((0.45, 0.55 * side, 0.75)); thru = cp + Vector((-0.35, -0.75 * side, -0.35))
    ev.append((lambda t, cf=cf: env(t, cf - 26, cf - 12, cf + 8, cf + 26),
               lambda t, cf=cf, cp=cp, wind=wind, thru=thru: seg_target([(cf - 12, lambda t: wind), (cf, lambda t: cp), (cf + 7, lambda t: thru)], t)))
    sh = "LeftArm" if side == -1 else "RightArm"     # takes Megumi: both arms shoot to his shoulders and hold on
    ev.append((lambda t: env(t, GRAB - 16, GRAB, 99998, 99999),
               lambda t, sh=sh: seg_target([(GRAB - 16, lambda t: shoulder(side, t) + Vector((-0.9, 0.45 * side, 0.55))),
                                            (GRAB, lambda t, sh=sh: HT_[sh][t] + Vector((0.04, 0.12 * side, 0.05)))], t)))
    return ev


ARM_W = 0.075


class LongArm:
    def __init__(self, name, side):
        self.side = side
        cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = ARM_W; cu.bevel_resolution = 2
        cu.resolution_u = 8; cu.use_fill_caps = True
        self.splines = []
        for k in range(4):                                       # the arm, then three long fingers
            sp = cu.splines.new("NURBS"); sp.points.add((5 if k == 0 else 3) - 1); sp.order_u = 3; sp.use_endpoint_u = True
            self.splines.append(sp)
        self.obj = bpy.data.objects.new(name, cu); S.collection.objects.link(self.obj)
        cu.materials.append(SKIN)
        self.ev = arm_events(side)
        self.hand = {}; self.elbow = {}

    def pose(self, t):
        s = shoulder(self.side, t); h = rest_hand(self.side, t)
        for w, tg in self.ev:
            k = w(t)
            if k > 1e-4: h = h.lerp(tg(t), k)
        d = h - s; L_ = max(d.length, 1e-3)
        out = Vector((0, self.side, 0)); up = Vector((0, 0, 1))
        bend = 0.32 * clamp(1.9 - L_ / 1.25, 0.15, 1.0)          # a long reach straightens the arm
        e = s.lerp(h, 0.45) + out * bend * 0.8 + up * bend * 0.5 + Vector((0.1, 0, 0))
        pts = [s, s.lerp(e, 0.55), e, e.lerp(h, 0.55), h]
        rad = [1.0, 0.85, 0.7, 0.55, 0.42]
        for p, (q, r) in zip(self.splines[0].points, zip(pts, rad)): p.co = (*q, 1); p.radius = r
        dirh = (h - e).normalized(); side_v = dirh.cross(up).normalized() if abs(dirh.z) < 0.95 else Vector((0, 1, 0))
        grip = 1.0 if t >= GRAB - 2 else (1.0 if IC_GRAB - 2 <= t <= IC_GONE else 0.0)
        for i, sp in enumerate(self.splines[1:]):
            spread = (i - 1) * 0.5
            f_dir = (dirh + side_v * spread * 0.6).normalized()
            curl = up * -0.1 * grip
            p0 = h; p1 = h + f_dir * 0.16 + side_v * spread * 0.04; p2 = h + f_dir * (0.3 - 0.12 * grip) + side_v * spread * 0.05 + curl
            for p, q, r in zip(sp.points, (p0, p1, p2), (0.42, 0.3, 0.08)): p.co = (*q, 1); p.radius = r
        self.hand[t] = h; self.elbow[t] = e

    def bake(self):
        for t in range(END + 1):
            self.pose(t)
            for sp in self.splines:
                for p in sp.points: p.keyframe_insert("co", frame=t); p.keyframe_insert("radius", frame=t)
            self.obj.hide_render = BLACK0 + 2 <= t; self.obj.keyframe_insert("hide_render", frame=t)


ARMS = [LongArm("ArmLow_l", -1), LongArm("ArmLow_r", 1)]
for a in ARMS: a.bake()
# the intercom: on its post, then in its hand, then gone into the dark of its chest
for t in range(END + 1):
    if t < IC_GRAB: p, s = P_IC.copy(), 1.0
    else: p, s = ARMS[0].hand[t] + Vector((0.0, 0.0, -0.05)), 1.0 - sm((t - (IC_GONE - 10)) / 10)
    ICP[t] = p; ic.location = p; ic.rotation_euler = (0, 0.6 * sm((t - IC_GRAB) / 10), 0); ic.scale = tuple(v * max(s, 1e-3) for v in (0.22, 0.1, 0.3))
    ic.keyframe_insert("location", frame=t); ic.keyframe_insert("rotation_euler", frame=t); ic.keyframe_insert("scale", frame=t)
    leds.default_value = (6.0 if (t // 8) % 2 == 0 else 1.0) * (t < IC_GRAB + 8); leds.keyframe_insert("default_value", frame=t)

# ---------------------------------------------------------------- the Divine Dogs (the 939 rig, one white, one black), as in megumi_vs_076.py
HIDE = Vector((0, 40, -30))


def dog_mats(tag, rgb):
    fur = K.pbr("DogFur" + tag, rgb, 0.55)
    return {"HoundSkin": fur, "HoundTooth": K.pbr("DogTooth" + tag, (0.85, 0.82, 0.75), 0.35), "HoundGum": K.pbr("DogGum" + tag, (0.08, 0.01, 0.01), 0.2),
            "HoundPit": K.pbr("DogPit" + tag, tuple(c * 0.5 for c in rgb), 0.5), "HoundRib": K.pbr("DogRib" + tag, tuple(c * 0.8 for c in rgb), 0.5),
            "HoundRidge": K.pbr("DogRidge" + tag, (0.25, 0.1, 0.6), 0.4)}


class Dog:
    def __init__(self, name, rgb, scale=0.8):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, "scp939.glb"))
        new = [o for o in bpy.data.objects if o not in before]
        self.n = {}
        for o in new:
            if o.type == "EMPTY": self.n[o.name.split(".")[0]] = o; o.rotation_mode = "XYZ"
        self.root = self.n["SCP939"]; self.root.name = name
        mats = dog_mats(name, rgb)
        for o in new:
            if o.type == "MESH":
                for s in o.material_slots: s.material = mats.get(s.material.name.split(".")[0] if s.material else "HoundSkin", mats["HoundSkin"])
        self.scale = scale; self.phase = 0.0; self.prev = None
        self.track = {k: {} for k in ("tip", "head", "snout", "chest", "body", "foot0", "foot1", "foot2", "foot3")}

    def set_pose(self, t, s, loc, yaw, pitch=0.0):
        ts = t / 30; n = self.n
        walk, cr, ph = s.get("walk", 0), s.get("crouch", 0), s.get("phase", self.phase)
        br = math.sin(ts * 4) * 0.012
        lun, jaw, lp = s.get("lunge", 0), s.get("jaw", 0), s.get("lookPitch", 0)
        shake = s.get("shake", 0) * math.sin(ts * 40) * 0.25
        n["body"].location = (0, 0, 0.78 - 0.22 * cr + abs(math.sin(ph)) * 0.03 * walk + br)
        n["body"].rotation_euler = (0.06 * cr - 0.12 * lun, -math.sin(ph) * 0.05 * walk, 0)
        n["neck"].rotation_euler = (0.25 * cr - lp * 0.5 + 0.12 * lun, 0, shake)
        n["head"].rotation_euler = (-lp * 0.4 - 0.1 * jaw, shake * 0.5, 0)
        n["jaw"].rotation_euler = (jaw * 0.95, 0, 0)
        for k in range(4):
            front = k < 2; off = (0, PI, PI * 0.5, PI * 1.5)[k]
            sw = math.sin(ph + off) * walk; lift = max(0, math.cos(ph + off)) * walk
            hip = sw * (0.6 if front else 0.55) + (-0.35 if front else 0.45) * cr - (0.3 if front else -0.2) * lun
            hip += (-0.9 if front else 0.9) * s.get("leap", 0)
            knee = (-lift * 0.55 + 0.7 * cr) if front else (lift * 0.65 - 0.55 * cr)
            n[f"hip{k}"].rotation_euler = (hip, 0, 0); n[f"knee{k}"].rotation_euler = (knee, 0, 0)
            n[f"foot{k}"].rotation_euler = (-(hip + knee) * 0.8, 0, 0)
        for i in range(6):
            n[f"tail{i}"].rotation_euler = ((-0.1 if i == 0 else 0.08) + 0.08 * math.sin(ts * 3 - i), 0, math.sin(ts * 4 - i * 0.7) * (0.15 + 0.15 * walk))
        r = self.root; r.location = loc; r.rotation_euler = (pitch, 0, yaw); r.scale = (self.scale,) * 3

    def points(self):
        bpy.context.view_layer.update()
        w = lambda k: self.n[k].matrix_world.translation.copy()
        tip, head, body, neck = w("tip"), w("head"), w("body"), w("neck")
        return {"tip": tip, "head": head, "snout": head.lerp(tip, 0.6), "chest": body.lerp(neck, 0.55), "body": body,
                "foot0": w("foot0"), "foot1": w("foot1"), "foot2": w("foot2"), "foot3": w("foot3")}

    def key(self, t):
        for o in [self.root] + [self.n[k] for k in self.n if k not in ("SCP939", "tip")]:
            o.keyframe_insert("rotation_euler", frame=t)
        self.root.keyframe_insert("location", frame=t); self.root.keyframe_insert("scale", frame=t)
        self.n["body"].keyframe_insert("location", frame=t)

    def point_offset(self, s, yaw, t, pt):
        self.set_pose(t, dict(s, phase=s.get("phase", self.phase), walk=s.get("walk", 0)), Vector((0, 0, 0)), yaw)
        return self.points()[pt]

    def bake(self, state):
        for t in range(END + 1):
            loc, yaw, s, gait, plant = state(t)
            s = dict(s); at = s.pop("at", None); loc = Vector(loc)
            if at and at[2] > 1e-3:
                loc = loc.lerp(Vector(at[1]) - self.point_offset(s, yaw, t, at[0]), at[2]); plant = False
            if self.prev is not None and (loc - self.prev).length < 0.5:
                self.phase += 2 * PI * (loc.xy - self.prev.xy).length / (1.15 * self.scale) * (1 if gait else 0)
            self.prev = loc
            s.setdefault("phase", self.phase); s.setdefault("walk", gait)
            self.set_pose(t, s, loc, yaw)
            if plant:
                pts = self.points(); low = min(pts[f].z for f in ("foot0", "foot1", "foot2", "foot3")) - 0.035
                self.root.location.z -= low
            self.key(t)
            for k, v in self.points().items(): self.track[k][t] = v


def yaw_to(a, b):
    d = b - a; return math.atan2(d.x, -d.y)


def pool_disc(name):
    return V.mesh_obj(name, lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=1.0), K.pbr(name + "M", (0.004, 0.003, 0.008), 0.12), smooth=False)


def dog_state(side, spawn_dt, bite_f, bite_target, cut_f, cut_pt):
    def st(t):
        r0, r1 = RISE + spawn_dt, RISE + spawn_dt + 28
        spawn = Vector((hx(RISE) + 0.55, 0.75 * side, 0))
        am = Vector((MX[t], 0, 0))
        wait_at = am + Vector((-1.0, 0.6 * side, 0)); back = am + Vector((-1.05, 0.95 * side, 0))
        if t < r0 - 1: return HIDE, FACE_R, {}, 0, False
        if t < r1:
            u = sm((t - r0) / (r1 - r0)); loc = spawn + Vector((0, 0, -1.25 * (1 - u)))
            return loc, FACE_R, {"crouch": 1 - u, "jaw": 0.4 * u}, 0, False
        run_end, rel = bite_f - 6, bite_f + 20
        if t < run_end:
            u = (t - r1) / (run_end - r1); p = spawn.lerp(wait_at, u)
            return p, yaw_to(spawn, wait_at), {"crouch": 0.15}, 1, True
        tgt = bite_target(min(t, rel))
        if t < rel + 12:
            k = sm((t - run_end) / 6) if t < rel else 1 - sm((t - rel) / 12)
            base = wait_at if t < rel else wait_at.lerp(back, sm((t - rel) / 12))
            s = {"lunge": k, "jaw": (0.9 * k if t < bite_f else 0.3) if t < rel else 0.5, "shake": 1.0 if bite_f < t < rel else 0.0, "crouch": 0.2}
            return base, yaw_to(base, tgt), dict(s, at=("snout", tgt, k)), 0, k < 1e-3
        lp = cut_f - 14
        if t < lp:
            return back, yaw_to(back, am), {"crouch": 0.45, "jaw": 0.35 + 0.15 * math.sin(t * 0.9), "lookPitch": 0.2}, 0, True
        if t <= cut_f:
            w = sm((t - lp) / 14)
            return back, yaw_to(back, am), {"crouch": 0.3 * (1 - w), "jaw": 0.9, "lunge": w, "leap": w, "at": ("chest", cut_pt, w)}, 0, w < 1e-3
        u = sm((t - cut_f) / 10); v = sm((t - cut_f - 8) / 20)
        drop = cut_pt + Vector((-0.45 * u, 0.25 * side * u, -(cut_pt.z - 0.75) * u - 1.4 * v))
        return back, yaw_to(back, am), {"crouch": 0.5 * u, "jaw": 0.5, "lunge": 1 - u, "leap": 1 - u, "at": ("chest", drop, 1.0)}, 0, False
    return st


DW, DB = Dog("DogWhite", (0.82, 0.82, 0.8)), Dog("DogBlack", (0.05, 0.05, 0.06))
DW.bake(dog_state(-1, 0, BITE_W, lambda t: MT["hand_r"][t].lerp(MT["spine_03"][t], 0.3), CUT_W, CUT_PT[-1]()))
DB.bake(dog_state(1, 6, BITE_B, lambda t: MT["calf_l"][t], CUT_B, CUT_PT[1]()))
DOGS = (DW, DB)
pools = [(pool_disc("PoolHero"), lambda t: HT_["Hips"][t] * Vector((1, 1, 0)) + Vector((0.2, 0, 0.004)), lambda t: 1.1 * env(t, SIGN + 10, RISE - 4, RISE + 40, RISE + 56))]
for d, dt, cut in ((DW, 0, CUT_W + 1), (DB, 6, CUT_B + 1)):
    pools.append((pool_disc("Pool" + d.root.name), lambda t, d=d: Vector((d.track["body"][min(max(t, RISE + 30), END)].x, d.track["body"][min(max(t, RISE + 30), END)].y, 0.005)) if t > RISE + 30 else d.track["body"][min(RISE + 34, END)] * Vector((1, 1, 0)) + Vector((0, 0, 0.005)),
                  lambda t, dt=dt, cut=cut: 0.75 * (env(t, RISE + dt - 6, RISE + dt, RISE + dt + 26, RISE + dt + 34) + env(t, cut - 4, cut + 2, cut + 22, cut + 30))))
for o, at, size in pools:
    for t in range(END + 1):
        o.location = at(t); s = max(size(t), 1e-3); o.scale = (s, s, 1); o.hide_render = s < 0.01
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- the shadow blast: charged in the hand, thrown, impact
P_HIT = MT["spine_03"][F_HIT].copy()
orb = V.Orb("Shadow", SHADOW, light_w=60, core_strength=4)
ORB = {}
for t in range(END + 1):
    c0, rel = F_HIT - CHARGE, F_HIT - FLY
    if t < c0: pos, rad = HAND[t], 0.0
    elif t < rel: pos, rad = HAND[t], 0.1 * sm((t - c0) / 14)
    elif t < F_HIT: pos, rad = HAND[rel].lerp(P_HIT, (t - rel) / FLY), 0.1
    else: pos, rad = P_HIT, 0.3 * (1 - sm((t - F_HIT) / 8))
    ORB[t] = pos.copy(); orb.key(t, pos, max(rad, 0.0), 1.0 + 1.5 * (t >= F_HIT))
fl = bpy.data.lights.new("Flash", "POINT"); fl.color = SHADOW
flash = bpy.data.objects.new("Flash", fl); S.collection.objects.link(flash); flash.location = P_HIT + Vector((0, -0.6, 0.3))
for t in range(END + 1): fl.energy = 1800 * math.exp(-(t - F_HIT) / 4) if t >= F_HIT else 0; fl.keyframe_insert("energy", frame=t)
K.puff("Dust", (P_HIT.x + 0.9, 0, 0.2), F_HIT + 10, END, size=1.4, dens=1.4, grow=18, fade=60)

# Megumi is gone with it after the blackout
for o in H.meshes:
    for t in (0, BLACK0 + 1, BLACK0 + 2):
        o.hide_render = t >= BLACK0 + 2; o.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- cameras (+ autocam fixes)
SH, MH = HT_["Head"], MT["Head"]
KC = lambda k: min(k, BLACK0 - 1)                 # after the lights go out they are gone (hidden far below): frame what was there
hpts = lambda k: [SH[KC(k)] + Vector((0, 0, 0.14)), SH[KC(k)] - Vector((0, 0, 0.8))]
mpts = lambda k: [MH[KC(k)] + Vector((0, 0, 0.16)), MT["pelvis"][KC(k)]]
apts = lambda k: [a.hand[KC(k)] for a in ARMS]
dpts = lambda k: [d.track["head"][k] for d in DOGS if d.track["body"][k].z > -0.3] + [d.track["body"][k] for d in DOGS if d.track["body"][k].z > 0.1]
both = lambda t: fk.pool(t, lambda k: hpts(k) + mpts(k), END)
EMPTY_PTS = [POSTER + Vector((-0.6, 0, 0.5)), POSTER + Vector((0.6, 0, -0.5)), Vector((P_IC.x, P_IC.y, 0.0)), Vector((P_IC.x, P_IC.y, 1.3)), Vector((0.6, 0, 0))]


def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]
    if kind == "open": return fk.fit(fk.pool(t, lambda k: hpts(k) + [P_IC, P_IC - Vector((0, 0, 1.0))], END), lens, -0.25 + 0.15 * u, 0.15, dmin=2.2)
    if kind == "icgrab": return fk.fit(fk.pool(t, lambda k: [ICP[k], P_IC + Vector((0, 0, 0.3))] + mpts(k) + apts(k), END), lens, 0.25 - 0.1 * u, 0.15, dmin=3.0)
    if kind == "reveal": return fk.fit(fk.pool(t, lambda k: mpts(k) + apts(k), END), lens, 0.3 - 0.2 * u, -0.1, dmin=2.4)
    if kind == "two": return fk.fit(both(t), lens, 0.2 - 0.25 * u, 0.1)
    if kind == "two2": return fk.fit(both(t), lens, -0.25 + 0.3 * u, 0.15)
    if kind == "walkin": return fk.fit(fk.pool(t, lambda k: hpts(k) + mpts(k) + apts(k), END), lens, 0.15 - 0.2 * u, 0.12, dmin=2.6)
    if kind == "ots": return fk.fit(both(t), lens, -0.8 + 0.2 * u, 0.12)
    if kind == "summon": return fk.fit(fk.pool(t, lambda k: hpts(k) + [HAND[k]], END), lens, -0.45 + 0.25 * u, 0.0, dmin=1.3)
    if kind == "dogs": return fk.fit(fk.pool(t, lambda k: hpts(k) + dpts(k) + [HT_["Hips"][k] + Vector((0.55, 0.75, 0)), HT_["Hips"][k] + Vector((0.55, -0.75, 0))], END), lens, -0.25 + 0.15 * u, 0.05, dmin=2.2)
    if kind == "chase": return fk.fit(fk.pool(t, lambda k: mpts(k) + dpts(k), END), lens, 0.25 - 0.2 * u, 0.2, dmin=2.4)
    if kind == "bite": return fk.fit(fk.pool(t, lambda k: mpts(k) + dpts(k), END), lens, 0.65 - 0.2 * u, 0.05, dmin=1.8)
    if kind == "swat": return fk.fit(fk.pool(t, lambda k: mpts(k) + dpts(k) + apts(k), END), lens, 0.35 + 0.15 * u, 0.1, dmin=2.4)
    if kind == "charge": return fk.fit(fk.pool(t, lambda k: hpts(k) + [HAND[k]], END), lens, -0.6 + 0.25 * u, 0.0, dmin=1.2)
    if kind == "impact": return fk.fit(fk.pool(t, lambda k: mpts(k) + [MX[k] * AXIS + Vector((0.8, 0, 0.3))], END), lens, 0.5 - 0.15 * u, 0.15)
    if kind == "down": return fk.fit(fk.pool(t, lambda k: mpts(k) + [MT["foot_l"][k], MT["hand_r"][k]] + apts(k), END), lens, 0.25 + 0.2 * u, 0.6, dmin=2.0)
    if kind == "getup": return fk.fit(fk.pool(t, lambda k: mpts(k) + apts(k) + [Vector((MX[k], 0, 1.9))], END), lens, -0.15 + 0.3 * u, 0.35, dmin=2.2)
    if kind == "speak": return fk.fit(fk.pool(t, lambda k: [SH[k] + Vector((0, 0, 0.14)), SH[k] - Vector((0, 0, 0.45))], END), lens, -0.35 + 0.15 * u, 0.0, dmin=1.0)
    if kind == "launch": return fk.fit(both(t), lens, 0.15 - 0.15 * u, 0.15)                     # side on, close: it turns on him (an over-the-shoulder put a pillar in the way)
    if kind == "taken": return fk.fit(fk.pool(t, lambda k: hpts(k) + apts(k), END, w=3), lens, -0.3 + 0.15 * u, 0.1, dmin=1.8)
    if kind == "drag": return fk.fit(fk.pool(t, lambda k: hpts(k) + mpts(k) + apts(k), END), lens, 0.2 + 0.1 * u, 0.15, dmin=2.6)
    if kind == "empty": return fk.fit(EMPTY_PTS, lens, -0.05 + 0.1 * u, 0.1, dmin=3.0)
    return loc, look


cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
HEADS = {"H": lambda t: SH[KC(t)] + Vector((0, 0, 0.06)), "M": lambda t: MH[KC(t)] + Vector((0, 0, 0.06))}
avoid = lambda t: [(HT_["Hips"][t], 0.5), (SH[t], 0.3), (MT["pelvis"][t], 0.45), (MT["spine_03"][t], 0.4), (MH[t], 0.35),
                   (Vector((P_IC.x, P_IC.y, 0.8)), 0.3)] + \
                  [(d.track["body"][t], 0.55) for d in DOGS if d.track["body"][t].z > -0.5] + [(Vector((POSTER.x, 2.4, 1.7)), 0.5)]
keep = lambda i, t: [HEADS[c](t) for c in SHOTS[i][3]]
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=keep)
for f in fixes: print("  autocam:", f)
cam = K.camera(cam_shots, END, override=ov, shakes=SHAKES)

# ---------------------------------------------------------------- beats.json (for beat_sfx.py)
os.makedirs(OUT, exist_ok=True)
xs, walks = m_plan(SPOTS)
FX = [{"file": "sfx100/machine_02.ogg", "frame": 0, "gain": 0.06, "rate": 0.7, "lp": 9, "pan": 0.2},          # intercom hum
      {"file": "sfx100/noise_01.ogg", "frame": IC_GRAB - 2, "gain": 0.12, "rate": 1.0, "pan": 0.25},         # static as it's ripped out
      {"file": "sfx100/metal_04.ogg", "frame": IC_GRAB, "gain": 0.16, "rate": 0.9, "pan": 0.25},
      {"file": "sfx100/weird_02.ogg", "frame": IC_CREEP, "gain": 0.08, "rate": 0.6, "lp": 5, "pan": 0.3},
      {"file": "sfx100/weird_03.ogg", "frame": IN0 + 6, "gain": 0.08, "rate": 0.55, "lp": 7, "pan": 0.2},
      {"file": "creature/howl.ogg", "frame": RISE + 4, "gain": 0.1, "rate": 1.15, "pan": -0.2},
      {"file": "creature/barking_01.ogg", "frame": RISE + 40, "gain": 0.09, "pan": -0.1},
      {"file": "creature/eat_02.ogg", "frame": BITE_W, "gain": 0.16, "pan": 0.1},
      {"file": "creature/eat_03.ogg", "frame": BITE_B, "gain": 0.16, "pan": 0.1},
      {"file": "swish/swishes/swish-4.wav", "frame": CUT_W - 5, "gain": 0.22, "rate": 0.6, "pan": 0.15},
      {"file": "swish/swishes/swish-6.wav", "frame": CUT_B - 5, "gain": 0.22, "rate": 0.6, "pan": 0.15},
      {"file": "sfx100/slam_02.ogg", "frame": CUT_W, "gain": 0.14, "rate": 0.9, "pan": 0.1},
      {"file": "sfx100/slam_03.ogg", "frame": CUT_B, "gain": 0.14, "rate": 0.9, "pan": 0.1},
      {"file": "creature/hurt_02.ogg", "frame": CUT_W + 1, "gain": 0.1, "rate": 1.3, "pan": 0.0},
      {"file": "creature/hurt_04.ogg", "frame": CUT_B + 1, "gain": 0.1, "rate": 1.2, "pan": 0.0},
      {"file": "sfx100/splash_01.ogg", "frame": RISE, "gain": 0.1, "rate": 0.6, "lp": 9, "pan": -0.2},
      {"file": "sfx100/splash_01.ogg", "frame": CUT_W + 12, "gain": 0.08, "rate": 0.6, "lp": 9},
      {"file": "sfx100/splash_01.ogg", "frame": CUT_B + 12, "gain": 0.08, "rate": 0.6, "lp": 9},
      {"file": "sfx100/weird_04.ogg", "frame": SPEAK + 40, "gain": 0.12, "rate": 0.5, "lp": 5, "pan": 0.2},  # it turns
      {"file": "swish/swishes/swish-9.wav", "frame": GRAB - 6, "gain": 0.25, "rate": 0.55, "pan": 0.0},
      {"file": "sfx100/slam_05.ogg", "frame": GRAB, "gain": 0.2, "rate": 0.8, "pan": 0.0},
      {"file": "creature/grunt_03.ogg", "frame": GRAB + 2, "gain": 0.08, "rate": 1.3, "pan": -0.1},
      {"file": "sfx100/switch_01.ogg", "frame": BLACK0, "gain": 0.16, "pan": 0.0},
      {"file": "sfx100/switch_02.ogg", "frame": BLACK1, "gain": 0.16, "pan": 0.0},
      {"file": "creature/grunt_03.ogg", "frame": GETUP + 10, "gain": 0.08, "rate": 0.6, "pan": 0.15}]
LINES = [{"file": "ic1.wav", "frame": 2, "gain": 0.4, "pan": 0.25},          # "Log entry. SCP-2521 is a black, thin-" (cut off as it is grabbed)
         {"file": "meg1.wav", "frame": SIGN + 4, "gain": 0.4, "pan": -0.15},  # "Divine Dogs."
         {"file": "meg2.wav", "frame": SPEAK, "gain": 0.4, "pan": -0.15}]     # "What are you? Black... long arms..."
json.dump({"end": END, "fps": 30, "fly": FLY, "charge": CHARGE, "finisher": FIN,
           "beats": [{k: v for k, v in b.items()} for b in B.values()],
           "walks": [{"a": a, "b": b_, "who": "M"} for a, b_, _ in walks],
           "fx": FX, "lines": LINES}, open(os.path.join(OUT, "beats.json"), "w"), indent=1)


# ---------------------------------------------------------------- check
def check():
    bad = []
    for b in B.values():
        if b["bone"] == "HAND":
            d0 = (ORB[F_HIT - FLY] - HAND[F_HIT - FLY]).length; d1 = (ORB[F_HIT] - MT["spine_03"][F_HIT]).length
            print(f"  {b['name']}: leaves the hand {d0:.2f} m, hits {d1:.2f} m from the chest")
            if d0 > 0.2 or d1 > 0.3: bad.append(f"{b['name']}: not from the hand / misses")
            continue
        d = contact(b["name"])
        print(f"  contact {b['name']} @{b['hit']}: {d:.2f} m  (spot {SPOTS[b['name']]:.2f})")
        if d > 0.3: bad.append(f"{b['name']} misses ({d:.2f} m)")
    for d, f, tgt in ((DW, BITE_W, lambda t: MT["hand_r"][t].lerp(MT["spine_03"][t], 0.3)), (DB, BITE_B, lambda t: MT["calf_l"][t])):
        e = (d.track["snout"][f] - tgt(f)).length; print(f"  bite {d.root.name} @{f}: snout {e:.2f} m from the target")
        if e > 0.12: bad.append(f"{d.root.name} bite misses ({e:.2f})")
    for d, f, a in ((DW, CUT_W, ARMS[0]), (DB, CUT_B, ARMS[1])):
        e = min(min((d.track[k][f] - a.hand[f]).length, fk.seg_dist(d.track[k][f], a.elbow[f], a.hand[f])) for k in ("chest", "head", "body"))
        print(f"  swat {d.root.name} @{f}: its hand {e:.2f} m from the dog")
        if e > 0.3: bad.append(f"swat {d.root.name} misses ({e:.2f})")
    e = (ARMS[0].hand[IC_GRAB] - P_IC).length; print(f"  intercom grab @{IC_GRAB}: hand {e:.2f} m from it")
    if e > 0.25: bad.append("intercom grab misses")
    for a, sh in ((ARMS[0], "LeftArm"), (ARMS[1], "RightArm")):
        e = max((a.hand[t] - HT_[sh][t]).length for t in range(GRAB, BLACK0)); print(f"  grab {a.obj.name}: hand up to {e:.2f} m from his shoulder")
        if e > 0.3: bad.append(f"grab {a.obj.name} lets go ({e:.2f})")
    bad += fk.teleports({"hero": {t: p for t, p in HT_["Hips"].items() if t < BLACK0}, "monster": {t: p for t, p in MT["pelvis"].items() if t <= F_HIT}}, END)
    bad += fk.teleports({"monster thrown": {t: p for t, p in MT["pelvis"].items() if F_HIT <= t < BLACK0}}, END, maxd=0.45)
    bad += fk.teleports({a.obj.name: {t: p for t, p in a.hand.items() if t < BLACK0} for a in ARMS}, END, maxd=0.45)
    bad += fk.teleports({d.root.name: {t: p for t, p in d.track["body"].items() if RISE + 30 <= t <= CUT_B - 2} for d in DOGS}, END, maxd=0.25)
    bad += fk.feet("hero", HT_["LeftFoot"], HT_["RightFoot"], range(GRAB))
    bad += fk.feet("monster", MT["foot_l"], MT["foot_r"], range(F_HIT), hi=0.3)
    bad += fk.overlap({k: HT_[k] for k in ("Spine2", "Hips", "Head")}, {k: MT[k] for k in ("spine_03", "pelvis", "Head")}, range(BLACK0))
    for d in DOGS:
        bad += fk.overlap({"dog": d.track["body"]}, {k: MT[k] for k in ("spine_03", "pelvis")}, range(RISE + 30, CUT_B), r=0.35, what=f"{d.root.name} inside it")
        bad += fk.overlap({"dog": d.track["body"]}, {k: HT_[k] for k in ("Spine2", "Hips")}, range(RISE + 30, CUT_B), r=0.35, what=f"{d.root.name} inside Megumi")
        bad += fk.overlap({"dog": d.track["body"]}, {"post": {t: Vector((P_IC.x, P_IC.y, 0.7)) for t in range(END + 1)}}, range(RISE + 30, CUT_B + 30), r=0.35, what=f"{d.root.name} inside the post")
    bad += fk.overlap({"w": DW.track["body"]}, {"b": DB.track["body"]}, range(RISE + 30, CUT_W), r=0.5, what="dogs inside each other")
    bad += [f"crossed over @{t}" for t in range(BLACK0) if MX[t] < hx(t) + 0.55]
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], HEADS, END)
    bad += fk.camera_inside(S, cam, avoid, END)
    tracks = {**{f"h{k}": HT_[k] for k in TRACK}, **{f"m{k}": MT[k] for k in MBONES}, **{f"d{d.root.name}": d.track["head"] for d in DOGS},
              **{a.obj.name: a.hand for a in ARMS}}
    bad += fk.still(S, cam, tracks, END)
    fk.report(bad)


if MODE == "check": check()
else:
    K.render(MODE, OUT, "m2521", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

"""Fight template: copy this file for a new vs fight and edit the BEAT SHEET (and the set / the opponent's look).

What the kit does for you (fightkit.py):
  - spacing: the opponent is placed so every strike lands (solved, not hand-tuned)
  - cameras: each shot frames its subjects; autocam pushes the camera out of bodies, backs it off until every face is
    in frame and gives still shots a slow push-in
  - checks: hits that miss, the blast not leaving the hand, teleports, feet, bodies inside each other, framing,
    camera inside a body or under the floor, still stretches. Get `check` to 0 before rendering.
  - beats.json (written by every mode): the beat sheet with real frames, for beat_sfx.py (the soundtrack)

  ~/blendervenv/bin/python fight_template.py -- check|preview|motion|final OUT MODELS [frames | a-b]
    check    no render: solve, bake, print every glitch
    preview  a few small stills;  motion  every frame, small and fast -> OUT/tmpl_motion.mp4 (~13 min for 30 s)
    final    720x1280; VS_TWOS=1 renders on twos (half the time, anime style); cut frames are redone without blur
  MODELS holds yuji/yuji.fbx (bash ../jjk/get_models.sh ~/jjk_models).
"""
import bpy, sys, os, math, json
from mathutils import Vector, Quaternion
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vslib as K
import fightkit as fk
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
A = K.clips()
PI = math.pi
AXIS = Vector((1, 0, 0))                 # the fight axis: the hero at x = 0 faces +X, the opponent faces -X
FACE_R, FACE_L = PI / 2, -PI / 2
WALK_V = 0.039                           # Zombie_Walk_Fwd_Loop ground speed (m/frame at clip speed 1)
BLUE = (0.35, 0.65, 1.0)

# ================================================================ BEAT SHEET (edit this)
# name, impact frame, attacker (H hero / M monster), clip, clip frame of the impact, speed, striking bone, target bone,
# reaction clip of the one hit, push back (m) after the hit. "a+b" = a sweep (a claw, a slash) with either bone.
# "HAND" = an energy attack from the hero's hand
# (it charges in the hand for CHARGE frames and flies FLY frames). Only the last beat may knock anyone down.
# Hero clips can be library moves (moves/README.md): give None as the impact frame and it is read from the move.
# The hero's library moves are chained with moves.lib.Seq: fight stance underneath, no sliding back, mirrored
# automatically when the other hand/foot continues the stance better (the striking bone follows). To force a hand, name
# the version you want ("mc_straight_r_mirror@anime" is the left-hand one) and pass mirror=False in SEQ.play below.
BEATS = [
    ("jab",   72,  "H", "mc_jab_l@anime",      None, 1.0, "LeftHand",  "Head",     "Hit_Head",      0.05),
    ("cross", 90,  "H", "mc_straight_r@anime", None, 1.0, "RightHand", "spine_03", "Hit_Chest",     0.18),
    ("claw",  132, "M", "Zombie_Scratch",      14,   1.0, "hand_l+hand_r", "Spine2", "hk_react_gut", 0.15),
    ("hook",  172, "H", "mc_haymaker_r@anime", None, 1.0, "RightHand", "Head",     "Hit_Head",      0.35),
    ("blast", 236, "H", "Spell_Simple_Shoot",  3,    1.0, "HAND",      "spine_03", "Hit_Knockback", 1.4),
]
CHARGE, FLY = 30, 4
START_X = 3.2                            # where the opponent walks in from
END = 300
SHOTS = [  # (first frame, kind, lens, subjects to keep in frame: H hero, M monster)
    (0,   "wide",   22, "HM"),
    (58,  "two",    24, "HM"),
    (118, "ots",    24, "HM"),
    (158, "two",    26, "HM"),
    (196, "charge", 30, "H"),
    (232, "impact", 20, "M"),
    (262, "final",  28, "H"),
]
SHAKES = ((72, 0.012, 3), (90, 0.018, 3), (132, 0.02, 4), (172, 0.03, 4), (236, 0.07, 7))
# ================================================================

S.render.fps = 30; S.frame_start, S.frame_end = 0, END
import lib as M                          # the move library (vslib.clips() put moves/ on the path)
def _lib(key): return os.path.exists(os.path.join(M.DATA, key.partition("@")[0].replace(M.MIRROR, "") + ".json"))
B = {b[0]: dict(zip(("name", "hit", "who", "clip", "peak", "speed", "bone", "target", "react", "push"), b)) for b in BEATS}
for b in B.values():
    if b["peak"] is None: nm, _, st = b["clip"].partition("@"); b["peak"] = M.contact(nm, st or None)
    b["start"] = b["hit"] - round(b["peak"] / b["speed"])
FIN = BEATS[-1][0]
strip_s, bg = K.hall(key=0.9)

# ---------------------------------------------------------------- the hero
H = K.Hero(os.path.join(MODELS, "yuji", "yuji.fbx"), 1.78, "Hero")
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot", "LeftArm", "RightArm"]
if "mixamorig:LeftHandMiddle2" in H.bname: TRACK.append("LeftHandMiddle2")
SEQ = M.Seq(A, H.src)                    # fight stance loop underneath; library moves chain with root motion
HB = SEQ.layers
SWAP = lambda n: n.replace("Left", "@").replace("Right", "Left").replace("@", "Right")
for b in sorted(B.values(), key=lambda b: b["hit"]):
    if b["who"] == "H":
        a0, h = b["start"], b["hit"]
        if b["bone"] == "HAND":                  # raise the hand, hold the charge, release
            HB += [(L.clip(A["Spell_Simple_Enter"], h - CHARGE - 12), lambda t, h=h: env(t, h - CHARGE - 13, h - CHARGE - 10, h - CHARGE, h - CHARGE + 2)),
                   (L.clip(A["Spell_Simple_Idle_Loop"], h - CHARGE, loop=True), lambda t, h=h: env(t, h - CHARGE, h - CHARGE + 2, h - FLY - 4, h - FLY - 2)),
                   (L.clip(A[b["clip"]], h - FLY - b["peak"]), lambda t, h=h: env(t, h - FLY - 4, h - FLY - 2, h + 12, h + 24))]
        elif _lib(b["clip"]):                    # a library move: chained (and mirrored if that fits the stance)
            SEQ.play(b["clip"], a0, speed=b["speed"], blend_out=10)
            used = SEQ.items[-1]["key"]
            if used != b["clip"]:
                b["clip"] = used; b["bone"] = "+".join(SWAP(x) for x in b["bone"].split("+"))
        else:
            HB.append((L.clip(A[b["clip"]], a0, speed=b["speed"]), lambda t, a0=a0, h=h: env(t, a0 - 2, a0 + 1, h + 8, h + 16)))
    else:                                        # the hero is hit
        h = b["hit"]
        if _lib(b["react"]): SEQ.play(b["react"], h, blend_in=2, blend_out=10)
        else: HB.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1, h + 8, h + 16)))
print("hero moves:", ", ".join(it["key"] for it in SEQ.items))
H_PUSH = [(b["hit"], b["push"]) for b in B.values() if b["who"] == "M"]
hx = lambda t: -sum(p * sm((t - h) / 8) for h, p in H_PUSH)
H.drive(HB, SEQ.path(lambda t: (hx(t), 0, 0, FACE_R)), END, track=TRACK)
HT_ = H.track
_hand = HT_.get("LeftHandMiddle2", HT_["LeftHand"])
HAND = {t: _hand[t] + AXIS * (0.1 if "LeftHandMiddle2" in HT_ else 0.18) for t in range(END + 1)}

# ---------------------------------------------------------------- the opponent: a mannequin brute (swap in your SCP)
scp = K.mannequin("Brute", K.pbr("BruteSkin", (0.22, 0.2, 0.19), 0.6))
MB0 = [(L.clip(A["Zombie_Idle_Loop"], 0, loop=True), lambda t: 1)]
MBONES = ("pelvis", "spine_03", "Head", "hand_l", "hand_r", "foot_l", "foot_r")
MT = {k: {} for k in MBONES}


def m_plan(spots):
    """the opponent's x per frame and its walks: it stands at spots[beat] at each impact, is pushed back after it,
    and walks (feet matched to the ground speed) to its next spot"""
    keys = [(0, START_X)]
    for b in BEATS:
        nm, h = b[0], b[1]
        arrive = B[nm]["start"] - (CHARGE + 14 if B[nm]["bone"] == "HAND" else 4)
        keys.append((arrive, spots[nm]))
        keys.append((h, spots[nm]))
        if B[nm]["who"] == "H": keys.append((h + (22 if nm == FIN else 10), spots[nm] + B[nm]["push"]))
    xs, walks = {}, []
    for (a, xa), (b_, xb) in zip(keys, keys[1:]):
        b_ = max(b_, a + 1)
        is_walk = xb < xa - 0.03                 # moving towards the hero = a walk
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
        spd = d / (b_ - a) / WALK_V
        layers.append((L.clip(A["Zombie_Walk_Fwd_Loop"], a, loop=True, speed=spd), lambda t, a=a, b_=b_: env(t, a - 3, a + 3, b_ - 3, b_ + 3)))
    for b in B.values():
        h = b["hit"]
        if b["who"] == "M":
            layers.append((L.clip(A[b["clip"]], b["start"], speed=b["speed"]), lambda t, a0=b["start"], h=h: env(t, a0 - 4, a0, h + 14, h + 24)))
        elif b["name"] == FIN:
            layers.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1)))
        else:
            layers.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1, h + 8, h + 16)))
    L.bake(scp, layers, 0, END)
    K.bake_path(scp, lambda t: (xs[t], 0, 0, FACE_L), END)
    for t in range(END + 1):
        S.frame_set(t); bpy.context.view_layer.update()
        for k in MBONES: MT[k][t] = scp.matrix_world @ scp.pose.bones[k].head
    return xs


def strike_pts(nm):
    """the striking bone(s) and the body parts it may land on"""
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
    if b["bone"] == "HAND": return (body[0][b["hit"]] - HAND[b["hit"] - FLY]).dot(AXIS) - 1.2   # the blast: thrown from ~1.2 m
    if "+" in b["bone"]: return contact(nm) - 0.26 + GOAL                 # a sweep: passes within 0.26 m
    axis = AXIS if b["who"] == "H" else -AXIS                              # a punch: how far short along the axis
    return min(fk.axis_miss(hd, part, b["hit"], axis) for hd in hands for part in body)


GOAL = -0.04                                    # a little past the bone: the fist stops at the skin
guess = {b[0]: 0.8 for b in BEATS}; guess[FIN] = 1.6
SPOTS = fk.solve_spacing(guess, bake_m, measure, goal=GOAL)
MX = bake_m(SPOTS)

# ---------------------------------------------------------------- the energy attack: charged in the hand, thrown, impact
fb = B[FIN]; F_HIT = fb["hit"]; P_HIT = MT["spine_03"][F_HIT].copy()
orb = V.Orb("Blast", BLUE, light_w=60, core_strength=5)
ORB = {}
for t in range(END + 1):
    c0, rel = F_HIT - CHARGE, F_HIT - FLY
    if t < c0: pos, rad = HAND[t], 0.0
    elif t < rel: pos, rad = HAND[t], 0.1 * sm((t - c0) / 14)
    elif t < F_HIT: pos, rad = HAND[rel].lerp(P_HIT, (t - rel) / FLY), 0.1
    else: pos, rad = P_HIT, 0.28 * (1 - sm((t - F_HIT) / 8))
    ORB[t] = pos.copy(); orb.key(t, pos, max(rad, 0.0), 1.0 + 1.5 * (t >= F_HIT))
fl = bpy.data.lights.new("Flash", "POINT"); fl.color = BLUE
flash = bpy.data.objects.new("Flash", fl); S.collection.objects.link(flash); flash.location = P_HIT + Vector((0, -0.6, 0.3))
for t in range(END + 1): fl.energy = 1800 * math.exp(-(t - F_HIT) / 4) if t >= F_HIT else 0; fl.keyframe_insert("energy", frame=t)
K.puff("Dust", (P_HIT.x + 0.8, 0, 0.2), F_HIT + 10, END, size=1.4, dens=1.4, grow=18, fade=60)

# ---------------------------------------------------------------- cameras (+ autocam fixes)
SH, MH = HT_["Head"], MT["Head"]
hpts = lambda k: [SH[k] + Vector((0, 0, 0.14)), SH[k] - Vector((0, 0, 0.8))]
mpts = lambda k: [MH[k] + Vector((0, 0, 0.14)), MT["pelvis"][k]]
both = lambda t: fk.pool(t, lambda k: hpts(k) + mpts(k), END)


def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]
    if kind == "wide": return fk.fit(both(t), lens, 0.45 - 0.3 * u, 0.2, dmin=3.0)
    if kind == "two": return fk.fit(both(t), lens, 0.2 - 0.25 * u, 0.1)
    if kind == "ots": return fk.fit(both(t), lens, -0.8 + 0.2 * u, 0.12)
    if kind == "charge": return fk.fit(fk.pool(t, lambda k: hpts(k) + [HAND[k]], END), lens, -0.6 + 0.25 * u, 0.0, dmin=1.2)
    if kind == "impact": return fk.fit(fk.pool(t, lambda k: mpts(k) + [P_HIT + Vector((0.8, 0, 0))], END), lens, 0.5 - 0.15 * u, 0.15)
    if kind == "final": return fk.fit(fk.pool(t, hpts, END), lens, -0.3 + 0.4 * u, 0.05, dmin=1.4)
    return loc, look


cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
HEADS = {"H": lambda t: SH[t] + Vector((0, 0, 0.06)), "M": lambda t: MH[t] + Vector((0, 0, 0.06))}
avoid = lambda t: [(HT_["Hips"][t], 0.5), (SH[t], 0.3), (MT["pelvis"][t], 0.45), (MT["spine_03"][t], 0.4), (MH[t], 0.35)]
keep = lambda i, t: [HEADS[c](t) for c in SHOTS[i][3]]
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=keep)
for f in fixes: print("  autocam:", f)
cam = K.camera(cam_shots, END, override=ov, shakes=SHAKES)

# ---------------------------------------------------------------- beats.json: the beat sheet with real frames (for beat_sfx.py)
os.makedirs(OUT, exist_ok=True)
xs, walks = m_plan(SPOTS)
json.dump({"end": END, "fps": 30, "fly": FLY, "charge": CHARGE, "finisher": FIN,
           "beats": [{k: v for k, v in b.items()} for b in B.values()],
           "walks": [{"a": a, "b": b_, "who": "M"} for a, b_, _ in walks],
           "lines": []}, open(os.path.join(OUT, "beats.json"), "w"), indent=1)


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
    bad += fk.teleports({"hero": HT_["Hips"], "monster": {t: p for t, p in MT["pelvis"].items() if t <= F_HIT}}, END)
    bad += fk.teleports({"monster thrown": {t: p for t, p in MT["pelvis"].items() if t >= F_HIT}}, END, maxd=0.45)
    bad += fk.feet("hero", HT_["LeftFoot"], HT_["RightFoot"], range(END + 1))
    bad += fk.feet("monster", MT["foot_l"], MT["foot_r"], range(F_HIT), hi=0.3)
    bad += fk.overlap({k: HT_[k] for k in ("Spine2", "Hips", "Head")}, {k: MT[k] for k in ("spine_03", "pelvis", "Head")}, range(END + 1))
    bad += [f"crossed over @{t}" for t in range(END + 1) if MX[t] < hx(t) + 0.45]
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], HEADS, END)
    bad += fk.camera_inside(S, cam, avoid, END)
    tracks = {**{f"h{k}": HT_[k] for k in TRACK}, **{f"m{k}": MT[k] for k in MBONES}}
    bad += fk.still(S, cam, tracks, END)
    fk.report(bad)


if MODE == "check": check()
else:
    K.render(MODE, OUT, "tmpl", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

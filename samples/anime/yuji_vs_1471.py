"""Yuji Itadori vs SCP-1471 "MalO" (built on fight_template.py + fightkit.py + the move library).

A phone on the floor keeps taking photos; in a flash, MalO is there (a tall black shaggy thing with a canid skull).
Yuji boxes it with real motion-capture moves (jab, cross, roundhouse). It answers with the thing it does best: in the
next flash there are four of it around him. Yuji closes his eyes ("I don't need to see you"), blocks the real one,
and goes to work: one-two, front kick, Divergent Fist (the second, late impact of cursed energy) and BLACK FLASH.
MalO is gone in the next flash. The phone buzzes. One last flash: it's standing right behind him.

What's new here (what the move library and the feet work taught):
  - both fighters use library moves: Yuji's strikes are chained with moves.lib.Seq (fight stance underneath, root
    motion, auto-mirrored to the hand that continues his stance); MalO's hit reactions are hand-keyed library flinches
    (face / gut / side / stagger), not the same fall-over clip every time
  - the feet pass (vslib.bake_feet) runs on MalO too: planted soles, no skating, through walks and reactions
  - MalO's strike frames are measured from the clip (peak of the hand), not typed in

  ~/blendervenv/bin/python yuji_vs_1471.py -- check|preview|motion|final OUT MODELS [frames | a-b]
  MODELS holds yuji/yuji.fbx (bash ../jjk/get_models.sh ~/jjk_models).
"""
import bpy, bmesh, sys, os, math, json, random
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
CE_BLUE = (0.35, 0.6, 1.0)
BF_RED = (1.0, 0.08, 0.05)
MSCALE = 1.16                                    # MalO: about 2.1 m tall

# ================================================================ BEAT SHEET
# name, impact frame, attacker, clip, clip frame of the impact (None: read it from the move / measure it), speed,
# striking bone, target bone, reaction of the one hit, push back (m)
BEATS = [
    ("jab",     160, "H", "mc_jab_l@anime",        None, 1.0, "LeftHand",      "spine_03",     "hk_react_face",   0.08),
    ("cross",   178, "H", "mc_straight_r@anime",   None, 1.0, "RightHand",     "spine_03", "hk_react_gut",    0.22),
    ("claw",    222, "M", "Zombie_Scratch",        14,   1.0, "hand_l+hand_r", "Spine2",   "hk_block_hit",    0.2),
    ("kick",    262, "H", "mc_roundhouse_r@anime", None, 1.0, "RightFoot",     "spine_01", "hk_react_side_l", 0.35),
    ("claw2",   446, "M", "Zombie_Scratch",        14,   1.0, "hand_l+hand_r", "Spine2",   "hk_block_hit",    0.18),
    ("onetwo",  486, "H", "mc_one_two@anime",      None, 1.0, "RightHand",     "spine_03",     "hk_react_face",   0.15),
    ("fkick",   524, "H", "mc_front_kick_r@anime", None, 1.0, "RightFoot",     "spine_01", "Hit_Chest",       0.45),
    ("hook",    570, "M", "Sword_Attack",          9,    1.0, "hand_r",        "Head",     "hk_react_face",   0.28),
    ("diverge", 616, "H", "mc_lunge_punch@anime",  None, 1.0, "RightHand",     "spine_03", "hk_stagger",      0.5),
    ("bflash",  700, "H", "mc_straight_r@anime",   None, 1.0, "RightHand",     "spine_03",     "Hit_Knockback",   1.5),
]
FLASH = [8, 20, 34, 300, 396, 760, 905, 940]          # the phone's camera flashes (MalO appears / multiplies / leaves / is back)
APPEAR, COPIES, GONE, BACK = 34, (300, 396), 760, 905
WAIT = {"jab": 118, "claw2": 410}                # MalO holds its spot until these frames, then walks in
START_X = 3.3
END = 990
DIVERGE_LATE = 6                                 # Divergent Fist: the cursed energy lands this many frames after the fist
SHOTS = [  # (first frame, kind, lens, subjects to keep in frame: H Yuji, M MalO, P the phone)
    (0,   "open",   22, "P"),
    (44,  "malo",   40, "M"),
    (78,  "yuji",   34, "H"),
    (126, "two",    24, "HM"),
    (154, "ots",    24, "HM"),
    (198, "two",    26, "HM"),
    (238, "low",    22, "HM"),
    (284, "copies", 20, "H"),
    (330, "eyes",   38, "H"),
    (374, "two2",   24, "HM"),
    (420, "ots",    24, "HM"),
    (500, "two",    26, "HM"),
    (548, "takes",  28, "H"),
    (590, "two2",   24, "HM"),
    (644, "charge", 32, "H"),
    (694, "impact", 20, "M"),
    (728, "down",   26, "M"),
    (782, "phone",  40, "P"),
    (846, "final",  30, "H"),
]
SHAKES = ((160, 0.012, 3), (178, 0.018, 3), (222, 0.02, 4), (262, 0.03, 4), (300, 0.015, 4), (446, 0.02, 4), (486, 0.018, 3),
          (524, 0.025, 4), (570, 0.03, 4), (616, 0.025, 3), (616 + DIVERGE_LATE, 0.045, 5), (700, 0.09, 8), (BACK, 0.02, 5))
# ================================================================

S.render.fps = 30; S.frame_start, S.frame_end = 0, END
import lib as M
def _lib(key): return os.path.exists(os.path.join(M.DATA, key.partition("@")[0].replace(M.MIRROR, "") + ".json"))
B = {b[0]: dict(zip(("name", "hit", "who", "clip", "peak", "speed", "bone", "target", "react", "push"), b)) for b in BEATS}
FIN = BEATS[-1][0]
strip_s, bg = K.hall(strip_rgb=(0.25, 0.9, 0.75), key=0.8)

# ---------------------------------------------------------------- MalO: a tall black mannequin, shaggy, a canid skull
fur = K.pbr("MalOFur", (0.006, 0.006, 0.007), 1.0)
_fb = fur.node_tree.nodes["Principled BSDF"].inputs
_fb["Specular IOR Level"].default_value = 0.08     # matte black fur: the default 4% sheen read as grey under the hall lights
scp = K.mannequin("MalO", fur)
scp.scale = (MSCALE,) * 3
bonem = K.pbr("MalOBone", (0.78, 0.74, 0.64), 0.55)
socket = K.pbr("MalOSocket", (0.0, 0.0, 0.0), 0.9)
S.frame_set(0); bpy.context.view_layer.update()


def attach_keep(o, rig, bone):
    """parent o to a bone, keeping where it is now (the rig in its rest pose)"""
    pb = rig.pose.bones[bone]
    o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone
    o.matrix_parent_inverse = (rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))).inverted()


def part(name, build, mat, at, rot=(0, 0, 0), scale=(1, 1, 1), bone="Head"):
    o = V.mesh_obj(name, build, mat, smooth=False)
    o.location = at; o.rotation_euler = rot; o.scale = scale
    bpy.context.view_layer.update(); attach_keep(o, scp, bone); return o


def _head():
    pb = scp.pose.bones["Head"]; mw = scp.matrix_world
    return mw @ pb.head, mw @ pb.tail
HH, HT = _head(); HC = HH.lerp(HT, 0.55); HS = (HT - HH).length            # head centre, head bone length (world)
FWD = Vector((0, -1, 0))                                                     # the rig faces -Y in its rest pose
uv = lambda r: (lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=r))
cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
MALO_PARTS = [scp] + list(scp.children)
MALO_PARTS.append(part("Cranium", uv(0.5), bonem, HC + FWD * 0.01 + Vector((0, 0, 0.02)), scale=(HS * 1.25, HS * 1.45, HS * 1.15)))
def snout(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.5, radius2=0.22, depth=1.0)
MALO_PARTS.append(part("Snout", snout, bonem, HC + FWD * HS * 1.05 - Vector((0, 0, HS * 0.22)), rot=(PI / 2, 0, 0), scale=(HS * 0.62, HS * 0.5, HS * 1.15)))
MALO_PARTS.append(part("Jaw", cube, bonem, HC + FWD * HS * 0.95 - Vector((0, 0, HS * 0.55)), scale=(HS * 0.42, HS * 0.95, HS * 0.1)))
for sx in (-1, 1):
    MALO_PARTS.append(part(f"Eye{sx}", uv(0.5), socket, HC + FWD * HS * 0.58 + Vector((sx * HS * 0.3, 0, HS * 0.1)), scale=(HS * 0.24, HS * 0.12, HS * 0.2)))
    for k in range(4):
        MALO_PARTS.append(part(f"Tooth{sx}{k}", cube, K.pbr("MalOTooth", (0.9, 0.88, 0.8), 0.4),
                               HC + FWD * HS * (1.55 - k * 0.18) + Vector((sx * HS * (0.12 + 0.05 * k), 0, -HS * 0.42)), scale=(HS * 0.05, HS * 0.05, HS * 0.13)))
MALO_PARTS.append(part("Nose", uv(0.5), socket, HC + FWD * HS * 1.62 - Vector((0, 0, HS * 0.12)), scale=(HS * 0.16, HS * 0.08, HS * 0.1)))
rnd = random.Random(1471)  # (fur and bolts)
def tuft_build(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.035, radius2=0.0, depth=1.0)
for i in range(46):                                                          # the mane: neck, shoulders, upper back
    bn = ("neck_01", "spine_03", "spine_03", "clavicle_l", "clavicle_r")[i % 5]
    p = scp.matrix_world @ scp.pose.bones[bn].head
    a = rnd.uniform(0, 2 * PI)
    at = p + Vector((math.cos(a) * 0.13, abs(math.sin(a)) * 0.12 + 0.03, rnd.uniform(-0.05, 0.08)))
    ln = rnd.uniform(0.22, 0.42)
    MALO_PARTS.append(part(f"Tuft{i}", tuft_build, fur, at - Vector((0, 0, ln * 0.4)), rot=(rnd.uniform(-0.5, 0.2), rnd.uniform(-0.5, 0.5), 0), scale=(1, 1, ln), bone=bn))
for sd in ("l", "r"):
    for i in range(6):
        p = scp.matrix_world @ scp.pose.bones["upperarm_" + sd].head.lerp(scp.pose.bones["upperarm_" + sd].tail, i / 6)
        ln = rnd.uniform(0.14, 0.24)
        MALO_PARTS.append(part(f"ArmTuft{sd}{i}", tuft_build, fur, p - Vector((0, 0, ln * 0.45)) + Vector((0, 0.03, 0)), rot=(rnd.uniform(-0.3, 0.3), 0, 0), scale=(1, 1, ln), bone="upperarm_" + sd))
rim = bpy.data.lights.new("MalORim", "SPOT"); rim.energy = 260; rim.color = (0.55, 0.85, 1.0); rim.spot_size = 0.9; rim.spot_blend = 0.6
rimo = bpy.data.objects.new("MalORim", rim); S.collection.objects.link(rimo)

# ---------------------------------------------------------------- MalO's strike frames: measured, not typed
def _track(clip, bones):
    act = A[clip]; f0, f1 = (int(v) for v in act.frame_range)
    scp.animation_data_create(); scp.animation_data.action = act
    out = {b: [] for b in bones}
    for f in range(f0, f1 + 1):
        S.frame_set(f); bpy.context.view_layer.update()
        for b in bones: out[b].append(scp.pose.bones[b].head.copy())
    scp.animation_data.action = None
    return out


def peak_of(clip, bone):
    """the clip frame a strike lands: where `bone` (relative to the pelvis) moves fastest"""
    tr = _track(clip, (bone, "pelvis")); rel = [a - b for a, b in zip(tr[bone], tr["pelvis"])]
    sp = [(rel[i + 1] - rel[i - 1]).length for i in range(1, len(rel) - 1)]
    return 1 + max(range(len(sp)), key=lambda i: sp[i])


def walk_speed(clip):
    """ground speed (rig metres / frame) of an in-place walk: how fast the planted foot slides back"""
    tr = _track(clip, ("foot_l", "foot_r")); v = []
    for i in range(1, len(tr["foot_l"])):
        lo = min(("foot_l", "foot_r"), key=lambda b: tr[b][i].z)
        d = tr[lo][i] - tr[lo][i - 1]; v.append(math.hypot(d.x, d.y))
    v.sort(); return v[len(v) // 3]                       # the slow third: stance, not swing


for b in B.values():
    if b["peak"] is None:
        if b["who"] == "H": nm, _, st = b["clip"].partition("@"); b["peak"] = M.contact(nm, st or None)
        else: b["peak"] = peak_of(b["clip"], b["bone"])
    b["start"] = b["hit"] - round(b["peak"] / b["speed"])
print("MalO strike frames:", {b["name"]: b["peak"] for b in B.values() if b["who"] == "M"})
M_IDLE, M_WALK = "Idle_Loop", "Walk_Loop"            # upright: a tall thing that stands straight is scarier, and its head stays out of Yuji's
WALK_V = walk_speed(M_WALK); print(f"MalO walk: {WALK_V:.4f} m/frame")

# ---------------------------------------------------------------- Yuji
H = K.Hero(os.path.join(MODELS, "yuji", "yuji.fbx"), 1.78, "Yuji")
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot", "LeftArm", "RightArm"]
SEQ = M.Seq(A, H.src)
HB = SEQ.layers
SWAP = lambda n: n.replace("Left", "@").replace("Right", "Left").replace("@", "Right")
BECKON = 368                                      # eyes closed, he waves it in
for b in sorted(B.values(), key=lambda b: b["hit"]):
    if b["who"] == "H":
        a0 = b["start"]
        SEQ.play(b["clip"], a0, speed=b["speed"], blend_out=10)
        used = SEQ.items[-1]["key"]
        if used != b["clip"]:
            b["clip"] = used; b["bone"] = "+".join(SWAP(x) for x in b["bone"].split("+"))
    else:
        SEQ.play(b["react"], b["hit"], blend_in=2, blend_out=10)
    if b["name"] == "kick": SEQ.play("hk_beckon", BECKON, blend_out=12, mirror=False)
print("hero moves:", ", ".join(f'{it["key"]}@{int(it["t0"])}' for it in SEQ.items))
H_PUSH = [(b["hit"], b["push"]) for b in B.values() if b["who"] == "M"]
hx = lambda t: -sum(p * sm((t - h) / 8) for h, p in H_PUSH)
LOOK = lambda t: 0.4 * math.sin((t - 304) / 52 * 2 * PI) * env(t, 302, 312, 344, 356) + 0.3 * math.sin((t - 858) / 40 * 2 * PI) * env(t, 856, 864, 890, 898) + 0.85 * env(t, BACK + 14, BACK + 26, END, END + 1)   # looks at the copies; at the end, back over his shoulder
H.drive(HB, SEQ.path(lambda t: (hx(t), 0, 0, FACE_R + LOOK(t))), END, track=TRACK)
HT_ = H.track
LIMBS = ("LeftHand", "RightHand", "LeftFoot", "RightFoot")
for b in B.values():                             # the striking limb: whichever fist / foot is furthest out at the impact
    if b["who"] == "H":                          # (combos and mirrored moves: the beat sheet can't know which one it is)
        h = b["hit"]; b["bone"] = max(LIMBS, key=lambda k: (HT_[k][h] - HT_["Hips"][h]).dot(AXIS))
print("striking limbs:", {b["name"]: b["bone"] for b in B.values() if b["who"] == "H"})

# ---------------------------------------------------------------- MalO's timeline
MB0 = [(L.clip(A[M_IDLE], 0, loop=True), lambda t: 1)]
MBONES = ("pelvis", "spine_01", "spine_03", "Head", "hand_l", "hand_r", "foot_l", "foot_r", "upperarm_l", "upperarm_r")
MT = {k: {} for k in MBONES}
HIDDEN = Vector((0, 40, 0))


def m_plan(spots):
    keys = [(0, START_X), (APPEAR, START_X)]
    for b in BEATS:
        nm, h = b[0], b[1]
        if nm in WAIT: keys.append((WAIT[nm], keys[-1][1]))
        arrive = B[nm]["start"] - 4
        keys.append((max(arrive, keys[-1][0] + 1), spots[nm])); keys.append((h, spots[nm]))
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


YOFF = {}                                        # sideways shift per hero strike: lines MalO up with a wide swing (a haymaker, a kick)


def m_y(t):
    return sum(dy * env(t, B[nm]["start"] - 14, B[nm]["start"] - 4, B[nm]["hit"] + 10, B[nm]["hit"] + 22) for nm, dy in YOFF.items())


def m_where(xs, t):
    """(x, y, z, yaw): hidden before it appears and while it's gone; at the end, right behind Yuji"""
    if t < APPEAR or GONE <= t < BACK: return (HIDDEN.x, HIDDEN.y, 0, FACE_L)
    if t >= BACK: return (HT_["Hips"][BACK].x - 0.85, HT_["Hips"][BACK].y + 0.12, 0, FACE_R)   # where Yuji really stands (his moves carry him)
    return (xs[t], m_y(t), 0, FACE_L)


def bake_m(spots):
    xs, walks = m_plan(spots)
    layers = list(MB0)
    for a, b_, d in walks:
        spd = d / (b_ - a) / (WALK_V * MSCALE)
        layers.append((L.clip(A[M_WALK], a, loop=True, speed=spd), lambda t, a=a, b_=b_: env(t, a - 3, a + 3, b_ - 3, b_ + 3)))
    for b in B.values():
        h = b["hit"]
        if b["who"] == "M":
            layers.append((L.clip(A[b["clip"]], b["start"], speed=b["speed"]), lambda t, a0=b["start"], h=h: env(t, a0 - 4, a0, h + 14, h + 24)))
        elif b["name"] == FIN:
            layers.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1, BACK - 2, BACK - 1)))
        else:
            r = A[b["react"]]; n = r.frame_range[1] - r.frame_range[0]
            layers.append((L.clip(r, h - 1), lambda t, h=h, n=n: env(t, h - 2, h, h + n - 10, h + n + 4)))
    path = lambda t: m_where(xs, t)
    if os.environ.get("VS_FEET", "1") != "0":
        K.bake_feet(scp, layers, path, END, active=lambda t: APPEAR <= t < B[FIN]["hit"])
    else: L.bake(scp, layers, 0, END)
    K.bake_path(scp, path, END)
    for t in range(END + 1):
        S.frame_set(t); bpy.context.view_layer.update()
        for k in MBONES: MT[k][t] = scp.matrix_world @ scp.pose.bones[k].head
    return xs


def strike_pts(nm):
    b = B[nm]
    if b["who"] == "H":
        return [HT_[k] for k in b["bone"].split("+")], [MT[k] for k in (b["target"], "Head", "spine_03", "spine_01", "upperarm_l", "upperarm_r")]
    return [MT[k] for k in b["bone"].split("+")], [HT_[b["target"]], HT_["Head"], HT_["Spine2"], HT_["LeftArm"], HT_["RightArm"]]


def contact(nm):
    hands, body = strike_pts(nm); h = B[nm]["hit"]
    return min(fk.sweep_dist(hd, part, h - 2, h + 3) for hd in hands for part in body)


def measure(nm):
    b = B[nm]; hands, body = strike_pts(nm)
    if "+" in b["bone"] or "Foot" in b["bone"]: return contact(nm) - 0.2 + GOAL       # sweeps and kicks: pass within 0.2 m
    axis = AXIS if b["who"] == "H" else -AXIS
    return min(fk.axis_miss(hd, part, b["hit"], axis) for hd in hands for part in body)


GOAL = -0.04
guess = {b[0]: 0.9 for b in BEATS}; guess["kick"] = 1.2; guess["fkick"] = 1.1
SPOTS = fk.solve_spacing(guess, bake_m, measure, goal=GOAL, iters=6)


def lateral_miss(nm):
    """sideways (Y) gap between the striking limb and the closest body part, at its closest frame"""
    hands, body = strike_pts(nm); h = B[nm]["hit"]; best = None
    for f in range(h - 2, h + 4):
        for hd in hands:
            for part in body:
                d = hd[f] - part[f]
                if best is None or d.length < best[0]: best = (d.length, d.y)
    return best[1]


for rnd_ in range(5):                                # wide strikes: MalO side-steps into the line, then re-space
    bake_m(SPOTS); moved = False
    for nm, b in B.items():
        if b["who"] == "H" and contact(nm) > 0.15:
            dy = lateral_miss(nm)
            if abs(dy) > 0.04: YOFF[nm] = YOFF.get(nm, 0.0) + 0.9 * dy; moved = True
    print("  side steps:", {k: round(v, 2) for k, v in YOFF.items()})
    if not moved: break
    SPOTS = fk.solve_spacing(dict(SPOTS), bake_m, measure, goal=GOAL, iters=4)
MX = bake_m(SPOTS)
MPOS = {t: Vector(m_where(MX, t)[:3]) for t in range(END + 1)}
VIS = lambda t: APPEAR <= t < GONE or t >= BACK
for o in MALO_PARTS:
    if o.type != "MESH": continue
    for t in range(END + 1):
        if t in (0, APPEAR - 1, APPEAR, GONE - 1, GONE, BACK - 1, BACK, END):
            o.hide_render = not VIS(t); o.keyframe_insert("hide_render", frame=t)
            o.hide_viewport = not VIS(t); o.keyframe_insert("hide_viewport", frame=t)
for t in range(END + 1):
    p = MT["Head"][t]; ok = VIS(t)
    rimo.location = (p.x + 1.4, p.y + 2.2, p.z + 0.9) if ok else HIDDEN; rimo.rotation_euler = (math.radians(-58), 0, math.radians(148))
    rim.energy = (520 if t >= BACK else 260) if ok else 0
    rimo.keyframe_insert("location", frame=t); rimo.keyframe_insert("rotation_euler", frame=t); rim.keyframe_insert("energy", frame=t)

# ---------------------------------------------------------------- the copies: in the flash there are four of it around him
X_COPY = MX[COPIES[0]]
COPY_AT = [(-1.55, 0.9), (-0.55, -1.5), (0.2, 1.45)]           # around Yuji (relative to where he stands)
copies = []
for i, (dx, dy) in enumerate(COPY_AT):
    objs = K.clone_objects(MALO_PARTS, (0, 0, 0), f"c{i}")
    rig_c = next(o for o in objs if o.type == "ARMATURE")
    e = bpy.data.objects.new(f"CopyAt{i}", None); S.collection.objects.link(e)
    tgt = Vector((hx(COPIES[0]) + dx, dy, 0)); yaw = K.face(-dx, -dy)
    e.matrix_world = Matrix.Translation(tgt) @ Matrix.Rotation(yaw - FACE_L, 4, "Z") @ Matrix.Translation((-X_COPY, 0, 0))
    rig_c.parent = e
    for o in objs:
        if o.type != "MESH": continue
        for t in (0, COPIES[0] - 1, COPIES[0], COPIES[1] - 1, COPIES[1], END):
            v = COPIES[0] <= t < COPIES[1]
            o.hide_render = not v; o.keyframe_insert("hide_render", frame=t); o.hide_viewport = not v; o.keyframe_insert("hide_viewport", frame=t)
    copies.append((tgt, yaw))
COPY_HEADS = [c[0] + Vector((0, 0, 2.05)) for c in copies]

# ---------------------------------------------------------------- the phone on the floor, its flashes
PHONE = Vector((1.15, -1.05, 0.0))
body = V.mesh_obj("Phone", cube, K.pbr("PhoneBody", (0.02, 0.02, 0.025), 0.3), smooth=False); body.location = PHONE + Vector((0, 0, 0.005)); body.scale = (0.08, 0.16, 0.01); body.rotation_euler.z = 0.4
scr_m, scr_s = V.emit_mat("PhoneScreen", (0.55, 0.75, 1.0))
scr = V.mesh_obj("PhoneScreen", cube, scr_m, smooth=False); scr.location = PHONE + Vector((0, 0, 0.011)); scr.scale = (0.07, 0.145, 0.002); scr.rotation_euler.z = 0.4
fl = bpy.data.lights.new("Shutter", "POINT"); fl.color = (0.95, 0.97, 1.0); fl.shadow_soft_size = 0.05
flo = bpy.data.objects.new("Shutter", fl); S.collection.objects.link(flo); flo.location = PHONE + Vector((0, 0, 0.25))
BUZZ = (806, 830, 854)
for t in range(END + 1):
    f = max([math.exp(-(t - a) / 1.6) for a in FLASH if t >= a] + [0])
    fl.energy = 9000 * f; fl.keyframe_insert("energy", frame=t)
    glow = 0.45 + 3 * f + 1.4 * max([env(t, a, a + 1, a + 10, a + 14) for a in BUZZ] + [0])
    scr_s.default_value = glow; scr_s.keyframe_insert("default_value", frame=t)
    body.location = PHONE + Vector((0.004 * math.sin(t * 2.7) * max([env(t, a, a + 1, a + 10, a + 12) for a in BUZZ] + [0]), 0, 0.005)); body.keyframe_insert("location", frame=t)
K.key_lights(lambda t: 1.0 - 0.35 * env(t, GONE - 4, GONE + 2, END, END + 1), END, strip_s)

# ---------------------------------------------------------------- Divergent Fist: the late burst of cursed energy
dv = B["diverge"]; D_HIT = dv["hit"] + DIVERGE_LATE
orb = V.Orb("Diverge", CE_BLUE, light_w=40, core_strength=4)
for t in range(END + 1):
    p = MT["spine_03"][min(t, END)]
    k = t - dv["hit"]
    rad = 0.06 * sm(k / 3) * (k >= 0) if t < D_HIT else 0.34 * (1 - sm((t - D_HIT) / 9))
    orb.key(t, p + Vector((-0.12, 0, 0)), max(rad, 0.0), 1.0 + 2.0 * (t >= D_HIT))

# ---------------------------------------------------------------- BLACK FLASH: black lightning in a red glare
bf = B[FIN]; F_HIT = bf["hit"]; P_HIT = MT["Head"][F_HIT].lerp(MT["spine_03"][F_HIT], 0.4)
red_m, red_s = V.emit_mat("BFRed", BF_RED); red_s.default_value = 30
blk = K.pbr("BFBlack", (0.0, 0.0, 0.0), 0.9)


def bolt(name, pts, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 0
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); S.collection.objects.link(o); o.data.materials.append(mat); return o


BOLTS = []
for i in range(14):
    d = Vector((rnd.uniform(0.2, 1.0), rnd.uniform(-0.8, 0.8), rnd.uniform(-0.6, 0.9))).normalized()
    pts, p = [], P_HIT.copy()
    for k in range(7):
        pts.append(p.copy()); p = p + d * rnd.uniform(0.09, 0.17) + Vector((rnd.uniform(-0.07, 0.07) for _ in range(3)))
    grp = i % 2
    for o in (bolt(f"BF{i}r", pts, 0.022, red_m), bolt(f"BF{i}k", pts, 0.009, blk)):
        for t in range(END + 1):
            k = t - F_HIT; v = 0 <= k <= 10 and (k // 2) % 2 == grp or k == 0
            if t in (0, F_HIT - 1) or abs(k) <= 12:
                o.hide_render = not v; o.keyframe_insert("hide_render", frame=t)
        BOLTS.append(o)
bfl = bpy.data.lights.new("BFGlare", "POINT"); bfl.color = BF_RED
bflo = bpy.data.objects.new("BFGlare", bfl); S.collection.objects.link(bflo); bflo.location = P_HIT + Vector((0, -0.5, 0.2))
for t in range(END + 1): bfl.energy = 4000 * math.exp(-(t - F_HIT) / 5) if t >= F_HIT else 0; bfl.keyframe_insert("energy", frame=t)
K.puff("Dust", (MX[F_HIT + 22] + 0.6, 0, 0.2), F_HIT + 16, END, size=1.4, dens=1.3, grow=18, fade=55)

# ---------------------------------------------------------------- cameras (+ autocam fixes)
SH, MH = HT_["Head"], MT["Head"]
hpts = lambda k: [SH[k] + Vector((0, 0, 0.14)), SH[k] - Vector((0, 0, 0.8))]
mpts = lambda k: [MH[k] + Vector((0, 0, 0.18)), MT["pelvis"][k]] if VIS(k) else []
both = lambda t: fk.pool(t, lambda k: hpts(k) + mpts(k), END)
PH = [PHONE + Vector((0, 0, 0.05)), PHONE + Vector((0.6, 0.6, 1.6))]


def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]
    if kind == "open": return fk.fit(PH + [Vector((START_X, 0, 2.1)), Vector((START_X, 0, 0))], lens, 0.75 - 0.15 * u, 0.12, dmin=3.2)
    if kind == "malo": return fk.fit(fk.pool(t, lambda k: [MH[k] + Vector((0, 0, 0.2)), MT["spine_03"][k]], END), lens, 0.2 + 0.2 * u, -0.05, dmin=1.4)
    if kind == "yuji": return fk.fit(fk.pool(t, lambda k: hpts(k), END), lens, -0.5 + 0.2 * u, 0.02, dmin=1.3)
    if kind == "two": return fk.fit(both(t), lens, 0.2 - 0.25 * u, 0.1)
    if kind == "two2": return fk.fit(both(t), lens, -0.25 + 0.3 * u, 0.15)
    if kind == "ots": return fk.fit(both(t), lens, -0.8 + 0.2 * u, 0.12)
    if kind == "low": return fk.fit(both(t), lens, 0.45 - 0.2 * u, -0.12)
    if kind == "copies": return fk.fit(fk.pool(t, lambda k: hpts(k) + mpts(k), END) + COPY_HEADS + [c[0] for c in copies], lens, 0.55 + 0.35 * u, 0.35, dmin=3.4)
    if kind == "eyes": return fk.fit(fk.pool(t, lambda k: [SH[k] + Vector((0, 0, 0.12)), SH[k] - Vector((0, 0, 0.35))], END), lens, -0.25 + 0.15 * u, 0.0, dmin=0.9)
    if kind == "takes": return fk.fit(fk.pool(t, lambda k: hpts(k) + [MT["hand_r"][k]], END), lens, 0.5 - 0.2 * u, 0.05, dmin=1.5)
    if kind == "charge": return fk.fit(fk.pool(t, lambda k: hpts(k) + [HT_["RightHand"][k]], END), lens, -0.65 + 0.3 * u, 0.0, dmin=1.2)
    if kind == "impact": return fk.fit(fk.pool(t, lambda k: mpts(k) + [P_HIT, MX[min(k + 10, END)] * AXIS + Vector((0.9, 0, 0.3))], END), lens, 0.5 - 0.15 * u, 0.15)
    if kind == "down": return fk.fit(fk.pool(t, lambda k: (mpts(k) + [MT["foot_l"][k]]) if VIS(k) else [Vector((MX[GONE - 1], 0, 0.1)), Vector((MX[GONE - 1] + 1.2, 0, 0.5))], END), lens, 0.3 + 0.15 * u, 0.6, dmin=2.2)
    if kind == "phone": return PHONE + Vector((0.22, -0.42, 0.62)) * (1.0 - 0.25 * u), PHONE + Vector((0, 0, 0.01))     # looking down at the screen, pushing in
    if kind == "final": return fk.fit(fk.pool(t, lambda k: hpts(k) + mpts(k) + [SH[k] + Vector((-0.9, 0.1, 0.5)), SH[k] - Vector((0.9, -0.1, 1.5))], END), lens, 0.55 - 0.1 * u, 0.05, dmin=2.0)
    return loc, look


cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
HEADS = {"H": lambda t: SH[t] + Vector((0, 0, 0.06)), "M": lambda t: MH[t] + Vector((0, 0, 0.06)), "P": lambda t: PHONE + Vector((0, 0, 0.02))}
avoid = lambda t: [(HT_["Hips"][t], 0.5), (SH[t], 0.3)] + ([(MT["pelvis"][t], 0.5), (MT["spine_03"][t], 0.45), (MH[t], 0.4)] if VIS(t) else []) + \
                  ([(c[0] + Vector((0, 0, 1.2)), 0.6) for c in copies] if COPIES[0] <= t < COPIES[1] else [])
keep = lambda i, t: [HEADS[c](t) for c in SHOTS[i][3] if c != "M" or VIS(t)]
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=keep)
for f in fixes: print("  autocam:", f)
cam = K.camera(cam_shots, END, override=ov, shakes=SHAKES)

# ---------------------------------------------------------------- beats.json (for beat_sfx.py)
os.makedirs(OUT, exist_ok=True)
xs, walks = m_plan(SPOTS)
FX = [{"file": "sfx100/switch_01.ogg", "frame": f, "gain": 0.16, "rate": 1.35, "pan": 0.25} for f in FLASH] + \
     [{"file": "sfx100/noise_01.ogg", "frame": f, "gain": 0.05, "rate": 2.2, "lp": 2, "pan": 0.25} for f in FLASH] + \
     [{"file": "sfx100/machine_02.ogg", "frame": f, "gain": 0.07, "rate": 1.9, "lp": 3, "pan": 0.3} for f in BUZZ] + \
     [{"file": "creature/breath.ogg", "frame": APPEAR + 6, "gain": 0.09, "rate": 0.6, "lp": 6, "pan": 0.15},
      {"file": "creature/grunt_03.ogg", "frame": 50, "gain": 0.09, "rate": 0.7, "pan": 0.15},
      {"file": "creature/howl.ogg", "frame": COPIES[0] + 2, "gain": 0.07, "rate": 0.7, "lp": 4, "pan": -0.3},
      {"file": "creature/breath.ogg", "frame": COPIES[0] + 20, "gain": 0.06, "rate": 0.55, "lp": 6, "pan": 0.35},
      {"file": "creature/hurt_02.ogg", "frame": dv["hit"] + 2, "gain": 0.08, "rate": 0.7, "pan": 0.1},
      {"file": "sfx100/explosion.ogg", "frame": D_HIT, "gain": 0.12, "rate": 1.6, "lp": 3, "pan": 0.1},
      {"file": "sfx100/gong_02.ogg", "frame": F_HIT, "gain": 0.08, "rate": 0.5, "lp": 4},
      {"file": "creature/hurt_04.ogg", "frame": F_HIT + 3, "gain": 0.09, "rate": 0.6, "pan": 0.1},
      {"file": "sfx100/weird_03.ogg", "frame": GONE, "gain": 0.06, "rate": 0.7, "lp": 4},
      {"file": "creature/breath.ogg", "frame": BACK + 3, "gain": 0.1, "rate": 0.5, "lp": 6, "pan": -0.2}]
LINES = [{"file": "yuji1.wav", "frame": 84, "gain": 0.4, "pan": -0.15},       # "So you're the one in all the pictures."
         {"file": "yuji2.wav", "frame": 334, "gain": 0.4, "pan": -0.1},       # "I don't need to see you."
         {"file": "yuji3.wav", "frame": 664, "gain": 0.45, "pan": -0.1}]      # "Black Flash."
json.dump({"end": END, "fps": 30, "fly": 0, "charge": 0, "finisher": FIN,
           "beats": [{k: v for k, v in b.items()} for b in B.values()],
           "walks": [{"a": a, "b": b_, "who": "M"} for a, b_, _ in walks],
           "fx": FX, "lines": LINES}, open(os.path.join(OUT, "beats.json"), "w"), indent=1)


# ---------------------------------------------------------------- check
def check():
    bad = []
    for b in B.values():
        d = contact(b["name"])
        print(f"  contact {b['name']} @{b['hit']}: {d:.2f} m  (spot {SPOTS[b['name']]:.2f})")
        if d > 0.3: bad.append(f"{b['name']} misses ({d:.2f} m)")
    live = range(APPEAR + 1, F_HIT + 1)
    bad += fk.teleports({"hero": HT_["Hips"], "monster": {t: MT["pelvis"][t] for t in live}}, END)
    bad += fk.teleports({"monster thrown": {t: MT["pelvis"][t] for t in range(F_HIT, GONE)}}, END, maxd=0.45)
    bad += fk.feet("hero", HT_["LeftFoot"], HT_["RightFoot"], range(END + 1))
    bad += fk.feet("monster", MT["foot_l"], MT["foot_r"], range(APPEAR, F_HIT), hi=0.3)
    bad += fk.overlap({k: HT_[k] for k in ("Spine2", "Hips", "Head")}, {k: MT[k] for k in ("spine_03", "pelvis", "Head")}, [t for t in range(END + 1) if VIS(t)])
    for tgt, _ in copies:
        bad += fk.overlap({"copy": {t: tgt + Vector((0, 0, 1.1)) for t in range(COPIES[0], COPIES[1])}}, {k: HT_[k] for k in ("Spine2", "Hips")}, range(COPIES[0], COPIES[1]), r=0.55, what="copy inside Yuji")
    bad += [f"crossed over @{t}" for t in range(APPEAR, GONE) if MX[t] < hx(t) + 0.45]
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], {**HEADS, "M": lambda t: HEADS["M"](t) if VIS(t) else Vector((MX[GONE - 1], 0, 0.3))}, END)
    bad += fk.camera_inside(S, cam, avoid, END)
    tracks = {**{f"h{k}": HT_[k] for k in TRACK}, **{f"m{k}": MT[k] for k in MBONES}}
    bad += fk.still(S, cam, tracks, END)
    fk.report(bad)


if MODE == "check": check()
else:
    K.render(MODE, OUT, "y1471", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

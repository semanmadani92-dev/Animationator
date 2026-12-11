"""Turn CMU motion capture (BVH) into moves for the CC0 mannequin (UAL rig), saved as small JSON files in data/.

  ~/blendervenv/bin/python mocap.py scan  TAKE.bvh            timeline of hands / feet / hips, to find the moves in a take
  ~/blendervenv/bin/python mocap.py build CATALOG.py CMU_DIR  build every move listed in the catalog

How a move is made:
  1. read the BVH (120 fps) and sample it at 30 fps
  2. copy each body segment's world rotation onto the matching mannequin bone (bone directions aligned at rest)
  3. turn it so the strike (or the body) faces -Y, start the hips at x = y = 0, feet on the floor
  4. add a hand shape (CMU has no fingers): fist, open, knife, claw ...
  5. feet (feet.py): planted feet pinned with leg IK, soles flat, toes on the floor, ankle error removed
"""
import os, sys, json, math
import bpy
from mathutils import Matrix, Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bvh import BVH
import feet

TMAP = {"pelvis": "Hips", "spine_01": "LowerBack", "spine_02": "Spine", "spine_03": "Spine1", "neck_01": "Neck", "Head": "Head"}
for s, S_ in (("l", "Left"), ("r", "Right")):
    TMAP.update({f"clavicle_{s}": f"{S_}Shoulder", f"upperarm_{s}": f"{S_}Arm", f"lowerarm_{s}": f"{S_}ForeArm",
                 f"hand_{s}": f"{S_}Hand", f"thigh_{s}": f"{S_}UpLeg", f"calf_{s}": f"{S_}Leg", f"foot_{s}": f"{S_}Foot",
                 f"ball_{s}": f"{S_}ToeBase"})
FINGERS = ("index", "middle", "ring", "pinky")

# hand shapes: curl (degrees) of segments 01/02/03 for the four fingers, and of the thumb
HANDS = {
    "fist":  dict(f=(85, 100, 70), t=(25, 35, 40), spread=0),
    "open":  dict(f=(12, 18, 10), t=(5, 10, 10), spread=6),
    "knife": dict(f=(3, 5, 3), t=(30, 30, 20), spread=0),
    "claw":  dict(f=(25, 65, 55), t=(15, 30, 30), spread=10),
    "point": dict(f=(85, 100, 70), t=(25, 35, 40), spread=0, straight=("index",)),
    "two":   dict(f=(85, 100, 70), t=(30, 40, 40), spread=0, straight=("index", "middle")),
    "relax": dict(f=(25, 35, 20), t=(10, 15, 15), spread=3),
}

_RIG = None
def rig():
    """The mannequin rig (rest data only), loaded once."""
    global _RIG
    if _RIG is None:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sys.path.insert(0, os.path.dirname(HERE))
        import vslib as K
        _RIG, _ = K.imp(K.PACK + "UAL1_unreal_rig_45anims.glb")
    return _RIG


def hand_pose(shape, side):
    """{bone: local quaternion} for one hand. Curls bend each finger towards the palm (the palm faces -Z at rest)."""
    r = rig(); h = HANDS[shape]; out = {}
    palm = Vector((0, 0, -1))
    for fn in FINGERS + ("thumb",):
        for k in range(3):
            b = r.data.bones[f"{fn}_0{k + 1}_{side}"]
            M = b.matrix_local.to_3x3()
            d = M.col[1].normalized()
            ang = h["t"][k] if fn == "thumb" else (0 if fn in h.get("straight", ()) else h["f"][k])
            if fn == "thumb":                                     # the thumb folds across the palm
                axis_w = d.cross(palm).normalized() if k else (d.cross(palm) + Vector((0, 1 if side == "l" else 1, 0)) * 0.3).normalized()
            else:
                axis_w = d.cross(palm).normalized()
            q = Quaternion(M.inverted() @ axis_w, math.radians(-ang))
            if k == 0 and fn != "thumb" and h["spread"]:
                sp = {"index": -1, "middle": 0, "ring": 1, "pinky": 2}[fn] * h["spread"] * (1 if side == "l" else -1)
                q = q @ Quaternion(M.inverted() @ palm, math.radians(sp))
            out[b.name] = q
    return out


class Retargeter:
    def __init__(self, bv):
        r = rig(); self.bv = bv
        self.order = sorted(r.data.bones, key=lambda b: len(b.parent_recursive))
        self.al = {}
        for tb, sn in TMAP.items():
            T = r.data.bones[tb].matrix_local.to_3x3()
            if tb == "pelvis": self.al[tb] = T
            else: self.al[tb] = T.col[1].rotation_difference(bv.rest_dir(sn)).to_matrix() @ T
        leg_s = bv.rest_head("Hips").z - bv.rest_head("LeftFoot").z
        leg_t = r.data.bones["pelvis"].head_local.z - r.data.bones["foot_l"].head_local.z
        self.k = leg_t / leg_s

    def pose(self, f, yaw, origin, lift, hands):
        """{bone: local quaternion}, pelvis location, and armature-space heads of a few bones, for BVH frame f."""
        r = rig(); w = self.bv.world(f)
        Y = Matrix.Rotation(yaw, 3, "Z")
        posed, rots, heads = {}, {}, {}
        for tb in self.order:
            n = tb.name
            base = (posed[tb.parent.name] @ (tb.parent.matrix_local.inverted() @ tb.matrix_local)) if tb.parent else tb.matrix_local.copy()
            loc = Vector()
            if n in TMAP:
                T_arm = Y @ w[TMAP[n]][0] @ self.al[n]
                q = (base.to_3x3().inverted() @ T_arm).to_quaternion()
                if n == "pelvis":
                    want = Y @ ((w["Hips"][1] - origin) * self.k) + Vector((0, 0, lift))
                    loc = base.inverted() @ want
            else:
                q = hands.get(n, Quaternion())
            rots[n] = q
            if n == "pelvis": pl = loc
            posed[n] = base @ Matrix.Translation(loc) @ q.to_matrix().to_4x4()
            heads[n] = posed[n].translation
        tails = {n: posed[n] @ Vector((0, r.data.bones[n].length, 0)) for n in ("hand_l", "hand_r", "ball_l", "ball_r", "Head")}
        return rots, pl, heads, tails


def facing(w):
    """horizontal direction the hips face (Blender space) from the BVH world data."""
    d = w["Hips"][0] @ Vector((0, -1, 0)); d.z = 0; return d.normalized()


def scan(path, step=5):
    bv = BVH(path); rt = Retargeter(bv); k = rt.k
    print(f"{os.path.basename(path)}: {bv.frames / 120:.1f} s")
    print("   t   hipZ  Lreach Rreach LfootZ RfootZ  hipXY")
    for f in range(0, bv.frames, 4 * step):
        w = bv.world(f); hp = w["Hips"][1]; fc = facing(w)
        def reach(n):
            v = (w[n][1] - hp) * k; return v.dot(fc)
        print(f"{f / 120:5.2f} {hp.z * k:5.2f} {reach('LeftHand'):6.2f} {reach('RightHand'):6.2f} "
              f"{w['LeftToeBase'][1].z * k:6.2f} {w['RightToeBase'][1].z * k:6.2f}  {hp.x * k:5.2f},{hp.y * k:5.2f}")


def events(path):
    """one line per take: kicks (foot height), punches (hand reach along the facing), time on the ground."""
    bv = BVH(path); rt = Retargeter(bv); k = rt.k
    fr = list(range(4, bv.frames, 4)); W = [bv.world(f) for f in fr]
    floor = min(min(w["LeftToeBase"][1].z, w["RightToeBase"][1].z) for w in W)
    ser = {"kickL": [], "kickR": [], "punchL": [], "punchR": []}; hipz = []
    for w in W:
        hp = w["Hips"][1]; fc = facing(w)
        ser["kickL"].append((w["LeftToeBase"][1].z - floor) * k); ser["kickR"].append((w["RightToeBase"][1].z - floor) * k)
        ser["punchL"].append((w["LeftHand"][1] - hp).dot(fc) * k); ser["punchR"].append((w["RightHand"][1] - hp).dot(fc) * k)
        hipz.append((hp.z - floor) * k)
    th = {"kickL": 0.55, "kickR": 0.55, "punchL": 0.42, "punchR": 0.42}
    out = []
    for nm, v in ser.items():
        last = -99
        for i in range(2, len(v) - 2):
            if v[i] > th[nm] and v[i] == max(v[max(0, i - 6):i + 7]) and i - last > 9:
                out.append((fr[i] / 120, f"{nm}@{fr[i] / 120:.2f}({v[i]:.2f})")); last = i
    low = [fr[i] / 120 for i, z in enumerate(hipz) if z < 0.45]
    air = [fr[i] / 120 for i, z in enumerate(hipz) if z > 1.15]
    txt = " ".join(e for _, e in sorted(out))
    if low: txt += f" | ground {low[0]:.1f}-{low[-1]:.1f}"
    if air: txt += f" | high {air[0]:.1f}-{air[-1]:.1f}"
    print(f"{os.path.basename(path)[:-4]} {bv.frames / 120:.1f}s: {txt}")


def _deg(a, b):
    return math.degrees(2 * math.acos(min(1.0, abs(a.dot(b)))))


def despike(seq, passes=3):
    """CMU data has one- and two-frame glitches: a bone flips ~180 degrees about its own axis, or jumps and comes
    straight back. Flips are undone (half turn about the bone's axis) and spikes are replaced by the in-between."""
    names = list(seq[0]["rots"]) if seq else []
    flip = Quaternion((0, 1, 0), math.pi)
    for n in names:
        q = [fr["rots"][n] for fr in seq]
        for i in range(1, len(q)):                                   # twist flips: keep the closer of q, q * flip
            alt = q[i] @ flip
            if _deg(alt, q[i - 1]) + 25 < _deg(q[i], q[i - 1]) and _deg(q[i], q[i - 1]) > 90: q[i] = alt
        for _ in range(passes):
            for w in (1, 2):                                         # spikes 1 or 2 frames wide
                for i in range(1, len(q) - w):
                    a, b = q[i - 1], q[i + w]
                    if _deg(a, b) < 45 and max(_deg(q[i + k], a) for k in range(w)) > max(60, 2.5 * _deg(a, b)):
                        for k in range(w): q[i + k] = a.slerp(b if a.dot(b) >= 0 else -b, (k + 1) / (w + 1))
        for fr, x in zip(seq, q): fr["rots"][n] = x


def build_move(spec, cmu):
    """spec: name, take, a, b (seconds), contact (seconds or None), bone (striking bone), face ('strike' | 'start' | 'end'),
    hands ('fist' or (left, right)), speed (1 = real time), tags, note."""
    take = spec["take"]; path = os.path.join(cmu, "data", f"{int(take.split('_')[0]):03d}", take + ".bvh")
    bv = BVH(path); rt = Retargeter(bv)
    speed = spec.get("speed", 1.0)
    f0, f1 = max(int(spec["a"] * 120), 6), min(int(spec["b"] * 120), bv.frames - 1)     # frame 0 is the T-pose
    frames = []; f = float(f0)
    while f <= f1: frames.append(int(round(f))); f += 4 * speed
    hands = spec.get("hands", "relax"); hands = (hands, hands) if isinstance(hands, str) else hands
    hp = {**hand_pose(hands[0], "l"), **hand_pose(hands[1], "r")}
    # facing: turn the body so the strike / the hips point at -Y
    fc_ = spec.get("face", "strike" if spec.get("bone") else "start")
    ref_f = int(spec["contact"] * 120) if spec.get("contact") is not None else f0
    w = bv.world(ref_f if fc_ == "strike" else (f0 if fc_ == "start" else f1))
    if fc_ == "strike" and spec.get("bone"):
        rots, pl, heads, tails = rt.pose(ref_f, 0.0, w["Hips"][1], 0, hp)
        bn = spec["bone"].split("+")[0]
        d = tails[bn] - heads["pelvis"]; d.z = 0; d.normalize()
    else:
        d = facing(w)
    yaw = math.atan2(d.x, -d.y) * -1                           # rotate d onto -Y
    origin = bv.world(f0)["Hips"][1].copy(); origin.z = 0
    # on the floor: the lowest body point over the move touches it (ankles count from the sole, 0.10 m lower;
    # hips, back, knees, elbows and head count from their surface, ~0.09 m)
    lows = []
    for fr in frames[::2]:
        _, _, heads, tails = rt.pose(fr, yaw, origin, 0, hp)
        pts = [heads["foot_l"].z - 0.10, heads["foot_r"].z - 0.10, tails["ball_l"].z - 0.02, tails["ball_r"].z - 0.02]
        pts += [heads[n].z - 0.09 for n in ("pelvis", "spine_02", "spine_03", "calf_l", "calf_r", "lowerarm_l", "lowerarm_r", "Head")]
        pts += [tails["hand_l"].z - 0.03, tails["hand_r"].z - 0.03]
        lows.append(min(pts))
    lift = -min(lows)
    out = {"name": spec["name"], "fps": 30, "frames": None, "source": f"CMU mocap {take}",
           "contact": round((spec["contact"] * 120 - f0) / (4 * speed)) if spec.get("contact") is not None else None,
           "bone": spec.get("bone"), "hands": list(hands), "tags": spec.get("tags", []), "note": spec.get("note", ""),
           "bones": {}, "pelvis_loc": []}
    seq = []
    for fr in frames:
        rots, pl, _, _ = rt.pose(fr, yaw, origin, lift, hp)
        seq.append({"rots": rots, "locs": {"pelvis": pl}})
    despike(seq)
    K = spec.get("loop", 0)
    if K:                                                         # seamless loop: the last K frames fade into the first
        N = len(seq); out_seq = []
        for i in range(N - K):
            if i < K:
                w = (i / K) ** 2 * (3 - 2 * i / K); a_, b_ = seq[i + N - K], seq[i]
                rots = {}
                for n_, q in b_["rots"].items():
                    q0 = a_["rots"][n_]; q1 = q if q0.dot(q) >= 0 else -q
                    rots[n_] = q0.slerp(q1, w)
                out_seq.append({"rots": rots, "locs": {"pelvis": a_["locs"]["pelvis"].lerp(b_["locs"]["pelvis"], w)}})
            else: out_seq.append(seq[i])
        seq = out_seq; frames = frames[:len(seq)]
    if spec.get("feet", True):                                    # planted feet: pinned, soles flat, toes on the floor
        if K:                                                     # solve three laps, keep the middle one: no seam
            lap = len(seq)
            tri = [{"rots": dict(fr["rots"]), "locs": dict(fr["locs"])} for _ in range(3) for fr in seq]
            feet.solve(feet.Rest(rig()), tri, calibrate=True, relift=True)
            seq = tri[lap:2 * lap]
        else:
            feet.solve(feet.Rest(rig()), seq, calibrate=True, relift=True)
    out["frames"] = len(seq)
    for fr in seq:
        for n, q in fr["rots"].items():
            if n in TMAP or n in hp:
                out["bones"].setdefault(n, []).append([round(x, 4) for x in q])
        out["pelvis_loc"].append([round(x, 4) for x in fr["locs"]["pelvis"]])
    for n in list(out["bones"]):                                  # constant channels (fingers) stored once
        v = out["bones"][n]
        if all(x == v[0] for x in v): out["bones"][n] = [v[0]]
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "data", spec["name"] + ".json"), "w"), separators=(",", ":"))
    print(f"built {spec['name']}: {len(frames)} frames, contact {out['contact']}")


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if a[0] == "scan":
        for p in a[1:]: scan(p)
    elif a[0] == "events":
        for p in a[1:]: events(p)
    elif a[0] == "build":
        cat = {}; exec(open(a[1]).read(), cat)
        only = set(a[3:])
        for spec in cat["MOVES"]:
            if spec.get("take") and (not only or spec["name"] in only): build_move(spec, a[2])

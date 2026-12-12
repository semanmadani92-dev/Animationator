"""Hand-made moves that motion capture doesn't have: hit reactions (flinches), hand signs and energy poses.
A move is a few key poses, each built on a frame of a mocap move: local bone turns in degrees, arm IK (put the
wrist at a point, the elbow towards a pole, the fingers and palm where you want them) and a hand shape. The frames
in between ease from key to key. Output goes to data/ in the same format as the mocap moves.

  ~/blendervenv/bin/python keyed.py [names...]

Armature space of the mannequin: it faces -Y, its left is +X, up is +Z, the floor is z = 0.
Spine, neck and head bones: +x turn bends forward, +y twists, +z leans sideways.
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mocap as MC, feet
from mathutils import Matrix, Vector, Quaternion, Euler

DATA = os.path.join(HERE, "data")


class Pose:
    def __init__(self, move, frame=0):
        d = json.load(open(os.path.join(DATA, move + ".json")))
        self.r = MC.rig()
        self.rots = {b.name: Quaternion() for b in self.r.data.bones}
        for b, seq in d["bones"].items(): self.rots[b] = Quaternion(seq[min(frame, len(seq) - 1)])
        self.pl = Vector(d["pelvis_loc"][min(frame, len(d["pelvis_loc"]) - 1)])
        self.order = sorted(self.r.data.bones, key=lambda b: len(b.parent_recursive))

    def copy(self):
        p = Pose.__new__(Pose); p.r, p.order = self.r, self.order
        p.rots = {k: q.copy() for k, q in self.rots.items()}; p.pl = self.pl.copy(); return p

    def fk(self):
        posed = {}
        for b in self.order:
            base = (posed[b.parent.name] @ (b.parent.matrix_local.inverted() @ b.matrix_local)) if b.parent else b.matrix_local.copy()
            loc = self.pl if b.name == "pelvis" else Vector()
            posed[b.name] = base @ Matrix.Translation(loc) @ self.rots[b.name].to_matrix().to_4x4()
        return posed

    def _set_arm_rot(self, bone, A, posed):
        b = self.r.data.bones[bone]
        base = posed[b.parent.name] @ (b.parent.matrix_local.inverted() @ b.matrix_local)
        self.rots[bone] = (base.to_3x3().inverted() @ A).to_quaternion()

    def turn(self, **deg):
        """local turns in degrees: turn(spine_03=(x, y, z), Head=(...))"""
        for bone, (x, y, z) in deg.items():
            self.rots[bone] = self.rots[bone] @ Euler((math.radians(x), math.radians(y), math.radians(z))).to_quaternion()
        return self

    def move(self, dx=0, dy=0, dz=0):
        """shift the hips in armature space (the pelvis bone's local axes differ, so go through its rest matrix)"""
        pb = self.r.data.bones["pelvis"]
        self.pl += pb.matrix_local.to_3x3().inverted() @ Vector((dx, dy, dz)); return self

    def hands(self, left=None, right=None):
        if left: self.rots.update(MC.hand_pose(left, "l"))
        if right: self.rots.update(MC.hand_pose(right, "r"))
        return self

    def ik(self, side, wrist, pole, fingers=None, palm=None):
        """two-bone arm IK; fingers / palm: directions for the hand (palm = the way it faces).
        Points and directions are given for an upright body facing -Y (rest chest at z 1.315) and are carried along
        with the chest (spine_03) of the base pose: its position and the way it faces (not its lean), so a twisted
        stance still gets the hands in front of it."""
        ua, la, ha = f"upperarm_{side}", f"lowerarm_{side}", f"hand_{side}"
        bones = self.r.data.bones
        P0 = self.fk(); cr = bones["spine_03"].matrix_local
        fw = P0["spine_03"].to_3x3() @ cr.to_3x3().inverted() @ Vector((0, -1, 0)); fw.z = 0     # the chest's facing only
        R = Matrix.Rotation(math.atan2(fw.x, -fw.y), 3, "Z"); H, H0 = P0["spine_03"].translation, cr.translation
        wrist = H + R @ (Vector(wrist) - H0); pole = H + R @ (Vector(pole) - H0)
        if fingers is not None: fingers = R @ Vector(fingers); palm = R @ Vector(palm)
        a = (bones[la].head_local - bones[ua].head_local).length
        bl = (bones[ha].head_local - bones[la].head_local).length
        P = self.fk(); S = P[ua].translation
        W = Vector(wrist); pole = Vector(pole)
        d = max(abs(a - bl) + 1e-3, min(a + bl - 1e-3, (W - S).length))
        u = (W - S).normalized(); W = S + u * d
        v = (pole - S); v = (v - u * v.dot(u)).normalized()
        ca = (a * a + d * d - bl * bl) / (2 * a * d); sa = math.sqrt(max(0, 1 - ca * ca))
        E = S + (u * ca + v * sa) * a
        M = P[ua].to_3x3(); self._set_arm_rot(ua, M.col[1].rotation_difference(E - S).to_matrix() @ M, P)
        P = self.fk(); M = P[la].to_3x3(); self._set_arm_rot(la, M.col[1].rotation_difference(W - E).to_matrix() @ M, P)
        if fingers is not None:
            P = self.fk()
            rest = bones[ha].matrix_local.to_3x3()
            yl = Vector((0, 1, 0)); pl_ = (rest.inverted() @ Vector((0, 0, -1))).normalized()       # palm faces -Z at rest
            f = Vector(fingers).normalized(); n = Vector(palm); n = (n - f * n.dot(f)).normalized()
            Lm = Matrix((yl, pl_, yl.cross(pl_))).transposed(); G = Matrix((f, n, f.cross(n))).transposed()
            self._set_arm_rot(ha, G @ Lm.inverted(), P)
        return self


def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


# springs per bone: (frequency Hz, damping ratio). Lower frequency = more lag; damping < 1 = a little overshoot.
SPRINGS = {"spine_01": (5.0, 0.75), "spine_02": (4.5, 0.7), "spine_03": (4.0, 0.7), "neck_01": (3.6, 0.65), "Head": (3.2, 0.6)}
for _s in "lr":
    SPRINGS.update({f"clavicle_{_s}": (4.5, 0.7), f"upperarm_{_s}": (4.2, 0.68), f"lowerarm_{_s}": (3.8, 0.62),
                    f"hand_{_s}": (3.4, 0.58)})


def overlap(seq, fps=30):
    """keyed poses snap from key to key like a puppet; real bodies lag and settle. Each upper-body bone follows its
    keyed rotation through a damped spring: the arms trail the chest a frame or two and overshoot a touch."""
    import math as _m
    dt = 1.0 / fps
    for b, (hz, zeta) in SPRINGS.items():
        if b not in seq[0]["rots"]: continue
        w0 = 2 * _m.pi * hz; f = seq[0]["rots"][b].copy(); v = Vector((0, 0, 0))
        for fr in seq:
            q = fr["rots"][b]
            if f.dot(q) < 0: q = -q
            e = (f.inverted() @ q).to_axis_angle(); err = e[0] * e[1]
            v += (err * (w0 * w0) - v * (2 * zeta * w0)) * dt
            ang = v.length * dt
            if ang > 1e-9: f = f @ Quaternion(v.normalized(), ang)
            fr["rots"][b] = f.normalized()


def save(name, keys, contact=None, bone=None, tags=(), note="", hold_wobble=0.0):
    """keys: [(frame, Pose)], eased from key to key. hold_wobble: tiny breathing on the spine during holds."""
    n = keys[-1][0] + 1
    out = {"name": name, "fps": 30, "frames": n, "source": "hand-keyed (Animationator)", "contact": contact, "bone": bone,
           "hands": [], "tags": list(tags), "note": note, "bones": {}, "pelvis_loc": []}
    names = [b for b in keys[0][1].rots if not b.endswith("_end") and not b.endswith("_end_l") and not b.endswith("_end_r") and b != "root"]
    seq = []
    for t in range(n):
        k = max(i for i, (f, _) in enumerate(keys) if f <= t)
        f0, p0 = keys[k]; f1, p1 = keys[min(k + 1, len(keys) - 1)]
        u = ease((t - f0) / (f1 - f0)) if f1 > f0 else 0.0
        rots = {}
        for b in names:
            q0, q1 = p0.rots[b], p1.rots[b]
            if q0.dot(q1) < 0: q1 = -q1
            q = q0.slerp(q1, u)
            if hold_wobble and b in ("spine_02", "spine_03"):
                q = q @ Euler((math.radians(hold_wobble * math.sin(t * 0.21)), 0, 0)).to_quaternion()
            rots[b] = q
        seq.append({"rots": rots, "locs": {"pelvis": p0.pl.lerp(p1.pl, u)}})
    overlap(seq)                                                  # upper body follows through like a real one
    feet.solve(feet.Rest(MC.rig()), seq)                          # feet stay planted while the body moves
    for fr in seq:
        for b in names: out["bones"].setdefault(b, []).append([round(x, 4) for x in fr["rots"][b]])
        out["pelvis_loc"].append([round(x, 4) for x in fr["locs"]["pelvis"]])
    for b in list(out["bones"]):
        v = out["bones"][b]
        if all(x == v[0] for x in v): out["bones"][b] = [v[0]]
    json.dump(out, open(os.path.join(DATA, name + ".json"), "w"), separators=(",", ":"))
    print(f"keyed {name}: {n} frames, contact {contact}")


# ---------------------------------------------------------------- the moves
GUARD = ("mc_guard_box", 0)
STAND = ("mc_punch_l_wide", 0)


def reactions():
    g = lambda: Pose(*GUARD).hands("fist", "fist")
    # a straight hit to the face: head snaps back, chest arches, arms fly a little, hips pushed back
    k1 = g().turn(Head=(-28, 0, 0), neck_01=(-12, 0, 0), spine_03=(-14, 0, 0), spine_02=(-8, 0, 0),
                  upperarm_l=(0, 0, 12), upperarm_r=(0, 0, -12)).move(dy=0.07, dz=-0.02).hands("open", "open")
    k2 = g().turn(Head=(-8, 0, 0), spine_03=(-4, 0, 0)).move(dy=0.05)
    save("hk_react_face", [(0, g()), (3, k1), (9, k1.copy().turn(Head=(6, 0, 0))), (16, k2), (26, g())], contact=0,
         tags=["react"], note="flinch from a hit to the face: head snaps back, recovers to guard")
    # a hit to the stomach: folds forward, knees dip
    k1 = g().turn(spine_01=(16, 0, 0), spine_02=(18, 0, 0), spine_03=(10, 0, 0), Head=(-12, 0, 0),
                  thigh_l=(-12, 0, 0), thigh_r=(-12, 0, 0), calf_l=(22, 0, 0), calf_r=(22, 0, 0),
                  foot_l=(-10, 0, 0), foot_r=(-10, 0, 0)).move(dy=0.08, dz=-0.07)
    save("hk_react_gut", [(0, g()), (4, k1), (12, k1.copy().turn(spine_02=(-4, 0, 0))), (28, g())], contact=0,
         tags=["react"], note="hit to the stomach: folds forward, knees dip, recovers")
    # hooks from either side: head and chest whip round, leaning away
    for side, s in (("l", 1), ("r", -1)):
        k1 = g().turn(Head=(-8, 30 * s, 16 * s), neck_01=(0, 10 * s, 6 * s), spine_03=(-4, 14 * s, 8 * s),
                      spine_02=(0, 8 * s, 4 * s)).move(dx=-0.05 * s, dy=0.04)
        save(f"hk_react_side_{side}", [(0, g()), (3, k1), (9, k1.copy().turn(Head=(0, -6 * s, 0))), (24, g())], contact=0,
             tags=["react"], note=f"hit from the {'left' if side == 'l' else 'right'}: head and chest turn away")
    # a heavy hit: big arch back, arms thrown, hips shoved back further (a stagger, still on the feet)
    k1 = g().turn(Head=(-30, 0, 0), neck_01=(-14, 0, 0), spine_03=(-20, 0, 0), spine_02=(-12, 0, 0), spine_01=(-6, 0, 0),
                  upperarm_l=(0, 0, 28), upperarm_r=(0, 0, -28), lowerarm_l=(0, 0, 20), lowerarm_r=(0, 0, -20),
                  thigh_l=(10, 0, 0), thigh_r=(-14, 0, 0), calf_r=(18, 0, 0)).move(dy=0.16, dz=-0.04).hands("open", "open")
    k2 = g().turn(spine_02=(10, 0, 0), spine_03=(8, 0, 0), Head=(-6, 0, 0)).move(dy=0.14, dz=-0.06)
    save("hk_stagger", [(0, g()), (4, k1), (11, k1.copy().turn(Head=(8, 0, 0))), (20, k2), (36, g())], contact=0,
         tags=["react"], note="heavy hit: arches back and staggers, stays standing, back to guard")
    # blocking a hit on the guard: arms driven back into the face, small slide
    k1 = g().turn(spine_03=(-6, 0, 0), Head=(6, 0, 0), lowerarm_l=(0, 0, 10), lowerarm_r=(0, 0, -10)).move(dy=0.05)
    save("hk_block_hit", [(0, g()), (2, k1), (12, g())], contact=0, tags=["react", "block"], note="takes a hit on the guard")


def signs():
    st = lambda: Pose(*STAND).hands("relax", "relax")
    out = Vector((0, 0, 0))
    # elbows hang down and out
    PL, PR = (0.55, 0.0, 0.7), (-0.55, 0.0, 0.7)
    # two-handed animal sign: hands side by side in front of the chest, fingers forward, palms facing each other
    k = st().ik("l", (0.035, -0.30, 1.31), PL, fingers=(0, -1, 0.15), palm=(-1, 0, 0)) \
            .ik("r", (-0.035, -0.30, 1.31), PR, fingers=(0, -1, 0.15), palm=(1, 0, 0)).hands("knife", "knife").turn(Head=(8, 0, 0))
    save("hk_sign_dog", [(0, st()), (8, k), (40, k.copy()), (50, st())], contact=8, tags=["sign"], hold_wobble=0.6,
         note="two-handed shadow-animal hand sign at the chest, held ~1 s")
    # hands pressed together, fingers up, at the chest (a summoning / domain sign)
    k = st().ik("l", (0.03, -0.26, 1.27), PL, fingers=(0, -0.15, 1), palm=(-1, 0, 0)) \
            .ik("r", (-0.03, -0.26, 1.27), PR, fingers=(0, -0.15, 1), palm=(1, 0, 0)).hands("claw", "claw").turn(Head=(10, 0, 0))
    save("hk_sign_hands_together", [(0, st()), (8, k), (40, k.copy()), (50, st())], contact=8, tags=["sign"], hold_wobble=0.6,
         note="palms together at the chest, fingers up and bent, held ~1 s")
    # cross sign: two fingers of each hand, crossed in front of the chest
    k = st().ik("r", (-0.02, -0.30, 1.30), PR, fingers=(0, -0.1, 1), palm=(1, 0, 0)) \
            .ik("l", (0.10, -0.33, 1.38), PL, fingers=(-1, 0, 0.1), palm=(0, 0, -1)).hands("two", "two")
    save("hk_sign_cross", [(0, st()), (7, k), (36, k.copy()), (46, st())], contact=7, tags=["sign"], hold_wobble=0.6,
         note="two fingers of each hand crossed in front of the chest")
    # one hand raised by the face, two fingers up (a calm 'domain' gesture)
    k = st().ik("r", (-0.10, -0.24, 1.52), PR, fingers=(0, -0.1, 1), palm=(0, -1, 0)).hands("relax", "two").turn(Head=(-4, -6, 0))
    save("hk_sign_two_fingers", [(0, st()), (9, k), (40, k.copy()), (50, st())], contact=9, tags=["sign"], hold_wobble=0.6,
         note="right hand by the face, two fingers raised")
    # energy orb charge: right palm up at the stomach, left hand cupped over it
    k = st().turn(spine_02=(8, 0, 0), Head=(14, 0, 0)) \
            .ik("r", (-0.07, -0.36, 1.10), PR, fingers=(0.2, -1, 0), palm=(0, 0, 1)) \
            .ik("l", (-0.05, -0.33, 1.30), PL, fingers=(-0.3, -1, 0), palm=(0, 0, -1)).hands("claw", "claw")
    save("hk_charge_orb", [(0, st()), (10, k), (45, k.copy()), (50, k.copy())], contact=10, tags=["energy"], hold_wobble=1.2,
         note="charges an energy ball between the hands (right palm up); hold, then throw with hk_orb_thrust")
    k2 = st().ik("r", (-0.12, -0.62, 1.32), PR, fingers=(0, -1, 0.2), palm=(0, -1, 0)).hands("relax", "open") \
             .turn(spine_02=(-4, -14, 0), spine_03=(0, -10, 0)).move(dy=-0.06)
    save("hk_orb_thrust", [(0, k.copy()), (5, k2), (24, k2.copy()), (36, st())], contact=5, bone="hand_r", tags=["energy"],
         note="drives the charged orb forward with the right palm (starts from the hk_charge_orb pose)")
    # two-hand blast: gathers at the right hip, then pushes both palms forward
    gath = st().turn(spine_02=(0, 18, 0), spine_03=(0, 10, 0), Head=(0, -18, 0)) \
               .ik("r", (-0.20, -0.20, 1.04), PR, fingers=(0, -1, 0), palm=(0.3, 0, 1)) \
               .ik("l", (-0.13, -0.24, 1.20), PL, fingers=(0, -1, 0), palm=(-0.3, 0, -1)).hands("claw", "claw")
    push = st().ik("r", (-0.09, -0.60, 1.36), PR, fingers=(0, -0.3, 1), palm=(0, -1, 0)) \
               .ik("l", (0.09, -0.60, 1.36), PL, fingers=(0, -0.3, 1), palm=(0, -1, 0)).hands("open", "open") \
               .turn(spine_02=(-6, 0, 0)).move(dy=-0.05)
    save("hk_blast_two_hand", [(0, st()), (10, gath), (34, gath.copy()), (38, push), (62, push.copy()), (74, st())], contact=38,
         bone="hand_r", tags=["energy"], hold_wobble=1.0,
         note="gathers energy at the right hip (frames 10-34), then pushes both palms forward at 38 and holds the beam")
    # finger beam: points straight at the target
    k = st().ik("r", (-0.16, -0.62, 1.42), PR, fingers=(0, -1, 0.05), palm=(1, 0, 0)).hands("relax", "point") \
            .turn(spine_03=(0, -8, 0))
    save("hk_finger_beam", [(0, st()), (8, k), (40, k.copy()), (50, st())], contact=8, bone="hand_r", tags=["energy"],
         note="points the right index finger at the target (a beam from the fingertip)")
    # crossed-arms guard (X block) in front of the face
    k = st().turn(spine_02=(8, 0, 0), Head=(10, 0, 0)).move(dz=-0.04) \
            .ik("l", (-0.08, -0.30, 1.52), PL, fingers=(-0.6, -0.2, 1), palm=(0, 1, 0)) \
            .ik("r", (0.08, -0.33, 1.50), PR, fingers=(0.6, -0.2, 1), palm=(0, 1, 0)).hands("fist", "fist")
    save("hk_x_block", [(0, st()), (5, k), (30, k.copy()), (40, st())], contact=5, tags=["block"],
         note="forearms crossed in front of the face")
    # beckon: 'come on' with the right hand, fingers curling twice
    a = st().ik("r", (-0.16, -0.45, 1.20), PR, fingers=(0, -1, 0.1), palm=(0, 0, 1)).hands("relax", "open")
    b = a.copy().hands(None, "claw")
    save("hk_beckon", [(0, st()), (8, a), (14, b), (20, a.copy()), (26, b.copy()), (32, a.copy()), (44, st())],
         tags=["taunt"], note="beckons the opponent: right palm up, fingers curl twice")


if __name__ == "__main__":
    reactions(); signs()

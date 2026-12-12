"""Foot clean-up for the mannequin (UAL rig): planted feet stay put, soles lie flat, toes stay on the floor.

Mocap feet (CMU) come out with curled-up toes, rolled ankles and toes hovering a few cm off the floor, and blending
one move into the next makes planted feet skate. `solve()` fixes both:

  1. contact: a foot is planted while its ankle is low and slow and the body is upright
  2. planted feet are pinned (world space, so it also works while the character is moved along a path)
     and their sole is laid flat; the yaw still follows the motion, so pivots on the spot still turn
  3. two-bone leg IK (hip fixed, knee keeps its own direction) puts the ankle where it must be
  4. toes: the rest bend, flattened onto the floor when the ball of the foot touches it (heel raised)
  5. (calibrate=True, for raw mocap) the foot orientation error measured while planted is removed in the air too

Used by mocap.py when a move is built, and by vslib.Hero.drive on every baked fight (VS_FEET=0 turns that off).
"""
import math
from mathutils import Matrix, Vector, Quaternion

import os
_DEBUG = os.environ.get("FEET_DEBUG")
ANKLE_H = 0.104                                  # rest ankle height, sole flat (m, mannequin space)
SIDES = ("l", "r")


class Rest:
    def __init__(self, rig):
        B = rig.data.bones
        self.ml = {b.name: b.matrix_local.copy() for b in B}
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in B}
        self.rel = {n: (self.ml[p].inverted() @ self.ml[n]) if p else self.ml[n] for n, p in self.parent.items()}
        # the knee's forward direction (-Y at rest) in each thigh's local frame
        self.knee = {s: self.ml[f"thigh_{s}"].to_3x3().inverted() @ Vector((0, -1, 0)) for s in SIDES}
        self.len = {s: ((B[f"calf_{s}"].head_local - B[f"thigh_{s}"].head_local).length,
                        (B[f"foot_{s}"].head_local - B[f"calf_{s}"].head_local).length) for s in SIDES}


def _soft(d, reach, soft=0.04):
    """soft IK: near full stretch the leg eases out instead of snapping straight (no knee pops)."""
    da = reach * (1 - soft)
    if d <= da: return d
    return min(da + reach * soft * (1 - math.exp(-(d - da) / (reach * soft))), reach * 0.9995)


def _chain(R, rots, locs, names):
    """armature-space 4x4 of `names` (each one's parents must come first in the list or be in it)."""
    out = {}
    for n in names:
        p = R.parent[n]
        base = (out[p] @ R.rel[n]) if p else R.rel[n].copy()
        l = locs.get(n)
        out[n] = base @ (Matrix.Translation(l) if l is not None else Matrix()) @ rots.get(n, Quaternion()).to_matrix().to_4x4()
    return out


def _chain_names(R, s):
    names, n = [], f"ball_{s}"
    while n: names.append(n); n = R.parent[n]
    return names[::-1]


def _local(R, posed, n, M3):
    """local rotation of bone n whose armature-space 3x3 should be M3 (parent taken from posed)."""
    p = R.parent[n]
    base = (posed[p] @ R.rel[n]) if p else R.rel[n]
    return (base.to_3x3().inverted() @ M3).to_quaternion()


def _yaw_flat(R, s, fwd):
    """armature-space 3x3 of a flat foot (rest pitch/roll) whose toes point along horizontal `fwd`."""
    rest = R.ml[f"foot_{s}"].to_3x3()
    rd = rest.col[1].copy(); rd.z = 0
    f = fwd.copy(); f.z = 0
    if f.length < 1e-6 or rd.length < 1e-6: return rest
    a = math.atan2(f.y, f.x) - math.atan2(rd.y, rd.x)
    return Matrix.Rotation(a, 3, "Z") @ rest


def _segments(flags, min_len=3):
    segs, i, n = [], 0, len(flags)
    while i < n:
        if flags[i]:
            j = i
            while j + 1 < n and flags[j + 1]: j += 1
            if j - i + 1 >= min_len: segs.append((i, j))
            i = j + 1
        else: i += 1
    return segs


def solve(R, frames, W=None, calibrate=False, relift=False, fps=30, ramp=3, scale=1.0, max_drift=0.12, cuts=()):
    """frames: list of {"rots": {bone: Quaternion local}, "locs": {bone: Vector local}} (pelvis / root locations).
    W: per-frame object world matrix (None = identity). scale: world metres per mannequin metre.
    cuts: frames where a new shot starts (hard cut): nothing is pinned or stepped across them.
    Changes frames in place (thigh/calf/foot/ball rotations, and the pelvis height if relift). Returns contact weights."""
    n = len(frames)
    if n == 0: return {}
    W = W or [Matrix()] * n
    Winv = [w.inverted() for w in W]
    names = {s: _chain_names(R, s) for s in SIDES}
    def posed_all(fr):
        out = {}
        for s in SIDES: out.update(_chain(R, fr["rots"], fr.get("locs", {}), names[s]))
        return out
    P = [posed_all(fr) for fr in frames]

    # 1. contact
    vmax = 0.55 / fps                                             # m per frame (mannequin units)
    weights = {}
    for s in SIDES:
        fk = f"foot_{s}"
        wpos = [W[t] @ P[t][fk].translation for t in range(n)]
        flags, low = [], []
        for t in range(n):
            a = P[t][fk].translation
            up = P[t]["pelvis"].translation.z > 0.55
            t0, t1 = max(t - 1, 0), min(t + 1, n - 1)
            v = (wpos[t1] - wpos[t0]).xy.length / max(t1 - t0, 1) / scale
            if t in cuts or t + 1 in cuts: v = 0.0                    # (speed across a cut means nothing)
            flags.append(up and a.z < 0.165 and v < vmax and t not in cuts); low.append(up and a.z < 0.2 and t not in cuts)
        segs = _segments(flags, 2)
        w = [0.0] * n
        for a, b in segs:
            for t in range(a, b + 1):
                e = min(t - a + 1 if a > 0 else ramp + 1, b - t + 1 if b < n - 1 else ramp + 1, ramp + 1) / (ramp + 1)
                w[t] = max(w[t], e * e * (3 - 2 * e))
        weights[s] = (w, segs, wpos, low)

    # 2. optional relift (raw mocap): planted ankles should sit at ANKLE_H
    if relift:
        hs = [P[t][f"foot_{s}"].translation.z for s in SIDES for t in range(n) if weights[s][0][t] > 0.99]
        if hs:
            hs.sort(); dz = max(-0.06, min(0.06, hs[len(hs) // 2] - ANKLE_H))
            for fr in frames:
                if "pelvis" in fr.get("locs", {}):
                    # pelvis location is in pelvis-parent space; for the UAL rig that's the root bone (Z up = +Y local?)
                    fr["locs"]["pelvis"] = fr["locs"]["pelvis"] + _pelvis_dz(R, fr, dz)
            P = [posed_all(fr) for fr in frames]

    # 3. calibration (orientation error of planted mocap feet, in the foot's own frame)
    calib = {}
    for s in SIDES:
        w, segs, _, _ = weights[s]
        if not calibrate: calib[s] = Quaternion(); continue
        acc, cnt = Vector((0, 0, 0, 0)), 0
        for t in range(n):
            if w[t] > 0.99:
                M = P[t][f"foot_{s}"].to_3x3()
                F = _yaw_flat(R, s, M.col[1])
                d = (M.inverted() @ F).to_quaternion()
                if cnt and Vector(d).dot(acc) < 0: d.negate()
                acc += Vector(d); cnt += 1
        calib[s] = Quaternion(acc.normalized()) if cnt else Quaternion()

    # 4. pins, and steps: a foot that would slide along the floor from one pin to the next takes a quick step instead
    locks, steps, windows = {}, {}, {}
    for s in SIDES:
        w, segs, wpos, low = weights[s]
        lock = [None] * n
        for a, b in segs:                                          # pin each planted stretch at its calmest frame
            mid = min(range(a, b + 1), key=lambda t: (wpos[min(t + 1, n - 1)] - wpos[max(t - 1, 0)]).length)
            drift = max((wpos[t] - wpos[mid]).xy.length for t in range(a, b + 1)) / scale
            if drift > max_drift: continue                         # the body glides (moved by a path): flatten only
            for t in range(a, b + 1): lock[t] = wpos[mid]
        step = [None] * n; win = []
        runs = [(a, b) for a, b in segs if lock[a] is not None]
        for (a1, b1), (a2, b2) in zip(runs, runs[1:]):
            gap = range(b1 + 1, a2)
            if len(gap) > 15 or not all(low[t] for t in gap): continue          # a real lifted step: keep it
            dist = (lock[a2] - lock[b1]).xy.length / scale
            if dist < 0.04: continue
            s0, s1 = b1, a2
            need = STEP_MIN - (s1 - s0)
            if need > 0: s0 = max(a1, s0 - (need + 1) // 2); s1 = min(b2, s1 + need - (b1 - s0))
            for os_, oe in windows.get("l", []) if s == "r" else []:  # don't step with both feet at once
                if s0 < oe and os_ < s1:
                    ns0 = max(s0, (os_ + oe) // 2); ns1 = max(s1, ns0 + STEP_MIN)
                    if ns1 <= b2: s0, s1 = ns0, ns1
            if s1 - s0 < 3: continue
            hgt = min(0.09, 0.035 + 0.12 * dist)
            for t in range(s0, s1 + 1): step[t] = ((t - s0) / (s1 - s0), lock[b1], lock[a2], hgt)
            for t in range(max(a1, s0 - ramp - 1), min(b2, s1 + ramp + 1) + 1): w[t] = 1.0   # fully pinned around it
            win.append((s0, s1))
        locks[s], steps[s], windows[s] = lock, step, win
        if _DEBUG:
            print("FEET", s, "runs", [(a, b, lock[a] is not None) for a, b in segs][:40])
            print("FEET", s, "low", "".join("L" if x else "." for x in low)[:480])
            print("FEET", s, "steps", win)

    # 5. per frame: targets, IK, foot and toe rotations
    for s in SIDES:
        w, segs, wpos, _ = weights[s]
        lock, step = locks[s], steps[s]
        L1, L2 = R.len[s]
        th, ca, fo, ba = (f"{p}_{s}" for p in ("thigh", "calf", "foot", "ball"))
        for t in range(n):
            fr, Pt = frames[t], P[t]
            M_foot = Pt[fo].to_3x3() @ calib[s].to_matrix()
            F = _yaw_flat(R, s, M_foot.col[1])
            wt = w[t]
            foot_M = M_foot if wt <= 0 else Quaternion.slerp(M_foot.to_quaternion(), F.to_quaternion(), wt).to_matrix() if wt < 1 else F
            ank = Pt[fo].translation.copy()
            if step[t] is not None:
                u, A_, B_, hgt = step[t]; e = u * u * (3 - 2 * u)
                ank = Winv[t] @ A_.lerp(B_, e); ank.z = ANKLE_H + hgt * math.sin(math.pi * u)
                foot_M = F
            elif wt > 0:
                tgt = (Winv[t] @ lock[t]) if lock[t] is not None else ank.copy()
                tgt.z = ANKLE_H
                ank = ank.lerp(tgt, wt)
            hip, knee = Pt[th].translation, Pt[ca].translation
            # two-bone IK
            d = ank - hip; dirv = d.normalized()
            dist = _soft(max(d.length, abs(L1 - L2) + 1e-4), L1 + L2)
            along = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist); h = math.sqrt(max(L1 * L1 - along * along, 0))
            pole = Pt[th].to_3x3() @ R.knee[s]                    # where the knee points comes from the thigh's twist
            pole = pole - dirv * pole.dot(dirv)
            if pole.length < 1e-6: pole = (knee - hip) - dirv * (knee - hip).dot(dirv)
            pole.normalize()
            knee2 = hip + dirv * along + pole * h
            ank2 = hip + dirv * dist
            q1 = (knee - hip).rotation_difference(knee2 - hip)
            thM = q1.to_matrix() @ Pt[th].to_3x3()
            fr["rots"][th] = _local(R, Pt, th, thM)
            posed = dict(Pt); posed[th] = Matrix.Translation(hip) @ thM.to_4x4()
            caM0 = q1.to_matrix() @ Pt[ca].to_3x3()
            q2 = (q1 @ (Pt[fo].translation - knee)).rotation_difference(ank2 - knee2)
            caM = q2.to_matrix() @ caM0
            posed[ca] = Matrix.Translation(knee2) @ caM.to_4x4()
            fr["rots"][ca] = _local(R, posed, ca, caM)
            if wt > 0 and ank2.z > ANKLE_H + 0.005:                 # leg can't reach: up on the ball of the foot
                fl = R.rel[ba].translation.length
                dv = foot_M.col[1].normalized()
                cur = math.asin(max(-1, min(1, dv.z)))
                want = math.asin(max(-1, min(1, (0.015 - ank2.z) / fl)))
                side = dv.cross(Vector((0, 0, 1)))
                if side.length > 1e-6 and want < cur:
                    foot_M = Matrix.Rotation((want - cur) * wt, 3, side.normalized()) @ foot_M
            posed[fo] = Matrix.Translation(ank2) @ foot_M.to_4x4()
            fr["rots"][fo] = _local(R, posed, fo, foot_M)
            # toes: rest bend relative to the foot; on the floor they lie flat
            ball_pos = posed[fo] @ Vector((0, (R.ml[ba].translation - R.ml[fo].translation).length, 0))
            restB = foot_M @ R.rel[ba].to_3x3()
            fwd = restB.col[1].copy(); fwd.z = 0
            flatB = _yaw_flat_ball(R, s, fwd)
            g = min(max((0.07 - ball_pos.z) / 0.05, 0), 1)       # ball within ~2-7 cm of the floor -> toes flat
            if Pt["pelvis"].translation.z < 0.55: g = 0.0            # (not while rolling / upside down)
            ballM = restB if g <= 0 else Quaternion.slerp(restB.to_quaternion(), flatB.to_quaternion(), g).to_matrix()
            fr["rots"][ba] = _local(R, posed, ba, ballM)
    # 6. ankle and toe limits, and smoothing in the air (mocap feet are unreliable when the body is upside down)
    for s in SIDES:
        w = weights[s][0]
        for b, lim in ((f"foot_{s}", ANKLE_LIM), (f"ball_{s}", TOE_LIM)):
            q = [fr["rots"].get(b, Quaternion()) for fr in frames]
            for i in range(n):
                if w[i] < 0.01: q[i] = _limit(q[i], lim)          # in the air only: planted feet are already flat
            for _ in range(3):
                q2 = list(q)
                for i in range(1, n - 1):
                    if w[i] > 0.99: continue
                    a_, c_ = q[i - 1], q[i + 1]
                    if _deg(a_, q[i]) > 25 or _deg(c_, q[i]) > 25:
                        m = a_.slerp(c_ if a_.dot(c_) >= 0 else -c_, 0.5)
                        q2[i] = m.slerp(q[i] if m.dot(q[i]) >= 0 else -q[i], 0.34)
                q = q2
            for fr, x in zip(frames, q): fr["rots"][b] = x
    return {s: weights[s][0] for s in SIDES}


ANKLE_LIM, TOE_LIM = 65.0, 45.0
STEP_MIN = 6                                     # frames a synthesized step takes, at least


def _deg(a, b):
    return math.degrees(2 * math.acos(min(1.0, abs(a.dot(b)))))


def _limit(q, lim):
    """scale a local rotation down to at most `lim` degrees away from the rest pose."""
    q = q.normalized()
    if q.w < 0: q = -q
    ang = math.degrees(q.angle)
    return Quaternion().slerp(q, lim / ang) if ang > lim else q


def _yaw_flat_ball(R, s, fwd):
    rest = R.ml[f"ball_{s}"].to_3x3()
    rd = rest.col[1].copy(); rd.z = 0
    if fwd.length < 1e-6: return rest
    a = math.atan2(fwd.y, fwd.x) - math.atan2(rd.y, rd.x)
    return Matrix.Rotation(a, 3, "Z") @ rest


def _pelvis_dz(R, fr, dz):
    """pelvis local-location change that lowers the pelvis by dz in armature space."""
    root = R.rel["pelvis"].to_3x3()
    p = R.parent["pelvis"]
    if p: root = (R.rel[p] @ Matrix.Translation(fr.get("locs", {}).get(p, Vector())) @ fr["rots"].get(p, Quaternion()).to_matrix().to_4x4()).to_3x3() @ root
    return root.inverted() @ Vector((0, 0, -dz))

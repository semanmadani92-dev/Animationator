"""Load the saved moves as Blender actions that the fight scripts use exactly like the pack's clips.

    import moves.lib as M
    A = K.clips(); M.add_all(A)              # A["mc_roundhouse_r"], A["mc_roundhouse_r@anime"] ... next to the pack's clips
    M.info("mc_roundhouse_r")                # contact frame, striking bone, tags, source
    L.clip(A["mc_roundhouse_r@anime"], t0)   # contact lands at t0 + M.contact("mc_roundhouse_r", "anime")

Styles:
    (none)   real-time mocap
    anime    snappier: wind-up a little slower, the last frames before contact squeezed, 2 held frames on contact,
             a slower settle (anime / fighting-game timing)
"""
import os, json, glob, math
import bpy
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
_INFO = {}


def names():
    return sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(DATA, "*.json")))


def info(name):
    if name not in _INFO:
        if name.endswith(MIRROR): _INFO[name] = mirror(info(name[:-len(MIRROR)]))
        else: _INFO[name] = json.load(open(os.path.join(DATA, name + ".json")))
    return _INFO[name]


# ---------------------------------------------------------------- mirrored moves (left <-> right)
MIRROR = "_mirror"                   # "mc_lunge_punch_mirror": the same move done with the other hand / foot
_REST = {}


def _rest():
    """the mannequin's rest skeleton (rest.json): parent, rest matrix, and bones parents-first."""
    if not _REST:
        from mathutils import Matrix
        raw = json.load(open(os.path.join(HERE, "rest.json")))
        ml = {n: Matrix(v["ml"]) for n, v in raw.items()}
        par = {n: v["parent"] for n, v in raw.items()}
        depth = lambda n: 0 if not par[n] else 1 + depth(par[n])
        _REST.update(ml=ml, par=par, order=sorted(raw, key=depth),
                     rel={n: (ml[p].inverted() @ ml[n]) if p else ml[n].copy() for n, p in par.items()})
    return _REST


def side_swap(n):
    for a, b in (("_l", "_r"), ("_r", "_l")):
        if n.endswith(a): return n[:-2] + b
    return n


def _fk(d, t):
    """armature-space 4x4 of every bone at frame t of move data d."""
    from mathutils import Matrix
    R = _rest(); out = {}
    pl = Vector(d["pelvis_loc"][min(t, len(d["pelvis_loc"]) - 1)])
    for n in R["order"]:
        p = R["par"][n]; base = (out[p] @ R["rel"][n]) if p else R["rel"][n]
        seq = d["bones"].get(n); q = Quaternion(seq[min(t, len(seq) - 1)]) if seq else Quaternion()
        out[n] = base @ (Matrix.Translation(pl) if n == "pelvis" else Matrix()) @ q.to_matrix().to_4x4()
    return out


def mirror(d):
    """the move done with the other side: every pose reflected across the body's middle (x -> -x), bones swapped."""
    from mathutils import Matrix
    R = _rest(); S = Matrix.Diagonal((-1, 1, 1))
    D = {n: (S @ R["ml"][n].to_3x3()).inverted() @ R["ml"][side_swap(n)].to_3x3() for n in R["order"] if side_swap(n) in R["ml"]}
    keep = {side_swap(b) for b in d["bones"]}
    out = dict(d); out["bones"] = {b: [] for b in keep}; out["pelvis_loc"] = []
    out["name"] = d["name"] + MIRROR; out["note"] = d.get("note", "") + " (mirrored)"
    out["bone"] = "+".join(side_swap(b) for b in d["bone"].split("+")) if d.get("bone") else d.get("bone")
    out["hands"] = list(reversed(d.get("hands") or []))
    for t in range(d["frames"]):
        P = _fk(d, t); M = {}
        for n in R["order"]:
            src = side_swap(n)
            if src not in P or src not in D: continue
            p = R["par"][n]; base = (M[p] @ R["rel"][n]) if p else R["rel"][n]
            W3 = S @ P[src].to_3x3() @ D[src]
            q = (base.to_3x3().inverted() @ W3).to_quaternion()
            loc = Vector()
            if n == "pelvis":
                loc = base.inverted() @ (S @ P[src].translation)
                out["pelvis_loc"].append([round(x, 4) for x in loc])
            M[n] = base @ Matrix.Translation(loc) @ q.to_matrix().to_4x4()
            if n in keep: out["bones"][n].append([round(x, 4) for x in q])
    return out


def stance(name, style=None, end=False):
    """where the feet are at the first (or last) frame: ((x, y) left ankle, (x, y) right ankle), relative to the
    hips, in the fighter's frame. Used to pick the version of a move that continues the current stance."""
    d = info(name); ts = _warp(d, style); t = int(round(ts[-1] if end else ts[0]))
    P = _fk(d, t); h = P["pelvis"].translation
    return tuple((P[f"foot_{s}"].translation - h).xy for s in "lr")


_BODY = ("pelvis", "spine_02", "spine_03", "Head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r",
         "thigh_l", "thigh_r", "calf_l", "calf_r")


def _pose(name, style=None, end=False):
    """armature-space rotations of the main body parts at the first (or last) frame."""
    d = info(name); ts = _warp(d, style); t = int(round(ts[-1] if end else ts[0]))
    P = _fk(d, t)
    return {k: P[k].to_quaternion() for k in _BODY}


def get(A, key):
    """A[key], building the action on demand (for mirrored moves: 'mc_jab_l_mirror@anime')."""
    if key not in A:
        nm, _, st = key.partition("@"); A[key] = action(nm, st or None)
    return A[key]


def _warp(d, style):
    """source frame (float) for each output frame."""
    n, c = d["frames"], d.get("contact")
    if style != "anime" or c is None: return [float(i) for i in range(n)]
    ts, t = [], 0.0
    wind_end = max(0, c - 5)
    while t < wind_end: ts.append(t); t += 0.85                    # wind-up / anticipation: a touch slower
    t = float(wind_end)
    while t < c: ts.append(t); t += 1.7                            # the strike: fast
    ts += [float(c)] * 3                                           # impact: held
    t = c + 0.8
    while t < c + 6: ts.append(t); t += 0.6                        # follow-through: slow, it "hangs"
    while t <= n - 1: ts.append(t); t += 0.9
    return ts


def contact(name, style=None):
    d = info(name); c = d.get("contact")
    if c is None or style != "anime": return c
    return _warp(d, style).index(float(c))


def action(name, style=None):
    key = name + (("@" + style) if style else "")
    if key in bpy.data.actions: return bpy.data.actions[key]
    d = info(name); ts = _warp(d, style)
    act = bpy.data.actions.new(key); act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name="Rig")
    strip = act.layers.new("Layer").strips.new(type="KEYFRAME")
    cb = strip.channelbag(slot, ensure=True)
    def put(path, idx, vals):
        fc = cb.fcurves.new(path, index=idx)
        fc.keyframe_points.add(len(vals))
        co = []
        for i, v in enumerate(vals): co += [i, v]
        fc.keyframe_points.foreach_set("co", co)
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    for bone, seq in d["bones"].items():
        if len(seq) == 1: qs = [Quaternion(seq[0])] * len(ts)
        else:
            qs = []
            for t in ts:
                i = min(int(t), len(seq) - 2); u = t - i
                qs.append(Quaternion(seq[i]).slerp(Quaternion(seq[i + 1]), u))
            for k in range(1, len(qs)):                                    # keep neighbours on the same side
                if qs[k].dot(qs[k - 1]) < 0: qs[k].negate()
        for j in range(4): put(f'pose.bones["{bone}"].rotation_quaternion', j, [q[j] for q in qs])
    pl = d["pelvis_loc"]; locs = []
    for t in ts:
        i = min(int(t), len(pl) - 2); u = t - i
        locs.append(Vector(pl[i]).lerp(Vector(pl[i + 1]), u))
    for j in range(3): put('pose.bones["pelvis"].location', j, [v[j] for v in locs])
    return act


def add_all(A, styles=(None, "anime")):
    for n in names():
        for s in styles: A[n + (("@" + s) if s else "")] = action(n, s)
    return A


# ---------------------------------------------------------------- chaining moves without sliding back
def _pelvis_base(rig):
    """3x3 that turns the pelvis bone's local location into armature space (root not animated)."""
    B = rig.data.bones; b = B["pelvis"]
    rel = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local
    return (B["root"].matrix_local @ rel).to_3x3() if b.parent else rel.to_3x3()


class Seq:
    """A fighter's timeline as a chain of moves, blended the way games do it (root motion):
      - every move plays in place: its forward / sideways travel is taken out of the hips
      - the fighter is carried along by the blended travel of whatever is playing, so a stepping punch moves
        them forward for good and nothing slides back when one move blends into the next
      - blends are smoothstep cross-fades, and a seamless fight stance loops underneath
      - H.drive then pins planted feet through the blends (moves/feet.py)

        s = M.Seq(A, H.src)                                   # base: the boxing guard loop
        t = s.play("mc_lunge_punch@anime", 30)                # returns the frame the move ends
        s.play("mc_roundhouse_r@anime", t - 3)                # start the next one a little early: smoother
        H.drive(s.layers, s.path(lambda t: (x0, 0, 0, yaw)), END)

    s.carry(t): the (x, y, 0) travelled by frame t in the fighter's own frame (-Y = forward). s.contact(i): contact
    frame of the i-th move played."""
    def __init__(self, A, rig, base="mc_guard_box_loop", base_speed=1.0):
        import layers as L
        self.A, self.rig, self.L = A, rig, L
        self.B3 = _pelvis_base(rig); self.B3i = self.B3.inverted()
        self.layers = [(L.clip(A[base], 0, loop=True, speed=base_speed), lambda t: 1)]; self.base = base
        self.items = []; self._cum = [Vector((0, 0, 0))]

    def _xy(self, act, f):
        l = self.L.sample(act, f).get("pelvis", (Vector(), None, None))[0]
        v = self.B3 @ l; v.z = 0; return v

    def _pick(self, key, t0, blend_in):
        """the move or its mirror image, whichever starts closest to the stance the fighter is in."""
        nm, _, st = key.partition("@"); st = st or None
        base_nm = nm[:-len(MIRROR)] if nm.endswith(MIRROR) else nm
        if not os.path.exists(os.path.join(DATA, base_nm + ".json")): return key
        prev = self.items[-1] if self.items else None
        if prev and prev["t1"] + 4 >= t0 - blend_in:
            pn, _, ps = prev["key"].partition("@"); cur = stance(pn, ps or None, end=True)
        elif os.path.exists(os.path.join(DATA, self.base + ".json")): cur = stance(self.base)
        else: return key
        best = None
        for cand in (base_nm, base_nm + MIRROR):
            l, r = stance(cand, st)
            cost = (l - cur[0]).length + (r - cur[1]).length
            if best is None or cost < best[0]: best = (cost, cand)
        return best[1] + (("@" + st) if st else "")

    def play(self, key, t0, speed=1.0, blend_in="auto", blend_out=6, hold=0, mirror="auto"):
        """play move `key` (A key, e.g. 'mc_jab_l@anime') from frame t0; it fades in over blend_in frames before t0
        and back to the stance over blend_out frames around its end. hold: extra frames on the last pose.
        blend_in="auto": 3 to 8 frames, longer when the move starts far from the pose the fighter is in.
        mirror="auto": use the move or its mirror image (other hand / foot), whichever continues the current stance
        best; False: exactly `key`. The key actually used is in s.items[-1]["key"]."""
        if mirror == "auto": key = self._pick(key, t0, 4 if blend_in == "auto" else blend_in)
        if blend_in == "auto": blend_in = self._blend_len(key, t0)
        L, act = self.L, get(self.A, key)
        f0, f1 = act.frame_range
        t1 = t0 + (f1 - f0) / speed + hold
        a, b, c, d = t0 - blend_in, t0, t1 - blend_out * 0.5, t1 + blend_out * 0.5
        start = self._xy(act, f0)
        def fn(t, act=act, t0=t0, speed=speed, start=start, f0=f0, f1=f1):
            f = min(max(f0 + (t - t0) * speed, f0), f1)
            p = L.sample(act, f)
            if "pelvis" in p:                                         # in place: travel goes to the path instead
                l, q, sc = p["pelvis"]; dv = self.B3 @ l - start; dv.z = 0
                p = dict(p); p["pelvis"] = (l - self.B3i @ dv, q, sc)
            return p
        w = lambda t, a=a, b=b, c=c, d=d: L.env(t, a, b, c, d)
        self.layers.append((fn, w))
        self.items.append(dict(key=key, act=act, t0=t0, t1=t1, speed=speed, w=w, f0=f0, f1=f1, a=a))
        self._cum = [Vector((0, 0, 0))]
        return int(round(t1))

    def _blend_len(self, key, t0):
        nm, _, st = key.partition("@"); st = st or None
        prev = self.items[-1] if self.items else None
        if prev and prev["t1"] + 4 >= t0 - 4:
            pn, _, ps = prev["key"].partition("@"); a = _pose(pn, ps or None, True)
        elif os.path.exists(os.path.join(DATA, self.base + ".json")): a = _pose(self.base, None, False)
        else: return 4
        if not os.path.exists(os.path.join(DATA, nm.replace(MIRROR, "") + ".json")): return 4
        b = _pose(nm, st, False)
        diff = sum(math.degrees(a[k].rotation_difference(b[k]).angle) for k in a) / len(a)
        return int(min(8, max(3, round(2 + diff / 8))))

    def contact(self, i=-1):
        it = self.items[i]; nm, _, st = it["key"].partition("@")
        c = contact(nm, st or None)
        return None if c is None else it["t0"] + c / it["speed"]

    def _eff(self, t):
        """effective weight of each move in the final blend (later layers cover earlier ones)."""
        ws = [it["w"](t) for it in self.items]; eff = [0.0] * len(ws); cover = 1.0
        for k in range(len(ws) - 1, -1, -1):
            eff[k] = ws[k] * cover; cover *= 1 - ws[k]
        return eff

    def carry(self, t):
        t = int(t)
        while len(self._cum) <= t:
            u = len(self._cum) - 1; step = Vector((0, 0, 0))
            for it, e in zip(self.items, self._eff(u + 0.5)):
                if e <= 0: continue
                fa = min(max(it["f0"] + (u - it["t0"]) * it["speed"], it["f0"]), it["f1"])
                fb = min(max(it["f0"] + (u + 1 - it["t0"]) * it["speed"], it["f0"]), it["f1"])
                if fb > fa: step += (self._xy(it["act"], fb) - self._xy(it["act"], fa)) * e
            self._cum.append(self._cum[-1] + step)
        return self._cum[max(t, 0)].copy()

    def path(self, base_path):
        """wrap path(t) -> (x, y, z, yaw) so the fighter keeps the ground each move covered."""
        from mathutils import Matrix
        def fn(t):
            x, y, z, yaw = base_path(t)
            off = Matrix.Rotation(yaw, 3, "Z") @ self.carry(t)
            return (x + off.x, y + off.y, z, yaw)
        return fn

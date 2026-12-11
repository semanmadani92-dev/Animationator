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
    if name not in _INFO: _INFO[name] = json.load(open(os.path.join(DATA, name + ".json")))
    return _INFO[name]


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
def _pelvis_xy(rig, act, f):
    """armature-space pelvis position of `act` at frame f (rest data from `rig`, a UAL mannequin)."""
    import layers as L
    from mathutils import Matrix
    p = L.sample(act, f); B = rig.data.bones
    M = Matrix()
    for n in ("root", "pelvis"):
        b = B[n]; rel = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local
        l, q, _ = p.get(n, (Vector(), Quaternion(), None))
        M = M @ rel @ Matrix.Translation(l) @ q.to_matrix().to_4x4()
    return M.translation


class Seq:
    """A fighter's timeline as a chain of moves. Each move starts where the last one ended (a stepping punch moves the
    fighter forward for good instead of sliding back when it blends out), blends are smoothstep cross-fades, and a
    fight stance loops underneath.

        s = M.Seq(A, H.src)                                   # base: the boxing guard, looping
        t = s.play("mc_lunge_punch@anime", 30)                # returns the frame the move ends
        s.play("mc_roundhouse_r@anime", t - 4)                # overlap a little: smoother
        H.drive(s.layers, s.path(lambda t: (x0, 0, 0, yaw)), END)

    s.carry(t) is the extra (x, y) the fighter has travelled by frame t, in the fighter's own frame (-Y = forward);
    s.path() adds it to a path. Use s.contact(i) for the contact frame of the i-th move played."""
    def __init__(self, A, rig, base="mc_guard_box_loop", base_speed=1.0):
        import layers as L
        self.A, self.rig, self.L = A, rig, L
        self.layers = [(L.clip(A[base], 0, loop=True, speed=base_speed), lambda t: 1)]
        self.items = []

    def play(self, key, t0, speed=1.0, blend_in=4, blend_out=8, hold=0):
        """play move `key` (A key, e.g. 'mc_jab_l@anime') from frame t0. blend_out: frames to fade back to the base
        after the move ends (or into whatever is played next). hold: extra frames to hold the last pose."""
        L, act = self.L, self.A[key]
        f0, f1 = act.frame_range
        t1 = t0 + (f1 - f0) / speed + hold
        a, b = t0 - blend_in, t0
        c, d = t1 - blend_out * 0.5, t1 + blend_out * 0.5
        self.layers.append((L.clip(act, t0, speed=speed), lambda t, a=a, b=b, c=c, d=d: L.env(t, a, b, c, d)))
        D = _pelvis_xy(self.rig, act, f1) - _pelvis_xy(self.rig, act, f0); D.z = 0
        self.items.append(dict(key=key, t0=t0, t1=t1, c=c, d=d, D=D, speed=speed))
        return int(round(t1))

    def contact(self, i=-1):
        it = self.items[i]; nm, _, st = it["key"].partition("@")
        c = contact(nm, st or None)
        return None if c is None else it["t0"] + c / it["speed"]

    def carry(self, t):
        v = Vector((0, 0, 0))
        for it in self.items:
            v += it["D"] * self.L.smooth((t - it["c"]) / max(it["d"] - it["c"], 1e-6))
        return v

    def path(self, base_path):
        """wrap path(t) -> (x, y, z, yaw) so the fighter keeps the ground each move covered."""
        from mathutils import Matrix
        def fn(t):
            x, y, z, yaw = base_path(t)
            off = Matrix.Rotation(yaw, 3, "Z") @ self.carry(t)
            return (x + off.x, y + off.y, z, yaw)
        return fn

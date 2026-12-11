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

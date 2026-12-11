"""fightkit: the parts every vs fight needs, so a new fight is mostly a beat sheet.

  cameras   fit(), pool(), autocam(): shots that keep their subjects framed, with automatic fixes
            (camera pushed out of bodies, pulled back until every face is in frame, a slow push-in on a still shot)
  spacing   axis_miss(), solve_spacing(): place the defender so every strike lands (no hand-tuned gaps)
  checks    teleports(), feet(), overlap(), framing(), camera_inside(), still(), report(): the glitch hunt,
            run before anything is rendered

Pure helpers: no scene setup here. Import after vslib (it needs bpy and mathutils).
"""
import math
from mathutils import Vector

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
ASPECT = 720 / 1280                     # vertical Shorts
SENSOR_H = 24.0                         # vslib.camera: sensor_fit VERTICAL, 24 mm


# ---------------------------------------------------------------- framing
def fit(pts, lens, ang, h=0.1, dmin=1.6, mx=0.74, my=0.7):
    """camera (loc, look) keeping every point inside the 9:16 frame, seen from the front (-Y) swung `ang` rad
    (+ = towards -X), `h` m above the points' centre. mx/my: how much of the frame they may fill."""
    c = sum(pts, Vector((0, 0, 0))) / len(pts)
    d = Vector((math.sin(ang), math.cos(ang), 0)); r = Vector((d.y, -d.x, 0))
    th, tv = (SENSOR_H / 2) * ASPECT / lens * mx, (SENSOR_H / 2) / lens * my
    D = dmin
    for p in pts:
        q = p - c; k = q.dot(d)
        D = max(D, abs(q.dot(r)) / th - k, abs(q.z - h) / tv - k)
    return c - d * D + Vector((0, 0, h)), c


def pool(t, f, end, w=6, step=3):
    """the points f(k) for frames around t: framing that looks a little ahead and behind does not jitter"""
    return [p for k in range(max(0, t - w), min(end, t + w) + 1, step) for p in f(k)]


def project(loc, look, lens, p):
    """where p lands in the frame: (x, y) in 0..1 (0,0 = bottom left) and its depth in front of the camera (m)"""
    fwd = (look - loc).normalized()
    right = fwd.cross(Vector((0, 0, 1)))
    right = right.normalized() if right.length > 1e-6 else Vector((1, 0, 0))
    up = right.cross(fwd)
    q = p - loc; z = q.dot(fwd)
    if z <= 1e-6: return 0.5, 0.5, z
    tv = (SENSOR_H / 2) / lens; th = tv * ASPECT
    return 0.5 + q.dot(right) / z / th / 2, 0.5 + q.dot(up) / z / tv / 2, z


def inside_frame(x, y, z, mx=(0.06, 0.94), my=(0.08, 0.95), zmin=0.3):
    return mx[0] < x < mx[1] and my[0] < y < my[1] and z > zmin


def _smooth_max(vals, w_max=6, w_avg=4):
    """a running max then a running mean: a back-off that starts early and eases in and out, never jumps"""
    n = len(vals)
    mx = [max(vals[max(0, i - w_max):i + w_max + 1]) for i in range(n)]
    return [sum(mx[max(0, i - w_avg):i + w_avg + 1]) / len(mx[max(0, i - w_avg):i + w_avg + 1]) for i in range(n)]


def autocam(shots, override, end, avoid=None, keep=None, min_move=0.004, drift=0.006, back_max=2.0):
    """Wrap a vslib.camera override with automatic fixes, worked out once over the whole fight:
      1) still shot: a camera that moves less than `min_move` m/frame on average gets a slow push-in (`drift` m/frame)
      2) inside a body: avoid(t) -> [(point, radius)]; the camera is pushed out to the radius
      3) framing: keep(i, t) -> [points]; the camera backs away along its view until every point is in frame
         (eased within the shot, so it never jumps)
    shots: the list given to vslib.camera ((first frame, loc0, loc1, look0, look1, lens), ...).
    Returns (new override, report lines)."""
    from layers import smooth as sm
    report = []
    base = {}
    for t in range(end + 1):
        i = max(k for k, s in enumerate(shots) if s[0] <= t)
        f0, l0, l1, k0, k1, lens = shots[i]; f1 = shots[i + 1][0] if i + 1 < len(shots) else end + 1
        u = sm((t - f0) / max(1, f1 - f0))
        loc, look = Vector(l0).lerp(Vector(l1), u), Vector(k0).lerp(Vector(k1), u)
        if override: loc, look = override(i, t, u, loc, look)
        base[t] = (i, Vector(loc), Vector(look), lens)
    # 1) still shots get a push-in
    push = {t: Vector((0, 0, 0)) for t in range(end + 1)}
    for i, s in enumerate(shots):
        f0 = s[0]; f1 = shots[i + 1][0] if i + 1 < len(shots) else end + 1
        fr = range(f0, min(f1, end + 1))
        if len(fr) < 2: continue
        mv = sum((base[t][1] - base[t - 1][1]).length for t in fr[1:]) / (len(fr) - 1)
        if mv < min_move:
            for t in fr:
                _, loc, look, _ = base[t]
                push[t] = (look - loc).normalized() * drift * (t - f0)
            report.append(f"shot {i}: camera nearly still ({mv * 1000:.1f} mm/frame) -> slow push-in")
    # 2) + 3) per frame: out of bodies, then back off until framed
    back = []; fixed = {}; pushed_out = set()
    for t in range(end + 1):
        i, loc, look, lens = base[t]
        loc = loc + push[t]
        for p, r in (avoid(t) if avoid else []):
            d = loc - p
            if d.length < r:
                d = d.normalized() if d.length > 1e-6 else (loc - look).normalized()
                loc = p + d * r
                pushed_out.add(i)
        fixed[t] = (i, loc, look, lens)
        need = 0.0
        pts = keep(i, t) if keep else []
        while pts and need < back_max:
            v = (loc - look).normalized()
            if all(inside_frame(*project(loc + v * need, look, lens, p)) for p in pts): break
            need += 0.05
        back.append(need)
    sback = [0.0] * (end + 1)                 # eased within each shot, never across a cut
    for i, s in enumerate(shots):
        f0 = s[0]; f1 = min(shots[i + 1][0] if i + 1 < len(shots) else end + 1, end + 1)
        if f1 > f0: sback[f0:f1] = _smooth_max(back[f0:f1])
    if pushed_out: report.append(f"shots {sorted(pushed_out)}: camera pushed out of a body")
    shots_backed = sorted({fixed[t][0] for t in range(end + 1) if sback[t] > 0.01})
    if shots_backed: report.append(f"shots {shots_backed}: pulled back to keep faces in frame (max {max(sback):.2f} m)")
    out = {}
    for t in range(end + 1):
        i, loc, look, lens = fixed[t]
        out[t] = (loc + (loc - look).normalized() * sback[t], look)
    return (lambda i, t, u, loc, look: out[t]), report


# ---------------------------------------------------------------- hit spacing
def seg_dist(p, a, b):
    ab = b - a; u = clamp((p - a).dot(ab) / max(ab.length_squared, 1e-9)); return (a + ab * u - p).length


def sweep_dist(hand, target, f0, f1):
    """closest the hand gets to the target between frames f0 and f1 (the hand's path between frames counts)"""
    return min(seg_dist(target[f], hand[f], hand[f + 1]) for f in range(f0, f1))


def axis_miss(hand, target, t, axis, w=1):
    """how far the hand falls short of the target along the fight axis around frame t (m): + = short, - = past it"""
    return min((target[f] - hand[f]).dot(axis) for f in range(t - w, t + w + 1))


def solve_spacing(strikes, bake, measure, goal=-0.04, iters=4, tol=0.03, log=print):
    """Find where the defender must stand for every strike to land.
    strikes: {name: first guess (m along the fight axis from the attacker)}
    bake(spots): rebuild the defender's motion so it stands at spots[name] for each strike
    measure(name) -> how far the strike falls short (m, + = short, - = past). goal: a little past the target bone (the
    bone is inside the body, so the fist stops at the skin). A strike whose miss stops shrinking keeps its best spot
    (some moves, like a sideways claw, cannot get closer than their arc). Returns the spots."""
    spots = dict(strikes); best = {}; frozen = set()
    for it in range(iters):
        bake(spots)
        miss = {k: measure(k) - goal for k in spots}
        log(f"  spacing pass {it + 1}: " + ", ".join(f"{k} {m:+.2f}" for k, m in miss.items()))
        for k, m in miss.items():
            if k in frozen: continue
            if abs(m) >= tol and k in best and abs(m) > 0.8 * abs(best[k][1]):   # no real progress: keep the best, stop
                spots[k] = best[k][0]; frozen.add(k); continue
            best[k] = (spots[k], m)
        if all(abs(m) < tol or k in frozen for k, m in miss.items()): break
        for k, m in miss.items():
            if k not in frozen and abs(m) >= tol: spots[k] -= m
    if frozen: bake(spots); log(f"  spacing: {sorted(frozen)} kept at their closest")
    return spots


# ---------------------------------------------------------------- checks (each returns a list of problems)
def teleports(tracks, end, maxd=0.3, start=None):
    """tracks: {name: {frame: Vector}}. start: {name: first frame to check}"""
    bad = []
    for nm, tr in tracks.items():
        for t in range(max(1, (start or {}).get(nm, 1)), end + 1):
            if t in tr and t - 1 in tr and (tr[t] - tr[t - 1]).length > maxd: bad.append(f"{nm} jumps {(tr[t] - tr[t - 1]).length:.2f} m @{t}")
    return bad


def feet(name, left, right, frames, lo=-0.04, hi=0.25):
    bad = []
    for t in frames:
        z = min(left[t].z, right[t].z)
        if z < lo or z > hi: bad.append(f"{name} foot height {z:.2f} @{t}")
    return bad


def overlap(a, b, frames, r=0.3, what="bodies overlap"):
    """a, b: {name: {frame: Vector}} point sets of two bodies"""
    bad = []
    for t in frames:
        for na, ta in a.items():
            for nb, tb in b.items():
                if (ta[t] - tb[t]).length < r: bad.append(f"{what}: {na} / {nb} @{t}"); break
            else: continue
            break
    return bad


def framing(scene, cam, shots_t, heads, end):
    """shots_t: [(first frame, kind, subjects)], heads: {subject letter: lambda t -> point}"""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    bad = []
    for t in range(end + 1):
        i = max(k for k, s in enumerate(shots_t) if s[0] <= t)
        scene.frame_set(t); bpy.context.view_layer.update()
        for ch in shots_t[i][2]:
            c = world_to_camera_view(scene, cam, heads[ch](t))
            if not inside_frame(c.x, c.y, c.z): bad.append(f"shot {i} ({shots_t[i][1]}): {ch} out of frame @{t} ({c.x:.2f},{c.y:.2f})")
    return bad


def camera_inside(scene, cam, bodies, end, floor=0.08):
    """bodies: lambda t -> [(point, radius)]"""
    bad = []
    for t in range(end + 1):
        scene.frame_set(t); cp = cam.matrix_world.translation
        for p, r in bodies(t):
            if (cp - p).length < r: bad.append(f"camera inside a body @{t}"); break
        if cp.z < floor: bad.append(f"camera under the floor @{t}")
    return bad


def still(scene, cam, tracks, end, n=20, eps=0.01):
    """nothing (bodies or camera) moves more than eps m/frame for n frames"""
    bad = []; run = 0
    cams = {}
    for t in range(end + 1): scene.frame_set(t); cams[t] = cam.matrix_world.translation.copy()
    for t in range(1, end + 1):
        mv = max([(tr[t] - tr[t - 1]).length for tr in tracks.values() if t in tr and t - 1 in tr] + [(cams[t] - cams[t - 1]).length])
        run = run + 1 if mv < eps else 0
        if run == n: bad.append(f"nothing moves for {n} frames ending @{t}")
    return bad


def report(bad, limit=300):
    print(f"CHECK {len(bad)} problems")
    for b in bad[:limit]: print("  -", b)
    return len(bad)

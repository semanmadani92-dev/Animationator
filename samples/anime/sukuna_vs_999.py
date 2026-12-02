"""Sukuna vs SCP-999 (vertical Short, ~20 s). Sukuna waits, arms folded. SCP-999, the orange tickle slime, slides
up to him. Dismantle cuts it in half... the halves wobble and merge back together. It leaps on him and tickles
the King of Curses until he shakes with laughter. He gets up, arms folded again, with 999 sitting on his head,
and walks off with it.

  ~/blendervenv/bin/python sukuna_vs_999.py -- preview|final OUT MODELS_JJK [frames | a-b]
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Quaternion
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vslib as K
import sukuna
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env

# ---------------------------------------------------------------- timing (30 fps)
ENTER, ARRIVE = 30, 105              # 999 slides in
FLICK, SLASH, MERGE = 118, 128, 178  # his hand flick, the cut, the halves rejoin
LEAP, LAND = 214, 230                # it jumps on him
TICKLE0, TICKLE1 = 236, 392
GETUP, HOP, HAT = 392, 440, 462      # he gets up; it hops onto his head
LEAVE, END = 520, 600
S.render.fps = 30; S.frame_start, S.frame_end = 0, END
A = K.clips()
Y0 = -1.45                           # where 999 stops in front of him

# ---------------------------------------------------------------- Sukuna
H = K.Hero(os.path.join(MODELS, "yuji", "yuji.fbx"), 1.78, "Sukuna")
sukuna.apply(H.objs)
LIE = L.sample(A["LayToIdle"], 0)


def rot(p, bone, axis, ang):
    loc, q, sc = p[bone]
    return {**p, bone: (loc, q @ Quaternion(axis, ang), sc)}


def tickled(t):
    """lying on his back, shaking with laughter: chest heaving, head thrown back, legs kicking, arms flailing"""
    p = dict(LIE); s = math.sin
    p = rot(p, "spine_02", (1, 0, 0), 0.12 * s(t * 2.1)); p = rot(p, "spine_03", (1, 0, 0), 0.1 * s(t * 2.1 + 1))
    p = rot(p, "neck_01", (1, 0, 0), -0.25 + 0.15 * s(t * 1.7)); p = rot(p, "neck_01", (0, 0, 1), 0.35 * s(t * 0.9))
    for side, ph in (("l", 0), ("r", 2.0)):
        p = rot(p, f"thigh_{side}", (1, 0, 0), 0.45 * max(0, s(t * 1.3 + ph)))
        p = rot(p, f"calf_{side}", (1, 0, 0), -0.6 * max(0, s(t * 1.3 + ph)))
        p = rot(p, f"upperarm_{side}", (0, 0, 1), 0.5 * s(t * 1.1 + ph))
        p = rot(p, f"lowerarm_{side}", (1, 0, 0), 0.6 * s(t * 1.6 + ph))
    return p


annoyed = lambda t: rot(L.pose_at(SB0, t), "neck_01", (0, 0, 1), 0.18 * math.sin(t * 0.35))
SB0 = [(L.clip(A["Idle_FoldArms_Loop"], 0, loop=True), lambda t: 1),
       (L.clip(A["Spell_Simple_Shoot"], FLICK - 2, speed=0.9), lambda t: env(t, FLICK - 4, FLICK, SLASH + 8, SLASH + 18)),
       (L.clip(A["Hit_Knockback"], LAND - 6, speed=1.2), lambda t: env(t, LAND - 6, LAND - 2, TICKLE0 + 2, TICKLE0 + 6)),
       (tickled, lambda t: env(t, TICKLE0, TICKLE0 + 6, GETUP - 2, GETUP)),
       (L.clip(A["LayToIdle"], GETUP, speed=0.8), lambda t: env(t, GETUP, GETUP + 1, GETUP + 40, GETUP + 52)),
       (L.clip(A["Idle_FoldArms_Loop"], GETUP + 40, loop=True), lambda t: env(t, GETUP + 44, GETUP + 56, LEAVE - 2, LEAVE + 6)),
       (L.clip(A["Walk_Loop"], LEAVE, loop=True, speed=0.9), lambda t: env(t, LEAVE, LEAVE + 6))]
SB = SB0 + [(annoyed, lambda t: env(t, GETUP + 56, GETUP + 64, LEAVE - 4, LEAVE))]


def su_path(t):
    if t < LEAVE: return 0, 0, 0, 0
    if t < LEAVE + 14: return 0, 0, 0, math.pi * sm((t - LEAVE) / 14)
    return 0, 1.25 * (t - LEAVE - 14) / 30, 0, math.pi


H.drive(SB, su_path, END, track=("Head", "Hips", "Spine2"))
TR = H.track

# ---------------------------------------------------------------- SCP-999: translucent orange slime, wobbling
def slime_mat():
    m, nt, out = V.nodes_mat("Slime999")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (1.0, 0.22, 0.0, 1); b.inputs["Roughness"].default_value = 0.12
    b.inputs["Subsurface Weight"].default_value = 0.0; b.inputs["Subsurface Radius"].default_value = (1.0, 0.3, 0.05)
    b.inputs["Subsurface Scale"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 0.6; b.inputs["Coat Roughness"].default_value = 0.05
    b.inputs["Emission Color"].default_value = (1.0, 0.25, 0.0, 1); b.inputs["Emission Strength"].default_value = 0.22
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


SLIME = slime_mat()
WOB = bpy.data.objects.new("WobbleDriver", None); S.collection.objects.link(WOB)
tex = bpy.data.textures.new("Wobble", "CLOUDS"); tex.noise_scale = 0.55


def blob(name):
    o = V.mesh_obj(name, lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0), SLIME)
    md = o.modifiers.new("wobble", "DISPLACE"); md.texture = tex; md.texture_coords = "OBJECT"; md.texture_coords_object = WOB
    md.strength = 0.22; md.mid_level = 0.5
    o.modifiers.new("smooth", "SUBSURF").levels = 1
    o.rotation_mode = "XYZ"
    return o


B = blob("SCP999")
HALVES = [blob("Half_L"), blob("Half_R")]
PODS = [V.mesh_obj(f"Pod{i}", V.sphere(1.0, 16), SLIME) for i in range(3)]
glow = bpy.data.lights.new("SlimeGlow", "POINT"); glow.color = (1, 0.45, 0.12); glow.shadow_soft_size = 0.4
GL = bpy.data.objects.new("SlimeGlow", glow); S.collection.objects.link(GL)


def keyall(o, t, vis):
    o.hide_render = not vis
    for p in ("location", "rotation_euler", "scale"): o.keyframe_insert(p, frame=t)
    o.keyframe_insert("hide_render", frame=t)


def body_axis(t):
    """on his chest: from his hips towards his head"""
    h, hp = TR["Head"][t], TR["Hips"][t]
    d = h - hp; d.z = 0
    return hp + (h - hp) * 0.38, d


for t in range(END + 1):
    WOB.location = (0.9 * math.sin(t * 0.07), 0.7 * math.cos(t * 0.055), 0.03 * t)
    WOB.keyframe_insert("location", frame=t)
    happy = 1 + 0.05 * math.sin(t * 0.5)                   # a slow, happy breathing pulse
    loc, sc, yaw, vis, pods = Vector((0, -9, 0)), Vector((0.45, 0.45, 0.3)), 0.0, False, "rest"
    if ENTER <= t < SLASH + 2:                              # slides in with little hops
        u = sm((t - ENTER) / (ARRIVE - ENTER)); loc = Vector((0, -7 + (7 + Y0) * u, 0.25 + 0.12 * abs(math.sin(t * 0.25)) * (t < ARRIVE)))
        sc = Vector((0.45, 0.45, 0.3 * happy)); vis = True; pods = "wave" if t > ARRIVE else "rest"
    elif MERGE <= t < LEAP:                                 # whole again, bouncing with joy
        k = t - MERGE; loc = Vector((0, Y0, 0.25 + 0.1 * abs(math.sin(k * 0.3)))); vis = True; pods = "wave"
        sc = Vector((0.45 + 0.06 * math.sin(k * 0.6), 0.45 + 0.06 * math.sin(k * 0.6), 0.3 - 0.04 * math.sin(k * 0.6)))
    elif LEAP <= t < LAND:                                  # the leap
        u = (t - LEAP) / (LAND - LEAP); c, _ = body_axis(LAND + 6)
        loc = Vector((0, Y0, 0.32)).lerp(c + Vector((0, 0, 0.25)), u); loc.z += 1.0 * math.sin(u * math.pi)
        sc = Vector((0.38, 0.38, 0.4)); vis = True; pods = "reach"
    elif LAND <= t < GETUP + 6:                             # on top of him, tickling
        c, d = body_axis(t); yaw = math.atan2(-d.x, d.y)
        loc = c + Vector((0, 0, 0.05)); vis = True; pods = "tickle" if t >= TICKLE0 else "rest"
        sc = Vector((0.28 + 0.03 * math.sin(t * 0.9), 0.3, 0.19 + 0.03 * math.sin(t * 1.3)))
    elif GETUP + 6 <= t < HOP:                              # rolls off beside him, waits
        loc = Vector((0.75, -0.45, 0.3 + 0.08 * abs(math.sin(t * 0.3)))); sc = Vector((0.4, 0.4, 0.27 * happy)); vis = True; pods = "wave"
    elif HOP <= t < HAT:                                    # hops up onto his head
        u = (t - HOP) / (HAT - HOP); top = TR["Head"][HAT] + Vector((0, 0, 0.26))
        loc = Vector((0.75, -0.45, 0.3)).lerp(top, u); loc.z += 0.9 * math.sin(u * math.pi); sc = Vector((0.3, 0.3, 0.27)); vis = True
    elif t >= HAT:                                          # sitting on his head like a hat
        loc = TR["Head"][t] + Vector((0, 0, 0.26)); squash = math.exp(-(t - HAT) / 6) if t < HAT + 20 else 0
        sc = Vector((0.19 + 0.07 * squash, 0.19 + 0.07 * squash, 0.12 - 0.05 * squash)) * happy; vis = True; pods = "hat"
    B.location = loc; B.scale = sc; B.rotation_euler = (0, 0, yaw); keyall(B, t, vis)
    # the two halves after the cut: they slide apart, quiver, and slide back
    split = SLASH <= t < MERGE
    gap = 0.55 * sm((t - SLASH) / 12) * (1 - sm((t - (MERGE - 22)) / 22)) if split else 0
    for i, hf in enumerate(HALVES):
        sx = -1 if i == 0 else 1; q = 1 + 0.12 * math.sin(t * 1.4 + i * 2)
        hf.location = (sx * (0.04 + gap), Y0, 0.24); hf.scale = (0.22 * q, 0.42, 0.28 / q)
        keyall(hf, t, split)
    # pseudopods: little arms of slime
    for i, p in enumerate(PODS):
        sxi = (-1, 1, 0)[i]; s = math.sin; on = vis and pods != "rest"
        if pods == "wave":
            off = Vector((sxi * 0.5 * sc.x, -0.2 * sc.x, sc.z * 0.75 + 0.05 * (i < 2) * s(t * 0.4 + i))); size = (0.05, 0.05, 0.1); on = on and i < 2
        elif pods == "reach":
            off = Vector((sxi * 0.22, -0.28, 0.2)); size = (0.05, 0.05, 0.12)
        elif pods == "tickle":
            off = Vector((sxi * 0.3 + 0.05 * s(t * 2.2 + i), 0.12 * s(t * 1.9 + i * 2) + (0.25 if i == 2 else 0), 0.06 + 0.04 * s(t * 2.6 + i))); size = (0.05, 0.05, 0.13)
        elif pods == "hat":
            off = Vector((sxi * 0.15, -0.04, 0.08 + 0.03 * s(t * 0.3 + i))) if i < 2 else Vector((0, 0, 0)); size = (0.03, 0.03, 0.07); on = False
        else:
            off, size = Vector(), (0.01, 0.01, 0.01)
        p.location = B.location + Quaternion((0, 0, 1), yaw) @ off
        p.rotation_euler = (0.4 * s(t * 0.8 + i) + (0.9 if pods == "reach" else 1.25 if pods == "tickle" else 0), sxi * 0.5 + 0.3 * s(t * (2.3 if pods == "tickle" else 0.6) + i), 0)
        p.scale = size; p.rotation_mode = "XYZ"; keyall(p, t, on)
    GL.location = B.location + Vector((0, 0, 0.1)) if vis else Vector(HALVES[0].location) + Vector((0.3, 0, 0.2))
    glow.energy = 12 if (vis or split) else 0
    GL.keyframe_insert("location", frame=t); glow.keyframe_insert("energy", frame=t)

# ---------------------------------------------------------------- Dismantle: two red slashes across the slime
slash_m, slash_s = V.emit_mat("Slash", (1.0, 0.05, 0.03))
SLASHES = []
for k, (ang, dz) in enumerate(((0.35, 0.1), (-0.25, -0.05))):
    o = V.mesh_obj(f"Slash{k}", lambda bm: bmesh.ops.create_cube(bm, size=1), slash_m, smooth=False)
    o.location = (0, Y0, 0.26 + dz); o.rotation_euler = (0, ang + math.pi / 2, 0); o.scale = (0.008, 1.6, 0.03)
    SLASHES.append(o)
for t in range(END + 1):
    slash_s.default_value = 40 * env(t, SLASH - 2, SLASH, SLASH + 3, SLASH + 8)
    slash_s.keyframe_insert("default_value", frame=t)
    for k, o in enumerate(SLASHES):
        o.hide_render = not (SLASH - 2 + k <= t < SLASH + 8); o.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- set and camera
strip_s, bg = K.hall(strip_rgb=(1.0, 0.45, 0.12), key=1.0)
K.key_lights(lambda t: 1.0, END, strip_s, 1.0)
hd = lambda t: TR["Head"][t]
c_l = body_axis(LAND + 20)[0]
SHOTS = [
    (0,        (0.5, -2.6, 1.45), (0.45, -2.45, 1.45), (0, 0, 1.45), (0, 0, 1.5), 32),                  # Sukuna, arms folded
    (ENTER,    (0.9, 1.6, 0.9), (0.8, 1.2, 0.85), (0, -5, 0.3), (0, -2, 0.3), 30),                       # over his shoulder: something orange
    (ARRIVE - 10, (1.3, -2.6, 0.45), (1.25, -2.5, 0.45), (0, Y0, 0.35), (0, Y0, 0.35), 26),              # 999 up close, waving
    (FLICK - 4, (1.9, -1.4, 1.35), (1.85, -1.35, 1.3), (0, -0.6, 0.9), (0, -0.7, 0.85), 22),             # the side: hand flick, the cut
    (SLASH + 6, (0.0, -4.3, 0.75), (0.0, -4.1, 0.7), (0, Y0, 0.3), (0, Y0, 0.3), 30),                  # two halves... wobbling
    (MERGE - 16, (0.7, -3.9, 0.6), (0.65, -3.8, 0.6), (0, Y0, 0.28), (0, Y0, 0.3), 30),                  # they slide back together
    (MERGE + 12, (0.35, -1.3, 1.62), (0.33, -1.2, 1.62), (0, 0, 1.6), (0, 0, 1.6), 32),                  # his face
    (LEAP - 4, (2.6, -1.0, 0.9), (2.7, -1.2, 0.95), (0, -0.6, 0.6), (0, -0.4, 0.5), 18),                 # the leap
    (TICKLE0, (c_l.x + 1.5, c_l.y - 0.9, 1.6), (c_l.x + 1.4, c_l.y - 0.8, 1.5), tuple(c_l), tuple(c_l), 22),  # tickled
    (300,      (c_l.x - 0.2, c_l.y - 1.3, 2.4), (c_l.x - 0.15, c_l.y - 1.2, 2.3), tuple(c_l), tuple(c_l), 24),   # from above: he can't stop
    (345,      (c_l.x + 1.2, c_l.y + 1.0, 0.35), (c_l.x + 1.1, c_l.y + 0.9, 0.35), tuple(c_l), tuple(c_l), 20),  # low: legs kicking
    (GETUP,    (1.9, -2.6, 1.2), (1.8, -2.5, 1.2), (0, -0.2, 0.8), (0, 0, 1.1), 22),                     # he gets up
    (HOP - 6,  (0.9, -2.3, 1.4), (0.8, -2.2, 1.45), (0.2, -0.2, 1.2), (0, 0, 1.6), 24),                  # it hops on his head
    (HAT + 14, (0.25, -1.4, 1.75), (0.22, -1.3, 1.75), (0, 0, 1.75), (0, 0, 1.75), 30),                  # annoyed, wearing it
    (LEAVE,    (0.6, -2.8, 1.5), (0.55, -2.6, 1.5), (0, 0, 1.4), (0, 2.6, 1.4), 26),                     # he walks off with it
]


def track_head(i, t, u, loc, look):
    if i == 13: h = hd(t); return Vector((h.x + 0.25, h.y - 1.35, h.z + 0.05)), h + Vector((0, 0, 0.05))
    return loc, look


K.camera(SHOTS, END, override=track_head, shakes=((SLASH, 0.03, 4), (LAND, 0.05, 5)))
K.render(MODE, OUT, "s999", END, args[3:])

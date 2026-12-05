"""Naruto vs SCP-106, the Old Man (vertical Short, ~31 s). A dojo at sunset. A black puddle spreads and the Old Man
rises out of it. Naruto rushes in: jab, cross, jab, cross, every hit lands and the Old Man reels. It claws back:
Naruto's knuckles start to rot. The Old Man sinks into the floor... and grabs Naruto from below. POOF: that was a
shadow clone. The real Naruto and a clone build a Rasenshuriken; it tears into the Old Man, who melts into his puddle.
Naruto grins... and the puddle opens up behind him. He runs.

  ~/blendervenv/bin/python naruto_vs_106.py -- preview|final|check OUT ANIME_MODELS [frames | a-b]
  check: no render. Bakes everything and prints every glitch it can measure (hits that miss, attacks that do not
  come out of the hand, teleports, floating or sinking feet, faces out of frame, still stretches). Fix to zero first.
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vslib as K
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
A = K.clips()
PI = math.pi
FACE_R, FACE_L = PI / 2, -PI / 2          # yaw that faces +X / -X (the fight axis)
BLUE = (0.35, 0.65, 1.0)

# ---------------------------------------------------------------- timing (30 fps)
RISE0, RISE1 = 10, 60          # the Old Man rises out of his puddle
DASH0, DASH1 = 62, 81          # Naruto dashes in
J1, C1, J2, C2 = 78, 92, 108, 121    # clip starts: jab, cross, jab, cross
HIT1, HIT2, HIT3, HIT4 = J1 + 5, C1 + 7, J2 + 5, C2 + 7     # contact frames (jab peaks at clip frame 5, cross at 7)
SC0 = 140; HIT5 = SC0 + 14     # his claw (Zombie_Scratch) connects on clip frame 14
ROT0, ROT1 = 166, 228          # Naruto's knuckles rot
SINK0, SINK1 = 228, 262        # the Old Man sinks into the floor
CREEP0, CREEP1 = 250, 292      # Naruto creeps forward, looking around
GRAB0, GRAB = 290, 318         # he rises behind Naruto and grabs him
POOF = 340                     # ...it was a shadow clone
REVEAL = 352                   # the real Naruto drops his disguise (a puff of smoke)
RISE2A, RISE2B = 360, 395      # he rises again
RAS0, THROW = 400, 500         # the Rasenshuriken forms; the throw (OverhandThrow from its frame 6)
RELEASE = THROW + 2            # leaves the hand on clip frame 8
IMPACT = RELEASE + 8
MELT0, MELT1 = 532, 572
CPOOF = 600                    # the clone poofs
WALK0, WALK1 = 578, 616        # Naruto walks forward, then nods
RISE3A, RISE3B = 680, 750      # the puddle behind him; the Old Man rises
LOOK = 732                     # Naruto feels it, looks over his shoulder
RUN = 760                      # runs
END = 915
S.render.fps = 30; S.frame_start, S.frame_end = 0, END

X0 = 1.30                      # where the Old Man first rises
PUSH = {HIT1: 0.12, HIT2: 0.16, HIT3: 0.12, HIT4: 0.30}
GAP = 0.71                     # Naruto root -> Old Man root at contact
XN0 = -2.4
XR = -4.2                      # the real Naruto, hidden by the substitution until POOF
X2 = 0.6                       # where the Old Man rises the second time
XSTOP = -2.05                  # where his walk at Naruto ends
XWALK = -3.45                  # real Naruto after his walk


def pushed(t):
    """how far the Old Man has been driven back by Naruto's combo at frame t"""
    return sum(d * sm((t - h) / 6) for h, d in PUSH.items())


# ---------------------------------------------------------------- the dojo (sunset through the shoji)
def build_dojo():
    floor = K.pbr("Planks", (0.32, 0.18, 0.09), 0.38)
    nt = floor.node_tree; b = nt.nodes["Principled BSDF"]
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 3.0
    wv.inputs["Distortion"].default_value = 1.5; wv.inputs["Detail"].default_value = 3
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 0.12, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0.36, 0.2, 0.1, 1); mx.inputs[7].default_value = (0.22, 0.12, 0.06, 1)
    nt.links.new(wv.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    V.mesh_obj("Floor", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30), floor, smooth=False)
    wood = K.pbr("DarkWood", (0.12, 0.06, 0.03), 0.6)
    paper, paper_s = V.emit_mat("Shoji", (1.0, 0.72, 0.42))
    cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
    WY = 3.2
    for k in range(-5, 6):                                         # shoji panels with a lattice, between posts
        x = k * 1.6
        p = V.mesh_obj(f"Shoji{k}", cube, paper, smooth=False); p.location = (x, WY + 0.05, 1.45); p.scale = (1.5, 0.02, 2.5)
        for j in range(1, 4):
            r = V.mesh_obj(f"Lat{k}_{j}", cube, wood, smooth=False); r.location = (x, WY, 0.2 + j * 0.62); r.scale = (1.5, 0.04, 0.035)
        for j in (-1, 0, 1):
            r = V.mesh_obj(f"LatV{k}_{j}", cube, wood, smooth=False); r.location = (x + j * 0.4, WY, 1.45); r.scale = (0.035, 0.04, 2.5)
        post = V.mesh_obj(f"Post{k}", cube, wood, smooth=False); post.location = (x + 0.8, WY - 0.05, 2.0); post.scale = (0.16, 0.16, 4.0)
    beam = V.mesh_obj("Lintel", cube, wood, smooth=False); beam.location = (0, WY - 0.05, 2.85); beam.scale = (18, 0.2, 0.25)
    for k in range(-4, 5):                                         # rafters overhead
        r = V.mesh_obj(f"Rafter{k}", cube, wood, smooth=False); r.location = (k * 2.0, -1, 3.6); r.scale = (0.18, 10, 0.22)
    scroll_m = K.pbr("Scroll", (0.85, 0.8, 0.68), 0.7)
    for x in (-5.6, 5.6):
        s = V.mesh_obj(f"Scroll{x}", cube, scroll_m, smooth=False); s.location = (x, WY - 0.06, 1.6); s.scale = (0.5, 0.01, 1.2)
    w = bpy.data.worlds.new("W"); S.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.03, 0.02, 1)
    for nm, loc, rot, e, c, size in (("Sun", (2.5, 6.5, 3.2), (-70, 0, 200), 1300, (1.0, 0.62, 0.32), 6),      # through the paper
                                     ("Key", (-3.0, -3.5, 4.2), (40, 0, -35), 520, (1.0, 0.85, 0.7), 3),
                                     ("Fill", (3.5, -4.0, 2.4), (65, 0, 40), 260, (0.75, 0.8, 1.0), 4),
                                     ("Rim", (0.0, 2.2, 3.2), (-55, 0, 180), 380, (1.0, 0.7, 0.45), 6)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c
        o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc
        o.rotation_euler = [math.radians(v) for v in rot]
        K.LIGHTS.append((ld, ld.energy))
    paper_s.default_value = 0.85


build_dojo()

# ---------------------------------------------------------------- SCP-106: dark, wet, rotten; pale eyes and a grin
rot = K.pbr("106Skin", (0.045, 0.038, 0.03), 0.55)
nt = rot.node_tree; bsdf = nt.nodes["Principled BSDF"]
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 10
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8
nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.012, 0.01, 0.008, 1); cr.color_ramp.elements[1].color = (0.2, 0.15, 0.1, 1)
cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[1].position = 0.65
wet = nt.nodes.new("ShaderNodeMapRange"); wet.inputs["To Min"].default_value = 0.12; wet.inputs["To Max"].default_value = 0.75   # black parts wet, brown parts dry
nt.links.new(nz.outputs["Fac"], wet.inputs["Value"]); nt.links.new(wet.outputs["Result"], bsdf.inputs["Roughness"])
nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
scp = K.mannequin("SCP106", rot)
pale, pale_s = V.emit_mat("106Eyes", (0.95, 0.9, 0.7)); pale_s.default_value = 2.5
hc = K.bone_mid(scp, "Head"); F = Vector((0, -1, 0))
for sx in (-1, 1):
    e = V.mesh_obj(f"106Eye{sx}", V.sphere(0.017, 12), pale); e.location = hc + F * 0.09 + Vector((sx * 0.038, 0, 0.03)); K.attach(e, scp, "Head")
grin = V.mesh_obj("106Grin", V.sphere(0.03, 16), pale); grin.location = hc + F * 0.088 + Vector((0, 0, -0.045)); grin.scale = (1.6, 0.3, 0.28)
K.attach(grin, scp, "Head")
goo = K.pbr("Goo", (0.006, 0.005, 0.004), 0.04)


def puddle(name, loc, keys):
    """a glossy black puddle; keys = [(frame, radius)] (linear between, 0 = hidden)"""
    o = V.mesh_obj(name, lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=1.0), goo, smooth=False)
    o.location = (loc[0], loc[1], 0.004)
    for t in range(END + 1):
        r = keys[0][1]
        for (a, ra), (b, rb) in zip(keys, keys[1:]):
            if a <= t <= b: r = ra + (rb - ra) * sm((t - a) / max(1, b - a))
        if t > keys[-1][0]: r = keys[-1][1]
        o.scale = (max(r, 1e-3), max(r, 1e-3) * 0.85, 1); o.hide_render = r < 0.01
        o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)
    return o


# ---------------------------------------------------------------- Naruto: H = the shadow clone that fights (gone at POOF), R = the real one
H = K.Hero(os.path.join(MODELS, "naruto", "scene.gltf"), 1.55, "Naruto")
TRACK = ("RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot")
look_around = lambda t: (lambda p: {**p, "neck_01": (p["neck_01"][0], p["neck_01"][1] @ Quaternion((0, 0, 1), 0.55 * math.sin((t - CREEP0) * 0.09)), p["neck_01"][2])})(L.pose_at(HB0, t))
HB0 = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1)]
HB = HB0 + [
    (L.clip(A["Sprint_Loop"], DASH0, loop=True), lambda t: env(t, DASH0 - 3, DASH0 + 2, J1 - 1, J1 + 2)),
    (L.clip(A["Punch_Jab"], J1), lambda t: env(t, J1 - 1, J1 + 2, C1 - 2, C1 + 1)),
    (L.clip(A["Punch_Cross"], C1), lambda t: env(t, C1 - 2, C1 + 1, J2 - 2, J2 + 1)),
    (L.clip(A["Punch_Jab"], J2), lambda t: env(t, J2 - 2, J2 + 1, C2 - 2, C2 + 1)),
    (L.clip(A["Punch_Cross"], C2), lambda t: env(t, C2 - 2, C2 + 1, C2 + 18, C2 + 24)),
    (L.clip(A["Hit_Chest"], HIT5), lambda t: env(t, HIT5 - 1, HIT5 + 1, HIT5 + 8, HIT5 + 14)),
    (L.hold(A["Spell_Simple_Enter"], 9), lambda t: env(t, ROT0, ROT0 + 8, ROT1 - 10, ROT1 - 2)),   # looks at his rotting hands
    (look_around, lambda t: env(t, SINK0, SINK0 + 8, GRAB - 4, GRAB)),
    (L.clip(A["Walk_Loop"], CREEP0, loop=True, speed=0.7), lambda t: env(t, CREEP0, CREEP0 + 6, CREEP1 - 6, CREEP1)),
    (L.clip(A["Hit_Chest"], GRAB), lambda t: env(t, GRAB - 1, GRAB + 1, GRAB + 6, GRAB + 10)),
    (L.clip(A["Spell_Simple_Idle_Loop"], GRAB, loop=True), lambda t: env(t, GRAB + 6, GRAB + 10)),       # struggling, arms up
]


def h_path(t):
    if t < DASH0: return XN0, 0, 0, FACE_R
    xa = X0 - GAP
    if t < DASH1: return XN0 + (xa - XN0) * sm((t - DASH0) / (DASH1 - DASH0)), 0, 0, FACE_R
    x = xa + sum(d * sm((t - h - 2) / 7) for h, d in PUSH.items() if h != HIT4)   # follows each push to stay in range
    x -= 0.25 * sm((t - SC0) / 10) * 0                                                # (the Old Man steps in instead)
    x -= 0.5 * sm((t - HIT5) / 12)                                                    # knocked back by the claw
    x += 0.6 * sm((t - CREEP0) / (CREEP1 - CREEP0))
    z = -0.55 * sm((t - GRAB - 6) / 22)                                               # dragged into the floor
    return x, 0, z, FACE_R


H.drive(HB, h_path, END, track=TRACK)
HX = lambda t: h_path(t)[0]

R = K.Hero(os.path.join(MODELS, "naruto", "scene.gltf"), 1.55, "NarutoReal")
yes = A["Yes"]
look_back = lambda t: (lambda p: {**p, "neck_01": (p["neck_01"][0], p["neck_01"][1] @ Quaternion((0, 0, 1), -1.0 * env(t, LOOK, LOOK + 8, RUN - 2, RUN + 4)), p["neck_01"][2]),
                                  "spine_03": (p["spine_03"][0], p["spine_03"][1] @ Quaternion((0, 0, 1), -0.35 * env(t, LOOK, LOOK + 8, RUN - 2, RUN + 4)), p["spine_03"][2])})(L.pose_at(RB0, t))
RB0 = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1)]
RB = RB0 + [
    (L.hold(A["Spell_Simple_Enter"], 12), lambda t: env(t, 0, 1, RAS0 - 6, RAS0)),                       # hand sign (hidden until POOF)
    (L.hold(A["OverhandThrow"], 6), lambda t: env(t, RAS0 - 6, RAS0 + 4, THROW - 1, THROW)),             # Rasenshuriken held up
    (L.clip(A["OverhandThrow"], THROW - 6), lambda t: env(t, THROW - 1, THROW, THROW + 16, THROW + 26)),
    (L.clip(A["Walk_Loop"], WALK0, loop=True), lambda t: env(t, WALK0, WALK0 + 6, WALK1 - 6, WALK1)),
    (L.clip(yes, WALK1), lambda t: env(t, WALK1 - 2, WALK1 + 4, WALK1 + 54, WALK1 + 60)),
    (look_back, lambda t: env(t, LOOK - 2, LOOK, RUN - 2, RUN + 2)),
    (L.clip(A["Sprint_Loop"], RUN, loop=True), lambda t: env(t, RUN - 2, RUN + 4)),
]


def r_path(t):
    x = XR + (XWALK - XR) * sm((t - WALK0) / (WALK1 - WALK0))
    if t >= RUN: x = XWALK + 6.5 * ((t - RUN) / 60) ** 1.3 if t < RUN + 60 else XWALK + 6.5 + 0.2 * (t - RUN - 60)
    return x, 0, 0, FACE_R


R.drive(RB, r_path, END, track=TRACK)
RX = lambda t: r_path(t)[0]
RH = R.track["RightHand"]


def show(objs, on):
    for o in objs:
        if o.type != "MESH": continue
        for t in range(END + 1):
            o.hide_render = not on(t); o.keyframe_insert("hide_render", frame=t)


show(H.objs, lambda t: t < POOF)
show(R.objs, lambda t: t >= REVEAL)
for o in H.objs + R.objs:                 # the model ships a stray sphere (not part of Naruto): never render it
    if o.type == "MESH" and o.name.startswith("Icosphere"): show([o], lambda t: False)
K.puff("PoofSub", (HX(POOF), 0, 0.6), POOF, END, size=0.9, dens=3.0, rgb=(0.92, 0.92, 0.94), grow=6, fade=26, height=1.1)
K.puff("PoofReal", (XR, 0, 0.8), REVEAL - 2, END, size=0.8, dens=2.0, rgb=(0.92, 0.92, 0.94), grow=6, fade=20, height=1.1)

# ---------------------------------------------------------------- the Old Man's moves
SCB0 = [(L.clip(A["Zombie_Idle_Loop"], 0, loop=True), lambda t: 1)]
hit = lambda clip, h, hold=8, out=14: (L.clip(A[clip], h), lambda t: env(t, h - 1, h + 1, h + hold, h + out))
SCB = SCB0 + [
    hit("Hit_Chest", HIT1), hit("Hit_Chest", HIT2), hit("Hit_Chest", HIT3), hit("Hit_Head", HIT4, 10, 18),
    (L.clip(A["Zombie_Scratch"], SC0), lambda t: env(t, SC0 - 4, SC0, SC0 + 30, SC0 + 40)),
    (L.clip(A["Zombie_Walk_Fwd_Loop"], ROT0 + 30, loop=True, speed=0.6), lambda t: env(t, ROT0 + 30, ROT0 + 36, SINK0 - 4, SINK0)),
    (L.hold(A["Interact"], 22), lambda t: env(t, GRAB - 8, GRAB - 2, POOF + 2, POOF + 10)),               # reaching for him
    (L.clip(A["Zombie_Walk_Fwd_Loop"], RISE2B, loop=True), lambda t: env(t, RISE2B - 2, RISE2B + 4, THROW - 4, THROW + 2)),
    (L.clip(A["Hit_Knockback"], IMPACT), lambda t: env(t, IMPACT - 1, IMPACT + 1, MELT1 + 10, MELT1 + 12)),
    (L.clip(A["Zombie_Walk_Fwd_Loop"], RUN, loop=True), lambda t: env(t, RUN - 2, RUN + 6)),
]
L.bake(scp, SCB, 0, END)
for bn in ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"): scp.pose.bones[bn].scale = (1, 1.15, 1)
scp.scale = (1.0, 1.0, 1.06)
XKO = XSTOP + 0.35                       # where he ends up after the knockback


def scp_path(t):
    if t < SINK1 + 2:
        x = X0 + pushed(t) - 0.36 * sm((t - SC0) / 12) - 0.35 * sm((t - ROT0 - 30) / (SINK0 - ROT0 - 30))
        z = -1.95 * (1 - sm((t - RISE0) / (RISE1 - RISE0)))
        return x, 0, z - 1.95 * sm((t - SINK0) / (SINK1 - SINK0)), FACE_L
    if t < GRAB0 - 2: return X0, 0, -1.95, FACE_L                                    # under the floor
    if t < POOF + 4:                                                                  # behind Naruto, up to the waist
        return HX(GRAB) - 0.62, 0, -1.95 + 1.4 * sm((t - GRAB0) / (GRAB - GRAB0 - 4)), FACE_R
    if t < RISE2A: return HX(GRAB) - 0.62, 0, -0.55 - 1.4 * sm((t - POOF - 4) / 14), FACE_R
    if t < MELT0:
        z = -1.95 * (1 - sm((t - RISE2A) / (RISE2B - RISE2A)))
        x = X2 + (XSTOP - X2) * min(1, max(0, (t - RISE2B) / (THROW - RISE2B)))
        x += 0.35 * sm((t - IMPACT) / 10)
        return x, 0, z, FACE_L
    if t < RISE3A - 2: return XKO, 0, -0.45 * sm((t - MELT0) / (MELT1 - MELT0)) - 1.5 * (t > MELT1 + 4), FACE_L
    xb = XWALK - 0.85
    if t < RUN: return xb, 0, -1.95 * (1 - sm((t - RISE3A) / (RISE3B - RISE3A))), FACE_R
    return xb + 0.55 * (t - RUN) / 30, 0, 0, FACE_R


K.bake_path(scp, scp_path, END)
for o in scp.children:                     # hidden while fully under the floor (keeps it out of reflections)
    for t in range(END + 1):
        o.hide_render = scp_path(t)[2] < -1.9; o.keyframe_insert("hide_render", frame=t)
SX = lambda t: scp_path(t)[0]
puddle("Pud0", (X0, 0), [(0, 0), (16, 0.75), (RISE1 + 10, 0.75), (RISE1 + 30, 0)])
puddle("Pud1", (SX(SINK0), 0), [(SINK0 - 14, 0), (SINK0, 0.8), (SINK1 + 6, 0.8), (SINK1 + 24, 0)])
puddle("Pud2", (HX(GRAB) - 0.45, 0), [(GRAB0 - 16, 0), (GRAB0, 0.95), (RISE2A, 0.95), (RISE2A + 14, 0)])
puddle("Pud3", (X2, 0), [(RISE2A - 14, 0), (RISE2A, 0.8), (RISE2B + 10, 0.8), (RISE2B + 30, 0)])
puddle("Pud4", (XKO - 0.5, 0), [(MELT0 - 10, 0), (MELT0 + 20, 1.1), (RISE3A - 20, 1.0), (RISE3A - 5, 0)])
puddle("Pud5", (XWALK - 0.85, 0), [(RISE3A - 22, 0), (RISE3A - 2, 0.85), (RUN + 30, 0.85), (RUN + 60, 0.4)])

# ---------------------------------------------------------------- rot on Naruto's knuckles: black spots + dark wisps off his hand
spot = K.pbr("RotSpot", (0.01, 0.008, 0.006), 0.1)
HR, HL = H.track["RightHand"], H.track["LeftHand"]
for i in range(14):
    o = V.mesh_obj(f"Wisp{i}", V.sphere(0.012 + 0.006 * (i % 3), 8), spot)
    src = HR if i % 2 else HL
    for t in range(END + 1):
        ph = ((t - HIT5) * 0.04 + i / 14) % 1
        on = HIT5 + 4 <= t < POOF and (t < ROT1 + 40 or i % 3 == 0)
        o.location = src[t] + Vector((0.03 * math.sin(i * 2.1), 0.03 * math.cos(i * 1.7), 0.02 + 0.32 * ph)); o.scale = ((1 - ph) * 1.3,) * 3
        o.hide_render = not on
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- Rasenshuriken: a chakra core with four spinning wind blades, above his right hand
ras = V.Orb("Rasenshuriken", BLUE, light_w=160, core_strength=3)
bm_mat, bm_s = V.emit_mat("Blades", (0.8, 0.92, 1.0), transparent_edges=True)


def blades(bm):
    for k in range(4):
        a = k * PI / 2
        pts = [(0, 0, 0), (math.cos(a) * 1.0, 0, math.sin(a) * 1.0), (math.cos(a + 0.5) * 0.45, 0, math.sin(a + 0.5) * 0.45)]
        vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs)
        vs2 = [bm.verts.new((x, 0.01, z)) for x, _, z in pts]; bm.faces.new(vs2[::-1])


disc = V.mesh_obj("BladeDisc", blades, bm_mat, smooth=False)
ring_m, ring_s = V.emit_mat("BladeRing", (0.7, 0.88, 1.0), transparent_edges=True)
ring = V.mesh_obj("BladeRing", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=1.0, radius2=1.0, depth=0.02), ring_m)
blast_m, blast_s = V.emit_mat("Blast", (0.55, 0.82, 1.0), transparent_edges=True)
blast = V.mesh_obj("Blast", V.sphere(1.0, 48), blast_m)
fl = bpy.data.lights.new("Flash", "POINT"); fl.color = BLUE; fl.shadow_soft_size = 0.8
flash = bpy.data.objects.new("Flash", fl); S.collection.objects.link(flash)
S.frame_set(IMPACT); bpy.context.view_layer.update()
P_HIT = scp.matrix_world @ scp.pose.bones["spine_03"].head      # his chest at impact
RAS = {}
for t in range(END + 1):
    up = Vector((0, 0, 0.26))
    if t < RAS0: pos, rad = RH[t] + up, 0.0
    elif t <= RELEASE: pos, rad = RH[t] + up * sm((t - RAS0) / 20), 0.05 + 0.1 * sm((t - RAS0) / 40)
    elif t < IMPACT: u = (t - RELEASE) / (IMPACT - RELEASE); p0 = RH[RELEASE] + up; pos, rad = p0.lerp(P_HIT, u), 0.15
    else: k = t - IMPACT; pos, rad = P_HIT, 0.15 * (1 - sm(k / 5))
    RAS[t] = (pos.copy(), rad)
    ras.key(t, pos, max(rad, 0), 0.8 + 0.8 * (t >= IMPACT))
    bw = 0 if t < RAS0 + 10 else (0.12 + 0.3 * sm((t - RAS0 - 10) / 40)) if t < IMPACT else (0.42 + 0.9 * sm((t - IMPACT) / 12)) * (1 - sm((t - IMPACT - 14) / 18))
    for o in (disc, ring):
        o.location = pos; o.rotation_euler = (0, t * 0.9, 0); o.scale = (max(bw, 1e-4),) * 3
        o.hide_render = bw < 0.01
        o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_euler", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)
    ring.scale = (max(bw, 1e-4) * 1.05, max(bw, 1e-4) * 1.05, 1); ring.rotation_euler = (PI / 2, 0, 0); ring.keyframe_insert("scale", frame=t); ring.keyframe_insert("rotation_euler", frame=t)
    bm_s.default_value = 1.2 * (bw > 0.01) * (1 if t < IMPACT else 1 - sm((t - IMPACT - 10) / 22)); bm_s.keyframe_insert("default_value", frame=t)
    ring_s.default_value = 0.7 * (bw > 0.01); ring_s.keyframe_insert("default_value", frame=t)
    k = t - IMPACT
    blast.location = P_HIT; blast.scale = ((0.2 + 1.6 * sm(k / 12)) if k >= 0 else 1e-4,) * 3; blast_s.default_value = 0.7 * (1 - sm(k / 16)) if k >= 0 else 0
    blast.hide_render = not (0 <= k < 18)
    flash.location = P_HIT + Vector((0, -0.8, 0.3)); fl.energy = 1200 * math.exp(-k / 4) if k >= 0 else 0
    blast.keyframe_insert("location", frame=t); blast.keyframe_insert("scale", frame=t); blast.keyframe_insert("hide_render", frame=t)
    blast_s.keyframe_insert("default_value", frame=t); flash.keyframe_insert("location", frame=t); fl.keyframe_insert("energy", frame=t)

# ---------------------------------------------------------------- camera: every shot from the front (y < 0), Naruto screen-left, the Old Man screen-right
HEADS = {}


def head(rig_or_hero, t):
    if isinstance(rig_or_hero, K.Hero): return rig_or_hero.track["Head"][t]
    if t not in HEADS:
        S.frame_set(t); bpy.context.view_layer.update(); HEADS[t] = scp.matrix_world @ scp.pose.bones["Head"].head
    return HEADS[t]


SHOTS = [  # (first frame, loc0, loc1, look0, look1, lens, subjects that must stay framed); a string = tracking shot (override)
    (0,        "hstance", None, None, None, 30, "H"),                                                  # Naruto in his stance
    (16,       (2.3, -2.2, 0.55), (2.15, -2.0, 0.75), (1.3, 0, 0.7), (1.3, 0, 1.25), 28, "S"),         # low, close: the Old Man rises
    (DASH0,    "dash", None, None, None, 26, "H"),                                                     # Naruto dashes in
    (J1 - 2,   "two", None, None, None, 24, "HS"),                                                      # jab, cross
    (J2 - 4,   "ots", None, None, None, 22, "HS"),                                                      # low over-shoulder: jab, cross
    (C2 + 10,  "snap", None, None, None, 28, "S"),                                                      # the head snap
    (SC0 - 2,  "two", None, None, None, 24, "HS"),                                                      # his claw lands
    (ROT0,     "rot", None, None, None, 30, "H"),                                                       # Naruto's knuckles rot
    (ROT0 + 34, "grin", None, None, None, 28, "S"),                                                     # he grins and comes on
    (SINK0 + 2, "two", None, None, None, 26, "H"),                                                      # he sinks, Naruto looks around
    (GRAB0 - 6, "grab", None, None, None, 26, "HS"),                                                   # out of the floor behind him
    (POOF - 3, "grab", None, None, None, 26, "S"),                                                     # POOF: just smoke in his hands
    (REVEAL - 3, "rmed", None, None, None, 28, "R"),                                                    # the real Naruto
    (RISE2A,   (1.25, -2.3, 0.6), (1.15, -2.1, 0.85), (0.6, 0, 0.6), (0.6, 0, 1.2), 28, "S"),          # he rises again
    (RAS0,     "rashero", None, None, None, 24, "R"),                                                   # Rasenshuriken, low hero angle
    (RAS0 + 36, "ras", None, None, None, 30, ""),                                                     # close on it
    (RAS0 + 64, (-4.75, -1.2, 1.55), (-4.7, -1.1, 1.5), (-1.6, 0, 1.15), (-1.8, 0, 1.15), 26, "S"),   # over his shoulder: the Old Man walks in
    (THROW - 6, (-3.1, -4.4, 1.3), (-3.1, -4.2, 1.3), (-3.1, 0, 1.05), (-3.1, 0, 1.05), 22, "RS"),    # the throw
    (IMPACT + 1, (-1.0, -2.9, 1.25), (-0.9, -3.3, 1.35), (-1.9, 0, 0.9), (-1.8, 0, 0.8), 22, ""),     # impact
    (MELT0 - 8, (-0.9, -2.2, 0.8), (-1.25, -1.5, 0.6), (-1.9, 0, 0.3), (-1.9, 0, 0.2), 28, ""),       # he melts
    (MELT1 + 2, "rmed", None, None, None, 28, "R"),                                                     # Naruto walks up, thumbs up
    (WALK1 + 22, "rwide", None, None, None, 26, "R"),                                                   # ...the puddle behind him
    (RISE3A + 30, "behind", None, None, None, 26, "R"),                                                # he rises right behind Naruto
    (RUN + 2,  (-2.0, -4.3, 1.3), (-1.4, -4.3, 1.3), (-3.0, 0, 1.0), (0.4, 0, 1.0), 24, "R"),        # Naruto runs
    (RUN + 50, "chase", None, None, None, 30, "S"),                                                   # the Old Man follows: round 2?
]


def override(i, t, u, loc, look):
    kind = SHOTS[i][1]
    hx, sx = HX(t), SX(t)
    if kind == "hstance": return Vector((XN0 + 0.75, -2.1 + 0.2 * u, 1.35)), Vector((XN0 + 0.35, 0, 1.15))
    if kind == "dash": return Vector((hx + 0.9, -3.1, 1.15)), Vector((hx + 0.7, 0, 1.0))
    if kind == "two": c = (hx + SX(min(t, SINK1))) / 2; return Vector((c + 0.1 - 0.15 * u, -2.75 + 0.2 * u, 1.2)), Vector((c, 0, 1.05))
    if kind == "ots": return Vector((hx - 0.75, -1.85 + 0.1 * u, 1.0)), Vector((sx - 0.45, 0, 1.15))
    if kind == "snap": return Vector((sx + 0.55 - 0.1 * u, -1.65, 1.35)), Vector((sx - 0.05, 0, 1.2))
    if kind == "rot": h = H.track["Head"][t]; return h + Vector((0.55 - 0.15 * u, -1.35 + 0.25 * u, -0.1)), h + Vector((0.12, 0, -0.25))
    if kind == "grin": return Vector((sx + 0.5 - 0.1 * u, -1.75, 1.35)), Vector((sx - 0.15, 0, 1.15))
    if kind == "grab": x = HX(min(t, POOF)); return Vector((x + 0.55, -2.3, 1.2)), Vector((x - 0.25, 0, 1.0))
    if kind == "rmed": x = RX(t); return Vector((x + 0.8 + 0.1 * u, -2.3 + 0.15 * u, 1.35)), Vector((x + 0.2, 0, 1.15))
    if kind == "rwide": x = RX(t); return Vector((x + 0.9, -2.9 + 0.2 * u, 1.3)), Vector((x - 0.15, 0, 1.0))
    if kind == "behind": x = RX(t); return Vector((x + 1.0 - 0.1 * u, -2.4 + 0.15 * u, 1.4)), Vector((x - 0.35, 0, 1.2))
    if kind == "rashero":
        p = RAS[t][0]; h = R.track["Head"][t]; c = (p + h) / 2; return c + Vector((0.9, -2.0, -0.75 - 0.1 * u)), c
    if kind == "ras":
        p = RAS[t][0]; return p + Vector((0.6, -1.1, -0.1 - 0.05 * u)), p + Vector((-0.2, 0, -0.3))
    if kind == "chase":
        x = SX(t); return Vector((x + 2.2 - 0.3 * u, -1.5, 1.35)), Vector((x + 0.3, 0, 1.3))
    return loc, look


cam_shots = [(s[0], s[1] if not isinstance(s[1], str) else (0, -3, 1), s[2] or (0, -3, 1), s[3] or (0, 0, 1), s[4] or (0, 0, 1), s[5]) for s in SHOTS]
cam = K.camera(cam_shots, END, override=override, shakes=((HIT1, 0.012, 3), (HIT2, 0.015, 3), (HIT3, 0.012, 3), (HIT4, 0.03, 4), (HIT5, 0.02, 4),
                                                        (POOF, 0.015, 4), (IMPACT, 0.07, 7)))


# ---------------------------------------------------------------- check: measure every glitch we can, before rendering anything
def check():
    bad = []
    S.render.resolution_x, S.render.resolution_y = 720, 1280
    for t in (380, 470):
        S.frame_set(t); bpy.context.view_layer.update()
        print("  visible near (1,0) @", t, [o.name for o in S.objects if o.type == "MESH" and not o.hide_render and (o.matrix_world.translation - Vector((1.0, 0, 0.6))).length < 1.5])
    def scp_bone(b, t):
        S.frame_set(t); bpy.context.view_layer.update(); return scp.matrix_world @ scp.pose.bones[b].head
    # 1) hits connect: the fist (wrist + ~8 cm) is within 0.3 m of the target body part on the contact frame
    for name, t, hand, tgt in (("jab1", HIT1, H.track["LeftHand"], "spine_03"), ("cross1", HIT2, HR, "spine_03"),
                               ("jab2", HIT3, H.track["LeftHand"], "spine_03"), ("cross2", HIT4, HR, "spine_03")):
        d = min((hand[f] - scp_bone(tgt, f)).length for f in range(t - 1, t + 2))
        print(f"  contact {name} @{t}: {d:.2f} m"); bad += [f"{name} misses ({d:.2f} m)"] if d > 0.3 else []
    for b in ("hand_r", "hand_l"):
        d = min((scp_bone(b, f) - H.track["Spine2"][f]).length for f in range(HIT5 - 1, HIT5 + 2))
        print(f"  contact claw {b} @{HIT5}: {d:.2f} m")
    d = min((scp_bone(b, f) - H.track["Hips"][f]).length for b in ("hand_l", "hand_r") for f in range(GRAB - 2, GRAB + 3))
    print(f"  contact grab @{GRAB}: {d:.2f} m"); bad += [f"grab misses ({d:.2f} m)"] if d > 0.35 else []
    # 2) the Rasenshuriken comes out of the hand
    for t in range(RAS0, RELEASE + 1):
        d = (RAS[t][0] - RH[t]).length
        if d > 0.32: bad.append(f"Rasenshuriken not at the hand @{t} ({d:.2f} m)")
    d = (RAS[IMPACT][0] - P_HIT).length; print(f"  Rasenshuriken hits the chest: {d:.2f} m")
    # 3) no teleports
    for nm, hero, rng in (("Naruto", H, range(1, POOF)), ("NarutoReal", R, range(REVEAL + 1, END + 1))):
        for t in rng:
            d = (hero.track["Hips"][t] - hero.track["Hips"][t - 1]).length
            if d > 0.3: bad.append(f"{nm} jumps {d:.2f} m @{t}")
    prev = None
    for t in range(END + 1):
        p = Vector(scp_path(t)[:3])
        if prev is not None and (p - prev).length > 0.3 and scp_path(t)[2] > -1.9 and scp_path(t - 1)[2] > -1.9: bad.append(f"106 jumps {(p - prev).length:.2f} m @{t}")
        prev = p
    # 4) feet on the floor while standing (sinking, grabbed and offscreen frames excluded)
    for nm, hero, ok in (("Naruto", H, lambda t: t < GRAB and not DASH0 <= t < DASH1), ("NarutoReal", R, lambda t: REVEAL <= t < RUN)):
        for t in range(END + 1):
            if not ok(t): continue
            z = min(hero.track["LeftFoot"][t].z, hero.track["RightFoot"][t].z)
            if z < -0.04 or z > 0.25: bad.append(f"{nm} foot height {z:.2f} @{t}")
    # 5) facing: during the exchanges each one faces the other
    for t in range(DASH1, ROT1):
        if HX(t) > SX(t) - 0.3: bad.append(f"crossed over @{t}")
    # 6) faces framed, camera never inside anybody
    for t in range(END + 1):
        i = max(k for k, s in enumerate(SHOTS) if s[0] <= t); subj = SHOTS[i][6]
        S.frame_set(t); bpy.context.view_layer.update()
        for ch in subj:
            who = {"H": H, "R": R, "S": scp}[ch]
            p = head(who, t) + Vector((0, 0, 0.08))
            if who is scp and scp_path(t)[2] < -1.2: continue
            c = world_to_camera_view(S, cam, p)
            if not (0.06 < c.x < 0.94 and 0.08 < c.y < 0.95 and c.z > 0.4): bad.append(f"shot {i}: {ch} head out of frame @{t} ({c.x:.2f},{c.y:.2f})")
        for hero in (H, R):
            if (cam.matrix_world.translation - hero.track["Hips"][t]).length < 0.6: bad.append(f"camera inside a body @{t}")
    # 7) no still stretches: something must move (bodies or the camera) at least 1 cm a frame
    still = 0
    for t in range(1, END + 1):
        mv = max((H.track[b][t] - H.track[b][t - 1]).length for b in TRACK) if t < POOF else 0
        mv = max(mv, max((R.track[b][t] - R.track[b][t - 1]).length for b in TRACK) if t >= REVEAL else 0)
        mv = max(mv, (Vector(scp_path(t)[:3]) - Vector(scp_path(t - 1)[:3])).length)
        S.frame_set(t); c1 = cam.matrix_world.translation.copy(); S.frame_set(t - 1); c0 = cam.matrix_world.translation.copy()
        mv = max(mv, (c1 - c0).length)
        still = still + 1 if mv < 0.01 else 0
        if still == 20: bad.append(f"nothing moves for 20 frames ending @{t}")
    print(f"CHECK {len(bad)} problems"); [print("  -", b) for b in bad[:300]]


if MODE == "check": check()
else: K.render(MODE, OUT, "n106", END, args[3:])

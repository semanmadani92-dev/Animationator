"""Megumi vs SCP-280 "Eyes in the Dark" (vertical Short, ~32 s). The shadow user against a living shadow.

Lore (scp-wiki SCP-280 by Dr Gears, CC BY-SA 3.0), and how the fight uses it:
  - a black human-shaped mass, very long thin fingers, no legs (it fades out above the floor); it glides, hands out ("sleepwalker")
  - it stays incorporeal (smoke) until the moment it attacks: his first punches and kick go straight through, and it glides through him
  - it comes to within 14 cm, then pulls and tears; it pulls steel apart with its hands: a locker is torn in two
  - only light pushes it back; the white eyes are fake (like a moth's eyespots) and show ONLY while it retreats
  - a very bright burst makes it fade away and appear in another place: behind him
Megumi's side: Nue (the owl shikigami, wings charged with lightning) is his light. He works out that it has to turn solid to grab,
and hits it then. But the last burst blows the lamp, and Nue sinks back into the shadow: no light left. White eyes in the dark mean
it's leaving. Then the eyes close.

  ~/blendervenv/bin/python megumi_vs_280.py -- check|preview|motion|final OUT MODELS [frames | a-b]
"""
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, Matrix, Quaternion
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import vslib as K
import fightkit as fk
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
A = K.clips()
import lib as M
PI = math.pi
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
UP = Vector((0, 0, 1))
rng = random.Random(280)

# ---------------------------------------------------------------- timing (30 fps)
LINE1 = 8                       # "A living shadow? Shadows are my thing."
P1 = 98                         # one-two: straight through it
P2 = 134                        # roundhouse: straight through it
THRU0, THRU1 = 150, 182         # it glides through him
TURN0, TURN1 = 176, 200         # he spins round
STOP = 212                      # it stops 14 cm away
GRAB = 238                      # solid: it grabs both his arms and pulls
KICK = 270                      # front kick: this one lands
LINE2 = 276                     # "So you turn solid when you grab."
SW = 370                        # it lunges; he backflips out of the way
TEAR = 384                      # both hands sink into the steel locker
RIPPED = 402                    # and pull it in two
SIGN = 416                      # hand sign
LINE3 = 425                     # "Nue!"
RISE = 430                      # Nue bursts out of his shadow
ZAP = 468                       # lightning: the eyes open, it backs away
BIG = 540                       # too bright: it fades away
BACK = 590                      # it forms again behind him
GRAB2 = 622                     # hands on his shoulders
TURN2 = 632                     # he turns into it
PUNCH = 654                     # solid = it can be hit
LINE4 = 658                     # "Got you."
DIVE = 688                      # Nue slams into it
FLASH = 700                     # the biggest burst; the lamp blows
MELT = 722                      # Nue sinks back into his shadow
EYES = 760                      # white eyes, far away
LINE5 = 768                     # "White eyes. It's running away."
SHUT = 846                      # the eyes close
LINE6 = 862                     # "Wait."
FING = 868                      # long fingers come round his head from behind
SNAP = 922                      # they close; black
END = 930
S.render.fps = 30; S.frame_start, S.frame_end = 0, END

# ---------------------------------------------------------------- Megumi
H = K.Hero(os.path.join(MODELS, "megumi", "megumi.fbx"), 1.75, "Megumi")
for m in bpy.data.materials:                     # the model points at a few textures it doesn't ship (the shoes: another model's file)
    if not m.node_tree or not m.name.startswith("Cartoon"): continue
    for n in list(m.node_tree.nodes):
        if n.type == "TEX_IMAGE" and n.image and not n.image.has_data:
            for ln in list(n.outputs[0].links): m.node_tree.links.remove(ln)
    if "xie" in m.name:
        for n in m.node_tree.nodes:
            for k in ("Base Color", "Color"):
                if k in n.inputs and not n.inputs[k].is_linked and n.inputs[k].type == "RGBA": n.inputs[k].default_value = (0.02, 0.02, 0.025, 1)
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot", "LeftArm", "RightArm", "LeftForeArm", "RightForeArm"]
SEQ = M.Seq(A, H.src, base="mc_guard_box_loop")
def play_hit(key, hit, **kw):
    nm, _, st = key.partition("@")
    SEQ.play(key, hit - round(M.contact(nm, st or None)), mirror=False, **kw); return SEQ.items[-1]
play_hit("mc_one_two@anime", P1, blend_in=8, blend_out=6)
play_hit("mc_roundhouse_r@anime", P2, blend_in=6, blend_out=10)
play_hit("mc_front_kick_r@anime", KICK, blend_in=7, blend_out=12)
SEQ.play("mc_backflip", SW - 40, mirror=False, blend_in=8, blend_out=10)
play_hit("mc_haymaker_r@anime", PUNCH, blend_in=8, blend_out=14)
idle = lambda a, b, c, d: (L.clip(A["Idle_Loop"], 0, loop=True), lambda t: env(t, a, b, c, d))
HB = SEQ.layers + [
    idle(-2, -1, P1 - 34, P1 - 20),
    (L.clip(A["hk_react_gut"], THRU0 + 8, speed=0.8), lambda t: env(t, THRU0 + 5, THRU0 + 9, THRU0 + 24, THRU0 + 36)),       # a chill goes through him
    (L.clip(A["hk_x_block"], GRAB - 5, speed=0.55), lambda t: env(t, GRAB - 6, GRAB + 1, KICK - 18, KICK - 11)),
    (L.clip(A["hk_sign_cross"], SIGN - 7, speed=0.9), lambda t: env(t, SIGN - 9, SIGN - 2, SIGN + 34, SIGN + 46)),
    idle(BIG + 24, BIG + 44, GRAB2 - 4, GRAB2),
    (L.clip(A["hk_stagger"], GRAB2, speed=1.2), lambda t: env(t, GRAB2 - 1, GRAB2 + 2, GRAB2 + 6, PUNCH - 14)),
    idle(FLASH + 26, FLASH + 48, SNAP - 4, SNAP),
    (L.clip(A["hk_react_face"], SNAP - 1), lambda t: env(t, SNAP - 4, SNAP)),
]
R_, L_ = PI / 2, -PI / 2                          # facing +X / -X; he always turns past the camera (yaw 0)
YAWK = [(0, R_), (TURN0, R_), (TURN1, L_), (TURN2, L_), (TURN2 + 13, R_), (END, R_)]
def h_yaw(t):
    y = R_
    for (a, p), (b, q) in zip(YAWK, YAWK[1:]):
        if t >= a: y = lerp(p, q, sm((t - a) / max(1, b - a)))
    y += 0.6 * env(t, BIG + 34, BIG + 46, BACK, BACK + 14) * 1.0                 # looks around
    return y
POS = [Vector((0, 0, 0))]                         # root motion, turned by where he faces at that moment
for t in range(1, END + 1): POS.append(POS[-1] + Matrix.Rotation(h_yaw(t), 3, "Z") @ (SEQ.carry(t) - SEQ.carry(t - 1)))
DRIFT = [(0, 0.0), (END, 0.0)]
H.drive(HB, lambda t: (POS[t].x, POS[t].y * 0.35, 0, h_yaw(t)), END, track=TRACK)
HT = H.track; HD = HT["Head"]; hx = lambda t: HT["Hips"][int(clamp(t, 0, END))].x; hy = lambda t: HT["Hips"][int(clamp(t, 0, END))].y
def limb_at(h, sgn): return max(("LeftHand", "RightHand", "LeftFoot", "RightFoot"), key=lambda k: HT[k][h].x * sgn)
LK, LP = limb_at(KICK, -1), limb_at(PUNCH, 1)
P_KICK, P_PUNCH = HT[LK][KICK].copy(), HT[LP][PUNCH].copy()
print("kick", LK, [round(v, 2) for v in P_KICK], "punch", LP, [round(v, 2) for v in P_PUNCH], "hips", {k: round(hx(k), 2) for k in (0, P1, P2, STOP, KICK, SW, SW + 40, GRAB2, PUNCH, END)})

# ---------------------------------------------------------------- helpers
cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
def boxo(nm, loc, sc, mat, rot=(0, 0, 0)):
    o = V.mesh_obj(nm, cube, mat, smooth=False); o.location = loc; o.scale = sc; o.rotation_euler = rot; return o
def set_keys(obj, tracks, f0):
    """fast keying: tracks {(data_path, n): [values per frame]}; linear keys"""
    for (path, n), vals in tracks.items(): obj.keyframe_insert(path, frame=f0)
    ad = obj.animation_data; cb = ad.action.layers[0].strips[0].channelbag(ad.action_slot); cur = {(c.data_path, c.array_index): c for c in cb.fcurves}
    for (path, n), vals in tracks.items():
        for j in range(n):
            fc = cur[(path, j)]; kp = fc.keyframe_points; kp.add(len(vals) - len(kp))
            co = [0.0] * (2 * len(vals)); co[0::2] = range(f0, f0 + len(vals)); co[1::2] = [float(v[j]) if n > 1 else float(v) for v in vals]
            kp.foreach_set("co", co); kp.foreach_set("interpolation", [1] * len(vals)); fc.update()
def vis_keys(o, vis):
    last = None
    for t in sorted(vis):
        if vis[t] != last: o.hide_render = not vis[t]; o.keyframe_insert("hide_render", frame=t); last = vis[t]
def curve(keys, t):                                # [(frame, value)] eased; floats or Vectors
    if t <= keys[0][0]: return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b: k = sm((t - a) / max(1, b - a)); return x.lerp(y, k) if isinstance(x, Vector) else lerp(x, y, k)
    return keys[-1][1]
def fly(o, t0, v, w, floor, n=70):                 # ballistic, bounces, then it lies still
    p = Vector(o.location); rot = Vector(o.rotation_euler); v = Vector(v); w = Vector(w)
    o.keyframe_insert("location", frame=t0); o.keyframe_insert("rotation_euler", frame=t0)
    for t in range(t0 + 1, t0 + n):
        v.z -= .0109; p = p + v; rot = rot + w
        if p.z < floor: p.z = floor; v = Vector((v.x * .5, v.y * .5, abs(v.z) * .3)); w = w * .3
        if t > t0 + n - 25: v = Vector((0, 0, 0)); w = w * 0
        o.location = p; o.rotation_euler = rot; o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_euler", frame=t)

# ---------------------------------------------------------------- the set: a dark storage hall, one hanging lamp
WALL_X, BACK_Y = 7.2, 2.5
floor_m = K.pbr("Floor", (0.10, 0.108, 0.12), 0.28)
nt = floor_m.node_tree; b_ = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
br.inputs["Color1"].default_value = (0.095, 0.105, 0.125, 1); br.inputs["Color2"].default_value = (0.075, 0.084, 0.102, 1); br.inputs["Mortar"].default_value = (0.02, 0.022, 0.026, 1)
br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 0.9; br.inputs["Row Height"].default_value = 0.9; br.inputs["Mortar Size"].default_value = 0.008
nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b_.inputs["Base Color"])
V.mesh_obj("Floor", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=16), floor_m, smooth=False)
wall_m = K.pbr("Wall", (0.075, 0.092, 0.125), 0.8); trim = K.pbr("Trim", (0.5, 0.3, 0.04), 0.6); dark = K.pbr("DarkM", (0.03, 0.033, 0.04), 0.6)
boxo("Back", (0, BACK_Y + .1, 2.2), (22, .2, 4.4), wall_m); boxo("RW", (WALL_X + .1, 0, 2.2), (.2, 14, 4.4), wall_m); boxo("LW", (-WALL_X - .1, 0, 2.2), (.2, 14, 4.4), wall_m)
boxo("Ceil", (0, 0, 4.45), (22, 14, .1), dark); boxo("TrimB", (0, BACK_Y - .01, 1.05), (22, .03, .1), trim)
for sx in (-1, 1): boxo(f"TrimS{sx}", (sx * (WALL_X - .01), 0, 1.05), (.03, 14, .1), trim)
for k in range(-5, 6): boxo(f"Seam{k}", (k * 1.5 + .4, BACK_Y - .005, 2.2), (.025, .02, 4.4), dark)
def text(body, loc, size, mat, rot=(PI / 2, 0, 0)):
    cu = bpy.data.curves.new(body, "FONT"); cu.body = body; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.font = bpy.data.fonts.load(K.FONT, check_existing=True)
    o = bpy.data.objects.new(body, cu); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.data.materials.append(mat); return o
paint = K.pbr("Paint", (0.55, 0.6, 0.68), 0.7)
text("CELL 280", (2.4, BACK_Y - .03, 3.05), .34, paint); text("KEEP IT DARK", (2.4, BACK_Y - .03, 2.66), .17, paint)
steel = K.pbr("Steel", (0.2, 0.25, 0.3), 0.38); steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.55
raw = K.pbr("RawEdge", (0.5, 0.53, 0.58), 0.35); raw.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8
def locker(x, y, nm):
    boxo(nm, (x, y, .95), (.6, .5, 1.9), steel); boxo(nm + "d", (x, y - .255, .95), (.52, .02, 1.8), K.pbr(nm + "m", (.13, .17, .21), .45))
    for k in range(4): boxo(f"{nm}v{k}", (x, y - .268, 1.55 + k * .06), (.3, .008, .018), dark)
for k, x in enumerate((-5.4, -4.75, 4.4, 5.05, 5.7)): locker(x, BACK_Y - .3, f"Lk{k}")
# the one it tears: two halves that meet in a ragged seam
XG = hx(SW - 42)                                   # where he stands before the flip
LKR = Vector((XG + .12, .82, 0)); HALF = []
for sx in (-1, 1):
    e = bpy.data.objects.new(f"Half{sx}", None); S.collection.objects.link(e); e.location = LKR + Vector((sx * .33, 0, 0))
    def part(nm, x, y, z, a, b, c, m, rot=(0, 0, 0)):
        o = boxo(f"{nm}{sx}", (x - sx * .33, y, z), (a, b, c), m, rot); o.parent = e; return o
    part("HB", sx * .17, .24, .95, .33, .02, 1.9, steel); part("HS", sx * .33, 0, .95, .02, .5, 1.9, steel); part("HT", sx * .17, 0, 1.89, .33, .5, .02, steel); part("Hb", sx * .17, 0, .03, .33, .5, .06, steel)
    part("HD", sx * .17, -.25, .95, .32, .02, 1.84, K.pbr(f"HDm{sx}", (.13, .17, .21), .45)); part("HM", sx * .18, 0, 1.0, .3, .46, .015, steel)
    for k in range(9): vis_keys(part(f"Rag{k}_", sx * .012, -.255, .16 + k * .2, .05 + .03 * (k % 3), .012, .13, raw, (0, .5 * (-1) ** k, 0)), {0: False, TEAR + 4: True})
    HALF.append(e)
GRIP = lambda sx: LKR + Vector((sx * .07, -.27, 1.32))      # where its hands sink in
def half_state(sx, t):
    k = clamp((t - TEAR - 3) / (RIPPED - TEAR - 3)); q = k * k * (3 - 2 * k); return LKR + Vector((sx * (.33 + .42 * q), -.05 * q, .0)), Vector((0, sx * .34 * q, -sx * .5 * q))
for e, sx in zip(HALF, (-1, 1)):
    for t in (0, TEAR): e.location, e.rotation_euler = half_state(sx, t); e.keyframe_insert("location", frame=t); e.keyframe_insert("rotation_euler", frame=t)
    for t in range(TEAR + 1, RIPPED + 1): e.location, e.rotation_euler = half_state(sx, t); e.keyframe_insert("location", frame=t); e.keyframe_insert("rotation_euler", frame=t)
    r0 = Vector(e.rotation_euler); l0 = Vector(e.location)                                  # each half topples outwards and lies flat
    for t in range(RIPPED + 1, RIPPED + 26):
        k = clamp((t - RIPPED) / 17); q = k * k; bo = .05 * math.sin(PI * clamp((t - RIPPED - 17) / 8)) if t > RIPPED + 17 else 0
        e.rotation_euler = (r0.x, lerp(r0.y, sx * (PI / 2 - .0), q) - sx * bo, r0.z); e.location = l0 + Vector((sx * .5 * q, .3 * q, .03 * q)); e.keyframe_insert("location", frame=t); e.keyframe_insert("rotation_euler", frame=t)

wd = bpy.data.worlds.new("W"); S.world = wd; wd.node_tree.nodes["Background"].inputs[0].default_value = (0.010, 0.014, 0.026, 1)
for nm, loc, rot, e, c, size in (("Key", (-2.6, -4.4, 3.8), (50, 0, -32), 150, (0.72, 0.83, 1.0), 2.5), ("Fill", (3.8, -4.6, 2.2), (72, 0, 42), 70, (0.65, 0.78, 1.0), 4),
                                 ("WallL", (-3.4, .9, 4.0), (48, 0, 0), 95, (0.32, 0.52, 1.0), 3), ("WallR", (3.4, .9, 4.0), (48, 0, 0), 95, (0.32, 0.52, 1.0), 3), ("WallM", (0, .9, 4.0), (48, 0, 0), 60, (0.36, 0.56, 1.0), 3),
                                 ("RimB", (0, 2.3, 3.6), (-60, 0, 180), 150, (0.45, 0.65, 1.0), 6), ("EndR", (5.2, -2.5, 3.8), (35, 0, -90), 80, (0.32, 0.52, 1.0), 3), ("EndL", (-5.2, -2.5, 3.8), (35, 0, 90), 80, (0.32, 0.52, 1.0), 3)):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c
    o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(v) for v in rot]; K.LIGHTS.append((ld, ld.energy))
def amb(t):
    f = 1 - .3 * env(t, THRU0 - 4, THRU0 + 8, THRU1, THRU1 + 14) - .25 * env(t, BIG + 14, BIG + 24, PUNCH, PUNCH + 10)
    if t >= FLASH + 3: f = .55 - .05 * sm((t - SHUT) / 8)
    return f * (1 - sm((t - SNAP - 1) / 3))
K.key_lights(amb, END)
for nm, loc, rot, e, c in (("EndFace", (hx(END) + 2.6, -1.9, 2.3), (68, 0, 52), 34, (.62, .78, 1.0)), ("EndBack", (-4.2, 1.0, 3.6), (40, 0, 78), 150, (.32, .52, 1.0))):
    ld = bpy.data.lights.new(nm, "AREA"); ld.size = 1.6; ld.color = c; o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(v) for v in rot]
    for t in range(SHUT, END + 1): ld.energy = 0 if t < FING - 8 else e * (1 - sm((t - SNAP - 1) / 3)); ld.keyframe_insert("energy", frame=t)
# the lamp: a warm cone over the middle; it swings a little, flickers when the thing is close, and blows at the end
LAMP = Vector((.35, .25, 3.3)); shade = V.mesh_obj("Shade", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=.34, radius2=.09, depth=.24), dark); boxo("Cord", (LAMP.x, LAMP.y, 3.95), (.02, .02, 1.05), dark)
bulb_m, bulb_s = V.emit_mat("Bulb", (1.0, .8, .52)); bulb = V.mesh_obj("Bulb", V.sphere(.075, 16), bulb_m); shade.location = LAMP; bulb.location = LAMP - UP * .1
sp = bpy.data.lights.new("Lamp", "SPOT"); sp.spot_size = 1.75; sp.spot_blend = .6; sp.color = (1.0, .78, .5); sp.shadow_soft_size = .08; spo = bpy.data.objects.new("Lamp", sp); S.collection.objects.link(spo); spo.location = LAMP - UP * .16
def lamp(t):
    if t >= FLASH + 3: return 0.0
    f = 1.0 - .55 * env(t, THRU0, THRU0 + 3, THRU1 - 8, THRU1) * (.5 + .5 * math.sin(t * 2.3) * math.sin(t * .9)) - .4 * env(t, GRAB, GRAB + 2, KICK - 4, KICK) * (.5 + .5 * math.sin(t * 1.9))
    f -= .75 * env(t, BIG + 6, BIG + 12, BACK + 20, PUNCH) * (.75 + .25 * math.sin(t * 1.3) * math.sin(t * .37))
    return max(.06, f)
for t in range(END + 1):
    sp.energy = 520 * lamp(t); bulb_s.default_value = 22 * lamp(t) + .02; sp.keyframe_insert("energy", frame=t); bulb_s.keyframe_insert("default_value", frame=t)

# ---------------------------------------------------------------- SCP-280: black, soft-edged, solid or smoke by its object alpha
S.cycles.transparent_max_bounces = 40
NOISE_W = []
def shadow_mat(nm, fade, edge=.05):
    """fade: it also dissolves towards the floor (no legs). Object colour alpha = how solid it is."""
    m, nt, out = V.nodes_mat(nm); N = nt.nodes.new; Lk = nt.links.new
    b = N("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (.0022, .0024, .0034, 1); b.inputs["Roughness"].default_value = .95; b.inputs["Specular IOR Level"].default_value = .04
    lw = N("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = .22; b.inputs["Emission Color"].default_value = (.10, .2, .5, 1); mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = edge; Lk(lw.outputs["Facing"], mu.inputs[0]); Lk(mu.outputs[0], b.inputs["Emission Strength"])
    oi = N("ShaderNodeObjectInfo"); ge = N("ShaderNodeNewGeometry"); sx = N("ShaderNodeSeparateXYZ"); Lk(ge.outputs["Position"], sx.inputs[0])
    nz = N("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 5.5; nz.inputs["Detail"].default_value = 3; Lk(ge.outputs["Position"], nz.inputs["Vector"]); NOISE_W.append(nz.inputs["W"])
    # alpha = clamp((solid*1.75 - .45 [+ height fade]) + (noise - .5) * 2.2 * (1 - solid))
    a = N("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = 1.5; a.inputs[2].default_value = -.35; Lk(oi.outputs["Alpha"], a.inputs[0])
    inv = N("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.12; Lk(oi.outputs["Alpha"], inv.inputs[1])
    n2 = N("ShaderNodeMath"); n2.operation = "SUBTRACT"; n2.inputs[1].default_value = .5; Lk(nz.outputs["Fac"], n2.inputs[0]); n3 = N("ShaderNodeMath"); n3.operation = "MULTIPLY"; n3.inputs[1].default_value = 3.0; Lk(n2.outputs[0], n3.inputs[0])
    n4 = N("ShaderNodeMath"); n4.operation = "MULTIPLY_ADD"; Lk(n3.outputs[0], n4.inputs[0]); Lk(inv.outputs[0], n4.inputs[1]); Lk(a.outputs[0], n4.inputs[2]); cur = n4.outputs[0]
    if fade:
        mr = N("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = .12; mr.inputs["From Max"].default_value = .85; mr.inputs["To Min"].default_value = -1.25; mr.inputs["To Max"].default_value = 0; Lk(sx.outputs[2], mr.inputs["Value"])
        n5 = N("ShaderNodeMath"); n5.operation = "ADD"; Lk(cur, n5.inputs[0]); Lk(mr.outputs[0], n5.inputs[1])
        mr2 = N("ShaderNodeMapRange"); mr2.inputs["From Min"].default_value = .15; mr2.inputs["From Max"].default_value = .8; mr2.inputs["To Min"].default_value = 1.3; mr2.inputs["To Max"].default_value = 0; Lk(sx.outputs[2], mr2.inputs["Value"])
        n6 = N("ShaderNodeMath"); n6.operation = "MULTIPLY_ADD"; Lk(n2.outputs[0], n6.inputs[0]); Lk(mr2.outputs[0], n6.inputs[1]); Lk(n5.outputs[0], n6.inputs[2]); cur = n6.outputs[0]
    cl = N("ShaderNodeClamp"); Lk(cur, cl.inputs[0]); tr = N("ShaderNodeBsdfTransparent"); mx = N("ShaderNodeMixShader"); Lk(cl.outputs[0], mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(b.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], out.inputs["Surface"])
    return m
BODYM, LIMBM = shadow_mat("Shade280", True), shadow_mat("Limb280", False, .10)
def wisp_mat():
    m, nt, out = V.nodes_mat("Wisp"); N = nt.nodes.new; Lk = nt.links.new
    lw = N("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = .5; inv = N("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; Lk(lw.outputs["Facing"], inv.inputs[1])
    pw = N("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.7; Lk(inv.outputs[0], pw.inputs[0]); oi = N("ShaderNodeObjectInfo"); ge = N("ShaderNodeNewGeometry")
    nz = N("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 4; nz.inputs["Detail"].default_value = 4; Lk(ge.outputs["Position"], nz.inputs["Vector"]); NOISE_W.append(nz.inputs["W"])
    mr = N("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = .32; mr.inputs["From Max"].default_value = .62; Lk(nz.outputs["Fac"], mr.inputs["Value"])
    a = N("ShaderNodeMath"); a.operation = "MULTIPLY"; Lk(pw.outputs[0], a.inputs[0]); Lk(mr.outputs[0], a.inputs[1]); c = N("ShaderNodeMath"); c.operation = "MULTIPLY"; Lk(a.outputs[0], c.inputs[0]); Lk(oi.outputs["Alpha"], c.inputs[1])
    bf = N("ShaderNodeMath"); bf.operation = "SUBTRACT"; bf.inputs[0].default_value = 1; Lk(ge.outputs["Backfacing"], bf.inputs[1]); d = N("ShaderNodeMath"); d.operation = "MULTIPLY"; Lk(c.outputs[0], d.inputs[0]); Lk(bf.outputs[0], d.inputs[1])
    df = N("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (.003, .003, .005, 1); tr = N("ShaderNodeBsdfTransparent"); mx = N("ShaderNodeMixShader"); Lk(d.outputs[0], mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(df.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], out.inputs["Surface"]); return m
WISPM = wisp_mat(); eyem, eyes_s = V.emit_mat("Eye280", (1, 1, 1)); eyes_s.default_value = 9
SZ = 1.08
PROF = [(.03, .10), (.15, .24), (.21, .42), (.215, .62), (.2, .84), (.185, 1.02), (.205, 1.18), (.25, 1.32), (.275, 1.43), (.235, 1.53), (.11, 1.60), (.075, 1.655), (.08, 1.70), (.125, 1.76), (.15, 1.84), (.145, 1.92), (.10, 1.99), (.015, 2.02)]
DEPTH = .68
def cone_mesh(nm, r1, r2, mat, seg=12):
    bm = bmesh.new(); prev = None
    for z, r in ((0, r1), (.35, lerp(r1, r2, .3) * 1.05), (.7, lerp(r1, r2, .7)), (1, r2)):
        ring = [bm.verts.new((r * math.cos(2 * PI * i / seg), r * math.sin(2 * PI * i / seg), z)) for i in range(seg)]
        if prev:
            for i in range(seg): bm.faces.new((prev[i], prev[(i + 1) % seg], ring[(i + 1) % seg], ring[i]))
        else: bm.faces.new(ring[::-1])
        prev = ring
    bm.faces.new(prev); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    me.materials.append(mat); return me
MESH = {"ua": cone_mesh("ua", .068, .046, LIMBM), "fa": cone_mesh("fa", .047, .03, LIMBM), "pa": cone_mesh("pa", .036, .046, LIMBM), "f0": cone_mesh("f0", .0165, .0135, LIMBM, 8), "f1": cone_mesh("f1", .0145, .011, LIMBM, 8), "f2": cone_mesh("f2", .0115, .002, LIMBM, 8)}
PARTS = [f"{p}{i}" for i in (0, 1) for p in ("ua", "fa", "pa")] + [f"f{j}_{i}{k}" for i in (0, 1) for k in range(5) for j in range(3)]
mesh_of = lambda p: MESH[p[:2]]
def seg_m(a, b): d = b - a; ln = max(d.length, 1e-4); return a, d.to_track_quat("Z", "Y"), Vector((1, 1, ln))
def ik(s, t, la, lb, pole):
    dv = t - s; d = clamp(dv.length, abs(la - lb) + 1e-3, (la + lb) * .995); dv = dv.normalized(); al = (la * la - lb * lb + d * d) / (2 * d); hh = math.sqrt(max(la * la - al * al, 0)); p = pole - dv * pole.dot(dv)
    p = p.normalized() if p.length > 1e-4 else UP; return s + dv * al + p * hh, s + dv * d
def axes(yaw): return Vector((math.sin(yaw), -math.cos(yaw), 0)), Vector((math.cos(yaw), math.sin(yaw), 0))
def pose280(root, yaw, t, hands, fdir, curl=.2, spread=1.0, lean=0.0, trail=0.0, tilt=0.0):
    """root on the floor; yaw 0 looks along -Y; hands / fdir: world points / directions for (its right, its left); lean: + forward"""
    f, s = axes(yaw); P = {}
    root = root + UP * (.03 * math.sin(t * .057))
    def at(h, x=0, y=0): q = h / 2.0; return root + UP * (h * SZ * (1 - .10 * lean * lean)) + f * (lean * q * q * 1.0 * SZ + y - trail * .4 * clamp(1 - h / 1.1) ** 2) + s * (x + tilt * q * q + .02 * math.sin(t * .1 + h * 3) * clamp(1.4 - h))
    P["_pts"] = [at(h) for r, h in PROF]; P["_rad"] = [r * SZ * (1 + (.03 + .13 * clamp((1.1 - h))) * math.sin(h * 8 - t * .12)) for r, h in PROF]
    P["_head"] = at(1.86); P["_chest"] = at(1.36); P["_low"] = at(.7)
    for i, sx in ((0, -1), (1, 1)):
        sh = at(1.45, sx * .22); k, h = ik(sh, hands[i] + Vector((.01 * math.sin(t * .13 + i), 0, .012 * math.sin(t * .1 + 2 * i))), .5, .5, s * sx * .8 - UP - f * .2)
        P[f"ua{i}"] = seg_m(sh, k); P[f"fa{i}"] = seg_m(k, h); dr = (fdir[i] if fdir[i] is not None else (h - k)).normalized(); pe = h + dr * .10; P[f"pa{i}"] = seg_m(h, pe); P[f"_h{i}"] = pe
        side = s - dr * s.dot(dr)
        if side.length < .15: side = UP - dr * UP.dot(dr)
        side.normalize(); dn = dr.cross(side); dn = dn if dn.z < 0 or abs(dr.z) > .8 else -dn; c = curl[i] if isinstance(curl, tuple) else curl
        for j in range(5):
            th = j == 4; off = -sx * .045 if th else (j - 1.5) * .024; spr = (-sx * .7 if th else (j - 1.5) * .17) * spread; q = (h + dr * .03 if th else pe) + side * off; an = c * .25 + .06 * math.sin(t * .08 + j * 1.3 + i); d0 = (dr + side * spr).normalized(); ln = .10 if th else (.15, .175, .165, .135)[j]
            for g in range(3): an += .08 + c * .5; e = q + d0 * math.cos(an) * ln + dn * math.sin(an) * ln; P[f"f{g}_{i}{j}"] = seg_m(q, e); q = e
            P[f"_t{i}{j}"] = q
    return P

# ---------------------------------------------------------------- what it does: position, facing, hands, solidity
def kx(*keys): return lambda t: curve(keys, t)
X_P = max(HT[k][P1].x for k in ("LeftHand", "RightHand")); X_R = max(HT[k][P2].x for k in ("LeftFoot", "RightFoot"))
KB1 = P_KICK.x - .13 - 1.75; X_SW = LKR.x - .05; X_Z = X_SW - .35
X_B = hx(BACK + 20) + 1.02; X_HIT = P_PUNCH.x + .13; X_KB = X_HIT + 1.15
FAR = WALL_X - 1.5
RX = [(0, 3.9), (P1 - 14, X_P + .28), (P1 - 2, X_P - .10), (P2 - 8, X_P + .02), (P2, X_R - .12), (THRU0, hx(THRU0) + .85), (THRU1, hx(THRU1) - 1.35), (TURN1 - 2, hx(TURN1) - 1.45), (STOP, hx(STOP) - 1.36), (GRAB - 8, hx(GRAB - 8) - 1.32), (GRAB - 1, hx(GRAB) - .74),
      (GRAB + 6, hx(GRAB + 6) - .74), (KICK - 9, hx(KICK - 9) - .82), (KICK, P_KICK.x - .13), (KICK + 14, KB1), (KICK + 40, KB1 - .1), (SW - 26, X_SW - 1.95), (SW - 13, X_SW - 1.8), (SW + 6, X_SW - .06), (RIPPED + 8, X_SW - .06), (ZAP - 10, X_Z + .1), (ZAP, X_Z), (ZAP + 8, X_Z - .25), (BIG, X_Z - 1.75), (BIG + 20, X_Z - 1.85)]
RY = [(0, .25), (P1 - 14, 0), (THRU1, 0), (SW - 20, .0), (SW + 4, -.02), (RIPPED, -.05), (RIPPED + 24, .1), (BIG, .25)]
RX2 = [(BACK, X_B), (GRAB2 - 6, X_B - .18), (GRAB2, hx(GRAB2) + .72), (PUNCH - 8, X_HIT + .05), (PUNCH, X_HIT), (PUNCH + 12, X_KB), (DIVE, X_KB + .15), (DIVE + 12, FAR - .1), (FLASH + 8, FAR)]
def root(t):
    if t >= FING - 6: return Vector((hx(t) - .98 + .22 * sm((t - FING) / 40), hy(t) + .03, .02))
    if t >= EYES - 10: return Vector((FAR - 1.1 + .9 * sm((t - EYES) / (SHUT + 10 - EYES)), .35 + .1 * math.sin(t * .05), 0))
    if t >= BACK - 2: return Vector((curve(RX2, t), hy(min(t, PUNCH)) + .02 + .1 * sm((t - PUNCH) / 20), 0))
    return Vector((curve(RX, t), curve(RY, t), 0))
LY = math.atan2(.55, .82) + PI / 2                  # turned to the locker
def yaw280(t):
    if t >= FING - 6: return PI / 2
    if t >= BACK - 2: return -PI / 2
    return curve([(0, -PI / 2), (THRU1 - 6, -PI / 2), (TURN1 + 2, PI / 2), (SW, PI / 2), (SW + 10, LY), (RIPPED + 6, LY), (RIPPED + 24, PI / 2)], t)
def solid(t):
    v = .5 + .12 * sm((t - 0) / 20)
    v -= .16 * env(t, P1 - 3, P1, P1 + 8, P1 + 20) + .16 * env(t, P2 - 3, P2, P2 + 6, THRU0) + .22 * env(t, THRU0, THRU0 + 6, THRU1 - 4, THRU1 + 14)
    v += .5 * env(t, GRAB - 5, GRAB, KICK + 6, KICK + 24) + .5 * env(t, SW - 8, SW, RIPPED + 10, RIPPED + 30) + .3 * env(t, ZAP, ZAP + 3, BIG - 2, BIG)
    if BIG <= t < BACK - 2: v *= 1 - sm((t - BIG) / 13)
    if BACK - 2 <= t < FLASH: v = .62 * sm((t - BACK) / 16) + .4 * env(t, GRAB2 - 4, GRAB2)
    if FLASH <= t < EYES - 10: v = 1 - sm((t - FLASH - 1) / 9)
    if EYES - 10 <= t < FING - 6: v = .75 * env(t, EYES - 8, EYES + 4, SHUT + 4, SHUT + 16)
    if t >= FING - 6: v = sm((t - FING + 4) / 12)
    return clamp(v)
def burst(t): return max(env(t, BIG, BIG + 24) if BIG <= t < BACK - 14 else 0, 1 - sm((t - BACK + 14) / 26) if BACK - 14 <= t < BACK + 14 else 0, sm((t - FLASH) / 20) if FLASH <= t < EYES - 10 else 0)
def eyes(t): return max(env(t, ZAP, ZAP + 3, BIG + 4, BIG + 9), env(t, DIVE, DIVE + 3, FLASH + 5, FLASH + 8), env(t, EYES, EYES + 5, SHUT, SHUT + 4) * (0 if EYES + 40 <= t < EYES + 43 else 1))
def behave(t):
    r, y = root(t), yaw280(t); f, s = axes(y); size = (-1, 1); sway = .05 * math.sin(t * .05)
    out = [r + s * sx * .25 + f * .82 + UP * (1.45 + .03 * sx * math.sin(t * .06)) for sx in size]      # the sleepwalker pose
    d = [f - UP * .12 for _ in size]; kw = dict(curl=.12 + .08 * math.sin(t * .09), spread=1.1, lean=.03, trail=.8 * env(t, 0, 10, P1 - 12, P1))
    def go(k, pts, dirs=None, **q):
        nonlocal out, d
        if k <= 0: return
        out = [a.lerp(b, k) for a, b in zip(out, pts)]
        if dirs: d = [a.lerp(b, k) for a, b in zip(d, dirs)]
        for n, v in q.items(): kw[n] = lerp(kw[n], v, k)
    # it stops: the hands hover round his head, 14 cm off
    go(env(t, STOP - 8, STOP, GRAB - 7, GRAB), [HD[t] + Vector((-.83, 0, .10)) + s * sx * .17 for sx in size], [f * .9 + s * sx * -.05 for sx in size], spread=1.5, curl=.05 + .05 * math.sin(t * .5), lean=.12)
    arms = ("RightArm", "LeftArm")                       # facing him: its right hand is on his left side
    # GRAB: both upper arms, and it pulls, left and right in turn
    w = env(t, GRAB - 7, GRAB, KICK - 1, KICK + 5)
    if w > 0:
        near = sorted(arms, key=lambda k: (HT[k][t] - r).dot(s)); j = math.sin((t - GRAB) * .8) * .03
        go(w, [HT[k][t] + s * sx * (.10 + j * sx) + f * -.10 + UP * .0 for k, sx in zip(near, size)], [f * .9 - s * sx * .35 for sx in size], curl=1.0, spread=1.0, lean=.2 + .05 * math.sin((t - GRAB) * .8))
    go(env(t, KICK, KICK + 5, KICK + 22, KICK + 46), [r + s * sx * .55 + f * .55 + UP * 1.62 for sx in size], [f + s * sx * .6 for sx in size], spread=1.9, curl=.3, lean=-.42)
    # the lunge: hands high, down past where he was, into the locker
    go(env(t, SW - 18, SW - 6, SW - 2, SW + 3), [r + s * sx * .32 + f * .55 + UP * 1.95 for sx in size], [f * .8 + UP * .5 for _ in size], spread=1.7, curl=.35, lean=-.1)
    if SW - 2 < t < RIPPED + 26:
        gp = []
        for sx in size:
            lp, lr = half_state(sx, t); base = GRIP(sx) - LKR - Vector((sx * .33, 0, 0)); gp.append(lp + Matrix.Rotation(lr.y, 3, "Y") @ base - Vector((0, .1, 0)))
        go(env(t, SW + 1, TEAR - 2, RIPPED, RIPPED + 14), gp, [Vector((-sx * .15, 1, -.1)) for sx in size], curl=.75, spread=1.2, lean=.3)
    # light: it leans away, hands up between it and the light
    fl = math.sin(t * 1.1) * .04
    go(max(env(t, ZAP - 1, ZAP + 5, BIG + 10, BIG + 20), env(t, DIVE - 2, DIVE + 3, FLASH + 12, FLASH + 13)), [r + s * sx * .36 + f * .42 + UP * (1.62 + fl * sx) for sx in size], [f * .5 + UP * .8 + s * sx * .4 for sx in size], spread=2.0, curl=.35, lean=-.28, trail=-.9)
    # behind him
    if t >= BACK - 2 and t < PUNCH + 20:
        go(env(t, BACK - 2, BACK, GRAB2 - 12, GRAB2), [Vector((hx(t) + .26, hy(t), 1.62)) + s * sx * .38 for sx in size], [f * .9 - UP * .1 - s * sx * .1 for sx in size], spread=1.7, curl=.12, lean=.15)
        near = sorted(arms, key=lambda k: (HT[k][min(t, TURN2)] - r).dot(s))
        go(env(t, GRAB2 - 12, GRAB2, TURN2, TURN2 + 13), [HT[k][t] + s * sx * .07 + f * -.10 + UP * .10 for k, sx in zip(near, size)], [f * .9 - UP * .4 for sx in size], curl=.8, lean=.2)
        go(env(t, PUNCH, PUNCH + 4, PUNCH + 20, PUNCH + 40), [r + s * sx * .55 + f * .6 + UP * 1.55 for sx in size], [f + s * sx * .6 for sx in size], spread=1.9, curl=.3, lean=-.45)
    elif PUNCH + 20 <= t < DIVE: go(1 - sm((t - PUNCH - 20) / 20), [r + s * sx * .55 + f * .6 + UP * 1.55 for sx in size], [f + s * sx * .6 for sx in size], spread=1.9, curl=.3, lean=-.45)
    if EYES - 10 <= t < FING - 6: go(1, [r + s * sx * .42 + f * .45 + UP * (1.45 + .05 * math.sin(t * .07 + sx)) for sx in size], [f * .8 + UP * .3 + s * sx * .3 for sx in size], spread=1.7, curl=.3, lean=-.1)
    if t >= FING - 6:                                     # round his head from behind: slowly, then shut
        k = .8 * sm((t - FING) / 34) + .2 * clamp((t - FING) / (SNAP - FING)); z = sm((t - SNAP + 4) / 4); hh = HD[t] + UP * .20
        go(1, [hh + f * lerp(-.62, -.14, k) + s * sx * (lerp(.38, .31, k) - .04 * z) + UP * (.02 * math.sin(t * .1 + sx)) for sx in size], [f * 1.0 - s * sx * (.10 * k + .3 * z) for sx in size], spread=lerp(1.4, .5, k), curl=.04 + .12 * z, lean=.12 + .1 * k)
    return pose280(r, y, t, out, d, **kw)

DBG = [behave(t) for t in range(END + 1)]
E = {k: {t: DBG[t][k] for t in range(END + 1)} for k in ("_head", "_chest", "_low", "_h0", "_h1")}
cu = bpy.data.curves.new("Body280", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1.0; cu.bevel_resolution = 6; cu.resolution_u = 3; cu.use_fill_caps = True
sp_ = cu.splines.new("NURBS"); sp_.points.add(len(PROF) - 1); sp_.order_u = 3; sp_.use_endpoint_u = True; cu.twist_mode = "Z_UP"; cu.materials.append(BODYM)
body = bpy.data.objects.new("Body280", cu); S.collection.objects.link(body); body.scale = (1, DEPTH, 1)
SOL = [solid(t) for t in range(END + 1)]; ROOTS = [root(t) for t in range(END + 1)]; YW = [yaw280(t) for t in range(END + 1)]
co = {i: [] for i in range(len(PROF))}; ra = {i: [] for i in range(len(PROF))}
for t in range(END + 1):
    inv = Matrix.Diagonal((1, 1 / DEPTH, 1)) @ Matrix.Rotation(-YW[t], 3, "Z"); bu = burst(t)
    for i, (p, r) in enumerate(zip(DBG[t]["_pts"], DBG[t]["_rad"])): q = inv @ (p - ROOTS[t]); co[i].append((q.x, q.y, q.z, 1)); ra[i].append(r * (1 + .5 * bu))
set_keys(cu, {**{(f"splines[0].points[{i}].co", 4): co[i] for i in co}, **{(f"splines[0].points[{i}].radius", 1): ra[i] for i in ra}}, 0)
COL = [(1, 1, 1, s) for s in SOL]; ON = {t: SOL[t] > .02 for t in range(END + 1)}
set_keys(body, {("location", 3): ROOTS, ("rotation_euler", 3): [(0, 0, y) for y in YW], ("color", 4): COL}, 0); vis_keys(body, ON)
for p in PARTS:
    o = bpy.data.objects.new("S_" + p, mesh_of(p)); S.collection.objects.link(o); o.rotation_mode = "QUATERNION"; qs = []; lq = None
    for d in DBG:
        q = d[p][1].copy()
        if lq and q.dot(lq) < 0: q.negate()
        qs.append(q); lq = q
    set_keys(o, {("location", 3): [d[p][0] for d in DBG], ("rotation_quaternion", 4): qs, ("scale", 3): [d[p][2] for d in DBG], ("color", 4): COL}, 0); vis_keys(o, ON)
EYE = [eyes(t) for t in range(END + 1)]
for sx in (-1, 1):
    o = V.mesh_obj(f"Eye{sx}", V.sphere(1, 24), eyem); loc, rot, sc = [], [], []
    for t in range(END + 1):
        f, s = axes(YW[t]); loc.append(DBG[t]["_head"] + f * .092 + s * sx * .066 + UP * .015); rot.append((0, 0, YW[t] + sx * .3)); e = max(EYE[t], .001); sc.append((.05, .012, .062 * e))
    set_keys(o, {("location", 3): loc, ("rotation_euler", 3): rot, ("scale", 3): sc}, 0); vis_keys(o, {t: EYE[t] > .03 for t in range(END + 1)})
# smoke: soft black wisps that curl off it, blow out when it's hit or vanishes, and gather when it forms again
def hitk(t): return max(math.exp(-(t - h) / 9) if t >= h else 0 for h in (P1, P1 + 9, P2, KICK, PUNCH, DIVE))
for i in range(34):
    a, b, c, d = (rng.random() for _ in range(4)); up = i % 3 == 0; big = i >= 26; loc, sc, col = [], [], []
    o = V.mesh_obj(f"Wisp{i}", V.sphere(1, 16), WISPM)
    for t in range(END + 1):
        life = (t / 30 * (.35 + .35 * c) + b) % 1; an = a * 6.28 + t * .03; r0 = (.18 + .1 * d if up else .15 + .17 * d); f, s = axes(YW[t]); bu = burst(t); hk = hitk(t)
        p = Vector((math.cos(an) * r0 * (1 + .4 * life), math.sin(an) * r0 * .8, (1.0 + life * .9) if up else (.06 + life * .85))); p.x += math.cos(a * 6.28) * hk * .35 * (1 - life * .3); p.z += .1 * hk
        w = ROOTS[t] + s * p.x + f * (p.y - .25 * (1 - life) * (.8 if t < P1 else .2)) + UP * p.z
        if bu > 0: w = w.lerp(ROOTS[t] + s * math.cos(a * 6.28) * bu * (.4 + d) + f * math.sin(a * 6.28) * bu * (.3 + c) * .8 + UP * (.25 + b * 1.75 + .3 * bu * d), min(1, bu * 2))
        op = math.sin(PI * life) * (.75 if up else .95) * (0 if big else 1) + hk * (.7 if big else .2)
        if bu > 0: op = 1.0 * min(1, bu * 5) * (1 - bu) + op * max(0, 1 - bu * 3)
        elif t >= FING - 6: op *= SOL[t] * .6
        elif SOL[t] < .05: op = 0
        loc.append(w); k = (.13 if up else .2) * (.7 + .7 * d) * (1 + bu * 1.0 + .5 * hk); sc.append((k, k, k * 1.25)); col.append((1, 1, 1, clamp(op)))
    set_keys(o, {("location", 3): loc, ("scale", 3): sc, ("color", 4): col}, 0); vis_keys(o, {t: col[t][3] > .015 for t in range(END + 1)})
for w in NOISE_W:
    w.default_value = 0; w.keyframe_insert("default_value", frame=0); w.default_value = END * .035; w.keyframe_insert("default_value", frame=END)
    ad = w.id_data.animation_data.action
    for fc in ad.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"

# ---------------------------------------------------------------- Nue: the owl shikigami, bone mask, broad wings, lightning
FG = []                                              # emission sockets: the feathers glow when it is charged
def feather_mat(nm, c):
    m = K.pbr(nm, c, .7); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sx.inputs[0]); nt.links.new(sx.outputs[1], r.inputs["Fac"]); e = r.color_ramp.elements; e[0].color = (*c, 1); e[0].position = .45; e[1].color = (*[v * .22 for v in c], 1); e[1].position = .95
    q = r.color_ramp.elements.new(.7); q.color = (*[min(1, v * 1.5) for v in c], 1); nt.links.new(r.outputs["Color"], b.inputs["Base Color"]); b.inputs["Emission Color"].default_value = (.45, .7, 1, 1); b.inputs["Emission Strength"].default_value = 0; FG.append(b.inputs["Emission Strength"]); return m
FA, FB = feather_mat("FeatA", (.17, .07, .018)), feather_mat("FeatB", (.27, .15, .055)); BONE = K.pbr("Bone", (.82, .8, .72), .45); HOLE = K.pbr("Hole", (.004, .004, .005), .9); BEAK = K.pbr("Beak", (.55, .4, .12), .35)
def leaf(nm, ln, w, mat):                           # a feather from the origin along +Y, a little cupped
    bm = bmesh.new(); prev = None
    for k in range(8):
        u = k / 7; ww = w * (math.sin(PI * min(1, u * .82 + .16)) ** .7) * (1 if u < .99 else .1); z = -.10 * ln * u * u; row = [bm.verts.new((x * ww, u * ln, z + (0 if x else .012))) for x in (-1, 0, 1)]
        if prev:
            for j in (0, 1): bm.faces.new((prev[j], prev[j + 1], row[j + 1], row[j]))
        prev = row
    me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return me
def emp(nm, par=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(nm, None); S.collection.objects.link(e); e.location = loc; e.parent = par; return e
def child(nm, me, par, loc, rot=(0, 0, 0), sc=(1, 1, 1)):
    o = bpy.data.objects.new(nm, me); S.collection.objects.link(o); o.parent = par; o.location = loc; o.rotation_euler = rot; o.scale = sc; NUE.append(o); return o
NUE = []; NR = emp("Nue"); ballA = V.mesh_obj("tmpA", V.sphere(1, 24), FA); ballB = V.mesh_obj("tmpB", V.sphere(1, 24), FB); ballW = V.mesh_obj("tmpW", V.sphere(1, 24), BONE); ballK = V.mesh_obj("tmpK", V.sphere(1, 16), HOLE)
MA, MB, MW, MK = ballA.data, ballB.data, ballW.data, ballK.data
for o in (ballA, ballB, ballW, ballK): bpy.data.objects.remove(o)
child("NB", MA, NR, (0, 0, 0), (0, 0, 0), (.19, .36, .19)); child("NC", MB, NR, (0, -.16, -.03), (0, 0, 0), (.18, .22, .19))
covert = leaf("cov", .22, .05, FB); inner = [leaf("in0", .52, .075, FA), leaf("in1", .52, .075, FB)]; outer = [leaf("ou0", .8, .07, FA), leaf("ou1", .8, .07, FB)]
for k in range(46):                                 # a shaggy chest and back
    a = rng.uniform(0, 2 * PI); y = rng.uniform(-.28, .2); r = .185 * math.sqrt(max(.1, 1 - (y / .4) ** 2)); child(f"Cv{k}", covert, NR, (math.cos(a) * r, y, math.sin(a) * r), (rng.uniform(-.1, .15), a * 0 + rng.uniform(-.2, .2), rng.uniform(-.25, .25)), (1, 1, 1)).rotation_euler.rotate_axis("Y", a - PI / 2)
for k in range(7): child(f"Tl{k}", inner[k % 2], NR, ((k - 3) * .025, .28, .02 - .01 * abs(k - 3)), (.05, 0, -(k - 3) * .16), (1, .95, 1))
NH = emp("NueHead", NR, (0, -.42, .13)); child("Hd", MA, NH, (0, .02, 0), (0, 0, 0), (.155, .16, .16)); child("Mask", MW, NH, (0, -.075, .005), (.12, 0, 0), (.128, .085, .15))
for sx in (-1, 1):
    child(f"Hole{sx}", MK, NH, (sx * .052, -.146, .03), (0, sx * .5, sx * .35), (.036, .02, .026)); child(f"Tuft{sx}", covert, NH, (sx * .09, 0, .12), (1.0, sx * .5, 0), (1, 1.1, 1))
    for g in range(3): child(f"Rf{sx}{g}", covert, NH, (sx * (.12), .02, -.05 + g * .06), (.2, sx * 1.2, sx * -.5), (1, .8, 1))
bk = cone_mesh("BeakM", .034, .003, BEAK); child("Beak", bk, NH, (0, -.145, -.015), (PI / 2 + .75, 0, 0), (1, 1, .15)).rotation_euler = (PI / 2 + .7, 0, 0)
W1, W2 = {}, {}
for sx in (-1, 1):
    W1[sx] = emp(f"W1{sx}", NR, (sx * .13, -.12, .09)); W2[sx] = emp(f"W2{sx}", W1[sx], (sx * .52, -.04, 0)); arm = cone_mesh(f"warm{sx}", .05, .035, FA); child(f"Wa{sx}", arm, W1[sx], (0, 0, 0), (0, sx * PI / 2, 0), (1, 1, .54)); child(f"Wb{sx}", arm, W2[sx], (0, 0, 0), (0, sx * PI / 2, -sx * .15), (.8, .8, .42))
    for k in range(8): child(f"In{sx}{k}", inner[k % 2], W1[sx], (sx * (.03 + k * .072), 0, -.004 * k), (0, 0, -sx * (.02 + .025 * k)), (1.05, 1, 1)); child(f"Ic{sx}{k}", covert, W1[sx], (sx * (.05 + k * .068), -.02, .02), (.05, 0, -sx * .1), (1.1, 1.15, 1))
    for k in range(9): child(f"Ou{sx}{k}", outer[k % 2], W2[sx], (sx * (.02 + k * .05), .0, -.003 * k), (0, 0, -sx * (.18 + .15 * k)), (1, 1 - .02 * abs(k - 6), 1)); child(f"Oc{sx}{k}", covert, W2[sx], (sx * (.03 + k * .045), -.01, .018), (.05, 0, -sx * (.2 + .12 * k)), (1, 1.1, 1))
    lg = cone_mesh(f"leg{sx}", .03, .018, BEAK); child(f"Lg{sx}", lg, NR, (sx * .08, .06, -.13), (PI + .5, 0, 0), (1, 1, .17))
    for k in range(3): child(f"Tal{sx}{k}", bk, NR, (sx * .08 + (k - 1) * .02, -.02, -.275), (PI + .9 - .2, (k - 1) * .4, 0), (.4, .4, .12))
HOV = Vector((hx(ZAP) + .75, .75, 2.55)); DV = E["_chest"][DIVE] + Vector((-.55, 0, .12))
def nue(t):
    """(location, yaw, pitch, roll, scale)"""
    sway = Vector((.05 * math.sin(t * .09), .04 * math.sin(t * .07), .06 * math.sin(t * .21)))
    side = Vector((HOV.x + .15, .7, 2.6))
    if t < RISE + 24: k = sm((t - RISE) / 24); return Vector((hx(RISE) + .35, .35, -.7)).lerp(HOV, k) + Vector((0, 0, .25 * math.sin(PI * k))), -PI / 2, -.9 * (1 - k) + -.2 * k, 0, lerp(.5, 1, k)
    p = HOV + sway; y = curve([(0, -PI / 2), (BIG + 30, -PI / 2), (PUNCH, -PI / 2), (PUNCH + 22, PI / 2 - 2 * PI * 0)], t); pit = -.25; ro = 0
    adv = env(t, ZAP + 4, ZAP + 26, BIG + 6, BIG + 34); p = p + Vector((-.55, 0, -.1)) * adv
    p = p + Vector((-1.3, .45, .55)) * env(t, BIG + 10, BIG + 34, PUNCH + 4, PUNCH + 30)
    if t >= PUNCH + 26:
        k = (t - PUNCH - 26) / (DIVE - PUNCH - 26); up = HOV + Vector((-.25, 0, .35)); p = p.lerp(up, sm(k * 2.2)) if k < .45 else up.lerp(DV, clamp((k - .45) / .55) ** 1.25); pit = lerp(-.25, .45, sm(k * 1.5))
    if t >= DIVE: q = E["_chest"][min(t, DIVE + 12)] + Vector((-.55, 0, .12)); p = q; pit = .25
    if t >= FLASH: k = sm((t - FLASH) / 22); p = (E["_chest"][DIVE + 12] + Vector((-.55, 0, .12))).lerp(Vector((hx(MELT) + 1.7, .1, 1.3)), k); pit = lerp(.25, -.2, k)
    if t >= MELT: k = sm((t - MELT) / 18); p = p - UP * 2.2 * k; return p, y, pit, ro, 1 - .35 * k
    return p, y, pit, ro, 1.0
NT = {}
for t in range(RISE - 2, MELT + 22):
    p, y, pit, ro, sc = nue(t); NR.location = p; NR.rotation_euler = (pit, ro, y); NR.scale = (sc,) * 3; NT[t] = p.copy()
    fz = t * .42; dv = env(t, DIVE - 12, DIVE - 6, DIVE + 10, FLASH + 10); a1 = lerp(.18 + .62 * math.sin(fz), .75, dv); a2 = lerp(.05 + .5 * math.sin(fz - .9), .15, dv)
    if t < RISE + 22: u = sm((t - RISE) / 22); a1 = lerp(1.35, a1, u); a2 = lerp(.3, a2, u)
    for sx in (-1, 1):
        W1[sx].rotation_euler = (.12 * math.cos(fz), -sx * a1, sx * -.12); W2[sx].rotation_euler = (0, -sx * a2, sx * -.1)
        for w in (W1, W2): w[sx].keyframe_insert("rotation_euler", frame=t)
    NH.rotation_euler = (-pit + .22 + .06 * math.sin(t * .13), 0, .15 * math.sin(t * .06) * (1 - dv)); NH.keyframe_insert("rotation_euler", frame=t)
    for q in ("location", "rotation_euler", "scale"): NR.keyframe_insert(q, frame=t)
for o in NUE: vis_keys(o, {0: False, RISE: True, MELT + 19: False})
pool_m = K.pbr("Pool", (.002, .002, .004), .1)
for nm, at, a, b_f in (("PoolUp", Vector((hx(RISE) + .35, .35, .005)), RISE - 14, RISE + 22), ("PoolDn", Vector((hx(MELT) + 1.7, .1, .005)), MELT - 8, MELT + 24), ("PoolH", Vector((hx(SIGN), hy(SIGN), .004)), SIGN + 2, RISE + 24)):
    o = V.mesh_obj(nm, lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=1), pool_m, smooth=False); o.location = at
    for t in range(a - 1, b_f + 2): k = max(1e-3, .95 * env(t, a, a + 12, b_f - 12, b_f)); o.scale = (k * (1 + .03 * math.sin(t)), k * .8, 1); o.keyframe_insert("scale", frame=t)
    vis_keys(o, {0: False, a: True, b_f: False})

# ---------------------------------------------------------------- lightning: jagged arcs, new shape every 2 frames
bolt_m, bolt_s = V.emit_mat("Bolt", (.62, .82, 1.0)); bolt_s.default_value = 26
def charge(t):                                      # how much light Nue gives off
    z = .16 * env(t, RISE + 10, RISE + 24, MELT, MELT + 8)
    z += .75 * env(t, ZAP - 3, ZAP, BIG - 4, BIG) * (.62 + .38 * math.sin(t * 2.6) * math.sin(t * 1.1)) + .35 * env(t, DIVE - 22, DIVE - 4, DIVE + 10, FLASH) * (.7 + .3 * math.sin(t * 2.1))
    z += 3.4 * env(t, BIG - 1, BIG + 2) * math.exp(-max(0, t - BIG - 2) / 5) + 4.6 * env(t, FLASH - 1, FLASH + 2) * math.exp(-max(0, t - FLASH - 2) / 5) + .9 * math.exp(-max(0, t - DIVE) / 4) * (t >= DIVE)
    return z
nl = bpy.data.lights.new("NueL", "POINT"); nl.color = (.6, .8, 1); nl.shadow_soft_size = .3; nlo = bpy.data.objects.new("NueL", nl); S.collection.objects.link(nlo)
for t in range(END + 1):
    q = NT.get(t, Vector((0, 0, 2))); nlo.location = q + Vector((0, -.5, .1)); nl.energy = 260 * charge(t); nlo.keyframe_insert("location", frame=t); nl.keyframe_insert("energy", frame=t)
    for g in FG: g.default_value = .12 * min(2.0, charge(t)); g.keyframe_insert("default_value", frame=t)
def half_early(idb):
    ad = idb.animation_data
    for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
        fc.keyframe_points.foreach_set("co", [v - .5 if i % 2 == 0 else v for i, v in enumerate(x for kp in fc.keyframe_points for x in kp.co)]); fc.update()
def bolt(nm, p0, p1, on, w=.012, amp=.16, n=13, seed=0):
    """p0/p1: t -> point; on: t -> bool"""
    c = bpy.data.curves.new(nm, "CURVE"); c.dimensions = "3D"; c.bevel_depth = w; c.bevel_resolution = 0; s_ = c.splines.new("POLY"); s_.points.add(n - 1); o = bpy.data.objects.new(nm, c); S.collection.objects.link(o); c.materials.append(bolt_m)
    fr = [t for t in range(END + 1) if on(t)]
    if not fr: return
    a, b = fr[0], fr[-1]; P = {i: [] for i in range(n)}
    for t in range(a, b + 1):
        r = random.Random(seed * 1000 + t // 2); A_, B_ = p0(t), p1(t); d = (B_ - A_); ln = d.length; d1 = d.cross(UP); d1 = d1.normalized() if d1.length > 1e-3 else Vector((1, 0, 0)); d2 = d.normalized().cross(d1)
        for i in range(n): u = i / (n - 1); k = math.sin(PI * u) ** .5 * amp * ln * .55 if 0 < i < n - 1 else 0; q = A_ + d * u + d1 * r.uniform(-k, k) + d2 * r.uniform(-k, k); P[i].append((q.x, q.y, max(q.z, .02), 1))
    # stepped keys on the half frame, so the shape never changes while the shutter is open
    set_keys(c, {(f"splines[0].points[{i}].co", 4): P[i] for i in P}, a); K.constant(c); half_early(c); vis_keys(o, {0: False, **{t: on(t) for t in range(1, END + 1)}})
    for i in range(n): s_.points[i].radius = 1.2 - .7 * i / n
wing = lambda sx, u=.8: (lambda t: NT[clamp(t, RISE - 2, MELT + 21)] + (Vector((0, sx * u, .12 + .25 * math.sin(t * .42)))))
pick = lambda t, s, p: random.Random(s * 77 + t // 2).random() < p
zap_on = lambda t: ZAP <= t <= BIG + 9
strike = lambda j: (lambda t: E["_chest"][t] + Vector((random.Random(j * 31 + t // 2).uniform(-.1, .45), random.Random(j * 37 + t // 2).uniform(-.45, .3), random.Random(j * 41 + t // 2).uniform(-1.3, .5))))
for j in range(4): bolt(f"Zp{j}", wing(1 if j % 2 else -1, .5 + .2 * (j % 3)), strike(j), lambda t, j=j: zap_on(t) and not ZAP + 21 <= t < ZAP + 50 and pick(t, j, .62), seed=j + 1)
gnd = lambda j: (lambda t: Vector((NT[t].x + random.Random(j * 13 + t // 4).uniform(-1.6, .9), random.Random(j * 17 + t // 4).uniform(-.9, 1.4), .02)))
for j in range(4): bolt(f"Gd{j}", wing(1 if j % 2 else -1, .9), gnd(j + 5), lambda t, j=j: (BIG - 2 <= t <= BIG + 8 or ZAP - 2 <= t <= ZAP + 6 or FLASH - 3 <= t <= FLASH + 8) and pick(t, j + 20, .75), w=.014, seed=j + 20)
for j in range(5):                                   # small arcs crawling over the wings
    sx = 1 if j % 2 else -1; bolt(f"Cr{j}", wing(sx, .25 + .1 * j), (lambda t, j=j, sx=sx: wing(sx, 1.0)(t) + Vector((random.Random(j + t // 2).uniform(-.35, .35), 0, random.Random(j * 3 + t // 2).uniform(-.25, .25)))), lambda t, j=j: RISE + 16 <= t < MELT and pick(t, j + 40, .5), w=.006, amp=.3, n=8, seed=j + 40)
for j in range(5): bolt(f"Dv{j}", (lambda t, j=j: E["_chest"][t] + Vector((-.15, 0, 0))), strike(j + 60), lambda t, j=j: DIVE <= t <= FLASH + 7 and pick(t, j + 60, .8), w=.012, amp=.35, n=9, seed=j + 60)
def flare(nm, c, at, t0, size, energy, dur=12, off=Vector((0, -.7, .2))):
    m, st = V.emit_mat(nm, c, transparent_edges=True); o = V.mesh_obj(nm, V.sphere(1, 32), m); o.location = at; ld = bpy.data.lights.new(nm + "L", "POINT"); ld.color = c; ld.shadow_soft_size = .4; lo = bpy.data.objects.new(nm + "L", ld); S.collection.objects.link(lo); lo.location = at + off
    ld.energy = 0; ld.keyframe_insert("energy", frame=0)
    for t in range(t0 - 1, t0 + dur + 3):
        k = t - t0; o.scale = ((.08 + size * sm(k / (dur * .8))) if k >= 0 else 1e-3,) * 3; st.default_value = .8 * (1 - sm(k / dur)) if k >= 0 else 0; ld.energy = energy * math.exp(-k / 3) if k >= 0 else 0
        o.keyframe_insert("scale", frame=t); st.keyframe_insert("default_value", frame=t); ld.keyframe_insert("energy", frame=t)
    ld.energy = 0; ld.keyframe_insert("energy", frame=t0 + dur + 12); vis_keys(o, {0: False, t0: True, t0 + dur: False})
SHC = (.42, .3, 1.0)                                 # his cursed energy
flare("KickF", SHC, P_KICK, KICK, .22, 110, 5); flare("PunchF", SHC, P_PUNCH, PUNCH, .25, 160, 5)
flare("DiveF", (.6, .8, 1), E["_chest"][DIVE] + Vector((-.2, 0, 0)), DIVE, .12, 260, 6); flare("LampF", (1, .75, .4), LAMP - UP * .1, FLASH + 2, .35, 160, 7)
shard = K.pbr("Shard", (.6, .6, .6), .2)
for j in range(16):
    o = boxo(f"Shd{j}", LAMP - UP * .1, (.03, .004, .02), shard, (j, j * 2, j * 3)); fly(o, FLASH + 2, (rng.uniform(-.05, .05), rng.uniform(-.05, .05), rng.uniform(-.01, .05)), (rng.uniform(-.3, .3),) * 3, .01); vis_keys(o, {0: False, FLASH + 2: True})
sprk, sps = V.emit_mat("Spark", (1, .75, .35)); sps.default_value = 14
for j in range(22):                                  # sparks as the steel gives
    o = boxo(f"Spk{j}", LKR + Vector((rng.uniform(-.08, .08), -.28, rng.uniform(.5, 1.6))), (.012, .012, .035), sprk, (j, j, 0)); t0 = TEAR + 2 + j % 14; fly(o, t0, (rng.uniform(-.05, .05), rng.uniform(-.08, -.02), rng.uniform(0, .07)), (.2, .1, 0), .01, 40); vis_keys(o, {0: False, t0: True, t0 + 14 + j % 9: False})
K.puff("LkDust", (LKR.x, LKR.y - .1, .1), RIPPED + 15, END, size=1.1, dens=.9, grow=14, fade=34)

# ---------------------------------------------------------------- camera
SHOTS = [
    (0, "open", 26, "H"), (44, "glide", 30, ""), (P1 - 18, "p1", 26, "H"), (P2 - 14, "p2", 24, "H"), (THRU0 - 2, "thru", 28, "H"), (TURN0 + 4, "turn", 30, "H"), (STOP - 6, "cm", 30, "H"),
    (GRAB - 4, "grab", 28, "H"), (KICK - 12, "kick", 23, "H"), (LINE2 + 6, "talk", 36, "H"), (SW - 28, "flip", 21, "H"), (TEAR - 6, "tear", 26, ""), (SIGN - 6, "sign", 32, "H"), (RISE - 2, "rise", 20, "H"),
    (ZAP - 4, "zap", 26, ""), (ZAP + 22, "eyes", 32, ""), (ZAP + 50, "retreat", 22, "H"), (BIG + 26, "around", 28, "H"), (BACK - 2, "behind", 28, "H"), (GRAB2 - 2, "turn2", 24, "H"),
    (DIVE - 16, "dive", 21, ""), (FLASH + 16, "melt", 23, "H"), (EYES - 14, "far", 30, ""), (EYES + 36, "relief", 34, "H"), (SHUT - 16, "shut", 50, ""), (FING - 8, "end", 30, "H")]
HEADS = {"H": lambda t: HD[t] + UP * .06}
P_ = lambda t, f, w=6: fk.pool(t, f, END, w)
hp = lambda k: [HD[k] + UP * .16, HD[k] - UP * .95]; hf = lambda k: [HD[k] + UP * .16, HT["Hips"][k] - UP * .85]
sp_pts = lambda k: [E["_head"][k] + UP * .2, E["_low"][k]]; hnds = lambda k: [E["_h0"][k], E["_h1"][k]]
np_ = lambda k: [NT[int(clamp(k, RISE, MELT + 20))] + Vector((0, 0, .55)), NT[int(clamp(k, RISE, MELT + 20))] - Vector((0, 0, .4))]
def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]; g = HD[t]; e = E["_head"][t]; f1 = SHOTS[i + 1][0] - 1 if i + 1 < len(SHOTS) else END; T = lambda k: min(k, f1)
    if kind == "open": return Vector((-2.05 + .35 * u, -1.35, 1.5)), Vector((1.2, .2, 1.42))                             # over his shoulder: it comes out of the dark
    if kind == "glide": return Vector((e.x - 1.75 + .25 * u, -1.55, 1.25)), Vector((e.x - .05, 0, 1.4))
    if kind == "p1": return fk.fit(P_(t, lambda k: hp(T(k)) + sp_pts(T(k))), lens, .35 - .25 * u, .05, dmin=2.1, mx=.86)
    if kind == "p2": return fk.fit(P_(t, lambda k: hp(T(k)) + sp_pts(T(k))), lens, -.35 + .25 * u, .0, dmin=2.2, mx=.86)
    if kind == "thru": return Vector((hx(t) + .25 - .5 * u, -2.35 + .1 * u, 1.35)), Vector((hx(t) - .1 * u, 0, 1.32))
    if kind == "turn": return g + Vector((-.75 + .3 * u, -1.75, -.02)), g + Vector((-.22, 0, -.1))
    if kind == "cm": return fk.fit(P_(t, lambda k: [HD[T(max(k, SHOTS[i][0]))] + UP * .2, HD[T(max(k, SHOTS[i][0]))] + Vector((.15, 0, -.35)), E["_head"][T(max(k, SHOTS[i][0]))] + UP * .2]), lens, .85 - .2 * u, .05, dmin=1.3, mx=.9)
    if kind == "grab": return fk.fit(P_(t, lambda k: [g + UP * .16, HD[T(k)] - UP * .6, e + UP * .16] + hnds(T(k))), lens, -.35 + .4 * u, .05, dmin=1.8, mx=.86)
    if kind == "kick": return fk.fit(P_(t, lambda k: hf(T(k)) + [E["_head"][min(T(k), KICK + 5)] + UP * .2, E["_low"][min(T(k), KICK + 5)]]), lens, .3 - .3 * u, .0, dmin=2.4, mx=.88, my=.84)
    if kind == "talk": return g + Vector((-.95 + .3 * u, -1.35 + .1 * u, -.08)), g + Vector((-.06, 0, -.1))
    if kind == "flip": return fk.fit(P_(t, lambda k: hf(T(k)) + sp_pts(T(k)) + [UP * .1 + Vector((hx(T(k)), 0, 0))]), lens, -.15 + .3 * u, .15, dmin=2.9, mx=.88)
    if kind == "tear": c = LKR + Vector((-.12, -.2, 1.2)); return c + Vector((1.25 - .55 * u, -2.7 + .1 * u, .28)), c + Vector((-.05, 0, .0))
    if kind == "sign": return g + Vector((-1.0 + .45 * u, -1.6 + .2 * u, -.18)), g + Vector((-.1, 0, -.22))
    if kind == "rise": return fk.fit(P_(t, lambda k: hf(T(k)) + np_(T(k))), lens, -.35 + .25 * u, -.3, dmin=2.8, mx=.72)
    if kind == "zap": return fk.fit(P_(t, lambda k: sp_pts(T(k)) + hnds(T(k)) + [E["_head"][T(k)] + Vector((.7, 0, .45))]), lens, -.8 + .2 * u, .05, dmin=2.3, mx=.86)
    if kind == "eyes": return e + Vector((1.0 - .25 * u, -.95 + .2 * u, -.05)), e + Vector((.02, 0, -.06))
    if kind == "retreat": return Vector((hx(t) + 1.75 - .3 * u, -2.5, 1.55)), Vector((lerp(hx(t), E["_head"][min(t, BIG)].x, .42), .15, 1.62))
    if kind == "around": return g + Vector((-.5 + .5 * u, -2.0 + .15 * u, .0)), g + Vector((.05, 0, -.22))
    if kind == "behind": c = g + Vector((.42, 0, -.12)); return c + Vector((-.65 + .45 * u, -2.1 + .15 * u, .02)), c
    if kind == "turn2": return fk.fit(P_(t, lambda k: hp(T(k)) + [E["_head"][min(T(k), PUNCH + 6)] + UP * .2, E["_low"][min(T(k), PUNCH + 6)]]), lens, .3 - .35 * u, .0, dmin=2.3, mx=.88)
    if kind == "got": return g + Vector((.95 - .3 * u, -1.3 + .1 * u, -.1)), g + Vector((.06, 0, -.1))
    if kind == "dive": return fk.fit(P_(t, lambda k: sp_pts(T(k)) + np_(T(k)), 4), lens, .3 - .25 * u, .05, dmin=3.0, mx=.84)
    if kind == "melt": return fk.fit(P_(t, lambda k: hf(T(k)) + [Vector((hx(T(k)) + 2.1, .1, .1)), Vector((hx(T(k)) + 1.9, .1, 1.8))]), lens, .1 - .15 * u, .1, dmin=3.0, mx=.86)
    if kind == "far": return Vector((hx(t) - 1.3 + .75 * u, -.62 - .1 * u, 1.72)), Vector((FAR, .3, 1.72))
    if kind == "relief": return g + Vector((1.05 - .2 * u, -.95 + .1 * u, -.04)), g + Vector((0, .02, -.1))
    if kind == "shut": return Vector((FAR - 4.2 + .5 * u, -.35, 1.75)), Vector((e.x, e.y, 1.86))
    if kind == "end": return g + Vector((1.4 - .45 * u, -.5 + .14 * u, .02)), g + Vector((-.05, .0, .02))
    return loc, look
_ov = override
def override(*a): p, q = _ov(*a); return Vector((p.x, p.y, max(p.z, .3))), q
cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
def avoid(t):
    a = [(HT["Hips"][t], .45), (HD[t], .3)]
    if SOL[t] > .1: a += [(E["_head"][t], .3), (E["_chest"][t], .4)]
    if RISE < t < MELT: a += [(NT[t], .5)]
    return a
keep = lambda i, t: [HEADS[c](t) for c in SHOTS[i][3]]
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=keep)
for q in fixes: print("autocam", q)
cam = K.camera(cam_shots, END, override=ov, shakes=[(P1, .006, 3), (P2, .008, 3), (GRAB, .03, 5), (KICK, .035, 4), (TEAR, .03, 5), (RIPPED, .03, 5), (RIPPED + 17, .03, 5), (RISE + 2, .03, 6), (ZAP, .03, 6), (BIG, .05, 7), (GRAB2, .03, 4), (PUNCH, .04, 4), (DIVE, .05, 5), (FLASH, .06, 7), (SNAP - 1, .04, 5)])

# ---------------------------------------------------------------- sound cues
os.makedirs(OUT, exist_ok=True)
json.dump(dict(end=END, p1=P1, p2=P2, thru=[THRU0, THRU1], stop=STOP, grab=GRAB, kick=KICK, sw=SW, tear=TEAR, ripped=RIPPED, sign=SIGN, rise=RISE, zap=ZAP, big=BIG, back=BACK, grab2=GRAB2, punch=PUNCH, dive=DIVE, flash=FLASH,
               melt=MELT, eyes=EYES, shut=SHUT, fing=FING, snap=SNAP, lines=[{"file": f"meg{k + 1}.wav", "frame": f} for k, f in enumerate((LINE1, LINE2, LINE3, LINE4, LINE5, LINE6))]), open(os.path.join(OUT, "beats.json"), "w"), indent=1)


def check():
    bad = []; body_ = {k: HT[k] for k in ("Head", "Spine2", "Hips")}
    def d_body(t, p): q = DBG[t]["_pts"]; return min(fk.seg_dist(p, a, b) for a, b in zip(q, q[1:]))
    for nm, h, p, far in (("jab passes through", P1, max((HT[k][P1] for k in ("LeftHand", "RightHand")), key=lambda v: v.x), .3), ("roundhouse passes through", P2, max((HT[k][P2] for k in ("LeftFoot", "RightFoot")), key=lambda v: v.x), .3), ("kick", KICK, P_KICK, .3), ("punch", PUNCH, P_PUNCH, .3)):
        m = d_body(h, p); print(f"  {nm} @{h}: {m:.2f} m from its middle, solid {SOL[h]:.2f}")
        if m > far: bad.append(f"{nm} misses ({m:.2f})")
    for h in (GRAB + 3, GRAB + 16, KICK - 4, GRAB2 + 2):
        for k in ("_h0", "_h1"):
            m = min((E[k][h] - HT[a][h]).length for a in ("LeftArm", "RightArm", "LeftForeArm", "RightForeArm")); print(f"  hold {k} @{h}: {m:.2f} m from his arm")
            if m > .3: bad.append(f"hold {k} @{h} is off ({m:.2f})")
    gap = min((DBG[t][f"_t{i}{j}"] - HD[t] - UP * .08).length for t in range(STOP, GRAB - 8) for i in (0, 1) for j in range(5)); print(f"  14 cm hold: closest fingertip to the middle of his head {gap:.2f} m")
    if gap < .12: bad.append("fingers inside his head at the stop")
    gap = min((DBG[t][f"_t{i}{j}"] - HD[t] - UP * .1).length for t in range(FING, SNAP - 5) for i in (0, 1) for j in range(5)); print(f"  ending: closest fingertip {gap:.2f} m")
    if gap < .13: bad.append("fingers inside his head at the end")
    m = (E["_h0"][TEAR + 2] - LKR - UP * 1.32).length; print(f"  hands on the locker: {m:.2f} m")
    if m > .5: bad.append("locker missed")
    m = (NT[DIVE] - E["_chest"][DIVE]).length; print(f"  Nue at the hit: {m:.2f} m")
    vis = {k: {t: v for t, v in E[k].items()} for k in ("_head", "_h0", "_h1")}
    for k, tr in vis.items():
        for t in range(1, END + 1):
            if SOL[t] > .08 and SOL[t - 1] > .08 and (tr[t] - tr[t - 1]).length > .33: bad.append(f"280 {k} jumps {(tr[t] - tr[t - 1]).length:.2f} @{t}")
    bad += fk.teleports({"Megumi": HT["Hips"]}, END); bad += fk.teleports({"Nue": NT}, MELT + 20, maxd=.7, start={"Nue": RISE - 1})
    grounded = [t for t in range(END + 1) if not SW - 40 <= t <= SW + 42]; bad += fk.feet("Megumi", HT["LeftFoot"], HT["RightFoot"], grounded)
    solidf = [t for t in range(END + 1) if SOL[t] > .1 and not THRU0 - 3 <= t <= THRU1 + 2]
    bad += fk.overlap(body_, {k: E[k] for k in ("_head", "_chest", "_low")}, solidf, r=.3)
    lk = {t: LKR + UP * .9 for t in range(END + 1)}; bad += fk.overlap({k: HT[k] for k in ("Head", "Hips", "LeftFoot", "RightFoot")}, {"locker": lk}, range(RIPPED), r=.38, what="in the locker")
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], HEADS, SNAP); bad += fk.camera_inside(S, cam, avoid, END)
    trk = {k: HT[k] for k in TRACK}; trk.update({k: {t: v for t, v in E[k].items() if SOL[t] > .1} for k in ("_head", "_h0", "_h1")}); trk["nue"] = NT
    bad += fk.still(S, cam, trk, END); fk.report(bad)


if MODE == "check": check()
else: K.render(MODE, OUT, "m280", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

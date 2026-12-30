"""Gojo vs SCP-3008 "A Perfectly Normal, Regular Old IKEA" (vertical Short, ~34 s). The fight is built on the article's rules:
  - the store is a pocket space of at least 10 km2, maybe infinite: rows and rows, no back wall ever found
  - the staff (SCP-3008-2): yellow shirt, blue trousers, no face, bodily proportions exaggerated and inconsistent (too tall, too short)
  - lights on: passive, they ignore everybody. Lights off: they attack ("The store is now closed, please exit the building")
  - they go down as easily as a person, but the dead ones attract more of them
  - the exits do not keep a fixed position
Beats: the staff walk past him -> the lights go out bank by bank, every blank head turns -> they rush him, every hand stops on
Infinity -> Infinity pushes out, a roundhouse for the tall one, a straight for the next, the short one is punted -> the fallen call a
horde out of the endless aisle -> Blue PULLS them all in -> Hollow Purple erases them and a tunnel through row after row: there is no
back wall -> an exit! He turns to it, the lights blink, it moved -> dark again, and now they stand in the whole aisle behind him.

The staff are the CC0 mannequin with stretched bones, driven by clips. Their legs run on distance covered (no sliding) and every
strike distance is measured from the clip, not typed.

  ~/blendervenv/bin/python gojo_vs_3008.py -- check|preview|motion|final OUT MODELS [frames | a-b]
"""
import bpy, bmesh, sys, os, math, json, random
import numpy as np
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
BLUE, RED, PURPLE = (0.12, 0.38, 1.0), (1.0, 0.07, 0.04), (0.55, 0.10, 1.0)
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
rng = random.Random(3008)
UP = Vector((0, 0, 1))
import time; _T0 = time.time()
def tick(m): print(f"[{time.time() - _T0:.0f} s] {m}", flush=True)

# ---------------------------------------------------------------- timing (30 fps)
LINE1 = 40                      # "This store never ends? Neither do I."
OFF = 198                       # the lights go out, bank by bank
STAFF1 = 224                    # "The store is now closed. Please exit the building."
TURN = 238                      # every head turns
RUSH = 262
HITS = [(290, 0), (300, 1), (309, 2), (318, 3), (328, 4), (337, 1), (346, 5), (354, 2), (362, 0), (369, 6)]      # (frame a hand stops on Infinity, who)
LINE2 = 326                     # "Relax. I'm just browsing."
PULSE = 382                     # Infinity pushes out
KICK, PUNCH, PUNT = 416, 450, 486
LINE3 = 500                     # "Clean-up on aisle three."
HORDE = 536                     # they come out of the aisle
B_CH, B_GO, B_ON = 574, 598, 606
LINE4 = 572                     # "Everyone, come closer."
P_CH, LINE5, P_GO = 650, 652, 704
TUNNEL = 718
TT = 772                        # he turns to the aisle: a door
LINE6 = 786                     # "Oh. There's the exit."
BLINK0, BLINK1 = 836, 846       # the lights blink: the door is gone
OFF2 = 884                      # and out again
TB = 892                        # he turns round to us
STAFF2 = 900                    # all of them: "The store is now closed..."
BLIPS = [928, 954]              # the dark blinks, and every time they stand closer
LINE7 = 948                     # "Okay. This might take a while."
END = 1020
S.render.fps = 30; S.frame_start, S.frame_end = 0, END
INF_R = 0.66
night = lambda t: max(sm((t - OFF - 18) / 6) * (1 - sm((t - P_GO - 34) / 26)), sm((t - OFF2) / 4))

# ---------------------------------------------------------------- Gojo
G = K.Hero(os.path.join(MODELS, "gojo", "gojo.fbx"), 1.9, "Gojo")
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot", "LeftArm", "RightArm"]
if "mixamorig:LeftHandMiddle2" in G.bname: TRACK += ["LeftHandMiddle2", "RightHandMiddle2"]
SEQ = M.Seq(A, G.src, base="Idle_Loop")
def play_hit(key, hit, **kw):
    nm, _, st = key.partition("@")
    SEQ.play(key, hit - round(M.contact(nm, st or None)), mirror=False, **kw); return SEQ.items[-1]
play_hit("mc_roundhouse_r@anime", KICK, blend_in=9, blend_out=10)
play_hit("mc_straight_r@anime", PUNCH, blend_in=8, blend_out=12)
play_hit("mc_front_kick_r@anime", PUNT, blend_in=9, blend_out=14)
def cast(ch, go, stop):         # charge in the hand, throw, hold, let go
    return [(L.clip(A["Spell_Simple_Enter"], ch), lambda t: env(t, ch - 2, ch + 4, ch + 11, ch + 13)),
            (L.clip(A["Spell_Simple_Idle_Loop"], ch + 12, loop=True), lambda t: env(t, ch + 10, ch + 13, go - 3, go)),
            (L.clip(A["Spell_Simple_Shoot"], go - 3), lambda t: env(t, go - 3, go, go + 14, stop))]
WIN = 38
HB = SEQ.layers + [(L.clip(A["Walk_Loop"], 0, loop=True), lambda t: 1 - sm((t - WIN + 6) / 10))] + cast(B_CH, B_GO, P_CH) + cast(P_CH + 4, P_GO, P_GO + 46)
FACE_R = PI / 2
def g_yaw(t): return FACE_R + (PI / 2 - .12) * sm((t - TT) / 16) - (PI - .12) * sm((t - TB) / 20)
SHIFT = (Matrix.Rotation(FACE_R, 3, "Z") @ (SEQ.carry(HORDE) - SEQ.carry(60)))
def g_path(t):                   # the ground his moves cover runs along +X; turning later must not swing him round it. At the cut to the horde he is back in front of the aisle
    off = Matrix.Rotation(FACE_R, 3, "Z") @ SEQ.carry(t) - (SHIFT if t >= HORDE else Vector()); return -1.5 * (1 - clamp(t / WIN)) + off.x, off.y, 0, g_yaw(t)
G.drive(HB, g_path, END, track=TRACK, cuts=(HORDE,))
GT = G.track; GH = GT["Head"]
HANDK = "LeftHandMiddle2" if "LeftHandMiddle2" in GT else "LeftHand"
fwd = lambda t: Vector((math.sin(g_yaw(t)), -math.cos(g_yaw(t)), 0))
HAND = {t: GT[HANDK][t] + fwd(t) * .13 + UP * .02 for t in range(END + 1)}
CEN = lambda t: Vector((GT["Hips"][t].x, GT["Hips"][t].y, 0))
LIMBS = ("LeftHand", "RightHand", "LeftFoot", "RightFoot")
limb_at = lambda h: max(LIMBS, key=lambda k: GT[k][h].x)
P_KICK, P_PUNCH, P_PUNT = (GT[limb_at(h)][h].copy() for h in (KICK, PUNCH, PUNT))
for nm, h, p in (("kick", KICK, P_KICK), ("punch", PUNCH, P_PUNCH), ("punt", PUNT, P_PUNT)): print("STRIKE", nm, limb_at(h), [round(v, 2) for v in p], "head", [round(v, 2) for v in GH[h]])
AX = CEN(60).x + .45; print("aisle", round(AX, 2), "x at 60, 330, punt, horde, end:", [round(CEN(t).x, 2) for t in (60, 330, PUNT, HORDE + 10, END)])
#             # the endless aisle runs away behind where he ends up

tick("gojo")
# ---------------------------------------------------------------- mesh / key helpers
cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
def boxo(nm, loc, sc, mat, rot=(0, 0, 0)):
    o = V.mesh_obj(nm, cube, mat, smooth=False); o.location = loc; o.scale = sc; o.rotation_euler = rot; return o
def text(body, loc, size, mat, rot=(PI / 2, 0, 0)):
    cu = bpy.data.curves.new(body, "FONT"); cu.body = body; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    try: cu.font = bpy.data.fonts.load(K.FONT, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new(body, cu); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.data.materials.append(mat); return o
def set_keys(obj, tracks, f0):
    """fast keying: tracks {(data_path, n): [values per frame]}"""
    ad = obj.animation_data
    for (path, n), vals in tracks.items(): obj.keyframe_insert(path, frame=f0)
    ad = obj.animation_data; cb = ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    for (path, n), vals in tracks.items():
        for j in range(n):
            fc = next(c for c in cb.fcurves if c.data_path == path and c.array_index == j)
            fc.keyframe_points.clear(); kp = fc.keyframe_points; kp.add(len(vals))
            co = [0.0] * (2 * len(vals)); co[0::2] = range(f0, f0 + len(vals)); co[1::2] = [float(v[j]) if n > 1 else float(v) for v in vals]
            kp.foreach_set("co", co); kp.foreach_set("interpolation", [1] * len(vals)); fc.update()
def vis_keys(o, vis):
    last = None
    for t in sorted(vis):
        if vis[t] != last: o.hide_render = not vis[t]; o.hide_viewport = not vis[t]; o.keyframe_insert("hide_render", frame=t); o.keyframe_insert("hide_viewport", frame=t); last = vis[t]
def flash_vis(o, a, b): vis_keys(o, {0: False, a: True, b: False})
def key_lerp(ks, t):
    if t <= ks[0][0]: return ks[0][1]
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t <= b: return lerp(x, y, sm((t - a) / max(1, b - a)))
    return ks[-1][1]

# ---------------------------------------------------------------- the store: racks on a 3.8 m grid, a clearing (the cross aisle) in the middle
PITCH, RW, BAY, RH = 3.8, 1.15, 2.7, 6.2
Y0 = 2.5                         # the racks behind him start here
XR = AX + 1.5 * PITCH + 3.4      # the first row that closes the clearing on the right (Purple goes through it)
XL = AX - 1.5 * PITCH - 4.2
BEAM_Z, BEAM_R = 1.62, 1.32
up_m = K.pbr("RackBlue", (.012, .045, .22), .45); beam_m = K.pbr("RackOrange", (.75, .16, .015), .5); ply = K.pbr("Ply", (.30, .21, .12), .8)
CARD = [K.pbr(f"Card{i}", c, .85) for i, c in enumerate(((.36, .22, .11), (.44, .29, .15), (.28, .165, .08), (.62, .58, .5), (.62, .40, .03), (.05, .12, .30)))]
TAPE = K.pbr("Tape", (.55, .5, .4), .5)
def rack_mesh(nm, seed, hole=False):
    r = random.Random(seed); bm = bmesh.new(); mats = [up_m, beam_m, ply] + CARD + [TAPE]
    def bx(c, s, mi):
        n0 = len(bm.faces); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*s, 1))); bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]: f.material_index = mi
    for sx in (-1, 1):
        bx((sx * RW / 2, -BAY / 2, RH / 2), (.09, .09, RH), 0)
        for z in (1.5, 3.0, 4.5): bx((sx * RW / 2, 0, z), (.05, BAY - .1, .13), 1)
    for z in range(6): bx((0, -BAY / 2, .5 + z), (RW - .09, .04, .05), 0)
    for li, z in enumerate((.12, 1.57, 3.07, 4.57)):
        bx((0, 0, z - .03), (RW - .06, BAY - .1, .05), 2)
        for side in (-1, 1):                                 # two rows of boxes, back to back, stacked
            y = -BAY / 2 + .1
            while y < BAY / 2 - .35:
                w = r.uniform(.34, .8); w = min(w, BAY / 2 - .06 - y); h = 0; mi = 3 + r.choices(range(6), (5, 5, 4, 2, 1, 1))[0]; hb = r.uniform(.22, .5); n = r.randint(1, 3) if r.random() > .08 else 0; dp = r.uniform(.40, .52)
                for k in range(n):
                    if h + hb > 1.28: break
                    j = r.uniform(-.02, .02); bx((side * (RW / 2 - dp / 2 - .02 + j), y + w / 2, z + h + hb / 2), (dp, w - .03, hb - .01), mi);
                    if mi < 6: bx((side * (RW / 2 - .02 + j + .0015), y + w / 2, z + h + hb / 2), (.004, .06, hb - .02), 9)
                    h += hb
                y += w + r.uniform(.0, .05)
    me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if hole:
        o = bpy.data.objects.new("tmp", me); S.collection.objects.link(o)
        c = V.mesh_obj("cut", lambda b_: bmesh.ops.create_cone(b_, cap_ends=True, segments=40, radius1=BEAM_R, radius2=BEAM_R, depth=4), ply, smooth=False); c.rotation_euler = (0, PI / 2, 0); c.location = (0, 0, BEAM_Z)
        md = o.modifiers.new("b", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c; md.solver = "EXACT"; md.use_self = True
        bpy.context.view_layer.update(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me2.name = nm + "_h"
        bpy.data.objects.remove(o); bpy.data.objects.remove(c); return me, me2
    return me
RACKS = [rack_mesh(f"Rack{i}", 100 + i) for i in range(6)]
HOLED = [rack_mesh(f"RackH{i}", 200 + i, True) for i in range(3)]
def rack(me, x, y, flip=False):
    o = bpy.data.objects.new("R", me); S.collection.objects.link(o); o.location = (x, y, 0); o.rotation_euler = (0, 0, PI if flip else 0); return o
cols = [AX + (k + .5) * PITCH for k in range(-9, 14)]
for i, x in enumerate(cols):
    side = x > XR - .5 or x < XL + .5
    for j in range(-6, 27):
        y = Y0 + (j + .5) * BAY
        if j > 13 and abs(x - AX) > PITCH: continue          # only the middle aisle is seen that deep
        if not side and -4 <= j < 0: continue                # the clearing
        if side and x > XR - .5 and y <= 0 < y + BAY or side and x > XR - .5 and abs(y) < BAY * .5: continue
        rack(rng.choice(RACKS), x, y, rng.random() < .5)
GY = GT["Hips"][P_GO].y
RIGHT = [x for x in cols if x > XR - .5] + [cols[-1] + PITCH * k for k in range(1, 9)]
XR = RIGHT[0]
PV = 2.6                         # the purple orb's speed, m a frame
BP = Vector((min(CEN(B_ON).x + 3.0, XR - 1.7), .55, 1.75))      # where Blue opens
HOLES = []
for k, x in enumerate(RIGHT):
    y = 0.0; a, h = HOLED[k % 3]; t_ = P_GO + 6 + max(0, (x - BP.x)) / PV; o1, o2 = rack(a, x, y), rack(h, x, y); t_ = round(t_)
    vis_keys(o1, {0: True, t_: False}); vis_keys(o2, {0: False, t_: True}); HOLES.append((x, t_))
    for s_ in (-1, 1):
        if k > 6: rack(RACKS[(k + s_) % 6], x, s_ * BAY); rack(RACKS[(k + 2 * s_) % 6], x, s_ * 2 * BAY)
# the glowing cut edges
RIM, RIMS = V.emit_mat("Rim", (.62, .16, 1.0));
for x, t_ in HOLES:
    for sx in (-1, 1):
        bm_ = lambda bm: None; me = bpy.data.meshes.new("Rim"); bm = bmesh.new(); vs = []
        for i in range(48): a_ = 2 * PI * i / 48; vs.append([bm.verts.new((0, r_ * math.cos(a_), r_ * math.sin(a_))) for r_ in (BEAM_R - .012, BEAM_R + .022)])
        for i in range(48): p, q = vs[i], vs[(i + 1) % 48]; f = bm.faces.new((p[0], p[1], q[1], q[0]))
        for f in [f for f in bm.faces if f.calc_center_median().z + BEAM_Z < .05]: bm.faces.remove(f)
        bm.to_mesh(me); bm.free(); me.materials.append(RIM); o = bpy.data.objects.new("Rim", me); S.collection.objects.link(o); o.location = (x + sx * (RW / 2 + .012), 0, BEAM_Z); vis_keys(o, {0: False, t_: True})
for t in range(P_GO, END + 1, 2): RIMS.default_value = 9 * math.exp(-max(0, t - P_GO - 14) / 38); RIMS.keyframe_insert("default_value", frame=t)

floor_m = K.pbr("Floor", (.30, .305, .31), .28); nt = floor_m.node_tree; b = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0
for k_, v_ in (("Color1", (.31, .315, .32, 1)), ("Color2", (.255, .26, .27, 1)), ("Mortar", (.12, .12, .125, 1)), ("Scale", 1.0), ("Brick Width", .9), ("Row Height", .9), ("Mortar Size", .006)): br.inputs[k_].default_value = v_
nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
V.mesh_obj("Floor", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=140), floor_m, smooth=False)
boxo("Ceil", (AX + 10, 30, 8.6), (160, 160, .1), K.pbr("Ceil", (.02, .022, .026), .9))
truss = K.pbr("Truss", (.05, .055, .065), .7)
for j in range(-3, 24): boxo(f"Truss{j}", (AX, Y0 - 2 + j * 3.6, 8.1), (60, .12, .3), truss)
arrow_m = K.pbr("Arrow", (.75, .5, .02), .6)                 # the walking arrows on the floor
def arrow(x, y, rot):
    def b_(bm):
        for poly in (((-.5, -.09), (.12, -.09), (.12, .09), (-.5, .09)), ((.12, -.26), (.5, 0), (.12, .26))): bm.faces.new([bm.verts.new((*p, 0)) for p in poly])
    o = V.mesh_obj("Arrow", b_, arrow_m, smooth=False); o.location = (x, y, .004); o.rotation_euler = (0, 0, rot)
for x in (-3.4, .2, 3.8): arrow(AX + x, -1.05, 0)
for j in range(12): arrow(AX, 4.2 + j * 4.5, PI / 2)
sgn = K.pbr("SignB", (.015, .055, .28), .5); sgy = K.pbr("SignY", (.9, .62, .03), .5)
for k, y in enumerate((3.4, 12, 22, 34, 48, 64)):
    boxo(f"Sg{k}", (AX, y, 5.0), (2.0, .06, .62), sgn); text("AISLE 628", (AX, y - .04, 5.0), .36, sgy)
    for sx in (-1, 1): boxo(f"SgR{k}{sx}", (AX + sx * .85, y, 6.8), (.015, .015, 3), truss)

# ---- lamps in banks; each bank dies on its own frame, the farthest first
LM = bpy.data.materials.new("Lamp"); nt = LM.node_tree
for n in list(nt.nodes):
    if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
em = nt.nodes.new("ShaderNodeEmission"); oi = nt.nodes.new("ShaderNodeObjectInfo"); em.inputs["Strength"].default_value = 5
nt.links.new(oi.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); LM.cycles.emission_sampling = "NONE"
lamp_me = bpy.data.meshes.new("LampM"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((.28, 1.9, .05, 1))); bm.to_mesh(lamp_me); bm.free(); lamp_me.materials.append(LM)
def flick(t, k): return 1.0 if math.sin(t * 2.6 + k * 1.7) > -.2 else .12
def lamp_on(t, bank):            # bank 0 = right above him, 12 = far away
    a = OFF + 18 - min(bank, 12) * 1.5; on = 1 - sm((t - a) / 2); b_ = P_GO + 34 + min(bank, 12) * 2
    if t > P_GO: on = sm((t - b_) / 3) * (flick(t, bank) if t < b_ + 14 else 1)
    if t >= BLINK0 - 2: on *= 0 if BLINK0 <= t < BLINK1 else flick(t, bank) if BLINK1 <= t < BLINK1 + 9 or t < BLINK0 else 1
    if t >= OFF2 - 10: on *= (1 - sm((t - OFF2 + min(bank, 8)) / 2))
    return on
for x in [AX + k * PITCH for k in range(-4, 8)]:
    for j in range(-3, 22):
        y = Y0 + j * 4.0 - .6
        if j > 9 and abs(x - AX) > 1: continue
        o = bpy.data.objects.new("Lamp", lamp_me); S.collection.objects.link(o); o.location = (x, y, 7.6); bank = int(math.hypot(x - AX, y) / 4.2)
        last = None; vals = [lamp_on(t, bank) for t in range(END + 1)]
        for t, v in enumerate(vals):
            if t == 0 or t == END or v != last or (t < END and vals[t + 1] != v): o.color = (v * 1.0, v * .97, v * .9, 1); o.keyframe_insert("color", frame=t)
            last = v
wd = bpy.data.worlds.new("W"); S.world = wd; bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, .97, .92, 1)
DAY, NIGHT = [], []
def area(nm, loc, rot, e, c, size, lst):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c; o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(v) for v in rot]; lst.append((ld, e))
warm = (1, .95, .86)
area("Key", (AX - 3.2, -4.6, 5.2), (45, 0, -34), 520, warm, 3, DAY); area("Top", (AX, .5, 7.3), (0, 0, 0), 620, warm, 5, DAY); area("FillR", (AX + 5, -5, 3), (68, 0, 42), 220, warm, 4, DAY); area("Rim", (AX, 4.6, 6.2), (-48, 0, 180), 420, (.9, .95, 1), 4, DAY)
for k in range(6): area(f"Aisle{k}", (AX, 9 + k * 9, 7.2), (0, 0, 0), 520, warm, 4, DAY)
area("RightR", (XR + 1.9, 0, 7.0), (0, 0, 0), 380, warm, 4, DAY); area("RightR2", (XR + 1.9 + PITCH * 2, 0, 7.0), (0, 0, 0), 450, warm, 5, DAY); area("RightR3", (XR + 1.9 + PITCH * 5, 0, 7.0), (0, 0, 0), 550, warm, 6, DAY)
cold = (.35, .5, 1.0)
area("NKey", (AX - 3.4, -4.4, 4.6), (50, 0, -36), 190, (.62, .74, 1), 2.5, NIGHT); area("NRimL", (AX - 3.0, 3.4, 5.4), (-52, 0, 215), 330, cold, 2.5, NIGHT); area("NRimR", (AX + 4.0, 3.2, 5.4), (-52, 0, 140), 330, cold, 2.5, NIGHT)
area("NFill", (AX + 4.8, -4.8, 2.2), (72, 0, 42), 80, (.55, .68, 1), 4, NIGHT)
for k in range(3): area(f"NAisle{k}", (AX, 10 + k * 9, 7), (0, 0, 0), 130, cold, 3, NIGHT)
def day(t):
    on = lamp_on(t, 1); return on
for t in range(END + 1):
    d = day(t); n = max(night(t), .8 * (1 - d) if t > P_GO else 0); n *= 1 - .35 * env(t, P_CH + 10, P_GO - 6, P_GO, P_GO + 6)
    if t > OFF2: n *= .9
    if any(b_ - 1 <= t <= b_ + 2 for b_ in BLIPS): n = .02
    if TT <= t < OFF2: n = 0 if d > .5 else .25
    for ld, e in DAY: ld.energy = e * d; ld.keyframe_insert("energy", frame=t)
    for ld, e in NIGHT: ld.energy = 1.7 * e * n; ld.keyframe_insert("energy", frame=t)
    bg.inputs[1].default_value = .11 * d + .010 * (1 - d); bg.inputs[1].keyframe_insert("default_value", frame=t)

# ---- the exit
DY = 9.3
EXW, EXWS = V.emit_mat("DoorLight", (1.0, .98, .92)); EXWS.default_value = 5; EXG = K.pbr("ExitG", (.0, .16, .05), .5); wbl = K.pbr("WallB", (.012, .05, .26), .7); EXT, EXTS = V.emit_mat("ExitT", (.75, 1, .8)); EXTS.default_value = 3
door = [boxo("DwL", (AX - 1.0, DY, 2.2), (.9, .2, 4.4), wbl), boxo("DwR", (AX + 1.0, DY, 2.2), (.9, .2, 4.4), wbl), boxo("DwT", (AX, DY, 3.4), (1.1, .2, 2.0), wbl), boxo("Dw", (AX, DY + .06, 1.2), (1.1, .04, 2.4), EXW),
        boxo("ExS", (AX, DY - .14, 2.95), (1.25, .08, .46), EXG), text("EXIT", (AX, DY - .19, 2.95), .36, EXT)]
dl = bpy.data.lights.new("DoorL", "AREA"); dl.size = 1.2; dl.color = (1, .97, .9); dl.energy = 160; dlo = bpy.data.objects.new("DoorL", dl); S.collection.objects.link(dlo); dlo.location = (AX, DY - .3, 1.4); dlo.rotation_euler = (PI / 2, 0, PI); door.append(dlo)
for o in door: vis_keys(o, {0: False, P_GO + 40: True, BLINK0: False})

tick("store")
# ---------------------------------------------------------------- the staff
SHIRT, TROU, SKIN, SHOE = (.82, .50, .012), (.012, .04, .20), (.56, .39, .29), (.012, .012, .014)
STM = K.pbr("Staff", (1, 1, 1), .72); nt = STM.node_tree; b = nt.nodes["Principled BSDF"]; at_ = nt.nodes.new("ShaderNodeAttribute"); at_.attribute_name = "coat"; nt.links.new(at_.outputs["Color"], b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = .25
BADGE = K.pbr("Badge", (.85, .85, .85), .4); BLUEB = K.pbr("BadgeB", (.01, .04, .25), .4)
KIND = {  # overall scale, then bone stretches (along the bone, across it); nothing inherits scale, so no shear
    "tall": (1.24, {"neck_01": (1.9, .85), "Head": (1.12, .86), "upperarm": (1.36, .84), "lowerarm": (1.42, .82), "hand": (1.25, 1.1), "spine": (1.06, .86)}),
    "short": (.70, {"neck_01": (.55, 1.15), "Head": (1.5, 1.45), "upperarm": (1.3, 1.2), "lowerarm": (1.45, 1.15), "hand": (1.6, 1.6), "spine": (1.0, 1.22), "pelvis": (1.0, 1.18), "thigh": (1.0, 1.2), "calf": (1.0, 1.15)}),
    "mid": (1.0, {"neck_01": (1.35, .9), "Head": (1.2, .95), "upperarm": (1.12, .92), "lowerarm": (1.22, .9), "hand": (1.15, 1.05)}),
    "wide": (.96, {"neck_01": (.6, 1.3), "Head": (.95, .9), "upperarm": (1.25, 1.35), "lowerarm": (1.3, 1.25), "hand": (1.45, 1.45), "spine": (1.0, 1.32), "clavicle": (1.25, 1.2)}),
}
def dress(ob):
    """one smooth skin over the mannequin's separate shells (voxel remesh, hands kept as they are), weights copied from the nearest points, colours from the weights"""
    from mathutils.kdtree import KDTree
    me = ob.data; gn = {g.index: g.name for g in ob.vertex_groups}; HN = ("hand", "thumb", "index", "middle", "ring", "pinky"); W = [{g.group: g.weight for g in v.groups} for v in me.vertices]
    ishand = [bool(w) and gn[max(w, key=w.get)].startswith(HN) for w in W]; kd = KDTree(len(me.vertices))
    for v in me.vertices: kd.insert(v.co, v.index)
    kd.balance(); hb = bmesh.new(); hb.from_mesh(me); hb.verts.ensure_lookup_table(); bb = hb.copy(); bb.verts.ensure_lookup_table()
    bmesh.ops.delete(hb, geom=[f for f in hb.faces if not all(ishand[v.index] for v in f.verts)], context="FACES"); bmesh.ops.delete(bb, geom=[f for f in bb.faces if all(ishand[v.index] for v in f.verts)], context="FACES")
    tm = bpy.data.meshes.new("body"); bb.to_mesh(tm); bb.free(); to = bpy.data.objects.new("tmpb", tm); S.collection.objects.link(to)
    sd = to.modifiers.new("s", "SOLIDIFY"); sd.thickness = .012; sd.offset = -1; md = to.modifiers.new("r", "REMESH"); md.mode = "VOXEL"; md.voxel_size = .0135; md.use_smooth_shade = True; sm_ = to.modifiers.new("m", "SMOOTH"); sm_.factor = .5; sm_.iterations = 9
    bpy.context.view_layer.update(); bm = bmesh.new(); bm.from_mesh(bpy.data.meshes.new_from_object(to.evaluated_get(bpy.context.evaluated_depsgraph_get()))); bpy.data.objects.remove(to)
    seen = set(); isl = []                               # the outer skin only: drop inner shells and crumbs
    for v in bm.verts:
        if v in seen: continue
        st_ = [v]; seen.add(v); c = []
        while st_:
            x = st_.pop(); c.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st_.append(y)
        isl.append(c)
    isl.sort(key=len, reverse=True); print("  skin islands", [len(c) for c in isl[:6]]); bmesh.ops.delete(bm, geom=[v for c in isl if len(c) < 400 for v in c], context="VERTS")
    tmp = bpy.data.meshes.new("h"); hb.to_mesh(tmp); hb.free(); bm.from_mesh(tmp); nm = bpy.data.meshes.new("StaffSkin"); bm.to_mesh(nm); bm.free(); ob.data = nm; ob.vertex_groups.clear(); [ob.vertex_groups.new(name=gn[g]) for g in sorted(gn)]; att = nm.attributes.new("coat", "FLOAT_COLOR", "POINT"); adj = {}
    for v in nm.vertices:
        w = {}
        for co, j, d in kd.find_n(v.co, 6):
            for g, x in W[j].items(): w[g] = w.get(g, 0) + x / (d + .004)
        tot = sum(w.values()) or 1; c_ = {}
        for g, x in w.items():
            if x / tot > .01: ob.vertex_groups[g].add([v.index], x / tot, "REPLACE")
            n = gn[g]; ax = abs(v.co.x); c = SHIRT if n.startswith(("spine", "clavicle")) else TROU if n.startswith(("pelvis", "thigh", "calf")) else SHOE if n.startswith(("foot", "ball")) else SHIRT if n.startswith("upperarm") and ax < .36 else SKIN
            if c in (SHIRT, TROU) and ax < .3 and v.co.z > .7: c = SHIRT if v.co.z > .985 else TROU      # a straight hem
            c_[c] = c_.get(c, 0) + x
        att.data[v.index].color = (*(max(c_, key=c_.get) if c_ else SKIN), 1)
    nm.materials.append(STM)
    for p in nm.polygons: p.material_index = 0; p.use_smooth = True
BASE_ME = None
class Staff:
    """A stretched mannequin. loco: walk or run clips played by distance covered. pos(t) -> Vector; yaw(t)."""
    def __init__(self, name, kind):
        global BASE_ME
        self.name, self.kind = name, kind; self.s, st = KIND[kind]; self.rig = K.mannequin(name); ob = [o for o in self.rig.children if o.type == "MESH"][0]; self.ob = ob
        if BASE_ME is None: dress(ob); BASE_ME = ob.data
        else:
            ob.data = BASE_ME
        self.rig.scale = (self.s,) * 3; self.st = {}
        for b_ in self.rig.data.bones: b_.inherit_scale = "NONE"
        for pb in self.rig.pose.bones:
            for k_, (ln, wd_) in st.items():
                if pb.name.startswith(k_): self.st[pb.name] = (wd_, ln, wd_)
            if "hand" in st and pb.name.startswith(("thumb", "index", "middle", "ring", "pinky")): self.st[pb.name] = (st["hand"][1],) * 3
            pb.scale = self.st.get(pb.name, (1, 1, 1))
        bpy.context.view_layer.update()
        q = self.rig.pose.bones["spine_03"]; c = self.rig.matrix_world @ q.head
        for nm, m_, sz, dy in (("bd", BADGE, (.09, .008, .05), 0), ("bb", BLUEB, (.09, .009, .016), -.0008)):
            o = boxo(name + nm, (c.x + .075 * self.s, c.y - .165 * self.s * st.get("spine", (1, 1))[1] + dy, c.z + .10 * self.s + (.017 * self.s if nm == "bb" else 0)), [v * self.s for v in sz], m_); bpy.context.view_layer.update(); K.attach(o, self.rig, "spine_03")
        self.over = []; self.loco = "Walk_Loop"; self.runs = None; self.idle = "Idle_Loop"; self.air = lambda t: False; self.mat = None; self.phase = rng.random()
    def pose_now(self, act, f, bone):
        """where a bone is, seen from the feet, at frame f of a clip (rig at the origin, facing -Y)"""
        L.apply(self.rig, L.sample(A[act], f))
        for pb in self.rig.pose.bones: pb.scale = self.st.get(pb.name, (1, 1, 1))
        self.rig.location = (0, 0, 0); self.rig.rotation_euler = (0, 0, 0); bpy.context.view_layer.update(); return self.rig.matrix_world @ self.rig.pose.bones[bone].head
    def strike(self, act):
        """(frame, hand, forward reach, side, height) of the clip's strike: the hand furthest out in front"""
        f0, f1 = map(int, A[act].frame_range); best = None
        for f in range(f0, f1 + 1):
            for h in ("middle_03_r", "middle_03_l"):
                p = self.pose_now(act, f, h)
                if best is None or -p.y > best[2]: best = (f - f0, h, -p.y, p.x, p.z)
        return best
    def bake(self, active=(0, END)):
        cum = [0.0]
        for t in range(1, END + 1): cum.append(cum[-1] + (self.pos(t) - self.pos(t - 1)).to_2d().length if not self.air(t) else cum[-1])
        def loco(name):
            act = A[name]; f0, f1 = act.frame_range; n = f1 - f0; sp = stride(name) * self.s
            return lambda t: L.sample(act, f0 + ((cum[t] / sp + self.phase) % 1) * n)
        vel = lambda t: (cum[min(END, t + 2)] - cum[max(0, t - 2)]) / (min(END, t + 2) - max(0, t - 2))
        lay = [(L.clip(A[self.idle], -int(self.phase * 40), loop=True), lambda t: 1)]
        lay.append((loco("Walk_Loop"), lambda t: sm(vel(t) / .012))); lay.append((loco("Sprint_Loop"), lambda t: sm((vel(t) - .05) / .04)))
        lay += self.over; lo, hi = active; hold_ = lambda t: min(max(t, lo), hi)
        poses = [None] * (END + 1)
        K.bake_feet(self.rig, [(lambda t: L.pose_at(lay, hold_(t)), lambda t: 1)], lambda t: (*self.pos(hold_(t))[:2], 0, self.yaw(hold_(t))), END, active=lambda t: lo <= t <= hi and not self.air(t) and self.air_free(t))
        for pb in self.rig.pose.bones: pb.scale = self.st.get(pb.name, (1, 1, 1))
        loc, rot = [], []; lq = None
        for t in range(END + 1):
            m = self.mat(t) if self.mat else None
            if m is None: p = self.pos(t); q = Quaternion((0, 0, 1), self.yaw(t))
            else: p, q = m
            if lq and q.dot(lq) < 0: q = -q
            lq = q.copy(); loc.append(p.copy()); rot.append(q)
        self.rig.rotation_mode = "QUATERNION"; set_keys(self.rig, {("location", 3): loc, ("rotation_quaternion", 4): rot}, 0)
    def air_free(self, t): return True
_ST = {}
def stride(name):
    """ground one cycle of a walk or run covers at scale 1: the speed of whichever foot is on the floor, times the length"""
    if name not in _ST:
        r = REF; act = A[name]; f0, f1 = map(int, act.frame_range); P = []
        for f in range(f0, f1 + 1):
            L.apply(r, L.sample(act, f)); r.location = (0, 0, 0); bpy.context.view_layer.update(); P.append([r.matrix_world @ r.pose.bones[k].head for k in ("ball_l", "ball_r")])
        v = [(min((P[i + 1][j].z + P[i][j].z, P[i + 1][j].y - P[i][j].y) for j in (0, 1)))[1] for i in range(len(P) - 1)]; v = sorted(v)[len(v) // 4:]; _ST[name] = max(.3, sum(v) / len(v) * (f1 - f0)); print(f"  stride {name}: {_ST[name]:.2f} m")
    return _ST[name]
REF, _ = K.imp(K.PACK + "UAL1_unreal_rig_45anims.glb"); REF.name = "Ref"; REF.hide_render = True

yaw_to = lambda a, b_: math.atan2(b_.x - a.x, -(b_.y - a.y))
polar = lambda deg, r: Vector((math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0)) * r
C0 = CEN(330)
CAST = ["tall", "mid", "short", "wide", "tall", "mid", "short"]
ANG = [338, 16, 62, 120, 166, 205, 92]                       # where each one stands round him in the pile (the camera's side stays open)
# daytime: they wander past him. (frame, x, y) relative to the aisle
DAYP = [[(0, -4.6, 1.0), (206, 4.7, .3)], [(0, -4.4, 1.75), (206, 4.0, 1.5)], [(0, 1.15, 6.2), (112, 1.2, 2.5), (206, 1.3, 2.0)], [(0, -.9, 12.5), (206, -.55, 5.4)], [(0, .75, 6.5), (206, .6, 14.5)],
        [(0, -5.6, -.75), (206, -3.4, -.35)], [(0, -.2, 22), (206, .2, 13.4)]]
CLIPS = ["Zombie_Scratch", "Punch_Cross", "Zombie_Scratch", "Melee_Hook", "Zombie_Scratch", "Punch_Cross", "Zombie_Scratch"]
STF = [Staff(f"Staff{i}", k) for i, k in enumerate(CAST)]
VICT = {0: ("kick", KICK, P_KICK), 1: ("punch", PUNCH, P_PUNCH), 2: ("punt", PUNT, P_PUNT)}
bezier = lambda ks, t: Vector((key_lerp([(k[0], k[1]) for k in ks], t), key_lerp([(k[0], k[2]) for k in ks], t), 0))
def lin(ks, t):                  # steady walking: straight pieces with a little rounding at the corners
    f = lambda q: next((Vector((lerp(a[1], b_[1], (q - a[0]) / (b_[0] - a[0])), lerp(a[2], b_[2], (q - a[0]) / (b_[0] - a[0])), 0)) for a, b_ in zip(ks, ks[1:]) if a[0] <= q <= b_[0]), None)
    c = [f(min(max(q, ks[0][0]), ks[-1][0])) for q in range(t - 8, t + 9, 2)]; return sum(c, Vector()) / len(c)
BALL = lambda i, t: BP + Vector((math.cos(i * 2.4 + t * .16) * .55, math.sin(i * 2.4 + t * .16) * .5, math.sin(i * 1.7 + t * .11) * .55)) * (1 - .35 * sm((t - P_CH) / 40))
ERASE = lambda x: round(P_GO + 5 + max(0, x - BP.x + .6) / PV)
def pulled(i, t, p0, q0, h, t0):
    """Blue: lifted off the floor, dragged along a curve, then going round the point with the rest"""
    k = clamp((t - t0) / 30); e = k * k * (3 - 2 * k) * .35 + k ** 3 * .65; b_ = BALL(i, t); c0 = p0 + UP * h
    c = c0.lerp(b_, e) + UP * math.sin(PI * e) * .5; ax = Vector((math.sin(i * 1.3), math.cos(i * 2.1), .4)).normalized(); q = Quaternion(ax, 5.5 * e * e + (t - t0) * .05 * e) @ q0
    return c - q @ Vector((0, 0, h)), q
LAY = {}
for i, s in enumerate(STF):
    act = CLIPS[i]; pk, hb_, reach, side, hz = s.strike(act); s.hits = [h for h, w in HITS if w == i]; s.pk = pk; d = polar(ANG[i], 1); ya = yaw_to(d, Vector()); home = C0 + d * INF_R - Matrix.Rotation(ya, 3, "Z") @ Vector((side, -reach, 0)); home.z = 0
    print(f"  {s.name} ({s.kind}): {act} peak {pk}, reach {reach:.2f}, height {hz:.2f}")
    dd = [(t, x + AX, y) for t, x, y in DAYP[i]]; stop = lin(dd, 206); s.home = home; first = s.hits[0]; far = C0 + d * (INF_R + reach + 1.55); far.z = 0
    if i == 0: far = C0 + Vector((3.1, -.4, 0))
    if i == 1: far = C0 + Vector((3.7, .45, 0))
    if i == 2: far = C0 + Vector((4.3, .75, 0))
    run0 = max(TURN + 10, first - 3 - max(22, (stop - home).length / .125)); ks = [(run0, stop.x, stop.y), (first - 3, home.x, home.y), (PULSE, home.x, home.y), (PULSE + 13, far.x, far.y)]; s.far = far
    s.vict = VICT.get(i)
    if s.vict:
        nm, h, P = s.vict; tb = {"kick": "spine_02", "punch": "Head", "punt": "Head"}[nm]; bz = s.pose_now("Zombie_Idle_Loop", 4, tb)
        at_h = Vector((P.x + .17 * s.s - (-bz.y) * -1 * 0 + (-bz.y), P.y, 0)); s.at_h = at_h; ks += [(h - 24, far.x, far.y), (h - 2, at_h.x, at_h.y)]
        fly_d = {"kick": Vector((1.9, .75, 0)), "punch": Vector((1.7, -.55, 0)), "punt": Vector((XR - .95 - at_h.x, .2, 0))}[nm]; s.land = at_h + fly_d
    s.ks = ks
    def pos(t, s=s, dd=dd):
        if t <= 206: return lin(dd, t)
        p = bezier(s.ks, t)
        if s.vict:
            h = s.vict[1]; n = 12 if s.vict[0] == "punt" else 15; u = clamp((t - h) / n)
            if t > h: p = s.at_h.lerp(s.land, 1 - (1 - u) ** 1.6)
        return p
    s.pos = pos
    def heading(t, s=s):
        v = s.pos(min(END, t + 3)) - s.pos(max(0, t - 3)); return math.atan2(v.x, -v.y)
    yh = heading(190); ye = yaw_to(stop, C0); ye = yh + (ye - yh + PI) % (2 * PI) - PI; yf = yaw_to(polar(ANG[i], 1), Vector()); yf = ye + (yf - ye + PI) % (2 * PI) - PI; yv = ye + (-PI / 2 - ye + PI) % (2 * PI) - PI
    def yaw(t, s=s, heading=heading, yh=yh, ye=ye, yf=yf, yv=yv, i=i):
        if t <= 190: return yh + ((heading(t) - yh + PI) % (2 * PI) - PI)
        y = lerp(yh, ye, sm((t - TURN - 2 * i % 7) / 10)); y = lerp(y, yf, sm((t - s.hits[0] + 11) / 9))
        return lerp(y, yv, sm((t - PULSE - 4) / 14)) if s.vict else y
    s.yaw = yaw
    s.over.append((L.clip(A["Zombie_Idle_Loop"], i * 7, loop=True), lambda t, s=s: sm((t - PULSE - 14) / 8) * (not s.vict)))
    s.over.append((L.clip(A["Push_Loop"], i * 11, loop=True), lambda t, s=s: .85 * env(t, s.hits[0] + 6, s.hits[0] + 14, PULSE - 2, PULSE + 3)))
    for h in s.hits: s.over.append((L.clip(A[act], h - pk), lambda t, h=h, pk=pk: env(t, h - min(pk, 11) - 3, h - min(pk, 11) + 3, h + 5, h + 13)))
    s.over.append((L.clip(A["hk_stagger"], PULSE), lambda t: env(t, PULSE - 1, PULSE + 3, PULSE + 20, PULSE + 30)))
    if s.vict:
        nm, h, P = s.vict; s.over.append((L.clip(A["Zombie_Idle_Loop"], h - 4, loop=True), lambda t, h=h: env(t, h - 6, h - 1)))
        s.over.append((L.clip(A["mc_fall_back"], h - 10, speed=1.9), lambda t, h=h: sm((t - h + 1) / 5)))
        s.air = lambda t, h=h - (11 if nm == "punt" else 0): h <= t
    s.t_pull = B_ON + 2 + i % 4 * 2
def mat_of(s, i):
    q_ = lambda t: Quaternion((0, 0, 1), s.yaw(t)); tp = s.t_pull; h_ = .3 if s.vict else 1.0 * s.s
    def base(t):
        p = s.pos(t).copy(); q = q_(t)
        if s.vict:
            nm, h, P = s.vict; k = t - h
            if nm == "punt" and -11 <= k <= 0: p.z = .36 * sm((k + 11) / 10)       # it leaps at him
            if nm == "punt" and k > 0:                            # punted: up and away, spinning, into the racks, then down
                T_ = 12; u = clamp(k / T_); hc = .62 * s.s
                if k <= T_: z = 1.75 * math.sin(u * PI * .62) + .36 * (1 - u); rq = Quaternion((0, 1, 0), 4.6 * u)
                else: k2 = k - T_; z = max(0.02, 1.75 * math.sin(PI * .62) - .0109 * k2 * k2 * .5 * 2); rq = Quaternion((0, 1, 0), lerp(4.6, 2 * PI, sm(k2 / 14)))
                c = p + UP * (z + hc * (1 if k <= T_ else lerp(1, .25, sm(k2 / 14)))); q = rq @ q; p = c - q @ Vector((0, 0, hc if k <= T_ else lerp(hc, hc * .25, sm((k - T_) / 14))))
            elif k > 0: z = {"kick": .55, "punch": .22}[nm] * math.sin(PI * clamp(k / 13)); p.z = max(0, z)
        return p, q
    p0, q0 = base(tp)
    return lambda t: base(t) if t <= tp else pulled(i, t, p0, q0, h_, tp)
for i, s in enumerate(STF): s.mat = mat_of(s, i); s.air = (lambda t, s=s, a=s.air: a(t) or t >= s.t_pull)
print("baking the staff")
for i, s in enumerate(STF):
    s.over.append((L.clip(A["Swim_Idle_Loop"], i * 13, loop=True, speed=2.2), lambda t, s=s: .8 * sm((t - s.t_pull) / 10))); s.bake((0, P_GO + 30))
    e_ = ERASE(BP.x + .2 * math.sin(i)); kids = [o for o in s.rig.children]
    for o in kids: vis_keys(o, {0: True, e_: False})

tick("staff")
# ---- the horde: three running rigs, copied; every copy has its own path
def runner(kind, ph):
    s = Staff("Run" + kind, kind); act = A["Sprint_Loop"]; f0, f1 = act.frame_range; n = f1 - f0; s.sp = stride("Sprint_Loop") * s.s; s.cyc = lambda t: f0 + ((t * .13 * (1.25 - .25 * s.s) / s.sp * 1.0 + ph) % 1) * n; s.v = .13 * (1.25 - .25 * s.s)
    s.pos = lambda t: Vector((0, 0, 0)); L.bake(s.rig, [(lambda t: L.sample(act, s.cyc(min(max(t, HORDE - 12), P_GO + 12))), lambda t: 1), (L.clip(A["Zombie_Walk_Fwd_Loop"], 0, loop=True), lambda t: 0)], 0, END)
    for pb in s.rig.pose.bones: pb.scale = s.st.get(pb.name, (1, 1, 1))
    s.rig.rotation_mode = "XYZ"; s.rig.location = (0, 0, 0); s.rig.rotation_euler = (0, 0, 0); return s
def copy_staff(s, tag):          # an empty with a copy of the rig, its mesh and its badge
    e = bpy.data.objects.new("E" + tag, None); S.collection.objects.link(e); e.rotation_mode = "QUATERNION"; r = s.rig.copy(); S.collection.objects.link(r); r.parent = e; kids = []
    for c in s.rig.children:
        o = c.copy(); S.collection.objects.link(o); o.parent = r; o.matrix_parent_inverse = c.matrix_parent_inverse.copy()
        for md in o.modifiers:
            if md.type == "ARMATURE": md.object = r
        kids.append(o)
    return e, kids
RUN = [runner("tall", 0), runner("mid", .4), runner("wide", .7), runner("short", .2)]
HRD = []
for k in range(19):
    s = RUN[(0, 1, 2, 3, 1, 0, 2, 1)[k % 8]]; e, kids = copy_staff(s, f"h{k}"); x0 = AX + (-.85, .1, .9, -.4, .5)[k % 5] + rng.uniform(-.12, .12); t_arr = B_ON + 2 + k * 1.3; y_arr = 2.1 + (k % 3) * .55 + k * .16; y0 = y_arr + (t_arr - HORDE + 10) * s.v
    locs, rots = [], []; ps = lambda t: Vector((x0, y0 - (t - HORDE + 10) * s.v, 0)); tp = round(t_arr); p0 = ps(tp)
    for t in range(END + 1):
        if t <= tp: p, q = ps(t), Quaternion((0, 0, 1), .06 * math.sin(k + t * .1))
        else: p, q = pulled(k + 7, t, p0, Quaternion((0, 0, 1), .06 * math.sin(k + tp * .1)), s.s, tp)
        locs.append(p); rots.append(q)
    set_keys(e, {("location", 3): locs, ("rotation_quaternion", 4): rots}, 0); HRD.append((locs, tp, s.s)); er = ERASE(BP.x + .2 * math.cos(k))
    for o in kids: vis_keys(o, {0: False, HORDE: True, er: False})
for s in RUN:
    for o in s.rig.children: o.hide_render = True; o.hide_viewport = True

tick("horde")
# ---- the last crowd: frozen, all of them facing him; the front ones breathe
FROZ = {}
for kind in KIND:
    s = Staff("Froz" + kind, kind); FROZ[kind] = []
    for f, tl, cl in ((6, .0, "Idle_Loop"), (18, .3, "Zombie_Idle_Loop"), (30, -.34, "Idle_Loop")):
        L.apply(s.rig, L.sample(A[cl], f)); hb = s.rig.pose.bones["Head"]; hb.rotation_quaternion = hb.rotation_quaternion @ Quaternion((0, 0, 1), tl) @ Quaternion((1, 0, 0), .12)
        for pb in s.rig.pose.bones: pb.scale = s.st.get(pb.name, (1, 1, 1))
        s.rig.location = (0, 0, 0); s.rig.rotation_euler = (0, 0, 0); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(s.ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(s.ob.matrix_world); FROZ[kind].append(me)
    for o in [s.rig] + list(s.rig.children): o.hide_render = True; o.hide_viewport = True
GE = CEN(OFF2 + 30); CROWD = []
def stand(x, y, kind, k):
    if any((q - Vector((x, y, 0))).length < .88 for q in CROWD): return      # they move closer later: leave room
    o = bpy.data.objects.new("Crowd", FROZ[kind][k % 3]); S.collection.objects.link(o); o.location = (x, y, 0); yw = yaw_to(Vector((x, y, 0)), GE); o.rotation_euler = (0, 0, yw); vis_keys(o, {0: False, OFF2 + 6: True}); CROWD.append(Vector((x, y, 0)))
    p0 = Vector((x, y, 0)); g0 = Vector((GE.x, GE.y, 0))
    for a, f_ in ((OFF2, 1.0), (BLIPS[0] + 1, .84), (BLIPS[1] + 1, .70)):
        o.location = g0 + (p0 - g0) * f_; o.keyframe_insert("location", frame=a); o.keyframe_insert("location", frame=max([OFF2 + 1] + [b_ for b_ in [*BLIPS, END] if b_ >= a][:1]))
    ph = rng.uniform(0, 6)
    for t in range(OFF2, END + 1, 6): o.rotation_euler = (.018 * math.sin(t * .09 + ph), .022 * math.sin(t * .07 + ph * 2), yw); o.keyframe_insert("rotation_euler", frame=t)
KS = list(KIND)
for j in range(15):
    for c, dx in enumerate((-1.05, 0, 1.05)):
        if j == 0 and c == 1: continue
        stand(AX + dx * (1 if j else 1.1) + rng.uniform(-.14, .14), 2.1 + j * 1.15 + rng.uniform(-.2, .2), KS[(j * 3 + c * 2 + j // 3) % 4], j + c)
for k, (x, y) in enumerate(((-1.75, .9), (1.7, .95), (-2.5, -.1), (2.55, .0), (-2.7, 1.5), (2.8, 1.6), (-3.6, .7), (3.6, .8), (-3.9, -.6), (4.0, -.5))): stand(GE.x + x, y, KS[(k * 3 + k // 4) % 4], k)

tick("crowd")
# ---------------------------------------------------------------- where everybody is, frame by frame (measured on the finished animation)
TR = [{} for _ in STF]
for t in range(0, P_GO + 6):
    S.frame_set(t)
    for i, s in enumerate(STF):
        mw = s.rig.matrix_world
        for b_ in ("Head", "spine_02", "pelvis", "middle_03_l", "middle_03_r", "ball_l", "ball_r"): TR[i].setdefault(b_, {})[t] = mw @ s.rig.pose.bones[b_].head
for i, s in enumerate(STF):       # nobody floats or sinks: the lower foot is kept near the floor
    raw = [0 if s.air(t) else clamp(max(0, .045 - min(TR[i]["ball_l"][t].z, TR[i]["ball_r"][t].z)) - max(0, min(TR[i]["ball_l"][t].z, TR[i]["ball_r"][t].z) - .11 * s.s), -.3, .3) for t in range(P_GO + 6)]
    ad = s.rig.animation_data; fc = next(c for c in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves if c.data_path == "location" and c.array_index == 2)
    for t in range(P_GO + 6):
        w_ = raw[max(0, t - 2):t + 3]; dz = sum(w_) / len(w_); fc.keyframe_points[t].co.y += dz
        for q in TR[i].values(): q[t].z += dz
    fc.update()
hand_in = lambda i, t: min((TR[i][k][t] for k in ("middle_03_l", "middle_03_r")), key=lambda p: (p - CEN(t)).to_2d().length)

tick("tracks")
# ---------------------------------------------------------------- effects
def burst(nm, c, at, t0, size, energy, dur=14):
    m, st = V.emit_mat(nm, c, transparent_edges=True); o = V.mesh_obj(nm, V.sphere(1, 32), m); o.location = at; ld = bpy.data.lights.new(nm + "L", "POINT"); ld.color = c; ld.shadow_soft_size = .5; lo = bpy.data.objects.new(nm + "L", ld); S.collection.objects.link(lo); lo.location = at + Vector((0, -.7, .2))
    for t in range(max(0, t0 - 1), t0 + dur + 3):
        k = t - t0; o.scale = ((.1 + size * sm(k / (dur * .8))) if k >= 0 else 1e-3,) * 3; st.default_value = (1.3 if size > 1 else .7) * (1 - sm(k / dur)) if k >= 0 else 0; ld.energy = energy * math.exp(-k / 3.5) if k >= 0 else 0
        o.keyframe_insert("scale", frame=t); st.keyframe_insert("default_value", frame=t); ld.keyframe_insert("energy", frame=t)
    ld.energy = 0; ld.keyframe_insert("energy", frame=t0 + dur + 12); vis_keys(o, {0: False, t0: size > .5, t0 + dur: False})
def ripple(nm, p, d, h, big=1.0, col=(.6, .8, 1.0)):
    m2, st2 = V.emit_mat(nm, col, transparent_edges=True); d = Vector(d).normalized()
    for k in range(3):
        o = V.mesh_obj(f"{nm}_{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=56, radius1=1, radius2=1, depth=.02), m2); o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
        for t in range(h, h + 16): r = (.05 + (.055, .035, .018)[k] * (t - h)) * big; o.scale = (r, r, 1); o.keyframe_insert("scale", frame=t)
        flash_vis(o, h, h + 15)
    for t in range(h - 1, h + 16): st2.default_value = 1.5 * max(0, 1 - (t - h) / 13) if t >= h else 0; st2.keyframe_insert("default_value", frame=t)
for k, (h, i) in enumerate(HITS): p = hand_in(i, h); d = p - CEN(h); d.z = 0; ripple(f"Rb{k}", p - d.normalized() * .02, d.normalized() + Vector((0, -.5, 0)), h, .95)
# Infinity pushes out: a shell that grows, a flash, dust off the floor
shm, shs = V.emit_mat("Shell", (.45, .7, 1.0), transparent_edges=True); sh = V.mesh_obj("Shell", V.sphere(1, 48), shm); sh.location = CEN(PULSE) + UP * 1.0
for t in range(PULSE - 1, PULSE + 14): k = clamp((t - PULSE) / 12); sh.scale = (INF_R + 1.9 * sm(k),) * 3; shs.default_value = .4 * (1 - k) if t >= PULSE else 0; sh.keyframe_insert("scale", frame=t); shs.keyframe_insert("default_value", frame=t)
flash_vis(sh, PULSE, PULSE + 13); burst("PulseB", (.6, .8, 1.0), CEN(PULSE) + UP * 1.1, PULSE, .1, 420, 8)
burst("KickB", (.7, .85, 1.0), P_KICK, KICK, .08, 170, 6); burst("PunchB", (.7, .85, 1.0), P_PUNCH, PUNCH, .06, 150, 6); burst("PuntB", (.7, .85, 1.0), P_PUNT, PUNT, .07, 160, 6)
CRASH = PUNT + 12
K.puff("Crash", (XR - .8, .3, 2.0), CRASH, END, size=1.0, dens=1.3, grow=12, fade=34, height=.8); K.puff("PulseD", CEN(PULSE) + UP * .1, PULSE, END, size=2.4, dens=.9, grow=12, fade=26, height=.12)

# ---- loose boxes: pallet stacks round the clearing (Blue takes them), and a shower when the short one hits the rack
def box_mesh(k):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); n = len(bm.faces); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((.14, 1.004, 1.004, 1))); bm.faces.ensure_lookup_table(); me = bpy.data.meshes.new(f"Box{k}")
    for f in bm.faces[n:]: f.material_index = 1
    bm.to_mesh(me); bm.free(); me.materials.append(CARD[k % 6]); me.materials.append(TAPE); return me
BOXM = [box_mesh(k) for k in range(6)]; LOOSE = []
for c, (px, py) in enumerate(((XL + 3.3, 1.5), (AX + 3.35, 1.95), (AX - 3.3, 1.95), (XR - 1.35, -1.7))):
    boxo(f"Pal{c}", (px, py, .06), (1.1, .9, .12), ply); z = .12
    for l in range(3 + c % 2):
        hb = rng.uniform(.28, .4)
        for j in range(2 if l < 3 else 1):
            o = bpy.data.objects.new("Loose", BOXM[rng.choice((0, 1, 2, 0, 1, 4, 5))]); S.collection.objects.link(o); o.scale = (rng.uniform(.4, .5), rng.uniform(.5, .75), hb); LOOSE.append((o, Vector((px + (j - .5) * .52 * (l < 3), py + rng.uniform(-.05, .05), z + hb / 2)), rng.uniform(-.1, .1)))
        z += hb
for k, (o, p0, rz) in enumerate(LOOSE):
    tp = B_ON + rng.randint(0, 12); T_ = rng.randint(16, 26); o.rotation_mode = "QUATERNION"; locs, rots = [], []; ax = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized(); q0 = Quaternion((0, 0, 1), rz); R_ = rng.uniform(.7, 1.25)
    for t in range(END + 1):
        u = clamp((t - tp) / T_); e = u * u; a_ = k * 1.9 + t * .2; tgt = BP + Vector((math.cos(a_) * R_, math.sin(a_) * R_ * .8, math.sin(a_ * .7 + k) * R_ * .7)) * (1 - .3 * sm((t - P_CH) / 40)); locs.append(p0.lerp(tgt, e) + UP * .4 * math.sin(PI * e)); rots.append(Quaternion(ax, max(0, t - tp) * .12 * u) @ q0)
    set_keys(o, {("location", 3): locs, ("rotation_quaternion", 4): rots}, 0); vis_keys(o, {0: True, ERASE(BP.x + .4): False})
for j in range(13):
    o = bpy.data.objects.new("Fall", BOXM[j % 6]); S.collection.objects.link(o); sc = Vector((rng.uniform(.25, .42), rng.uniform(.3, .55), rng.uniform(.2, .34))); o.scale = sc; p = Vector((XR - RW / 2 + .05, rng.uniform(-.9, 1.4), rng.uniform(2.2, 3.4))); v = Vector((-rng.uniform(.02, .06), rng.uniform(-.02, .02), rng.uniform(0, .05))); w = Vector([rng.gauss(0, .1) for _ in range(3)]); r_ = Vector((0, 0, 0)); locs, rots = [], []; t0 = CRASH + rng.randint(0, 7)
    for t in range(CRASH, END + 1):
        if t > t0:
            v.z -= .0109; p = p + v; r_ = r_ + w
            if p.z < sc.z * .5: p.z = sc.z * .5; v = Vector((v.x * .5, v.y * .5, abs(v.z) * .25)); w = w * .3; r_ = Vector((r_.x * .4, r_.y * .4, r_.z))
        locs.append(p.copy()); rots.append(r_.copy())
    tp = B_ON + rng.randint(2, 14)
    for t in range(tp, END + 1): e = clamp((t - tp) / 20) ** 2; a_ = j * 2.3 + t * .18; locs[t - CRASH] = locs[tp - CRASH].lerp(BP + Vector((math.cos(a_), math.sin(a_) * .8, math.sin(a_ * .6))) * .95, e)
    set_keys(o, {("location", 3): locs, ("rotation_euler", 3): rots}, CRASH); vis_keys(o, {0: False, CRASH: True, ERASE(BP.x + .4): False})

# ---- orbs: Blue pulls; Blue and Red meet in his hand; Purple
blue, red, pur = V.Orb("Blue", BLUE, plasma=True, light_w=300), V.Orb("Red", RED, light_w=220), V.Orb("Purple", PURPLE, plasma=True, light_w=900)
MERGE = P_GO - 14
def two(t, sx):                  # the two small orbs circle each other over his hand and close in
    k = sm((t - P_CH - 8) / (MERGE - P_CH - 8)); a_ = t * (.16 + .22 * k) + (PI if sx > 0 else 0); r = lerp(.28, .02, k); return HAND[t] + Vector((math.cos(a_) * r * .5, math.cos(a_) * r * .75, math.sin(a_) * r))
PX = lambda t: HAND[P_GO].x + .1 + (t - P_GO) * (BP.x - HAND[P_GO].x) / 6 if t <= P_GO + 6 else BP.x + (t - P_GO - 6) * PV
for t in range(END + 1):
    if t < B_GO: p, r = HAND[t], .09 * sm((t - B_CH - 6) / 12)
    elif t < B_ON: k = (t - B_GO) / (B_ON - B_GO); p, r = HAND[B_GO].lerp(BP, k), .09 + .06 * k
    elif t < P_GO + 6: p, r = BP, (.15 + .16 * sm((t - B_ON) / 24)) * (1 - sm((t - P_GO - 3) / 3))
    else: p, r = BP, 0
    blue.key(t, p, r, 1.0 + .25 * math.sin(t * .9) * (t > B_ON))
    rr = .085 * sm((t - P_CH - 10) / 10) * (t < MERGE); red.key(t, two(t, 1), rr, 1.3)
    if t < P_GO: p, r = HAND[t], (.13 + .05 * sm((t - MERGE) / 12)) * sm((t - MERGE + 1) / 3)
    else: p = Vector((PX(t), lerp(HAND[P_GO].y, 0, sm((t - P_GO) / 6)), lerp(HAND[P_GO].z, BEAM_Z, sm((t - P_GO) / 6)))); r = lerp(.18, BEAM_R * .97, sm((t - P_GO) / 7)) * (t < P_GO + 46)
    pur.key(t, p, r, lerp(1.1, .5, sm((t - P_GO) / 6)))
bl2 = V.mesh_obj("BlueSmall", V.sphere(1, 24), V.emit_mat("BlueS", (.2, .5, 1.0))[0])
for t in range(P_CH, MERGE + 2): bl2.location = two(t, -1); bl2.scale = (max(1e-3, .08 * sm((t - P_CH - 10) / 10)),) * 3; bl2.keyframe_insert("location", frame=t); bl2.keyframe_insert("scale", frame=t)
bl2.active_material.node_tree.nodes["Emission"].inputs["Strength"].default_value = 7; vis_keys(bl2, {0: False, P_CH + 8: True, MERGE: False})
burst("MergeB", (.7, .3, 1.0), HAND[MERGE], MERGE, .1, 260, 10); burst("PurB", (.75, .4, 1.0), BP, P_GO + 5, 1.7, 1000, 7)
# the floor is cut too: a shallow burnt trough where the ball went
tr_m = K.pbr("Trough", (.02, .012, .03), .6); tr = V.mesh_obj("Trough", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5), tr_m, smooth=False); x0 = BP.x - .5; x1 = RIGHT[-1] + 6; hw = .22
for t in range(P_GO + 5, P_GO + 48): xe = min(x1, max(x0 + .1, PX(t))); tr.location = ((x0 + xe) / 2, 0, .006); tr.scale = (xe - x0, hw * 2, 1); tr.keyframe_insert("location", frame=t); tr.keyframe_insert("scale", frame=t)
vis_keys(tr, {0: False, P_GO + 6: True})
spm, sps = V.emit_mat("PSpark", (.75, .35, 1.0)); sps.default_value = 10; spk = V.mesh_obj("PSparkM", cube, spm, smooth=False); spk.hide_render = True
for j in range(150):             # what is left of them: purple embers
    o = bpy.data.objects.new("Pk", spk.data); S.collection.objects.link(o); t0 = P_GO + 6 + rng.randint(0, 5); lf = rng.randint(22, 60); p = BP + Vector([rng.gauss(0, .5) for _ in range(3)]); v = Vector((rng.uniform(.0, .10), rng.gauss(0, .035), rng.gauss(.012, .03))); ls, sc = [], []; sz = rng.uniform(.012, .03)
    for u in range(lf + 1): ls.append(p.copy()); sc.append((sz * (1 - u / lf) + 1e-4,) * 3); v = v * .94; v.z -= .0006; p = p + v; p.z = max(.02, p.z)
    set_keys(o, {("location", 3): ls, ("scale", 3): sc}, t0); vis_keys(o, {0: False, t0: True, t0 + lf: False})
K.puff("PDust", (XR - 1.2, 0, .3), P_GO + 8, END, size=2.0, dens=.7, rgb=(.4, .34, .46), grow=16, fade=46, height=.5)

tick("effects")
# ---------------------------------------------------------------- camera
SHOTS = [
    (0, "open", 24, "G"), (LINE1 - 2, "face", 34, "G"), (104, "pass", 24, "G"), (158, "blank", 30, ""), (OFF - 4, "off", 20, "G"), (TURN - 4, "heads", 28, ""), (RUSH - 2, "rush", 20, "G"),
    (HITS[0][0] - 5, "hit1", 25, "G"), (HITS[4][0] - 4, "calm", 32, "G"), (HITS[8][0] - 4, "pile", 21, "G"), (PULSE - 4, "pulse", 19, "G"), (KICK - 14, "kick", 22, "G"), (PUNCH - 13, "punch", 26, "G"), (PUNT - 14, "punt", 20, ""),
    (LINE3 + 2, "clean", 34, "G"), (HORDE, "horde", 24, "G"), (B_CH + 4, "bhand", 30, "G"), (B_ON - 4, "pull", 17, "G"), (P_CH, "phand", 32, "G"), (P_GO - 5, "fire", 18, "G"), (TUNNEL, "tunnel", 19, ""), (TT - 4, "turn", 32, "G"),
    (LINE6 + 12, "door", 26, ""), (OFF2 - 4, "end", 26, "G")]
HEADS = {"G": lambda t: GH[t] + Vector((0, 0, .06))}
full = lambda k: [GH[k] + UP * .2, GH[k] - UP * 1.5]
gp = lambda k: [GH[k] + UP * .16, GH[k] - UP * .8]
sp = lambda i, k, *n: [TR[i][q][min(max(k, 0), P_GO + 5)] for q in (n or ("Head", "pelvis"))]
P2 = lambda t, f, w=8: fk.pool(t, f, END, w)
SHORTS = {}
def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]; g = GH[t]; c = CEN(t)
    if kind == "open": return Vector((AX + .5 - .3 * u, -4.4 + .5 * u, 1.35)), Vector((lerp(g.x, AX, .45), 0, 1.75))
    if kind == "face": return g + Vector((1.05 - .45 * u, -1.6 + .3 * u, -.05)), g + Vector((.05, 0, -.10))
    if kind == "pass": return Vector((c.x + 1.35 - .5 * u, -3.0, 1.45)), Vector((c.x + .25, .6, 1.42))
    if kind == "blank": h = TR[0]["Head"][t]; return h + Vector((.75 - .3 * u, -1.55 + .35 * u, .03)), h + Vector((0, 0, .02))
    if kind == "off": return Vector((AX + .35, -4.3 + .35 * u, 1.15)), Vector((lerp(c.x, AX, .5), 2, 2.15))
    if kind == "heads": h = TR[3]["Head"][t]; return Vector((h.x + .5 - .15 * u, h.y - 2.9 + .7 * u, 1.62)), Vector((h.x + .08, h.y, h.z + .02))
    if kind == "rush": return Vector((c.x + 1.5 - .3 * u, -4.0 + .3 * u, .8)), Vector((c.x + 1.25 - .5 * u, .5, 1.4))
    if kind == "hit1": return Vector((c.x - .5 + .9 * u, -3.35 + .25 * u, 1.45)), Vector((c.x + .12, .1, 1.38))
    if kind == "calm": return g + Vector((.35 - .35 * u, -1.75 + .25 * u, .02)), g + Vector((.02, 0, -.10))
    if kind == "pile": return Vector((c.x + .9 - .5 * u, -3.7, 2.7 - .4 * u)), Vector((c.x, .15, 1.2))
    if kind == "pulse": return Vector((c.x - .2 + .3 * u, -4.4, 1.1)), Vector((c.x + .3, .2, 1.3))
    if kind == "kick": return fk.fit(P2(t, lambda k: gp(k) + sp(0, min(max(k, KICK - 6), KICK + 3)), 6), lens, .3 - .4 * u, .0, dmin=2.4, mx=.88, my=.78)
    if kind == "punch": return fk.fit(P2(t, lambda k: gp(k) + sp(1, min(max(k, PUNCH - 6), PUNCH + 3)), 6), lens, -.35 + .5 * u, .0, dmin=2.1, mx=.88, my=.8)
    if kind == "punt": k = sm((t - PUNT + 1) / 11); x_ = lerp(P_PUNT.x - .15, XR - 2.2, k); return Vector((x_ - .5 - 1.5 * k, -3.9 - .7 * k, 1.15)), Vector((x_, .1, 1.15 + .35 * k))
    if kind == "clean": return g + Vector((.65 - .25 * u, -1.5 + .1 * u, -.02)), g + Vector((.04, 0, -.10))
    if kind == "horde": return Vector((AX + .28 - .15 * u, -3.3 + .2 * u, 1.75)), Vector((AX + .02, 6, 1.35))
    if kind in ("bhand", "phand"): q = HAND[t].lerp(g, .42); return q + Vector((.15 + .3 * u, -2.75 + .3 * u, .0)), q + Vector((0, 0, -.03))
    if kind == "pull": return Vector((lerp(c.x, BP.x, .48) - .3 + .4 * u, -5.0 + .2 * u, 1.25)), Vector((lerp(c.x, BP.x, .48), .4, 1.62))
    if kind == "fire": return Vector((c.x - 2.7 + .2 * u, -2.0, 1.75)), Vector((c.x + 2.2, .1, 1.5))
    if kind == "tunnel": return Vector((lerp(BP.x - 1.3, XR - .1, u), -.12 + .1 * u, 1.6)), Vector((XR + 40, .0, 1.62))
    if kind == "turn": return g + Vector((1.25 - .3 * u, -1.35 + .1 * u, .0)), g + Vector((.03, 0, -.09))
    if kind == "door": k = (t - SHOTS[i][0]) / 86; return Vector((AX + .5 - .3 * k, -2.0 + 1.4 * k, 1.72)), Vector((AX + .05, DY, 1.75))
    if kind == "end": k = (t - OFF2 + 4) / (END - OFF2 + 4); return Vector((AX + .15, -2.1 - 2.0 * k, 1.75 + .15 * k)), Vector((AX, 0, 1.55))
    return loc, look
cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
def avoid(t):
    a_ = [(GT["Hips"][t], .5), (GH[t], .32)]
    if t < P_GO: a_ += [(TR[i][k][t], r) for i in range(7) for k, r in (("Head", .42), ("spine_02", .5))]
    return a_
keep = lambda i, t: [HEADS[c](t) for c in SHOTS[i][3]]
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=keep)
for f in fixes: print("autocam", f)
cam = K.camera(cam_shots, END, override=ov, shakes=[(h, .016, 3) for h, _ in HITS] + [(PULSE, .05, 5), (KICK, .045, 4), (PUNCH, .04, 4), (PUNT, .045, 4), (CRASH, .04, 5), (B_ON, .025, 6), (MERGE, .02, 4), (P_GO + 5, .09, 9), (OFF2 + 2, .02, 4)])
cam.data.clip_end = 400

tick("camera")
# ---------------------------------------------------------------- sound cues
os.makedirs(OUT, exist_ok=True)
json.dump(dict(end=END, off=OFF, turn=TURN, rush=RUSH, hits=[[h, i] for h, i in HITS], pulse=PULSE, kick=KICK, punch=PUNCH, punt=PUNT, crash=CRASH, land=[KICK + 15, PUNCH + 14, CRASH + 16], horde=HORDE, blue=[B_CH, B_GO, B_ON], pur=[P_CH, MERGE, P_GO], holes=[t for _, t in HOLES],
               on=P_GO + 34, tt=TT, blink=[BLINK0, BLINK1], off2=OFF2, staff=[STAFF1, STAFF2], blips=BLIPS, lines=[{"file": f"gojo{k + 1}.wav", "frame": f} for k, f in enumerate((LINE1, LINE2, LINE3, LINE4, LINE5, LINE6, LINE7))]), open(os.path.join(OUT, "beats.json"), "w"), indent=1)


def check():
    bad = []; body = {k: GT[k] for k in ("Head", "Spine2", "Hips")}
    for i, s in enumerate(STF):
        for t in range(0, s.t_pull):
            for q in ("Head", "spine_02", "pelvis", "middle_03_l", "middle_03_r"):
                d = min((TR[i][q][t] - tr[t]).length for tr in body.values()); strike = s.vict and abs(t - s.vict[1]) < 9
                if d < (.1 if strike else .3): bad.append(f"{s.name} {q} in Gojo @{t} ({d:.2f})")
            if t < PULSE:
                d = min((TR[i][q][t] - CEN(t)).to_2d().length for q in ("Head", "middle_03_l", "middle_03_r"))
                if t > RUSH and d < INF_R - .12: bad.append(f"{s.name} inside Infinity @{t} ({d:.2f})")
            if t > 0 and not s.air(t):
                for q in ("pelvis",):
                    d = (TR[i][q][t] - TR[i][q][t - 1]).length
                    if d > (.55 if PULSE <= t < PULSE + 14 else .34): bad.append(f"{s.name} jumps {d:.2f} m @{t}")
                z = min(TR[i]["ball_l"][t].z, TR[i]["ball_r"][t].z)
                if z < -.03 or z > .3: bad.append(f"{s.name} foot height {z:.2f} @{t}")
        for j in range(i):
            for t in range(0, B_ON):
                d = (TR[i]["pelvis"][t] - TR[j]["pelvis"][t]).length
                if d < .3: bad.append(f"{s.name} and {STF[j].name} in each other @{t} ({d:.2f})")
    for h, i in HITS:
        d = (hand_in(i, h) - CEN(h)).to_2d().length; print(f"  hit @{h} {STF[i].name}: {d:.2f} m from his axis")
        if abs(d - INF_R) > .1: bad.append(f"hit @{h} not on Infinity ({d:.2f})")
    for s in STF[:3]:
        nm, h, P = s.vict; i = STF.index(s); m = min((TR[i][q][h] - P).length for q in ("Head", "spine_02")); print(f"  {nm} @{h}: {m:.2f} m from the nearest body bone")
        if m > .34: bad.append(f"{nm} misses ({m:.2f})")
    bad += [b_ for b_ in fk.teleports({"Gojo": GT["Hips"]}, END) if not b_.endswith(f"@{HORDE}")]; bad += fk.feet("Gojo", GT["LeftFoot"], GT["RightFoot"], range(END + 1))
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], HEADS, END); bad += fk.camera_inside(S, cam, avoid, END)
    trk = {k: GT[k] for k in TRACK}; trk.update({f"{i}{k}": TR[i][k] for i in range(7) for k in ("Head", "pelvis")}); bad += fk.still(S, cam, trk, END); fk.report(bad)


if MODE == "check": check(); tick("checked")
if MODE != "check" or os.environ.get("VS_SAVE_BLEND"): K.render("final" if MODE == "check" else MODE, OUT, "g3008", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

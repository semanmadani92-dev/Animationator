"""Gojo vs SCP-023 "Black Shuck" (vertical Short, ~31 s). SCP-023 is a shaggy black dog, 1.5 m at the shoulder, with burning
orange-red eyes and prominent teeth. The fight is built on the article's rules:
  - whoever makes eye contact (or someone in their family) dies exactly one year later. Gojo wears a blindfold: he never does
  - it walks through walls and burns everything it passes through, and it keeps to a crossroads (the set is one)
  - rubber balls in its eye sockets hold the eyes back, and they degrade
Beats: it burns through the wall -> stares -> bites stop on Infinity, it rears over him -> a straight on the snout ("Bad dog.")
-> into the wall, across the corridor behind him, out of the wall at his back -> a high kick -> Red PUSHES it into the end wall
-> it slinks into the wall, Blue PULLS it back out, claws burning lines in the floor -> both eyes plugged -> it sits.
Then the plugs burn out while it faces the camera: he never looked. You did.

The dog is posed by code (IK legs with planted paws, fur strands on rigid parts), so every contact is solved, not tuned.

  ~/blendervenv/bin/python gojo_vs_023.py -- check|preview|motion|final OUT MODELS [frames | a-b]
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
BLUE, RED = (0.12, 0.38, 1.0), (1.0, 0.07, 0.04)
FIRE = (1.0, 0.17, 0.015)
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
rng = random.Random(23); nr = np.random.default_rng(23)
UP = Vector((0, 0, 1))

# ---------------------------------------------------------------- timing (30 fps)
LINE1 = 42                      # "Don't look in its eyes? No problem."
BURN1 = 106                     # the right wall starts to burn
STARE = 204                     # it stops and stares
LINE2 = 238                     # "Stare all you want."
BITES = [290, 305, 318]         # teeth on Infinity
REAR0, REAR1 = 326, 350         # it rears up over him, paws on Infinity
PUNCH = 370
LINE3 = 380                     # "Bad dog."
FLEE = 402; BURN2 = 416         # into the back wall
CROSS0, CROSS1 = 438, 466       # across the corridor behind him
BURN3 = 466; BURST = 470        # out of the wall at his back
TT = 472                        # he turns
KICK = 500
LAND = 526
R_CH, LINE4, R_GO, R_HIT = 540, 545, 572, 580     # Red: "Go lie down!"
SLAM = 594
RISE = 612; BURN4 = 640         # it slinks into the wall
LINE5 = 634                     # "Come here, boy."
B_CH, B_GO, B_ON = 640, 662, 670                  # Blue
HANG = 700                      # it hangs in front of him
PLUG = 726
DROP = 740; SIT = 760
LINE6 = 748                     # "Good boy."
AFTER, FINAL = 780, 808         # he never looked / the dog and us
HEAT0, OUTB = 822, 856          # the plugs glow, burn out
END = 912
S.render.fps = 30; S.frame_start, S.frame_end = 0, END
INF_R = 0.66
WX, BY, CW = 7.0, 2.3, 1.9      # end walls at x = +-WX, back wall at y = BY, back corridor half width CW

# ---------------------------------------------------------------- Gojo
G = K.Hero(os.path.join(MODELS, "gojo", "gojo.fbx"), 1.9, "Gojo")
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot", "LeftArm", "RightArm"]
if "mixamorig:LeftHandMiddle2" in G.bname: TRACK += ["LeftHandMiddle2", "RightHandMiddle2"]
SEQ = M.Seq(A, G.src, base="Idle_Loop")
def play_hit(key, hit, **kw):
    nm, _, st = key.partition("@")
    SEQ.play(key, hit - round(M.contact(nm, st or None)), mirror=False, **kw); return SEQ.items[-1]
play_hit("mc_straight_r@anime", PUNCH, blend_in=8, blend_out=26)
play_hit("mc_high_kick_r@anime", KICK, blend_in=9, blend_out=12)
play_hit("mc_jab_l@anime", PLUG, blend_in=8, blend_out=12)
def cast(ch, go, stop):         # charge in the hand, throw, hold, let go
    return [(L.clip(A["Spell_Simple_Enter"], ch), lambda t: env(t, ch - 2, ch + 4, ch + 11, ch + 13)),
            (L.clip(A["Spell_Simple_Idle_Loop"], ch + 12, loop=True), lambda t: env(t, ch + 10, ch + 13, go - 3, go)),
            (L.clip(A["Spell_Simple_Shoot"], go - 3), lambda t: env(t, go - 3, go, go + 14, stop))]
WIN = 36
HB = SEQ.layers + [(L.clip(A["Walk_Loop"], 0, loop=True), lambda t: 1 - sm((t - WIN + 6) / 10))] + cast(R_CH, R_GO, R_GO + 28) + cast(B_CH, B_GO, B_GO + 34)
LOOKS = ((BURN2 + 6, BURN2 + 20, 0, 0.55), (CROSS0 + 2, CROSS1 - 4, 0.55, 0.05))
FACE_R = PI / 2                  # he faces +X, then turns through the camera's side to -X
def g_yaw(t):
    y = FACE_R - PI * sm((t - TT) / 15)
    for a, b, y0, y1 in LOOKS:
        if a <= t: y_ = lerp(y0, y1, sm((t - a) / (b - a)))
    return y + (y_ * (1 - sm((t - TT) / 8)) if t >= LOOKS[0][0] else 0)
def g_path(t):                   # the ground his moves cover runs along the way he faces
    c0 = SEQ.carry(min(t, TT)); off = Matrix.Rotation(FACE_R, 3, "Z") @ c0
    if t > TT: off = off + Matrix.Rotation(-FACE_R, 3, "Z") @ (SEQ.carry(t) - c0)
    return -1.5 * (1 - clamp(t / WIN)) + off.x, off.y, 0, g_yaw(t)
G.drive(HB, g_path, END, track=TRACK)
GT = G.track; GH = GT["Head"]
HANDK = "LeftHandMiddle2" if "LeftHandMiddle2" in GT else "LeftHand"
def fwd(t): y = g_yaw(t); return Vector((math.sin(y), -math.cos(y), 0))
HAND = {t: GT[HANDK][t] + fwd(t) * .13 + UP * .02 for t in range(END + 1)}
CEN = lambda t: Vector((GT["Hips"][t].x, GT["Hips"][t].y, 1.0))
LIMBS = ("LeftHand", "RightHand", "LeftFoot", "RightFoot")
def limb_at(h): return max(LIMBS, key=lambda k: GT[k][h].dot(fwd(h)))
P_PUNCH, P_KICK, P_PLUG = (GT[limb_at(h)][h].copy() for h in (PUNCH, KICK, PLUG))
for nm, h, p in (("punch", PUNCH, P_PUNCH), ("kick", KICK, P_KICK), ("plug", PLUG, P_PLUG)): print("strike", nm, limb_at(h), [round(v, 2) for v in p], "head", [round(v, 2) for v in GH[h]])

# ---------------------------------------------------------------- shared mesh / key helpers (from gojo_vs_178.py)
def cone_mesh(nm, r1, r2, mat, seg=20):                 # a limb from (0,0,0) to (0,0,1), rounded a little in the middle
    bm = bmesh.new(); prev = None
    prof = [(0, r1), (0.12, r1 * 1.02), (0.35, lerp(r1, r2, 0.3) * 1.06), (0.65, lerp(r1, r2, 0.62) * 1.03), (0.9, lerp(r1, r2, 0.92)), (1, r2)]
    for z, r in prof:
        ring = [bm.verts.new((r * math.cos(2 * PI * i / seg), r * math.sin(2 * PI * i / seg), z)) for i in range(seg)]
        if prev:
            for i in range(seg): bm.faces.new((prev[i], prev[(i + 1) % seg], ring[(i + 1) % seg], ring[i]))
        else: bm.faces.new(ring[::-1])
        prev = ring
    bm.faces.new(prev); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    me.materials.append(mat); return me
def ball_mesh(nm, r, mat):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); return me
def seg_m(a, b, w=1.0):
    d = b - a; ln = max(d.length, 1e-4); return a, d.to_track_quat("Z", "Y"), Vector((w, w, ln))
def ik(s, t, la, lb, pole):
    dv = t - s; d = clamp(dv.length, abs(la - lb) + 1e-3, (la + lb) * .995); dv = dv.normalized()
    al = (la * la - lb * lb + d * d) / (2 * d); hh = math.sqrt(max(la * la - al * al, 0)); p = pole - dv * pole.dot(dv)
    p = p.normalized() if p.length > 1e-4 else Vector((0, 1, 0))
    return s + dv * al + p * hh, s + dv * d

def set_keys(obj, tracks, f0):
    """fast keying: tracks {(data_path, n): [values per frame]}; every key steps (constant)"""
    for (path, n), vals in tracks.items(): obj.keyframe_insert(path, frame=f0)
    cb = obj.animation_data.action.layers[0].strips[0].channelbags[0]
    for (path, n), vals in tracks.items():
        for j in range(n):
            fc = next(c for c in cb.fcurves if c.data_path == path and c.array_index == j)
            kp = fc.keyframe_points; kp.add(len(vals) - len(kp))
            co = [0.0] * (2 * len(vals)); co[0::2] = range(f0, f0 + len(vals)); co[1::2] = [float(v[j]) if n > 1 else float(v) for v in vals]
            kp.foreach_set("co", co); kp.foreach_set("interpolation", [1] * len(vals)); fc.update()      # 1 = linear (motion blur needs it)
def vis_keys(o, vis):                                   # vis: {frame: bool}: keys only where it changes
    last = None
    for t in sorted(vis):
        if vis[t] != last: o.hide_render = not vis[t]; o.hide_viewport = not vis[t]; o.keyframe_insert("hide_render", frame=t); o.keyframe_insert("hide_viewport", frame=t); last = vis[t]


def streak(nm, pts, w, mat):
    cu = bpy.data.curves.new(nm, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = w; cu.bevel_resolution = 1; sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, (p, q) in enumerate(zip(sp.points, pts)): p.co = (*q, 1); p.radius = math.sin(PI * (i + .5) / len(pts)) + .05
    o = bpy.data.objects.new(nm, cu); S.collection.objects.link(o); cu.materials.append(mat); return o
def flash_vis(o, a, b): vis_keys(o, {0: False, a: True, b: False})
def burst(nm, c, at, t0, size, energy, dur=14):
    m, st = V.emit_mat(nm, c, transparent_edges=True); o = V.mesh_obj(nm, V.sphere(1, 32), m); o.location = at; ld = bpy.data.lights.new(nm + "L", "POINT"); ld.color = c; ld.shadow_soft_size = .5; lo = bpy.data.objects.new(nm + "L", ld); S.collection.objects.link(lo); lo.location = at + Vector((0, -.7, .2))
    for t in range(max(0, t0 - 1), t0 + dur + 3):
        k = t - t0; o.scale = ((.1 + size * sm(k / (dur * .8))) if k >= 0 else 1e-3,) * 3; st.default_value = (1.3 if size > 1 else .7) * (1 - sm(k / dur)) if k >= 0 else 0; ld.energy = energy * math.exp(-k / 3.5) if k >= 0 else 0
        o.keyframe_insert("scale", frame=t); st.keyframe_insert("default_value", frame=t); ld.keyframe_insert("energy", frame=t)
    ld.energy = 0; ld.keyframe_insert("energy", frame=t0 + dur + 12); vis_keys(o, {0: False, t0: size > .5, t0 + dur: False})      # small ones are light only: the ball hid the contact
def fly(o, t0, v, w, floor, p0=None):                    # ballistic, two bounces, then it lies still
    p = Vector(p0 if p0 is not None else o.location); rot = Vector(o.rotation_euler); v = Vector(v); w = Vector(w)
    o.location = p; o.keyframe_insert("location", frame=t0); o.keyframe_insert("rotation_euler", frame=t0)
    for t in range(t0 + 1, t0 + 60):
        v.z -= .0109; p = p + v; rot = rot + w
        if p.z < floor: p.z = floor; v = Vector((v.x * .5, v.y * .5, abs(v.z) * .3)); w = w * .35
        if t > t0 + 40: v *= 0; w *= 0
        o.location = p; o.rotation_euler = rot; o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_euler", frame=t)
# ---------------------------------------------------------------- the crossroads: two corridors, false doors, no reflective surfaces
cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
def boxo(nm, loc, sc, mat, rot=(0, 0, 0)):
    o = V.mesh_obj(nm, cube, mat, smooth=False); o.location = loc; o.scale = sc; o.rotation_euler = rot; return o
def text(body, loc, size, mat, rot=(PI / 2, 0, 0)):
    cu = bpy.data.curves.new(body, "FONT"); cu.body = body; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    try: cu.font = bpy.data.fonts.load(K.FONT, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new(body, cu); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.data.materials.append(mat); return o
floor_m = K.pbr("Floor", (0.10, 0.108, 0.12), 0.6)
nt = floor_m.node_tree; b = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
br.inputs["Color1"].default_value = (0.115, 0.12, 0.13, 1); br.inputs["Color2"].default_value = (0.09, 0.095, 0.105, 1); br.inputs["Mortar"].default_value = (0.02, 0.022, 0.026, 1)
br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 0.7; br.inputs["Row Height"].default_value = 0.7; br.inputs["Mortar Size"].default_value = 0.008
nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
V.mesh_obj("Floor", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=16), floor_m, smooth=False)
wall_m = K.pbr("Wall", (0.13, 0.145, 0.165), 0.85); trim = K.pbr("Trim", (0.55, 0.33, 0.04), 0.6); dark = K.pbr("DarkM", (0.03, 0.033, 0.04), 0.7)
WH = 3.7
for sx in (-1, 1):
    x0, x1 = CW, WX + 4
    boxo(f"Back{sx}", (sx * (x0 + x1) / 2, BY + .1, WH / 2), (x1 - x0, .2, WH), wall_m); boxo(f"TrimB{sx}", (sx * (x0 + WX) / 2, BY - .01, 1.0), (WX - x0, .03, .1), trim)
    boxo(f"CorS{sx}", (sx * (CW + .1), BY + 4.2, WH / 2), (.2, 8, WH), wall_m); boxo(f"TrimC{sx}", (sx * (CW - .01), BY + 3.4, 1.0), (.03, 6.6, .1), trim)
    boxo(f"End{sx}", (sx * (WX + .1), -2.5, WH / 2), (.2, 9.6, WH), wall_m); boxo(f"TrimE{sx}", (sx * (WX - .01), -2.5, 1.0), (.03, 9.6, .1), trim)
    boxo(f"Pillar{sx}", (sx * (CW + .02), BY - .02, WH / 2), (.16, .16, WH), dark)
    for k in range(3): boxo(f"Seam{sx}{k}", (sx * (3.1 + k * 1.5), BY - .005, WH / 2), (.02, .02, WH), dark)
boxo("CorEnd", (0, BY + 6.8, WH / 2), (4, .2, WH), wall_m); boxo("CorDoor", (0, BY + 6.66, 1.15), (1.5, .08, 2.3), dark); text("FALSE DOOR", (0, BY + 6.6, 2.55), .22, K.pbr("Paint2", (.6, .62, .65), .7))
boxo("Lintel", (0, BY + .05, 3.3), (CW * 2, .2, .8), wall_m); boxo("Ceil", (0, -1.0, WH + .05), (24, 20.6, .1), dark)
sr, sw_ = K.pbr("SignRed", (0.35, 0.015, 0.015), 0.6), K.pbr("SignW", (0.85, 0.85, 0.85), 0.6)
boxo("Sign1", (0, BY - .07, 3.2), (3.3, .03, .42), sr); text("NO MIRRORS  NO SCREENS", (0, BY - .095, 3.2), .21, sw_)
boxo("Sign2", (3.75, BY - .03, 2.45), (2.3, .03, .62), sr); text("DO NOT LOOK\nIN ITS EYES", (3.75, BY - .055, 2.52), .22, sw_)
text("SCP-023", (-3.7, BY - .03, 2.5), .42, K.pbr("Paint", (.5, .52, .55), .7))
tube_m, tube_s = V.emit_mat("Tube", (0.85, 0.92, 1.0)); tube_s.default_value = 5
for x, y in ((-4.6, .4), (0, .4), (4.6, .4), (0, 5.2)): boxo(f"Tube{x}{y}", (x, y, WH - .04), (1.3, .2, .05), tube_m)
wd = bpy.data.worlds.new("W"); S.world = wd; wd.node_tree.nodes["Background"].inputs[0].default_value = (0.014, 0.016, 0.022, 1)
for nm, loc, rot, e, c, size in (("Key", (-2.6, -4.4, 3.5), (52, 0, -30), 300, (0.82, 0.9, 1.0), 2.5), ("Top", (0, .3, 3.6), (0, 0, 0), 170, (0.88, 0.94, 1.0), 4), ("TopL", (-4.8, .2, 3.6), (0, 0, 0), 150, (0.8, 0.9, 1.0), 3), ("TopR", (4.8, .2, 3.6), (0, 0, 0), 150, (0.8, 0.9, 1.0), 3),
                                 ("Fill", (3.8, -4.6, 2.0), (74, 0, 40), 170, (0.8, 0.86, 1.0), 4), ("RimL", (-1.6, 2.1, 3.3), (-55, 0, 160), 170, (0.55, 0.7, 1.0), 3), ("RimR", (1.6, 2.1, 3.3), (-55, 0, 200), 170, (0.55, 0.7, 1.0), 3), ("Cor", (0, 5.0, 3.5), (0, 0, 0), 150, (0.7, 0.85, 1.0), 2)):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c
    o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(v) for v in rot]
    K.LIGHTS.append((ld, ld.energy))
def lights(t):                                          # the tubes sag when it comes through, and at the end
    f = 1 - .3 * env(t, BURN1, BURN1 + 8, PLUG, PLUG + 14)
    for q in (BURN1 + 4, BURN2, BURN3): f -= (.35 + .2 * math.sin(t * 2.4)) * env(t, q - 4, q, q + 8, q + 20)
    f -= .35 * env(t, CROSS0 - 6, CROSS0, CROSS1, CROSS1 + 8) + .35 * env(t, R_GO - 20, R_GO - 6, R_HIT, R_HIT + 8) + .12 * env(t, B_GO - 14, B_GO, B_ON + 6, HANG) + .6 * sm((t - HEAT0) / (OUTB - HEAT0))
    return max(.12, f)
K.key_lights(lights, END, tube_s, 5)

# ---------------------------------------------------------------- the dog: 1.5 m at the shoulder. Local frame: -Y ahead, Z up
FURM = K.pbr("Fur", (.013, .013, .016), .62); FURM.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .22
UNDER = K.pbr("Under", (.006, .006, .008), .95); NOSE = K.pbr("Nose", (.008, .008, .009), .3); TOOTH = K.pbr("Tooth", (.82, .76, .6), .35); GUM = K.pbr("Gum", (.16, .02, .018), .4); SOCK = K.pbr("Sock", (.004, .002, .002), 1)
EYE_M, EYE_S = V.emit_mat("DogEye", (1.0, .13, .004)); PLUGM = K.pbr("Rubber", (.05, .055, .065), .55)
_pi = PLUGM.node_tree.nodes["Principled BSDF"].inputs; _pi["Emission Color"].default_value = (1, .16, .015, 1); HEAT_S = _pi["Emission Strength"]
def ellm(nm, r, c, mat, rot=0.0, seg=28):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1); bm.transform(Matrix.Translation(c) @ Matrix.Rotation(rot, 4, "X") @ Matrix.Diagonal((*r, 1)))
    me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(mat); return me
def join(nm, ms):               # several meshes in one, materials kept
    bm = bmesh.new(); mats = []; me = bpy.data.meshes.new(nm)
    for m in ms:
        n = len(bm.faces); bm.from_mesh(m); bm.faces.ensure_lookup_table(); mt = m.materials[0]
        if mt not in mats: mats.append(mt); me.materials.append(mt)
        for f in bm.faces[n:]: f.material_index = mats.index(mt)
    bm.to_mesh(me); bm.free(); return me
def strands(nm, p, d, ln, w, droop=.25):
    """fur: n tapered, bent three-sided blades. p roots, d unit directions, ln lengths (numpy)"""
    n = len(p); d = d / np.linalg.norm(d, axis=1, keepdims=True); a = np.cross(d, nr.normal(size=(n, 3))); a /= np.linalg.norm(a, axis=1, keepdims=True); b_ = np.cross(d, a); w = np.broadcast_to(np.asarray(w, float), n)[:, None]; ln = ln[:, None]
    vs = np.empty((n, 7, 3)); down = np.array([0, .25, -1.0]) * droop
    for i in range(3):
        o = a * math.cos(2.094 * i) + b_ * math.sin(2.094 * i); vs[:, i] = p + o * w; vs[:, 3 + i] = p + d * ln * .5 + down * ln * .12 + o * w * .72
    vs[:, 6] = p + d * ln + down * ln * .5
    f3 = np.array([[3, 4, 6], [4, 5, 6], [5, 3, 6]]); f4 = np.array([[0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]]); off = (np.arange(n) * 7)[:, None, None]
    me = bpy.data.meshes.new(nm); me.from_pydata(vs.reshape(-1, 3).tolist(), [], (f4[None] + off).reshape(-1, 4).tolist() + (f3[None] + off).reshape(-1, 3).tolist()); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(FURM); return me
def fur(nm, r, c, n, ln, flow, w=.011, rot=0.0, skip=None, stand=.5, droop=.25):
    """fur all over an ellipsoid (radii r, centre c, tipped by rot about X), combed along `flow`"""
    u = nr.normal(size=(n * 2, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True); r = np.array(r); R = np.array(Matrix.Rotation(rot, 3, "X"))
    p = (u * r * .96) @ R.T + np.array(c); nn = (u / r); nn /= np.linalg.norm(nn, axis=1, keepdims=True); nn = nn @ R.T
    k = np.ones(len(p), bool) if skip is None else ~skip(p); p, nn = p[k][:n], nn[k][:n]
    clump = np.sin(p @ np.array([31., 17., 23.]) + 4 * np.sin(p @ np.array([9., 21., 13.])))[:, None]                     # locks: neighbours lean the same way
    d = nn * stand + np.array(flow) + nr.normal(size=p.shape) * .16 + clump * np.array([.16, .05, .1]); return strands(nm, p, d, ln * nr.uniform(.6, 1.35, len(p)), w * nr.uniform(.7, 1.3, len(p)), droop)
def tooth(x, y, z, ln, up=False, r=.011):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, segments=10, radius1=r, radius2=.0008, depth=ln, cap_ends=True); bm.transform(Matrix.Translation((x, y, z + (ln / 2 if up else -ln / 2))) @ (Matrix() if up else Matrix.Rotation(PI, 4, "X")))
    me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(TOOTH); return me
def taper(nm, a, b_, r1, r2, mat, sx=1.0, sz=1.0):      # a tapered snout / jaw piece from a to b
    me = cone_mesh(nm, r1, r2, mat, 24); d = Vector(b_) - Vector(a); me.transform(Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((sx, sz, d.length, 1))); return me
PART = {}
bk = (0, .95, -.3)                                      # fur flows backwards and down
PART["chest"] = join("chest", [ellm("a", (.27, .47, .35), (0, -.34, 1.14), UNDER), ellm("b", (.23, .5, .28), (0, .08, 1.14), UNDER),
    fur("f1", (.28, .49, .36), (0, -.34, 1.14), 5200, .17, bk), fur("f2", (.24, .52, .29), (0, .08, 1.14), 3600, .17, bk),
    fur("ridge", (.10, .62, .1), (0, -.1, 1.41), 1100, .22, (0, .7, .5), .012, droop=.1), fur("belly", (.17, .55, .12), (0, -.15, .86), 900, .2, (0, .45, -.8), .011)])
PART["hips"] = join("hips", [ellm("a", (.24, .36, .29), (0, .56, 1.12), UNDER), fur("f", (.25, .38, .3), (0, .56, 1.12), 3400, .18, (0, .85, -.5)), fur("r", (.1, .35, .08), (0, .5, 1.36), 500, .2, (0, .8, .3), .012, droop=.1)])
PART["neck"] = join("neck", [ellm("a", (.19, .34, .23), (0, -.14, .15), UNDER, .85), fur("f", (.21, .36, .25), (0, -.14, .15), 4600, .22, (0, .75, -.55), .012, .85), fur("ruff", (.2, .16, .22), (0, .0, .0), 1500, .26, (0, .6, -.7), .012)])
face_skip = lambda p: (p[:, 1] < -.1)
def brow(sx):                    # low on the inside: it always looks angry
    m = ellm("brow", (.056, .045, .021), (0, 0, 0), UNDER, .3); m.transform(Matrix.Translation((sx * .068, -.128, .078)) @ Matrix.Rotation(-.42 * sx, 4, "Y")); return m
hd_ = [ellm("sk", (.135, .175, .135), (0, 0, 0), UNDER), taper("sn", (0, -.1, -.03), (0, -.41, -.065), .092, .05, UNDER, 1, .86), ellm("ns", (.036, .03, .028), (0, -.425, -.045), NOSE),
       fur("f", (.14, .18, .14), (0, 0, 0), 2300, .105, (0, .95, .0), .008, skip=lambda p: (p[:, 1] < -.1) & (np.abs(p[:, 0]) < .115) & (p[:, 2] < .1)), fur("ck", (.13, .12, .14), (0, .0, -.05), 900, .16, (0, .7, -.6), .01, skip=face_skip)]
n_ = 2600; a_ = nr.uniform(0, 1, n_); th_ = nr.uniform(-.35 * PI, 1.35 * PI, n_); rr = .09 * (1 - a_) + .05 * a_; pp = np.stack([rr * np.cos(th_), -.1 - a_ * .3, -.03 - a_ * .035 + .86 * rr * np.sin(th_)], 1); dd = np.stack([np.cos(th_) * .45, np.ones(n_) * .95, np.sin(th_) * .45], 1)
hd_.append(strands("snf", pp, dd + nr.normal(size=pp.shape) * .1, nr.uniform(.02, .045, n_), .004, .1))
for sx in (-1, 1):
    e_ = taper("ear", (sx * .085, .02, .09), (sx * .135, .07, .285), .055, .008, UNDER, 1, .5); hd_.append(e_)
    n_ = 420; a_ = nr.uniform(0, 1, n_); pp = np.stack([sx * (.085 + .05 * a_) + nr.uniform(-1, 1, n_) * .045 * (1 - a_), .02 + .05 * a_ + nr.uniform(-1, 1, n_) * .022 * (1 - a_), .09 + .19 * a_], 1); hd_.append(strands("ef", pp, np.array([sx * .3, .45, .8]) + nr.normal(size=pp.shape) * .3, nr.uniform(.04, .08, n_), .006, .1))
    hd_.append(ellm("sock", (.04, .03, .034), (sx * .068, -.128, .038), SOCK)); hd_.append(brow(sx))
    n_ = 260; pp = np.stack([sx * .066 + nr.uniform(-1, 1, n_) * .045, -.128 + nr.uniform(-1, 1, n_) * .035, np.full(n_, .092)], 1); hd_.append(strands("bf", pp, np.array([sx * .25, .5, .55]) + nr.normal(size=pp.shape) * .2, nr.uniform(.03, .06, n_), .005, .1))
    for i in range(8):                                  # upper teeth: a fang near the front, slicing teeth behind it
        u = i / 7; hd_.append(tooth(sx * lerp(.076, .03, u ** 1.4), lerp(-.17, -.395, u), lerp(-.085, -.092, u), (.03, .034, .036, .034, .036, .095, .034, .03)[i], r=.0145 if i == 5 else .0095))
hd_.append(taper("gumU", (0, -.13, -.078), (0, -.4, -.088), .075, .036, GUM, 1, .22)); PART["head"] = join("head", hd_)
jw = [taper("j", (0, .02, -.03), (0, -.27, -.022), .072, .036, UNDER, 1, .5), taper("g", (0, 0, .0), (0, -.265, .006), .062, .03, GUM, 1, .2), ellm("tongue", (.03, .12, .01), (0, -.13, .016), K.pbr("Tongue", (.3, .035, .03), .3))]
for sx in (-1, 1):
    for i in range(7): u = i / 6; jw.append(tooth(sx * lerp(.066, .024, u ** 1.4), lerp(-.06, -.262, u), .004, (.026, .03, .03, .03, .03, .078, .026)[i], True, .0125 if i == 5 else .0085))
n_ = 700; a_ = nr.uniform(0, 1, n_); pp = np.stack([nr.uniform(-1, 1, n_) * lerp(.065, .03, a_), .02 - .28 * a_, np.full(n_, -.045)], 1); jw.append(strands("jf", pp, np.array([0, .6, -.7]) + nr.normal(size=pp.shape) * .25, nr.uniform(.04, .1, n_), .007)); PART["jaw"] = join("jaw", jw)
n_ = 1500; a_ = nr.uniform(0, 1, n_) ** .8; pp = np.stack([nr.uniform(-1, 1, n_) * .035, a_ * .62, -a_ * .3 * a_], 1); PART["tail"] = join("tail", [taper("tc", (0, 0, 0), (0, .55, -.22), .05, .012, UNDER), strands("tf", pp, np.stack([nr.normal(size=n_) * .45, np.full(n_, .8), nr.normal(size=n_) * .45 - .25], 1), nr.uniform(.12, .24, n_) * (1.1 - .3 * a_), .011)])
def limb(nm, r1, r2, n, ln):                            # unit limb along +Z (scaled to length), with fur that hangs towards the paw
    a_ = nr.uniform(0, .97, n); th_ = nr.uniform(0, 2 * PI, n); r_ = r1 + (r2 - r1) * a_; pp = np.stack([r_ * np.cos(th_), r_ * np.sin(th_), a_], 1); dd = np.stack([np.cos(th_) * .5, np.sin(th_) * .5, np.full(n, 1.0)], 1)
    f = strands("lf", pp, dd + nr.normal(size=pp.shape) * .15, nr.uniform(.6, 1.3, n) * ln, .010, 0); co = np.empty(len(f.vertices) * 3); f.vertices.foreach_get("co", co); co = co.reshape(-1, 3); base = np.repeat(pp[:, 2], 7); co[:, 2] = base + (co[:, 2] - base) / .45; f.vertices.foreach_set("co", co.ravel()); return join(nm, [cone_mesh("lc", r1, r2, UNDER), f])
PART["fup"] = limb("fup", .115, .07, 800, .12); PART["flo"] = limb("flo", .07, .045, 600, .1); PART["hup"] = limb("hup", .15, .08, 1000, .13); PART["hlo"] = limb("hlo", .08, .045, 600, .1); PART["pst"] = limb("pst", .045, .05, 260, .05)
toe = [ellm("pw", (.062, .085, .042), (0, -.035, 0), UNDER), fur("pf", (.064, .09, .045), (0, -.035, .005), 420, .05, (0, .5, -.1), .007)]
for k in range(4): x = (k - 1.5) * .032; toe += [ellm("to", (.019, .034, .024), (x, -.105 + .012 * abs(k - 1.5), -.008), UNDER, seg=14), taper("cl", (x, -.125 + .012 * abs(k - 1.5), -.004), (x * 1.1, -.172 + .012 * abs(k - 1.5), -.03), .009, .001, NOSE)]
PART["paw"] = join("paw", toe)
PART["eye"] = ellm("eye", (.029, .02, .02), (0, 0, 0), EYE_M); PART["plug"] = ellm("plug", (.037, .034, .037), (0, 0, 0), PLUGM)
EYEP = [Vector((sx * .070, -.150, .040)) for sx in (-1, 1)]
LEGS = [("f", -1, -.52), ("f", 1, -.52), ("h", -1, .60), ("h", 1, .60)]
NAMES = ["chest", "hips", "neck", "head", "jaw", "tail", "eye0", "eye1", "plug0", "plug1"] + [f"{p}{i}" for i in range(4) for p in ("up", "lo", "pst", "paw")]
def mesh_name(n): return n.rstrip("0123") if n[:2] not in ("up", "lo") else LEGS[int(n[-1])][0] + n[:2]

# ---- parameters over time: {name: [(frame, value)]}, eased between keys
P0 = dict(x=0., y=0., z=0., yaw=0., pitch=0., roll=0., crouch=0., flex=0., neckP=.2, neckY=0., headP=.05, headY=0., headR=0., jaw=.12, air=0., tuck=0., paws=0., gal=0., walk=0., freq=.03, tail=0., wag=0., breathe=1., sit=0.)
TH = {k: [(0, v)] for k, v in P0.items()}
def val(n, t):
    ks = TH[n]
    if t <= ks[0][0]: return ks[0][1]
    for (a, x), (b_, y) in zip(ks, ks[1:]):
        if t <= b_: return lerp(x, y, sm((t - a) / max(1, b_ - a)))
    return ks[-1][1]
def key(t, slow=False, **kw):    # a value holds until 14 frames before its next key (x, y, walk and slow=True ease all the way)
    for n, v in kw.items():
        a, x = TH[n][-1]
        if t - a > 14 and not slow and n not in ("x", "y", "walk"): TH[n].append((t - 14, x))
        TH[n].append((t, v)); TH[n].sort(key=lambda q: q[0])
def jump(t, **kw):               # a hard change (hidden by a wall or a cut)
    for n, v in kw.items(): TH[n] += [(t - 1, TH[n][-1][1]), (t, v)]
def at(t): return {n: val(n, t) for n in TH}
Rx, Rz, Ry, Tr = (lambda a: Matrix.Rotation(a, 4, "X")), (lambda a: Matrix.Rotation(a, 4, "Z")), (lambda a: Matrix.Rotation(a, 4, "Y")), Matrix.Translation
HIPP, MIDP = Vector((0, .58, 1.10)), Vector((0, .15, 1.15))
def body_m(p, t=0):
    """world matrices of the rigid parts for one set of parameters"""
    osc = p["_ph"] * 2 * PI if "_ph" in p else 0; g = p["gal"]; w = p["walk"]
    pitch = p["pitch"] + .15 * g * math.sin(osc); bob = .05 * g * math.sin(osc + 1.2) + .018 * w * math.sin(osc * 2) + .006 * p["breathe"] * math.sin(t * .09); flex = p["flex"] + .28 * g * math.sin(osc + .6)
    root = Tr((p["x"], p["y"], p["z"])) @ Rz(p["yaw"])
    B = root @ Tr((0, 0, bob - p["crouch"])) @ Tr(HIPP) @ Rx(pitch) @ Tr(-HIPP) @ Tr((0, 0, 1.12)) @ Ry(p["roll"]) @ Tr((0, 0, -1.12))
    H = B @ Tr(MIDP) @ Rx(-flex) @ Tr(-MIDP); N = B @ Tr((0, -.60, 1.28)) @ Rz(p["neckY"]) @ Rx(p["neckP"] - pitch * .5 - .5 * flex * g); HD = N @ Tr((0, -.36, .40)) @ Rz(p["headY"]) @ Rx(p["headP"] - .3 * (pitch - p["pitch"])) @ Ry(p["headR"])
    J = HD @ Tr((0, -.09, -.095)) @ Rx(p["jaw"]); TL = H @ Tr((0, .86, 1.26)) @ Rz(p["wag"] * math.sin(t * .75)) @ Rx(-p["tail"] - .35)
    return dict(root=root, chest=B, hips=H, neck=N, head=HD, jaw=J, tail=TL)
def headpt(p, l): return body_m(p)["head"] @ Vector(l)
SNOUT, CHIN, MUZZLE = (0, -.43, -.05), (0, -.24, -.14), (0, -.40, -.09)
def aim(t, local, target, **fixed):
    """neckP and x, y so that head point `local` is at `target` at frame t (the other parameters as keyed or given)"""
    p = at(t); p.update(fixed); lo, hi = -.9, 1.5
    for _ in range(40):
        m = (lo + hi) / 2; p["neckP"] = m
        if headpt(p, local).z > target.z: lo = m
        else: hi = m
    q = headpt(p, local); p["x"] += target.x - q.x; p["y"] += target.y - q.y; q = headpt(p, local)
    if (q - target).length > .03: print(f"  aim @{t}: {(q - target).length:.2f} m off")
    return dict(x=p["x"], y=p["y"], neckP=p["neckP"], **fixed)

# ---- the beats
YL, YR = -PI / 2, PI / 2         # facing -X (it stands right of him) / facing +X (left of him)
shR = lambda h, z, dy=0: Vector((CEN(h).x + INF_R, CEN(h).y + dy, z))
key(0, x=9.4, y=-.1, yaw=YL, walk=1, freq=.034, neckP=.62, headP=-.32, jaw=.1); key(BURN1, x=9.4)
key(STARE, x=3.35, walk=1); key(STARE + 10, walk=.0)
key(STARE - 12, neckP=.62, headP=-.32); key(STARE + 14, neckP=.8, headP=-.5, jaw=.3); key(LINE2, neckP=.72, headP=-.42, jaw=.16, headR=.0); key(LINE2 + 24, headR=.28, x=3.35); key(272, headR=0., x=3.35, crouch=0., jaw=.2)
key(281, x=3.55, crouch=.2, pitch=.05, neckP=.75, jaw=.3, gal=0); key(284, jaw=.75)
for k, (h, z, dy, r) in enumerate(zip(BITES, (1.62, 1.35, 1.72), (-.02, -.12, .1), (.1, -.5, .45))):
    a = aim(h, SNOUT, shR(h, z, dy), crouch=.02, pitch=-.06 * (k != 1), headR=r, headP=.1, jaw=.12); key(h, **a); key(h + 2, **a)
    if k < 2: key(h + 8, x=a["x"] + .3, y=a["y"], jaw=.8, neckP=a["neckP"] - .25, headR=r * .3)
key(REAR0 - 2, jaw=.5, crouch=.12)
key(REAR0 + 12, pitch=-.86, crouch=.05, x=1.80, y=-.02, paws=1, neckP=.95, headP=.32, jaw=.75, headR=0, tail=.2); key(REAR1, pitch=-.90, x=1.74, y=-.02, paws=1, neckP=1.05, headP=.45, jaw=.3); key(REAR1 - 6, jaw=.85)
a = aim(PUNCH, (0, -.40, -.03), P_PUNCH + Vector((.05, .0, .02)), pitch=.0, headR=.0, headP=.1, jaw=.35, crouch=.06, paws=0, tail=0); key(PUNCH - 3, **{**a, "x": a["x"] + .14, "jaw": .75}); key(PUNCH, **a); key(PUNCH + 1, **a, headY=0, neckY=0)
key(PUNCH + 5, x=a["x"] + .5, headY=1.0, headR=.5, neckY=.45, neckP=.5, jaw=.5, pitch=-.1); key(PUNCH + 16, x=a["x"] + 1.75, headY=.6, neckY=.25, neckP=.95, headP=.1, pitch=.04, crouch=.12, headR=.2, jaw=.2)
for i, q in enumerate((388, 391, 394, 397)): key(q, headR=(.5, -.5, .4, 0)[i])
XF = a["x"] + 1.75; key(400, headY=0, neckY=0, x=XF, y=a["y"], yaw=YL, neckP=.6, headP=-.2, crouch=.04, gal=0, freq=.034); key(403, freq=.075); key(408, gal=.8)
key(414, yaw=-PI, x=XF + .25, y=.35); key(434, x=XF + .3, y=5.2, jaw=.2, gal=1, freq=.075)
jump(435, x=3.4, y=4.7, yaw=YL, neckP=.45, headP=-.1); key(CROSS0, x=3.4, y=4.7); key(CROSS1, x=-3.4, y=4.7, yaw=YL)
jump(CROSS1 + 1, x=-9.2, y=1.25, yaw=1.38, neckP=.5, headP=-.1, gal=1); key(BURST, x=-9.0, y=1.25, jaw=.3); key(BURST + 1, freq=.075)
a = aim(KICK, CHIN, P_KICK + Vector((-.04, 0, .05)), pitch=-.22, z=.22, headP=-.05, jaw=.7, yaw=YR); key(KICK - 11, z=0, pitch=0, air=0, gal=1); key(KICK - 5, gal=0, air=1, tuck=.1, jaw=.8); key(KICK, **a, air=1); key(KICK + 1, **a)
key(KICK + 11, headP=-.7, neckP=-.05, jaw=.1, x=a["x"] - .75, z=.6, pitch=-.5, tuck=.4); key(KICK + 17, x=-4.0, z=.62, pitch=-.38, headP=-.6, neckP=.1); key(LAND, x=-4.7, z=0, pitch=.08, crouch=.3, air=0, neckP=.8, headP=-.3, tuck=.6, jaw=.2, y=0.); key(LAND - 3, air=1); key(LAND + 10, x=-5.0, crouch=.12, pitch=0, jaw=.5, freq=.04)
key(552, x=-5.0, jaw=.3, crouch=.1, neckP=.7, headP=-.38, gal=0); key(560, crouch=.2, freq=.075, gal=.5); key(R_HIT, x=-3.05, crouch=0, gal=1, neckP=.4, headP=-.05, jaw=.8, z=0., y=0., tuck=0)
key(R_HIT + 1, gal=0, air=0); key(R_HIT + 4, air=1, z=.35, pitch=-.45, headP=.4, neckP=.9, tuck=.0); key(SLAM, x=-WX + 1.15, z=.62, pitch=-.75, crouch=0, jaw=.7, headP=-.5, neckP=.1, y=-.6); key(SLAM + 1, x=-WX + 1.15, y=-.6)
key(SLAM + 1, slow=True, roll=0, headY=0); key(SLAM + 21, slow=True, z=-.80, pitch=0, roll=1.42, air=1, tuck=.55, x=-WX + 1.4, neckP=.25, headP=-.1, jaw=.25, headY=0); 
key(RISE + 4, z=-.80, roll=1.42, air=1, tuck=.55, neckP=.35, headP=-.05, jaw=.2, x=-WX + 1.4); key(RISE + 15, z=0, roll=0, air=0, tuck=.8, crouch=.3, neckP=.9, headP=-.3, yaw=YR)
key(RISE + 14, freq=.05, walk=1); key(RISE + 46, slow=True, yaw=YR + PI, crouch=.1); key(RISE + 26, x=-WX + 1.4); key(B_ON, x=-WX + .35, neckP=.7, headP=-.2, crouch=.12, walk=1, jaw=.1); key(B_ON + 2, walk=0, freq=.02)
key(B_ON + 7, x=-WX + .5, pitch=.12, crouch=.3, neckP=.3, headP=-.4, jaw=.8, air=0); hx = GH[HANG].x
key(B_ON + 7, y=-.6); key(B_ON + 24, x=-3.5, crouch=.2, z=0., air=.0, y=.0, neckP=.35, jaw=.6, tuck=.1); key(B_ON + 9, yaw=YR + PI); key(HANG, z=.42, x=-3.15, air=1, crouch=0, tuck=.3)
a = aim(HANG + 15, SNOUT, Vector((hx - INF_R - .06, .02, 1.56)), yaw=YR + 2 * PI, z=.42, pitch=-.1, headP=.0, jaw=.6, headR=0., tuck=.35, air=1); key(HANG + 15, slow=True, **a); key(HANG + 19, headR=.1, jaw=.15, headY=.0)
eye_mid = tuple((EYEP[0] + EYEP[1]) / 2)
a = aim(PLUG, eye_mid, P_PLUG + Vector((-.03, 0, 0)), yaw=YR + 2 * PI, z=.42, pitch=-.1, headP=.0, jaw=.3, headR=0., tuck=.4); key(PLUG, **a); key(PLUG + 2, **a); key(PLUG + 7, headP=-.4, x=a["x"] - .18, jaw=.65, headR=-.2, z=.42)
key(DROP, z=.42, air=1, pitch=-.08, headR=.15, jaw=.2, headP=-.1, x=a["x"] - .25, y=0.); key(DROP + 8, z=0, air=.0, pitch=.03, crouch=.22, neckP=.55, headP=-.2, freq=.03, tuck=.3); key(DROP + 12, sit=0, crouch=.05)
XS = a["x"] - .3; key(SIT, sit=1, pitch=-.62, crouch=.46, neckP=.95, headP=.05, jaw=.1, x=XS, headR=0, wag=0); key(SIT + 8, wag=.35, headR=.22, jaw=.3); key(AFTER - 4, headR=.22); key(AFTER + 8, headR=-.12, wag=.35)
YE = YR + 2 * PI; jump(FINAL, yaw=YE - PI / 2, headR=0, wag=0, headP=.05, jaw=.1, neckP=.95)      # hidden by the cut: now it faces us
key(FINAL + 7, headR=.16); key(HEAT0 + 4, headR=-.02, jaw=.08, headP=.12); key(OUTB, headR=.0, headP=.2, jaw=.12, neckP=.95); key(OUTB + 7, headP=.02, jaw=.6, neckP=.8); key(END, slow=True, headP=.0, jaw=.42, neckP=.68, headR=.12)
VIS = [(BURN1, 434), (CROSS0, CROSS1), (BURST - 2, END)]
SEG = [0, 435, CROSS1 + 1, R_HIT + 2, SLAM + 16, FINAL]    # the paws start fresh here (hidden, in the air, or at a cut)
seg_of = lambda t: max(k for k, s in enumerate(SEG) if s <= t)
PH = [0.0]
for t in range(1, END + 30): PH.append(PH[-1] + val("freq", t))
def leg_off(i, t): g = sm(val("gal", t) / .5); return lerp((0, .5, .5, 0)[i], (.5, .62, 0, .12)[i], g)
STANCE = .58
def rest_foot(i, p):
    k, sx, y = LEGS[i]; s_ = p["sit"]; r = Rz(p["yaw"])
    l = Vector((sx * (.15 + .05 * s_ * (k == "h")), y + (-.06 if k == "f" else .04 - .42 * s_), .05)); return Vector((p["x"], p["y"], 0)) + r @ (l + Vector((0, (.12 * s_ if k == "f" else 0), 0)))
_PL = {}
def plant(i, c, sg):            # where paw i stands during step c: under the body in the middle of that stance
    if (i, c, sg) not in _PL:
        lo = SEG[sg]; hi = (SEG[sg + 1] if sg + 1 < len(SEG) else END + 1) - 1; fr = [t for t in range(lo, hi + 1) if math.floor(PH[t] + leg_off(i, t)) == c and (PH[t] + leg_off(i, t)) % 1 < STANCE]
        t = fr[len(fr) // 2] if fr else (hi if PH[hi] + leg_off(i, hi) < c + .3 else lo); _PL[(i, c, sg)] = rest_foot(i, at(t))
    return _PL[(i, c, sg)]
def pose(t):
    p = at(t); p["_ph"] = PH[t]; m = body_m(p, t); out = {k: m[k] for k in ("chest", "hips", "neck", "head", "jaw", "tail")}; sg = seg_of(t)
    for i in range(2): out[f"eye{i}"] = m["head"] @ Tr(EYEP[i]); out[f"plug{i}"] = m["head"] @ Tr(EYEP[i] + Vector((0, .008, 0)))
    yw = Rz(p["yaw"]).to_3x3(); back = yw @ Vector((0, 1, 0)); feet = []
    for i, (k, sx, y) in enumerate(LEGS):
        ph = PH[t] + leg_off(i, t); c = math.floor(ph); fr_ = ph - c; a_ = plant(i, c, sg)
        if fr_ < STANCE: ft = a_.copy()
        else: u = (fr_ - STANCE) / (1 - STANCE); b_ = plant(i, c + 1, sg); ds = (b_ - a_).length; ft = a_.lerp(b_, sm(u)); ft.z += min(.3, .32 * ds + .0) * math.sin(PI * u)
        own = m["chest"] if k == "f" else m["hips"]; S_ = own @ Vector((sx * .165, y, 1.06))
        if p["air"] > 0:
            w_ = .06 * math.sin(t * .5 + i * 1.9); st_ = Vector((sx * .17, -1.12 if k == "f" else 1.22, .62 if k == "f" else .52)); tk = Vector((sx * .16, -.72 if k == "f" else .45, .52 if k == "f" else .40)); ft = ft.lerp(own @ (st_.lerp(tk, p["tuck"]) + Vector((0, w_, w_))), p["air"])
        if p["paws"] > 0 and k == "f": tg = Vector((INF_R + .1 + CEN(t).x, sx * -.2 + CEN(t).y, 1.72 + .1 * sx * math.sin(t * .35))); ft = ft.lerp(tg, p["paws"])
        if k == "f": an = ft + UP * .13 + back * .02; kn, a2 = ik(S_, an, .47, .47, (back - UP * .1)); 
        else: an = ft + UP * .30 + back * .14; kn, a2 = ik(S_, an, .43, .43, (-back + UP * .1))
        ft = ft + (a2 - an); ft.z = max(ft.z, .05); feet.append(ft); S1 = S_
        for nm, (q0, q1) in (("up", (S1, kn)), ("lo", (kn, a2)), ("pst", (a2, ft))):
            loc, q, sc = seg_m(q0, q1); out[f"{nm}{i}"] = Matrix.LocRotScale(loc, q, sc)
        up_l = clamp(p["air"] * .8 + (.9 if p["paws"] > 0 and k == "f" else 0) * p["paws"]); out[f"paw{i}"] = Matrix.LocRotScale(ft, Quaternion(Vector((0, 0, 1)), p["yaw"]) @ Quaternion((1, 0, 0), (.9 if p["paws"] < .1 else -1.1) * up_l), None)
    out["_"] = dict(head=m["head"] @ Vector((0, -.1, 0)), snout=m["head"] @ Vector(SNOUT), chest=m["chest"] @ Vector((0, -.35, 1.14)), hip=m["hips"] @ Vector((0, .55, 1.12)), eye=m["head"] @ Vector(eye_mid), chin=m["head"] @ Vector(CHIN), **{f"f{i}": feet[i] for i in range(4)})
    return out
print("posing the dog"); POSES = [pose(t) for t in range(END + 1)]; DT = {k: {t: POSES[t]["_"][k] for t in range(END + 1)} for k in POSES[0]["_"]}
on = lambda t: any(a <= t <= b_ for a, b_ in VIS)
DOG = {}
for n in NAMES:
    o = bpy.data.objects.new("Dog_" + n, PART[mesh_name(n)]); S.collection.objects.link(o); o.rotation_mode = "QUATERNION"; DOG[n] = o; T_ = [p[n].decompose() for p in POSES]; qs = []; lq = None
    for _, q, _ in T_:
        q = q.copy()
        if lq and q.dot(lq) < 0: q.negate()
        qs.append(q); lq = q
    plugged = n.startswith("plug")
    set_keys(o, {("location", 3): [q[0] for q in T_], ("rotation_quaternion", 4): qs, ("scale", 3): [q[2] * (1 - .45 * sm((t - OUTB + 14) / 14) if plugged else 1) for t, q in enumerate(T_)]}, 0)
    vis_keys(o, {t: on(t) and (PLUG <= t < OUTB if plugged else not PLUG <= t < OUTB - 3 if n.startswith("eye") else True) for t in range(END + 1)})
eye_i = lambda t: (1 if t < PLUG else sm((t - OUTB + 3) / 5) * 1.35) * (.9 + .1 * math.sin(t * 1.9) * math.sin(t * .7)) * on(t)
heat = lambda t: sm((t - HEAT0) / (OUTB - HEAT0)) * (.85 + .15 * math.sin(t * 1.3)) if t >= HEAT0 else 0
el = bpy.data.lights.new("EyeL", "POINT"); el.color = (1, .25, .04); el.shadow_soft_size = .06; elo = bpy.data.objects.new("EyeL", el); S.collection.objects.link(elo)
for t in range(END + 1):
    EYE_S.default_value = 9 * eye_i(t); EYE_S.keyframe_insert("default_value", frame=t); HEAT_S.default_value = 9 * heat(t) ** 2; HEAT_S.keyframe_insert("default_value", frame=t)
    elo.location = POSES[t]["head"] @ Vector((0, -.36, .10)); elo.keyframe_insert("location", frame=t); el.energy = 13 * eye_i(t) + 8 * heat(t); el.keyframe_insert("energy", frame=t)
FLM, FLS = V.emit_mat("EyeFlame", (1.0, .16, .012), transparent_edges=True); FLS.default_value = 5      # little flames licking back from the eyes
for i in range(2):
    for k in range(3):
        me = taper("fl", (0, 0, 0), (0, 0, 1), .017, .001, FLM); o = bpy.data.objects.new(f"Flame{i}{k}", me); S.collection.objects.link(o); o.rotation_mode = "QUATERNION"; lo_, qs, sc = [], [], []
        for t in range(END + 1):
            e_ = max(.001, eye_i(t)); a_ = POSES[t]["head"] @ (EYEP[i] + Vector(((k - 1) * .012, .004, .012))); v_ = (DT["head"][max(0, t - 1)] - DT["head"][t]) * 2.2; v_ = v_ if v_.length < .8 else v_.normalized() * .8
            d = (UP * .8 + POSES[t]["head"].to_3x3() @ Vector((((-1, 1)[i]) * .25, .55, 0)) + v_ + Vector((.25 * math.sin(t * .9 + k * 2), 0, 0))).normalized(); ln = (.06 + .045 * math.sin(t * 1.7 + k * 2.4 + i) + .1 * v_.length) * e_; lo_.append(a_); qs.append(d.to_track_quat("Z", "Y")); sc.append(Vector((e_, e_, max(.001, ln))))
        set_keys(o, {("location", 3): lo_, ("rotation_quaternion", 4): qs, ("scale", 3): sc}, 0); vis_keys(o, {t: eye_i(t) > .05 for t in range(END + 1)})

# ---------------------------------------------------------------- fire: burnt holes where it passes, sparks, claw lines
def burn(nm, c, n, t0, r, grow=16, cool=70):
    """a hole burning open in a wall (centre c, normal n): soot, a glowing rim, black inside. It walks through the black."""
    soot = K.pbr(nm + "S", (.01, .009, .008), 1); m, st = V.emit_mat(nm + "E", FIRE); blk = K.pbr(nm + "B", (.002, .0015, .001), 1); blk.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    ph = [rng.uniform(0, 6.28) for _ in range(5)]; shape = lambda a: 1 + .07 * math.sin(3 * a + ph[0]) + .06 * math.sin(5 * a + ph[1]) + .045 * math.sin(9 * a + ph[2]) + .03 * math.sin(17 * a + ph[3]) + .02 * math.sin(29 * a + ph[4])
    n = Vector(n); q = n.to_track_quat("Z", "Y")
    def disc(k, mat, off, j=0.0):
        def b_(bm): bm.faces.new([bm.verts.new((r * (k + j * math.sin(23 * a + ph[1])) * shape(a) * math.cos(a), r * 1.12 * (k + j * math.sin(23 * a + ph[1])) * shape(a) * math.sin(a), 0)) for a in [2 * PI * i / 120 for i in range(120)]])
        o = V.mesh_obj(nm + mat.name, b_, mat, smooth=False); o.location = Vector(c) + n * off; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q; return o
    A_, B_, C_ = disc(1.17, soot, .062, .03), disc(1.0, m, .066), disc(.955, blk, .070, .008); ld = bpy.data.lights.new(nm + "L", "POINT"); ld.color = (1, .3, .06); ld.shadow_soft_size = .4; lo = bpy.data.objects.new(nm + "L", ld); S.collection.objects.link(lo); lo.location = Vector(c) + n * .5
    for t in range(max(0, t0 - 1), END + 1):
        k = clamp((t - t0) / grow); k = 1 - (1 - k) ** 2; g = max(1e-3, k); hot = env(t, t0, t0 + 3, t0 + grow + 10, t0 + grow + cool); w = lerp(.80, 1.0, sm((t - t0) / (grow * 1.3)))
        A_.scale = B_.scale = (g,) * 3; C_.scale = (g * w,) * 3; st.default_value = (7 * hot + .25) * (.85 + .15 * math.sin(t * 1.1 + ph[0])); ld.energy = 170 * hot * (.8 + .2 * math.sin(t * 1.7))
        for o in (A_, B_, C_): o.keyframe_insert("scale", frame=t)
        st.keyframe_insert("default_value", frame=t); ld.keyframe_insert("energy", frame=t)
    ld.energy = 0; ld.keyframe_insert("energy", frame=0)
    for o in (A_, B_, C_): vis_keys(o, {0: False, t0: True})
SPK, SPS = V.emit_mat("Spark", (1.0, .3, .05)); SPS.default_value = 14
spk_me = V.mesh_obj("SparkMesh", cube, SPK, smooth=False); spk_me.hide_render = True
def sparks(at_, t0, n, dr, spread=.05, speed=.07, life=26, spawn=1, size=.012, grav=.0035):
    for j in range(n):
        o = bpy.data.objects.new("Spk", spk_me.data); S.collection.objects.link(o); s0 = t0 + (rng.randint(0, spawn - 1) if spawn > 1 else 0); s0 = min(s0, END - 2); p = (at_(s0) if callable(at_) else Vector(at_)) + Vector([rng.gauss(0, .5) * spread * 6 for _ in range(3)]) * (.35 if callable(at_) else 1)
        v = Vector(dr) * speed * rng.uniform(.4, 1.3) + Vector([rng.gauss(0, 1) for _ in range(3)]) * speed * .45; lf = int(life * rng.uniform(.6, 1.3)); sz = size * rng.uniform(.5, 1.4)
        ls, sc = [], []
        for u in range(lf + 1):
            ls.append(p.copy()); sc.append((sz * (1 - u / lf) + 1e-4,) * 3); v = v * .97; v.z -= grav; p = p + v
            if p.z < .012: p.z = .012; v.z = abs(v.z) * .3
        set_keys(o, {("location", 3): ls, ("scale", 3): sc}, s0); vis_keys(o, {0: False, s0: True, s0 + lf: False})
burn("H1", (WX, -.1, 1.28), (-1, 0, 0), BURN1, 1.05, 26, 90); burn("H2", (XF + .28, BY, 1.25), (0, -1, 0), BURN2 - 6, 1.0, 12, 110); burn("H3", (-WX, 1.22, 1.25), (1, 0, 0), BURST - 6, 1.05, 10, 130)
burn("C1", (CW, 4.7, 1.2), (-1, 0, 0), CROSS0 - 3, .95, 8, 60); burn("C2", (-CW, 4.7, 1.2), (1, 0, 0), CROSS0 + 8, .95, 8, 60); burn("H4", (-WX, -.6, 1.05), (1, 0, 0), BURN4, .98, 14, 90)
sparks((WX - .1, -.1, 1.4), BURN1 + 4, 46, (-1, 0, .7), .12, .05, 30, 60); sparks((XF + .3, BY - .1, 1.4), BURN2, 26, (0, -1, .8), .12, .05, 26, 16); sparks((-WX + .1, 1.2, 1.4), BURST, 40, (1, 0, .6), .12, .08, 26, 12); sparks((-WX + .1, -.6, 1.2), BURN4 + 4, 24, (1, 0, .8), .1, .05, 26, 24)
eye_w = lambda t: DT["eye"][min(t, END)]                  # embers drift off its eyes and jaws
sparks(eye_w, BURN1 + 40, 46, (0, 0, 1), .04, .022, 26, BURN2 - BURN1 - 44, .0075, -.0004); sparks(eye_w, BURST + 4, 46, (0, 0, 1), .04, .022, 26, PLUG - BURST - 8, .0075, -.0004); sparks(eye_w, OUTB - 12, 60, (0, -.6, 1), .05, .02, 34, 50, .0045, -.0004)

# ---- Infinity: ripples where the teeth and paws stop
def ripple(nm, p, d, h, big=1.0, col=(.6, .8, 1.0)):
    m2, st2 = V.emit_mat(nm, col, transparent_edges=True); d = Vector(d).normalized()
    for k in range(3):
        o = V.mesh_obj(f"{nm}_{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=56, radius1=1, radius2=1, depth=.02), m2); o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
        for t in range(h, h + 16): r = (.05 + (.055, .035, .018)[k] * (t - h)) * big; o.scale = (r, r, 1); o.keyframe_insert("scale", frame=t)
        flash_vis(o, h, h + 15)
    for t in range(h - 1, h + 16): st2.default_value = 1.5 * max(0, 1 - (t - h) / 13) if t >= h else 0; st2.keyframe_insert("default_value", frame=t)
for k, h in enumerate(BITES): ripple(f"Rb{k}", DT["snout"][h] + Vector((-.02, 0, 0)), (-1, -.9, 0), h)
for k, h in enumerate((REAR0 + 12, REAR0 + 18, REAR1 - 5)): ripple(f"Rp{k}", DT[f"f{k % 2}"][h] + Vector((-.06, 0, 0)), (-1, -.9, .3), h, .9)
ripple("Rh", DT["snout"][HANG + 15] + Vector((.02, 0, 0)), (1, -.9, 0), HANG + 14, .3)

# ---- Blue drags it out: its claws burn four lines into the floor
lm, ls_ = V.emit_mat("ClawLine", FIRE); gouge = K.pbr("Gouge", (.004, .004, .004), 1)
for t in range(B_ON, END + 1, 3): ls_.default_value = 6 * (1 - .93 * sm((t - B_ON - 26) / 60)); ls_.keyframe_insert("default_value", frame=t)
D0, D1 = B_ON + 7, B_ON + 24; XD = [val("x", t) for t in range(D0, D1 + 1)]; YD = [val("y", t) for t in range(D0, D1 + 1)]
for i, (k_, sx, y) in enumerate(LEGS):
    for c_ in range(3):
        x0 = XD[0] + y * 1.0 + .1; x1 = XD[-1] + y * 1.0 + .1; yy = -sx * .16 + (c_ - 1) * .035
        for mat, w_, z in ((gouge, .017, -.010), (lm, .007, .002)):
            pts = [Vector((lerp(x0, x1, j / 16), lerp(YD[0], YD[-1], j / 16) + yy + .012 * math.sin(j * .9 + i), z)) for j in range(17)]; o = streak(f"Cl{i}{c_}{mat.name}", pts, w_, mat); cu = o.data
            for t in range(D0, D1 + 1): cu.bevel_factor_end = clamp((val("x", t) - XD[0]) / max(.01, XD[-1] - XD[0])); cu.keyframe_insert("bevel_factor_end", frame=t)
            vis_keys(o, {0: False, D0 + 1: True})
sparks(lambda t: Vector((val("x", t) + rng.choice((-.5, .6)), val("y", t) + rng.choice((-.17, .17)), .05)), D0, 60, (-.6, 0, .9), .02, .06, 20, D1 - D0)

# ---- orbs, bursts, cracks, dust
RP = DT["chest"][R_HIT] + Vector((.75, 0, .05)); BP = Vector((-2.35, .80, 1.75))
blue, red = V.Orb("Blue", BLUE, plasma=True, light_w=260), V.Orb("Red", RED, light_w=300)
for t in range(END + 1):
    if t < B_GO: p, r = HAND[t], .09 * sm((t - B_CH - 6) / 12)
    elif t < B_ON: k = (t - B_GO) / (B_ON - B_GO); p, r = HAND[B_GO].lerp(BP, k), .09 + .05 * k
    else: p, r = BP, (.14 + .10 * sm((t - B_ON) / 20)) * (1 - sm((t - DROP + 4) / 6))
    blue.key(t, p, r, 1.0 + .25 * math.sin(t * .9) * (t > B_ON))
    if t < R_GO: p, r = HAND[t], .11 * sm((t - R_CH - 4) / 16)
    elif t < R_HIT: p, r = HAND[R_GO].lerp(RP, (t - R_GO) / (R_HIT - R_GO)), .12
    else: p, r = RP, .12 * (1 - sm((t - R_HIT) / 3))
    red.key(t, p, r, 1.3)
burst("RedB", (1.0, .2, .1), RP, R_HIT, 1.2, 1500, 12); burst("KickB", (.7, .85, 1.0), P_KICK, KICK, .09, 150, 6); burst("PunchB", (.7, .85, 1.0), P_PUNCH, PUNCH, .06, 130, 6)
burst("OutB", (1.0, .3, .06), DT["eye"][OUTB] + Vector((0, -.1, 0)), OUTB, .02, 26, 8)
crack = K.pbr("Crack", (.01, .01, .012), 1)
for i, (y, z) in enumerate(((-.95, 1.75), (-.25, 1.35))):
    for j in range(8):
        a_ = j * 2 * PI / 8 + rng.uniform(-.3, .3); p = Vector((-WX + .004, y, z)); pts = [p.copy()]
        for _ in range(5): a_ += rng.uniform(-.5, .5); p = p + Vector((0, math.cos(a_), math.sin(a_))) * rng.uniform(.1, .24); pts.append(p.copy())
        vis_keys(streak(f"Cr{i}{j}", pts, .01, crack), {0: False, SLAM: True})
bits = K.pbr("Bits", (.16, .17, .19), .9)
for j in range(34):
    o = V.mesh_obj(f"Bit{j}", cube, bits, smooth=False); sz = rng.uniform(.02, .07); o.scale = (sz, sz * .7, sz * .8); fly(o, SLAM, (rng.uniform(.01, .07), rng.uniform(-.05, .04), rng.uniform(.0, .07)), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), 0), sz * .4, (-WX + .08, rng.uniform(-1.4, .2), rng.uniform(.9, 2.1))); vis_keys(o, {0: False, SLAM: True})
K.puff("WallDust", (-WX + .7, -.6, 1.4), SLAM, END, size=1.5, dens=1.4, grow=14, fade=40, height=.8); K.puff("Skid", (-4.8, 0, .1), LAND - 1, END, size=.8, dens=1.5, grow=10, fade=26)
K.puff("Smoke1", (WX - .7, -.1, 2.1), BURN1 + 10, END, size=1.1, dens=.9, rgb=(.12, .11, .1), grow=40, fade=80, height=.7); K.puff("Hiss", DT["eye"][PLUG + 8] + Vector((-.05, 0, .12)), PLUG + 1, END, size=.26, dens=1.0, rgb=(.6, .6, .62), grow=14, fade=26, height=.9)

# ---- the rubber: two burnt-out plugs on the floor in the opening, two fresh ones between his fingers
OLD = K.pbr("OldRubber", (.03, .03, .033), .85); oi = OLD.node_tree.nodes["Principled BSDF"].inputs; oi["Emission Color"].default_value = (1, .16, .02, 1); oi["Emission Strength"].default_value = .0
for j, (x, y, m_) in enumerate(((.62, -1.25, OLD), (.80, -1.10, OLD))):
    o = V.mesh_obj(f"Old{j}", V.sphere(.05, 24), m_); o.location = (x, y, .045); o.scale = (1, 1, .86)
    c_ = V.mesh_obj(f"OldHot{j}", V.sphere(.03, 20), V.emit_mat(f"Hot{j}", (1, .13, .01))[0]); c_.location = (x + .008, y - .026, .066)
for j in (-1, 1):
    o = V.mesh_obj(f"Fresh{j}", V.sphere(.036, 24), PLUGM); hk = limb_at(PLUG)
    for t in range(HANG - 4, PLUG + 1): e_ = DT["eye"][PLUG]; w_ = sm((t - PLUG + 7) / 7); o.location = (GT[hk][t] + fwd(t) * .12 + UP * .02 + Vector((0, j * .045, 0))).lerp(POSES[PLUG]["head"] @ EYEP[0 if j < 0 else 1], w_); o.keyframe_insert("location", frame=t)
    vis_keys(o, {0: False, HANG - 4: True, PLUG: False})

# ---------------------------------------------------------------- camera
SHOTS = [
    (0, "open", 28, "G"), (LINE1 - 4, "face", 34, "G"), (BURN1 - 2, "hole", 24, ""), (160, "stalk", 22, "G"), (STARE + 2, "eyes", 38, ""), (LINE2 - 6, "blind", 40, "G"), (270, "charge", 24, "G"), (BITES[0] - 3, "bite", 32, "G"),
    (REAR0 - 4, "rear", 20, "G"), (REAR1 + 2, "punch", 26, "G"), (LINE3 - 2, "bad", 32, "G"), (FLEE, "flee", 22, ""), (CROSS0 - 4, "cross", 26, "G"), (BURN3 - 1, "burst", 20, ""), (KICK - 16, "kick", 22, "G"), (LAND - 6, "land", 26, ""),
    (R_CH - 2, "rhand", 32, "G"), (R_GO - 5, "red", 19, "G"), (SLAM - 7, "slam", 21, ""), (RISE + 2, "slink", 24, ""), (B_CH + 8, "bhand", 32, "G"), (B_ON - 2, "pull", 22, ""), (HANG + 5, "hang", 26, "G"), (PLUG - 9, "plug", 34, "G"),
    (DROP + 4, "good", 24, "G"), (AFTER - 2, "after", 34, "G"), (FINAL, "end", 34, "")]
HEADS = {"G": lambda t: GH[t] + Vector((0, 0, .06))}
gp = lambda k: [GH[k] + UP * .16, GH[k] - UP * .8]
full = lambda k: [GH[k] + UP * .2, GH[k] - UP * 1.3]
dp = lambda k, *n: [DT[q][min(max(k, 0), END)] for q in (n or ("snout", "chest", "hip"))]
P2 = lambda t, f, w=8: fk.pool(t, f, END, w)
def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]; g = GH[t]; h = DT["head"][t]
    if kind == "open": c = Vector((.71, -1.18, .1)); return c + Vector((.36 - .2 * u, -1.15 + .1 * u, .10)), c.lerp(g, .27 + .14 * u)
    if kind == "face": return g + Vector((1.0 - .5 * u, -1.55 + .3 * u, -.06)), g + Vector((.06, 0, -.10))
    if kind == "hole": return Vector((2.6 + .5 * u, -2.5 + .3 * u, 1.15)), Vector((WX - .4, -.05, 1.35)).lerp(DT["chest"][t], .45 * u)
    if kind == "stalk": return fk.fit(P2(t, lambda k: full(k) + dp(k)), lens, .95 - .25 * u, .1, mx=.88, my=.8)
    if kind == "eyes": return h + Vector((-1.45 + .35 * u, -.42 + .1 * u, -.02)), h + Vector((0, 0, -.06))
    if kind == "blind": return g + Vector((.75 - .3 * u, -1.2 + .2 * u, .0)), g + Vector((.03, 0, -.02))
    if kind == "charge": return fk.fit(P2(t, lambda k: gp(k) + dp(k, "snout", "chest")), lens, .85 - .3 * u, .0, dmin=2.2, mx=.86)
    if kind == "bite": c = Vector((.55, 0, 1.5)); return c + Vector((-.45 + .6 * u, -2.15 + .1 * u, .05)), c
    if kind == "rear": return Vector((-.9 + .5 * u, -3.3, .75)), Vector((.72, 0, 1.55))
    if kind == "punch": return fk.fit(P2(t, lambda k: gp(k) + dp(min(k, PUNCH + 2), "snout", "chest"), 5), lens, .35 - .25 * u, .0, dmin=2.2, mx=.86)
    if kind == "bad": return fk.fit([GH[t] + UP * .2, GH[t] - UP * .5] + dp(max(t, PUNCH + 12), "snout", "chest"), lens, .55 - .3 * u, .05, dmin=1.8, mx=.84)
    if kind == "flee": return Vector((1.2 + .5 * u, -3.2, 1.2)), Vector((XF - .2, 1.0, 1.15))
    if kind == "cross": return g + Vector((1.15 - .2 * u, -2.2 + .1 * u, .05)), g + Vector((.52, 1.0, -.12))
    if kind == "burst": return Vector((-2.7 + .5 * u, -2.3, .95)), Vector((-WX + .8, 1.0, 1.25)).lerp(DT["chest"][t], .5 * sm(u * 1.4))
    if kind == "kick": return fk.fit(P2(t, lambda k: gp(k) + dp(min(max(k, KICK - 5), KICK + 9), "snout", "chest"), 6), lens, -.35 + .25 * u, .0, dmin=2.4, mx=.92, my=.8)
    if kind == "land": return Vector((-2.5 + .2 * u, -3.9, .85)), DT["chest"][min(END, t)].lerp(Vector((-4.5, 0, 1.0)), .6) + Vector((.35, 0, .05))
    if kind in ("rhand", "bhand"): c = HAND[t].lerp(g, .55); return c + Vector((-.75 + .25 * u, -1.75 + .2 * u, .0)), c + Vector((0, 0, -.05))
    if kind == "red": return fk.fit(gp(R_GO) + dp(R_HIT, "snout", "chest") + dp(R_HIT + 7, "chest"), lens, -.12 + .3 * u, .0, mx=.88)
    if kind == "slam": return Vector((-WX + 4.3 + .2 * u, -4.0 - .1 * u, 1.35 - .3 * u)), Vector((-WX + 1.9, -.5, 1.65 - .8 * sm((t - SLAM - 4) / 16)))
    if kind == "slink": return Vector((-WX + 4.6 - .3 * u, -3.7 + .2 * u, 1.0)), Vector((-WX + 1.75, -.5, 1.0))
    if kind == "pull": return fk.fit(P2(t, lambda k: dp(max(k, B_ON), "chest", "hip", "snout") + [DT["hip"][max(k, B_ON)] * 1 + Vector((.7, 0, -.6))], 6), lens, -.95 + .3 * u, -.1, dmin=2.6, mx=.86)
    if kind == "hang": return fk.fit(P2(t, lambda k: gp(max(k, HANG)) + dp(max(k, HANG + 8), "snout", "chest"), 6), lens, -.55 + .3 * u, .0, dmin=1.9, mx=.86)
    if kind == "plug": return fk.fit([GH[PLUG] + UP * .12, GH[PLUG] - UP * .35, P_PLUG, DT["eye"][PLUG] + Vector((-.5, 0, .1)), DT["snout"][PLUG]], lens, -.62 + .2 * u, .02, dmin=1.5)
    if kind == "good": return fk.fit(full(t) + dp(max(t, SIT), "snout", "chest", "hip"), lens, -.3 + .3 * u, .0, mx=.86)
    if kind == "after": return g + Vector((-.85 + .3 * u, -1.5 + .1 * u, .0)), g + Vector((-.05, 0, -.08))
    if kind == "end": k = u; a_ = DT["head"][FINAL].lerp(h, .7); hit = sm((t - OUTB) / 10); return a_ + Vector((.34 * (1 - k), -2.25 + 1.15 * k + .12 * hit, -.05)), a_ + Vector((0, 0, -.04))
    return loc, look
cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
def avoid(t):
    a_ = [(GT["Hips"][t], .5), (GH[t], .32)]
    if on(t): a_ += [(DT["head"][t], .5), (DT["chest"][t], .6), (DT["hip"][t], .5)]
    return a_
keep = lambda i, t: [HEADS[c](t) for c in SHOTS[i][3]]
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=keep)
for f in fixes: print("autocam", f)
cam = K.camera(cam_shots, END, override=ov, shakes=[(h, .02, 3) for h in BITES] + [(BURST + 4, .03, 5), (REAR0 + 12, .02, 4), (PUNCH, .035, 4), (KICK, .045, 4), (LAND, .02, 4), (R_HIT, .07, 6), (SLAM, .07, 6), (B_ON, .02, 6), (PLUG, .02, 3), (DROP + 8, .012, 4), (OUTB, .02, 5)])

# ---------------------------------------------------------------- sound cues
os.makedirs(OUT, exist_ok=True)
STEPS = []
for i in range(4):
    for t in range(1, END + 1):
        o0, o1 = PH[t - 1] + leg_off(i, t - 1), PH[t] + leg_off(i, t)
        if math.floor(o1) > math.floor(o0) and on(t) and val("air", t) < .3 and (DT[f"f{i}"][t] - DT[f"f{i}"][max(0, t - 12)]).length > .15: STEPS.append(t)
json.dump(dict(end=END, burns=[BURN1, BURN2 - 6, CROSS0 - 3, CROSS0 + 8, BURST - 6, BURN4], stare=STARE, bites=BITES, rear=[REAR0 + 12, REAR1], punch=PUNCH, flee=FLEE, cross=[CROSS0, CROSS1], burst=BURST, kick=KICK, land=LAND, red=[R_CH, R_GO, R_HIT], slam=SLAM, rise=RISE,
               blue=[B_CH, B_GO, B_ON, HANG], hang=HANG, plug=PLUG, drop=DROP + 8, sit=SIT, after=AFTER, final=FINAL, heat=HEAT0, out=OUTB, steps=sorted(STEPS),
               lines=[{"file": f"gojo{k + 1}.wav", "frame": f} for k, f in enumerate((LINE1, LINE2, LINE3, LINE4, LINE5, LINE6))]), open(os.path.join(OUT, "beats.json"), "w"), indent=1)


def check():
    bad = []; body = {k: GT[k] for k in ("Head", "Spine2", "Hips", "LeftHand", "RightHand")}; worst = 9
    for t in range(END + 1):
        if not on(t) or t >= FINAL: continue
        for nm, tr in body.items():
            for q in ("snout", "head", "chest", "hip", "f0", "f1", "f2", "f3"):
                strike = min(abs(t - h) for h in (PUNCH, KICK, PLUG)) < 8; d = (DT[q][t] - tr[t]).length; worst = min(worst, d if not strike else 9)
                if not (strike and "Hand" in nm) and d < (.05 if strike else .4 if nm in ("Head", "Spine2", "Hips") else .16): bad.append(f"dog {q} in Gojo's {nm} @{t} ({d:.2f})")
        for q in ("f0", "f1", "f2", "f3"):
            if DT[q][t].z < .02: bad.append(f"paw {q} under the floor @{t} ({DT[q][t].z:.2f})")
        for q in ("snout", "chest", "hip"):
            if DT[q][t].z < .12: bad.append(f"dog {q} in the floor @{t} ({DT[q][t].z:.2f})")
    print(f"  closest dog point to Gojo: {worst:.2f} m")
    for h in BITES:
        d = DT["snout"][h].x - CEN(h).x; print(f"  bite @{h}: {d:.2f} m from his axis")
        if abs(d - INF_R) > .06: bad.append(f"bite @{h} not on Infinity")
    for nm, h, p, q in (("punch", PUNCH, P_PUNCH, "snout"), ("kick", KICK, P_KICK, "chin"), ("plug", PLUG, P_PLUG, "eye")):
        m = (DT[q][h] - p).length; print(f"  {nm} @{h}: {m:.2f} m")
        if m > .16: bad.append(f"{nm} misses ({m:.2f})")
    sl = 0                                                  # planted paws must not slide
    for i in range(4):
        for t in range(1, END + 1):
            if on(t) and on(t - 1) and t not in SEG and val("air", t) == 0 and val("air", t - 1) == 0 and val("paws", t) == 0 and val("paws", t - 1) == 0 and DT[f"f{i}"][t].z < .056 and DT[f"f{i}"][t - 1].z < .056:
                d = (DT[f"f{i}"][t] - DT[f"f{i}"][t - 1]).length; sl = max(sl, d)
                if d > .09 and not D0 - 2 <= t <= D1: bad.append(f"paw {i} slides {d:.2f} m @{t}")
    print(f"  worst paw slide {sl:.3f} m/frame")
    ok_ = lambda t: on(t) and on(t - 1) and t not in (435, CROSS1 + 1, FINAL)
    for k in ("hip", "head"):
        for t in range(1, END + 1):
            d = (DT[k][t] - DT[k][t - 1]).length
            if ok_(t) and d > (.42 if R_HIT <= t <= SLAM or FLEE <= t <= KICK + 4 else .33): bad.append(f"dog {k} jumps {d:.2f} m @{t}")
    bad += fk.teleports({"Gojo": GT["Hips"]}, END); bad += fk.feet("Gojo", GT["LeftFoot"], GT["RightFoot"], range(END + 1))
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], HEADS, END); bad += fk.camera_inside(S, cam, avoid, END)
    trk = {k: GT[k] for k in TRACK}; trk.update({k: DT[k] for k in ("snout", "hip", "f0", "f1")}); bad += fk.still(S, cam, trk, END); fk.report(bad)


if MODE == "check": check()
else: K.render(MODE, OUT, "g023", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

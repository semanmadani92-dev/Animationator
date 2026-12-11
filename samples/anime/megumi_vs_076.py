"""Megumi vs SCP-076 "Able" (built on fight_template.py + fightkit.py).

Able steps out of his stone cube and grows blades from his hands. Megumi trades blows, then makes the hand sign:
two Divine Dogs (one white, one black) rise out of his shadow and bite Able's arm and leg. Able cuts them back into the
shadow, the fight goes on, and Megumi's shadow blast (from his hand) knocks Able down. Able gets back up, blades
growing again: ROUND 2.

  ~/blendervenv/bin/python megumi_vs_076.py -- check|preview|motion|final OUT MODELS [frames | a-b]
  MODELS holds megumi/megumi.fbx and scp939.glb (the dogs reuse the 939 rig, recoloured).
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vslib as K
import fightkit as fk
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
A = K.clips()
PI = math.pi
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
AXIS = Vector((1, 0, 0))
FACE_R, FACE_L = PI / 2, -PI / 2
WALK_V = 0.039
SHADOW = (0.42, 0.16, 1.0)

# ================================================================ BEAT SHEET
BEATS = [
    ("slash1", 108, "M", "Sword_Attack",       9,  1.0, "blade_r",    "Head",     "Hit_Head",      0.25),
    ("jab",    142, "H", "Punch_Jab",          5,  1.0, "LeftHand",  "Head",     "Hit_Head",      0.05),
    ("cross",  160, "H", "Punch_Cross",        7,  1.0, "RightHand", "spine_03", "Hit_Chest",     0.2),
    ("hookA",  206, "M", "Punch_Cross",        7,  0.9, "blade_r",    "Spine2",   "Hit_Chest",     0.3),
    ("hook",   246, "H", "Punch_Cross",        7,  0.8, "RightHand", "Head",     "Hit_Head",      0.45),
    ("claw",   536, "M", "Zombie_Scratch",     14, 1.0, "hand_l+hand_r", "Spine2", "Hit_Chest",   0.25),
    ("jab2",   576, "H", "Punch_Jab",          5,  1.0, "LeftHand",  "Head",     "Hit_Head",      0.05),
    ("cross2", 594, "H", "Punch_Cross",        7,  1.0, "RightHand", "spine_03", "Hit_Chest",     0.2),
    ("slash2", 640, "M", "Sword_Attack",       9,  1.0, "blade_r",    "Head",     "Hit_Head",      0.3),
    ("hook2",  680, "H", "Punch_Cross",        7,  0.8, "RightHand", "Head",     "Hit_Head",      0.35),
    ("shadow", 772, "H", "Spell_Simple_Shoot", 3,  1.0, "HAND",      "spine_03", "Hit_Knockback", 1.6),
]
WAIT = {"claw": 488}                     # Able stands his ground (fighting the dogs) until this frame, then walks in
CHARGE, FLY = 30, 4
START_X = 3.3
END = 930
SIGN, RISE = 268, 298                    # the hand sign; the dogs rise out of his shadow
BITE_W, BITE_B = 372, 398                # white dog bites Able's sword arm, black dog his leg
CUT_W, CUT_B = 433, 460                  # Able cuts them: they sink back into the shadow
GETUP, RISEN = 845, 891                  # Able gets back up
BLADES_OUT = (26, 46)
SHOTS = [  # (first frame, kind, lens, subjects to keep in frame)
    (0,   "open",    24, "M"),
    (52,  "able",    40, "M"),
    (88,  "two",     24, "HM"),
    (128, "ots",     24, "HM"),
    (186, "two",     26, "HM"),
    (230, "impact",  22, "M"),
    (262, "summon",  32, "H"),
    (300, "dogs",    24, "H"),
    (336, "chase",   22, "M"),
    (384, "bite",    26, "M"),
    (424, "slashdog", 24, "M"),
    (476, "two",     24, "HM"),
    (522, "ots",     24, "HM"),
    (562, "two",     26, "HM"),
    (616, "two2",    24, "HM"),
    (706, "charge",  30, "H"),
    (768, "impact",  20, "M"),
    (800, "down",    26, "M"),
    (836, "getup",   30, "M"),
]
SHAKES = ((108, 0.015, 3), (142, 0.012, 3), (160, 0.018, 3), (206, 0.02, 3), (246, 0.03, 4), (BITE_W, 0.02, 4), (BITE_B, 0.015, 3),
          (CUT_W, 0.025, 4), (CUT_B, 0.02, 4), (536, 0.02, 4), (576, 0.012, 3), (594, 0.018, 3), (640, 0.025, 4), (680, 0.03, 4), (772, 0.07, 7))
# ================================================================

S.render.fps = 30; S.frame_start, S.frame_end = 0, END
B = {b[0]: dict(zip(("name", "hit", "who", "clip", "peak", "speed", "bone", "target", "react", "push"), b)) for b in BEATS}
for b in B.values(): b["start"] = b["hit"] - round(b["peak"] / b["speed"])
FIN = BEATS[-1][0]
strip_s, bg = K.hall(strip_rgb=(0.55, 0.25, 1.0), key=0.9)

# ---------------------------------------------------------------- the stone cube (SCP-076-1) behind Able, door open
stone = K.pbr("Stone076", (0.045, 0.045, 0.05), 0.75)
nt = stone.node_tree; bs = nt.nodes["Principled BSDF"]
nz = nt.nodes.new("ShaderNodeTexVoronoi"); nz.inputs["Scale"].default_value = 9
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
nt.links.new(nz.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
CUBE_C = Vector((3.6, 3.6, 0))
def slab(name, c, size):
    o = V.mesh_obj(name, lambda bm: bmesh.ops.create_cube(bm, size=1), stone, smooth=False); o.location = CUBE_C + Vector(c); o.scale = size; return o
slab("CubeBack", (0, 1.4, 1.5), (3, 0.2, 3)); slab("CubeL", (-1.4, 0, 1.5), (0.2, 3, 3)); slab("CubeR", (1.4, 0, 1.5), (0.2, 3, 3))
slab("CubeTop", (0, 0, 2.9), (3, 3, 0.2)); slab("CubeFL", (-0.95, -1.4, 1.5), (1.1, 0.2, 3)); slab("CubeFR", (0.95, -1.4, 1.5), (1.1, 0.2, 3))
slab("CubeFT", (0, -1.4, 2.65), (0.8, 0.2, 0.7))
door = slab("CubeDoor", (-1.75, -1.0, 1.15), (0.14, 0.8, 2.3)); door.rotation_euler.z = 0.25           # swung open against the side
cold = bpy.data.lights.new("Cold", "POINT"); cold.color = (0.45, 0.65, 1.0); cold.energy = 120
co = bpy.data.objects.new("Cold", cold); S.collection.objects.link(co); co.location = CUBE_C + Vector((0, -0.4, 1.6))

# ---------------------------------------------------------------- the hero
H = K.Hero(os.path.join(MODELS, "megumi", "megumi.fbx"), 1.75, "Megumi")
for m in bpy.data.materials:                     # the model points at a few textures it doesn't ship (the shoes: another model's file)
    if not m.node_tree or not m.name.startswith("Cartoon"): continue
    for n in list(m.node_tree.nodes):
        if n.type == "TEX_IMAGE" and n.image and not n.image.has_data:
            for ln in list(n.outputs[0].links): m.node_tree.links.remove(ln)
    if "xie" in m.name:                                                        # shoes: plain black
        for n in m.node_tree.nodes:
            for k in ("Base Color", "Color"):
                if k in n.inputs and not n.inputs[k].is_linked and n.inputs[k].type == "RGBA": n.inputs[k].default_value = (0.02, 0.02, 0.025, 1)
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot", "LeftArm", "RightArm"]
if "mixamorig:LeftHandMiddle2" in H.bname: TRACK.append("LeftHandMiddle2")
HB = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1),
      (L.clip(A["Spell_Simple_Enter"], SIGN), lambda t: env(t, SIGN - 2, SIGN + 2, SIGN + 14, SIGN + 18)),       # the hand sign
      (L.clip(A["Spell_Simple_Idle_Loop"], SIGN + 14, loop=True), lambda t: env(t, SIGN + 14, SIGN + 18, RISE + 26, RISE + 36))]
for b in B.values():
    if b["who"] == "H":
        a0, h = b["start"], b["hit"]
        if b["bone"] == "HAND":
            HB += [(L.clip(A["Spell_Simple_Enter"], h - CHARGE - 12), lambda t, h=h: env(t, h - CHARGE - 13, h - CHARGE - 10, h - CHARGE, h - CHARGE + 2)),
                   (L.clip(A["Spell_Simple_Idle_Loop"], h - CHARGE, loop=True), lambda t, h=h: env(t, h - CHARGE, h - CHARGE + 2, h - FLY - 4, h - FLY - 2)),
                   (L.clip(A[b["clip"]], h - FLY - b["peak"]), lambda t, h=h: env(t, h - FLY - 4, h - FLY - 2, h + 12, h + 24))]
        else:
            HB.append((L.clip(A[b["clip"]], a0, speed=b["speed"]), lambda t, a0=a0, h=h: env(t, a0 - 2, a0 + 1, h + 8, h + 16)))
    else:
        h = b["hit"]; HB.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1, h + 8, h + 16)))
H_PUSH = [(b["hit"], b["push"]) for b in B.values() if b["who"] == "M"]
hx = lambda t: -sum(p * sm((t - h) / 8) for h, p in H_PUSH)
H.drive(HB, lambda t: (hx(t), 0, 0, FACE_R), END, track=TRACK)
HT_ = H.track
_hand = HT_.get("LeftHandMiddle2", HT_["LeftHand"])
HAND = {t: _hand[t] + AXIS * (0.1 if "LeftHandMiddle2" in HT_ else 0.18) for t in range(END + 1)}

# ---------------------------------------------------------------- Able: a lean mannequin, olive skin, blades from his hands
scp = K.mannequin("Able", K.pbr("AbleSkin", (0.15, 0.1, 0.065), 0.5))
scp.scale = (1.06,) * 3
MB0 = [(L.clip(A["Zombie_Idle_Loop"], 0, loop=True), lambda t: 1)]
EXTRA_M = [("Hit_Chest", BITE_W, 0), ("Hit_Chest", BITE_B, 0), ("Sword_Attack", CUT_W, 9), ("Melee_Hook", CUT_B, 4)]
MBONES = ("pelvis", "spine_03", "Head", "hand_l", "hand_r", "foot_l", "foot_r", "calf_l")
MT = {k: {} for k in MBONES + ("blade_r",)}
steel = K.pbr("BladeSteel", (0.75, 0.78, 0.82), 0.12); steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
BLEN = 0.62


def make_blade(side):
    def build(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.032, radius2=0.0, depth=BLEN)
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(-PI / 2, 4, "X") @ Matrix.Translation((0, 0, BLEN / 2)) @ Matrix.Diagonal((1, 0.3, 1, 1)), verts=bm.verts)
    o = V.mesh_obj("Blade_" + side, build, steel, smooth=False)
    o.parent = scp; o.parent_type = "BONE"; o.parent_bone = "hand_" + side
    o.location = (0, -0.02, 0)
    return o


BLADES = [make_blade("r"), make_blade("l")]
def blade_grow(t):
    g = sm((t - BLADES_OUT[0]) / (BLADES_OUT[1] - BLADES_OUT[0]))
    g *= 1 - sm((t - (B[FIN]["hit"] + 30)) / 12)                        # they wither while he is down...
    g += sm((t - (RISEN - 14)) / 16) * (t > B[FIN]["hit"] + 30)          # ...and grow back as he stands
    return clamp(g)


for t in range(END + 1):
    k = max(blade_grow(t), 1e-3) / scp.scale[0]
    for o in BLADES: o.scale = (k,) * 3; o.keyframe_insert("scale", frame=t)


def m_plan(spots):
    keys = [(0, START_X)]
    for b in BEATS:
        nm, h = b[0], b[1]
        if nm in WAIT: keys.append((WAIT[nm], keys[-1][1]))
        arrive = B[nm]["start"] - (CHARGE + 14 if B[nm]["bone"] == "HAND" else 4)
        keys.append((arrive, spots[nm])); keys.append((h, spots[nm]))
        if B[nm]["who"] == "H": keys.append((h + (22 if nm == FIN else 10), spots[nm] + B[nm]["push"]))
    xs, walks = {}, []
    for (a, xa), (b_, xb) in zip(keys, keys[1:]):
        b_ = max(b_, a + 1)
        is_walk = xb < xa - 0.03
        if is_walk: walks.append((a, b_, xa - xb))
        for t in range(a, b_ + 1):
            u = (t - a) / (b_ - a)
            xs[t] = xa + (xb - xa) * (u if is_walk else sm(u))
    last = keys[-1][1]
    for t in range(END + 1): xs.setdefault(t, last)
    return xs, walks


YOFF = {}                                        # sideways step per blade beat: lines the swing up with the target


def m_y(t):
    return sum(dy * env(t, B[nm]["start"] - 14, B[nm]["start"] - 4, B[nm]["hit"] + 10, B[nm]["hit"] + 22) for nm, dy in YOFF.items())


def lateral_miss(nm):
    """sideways (Y) gap between the blade and the closest body part at the blade's closest frame"""
    b = B[nm]; h = b["hit"]; _, body = strike_pts(nm); best = None
    for f in range(h - 3, h + 6):
        a, c = MT["hand_r"][f], MT["blade_r"][f]
        for part in body:
            p = part[f]; ab = c - a; k = clamp((p - a).dot(ab) / max(ab.length_squared, 1e-9)); q = a + ab * k
            if best is None or (p - q).length < best[0]: best = ((p - q).length, (p - q).y)
    return best[1]


def bake_m(spots):
    xs, walks = m_plan(spots)
    layers = list(MB0)
    for a, b_, d in walks:
        spd = d / (b_ - a) / WALK_V
        layers.append((L.clip(A["Zombie_Walk_Fwd_Loop"], a, loop=True, speed=spd), lambda t, a=a, b_=b_: env(t, a - 3, a + 3, b_ - 3, b_ + 3)))
    for clip, h, peak in EXTRA_M:
        a0 = h - peak
        layers.append((L.clip(A[clip], a0), lambda t, a0=a0, h=h: env(t, a0 - 3, a0, h + 10, h + 20)))
    for b in B.values():
        h = b["hit"]
        if b["who"] == "M":
            layers.append((L.clip(A[b["clip"]], b["start"], speed=b["speed"]), lambda t, a0=b["start"], h=h: env(t, a0 - 4, a0, h + 14, h + 24)))
        elif b["name"] == FIN:
            layers.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1, GETUP, GETUP + 1)))
            layers.append((L.clip(A["LayToIdle"], GETUP, speed=0.8), lambda t: env(t, GETUP - 1, GETUP, RISEN, RISEN + 8)))
        else:
            layers.append((L.clip(A[b["react"]], h), lambda t, h=h: env(t, h - 1, h + 1, h + 8, h + 16)))
    L.bake(scp, layers, 0, END)
    K.bake_path(scp, lambda t: (xs[t], m_y(t), 0, FACE_L), END)
    for t in range(END + 1):
        S.frame_set(t); bpy.context.view_layer.update()
        for k in MBONES: MT[k][t] = scp.matrix_world @ scp.pose.bones[k].head
        MT["blade_r"][t] = BLADES[0].matrix_world @ Vector((0, BLEN, 0))
    return xs


def strike_pts(nm):
    b = B[nm]
    if b["who"] == "H":
        hands = [HAND] if b["bone"] == "HAND" else [HT_[k] for k in b["bone"].split("+")]
        return hands, [MT[b["target"]], MT["Head"], MT["spine_03"]]
    return [MT[k] for k in b["bone"].split("+")], [HT_[b["target"]], HT_["Head"], HT_["Spine2"], HT_["LeftArm"], HT_["RightArm"]]


def contact(nm):
    hands, body = strike_pts(nm); h = B[nm]["hit"]
    if B[nm]["bone"] == "blade_r":                 # a blade: the hand-to-tip segment passing through the body
        return min(fk.seg_dist(part[f], MT["hand_r"][f], MT["blade_r"][f]) for f in range(h - 3, h + 6) for part in body)
    return min(fk.sweep_dist(hd, part, h - 2, h + 3) for hd in hands for part in body)


def measure(nm):
    b = B[nm]; hands, body = strike_pts(nm)
    if b["bone"] == "HAND": return (body[0][b["hit"]] - HAND[b["hit"] - FLY]).dot(AXIS) - 1.2
    if "+" in b["bone"]: return contact(nm) - 0.26 + GOAL
    if b["bone"] == "blade_r": return contact(nm) - 0.12 + GOAL    # the blade cuts through ~0.12 m from the bone
    axis = AXIS if b["who"] == "H" else -AXIS
    return min(fk.axis_miss(hd, part, b["hit"], axis) for hd in hands for part in body)


GOAL = -0.04
guess = {b[0]: 0.8 for b in BEATS}; guess[FIN] = 1.6
SPOTS = fk.solve_spacing(guess, bake_m, measure, goal=GOAL, iters=6)
for rnd in range(3):                                   # side-step each blade beat onto its target, then re-space
    bake_m(SPOTS)
    for nm in B:
        if B[nm]["bone"] == "blade_r": YOFF[nm] = YOFF.get(nm, 0.0) + lateral_miss(nm)
    print("  blade side steps:", {k: round(v, 2) for k, v in YOFF.items()})
    SPOTS = fk.solve_spacing(dict(SPOTS), bake_m, measure, goal=GOAL, iters=4)
MX = bake_m(SPOTS)
BLADE_TIP = {t: {} for t in range(END + 1)}
for t in range(END + 1):
    S.frame_set(t); bpy.context.view_layer.update()
    BLADE_TIP[t] = [o.matrix_world @ Vector((0, BLEN, 0)) for o in BLADES]

# ---------------------------------------------------------------- the Divine Dogs: the 939 rig, one white, one black
HIDE = Vector((0, 40, -30))


def dog_mats(tag, rgb):
    fur = K.pbr("DogFur" + tag, rgb, 0.55)
    return {"HoundSkin": fur, "HoundTooth": K.pbr("DogTooth" + tag, (0.85, 0.82, 0.75), 0.35), "HoundGum": K.pbr("DogGum" + tag, (0.08, 0.01, 0.01), 0.2),
            "HoundPit": K.pbr("DogPit" + tag, tuple(c * 0.5 for c in rgb), 0.5), "HoundRib": K.pbr("DogRib" + tag, tuple(c * 0.8 for c in rgb), 0.5),
            "HoundRidge": K.pbr("DogRidge" + tag, (0.25, 0.1, 0.6), 0.4)}


class Dog:
    def __init__(self, name, rgb, scale=0.8):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, "scp939.glb"))
        new = [o for o in bpy.data.objects if o not in before]
        self.n = {}
        for o in new:
            if o.type == "EMPTY": self.n[o.name.split(".")[0]] = o; o.rotation_mode = "XYZ"
        self.root = self.n["SCP939"]; self.root.name = name
        mats = dog_mats(name, rgb)
        for o in new:
            if o.type == "MESH":
                for s in o.material_slots: s.material = mats.get(s.material.name.split(".")[0] if s.material else "HoundSkin", mats["HoundSkin"])
        self.scale = scale; self.phase = 0.0; self.prev = None
        self.track = {k: {} for k in ("tip", "head", "snout", "chest", "body", "foot0", "foot1", "foot2", "foot3")}

    def set_pose(self, t, s, loc, yaw, pitch=0.0):
        ts = t / 30; n = self.n
        walk, cr, ph = s.get("walk", 0), s.get("crouch", 0), s.get("phase", self.phase)
        br = math.sin(ts * 4) * 0.012
        lun, jaw, lp = s.get("lunge", 0), s.get("jaw", 0), s.get("lookPitch", 0)
        shake = s.get("shake", 0) * math.sin(ts * 40) * 0.25
        n["body"].location = (0, 0, 0.78 - 0.22 * cr + abs(math.sin(ph)) * 0.03 * walk + br)
        n["body"].rotation_euler = (0.06 * cr - 0.12 * lun, -math.sin(ph) * 0.05 * walk, 0)
        n["neck"].rotation_euler = (0.25 * cr - lp * 0.5 + 0.12 * lun, 0, shake)
        n["head"].rotation_euler = (-lp * 0.4 - 0.1 * jaw, shake * 0.5, 0)
        n["jaw"].rotation_euler = (jaw * 0.95, 0, 0)
        for k in range(4):
            front = k < 2; off = (0, PI, PI * 0.5, PI * 1.5)[k]
            sw = math.sin(ph + off) * walk; lift = max(0, math.cos(ph + off)) * walk
            hip = sw * (0.6 if front else 0.55) + (-0.35 if front else 0.45) * cr - (0.3 if front else -0.2) * lun
            hip += (-0.9 if front else 0.9) * s.get("leap", 0)
            knee = (-lift * 0.55 + 0.7 * cr) if front else (lift * 0.65 - 0.55 * cr)
            n[f"hip{k}"].rotation_euler = (hip, 0, 0); n[f"knee{k}"].rotation_euler = (knee, 0, 0)
            n[f"foot{k}"].rotation_euler = (-(hip + knee) * 0.8, 0, 0)
        for i in range(6):
            n[f"tail{i}"].rotation_euler = ((-0.1 if i == 0 else 0.08) + 0.08 * math.sin(ts * 3 - i), 0, math.sin(ts * 4 - i * 0.7) * (0.15 + 0.15 * walk))
        r = self.root; r.location = loc; r.rotation_euler = (pitch, 0, yaw); r.scale = (self.scale,) * 3

    def points(self):
        bpy.context.view_layer.update()
        w = lambda k: self.n[k].matrix_world.translation.copy()
        tip, head, body, neck = w("tip"), w("head"), w("body"), w("neck")
        return {"tip": tip, "head": head, "snout": head.lerp(tip, 0.6), "chest": body.lerp(neck, 0.55), "body": body,
                "foot0": w("foot0"), "foot1": w("foot1"), "foot2": w("foot2"), "foot3": w("foot3")}

    def key(self, t):
        for o in [self.root] + [self.n[k] for k in self.n if k not in ("SCP939", "tip")]:
            o.keyframe_insert("rotation_euler", frame=t)
        self.root.keyframe_insert("location", frame=t); self.root.keyframe_insert("scale", frame=t)
        self.n["body"].keyframe_insert("location", frame=t)

    def point_offset(self, s, yaw, t, pt):
        self.set_pose(t, dict(s, phase=s.get("phase", self.phase), walk=s.get("walk", 0)), Vector((0, 0, 0)), yaw)
        return self.points()[pt]

    def bake(self, state):
        """state(t) -> (loc, yaw, pose dict, gait, plant). pose dict "at": (point, target, w) moves the dog (by w) so that
        point (snout, chest...) lands on target: bites and leaps hit exactly."""
        for t in range(END + 1):
            loc, yaw, s, gait, plant = state(t)
            s = dict(s); at = s.pop("at", None); loc = Vector(loc)
            if at and at[2] > 1e-3:
                loc = loc.lerp(Vector(at[1]) - self.point_offset(s, yaw, t, at[0]), at[2]); plant = False
            if self.prev is not None and (loc - self.prev).length < 0.5:
                self.phase += 2 * PI * (loc.xy - self.prev.xy).length / (1.15 * self.scale) * (1 if gait else 0)
            self.prev = loc
            s.setdefault("phase", self.phase); s.setdefault("walk", gait)
            self.set_pose(t, s, loc, yaw)
            if plant:
                pts = self.points(); low = min(pts[f].z for f in ("foot0", "foot1", "foot2", "foot3")) - 0.035
                self.root.location.z -= low
            self.key(t)
            for k, v in self.points().items(): self.track[k][t] = v


def yaw_to(a, b):
    d = b - a; return math.atan2(d.x, -d.y)


def pool_disc(name):
    o = V.mesh_obj(name, lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=1.0), K.pbr(name + "M", (0.004, 0.003, 0.008), 0.12), smooth=False)
    return o


def dog_state(side, spawn_dt, bite_f, bite_target, cut_f, cut_pt):
    """side -1: the white dog (in front, -Y), +1: the black dog (behind, +Y). cut_pt: where the blade meets it."""
    def st(t):
        r0, r1 = RISE + spawn_dt, RISE + spawn_dt + 28
        spawn = Vector((hx(RISE) + 0.55, 0.75 * side, 0))
        am = Vector((MX[t], 0, 0))
        wait_at = am + Vector((-1.0, 0.6 * side, 0)); back = am + Vector((-0.95, 0.9 * side, 0))
        if t < r0 - 1: return HIDE, FACE_R, {}, 0, False
        if t < r1:                                                    # rising out of the shadow
            u = sm((t - r0) / (r1 - r0)); loc = spawn + Vector((0, 0, -1.25 * (1 - u)))
            return loc, FACE_R, {"crouch": 1 - u, "jaw": 0.4 * u}, 0, False
        run_end, rel = bite_f - 6, bite_f + 22
        if t < run_end:                                               # the run in
            u = (t - r1) / (run_end - r1); p = spawn.lerp(wait_at, u)
            return p, yaw_to(spawn, wait_at), {"crouch": 0.15}, 1, True
        tgt = bite_target(min(t, rel))
        if t < rel + 12:                                              # lunge, bite and shake, let go
            k = sm((t - run_end) / 6) if t < rel else 1 - sm((t - rel) / 12)
            base = wait_at if t < rel else wait_at.lerp(back, sm((t - rel) / 12))
            s = {"lunge": k, "jaw": (0.9 * k if t < bite_f else 0.3) if t < rel else 0.5, "shake": 1.0 if bite_f < t < rel else 0.0, "crouch": 0.2}
            return base, yaw_to(base, tgt), dict(s, at=("snout", tgt, k)), 0, k < 1e-3
        lp = cut_f - 14
        if t < lp:                                                    # growls, waiting
            return back, yaw_to(back, am), {"crouch": 0.45, "jaw": 0.35 + 0.15 * math.sin(t * 0.9), "lookPitch": 0.2}, 0, True
        if t <= cut_f:                                                # leaps at him: meets the blade
            w = sm((t - lp) / 14)
            return back, yaw_to(back, am), {"crouch": 0.3 * (1 - w), "jaw": 0.9, "lunge": w, "leap": w, "at": ("chest", cut_pt, w)}, 0, w < 1e-3
        u = sm((t - cut_f) / 10); v = sm((t - cut_f - 8) / 20)       # cut: drops, sinks into the shadow
        drop = cut_pt + Vector((-0.4 * u, 0.15 * side * u, -(cut_pt.z - 0.75) * u - 1.4 * v))
        return back, yaw_to(back, am), {"crouch": 0.5 * u, "jaw": 0.5, "lunge": 1 - u, "leap": 1 - u, "at": ("chest", drop, 1.0)}, 0, False
    st.cut_pt = cut_pt
    return st


def cut_point(f, clip_z=(0.6, 1.6)):
    """the middle of the blade (hand to tip) at the cut frame: where the dog must be"""
    p = MT["hand_r"][f].lerp(MT["blade_r"][f], 0.6); return Vector((p.x, p.y, clamp(p.z, *clip_z)))


DW, DB = Dog("DogWhite", (0.82, 0.82, 0.8)), Dog("DogBlack", (0.05, 0.05, 0.06))
DW.bake(dog_state(-1, 0, BITE_W, lambda t: MT["hand_r"][t].lerp(MT["spine_03"][t], 0.25), CUT_W, cut_point(CUT_W)))
DB.bake(dog_state(1, 6, BITE_B, lambda t: MT["calf_l"][t], CUT_B, cut_point(CUT_B)))
DOGS = (DW, DB)
# shadow pools: under Megumi as he signs, under each dog as it rises and sinks
pools = [(pool_disc("PoolHero"), lambda t: HT_["Hips"][t] * Vector((1, 1, 0)) + Vector((0.2, 0, 0.004)), lambda t: 1.1 * env(t, SIGN + 10, RISE - 4, RISE + 40, RISE + 56))]
for d, dt, cut in ((DW, 0, CUT_W + 1), (DB, 6, CUT_B + 1)):
    pools.append((pool_disc("Pool" + d.root.name), lambda t, d=d: Vector((d.track["body"][min(max(t, RISE + 30), END)].x, d.track["body"][min(max(t, RISE + 30), END)].y, 0.005)) if t > RISE + 30 else d.track["body"][min(RISE + 34, END)] * Vector((1, 1, 0)) + Vector((0, 0, 0.005)),
                  lambda t, dt=dt, cut=cut: 0.75 * (env(t, RISE + dt - 6, RISE + dt, RISE + dt + 26, RISE + dt + 34) + env(t, cut - 4, cut + 2, cut + 22, cut + 30))))
for o, at, size in pools:
    for t in range(END + 1):
        o.location = at(t); s = max(size(t), 1e-3); o.scale = (s, s, 1); o.hide_render = s < 0.01
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- the shadow blast: charged in the hand, thrown, impact
fb = B[FIN]; F_HIT = fb["hit"]; P_HIT = MT["spine_03"][F_HIT].copy()
orb = V.Orb("Shadow", SHADOW, light_w=60, core_strength=4)
ORB = {}
for t in range(END + 1):
    c0, rel = F_HIT - CHARGE, F_HIT - FLY
    if t < c0: pos, rad = HAND[t], 0.0
    elif t < rel: pos, rad = HAND[t], 0.1 * sm((t - c0) / 14)
    elif t < F_HIT: pos, rad = HAND[rel].lerp(P_HIT, (t - rel) / FLY), 0.1
    else: pos, rad = P_HIT, 0.3 * (1 - sm((t - F_HIT) / 8))
    ORB[t] = pos.copy(); orb.key(t, pos, max(rad, 0.0), 1.0 + 1.5 * (t >= F_HIT))
fl = bpy.data.lights.new("Flash", "POINT"); fl.color = SHADOW
flash = bpy.data.objects.new("Flash", fl); S.collection.objects.link(flash); flash.location = P_HIT + Vector((0, -0.6, 0.3))
for t in range(END + 1): fl.energy = 1800 * math.exp(-(t - F_HIT) / 4) if t >= F_HIT else 0; fl.keyframe_insert("energy", frame=t)
K.puff("Dust", (P_HIT.x + 0.9, 0, 0.2), F_HIT + 10, END, size=1.4, dens=1.4, grow=18, fade=60)

# ---------------------------------------------------------------- cameras (+ autocam fixes)
SH, MH = HT_["Head"], MT["Head"]
hpts = lambda k: [SH[k] + Vector((0, 0, 0.14)), SH[k] - Vector((0, 0, 0.8))]
mpts = lambda k: [MH[k] + Vector((0, 0, 0.14)), MT["pelvis"][k]]
dpts = lambda k: [d.track["head"][k] for d in DOGS if d.track["body"][k].z > -0.3] + [d.track["body"][k] for d in DOGS if d.track["body"][k].z > 0.1]
both = lambda t: fk.pool(t, lambda k: hpts(k) + mpts(k), END)
CUBE_PTS = [CUBE_C + Vector((-1.5, -1.5, 3.0)), CUBE_C + Vector((1.5, -1.5, 0.0))]


def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]
    if kind == "open": return fk.fit(fk.pool(t, lambda k: mpts(k) + CUBE_PTS, END), lens, 0.3 - 0.1 * u, 0.25, dmin=4.0)
    if kind == "able": return fk.fit(fk.pool(t, lambda k: [MH[k] + Vector((0, 0, 0.14)), MT["spine_03"][k]] + BLADE_TIP[k], END), lens, 0.15 + 0.25 * u, 0.0, dmin=1.3)
    if kind == "wide": return fk.fit(both(t), lens, 0.45 - 0.3 * u, 0.2, dmin=3.0)
    if kind == "two": return fk.fit(both(t), lens, 0.2 - 0.25 * u, 0.1)
    if kind == "two2": return fk.fit(both(t), lens, -0.25 + 0.3 * u, 0.15)
    if kind == "ots": return fk.fit(both(t), lens, -0.8 + 0.2 * u, 0.12)
    if kind == "summon": return fk.fit(fk.pool(t, lambda k: hpts(k) + [HAND[k]], END), lens, -0.45 + 0.25 * u, 0.0, dmin=1.3)
    if kind == "dogs": return fk.fit(fk.pool(t, lambda k: hpts(k) + dpts(k) + [HT_["Hips"][k] + Vector((0.55, 0.75, 0)), HT_["Hips"][k] + Vector((0.55, -0.75, 0))], END), lens, -0.25 + 0.15 * u, 0.05, dmin=2.2)
    if kind == "chase": return fk.fit(fk.pool(t, lambda k: mpts(k) + dpts(k), END), lens, 0.25 - 0.2 * u, 0.2, dmin=2.4)
    if kind == "bite": return fk.fit(fk.pool(t, lambda k: mpts(k) + dpts(k), END), lens, 0.65 - 0.2 * u, 0.05, dmin=1.8)
    if kind == "slashdog": return fk.fit(fk.pool(t, lambda k: mpts(k) + dpts(k) + BLADE_TIP[k], END), lens, 0.35 + 0.2 * u, 0.1, dmin=2.0)
    if kind == "charge": return fk.fit(fk.pool(t, lambda k: hpts(k) + [HAND[k]], END), lens, -0.6 + 0.25 * u, 0.0, dmin=1.2)
    if kind == "impact": return fk.fit(fk.pool(t, lambda k: mpts(k) + [MX[k] * AXIS + Vector((0.8, 0, 0.3))], END), lens, 0.5 - 0.15 * u, 0.15)
    if kind == "down": return fk.fit(fk.pool(t, lambda k: mpts(k) + [MT["foot_l"][k], MT["hand_r"][k]], END), lens, 0.25 + 0.2 * u, 0.6, dmin=2.0)
    if kind == "getup": return fk.fit(fk.pool(t, lambda k: mpts(k) + BLADE_TIP[k], END), lens, -0.15 + 0.3 * u, 0.05, dmin=1.6)
    return loc, look


cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
HEADS = {"H": lambda t: SH[t] + Vector((0, 0, 0.06)), "M": lambda t: MH[t] + Vector((0, 0, 0.06))}
avoid = lambda t: [(HT_["Hips"][t], 0.5), (SH[t], 0.3), (MT["pelvis"][t], 0.45), (MT["spine_03"][t], 0.4), (MH[t], 0.35)] + \
                  [(d.track["body"][t], 0.55) for d in DOGS if d.track["body"][t].z > -0.5] + [(CUBE_C + Vector((0, 0, 1.5)), 2.2)]
keep = lambda i, t: [HEADS[c](t) for c in SHOTS[i][3]]
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=keep)
for f in fixes: print("  autocam:", f)
cam = K.camera(cam_shots, END, override=ov, shakes=SHAKES)

# ---------------------------------------------------------------- beats.json (for beat_sfx.py)
os.makedirs(OUT, exist_ok=True)
xs, walks = m_plan(SPOTS)
FX = [{"file": "sfx100/metal_07.ogg", "frame": BLADES_OUT[0], "gain": 0.12, "rate": 1.6, "pan": 0.2},
      {"file": "sfx100/metal_07.ogg", "frame": RISEN - 12, "gain": 0.12, "rate": 1.6, "pan": 0.2},
      {"file": "creature/howl.ogg", "frame": RISE + 4, "gain": 0.1, "rate": 1.15, "pan": -0.2},
      {"file": "creature/barking_01.ogg", "frame": RISE + 40, "gain": 0.09, "pan": -0.1},
      {"file": "creature/barking_02.ogg", "frame": RISE + 52, "gain": 0.08, "pan": 0.1},
      {"file": "creature/eat_02.ogg", "frame": BITE_W, "gain": 0.16, "pan": 0.1},
      {"file": "creature/eat_03.ogg", "frame": BITE_B, "gain": 0.16, "pan": 0.1},
      {"file": "creature/hurt_02.ogg", "frame": CUT_W + 1, "gain": 0.1, "rate": 1.3, "pan": 0.0},
      {"file": "creature/hurt_04.ogg", "frame": CUT_B + 1, "gain": 0.1, "rate": 1.2, "pan": 0.0},
      {"file": "swish/swishes/swish-4.wav", "frame": CUT_W - 4, "gain": 0.22, "rate": 0.8, "pan": 0.15},
      {"file": "swish/swishes/swish-6.wav", "frame": CUT_B - 3, "gain": 0.22, "rate": 0.85, "pan": 0.15},
      {"file": "sfx100/splash_01.ogg", "frame": RISE, "gain": 0.1, "rate": 0.6, "lp": 9, "pan": -0.2},
      {"file": "sfx100/splash_01.ogg", "frame": CUT_W + 4, "gain": 0.08, "rate": 0.6, "lp": 9},
      {"file": "sfx100/splash_01.ogg", "frame": CUT_B + 4, "gain": 0.08, "rate": 0.6, "lp": 9},
      {"file": "creature/grunt_03.ogg", "frame": GETUP + 10, "gain": 0.1, "rate": 0.8, "pan": 0.15}]
LINES = [{"file": "able1.wav", "frame": 50, "gain": 0.4, "pan": 0.15},      # "Are you a warrior?"
         {"file": "meg1.wav", "frame": SIGN + 6, "gain": 0.4, "pan": -0.15},  # "Divine Dogs."
         {"file": "meg2.wav", "frame": 812, "gain": 0.38, "pan": -0.15},      # "Stay down."
         {"file": "able2.wav", "frame": RISEN - 13, "gain": 0.42, "pan": 0.15}] # "Again."
json.dump({"end": END, "fps": 30, "fly": FLY, "charge": CHARGE, "finisher": FIN,
           "beats": [{k: v for k, v in b.items()} for b in B.values()],
           "walks": [{"a": a, "b": b_, "who": "M"} for a, b_, _ in walks],
           "fx": FX, "lines": LINES}, open(os.path.join(OUT, "beats.json"), "w"), indent=1)


# ---------------------------------------------------------------- check
def check():
    bad = []
    for b in B.values():
        if b["bone"] == "HAND":
            d0 = (ORB[F_HIT - FLY] - HAND[F_HIT - FLY]).length; d1 = (ORB[F_HIT] - MT["spine_03"][F_HIT]).length
            print(f"  {b['name']}: leaves the hand {d0:.2f} m, hits {d1:.2f} m from the chest")
            if d0 > 0.2 or d1 > 0.3: bad.append(f"{b['name']}: not from the hand / misses")
            continue
        d = contact(b["name"])
        print(f"  contact {b['name']} @{b['hit']}: {d:.2f} m  (spot {SPOTS[b['name']]:.2f})")
        if d > 0.3: bad.append(f"{b['name']} misses ({d:.2f} m)")
    for d, f, tgt in ((DW, BITE_W, lambda t: MT["hand_r"][t].lerp(MT["spine_03"][t], 0.25)), (DB, BITE_B, lambda t: MT["calf_l"][t])):
        e = (d.track["snout"][f] - tgt(f)).length; print(f"  bite {d.root.name} @{f}: snout {e:.2f} m from the target")
        if e > 0.12: bad.append(f"{d.root.name} bite misses ({e:.2f})")
    for d, f in ((DW, CUT_W), (DB, CUT_B)):
        e = min(fk.seg_dist(d.track[k][f], MT["hand_r"][f], BLADE_TIP[f][0]) for k in ("chest", "head", "body"))
        print(f"  cut {d.root.name} @{f}: blade {e:.2f} m from the dog")
        if e > 0.35: bad.append(f"cut {d.root.name} misses ({e:.2f})")
    bad += fk.teleports({"hero": HT_["Hips"], "monster": {t: p for t, p in MT["pelvis"].items() if t <= F_HIT}}, END)
    bad += fk.teleports({"monster thrown": {t: p for t, p in MT["pelvis"].items() if t >= F_HIT}}, END, maxd=0.45)
    bad += fk.teleports({d.root.name: {t: p for t, p in d.track["body"].items() if RISE + 30 <= t <= CUT_B - 2} for d in DOGS}, END, maxd=0.25)
    bad += fk.feet("hero", HT_["LeftFoot"], HT_["RightFoot"], range(END + 1))
    bad += fk.feet("monster", MT["foot_l"], MT["foot_r"], range(F_HIT), hi=0.3)
    bad += fk.overlap({k: HT_[k] for k in ("Spine2", "Hips", "Head")}, {k: MT[k] for k in ("spine_03", "pelvis", "Head")}, range(END + 1))
    for d in DOGS:
        bad += fk.overlap({"dog": d.track["body"]}, {k: MT[k] for k in ("spine_03", "pelvis")}, range(RISE + 30, CUT_B), r=0.35, what=f"{d.root.name} inside Able")
        bad += fk.overlap({"dog": d.track["body"]}, {k: HT_[k] for k in ("Spine2", "Hips")}, range(RISE + 30, CUT_B), r=0.35, what=f"{d.root.name} inside Megumi")
    bad += fk.overlap({"w": DW.track["body"]}, {"b": DB.track["body"]}, range(RISE + 30, CUT_W), r=0.5, what="dogs inside each other")
    bad += [f"crossed over @{t}" for t in range(END + 1) if MX[t] < hx(t) + 0.45]
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], HEADS, END)
    bad += fk.camera_inside(S, cam, avoid, END)
    tracks = {**{f"h{k}": HT_[k] for k in TRACK}, **{f"m{k}": MT[k] for k in MBONES}, **{f"d{d.root.name}": d.track["head"] for d in DOGS}}
    bad += fk.still(S, cam, tracks, END)
    fk.report(bad)


if MODE == "check": check()
else:
    K.render(MODE, OUT, "m076", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

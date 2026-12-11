"""Gojo vs SCP-939 (vertical Short, ~32 s). A red-lit concrete corridor. A 939 prowls in and lunges at Gojo:
Infinity stops it in mid-air, a jab flicks it away. A second one drops from the ceiling and mimics a voice ("help me").
Gojo's cross meets the first one mid-leap; the second claws at his back and stops on Infinity; he turns and hooks it.
Both lunge at once: Blue (from his hand) drags them up into each other. Red (from his hand) blasts the second one away.
The first one calls his name... and charges into Hollow Purple. Gojo walks off, hears his name again, and turns
around to a whole pack in the dark. Hits get flinches and staggers; nothing falls over except to the finisher.

  ~/blendervenv/bin/python gojo_vs_939.py -- preview|motion|final|check OUT JJK_MODELS [frames | a-b]
  JJK_MODELS holds gojo/gojo.fbx and scp939.glb (the original low-poly 939 from last-light/kit3d/scp939/hound.js,
  exported with kit3d/scp939export/export.js).
  check: no render. Bakes everything and prints every glitch it can measure (hits that miss, attacks that touch
  Gojo through Infinity, orbs that do not come out of his hand, teleports, feet, framing, still stretches).
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vslib as K
import vaporise
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
A = K.clips()
PI = math.pi
FACE_R, FACE_L = PI / 2, -PI / 2          # yaw that faces +X / -X (the fight axis)
BLUE, RED, PURPLE = (0.12, 0.38, 1.0), (1.0, 0.07, 0.04), (0.62, 0.16, 1.0)
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))

# ---------------------------------------------------------------- timing (30 fps)
G_IN0, G_IN1 = 28, 74          # Gojo walks in
PROWL1, NOTICE = 60, 62        # A prowls in, hears him
CHG0, LEAP0, STOP = 82, 98, 106     # A charges, leaps... Infinity stops it in mid-air
JAB0 = 128; FLICK = JAB0 + 5   # the jab lands (Punch_Jab peaks on clip frame 5)
LAND1, SLID1 = 146, 160        # A lands on its feet, skids
DROP0, DROP1 = 150, 168        # B drops from the ceiling
BWALK0, BWALK1 = 172, 232      # B circles behind Gojo
MIM1A, MIM1B = 184, 216        # B mimics: "help me..."
ACH0, ALEAP = 214, 232         # A charges again and leaps
CROSS0 = 233; CROSS = CROSS0 + 7    # Gojo's cross meets it mid-leap (Punch_Cross peaks on clip frame 7)
ALAND = 252
BCH0, BSWIPE, BSTOP = 238, 252, 258  # B charges from behind and swipes; the claw stops on Infinity
TURN1A, TURN1B = 258, 268      # Gojo turns to B
HOOK0 = 268; HOOK = HOOK0 + 6  # the hook lands
CR0 = 290                      # both crouch, either side of him
BLUE0, LUNGE2 = 294, 300       # his hand comes up; both lunge
BORB, BUP0, BUP1 = 302, 306, 316    # Blue at his hand, then it rises over his head
CLASH, DROP2, FLOOR2 = 326, 330, 342  # dragged into each other; dropped; they land on their feet
BBACK1 = 370; BCH2 = 372       # B backs off, then charges again
RED0, RORB, SHOOT_R = 374, 380, 396  # Red at his hand
RREL = SHOOT_R + 3; RHIT = RREL + 8; BLOWN = RHIT + 34
ABACK1 = 380                   # A backs off to the right
TURN3A, TURN3B = 432, 448      # Gojo faces A again
MIM2A, MIM2B = 456, 494        # A mimics: "Satoru..."
HP0, HP_BLUE, HP_RED, HP_SPIRAL, HP_MERGE = 520, 530, 546, 562, 588
ACH2, SHOOT_P = 590, 604
LAUNCH = SHOOT_P + 3; PHIT = LAUNCH + 8
EXIT = 640
TURN4A, TURN4B = 688, 702; GWALK0, GWALK1 = 702, 758   # he walks off
VOICE = 760                    # "Satoru..." behind him
TURN5A, TURN5B = 772, 792      # he turns around
PACK0 = 784; PACK_JAW = (804, 818, 832, 846)
BLIND = 884                    # hand to the blindfold
END = 959
S.render.fps = 30; S.frame_start, S.frame_end = 0, END

GX = -0.6                      # where Gojo stands
GXW = GX - 2.2                 # where his walk-off ends


# ---------------------------------------------------------------- set: a wet concrete corridor, red emergency lamps
def build_set():
    conc = K.pbr("Concrete", (0.11, 0.11, 0.115), 0.5)
    nt = conc.node_tree; b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 8
    wet = nt.nodes.new("ShaderNodeMapRange"); wet.inputs["From Min"].default_value = 0.42; wet.inputs["From Max"].default_value = 0.62
    wet.inputs["To Min"].default_value = 0.08; wet.inputs["To Max"].default_value = 0.7
    nt.links.new(nz.outputs["Fac"], wet.inputs["Value"]); nt.links.new(wet.outputs["Result"], b.inputs["Roughness"])
    V.mesh_obj("Floor", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30), conc, smooth=False)
    wall = K.pbr("Wall", (0.085, 0.085, 0.09), 0.85)
    cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
    w = V.mesh_obj("BackWall", cube, wall, smooth=False); w.location = (0, 3.1, 2.2); w.scale = (40, 0.2, 4.4)
    for k in range(-8, 9):                                         # concrete ribs
        r = V.mesh_obj(f"Rib{k}", cube, wall, smooth=False); r.location = (k * 2.4, 2.85, 2.2); r.scale = (0.4, 0.35, 4.4)
    ceil = V.mesh_obj("Ceiling", cube, wall, smooth=False); ceil.location = (0, 0, 4.3); ceil.scale = (40, 14, 0.2)
    pipe_m = K.pbr("Pipe", (0.16, 0.15, 0.14), 0.35)
    for y, rad in ((2.3, 0.14), (1.9, 0.09), (-0.3, 0.11)):
        p = V.mesh_obj(f"Pipe{y}", lambda bm, rad=rad: bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=rad, radius2=rad, depth=40), pipe_m)
        p.location = (0, y, 3.85); p.rotation_euler = (0, PI / 2, 0)
    haz_y, haz_k = K.pbr("HazY", (0.6, 0.45, 0.03), 0.6), K.pbr("HazK", (0.02, 0.02, 0.02), 0.6)
    for k in range(-40, 41):                                       # hazard stripe along the foot of the wall
        s = V.mesh_obj(f"Haz{k}", cube, haz_y if k % 2 else haz_k, smooth=False); s.location = (k * 0.4, 2.98, 0.2); s.scale = (0.4, 0.02, 0.4)
        s.rotation_euler = (0, 0.6, 0)
    # stencil on the wall
    paint = K.pbr("Paint", (0.55, 0.42, 0.06), 0.7)
    for txt, x, z, size in (("SCP-939", 3.6, 2.35, 0.55), ("HABITAT  B", 3.6, 1.85, 0.3), ("NO SOUND", -4.6, 2.2, 0.4)):
        cu = bpy.data.curves.new(txt, "FONT"); cu.body = txt; cu.size = size; cu.align_x = "CENTER"
        try: cu.font = bpy.data.fonts.load(K.FONT)
        except Exception: pass
        o = bpy.data.objects.new(txt, cu); S.collection.objects.link(o); o.location = (x, 2.99, z); o.rotation_euler = (PI / 2, 0, 0)
        o.data.materials.append(paint)
    # red emergency lamps (they pulse), cold tube lights overhead (one flickers)
    red_m, red_s = V.emit_mat("EmLamp", (1.0, 0.08, 0.04))
    lamps = []
    for x in (-7.2, -2.4, 2.4, 7.2):
        o = V.mesh_obj(f"Lamp{x}", cube, red_m, smooth=False); o.location = (x, 2.72, 3.2); o.scale = (0.3, 0.12, 0.16)
        ld = bpy.data.lights.new(f"Red{x}", "POINT"); ld.color = (1.0, 0.1, 0.05); ld.shadow_soft_size = 0.4
        lo = bpy.data.objects.new(f"Red{x}", ld); S.collection.objects.link(lo); lo.location = (x, 2.3, 3.0); lamps.append(ld)
    tube_m, tube_s = V.emit_mat("Tube", (0.85, 0.92, 1.0))
    for x in (-4.8, 0.0, 4.8):
        o = V.mesh_obj(f"Tube{x}", cube, tube_m, smooth=False); o.location = (x, 0.6, 4.15); o.scale = (1.6, 0.08, 0.05)
    wd = bpy.data.worlds.new("W"); S.world = wd; wd.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.004, 0.006, 1)
    for nm, loc, rot, e, c, size in (("Key", (-2.6, -3.6, 4.0), (45, 0, -30), 520, (0.78, 0.86, 1.0), 3),
                                     ("Top", (0.0, 0.6, 3.9), (0, 0, 0), 500, (0.85, 0.92, 1.0), 4),
                                     ("Fill", (3.2, -3.8, 2.2), (68, 0, 42), 200, (0.8, 0.82, 1.0), 4),
                                     ("RimRed", (1.0, 2.6, 2.8), (-60, 0, 180), 650, (1.0, 0.16, 0.08), 6)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c
        o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc
        o.rotation_euler = [math.radians(v) for v in rot]
        K.LIGHTS.append((ld, ld.energy))
    pack_l = bpy.data.lights.new("PackRed", "AREA"); pack_l.size = 5; pack_l.color = (1.0, 0.12, 0.06)
    po = bpy.data.objects.new("PackRed", pack_l); S.collection.objects.link(po); po.location = (5.0, -1.5, 3.4); po.rotation_euler = (math.radians(35), 0, math.radians(20))
    for t in range(END + 1):
        pulse = 0.5 + 0.5 * math.sin(t * 0.21)
        red_s.default_value = 3 + 5 * pulse; red_s.keyframe_insert("default_value", frame=t)
        for ld in lamps: ld.energy = 60 + 90 * pulse; ld.keyframe_insert("energy", frame=t)
        fl = 0.15 if (t % 37 in (3, 4, 9) or t % 61 == 20) else 1.0
        tube_s.default_value = 4 * fl; tube_s.keyframe_insert("default_value", frame=t)
        pack_l.energy = (180 + 220 * pulse) * sm((t - PACK0 + 10) / 20); pack_l.keyframe_insert("energy", frame=t)


build_set()


# ---------------------------------------------------------------- SCP-939: the original low-poly hound, posed by its joint empties
def hound_mats(tag):
    skin = K.pbr("939Skin" + tag, (0.42, 0.03, 0.025), 0.32)
    nt = skin.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7; nz.inputs["Detail"].default_value = 9
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.09, 0.004, 0.004, 1); cr.color_ramp.elements[1].color = (0.5, 0.045, 0.03, 1)
    cr.color_ramp.elements[0].position = 0.38; cr.color_ramp.elements[1].position = 0.62
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.45
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Subsurface Weight"].default_value = float(os.environ.get("G939_SSS", 0.25)); b.inputs["Subsurface Radius"].default_value = (0.6, 0.08, 0.05)
    b.inputs["Coat Weight"].default_value = 0.3
    return {"HoundSkin": skin, "HoundTooth": K.pbr("939Tooth" + tag, (0.8, 0.74, 0.6), 0.35),
            "HoundGum": K.pbr("939Gum" + tag, (0.07, 0.004, 0.004), 0.18), "HoundPit": K.pbr("939Pit" + tag, (0.1, 0.006, 0.006), 0.2),
            "HoundRib": K.pbr("939Rib" + tag, (0.45, 0.12, 0.1), 0.4), "HoundRidge": K.pbr("939Ridge" + tag, (0.035, 0.008, 0.008), 0.4)}


SHARED = hound_mats("")
HIDE = Vector((0, 40, -30))          # where an unused hound waits (far away, under the floor)


class Hound:
    """One 939: its joint empties, a pose(t, state, loc, yaw, pitch, roll) and per-frame tracked points."""
    def __init__(self, name, scale=1.2, own_mats=False):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, "scp939.glb"))
        new = [o for o in bpy.data.objects if o not in before]
        self.n = {}
        for o in new:
            if o.type == "EMPTY": self.n[o.name.split(".")[0]] = o; o.rotation_mode = "XYZ"
        self.root = self.n["SCP939"]; self.root.name = name; self.name = name
        self.meshes = [o for o in new if o.type == "MESH"]
        mats = hound_mats("_" + name) if own_mats else SHARED
        for o in self.meshes:
            for s in o.material_slots:
                s.material = mats.get(s.material.name.split(".")[0] if s.material else "HoundSkin", mats["HoundSkin"])
        self.scale = scale
        self.track = {k: {} for k in ("tip", "head", "snout", "chest", "body", "claw", "foot0", "foot1", "foot2", "foot3")}
        self.phase = 0.0; self.prev = None

    def set_pose(self, t, s, loc, yaw, pitch=0.0, roll=0.0):
        ts = t / 30; n = self.n
        walk, cr, ph = s.get("walk", 0), s.get("crouch", 0), s.get("phase", self.phase)
        bre = s.get("breathe", 0.4); br = math.sin(ts * (2 + 3 * bre)) * (0.008 + 0.012 * bre)
        lun, jaw, lp, ly = s.get("lunge", 0), s.get("jaw", 0), s.get("lookPitch", 0), s.get("lookYaw", 0)
        hr = s.get("headRoll", 0)
        n["body"].location = (0, 0, 0.78 - 0.22 * cr + abs(math.sin(ph)) * 0.025 * walk + br)
        n["body"].rotation_euler = (0.06 * cr - 0.12 * lun, -math.sin(ph) * 0.04 * walk, 0)
        sn = s.get("sniff", 0) * math.sin(ts * 13) * 0.06
        n["neck"].rotation_euler = (0.25 * cr - lp * 0.5 + sn + 0.12 * lun, -hr * 0.5, ly * 0.55)
        n["head"].rotation_euler = (-lp * 0.4 + sn * 0.5 - 0.1 * jaw, -hr, ly * 0.45)
        n["jaw"].rotation_euler = (jaw * 0.95, 0, 0)
        tuck, pad, swipe = s.get("leap", 0), s.get("paddle", 0), s.get("swipe", 0)
        for k in range(4):
            front = k < 2; off = (0, PI, PI * 0.5, PI * 1.5)[k]
            sw = math.sin(ph + off) * walk; lift = max(0, math.cos(ph + off)) * walk
            hip = sw * (0.55 if front else 0.5) + (-0.35 if front else 0.45) * cr - (0.3 if front else -0.2) * lun
            knee = (-lift * 0.5 + 0.7 * cr) if front else (lift * 0.6 - 0.55 * cr)
            hip += (-0.9 if front else 0.9) * tuck + 0.45 * math.sin(ts * 26 + k * 1.7) * pad
            if k == 0: hip = lerp(hip, -1.55, swipe); knee = lerp(knee, 0.25, swipe)
            n[f"hip{k}"].rotation_euler = (hip, 0, 0); n[f"knee{k}"].rotation_euler = (knee, 0, 0)
            n[f"foot{k}"].rotation_euler = (-(hip + knee) * 0.8, 0, 0)
        for i in range(6):
            n[f"tail{i}"].rotation_euler = ((-0.25 if i == 0 else 0.06) + 0.05 * math.sin(ts * 1.7 - i), 0, math.sin(ts * 2.2 - i * 0.7) * (0.1 + 0.12 * walk))
        r = self.root; r.location = loc; r.rotation_euler = (pitch, roll, yaw); r.scale = (self.scale,) * 3

    def points(self):
        bpy.context.view_layer.update()
        w = lambda k: self.n[k].matrix_world.translation.copy()
        tip, head, body, neck = w("tip"), w("head"), w("body"), w("neck")
        claw = self.n["foot0"].matrix_world @ Vector((0, -0.1, -0.03))
        return {"tip": tip, "head": head, "snout": head.lerp(tip, 0.6), "chest": body.lerp(neck, 0.55), "body": body,
                "claw": claw, "foot0": w("foot0"), "foot1": w("foot1"), "foot2": w("foot2"), "foot3": w("foot3")}

    def key(self, t):
        for o in [self.root] + [self.n[k] for k in self.n if k not in ("SCP939", "tip")]:
            o.keyframe_insert("rotation_euler", frame=t)
        self.root.keyframe_insert("location", frame=t); self.root.keyframe_insert("scale", frame=t)
        self.n["body"].keyframe_insert("location", frame=t)

    def bake(self, state):
        """state(t) -> (loc, yaw, pitch, roll, pose dict, gait 0..1). The gait phase follows the distance moved."""
        for t in range(END + 1):
            loc, yaw, pitch, roll, s, gait = state(t)
            loc = Vector(loc)
            if self.prev is not None and (loc - self.prev).length < 0.5:
                self.phase += 2 * PI * (loc - self.prev).length / (1.15 * self.scale) * (1 if gait else 0) + 0.04 * gait * (not s.get("walk"))
            self.prev = loc
            s = dict(s); s.setdefault("phase", self.phase); s.setdefault("walk", gait)
            self.set_pose(t, s, loc, yaw, pitch, roll)
            if loc.z == 0:                                                   # on the ground: plant the lowest foot on the floor
                pts = self.points(); low = min(pts[f].z for f in ("foot0", "foot1", "foot2", "foot3")) - 0.035
                self.root.location.z -= low
            self.key(t)
            for k, v in self.points().items(): self.track[k][t] = v

    def offset_for(self, s, yaw, pitch, roll, point, target, t=0):
        """root location that puts `point` (tip, snout, claw, chest...) exactly on `target` in this pose"""
        self.set_pose(t, dict(s, phase=s.get("phase", 0)), Vector((0, 0, 0)), yaw, pitch, roll)
        return Vector(target) - self.points()[point]


# ---------------------------------------------------------------- Gojo
G = K.Hero(os.path.join(MODELS, "gojo", "gojo.fbx"), 1.9, "Gojo")
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot"]
if "mixamorig:LeftHandMiddle2" in G.bname: TRACK.append("LeftHandMiddle2")
HB0 = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1)]
HB = HB0 + [
    (L.clip(A["Walk_Loop"], G_IN0, loop=True), lambda t: env(t, G_IN0 - 2, G_IN0 + 3, G_IN1 - 5, G_IN1 + 2)),
    (L.clip(A["Punch_Jab"], JAB0), lambda t: env(t, JAB0 - 2, JAB0 + 1, JAB0 + 13, JAB0 + 20)),
    (L.clip(A["Punch_Cross"], CROSS0), lambda t: env(t, CROSS0 - 2, CROSS0 + 1, CROSS0 + 15, CROSS0 + 22)),
    (L.clip(A["Melee_Hook"], HOOK0), lambda t: env(t, HOOK0 - 2, HOOK0 + 1, HOOK0 + 10, HOOK0 + 12)),
    (L.clip(A["Melee_Hook_Rec"], HOOK0 + 11), lambda t: env(t, HOOK0 + 10, HOOK0 + 12, HOOK0 + 22, HOOK0 + 28)),
    (L.hold(A["Spell_Simple_Enter"], 12), lambda t: env(t, BLUE0, BLUE0 + 7, DROP2 + 2, DROP2 + 12)),               # hand up: Blue
    (L.clip(A["Spell_Simple_Enter"], RED0), lambda t: env(t, RED0 - 1, RED0 + 2, RED0 + 11, RED0 + 13)),
    (L.clip(A["Spell_Simple_Idle_Loop"], RED0 + 12, loop=True), lambda t: env(t, RED0 + 10, RED0 + 13, SHOOT_R, SHOOT_R + 2)),
    (L.clip(A["Spell_Simple_Shoot"], SHOOT_R), lambda t: env(t, SHOOT_R, SHOOT_R + 2, SHOOT_R + 12, SHOOT_R + 22)),
    (L.clip(A["Spell_Simple_Enter"], HP0), lambda t: env(t, HP0, HP0 + 2, HP0 + 11, HP0 + 13)),
    (L.clip(A["Spell_Simple_Idle_Loop"], HP0 + 12, loop=True), lambda t: env(t, HP0 + 10, HP0 + 13, SHOOT_P, SHOOT_P + 2)),
    (L.clip(A["Spell_Simple_Shoot"], SHOOT_P, speed=0.8), lambda t: env(t, SHOOT_P, SHOOT_P + 2, SHOOT_P + 17, SHOOT_P + 20)),
    (L.clip(A["Spell_Simple_Exit"], EXIT, speed=0.8), lambda t: env(t, EXIT, EXIT + 2, EXIT + 15, EXIT + 22)),
    (L.clip(A["Walk_Loop"], GWALK0, loop=True), lambda t: env(t, GWALK0 - 3, GWALK0 + 3, GWALK1 - 4, GWALK1 + 3)),
    (L.hold(A["Interact"], 22), lambda t: env(t, BLIND, BLIND + 10, END + 5, END + 6)),
]
TURNS = ((TURN1A, TURN1B, FACE_R, FACE_L), (TURN3A, TURN3B, FACE_L, FACE_R), (TURN4A, TURN4B, FACE_R, FACE_L), (TURN5A, TURN5B, FACE_L, FACE_R))


def g_yaw(t):
    y = FACE_R
    for a, b, y0, y1 in TURNS:
        if t >= a: y = lerp(y0, y1, sm((t - a) / (b - a)))
    return y


def g_path(t):
    x = lerp(-3.0, GX, sm((t - G_IN0) / (G_IN1 - G_IN0))) if t < G_IN1 else GX
    if t >= GWALK0: x = lerp(GX, GXW, clamp((t - GWALK0) / (GWALK1 - GWALK0)))
    return x, 0, 0, g_yaw(t)


G.drive(HB, g_path, END, track=TRACK)
GH = G.track["Head"]
FWD = lambda t: Vector((math.sin(g_yaw(t)), -math.cos(g_yaw(t)), 0))
_hand = G.track["LeftHandMiddle2"] if "LeftHandMiddle2" in G.track else G.track["LeftHand"]
HAND = {t: _hand[t] + FWD(t) * (0.12 if "LeftHandMiddle2" in G.track else 0.2) + Vector((0, 0, 0.02)) for t in range(END + 1)}
GX_ = lambda t: g_path(t)[0]


def ahead(t, d, dz=0.0):
    """a point d m in front of Gojo's head (on his facing), dz up"""
    return GH[t] + FWD(t) * d + Vector((0, 0, dz))


# ---------------------------------------------------------------- the two fighters (A is vaporised: own materials)
HA = Hound("939A", own_mats=True)
HB_ = Hound("939B")
PACK = [Hound(f"939P{i}") for i in range(4)]

# solved contact positions (root offsets that put a body point exactly where it must be)
S_FROZEN = {"leap": 0.6, "lunge": 0.9, "jaw": 0.9}
PF = 0.28                                                                 # nose-down dive
A_FROZEN = HA.offset_for(S_FROZEN, FACE_L, PF, 0, "tip", ahead(STOP, 0.36, -0.06))      # Infinity: 36 cm short of his face
S_CROSSED = {"leap": 0.8, "lunge": 1.0, "jaw": 1.0}
A_CROSS = HA.offset_for(S_CROSSED, FACE_L, PF, 0, "snout", G.track["RightHand"][CROSS] + FWD(CROSS) * 0.06)
S_SWIPE = {"leap": 0.6, "lunge": 0.9, "jaw": 1.0}
_back = G.track["Spine2"][BSTOP] - FWD(BSTOP) * 0.33 + Vector((0, 0, 0.12))   # Infinity: the jaws stop 33 cm behind his back
B_SWIPE = HB_.offset_for(S_SWIPE, FACE_R, PF, 0, "tip", _back)
_fist = max((G.track[h][HOOK] for h in ("LeftHand", "RightHand")), key=lambda p: (p - G.track["Spine2"][HOOK]).dot(FWD(HOOK)))
B_PUSH = HB_.offset_for(dict(S_SWIPE, paddle=1.0, jaw=0.9), FACE_L - PI, PF, 0, "head", _fist + FWD(HOOK) * 0.04) - B_SWIPE   # strains into the hook: head meets the fist
ORB_B = Vector((GX, 0, 2.75))
S_PULLED = {"leap": 0.4, "paddle": 1.0, "jaw": 1.0, "lunge": 1.0}
A_CLASH = HA.offset_for(S_PULLED, FACE_L, -0.35, 0, "tip", ORB_B + Vector((0.16, 0, -0.26)))
B_CLASH = HB_.offset_for(S_PULLED, FACE_R, -0.35, 0, "tip", ORB_B + Vector((-0.16, 0, -0.26)))
print("solved", B_PUSH, A_FROZEN, A_CROSS, B_SWIPE, A_CLASH, B_CLASH)

A_LAND = Vector((A_FROZEN.x + 2.9, 0.15, 0))
A_PACE = Vector((3.9, 0.25, 0))
A_CR = Vector((GX + 3.6, -0.05, 0))
A_DROP = Vector((GX + 3.0, 0.0, 0))
A_BACK = Vector((3.7, 0.2, 0))


def arc(p0, p1, u, h):
    return Vector(p0).lerp(Vector(p1), u) + Vector((0, 0, h * 4 * u * (1 - u)))


def a_state(t):
    s = {"breathe": 0.5}
    if t < PROWL1:
        u = t / PROWL1; return (lerp(5.4, 2.9, u), lerp(0.4, 0.15, u), 0), FACE_L, 0, 0, dict(s, sniff=0.7, crouch=0.2, lookYaw=0.3 * math.sin(t * 0.07)), 1
    if t < CHG0:
        k = sm((t - NOTICE) / 8)
        return (2.9, 0.15, 0), FACE_L, 0, 0, dict(s, crouch=0.2 + 0.45 * sm((t - NOTICE) / 18), lookPitch=0.3 * k, jaw=0.25 * k * abs(math.sin(t * 0.5)), breathe=1), 0
    L0 = Vector((A_FROZEN.x + 1.15, 0.0, 0))
    if t < LEAP0:
        u = (t - CHG0) / (LEAP0 - CHG0); p = Vector((2.9, 0.15, 0)).lerp(L0, u ** 1.15)
        return p, FACE_L, 0, 0, dict(s, crouch=0.35 * (1 - u), lunge=0.3, jaw=0.3), 1
    if t < STOP:
        u = (t - LEAP0) / (STOP - LEAP0); p = arc(L0, A_FROZEN, sm(u), 0.25)
        return p, FACE_L, lerp(-0.25, PF, u), 0, dict(s, leap=0.6 * sm(u * 2), lunge=0.9 * u, jaw=0.9 * sm(u)), 0
    if t < FLICK:                                                                    # frozen on Infinity: struggling
        j = Vector((0.006 * math.sin(t * 2.3), 0.004 * math.sin(t * 3.1), 0.005 * math.sin(t * 2.9)))
        return A_FROZEN + j, FACE_L, PF, 0, dict(s, leap=0.6, paddle=1.0, lunge=0.9, jaw=0.5 + 0.45 * abs(math.sin(t * 0.45))), 0
    if t < LAND1:                                                                    # flicked away: head snapped back
        u = (t - FLICK) / (LAND1 - FLICK)
        p = arc(A_FROZEN, A_LAND, u, 0.35) - Vector((0, 0, A_FROZEN.z * sm(u) * 0)); p.z = lerp(A_FROZEN.z, 0, u) + 0.35 * 4 * u * (1 - u)
        return p, FACE_L + 0.25 * math.sin(u * PI), lerp(PF, -0.45, sm(u * 2)) * (1 - sm(u)), 0.25 * math.sin(u * PI), dict(s, leap=0.5 * (1 - u), lookPitch=0.8 * (1 - u), headRoll=0.4 * (1 - u), jaw=0.3), 0
    if t < SLID1:                                                                    # lands on its feet, skids, shakes its head
        u = (t - LAND1) / (SLID1 - LAND1); p = A_LAND + Vector((0.5 * sm(u), 0, 0))
        return p, FACE_L, 0, 0, dict(s, crouch=0.9 - 0.4 * u, lookYaw=0.45 * math.sin(t * 0.9) * (1 - u), jaw=0.2), 0
    if t < ACH0:
        u = (t - SLID1) / (ACH0 - SLID1); p0 = A_LAND + Vector((0.5, 0, 0))
        return p0.lerp(A_PACE, sm(u)), FACE_L, 0, 0, dict(s, crouch=0.4, jaw=0.15 + 0.15 * abs(math.sin(t * 0.3)), lookPitch=0.1), 1
    L2 = Vector((A_CROSS.x + 1.05, A_CROSS.y, 0))
    if t < ALEAP:
        u = (t - ACH0) / (ALEAP - ACH0); return A_PACE.lerp(L2, u ** 1.1), FACE_L, 0, 0, dict(s, crouch=0.3 * (1 - u), lunge=0.3, jaw=0.3), 1
    if t < CROSS:
        u = (t - ALEAP) / (CROSS - ALEAP); return arc(L2, A_CROSS, sm(u), 0.2), FACE_L, lerp(-0.2, PF, u), 0, dict(s, leap=0.8 * sm(u * 2), lunge=u, jaw=sm(u)), 0
    A_K = Vector((A_CROSS.x + 1.7, 0.55, 0))
    if t < ALAND:                                                                    # the cross: head snapped sideways, knocked away
        u = (t - CROSS) / (ALAND - CROSS); p = A_CROSS.lerp(A_K, sm(u)); p.z = lerp(A_CROSS.z, 0, u) + 0.2 * 4 * u * (1 - u)
        return p, FACE_L + 0.8 * sm(u), lerp(PF, 0, u), 0.35 * math.sin(u * PI), dict(s, leap=0.5 * (1 - u), headRoll=1.0 * (1 - sm(u)), lookYaw=0.6 * (1 - u), jaw=0.4), 0
    if t < CR0:
        u = (t - ALAND) / (CR0 - ALAND)
        p = (A_K + Vector((0.35 * sm(u * 3), 0, 0))).lerp(A_CR, sm((u - 0.35) / 0.65))
        return p, FACE_L + 0.8 * (1 - sm((u - 0.2) / 0.5)), 0, 0, dict(s, crouch=0.7, lookYaw=0.3 * math.sin(t * 0.8) * (1 - u), jaw=0.2), 1
    if t < LUNGE2:
        return A_CR, FACE_L, 0, 0, dict(s, crouch=0.75, jaw=0.3, breathe=1), 0
    PRE = Vector((GX + 2.7, 0, 0.7))
    if t < CLASH:                                                                    # lunges... dragged up by Blue
        if t < BUP1: u = (t - LUNGE2) / (BUP1 - LUNGE2); p = arc(A_CR, PRE, u, 0.5)
        else: u = (t - BUP1) / (CLASH - BUP1); p = PRE.lerp(A_CLASH, sm(u) ** 0.8)
        return p, FACE_L, lerp(0, -0.35, sm((t - BUP0) / 14)), 0, dict(s, leap=0.4, paddle=sm((t - BUP0) / 6), lunge=1.0, jaw=1.0), 0
    if t < DROP2:
        j = 0.012 * math.sin(t * 3.7); return A_CLASH + Vector((j, 0, 0)), FACE_L, -0.35, 0.15, dict(s, leap=0.4, paddle=1, lunge=1, jaw=1, headRoll=0.4), 0
    if t < FLOOR2:                                                                   # dropped: lands on its feet
        u = (t - DROP2) / (FLOOR2 - DROP2); p = A_CLASH.lerp(A_DROP, u); p.z = A_CLASH.z * (1 - u * u)
        return p, FACE_L, lerp(-0.35, 0, u), lerp(0.15, 0, u), dict(s, leap=0.4 * (1 - u), crouch=0.9 * (u > 0.85), jaw=0.5), 0
    if t < ABACK1:
        u = (t - FLOOR2) / (ABACK1 - FLOOR2); return A_DROP.lerp(A_BACK, sm(u)), FACE_L, 0, 0, dict(s, crouch=0.8 - 0.2 * u, lookYaw=0.35 * math.sin(t * 0.7) * (1 - u), jaw=0.3), 1
    if t < ACH2:                                                                     # pacing, then it calls his name
        y = 0.2 + 0.35 * math.sin((t - ABACK1) * 0.035)
        m = env(t, MIM2A, MIM2A + 3, MIM2B - 3, MIM2B)
        jaw = 0.15 + m * (0.25 + 0.45 * abs(math.sin(t * 0.55)) * abs(math.sin(t * 0.21)))
        return (A_BACK.x + 0.12 * math.sin((t - ABACK1) * 0.05), y, 0), FACE_L, 0, 0, dict(s, crouch=0.5, jaw=jaw, lookPitch=0.25 * m, breathe=0.8), 1
    P_PHIT = Vector((GX + 3.3, 0.0, 0))
    yb = 0.2 + 0.35 * math.sin((ACH2 - ABACK1) * 0.035)
    p0 = Vector((A_BACK.x + 0.12 * math.sin((ACH2 - ABACK1) * 0.05), yb, 0))
    if t < PHIT + 1:
        u = (t - ACH2) / (PHIT - ACH2); return p0.lerp(P_PHIT, u ** 1.15), FACE_L, 0, 0, dict(s, crouch=0.15, lunge=0.4, jaw=0.6), 1
    if t < PHIT + 45:                                                                # vaporised (pushed back by the blast)
        u = (t - PHIT) / 45; return P_PHIT + Vector((0.6 * sm(u * 2), 0, 0)), FACE_L, -0.15 * sm(u * 3), 0, dict(s, lunge=0.4, jaw=0.9, headRoll=0.2), 0
    return HIDE, FACE_L, 0, 0, s, 0


B_TOP = Vector((1.7, 1.75, 2.6))
B_FLOOR = Vector((1.7, 1.75, 0))
B_BEHIND = Vector((B_SWIPE.x - 1.3, 1.0, 0))
B_CR = Vector((GX - 3.6, 0.05, 0))
B_DROP = Vector((GX - 3.0, 0.0, 0))
B_BACK = Vector((-4.7, 0.1, 0))


def b_state(t):
    s = {"breathe": 0.5}
    if t < DROP0: return HIDE, FACE_L, 0, 0, s, 0
    if t < DROP1:                                                                    # drops from the ceiling pipes
        u = (t - DROP0) / (DROP1 - DROP0); p = B_TOP.lerp(B_FLOOR, u * u)
        return p, FACE_L, lerp(0.6, 0, u), 0, dict(s, leap=0.5 * (1 - u), crouch=0.6 * sm((u - 0.6) / 0.4), jaw=0.4), 0
    if t < BWALK0:
        return B_FLOOR, FACE_L, 0, 0, dict(s, crouch=0.6 + 0.3 * sm((t - DROP1) / 2) - 0.5 * (t - DROP1) / (BWALK0 - DROP1), jaw=0.3), 0
    if t < BWALK1:                                                                   # circles behind him, mimicking a voice
        u = (t - BWALK0) / (BWALK1 - BWALK0); p = B_FLOOR.lerp(B_BEHIND, sm(u))
        m = env(t, MIM1A, MIM1A + 3, MIM1B - 3, MIM1B)
        jaw = 0.1 + m * (0.25 + 0.45 * abs(math.sin(t * 0.6)) * abs(math.sin(t * 0.23)))
        yaw = lerp(FACE_L, FACE_L - PI, sm((u - 0.75) / 0.25))                       # turns round (through the back) to face him
        return p, yaw, 0, 0, dict(s, crouch=0.35, jaw=jaw, lookPitch=0.2 * m, sniff=0.4 * (1 - m)), 1
    if t < BSWIPE:                                                                   # charges at his back
        u = (t - BWALK1) / (BSWIPE - BWALK1); p = B_BEHIND.lerp(Vector((B_SWIPE.x - 0.5, B_SWIPE.y, 0)), u ** 1.1)
        return p, FACE_L - PI, 0, 0, dict(s, lunge=0.4, jaw=0.5, crouch=0.2), 1
    if t < BSTOP:                                                                    # leaps at his back
        u = (t - BSWIPE) / (BSTOP - BSWIPE); p = arc(Vector((B_SWIPE.x - 0.5, B_SWIPE.y, 0)), B_SWIPE, sm(u), 0.2)
        return p, FACE_L - PI, lerp(0, PF, u), 0, dict(s, leap=0.6 * sm(u * 2), lunge=0.9 * u, jaw=sm(u)), 0
    if t < HOOK:                                                                     # its jaws stop on Infinity, then strain closer as he turns
        j = 0.006 * math.sin(t * 2.9); return B_SWIPE + B_PUSH * sm((t - HOOK + 5) / 5) + Vector((j, 0, 0)), FACE_L - PI, PF, 0, dict(s, leap=0.6, paddle=1.0, lunge=0.9, jaw=0.5 + 0.45 * abs(math.sin(t * 0.5))), 0
    BK = Vector((B_SWIPE.x - 1.05, B_SWIPE.y - 0.15, 0))
    if t < HOOK + 16:                                                                # the hook: head snapped, knocked back, stays up
        u = (t - HOOK) / 16; p = (B_SWIPE + B_PUSH).lerp(BK, sm(u)); p.z = lerp(B_SWIPE.z + B_PUSH.z, 0, u) + 0.18 * 4 * u * (1 - u)
        return p, FACE_L - PI - 0.7 * math.sin(u * PI), lerp(PF, 0, u), -0.3 * math.sin(u * PI), dict(s, leap=0.6 * (1 - u), headRoll=-1.0 * (1 - sm(u)), lookYaw=-0.5 * (1 - u), jaw=0.4), 0
    if t < LUNGE2:
        u = (t - HOOK - 16) / (LUNGE2 - HOOK - 16); return BK.lerp(B_CR, sm(u)), FACE_R, 0, 0, dict(s, crouch=0.75 * sm(u * 2), jaw=0.3, lookYaw=0.3 * math.sin(t * 0.9) * (1 - u)), 1
    PRE = Vector((GX - 2.7, 0, 0.7))
    if t < CLASH:
        if t < BUP1: u = (t - LUNGE2) / (BUP1 - LUNGE2); p = arc(B_CR, PRE, u, 0.5)
        else: u = (t - BUP1) / (CLASH - BUP1); p = PRE.lerp(B_CLASH, sm(u) ** 0.8)
        return p, FACE_R, lerp(0, -0.35, sm((t - BUP0) / 14)), 0, dict(s, leap=0.4, paddle=sm((t - BUP0) / 6), lunge=1.0, jaw=1.0), 0
    if t < DROP2:
        j = 0.012 * math.sin(t * 3.7); return B_CLASH - Vector((j, 0, 0)), FACE_R, -0.35, -0.15, dict(s, leap=0.4, paddle=1, lunge=1, jaw=1, headRoll=-0.4), 0
    if t < FLOOR2:
        u = (t - DROP2) / (FLOOR2 - DROP2); p = B_CLASH.lerp(B_DROP, u); p.z = B_CLASH.z * (1 - u * u)
        return p, FACE_R, lerp(-0.35, 0, u), lerp(-0.15, 0, u), dict(s, leap=0.4 * (1 - u), crouch=0.9 * (u > 0.85), jaw=0.5), 0
    if t < BBACK1:
        u = (t - FLOOR2) / (BBACK1 - FLOOR2); return B_DROP.lerp(B_BACK, sm(u)), FACE_R, 0, 0, dict(s, crouch=0.8, jaw=0.35, lookYaw=-0.3 * math.sin(t * 0.7) * (1 - u)), 1
    P_RHIT = None
    if t < RHIT + 1:                                                                 # charges straight into Red
        u = clamp((t - BCH2) / (RHIT - BCH2)); return B_BACK.lerp(B_RHIT_AT, u ** 1.2), FACE_R, 0, 0, dict(s, crouch=0.6 * (1 - sm(u * 3)), lunge=0.4, jaw=0.6), 1
    if t < BLOWN:                                                                    # blasted down the corridor, tumbling
        u = (t - RHIT) / (BLOWN - RHIT); p = B_RHIT_AT.lerp(Vector((-9.5, 0.6, 0)), u ** 0.6); p.z = 1.1 * math.sin(u * PI) * (1 - u * 0.3)
        return p, FACE_R + 0.6 * u, -2.2 * u, 3.0 * u, dict(s, leap=0.6, paddle=0.6, jaw=0.6, headRoll=0.5), 0
    return HIDE, FACE_R, 0, 0, s, 0


B_RHIT_AT = Vector((GX - 3.0, 0.0, 0))
PACK_AT = (Vector((2.6, -0.55, 0)), Vector((3.7, 0.9, 0)), Vector((4.9, -0.15, 0)), Vector((5.8, 1.5, 0)))


def pack_state(i):
    def st(t):
        if t < PACK0 - 2: return HIDE, FACE_L, 0, 0, {}, 0
        u = clamp((t - PACK0) / 110); p = PACK_AT[i] + Vector((1.2 - 1.2 * sm(u) + 0.25 * i, 0, 0))
        jaw = sm((t - PACK_JAW[i]) / 8) * (0.7 + 0.25 * abs(math.sin(t * 0.2 + i)))
        return p, FACE_L + 0.12 * (i - 1.5), 0, 0, {"crouch": 0.55, "jaw": jaw, "lookPitch": 0.15, "breathe": 0.9, "sniff": 0.3 * (1 - sm((t - PACK_JAW[i]) / 8))}, 1
    return st


HA.bake(a_state)
HB_.bake(b_state)
for i, h in enumerate(PACK): h.bake(pack_state(i))
for h in [HA, HB_] + PACK: K.constant(h.root)          # they appear/disappear by moving: no motion-blur streaks

# ---------------------------------------------------------------- Infinity: rippling rings where an attack stops in front of him
rings = []
for k in range(3):
    m, s_ = V.emit_mat(f"Ripple{k}", (0.7, 0.86, 1.0), transparent_edges=True)
    o = V.mesh_obj(f"Ripple{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=1.0, radius2=1.0, depth=0.012), m)
    rings.append((o, s_))
rl = bpy.data.lights.new("RippleLight", "POINT"); rl.color = (0.6, 0.8, 1.0); rl.shadow_soft_size = 0.2
rlo = bpy.data.objects.new("RippleLight", rl); S.collection.objects.link(rlo)
STOPS = ((STOP, FLICK, HA, "tip"), (BSTOP, HOOK, HB_, "tip"))
for t in range(END + 1):
    ev = next(((a, b, h, p) for a, b, h, p in STOPS if a <= t < b + 4), None)
    if ev:
        a, b, h, pt = ev; c = h.track[pt][t]; g = GH[t] if h is HA else G.track["Spine2"][t]
        n = Vector((c.x - g.x, c.y - g.y, 0)).normalized(); pos = c - n * 0.04
        fade = 1 - sm((t - b) / 4)
    for k, (o, s_) in enumerate(rings):
        if ev:
            ph = ((t - a) / 11 + k / 3) % 1
            o.location = pos; o.rotation_euler = n.to_track_quat("Z", "Y").to_euler(); r = 0.06 + 0.34 * ph
            o.scale = (r, r, 1); s_.default_value = 2.2 * (1 - ph) * fade; o.hide_render = False
        else:
            o.scale = (1e-4,) * 3; s_.default_value = 0; o.hide_render = True
        o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_euler", frame=t); o.keyframe_insert("scale", frame=t)
        o.keyframe_insert("hide_render", frame=t); s_.keyframe_insert("default_value", frame=t)
    rlo.location = pos if ev else Vector((0, 0, -5)); rl.energy = 40 * fade if ev else 0
    rlo.keyframe_insert("location", frame=t); rl.keyframe_insert("energy", frame=t)

# ---------------------------------------------------------------- Blue, Red, Hollow Purple (all born at his hand)
blue = V.Orb("Blue", BLUE, light_w=250)
red = V.Orb("Red", RED, light_w=250)
purple = V.Orb("Purple", PURPLE, plasma=True, light_w=900, core_strength=10)
hp_blue = V.Orb("HPBlue", BLUE, light_w=200)
hp_red = V.Orb("HPRed", RED, light_w=200)
B_CHEST_RHIT = HB_.track["chest"][RHIT]
A_CHEST_PHIT = HA.track["chest"][PHIT]
ORBS = {}
for t in range(END + 1):
    # Blue (Lapse): at his hand, rises over his head, drags both in, collapses
    if t < BORB: p, r = HAND[t], 0.0
    elif t < BUP0: p, r = HAND[t], 0.09 * sm((t - BORB) / 4)
    elif t < BUP1: p, r = HAND[t].lerp(ORB_B, sm((t - BUP0) / (BUP1 - BUP0))), 0.09 + 0.05 * sm((t - BUP0) / 10)
    elif t < DROP2 + 3: p, r = ORB_B, 0.14 * (1 + 0.15 * math.sin(t * 1.3)) * (1 - sm((t - DROP2) / 3))
    else: p, r = ORB_B, 0.0
    blue.key(t, p, r, 1.2 + 1.5 * (BUP1 <= t < DROP2)); ORBS.setdefault("blue", {})[t] = (p.copy(), r)
    # Red (Reversal): at his hand, launched into B's chest
    if t < RORB: p, r = HAND[t], 0.0
    elif t <= RREL: p, r = HAND[t], 0.04 + 0.07 * sm((t - RORB) / 14)
    elif t < RHIT: p, r = HAND[RREL].lerp(B_CHEST_RHIT, (t - RREL) / (RHIT - RREL)), 0.11
    else: p, r = B_CHEST_RHIT, 0.11 * (1 - sm((t - RHIT) / 3))
    red.key(t, p, r, 1.4); ORBS.setdefault("red", {})[t] = (p.copy(), r)
    # Hollow Purple: blue and red beside the hand, spiralling in; purple swells and is fired
    P = HAND[t]
    for orb, t0, side in ((hp_blue, HP_BLUE, 1), (hp_red, HP_RED, -1)):
        grow = sm((t - t0) / 10)
        s_ = sm((t - HP_SPIRAL) / (HP_MERGE - HP_SPIRAL))
        rr = 0.4 * (1 - s_) ** 1.2; a = (0 if side > 0 else PI) + s_ * 4.5 * PI
        off = Vector((0, 0, 1)) * (rr * math.cos(a)) + Vector((1, 0, 0)) * (0.05 * (1 - s_) + rr * math.sin(a) * 0.5)
        rad = 0.065 * grow * (1 - sm((t - HP_MERGE + 2) / 3)) * (t < LAUNCH)
        orb.key(t, P + off, rad, 1.0 + 0.6 * s_); ORBS.setdefault("hp%d" % side, {})[t] = ((P + off).copy(), rad)
    if t < LAUNCH:
        rad = (0.05 + 0.17 * sm((t - HP_MERGE) / (SHOOT_P - HP_MERGE))) * (t >= HP_MERGE)
        pos = P.copy(); g = 1.0 + 2.5 * math.exp(-max(0, t - HP_MERGE) / 3) * (t >= HP_MERGE)
    elif t <= PHIT:
        u = (t - LAUNCH) / (PHIT - LAUNCH); pos = HAND[LAUNCH].lerp(A_CHEST_PHIT, u ** 1.2); rad = 0.22 + 0.5 * sm(u); g = 1.6
    else:
        pos = A_CHEST_PHIT + Vector((2.6 * (t - PHIT) ** 1.1, 0, 0)); rad = 0.72; g = 1.6 * (1 - sm((t - PHIT - 18) / 14)) + 0.001
        if t > PHIT + 34: rad = 0.0
    purple.key(t, pos, rad, g); ORBS.setdefault("purple", {})[t] = (pos.copy(), rad)

# impacts: shock rings and flashes (Blue clash, Red, Purple)
def burst(name, color, at, t0, size, energy, dur=14):
    m, s_ = V.emit_mat(name, color, transparent_edges=True)
    o = V.mesh_obj(name, V.sphere(1.0, 32), m)
    ld = bpy.data.lights.new(name + "L", "POINT"); ld.color = color; ld.shadow_soft_size = 0.6
    lo = bpy.data.objects.new(name + "L", ld); S.collection.objects.link(lo); lo.location = at + Vector((0, -0.7, 0.2))
    o.location = at
    for t in range(END + 1):
        k = t - t0
        o.scale = ((0.15 + size * sm(k / (dur * 0.8))) if k >= 0 else 1e-4,) * 3; s_.default_value = 1.4 * (1 - sm(k / dur)) if k >= 0 else 0
        o.hide_render = not (0 <= k < dur + 2); ld.energy = energy * math.exp(-k / 3.5) if k >= 0 else 0
        o.keyframe_insert("scale", frame=t); s_.keyframe_insert("default_value", frame=t); o.keyframe_insert("hide_render", frame=t); ld.keyframe_insert("energy", frame=t)


burst("ClashBurst", (0.5, 0.7, 1.0), ORB_B + Vector((0, 0, -0.2)), CLASH, 0.7, 900, 10)
burst("RedBurst", (1.0, 0.25, 0.1), B_CHEST_RHIT, RHIT, 1.3, 2500, 16)
burst("PurpleBurst", (0.75, 0.4, 1.0), A_CHEST_PHIT, PHIT, 1.8, 9000, 18)
# purple trail and floor scorch along its path
tm, trail_s = V.emit_mat("Trail", PURPLE, transparent_edges=True)
trail = V.mesh_obj("Trail", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=1, radius2=1, depth=2), tm)
scorch_m = K.pbr("Scorch", (0.01, 0.008, 0.01), 0.9); sb = scorch_m.node_tree.nodes["Principled BSDF"]
sb.inputs["Emission Color"].default_value = (*PURPLE, 1)
_n, _l = scorch_m.node_tree.nodes, scorch_m.node_tree.links                 # ragged burn edges, not a rectangle
_tc = _n.new("ShaderNodeTexCoord"); _nz = _n.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 6.0; _nz.inputs["Detail"].default_value = 6.0
_cr = _n.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].position = 0.42; _cr.color_ramp.elements[1].position = 0.55
_vm = _n.new("ShaderNodeVectorMath"); _vm.operation = "MULTIPLY"; _vm.inputs[1].default_value = (2.0, 2.0, 0.0)
_ln = _n.new("ShaderNodeVectorMath"); _ln.operation = "LENGTH"
_mr = _n.new("ShaderNodeMapRange"); _mr.inputs["From Min"].default_value = 0.45; _mr.inputs["From Max"].default_value = 1.0
_mr.inputs["To Min"].default_value = 1.0; _mr.inputs["To Max"].default_value = 0.0
_mu = _n.new("ShaderNodeMath"); _mu.operation = "MULTIPLY"
_tr = _n.new("ShaderNodeBsdfTransparent"); _mx = _n.new("ShaderNodeMixShader"); _out = _n["Material Output"]
_l.new(_tc.outputs["Object"], _nz.inputs["Vector"]); _l.new(_nz.outputs["Fac"], _cr.inputs["Fac"])
_l.new(_tc.outputs["Object"], _vm.inputs[0]); _l.new(_vm.outputs[0], _ln.inputs[0]); _l.new(_ln.outputs["Value"], _mr.inputs["Value"])
_l.new(_cr.outputs["Color"], _mu.inputs[0]); _l.new(_mr.outputs["Result"], _mu.inputs[1]); _l.new(_mu.outputs[0], _mx.inputs["Fac"])
_l.new(_tr.outputs[0], _mx.inputs[1]); _l.new(sb.outputs[0], _mx.inputs[2]); _l.new(_mx.outputs[0], _out.inputs["Surface"])
scorch = V.mesh_obj("Scorch", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5), scorch_m, smooth=False)
P_L = HAND[LAUNCH]
for t in range(END + 1):
    if t >= LAUNCH:
        pos = ORBS["purple"][t][0]; tail = P_L + Vector((0.15, 0, 0))
        ln = max(0.01, (pos - tail).length); thin = (0.34 * max(ORBS["purple"][t][1], 0.2)) * (1 - sm((t - PHIT) / 12)) + 1e-4
        trail.location = (tail + pos) / 2; trail.rotation_euler = (pos - tail).to_track_quat("Z", "Y").to_euler(); trail.scale = (thin, thin, ln / 2)
        trail_s.default_value = 3.0 * (1 - sm((t - PHIT) / 12))
        x1 = min(pos.x, A_CHEST_PHIT.x + 1.0)
        scorch.location = ((P_L.x + 0.3 + x1) / 2, 0, 0.004); scorch.scale = (max(0.01, x1 - P_L.x - 0.3), 1.3, 1)
        sb.inputs["Emission Strength"].default_value = (3 + 8 * math.exp(-max(0, t - PHIT) / 6)) * (1 - sm((t - PHIT) / 60))
    else:
        trail.scale = (1e-4,) * 3; trail_s.default_value = 0; scorch.scale = (1e-4,) * 3; scorch.location = (0, 0, -1)
        sb.inputs["Emission Strength"].default_value = 0
    for o in (trail, scorch): o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t)
    trail.keyframe_insert("rotation_euler", frame=t); trail_s.keyframe_insert("default_value", frame=t); sb.inputs["Emission Strength"].keyframe_insert("default_value", frame=t)

# A burns away (burn order is measured at frame 0, so use its frame-0 chest)
VAP = vaporise.Vaporise(HA.meshes, HA.track["chest"][0], start=PHIT, burn=24, push=Vector((1, 0, 0)))
for t in range(END + 1): VAP.key(t)
VAP.embers()

# ---------------------------------------------------------------- camera: always from the front (y < 0)
HEADS = {"G": lambda t: GH[t], "A": lambda t: HA.track["head"][t], "B": lambda t: HB_.track["head"][t],
         "P": lambda t: PACK[0].track["head"][t]}
SHOTS = [  # (first frame, kind or loc0, loc1, look0, look1, lens, subjects to keep framed)
    (0,          "prowl", None, None, None, 26, "A"),
    (G_IN0 + 12, "gin", None, None, None, 28, "G"),
    (CHG0 - 6,   "charge", None, None, None, 22, "A"),
    (LEAP0 - 2,  "infinity", None, None, None, 26, "G"),
    (STOP + 10,  "infclose", None, None, None, 34, "G"),
    (JAB0 - 4,   "two", None, None, None, 22, "G"),
    (DROP0 - 2,  "bdrop", None, None, None, 24, "B"),
    (BWALK0 + 10, "bmimic", None, None, None, 30, "B"),
    (ACH0 - 2,   "two", None, None, None, 22, "G"),
    (CROSS + 10, "bswipe", None, None, None, 26, "G"),
    (HOOK0 - 2,  "hookb", None, None, None, 24, "GB"),
    (CR0 - 6,    "wide", None, None, None, 20, "G"),
    (CLASH - 2,  "clash", None, None, None, 22, ""),
    (FLOOR2 - 4, "wide", None, None, None, 20, "G"),
    (RED0 - 2,   "redhand", None, None, None, 30, "G"),
    (SHOOT_R - 2, "redfire", None, None, None, 22, "G"),
    (RHIT + 14,  "amimic", None, None, None, 28, "A"),
    (HP0 - 4,    "hpface", None, None, None, 30, "G"),
    (HP_SPIRAL,  "hphand", None, None, None, 34, ""),
    (ACH2 - 2,   "acharge", None, None, None, 22, "A"),
    (SHOOT_P - 4, "hpfire", None, None, None, 20, "G"),
    (PHIT + 16,  "after", None, None, None, 26, "G"),
    (GWALK0 - 4, "walkoff", None, None, None, 26, "G"),
    (VOICE + 4,  "turn", None, None, None, 32, "G"),
    (TURN5B + 2, "pack", None, None, None, 24, "P"),
    (BLIND - 6,  "blind", None, None, None, 32, "G"),
    (BLIND + 40, "final", None, None, None, 28, "G"),
]


def fit(pts, lens, ang, h=0.1, dmin=2.0, mx=0.74, my=0.7):
    """camera loc/look that keeps every point in pts inside the 9:16 frame: looks at their middle from the front (-Y),
    swung `ang` radians round the vertical (+ = towards -X), backing off just far enough"""
    c = sum(pts, Vector((0, 0, 0))) / len(pts)
    d = Vector((math.sin(ang), math.cos(ang), 0)); r = Vector((d.y, -d.x, 0))      # view direction, camera right
    th, tv = 6.75 / lens * mx, 12.0 / lens * my
    D = dmin
    for p in pts:
        q = p - c; k = q.dot(d)
        D = max(D, abs(q.dot(r)) / th - k, abs(q.z - h) / tv - k)
    return c - d * D + Vector((0, 0, h)), c


def pool(t, f, w=6):
    """points from a window of frames round t, so the fitted camera glides instead of following every jolt"""
    return [p for k in range(max(0, t - w), min(END, t + w) + 1, 3) for p in f(k)]


def gpts(k): return [GH[k] + Vector((0, 0, 0.12)), GH[k] - Vector((0, 0, 0.75))]
def apts(k): return [HA.track["head"][k], HA.track["body"][k]] if HA.track["body"][k].z > -5 else []
def bpts(k): return [HB_.track["head"][k], HB_.track["body"][k]] if HB_.track["body"][k].z > -5 else []
def ppts(k): return [h.track["head"][k] for h in PACK if h.track["body"][k].z > -5]


def override(i, t, u, loc, look):
    kind = SHOTS[i][1]; g = GH[t]; gx = GX_(t)
    ah, bh = HA.track["head"][t], HB_.track["head"][t]
    if kind == "prowl": return ah + Vector((-0.9 + 0.15 * u, -1.35, -0.25)), ah + Vector((0.2, 0, -0.15))
    if kind == "gin": return Vector((gx + 0.9, -2.2 + 0.1 * u, 1.45)), Vector((gx + 0.3, 0, 1.25))
    if kind == "charge": return Vector((ah.x - 1.3, -1.9, 0.55)), ah + Vector((0.3, 0, -0.2))
    lens = SHOTS[i][5]
    if kind == "infinity": c = (GH[STOP] + HA.track["tip"][STOP]) / 2 + Vector((0.35, 0, -0.2)); return c + Vector((0.95 - 0.15 * u, -2.2 + 0.2 * u, 0.15)), c
    if kind == "infclose": c = g.lerp(HA.track["tip"][min(t, FLICK)], 0.5); return c + Vector((0.05, -1.25 + 0.15 * u, -0.02)), c
    if kind == "two": return fit(pool(t, lambda k: gpts(k) + apts(k)), lens, 1.0 - 0.15 * u, 0.15)
    if kind == "bdrop": return Vector((B_FLOOR.x - 0.2, -1.6, 1.0 + 0.6 * (1 - u))), bh + Vector((0, 0, -0.3))
    if kind == "bmimic": return bh + Vector((0.1, -1.2 + 0.15 * u, 0.1)), bh + Vector((0, 0, -0.05))
    if kind == "bswipe": return fit(pool(t, lambda k: gpts(k) + bpts(k)), lens, -1.0 + 0.15 * u, 0.15)
    if kind == "hookb": return fit(pool(t, lambda k: gpts(k) + bpts(k), 9), lens, -0.8 - 0.15 * u, 0.1)
    if kind == "wide": return Vector((gx + 0.1 * u, -4.3 + 0.2 * u, 1.55)), Vector((gx, 0, 1.25))
    if kind == "clash": return Vector((GX, -3.0 + 0.2 * u, 2.0)), ORB_B + Vector((0, 0, -0.45))
    if kind == "redhand": h = HAND[t]; c = h.lerp(g, 0.5); return c + Vector((-0.45, -1.85 + 0.2 * u, -0.05)), c
    if kind == "redfire": return fit(pool(t, lambda k: gpts(k) + [B_RHIT_AT + Vector((0, 0, 0.8))], 9), lens, -1.0 + 0.1 * u, 0.15)
    if kind == "amimic": return ah + Vector((-0.75 + 0.1 * u, -1.0, 0.05)), ah + Vector((0, 0, -0.05))
    if kind == "hpface": return g + Vector((0.95, -1.35 + 0.15 * u, -0.2)), g + Vector((0.2, 0, -0.2))
    if kind == "hphand": h = HAND[t]; return h + Vector((0.35, -1.0 + 0.1 * u, 0.05)), h + Vector((0.05, 0, 0))
    if kind == "acharge": return Vector((ah.x - 1.1, -1.8, 0.6)), ah + Vector((0.2, 0, -0.15))
    if kind == "hpfire": return fit(pool(t, lambda k: gpts(k) + [HA.track["body"][PHIT]], 9), lens, 1.0 - 0.1 * u, 0.2)
    if kind == "after": return Vector((gx + 1.6 - 0.8 * u, -2.5 + 0.6 * u, 1.35)), Vector((gx + 0.3 - 0.1 * u, 0, 1.15))
    if kind == "walkoff": return Vector((gx - 0.6, -2.3 + 0.1 * u, 1.4)), Vector((gx, 0, 1.2))
    if kind == "turn": return g + Vector((-0.9, -1.25 + 0.1 * u, -0.15)), g + Vector((-0.15, 0, -0.12))
    if kind == "pack": return Vector((gx - 1.0 + 0.2 * u, -1.35, 1.7)), Vector((4.3, 0.3, 0.75))
    if kind == "blind": return g + Vector((1.05 - 0.2 * u, -1.5 + 0.55 * u, -0.12)), g + Vector((0.2, 0, -0.12))
    if kind == "final": return g + Vector((-1.7 + 0.45 * u, -0.32, 0.12)), Vector((3.6, 0.2, 0.9)).lerp(g, 0.35)       # over his shoulder at the pack
    return loc, look


cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[5]) for s in SHOTS]
cam = K.camera(cam_shots, END, override=override, shakes=((FLICK, 0.02, 3), (CROSS, 0.02, 3), (HOOK, 0.02, 3), (CLASH, 0.04, 4),
                                                        (FLOOR2, 0.02, 3), (RHIT, 0.05, 5), (PHIT, 0.08, 7)))


# ---------------------------------------------------------------- check: measure every glitch we can, before rendering anything
def check():
    bad = []
    S.render.resolution_x, S.render.resolution_y = 720, 1280
    near = lambda a, b, f0, f1: min((a[f] - b[f]).length for f in range(f0, f1))
    # 1) hits connect (fist within 0.3 m of the snout or head on the contact frame)
    for nm, hand, h, t in (("jab", G.track["LeftHand"], HA, FLICK), ("cross", G.track["RightHand"], HA, CROSS)):
        d = min(near(hand, h.track["snout"], t - 1, t + 2), near(hand, h.track["head"], t - 1, t + 2))
        print(f"  contact {nm} @{t}: {d:.2f} m"); bad += [f"{nm} misses ({d:.2f} m)"] if d > 0.3 else []
    d = min(min(near(G.track[hd], HB_.track[p], HOOK - 2, HOOK + 3) for hd in ("LeftHand", "RightHand")) for p in ("snout", "head"))
    print(f"  contact hook @{HOOK}: {d:.2f} m"); bad += [f"hook misses ({d:.2f} m)"] if d > 0.3 else []
    # 2) Infinity: nothing touches him (25-50 cm short) while it holds
    for nm, h, pt, ref, a, b in (("A on Infinity", HA, "tip", GH, STOP, FLICK), ("B jaws on Infinity", HB_, "tip", G.track["Spine2"], BSTOP, HOOK)):
        ds = [(h.track[pt][t] - ref[t]).length for t in range(a, b)]
        print(f"  {nm}: {min(ds):.2f}-{max(ds):.2f} m"); bad += [f"{nm} gap {min(ds):.2f}-{max(ds):.2f}"] if min(ds) < 0.22 or max(ds) > 0.55 else []
    for nm, h in (("A", HA), ("B", HB_)):                         # no part of a hound inside Gojo at any time
        for t in range(END + 1):
            for p in ("tip", "snout", "claw", "chest"):
                for gb in ("Spine2", "Hips", "Head"):
                    if (h.track[p][t] - G.track[gb][t]).length < 0.18: bad.append(f"{nm} {p} inside Gojo's {gb} @{t}")
    # 3) the orbs come out of his hand
    for nm, f0, f1 in (("blue", BORB, BUP0), ("red", RORB, RREL + 1), ("hp1", HP_BLUE, HP_SPIRAL), ("purple", HP_MERGE, LAUNCH)):
        for t in range(f0, f1):
            p, r = ORBS[nm][t]
            if r > 0.005 and (p - HAND[t]).length > 0.45: bad.append(f"{nm} not at his hand @{t} ({(p - HAND[t]).length:.2f})")
    print(f"  red hits B's chest: {(ORBS['red'][RHIT][0] - HB_.track['chest'][RHIT]).length:.2f} m, purple hits A: {(ORBS['purple'][PHIT][0] - HA.track['chest'][PHIT]).length:.2f} m")
    print(f"  clash: A tip to B tip {(HA.track['tip'][CLASH] - HB_.track['tip'][CLASH]).length:.2f} m")
    # 4) no teleports (hounds while visible, Gojo always)
    for nm, tr, rng in (("Gojo", G.track["Hips"], range(1, END + 1)), ("A", HA.track["body"], range(1, PHIT + 2)),
                        ("B", HB_.track["body"], list(range(DROP0 + 1, RHIT + 1))), ("P0", PACK[0].track["body"], range(PACK0 + 1, END + 1))):
        for t in rng:
            d = (tr[t] - tr[t - 1]).length
            if d > (0.55 if nm != "Gojo" else 0.3): bad.append(f"{nm} jumps {d:.2f} m @{t}")
    # 5) feet on the floor: Gojo always; hounds while standing (hind feet)
    for t in range(END + 1):
        z = min(G.track["LeftFoot"][t].z, G.track["RightFoot"][t].z)
        if z < -0.04 or z > 0.25: bad.append(f"Gojo foot height {z:.2f} @{t}")
    for nm, h, st, rng in (("A", HA, a_state, range(0, PHIT)), ("B", HB_, b_state, range(BWALK0, RHIT))):
        for t in rng:
            loc = Vector(st(t)[0]); lowest = min(h.track["foot2"][t].z, h.track["foot3"][t].z)
            if loc.z == 0 and (lowest < -0.06 or lowest > 0.3): bad.append(f"{nm} hind feet at {lowest:.2f} @{t}")
    # 6) faces framed, camera never inside anybody
    for t in range(END + 1):
        i = max(k for k, s in enumerate(SHOTS) if s[0] <= t); subj = SHOTS[i][6]
        S.frame_set(t); bpy.context.view_layer.update()
        for ch in subj:
            p = HEADS[ch](t) + Vector((0, 0, 0.06))
            c = world_to_camera_view(S, cam, p)
            if not (0.06 < c.x < 0.94 and 0.08 < c.y < 0.95 and c.z > 0.4): bad.append(f"shot {i} ({SHOTS[i][1]}): {ch} head out of frame @{t} ({c.x:.2f},{c.y:.2f},{c.z:.2f})")
        cp = cam.matrix_world.translation
        if (cp - G.track["Hips"][t]).length < 0.55 or (cp - GH[t]).length < 0.35: bad.append(f"camera inside Gojo @{t}")
        for nm, h in (("A", HA), ("B", HB_)):
            if min((cp - h.track[k][t]).length for k in ("chest", "head", "body")) < 0.35: bad.append(f"camera inside {nm} @{t}")
    # 7) no still stretches
    still = 0
    for t in range(1, END + 1):
        mv = max((G.track[b][t] - G.track[b][t - 1]).length for b in TRACK)
        for h in [HA, HB_] + PACK:
            if h.track["body"][t].z > -5 and h.track["body"][t - 1].z > -5: mv = max(mv, (h.track["head"][t] - h.track["head"][t - 1]).length)
        S.frame_set(t); c1 = cam.matrix_world.translation.copy(); S.frame_set(t - 1); c0 = cam.matrix_world.translation.copy()
        mv = max(mv, (c1 - c0).length)
        still = still + 1 if mv < 0.01 else 0
        if still == 20: bad.append(f"nothing moves for 20 frames ending @{t}")
    print(f"CHECK {len(bad)} problems"); [print("  -", b) for b in bad[:300]]


if MODE == "check": check()
else:
    if MODE == "final":                                                     # keep a 960-frame render to a few hours
        S.cycles.max_bounces = int(os.environ.get("G939_BOUNCES", 4)); S.cycles.glossy_bounces = 2; S.cycles.diffuse_bounces = 2
        S.cycles.transparent_max_bounces = 8; S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
        S.cycles.adaptive_threshold = 0.05; K_SAMPLES = int(os.environ.get("G939_SPP", 16))
        if os.environ.get("G939_MB") == "0": K.MOTION_BLUR = False
    if os.environ.get("G939_CUTS"):                                         # the frames either side of a camera cut, without motion blur
        K.MOTION_BLUR = False; args = args[:3] + [",".join(str(f) for s0 in SHOTS[1:] for f in (s0[0] - 1, s0[0]))]
        print("CUTS", args[3])
    K.render(MODE, OUT, "g939", END, args[3:], samples=K_SAMPLES if MODE == "final" else 16, shots=None if os.environ.get("G939_CUTS") else [s[0] for s in SHOTS])

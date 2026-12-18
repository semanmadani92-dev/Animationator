"""Sukuna vs SCP-006, the Fountain of Youth (vertical Short, ~31 s). SCP-006 is not a brawler: it is a small spring
under a fake chemical plant whose water heals anything (tissue, sickness, damaged DNA). The Foundation's own rule:
anyone exposed is studied, then terminated, and incineration is the most effective method. So the fight is built on
that rule, never on the spring punching anyone:
  1. A soaked D-class walks away from the glowing spring towards Sukuna: "Hit me all you want. It heals."
  2. Jab, cross: he flinches, the bruises flash teal and fade. He punches back (a real hit on Sukuna's chest).
  3. Dismantle, then a flurry: every cut opens red... and closes in seconds with a teal glow. "See? Already gone."
  4. A heavy right sends him reeling. "Heals cuts? Then burn." Fuga, the flame arrow: he burns and falls (the only fall).
  5. "So that's why they burn you." The alarm: Procedure 006-Xi-12 (staff are told it is a toxic spill).
  6. Ending: the fire dies down. Teal veins pulse under the char; the fingers twitch. "Still healing? Interesting."

  ~/blendervenv/bin/python sukuna_vs_006.py -- preview|motion|final|check OUT JJK_MODELS [frames | a-b]
  JJK_MODELS holds yuji/yuji.fbx (bash ../jjk/get_models.sh ~/jjk_models). Everything else is procedural / CC0.
"""
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, Matrix, Quaternion, Euler
from bpy_extras.object_utils import world_to_camera_view
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vslib as K
import sukuna
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
A = K.clips()
PI = math.pi
FACE_R, FACE_L = PI / 2, -PI / 2          # yaw that faces +X / -X (the fight axis)
RED, FIRE, TEAL = (1.0, 0.06, 0.04), (1.0, 0.36, 0.06), (0.25, 0.95, 0.85)
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))

# ---------------------------------------------------------------- timing (30 fps)
J1, C1 = 88, 101; HIT1, HIT2 = J1 + 5, C1 + 7          # jab, cross (Punch_Jab peaks on clip frame 5, Punch_Cross on 7)
HIT3 = 136; SC0 = HIT3 - 7                              # the D-class punches back (Punch_Cross peaks on clip frame 7)
M1A, M1B = 6, 90                                       # D-class (walking in from the spring): "Hit me all you want. It heals."
D1E = 194; D1S = 204                                    # Dismantle 1: hand up, flick
D1 = [D1S + 2, D1S + 3, D1S + 5]                        # release frames (3 slashes)
D2S = 246
D2 = [D2S + 2, D2S + 4, D2S + 6, D2S + 9, D2S + 12]      # Dismantle 2: a flurry of 5
FLY = 3                                                 # frames a slash takes to land
HEAL_D, HEAL_L = 8, 22                                  # a cut starts closing HEAL_D frames after it lands, closed HEAL_L later
M2A, M2B = D2[-1] + FLY + 7, D2[-1] + FLY + 72          # D-class: "See? Already gone."
HOOK0 = 318; HOOK = HOOK0 + 9                           # a heavy straight right (Punch_Cross at 0.8 speed peaks on clip frame 7)
S1A = 334                                               # Sukuna: "Heals cuts? Then burn."
F_EN, F_ORB, F_ARROW, SHOOT_F = 346, 352, 372, 420      # Fuga: hand up, flame, the arrow forms, fire
F_REL = SHOOT_F + 3; FHIT = F_REL + 7
DEATH = FHIT + 2                                        # Death01 (falls back, hits the floor ~clip frame 26)
DET = DEATH + 20
S2A = 492                                               # Sukuna: "So that's why they burn you."
ALARM = 546                                             # the alarm: Procedure 006-Xi-12
FOLD = 566                                              # Sukuna folds his arms
VEIN0 = 640                                             # teal veins start pulsing under the char
TWITCH = [690, 716, 772, 826]                           # the fingers twitch
LOOKD0 = 700                                            # Sukuna looks down at the body
S3A = 790                                               # Sukuna: "Still healing? Interesting."
END = 915
S.render.fps = 30; S.frame_start, S.frame_end = 0, END

SX0 = -0.9                     # where Sukuna stands
SX1 = SX0 - 0.18               # ...after the punch shoves him back
SPRING = Vector((2.5, 1.9, 0)) # the spring (behind the D-class, the camera's right)


# ---------------------------------------------------------------- the spring room under the fake chemical plant
def build_set():
    con = K.pbr("Concrete", (0.16, 0.16, 0.17), 0.42)
    nt = con.node_tree; b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3; nz.inputs["Detail"].default_value = 8
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.09, 0.09, 0.1, 1); cr.color_ramp.elements[1].color = (0.24, 0.24, 0.25, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    rg = nt.nodes.new("ShaderNodeMapRange"); rg.inputs["To Min"].default_value = 0.2; rg.inputs["To Max"].default_value = 0.6
    nt.links.new(nz.outputs["Fac"], rg.inputs["Value"]); nt.links.new(rg.outputs["Result"], b.inputs["Roughness"])
    V.mesh_obj("Floor", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30), con, smooth=False)
    cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
    panel = K.pbr("Panel", (0.2, 0.21, 0.23), 0.45); seam = K.pbr("Seam", (0.05, 0.05, 0.06), 0.7)
    WY = 3.4
    back = V.mesh_obj("Back", cube, seam, smooth=False); back.location = (0, WY + 0.08, 2.5); back.scale = (24, 0.05, 5)
    for k in range(-6, 7):
        for j in range(3):
            p = V.mesh_obj(f"Panel{k}_{j}", cube, panel, smooth=False); p.location = (k * 1.5, WY, 0.62 + j * 1.25); p.scale = (1.46, 0.06, 1.21)
    kick = V.mesh_obj("Kick", cube, K.pbr("Kick", (0.12, 0.12, 0.13), 0.4), smooth=False); kick.location = (0, WY - 0.05, 0.08); kick.scale = (24, 0.1, 0.16)
    hz = K.pbr("Hazard", (0.75, 0.55, 0.02), 0.5)
    line = V.mesh_obj("HazLine", cube, hz, smooth=False); line.location = (0, 1.0, 0.002); line.scale = (24, 0.09, 0.004)
    paint = K.pbr("Paint", (0.05, 0.05, 0.05), 0.6); ypaint = K.pbr("YPaint", (0.6, 0.45, 0.03), 0.6)
    for txt, x, z, size, m in (("SCP-006   SAFE", 2.5, 2.75, 0.4, paint), ("CHEMICAL STORAGE - TOXIC", -2.2, 2.6, 0.26, ypaint),
                               ("NO SKIN CONTACT", 2.5, 2.3, 0.24, ypaint)):
        cu = bpy.data.curves.new(txt, "FONT"); cu.body = txt; cu.size = size; cu.align_x = "CENTER"
        if os.path.exists(K.FONT): cu.font = bpy.data.fonts.load(K.FONT)
        o = bpy.data.objects.new(txt, cu); S.collection.objects.link(o); o.location = (x, WY - 0.04, z); o.rotation_euler = (PI / 2, 0, 0)
        o.data.materials.append(m)
    # chemical drums (the cover story) along the back wall
    drum = K.pbr("Drum", (0.08, 0.16, 0.32), 0.45)
    for k, (x, y) in enumerate(((-3.6, 2.8), (-3.0, 2.95), (-4.3, 2.6), (4.4, 2.8))):
        d = V.mesh_obj(f"Drum{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.3, radius2=0.3, depth=0.9), drum)
        d.location = (x, y, 0.45)
    w = bpy.data.worlds.new("W"); S.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.012, 0.016, 1)
    tube, tube_s = V.emit_mat("Tube", (0.85, 0.92, 1.0)); tube_s.default_value = 3
    for x in (-4.5, -1.5, 1.5, 4.5):
        t = V.mesh_obj(f"Tube{x}", cube, tube, smooth=False); t.location = (x, 1.2, 3.9); t.scale = (1.3, 0.06, 0.04)
    for nm, loc, rot, e, c, size in (("Key", (-2.6, -3.0, 4.0), (42, 0, -38), 300, (0.86, 0.92, 1.0), 3),
                                     ("Fill", (3.2, -3.6, 2.4), (65, 0, 40), 130, (0.85, 0.9, 1.0), 4),
                                     ("Rim", (0.5, 2.4, 3.4), (-55, 0, 180), 380, (0.8, 0.88, 1.0), 6),
                                     ("Top", (0.0, 0.0, 3.8), (0, 0, 0), 140, (0.9, 0.95, 1.0), 5)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c
        o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc
        o.rotation_euler = [math.radians(v) for v in rot]
        K.LIGHTS.append((ld, ld.energy))
    # the alarm: a red beacon on the back wall; it sweeps from ALARM on (Procedure 006-Xi-12), dim before
    lamp, lamp_s = V.emit_mat("Beacon", RED)
    bc = V.mesh_obj("Beacon", V.sphere(0.11, 16), lamp); bc.location = (-1.9, WY - 0.12, 3.05)
    sp = bpy.data.lights.new("Alarm", "SPOT"); sp.color = (1.0, 0.08, 0.05); sp.spot_size = 0.9; sp.spot_blend = 0.6; sp.shadow_soft_size = 0.05
    so = bpy.data.objects.new("Alarm", sp); S.collection.objects.link(so); so.location = (-1.9, WY - 0.35, 3.05)
    for t in range(END + 1):
        a = t * 0.16; on = 0.15 + 0.85 * sm((t - ALARM) / 6)
        so.rotation_euler = Euler((PI / 2 + 0.55 + 0.25 * math.sin(a * 0.5), 0, math.sin(a) * 1.0)); so.keyframe_insert("rotation_euler", frame=t)
        sp.energy = 900 * on * (0.75 + 0.25 * math.sin(a * 2)); sp.keyframe_insert("energy", frame=t)
        lamp_s.default_value = (3 + 2 * max(0, math.sin(a * 2))) * on; lamp_s.keyframe_insert("default_value", frame=t)


build_set()

# ---------------------------------------------------------------- SCP-006: a very small spring in a ring of rough stone, softly glowing
rock = K.pbr("Rock", (0.035, 0.033, 0.03), 0.8)
rrng = random.Random(6)
for k in range(16):
    a = 2 * PI * k / 16 + rrng.uniform(-0.1, 0.1); r = 0.62 + rrng.uniform(-0.04, 0.06)
    o = V.mesh_obj(f"Stone{k}", V.sphere(1.0, 12), rock)
    o.location = SPRING + Vector((r * math.cos(a), r * math.sin(a) * 0.8, 0.05))
    o.scale = (rrng.uniform(0.12, 0.2), rrng.uniform(0.1, 0.16), rrng.uniform(0.07, 0.13)); o.rotation_euler = (0, 0, a)
water = bpy.data.materials.new("Spring"); water.use_nodes = True
wb = water.node_tree.nodes["Principled BSDF"]
wb.inputs["Base Color"].default_value = (0.02, 0.08, 0.09, 1); wb.inputs["Roughness"].default_value = 0.03
wb.inputs["Emission Color"].default_value = (*TEAL, 1); wb.inputs["Emission Strength"].default_value = 0.35
pool = V.mesh_obj("SpringWater", lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=1.0), water, smooth=False)
pool.location = SPRING + Vector((0, 0, 0.03)); pool.scale = (0.58, 0.46, 1)
SPRING_L = bpy.data.lights.new("SpringL", "POINT"); SPRING_L.color = TEAL; SPRING_L.shadow_soft_size = 0.5
slo = bpy.data.objects.new("SpringL", SPRING_L); S.collection.objects.link(slo); slo.location = SPRING + Vector((0, -0.2, 0.35))
rip_m, rip_s = V.emit_mat("SpringRipple", TEAL, transparent_edges=True)
RIPPLES = [V.mesh_obj(f"SpringRip{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=1.0, radius2=1.0, depth=0.006), rip_m) for k in range(3)]
for t in range(END + 1):
    SPRING_L.energy = 60 + 18 * math.sin(t * 0.09); SPRING_L.keyframe_insert("energy", frame=t)
    rip_s.default_value = 1.2; rip_s.keyframe_insert("default_value", frame=t)
    for k, o in enumerate(RIPPLES):
        ph = ((t / 55) + k / 3) % 1
        o.location = SPRING + Vector((0.05, -0.03, 0.035)); o.scale = (0.03 + 0.42 * ph, 0.03 + 0.33 * ph, 1)
        o.hide_render = ph > 0.95
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- Sukuna
H = K.Hero(os.path.join(MODELS, "yuji", "yuji.fbx"), 1.78, "Sukuna")
sukuna.apply(H.objs)
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot"]
if "mixamorig:LeftHandMiddle2" in H.bname: TRACK.append("LeftHandMiddle2")


def rot(p, bone, axis, ang):
    loc, q, sc = p[bone]
    return {**p, bone: (loc, q @ Quaternion(axis, ang), sc)}


SB0 = [(L.clip(A["Idle_FoldArms_Loop"], 0, loop=True), lambda t: env(t, -9, -8, J1 - 3, J1 + 1) + env(t, FOLD, FOLD + 12, END + 5, END + 6))]
SB0 = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1)] + SB0
down = lambda t: rot(rot(L.pose_at(SB0, t), "neck_01", (1, 0, 0), 0.42), "spine_03", (1, 0, 0), 0.08)
SB = SB0 + [
    (L.clip(A["Punch_Jab"], J1), lambda t: env(t, J1 - 2, J1 + 1, J1 + 11, C1 + 1)),
    (L.clip(A["Punch_Cross"], C1), lambda t: env(t, C1 - 2, C1 + 1, C1 + 14, C1 + 20)),
    (L.clip(A["Hit_Chest"], HIT3), lambda t: env(t, HIT3 - 1, HIT3 + 1, HIT3 + 8, HIT3 + 14)),
    (L.clip(A["Spell_Simple_Enter"], D1E), lambda t: env(t, D1E - 1, D1E + 2, D1S - 1, D1S + 1)),
    (L.clip(A["Spell_Simple_Shoot"], D1S), lambda t: env(t, D1S - 1, D1S + 1, D1S + 14, D1S + 24)),
    (L.hold(A["Spell_Simple_Enter"], 12), lambda t: env(t, D2S - 8, D2S - 2, D2S, D2S + 1)),
    (L.clip(A["Spell_Simple_Shoot"], D2S, loop=True, speed=1.6), lambda t: env(t, D2S, D2S + 1, D2[-1] + 6, D2[-1] + 16)),
    (L.clip(A["Punch_Cross"], HOOK0, speed=0.8), lambda t: env(t, HOOK0 - 2, HOOK0 + 1, HOOK0 + 18, HOOK0 + 26)),
    (L.clip(A["Spell_Simple_Enter"], F_EN), lambda t: env(t, F_EN - 1, F_EN + 2, F_EN + 11, F_EN + 13)),
    (L.clip(A["Spell_Simple_Idle_Loop"], F_EN + 12, loop=True), lambda t: env(t, F_EN + 10, F_EN + 13, SHOOT_F, SHOOT_F + 2)),
    (L.clip(A["Spell_Simple_Shoot"], SHOOT_F), lambda t: env(t, SHOOT_F, SHOOT_F + 2, SHOOT_F + 14, SHOOT_F + 26)),
    (down, lambda t: env(t, LOOKD0, LOOKD0 + 14, END + 5, END + 6)),
]


def s_path(t):
    x = SX0 - (SX0 - SX1) * sm((t - HIT3) / 9)
    return x, 0, 0, FACE_R


H.drive(SB, s_path, END, track=TRACK)
SH = H.track["Head"]
FWD = Vector((1, 0, 0))
_hand = H.track["LeftHandMiddle2"] if "LeftHandMiddle2" in H.track else H.track["LeftHand"]
HAND = {t: _hand[t] + FWD * (0.1 if "LeftHandMiddle2" in H.track else 0.18) + Vector((0, 0, 0.01)) for t in range(END + 1)}
SXf = lambda t: s_path(t)[0]

# ---------------------------------------------------------------- the D-class: orange jumpsuit, soaked from the spring
scp = K.mannequin("Dclass", None)
K.skin_attr(scp)
host_m, nt, out = V.nodes_mat("DclassSkin")
hb = nt.nodes.new("ShaderNodeBsdfPrincipled"); hb.inputs["Roughness"].default_value = 0.5; hb.inputs["Coat Weight"].default_value = 0.35
hb.inputs["Coat Roughness"].default_value = 0.15                                       # wet sheen
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "skin"
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0.62, 0.15, 0.015, 1); mx.inputs[7].default_value = (0.43, 0.27, 0.19, 1)
nt.links.new(at.outputs["Fac"], mx.inputs[0])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 11; nz.inputs["Detail"].default_value = 8
dm = nt.nodes.new("ShaderNodeMix"); dm.data_type = "RGBA"; dm.blend_type = "MULTIPLY"; dm.inputs[0].default_value = 0.35
nt.links.new(mx.outputs[2], dm.inputs[6]); nt.links.new(nz.outputs["Fac"], dm.inputs[7])
char = nt.nodes.new("ShaderNodeMix"); char.data_type = "RGBA"; char.inputs[7].default_value = (0.012, 0.01, 0.009, 1)
nt.links.new(dm.outputs[2], char.inputs[6]); CHAR = char.inputs[0]
wound = nt.nodes.new("ShaderNodeMix"); wound.data_type = "RGBA"; wound.inputs[7].default_value = (0.08, 0.004, 0.004, 1)
nt.links.new(char.outputs[2], wound.inputs[6]); nt.links.new(wound.outputs[2], hb.inputs["Base Color"])
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.12, 0.04, 1)
em2 = nt.nodes.new("ShaderNodeEmission"); em2.inputs["Color"].default_value = (*TEAL, 1)       # the healing glow
addsh = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(hb.outputs[0], addsh.inputs[0]); nt.links.new(em.outputs[0], addsh.inputs[1])
addsh2 = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(addsh.outputs[0], addsh2.inputs[0]); nt.links.new(em2.outputs[0], addsh2.inputs[1])
nt.links.new(addsh2.outputs[0], out.inputs["Surface"])
emb_n = nt.nodes.new("ShaderNodeTexNoise"); emb_n.inputs["Scale"].default_value = 26; emb_n.inputs["Detail"].default_value = 4
emb_r = nt.nodes.new("ShaderNodeMapRange"); emb_r.inputs["From Min"].default_value = 0.55; emb_r.inputs["From Max"].default_value = 0.75
nt.links.new(emb_n.outputs["Fac"], emb_r.inputs["Value"])
EMBER = nt.nodes.new("ShaderNodeMath"); EMBER.operation = "MULTIPLY"; nt.links.new(emb_r.outputs["Result"], EMBER.inputs[0])
# teal veins under the char at the end: thin noise ridges (a band of the noise around 0.5)
vn = nt.nodes.new("ShaderNodeTexNoise"); vn.noise_dimensions = "4D"; vn.inputs["Scale"].default_value = 14; vn.inputs["Detail"].default_value = 6
vr = nt.nodes.new("ShaderNodeMath"); vr.operation = "SUBTRACT"; vr.inputs[1].default_value = 0.5; nt.links.new(vn.outputs["Fac"], vr.inputs[0])
va = nt.nodes.new("ShaderNodeMath"); va.operation = "ABSOLUTE"; nt.links.new(vr.outputs[0], va.inputs[0])
vl = nt.nodes.new("ShaderNodeMath"); vl.operation = "LESS_THAN"; vl.inputs[1].default_value = 0.01; nt.links.new(va.outputs[0], vl.inputs[0])
VEIN = nt.nodes.new("ShaderNodeMath"); VEIN.operation = "MULTIPLY"; nt.links.new(vl.outputs[0], VEIN.inputs[0])
for o in scp.children: o.data.materials.clear(); o.data.materials.append(host_m)

# Dismantle cuts: thin bands on the body's own (rest) surface, so they move with it. Each glows red when fresh, turns
# to a dark wound, then CLOSES: the wound fades out behind a teal glow (SCP-006: damaged tissue repairs in seconds).
S.frame_set(0); bpy.context.view_layer.update()
REST = {b.name: scp.matrix_world @ b.head_local for b in scp.data.bones}
REST_BONE = {b.name: scp.matrix_world @ b.matrix_local for b in scp.data.bones}
mesh = next(o for o in scp.children if o.type == "MESH")
Mr = mesh.matrix_world.copy(); Mi = Mr.inverted(); SCALE = Mr.to_scale().x
lo = Vector([min(v.co[i] for v in mesh.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in mesh.data.vertices) for i in range(3)])
CUTS = [  # (bone it rides on, centre (rest, world), normal, radius, release frame)
    ("spine_03", REST["spine_03"] + Vector((0, -0.12, 0.08)), Vector((0.55, 0, 0.83)), 0.2, D1[0]),
    ("upperarm_l", (REST["upperarm_l"] + REST["lowerarm_l"]) / 2, Vector((1, 0, 0.3)), 0.09, D1[1]),
    ("spine_01", REST["spine_01"] + Vector((0, -0.11, 0.02)), Vector((-0.5, 0, 0.86)), 0.18, D1[2]),
    ("spine_02", REST["spine_02"] + Vector((0, -0.13, 0.02)), Vector((-0.35, 0, 0.94)), 0.2, D2[0]),
    ("thigh_r", (REST["thigh_r"] + REST["calf_r"]) / 2 + Vector((0, -0.07, 0)), Vector((0.3, 0, 0.95)), 0.1, D2[1]),
    ("upperarm_r", (REST["upperarm_r"] + REST["lowerarm_r"]) / 2, Vector((-1, 0, 0.4)), 0.09, D2[2]),
    ("spine_03", REST["spine_03"] + Vector((0.02, -0.13, -0.06)), Vector((-0.7, 0, 0.7)), 0.2, D2[3]),
    ("thigh_l", (REST["thigh_l"] + REST["calf_l"]) / 2 + Vector((0, -0.07, 0.05)), Vector((-0.3, 0, 0.95)), 0.1, D2[4]),
]
gen = nt.nodes.new("ShaderNodeTexCoord")
loc_n = nt.nodes.new("ShaderNodeVectorMath"); loc_n.operation = "MULTIPLY_ADD"
loc_n.inputs[1].default_value = hi - lo; loc_n.inputs[2].default_value = lo
nt.links.new(gen.outputs["Generated"], loc_n.inputs[0])
nt.links.new(loc_n.outputs[0], vn.inputs["Vector"])
glow_sum = wound_sum = heal_sum = None
CUT_GLOW, CUT_ON, CUT_HEAL = [], [], []


def _acc(prev, new, op):
    if prev is None: return new
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; nt.links.new(prev, n.inputs[0]); nt.links.new(new, n.inputs[1]); return n.outputs[0]


for k, (bn, c, n, R, rel) in enumerate(CUTS):
    cl = Mi @ c; nl = (Mr.to_3x3().transposed() @ n.normalized()).normalized()
    sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; nt.links.new(loc_n.outputs[0], sub.inputs[0]); sub.inputs[1].default_value = cl
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; nt.links.new(sub.outputs[0], dot.inputs[0]); dot.inputs[1].default_value = nl
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; nt.links.new(sub.outputs[0], ln.inputs[0])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ABSOLUTE"; nt.links.new(dot.outputs["Value"], ad.inputs[0])
    ta = nt.nodes.new("ShaderNodeMath"); ta.operation = "MULTIPLY_ADD"; nt.links.new(ln.outputs["Value"], ta.inputs[0])
    ta.inputs[1].default_value = -0.007 / (R / SCALE); ta.inputs[2].default_value = 0.007 / SCALE      # half-width 7 mm, tapering to 0 at R
    band = nt.nodes.new("ShaderNodeMath"); band.operation = "LESS_THAN"; nt.links.new(ad.outputs[0], band.inputs[0]); nt.links.new(ta.outputs[0], band.inputs[1])
    g = nt.nodes.new("ShaderNodeMath"); g.operation = "MULTIPLY"; nt.links.new(band.outputs[0], g.inputs[0])
    w_ = nt.nodes.new("ShaderNodeMath"); w_.operation = "MULTIPLY"; nt.links.new(band.outputs[0], w_.inputs[0])
    hl = nt.nodes.new("ShaderNodeMath"); hl.operation = "MULTIPLY"; nt.links.new(band.outputs[0], hl.inputs[0])
    CUT_GLOW.append(g.inputs[1]); CUT_ON.append(w_.inputs[1]); CUT_HEAL.append(hl.inputs[1])
    glow_sum = _acc(glow_sum, g.outputs[0], "ADD"); wound_sum = _acc(wound_sum, w_.outputs[0], "MAXIMUM"); heal_sum = _acc(heal_sum, hl.outputs[0], "ADD")
nt.links.new(wound_sum, wound.inputs[0])
tot = nt.nodes.new("ShaderNodeMath"); tot.operation = "ADD"; nt.links.new(glow_sum, tot.inputs[0]); nt.links.new(EMBER.outputs[0], tot.inputs[1])
nt.links.new(tot.outputs[0], em.inputs["Strength"])
tot2 = nt.nodes.new("ShaderNodeMath"); tot2.operation = "ADD"; nt.links.new(heal_sum, tot2.inputs[0]); nt.links.new(VEIN.outputs[0], tot2.inputs[1])
nt.links.new(tot2.outputs[0], em2.inputs["Strength"])

# ---------------------------------------------------------------- the D-class's moves
WALK_V = 0.039


def _walk_speed(clip):
    """ground speed (rig metres / frame) of an in-place walk: how fast the planted foot slides back"""
    act = A[clip]; f0, f1 = (int(v) for v in act.frame_range)
    scp.animation_data_create(); scp.animation_data.action = act; tr = {"foot_l": [], "foot_r": []}
    for f in range(f0, f1 + 1):
        S.frame_set(f); bpy.context.view_layer.update()
        for b in tr: tr[b].append(scp.pose.bones[b].head.copy())
    scp.animation_data.action = None; v = []
    for i in range(1, len(tr["foot_l"])):
        lo_ = min(tr, key=lambda b: tr[b][i].z); d = tr[lo_][i] - tr[lo_][i - 1]; v.append(math.hypot(d.x, d.y))
    v.sort(); return v[len(v) // 3] * scp.scale[0]


WALK_V = _walk_speed("Walk_Loop"); print(f"D-class walk: {WALK_V:.4f} m/frame")
HB0 = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1)]
hit = lambda clip, h, hold=8, out=14: (L.clip(A[clip], h), lambda t: env(t, h - 1, h + 1, h + hold, h + out))
GAP_JAB = 0.64                                  # D-class root -> Sukuna root at the jab
H_START = SX0 + GAP_JAB + 2.15
PUSH = {HIT1: 0.0, HIT2: 0.14, D1[0] + FLY: 0.1, D1[1] + FLY: 0.08, D1[2] + FLY: 0.1,
        D2[0] + FLY: 0.1, D2[1] + FLY: 0.08, D2[2] + FLY: 0.1, D2[3] + FLY: 0.12, D2[4] + FLY: 0.25, HOOK: 0.7}
BLAST = 0.6                                     # Fuga throws the burning body back as it falls
WALKS = [(0, J1 - 4, -2.15), (114, SC0 + 1, ("to", SX0 + 0.66)), (D1[-1] + FLY + 16, D2S - 2, -0.55), (282, HOOK0 - 2, ("to", SX1 + 0.63)), (395, F_REL + 4, -0.3)]
STEPS = []


def walked2(t):
    """x of the D-class at frame t: his walks (towards -X), the pushes he takes and the blast (towards +X)"""
    x = H_START + sum(d * clamp((t - a) / (b - a)) for (a, b, _), d in zip(WALKS, STEPS))
    return x + sum(d * sm((t - h) / 6) for h, d in PUSH.items()) + BLAST * sm((t - FHIT) / 16)


for a, b, d in WALKS:
    if isinstance(d, tuple): STEPS.append(0.0); STEPS[-1] = d[1] - walked2(b)
    else: STEPS.append(d)


def walk_layers():
    out = []
    for (a, b, _), d in zip(WALKS, STEPS):
        spd = abs(d) / (b - a) / WALK_V
        out.append((L.clip(A["Walk_Loop"], a, loop=True, speed=spd), lambda t, a=a, b=b: env(t, a - 3, a + 3, b - 3, b + 3)))
    return out


SCB = HB0 + walk_layers() + [
    hit("Hit_Head", HIT1), hit("Hit_Chest", HIT2, 8, 16),
    (L.clip(A["Punch_Cross"], SC0), lambda t: env(t, SC0 - 3, SC0, SC0 + 16, SC0 + 24)),
    hit("Hit_Chest", D1[0] + FLY, 10, 18), hit("Hit_Head", D2[0] + FLY, 6, 10), hit("Hit_Chest", D2[3] + FLY, 10, 18),
    hit("Hit_Head", HOOK, 12, 22),
    (L.clip(A["Death01"], DEATH - 6), lambda t: env(t, FHIT - 1, FHIT + 1)),
]


def twitched(t):
    """after the fall: the fingers and forearm twitch (the water still trying)"""
    p = L.pose_at(SCB, t)
    k = sum(math.exp(-((t - f) / 3.0) ** 2) for f in TWITCH)
    if k < 1e-3: return p
    p = rot(p, "lowerarm_r", (1, 0, 0), 0.22 * k)
    for f in ("index_01_r", "middle_01_r", "ring_01_r", "pinky_01_r"):
        if f in p: p = rot(p, f, (0, 0, 1), 0.5 * k)
    return p


def h_path(t): return walked2(t), 0, 0, FACE_L


K.bake_feet(scp, [(twitched, lambda t: 1)], h_path, END, active=lambda t: t < FHIT)
HXf = lambda t: walked2(t)
K.bake_path(scp, h_path, END)

# ---------------------------------------------------------------- track the D-class (bones, cut points)
HT = {k: {} for k in ("pelvis", "spine_03", "Head", "hand_l", "hand_r", "foot_l", "foot_r", "upperarm_l", "upperarm_r", "thigh_l", "thigh_r", "spine_01", "lowerarm_r")}
CUTP = {k: {} for k in range(len(CUTS))}
CUT_OFF = [REST_BONE[bn].inverted() @ c for bn, c, *_ in CUTS]
for t in range(END + 1):
    S.frame_set(t); bpy.context.view_layer.update()
    mw = scp.matrix_world
    for k in HT: HT[k][t] = mw @ scp.pose.bones[k].head
    for k, (bn, *_r) in enumerate(CUTS): CUTP[k][t] = (mw @ scp.pose.bones[bn].matrix) @ CUT_OFF[k]
HH = HT["Head"]

# ---------------------------------------------------------------- the cut glow, the healing, burning and charring on the D-class
HEALS = []                                    # (cut index, frame it starts closing, frame it is closed)
for t in range(END + 1):
    for k, (bn, c, n, R, rel) in enumerate(CUTS):
        h = rel + FLY; h0 = h + HEAL_D; h1 = h0 + HEAL_L
        CUT_GLOW[k].default_value = 14 * env(t, h, h + 1, h + 3, h + 10) if t >= h else 0
        CUT_ON[k].default_value = (1.0 - sm((t - h0) / HEAL_L)) if t >= h else 0.0
        CUT_HEAL[k].default_value = 9 * env(t, h0 - 2, h0 + 4, h1 - 6, h1 + 4) if t >= h0 - 2 else 0
        CUT_GLOW[k].keyframe_insert("default_value", frame=t); CUT_ON[k].keyframe_insert("default_value", frame=t); CUT_HEAL[k].keyframe_insert("default_value", frame=t)
    CHAR.default_value = 0.92 * sm((t - FHIT) / 26); CHAR.keyframe_insert("default_value", frame=t)
    EMBER.inputs[1].default_value = 3.5 * env(t, FHIT, FHIT + 10, FHIT + 60, FHIT + 150) if t >= FHIT else 0
    EMBER.inputs[1].keyframe_insert("default_value", frame=t)
    pulse = 0.5 + 0.5 * math.sin((t - VEIN0) * 0.21)
    VEIN.inputs[1].default_value = (2.2 * sm((t - VEIN0) / 30) * (0.3 + 0.7 * pulse) + 4 * sum(math.exp(-((t - f) / 4.0) ** 2) for f in TWITCH)) if t >= VEIN0 else 0
    VEIN.inputs[1].keyframe_insert("default_value", frame=t)
    vn.inputs["W"].default_value = 0.0 if t < VEIN0 else (t - VEIN0) * 0.004
    vn.inputs["W"].keyframe_insert("default_value", frame=t)
for k, (bn, c, n, R, rel) in enumerate(CUTS): HEALS.append((k, rel + FLY + HEAL_D, rel + FLY + HEAL_D + HEAL_L))

# teal sparkles: rise off each closing cut, off the bruises after the jab and cross, and off the body when it twitches
spk_m, spk_s = V.emit_mat("HealSpark", TEAL); spk_s.default_value = 9
SPARKS = []
srng = random.Random(3)
for k, h0, h1 in HEALS:
    for i in range(7): SPARKS.append((lambda t, k=k: CUTP[k][t], h0 + srng.randint(-2, 8), srng.uniform(-1, 1), srng.uniform(-1, 1)))
for hf, bone in ((HIT1 + 6, "Head"), (HIT2 + 6, "spine_03"), (HOOK + 8, "Head")):
    for i in range(6): SPARKS.append((lambda t, bone=bone: HT[bone][t] + Vector((0, -0.12, 0)), hf + srng.randint(0, 8), srng.uniform(-1, 1), srng.uniform(-1, 1)))
for f in TWITCH:
    for i in range(5): SPARKS.append((lambda t: HT["hand_r"][t] + Vector((0, -0.05, 0.03)), f + srng.randint(-2, 4), srng.uniform(-1, 1), srng.uniform(-1, 1)))
for i, (src, t0, ax, ay) in enumerate(SPARKS):
    o = V.mesh_obj(f"HealSpark{i}", V.sphere(1.0, 6), spk_m)
    for t in range(END + 1):
        k = t - t0; on = 0 <= k < 18
        p = src(t0) + Vector((0.08 * ax * k / 18, 0.05 * ay * k / 18, 0.22 * (k / 18) ** 0.8)) if on else src(min(END, max(0, t0)))
        s = 0.007 * (1 - k / 18) if on else 1e-4
        o.location = p; o.scale = (s, s, s); o.hide_render = not on
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)
    K.constant(o)

# water drips off him while he walks (he came out of the spring), small spots on the floor
wet = bpy.data.materials.new("Wet"); wet.use_nodes = True
wnb = wet.node_tree.nodes["Principled BSDF"]; wnb.inputs["Base Color"].default_value = (0.05, 0.08, 0.09, 1); wnb.inputs["Roughness"].default_value = 0.02
wnb.inputs["Transmission Weight"].default_value = 0.7
for k, t0 in enumerate(range(6, FHIT - 10, 19)):
    d = V.mesh_obj(f"Drip{k}", V.sphere(1.0, 10), wet)
    src = (HT["hand_l"] if k % 2 else HT["hand_r"])[t0] + Vector((0, 0, -0.04))
    tf = t0 + max(4, int(math.sqrt(2 * max(src.z, 0.05) / 9.8) * 30))
    for t in range(END + 1):
        if t0 <= t <= tf: u = (t - t0) / 30; p, s = src - Vector((0, 0, 4.9 * u * u)), 1
        else: p, s = src, 0
        d.location = p; d.scale = (0.008, 0.008, 0.016) if s else (1e-4,) * 3; d.hide_render = not s
        d.keyframe_insert("location", frame=t); d.keyframe_insert("scale", frame=t); d.keyframe_insert("hide_render", frame=t)
# wet footprints from the spring towards the fight
for k in range(7):
    f = V.mesh_obj(f"Print{k}", lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=1.0), wet, smooth=False)
    f.location = (SPRING.x - 0.5 - 0.45 * k, SPRING.y - 0.5 - 0.27 * k + (0.08 if k % 2 else -0.08), 0.003); f.scale = (0.12, 0.05, 1)

# ---------------------------------------------------------------- Dismantle: invisible-blade slashes, each born at his hand and landing on its cut
sl_m, sl_s = V.emit_mat("Slash", (1.0, 0.25, 0.2), transparent_edges=True)
sl_s.default_value = 12
SLASH_P = {}


def slash(name, rel, target, normal, length=0.5):
    """target: frame -> world point; the blade flies from the hand at `rel` to target over FLY frames"""
    o = V.mesh_obj(name, lambda bm: bmesh.ops.create_cube(bm, size=1), sl_m, smooth=False)
    o.rotation_mode = "QUATERNION"; pos = {}
    for t in range(END + 1):
        k = t - rel
        p0 = HAND[rel]
        p1 = target(rel + FLY)
        if k < 0: p, s = p0, 0
        elif k <= FLY: p, s = p0.lerp(p1, k / FLY), 1
        else: p, s = p1, max(0, 1 - (k - FLY) / 3)
        d = (p1 - p0).normalized(); n = normal.normalized()
        a = n.cross(d); a = a.normalized() if a.length > 1e-3 else Vector((0, 0, 1)); n2 = d.cross(a)
        R3 = Matrix((a, n2, d)).transposed()
        o.location = p; o.rotation_quaternion = R3.to_quaternion()
        L_ = length * (0.6 + 0.4 * min(1, k / FLY)) if k >= 0 else 0
        o.scale = (max(L_, 1e-4), 0.004, 0.03) if s > 0 else (1e-4,) * 3
        o.hide_render = s <= 0
        o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_quaternion", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)
        pos[t] = p.copy()
    SLASH_P[name] = (rel, pos, target)


for k, (bn, c, n, R, rel) in enumerate(CUTS):
    yaw = Matrix.Rotation(FACE_L, 3, "Z")
    slash(f"Slash{k}", rel, lambda t, k=k: CUTP[k][t], yaw @ n, 0.32 + R)

# ---------------------------------------------------------------- Fuga: a flame in his hand, drawn out into an arrow, fired into the D-class
fire = V.Orb("Fuga", FIRE, plasma=True, light_w=70, core_strength=5)
ar_m, ar_s, ar_w = V.core_mat("Arrow", FIRE, plasma=True)
def build_arrow(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.022, radius2=0.022, depth=0.9, matrix=Matrix.Rotation(PI / 2, 4, "Y"))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.075, radius2=0.0, depth=0.2, matrix=Matrix.Translation((0.52, 0, 0)) @ Matrix.Rotation(PI / 2, 4, "Y"))
    for s in (-1, 1):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.05, radius2=0.0, depth=0.18,
                              matrix=Matrix.Translation((-0.4, 0, s * 0.04)) @ Matrix.Rotation(PI / 2 + s * 0.5, 4, "Y"))
arrow = V.mesh_obj("Arrow", build_arrow, ar_m)
halo_m, halo_s = V.halo_mat("ArrowHalo", FIRE)
ahalo = V.mesh_obj("ArrowHalo", V.sphere(1.0, 24), halo_m)
S.frame_set(FHIT)
P_HIT = HT["spine_03"][FHIT] + Vector((-0.05, 0, 0))
ORB = {}
for t in range(END + 1):
    hnd = HAND[t]
    if t < F_ORB: pos, rad, ln = hnd, 0.0, 0.0
    elif t < F_ARROW: pos, rad, ln = hnd, 0.1 * sm((t - F_ORB) / 12), 0.0
    elif t <= F_REL: pos, rad, ln = hnd, 0.1 * (1 - 0.5 * sm((t - F_ARROW) / 20)), sm((t - F_ARROW) / 26)
    elif t < FHIT: u = (t - F_REL) / (FHIT - F_REL); p0 = HAND[F_REL]; pos, rad, ln = p0.lerp(P_HIT, u), 0.06, 1.0
    else: pos, rad, ln = P_HIT, 0.0, 0.0
    ORB[t] = (pos.copy(), rad, ln)
    fire.key(t, pos, rad, 1.0 + 0.3 * math.sin(t * 1.3))
    d = (P_HIT - HAND[min(t, F_REL)]); d.z = 0; d = d.normalized() if d.length > 1e-3 else Vector((1, 0, 0))
    off = -0.6 * ln                                         # the tip sits at the hand (drawn like a bow) and leads in flight
    arrow.location = pos + d * off; arrow.rotation_euler = (t * 0.6, 0, math.atan2(d.y, d.x)); arrow.scale = (max(ln, 1e-4), 1 + 0.1 * math.sin(t * 2.1), 1 + 0.1 * math.sin(t * 1.7))
    arrow.hide_render = ln < 0.02
    ahalo.location = pos + d * (off + 0.1 * ln); ahalo.scale = (0.45 * ln + 1e-4, 0.12 * ln + 1e-4, 0.12 * ln + 1e-4); ahalo.rotation_euler = (0, 0, math.atan2(d.y, d.x)); ahalo.hide_render = ln < 0.02
    ar_s.default_value = 6 * (ln > 0.02); ar_w.default_value = t * 0.12; halo_s.default_value = 6 * ln
    for o in (arrow, ahalo):
        o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_euler", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)
    ar_s.keyframe_insert("default_value", frame=t); ar_w.keyframe_insert("default_value", frame=t); halo_s.keyframe_insert("default_value", frame=t)


def fireball(name, at, t0, size, dur, rgb=FIRE, strength=14):
    """an expanding burst of glowing fire volume"""
    m, nt, out = V.nodes_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    nt.links.new(tc.outputs["Object"], gr.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3; nz.inputs["Detail"].default_value = 6; nz.noise_dimensions = "4D"
    a = nt.nodes.new("ShaderNodeMath"); a.operation = "MULTIPLY"; nt.links.new(gr.outputs["Fac"], a.inputs[0]); nt.links.new(nz.outputs["Fac"], a.inputs[1])
    b = nt.nodes.new("ShaderNodeMath"); b.operation = "MULTIPLY"; nt.links.new(a.outputs[0], b.inputs[0])
    pv = nt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = 0.0
    pv.inputs["Emission Color"].default_value = (*rgb, 1); nt.links.new(b.outputs[0], pv.inputs["Emission Strength"])
    nt.links.new(pv.outputs[0], out.inputs["Volume"])
    o = V.mesh_obj(name, V.sphere(1.0, 24), m); o.location = at
    for t in range(END + 1):
        k = t - t0
        o.scale = (size * (0.3 + 0.7 * sm(k / 8)),) * 3 if k >= 0 else (1e-3,) * 3
        b.inputs[1].default_value = strength * (1 - sm(k / dur)) if k >= 0 else 0
        nz.inputs["W"].default_value = t * 0.05
        o.hide_render = not (0 <= k < dur)
        o.keyframe_insert("scale", frame=t); b.inputs[1].keyframe_insert("default_value", frame=t); o.keyframe_insert("hide_render", frame=t)
        nz.inputs["W"].keyframe_insert("default_value", frame=t)
    return o


fireball("Blast", P_HIT, FHIT, 0.75, 20, strength=22)
fl = bpy.data.lights.new("Flash", "POINT"); fl.color = FIRE; fl.shadow_soft_size = 0.5
flash = bpy.data.objects.new("Flash", fl); S.collection.objects.link(flash)
for t in range(END + 1):
    k = t - FHIT
    flash.location = P_HIT + Vector((-0.4, -0.6, 0.3)); fl.energy = 2600 * math.exp(-k / 5) if k >= 0 else 0
    flash.keyframe_insert("location", frame=t); fl.keyframe_insert("energy", frame=t)
# the body burns as it falls: flame tongues riding his bones, always pointing up
fl_m, fl_s, fl_w = V.core_mat("Flame", FIRE, plasma=True)
FLAME_BONES = ("spine_03", "spine_01", "pelvis", "upperarm_l", "upperarm_r", "thigh_l", "thigh_r", "spine_03", "pelvis")
for i, bn in enumerate(FLAME_BONES):
    o = V.mesh_obj(f"Flame{i}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=1.0, radius2=0.0, depth=1.0,
                                                                  matrix=Matrix.Translation((0, 0, 0.5))), fl_m)
    for t in range(END + 1):
        k = t - FHIT
        life = env(t, FHIT, FHIT + 6, FHIT + 120 + 6 * i, FHIT + 190 + 8 * i) if k >= 0 else 0
        p = HT[bn][t] + Vector((0.05 * math.sin(i * 2.1), 0.06 * math.cos(i * 1.3), -0.02))
        fk_ = 1 + 0.3 * math.sin(t * (0.9 + 0.13 * i) + i) + 0.15 * math.sin(t * 2.3 + i * 2)
        r = 0.07 * life; hgt = (0.32 + 0.08 * (i % 3)) * life * fk_
        o.location = p; o.scale = (max(r, 1e-4), max(r, 1e-4), max(hgt, 1e-4)); o.rotation_euler = (0.1 * math.sin(t * 0.7 + i), 0.1 * math.cos(t * 0.6 + i), 0)
        o.hide_render = life < 0.02
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("rotation_euler", frame=t); o.keyframe_insert("hide_render", frame=t)
for t in range(END + 1):
    fl_s.default_value = 7; fl_w.default_value = t * 0.15; fl_w.keyframe_insert("default_value", frame=t)
bl = bpy.data.lights.new("BurnLight", "POINT"); bl.color = FIRE; bl.shadow_soft_size = 0.4
blo = bpy.data.objects.new("BurnLight", bl); S.collection.objects.link(blo)
tl_ = bpy.data.lights.new("VeinLight", "POINT"); tl_.color = TEAL; tl_.shadow_soft_size = 0.3
tlo = bpy.data.objects.new("VeinLight", tl_); S.collection.objects.link(tlo)
for t in range(END + 1):
    life = env(t, FHIT, FHIT + 6, FHIT + 130, FHIT + 210) if t >= FHIT else 0
    blo.location = HT["spine_03"][t] + Vector((0, -0.4, 0.5)); bl.energy = 380 * life * (1 + 0.25 * math.sin(t * 1.7))
    blo.keyframe_insert("location", frame=t); bl.keyframe_insert("energy", frame=t)
    tlo.location = HT["spine_03"][t] + Vector((0, -0.35, 0.3)); tl_.energy = VEIN.inputs[1].default_value * 0 + (
        (25 * sm((t - VEIN0) / 30) * (0.5 + 0.5 * math.sin((t - VEIN0) * 0.21)) + 60 * sum(math.exp(-((t - f) / 4.0) ** 2) for f in TWITCH)) if t >= VEIN0 else 0)
    tlo.keyframe_insert("location", frame=t); tl_.keyframe_insert("energy", frame=t)
K.puff("Smoke", (HXf(DET) + 0.5, 0.1, 0.4), FHIT + 8, END, size=1.1, dens=1.2, rgb=(0.05, 0.05, 0.05), grow=40, fade=110, height=1.1)

# ---------------------------------------------------------------- camera: always from the front (y < 0)
HEADS = {"S": lambda t: SH[t], "H": lambda t: HH[t]}
SHOTS = [  # (first frame, kind, lens, subjects to keep framed)
    (0,          "hostin", 28, "H"),
    (40,         "sfold", 30, "S"),
    (J1 - 10,    "two", 24, "SH"),
    (SC0 - 6,    "ots", 24, "SH"),
    (152,        "two", 24, "SH"),
    (D1E - 2,    "dis1", 22, "SH"),
    (D1S + 10,   "heal1", 34, ""),
    (D2S - 6,    "dis2", 22, "SH"),
    (D2[-1] + FLY + 6, "heal2", 30, "H"),
    (HOOK0 - 6,  "two", 24, "SH"),
    (F_EN,       "fugahand", 30, "S"),
    (F_ARROW + 22, "fugaclose", 34, ""),
    (SHOOT_F - 6, "fugafire", 22, "S"),
    (FHIT + 8,   "burn", 24, ""),
    (DET + 12,   "sburn", 30, "S"),
    (ALARM - 4,  "spring", 28, ""),
    (608,        "body", 28, ""),
    (676,        "twitch", 34, ""),
    (740,        "slook", 30, "S"),
    (832,        "final", 28, "S"),
]


def fit(pts, lens, ang, h=0.1, dmin=1.6, mx=0.74, my=0.7):
    """camera loc/look keeping every point inside the 9:16 frame, from the front (-Y) swung `ang` rad (+ = towards -X)"""
    c = sum(pts, Vector((0, 0, 0))) / len(pts)
    d = Vector((math.sin(ang), math.cos(ang), 0)); r = Vector((d.y, -d.x, 0))
    th, tv = 6.75 / lens * mx, 12.0 / lens * my
    D = dmin
    for p in pts:
        q = p - c; k = q.dot(d)
        D = max(D, abs(q.dot(r)) / th - k, abs(q.z - h) / tv - k)
    return c - d * D + Vector((0, 0, h)), c


def pool(t, f, w=6):
    return [p for k in range(max(0, t - w), min(END, t + w) + 1, 3) for p in f(k)]


def spts(k): return [SH[k] + Vector((0, 0, 0.14)), SH[k] - Vector((0, 0, 0.8))]
def hpts(k): return [HH[k] + Vector((0, 0, 0.14)), HT["pelvis"][k]]


def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]
    s, h = SH[t], HH[t]
    ul = (t - SHOTS[i][0]) / (SHOTS[i + 1][0] - SHOTS[i][0]) if i + 1 < len(SHOTS) else (t - SHOTS[i][0]) / (END - SHOTS[i][0])   # linear: no slow ends
    if kind == "hostin": return fit(pool(t, lambda k: hpts(k) + [SPRING + Vector((0, 0, 0.1))], 4), lens, -0.35 + 0.2 * ul, 0.15)
    if kind == "sfold": return s + Vector((0.75 - 0.2 * u, -1.6 + 0.2 * u, -0.25)), s + Vector((0.15, 0, -0.3))
    if kind == "two": return fit(pool(t, lambda k: spts(k) + hpts(k)), lens, 0.25 - 0.2 * u, 0.1)
    if kind == "ots": return fit(pool(t, lambda k: spts(k) + hpts(k)), lens, -0.75 + 0.15 * u, 0.12)
    if kind == "hostm1": return h + Vector((-0.95 + 0.5 * ul, -1.35 + 0.25 * ul, -0.12)), h + Vector((-0.1, 0, -0.12))
    if kind == "dis1": return fit(pool(t, lambda k: spts(k) + hpts(k)), lens, 0.9 - 0.15 * u, 0.12)
    if kind == "heal1": c = HT["spine_03"][t] + Vector((0, 0, -0.08)); return c + Vector((-0.55 + 0.1 * ul, -1.0 + 0.12 * ul, 0.1)), c
    if kind == "dis2": return fit(pool(t, lambda k: spts(k) + hpts(k)), lens, -0.6 + 0.2 * u, 0.12)
    if kind == "heal2": c = h.lerp(HT["pelvis"][t], 0.45); return c + Vector((-1.0 + 0.6 * ul, -1.8 + 0.35 * ul, 0.05)), c
    if kind == "fugahand": return fit(pool(t, lambda k: [SH[k] + Vector((0, 0, 0.14)), SH[k] - Vector((0, 0, 0.5)), HAND[k]]), lens, -0.55 + 0.15 * u, 0.0, 1.2)
    if kind == "fugaclose": return fit(pool(t, lambda k: spts(k) + [HAND[k] + Vector((0.35, 0, 0)), HAND[k] - Vector((0.6, 0, 0))], 6), lens, -0.75 + 0.2 * ul, 0.12, mx=0.8)
    if kind == "fugafire": return fit(pool(t, lambda k: spts(k) + [P_HIT + Vector((0, 0, 0.5)), P_HIT - Vector((0, 0, 0.8))], 9), lens, 0.85 - 0.1 * u, 0.15)
    if kind == "burn": c = HT["spine_03"][t].lerp(P_HIT, 0.5); c.z = 0.75 - 0.25 * u; return c + Vector((-0.55 + 0.2 * u, -2.3 + 0.2 * u, 0.25)), c
    if kind == "sburn": return s + Vector((1.05 - 0.85 * ul, -1.55 + 0.35 * ul, -0.15)), s + Vector((0.1, 0, -0.2))
    if kind == "spring": c = SPRING + Vector((0, 0, 0.25)); return c + Vector((-0.8 + 0.8 * ul, -2.0 + 0.4 * ul, 0.8 - 0.2 * ul)), c + Vector((0, 0.15, 0.15))
    if kind == "body": c = HT["spine_03"][t].lerp(HT["pelvis"][t], 0.5); c.z = 0.2; return c + Vector((-0.6 + 0.8 * ul, -1.8 + 0.35 * ul, 0.9 - 0.15 * ul)), c
    if kind == "twitch": c = HT["hand_r"][t].lerp(HT["spine_03"][t], 0.3); c.z = max(c.z, 0.12); return c + Vector((0.1 - 0.15 * ul, -0.85 + 0.08 * ul, 0.42)), c
    if kind == "slook": return s + Vector((1.1 - 1.1 * ul, -1.45 + 0.3 * ul, -0.18 + 0.05 * ul)), s + Vector((0.1, 0, -0.22))
    if kind == "final": return fit(pool(t, lambda k: spts(k) + [HT["pelvis"][k] + Vector((0, 0, 0.1)), HT["Head"][k]], 6), lens, -1.05 + 0.2 * ul, 0.25)
    return loc, look


cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
cam = K.camera(cam_shots, END, override=override, shakes=((HIT1, 0.012, 3), (HIT2, 0.018, 3), (HIT3, 0.02, 4), (D1[0] + FLY, 0.02, 3),
                                                        (D2[0] + FLY, 0.02, 3), (D2[3] + FLY, 0.02, 3), (HOOK, 0.03, 4), (FHIT, 0.07, 7),
                                                        (ALARM, 0.008, 3)) + tuple((f, 0.006, 2) for f in TWITCH))
SHOTS_T = [(s[0], s[1], s[3]) for s in SHOTS]

# ---------------------------------------------------------------- sound cues (for sukuna_vs_006_sfx.py)
os.makedirs(OUT, exist_ok=True)
json.dump({"end": END, "fps": 30, "walks": [[a, b] for a, b, _ in WALKS], "hits": [HIT1, HIT2, HIT3, HOOK], "dis": D1 + D2, "fly": FLY,
           "heals": [[h0, h1] for _, h0, h1 in HEALS], "fuga": [F_ORB, F_REL, FHIT, DEATH], "alarm": ALARM, "twitch": TWITCH, "vein": VEIN0,
           "cuts": [s[0] for s in SHOTS],
           "lines": [{"file": "d1.wav", "frame": M1A}, {"file": "d2.wav", "frame": M2A}, {"file": "s1.wav", "frame": S1A},
                     {"file": "s2.wav", "frame": S2A}, {"file": "s3.wav", "frame": S3A}]},
          open(os.path.join(OUT, "beats.json"), "w"), indent=1)


# ---------------------------------------------------------------- check: measure every glitch we can, before rendering anything
def check():
    bad = []
    S.render.resolution_x, S.render.resolution_y = 720, 1280
    def seg(p, a, b):
        ab = b - a; u = clamp((p - a).dot(ab) / max(ab.length_squared, 1e-9)); return (a + ab * u - p).length
    near = lambda a, b, f0, f1: min(seg(b[f], a[f], a[f + 1]) for f in range(f0, f1))     # hand sweeps between frames count
    # 1) hits connect
    for nm, hand, tgt, t in (("jab", H.track["LeftHand"], HH, HIT1), ("cross", H.track["RightHand"], HT["spine_03"], HIT2),
                             ("hook", H.track["RightHand"], HT["spine_03"], HOOK)):
        d = min(near(hand, tgt, t - 1, t + 2), near(hand, HH, t - 1, t + 2)); print(f"  contact {nm} @{t}: {d:.2f} m"); bad += [f"{nm} misses ({d:.2f} m)"] if d > 0.3 else []
    d = min(min(near(HT[b], H.track["Spine2"], HIT3 - 2, HIT3 + 3), near(HT[b], SH, HIT3 - 2, HIT3 + 3)) for b in ("hand_l", "hand_r"))
    print(f"  contact D-class punch @{HIT3}: {d:.2f} m"); bad += [f"D-class punch misses ({d:.2f} m)"] if d > 0.3 else []
    for nm, t in (("jab", HIT1), ("cross", HIT2), ("punch", HIT3), ("d1", D1[0] + FLY), ("d2", D2[0] + FLY), ("hook0", HOOK0), ("hook", HOOK), ("fhit", FHIT), ("det", DET)):
        print(f"  gap {nm} @{t}: {HXf(t) - SXf(t):.2f}")
    # 2) every attack comes out of his hand and lands where it should
    for nm, (rel, pos, target) in SLASH_P.items():
        d0 = (pos[rel] - HAND[rel]).length; d1 = (pos[rel + FLY] - target(rel + FLY)).length
        if d0 > 0.3 or d1 > 0.12: bad.append(f"{nm}: {d0:.2f} m from the hand, {d1:.2f} m from its mark")
    for k in range(len(CUTS)):
        h = CUTS[k][4] + FLY; dd = (CUTP[k][h] - HT["spine_03"][h]).length
        if dd > 0.75: bad.append(f"cut {k} off the body ({dd:.2f})")
    for t in range(F_ORB, F_REL + 1):
        d = (ORB[t][0] - HAND[t]).length
        if d > 0.3: bad.append(f"Fuga not at his hand @{t} ({d:.2f})")
    print(f"  Fuga hits the chest: {(ORB[FHIT - 1][0] - HT['spine_03'][FHIT]).length:.2f} m")
    # 3) no teleports
    for nm, tr in (("Sukuna", H.track["Hips"]), ("D-class", HT["pelvis"])):
        for t in range(1, END + 1):
            d = (tr[t] - tr[t - 1]).length
            if d > 0.3: bad.append(f"{nm} jumps {d:.2f} m @{t}")
    # 4) feet on the floor
    for t in range(END + 1):
        z = min(H.track["LeftFoot"][t].z, H.track["RightFoot"][t].z)
        if z < -0.04 or z > 0.25: bad.append(f"Sukuna foot height {z:.2f} @{t}")
        if t < FHIT:
            z = min(HT["foot_l"][t].z, HT["foot_r"][t].z)
            if z < -0.04 or z > 0.3: bad.append(f"D-class foot height {z:.2f} @{t}")
    # 5) nobody inside anybody, never crossed over; nobody in the spring
    for t in range(END + 1):
        for a in ("Spine2", "Hips", "Head"):
            for b in ("spine_03", "pelvis", "Head"):
                if (H.track[a][t] - HT[b][t]).length < 0.3: bad.append(f"Sukuna {a} inside D-class {b} @{t}")
        if t < FHIT + 40 and HXf(t) < SXf(t) + 0.45: bad.append(f"too close / crossed @{t}")
        for b in ("pelvis", "foot_l", "foot_r"):
            q = HT[b][t] - SPRING; q.z = 0
            if q.length < 0.75: bad.append(f"D-class {b} in the spring @{t}")
    # 6) faces framed, camera never inside anybody
    for t in range(END + 1):
        i = max(k for k, s in enumerate(SHOTS_T) if s[0] <= t); subj = SHOTS_T[i][2]
        S.frame_set(t); bpy.context.view_layer.update()
        for ch in subj:
            p = HEADS[ch](t) + Vector((0, 0, 0.06))
            c = world_to_camera_view(S, cam, p)
            if not (0.06 < c.x < 0.94 and 0.08 < c.y < 0.95 and c.z > 0.3): bad.append(f"shot {i} ({SHOTS_T[i][1]}): {ch} out of frame @{t} ({c.x:.2f},{c.y:.2f},{c.z:.2f})")
        cp = cam.matrix_world.translation
        if (cp - H.track["Hips"][t]).length < 0.5 or (cp - SH[t]).length < 0.3: bad.append(f"camera inside Sukuna @{t}")
        if min((cp - HT[k][t]).length for k in ("pelvis", "spine_03", "Head")) < 0.35: bad.append(f"camera inside the D-class @{t}")
        if cp.z < 0.08: bad.append(f"camera under the floor @{t}")
    # 7) no still stretches
    still = 0
    for t in range(1, END + 1):
        mv = max((H.track[b][t] - H.track[b][t - 1]).length for b in TRACK)
        mv = max(mv, max((HT[b][t] - HT[b][t - 1]).length for b in HT))
        S.frame_set(t); c1 = cam.matrix_world.translation.copy(); S.frame_set(t - 1); c0 = cam.matrix_world.translation.copy()
        mv = max(mv, (c1 - c0).length)
        still = still + 1 if mv < 0.01 else 0
        if still == 20: bad.append(f"nothing moves for 20 frames ending @{t}")
    print(f"CHECK {len(bad)} problems"); [print("  -", b) for b in bad[:300]]


K_SAMPLES = 16
if MODE == "check": check()
else:
    if MODE == "final":
        S.cycles.max_bounces = 4; S.cycles.glossy_bounces = 2; S.cycles.diffuse_bounces = 2
        S.cycles.transparent_max_bounces = 8; S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
        S.cycles.adaptive_threshold = 0.05; K_SAMPLES = K.FAST_SPP
    K.render(MODE, OUT, "s006", END, args[3:], samples=K_SAMPLES, shots=[s[0] for s in SHOTS])

"""Sukuna vs SCP-035, the possessive mask (vertical Short, ~31 s). A containment chamber, the glass case smashed.
A rotting D-class walks in wearing the porcelain mask, black sludge dripping from its eyes. Sukuna waits, arms
folded. Jab, cross: the host flinches. Its claw burns Sukuna's chest. Dismantle (from his hand) slices it again and
again; it staggers and keeps walking ("This body is already dead"). A hook sends it reeling; Fuga, the flame arrow,
forms in his hand and burns the host down (the only fall). The mask pops off, crying... Dismantle cannot even
scratch it. It smiles. The sludge lifts it to Sukuna's face: "Put me on." His hand comes up... ROUND 2.

  ~/blendervenv/bin/python sukuna_vs_035.py -- preview|motion|final|check OUT JJK_MODELS [frames | a-b]
  JJK_MODELS holds yuji/yuji.fbx (bash ../jjk/get_models.sh ~/jjk_models).
  check: no render. Bakes everything and prints every glitch it can measure (hits that miss, attacks that do not
  come out of his hand, teleports, feet, bodies inside each other, framing, still stretches). Fix to zero first.
"""
import bpy, bmesh, sys, os, math, random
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
RED, FIRE = (1.0, 0.06, 0.04), (1.0, 0.36, 0.06)
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))

# ---------------------------------------------------------------- timing (30 fps)
J1, C1 = 88, 101; HIT1, HIT2 = J1 + 5, C1 + 7          # jab, cross (Punch_Jab peaks on clip frame 5, Punch_Cross on 7)
SC0 = 122; HIT3 = SC0 + 14                              # the host's claw (Zombie_Scratch reaches on clip frame 14)
LOOK0, LOOK1 = 150, 192                                 # Sukuna looks at his burning chest
M1A, M1B = 139, 205                                     # mask: "Such a strong body... give it to me." (as its claw burns him)
D1E = 194; D1S = 204                                    # Dismantle 1: hand up, flick
D1 = [D1S + 2, D1S + 3, D1S + 5]                        # release frames (3 slashes)
D2S = 246
D2 = [D2S + 2, D2S + 4, D2S + 6, D2S + 9, D2S + 12]      # Dismantle 2: a flurry of 5
FLY = 3                                                 # frames a slash takes to land
M2A, M2B = D2[-1] + FLY + 2, D2[-1] + FLY + 39           # mask: "Cut me all you like."
HOOK0 = 318; HOOK = HOOK0 + 9                           # a heavy straight right (Punch_Cross at 0.8 speed peaks on clip frame 7)
M2C, M2D = HOOK + 8, HOOK + 57                          # mask: "This body is already dead."
F_EN, F_ORB, F_ARROW, SHOOT_F = 346, 352, 372, 420      # Fuga: hand up, flame, the arrow forms, fire
F_REL = SHOOT_F + 3; FHIT = F_REL + 7
DEATH = FHIT + 2                                        # Death01 (falls back, hits the floor ~clip frame 26)
DET = DEATH + 20; MLAND = DET + 20                      # the mask pops off as he lands, flies and skids to Sukuna's feet
WALK0, WALK1 = 500, 546                                 # Sukuna walks up to the mask
D3E, D3S = 548, 556; D3 = [D3S + 2, D3S + 4]           # Dismantle 3 at the mask: nothing
M3A, M3B = 582, 616                                     # "You can't break me."
SMILE0, SMILE1 = 600, 640                               # the frown turns into a smile
FOLD = 606                                              # Sukuna folds his arms, amused
SPREAD0 = 620                                           # the sludge spreads at his feet
RISE0, RISE1 = 682, 760                                 # a sludge column lifts the mask to his face
M4A, M4B = 776, 805                                     # "Put me on."
REACH = 812                                             # his hand comes up towards it
END = 930
S.render.fps = 30; S.frame_start, S.frame_end = 0, END

SX0 = -0.9                     # where Sukuna stands
SX1 = SX0 - 0.18               # ...after the claw shoves him back
SXW = SX1                      # (he does not need to walk: the mask lands at his feet)
WALK_V = 0.039                 # Zombie_Walk_Fwd_Loop ground speed (m/frame at clip speed 1)

# ---------------------------------------------------------------- the containment chamber (white panels, cold strip lights, red alarm)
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
    line = V.mesh_obj("HazLine", cube, hz, smooth=False); line.location = (0, 1.55, 0.002); line.scale = (24, 0.09, 0.004)
    txt = bpy.data.curves.new("Sign", "FONT"); txt.body = "SCP-035   KETER"; txt.size = 0.42; txt.align_x = "CENTER"
    if os.path.exists(K.FONT): txt.font = bpy.data.fonts.load(K.FONT)
    to = bpy.data.objects.new("Sign", txt); S.collection.objects.link(to); to.location = (1.6, WY - 0.04, 2.55); to.rotation_euler = (PI / 2, 0, 0)
    to.data.materials.append(K.pbr("Paint", (0.05, 0.05, 0.05), 0.6))
    # the pedestal and the smashed case, sludge down its side, glass on the floor
    metal = K.pbr("Metal", (0.2, 0.2, 0.22), 0.3); metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8
    ped = V.mesh_obj("Pedestal", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.42, radius2=0.36, depth=1.0), metal)
    ped.location = (2.7, 2.3, 0.5)
    glass = K.pbr("Glass", (0.9, 0.95, 1.0), 0.03); gb = glass.node_tree.nodes["Principled BSDF"]
    gb.inputs["Transmission Weight"].default_value = 1.0; gb.inputs["IOR"].default_value = 1.45
    for nm, loc, sc, rot in (("GlassBack", (2.7, 2.62, 1.35), (0.64, 0.02, 0.7), 0), ("GlassL", (2.39, 2.3, 1.35), (0.02, 0.64, 0.7), 0),
                             ("GlassR", (3.01, 2.3, 1.35), (0.02, 0.64, 0.7), 0), ("GlassTop", (2.55, 2.05, 1.62), (0.64, 0.64, 0.02), 0.5)):
        g = V.mesh_obj(nm, cube, glass, smooth=False); g.location = loc; g.scale = sc; g.rotation_euler = (rot, 0, 0)
    rng = random.Random(5)
    for k in range(26):
        s = V.mesh_obj(f"Shard{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=3, radius1=1, radius2=0, depth=0.1), glass, smooth=False)
        s.location = (2.7 + rng.uniform(-1.4, 1.0), 2.3 + rng.uniform(-1.6, -0.4), 0.004); s.scale = (rng.uniform(0.02, 0.06),) * 2 + (0.02,)
        s.rotation_euler = (PI / 2 + rng.uniform(-0.1, 0.1), 0, rng.uniform(0, 6))
    w = bpy.data.worlds.new("W"); S.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.012, 0.016, 1)
    tube, tube_s = V.emit_mat("Tube", (0.85, 0.92, 1.0)); tube_s.default_value = 3
    for x in (-4.5, -1.5, 1.5, 4.5):
        t = V.mesh_obj(f"Tube{x}", cube, tube, smooth=False); t.location = (x, 1.2, 3.9); t.scale = (1.3, 0.06, 0.04)
    for nm, loc, rot, e, c, size in (("Key", (-2.6, -3.0, 4.0), (42, 0, -38), 300, (0.86, 0.92, 1.0), 3),
                                     ("Fill", (3.2, -3.6, 2.4), (65, 0, 40), 130, (0.85, 0.9, 1.0), 4),
                                     ("Rim", (0.5, 2.4, 3.4), (-55, 0, 180), 380, (0.8, 0.88, 1.0), 6),
                                     ("Top", (0.0, 0.0, 3.8), (0, 0, 0), 140, (0.9, 0.95, 1.0), 5),
                                     ("Case", (2.7, 1.4, 2.6), (20, 0, 0), 110, (0.9, 0.95, 1.0), 1.5)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c
        o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc
        o.rotation_euler = [math.radians(v) for v in rot]
        K.LIGHTS.append((ld, ld.energy))
    # the alarm: a red beacon on the back wall with a sweeping spot (always moving)
    lamp, lamp_s = V.emit_mat("Beacon", RED)
    bc = V.mesh_obj("Beacon", V.sphere(0.11, 16), lamp); bc.location = (-1.9, WY - 0.12, 3.05)
    sp = bpy.data.lights.new("Alarm", "SPOT"); sp.color = (1.0, 0.08, 0.05); sp.spot_size = 0.9; sp.spot_blend = 0.6; sp.shadow_soft_size = 0.05
    so = bpy.data.objects.new("Alarm", sp); S.collection.objects.link(so); so.location = (-1.9, WY - 0.35, 3.05)
    for t in range(END + 1):
        a = t * 0.16
        so.rotation_euler = Euler((PI / 2 + 0.55 + 0.25 * math.sin(a * 0.5), 0, math.sin(a) * 1.0)); so.keyframe_insert("rotation_euler", frame=t)
        sp.energy = 900 * (0.75 + 0.25 * math.sin(a * 2)); sp.keyframe_insert("energy", frame=t)
        lamp_s.default_value = 3 + 2 * max(0, math.sin(a * 2)); lamp_s.keyframe_insert("default_value", frame=t)


build_set()
goo = K.pbr("Goo", (0.006, 0.005, 0.004), 0.04); goo.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0

# ---------------------------------------------------------------- Sukuna
H = K.Hero(os.path.join(MODELS, "yuji", "yuji.fbx"), 1.78, "Sukuna")
sukuna.apply(H.objs)
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot"]
if "mixamorig:LeftHandMiddle2" in H.bname: TRACK.append("LeftHandMiddle2")


def rot(p, bone, axis, ang):
    loc, q, sc = p[bone]
    return {**p, bone: (loc, q @ Quaternion(axis, ang), sc)}


SB0 = [(L.clip(A["Idle_FoldArms_Loop"], 0, loop=True), lambda t: env(t, -9, -8, J1 - 3, J1 + 1) + env(t, FOLD, FOLD + 12, REACH - 2, REACH + 8))]
SB0 = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1)] + SB0
looking = lambda t: rot(rot(L.pose_at(SB0, t), "neck_01", (1, 0, 0), 0.5 * env(t, LOOK0, LOOK0 + 8, LOOK1 - 10, LOOK1)), "spine_03", (1, 0, 0), 0.12 * env(t, LOOK0, LOOK0 + 8, LOOK1 - 10, LOOK1))
down = lambda t: rot(L.pose_at(SB0, t), "neck_01", (1, 0, 0), 0.45 * env(t, WALK1 - 4, WALK1 + 6, SMILE1 + 20, RISE0 + 30))
SB = SB0 + [
    (L.clip(A["Punch_Jab"], J1), lambda t: env(t, J1 - 2, J1 + 1, J1 + 11, C1 + 1)),
    (L.clip(A["Punch_Cross"], C1), lambda t: env(t, C1 - 2, C1 + 1, C1 + 14, C1 + 20)),
    (L.clip(A["Hit_Chest"], HIT3), lambda t: env(t, HIT3 - 1, HIT3 + 1, HIT3 + 8, HIT3 + 14)),
    (looking, lambda t: env(t, LOOK0 - 2, LOOK0, LOOK1 - 2, LOOK1)),
    (L.clip(A["Spell_Simple_Enter"], D1E), lambda t: env(t, D1E - 1, D1E + 2, D1S - 1, D1S + 1)),
    (L.clip(A["Spell_Simple_Shoot"], D1S), lambda t: env(t, D1S - 1, D1S + 1, D1S + 14, D1S + 24)),
    (L.hold(A["Spell_Simple_Enter"], 12), lambda t: env(t, D2S - 8, D2S - 2, D2S, D2S + 1)),
    (L.clip(A["Spell_Simple_Shoot"], D2S, loop=True, speed=1.6), lambda t: env(t, D2S, D2S + 1, D2[-1] + 6, D2[-1] + 16)),
    (L.clip(A["Punch_Cross"], HOOK0, speed=0.8), lambda t: env(t, HOOK0 - 2, HOOK0 + 1, HOOK0 + 18, HOOK0 + 26)),
    (L.clip(A["Spell_Simple_Enter"], F_EN), lambda t: env(t, F_EN - 1, F_EN + 2, F_EN + 11, F_EN + 13)),
    (L.clip(A["Spell_Simple_Idle_Loop"], F_EN + 12, loop=True), lambda t: env(t, F_EN + 10, F_EN + 13, SHOOT_F, SHOOT_F + 2)),
    (L.clip(A["Spell_Simple_Shoot"], SHOOT_F), lambda t: env(t, SHOOT_F, SHOOT_F + 2, SHOOT_F + 14, SHOOT_F + 26)),
    (down, lambda t: env(t, WALK1 - 6, WALK1, RISE0 + 24, RISE0 + 34)),
    (L.clip(A["Spell_Simple_Enter"], D3E), lambda t: env(t, D3E - 1, D3E + 2, D3S - 1, D3S + 1)),
    (L.clip(A["Spell_Simple_Shoot"], D3S), lambda t: env(t, D3S - 1, D3S + 1, D3S + 12, D3S + 22)),
    (L.clip(A["Spell_Simple_Enter"], REACH, speed=0.45), lambda t: env(t, REACH, REACH + 6)),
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

# ---------------------------------------------------------------- the host: a rotting D-class in an orange jumpsuit
scp = K.mannequin("Host", None)
K.skin_attr(scp)
host_m, nt, out = V.nodes_mat("HostSkin")
hb = nt.nodes.new("ShaderNodeBsdfPrincipled"); hb.inputs["Roughness"].default_value = 0.88; hb.inputs["Sheen Weight"].default_value = 0.3
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "skin"
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0.5, 0.11, 0.015, 1); mx.inputs[7].default_value = (0.17, 0.18, 0.14, 1)
nt.links.new(at.outputs["Fac"], mx.inputs[0])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 11; nz.inputs["Detail"].default_value = 8
dm = nt.nodes.new("ShaderNodeMix"); dm.data_type = "RGBA"; dm.blend_type = "MULTIPLY"; dm.inputs[0].default_value = 0.7
nt.links.new(mx.outputs[2], dm.inputs[6]); nt.links.new(nz.outputs["Fac"], dm.inputs[7])
char = nt.nodes.new("ShaderNodeMix"); char.data_type = "RGBA"; char.inputs[7].default_value = (0.012, 0.01, 0.009, 1)
nt.links.new(dm.outputs[2], char.inputs[6]); CHAR = char.inputs[0]
wound = nt.nodes.new("ShaderNodeMix"); wound.data_type = "RGBA"; wound.inputs[7].default_value = (0.01, 0.002, 0.002, 1)
nt.links.new(char.outputs[2], wound.inputs[6]); nt.links.new(wound.outputs[2], hb.inputs["Base Color"])
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.12, 0.04, 1)
addsh = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(hb.outputs[0], addsh.inputs[0]); nt.links.new(em.outputs[0], addsh.inputs[1])
nt.links.new(addsh.outputs[0], out.inputs["Surface"])
emb_n = nt.nodes.new("ShaderNodeTexNoise"); emb_n.inputs["Scale"].default_value = 26; emb_n.inputs["Detail"].default_value = 4
emb_r = nt.nodes.new("ShaderNodeMapRange"); emb_r.inputs["From Min"].default_value = 0.55; emb_r.inputs["From Max"].default_value = 0.75
nt.links.new(emb_n.outputs["Fac"], emb_r.inputs["Value"])
EMBER = nt.nodes.new("ShaderNodeMath"); EMBER.operation = "MULTIPLY"; nt.links.new(emb_r.outputs["Result"], EMBER.inputs[0])
for o in scp.children: o.data.materials.clear(); o.data.materials.append(host_m)

# Dismantle cuts: thin bands on the body's own (rest) surface, so they move with it. A band = the points within w of
# a plane, inside a radius, tapering to the ends. Each glows red when fresh, then turns to a black wound.
S.frame_set(0); bpy.context.view_layer.update()
REST = {b.name: scp.matrix_world @ b.head_local for b in scp.data.bones}
REST_BONE = {b.name: scp.matrix_world @ b.matrix_local for b in scp.data.bones}
HC_REST = K.bone_mid(scp, "Head")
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
glow_sum = wound_sum = None
CUT_GLOW, CUT_ON = [], []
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
    CUT_GLOW.append(g.inputs[1]); CUT_ON.append(w_.inputs[1])
    if glow_sum is None: glow_sum, wound_sum = g.outputs[0], w_.outputs[0]
    else:
        a1 = nt.nodes.new("ShaderNodeMath"); a1.operation = "ADD"; nt.links.new(glow_sum, a1.inputs[0]); nt.links.new(g.outputs[0], a1.inputs[1]); glow_sum = a1.outputs[0]
        a2 = nt.nodes.new("ShaderNodeMath"); a2.operation = "MAXIMUM"; nt.links.new(wound_sum, a2.inputs[0]); nt.links.new(w_.outputs[0], a2.inputs[1]); wound_sum = a2.outputs[0]
nt.links.new(wound_sum, wound.inputs[0])
tot = nt.nodes.new("ShaderNodeMath"); tot.operation = "ADD"; nt.links.new(glow_sum, tot.inputs[0]); nt.links.new(EMBER.outputs[0], tot.inputs[1])
nt.links.new(tot.outputs[0], em.inputs["Strength"])

# ---------------------------------------------------------------- SCP-035: the porcelain mask (built facing -Y at the origin)
porc = K.pbr("Porcelain", (0.86, 0.84, 0.79), 0.22); pb_ = porc.node_tree.nodes["Principled BSDF"]
pb_.inputs["Coat Weight"].default_value = 0.8; pb_.inputs["Coat Roughness"].default_value = 0.05
pb_.inputs["Subsurface Weight"].default_value = 0.08
blk = K.pbr("MaskHoles", (0.004, 0.003, 0.003), 0.3)
MW, MD, MH = 0.082, 0.05, 0.102               # half width, depth, half height
surf = lambda x, z: -MD * math.sqrt(max(0.0, 1 - (x / MW) ** 2 - (z / MH) ** 2))


def build_shell(bm):
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > 0.12], context="VERTS")
    for v in bm.verts: v.co = Vector((v.co.x * MW, min(v.co.y, 0.0) * MD + max(v.co.y, 0) * 0.02, v.co.z * MH))


MASK = bpy.data.objects.new("Mask", None); S.collection.objects.link(MASK)
shell = V.mesh_obj("MaskShell", build_shell, porc, MASK)
so_ = shell.modifiers.new("thick", "SOLIDIFY"); so_.thickness = 0.005; so_.offset = 1
for sx in (-1, 1):                                       # almond eye holes, tilted
    e = V.mesh_obj(f"MaskEye{sx}", V.sphere(1.0, 16), blk, MASK)
    e.location = (sx * 0.031, surf(0.031, 0.018) - 0.001, 0.018); e.scale = (0.019, 0.008, 0.0085); e.rotation_euler = (0, sx * 0.28, 0)
    for k in range(4):                                   # sludge tears running down the cheek
        z = 0.004 - k * 0.018; x = sx * (0.032 - 0.002 * k)
        d = V.mesh_obj(f"MaskTear{sx}_{k}", V.sphere(1.0, 12), goo, MASK)
        d.location = (x, surf(x, z) - 0.002, z); d.scale = (0.0065 - 0.0008 * k, 0.004, 0.012)
    tip = V.mesh_obj(f"MaskTearTip{sx}", V.sphere(1.0, 12), goo, MASK); tip.location = (sx * 0.026, surf(0.026, -0.064) - 0.003, -0.064); tip.scale = (0.006, 0.005, 0.008)
for sx in (-1, 1):                                       # brows
    b = V.mesh_obj(f"MaskBrow{sx}", V.sphere(1.0, 12), K.pbr("Brow", (0.35, 0.33, 0.31), 0.4), MASK)
    b.location = (sx * 0.031, surf(0.031, 0.045) - 0.003, 0.045); b.scale = (0.02, 0.003, 0.0025); b.rotation_euler = (0, -sx * 0.25, 0)
NM = 15
def arc(sign):
    out = []
    for i in range(NM):
        x = -0.03 + 0.06 * i / (NM - 1); u = x / 0.03
        z = -0.046 + sign * 0.013 * u * u - sign * 0.004
        out.append(Vector((x, surf(x, z) - 0.002, z)))
    return out
SMILE, FROWN = arc(1), arc(-1)
owner = []


def build_mouth(bm):
    for i, p in enumerate(SMILE):
        r = 0.0048 * (1 - 0.45 * abs(i - (NM - 1) / 2) / ((NM - 1) / 2))
        res = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r, matrix=Matrix.Translation(p))
        owner.extend([i] * len(res["verts"]))


mouth = V.mesh_obj("MaskMouth", build_mouth, blk, MASK)
mouth.shape_key_add(name="Basis"); fk = mouth.shape_key_add(name="Frown")
for j, v in enumerate(mouth.data.vertices): fk.data[j].co = v.co + (FROWN[owner[j]] - SMILE[owner[j]])
FROWN_KEY = fk

# ---------------------------------------------------------------- the host's moves
HB0 = [(L.clip(A["Zombie_Idle_Loop"], 0, loop=True), lambda t: 1)]
hit = lambda clip, h, hold=8, out=14: (L.clip(A[clip], h), lambda t: env(t, h - 1, h + 1, h + hold, h + out))
# walk segments: (first frame, last frame, x0, x1). The clip speed follows the ground speed, so the feet do not slide.
GAP_JAB = 0.76                                  # host root -> Sukuna root at the jab
H_START = SX0 + GAP_JAB + 2.15
PUSH = {HIT1: 0.0, HIT2: 0.14, D1[0] + FLY: 0.1, D1[1] + FLY: 0.08, D1[2] + FLY: 0.1,
        D2[0] + FLY: 0.1, D2[1] + FLY: 0.08, D2[2] + FLY: 0.1, D2[3] + FLY: 0.12, D2[4] + FLY: 0.25, HOOK: 0.7}
BLAST = 0.6                                     # Fuga throws the burning body back as it falls
# walks: (first frame, last frame, metres along X, negative = towards Sukuna; or ("to", x) = walk until it stands at x)
WALKS = [(0, J1 - 4, -2.15), (116, SC0 + 2, ("to", SX0 + 0.63)), (D1[-1] + FLY + 16, D2S - 2, -0.55), (M2B - 22, HOOK0 - 2, ("to", SX1 + 0.78)), (395, F_REL + 4, -0.3)]
STEPS = []


def walked2(t):
    """x of the host at frame t: its walks (towards -X), the pushes it takes and the blast (towards +X)"""
    x = H_START + sum(d * clamp((t - a) / (b - a)) for (a, b, _), d in zip(WALKS, STEPS))
    return x + sum(d * sm((t - h) / 6) for h, d in PUSH.items()) + BLAST * sm((t - FHIT) / 16)


for a, b, d in WALKS:
    if isinstance(d, tuple): STEPS.append(0.0); STEPS[-1] = d[1] - walked2(b)
    else: STEPS.append(d)


def walk_layers():
    out = []
    for (a, b, _), d in zip(WALKS, STEPS):
        spd = abs(d) / (b - a) / WALK_V
        out.append((L.clip(A["Zombie_Walk_Fwd_Loop"], a, loop=True, speed=spd), lambda t, a=a, b=b: env(t, a - 3, a + 3, b - 3, b + 3)))
    return out


SCB = HB0 + walk_layers() + [
    hit("Hit_Head", HIT1), hit("Hit_Chest", HIT2, 8, 16),
    (L.clip(A["Zombie_Scratch"], SC0), lambda t: env(t, SC0 - 4, SC0, SC0 + 30, SC0 + 40)),
    hit("Hit_Chest", D1[0] + FLY, 10, 18), hit("Hit_Head", D2[0] + FLY, 6, 10), hit("Hit_Chest", D2[3] + FLY, 10, 18),
    hit("Hit_Head", HOOK, 12, 22),
    (L.clip(A["Death01"], DEATH - 6), lambda t: env(t, FHIT - 1, FHIT + 1)),
]
LIFTS = {}
def lifted(t):
    """the zombie clips hang the head; lift it so the mask looks at Sukuna (not at the floor), until it burns"""
    k = LIFTS.get(t, 0.0) * (1 - sm((t - FHIT) / 6))
    return rot(rot(L.pose_at(SCB, t), "neck_01", (1, 0, 0), k * 0.6), "Head", (1, 0, 0), k * 0.4)


M_REST = Matrix.Translation(HC_REST + Vector((0, -0.084, 0.012)))      # the mask on the face (rest pose, facing -Y)
MASK_OFF = REST_BONE["Head"].inverted() @ M_REST
L.bake(scp, [(lifted, lambda t: 1)], 0, END)
_z0 = {}
for t in range(END + 1):                                                # how far down the mask looks with no lift
    S.frame_set(t); bpy.context.view_layer.update()
    _z0[t] = ((scp.matrix_world @ scp.pose.bones["Head"].matrix @ MASK_OFF).to_3x3() @ Vector((0, -1, 0))).z
_raw = {t: -clamp(-_z0[t] - 0.12, 0.0, 0.95) / 0.82 for t in range(END + 1)}     # aim a little below level
LIFTS = {t: sum(_raw[min(END, max(0, t + d))] for d in range(-4, 5)) / 9 for t in range(END + 1)}
L.bake(scp, [(lifted, lambda t: 1)], 0, END)
for bn in ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"): scp.pose.bones[bn].scale = (1, 1.08, 1)
HXf = lambda t: walked2(t)


def h_path(t): return walked2(t), 0, 0, FACE_L


K.bake_path(scp, h_path, END)

# ---------------------------------------------------------------- track the host (bones, cut points, the worn mask)
HT = {k: {} for k in ("pelvis", "spine_03", "Head", "hand_l", "hand_r", "foot_l", "foot_r", "upperarm_l", "upperarm_r", "thigh_l", "thigh_r", "spine_01")}
CUTP = {k: {} for k in range(len(CUTS))}
MASKM = {}
S.frame_set(0); bpy.context.view_layer.update()
# the mask sits on the face: centre in front of the head bone (rest pose, facing -Y)
CUT_OFF = [REST_BONE[bn].inverted() @ c for bn, c, *_ in CUTS]
for t in range(END + 1):
    S.frame_set(t); bpy.context.view_layer.update()
    mw = scp.matrix_world
    for k in HT: HT[k][t] = mw @ scp.pose.bones[k].head
    hm = mw @ scp.pose.bones["Head"].matrix
    MASKM[t] = hm @ MASK_OFF
    for k, (bn, *_r) in enumerate(CUTS): CUTP[k][t] = (mw @ scp.pose.bones[bn].matrix) @ CUT_OFF[k]
HH = HT["Head"]

# ---------------------------------------------------------------- the mask: worn, popped off, on the floor, lifted to his face
P_REST = Vector((SXW + 0.8, -0.42, 0.052))            # at Sukuna's feet, well clear of the body          # lands on its back, in front of the body
Q_UP = Euler((-PI / 2, 0, -PI / 2)).to_quaternion()       # face up, its top pointing away from Sukuna
P_FACE = None                                             # set after Sukuna's head is known


def mask_world(t):
    if t <= DET: return MASKM[t]
    m0 = MASKM[DET]; q0 = m0.to_quaternion(); p0 = m0.translation
    if t <= MLAND:                                         # flies off in a short arc
        u = (t - DET) / (MLAND - DET)
        p = p0.lerp(P_REST, u) + Vector((0, 0, 0.35 * 4 * u * (1 - u)))
        q = q0.slerp(Q_UP @ Quaternion((0, 0, 1), 2.2 * (1 - u)), sm(u))
        return Matrix.Translation(p) @ q.to_matrix().to_4x4()
    k = t - MLAND
    wob = 0.22 * math.exp(-k / 9) * math.sin(k * 0.9)       # rocks on its curved back, settling
    q = Q_UP @ Quaternion((0, 1, 0), wob)
    p = P_REST + Vector((-0.12 * (1 - math.exp(-k / 6)), 0, 0))
    if t >= RISE0:                                         # lifted on a column of sludge, turning to face Sukuna
        u = sm((t - RISE0) / (RISE1 - RISE0))
        qf = Euler((0, 0, -0.96)).to_quaternion()         # front (-Y) turned towards Sukuna (-X), a little to the camera side
        bob = Vector((0, 0, 0.012 * math.sin((t - RISE1) * 0.12))) * sm((t - RISE1 + 10) / 20)
        p = p.lerp(P_FACE, u) + bob; q = q.slerp(qf, u)
    return Matrix.Translation(p) @ q.to_matrix().to_4x4()


P_FACE = Vector((SXW + 0.78, -0.02, SH[RISE1].z - 0.05))
MASKW = {}
MASK.rotation_mode = "XYZ"
for t in range(END + 1):
    m = mask_world(t); MASKW[t] = m
    MASK.matrix_world = m
    MASK.keyframe_insert("location", frame=t); MASK.keyframe_insert("rotation_euler", frame=t)
MP = {t: MASKW[t].translation.copy() for t in range(END + 1)}
MFRONT = {t: MASKW[t].to_3x3() @ Vector((0, -1, 0)) for t in range(END + 1)}
# the mouth follows the voice: S035_VO = a folder with the lines (m1, m2a, m2b, m3, m4 .wav) -> per-frame loudness
VO_ENV = {}
if os.environ.get("S035_VO"):
    import subprocess, numpy as np
    for name, a in (("m1", M1A), ("m2a", M2A), ("m2b", M2C), ("m3", M3A), ("m4", M4A)):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(os.environ["S035_VO"], name + ".wav"), "-f", "s16le", "-ac", "1", "-ar", "6000", "-"],
                             capture_output=True, check=True).stdout
        y = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
        r = np.array([np.sqrt(np.mean(y[i * 200:(i + 1) * 200] ** 2) + 1e-12) for i in range(len(y) // 200)])
        r = np.clip(r / (np.percentile(r, 90) + 1e-9), 0, 1) ** 0.7
        VO_ENV[a] = [float(v) for v in np.convolve(r, [0.25, 0.5, 0.25], "same")]
# expression: smile while it hunts, a weeping frown as the host burns, back to a smile at the end
for t in range(END + 1):
    FROWN_KEY.value = sm((t - FHIT - 2) / 10) * (1 - sm((t - SMILE0) / (SMILE1 - SMILE0)))
    FROWN_KEY.keyframe_insert("value", frame=t)
    talk = 0.0
    for a, b in ((M1A, M1B), (M2A, M2B), (M2C, M2D), (M3A, M3B), (M4A, M4B)):
        if a <= t < b: talk = max(talk, VO_ENV[a][t - a] if a in VO_ENV and t - a < len(VO_ENV[a]) else (0.5 + 0.5 * math.sin((t - a) * 1.15)) * env(t, a, a + 3, b - 4, b))
    mouth.scale = (1, 1, 1 + 0.9 * talk); mouth.keyframe_insert("scale", frame=t)

# ---------------------------------------------------------------- the cut glow, burning and charring on the host's body
for t in range(END + 1):
    for k, (bn, c, n, R, rel) in enumerate(CUTS):
        h = rel + FLY
        CUT_GLOW[k].default_value = 14 * env(t, h, h + 1, h + 4, h + 22) if t >= h else 0
        CUT_ON[k].default_value = 1.0 if t >= h else 0.0
        CUT_GLOW[k].keyframe_insert("default_value", frame=t); CUT_ON[k].keyframe_insert("default_value", frame=t)
    CHAR.default_value = 0.92 * sm((t - FHIT) / 26); CHAR.keyframe_insert("default_value", frame=t)
    EMBER.inputs[1].default_value = 3.5 * env(t, FHIT, FHIT + 10, FHIT + 60, FHIT + 150) if t >= FHIT else 0
    EMBER.inputs[1].keyframe_insert("default_value", frame=t)

# ---------------------------------------------------------------- sludge: drips off the chin while it walks, a trail of spots, and puddles
DRIPS = []
for k, t0 in enumerate(range(6, FHIT - 10, 23)):
    d = V.mesh_obj(f"Drip{k}", V.sphere(1.0, 10), goo); spot = V.mesh_obj(f"Spot{k}", lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=1.0), goo, smooth=False)
    chin0 = MP[t0] + MFRONT[t0] * 0.01 + Vector((0, 0, -0.1))
    tf = t0 + max(4, int(math.sqrt(2 * chin0.z / 9.8) * 30))
    rr = 0.035 + 0.02 * ((k * 7) % 3) / 2
    for t in range(END + 1):
        if t < t0: p, s = chin0, 0
        elif t <= tf: u = (t - t0) / 30; p, s = chin0 - Vector((0, 0, 4.9 * u * u)), 1
        else: p, s = Vector((chin0.x, chin0.y, 0.003)), 0
        d.location = p; d.scale = (0.008, 0.008, 0.016) if s else (1e-4,) * 3; d.hide_render = not s
        d.keyframe_insert("location", frame=t); d.keyframe_insert("scale", frame=t); d.keyframe_insert("hide_render", frame=t)
        on = t > tf
        spot.location = (chin0.x, chin0.y, 0.003); r = rr * sm((t - tf) / 4) if on else 1e-4
        spot.scale = (r, r * 0.8, 1); spot.hide_render = not on
        spot.keyframe_insert("scale", frame=t); spot.keyframe_insert("hide_render", frame=t)
    DRIPS.append((t0, tf))


def puddle(name, loc, keys, squash=0.8):
    o = V.mesh_obj(name, lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=1.0), goo, smooth=False)
    o.location = (loc[0], loc[1], 0.004)
    for t in range(END + 1):
        r = keys[0][1]
        for (a, ra), (b, rb) in zip(keys, keys[1:]):
            if a <= t <= b: r = ra + (rb - ra) * sm((t - a) / max(1, b - a))
        if t > keys[-1][0]: r = keys[-1][1]
        o.scale = (max(r, 1e-3), max(r, 1e-3) * squash, 1); o.hide_render = r < 0.01
        o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)
    return o


puddle("PudCase", (2.4, 1.6), [(0, 0.5)])                                              # where it got out
puddle("PudMask", (P_REST.x - 0.12, P_REST.y), [(MLAND, 0), (MLAND + 20, 0.16), (SPREAD0, 0.2), (SPREAD0 + 60, 0.62), (END, 0.7)])
TENDRILS = []
for k, (ang, ln_) in enumerate(((0.0, 1.0), (0.35, 0.85), (-0.32, 0.9), (0.7, 0.6), (-0.75, 0.55))):
    o = V.mesh_obj(f"Tendril{k}", V.sphere(1.0, 16), goo)
    base = Vector((P_REST.x - 0.12, P_REST.y, 0.004)); a0 = math.atan2(-base.y, SXW - base.x) + ang
    dirv = Vector((math.cos(a0), math.sin(a0), 0))                                  # creeping towards his feet
    for t in range(END + 1):
        u = sm((t - SPREAD0 - 6 * k) / 70)
        L_ = 0.15 + ln_ * 0.75 * u
        o.location = base + dirv * (L_ / 2 + 0.25); o.scale = (L_ / 2, 0.045 - 0.008 * k * 0.5, 0.006)
        o.rotation_euler = (0, 0, math.atan2(dirv.y, dirv.x)); o.hide_render = u < 0.01
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("rotation_euler", frame=t); o.keyframe_insert("hide_render", frame=t)
    TENDRILS.append(o)
col = V.mesh_obj("Column", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=1.0, radius2=0.55, depth=1.0), goo)
BLOBS = [V.mesh_obj(f"ColBlob{k}", V.sphere(1.0, 16), goo) for k in range(5)]
for t in range(END + 1):
    top = MP[t] + Vector((0, 0, -0.06)) if t >= RISE0 else P_REST
    h = max(0.0, top.z) if t >= RISE0 else 0.0
    base = Vector((MP[t].x + 0.02, MP[t].y, 0))
    col.location = base + Vector((0, 0, h / 2)); col.scale = (0.08, 0.07, max(h, 1e-3)); col.hide_render = h < 0.03
    col.keyframe_insert("location", frame=t); col.keyframe_insert("scale", frame=t); col.keyframe_insert("hide_render", frame=t)
    for k, o in enumerate(BLOBS):
        v = ((t * 0.02 + k / 5) % 1)
        o.location = base + Vector((0.01 * math.sin(k * 3 + t * 0.2), 0.01 * math.cos(k * 2 + t * 0.15), h * v))
        r = 0.075 * (1 - 0.4 * v); o.scale = (r, r * 0.9, r * 1.2); o.hide_render = h < 0.05
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- Sukuna's chest burns where the claw hit: dark smoke wisps rising off it
wisp_m = K.pbr("Wisp", (0.015, 0.01, 0.012), 0.6)
for i in range(16):
    o = V.mesh_obj(f"Wisp{i}", V.sphere(0.014 + 0.006 * (i % 3), 8), wisp_m)
    for t in range(END + 1):
        ph = ((t - HIT3) * 0.035 + i / 16) % 1
        on = HIT3 + 2 <= t < D2S + 30 and (t < D1S or i % 2 == 0)
        c = H.track["Spine2"][t] + FWD * 0.13 + Vector((0, 0.06 * math.sin(i * 2.3), 0.05 * math.cos(i * 1.7)))
        o.location = c + Vector((0.02 * math.sin(i + t * 0.1), 0, 0.3 * ph)); o.scale = ((1 - ph) * 1.2,) * 3; o.hide_render = not on
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)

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
MASK_HIT = [P_REST + Vector((-0.12, 0, 0.03)), P_REST + Vector((-0.1, 0.02, 0.035))]
for j, rel in enumerate(D3):
    slash(f"SlashMask{j}", rel, lambda t, j=j: MASK_HIT[j], Vector((0.4 * (1 - 2 * j), 1, 0.3)), 0.4)
# sparks where the blades bounce off the mask
spark_m, spark_s = V.emit_mat("Spark", (1.0, 0.7, 0.4))
rng = random.Random(9)
for j, rel in enumerate(D3):
    h = rel + FLY
    for i in range(14):
        o = V.mesh_obj(f"Spark{j}_{i}", V.sphere(1.0, 6), spark_m)
        v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.3, 1.4))).normalized() * rng.uniform(0.9, 2.2)
        for t in range(END + 1):
            k = t - h; on = 0 <= k < 9
            p = MASK_HIT[j] + (v * (k / 30) + Vector((0, 0, -4.9 * (k / 30) ** 2)) if on else Vector())
            o.location = p; o.scale = (0.006, 0.006, 0.006) if on else (1e-4,) * 3; o.hide_render = not on
            o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); o.keyframe_insert("hide_render", frame=t)
spf = bpy.data.lights.new("SparkLight", "POINT"); spf.color = (1.0, 0.6, 0.35)
spo = bpy.data.objects.new("SparkLight", spf); S.collection.objects.link(spo); spo.location = P_REST + Vector((0, -0.2, 0.2))
for t in range(END + 1):
    spf.energy = sum(120 * math.exp(-(t - r - FLY) / 2.5) for r in D3 if t >= r + FLY); spf.keyframe_insert("energy", frame=t)

# ---------------------------------------------------------------- Fuga: a flame in his hand, drawn out into an arrow, fired into the host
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
        life = env(t, FHIT, FHIT + 6, FHIT + 70 + 6 * i, FHIT + 120 + 8 * i) if k >= 0 else 0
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
for t in range(END + 1):
    life = env(t, FHIT, FHIT + 6, FHIT + 80, FHIT + 150) if t >= FHIT else 0
    blo.location = HT["spine_03"][t] + Vector((0, -0.4, 0.5)); bl.energy = 380 * life * (1 + 0.25 * math.sin(t * 1.7))
    blo.keyframe_insert("location", frame=t); bl.keyframe_insert("energy", frame=t)
K.puff("Smoke", (HXf(DET) + 0.5, 0.1, 0.4), FHIT + 8, END, size=1.1, dens=1.2, rgb=(0.05, 0.05, 0.05), grow=40, fade=110, height=1.1)

# ---------------------------------------------------------------- camera: always from the front (y < 0)
HEADS = {"S": lambda t: SH[t], "H": lambda t: HH[t], "M": lambda t: MP[t]}
SHOTS = [  # (first frame, kind, lens, subjects to keep framed)
    (0,          "maskin", 30, "M"),
    (38,         "sfold", 30, "S"),
    (J1 - 10,    "two", 24, "SH"),
    (SC0 - 4,    "ots", 24, "SH"),
    (LOOK0,      "chest", 30, "S"),
    (172,        "maskm1", 32, "M"),
    (D1E - 2,    "dis1", 22, "SH"),
    (D2S - 6,    "dis2", 22, "SH"),
    (M2A + 2,    "maskm2", 30, "M"),
    (HOOK0 - 6,  "two", 24, "SH"),
    (F_EN,       "fugahand", 30, "S"),
    (F_ARROW + 22, "fugaclose", 34, ""),
    (SHOOT_F - 6, "fugafire", 22, "S"),
    (FHIT + 8,   "burn", 24, ""),
    (DET - 4,    "maskfly", 26, ""),
    (MLAND + 10, "maskfloor", 34, "M"),
    (WALK0 - 6,  "walkup", 24, "S"),
    (D3E - 2,    "dis3", 24, "S"),
    (D3S + 12,   "maskm3", 34, "M"),
    (SPREAD0 + 20, "sludge", 24, "S"),
    (RISE0,      "rise", 24, "SM"),
    (M4A - 10,   "facemask", 39, "M"),
    (M4B,        "final", 26, "SM"),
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
    s, h, m = SH[t], HH[t], MP[t]
    ul = (t - SHOTS[i][0]) / (SHOTS[i + 1][0] - SHOTS[i][0]) if i + 1 < len(SHOTS) else (t - SHOTS[i][0]) / (END - SHOTS[i][0])   # linear: no slow ends
    f = Vector((MFRONT[t].x, MFRONT[t].y, 0)).normalized(); side = Vector((0, -1, 0))                  # the mask's horizontal facing
    if kind == "maskin": return m + f * (1.05 - 0.25 * ul) + side * (0.55 - 0.15 * ul) + Vector((0, 0, -0.18)), m + Vector((0, 0, -0.08))
    if kind == "sfold": return s + Vector((0.75 - 0.2 * u, -1.6 + 0.2 * u, -0.25)), s + Vector((0.15, 0, -0.3))
    if kind == "two": return fit(pool(t, lambda k: spts(k) + hpts(k)), lens, 0.25 - 0.2 * u, 0.1)
    if kind == "ots": return fit(pool(t, lambda k: spts(k) + hpts(k)), lens, -0.75 + 0.15 * u, 0.12)
    if kind == "chest": c = s + Vector((0.08, 0, -0.28)); return c + Vector((0.6 - 0.15 * u, -1.15 + 0.1 * u, 0.12)), c
    if kind == "maskm1": return m + f * (0.6 - 0.08 * ul) + side * (0.72 - 0.1 * ul) + Vector((0, 0, -0.04)), m + Vector((0, 0, -0.02))
    if kind == "dis1": return fit(pool(t, lambda k: spts(k) + hpts(k)), lens, 0.9 - 0.15 * u, 0.12)
    if kind == "dis2": return fit(pool(t, lambda k: spts(k) + hpts(k)), lens, -0.6 + 0.2 * u, 0.12)
    if kind == "maskm2": return m + f * (0.62 - 0.1 * ul) + side * (0.85 - 0.15 * ul) + Vector((0, 0, -0.1)), m + Vector((0, 0, -0.06))
    if kind == "fugahand": return fit(pool(t, lambda k: [SH[k] + Vector((0, 0, 0.14)), SH[k] - Vector((0, 0, 0.5)), HAND[k]]), lens, -0.55 + 0.15 * u, 0.0, 1.2)
    if kind == "fugaclose": return fit(pool(t, lambda k: spts(k) + [HAND[k] + Vector((0.35, 0, 0)), HAND[k] - Vector((0.6, 0, 0))], 6), lens, -0.75 + 0.2 * ul, 0.12, mx=0.8)
    if kind == "fugafire": return fit(pool(t, lambda k: spts(k) + [P_HIT + Vector((0, 0, 0.5)), P_HIT - Vector((0, 0, 0.8))], 9), lens, 0.85 - 0.1 * u, 0.15)
    if kind == "burn": c = HT["spine_03"][t].lerp(P_HIT, 0.5); c.z = 0.75 - 0.25 * u; return c + Vector((-0.55 + 0.2 * u, -2.3 + 0.2 * u, 0.25)), c
    if kind == "maskfly": return fit(pool(t, lambda k: [MP[k], P_REST, H.track["Hips"][k], H.track["LeftFoot"][k], H.track["RightFoot"][k]], 6), lens, 0.35 + 0.1 * u, 0.2, mx=0.85)
    if kind == "maskfloor": return m + Vector((-0.12 + 0.1 * ul, -0.32 + 0.05 * ul, 0.68 - 0.08 * ul)), m + Vector((0, 0.03, 0.0))     # looking down at its face
    if kind == "walkup": return fit(pool(t, lambda k: spts(k) + [MP[k]]), lens, -0.55 + 0.15 * u, 0.1)
    if kind == "dis3": return fit(pool(t, lambda k: spts(k) + [P_REST]), lens, -0.45 + 0.1 * u, 0.35)
    if kind == "maskm3": a = -1.5 + 2.0 * ul; return m + Vector((0.42 * math.sin(a), -0.42 * math.cos(a), 0.62 - 0.08 * ul)), m + Vector((0.0, 0.02, 0.0))   # circles above it
    if kind == "sludge": return fit(pool(t, lambda k: spts(k) + [P_REST, Vector((SXW, 0, 0))]), lens, -0.45 + 0.4 * u, 0.25 + 0.15 * u)
    if kind == "rise": return fit(pool(t, lambda k: spts(k) + [MP[k] + Vector((0, 0, 0.1)), Vector((MP[k].x, 0, 0.05))]), lens, 0.15 - 0.1 * u, 0.1)
    if kind == "facemask": c = m; return s + Vector((-0.8 + 0.5 * ul, -0.6 + 0.3 * ul, 0.1 - 0.06 * ul)), c + Vector((0, 0, -0.02))     # over his shoulder at the mask
    if kind == "final": c = s.lerp(m, 0.42) + Vector((0, 0, -0.05)); return c + Vector((0.35 - 1.3 * ul, -2.55 + 0.6 * ul, -0.05)), c     # two-shot from his side, arcing in
    return loc, look


cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
cam = K.camera(cam_shots, END, override=override, shakes=((HIT1, 0.012, 3), (HIT2, 0.018, 3), (HIT3, 0.02, 4), (D1[0] + FLY, 0.02, 3),
                                                        (D2[0] + FLY, 0.02, 3), (D2[3] + FLY, 0.02, 3), (HOOK, 0.03, 4), (FHIT, 0.07, 7),
                                                        (MLAND, 0.01, 3), (D3[0] + FLY, 0.015, 3)))
SHOTS_T = [(s[0], s[1], s[3]) for s in SHOTS]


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
    d = min(near(HT[b], H.track["Spine2"], HIT3 - 2, HIT3 + 3) for b in ("hand_l", "hand_r"))
    print(f"  contact claw @{HIT3}: {d:.2f} m"); bad += [f"claw misses ({d:.2f} m)"] if d > 0.35 else []
    for nm, t in (("jab", HIT1), ("cross", HIT2), ("claw", HIT3), ("d1", D1[0] + FLY), ("d2", D2[0] + FLY), ("hook0", HOOK0), ("hook", HOOK), ("fhit", FHIT), ("det", DET)):
        print(f"  gap {nm} @{t}: {HXf(t) - SXf(t):.2f}")
    print("  P_REST", P_REST, "P_FACE", P_FACE, "host feet at DET", HT["foot_l"][DET], "head", HH[DET + 10])
    print('  mask facing z:', ' '.join(f'{MFRONT[f].z:.2f}' for f in range(0, FHIT, 30)))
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
    for nm, tr in (("Sukuna", H.track["Hips"]), ("host", HT["pelvis"]), ("mask", MP)):
        for t in range(1 if nm != "mask" else DET + 1, END + 1):
            d = (tr[t] - tr[t - 1]).length
            if d > 0.3: bad.append(f"{nm} jumps {d:.2f} m @{t}")
    # 4) feet on the floor
    for t in range(END + 1):
        z = min(H.track["LeftFoot"][t].z, H.track["RightFoot"][t].z)
        if z < -0.04 or z > 0.25: bad.append(f"Sukuna foot height {z:.2f} @{t}")
        if t < FHIT:
            z = min(HT["foot_l"][t].z, HT["foot_r"][t].z)
            if z < -0.04 or z > 0.3: bad.append(f"host foot height {z:.2f} @{t}")
    # 5) nobody inside anybody, never crossed over
    for t in range(END + 1):
        if t < FHIT + 40:
            for a in ("Spine2", "Hips", "Head"):
                for b in ("spine_03", "pelvis", "Head"):
                    if (H.track[a][t] - HT[b][t]).length < 0.3: bad.append(f"Sukuna {a} inside host {b} @{t}")
            if HXf(t) < SXf(t) + 0.45: bad.append(f"too close / crossed @{t}")
        if t > MLAND and (MP[t] - H.track["Hips"][t]).length < 0.35: bad.append(f"mask inside Sukuna @{t}")
        if t > MLAND and min((MP[t] - HT[k][t]).length for k in ("foot_l", "foot_r", "hand_l", "hand_r", "pelvis")) < 0.4: bad.append(f"mask touching the body @{t}")
        if t > MLAND and min((MP[t] - H.track[k][t]).length for k in ("LeftFoot", "RightFoot")) < 0.3: bad.append(f"mask under Sukuna's feet @{t}")
    # 6) faces framed, camera never inside anybody
    for t in range(END + 1):
        i = max(k for k, s in enumerate(SHOTS_T) if s[0] <= t); subj = SHOTS_T[i][2]
        S.frame_set(t); bpy.context.view_layer.update()
        for ch in subj:
            p = HEADS[ch](t) + Vector((0, 0, 0.06 if ch != "M" else 0))
            c = world_to_camera_view(S, cam, p)
            if not (0.06 < c.x < 0.94 and 0.08 < c.y < 0.95 and c.z > 0.3): bad.append(f"shot {i} ({SHOTS_T[i][1]}): {ch} out of frame @{t} ({c.x:.2f},{c.y:.2f},{c.z:.2f})")
        cp = cam.matrix_world.translation
        if (cp - H.track["Hips"][t]).length < 0.5 or (cp - SH[t]).length < 0.3: bad.append(f"camera inside Sukuna @{t}")
        if min((cp - HT[k][t]).length for k in ("pelvis", "spine_03", "Head")) < 0.35: bad.append(f"camera inside the host @{t}")
        if cp.z < 0.08: bad.append(f"camera under the floor @{t}")
    # 7) no still stretches
    still = 0
    for t in range(1, END + 1):
        mv = max((H.track[b][t] - H.track[b][t - 1]).length for b in TRACK)
        mv = max(mv, max((HT[b][t] - HT[b][t - 1]).length for b in HT), (MP[t] - MP[t - 1]).length)
        S.frame_set(t); c1 = cam.matrix_world.translation.copy(); S.frame_set(t - 1); c0 = cam.matrix_world.translation.copy()
        mv = max(mv, (c1 - c0).length)
        still = still + 1 if mv < 0.01 else 0
        if still == 20: bad.append(f"nothing moves for 20 frames ending @{t}")
    print(f"CHECK {len(bad)} problems"); [print("  -", b) for b in bad[:300]]


K_SAMPLES = 16
if MODE == "check": check()
else:
    if MODE == "final":
        S.cycles.max_bounces = int(os.environ.get("S035_BOUNCES", 4)); S.cycles.glossy_bounces = 2; S.cycles.diffuse_bounces = 2
        S.cycles.transparent_max_bounces = 8; S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
        S.cycles.adaptive_threshold = 0.05; K_SAMPLES = int(os.environ.get("S035_SPP", 16))
        if os.environ.get("S035_MB") == "0": K.MOTION_BLUR = False
    if os.environ.get("S035_CUTS"):                                         # the frames either side of a camera cut, without motion blur
        K.MOTION_BLUR = False; args = args[:3] + [",".join(str(f) for s0 in SHOTS[1:] for f in (s0[0] - 1, s0[0]))]
        print("CUTS", args[3])
    K.render(MODE, OUT, "s035", END, args[3:], samples=K_SAMPLES, shots=None if os.environ.get("S035_CUTS") else [s[0] for s in SHOTS])

"""Gojo vs SCP-178 "3-D Specs" (vertical Short, ~32 s). SCP-178 is a pair of white cardboard 3-D glasses (blue and red lens).
Whoever wears them sees large bipedal entities all around. The fight is built on the article's rules:
  - you only see them through the glasses (here: Gojo's Six Eyes see them too, that is the fan-fight premise)
  - they are docile, silent and curious (one leans over his shoulder) until somebody interacts with one
  - then the cuts come, always three parallel claws, and they do not stop
Beats: he skips the glasses -> Six Eyes: four of them round him -> one leans over his shoulder, another leans into his face,
he pokes it -> every head turns -> claws from all sides stop on Infinity (and gouge the floor) -> he drops it to kick and punch
two of them -> Blue PULLS them all into one point -> Red PUSHES them into the wall, where they split into a red and a blue
picture and are gone -> the room is empty. Then the glasses slide over OUR view: the room is full, and they look at us.

The entities are posed by code (spine, two-bone IK limbs, three claws a hand), so every contact is exact. What they look like
beyond "large, bipedal, three claws" is our own design, the same one as in the SCP-178 episode.

  ~/blendervenv/bin/python gojo_vs_178.py -- check|preview|motion|final OUT MODELS [frames | a-b]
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
FACE_R = PI / 2
BLUE, RED = (0.12, 0.38, 1.0), (1.0, 0.07, 0.04)
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
rng = random.Random(178)
UP = Vector((0, 0, 1))

# ---------------------------------------------------------------- timing (30 fps)
LINE1 = 44                      # "3D glasses? I don't need those."
EYES = 122                      # Six Eyes: the pulse, and they are there
LEAN0, LEAN1 = 172, 206         # one leans over his shoulder
LINE2 = 212                     # "Personal space, big guy."
FACE0, FACE1 = 236, 262         # another one leans into his face
POKE = 286                      # he pokes it: contact
TURN = 298                      # every head turns, the claws open
CLAWS = [(336, 1), (366, 0), (380, 2), (394, 3), (406, 1), (416, 0), (425, 2), (433, 3), (441, 1), (449, 0)]   # (frame it lands on Infinity, who)
LINE3 = 456                     # "Three claws. Zero hits."
KICK, PUNCH = 520, 566          # he goes in
B_CH, B_GO, B_ON, B_END = 596, 622, 632, 668      # Blue: charge, thrown, open, everything is in
LINE4 = 598                     # "Blue pulls."
R_CH, LINE5, R_GO, R_HIT = 668, 672, 704, 712     # Red
WALL_T = R_HIT + 11             # they hit the wall
SPLIT0, SPLIT1 = WALL_T + 6, WALL_T + 34          # they come apart into a red and a blue picture
AFTER = 762
TURNH = 782                     # he looks over his shoulder: nothing
GL0, GL1 = 820, 840             # the glasses slide over our view
LINE6 = 860                     # "They're not looking at me anymore."
LUNGE = 926                     # one goes for the lens
END = 947
S.render.fps = 30; S.frame_start, S.frame_end = 0, END
GX = 0.0
INF_R = 0.66                    # how close anything gets while Infinity is up

# ---------------------------------------------------------------- Gojo
G = K.Hero(os.path.join(MODELS, "gojo", "gojo.fbx"), 1.9, "Gojo")
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot", "LeftArm", "RightArm"]
if "mixamorig:LeftHandMiddle2" in G.bname: TRACK += ["LeftHandMiddle2", "RightHandMiddle2"]
SEQ = M.Seq(A, G.src, base="Idle_Loop")
def play_hit(key, hit, **kw):
    nm, _, st = key.partition("@")
    SEQ.play(key, hit - round(M.contact(nm, st or None)), mirror=False, **kw); return SEQ.items[-1]
play_hit("mc_jab_l@anime", POKE, blend_in=8, blend_out=12)
play_hit("mc_roundhouse_r@anime", KICK, blend_in=9, blend_out=10)
play_hit("mc_lunge_punch@anime", PUNCH, blend_in=8, blend_out=14)
HB = SEQ.layers + [
    (L.clip(A["Walk_Loop"], 0, loop=True), lambda t: 1 - sm((t - WIN + 6) / 10)),
    (L.clip(A["Spell_Simple_Enter"], B_CH), lambda t: env(t, B_CH - 2, B_CH + 4, B_CH + 11, B_CH + 13)),
    (L.clip(A["Spell_Simple_Idle_Loop"], B_CH + 12, loop=True), lambda t: env(t, B_CH + 10, B_CH + 13, B_GO - 3, B_GO)),
    (L.clip(A["Spell_Simple_Shoot"], B_GO - 3), lambda t: env(t, B_GO - 3, B_GO, B_GO + 14, B_GO + 24)),
    (L.clip(A["Spell_Simple_Idle_Loop"], B_GO + 14, loop=True), lambda t: env(t, B_GO + 12, B_GO + 24, R_GO - 3, R_GO)),
    (L.clip(A["Spell_Simple_Shoot"], R_GO - 3), lambda t: env(t, R_GO - 3, R_GO, R_GO + 14, R_GO + 26)),
]
LOOKS = ((150, 172, 0, -0.35), (LEAN1 - 6, LEAN1 + 10, -0.35, 0.45), (FACE0 + 4, FACE1 - 6, 0.45, 0.0),
         (TURNH, TURNH + 16, 0.0, -0.9), (TURNH + 20, TURNH + 36, -0.9, -1.35))
def g_look(t):
    y = 0.0
    for a, b, y0, y1 in LOOKS:
        if t >= a: y = lerp(y0, y1, sm((t - a) / (b - a)))
    return y
WIN = 34                        # he walks in
def g_path(t):                  # the ground his moves cover is laid along +X; turning to look must not swing him round it
    off = Matrix.Rotation(FACE_R, 3, "Z") @ SEQ.carry(t); return GX - 1.35 * (1 - clamp(t / WIN)) + off.x, off.y, 0, FACE_R + g_look(t)
G.drive(HB, g_path, END, track=TRACK)
GT = G.track; GH = GT["Head"]
HANDK = "LeftHandMiddle2" if "LeftHandMiddle2" in GT else "LeftHand"
HAND = {t: GT[HANDK][t] + Vector((0.13, 0, 0.02)) for t in range(END + 1)}
CEN = lambda t: Vector((GT["Hips"][t].x, GT["Hips"][t].y, 1.0))
def shell(t, d):
    d = d.normalized(); return CEN(t) + Vector((d.x * INF_R, d.y * INF_R, d.z * 1.2))
# which limb lands each strike (measured, not typed)
LIMBS = ("LeftHand", "RightHand", "LeftFoot", "RightFoot")
def limb_at(h): return max(LIMBS, key=lambda k: GT[k][h].x)
P_POKE, P_KICK, P_PUNCH = (GT[limb_at(h)][h].copy() for h in (POKE, KICK, PUNCH))
print("strikes:", limb_at(POKE), [round(v, 2) for v in P_POKE], limb_at(KICK), [round(v, 2) for v in P_KICK], limb_at(PUNCH), [round(v, 2) for v in P_PUNCH])

# ---------------------------------------------------------------- the test chamber
cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
def boxo(nm, loc, sc, mat, rot=(0, 0, 0)):
    o = V.mesh_obj(nm, cube, mat, smooth=False); o.location = loc; o.scale = sc; o.rotation_euler = rot; return o
WALL_X, BACK_Y = 6.8, 2.9
def text(body, loc, size, mat, rot=(PI / 2, 0, 0)):
    cu = bpy.data.curves.new(body, "FONT"); cu.body = body; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    try: cu.font = bpy.data.fonts.load(K.FONT, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new(body, cu); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.data.materials.append(mat); return o
floor_m = K.pbr("Floor", (0.10, 0.108, 0.12), 0.32)
nt = floor_m.node_tree; b = nt.nodes["Principled BSDF"]                       # square tiles with dark joints
tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
br.inputs["Color1"].default_value = (0.105, 0.115, 0.13, 1); br.inputs["Color2"].default_value = (0.085, 0.094, 0.108, 1); br.inputs["Mortar"].default_value = (0.02, 0.022, 0.026, 1)
br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 0.8; br.inputs["Row Height"].default_value = 0.8; br.inputs["Mortar Size"].default_value = 0.008
nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
V.mesh_obj("Floor", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=16), floor_m, smooth=False)
wall_m = K.pbr("Wall", (0.10, 0.115, 0.14), 0.8); trim = K.pbr("Trim", (0.55, 0.33, 0.04), 0.6); dark = K.pbr("DarkM", (0.03, 0.033, 0.04), 0.6)
boxo("Back", (0, BACK_Y + 0.1, 2.0), (22, 0.2, 4.0), wall_m); boxo("RightWall", (WALL_X + 0.1, 0, 2.0), (0.2, 14, 4.0), wall_m)
boxo("LeftWall", (-6.6, 0, 2.0), (0.2, 14, 4.0), wall_m); boxo("Ceil", (0, 0, 4.05), (22, 14, 0.1), dark)
boxo("TrimB", (0, BACK_Y - 0.01, 1.05), (22, 0.03, 0.12), trim); boxo("TrimR", (WALL_X - 0.01, 0, 1.05), (0.03, 14, 0.12), trim)
for k in range(-4, 5): boxo(f"Seam{k}", (k * 1.6 + 0.5, BACK_Y - 0.005, 2.0), (0.02, 0.02, 4.0), dark)
boxo("Door", (-3.6, BACK_Y - 0.03, 1.1), (1.05, 0.08, 2.2), dark); boxo("DoorWin", (-3.6, BACK_Y - 0.08, 1.65), (0.4, 0.02, 0.3), V.emit_mat("Win", (0.35, 0.6, 1.0))[0])
boxo("SignB", (0.55, BACK_Y - 0.03, 2.62), (2.1, 0.03, 0.4), K.pbr("SignRed", (0.35, 0.015, 0.015), 0.5))
text("DO NOT INTERACT", (0.55, BACK_Y - 0.055, 2.62), 0.21, K.pbr("SignW", (0.85, 0.85, 0.85), 0.6))
text("TEST CHAMBER 14", (-1.75, BACK_Y - 0.03, 3.2), 0.2, K.pbr("Paint", (0.5, 0.52, 0.55), 0.7))
TABLE = Vector((0.55, -1.35, 0.8))
steel = K.pbr("Steel", (0.42, 0.45, 0.5), 0.3); steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.7
boxo("TableTop", TABLE - Vector((0, 0, 0.025)), (0.8, 0.5, 0.05), steel)
for sx in (-1, 1):
    for sy in (-1, 1): boxo(f"Leg{sx}{sy}", (TABLE.x + sx * 0.35, TABLE.y + sy * 0.2, 0.38), (0.04, 0.04, 0.76), steel)
tube_m, tube_s = V.emit_mat("Tube", (0.85, 0.92, 1.0)); tube_s.default_value = 5
for x in (-3.2, 0.3, 3.6): boxo(f"Tube{x}", (x, 0.7, 3.97), (1.3, 0.22, 0.05), tube_m)
wd = bpy.data.worlds.new("W"); S.world = wd; wd.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.014, 0.02, 1)
for nm, loc, rot, e, c, size in (("Key", (-2.6, -4.2, 3.7), (50, 0, -32), 330, (0.82, 0.9, 1.0), 2.5), ("Top", (0.8, 0.3, 3.85), (0, 0, 0), 230, (0.88, 0.94, 1.0), 4),
                                 ("Fill", (3.8, -4.4, 2.0), (72, 0, 42), 120, (0.85, 0.88, 1.0), 4), ("Rim", (-0.5, 2.6, 3.4), (-58, 0, 180), 260, (0.55, 0.7, 1.0), 6)):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c
    o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(v) for v in rot]
    K.LIGHTS.append((ld, ld.energy))
def lights(t):                                          # darker while they are here, a dip on the pulse
    f = 1 - 0.35 * env(t, EYES, EYES + 6, SPLIT1, SPLIT1 + 20) - 0.4 * env(t, EYES - 6, EYES - 1, EYES, EYES + 5)
    f -= 0.45 * env(t, TURN - 2, TURN, TURN + 5, TURN + 12) + 0.4 * env(t, R_GO - 24, R_GO - 6, R_HIT, R_HIT + 8) + 0.4 * env(t, GL0, GL1, END + 5, END + 6)
    return max(0.15, f)
K.key_lights(lights, END, tube_s, 5)


# ---------------------------------------------------------------- the glasses: white cardboard, blue lens left, red lens right
card = K.pbr("Card", (0.8, 0.77, 0.68), 0.8)
def lens_mat(nm, c):
    m = K.pbr(nm, c, 0.15); i = m.node_tree.nodes["Principled BSDF"].inputs
    i["Emission Color"].default_value = (*c, 1); i["Emission Strength"].default_value = 0.35; return m
LB, LR = lens_mat("LensB", (0.02, 0.1, 0.9)), lens_mat("LensR", (0.9, 0.02, 0.02))
def glasses(w, name):
    e = bpy.data.objects.new(name, None); S.collection.objects.link(e); h = w * 0.36; bar = w * 0.07
    def p(nm, x, z, sx, sz, mat, sy=0.004, y=0.0):
        o = boxo(name + nm, (x, y, z), (sx, sy, sz), mat); o.parent = e
    p("T", 0, h / 2, w, bar, card); p("B", 0, -h / 2, w, bar, card); p("L", -w / 2 + bar / 2, 0, bar, h, card); p("R", w / 2 - bar / 2, 0, bar, h, card); p("M", 0, 0, w * 0.12, h, card)
    for sx, m in ((1, LB), (-1, LR)): p(f"Len{sx}", sx * w * 0.245, 0, w * 0.39, h - bar, m, 0.002)      # the wearer looks along -Y: his left is +X
    for sx in (-1, 1): p(f"Arm{sx}", sx * w / 2, h * 0.15, 0.004, bar * 1.6, card, w * 0.85, w * 0.42)
    return e
TOP0, LEGS0 = bpy.data.objects["TableTop"], [bpy.data.objects[f"Leg{a}{b}"] for a in (-1, 1) for b in (-1, 1)]
GLS = glasses(0.24, "Specs"); GLS.location = TABLE + Vector((0.02, -0.06, 0.05)); GLS.rotation_euler = (-0.25, 0, -0.18)


# ---------------------------------------------------------------- the entities
FRINGE = []
def fringe_mat(name, rgb, rough=0.55):
    """pale skin whose left-facing edges glow red and right-facing edges blue (in the camera's view): the 3-D fringe, no extra geometry"""
    m = K.pbr(name, rgb, rough); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Specular IOR Level"].default_value = 0.25
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7; nz.inputs["Detail"].default_value = 6
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["A"].default_value = (*[c * 0.55 for c in rgb], 1); mx.inputs["B"].default_value = (*rgb, 1)
    nt.links.new(nz.outputs["Fac"], mx.inputs["Factor"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    ge = nt.nodes.new("ShaderNodeNewGeometry"); vt = nt.nodes.new("ShaderNodeVectorMath"); vt.operation = "DOT_PRODUCT"; FRINGE.append(vt.inputs[1])
    nt.links.new(ge.outputs["Normal"], vt.inputs[0])                    # inputs[1] = the camera's right, keyed per frame below
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1; nt.links.new(vt.outputs["Value"], mr.inputs["Value"])
    r = nt.nodes.new("ShaderNodeValToRGB"); cr = r.color_ramp; cr.elements[0].position = 0.0; cr.elements[0].color = (1.0, 0.03, 0.02, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (0.02, 0.16, 1.0, 1)
    for ps in (0.24, 0.76): el = cr.elements.new(ps); el.color = (0, 0, 0, 1)
    nt.links.new(mr.outputs[0], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.6
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .35; bp.inputs["Distance"].default_value = .02; n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 26; n2.inputs["Detail"].default_value = 8
    nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m
SKIN = fringe_mat("EntSkin", (0.115, 0.125, 0.15)); CLAWM = fringe_mat("EntClaw", (0.75, 0.72, 0.62), 0.3)
EYEM = K.pbr("EntEye", (0.002, 0.002, 0.003), 0.05); RIBM = K.pbr("EntRib", (0.03, 0.03, 0.04), 0.8)
def ghost_mat(nm, c):                                   # additive colour, nothing at strength 0; back faces add nothing
    m, nt, out = V.nodes_mat(nm); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*c, 1)
    ge = nt.nodes.new("ShaderNodeNewGeometry"); k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; nt.links.new(ge.outputs["Backfacing"], inv.inputs[1])
    nt.links.new(inv.outputs[0], k.inputs[0]); nt.links.new(k.outputs[0], em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs["Surface"])
    return m, k.inputs[1]
GR, GR_S = ghost_mat("GhostR", (1.0, 0.05, 0.03)); GB, GB_S = ghost_mat("GhostB", (0.04, 0.2, 1.0))
S.cycles.transparent_max_bounces = 32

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
MESH = {"belly": cone_mesh("belly", .125, .19, SKIN), "chest": cone_mesh("chest", .19, .22, SKIN), "hump": ball_mesh("hump", .235, SKIN), "hipb": ball_mesh("hipb", .15, SKIN),
        "neck": cone_mesh("neck", .10, .07, SKIN), "head": ball_mesh("head", .17, SKIN), "jaw": ball_mesh("jaw", .12, SKIN), "eye": ball_mesh("eye", .036, EYEM),
        "rib": cone_mesh("rib", .012, .012, RIBM, 8), "th": cone_mesh("th", .115, .075, SKIN), "sh": cone_mesh("sh", .078, .046, SKIN), "ft": cone_mesh("ft", .065, .035, SKIN),
        "kn": ball_mesh("kn", .077, SKIN), "an": ball_mesh("an", .055, SKIN), "ua": cone_mesh("ua", .085, .058, SKIN), "fa": cone_mesh("fa", .06, .045, SKIN),
        "el": ball_mesh("el", .061, SKIN), "hand": ball_mesh("hand", .07, SKIN), "claw": cone_mesh("claw", .028, .002, CLAWM, 12)}
PARTS = ["belly", "chest", "hump", "hipb", "neck", "head", "jaw", "eye0", "eye1", "rib0", "rib1", "rib2", "rib3"] + \
        [f"{p}{i}" for i in (0, 1) for p in ("th", "kn", "sh", "an", "ft", "ua", "el", "fa", "hand")] + [f"claw{i}{k}" for i in (0, 1) for k in range(3)]
def mesh_of(p): return MESH[p.rstrip("0123")]
def seg_m(a, b, w=1.0):
    d = b - a; ln = max(d.length, 1e-4); return a, d.to_track_quat("Z", "Y"), Vector((w, w, ln))
def ik(s, t, la, lb, pole):
    dv = t - s; d = clamp(dv.length, abs(la - lb) + 1e-3, (la + lb) * .995); dv = dv.normalized()
    al = (la * la - lb * lb + d * d) / (2 * d); hh = math.sqrt(max(la * la - al * al, 0)); p = pole - dv * pole.dot(dv)
    p = p.normalized() if p.length > 1e-4 else Vector((0, 1, 0))
    return s + dv * al + p * hh, s + dv * d

def pose_ent(root, yaw, t, H=2.7, bend=.18, neck=None, neck_w=1.0, look=None, tilt=0.0, hands=(None, None), claw=(None, None), feet=None, lie=0.0, spread=.28, shrink=1.0, side=0.0, seed=0.0):
    """Every part's (location, rotation, scale) for one frame. root: on the floor. yaw 0 looks along -Y. bend: forward lean of the spine (rad,
    - = knocked back). neck: a world point the head is stretched to. hands: world points. lie: 0..1 tips the whole body back."""
    f = Vector((math.sin(yaw), -math.cos(yaw), 0)); s = Vector((math.cos(yaw), math.sin(yaw), 0)); U = UP.copy()
    if lie: q = Quaternion(s, lie * PI / 2 * -1); U = q @ UP; f = q @ f
    at = lambda o0, x, z, y: o0 + s * x + U * z + f * y
    bn = bend + math.sin(t * .055 + seed) * .015
    hip = at(root, side, H * .43 - max(0, abs(bn) - .4) * .12, -math.sin(bn) * .25)
    mid = at(hip, 0, math.cos(bn * .6) * H * .15, math.sin(bn * .6) * H * .15); chest = at(mid, 0, math.cos(bn) * H * .18, math.sin(bn) * H * .18)
    nd = U * math.cos(bn + .5) + f * math.sin(bn + .5)
    hd = chest + nd * .36
    if neck is not None:
        d = neck - chest; hd = hd.lerp(chest + d.normalized() * min(d.length, .62), neck_w)
    P = {"belly": seg_m(hip, mid), "chest": seg_m(mid, chest), "hump": (chest, s.cross(U).to_track_quat("-Y", "Z"), Vector((1.15, .9, .8))), "hipb": (hip, Quaternion(), Vector((1.1, 1, .85))), "neck": seg_m(chest, hd)}
    lk = (look - hd) if look is not None else (f * 2 - U * .2)
    hq = lk.normalized().to_track_quat("-Y", "Z") @ Quaternion((0, 1, 0), tilt)
    hp = lambda x, z, y: hd + hq @ Vector((x, -y, z))
    P["head"] = (hd, hq, Vector((.74, .95, 1.32))); P["jaw"] = (hp(0, -.15, .035), hq, Vector((.66, .95, 1.15)))
    for i, sx in ((0, -1), (1, 1)): P[f"eye{i}"] = (hp(sx * .058, .035, .128), hq @ Quaternion((0, 1, 0), sx * -.28), Vector((.85, .7, 1.5)))
    for i in range(4):
        c = mid.lerp(chest, .12 + i * .22); n = (f * math.cos(bn) - U * math.sin(bn)) * (.197 + i * .006); P[f"rib{i}"] = seg_m(c + n - s * .085, c + n + s * .085)
    for i, sx in ((0, -1), (1, 1)):
        ft = feet[i] if feet else at(root, side * .0 + sx * .22, .05, .08 if i else -.08); h0 = at(hip, sx * .12, 0, 0)
        kn, an = ik(h0, ft, H * .235, H * .235, f + U * .1)
        P[f"th{i}"] = seg_m(h0, kn); P[f"kn{i}"] = (kn, Quaternion(), Vector((1, 1, 1))); P[f"sh{i}"] = seg_m(kn, an); P[f"an{i}"] = (an, Quaternion(), Vector((1, 1, 1)))
        toe = an + f * .27 + s * sx * .03 - U * (.02 if not lie else -.1); P[f"ft{i}"] = seg_m(an, toe)
        sh = at(chest, sx * .25, -.03, 0); T = hands[i] if hands[i] is not None else at(root, sx * .46 + side, H * .31, .22 + .04 * math.sin(t * .045 + i * 2 + seed))
        el, ha = ik(sh, T, H * .26, H * .26, s * sx - f * .5 - U * .2)
        P[f"ua{i}"] = seg_m(sh, el); P[f"el{i}"] = (el, Quaternion(), Vector((1, 1, 1))); P[f"fa{i}"] = seg_m(el, ha); P[f"hand{i}"] = (ha, Quaternion(), Vector((1, 1, 1)))
        dr = claw[i].normalized() if claw[i] is not None else ((ha - el).normalized() * .5 - U * .5).normalized()
        ax = s - dr * s.dot(dr)
        if ax.length < .1: ax = f - dr * f.dot(dr)
        ax.normalize()
        for k in range(3):
            d = (dr + ax * ((k - 1) * (spread + .04 * math.sin(t * .07 + k)))).normalized(); a = ha + ax * ((k - 1) * .042); P[f"claw{i}{k}"] = seg_m(a, a + d * (.24, .3, .22)[k])
    if shrink != 1.0:
        c = hip.lerp(chest, .5); P = {k: (c + (l - c) * shrink, q, sc * shrink) for k, (l, q, sc) in P.items()}
    P["_"] = {"head": hd, "chest": chest, "hip": hip, "h0": P["hand0"][0], "h1": P["hand1"][0]}
    return P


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


# ---------------------------------------------------------------- what the four do (0 the shoulder one, 1 the one he pokes, 2 back left, 3 far right)
HOME = [Vector((-0.8, 1.5, 0)), Vector((1.75, 0.35, 0)), Vector((-1.75, 0.35, 0)), Vector((0.75, 1.75, 0))]
STAGE = [Vector((-0.85, 1.35, 0)), Vector((1.75, 0.1, 0)), Vector((-1.75, 0.0, 0)), Vector((0.95, 1.55, 0))]          # where they fight from
BPOINT = Vector((3.65, 0.45, 1.75))                      # where Blue opens
yaw_to = lambda a, b: math.atan2(b.x - a.x, -(b.y - a.y))
def key_lerp(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b: k = sm((t - a) / max(1, b - a)); return x.lerp(y, k) if isinstance(x, Vector) else lerp(x, y, k)
    return keys[-1][1]
KB = Vector((P_KICK.x + 0.12, P_KICK.y + 0.1, 0)); PB = Vector((P_PUNCH.x + 0.24, P_PUNCH.y + 0.02, 0))
ROOTS = [
    [(0, HOME[0]), (LEAN0 - 14, HOME[0]), (LEAN0 + 12, Vector((-0.95, 0.95, 0))), (TURN + 4, Vector((-0.95, 0.95, 0))), (TURN + 24, STAGE[0]), (B_ON, STAGE[0])],
    [(0, HOME[1]), (FACE0 - 14, HOME[1]), (FACE0 + 8, Vector((1.62, 0.12, 0))), (POKE, Vector((1.62, 0.12, 0))), (POKE + 9, Vector((1.95, 0.15, 0))), (TURN + 14, Vector((1.95, 0.15, 0))), (TURN + 30, STAGE[1]),
     (KICK - 34, STAGE[1]), (KICK - 8, KB), (KICK, KB), (KICK + 12, KB + Vector((1.35, -0.2, 0))), (KICK + 30, KB + Vector((1.75, -0.3, 0))), (B_ON, KB + Vector((1.75, -0.3, 0)))],
    [(0, HOME[2]), (TURN + 4, HOME[2]), (TURN + 26, STAGE[2]), (B_ON, STAGE[2])],
    [(0, HOME[3]), (TURN + 6, HOME[3]), (TURN + 26, STAGE[3]), (KICK + 4, STAGE[3]), (KICK + 26, Vector((PB.x + 0.7, 0.75, 0))), (PUNCH - 6, PB), (PUNCH, PB), (PUNCH + 10, PB + Vector((0.75, 0.75, 0))), (B_ON, PB + Vector((0.85, 0.95, 0)))],
]
root_at = lambda i, t: key_lerp(ROOTS[i], t)
SIGHT = lambda t: GH[min(t, END)] + Vector((0, 0, 0.05))
# claw swipes: a hand comes from behind / above, meets Infinity at the hit frame, slides along the shell, falls away
SWIPES = {i: [] for i in range(4)}
HITS = []
for n, (h, w) in enumerate(CLAWS):
    r = root_at(w, h); d = (Vector((r.x, r.y, 0)) - Vector((CEN(h).x, CEN(h).y, 0))).normalized(); hand = n % 2
    hi = (0.42, 0.1, 0.55, -0.1, 0.3)[n % 5]; SWIPES[w].append((h, hand, d + UP * hi, n)); HITS.append((h, w, (d + UP * hi).normalized()))
HITS_AT = {h for h, _, _ in HITS}
def swipe_hand(i, t, base, hand):
    """(hand point, claw direction, weight) if entity i swings `hand` now"""
    for h, hd, d, n in SWIPES[i]:
        if hd != hand or not (h - 13 <= t <= h + 16): continue
        r = root_at(i, t); out = Vector((r.x, r.y, 0)) - Vector((CEN(t).x, CEN(t).y, 0)); out.normalize(); sd = Vector((-out.y, out.x, 0)) * (1 if hand else -1)
        touch = shell(h, d) + d.normalized() * 0.30                    # the claws are 0.3 long: tips on the shell
        wind = r + out * -0.05 + sd * 0.7 + UP * 2.55; end = shell(h, d - UP * 0.55 - sd * 0.5) + (d - UP * .55 - sd * .5).normalized() * 0.36
        if t <= h - 5: p = base.lerp(wind, sm((t - h + 13) / 8)); w = sm((t - h + 13) / 8)
        elif t <= h: k = (t - h + 5) / 5; p = wind.lerp(touch, k * k * (2 - k)); w = 1
        elif t <= h + 3: p = touch; w = 1                              # stopped dead for three frames
        else: k = sm((t - h - 3) / 13); p = touch.lerp(end, min(1, k * 1.6)).lerp(base, sm((t - h - 7) / 9)); w = 1 - sm((t - h - 8) / 8)
        return p, (CEN(t) + UP * .3 - p).normalized(), w
    return None

def stepping(i, t):
    """planted feet that step when the body moves: a foot sticks to a stride grid along the path and swings in between"""
    def spot(foot, tt):
        r = root_at(i, tt); y = yaw_i(i, tt); s = Vector((math.cos(y), math.sin(y), 0)); f = Vector((math.sin(y), -math.cos(y), 0)); return r + s * ((1 if foot else -1) * .24) + f * (.1 if foot else -.1)
    out = []
    for foot in (0, 1):
        per = 16; ph = (t + foot * 8) % per; t0 = t - ph; a, b = spot(foot, max(0, t0)), spot(foot, max(0, t0 + per))
        mv = min(1, (b - a).length / 0.08); k = sm(ph / 8); out.append(a.lerp(b, k) + UP * (.05 + .11 * mv * math.sin(PI * min(1, ph / 8))))
    return out
YAWC = {}
def yaw_i(i, t):
    if (i, t) not in YAWC: YAWC[(i, t)] = yaw_to(root_at(i, t), GT["Hips"][min(max(t, 0), END)])
    return YAWC[(i, t)]

RHAND_AT = {0: Vector((-0.55, 0.5, 1.15))}
def y_near(a, ref): return a + 2 * PI * round((ref - a) / (2 * PI))
def behave(i, t):
    """entity i at frame t -> pose dict (or None when it isn't there)"""
    if t < EYES - 2 or t > SPLIT1: return None
    r = root_at(i, t); y = yaw_i(i, t); f = Vector((math.sin(y), -math.cos(y), 0)); s = Vector((math.cos(y), math.sin(y), 0)); g = SIGHT(t)
    kw = dict(H=(2.75, 2.7, 2.85, 2.6)[i], seed=i * 1.7, look=g, tilt=.28 * math.sin(t * .05 + i * 1.3), bend=.2 + .1 * (i == 2)); a = env(t, TURN + 6, TURN + 26, B_ON, B_ON + 4)
    ang = env(t, TURN, TURN + 4)                         # after the poke: heads snap level, claws open
    kw["tilt"] *= 1 - ang; kw["spread"] = .28 + .22 * ang; kw["bend"] += .22 * a
    hands = [r + s * sx * .5 + f * .25 + UP * (kw["H"] * .31) for sx in (-1, 1)]
    hands = [h.lerp(r + s * sx * .62 + f * .42 + UP * (1.45 + .06 * math.sin(t * .2 + i + sx)), a) for h, sx in zip(hands, (-1, 1))]
    claws = [None, None]
    if i == 0:                                           # leans over his shoulder
        k = env(t, LEAN0, LEAN1, TURN - 2, TURN + 14)
        if k > 0:
            kw["bend"] = lerp(kw["bend"], 1.0, k); kw["neck"] = CEN(t) + Vector((-0.38, 0.56, 1.02 + .02 * math.sin(t * .11))); kw["neck_w"] = k
            kw["look"] = g + Vector((.1, 0, 0)); hands[1] = hands[1].lerp(CEN(t) + Vector((-0.72, 0.18, .02)), k * .8)
    if i == 1:                                           # leans into his face, gets poked
        k = env(t, FACE0, FACE1, POKE, POKE + 12)
        if k > 0: kw["bend"] = lerp(kw["bend"], .95, k); kw["neck"] = Vector((P_POKE.x + .19, P_POKE.y, P_POKE.z + .03)); kw["neck_w"] = k
        z = env(t, POKE, POKE + 9, POKE + 12, POKE + 26); kw["bend"] -= .6 * z; kw["look"] = g.lerp(g + UP * 3, z * .7)
        z = env(t, KICK - 1, KICK + 6, KICK + 16, KICK + 40); kw["bend"] = lerp(kw["bend"], -.55, z)
        if t >= KICK - 2: hands = [h.lerp(r + s * sx * .9 + f * .55 + UP * 1.9, z) for h, sx in zip(hands, (-1, 1))]
        kw["side"] = .14 * z
    if i == 3:
        z = env(t, PUNCH, PUNCH + 2, PUNCH + 14, PUNCH + 34); kw["bend"] = lerp(kw["bend"], .95, z)
        hands = [h.lerp(r + s * sx * .45 + f * .95 + UP * 1.25, z) for h, sx in zip(hands, (-1, 1))]
    for hd in (0, 1):
        sw = swipe_hand(i, t, hands[hd], hd)
        if sw: hands[hd] = hands[hd].lerp(sw[0], 1.0 if sw[2] >= 1 else sw[2]); claws[hd] = sw[1]; kw["bend"] = lerp(kw["bend"], .62, sw[2])
    feet = stepping(i, t); shrink = 1.0
    if t >= B_ON:                                        # Blue pulls: off their feet and into the point
        k = clamp((t - B_ON - (0, 5, 0, 3)[i]) / (B_END + 8 - B_ON)); kk = k ** 2.2; ang2 = i * PI / 2 + kk * 5.5
        orbit = Vector((math.cos(ang2) * .62, math.sin(ang2) * .3, math.sin(ang2 + .8) * .55)) * (1 - .35 * kk)
        body = BPOINT + orbit if t < R_HIT else None
        if t >= R_HIT:                                   # Red pushes: straight into the end wall
            u = clamp((t - R_HIT) / (WALL_T - R_HIT)); tgt = Vector((WALL_X - .42, (-.9, .15, 1.0, 1.9)[i], (1.5, 2.3, 1.3, 2.0)[i])); p0 = BPOINT + Vector((math.cos(i * PI / 2 + 5.5) * .4, math.sin(i * PI / 2 + 5.5) * .2, math.sin(i * PI / 2 + 6.3) * .36))
            body = p0.lerp(tgt, u); drop = clamp((t - WALL_T - 3) / 24); body = body - UP * (.55 * drop * drop)
        lift = sm(k * 2.2); c0 = r + UP * 1.55; lp = sm(k) if t < R_HIT else 1.0; body = c0.lerp(body, lp) + (Vector((0, 1.25, .35)) * math.sin(PI * lp) if i in (0, 2) and t < R_HIT else Vector((0, 0, 0))); r2 = body - UP * 1.55
        dvec = (BPOINT - body); back = lerp(kw["bend"], .75, lift); y2 = lerp(y, y_near(-PI / 2, y), lift)
        if t >= R_HIT: y2 = -PI / 2; back = lerp(.75, -.15, sm((t - R_HIT) / 8))
        kw["bend"] = back; ff = Vector((math.sin(y2), -math.cos(y2), 0)); ss = Vector((math.cos(y2), math.sin(y2), 0))
        trail = (-dvec.normalized() if dvec.length > .05 else -UP) if t < R_HIT else Vector((-1, 0, -.35)) * (1 - drop) + Vector((-.2, 0, -1)) * drop
        feet = [fo.lerp(r2 + ss * sx * .3 + UP * (.75 if t < R_HIT else .5) + trail * (.55 + .15 * math.sin(t * .4 + sx + i)), lift) for fo, sx in zip(feet, (-1, 1))]
        arms = [r2 + UP * 1.7 + ss * sx * .65 + trail * .7 + UP * .2 * math.sin(t * .5 + sx * 2 + i) for sx in (-1, 1)]
        hands = [h.lerp(q, lift) for h, q in zip(hands, arms)]; claws = [None, None]; kw["look"] = g if t < R_HIT else r2 + Vector((-3, 0, 1.5)); r = r2; y = y2
        shrink = 1 - .3 * env(t, B_ON + 8, B_END, R_HIT, R_HIT + 5)
    return pose_ent(r, y, t, hands=hands, claw=claws, feet=feet, shrink=shrink, **kw)

# ---------------------------------------------------------------- the crowd seen through the glasses at the end (they look at us)
GEX = GT["Hips"][END].x; GEY = GT["Hips"][END].y; print("Gojo ends at", round(GEX, 2), round(GEY, 2))
ENDCAM = Vector((GEX + .5, GEY - 3.1, 1.6))
CROWD = [(GEX + a, b, h) for a, b, h in ((-.75, 1.0, 2.8), (1.3, 1.2, 2.7), (.55, 1.75, 2.95), (-1.5, 2.0, 2.75), (2.1, 1.9, 2.85), (-.35, 2.35, 2.6), (2.9, 1.2, 2.7), (1.35, 2.4, 2.6))]
SNAP = LINE6 + 12
def crowd(j, t):
    x, y, H = CROWD[j]; r = Vector((x, y, 0)); lens = ENDCAM; g = SIGHT(t); y0 = yaw_to(r, lens)
    k = sm((t - SNAP - j) / 5); look = g.lerp(lens, k)       # first they look at him, then one after the other at us
    f = Vector((math.sin(y0), -math.cos(y0), 0)); s = Vector((math.cos(y0), math.sin(y0), 0)); adv = .55 * clamp((t - GL0) / (END - GL0))
    kw = dict(H=H, bend=.22 + .1 * k, look=look, tilt=.25 * math.sin(t * .05 + j * 2) * (1 - k) + (.3 if j % 2 else -.3) * k, seed=j * 2.1); hands = (None, None); claws = (None, None)
    if j == 1 and t >= LUNGE - 26:                          # the lunge
        u = sm((t - LUNGE + 26) / 26); r = r.lerp(Vector((GEX + 1.0, GEY - 1.35, 0)), u); hands = (None, (r + s * .5 + UP * 2.2).lerp(lens + Vector((-.05, .42, .1)), sm((t - LUNGE + 13) / 14))); claws = (None, (lens - hands[1]) + UP * .01); kw["bend"] = lerp(.32, .85, u)
        kw["neck"] = r + f * 1.0 + UP * 1.9; kw["neck_w"] = u
    else: r = r + f * adv * (0 if j == 1 else 1) + s * .16 * math.sin(t * .1 + j * 1.9) * (1 if j != 1 else max(0, 1 - (t - GL0) / 60))
    return pose_ent(r, y0, t, hands=hands, claw=claws, **kw)

TR = {}                                                   # key points of every entity, for the cameras and the checks
class Ent:
    def __init__(self, tag, f0, f1, fn, ghosts):
        self.f0, self.f1 = f0, f1; poses = [fn(t) for t in range(f0, f1 + 1)]; TR[tag] = {t: p["_"] for t, p in zip(range(f0, f1 + 1), poses)}
        self.objs, self.gh = [], []
        for p in PARTS:
            o = bpy.data.objects.new(f"{tag}_{p}", mesh_of(p)); S.collection.objects.link(o); o.rotation_mode = "QUATERNION"; qs = []; lq = None
            for d in poses:
                q = d[p][1].copy()
                if lq and q.dot(lq) < 0: q.negate()
                qs.append(q); lq = q
            set_keys(o, {("location", 3): [d[p][0] for d in poses], ("rotation_quaternion", 4): qs, ("scale", 3): [d[p][2] for d in poses]}, f0); self.objs.append(o)
            if ghosts and not p.startswith(("rib", "eye")):
                for g, m in ((ghosts[0], GR), (ghosts[1], GB)):
                    c = o.copy(); c.animation_data_clear(); c.animation_data_create(); c.animation_data.action = o.animation_data.action; c.animation_data.action_slot = o.animation_data.action_slot
                    S.collection.objects.link(c); c.parent = g; c.material_slots[0].link = "OBJECT"; c.material_slots[0].material = m; self.gh.append(c)
GE = []
for nm in ("GhostRed", "GhostBlue"): e = bpy.data.objects.new(nm, None); S.collection.objects.link(e); GE.append(e)
ENTS = [Ent(f"E{i}", EYES - 2, SPLIT1, lambda t, i=i: behave(i, t), GE) for i in range(4)]
CRW = [Ent(f"C{j}", GL0 - 2, END, lambda t, j=j: crowd(j, t), None) for j in range(len(CROWD))]
SOLID0 = EYES + 9
for e in ENTS:
    v = {t: SOLID0 <= t < SPLIT0 for t in range(END + 1)}; act = {t: (EYES <= t < SOLID0 + 5) or (SPLIT0 - 3 <= t < SPLIT1) for t in range(END + 1)}
    for o in e.objs:                                      # hide keys live on the shared action: split them off so the ghosts keep their own
        o.animation_data.action = o.animation_data.action.copy(); vis_keys(o, v)
    for o in e.gh: o.animation_data.action = o.animation_data.action.copy(); vis_keys(o, act)
LENS_ON = GL1 - 5                                         # the frame the lenses cover the view
for e in CRW:
    for o in e.objs: vis_keys(o, {t: t >= LENS_ON for t in range(END + 1)})
for t in range(END + 1):                                  # two flat pictures slide together into one body; at the end they slide apart
    a = 1 - sm((t - EYES) / 9); z = sm((t - SPLIT0) / (SPLIT1 - SPLIT0)); off = .75 * a + 1.5 * z * z
    GE[0].location = (-off, 0, 0); GE[1].location = (off, 0, 0)
    st = .8 * env(t, EYES, EYES + 4, SOLID0, SOLID0 + 5) + 1.0 * env(t, SPLIT0 - 3, SPLIT0, SPLIT0 + 10, SPLIT1 - 1)
    for o in GE: o.keyframe_insert("location", frame=t)
    for sck in (GR_S, GB_S): sck.default_value = st; sck.keyframe_insert("default_value", frame=t)

# ---------------------------------------------------------------- claw hits: three glowing lines on Infinity, ripples, gouges in the floor and the wall
def streak(nm, pts, w, mat):
    cu = bpy.data.curves.new(nm, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = w; cu.bevel_resolution = 1; sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, (p, q) in enumerate(zip(sp.points, pts)): p.co = (*q, 1); p.radius = math.sin(PI * (i + .5) / len(pts)) + .05
    o = bpy.data.objects.new(nm, cu); S.collection.objects.link(o); cu.materials.append(mat); return o
def flash_vis(o, a, b): vis_keys(o, {0: False, a: True, b: False})
RIP = []
for n, (h, w, d) in enumerate(HITS):
    m, st = V.emit_mat(f"Cut{n}", (0.75, 0.88, 1.0)); s = Vector((-d.y, d.x, 0)).normalized(); up = d.cross(s) * -1; up = up if up.z > 0 else -up; sl = 1 if n % 2 else -1
    for k in range(3):
        pts = [shell(h, d + (up * (.5 * v) + s * (sl * .5 * v + (k - 1) * .17))) for v in [(-6 + j) / 6 for j in range(13)]]
        flash_vis(streak(f"Cut{n}_{k}", pts, .011, m), h, h + 12)
    m2, st2 = V.emit_mat(f"Rp{n}", (0.6, 0.8, 1.0), transparent_edges=True); rs = []
    for k in range(2):
        o = V.mesh_obj(f"Rp{n}_{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=1, radius2=1, depth=.02), m2); o.location = shell(h, d); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
        for t in range(h, h + 15): r = .05 + (.045 if k else .03) * (t - h); o.scale = (r, r, 1); o.keyframe_insert("scale", frame=t)
        flash_vis(o, h, h + 14)
    for t in range(h - 1, h + 15): q = max(0, 1 - (t - h) / 12) if t >= h else 0; st.default_value = 14 * q; st2.default_value = 2.2 * q; st.keyframe_insert("default_value", frame=t); st2.keyframe_insert("default_value", frame=t)
gouge = K.pbr("Gouge", (0.004, 0.004, 0.005), 1.0); edge = K.pbr("GougeEdge", (0.35, 0.36, 0.38), 0.9)
GOUGES = []
for n, (h, w, d) in enumerate(HITS):                      # the swipe goes on past him and rips the floor beside him: three lines, every time
    c = Vector((CEN(h).x, CEN(h).y, 0)) - Vector((d.x, d.y, 0)).normalized() * (1.0 + .12 * (n % 3)) + Vector((.25 * math.sin(n * 2.3), .2 * math.cos(n * 1.7) - .15, 0)); a = math.atan2(-d.y, -d.x) + .5 * math.sin(n * 1.9)
    dr, sd = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); GOUGES.append((h, c))
    for k in range(3):
        for mat, w_, z in ((edge, .019, -.009), (gouge, .013, .001)):
            o = streak(f"Go{n}{k}{mat.name}", [c + dr * (.5 * v - .07 * abs(k - 1)) + sd * ((k - 1) * .11) + UP * z + sd * .004 * math.sin(v * 5 + n) for v in [(-6 + j) / 6 for j in range(13)]], w_, mat); vis_keys(o, {0: False, h + 1: True})
    K.puff(f"GD{n}", (c.x, c.y, .08), h, END, size=.55, dens=1.6, grow=10, fade=22) if n % 2 == 0 else None

# one swipe goes through the table: three cuts, four pieces, the legs and the glasses fly
T_CUT = HITS[7][0] + 3
def fly(o, t0, v, w, floor, p0=None):                    # ballistic, two bounces, then it lies still
    p = Vector(p0 if p0 is not None else o.location); rot = Vector(o.rotation_euler); v = Vector(v); w = Vector(w)
    o.location = p; o.keyframe_insert("location", frame=t0); o.keyframe_insert("rotation_euler", frame=t0)
    for t in range(t0 + 1, t0 + 60):
        v.z -= .0109; p = p + v; rot = rot + w
        if p.z < floor: p.z = floor; v = Vector((v.x * .5, v.y * .5, abs(v.z) * .3)); w = w * .35
        if t > t0 + 40: v *= 0; w *= 0
        o.location = p; o.rotation_euler = rot; o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_euler", frame=t)
vis_keys(TOP0, {0: True, T_CUT: False})
for k in range(4):
    o = boxo(f"Slab{k}", TABLE + Vector(((k - 1.5) * .2, 0, -.025)), (.192, .5, .05), steel); vis_keys(o, {0: False, T_CUT: True})
    fly(o, T_CUT, ((k - 1.5) * .035, -.02 - .012 * (k % 2), .05 + .03 * (k % 2)), ((.12, -.1, .15, -.13)[k], (.09, .16, -.12, .1)[k], .03 * (k - 1.5)), .05)
for k, o in enumerate(LEGS0): fly(o, T_CUT, ((-.03, -.04, .03, .04)[k], -.015 * (k % 2 + 1), .03), ((.06, -.05, .05, -.06)[k], (-.09, -.08, .09, .08)[k], 0), .03)
fly(GLS, T_CUT, (-.035, .012, .1), (.2, .11, .23), .02)

# ---------------------------------------------------------------- Six Eyes pulse, Blue, Red
pm, ps = V.emit_mat("Pulse", (0.35, 0.65, 1.0), transparent_edges=True); pulse = V.mesh_obj("Pulse", V.sphere(1, 40), pm)
pl = bpy.data.lights.new("PulseL", "POINT"); pl.color = (.4, .65, 1); pl.shadow_soft_size = .3; plo = bpy.data.objects.new("PulseL", pl); S.collection.objects.link(plo)
for t in range(END + 1):
    k = t - EYES; pulse.location = GH[EYES]; pulse.scale = (max(1e-3, .15 + .38 * k),) * 3 if k >= 0 else (1e-3,) * 3; ps.default_value = .7 * max(0, 1 - k / 14) if k >= 0 else 0
    plo.location = GH[EYES] + Vector((.35, -.45, .05)); pl.energy = 130 * env(t, EYES - 10, EYES, EYES + 2, EYES + 16)
    pulse.hide_render = not 0 <= k < 14; pulse.keyframe_insert("hide_render", frame=t)
    pulse.keyframe_insert("scale", frame=t); ps.keyframe_insert("default_value", frame=t); pl.keyframe_insert("energy", frame=t)
blue, red = V.Orb("Blue", BLUE, plasma=True, light_w=260), V.Orb("Red", RED, light_w=300); ORB = {"b": {}, "r": {}}
for t in range(END + 1):
    if t < B_GO: p, r = HAND[t], .09 * sm((t - B_CH - 6) / 12)
    elif t < B_ON: k = (t - B_GO) / (B_ON - B_GO); p, r = HAND[B_GO].lerp(BPOINT, k), .09 + .05 * k
    else: p, r = BPOINT, (.14 + .12 * sm((t - B_ON) / 20)) * (1 - sm((t - R_HIT + 1) / 3))
    blue.key(t, p, r, 1.0 + .25 * math.sin(t * .9) * (t > B_ON)); ORB["b"][t] = (p.copy(), r)
    if t < R_GO: p, r = HAND[t], .11 * sm((t - R_CH - 4) / 16)
    elif t < R_HIT: p, r = HAND[R_GO].lerp(BPOINT, (t - R_GO) / (R_HIT - R_GO)), .12
    else: p, r = BPOINT, .12 * (1 - sm((t - R_HIT) / 3))
    red.key(t, p, r, 1.3); ORB["r"][t] = (p.copy(), r)
dust_m = K.pbr("Bits", (.16, .17, .19), .9)              # Blue drags the grit off the floor with it, Red throws it out
for j in range(70):
    a = rng.uniform(0, 2 * PI); q = rng.uniform(.6, 2.6); st = Vector((BPOINT.x + math.cos(a) * q, BPOINT.y + math.sin(a) * q * .7, .02)); o = V.mesh_obj(f"Bit{j}", cube, dust_m, smooth=False); sz = rng.uniform(.015, .05); t0 = B_ON + rng.randint(0, 14)
    dv = Vector((rng.uniform(.05, .3), rng.uniform(-.16, .16), rng.uniform(-.05, .16)))
    for t in range(B_ON - 1, R_HIT + 22):
        k = clamp((t - t0) / 24) ** 2; ag = a + 5 * k; tgt = BPOINT + Vector((math.cos(ag) * .5, math.sin(ag) * .5, .4 * math.sin(ag * 2 + j))); p = st.lerp(tgt, k)
        if t >= R_HIT: u = t - R_HIT; p = p + dv * u - UP * .005 * u * u; p.x = min(p.x, WALL_X - .05); p.z = max(p.z, .02)
        o.location = p; o.rotation_euler = (t * .2 + j, t * .13, j); o.scale = (sz,) * 3; o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_euler", frame=t)
    vis_keys(o, {0: False, B_ON: True, R_HIT + 20: False})
def burst(nm, c, at, t0, size, energy, dur=14):
    m, st = V.emit_mat(nm, c, transparent_edges=True); o = V.mesh_obj(nm, V.sphere(1, 32), m); o.location = at; ld = bpy.data.lights.new(nm + "L", "POINT"); ld.color = c; ld.shadow_soft_size = .5; lo = bpy.data.objects.new(nm + "L", ld); S.collection.objects.link(lo); lo.location = at + Vector((0, -.7, .2))
    for t in range(max(0, t0 - 1), t0 + dur + 3):
        k = t - t0; o.scale = ((.1 + size * sm(k / (dur * .8))) if k >= 0 else 1e-3,) * 3; st.default_value = (1.3 if size > 1 else .7) * (1 - sm(k / dur)) if k >= 0 else 0; ld.energy = energy * math.exp(-k / 3.5) if k >= 0 else 0
        o.keyframe_insert("scale", frame=t); st.keyframe_insert("default_value", frame=t); ld.keyframe_insert("energy", frame=t)
    ld.energy = 0; ld.keyframe_insert("energy", frame=t0 + dur + 12); vis_keys(o, {0: False, t0: True, t0 + dur: False})
burst("RedB", (1.0, .2, .1), BPOINT, R_HIT, 1.5, 1700, 12); burst("KickB", (.7, .85, 1.0), P_KICK, KICK, .3, 120, 6); burst("PunchB", (.7, .85, 1.0), P_PUNCH, PUNCH, .33, 140, 6); burst("PokeB", (.7, .85, 1.0), P_POKE, POKE, .09, 12, 5)
crack = K.pbr("Crack", (.01, .01, .012), 1)               # the wall breaks where they hit
for i in range(4):
    c = Vector((WALL_X - .004, (-.9, .15, 1.0, 1.9)[i], (1.5, 2.3, 1.3, 2.0)[i] + .1))
    for j in range(7):
        a = j * 2 * PI / 7 + rng.uniform(-.3, .3); p = c.copy(); pts = [p.copy()]
        for _ in range(4): a += rng.uniform(-.5, .5); p = p + Vector((0, math.cos(a), math.sin(a))) * rng.uniform(.08, .2); pts.append(p.copy())
        o = streak(f"Cr{i}{j}", pts, .009, crack); vis_keys(o, {0: False, WALL_T: True})
K.puff("WallDust", (WALL_X - .7, .5, 1.5), WALL_T, END, size=1.6, dens=1.5, grow=16, fade=44, height=.8)

# ---------------------------------------------------------------- camera
SHOTS = [
    (0, "open", 30, "G"), (LINE1 - 6, "face", 34, "G"), (EYES - 14, "eyes", 46, "G"), (EYES + 3, "reveal", 20, "G"), (LEAN0 - 2, "lean", 30, "G"), (FACE0 - 2, "two", 28, "G"), (POKE - 12, "poke", 34, "G"),
    (TURN - 2, "turn", 34, ""), (TURN + 22, "ring", 20, "G"), (HITS[0][0] - 8, "stop", 30, "G"), (HITS[1][0] - 9, "ringb", 20, "G"), (HITS[4][0] - 5, "low", 22, "G"), (HITS[7][0] - 2, "gouge", 24, ""), (LINE3 - 5, "smug", 34, "G"),
    (KICK - 24, "kick", 22, "G"), (PUNCH - 22, "punch", 22, "G"), (B_CH - 2, "bhand", 32, "G"), (B_GO - 2, "blue", 19, "G"), (R_CH - 2, "rhand", 32, "G"), (R_GO - 4, "red", 18, "G"), (WALL_T - 1, "wall", 24, ""),
    (AFTER, "after", 26, "G"), (TURNH - 4, "look", 32, "G"), (GL0 - 16, "lens", 24, "G")]
HEADS = {"G": lambda t: GH[t] + Vector((0, 0, .06))}
gp = lambda k: [GH[k] + UP * .16, GH[k] - UP * .8]
ep = lambda i, k: ([TR[f"E{i}"][k]["head"] + UP * .15, TR[f"E{i}"][k]["hip"]] if k in TR[f"E{i}"] else [])
P2 = lambda t, f, w=8: fk.pool(t, f, END, w)
def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]; g = GH[t]
    if kind == "open": c = TABLE + Vector((.02, 0, .12)); return c + Vector((.42 - .25 * u, -.95 + .12 * u, .42)), c.lerp(g, .32 + .12 * u)
    if kind == "face": return g + Vector((1.0 - .55 * u, -1.6 + .35 * u, -.08)), g + Vector((.08, 0, -.12))
    if kind == "eyes": return g + Vector((.55, -.95 + .22 * u, .0)), g + Vector((.02, 0, .0))
    if kind == "reveal": return Vector((.7 - .7 * u, -5.5 + .4 * u, 1.35)), Vector((.0, .4, 1.4))
    if kind == "lean": return g + Vector((.55 - .35 * u, -1.75 + .25 * u, -.02)), g + Vector((-.2, .2, .02))
    if kind == "two": return fk.fit(P2(t, lambda k: [GH[k] + UP * .15, GH[k] - UP * .45, TR["E1"][k]["head"], TR["E1"][k]["head"] + UP * .2]), lens, .15 - .25 * u, .05, dmin=1.6)
    if kind == "poke": return fk.fit([GH[POKE] + UP * .1, GH[POKE] - UP * .3, P_POKE, P_POKE + Vector((.4, 0, .1))], lens, .28 - .2 * u, .03, dmin=1.3)
    if kind == "turn": h = TR["E1"][t]["head"]; return h + Vector((-.95 + .25 * u, -.75 + .1 * u, -.12)), h + Vector((-.02, 0, -.02))
    if kind == "ring": return Vector((-.7 + .5 * u, -5.1 + .3 * u, 1.0)), Vector((.05, .4, 1.42))
    if kind == "stop": h, w, d = HITS[0]; c = shell(h, d).lerp(g, .5); return c + Vector((-.35 + .35 * u, -1.9 + .15 * u, .05)), c
    if kind == "ringb": return Vector((1.3 - .6 * u, -4.3 + .3 * u, 1.9)), Vector((.0, .4, 1.3))
    if kind == "low": return Vector((-1.5 + .5 * u, -3.5 + .2 * u, .45)), Vector((.05, .3, 1.35))
    if kind == "gouge": return Vector((1.0 - .5 * u, -2.9, 1.5)), Vector((.1, .1, .55))
    if kind == "smug": return g + Vector((.7 - .3 * u, -1.35 + .1 * u, -.1)), g + Vector((.05, 0, -.1))
    if kind == "kick": return fk.fit(P2(t, lambda k: gp(k) + ep(1, min(k, KICK + 7))), lens, .5 - .3 * u, .0, dmin=2.4, mx=.86, my=.84)
    if kind == "punch": return fk.fit(P2(t, lambda k: gp(k) + ep(3, min(max(k, PUNCH - 12), PUNCH + 9))), lens, .4 - .3 * u, .05, dmin=2.4, mx=.84, my=.8)
    if kind in ("bhand", "rhand"): c = HAND[t].lerp(g, .55); return c + Vector((.75 - .25 * u, -1.75 + .2 * u, .0)), c + Vector((0, 0, -.05))
    if kind == "blue": return fk.fit(gp(t) + [GH[t] - UP * 1.2, BPOINT + Vector((.6, 0, .6)), BPOINT - Vector((-.6, 0, .9))], lens, .12 - .25 * u, .05, mx=.86)
    if kind == "red": return fk.fit(gp(R_GO) + [GH[R_GO] - UP * 1.2, BPOINT + Vector((1.0, 0, .6)), BPOINT - Vector((-1.0, 0, .9))], lens, .1 - .3 * u, .0, mx=.86)
    if kind == "wall": return Vector((WALL_X - 3.5 - .3 * u, -2.7 - .2 * u, 1.45)), Vector((WALL_X - .3, .55, 1.6))
    if kind == "after": return Vector((g.x + 1.8 - .5 * u, -3.4 + .2 * u, 1.5)), Vector((g.x + .4, .1, 1.25))
    if kind == "look": return g + Vector((.5 - .3 * u, -1.6 + .1 * u, -.05)), g + Vector((.0, 0, -.12))
    if kind == "lens": return ENDCAM + Vector((.012 * math.sin(t * .11), 0, .01 * math.sin(t * .17))), Vector((GEX + .5, .8, 1.5))
    return loc, look
cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
def avoid(t):
    a = [(GT["Hips"][t], .5), (GH[t], .32)]
    for i in range(4):
        q = TR[f"E{i}"].get(t)
        if q and SOLID0 <= t < SPLIT0: a += [(q["head"], .35), (q["chest"], .4), (q["hip"], .4)]
    return a
keep = lambda i, t: [HEADS[c](t) for c in SHOTS[i][3]] if SHOTS[i][1] != "lens" else []
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=keep)
for f in fixes: print("autocam", f)
cam = K.camera(cam_shots, END, override=ov, shakes=[(h, .016, 3) for h, _, _ in HITS] + [(POKE, .008, 3), (TURN, .015, 4), (KICK, .035, 4), (PUNCH, .035, 4), (B_ON, .02, 6), (R_HIT, .07, 6), (WALL_T, .06, 6), (LUNGE, .05, 5)])

for t in range(END + 1):                                  # the camera's right, for the red / blue fringe
    S.frame_set(t); rt = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
    for sk in FRINGE: sk.default_value = rt; sk.keyframe_insert("default_value", frame=t)

# the glasses over our own view: a card with two see-through lenses, fixed to the camera; everything outside the lenses is cardboard
view = bpy.data.objects.new("View", None); S.collection.objects.link(view); view.parent = cam
Dv = .3; HV = Dv * 12 / 24; WV = HV * 9 / 16               # half height / half width of the frame at that distance (24 mm lens)
def tint(nm, c):
    m, nt, out = V.nodes_mat(nm); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (*c, 1); nt.links.new(tr.outputs[0], out.inputs["Surface"]); return m
cardv = K.pbr("CardView", (.8, .77, .68), .85); ci = cardv.node_tree.nodes["Principled BSDF"].inputs; ci["Emission Color"].default_value = (.8, .76, .66, 1); ci["Emission Strength"].default_value = .22
def vbox(nm, x0, x1, y0, y1, mat, z=0.0):
    o = boxo(nm, ((x0 + x1) / 2 * WV, (y0 + y1) / 2 * HV, z), (abs(x1 - x0) * WV, abs(y1 - y0) * HV, .001), mat); o.parent = view; return o
LX, LY = .95, .74                                          # lens edge, lens half height (share of the frame)
VP = [vbox("vT", -1.6, 1.6, LY, 1.5, cardv), vbox("vB", -1.6, 1.6, -1.5, -LY, cardv), vbox("vL", -1.6, -LX, -LY, LY, cardv), vbox("vR", LX, 1.6, -LY, LY, cardv), vbox("vM", -.06, .06, -LY, LY, cardv),
      vbox("vLb", -LX, -.06, -LY, LY, tint("TintB", (.42, .6, 1.0)), -.002), vbox("vLr", .06, LX, -LY, LY, tint("TintR", (1.0, .48, .42)), -.002)]
for t in range(GL0 - 1, END + 1):
    k = sm((t - GL0) / (GL1 - GL0)); hitk = math.exp(-(t - LUNGE) / 4) if t >= LUNGE else 0
    view.location = (.004 * math.sin(t * .13) + .012 * hitk * math.sin(t * 2.3), HV * 2.6 * (1 - k) + .003 * math.sin(t * .19), -Dv); view.rotation_euler = (0, 0, .12 * (1 - k) + .012 * math.sin(t * .09) + .05 * hitk)
    view.keyframe_insert("location", frame=t); view.keyframe_insert("rotation_euler", frame=t)
for o in VP: vis_keys(o, {0: False, GL0: True})
slm, sls = V.emit_mat("ViewCut", (1.0, .93, .88)); sls.default_value = 9; VC = []        # the three cuts, across the lenses
for k in range(3):
    x = (k - 1) * .42; pts = [Vector(((x + .5 - v) * WV * .95, (.75 - 1.5 * v) * HV * .95, .003)) for v in [j / 12 for j in range(13)]]; o = streak(f"VC{k}", pts, .0016, slm); o.parent = view
    vis_keys(o, {0: False, LUNGE + k: True})

# ---------------------------------------------------------------- sound cues
os.makedirs(OUT, exist_ok=True)
json.dump(dict(end=END, eyes=EYES, solid=SOLID0, lean=[LEAN0, LEAN1], face=FACE0, poke=POKE, turn=TURN, claws=[h for h, _, _ in HITS], pans=[max(-.6, min(.6, d.x * .6)) for _, _, d in HITS], kick=KICK, punch=PUNCH,
               blue=[B_CH, B_GO, B_ON, B_END], red=[R_CH, R_GO, R_HIT], wall=WALL_T, split=[SPLIT0, SPLIT1], look=TURNH, table=T_CUT, lens=[GL0, GL1], snap=SNAP, lunge=LUNGE,
               lines=[{"file": f"gojo{k + 1}.wav", "frame": f} for k, f in enumerate((LINE1, LINE2, LINE3, LINE4, LINE5, LINE6))]), open(os.path.join(OUT, "beats.json"), "w"), indent=1)


def check():
    bad = []; body = {k: GT[k] for k in ("Head", "Spine2", "Hips", "LeftHand", "RightHand")}
    def tips(i, t):                                       # claw tips of entity i
        out = []
        for h in (0, 1):
            for k in range(3):
                o = bpy.data.objects[f"E{i}_claw{h}{k}"]; out.append(o.matrix_world @ Vector((0, 0, 1)))
        return out
    worst = 9
    for t in range(SOLID0, R_HIT):
        S.frame_set(t)
        for i in range(4):
            q = TR[f"E{i}"][t]
            for nm, tr in body.items():
                for p in tips(i, t):
                    d = (p - tr[t]).length; worst = min(worst, d)
                    if d < .16: bad.append(f"E{i} claw inside Gojo's {nm} @{t} ({d:.2f})"); break
                striking = abs(t - POKE) < 7 or abs(t - KICK) < 10 or abs(t - PUNCH) < 10
                if not striking and min((q[k] - tr[t]).length for k in ("head", "chest", "hip")) < .33: bad.append(f"E{i} body in Gojo's {nm} @{t}")
            for j in range(i):
                if t < B_ON + 6 and min((q[a] - TR[f"E{j}"][t][a]).length for a in ("head", "chest", "hip")) < .3: bad.append(f"E{i} and E{j} overlap @{t}")
    print(f"  closest claw tip to Gojo: {worst:.2f} m")
    for h, w, d in HITS:
        S.frame_set(h); m = min((p - shell(h, d)).length for p in tips(w, h)); print(f"  claw {h} E{w}: tip {m:.2f} m from the shell point")
        if m > .2: bad.append(f"claw @{h} misses Infinity ({m:.2f})")
    for nm, h, p, i in (("poke", POKE, P_POKE, 1), ("kick", KICK, P_KICK, 1), ("punch", PUNCH, P_PUNCH, 3)):
        q = TR[f"E{i}"][h]; m = min((q["head"] - p).length, fk.seg_dist(p, q["hip"], q["chest"]), fk.seg_dist(p, q["hip"], q["hip"] - UP * .4)); print(f"  {nm} @{h}: {m:.2f} m")
        if m > .34: bad.append(f"{nm} misses ({m:.2f})")
    bad += fk.teleports({"Gojo": GT["Hips"], **{f"E{i} {k}": {t: v[k] for t, v in TR[f"E{i}"].items()} for i in range(4) for k in ("hip", "head")}}, R_HIT)
    bad += fk.teleports({f"C{j}": {t: v["head"] for t, v in TR[f"C{j}"].items()} for j in range(len(CROWD))}, END)
    bad += fk.feet("Gojo", GT["LeftFoot"], GT["RightFoot"], range(END + 1))
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], HEADS, END); bad += fk.camera_inside(S, cam, avoid, END)
    trk = {k: GT[k] for k in TRACK}
    for i in range(4): trk.update({f"E{i}{k}": {t: v[k] for t, v in TR[f"E{i}"].items()} for k in ("head", "h0", "h1")})
    for j in range(len(CROWD)): trk[f"C{j}"] = {t: v["head"] for t, v in TR[f"C{j}"].items()}
    trk["view"] = {t: Vector((0, 0, sm((t - GL0) / (GL1 - GL0)))) for t in range(END + 1)}
    bad += fk.still(S, cam, trk, END); fk.report(bad)


if MODE == "check": check()
else: K.render(MODE, OUT, "g178", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

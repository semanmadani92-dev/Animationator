"""Sukuna vs SCP-1048, the Builder Bear (vertical Short, ~31 s). Built on sukuna_vs_006.py + fightkit.py.

Lore (scp-wiki SCP-1048 by trennerdios, CC BY-SA 3.0), and how the fight keeps to it:
  - the bear is about 33 cm tall, hugs lower legs, dances and never attacks anyone itself: it hugs Sukuna's leg;
  - it builds violent copies of itself. SCP-1048-A is made of human ears; the bear gave it a "tour". Its shriek hurts
    everyone within 10 m and grows ears all over anyone within 5 m: they sprout all over Sukuna;
  - SCP-1048-C is made of rusty scrap metal and "jumped right through those poor people": it is the fast one;
  - it steals ears without anyone noticing. So Sukuna wins the fight... and then his ear is gone.
Beats: hug, dance, the tour, the shriek, ears everywhere, he cuts them all off, C leaps (block, kick, Dismantle in
two), A is shredded, the bear waves, lights out, "Where is my ear?", and the bear finishes a new bear: one with his marks.

  ~/blendervenv/bin/python sukuna_vs_1048.py -- check|preview|motion|final OUT MODELS [frames | a-b]
"""
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, Matrix, Quaternion
args = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, MODELS = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vslib as K
import fightkit as fk
import sukuna
L, V, S, sm, env = K.L, K.V, K.S, K.sm, K.env
A = K.clips()
import lib as M
PI = math.pi
FACE_R = PI / 2
RED = (1.0, 0.06, 0.04)
clamp = fk.clamp
ZV = Vector((0, 0, 1))

# ================================================================ BEAT SHEET (30 fps)
HUG0, HUG1 = 84, 142                    # the bear reaches his leg / lets go
DANCE0, DANCE1 = 158, 200
TOUR1 = 252                             # SCP-1048-A has walked out of the dark
SHRIEK, SHRIEK_E = 266, 344             # the shriek
GROW0, GROW1 = 282, 346                 # ears sprout all over him
BURST = 406                             # he cuts them all off
C_WAKE, LEAP1, BLOCK = 424, 436, 446    # SCP-1048-C: crouch, leap, hits his guard
WALL, LAND1, LEAP2, KICK = 458, 470, 485, 496
LAND2, LEAP3, CUT_C = 512, 536, 547
TURN_L = 566                            # "My turn."
FL0 = 594                               # Dismantle flurry on A
FL = [FL0 + 2, FL0 + 4, FL0 + 6, FL0 + 9, FL0 + 12]
FLY = 3
SHRED = FL[0] + FLY
WAVE0 = 652
BLACK0, BLACK1 = 700, 718               # lights out / back on: the bear is gone
TOUCH = 742                             # his hand goes to his ear
FINAL = 812
PRESS, EYES, TURN = 846, 872, 884       # the ear goes on; the eyes light up; it looks at us
END = 935
SHOTS = [  # (first frame, kind, lens, subjects kept in frame: S = Sukuna, B = bear, A = 1048-A, C = 1048-C, D = the new bear)
    (0,        "walkin",  26, "B"),
    (62,       "down",    28, "S"),
    (HUG0 + 6, "hug",     30, "B"),
    (DANCE0 - 8, "dance", 24, "SB"),
    (204,      "tour",    30, "A"),
    (SHRIEK - 6, "shriek", 32, "A"),
    (286,      "sprout",  26, "S"),
    (318,      "rings",   24, "S"),
    (350,      "ears",    34, "S"),
    (BURST - 8, "burst",  24, "S"),
    (C_WAKE - 2, "cwake", 30, "C"),
    (LEAP1 + 1, "wide",   22, "S"),
    (LAND1 - 1, "kick",   22, "S"),
    (LAND2 - 4, "cup",    30, "C"),
    (LEAP3 - 3, "cut",    22, "S"),
    (TURN_L - 2, "turn",  32, "S"),
    (FL0 - 6,  "flurry",  22, "SA"),
    (SHRED + 1, "shred",  28, ""),
    (WAVE0 - 4, "wave",   32, "B"),
    (BLACK1 - 3, "gone",  24, "S"),
    (TOUCH + 4, "touch",  34, "S"),
    (FINAL,    "build",   30, "B"),
    (EYES - 8, "new",     34, "D"),
]
SHAKES = ((SHRIEK, 0.012, 12), (SHRIEK + 18, 0.015, 12), (SHRIEK + 36, 0.015, 14), (BURST, 0.04, 6), (BLOCK, 0.03, 4), (KICK, 0.04, 5),
          (CUT_C, 0.035, 5), (SHRED, 0.02, 3), (SHRED + 5, 0.025, 4), (SHRED + 10, 0.04, 5), (EYES, 0.006, 4))
# ================================================================
S.render.fps = 30; S.frame_start, S.frame_end = 0, END
rng = random.Random(1048)

# ---------------------------------------------------------------- Site-24 corridor
cube = lambda bm: bmesh.ops.create_cube(bm, size=1)
WY = 3.4


def text(txt, loc, size, mat):
    cu = bpy.data.curves.new(txt, "FONT"); cu.body = txt; cu.size = size; cu.align_x = "CENTER"
    if os.path.exists(K.FONT): cu.font = bpy.data.fonts.load(K.FONT, check_existing=True)
    o = bpy.data.objects.new(txt, cu); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (PI / 2, 0, 0); o.data.materials.append(mat)


def box(name, loc, scale, mat):
    o = V.mesh_obj(name, cube, mat, smooth=False); o.location = loc; o.scale = scale; return o


def build_set():
    con = K.pbr("Tile", (0.16, 0.16, 0.17), 0.35)
    nt = con.node_tree; b = nt.nodes["Principled BSDF"]
    br = nt.nodes.new("ShaderNodeTexBrick"); tc = nt.nodes.new("ShaderNodeTexCoord")
    br.offset = 0; br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 0.6; br.inputs["Row Height"].default_value = 0.6; br.inputs["Mortar Size"].default_value = 0.008
    br.inputs["Color1"].default_value = (0.17, 0.175, 0.18, 1); br.inputs["Color2"].default_value = (0.13, 0.135, 0.14, 1); br.inputs["Mortar"].default_value = (0.03, 0.03, 0.03, 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    V.mesh_obj("Floor", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30), con, smooth=False)
    panel = K.pbr("Panel", (0.2, 0.22, 0.23), 0.5); seam = K.pbr("Seam", (0.04, 0.04, 0.05), 0.7)
    box("Back", (0, WY + 0.08, 2.5), (34, 0.05, 5), seam)
    for k in range(-7, 11):
        for j in range(3): box(f"Panel{k}_{j}", (k * 1.5, WY, 0.62 + j * 1.25), (1.46, 0.06, 1.21), panel)
    box("Kick", (0, WY - 0.05, 0.08), (34, 0.1, 0.16), K.pbr("KickM", (0.1, 0.1, 0.11), 0.4))
    box("Stripe", (0, WY - 0.04, 1.0), (34, 0.02, 0.13), K.pbr("StripeM", (0.6, 0.45, 0.03), 0.5))
    ink = K.pbr("Ink", (0.02, 0.02, 0.02), 0.7); white = K.pbr("Paper", (0.75, 0.73, 0.66), 0.8); red = K.pbr("NoticeRed", (0.55, 0.02, 0.02), 0.6); brown = K.pbr("NBear", (0.2, 0.09, 0.035), 0.8)
    text("SITE-24", (-1.6, WY - 0.04, 2.35), 0.42, white)
    nx, nz = 0.95, 1.95                          # the notice: no teddy bears (the article's rule)
    box("Notice", (nx, WY - 0.05, nz), (0.95, 0.02, 1.2), white); box("NoticeTop", (nx, WY - 0.062, nz + 0.48), (0.95, 0.01, 0.24), red)
    text("NOTICE", (nx, WY - 0.075, nz + 0.42), 0.17, white); text("NO TEDDY BEARS", (nx, WY - 0.075, nz - 0.52), 0.105, ink)
    disc = lambda bm: bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=1.0)
    for i, (x, z, r) in enumerate(((0, 0.1, 0.13), (0, -0.12, 0.17), (-0.1, 0.21, 0.05), (0.1, 0.21, 0.05))):
        d = V.mesh_obj(f"NB{i}", disc, brown, smooth=False); d.location = (nx + x, WY - 0.064 - 0.001 * i, nz + x * 0 + z - 0.02); d.scale = (r, r, r); d.rotation_euler = (PI / 2, 0, 0)
    ring = V.mesh_obj("NoRing", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.34, radius2=0.34, depth=0.02), red, smooth=False)
    sol = ring.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.05; ring.location = (nx, WY - 0.075, nz); ring.rotation_euler = (PI / 2, 0, 0)
    bar = box("NoBar", (nx, WY - 0.08, nz), (0.64, 0.02, 0.05), red); bar.rotation_euler = (0, PI / 4, 0)
    w = bpy.data.worlds.new("W"); S.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (0.009, 0.01, 0.014, 1)
    tube, tube_s = V.emit_mat("Tube", (0.85, 0.92, 1.0)); tube_s.default_value = 3
    for x in (-4.5, -1.5, 1.5, 4.5): box(f"Tube{x}", (x, 1.2, 3.9), (1.3, 0.06, 0.04), tube)
    for nm, loc, rot, e, c, size in (("Key", (-2.6, -3.0, 4.0), (42, 0, -38), 300, (0.95, 0.95, 1.0), 3),
                                     ("Fill", (3.2, -3.6, 2.4), (65, 0, 40), 170, (0.9, 0.92, 1.0), 4),
                                     ("Rim", (0.5, 2.6, 3.4), (-55, 0, 180), 330, (0.75, 0.85, 1.0), 6),
                                     ("Top", (0.6, 0.0, 3.8), (0, 0, 0), 140, (0.95, 0.97, 1.0), 5),
                                     ("Low", (1.4, -3.4, 0.7), (88, 0, 0), 45, (1.0, 0.9, 0.8), 2)):          # low light for the small bears
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = size; ld.color = c
        o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(v) for v in rot]
        ld.energy *= 0.5; K.LIGHTS.append((ld, ld.energy))
    return tube_s


def light_level(t):
    if BLACK0 - 9 <= t < BLACK0: return (0.4, 1.0, 0.9, 0.2, 0.9, 0.3, 0.7, 0.1, 0.4)[t - BLACK0 + 9]
    if BLACK0 <= t < BLACK1: return 0.0
    if BLACK1 <= t < BLACK1 + 6: return (0.4, 0.05, 0.7, 0.3, 0.9, 1.0)[t - BLACK1]
    return 1.0


K.key_lights(light_level, END, build_set(), 1.8)

# ---------------------------------------------------------------- Sukuna
H = K.Hero(os.path.join(MODELS, "yuji", "yuji.fbx"), 1.78, "Sukuna")
sukuna.apply(H.objs)
H.rig.matrix_world = H.src.matrix_world.normalized() @ H.base; bpy.context.view_layer.update()
# his right ear (the camera's side) is its own piece of the head mesh: split it off, so it can be gone after the blackout
_hb = H.rig.matrix_world @ H.bone("Head").head
_hd = next(o for o in H.meshes if o.name.startswith("head")); _ear = _hd.copy(); _ear.data = _hd.data.copy(); _ear.name = "HisEar"; S.collection.objects.link(_ear)
for _o, _keep in ((_hd, False), (_ear, True)):
    bm = bmesh.new(); bm.from_mesh(_o.data); seen, kill = set(), []
    for v in bm.verts:
        if v in seen: continue
        st, isl = [v], []; seen.add(v)
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        q = [_o.matrix_world @ a.co - _hb for a in isl]
        is_ear = max(p.x for p in q) < -0.045 and min(p.z for p in q) > 0.045 and max(p.z for p in q) < 0.115 and len(isl) > 60 and max(p.y for p in q) > 0
        if is_ear != _keep: kill += isl
        elif is_ear: print("  his ear:", len(isl), "vertices")
    bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(_o.data); bm.free()
assert len(_ear.data.vertices) > 60, "his ear was not found"
def _wound(bm):                                    # a raw, uneven patch sunk into the side of the head, with a dark hole
    r = random.Random(4)
    for y, z, a, b in ((-0.012, 0.082, 0.0125, 0.02), (-0.006, 0.094, 0.011, 0.012), (-0.017, 0.07, 0.009, 0.013), (-0.004, 0.082, 0.01, 0.013), (-0.015, 0.09, 0.01, 0.01)):
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0, matrix=Matrix.Translation(_hb + Vector((-0.0625, y, z))) @ Matrix.Diagonal((0.0055, a, b, 1)))
    for v in bm.verts: v.co += Vector([r.uniform(-0.0009, 0.0009) for _ in range(3)])


WOUND = V.mesh_obj("EarWound", _wound, K.pbr("WoundM", (0.12, 0.006, 0.005), 0.45)); HOLE = V.mesh_obj("EarHole", V.sphere(1.0, 16), K.pbr("HoleM", (0.006, 0.001, 0.001), 0.8))
HOLE.location = _hb + Vector((-0.0665, -0.013, 0.08)); HOLE.scale = (0.0025, 0.0035, 0.005)
for o in (WOUND, HOLE): K.attach(o, H.rig, H.bname["mixamorig:Head"])
for t, gone in ((0, False), (BLACK0 + 2, True)):
    _ear.hide_render = gone; WOUND.hide_render = HOLE.hide_render = not gone
    for o in (_ear, WOUND, HOLE): o.keyframe_insert("hide_render", frame=t)


# ---------------------------------------------------------------- materials and parts for the bears
def noisy(name, c0, c1, scale, rough, metal=0.0, bump=0.0, sheen=0.0):
    m = K.pbr(name, c0, rough); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = 0.38; r.color_ramp.elements[1].position = 0.62
    r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = metal
    if sheen: b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = 0.4
    if bump:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.004
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


FUR = noisy("Fur", (0.2, 0.085, 0.03), (0.33, 0.15, 0.055), 130, 0.95, bump=0.8, sheen=0.6)
FURL = noisy("FurLight", (0.48, 0.29, 0.14), (0.62, 0.4, 0.21), 130, 0.95, bump=0.8, sheen=0.6)
RIBBON = K.pbr("Ribbon", (0.45, 0.01, 0.015), 0.45); BLACKM = K.pbr("BearEye", (0.008, 0.007, 0.007), 0.12)
RUST = noisy("Rust", (0.19, 0.06, 0.018), (0.11, 0.1, 0.095), 24, 0.55, metal=0.75, bump=0.6)
RUST2 = noisy("Rust2", (0.3, 0.1, 0.025), (0.16, 0.05, 0.015), 40, 0.8, metal=0.3, bump=0.8)
FLESH = noisy("Flesh", (0.36, 0.1, 0.07), (0.5, 0.2, 0.14), 40, 0.6)
PINK = K.pbr("PinkHair", (0.6, 0.16, 0.17), 0.7); MARK = K.pbr("Mark", (0.012, 0.008, 0.01), 0.6)
# ear skin: darker and redder down in the bowl (the "bowl" attribute), a little different on every ear
EARM = K.pbr("EarSkin", (0.7, 0.4, 0.29), 0.5)
_nt = EARM.node_tree; _b = _nt.nodes["Principled BSDF"]
_at = _nt.nodes.new("ShaderNodeAttribute"); _at.attribute_name = "bowl"
_mx = _nt.nodes.new("ShaderNodeMix"); _mx.data_type = "RGBA"; _mx.inputs[6].default_value = (0.66, 0.36, 0.25, 1); _mx.inputs[7].default_value = (0.24, 0.05, 0.035, 1)
_nt.links.new(_at.outputs["Fac"], _mx.inputs[0]); _nt.links.new(_mx.outputs[2], _b.inputs["Base Color"])
_b.inputs["Subsurface Weight"].default_value = 0.12; _b.inputs["Subsurface Scale"].default_value = 0.01


def ear_mesh():
    """a human ear, 6.5 cm tall at scale 1: local +Z points out of the head, +Y up, -X the front. A height field over the
    outline: the helix rim runs round the top and the back and fades at the front, an inner ridge, a deep bowl set
    towards the front, the little flap in front of it, and a smooth lobe."""
    NA, R0 = 40, 0.036
    rho = [0.0, 0.14, 0.26, 0.36, 0.45, 0.54, 0.62, 0.7, 0.78, 0.85, 0.91, 0.96, 1.0, 0.97, 0.85, 0.6]
    vs, fs, bowl = [], [], []
    g = lambda x, m, w: math.exp(-((x - m) / w) ** 2)
    for i, q in enumerate(rho):
        for k in range(NA):
            a = 2 * PI * k / NA; c, sn = math.cos(a), math.sin(a); low = max(0.0, -sn) ** 2
            hx = clamp((0.62 - math.cos(a - math.radians(212))) / 0.6) * (1 - 0.85 * g(a, math.radians(270), 0.5))      # where the rim is
            back = clamp(c + 0.55)
            x = c * (0.42 if c < 0 else 0.6) * (1 + 0.14 * sn) * (1 - 0.22 * low) * q; y = sn * q
            x -= 0.15 * (1 - q); y -= 0.1 * (1 - q)                                                            # the bowl sits low and to the front
            if i < 13:
                z = -0.24 * g(q, 0.0, 0.42) + 0.2 * hx * g(q, 0.93, 0.085) + 0.15 * back * hx * g(q, 0.58, 0.1) - 0.05 * hx * g(q, 0.77, 0.07)
                z += 0.17 * g(a, PI, 0.38) * g(q, 0.72, 0.16) + 0.06 * low * g(q, 0.75, 0.3)
                dark = clamp(1.25 * g(q, 0.0, 0.42) + 0.5 * hx * g(q, 0.77, 0.08))
            else: z = (-0.05, -0.2, -0.34)[i - 13]; dark = 0.15
            vs.append((x * R0, y * R0, z * R0)); bowl.append(dark)
    for i in range(len(rho) - 1):
        for k in range(NA): fs.append((i * NA + k, (i + 1) * NA + k, (i + 1) * NA + (k + 1) % NA, i * NA + (k + 1) % NA))
    me = bpy.data.meshes.new("EarMesh"); me.from_pydata(vs, [], fs); me.update()
    at = me.attributes.new("bowl", "FLOAT", "POINT")
    for i, b in enumerate(bowl): at.data[i].value = b
    for f in me.polygons: f.use_smooth = True
    me.materials.append(EARM); return me


EAR = ear_mesh()


def basis_z(n, spin):
    """rotation taking +Z to n, spun about it"""
    return n.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")


def new_obj(name, me, parent=None, M4=None):
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    if parent: o.parent = parent
    if M4 is not None: o.matrix_basis = M4
    return o


BS = 0.82                       # the episode's bear is 40 cm at scale 1: 33 cm here (the article)


class Bear:
    """root > body > (legs, arms, head) empties; every part is one mesh. Faces -Y at yaw 0 (like the mannequin)."""
    def __init__(self, name, kind):
        self.name, self.kind = name, kind
        E = lambda n, p, loc: self._empty(f"{name}_{n}", p, loc)
        self.root = E("root", None, (0, 0, 0)); self.root.scale = (BS,) * 3
        self.body = E("body", self.root, (0, 0, 0)); self.meshes = []
        self.legs = [E(f"leg{i}", self.body, (sx * 0.045, 0, 0.1)) for i, sx in enumerate((-1, 1))]
        self.arms = [E(f"arm{i}", self.body, (sx * 0.078, 0, 0.215)) for i, sx in enumerate((-1, 1))]
        self.head = E("head", self.body, (0, 0, 0.25))
        self.r = random.Random(name)
        main, light = {"fur": (FUR, FURL), "ears": (FLESH, FLESH), "metal": (RUST, RUST2), "suk": (FLESH, FLESH)}[kind]
        sp = self.ball
        sp(self.body, (0, 0, 0.165), (0.085, 0.077, 0.098), main); sp(self.body, (0, -0.045, 0.155), (0.058, 0.036, 0.066), light)
        for p in self.legs: sp(p, (0, 0, -0.035), (0.036, 0.036, 0.05), main); sp(p, (0, -0.014, -0.072), (0.038, 0.05, 0.028), light)
        for p in self.arms: sp(p, (0, 0, -0.042), (0.029, 0.029, 0.055), main); sp(p, (0, 0, -0.092), (0.029, 0.029, 0.029), light)
        sp(self.head, (0, 0, 0.06), (0.08, 0.075, 0.076), main); sp(self.head, (0, -0.062, 0.042), (0.036, 0.03, 0.027), light)
        for sx in (-1, 1): sp(self.head, (sx * 0.06, 0.005, 0.125), (0.031, 0.017, 0.031), main); sp(self.head, (sx * 0.06, -0.01, 0.124), (0.018, 0.009, 0.018), light)
        self.eye_s = None
        em = BLACKM
        if kind == "suk": em, self.eye_s = V.emit_mat("NewEyes", (1.0, 0.02, 0.01)); self.eye_s.default_value = 0
        for sx in (-1, 1):
            self.ball(self.head, (sx * 0.031, -0.0665, 0.082), (0.0105,) * 3, em, 0)
        if kind == "fur":
            self.ball(self.head, (0, -0.09, 0.054), (0.013, 0.009, 0.009), BLACKM, 0)
            self.ball(self.body, (0, 0, 0.247), (0.056, 0.053, 0.011), RIBBON, 0)
            for sx in (-1, 1): self.ball(self.body, (sx * 0.024, -0.062, 0.24), (0.027, 0.011, 0.018), RIBBON, 0)
        # the wailing mouth (1048-A and the new one): a dark hole that opens
        if kind in ("ears", "suk"):
            self.mouth = self.ball(self.head, (0, -0.0895, 0.028), (0.012, 0.004, 0.009), K.pbr(name + "Mouth", (0.03, 0.002, 0.002), 0.4), 0)
            self.ball(self.head, (0, -0.091, 0.055), (0.013, 0.008, 0.009), BLACKM, 0)          # a teddy's button nose, so the hole under it reads as a mouth
            for part, n, c, rad, s in ((self.body, 46, (0, 0, 0.165), (0.088, 0.08, 0.1), 0.95), (self.head, 40, (0, 0, 0.06), (0.082, 0.077, 0.078), 0.85),
                                       *((p, 9, (0, 0, -0.045), (0.036, 0.04, 0.055), 0.65) for p in self.legs), *((p, 10, (0, 0, -0.052), (0.03, 0.03, 0.062), 0.65) for p in self.arms)):
                self.coat(part, n, Vector(c), rad, s)
            for sx in (-1, 1): self.ear(self.head, Vector((sx * 0.062, -0.005, 0.128)), Vector((sx * 0.25, -1, 0.2)), 1.25, 0.0 if sx > 0 else PI)
        if kind == "metal":
            for part, n, c, rad, s in ((self.body, 46, (0, 0, 0.165), (0.088, 0.08, 0.1), 1.0), (self.head, 34, (0, 0, 0.06), (0.082, 0.077, 0.078), 0.85),
                                       *((p, 8, (0, 0, -0.045), (0.037, 0.04, 0.055), 0.6) for p in self.legs + self.arms)):
                self.plates(part, n, Vector(c), rad, s)
        if kind == "suk":                          # his spiky pink hair and the black marks
            for k in range(26):
                a = self.r.uniform(-PI, PI); u = self.r.uniform(0.35, 1.0); d = Vector((math.cos(a) * math.sqrt(1 - u * u), abs(math.sin(a)) * math.sqrt(1 - u * u) * 0.9 - 0.12, u)).normalized()
                q = basis_z((d + Vector((0, 0.15, 0.5))).normalized(), 0)
                o = V.mesh_obj(f"{name}_hair{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.02, radius2=0, depth=0.075), PINK, smooth=False)
                o.parent = self.head; o.matrix_basis = Matrix.Translation(Vector((d.x * 0.075, d.y * 0.07, 0.06 + d.z * 0.085))) @ q; self.meshes.append(o)
            for sx in (-1, 1):
                for z, w in ((0.063, 0.03), (0.052, 0.022)):
                    o = V.mesh_obj(f"{name}_mk", cube, MARK, smooth=False); o.parent = self.head; o.location = (sx * 0.041, -0.083, z); o.scale = (w, 0.012, 0.005); o.rotation_euler = (0, sx * 0.25, sx * 0.4); self.meshes.append(o)

    def _empty(self, n, p, loc):
        o = bpy.data.objects.new(n, None); S.collection.objects.link(o); o.parent = p; o.location = loc; return o

    def ball(self, part, c, rad, mat, fuzz=1):
        r = self.r

        def build(bm):
            bmesh.ops.create_uvsphere(bm, u_segments=40 if fuzz else 20, v_segments=26 if fuzz else 12, radius=1.0)
            for v in bm.verts:
                k = 1 + (r.uniform(-0.0016, 0.0024) / min(rad) if fuzz else 0); v.co = Vector((v.co.x * rad[0], v.co.y * rad[1], v.co.z * rad[2])) * k
        o = V.mesh_obj(f"{self.name}_b{len(self.meshes)}", build, mat); o.parent = part; o.location = c; self.meshes.append(o); return o

    def ear(self, part, p, n, s, spin):
        o = new_obj(f"{self.name}_e{len(self.meshes)}", EAR, part, Matrix.Translation(p) @ basis_z(n.normalized(), spin) @ Matrix.Scale(s, 4)); self.meshes.append(o)

    def _dirs(self, n):
        for i in range(n):                          # an even spread (golden spiral), jittered
            u = 1 - 2 * (i + 0.5) / n; a = i * 2.39996 + self.r.uniform(-0.2, 0.2); q = math.sqrt(1 - u * u)
            yield Vector((q * math.cos(a), q * math.sin(a), u))

    def coat(self, part, n, c, rad, s):
        for d in self._dirs(n):
            if part is self.head and d.y < -0.8 and abs(d.x) < 0.52: continue      # leave the eyes and the mouth free
            p = c + Vector((d.x * rad[0], d.y * rad[1], d.z * rad[2])); self.ear(part, p, d + Vector([self.r.uniform(-0.35, 0.35) for _ in range(3)]), s * self.r.uniform(0.85, 1.25), self.r.uniform(0, 6.28))

    def plates(self, part, n, c, rad, s):
        for d in self._dirs(n):
            if part is self.head and d.y < -0.8 and abs(d.x) < 0.52: continue
            o = V.mesh_obj(f"{self.name}_p{len(self.meshes)}", cube, self.r.choice((RUST, RUST, RUST2)), smooth=False); o.parent = part
            q = basis_z((d + Vector([self.r.uniform(-0.3, 0.3) for _ in range(3)])).normalized(), self.r.uniform(0, 6.28))
            o.matrix_basis = Matrix.Translation(c + Vector((d.x * rad[0], d.y * rad[1], d.z * rad[2]))) @ q @ Matrix.Diagonal((s * self.r.uniform(0.02, 0.055), s * self.r.uniform(0.015, 0.04), 0.004, 1))
            self.meshes.append(o)

    def pose(self, t, loc, yaw, walk=0.0, amp=0.45, arms=None, head=(0, 0, 0), lean=0.0, roll=0.0, hop=0.0, squash=0.0, tumble=0.0):
        """walk: phase in radians; amp 0 = standing. arms: ((forward, out), (forward, out)) in radians. head: (pitch, yaw, tilt)"""
        w = walk
        self.root.location = loc; self.root.rotation_euler = (0, 0, yaw)
        a, b, m = lean, lean + tumble, 0.2                # a tumble turns about its middle, not its feet
        self.body.location = (0, m * (math.sin(b) - math.sin(a)), hop + abs(math.cos(w)) * 0.012 * (amp > 0) + m * (math.cos(a) - math.cos(b))); self.body.rotation_euler = (b, roll + math.sin(w) * 0.12 * (amp > 0), 0)
        self.body.scale = (1 + squash * 0.5, 1 + squash * 0.5, 1 - squash)
        self.legs[0].rotation_euler = (math.sin(w) * amp, 0, 0); self.legs[1].rotation_euler = (-math.sin(w) * amp, 0, 0)
        if arms is None: arms = ((-math.sin(w) * 0.6 * amp, 0.25), (math.sin(w) * 0.6 * amp, 0.25))
        for i, (fw, outw) in enumerate(arms): self.arms[i].rotation_euler = (-fw, outw if i == 0 else -outw, 0)
        self.head.rotation_euler = (head[0], head[2], head[1])
        for o in (self.root, self.body, *self.legs, *self.arms, self.head):
            o.keyframe_insert("rotation_euler", frame=t)
        for o in (self.root, self.body): o.keyframe_insert("location", frame=t)
        self.body.keyframe_insert("scale", frame=t)

    def visible(self, spans):
        """spans: [(first, last)] frames it is shown; stepped keys only where it changes"""
        on = lambda t: any(a <= t <= b for a, b in spans)
        fr = [t for t in range(END + 1) if t == 0 or on(t) != on(t - 1)]
        for o in self.meshes:
            for t in fr: o.hide_render = not on(t); o.keyframe_insert("hide_render", frame=t)

    def pieces(self, planes):
        """its mesh (rest pose, metres, feet at the origin) cut along planes [(point, normal)] into chunks: objects with their centre as origin"""
        bpy.context.view_layer.update(); inv = self.root.matrix_world.inverted(); mats, bm = [], bmesh.new()
        for o in self.meshes:
            me = o.data.copy(); me.transform(Matrix.Scale(BS, 4) @ inv @ o.matrix_world); m = o.data.materials[0]
            if m not in mats: mats.append(m)
            for p in me.polygons: p.material_index = mats.index(m)
            bm.from_mesh(me); bpy.data.meshes.remove(me)
        parts = [bm]
        for p, n in planes:
            nxt = []
            for b in parts:
                for keep in (True, False):
                    c = b.copy(); g = c.verts[:] + c.edges[:] + c.faces[:]
                    bmesh.ops.bisect_plane(c, geom=g, plane_co=p, plane_no=n, clear_outer=keep, clear_inner=not keep)
                    ed = [e for e in c.edges if e.is_boundary and all(abs((v.co - p).dot(n)) < 1e-5 for v in e.verts)]
                    if ed: bmesh.ops.triangle_fill(c, edges=ed, use_beauty=True)
                    if len(c.verts) > 60: nxt.append(c)
                    else: c.free()
                b.free()
            parts = nxt
        out = []
        for i, b in enumerate(parts):
            c = sum((v.co for v in b.verts), Vector()) / len(b.verts); bmesh.ops.translate(b, verts=b.verts, vec=-c)
            me = bpy.data.meshes.new(f"{self.name}_cut{i}"); b.to_mesh(me); b.free()
            for m in mats: me.materials.append(m)
            out.append((new_obj(f"{self.name}_cut{i}", me), c))
        return out


def fly(o, p0, v, t0, rest, rot0=(0, 0, 0), spin=(8, 5, 3), scale=1.0, bounce=0.3, before=False):
    """ballistic flight from p0 at frame t0 (v in m/s), bounces and settles at height `rest`; hidden before t0. Keys only while it moves."""
    o.rotation_mode = "XYZ"; o.scale = (scale,) * 3
    o.hide_render = True; o.keyframe_insert("hide_render", frame=0); o.hide_render = False; o.keyframe_insert("hide_render", frame=t0)
    p, v, r, w = Vector(p0), Vector(v), Vector(rot0), Vector(spin); dt = 1 / 30; tr = {}
    for t in range(t0, END + 1):
        o.location = p; o.rotation_euler = r; o.keyframe_insert("location", frame=t); o.keyframe_insert("rotation_euler", frame=t); tr[t] = p.copy()
        v.z -= 9.8 * dt; p = p + v * dt; r = r + w * dt
        if p.z < rest:
            p.z = rest; v = Vector((v.x * 0.55, v.y * 0.55, -v.z * bounce)); w *= 0.5
            if abs(v.z) < 0.35 and v.length < 0.4: break
        if p.y > WY - 0.12: p.y = WY - 0.12; v.y *= -0.3
    last = tr[max(tr)]
    for t in range(END + 1): tr.setdefault(t, last if t > t0 else Vector(p0))
    return tr


B_, A_, C_, D_ = Bear("Bear", "fur"), Bear("EarBear", "ears"), Bear("MetalBear", "metal"), Bear("NewBear", "suk")

# ---------------------------------------------------------------- ears that sprout on him: points on his skin, riding the nearest bone
def skin_points(n):
    pts = []; r = random.Random(5)
    hb = H.rig.matrix_world @ H.bone("Head").head
    for o in H.meshes:
        mw = o.matrix_world; nm = mw.to_3x3().inverted().transposed(); names = {g.index: g.name for g in o.vertex_groups}
        me = o.data
        for p in me.polygons:
            mat = me.materials[p.material_index].name if me.materials else ""
            if "hair" in mat: continue
            c = mw @ p.center; a = p.area
            q = c - hb
            if q.z > 0.13: continue
            if q.z > 0 and q.y < -0.03 and 0.045 < q.z < 0.115 and abs(q.x) < 0.06: continue            # eyes stay visible
            if c.z < 0.12: continue
            v = me.vertices[p.vertices[0]]; gs = [(g.weight, names.get(g.group)) for g in v.groups if names.get(g.group) in H.rig.data.bones]
            if gs: pts.append((c, (nm @ p.normal).normalized(), max(gs)[1], a * (2.2 if q.z > -0.1 else 1.0)))
    out = []
    ws = [p[3] for p in pts]
    while len(out) < n:
        p = r.choices(pts, ws)[0]
        if all((p[0] - q[0]).length > 0.046 for q in out): out.append(p)
    return out


GROWN = []
for i, (c, n, bone, _) in enumerate(skin_points(170)):
    head = c.z > 1.5
    o = new_obj(f"Grown{i}", EAR); o.rotation_mode = "QUATERNION"
    o.location = c + n * 0.004; o.rotation_quaternion = basis_z(n, rng.uniform(0, 6.28)).to_quaternion()
    s = rng.uniform(0.8, 1.1) if head else rng.uniform(0.95, 1.45)
    K.attach(o, H.rig, bone)
    t0 = GROW0 + int((GROW1 - GROW0 - 14) * rng.random() ** 0.8)
    for t, k in ((0, 0.001), (t0, 0.001), (t0 + 5, 1.25), (t0 + 9, 0.92), (t0 + 13, 1.0)): o.scale = (s * k,) * 3; o.keyframe_insert("scale", frame=t)
    for t, h in ((0, True), (t0, False), (BURST, True)): o.hide_render = h; o.keyframe_insert("hide_render", frame=t)
    GROWN.append((o, s))

# ---------------------------------------------------------------- Sukuna's moves
CB, CK = M.contact("mc_block_r", "anime"), M.contact("mc_roundhouse_r", "anime")


def rot(p, bone, axis, ang):
    loc, q, sc = p[bone]; return {**p, bone: (loc, q @ Quaternion(axis, ang), sc)}


SB0 = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1),
       (L.clip(A["Idle_FoldArms_Loop"], 0, loop=True), lambda t: env(t, -9, -8, SHRIEK - 2, SHRIEK + 8)),
       (L.clip(A["mc_guard_box_loop"], 0, loop=True), lambda t: env(t, BURST + 16, BURST + 24, CUT_C + 14, CUT_C + 30))]
down = lambda t: rot(rot(L.pose_at(SB0, t), "neck_01", (1, 0, 0), 0.5), "spine_03", (1, 0, 0), 0.12)
SB = SB0 + [
    (down, lambda t: env(t, 58, 74, DANCE1 - 6, DANCE1 + 10)),
    (L.clip(A["hk_react_face"], SHRIEK + 8), lambda t: env(t, SHRIEK + 6, SHRIEK + 9, SHRIEK + 22, SHRIEK + 30)),
    (L.clip(A["hk_x_block"], SHRIEK + 22, speed=0.45), lambda t: env(t, SHRIEK + 20, SHRIEK + 30, 342, 356)),
    (down, lambda t: env(t, 350, 362, BURST - 12, BURST - 6)),
    (L.clip(A["Spell_Simple_Enter"], BURST - 12), lambda t: env(t, BURST - 13, BURST - 9, BURST - 2, BURST)),
    (L.clip(A["Spell_Simple_Shoot"], BURST - 2), lambda t: env(t, BURST - 2, BURST, BURST + 12, BURST + 20)),
    (L.clip(A["mc_block_r@anime"], BLOCK - CB), lambda t: env(t, BLOCK - CB, BLOCK - CB + 6, BLOCK + 10, BLOCK + 18)),
    (L.clip(A["mc_roundhouse_r@anime"], KICK - CK), lambda t: env(t, KICK - CK - 1, KICK - CK + 7, KICK + 14, KICK + 26)),
    (L.clip(A["Spell_Simple_Shoot"], CUT_C - 5), lambda t: env(t, CUT_C - 9, CUT_C - 5, CUT_C + 10, CUT_C + 20)),
    (L.clip(A["Spell_Simple_Enter"], FL0 - 14), lambda t: env(t, FL0 - 15, FL0 - 11, FL0, FL0 + 1)),
    (L.clip(A["Spell_Simple_Shoot"], FL0, loop=True, speed=1.6), lambda t: env(t, FL0, FL0 + 1, FL[-1] + 8, FL[-1] + 20)),
    (L.clip(A["Idle_TalkingPhone_Loop"], TOUCH, loop=True), lambda t: env(t, TOUCH, TOUCH + 14, END + 5, END + 6)),
]
TRACK = ["RightHand", "LeftHand", "Hips", "Head", "Spine2", "LeftFoot", "RightFoot", "LeftLeg", "RightLeg", "RightToeBase", "RightForeArm", "LeftForeArm"]
if "mixamorig:LeftHandMiddle2" in H.bname: TRACK.append("LeftHandMiddle2")
TRACK = [b for b in TRACK if "mixamorig:" + b in H.bname]
H.drive(SB, lambda t: (0, 0, 0, FACE_R), END, track=TRACK)
HT = H.track; SH = HT["Head"]
_hand = HT.get("LeftHandMiddle2", HT["LeftHand"])
HAND = {t: _hand[t] + Vector((0.1, 0, 0.01)) for t in range(END + 1)}

# ---------------------------------------------------------------- where the bears are
def path(keys, t):
    """keys: [(frame, point)] -> eased only at the ends of each leg's stop; straight, steady walking between"""
    if t <= keys[0][0]: return Vector(keys[0][1])
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b: return Vector(p).lerp(Vector(q), (t - a) / max(1, b - a))
    return Vector(keys[-1][1])


shin = (HT["RightLeg"][HUG0 + 20] + HT["RightFoot"][HUG0 + 20]) / 2; shin.z = 0
hug_dir = Vector((0.45, -0.89, 0)).normalized()
HUG_P = shin + hug_dir * 0.125
WATCH = Vector((2.15, 0.75, 0))                                    # where it stands and watches the fight
A_END = Vector((1.75, 0.1, 0))
B_KEYS = [(0, (2.0, -0.75, 0)), (66, HUG_P + Vector((0.22, -0.2, 0))), (HUG0, HUG_P), (HUG1, HUG_P), (DANCE0, (0.62, -0.42, 0)), (DANCE1, (0.62, -0.42, 0)), (TOUR1 - 6, WATCH)]
A_KEYS = [(DANCE1 - 10, (3.15, 0.25, 0)), (TOUR1, A_END)]
BP = {t: path(B_KEYS, t) for t in range(END + 1)}; AP = {t: path(A_KEYS, t) for t in range(END + 1)}
NOOK = Vector((8.6, 1.9, 0)); D_P = NOOK + Vector((0.2, 0, 0)); B_NOOK = NOOK + Vector((0.0, -0.06, 0))
for t in range(BLACK0 + 4, END + 1): BP[t] = B_NOOK.copy()
YAW = {"B": {}, "A": {}}


def yaw_track(P, faces, lag=0.2):
    """turns smoothly towards where it walks, or towards faces(t) when it stands"""
    y, out = None, {}
    for t in range(END + 1):
        d = faces(t)
        if d is None: d = P[min(END, t + 2)] - P[max(0, t - 2)]
        want = K.face(d.x, d.y) if d.length > 1e-4 else (y or 0.0)
        if y is None or t == BLACK0 + 4: y = want
        y += ((want - y + PI) % (2 * PI) - PI) * lag; out[t] = y
    return out


def b_face(t):
    if t > BLACK0 + 3: return Vector((0.9, -0.25, 0)) if t < PRESS + 10 else Vector((0.4, -1, 0))
    if HUG0 - 6 <= t <= HUG1 + 14: return shin - BP[t]
    if DANCE0 - 4 <= t < DANCE1: return Vector((-0.5, -0.9, 0))
    if TOUR1 - 6 <= t < WAVE0 - 20: return Vector((-1, -0.35, 0))
    if t >= WAVE0 - 20: return Vector((-0.55, -1, 0))
    return None


YB = yaw_track(BP, b_face)
YA = yaw_track(AP, lambda t: Vector((-1, -0.45, 0)) if t < TOUR1 + 8 else Vector((-1, -0.3, 0)), 0.15)


def phases(P, stride=0.055):
    ph, out = 0.0, {}
    for t in range(END + 1):
        d = (P[t] - P[t - 1]).length if t and t != BLACK0 + 4 else 0
        ph += min(d, 0.2) / stride; out[t] = (ph, clamp(d / 0.006))
    return out


FB, FA = phases(BP), phases(AP)
# ---- the builder bear
for t in range(END + 1):
    w, moving = FB[t]; hug = env(t, HUG0 - 6, HUG0 + 6, HUG1 - 4, HUG1 + 6); dn = env(t, DANCE0, DANCE0 + 6, DANCE1 - 6, DANCE1)
    wv = env(t, WAVE0, WAVE0 + 8, BLACK0 - 2, BLACK0) + env(t, 10, 18, 40, 50) * 0.9
    pr = env(t, BLACK1, BLACK1 + 1, PRESS + 6, PRESS + 16); clapk = env(t, EYES - 6, EYES, END + 5, END + 6)
    al = [-math.sin(w) * 0.5 * moving, 0.3]; ar = [math.sin(w) * 0.5 * moving, 0.3]
    mixa = lambda a, b, k: [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]
    al, ar = mixa(al, (1.45, -0.35), hug), mixa(ar, (1.45, -0.35), hug)
    q = t * 0.42
    al, ar = mixa(al, (0.6 + 0.5 * math.sin(q), 1.7 + 0.7 * math.sin(q)), dn), mixa(ar, (0.6 - 0.5 * math.sin(q), 1.7 - 0.7 * math.sin(q)), dn)
    ar = mixa(ar, (0.5, 2.35 + 0.4 * math.sin(t * 0.75)), wv)
    up = 1.5 + 0.65 * sm((t - PRESS + 16) / 14)
    al, ar = mixa(al, (up, -0.25), pr), mixa(ar, (up, -0.25), pr)
    cl = 0.35 + 0.45 * math.sin(t * 0.9)
    al, ar = mixa(al, (1.35, -cl), clapk), mixa(ar, (1.35, -cl), clapk)
    hd = (-0.42 * hug - 0.12 * wv + 0.05 * math.sin(t * 0.09), 0.12 * math.sin(t * 0.05), 0.28 * hug * math.sin(t * 0.16) + 0.25 * dn * math.sin(q) + 0.22 * wv + 0.18 * env(t, SHRED + 20, SHRED + 30, WAVE0, WAVE0 + 8))
    B_.pose(t, BP[t], YB[t], w, 0.5 * moving, (al, ar), hd, lean=0.05 * hug, roll=0.16 * dn * math.sin(q) + 0.05 * hug * math.sin(t * 0.16),
            hop=0.05 * dn * abs(math.sin(q)) + 0.035 * clapk * abs(math.sin(t * 0.45)) + 0.012 * pr * abs(math.sin(t * 0.2)))
B_.visible([(0, BLACK0 + 1), (BLACK1 + 1, END)])
# ---- SCP-1048-A
SCR = lambda t: env(t, SHRIEK, SHRIEK + 4, SHRIEK_E - 8, SHRIEK_E) + env(t, FL0 - 22, FL0 - 16, 9998, 9999)
for t in range(END + 1):
    w, mv = FA[t]; k = SCR(t); j = 0.05 * k * math.sin(t * 2.9)
    A_.pose(t, AP[t], YA[t], w, 0.5 * mv, ((0.2 + 0.4 * k - 0.4 * mv * math.sin(w), 0.35 + 1.0 * k + j), (0.2 + 0.4 * k + 0.4 * mv * math.sin(w), 0.35 + 1.0 * k - j)),
            (-0.3 * k + 0.05 * math.sin(t * 0.11), 0.1 * math.sin(t * 0.07) + j, 0.08 * math.sin(t * 0.13) + j), lean=0.12 * k, hop=0.004 * k * math.sin(t * 2.3))
    ms = 1 + 0.5 * k * (1 + 0.15 * math.sin(t * 2.1)); A_.mouth.scale = (ms, 1, ms * (1 + 0.3 * k)); A_.mouth.keyframe_insert("scale", frame=t)
A_.visible([(DANCE1 - 10, SHRED + 3)])

# ---- SCP-1048-C: crouch, leap into his guard, off the wall, leap into the kick, up again, leap into Dismantle
def arc(p, q, a, b, h, t):
    u = (t - a) / (b - a); return Vector(p).lerp(Vector(q), u) + ZV * (4 * h * u * (1 - u))


GUARD_P = (HT["RightForeArm"][BLOCK] + HT["RightHand"][BLOCK]) / 2 + Vector((0.15, -0.02, 0))
foot = HT.get("RightToeBase", HT["RightFoot"])
KICK_P = foot[KICK].lerp(HT["RightFoot"][KICK], 0.4) + Vector((0.12, 0, 0.0))
C0 = Vector((3.0, -0.35, 0)); C_WALL = Vector((1.5, WY - 0.3, 1.45)); C_L1 = Vector((2.65, -0.05, 0)); C_L2 = Vector((2.5, -0.35, 0)); CUT_P = Vector((0.85, -0.02, 1.15))
C1 = Vector((2.3, -0.3, 0)); C_L1b = Vector((2.45, -0.55, 0))
MIDB = Vector((0, 0, 0.165))                                        # its middle: contacts are measured there
CP = {}; CR = {}                                                    # feet point and tumble (roll angle)
for t in range(END + 1):
    if t < C_WAKE: p, r = C0 + Vector((0.6, 0, 0)), 0
    elif t < LEAP1 - 3: p, r = (C0 + Vector((0.6, 0, 0))).lerp(C1, (t - C_WAKE) / (LEAP1 - 3 - C_WAKE)), 0
    elif t < LEAP1: p, r = C1, 0
    elif t <= BLOCK: p, r = arc(C1, GUARD_P - MIDB, LEAP1, BLOCK, 0.18, t), 0
    elif t <= WALL: p, r = arc(GUARD_P - MIDB, C_WALL - MIDB, BLOCK, WALL, 0.25, t), -2 * PI * sm((t - BLOCK) / (WALL - BLOCK))
    elif t <= LAND1: p, r = arc(C_WALL - MIDB, C_L1, WALL, LAND1, 0.12, t), 0
    elif t <= LEAP2: p, r = C_L1.lerp(C_L1b, sm((t - LAND1 - 2) / (LEAP2 - LAND1 - 5))), 0
    elif t <= KICK: p, r = arc(C_L1b, KICK_P - MIDB, LEAP2, KICK, 0.15, t), 0
    elif t <= LAND2: p, r = arc(KICK_P - MIDB, C_L2, KICK, LAND2, 0.35, t), -4 * PI * (t - KICK) / (LAND2 - KICK)
    elif t < LEAP3: p, r = C_L2 + Vector((0.35 * (1 - math.exp(-(t - LAND2) / 5)), 0, 0)), 0
    else: p, r = arc(C_L2 + Vector((0.35, 0, 0)), CUT_P - MIDB, LEAP3, CUT_C, 0.12, min(t, CUT_C)), 0
    CP[t], CR[t] = Vector(p), r
FC = phases(CP, 0.05)
for t in range(END + 1):
    air = (LEAP1 <= t <= LAND1) or (LEAP2 <= t <= LAND2) or t >= LEAP3
    crouch = env(t, LEAP1 - 6, LEAP1 - 2, LEAP1 - 1, LEAP1 + 1) + env(t, LAND1 - 1, LAND1 + 1, LAND1 + 3, LAND1 + 7) + env(t, LEAP2 - 5, LEAP2 - 2, LEAP2 - 1, LEAP2 + 1) + \
        env(t, LAND2 - 1, LAND2 + 1, LAND2 + 6, LAND2 + 12) + env(t, LEAP3 - 6, LEAP3 - 2, LEAP3 - 1, LEAP3 + 1)
    jerk = 0.25 * env(t, LAND2 + 4, LAND2 + 8, LEAP3 - 6, LEAP3 - 3) * math.sin(t * 1.9)
    a = 1.0 if air else 0.0
    tgt = Vector((-1, 0.0, 0)) if not BLOCK < t < WALL else Vector((-0.5, -1, 0))
    w, mv = FC[t]
    C_.pose(t, CP[t], K.face(tgt.x, tgt.y), w, 0.0 if air else 0.6 * mv, ((1.9 * a + 0.5 * (1 - a) + jerk, 0.5), (1.9 * a + 0.5 * (1 - a) - jerk, 0.5)),
            (-0.35 * a - 0.2 * crouch, jerk, jerk), lean=0.55 * a + 0.25 * crouch, tumble=CR[t], squash=0.25 * clamp(crouch))
C_.visible([(C_WAKE, CUT_C - 1)])
CMID = {t: CP[t] + MIDB for t in CP}

# ---------------------------------------------------------------- the cuts: C in two halves; A into chunks and a rain of ears
YC = K.face(-1, 0)
RC = Matrix.Rotation(YC, 3, "Z"); TRK = {}
for i, (o, c) in enumerate(C_.pieces([(Vector((0, 0, 0.165)), Vector((1, 0, 0.12)).normalized())])):
    side = 1 if c.x > 0 else -1; p = CP[CUT_C] + RC @ c                  # its +X (left) half is on world -Y or +Y
    sgn = 1 if (RC @ Vector((side, 0, 0))).y > 0 else -1
    TRK[f"Chalf{i}"] = fly(o, p, (-2.7, 1.25 * sgn, 0.7), CUT_C, 0.05, (0, 0, YC), (sgn * 7, 3, sgn * 2))
RA = Matrix.Rotation(YA[SHRED], 3, "Z")
pl = [(Vector((0, 0, 0.17)), Vector((0.35, 0, 1)).normalized()), (Vector((0, 0, 0.25)), Vector((-0.4, 0, 1)).normalized()), (Vector((0, 0, 0.12)), Vector((1, 0, 0.25)).normalized())]
for i, (o, c) in enumerate(A_.pieces(pl)):
    p = AP[SHRED] + RA @ c; v = Vector((rng.uniform(1.5, 2.4), rng.uniform(-0.4, 0.3), rng.uniform(1.5, 3.0)))
    TRK[f"Achunk{i}"] = fly(o, p, v, SHRED + 4, 0.04, (0, 0, YA[SHRED]), [rng.uniform(-9, 9) for _ in range(3)])
for i in range(46):
    o = new_obj(f"RainEar{i}", EAR); d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
    fly(o, AP[SHRED] + Vector((0, 0, 0.17)) + d * 0.08, (d.x * 1.3 + 0.35, d.y * 1.3, 2.2 + rng.uniform(0, 2.6)), SHRED + rng.choice((0, 2, 4, 7, 10)), 0.008,
        [rng.uniform(0, 6) for _ in range(3)], [rng.uniform(-14, 14) for _ in range(3)], rng.uniform(0.6, 1.0))
S.frame_set(BURST - 1); bpy.context.view_layer.update()
for i, (g, s) in enumerate(GROWN):
    mw = g.matrix_world; p = mw.translation.copy(); d = p - HT["Spine2"][BURST]; d.z *= 0.3; d = d.normalized() if d.length > 1e-3 else Vector((1, 0, 0))
    fly(new_obj(f"Shed{i}", EAR), p, d * rng.uniform(1.0, 2.6) + ZV * rng.uniform(0.2, 1.8), BURST, 0.012, mw.to_euler(), [rng.uniform(-14, 14) for _ in range(3)], mw.to_scale().x)

# ---------------------------------------------------------------- slashes, sparks, the shriek
sl_m, sl_s = V.emit_mat("Slash", (1.0, 0.22, 0.17), transparent_edges=True); sl_s.default_value = 12
SLASH = {}


def slash(name, rel, p1, tilt, length=0.6, p0=None, fly_=FLY):
    """an invisible-blade cut: born at his hand at `rel`, lands on p1 after FLY frames, then vanishes"""
    o = V.mesh_obj(name, cube, sl_m, smooth=False); o.rotation_mode = "QUATERNION"
    p0 = HAND[rel] if p0 is None else p0; d = (p1 - p0).normalized()
    a = Vector((0, math.cos(tilt), math.sin(tilt))); a = (a - d * a.dot(d)).normalized(); n = d.cross(a)
    o.rotation_quaternion = Matrix((a, n, d)).transposed().to_quaternion()
    for t in range(rel - 1, rel + fly_ + 5):
        k = t - rel; on = 0 <= k <= fly_ + 3
        o.location = p0.lerp(p1, clamp(k / fly_)); o.scale = (length * (0.6 + 0.4 * clamp(k / fly_)) * (1 - 0.25 * max(0, k - fly_)), 0.004, 0.03); o.hide_render = not on
        for c in ("location", "scale", "hide_render"): o.keyframe_insert(c, frame=t)
    o.hide_render = True; o.keyframe_insert("hide_render", frame=0)
    SLASH[name] = (rel, p0, p1)


slash("SlashC", CUT_C - FLY, CUT_P, PI / 2 - 0.12, 0.8)
for i, f in enumerate(FL): slash(f"SlashA{i}", f, AP[f] + Vector((0, 0, 0.12 + 0.05 * (i % 4))), (0.5, -0.6, 1.1, -0.2, 0.35)[i], 0.75)
for i in range(9):                               # he cuts his own skin clean: thin arcs sweep close around him
    z = 0.35 + 1.3 * i / 8; a = i * 2.4; c = Vector((HT["Hips"][BURST].x, HT["Hips"][BURST].y, z)); e = Vector((math.cos(a), math.sin(a) * 0.8, 0))
    slash(f"SlashS{i}", BURST - 3 + i % 4, c + e * 0.42 + Vector((0, 0, 0.1)), 0.5 * (-1) ** i, 0.55, c + e * 0.2 - Vector((0, 0, 0.1)), 2)
fl_ = bpy.data.lights.new("Flash", "POINT"); fl_.shadow_soft_size = 0.4; flo = bpy.data.objects.new("Flash", fl_); S.collection.objects.link(flo)
FLASHES = [(BURST, HT["Spine2"][BURST] + Vector((0.5, -0.9, 0)), 260, RED), (BLOCK, GUARD_P + Vector((0.1, -0.3, 0)), 160, (1, 0.6, 0.25)), (KICK, KICK_P + Vector((0.1, -0.3, 0)), 200, (1, 0.6, 0.25)),
           (CUT_C, CUT_P + Vector((0, -0.5, 0)), 260, RED), (SHRED, AP[SHRED] + Vector((0, -0.5, 0.4)), 120, RED), (SHRED + 7, AP[SHRED] + Vector((0, -0.5, 0.4)), 140, RED)]
for t in range(END + 1):
    act = [f for f in FLASHES if 0 <= t - f[0] < 14]
    if act: f = act[-1]; flo.location = f[1] + Vector((0, 0, 0.35)); fl_.color = f[3]; fl_.energy = 0.45 * f[2] * math.exp(-(t - f[0]) / 3)
    else: fl_.energy = 0
    flo.keyframe_insert("location", frame=t); fl_.keyframe_insert("energy", frame=t); fl_.keyframe_insert("color", frame=t)
K.constant(flo); K.constant(fl_)
spk, spk_s = V.emit_mat("Spark", (1.0, 0.55, 0.18)); spk_s.default_value = 14
for h, p, n in ((BLOCK, GUARD_P, 26), (KICK, KICK_P, 30), (CUT_C, CUT_P, 26), (WALL, C_WALL, 12)):
    for i in range(n):
        o = V.mesh_obj(f"Spk{h}_{i}", V.sphere(1.0, 6), spk); d = Vector((rng.gauss(0.3, 1), rng.gauss(-0.2, 1), rng.gauss(0.3, 1))).normalized(); v = d * rng.uniform(1.5, 4.5); life = rng.randint(6, 13)
        for t in range(h, h + life + 1):
            u = (t - h) / 30; o.location = p + v * u - ZV * 4.9 * u * u; s = 0.007 * (1 - (t - h) / life) + 1e-4; o.scale = (s,) * 3
            o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t)
        for t, hd in ((0, True), (h, False), (h + life, True)): o.hide_render = hd; o.keyframe_insert("hide_render", frame=t)
RINGS = [SHRIEK + 2 + 9 * k for k in range(8)] + [FL0 - 16, FL0 - 8]
for k, t0 in enumerate(RINGS):                   # the shriek: pale red rings running out past him (pain within 10 m, ears within 5 m)
    m, s_ = V.emit_mat(f"Ring{k}", (1.0, 0.3, 0.25), transparent_edges=True)
    o = V.mesh_obj(f"Ring{k}", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=72, radius1=1.0, radius2=1.0, depth=1.0), m)
    for t in range(t0, t0 + 27):
        u = (t - t0) / 26; p = AP[t0] + Vector((0, 0, 0.24 + 0.35 * u)); o.location = p; r = 0.12 + 3.6 * u; o.scale = (r, r, 0.018 + 0.05 * u); s_.default_value = 1.9 * (1 - u) ** 1.5
        o.keyframe_insert("location", frame=t); o.keyframe_insert("scale", frame=t); s_.keyframe_insert("default_value", frame=t)
    for t, hd in ((0, True), (t0, False), (t0 + 26, True)): o.hide_render = hd; o.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- the end: a dark corner, the new bear, his ear
box("Crate1", NOOK + Vector((0.75, 0.75, 0.35)), (0.7, 0.6, 0.7), K.pbr("Crate", (0.09, 0.06, 0.035), 0.8)); box("Crate2", NOOK + Vector((-0.7, 0.9, 0.25)), (0.6, 0.5, 0.5), bpy.data.materials["Crate"])
for nm, loc, e, c, sz in (("NookKey", (-0.5, -1.1, 1.3), 20, (1.0, 0.78, 0.55), 0.25), ("NookRim", (0.7, 0.7, 0.9), 10, (1.0, 0.12, 0.08), 0.2)):
    ld = bpy.data.lights.new(nm, "POINT"); ld.color = c; ld.shadow_soft_size = sz; o = bpy.data.objects.new(nm, ld); S.collection.objects.link(o); o.location = NOOK + Vector(loc)
    ld.energy = 0; ld.keyframe_insert("energy", frame=0); ld.keyframe_insert("energy", frame=FINAL - 2)
    for t in range(FINAL - 1, END + 1):
        ld.energy = e * (1 - 0.35 * env(t, EYES - 4, EYES, EYES + 6, EYES + 14)) * (0.92 + 0.08 * math.sin(t * 0.8)); ld.keyframe_insert("energy", frame=t)
Y_D0, Y_D1 = K.face(-0.75, -0.65), K.face(-0.08, -1)
for t in range(END + 1):
    if t < FINAL - 1: D_.pose(t, D_P, Y_D0, amp=0) if t == 0 else None; continue
    wake = sm((t - EYES) / 6); tn = sm((t - TURN) / 7); bump = math.exp(-max(0, t - PRESS) / 4) if t >= PRESS else 0; tw = 0.12 * wake * math.sin(t * 2.7) * math.exp(-(t - EYES) / 9) if t >= EYES else 0
    D_.pose(t, D_P, Y_D0 + (Y_D1 - Y_D0) * tn, amp=0, arms=((0.1 + 1.0 * tn + tw, 0.2 + 0.15 * tn), (0.1 + 1.0 * tn - tw, 0.2 + 0.15 * tn)), head=(0.42 * (1 - wake) - 0.08 * tn + tw, 0.05 * bump, 0.12 * bump + tw + 0.2 * tn), lean=0.1 * (1 - wake) + 0.08 * tn, roll=0.06 * bump)
    D_.eye_s.default_value = 5 * wake; D_.eye_s.keyframe_insert("default_value", frame=t)
    ms = 1 + 0.6 * sm((t - TURN - 14) / 10); D_.mouth.scale = (ms, 1, ms); D_.mouth.keyframe_insert("scale", frame=t)
stolen = new_obj("StolenEar", EAR)               # his ear: carried up in both paws and pressed onto its head
S.frame_set(PRESS); bpy.context.view_layer.update()
EAR_D = D_.head.matrix_world @ Vector((-0.084, -0.02, 0.075)); EAR_B = B_NOOK + Vector((0.09, -0.02, 0.17))
hd_inv = D_.head.matrix_world.copy()
for t in range(FINAL - 1, END + 1):
    S.frame_set(t); bpy.context.view_layer.update()
    u = sm((t - PRESS + 16) / 14); p = EAR_B.lerp(EAR_D, u) + ZV * 0.03 * math.sin(PI * u)
    if t > PRESS: p = D_.head.matrix_world @ (hd_inv.inverted() @ EAR_D)
    n = Vector((-0.25, -1, 0.05)) if t <= PRESS else (D_.head.matrix_world.to_3x3() @ (hd_inv.to_3x3().inverted() @ Vector((-0.25, -1, 0.05))))
    stolen.rotation_mode = "QUATERNION"; stolen.matrix_world = Matrix.Translation(p) @ basis_z(n.normalized(), 0) @ Matrix.Scale(1.15, 4)
    for c in ("location", "rotation_quaternion", "scale"): stolen.keyframe_insert(c, frame=t)
for t, h in ((0, True), (FINAL - 1, False)): stolen.hide_render = h; stolen.keyframe_insert("hide_render", frame=t)

# ---------------------------------------------------------------- cameras
TOP = Vector((0, 0, 0.34)); HEADP = Vector((0, 0, 0.26))
spts = lambda k: [SH[k] + ZV * 0.2, SH[k] - ZV * 0.75]
bpts = lambda P: (lambda k: [P[k], P[k] + TOP, P[k] + Vector((0.14, 0, 0.15)), P[k] - Vector((0.14, 0, -0.15))])
pool = lambda t, f, w=6: fk.pool(t, f, END, w)
JIT = lambda t, k: k * Vector((math.sin(t * 2.7), 0, math.sin(t * 2.1)))


def override(i, t, u, loc, look):
    kind, lens = SHOTS[i][1], SHOTS[i][2]; f0 = SHOTS[i][0]; f1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else END; ul = (t - f0) / max(1, f1 - f0)
    if kind == "walkin": c = BP[t] + ZV * 0.24; return c + Vector((0.55 - 0.1 * ul, -0.95, 0.02 + 0.03 * ul)), c + Vector((-0.12, 0, 0.12))
    if kind == "down": return SH[t] + Vector((0.95 - 0.15 * ul, -0.85, -0.42)), SH[t] + Vector((0.05, 0, -0.08))
    if kind == "hug": c = HUG_P + ZV * 0.26; return c + Vector((-1.0 + 0.7 * ul, -0.75 - 0.2 * ul, 0.1)), c + Vector((-0.02, 0.03, 0.06))
    if kind == "dance": return fk.fit(pool(t, lambda k: spts(k) + [BP[DANCE0], Vector((0, 0, 0.05))]), lens, -0.15 + 0.2 * u, -0.35, my=0.78)
    if kind == "tour": c = Vector((2.35 - 0.2 * ul, 0.35, 0.2)); return c + Vector((-0.75 - 0.15 * ul, -1.75 + 0.25 * ul, 0.12)), c + ZV * 0.05
    if kind == "shriek": c = AP[t] + ZV * 0.24; return c + Vector((-0.55, -0.62 + 0.14 * ul, 0.02)) + JIT(t, 0.004 * SCR(t)), c + JIT(t, 0.005 * SCR(t))
    if kind == "sprout": return SH[t] + Vector((1.15 - 0.2 * ul, -1.25 + 0.12 * ul, -0.25)), SH[t] + Vector((0.08, 0, -0.27))
    if kind == "rings": return fk.fit(pool(t, lambda k: spts(k) + bpts(AP)(k) + [Vector((0, 0, 0))]), lens, 0.35 - 0.2 * u, 0.1, my=0.8)
    if kind == "ears": return SH[t] + Vector((0.62 - 0.45 * ul, -1.0 + 0.08 * ul, -0.08)), SH[t] + Vector((0.03, 0, -0.14))
    if kind == "burst": return fk.fit(pool(t, lambda k: [SH[k] + ZV * 0.25, Vector((0, 0, 0.3)), Vector((0.5, 0, 1)), Vector((-0.5, 0, 1))]), lens, -0.35 + 0.15 * u, 0.0)
    if kind == "cwake": c = CP[t] + ZV * 0.2; return c + Vector((-0.75, -0.8, 0.02)), c
    if kind in ("wide", "kick"):
        a, b, xr = (0.3, -0.25, 1.15) if kind == "wide" else (-0.35, 0.25, 1.75)
        return fk.fit(pool(t, lambda k: spts(k) + [Vector((-0.2, 0, 0.5)), Vector((xr, 0, 1.2))], 8), lens, a + b * u, 0.05, mx=0.92, my=0.85)
    if kind == "cup": c = CP[t] + ZV * 0.19; return c + Vector((-0.7 + 0.15 * ul, -0.75, 0.04)), c
    if kind == "cut": return fk.fit(pool(t, lambda k: spts(k) + [CUT_P + Vector((0.3, 0, 0)), Vector((-0.6, 0, 0.3))]), lens, 0.5 - 0.25 * u, 0.0)
    if kind == "turn": return SH[t] + Vector((1.0 - 0.3 * ul, -0.85 + 0.12 * ul, -0.12)), SH[t] + Vector((0.02, 0, -0.03))
    if kind == "flurry": return fk.fit(pool(t, lambda k: spts(k) + bpts(AP)(k)), lens, -0.55 + 0.2 * u, 0.1, mx=0.8)
    if kind == "shred": c = AP[t] + Vector((0.12 + 0.35 * ul, 0, 0.42)); return c + Vector((-0.75 + 0.6 * ul, -1.95, 0.05 + 0.1 * ul)), c - ZV * 0.12 * ul
    if kind == "wave": c = WATCH + ZV * 0.21; return c + Vector((0.0 - 0.75 * ul, -1.0 + 0.1 * ul, 0.04)), c
    if kind == "gone": return fk.fit(pool(t, lambda k: spts(k) + [WATCH, WATCH + TOP]), lens, 0.1 - 0.15 * u, 0.1, mx=0.8)
    if kind == "touch": return SH[t] + Vector((0.8 - 0.5 * ul, -0.95 + 0.12 * ul, -0.02)), SH[t] + Vector((0.02, 0, -0.03))
    if kind == "build": c = NOOK + ZV * 0.2; return c + Vector((-0.35 + 0.3 * ul, -1.3 + 0.15 * ul, 0.1)), c + Vector((0.02, 0, 0))
    if kind == "new": c = D_P + ZV * 0.25; return c + Vector((-0.12 + 0.08 * ul, -0.78 + 0.27 * ul, 0.02)), c + ZV * 0.0
    return loc, look


HEADS = {"S": lambda t: SH[t] + ZV * 0.06, "B": lambda t: (BP[t] if t < BLACK0 or t >= FINAL else WATCH) + HEADP, "A": lambda t: AP[t] + HEADP, "C": lambda t: CMID[t], "D": lambda t: D_P + HEADP}
cam_shots = [(s[0], (0, -3, 1), (0, -3, 1), (0, 0, 1), (0, 0, 1), s[2]) for s in SHOTS]
avoid = lambda t: [(HT["Hips"][t], 0.5), (SH[t], 0.3), (HT["RightLeg"][t], 0.25), (HT["RightFoot"][t], 0.2)]
ov, fixes = fk.autocam(cam_shots, override, END, avoid=avoid, keep=lambda i, t: [HEADS[c](t) for c in SHOTS[i][3]])
for f in fixes: print("  autocam:", f)
cam = K.camera(cam_shots, END, override=ov, shakes=SHAKES)

# ---------------------------------------------------------------- beats.json (for beat_sfx.py)
os.makedirs(OUT, exist_ok=True)
fx = lambda file, frame, gain, rate=1.0, pan=0.0, lp=0: {"file": file, "frame": frame, "gain": gain, "rate": rate, "pan": pan, "lp": lp}
FX = [fx("creature/cute_03.ogg", 14, 0.1, 1.1, 0.2), fx("creature/cute_05.ogg", HUG0 + 12, 0.1, 1.1, 0.0), fx("creature/cute_08.ogg", DANCE0 + 4, 0.09, 1.1, 0.1),
      fx("sfx100/weird_03.ogg", 206, 0.09, 0.55, 0.2, 7), fx("creature/burble_01.ogg", 226, 0.08, 0.8, 0.2),
      fx("creature/scream_01.ogg", SHRIEK, 0.2, 1.7, 0.15), fx("creature/scream_02.ogg", SHRIEK + 26, 0.15, 1.8, 0.1), fx("sfx100/noise_01.ogg", SHRIEK, 0.05, 1.5, 0.1),
      fx("sfx100/explosion.ogg", BURST, 0.16, 0.8), fx("creature/spit_01.ogg", BURST, 0.14, 0.9),
      fx("sfx100/metal_07.ogg", C_WAKE + 2, 0.12, 0.9, 0.25), fx("sfx100/metal_02.ogg", LEAP1, 0.1, 1.2, 0.2), fx("sfx100/metal_04.ogg", BLOCK, 0.26, 0.9), fx("sfx100/metal_09.ogg", WALL, 0.14, 0.9, 0.2), fx("sfx100/metal_01.ogg", LAND1, 0.1, 1.0, 0.2),
      fx("sfx100/metal_05.ogg", KICK, 0.28, 0.8), fx("sfx100/dishes_02.ogg", LAND2, 0.14, 0.8, 0.3), fx("sfx100/metal_11.ogg", LAND2 + 10, 0.08, 1.1, 0.3),
      fx("sfx100/metal_03.ogg", CUT_C, 0.28, 1.5), fx("sfx100/dishes_03.ogg", CUT_C + 17, 0.14, 0.8, -0.3), fx("sfx100/metal_10.ogg", CUT_C + 22, 0.1, 0.8, 0.1),
      fx("creature/scream_01.ogg", FL0 - 20, 0.13, 1.7, 0.2), fx("creature/spit_02.ogg", SHRED + 1, 0.16, 0.9, 0.2), fx("creature/spit_03.ogg", SHRED + 7, 0.16, 0.8, 0.2),
      fx("creature/cute_03.ogg", WAVE0 + 8, 0.1, 0.8, 0.2), fx("sfx100/switch_01.ogg", BLACK0, 0.18), fx("sfx100/switch_02.ogg", BLACK1, 0.18), fx("creature/cute_07.ogg", BLACK0 + 8, 0.06, 0.7, -0.4),
      fx("sfx100/plop_01.ogg", PRESS, 0.22, 0.7, 0.1), fx("sfx100/weird_02.ogg", EYES, 0.15, 0.5, 0.0, 5), fx("sfx100/gong_01.ogg", EYES, 0.12, 0.6), fx("creature/cute_05.ogg", EYES + 14, 0.08, 0.7, -0.2), fx("creature/scream_02.ogg", TURN + 18, 0.12, 1.5)]
FX += [fx("sfx100/plop_02.ogg", GROW0 + 6 * k, 0.09, 1.0 + 0.09 * (k % 4), 0.1 * (-1) ** k, 3) for k in range(10)]
FX += [fx("sfx100/plop_01.ogg", BURST + 14 + 3 * k, 0.05, 1.3, 0.15 * (-1) ** k, 5) for k in range(5)] + [fx("sfx100/plop_01.ogg", SHRED + 20 + 4 * k, 0.05, 1.3, 0.15 * (-1) ** k, 5) for k in range(6)]
FX += [fx(f"swish/swishes/swish-{1 + (i * 5) % 13}.wav", f, 0.17, 1.6, 0.1) for i, f in enumerate(FL + [CUT_C - 3, BURST - 3, BURST - 1])]
FX += [fx("sfx100/metal_03.ogg", f + FLY, 0.06, 1.9, 0.2, 3) for f in FL]
beat = lambda name, hit, who, push: {"name": name, "hit": hit, "who": who, "bone": "RightHand", "push": push}
LINES = [{"file": "s1.wav", "frame": 98, "gain": 0.4}, {"file": "s2.wav", "frame": 338, "gain": 0.4}, {"file": "s3.wav", "frame": TURN_L + 4, "gain": 0.4}, {"file": "s4.wav", "frame": TOUCH + 12, "gain": 0.4}]
json.dump({"end": END, "fps": 30, "fly": FLY, "charge": 30, "finisher": "shred",
           "beats": [beat("block", BLOCK, "M", 0.1), beat("kick", KICK, "H", 0.4), beat("shred", SHRED, "H", 0.4), beat("shred2", SHRED + 7, "H", 0.1)],
           "walks": [{"a": 0, "b": HUG0, "who": "M"}, {"a": DANCE1, "b": TOUR1, "who": "M"}], "fx": FX, "lines": LINES}, open(os.path.join(OUT, "beats.json"), "w"), indent=1)


# ---------------------------------------------------------------- check
def check():
    bad = []
    d = (BP[HUG0 + 10] - shin).length; print(f"  hug: bear {d:.2f} m from his shin"); bad += ["hug misses"] if d > 0.2 else []
    leg = max((HT["RightFoot"][t] - HT["RightFoot"][HUG0]).length for t in range(HUG0, HUG1)); print(f"  hugged leg moves {leg:.3f} m"); bad += ["the hugged leg slides"] if leg > 0.05 else []
    for nm, t, pts in (("block", BLOCK, ("RightForeArm", "RightHand")), ("kick", KICK, ("RightFoot", "RightToeBase"))):
        d = min((CMID[t] - HT[p][t]).length for p in pts if p in HT); print(f"  contact {nm} @{t}: {d:.2f} m (C at {tuple(round(v, 2) for v in CMID[t])})"); bad += [f"{nm} misses ({d:.2f})"] if d > 0.27 else []
    if KICK_P.x < 0.3: bad.append(f"the kick lands beside him, not in front ({KICK_P.x:.2f})")
    for nm, (rel, p0, p1) in SLASH.items():
        if not nm.startswith("SlashS") and (p0 - HAND[rel]).length > 0.2: bad.append(f"{nm} not from his hand")
    for t in range(C_WAKE, CUT_C):                                     # C never passes through his body
        for b in ("Spine2", "Hips", "Head"):
            if (CMID[t] - HT[b][t]).length < 0.27: bad.append(f"C inside Sukuna {b} @{t} ({(CMID[t] - HT[b][t]).length:.2f})")
    for a, b, r, f in ((AP, BP, 0.28, range(DANCE1 - 10, SHRED)), (CP, BP, 0.3, range(C_WAKE, CUT_C)), (CP, AP, 0.3, range(C_WAKE, CUT_C))):
        bad += [f"bears inside each other @{t}" for t in f if (a[t] - b[t]).length < r]
    bad += [f"bear inside his leg @{t}" for t in range(HUG0, DANCE0) if min(((BP[t] - HT[k][t]) * Vector((1, 1, 0))).length for k in ("RightFoot", "LeftFoot")) < 0.09]
    bad += fk.teleports({"hero": HT["Hips"], "head": SH}, END, maxd=0.2)
    bad += fk.teleports({"bear": {t: p for t, p in BP.items() if t < BLACK0}, "A": AP}, END, maxd=0.08)
    bad += fk.teleports({"C": CP}, CUT_C, maxd=0.45, start={"C": C_WAKE + 1})
    bad += fk.feet("hero", HT["LeftFoot"], HT["RightFoot"], range(END + 1))
    bad += fk.framing(S, cam, [(s[0], s[1], s[3]) for s in SHOTS], HEADS, END)
    bodies = lambda t: avoid(t)[:2] + [(BP[t] + MIDB, 0.25), (D_P + MIDB, 0.25)] + ([(AP[t] + MIDB, 0.25)] if t < SHRED else []) + ([(CMID[t], 0.25)] if C_WAKE <= t < CUT_C else [])
    bad += fk.camera_inside(S, cam, bodies, END)
    bad += fk.still(S, cam, {**{k: HT[k] for k in TRACK}, "B": BP, "A": AP, "C": CP}, END)
    fk.report(bad)


if MODE == "check": check()
else: K.render(MODE, OUT, "s1048", END, args[3:], samples=K.FAST_SPP, shots=[s[0] for s in SHOTS])

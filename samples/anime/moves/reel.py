"""Showreel of the move library on a character: each move in turn, its name on screen (Workbench render, fast).

  ~/blendervenv/bin/python reel.py MODEL.fbx OUT_DIR [height_m]        -> OUT_DIR/reel.mp4
  REEL=all ... : every move in the library, plus one labeled clip per move -> OUT_DIR/clips/NN_name.mp4
"""
import os, sys, subprocess, math
import bpy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
bpy.ops.wm.read_factory_settings(use_empty=True)
import vslib as K, layers as L, lib as M
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
MODEL, OUT = a[0], a[1]; HEIGHT = float(a[2]) if len(a) > 2 else 1.75
os.makedirs(OUT, exist_ok=True)
S = bpy.context.scene; S.render.fps = 30
A = K.clips()

# (move, style, speed, label)
REEL = [("mc_guard_box", None, 1, "guard (mocap)"),
        ("mc_jab_l", "anime", 1, "jab"), ("mc_straight_r", "anime", 1, "straight right"),
        ("mc_one_two", "anime", 1, "one-two"), ("mc_box_l_r", "anime", 1, "left-right"),
        ("mc_lunge_punch", "anime", 1, "stepping punch"), ("mc_haymaker_r", "anime", 1, "haymaker"),
        ("mc_front_kick_r", "anime", 1, "front kick"), ("mc_roundhouse_r", "anime", 1, "roundhouse"),
        ("mc_side_kick_l", "anime", 1, "side kick"), ("mc_high_kick_r", "anime", 1, "high kick"),
        ("mc_spin_kick", "anime", 1, "jump spin kick"), ("mc_jump_kick_high", "anime", 1, "jump kick"),
        ("mc_knife_block", None, 1, "knife-hand block"), ("hk_x_block", None, 1, "X block"),
        ("hk_react_face", None, 1, "hit: face"), ("hk_react_gut", None, 1, "hit: stomach"),
        ("hk_react_side_l", None, 1, "hit: from the left"), ("hk_stagger", None, 1, "heavy hit: stagger"),
        ("hk_sign_dog", None, 1, "hand sign: animal"), ("hk_sign_hands_together", None, 1, "hand sign: palms"),
        ("hk_sign_cross", None, 1, "hand sign: cross"), ("hk_sign_two_fingers", None, 1, "hand sign: two fingers"),
        ("hk_charge_orb", None, 1, "charge an orb"), ("hk_orb_thrust", None, 1, "orb thrust"),
        ("hk_blast_two_hand", None, 1, "two-hand blast"), ("hk_finger_beam", None, 1, "finger beam"),
        ("hk_beckon", None, 1, "taunt: come on"),
        ("mc_backflip", None, 1, "backflip"), ("mc_side_flip", None, 1, "side flip"), ("mc_cartwheel", None, 1, "cartwheel"),
        ("mc_flip_fall", None, 1, "knockdown: flip and crash"), ("mc_getup_back", None, 1.6, "get up (x1.6)")]

if os.environ.get("REEL") == "all":                          # every move; strikes in anime timing, get-ups sped up
    REEL = []
    for nm in M.names():
        tg = M.info(nm).get("tags", [])
        st = "anime" if set(tg) & {"punch", "kick", "sword"} else None
        REEL.append((nm, st, 1.6 if "getup" in tg else 1, nm))

segs, t = [], 0
for name, style, speed, label in REEL:
    key = name + ("@" + style if style else "")
    n = int(math.ceil((A[key].frame_range[1] + 1) / speed)) + 6
    segs.append((t, n, key, speed, label)); t += n
END = t - 1
S.frame_start, S.frame_end = 0, END

H = K.Hero(MODEL, HEIGHT, "Hero")
for m in bpy.data.materials:                                 # drop links to textures the model doesn't ship
    if not m.node_tree: continue
    for nd in list(m.node_tree.nodes):
        if nd.type == "TEX_IMAGE" and nd.image and not nd.image.has_data:
            for ln in list(nd.outputs[0].links): m.node_tree.links.remove(ln)
            nd.image = None                                   # Workbench would draw it magenta
    if "xie" in m.name.lower():                                # (Megumi's shoes) plain dark
        m.diffuse_color = (0.03, 0.03, 0.035, 1)
layers = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1)]
for s0, n, key, speed, _ in segs:
    layers.append((L.clip(A[key], s0, speed=speed), lambda t, s0=s0, n=n: 1.0 if s0 <= t < s0 + n else 0.0))
H.drive(layers, lambda t: (0, 0, 0, 0), END, track=("Hips",), cuts=[s0 for s0, *_ in segs])

bpy.ops.mesh.primitive_plane_add(size=30)
S.render.engine = "BLENDER_WORKBENCH"; sh = S.display.shading
sh.light = "STUDIO"; sh.color_type = "TEXTURE"
S.world = bpy.data.worlds.new("W"); S.world.color = (0.035, 0.035, 0.045); sh.show_shadows = True; sh.show_cavity = True; sh.show_object_outline = True
S.render.resolution_x, S.render.resolution_y = 540, 960
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam
cam.data.lens = 32
hips = H.track["Hips"]
for s0, n, key, *_ in segs:                                   # each move: camera follows the hips, smoothed
    for t in range(s0, s0 + n):
        win = [hips[min(max(u, s0), s0 + n - 1)] for u in range(t - 8, t + 9)]
        c = sum(win, Vector()) / len(win)
        cam.location = (c.x - 2.6, c.y - 3.0, 1.35)
        cam.rotation_euler = (Vector((c.x, c.y - 0.2, 0.95)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=t); cam.keyframe_insert("rotation_euler", frame=t)
        if t == s0:                                           # hard cut between moves
            for fc in cam.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
frames = os.path.join(OUT, "f"); os.makedirs(frames, exist_ok=True)
for t in range(END + 1):
    p = os.path.join(frames, f"{t:04d}.png")
    if os.path.exists(p): continue
    S.frame_set(t); S.render.filepath = p; bpy.ops.render.render(write_still=True)
draw = ",".join(f"drawtext=fontfile={K.FONT}:text='{lab}':x=(w-tw)/2:y=h-90:fontsize=34:fontcolor=white:borderw=3:"
                f"enable='between(n,{s0},{s0 + n - 1})'" for s0, n, _, _, lab in segs)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(frames, "%04d.png"),
                "-vf", draw + f",drawtext=fontfile={K.FONT}:text='move library':x=20:y=20:fontsize=24:fontcolor=white:borderw=2",
                "-pix_fmt", "yuv420p", "-crf", "20", os.path.join(OUT, "reel.mp4")], check=True)
print("REEL", os.path.join(OUT, "reel.mp4"), END + 1, "frames")

if os.environ.get("REEL") == "all":                          # one clip per move: id on top, what it is at the bottom
    import textwrap
    cd = os.path.join(OUT, "clips"); os.makedirs(cd, exist_ok=True)
    for i, (s0, n, key, speed, _) in enumerate(segs, 1):
        nm = key.split("@")[0]; d = M.info(nm)
        top, bot = os.path.join(cd, ".top.txt"), os.path.join(cd, ".bot.txt")
        extra = (["anime timing"] if "@" in key else []) + ([f"x{speed:g} speed"] if speed != 1 else [])
        open(top, "w").write(nm)
        open(bot, "w").write("\n".join(textwrap.wrap(d.get("note", ""), 30)[:3] + ([" / ".join(extra)] if extra else [])))
        vf = (f"drawtext=fontfile={K.FONT}:textfile={top}:x=(w-tw)/2:y=40:fontsize=34:fontcolor=white:borderw=3,"
              f"drawtext=fontfile={K.FONT}:textfile={bot}:x=(w-tw)/2:y=h-th-60:fontsize=28:fontcolor=white:borderw=3:line_spacing=8")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-start_number", str(s0),
                        "-i", os.path.join(frames, "%04d.png"), "-frames:v", str(n), "-vf", vf,
                        "-pix_fmt", "yuv420p", "-crf", "22", os.path.join(cd, f"{i:02d}_{nm}.mp4")], check=True)
    print("CLIPS", cd, len(segs))

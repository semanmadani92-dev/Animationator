"""A combo of library moves on a character, chained with lib.Seq (root motion + feet pass), to check blending.

  ~/blendervenv/bin/python combo.py MODEL.fbx OUT_DIR [old DATA_DIR]      -> OUT_DIR/combo.mp4

`old DATA_DIR`: the way fights blended before (clips faded over Idle_Loop, no root motion, no feet pass), with the
moves from DATA_DIR, for a before / after comparison. A floor grid makes sliding feet easy to see.
"""
import os, sys, subprocess, math
import bpy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
bpy.ops.wm.read_factory_settings(use_empty=True)
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
MODEL, OUT = a[0], a[1]; OLD = len(a) > 3 and a[2] == "old"
import lib as M
if OLD: M.DATA = a[3]; os.environ["VS_FEET"] = "0"
import vslib as K, layers as L
from mathutils import Vector
os.makedirs(OUT, exist_ok=True)
S = bpy.context.scene; S.render.fps = 30
A = K.clips()

COMBO = ["mc_jab_l@anime", "mc_straight_r@anime", "mc_lunge_punch@anime", "mc_roundhouse_r@anime",
         "mc_side_kick_l@anime", "mc_haymaker_r@anime", "hk_react_gut", "mc_spin_kick@anime",
         "mc_front_kick_r@anime", "mc_one_two@anime"]
H = K.Hero(MODEL, 1.75, "Hero")
if OLD:
    layers = [(L.clip(A["Idle_Loop"], 0, loop=True), lambda t: 1)]
    t = 20
    for k in COMBO:
        f0, f1 = A[k].frame_range; t1 = t + (f1 - f0)
        layers.append((L.clip(A[k], t), lambda u, a0=t, b0=t1: L.env(u, a0 - 2, a0 + 1, b0 - 6, b0 + 4)))
        t = int(t1) - 3
    END = t + 40; path = lambda u: (0, 0, 0, 0)
else:
    s = M.Seq(A, H.src)
    t = 20
    for k in COMBO:
        t = s.play(k, t) - 3; it = s.items[-1]; print("PLAY", it["key"], "blend", round(it["t0"] - it["a"]))
    END = t + 40; layers = s.layers; path = s.path(lambda u: (0, 0, 0, 0))
S.frame_start, S.frame_end = 0, END
for m in bpy.data.materials:                                       # Workbench: no missing-texture magenta
    if not m.node_tree: continue
    for nd in list(m.node_tree.nodes):
        if nd.type == "TEX_IMAGE" and nd.image and not nd.image.has_data:
            for ln in list(nd.outputs[0].links): m.node_tree.links.remove(ln)
            nd.image = None
    if "xie" in m.name.lower(): m.diffuse_color = (0.2, 0.18, 0.16, 1)
H.drive(layers, path, END, track=("Hips", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"))
if os.environ.get("COMBO_STATS"):                                   # numbers only: foot sliding and pops
    slide = pops = 0.0; hov = 0
    for side in ("Left", "Right"):
        ft, to = H.track[side + "Foot"], H.track[side + "ToeBase"]
        for t in range(1, END + 1):
            low = all(ft[u].z < 0.13 and to[u].z < 0.035 for u in (t, t - 1))     # flat on the floor
            d = (to[t] - to[t - 1]).xy.length
            if low: slide += d                                          # metres the toes travel while on the floor
            if low and d > 0.015 and os.environ.get("COMBO_STATS") == "4": print("SLIDE", side, t, round(d * 100), "cm")
            if d > 0.08: pops += 1                                      # a foot jumping > 8 cm in one frame
            if min(ft[t].z, to[t].z) > 0.05 and min(ft[t].z, to[t].z) < 0.12: hov += 1
    if os.environ.get("COMBO_STATS") == "3":
        for t in range(56, 76):
            pth = path(t)
            print("TR", t, "path", [round(x, 2) for x in pth[:2]], "hips", [round(x, 2) for x in H.track["Hips"][t]],
                  "Lfoot", [round(x, 2) for x in H.track["LeftFoot"][t]], "Rfoot", [round(x, 2) for x in H.track["RightFoot"][t]])
    if os.environ.get("COMBO_STATS") == "2":
        for side in ("Left", "Right"):
            ft, to = H.track[side + "Foot"], H.track[side + "ToeBase"]
            print(side, " ".join(f"{t}:{(to[t]-to[t-1]).xy.length*100:.0f}/{min(ft[t].z,to[t].z)*100:.0f}" for t in range(1, END + 1)))
    snaps = 0; prevq = {}
    for t in range(0, END + 1):                                      # body parts turning > 35 deg in one frame
        S.frame_set(t)
        for nm in ("Hips", "Spine2", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "LeftFoot", "RightFoot",
                   "LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "Head"):
            pb = H.bone(nm); q = (H.rig.matrix_world @ pb.matrix).to_quaternion()
            if nm in prevq and math.degrees(prevq[nm].rotation_difference(q).angle) > 35: snaps += 1
            prevq[nm] = q
    print(f"SNAPS {'old' if OLD else 'new'}: {snaps}")
    if os.environ.get("COMBO_SRC"):                                  # same metric on the hidden mannequin
        src = H.src; ss = 0.0; prev = {}
        for t in range(0, END + 1):
            S.frame_set(t)
            for sd in "lr":
                a = src.matrix_world @ src.pose.bones["foot_" + sd].head; b = src.matrix_world @ src.pose.bones["ball_" + sd].head
                if sd in prev and a.z < 0.12 and b.z < 0.03 and prev[sd][0].z < 0.12: ss += (b - prev[sd][1]).xy.length
                prev[sd] = (a, b)
        print(f"SRC mannequin ball slide on floor {ss:.2f} m")
    print(f"STATS {'old' if OLD else 'new'}: toe slide on floor {slide:.2f} m, foot pops {pops:.0f}, hovering frames {hov}, frames {END + 1}")
    sys.exit(0)

bpy.ops.mesh.primitive_plane_add(size=40)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=80, size=40, location=(0, 0, 0.002))
g = bpy.context.object; g.modifiers.new("w", "WIREFRAME").thickness = 0.012
gm = bpy.data.materials.new("grid"); gm.diffuse_color = (0.12, 0.12, 0.14, 1); g.data.materials.append(gm)
S.render.engine = "BLENDER_WORKBENCH"; sh = S.display.shading
sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.show_shadows = True; sh.show_cavity = True; sh.show_object_outline = True
S.world = bpy.data.worlds.new("W"); S.world.color = (0.035, 0.035, 0.045)
S.render.resolution_x, S.render.resolution_y = 480, 720
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam
cam.data.lens = 30
hips = H.track["Hips"]
for t in range(END + 1):                                            # slow follow, so travel shows against the grid
    win = [hips[min(max(u, 0), END)] for u in range(t - 15, t + 16)]
    c = sum(win, Vector()) / len(win)
    cam.location = (c.x + 3.0, c.y - 2.6, 1.3)
    cam.rotation_euler = (Vector((c.x, c.y, 0.85)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=t); cam.keyframe_insert("rotation_euler", frame=t)
fr = os.path.join(OUT, "f"); os.makedirs(fr, exist_ok=True)
for t in range(END + 1):
    p = os.path.join(fr, f"{t:04d}.png")
    if os.path.exists(p): continue
    S.frame_set(t); S.render.filepath = p; bpy.ops.render.render(write_still=True)
lab = "before" if OLD else "after: feet fixed + smooth chaining"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(fr, "%04d.png"),
                "-vf", f"drawtext=fontfile={K.FONT}:text='{lab}':x=(w-tw)/2:y=30:fontsize=30:fontcolor=white:borderw=3",
                "-pix_fmt", "yuv420p", "-crf", "20", os.path.join(OUT, "combo.mp4")], check=True)
print("COMBO", os.path.join(OUT, "combo.mp4"), END + 1)

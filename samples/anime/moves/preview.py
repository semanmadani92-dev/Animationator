"""Contact sheet of moves on the grey mannequin (Workbench, fast), to check them by eye.

  ~/blendervenv/bin/python preview.py OUT_DIR [anime] name1 name2 ...      one sheet per move: OUT_DIR/<name>.png
VIEW=front: a close camera in front (for hand signs). Frames: 12 evenly spaced, the contact frame outlined red. The red post marks where the opponent stands (-Y)."""
import os, sys, subprocess
import bpy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
bpy.ops.wm.read_factory_settings(use_empty=True)
import vslib as K, lib as M

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
out = a[0]; style = "anime" if len(a) > 1 and a[1] == "anime" else None
todo = a[2:] if style else a[1:]
os.makedirs(out, exist_ok=True)
S = bpy.context.scene
S.render.engine = "BLENDER_WORKBENCH"; S.display.shading.light = "STUDIO"; S.display.shading.color_type = "SINGLE"
S.display.shading.show_shadows = True; S.display.shading.show_cavity = True
S.render.resolution_x, S.render.resolution_y = 300, 400; S.render.fps = 30
rig = K.mannequin("Dummy")
bpy.ops.mesh.primitive_plane_add(size=6); fl = bpy.context.object
bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=1.8, location=(0, -1.0, 0.9)); post = bpy.context.object
mat = bpy.data.materials.new("red"); mat.diffuse_color = (0.8, 0.1, 0.1, 1); post.data.materials.append(mat)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam
cam.data.lens = 30
VIEW = os.environ.get("VIEW", "side")
if VIEW == "front": post.hide_render = True
for name in todo:
    act = M.action(name, style)
    rig.animation_data_create(); rig.animation_data.action = act
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    n = int(act.frame_range[1]) + 1; c = M.contact(name, style)
    frames = sorted(set([round(i * (n - 1) / 11) for i in range(12)] + ([c] if c is not None else [])))[:13]
    if c is not None and len(frames) > 12: frames.remove(min((f for f in frames if f != c), key=lambda f: abs(f - c)))
    tmp = os.path.join(out, "_" + name); os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(frames):
        S.frame_set(f)
        p = rig.pose.bones["pelvis"].head; hp = rig.matrix_world @ p
        if VIEW == "front":
            cam.location = (hp.x + 0.25, hp.y - 3.6, 1.4); d = (hp.x, hp.y, 1.2); cam.data.lens = 62
        else:
            cam.location = (hp.x + 3.6, hp.y - 2.0, 1.25); d = (hp.x, hp.y - 0.3, 0.95)
        from mathutils import Vector
        cam.rotation_euler = (Vector(d) - cam.location).to_track_quat("-Z", "Y").to_euler()
        S.render.filepath = os.path.join(tmp, f"{i:02d}.png"); bpy.ops.render.render(write_still=True)
        if f == c:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", S.render.filepath, "-vf",
                            "drawbox=t=8:c=red", S.render.filepath + ".png"]); os.replace(S.render.filepath + ".png", S.render.filepath)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(tmp, "%02d.png"), "-vf",
                    f"tile=6x2,drawtext=fontfile={K.FONT}:text='{name} {style or ''} ({n} fr)':x=8:y=8:fontsize=22:fontcolor=black",
                    os.path.join(out, f"{name}{'_' + style if style else ''}{'_front' if VIEW == 'front' else ''}.png")], check=True)
    print("SHEET", name)

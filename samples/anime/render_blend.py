"""Render a scene saved by a fight script with VS_SAVE_BLEND=file.blend (no rebuilding: models, spacing and
baking are already done in the file).

  ~/blendervenv/bin/python render_blend.py SCENE.blend MODE OUT [A-B | f1,f2,...]

Takes the same modes and frame arguments as the fight scripts, and VS_TWOS / VS_SPP like them.
"""
import sys, os, json
import bpy

blend, mode, out, *args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vslib as K                                     # imported after opening, so K.S is the loaded scene
p = json.loads(K.S["vs_params"])
K.render(mode, out, p["prefix"], p["end"], args, bloom=p["bloom"], samples=p["samples"], shots=p["shots"] or None)

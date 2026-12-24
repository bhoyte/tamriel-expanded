"""Render an animated shot.

blender -b pipeline/mudcrab/shot5.blend -P tools/mudcrab/film.py -- preview          rough motion, every second frame
blender -b pipeline/mudcrab/shot5.blend -P tools/mudcrab/film.py -- still 50 1 70    chosen frames at 50% size
blender -b pipeline/mudcrab/shot5.blend -P tools/mudcrab/film.py -- final 1 336      full quality; skips frames already done
"""

import sys
import time
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index("--") + 1 :]
scene = bpy.context.scene
name = Path(bpy.data.filepath).stem
out = Path(bpy.data.filepath).parent / f"{name}_{args[0]}"
out.mkdir(exist_ok=True)
render = scene.render
render.use_persistent_data = True
prefs = bpy.context.preferences.addons["cycles"].preferences  # A saved scene does not keep the graphics card choice
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
scene.cycles.device, scene.cycles.denoiser, scene.cycles.denoising_use_gpu = "GPU", "OPENIMAGEDENOISE", True
if args[0] == "preview":
    scene.render.engine = "BLENDER_WORKBENCH"
    shade = scene.display.shading
    shade.light, shade.color_type, shade.show_cavity = "STUDIO", "TEXTURE", False
    for o in scene.objects:
        if o.name.startswith(("Mist", "Shadow")):
            o.hide_render = True
    render.resolution_percentage = 40
    frames = range(1, scene.frame_end + 1, 2)
elif args[0] == "still":
    render.resolution_percentage, scene.cycles.samples = int(args[1]), 48
    frames = [int(a) for a in args[2:]]
else:
    render.resolution_percentage, scene.cycles.samples = 100, int(args[3]) if len(args) > 3 else 96  # 48 looks the same in the biology shots
    frames = range(int(args[1]), int(args[2]) + 1)
for f in frames:
    path = out / f"{f:04d}.png"
    if args[0] == "final" and path.exists():
        continue
    began = time.time()
    scene.frame_set(f)
    render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - began, 1), "s", flush=True)

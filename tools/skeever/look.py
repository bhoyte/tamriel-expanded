"""Turntable sheet of a model, to check its shape and skin before rigging. Free, local.

Run: blender -b --factory-startup -P tools/skeever/look.py -- model.glb sheet.png [clay] [turn degrees]
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V

A = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.import_scene.gltf(filepath=A[0])
scene = bpy.context.scene
parts = [o for o in scene.objects if o.type == "MESH"]
P = np.concatenate([np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) for o in parts])
low, high = P.min(0), P.max(0)
mid, size = V((low + high) / 2), float(np.linalg.norm(high - low))
print("LOOK", len(parts), "parts", sum(len(o.data.polygons) for o in parts), "faces, size", (high - low).round(3), [(i.name, *i.size) for i in bpy.data.images])
turn = math.radians(float(A[3])) if len(A) > 3 else 0
r = scene.render
r.engine, r.resolution_x, r.resolution_y, r.film_transparent = "BLENDER_WORKBENCH", 700, 560, False
s = scene.display.shading
s.light, s.show_cavity, s.cavity_type, s.color_type = "STUDIO", True, "BOTH", "SINGLE" if "clay" in A else "TEXTURE"
s.background_type, s.background_color = "VIEWPORT", (0.55, 0.56, 0.58)
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera, cam.data.type, cam.data.clip_end = cam, "ORTHO", 100
VIEWS = [("side", 0, 0, 0.92), ("front", 90, 0, 0.5), ("back", -90, 0, 0.5), ("above", 0, 89.9, 0.92), ("other side", 180, 0, 0.92), ("three quarter", 45, 20, 0.75), ("low front", 60, 5, 0.45), ("below", 0, -89.9, 0.92)]
out = Path(A[1])
for i, (_, yaw, pitch, wide) in enumerate(VIEWS):
    y, p = math.radians(yaw) + turn, math.radians(pitch)
    d = V((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    cam.location = mid + d * size * 3
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = size * wide
    r.filepath = str(out.with_name(f"{out.stem}_{i}.png"))
    bpy.ops.render.render(write_still=True)

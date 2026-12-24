"""Check any brood shot: smooth camera, nothing touching the lens, no jumps in the moving parts, rods clear of the flap.

Run: blender -b pipeline/mudcrab/brood_<shot>.blend -P tools/mudcrab/check_glide.py
"""

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene
cam = scene.camera
name = bpy.path.display_name_from_filepath(bpy.data.filepath)
soft = ("Glow", "Water", "Speck", "Snow", "Dust")
solid = [o for o in scene.objects if o.type == "MESH" and not o.name.startswith(soft) and not o.hide_render]


def places(o, dg):
    e = o.evaluated_get(dg)
    m = e.to_mesh()
    co = np.empty(len(m.vertices) * 3, "f4")
    m.vertices.foreach_get("co", co)
    w = np.array(e.matrix_world)
    e.to_mesh_clear()
    return co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]


seen, turn, near, who = [], [], 1e9, ""
last, jump, where = {}, 0, ""
moving = [o for o in solid if o.name.startswith(("Newborn limbs", "Case lid", "Flap inside", "First rod"))]
for f in range(1, scene.frame_end + 1):
    scene.frame_set(f)
    m = cam.matrix_world
    seen.append(np.array(m.translation)), turn.append(np.array(m.to_quaternion() @ __import__("mathutils").Vector((0, 0, -1))))
    dg = bpy.context.evaluated_depsgraph_get()
    if f % 24 == 1:
        for o in solid:
            box = np.array([o.matrix_world @ __import__("mathutils").Vector(c) for c in o.bound_box])
            out = np.maximum(np.maximum(box.min(0) - seen[-1], seen[-1] - box.max(0)), 0)
            if np.linalg.norm(out) < min(near, 25):
                d = float(np.linalg.norm(places(o, dg) - seen[-1], axis=1).min())
                if d < near:
                    near, who = d, f"{o.name} at frame {f}"
    if f % 2 == 1:
        for o in moving:
            v = places(o, dg)[::7]
            if o.name in last:
                d = float(np.linalg.norm(v - last[o.name], axis=1).max())
                if d > jump:
                    jump, where = d, f"{o.name} at frame {f}"
            last[o.name] = v
step = np.linalg.norm(np.diff(seen, axis=0), axis=1)
swing = np.degrees(np.arccos(np.clip((np.array(turn)[1:] * np.array(turn)[:-1]).sum(1), -1, 1)))
print(f"GLIDE {name}: camera moves up to {step.max():.2f} a frame, largest change between frames {np.abs(np.diff(step)).max():.3f}; turns up to {swing.max():.2f} deg a frame, largest change {np.abs(np.diff(swing)).max():.3f}")
print(f"GLIDE {name}: nearest thing to the lens {near:.1f} ({who}); fastest part {jump:.2f} in two frames ({where})")
rods, inner = [o for o in solid if "rod" in o.name.lower() and "hair" not in o.name.lower()], bpy.data.objects.get("Flap inside")
if rods and inner:
    hits = []
    for f in range(1, scene.frame_end + 1, 12):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        tree = lambda o: BVHTree.FromPolygons(places(o, dg).tolist(), [tuple(q.vertices) for q in o.data.polygons])
        flap, chest = tree(inner), tree(bpy.data.objects["Chest"]) if "Chest" in bpy.data.objects else None
        hits.append((f, sum(len(tree(o).overlap(flap)) for o in rods), sum(len(tree(o).overlap(chest)) for o in rods) if chest else "no chest"))
    print("GLIDE rods touching (frame, flap, hollow):", hits)

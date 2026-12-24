"""Check the animated crab: claws must not cut into each other or the face, and feet must not slide.

Run: blender -b pipeline/mudcrab/shot5.blend -P tools/mudcrab/check_motion.py
"""

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

scene, crab = bpy.context.scene, bpy.data.objects["Mudcrab"]
mesh = crab.data
n = len(mesh.vertices)
weight = {g.name: np.zeros(n) for g in crab.vertex_groups}
names = [g.name for g in crab.vertex_groups]
for v in mesh.vertices:
    for g in v.groups:
        weight[names[g.group]][v.index] = g.weight
mesh.calc_loop_triangles()
faces = np.empty(len(mesh.loop_triangles) * 3, "i4")
mesh.loop_triangles.foreach_get("vertices", faces)
faces = faces.reshape(-1, 3)
parts = {s: faces[(weight[f"hand.{s}"] + weight[f"finger.{s}"] > 0.95)[faces].all(1)] for s in "LR"}
parts["face"] = faces[(weight["body"] > 0.999)[faces].all(1)]
feet = np.flatnonzero(weight["ground"] > 0.98)
start, slide, bad = None, 0, []
for f in range(25, scene.frame_end + 1, 6):
    scene.frame_set(f)
    got = crab.evaluated_get(bpy.context.evaluated_depsgraph_get())
    co = np.empty(n * 3, "f4")
    got.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    start = co if start is None else start
    slide = max(slide, float(np.linalg.norm(co[feet] - start[feet], axis=1).max()))
    tree = {k: BVHTree.FromPolygons(co.tolist(), q.tolist()) for k, q in parts.items()}
    hits = {a + "-" + b: len(tree[a].overlap(tree[b])) for a, b in (("L", "R"), ("L", "face"), ("R", "face"))}
    if any(hits.values()):
        bad.append((round((f - 1) / scene.render.fps, 2), hits))
print("FEET move at most", round(slide * bpy.data.objects["Crab rig"].scale.x * 1000, 2), "mm")
print("CONTACTS", bad or "none")

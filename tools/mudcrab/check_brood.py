"""Check the hunched mother: planted feet, room under the flap, eggs clear of her legs, camera clear of everything.

Run: blender -b pipeline/mudcrab/brood_door.blend -P tools/mudcrab/check_brood.py
"""

import bpy
import numpy as np
from mathutils.kdtree import KDTree

scene = bpy.context.scene
crab, inner, bed = (bpy.data.objects[n] for n in ("Mudcrab", "Flap outside", "Riverbed"))
eggs = [o for o in scene.objects if o.name.startswith("Egg")]


def places(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    co = np.empty(len(m.vertices) * 3, "f4")
    m.vertices.foreach_get("co", co)
    w = np.array(e.matrix_world)
    e.to_mesh_clear()
    return co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]


def height(x, y):  # The riverbed under a place
    hit = bed.ray_cast((x, y, 50), (0, 0, -1))
    return hit[1].z if hit[0] else 0.0


feet, slip, low, near, tight = None, 0, 9, 99, 99
for f in range(1, scene.frame_end + 1, 9):
    scene.frame_set(f)
    v = places(crab)
    if feet is None:
        feet = []
        for s in (1, -1):
            for y in (-31, -13, 21):  # The 30 lowest places on each foot
                k = np.flatnonzero((v[:, 0] * s > 0) & (np.abs(v[:, 1] - y) < 7) & (v[:, 2] < 5))
                feet.append(k[np.argsort(v[k, 2])[:30]])
        start = [v[k] for k in feet]
        print("CHECK foot heights over the bed", [round(float(min(q[2] - height(*q[:2]) for q in s)), 2) for s in start])
    slip = max([slip] + [float(np.linalg.norm(v[k] - s, axis=1).max()) for k, s in zip(feet, start)])
    flap = places(inner)
    low = min(low, min(float(q[2]) - height(*q[:2]) for q in flap[::40]))
    cam = np.array(scene.camera.matrix_world.translation)
    near = min(near, float(np.linalg.norm(v - cam, axis=1).min()), float(np.linalg.norm(flap - cam, axis=1).min()))
    side = v[(np.abs(v[:, 0]) > 9) & (v[:, 1] < 0) & (v[:, 2] < 24)]
    tree = KDTree(len(side))
    for i, q in enumerate(side):
        tree.insert(q, i)
    tree.balance()
    tight = min(tight, min(tree.find(o.matrix_world.translation)[2] for o in eggs) - 1)
print(f"CHECK feet move at most {slip:.2f} cm; flap clears the bed by {low:.2f}; egg to leg gap {tight:.2f}; camera never closer than {near:.1f}")

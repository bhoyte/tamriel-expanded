"""Give the furred mother or pup a skeleton, and pin the fur to the moving skin. Free and local.

Run: blender -b --factory-startup -P tools/skeever/rig.py -- mother
Reads pipeline/skeever/model/<who>.blend and saves <who>_rig.blend. Nose towards -y, feet at z = 0, bones in game units.
Feet follow the bones named foot.* (hands and heels), so they can stay planted while the body moves.
"""

import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector as V

WHO = sys.argv[sys.argv.index("--") + 1]
MUM = WHO == "mother"
SCALE = 64.5 if MUM else 16.4
OUT = Path(__file__).resolve().parents[2] / "pipeline/skeever/model"
start = time.time()
bpy.ops.wm.open_mainfile(filepath=str(OUT / f"{WHO}.blend"))
scene = bpy.context.scene
body, coat = bpy.data.objects[WHO.title()], bpy.data.objects["Fur"]
P = np.empty(len(body.data.vertices) * 3)
body.data.vertices.foreach_get("co", P)
P = P.reshape(-1, 3) / SCALE

# Name: start, end, parent, how thick the body is there
if MUM:
    BONES = {
        "hips": ((0, 1.12, 0.57), (0, 0.88, 0.59), None, 0.16),
        "spine": ((0, 0.88, 0.59), (0, 0.66, 0.57), "hips", 0.16),
        "chest": ((0, 0.66, 0.57), (0, 0.44, 0.57), "spine", 0.15),
        "neck": ((0, 0.44, 0.57), (0, 0.32, 0.60), "chest", 0.11),
        "head": ((0, 0.32, 0.60), (0, -0.03, 0.51), "neck", 0.09),
    }
    TAIL = [(1.14, 0.52), (1.24, 0.45), (1.33, 0.34), (1.42, 0.20), (1.54, 0.09), (1.70, 0.03), (1.90, 0.022)]
    EARS = ((0.10, 0.29, 0.69), (0.20, 0.33, 0.87))
    TOOTH = (0.011, 0.465)
    LEGS = {"fore": [(0.10, 0.50, 0.44), (0.103, 0.585, 0.27), (0.094, 0.545, 0.075), (0.116, 0.465, 0.012)], "hind": [(0.115, 1.03, 0.47), (0.155, 0.93, 0.31), (0.128, 1.15, 0.155), (0.144, 1.09, 0.035), (0.169, 1.00, 0.012)]}
else:
    BONES = {
        "hips": ((0, 1.14, 0.20), (0, 0.86, 0.23), None, 0.17),
        "chest": ((0, 0.86, 0.23), (0, 0.55, 0.21), "hips", 0.17),
        "neck": ((0, 0.55, 0.21), (0, 0.42, 0.21), "chest", 0.13),
        "head": ((0, 0.42, 0.21), (0, 0.02, 0.10), "neck", 0.11),
    }
    TAIL = [(1.18, 0.17), (1.32, 0.10), (1.48, 0.037), (1.68, 0.028), (1.90, 0.025)]
    EARS = ((0.13, 0.38, 0.32), (0.22, 0.42, 0.41))
    LEGS = {"fore": [(0.13, 0.58, 0.16), (0.19, 0.62, 0.08), (0.225, 0.46, 0.04), (0.27, 0.32, 0.012)], "hind": [(0.14, 1.02, 0.17), (0.20, 0.88, 0.10), (0.24, 1.10, 0.05), (0.36, 1.03, 0.012)]}
if not MUM:
    BONES["scruff"] = ((0, 0.50, 0.37), (0, 0.50, 0.44), "chest", 0.035)  # Loose skin she lifts it by
for k, (a, c) in enumerate(zip(TAIL, TAIL[1:])):
    BONES[f"tail{k + 1}"] = ((0, *a), (0, *c), f"tail{k}" if k else "hips", 0.035 if MUM else 0.03)
for s, L in ((1, "L"), (-1, "R")):
    at = lambda p: (p[0] * s, p[1], p[2])
    BONES["ear" + L] = (at(EARS[0]), at(EARS[1]), "head", 0.03)
    for end, up in (("fore", "chest"), ("hind", "hips")):
        for k, (a, c) in enumerate(zip(LEGS[end], LEGS[end][1:])):
            BONES[f"{end}{k + 1}{L}"] = (at(a), at(c), f"{end}{k}{L}" if k else up, (0.075, 0.05, 0.028, 0.025)[k])

arm = bpy.data.objects.new("Rig", bpy.data.armatures.new("Rig"))
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
E = arm.data.edit_bones
for name, (h, t, up, _) in BONES.items():
    q = E.new(name)
    q.head, q.tail, q.parent = V(h) * SCALE, V(t) * SCALE, E[up] if up else None
    q.align_roll(V((0, 0, 1)) if not name.startswith(("fore", "hind")) else V((0, -1, 0)))
if MUM:  # Handles: where each wrist or heel goes, and which way knees and elbows point
    for L in "LR":
        for end, last in (("fore", 2), ("hind", 2)):
            joint = E[f"{end}{last}{L}"].tail
            q = E.new(f"foot.{end}{L}")
            q.head, q.tail, q.use_deform = joint, joint + V((0, -0.08, 0)) * SCALE, False
            q = E.new(f"pole.{end}{L}")
            knee = E[f"{end}{last}{L}"].head
            q.head = knee + V((0, 0.6 if end == "fore" else -0.6, 0)) * SCALE
            q.tail, q.use_deform = q.head + V((0, 0, 0.05)) * SCALE, False
            E[f"{end}3{L}"].parent = E[f"foot.{end}{L}"]  # The paw follows its handle
bpy.ops.object.mode_set(mode="OBJECT")

# Weights: nearest bones win, softened over the skin so nothing creases
names = [n for n in BONES]
far = np.empty((len(names), len(P)))
for i, n in enumerate(names):
    h, t, _, thick = BONES[n]
    h, d = np.array(h), np.array(t) - np.array(h)
    k = np.clip((P - h) @ d / (d @ d), 0, 1)
    far[i] = np.maximum(0.010, np.linalg.norm(P - h - k[:, None] * d, axis=1) - thick * 0.85)
    if n[-1] in "LR":  # A limb never pulls the other side
        s = 1 if n[-1] == "L" else -1
        far[i] += 0.5 * np.clip(0.03 - P[:, 0] * s, 0, 1) * 8
    if n.startswith("ear"):
        far[i] += 3 * np.clip((0.70 if MUM else 0.33) - P[:, 2], 0, 1) + 3 * np.clip((0.075 if MUM else 0.12) - np.abs(P[:, 0]), 0, 1)
    if n == "head" or n == "neck":
        far[i] += 0.0 if n == "neck" else 2 * np.clip(P[:, 1] - (0.40 if MUM else 0.46), 0, 1)
    if n[:4] == "tail":
        far[i] += 2 * np.clip((1.17 if MUM else 1.2) - P[:, 1], 0, 1)
    if n[:4] in ("fore", "hind") and not MUM:
        far[i] += 1.5 * np.clip(0.11 - np.abs(P[:, 0]), 0, 1)
    if n[:5] in ("fore1", "hind1"):
        far[i] += 0.012
W = (far**-3.5).T
W /= W.sum(1, keepdims=True)
edge = np.empty(len(body.data.edges) * 2, int)
body.data.edges.foreach_get("vertices", edge)
edge = edge.reshape(-1, 2)
count = np.bincount(edge.ravel(), minlength=len(P))[:, None]
for _ in range(22 if MUM else 10):
    total = np.stack([np.bincount(edge[:, 0], W[edge[:, 1], i], len(P)) + np.bincount(edge[:, 1], W[edge[:, 0], i], len(P)) for i in range(W.shape[1])], 1)
    W = 0.4 * W + 0.6 * total / count
W[W < 0.015] = 0
W /= W.sum(1, keepdims=True)
body.vertex_groups.clear()
for i, n in enumerate(names):
    g = body.vertex_groups.new(name=n)
    level = np.round(W[:, i], 2)
    for w in np.unique(level[level > 0]):  # By the hundredth, which is quick and far finer than the eye
        g.add(np.nonzero(level == w)[0].tolist(), float(w), "REPLACE")
body.parent = arm
q = body.modifiers.new("Rig", "ARMATURE")
q.object, q.use_deform_preserve_volume = arm, True

if MUM:  # As in the game: two small middle teeth, and a longer pointed one on either side, roots behind the lip
    front = P[(np.abs(P[:, 0]) < 0.012) & (P[:, 1] < 0.05)]
    lip = front[front[:, 2].argmin()]
    print("RIG lowest point of the muzzle", lip.round(3), flush=True)
    m = bpy.data.materials.new("Tooth")
    m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value, s.inputs["Roughness"].default_value, s.inputs["Subsurface Weight"].default_value = (0.40, 0.30, 0.16, 1), 0.40, 0.2
    SMALL_ONE = 0.0052, 0.0050, ((0.014, 0.030, 1), (0.007, 0.012, 1), (0.006, -0.002, 0.95), (0.009, -0.009, 0.8), (0.013, -0.013, 0.45))
    LONG_ONE = 0.0185, 0.0056, ((0.034, 0.034, 1), (0.026, 0.016, 1), (0.025, -0.002, 0.8), (0.029, -0.014, 0.45), (0.035, -0.024, 0.06))
    for s, (aside, fat, line) in ((s, k) for k in (SMALL_ONE, LONG_ONE) for s in (1, -1)):
        c = bpy.data.curves.new("Tooth", "CURVE")
        c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", fat * SCALE, 4, True
        sp = c.splines.new("NURBS")
        sp.points.add(4)
        for q, (y, z, r) in zip(sp.points, line):
            q.co, q.radius = (s * aside * SCALE, (TOOTH[0] + y) * SCALE, (TOOTH[1] + z) * SCALE, 1), r
        sp.use_endpoint_u, sp.order_u = True, 3
        c.materials.append(m)
        q = bpy.data.objects.new("Tooth", c)
        scene.collection.objects.link(q)
        q.parent = body

# Eyes and whiskers ride on the head
bpy.context.view_layer.update()
for o in list(body.children):
    if o != coat:
        place = o.matrix_world.copy()
        o.parent, o.parent_type, o.parent_bone = arm, "BONE", "head"
        o.matrix_parent_inverse = Matrix()
        bpy.context.view_layer.update()
        o.matrix_world = place
g = bpy.data.node_groups.new("Pin to skin", "GeometryNodeTree")
g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"), g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
i, e, pin = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput"), g.nodes.new("GeometryNodeDeformCurvesOnSurface")
g.links.new(i.outputs[0], pin.inputs[0]), g.links.new(pin.outputs[0], e.inputs[0])
coat.modifiers.new("Pin", "NODES").node_group = g

mods = [k for o in (body, coat) for k in o.modifiers]
for k in mods:  # Not needed while the legs are being set
    k.show_viewport = False
if MUM:
    for L in "LR":
        for end in ("fore", "hind"):
            b = arm.pose.bones[f"{end}2{L}"]
            c = b.constraints.new("IK")
            c.target = c.pole_target = arm
            c.subtarget, c.pole_subtarget, c.chain_count = f"foot.{end}{L}", f"pole.{end}{L}", 2
            best = (9e9, 0)  # Pick the pole angle that leaves the resting leg where it was
            for angle in range(-180, 180, 5):
                c.pole_angle = math.radians(angle)
                bpy.context.view_layer.update()
                best = min(best, ((b.head - b.bone.head_local).length, angle))
            c.pole_angle = math.radians(best[1])
            bpy.context.view_layer.update()
            print("RIG", b.name, "rest error", round(best[0], 2), "units at", best[1], "deg", flush=True)
for k in mods:
    k.show_viewport = True
for b in arm.pose.bones:
    b.rotation_mode = "XYZ"
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{WHO}_rig.blend"), compress=True)
print("RIG", WHO, len(names), "bones", len(P), "points", round(time.time() - start, 1), "s", flush=True)

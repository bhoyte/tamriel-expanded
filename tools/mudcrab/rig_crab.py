"""Give the cleaned crab wet black eyes, shell moss and a simple skeleton.

Run: blender -b --factory-startup -P tools/mudcrab/rig_crab.py
Reads crab.blend, writes crab_rig.blend. Side L is the animal's left (+x), the larger claw.
Every bone keeps the model's axes, so turning about x lifts a claw and y rolls it.
"""

import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, noise

OUT = Path(__file__).resolve().parents[2] / "pipeline" / "mudcrab"
random.seed(11)
bpy.ops.wm.open_mainfile(filepath=str(OUT / "crab.blend"))
scene = bpy.context.scene
crab = bpy.data.objects["Mudcrab"]
mesh = crab.data
co = np.empty(len(mesh.vertices) * 3, "f4")
mesh.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
edges = np.empty(len(mesh.edges) * 2, "i4")
mesh.edges.foreach_get("vertices", edges)
both = np.concatenate([edges.reshape(-1, 2), edges.reshape(-1, 2)[:, ::-1]])
both = both[np.argsort(both[:, 0], kind="stable")]
first = np.searchsorted(both[:, 0], np.arange(len(co) + 1))


def reach(point, allowed):
    """Every allowed vertex joined to the one nearest this point."""
    pick = np.flatnonzero(allowed)
    seed = pick[np.argmin(np.linalg.norm(co[pick] - np.array(point), axis=1))]
    seen = np.zeros(len(co), bool)
    seen[seed] = True
    edge = np.array([seed])
    while len(edge):
        n = first[edge + 1] - first[edge]
        at = np.repeat(first[edge], n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        nxt = np.unique(both[at, 1])
        edge = nxt[allowed[nxt] & ~seen[nxt]]
        seen[edge] = True
    return seen


def ramp(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


x, y, z = co.T
W = {"body": np.ones(len(co))}
W["ground"] = np.zeros(len(co))
heads = {"ground": (0, 0, 0), "body": (0, 0, 0.1)}
parent = {"body": "ground"}
report = {}

for s, k in ((1, "L"), (-1, "R")):
    ax = x * s
    out = ~((ax > 0.40) & (ax < 0.42) & (y > -0.27))  # One slice through the shoulder frees the whole claw
    claw = reach((0.50 * s, -0.45, 0.0), out)
    assert not claw[(ax < 0.40) & (y > -0.15)].any(), "The claw is still joined to the body"
    shoulder = np.array([0.43 * s, -0.09, 0.09])
    wrist = np.array([0.53 * s, -0.375, 0.085])
    hinge = np.array([(0.335 if s > 0 else 0.31) * s, -0.52, 0.015])
    rest, tips = claw & (ax < 0.16), []  # The two finger tips are separate pieces here
    while rest.sum() > 200:
        part = reach(co[np.flatnonzero(rest)[0]], rest)
        rest &= ~part
        if part.sum() > 200:
            tips.append((float(z[part].mean()), np.flatnonzero(part)[0]))
    assert len(tips) == 2, (k, tips)
    (_, low), (_, high) = sorted(tips)
    for cut in np.arange(0.16, 0.45, 0.01):  # Grow the upper finger back until it meets the lower one
        part = reach(co[high], claw & (ax < cut))
        if part[low]:
            break
        finger, edge_x = part, cut
    arm = np.where(claw, np.maximum(ramp(ax, 0.42, 0.50), ramp(-y, 0.15, 0.23)), 0)
    way = hinge - wrist
    hand = np.where(claw, ramp((co - wrist) @ (way / np.linalg.norm(way)), -0.035, 0.03), 0)
    snap = np.where(finger, 1.0, 0.0)
    # Soften the finger's root so it does not tear
    root = claw & ~finger & (ax < edge_x + 0.045) & (z > co[finger, 2][ax[finger] > edge_x - 0.02].min())
    snap = np.where(root, 1 - ramp(ax, edge_x, edge_x + 0.045), snap)
    W[f"finger.{k}"] = snap * hand * arm
    W[f"hand.{k}"] = hand * arm - W[f"finger.{k}"]
    W[f"arm.{k}"] = arm - hand * arm
    heads |= {f"arm.{k}": shoulder, f"hand.{k}": wrist, f"finger.{k}": np.array([edge_x * s + 0.02 * s, -0.53, 0.02])}
    parent |= {f"arm.{k}": "body", f"hand.{k}": f"arm.{k}", f"finger.{k}": f"hand.{k}"}
    # Eye stalk
    near = (np.abs(ax - 0.183) < 0.02) & (np.abs(z - 0.278) < 0.02) & (y < -0.15)
    front = co[near][:, 1].min()
    base, end = np.array([0.142 * s, front + 0.035, 0.222]), np.array([0.192 * s, front + 0.02, 0.292])
    along = np.clip((co - base) @ (end - base) / ((end - base) @ (end - base)), 0, 1.3)
    away = np.linalg.norm(co - base - along[:, None] * (end - base), axis=1)
    stalk = reach(end, (away < 0.038) & (z > 0.215) & (y < front + 0.075))
    W[f"eye.{k}"] = np.where(stalk, ramp(along, 0.05, 0.4) * (1 - ramp(away, 0.028, 0.038)), 0)
    heads[f"eye.{k}"], parent[f"eye.{k}"] = base, "body"
    report[k] = dict(claw=int(claw.sum()), finger=int(finger.sum()), root_x=round(float(edge_x), 2), stalk=int(stalk.sum()), eye_front=round(float(front), 3))
    W["body"] -= arm + W[f"eye.{k}"]
    legs = np.zeros(len(co), bool)
    for p in ((0.7, -0.23, -0.08), (0.8, 0.08, 0.05), (0.62, 0.47, -0.03)):
        legs |= reach((p[0] * s, p[1], p[2]), (ax > 0.42) & ~claw)
    plant = np.where(legs, 1 - ramp(z, -0.34, 0.12), 0)
    W["ground"] += plant
    W["body"] -= plant
W["body"] = np.clip(W["body"], 0, 1)

data = bpy.data.armatures.new("Crab bones")
rig = bpy.data.objects.new("Crab rig", data)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for name, head in heads.items():
    b = data.edit_bones.new(name)
    b.head = Vector([float(q) for q in head])
    b.tail, b.roll = b.head + Vector((0, 0.08, 0)), 0
for name, up in parent.items():
    data.edit_bones[name].parent = data.edit_bones[up]
bpy.ops.object.mode_set(mode="OBJECT")
for b in rig.pose.bones:
    b.rotation_mode = "XYZ"


def follow(o):
    o.parent = rig
    o.modifiers.new("Bones", "ARMATURE").object = rig


for name, w in W.items():
    g = crab.vertex_groups.new(name=name)
    step = np.round(w * 60).astype(int)
    for q in range(1, 61):
        who = np.flatnonzero(step == q)
        if len(who):
            g.add(who.tolist(), q / 60, "REPLACE")
follow(crab)

skin = mesh.materials[0]
n, l = skin.node_tree.nodes, skin.node_tree.links
bsdf = next(k for k in n if k.type == "BSDF_PRINCIPLED")
if bsdf.inputs["Roughness"].links:  # Wet shell
    wet = n.new("ShaderNodeMath")
    wet.operation, wet.inputs[1].default_value = "MULTIPLY", 0.62
    l.new(bsdf.inputs["Roughness"].links[0].from_socket, wet.inputs[0])
    l.new(wet.outputs[0], bsdf.inputs["Roughness"])
bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.35, 0.18


def plain(name, colour, rough, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*colour, 1), rough
    p.inputs["Coat Weight"].default_value, p.inputs["Coat Roughness"].default_value = coat, 0.03
    m.diffuse_color = (*colour, 1)
    return m


black = plain("Wet eye", (0.006, 0.005, 0.004), 0.12, 1.0)
for s, k in ((1, "L"), (-1, "R")):
    front = report[k]["eye_front"]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
    e = bpy.context.object
    e.name = f"Eye {k}"
    turn = Vector((0.045 * s, 0, 0.055)).to_track_quat("Z", "Y").to_matrix()
    for v in e.data.vertices:
        v.co = turn @ Vector((v.co.x * 0.0185, v.co.y * 0.021, v.co.z * 0.034)) + Vector((0.187 * s, front + 0.017, 0.279))
    e.data.shade_smooth()
    e.data.materials.append(black)
    e.vertex_groups.new(name=f"eye.{k}").add(list(range(len(e.data.vertices))), 1, "REPLACE")
    follow(e)

tuft = plain("Shell moss", (0.07, 0.095, 0.022), 0.9)
v, f = [], []
for face in mesh.polygons:  # Moss in patches on the back of the shell
    c = face.center
    if face.normal.z < 0.45 or c.z < 0.17 or (c.x / 0.42) ** 2 + ((c.y - 0.08) / 0.36) ** 2 > 1:
        continue
    if noise.noise(c * 5.5 + Vector((3, 8, 1))) < -0.05 or random.random() > 0.8:
        continue
    lean = (face.normal + Vector([random.gauss(0, 0.45) for _ in range(3)])).normalized() * random.uniform(0.0055, 0.022)
    side = lean.cross(Vector([random.gauss(0, 1) for _ in range(3)])).normalized() * 0.0013
    b = len(v)
    v += [c - side, c + side, c + lean]
    f.append((b, b + 1, b + 2))
d = bpy.data.meshes.new("Shell moss")
d.from_pydata(v, [], f)
d.materials.append(tuft)
o = bpy.data.objects.new("Shell moss", d)
scene.collection.objects.link(o)
o.vertex_groups.new(name="body").add(list(range(len(v))), 1, "REPLACE")
follow(o)
total = sum(W.values())
print("RIG", report, "weights", round(float(total.min()), 3), "to", round(float(total.max()), 3), "moss", len(f))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "crab_rig.blend"))

"""Reshape the film's crab into a female and a male mudcrab.

Run: blender -b --factory-startup -P tools/mudcrab/shape_crab.py -- her      (or him)
Reads crab_rig.blend, writes crab_her.blend or crab_him.blend with the same object names, so either can stand in for it.
From Skyrim: huge claws, a spined shell drawn to a point behind, brown back, dark limbs, pale mouth, two feelers, stones carried
on some shells and not others. From real crabs: grown females of the decorator crab Oregonia gracilis decorate heavily while grown
males carry little and grow bigger claws. So she carries the stone; he has the claws, the spines and a bare, barnacled back.
No game file is read here. The belly and leg joints stay where the other scripts expect them.
"""

import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

OUT = Path(__file__).resolve().parents[2] / "pipeline" / "mudcrab"
WHO = sys.argv[sys.argv.index("--") + 1]
HER = WHO == "her"
random.seed(4 if HER else 9)
CLAW = {"L": 1.40, "R": 1.30} if HER else {"L": 1.72, "R": 1.38}  # Against the shell; the game's are about 1.1 to 1.45 times ours
LEGS = {"front": ((0.43, -0.02, -0.03), (0.655, -0.17, 0.01), (0.474, -0.336, -0.37)), "middle": ((0.43, 0.125, -0.015), (0.70, 0.052, 0.135), (0.801, 0.121, -0.36)),
        "rear": ((0.42, 0.366, 0.09), (0.60, 0.378, 0.15), (0.524, 0.597, -0.322))}  # As in brood.py

bpy.ops.wm.open_mainfile(filepath=str(OUT / "crab_rig.blend"))
scene = bpy.context.scene
rig, crab = bpy.data.objects["Crab rig"], bpy.data.objects["Mudcrab"]
mesh = crab.data
count = len(mesh.vertices)
co = np.empty(count * 3, "f4")
mesh.vertices.foreach_get("co", co)
co = co.reshape(-1, 3).astype(float)
names = [g.name for g in crab.vertex_groups]
W = {n: np.zeros(count) for n in names}
for v in mesh.vertices:
    for g in v.groups:
        W[names[g.group]][v.index] = g.weight


def ramp(v, a, b):
    k = np.clip((v - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


hands = {k: W[f"hand.{k}"] + W[f"finger.{k}"] for k in "LR"}
claw = sum(hands.values()) + W["arm.L"] + W["arm.R"]
x, y, z = co.T
off, along = np.full(count, 9.0), np.zeros((count, 3))  # Distance from the nearest leg bone, and that place on it
for joints in LEGS.values():
    for s in (1, -1):
        for a, b in zip(joints, joints[1:]):
            a, b = np.array(a) * [s, 1, 1], np.array(b) * [s, 1, 1]
            k = np.clip((co - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            on = a + k[:, None] * (b - a)
            d = np.linalg.norm(co - on, axis=1)
            along[d < off], off = on[d < off], np.minimum(off, d)
leg = np.maximum(ramp(np.abs(x), 0.42, 0.50), 1 - ramp(off, 0.05, 0.09)) * (np.abs(x) > 0.34) * (1 - np.clip(claw, 0, 1))
shell = np.clip(W["body"] + W["eye.L"] + W["eye.R"], 0, 1) * (1 - leg)

# The shell: wider at the corners, higher in the middle, drawn in behind. Only above the leg sockets, so the belly stays put
new = co.copy()
top = ramp(z, 0.03, 0.16) * shell
back = ramp(y, 0.04, 0.42)
new[:, 0] = x * (1 - (0.17 if HER else 0.33) * back * top) * (1 + (0.09 if HER else 0.07) * np.exp(-(((y + 0.02) / 0.17) ** 2)) * ramp(np.abs(x), 0.15, 0.42) * top)
new[:, 1] = y + (0.05 if HER else 0.10) * back * np.exp(-((x / 0.32) ** 2)) * top
new[:, 2] = z + (0.055 if HER else 0.02) * np.exp(-((x / 0.32) ** 2) - ((y - 0.04) / 0.28) ** 2) * top
new += (co - along) * (0.20 * leg * (off < 0.16))[:, None]  # Stouter legs, on the same joints
bones = {b.name: np.array(b.head_local) for b in rig.data.bones}
for k in "LR":
    wrist, shoulder, h = bones[f"hand.{k}"], bones[f"arm.{k}"], hands[k]
    new += (co - wrist) * ((CLAW[k] - 1) * h)[:, None]
    axis = (wrist - shoulder) / np.linalg.norm(wrist - shoulder)
    r = co - shoulder
    new += (r - np.outer(r @ axis, axis)) * (0.32 * (CLAW[k] - 1) / 0.4 * W[f"arm.{k}"])[:, None]
mesh.vertices.foreach_set("co", new.astype("f4").ravel())
mesh.update()

# The finger's hinge moves with the bigger claw
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for k in "LR":
    b, wrist = rig.data.edit_bones[f"finger.{k}"], bones[f"hand.{k}"]
    b.head = Vector((wrist + (bones[f"finger.{k}"] - wrist) * CLAW[k]).tolist())
    b.tail, b.roll = b.head + Vector((0, 0.08, 0)), 0
bpy.ops.object.mode_set(mode="OBJECT")

# Colour: the photo texture's light and dark, in a mudcrab's colours. The belly keeps its own, to match the flap and hollow
mouth = np.exp(-((x / 0.15) ** 4) - ((z - 0.02) / 0.13) ** 4) * ramp(-y, 0.17, 0.24) * W["body"]
under = (1 - ramp(z, -0.03, 0.09)) * (1 - ramp(-y, 0.16, 0.26)) * shell
for name, values in (("dark", np.clip(claw + leg, 0, 1)), ("mouth", mouth), ("under", under), ("top", ramp(z, 0.10, 0.24) * shell)):
    mesh.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", values.astype("f4"))
skin = mesh.materials[0]
n, l = skin.node_tree.nodes, skin.node_tree.links
p = next(q for q in n if q.type == "BSDF_PRINCIPLED")
photo = p.inputs["Base Color"].links[0].from_socket
grey = n.new("ShaderNodeRGBToBW")
l.new(photo, grey.inputs[0])


def blend(a, b, mode, fac):
    m = n.new("ShaderNodeMix")
    m.data_type, m.blend_type = "RGBA", mode
    for socket, value in ((m.inputs[0], fac), (m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(value, bpy.types.NodeSocket):
            l.new(value, socket)
        else:
            socket.default_value = value
    return m.outputs[2]


def stain(colour, gain=3.4):
    k = n.new("ShaderNodeMath")
    k.operation, k.inputs[1].default_value = "MULTIPLY", gain
    l.new(grey.outputs[0], k.inputs[0])
    return blend(k.outputs[0], (*colour, 1), "MULTIPLY", 1)


def where(name):
    a = n.new("ShaderNodeAttribute")
    a.attribute_name = name
    return a.outputs["Fac"]


def patches(scale, low, high):
    at, tex, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMapRange")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = scale, 9
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = low, high
    l.new(at.outputs["Object"], tex.inputs["Vector"]), l.new(tex.outputs["Fac"], r.inputs["Value"])
    return r.outputs["Result"]


brown, mud, limb, seam, pale = ((0.185, 0.135, 0.083), (0.300, 0.235, 0.155), (0.112, 0.114, 0.112), (0.200, 0.095, 0.062), (0.48, 0.345, 0.21)) if HER else (
    (0.125, 0.088, 0.060), (0.205, 0.150, 0.098), (0.070, 0.084, 0.104), (0.190, 0.065, 0.045), (0.44, 0.30, 0.17))
c = blend(stain((0.075, 0.066, 0.052)), blend(stain(brown), stain(mud), "MIX", patches(5, 0.45, 0.68)), "MIX", where("top"))
c = blend(c, blend(stain(limb), stain(seam), "MIX", patches(7, 0.60, 0.80)), "MIX", where("dark"))
c = blend(c, stain(pale), "MIX", where("mouth"))
c = blend(c, blend(photo, (1.0, 0.90, 0.80, 1) if HER else (0.80, 0.58, 0.44, 1), "MULTIPLY", 1), "MIX", where("under"))
l.new(c, p.inputs["Base Color"])
p.inputs["Coat Weight"].default_value = 0.12
for q in n:
    if q.type == "MATH" and q.operation == "MULTIPLY" and abs(q.inputs[1].default_value - 0.62) < 1e-4:
        q.inputs[1].default_value = 0.85  # Damp, not polished

# Everything that sits on the shell, as one piece
bpy.data.objects.remove(bpy.data.objects["Shell moss"], do_unlink=True)
fixed = shell > 0.35
TREE = BVHTree.FromPolygons([Vector(v) for v in new.tolist()], [q.vertices[:] for q in mesh.polygons if fixed[q.vertices[0]] and fixed[q.vertices[1]]])


def drop(px, py):
    return TREE.ray_cast(Vector((px, py, 2)), Vector((0, 0, -1)))


def rim(angle):
    """The shell's edge in one direction: 0 is straight ahead, 90 the animal's side."""
    way, last = Vector((math.sin(angle), -math.cos(angle), 0)), None
    for i in range(80, 290):
        at = way * i / 400
        hit = drop(at.x, at.y + 0.03)
        if hit[0] is None or (last and last.z - hit[0].z > 0.05):
            break
        last = hit[0]
    return last, way


def matter(name, dark, light, scale, rough, bump, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    at, tex, r, b = (n.new(f"ShaderNode{k}") for k in ("TexCoord", "TexNoise", "ValToRGB", "Bump"))
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value, tex.inputs["Roughness"].default_value = scale, 11, 0.66
    a, c = r.color_ramp.elements
    a.position, c.position, a.color, c.color = 0.34, 0.68, (*dark, 1), (*light, 1)
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.012
    l.new(at.outputs["Object"], tex.inputs["Vector"]), l.new(tex.outputs["Fac"], r.inputs["Fac"]), l.new(r.outputs["Color"], p.inputs["Base Color"])
    l.new(tex.outputs["Fac"], b.inputs["Height"]), l.new(b.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value, p.inputs["Coat Weight"].default_value = rough, coat
    return m


half = lambda c, k: tuple(q * k for q in c)
HORN = matter("Shell spine", half(brown, 0.28), half(brown, 0.75), 16, 0.45, 0.5, 0.15)
STONE = matter("Carried stone", (0.040, 0.038, 0.030), (0.185, 0.170, 0.135), 7, 0.8, 0.9)  # The river's own stone
LIME = matter("Barnacle", (0.16, 0.14, 0.11), (0.38, 0.35, 0.29), 60, 0.85, 0.6)
MOSS = matter("Shell moss", (0.030, 0.042, 0.010), (0.085, 0.105, 0.028), 20, 0.9, 0.1)
WHIP = matter("Feeler", (0.020, 0.016, 0.012), (0.060, 0.045, 0.030), 40, 0.5, 0.1)
pieces = []


def piece(v, f, m, smooth=True):
    d = bpy.data.meshes.new("piece")
    d.from_pydata([tuple(q) for q in v], [], f)
    d.materials.append(m)
    if smooth:
        d.shade_smooth()
    o = bpy.data.objects.new("piece", d)
    scene.collection.objects.link(o)
    pieces.append(o)


def horn(root, way, length, thick):
    """A spine that swells out of the shell's edge and curves up to its tip."""
    way = way.normalized()
    u = way.orthogonal().normalized()
    w, v, sides, rows = way.cross(u), [], 18, 16
    for j in range(rows + 1):
        t = j / rows
        c = root + way * length * (1.25 * t - 0.25) + Vector((0, 0, 1)) * length * 0.16 * t * t
        r = thick * ((1 - t) ** 0.85 + 0.9 * math.exp(-t * 7)) * (1 + 0.05 * math.sin(t * 40)) + 0.0006
        v += [c + (u * math.cos(math.tau * i / sides) + w * math.sin(math.tau * i / sides)) * r * (1 + 0.16 * noise.noise(c * 26 + Vector((i * 0.4, 0, 0)))) for i in range(sides)]
    piece(v, [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(rows) for i in range(sides)], HORN)


SPINES = ((20, 0.075, 0.020, 0.8), (37, 0.045, 0.016, 0.3), (50, 0.055, 0.018, 0.25), (63, 0.065, 0.022, 0.2), (79, 0.150, 0.036, 0.2), (99, 0.105, 0.030, 0.12), (118, 0.045, 0.018, 0.1))  # Degrees, length, thickness, rise
for s in (1, -1):
    for angle, length, thick, rise in SPINES:
        root, way = rim(math.radians(angle) * s)
        if root:
            k = (0.8 if HER else 1.45) * random.uniform(0.9, 1.1)
            horn(root - Vector((0, 0, 0.012)), way + Vector((0, 0, rise)), length * k, thick * (0.95 if HER else 1.15))

seats = []


def stone(px, py, size, sink, seed):
    hit = drop(px, py)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6 if size[0] > 0.08 else 4, radius=1)
    o = bpy.context.object
    turn = hit[1].to_track_quat("Z", "Y").to_matrix()
    for q in o.data.vertices:
        a = q.co.copy()
        # Broken faces first, then lumps and grain
        flat = min(1.0, *(0.80 / max(1e-3, a.dot(Vector(d).normalized())) if a.dot(Vector(d).normalized()) > 0 else 9 for d in ((0.5, 0.2, 0.9), (-0.7, 0.3, 0.6), (0.2, -0.9, 0.5), (0.9, 0.5, 0.1), (-0.4, -0.7, 0.7), (-0.2, 0.9, 0.4))))
        r = flat * (1 + 0.16 * noise.noise(a * 1.3 + Vector((seed, 1, 2))) + 0.06 * noise.noise(a * 3.4 + Vector((seed, 5, 0))) + 0.018 * noise.fractal(a * 9, 1, 2, 4))
        q.co = turn @ Vector((a.x * r * size[0], a.y * r * size[1], a.z * r * size[2])) + hit[0] + hit[1] * size[2] * sink
    o.data.materials.clear()
    o.data.materials.append(STONE)
    o.data.shade_smooth()
    pieces.append(o)
    seats.append((px, py, max(size[:2])))
    v, f = [], []
    for q in o.data.polygons:  # Moss climbs it from the shell
        a = Vector(q.center)
        rise = (a.z - hit[0].z) / size[2]
        if HER and q.normal.z > 0.05 and noise.noise(a * 7 + Vector((seed, 0, 0))) > 0.35 * rise - 0.12:
            for _ in range(3 if size[0] > 0.08 else 1):
                lean = (q.normal + Vector([random.gauss(0, 0.5) for _ in range(3)])).normalized() * random.uniform(0.005, 0.016)
                side = lean.cross(Vector([random.gauss(0, 1) for _ in range(3)])).normalized() * 0.0013
                b = len(v)
                v += [a - side, a + side, a + lean]
                f.append((b, b + 1, b + 2))
    if f:
        piece(v, f, MOSS, False)


if HER:
    for px, py, size, sink, seed in ((0.035, -0.035, (0.225, 0.180, 0.195), 0.20, 3), (-0.235, -0.04, (0.085, 0.070, 0.062), 0.1, 8), (-0.15, 0.17, (0.070, 0.066, 0.045), 0.1, 12), (0.285, -0.02, (0.056, 0.046, 0.042), 0.1, 17), (-0.13, -0.17, (0.040, 0.034, 0.028), 0.1, 21)):
        stone(px, py, size, sink, seed)
else:
    stone(-0.13, 0.17, (0.034, 0.028, 0.020), 0.05, 5)
for _ in range(26 if HER else 70):  # Barnacles: small ringed cones, in clusters
    cx, cy = random.choice(((-0.22, -0.06), (0.24, 0.15), (0.02, -0.16)) if HER else ((-0.17, 0.02), (0.19, 0.10), (0.03, 0.22), (0.10, -0.12)))
    px, py, r = random.gauss(cx, 0.05), random.gauss(cy, 0.05), random.uniform(0.006, 0.019)
    hit = drop(px, py)
    if hit[0] is None or hit[0].z < 0.18 or any(math.hypot(px - a, py - b) < q for a, b, q in seats):
        continue
    turn, v, rows = hit[1].to_track_quat("Z", "Y").to_matrix(), [], ((1.35, -0.2), (1.0, 0.45), (0.72, 0.8), (0.52, 0.78), (0.36, 0.25), (0.02, 0.1))
    for rr, h in rows:
        v += [hit[0] + turn @ Vector((math.cos(a) * r * rr * (1 + 0.10 * math.sin(a * 6)), math.sin(a) * r * rr * (1 + 0.10 * math.sin(a * 6)), h * r)) for a in (math.tau * i / 24 for i in range(24))]
    piece(v, [(j * 24 + i, j * 24 + (i + 1) % 24, (j + 1) * 24 + (i + 1) % 24, (j + 1) * 24 + i) for j in range(len(rows) - 1) for i in range(24)], LIME)
for s in (1, -1):  # Feelers
    path = [Vector((0.080 * s, -0.335, 0.20)), Vector((0.095 * s, -0.40, 0.31)), Vector((0.135 * s, -0.43, 0.42)), Vector((0.20 * s, -0.41, 0.52))]
    v = []
    for i in range(25):
        t = i / 24 * 3
        k, q = min(int(t), 2), t - min(int(t), 2)
        a, b, c, d = path[max(0, k - 1)], path[k], path[k + 1], path[min(3, k + 2)]
        at = 0.5 * (2 * b + (c - a) * q + (2 * a - 5 * b + 4 * c - d) * q * q + (3 * b - a - 3 * c + d) * q**3)
        v += [at + Vector((math.cos(a_), math.sin(a_), 0)) * (0.0052 * (1 - i / 25) + 0.0008) for a_ in (math.tau * j / 8 for j in range(8))]
    piece(v, [(i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j) for i in range(24) for j in range(8)], WHIP)
v, f = [], []
for face in mesh.polygons:  # Moss: thick on her, round the foot of each stone; only a trace on him
    c = face.center
    if not fixed[face.vertices[0]] or face.normal.z < 0.45 or c.z < 0.17:
        continue
    near = min((math.hypot(c.x - a, c.y - b) / r for a, b, r in seats), default=9)
    patch = noise.noise(c * 5.5 + Vector((3, 8, 1)))
    want = (1.0 if near < 1.35 else 0.75 if patch > 0.02 else 0) if HER else (0.35 if patch > 0.24 else 0)
    if random.random() > want:
        continue
    lean = (face.normal + Vector([random.gauss(0, 0.45) for _ in range(3)])).normalized() * random.uniform(0.005, 0.021 if HER else 0.010)
    side = lean.cross(Vector([random.gauss(0, 1) for _ in range(3)])).normalized() * 0.0014
    b = len(v)
    v += [c - side, c + side, c + lean]
    f.append((b, b + 1, b + 2))
piece(v, f, MOSS, False)
bpy.ops.object.select_all(action="DESELECT")
for o in pieces:
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
bpy.ops.object.join()
o = bpy.context.object
o.name = o.data.name = "Shell moss"
o.data.transform(o.matrix_world)
o.matrix_world = Matrix.Identity(4)
o.vertex_groups.clear()
o.vertex_groups.new(name="body").add(list(range(len(o.data.vertices))), 1, "REPLACE")
o.parent = rig
o.modifiers.new("Bones", "ARMATURE").object = rig
print("SHAPE", WHO, "dressing", len(o.data.vertices), "moss", len(f), "size", [round(q, 2) for q in crab.dimensions])
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"crab_{WHO}.blend"))

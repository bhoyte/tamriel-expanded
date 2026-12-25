"""Fur test for the Skeever film: one pup with real strands, in the grey nest. Free; our own shape, no game files.

Run: blender -b --factory-startup -P tools/skeever/fur_test.py -- 50 48 fur.png 0            size %, samples, name, seconds (one still)
     blender -b --factory-startup -P tools/skeever/fur_test.py -- 50 24 nest_move 0 1 48 260000 7      ... first and last frame, strands each, how many pups
A name that starts with face or side uses that camera.
Writes pipeline/skeever/fur/. Strands are grown here, then Blender's own nodes clump and frizz them and pin them to the moving skin.
"""

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
exec(compile((HERE.parent / "graybox.py").read_text(encoding="utf-8").split("# The family\n")[0], "graybox.py", "exec"))  # The cellar, den and lights
glow = near  # The set's small warm lamp
OUT = HERE.parents[2] / "pipeline/skeever/fur"
OUT.mkdir(parents=True, exist_ok=True)
SIZE, SAMPLES, NAME = int(ARGS[0]), int(ARGS[1]), ARGS[2]
HAIRS = int(ARGS[6]) if len(ARGS) > 6 else 260000
dice = np.random.default_rng(5)

# The pup, in body lengths: chains of balls, then one skin. Each point is x, y, z, radius.
BODY = [(-0.44, 0, 0.16, 0.10), (-0.36, 0, 0.19, 0.165), (-0.20, 0, 0.22, 0.205), (0.02, 0, 0.21, 0.195), (0.18, 0, 0.20, 0.165), (0.29, 0, 0.205, 0.140)]
HEAD = [(0.29, 0, 0.205, 0.140), (0.40, 0, 0.215, 0.138), (0.49, 0, 0.192, 0.100), (0.57, 0, 0.170, 0.066), (0.625, 0, 0.162, 0.050), (0.650, 0, 0.164, 0.043)]
JAW = [(0.38, 0, 0.15, 0.10), (0.49, 0, 0.134, 0.062), (0.575, 0, 0.128, 0.036)]
TAIL = [(-0.42, 0, 0.13, 0.075), (-0.54, 0.02, 0.075, 0.048), (-0.70, 0.07, 0.045, 0.034), (-0.86, 0.10, 0.030, 0.022), (-1.00, 0.08, 0.022, 0.012)]


def sided(chain):
    return [[(x, s * y, z, r) for x, y, z, r in chain] for s in (1, -1)]


def toes(x, y, spread):
    return [[(x, y + k * spread * 0.5, 0.020, 0.017), (x + 0.050, y + k * spread, 0.014, 0.012), (x + 0.072, y + k * spread * 1.1, 0.010, 0.006)] for k in (-1.5, -0.5, 0.5, 1.5)]


FORE, HIND = [(0.17, 0.10, 0.15, 0.085), (0.18, 0.155, 0.085, 0.048), (0.21, 0.165, 0.040, 0.030), (0.255, 0.165, 0.022, 0.027)], [(-0.26, 0.12, 0.15, 0.125), (-0.20, 0.18, 0.09, 0.070), (-0.27, 0.195, 0.040, 0.032), (-0.16, 0.20, 0.022, 0.029)]
CHAINS = [("body", BODY), ("head", HEAD), ("jaw", JAW), ("tail", TAIL)]
for q, side in zip(sided(FORE), "LR"):
    CHAINS += [("fore" + side, q)] + [("toe fore" + side, k) for k in toes(0.27, q[-1][1], 0.021)]
for q, side in zip(sided(HIND), "LR"):
    CHAINS += [("hind" + side, q)] + [("toe hind" + side, k) for k in toes(-0.145, q[-1][1], 0.023)]
for s in (1, -1):  # Shut eyes bulge a little under the lids
    CHAINS.append(("lid", [(0.440, s * 0.083, 0.236, 0.046), (0.462, s * 0.079, 0.234, 0.044)]))


def near(p, chain):
    """Distance from points to a chain's skin, and how far along it they are."""
    best, along = np.full(len(p), 9.0), np.zeros(len(p))
    c = np.array(chain, float)
    for i, (a, b) in enumerate(zip(c, c[1:])):
        d = b[:3] - a[:3]
        k = np.clip((p - a[:3]) @ d / (d @ d), 0, 1)
        far = np.linalg.norm(p - a[:3] - k[:, None] * d, axis=1) - (a[3] + (b[3] - a[3]) * k)
        hit = far < best
        best[hit], along[hit] = far[hit], (i + k[hit]) / (len(c) - 1)
    return best, along


def build():
    v, f = [], []
    for _, chain in CHAINS:
        for a, b in zip(chain, chain[1:]):
            a, b = np.array(a), np.array(b)
            for k in np.linspace(0, 1, max(2, int(np.linalg.norm(b[:3] - a[:3]) / (0.25 * min(a[3], b[3]) + 0.004)))):
                x, y, z, r = a + (b - a) * k
                n = len(v)
                v += [(x + p * r, y + q * r, z + w * r) for p, q, w in BALL[0]]
                f += [tuple(n + i for i in face) for face in BALL[1]]
    for s in (1, -1):  # Small, pointed, early ears
        n = len(v)
        turn = Euler((-s * 0.55, -0.35, s * 0.55)).to_matrix()
        for p, q, w in BALL[0]:
            tip = (w + 1) / 2
            c = turn @ V((p * 0.013 - 0.012 * (1 - q * q), q * 0.052 * (1 - 0.75 * tip**1.6), w * 0.058 + 0.045))
            v.append((0.345 + c.x, s * 0.098 + c.y, 0.300 + c.z))
        f += [tuple(n + i for i in face) for face in BALL[1]]
    o = mesh("Pup", v, f, SKIN)
    m = o.modifiers.new("One skin", "REMESH")
    m.mode, m.voxel_size = "VOXEL", 0.0075
    d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = d
    b = bmesh.new()
    b.from_mesh(d)
    for _ in range(9):
        bmesh.ops.smooth_vert(b, verts=[q for q in b.verts if q.co.z > 0.055 and not (q.co.z > 0.31 and 0.28 < q.co.x < 0.46)], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.triangulate(b, faces=b.faces)
    b.normal_update()
    for q in b.verts:  # Loose baby skin: soft folds behind the head and at the shoulders
        x, z = q.co.x, q.co.z
        loose = math.exp(-(((x - 0.22) / 0.16) ** 2)) * min(1, max(0, (z - 0.12) / 0.1))
        q.co += q.normal * (0.0024 * loose * math.sin(x * 80 + 3 * math.sin(q.co.y * 14)) + 0.004 * noise.noise(q.co * 9))
        q.co *= PUP
    b.to_mesh(d)
    b.free()
    d.shade_smooth()
    return o


pup = build()
d = pup.data
P = np.empty(len(d.vertices) * 3)
d.vertices.foreach_get("co", P)
P = P.reshape(-1, 3) / PUP
where = {name: near(P, chain) for name, chain in {n + str(i): c for i, (n, c) in enumerate(CHAINS)}.items()}
smooth = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1))


def coat(p):
    """How much fur grows here: none on the nose, ears, feet and most of the tail."""
    x, y, z = p.T
    fur = np.ones(len(p))
    nose = near(p, HEAD)[1]
    face = near(p, HEAD)[0] < 0.03
    fur[face] *= 1 - smooth(0.66, 0.97, nose + 0.05 * np.clip((z - 0.17) / 0.06, 0, 1))[face]
    ear = (z > 0.325) & (x > 0.25) & (x < 0.46) & (np.abs(y) > 0.088)
    fur[ear] *= 1 - 0.97 * smooth(0.325, 0.350, z[ear])
    tail = near(p, TAIL)
    on = (tail[0] < 0.012) & (x < -0.46)
    fur[on] *= smooth(-0.68, -0.50, x[on])
    low = np.abs(y) > 0.10
    fur[low] *= smooth(0.030, 0.085, z[low])
    slit = np.minimum(*[np.linalg.norm((p - (0.453, s * 0.126, 0.236)) / (1.7, 1, 0.8), axis=1) for s in (1, -1)])
    return fur * (0.10 + 0.90 * smooth(0.012, 0.034, slit))


# Skin: pink where bare, greyer under the fur
c = d.color_attributes.new("skin", "FLOAT_COLOR", "POINT")
k = coat(P)[:, None]
tone = np.array((0.52, 0.255, 0.21)) * (1 - k) + np.array((0.20, 0.125, 0.10)) * k
c.data.foreach_set("color", np.c_[tone, np.ones(len(tone))].ravel())
m = paint("Pup skin", (0.5, 0.25, 0.2), rough=0.48)
N = m.node_tree
b = N.nodes["Principled BSDF"]
a = N.nodes.new("ShaderNodeVertexColor")
a.layer_name = "skin"
N.links.new(a.outputs["Color"], b.inputs["Base Color"])
b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Radius"].default_value, b.inputs["Subsurface Scale"].default_value = 0.35, (1.0, 0.35, 0.2), 0.5
t, bump, spot = N.nodes.new("ShaderNodeTexNoise"), N.nodes.new("ShaderNodeBump"), N.nodes.new("ShaderNodeTexCoord")
t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 4.5, 6, 0.35, 0.12
N.links.new(spot.outputs["Object"], t.inputs["Vector"]), N.links.new(t.outputs["Fac"], bump.inputs["Height"]), N.links.new(bump.outputs["Normal"], b.inputs["Normal"])
d.materials.clear()
d.materials.append(m)

# A skeleton, so the test covers movement as well
BONES = {"hips": ((-0.40, 0, 0.18), (-0.18, 0, 0.21), None), "chest": ((-0.18, 0, 0.21), (0.12, 0, 0.20), "hips"), "neck": ((0.12, 0, 0.20), (0.31, 0, 0.20), "chest"), "head": ((0.31, 0, 0.20), (0.64, 0, 0.16), "neck"), "tail1": ((-0.42, 0, 0.13), (-0.62, 0.04, 0.06), "hips"), "tail2": ((-0.62, 0.04, 0.06), (-1.0, 0.08, 0.02), "tail1")}
for s, side in ((1, "L"), (-1, "R")):
    BONES["fore" + side] = ((0.15, s * 0.12, 0.15), (0.24, s * 0.165, 0.03), "chest")
    BONES["hind" + side] = ((-0.27, s * 0.13, 0.14), (-0.22, s * 0.20, 0.03), "hips")
arm = bpy.data.objects.new("Rig", bpy.data.armatures.new("Rig"))
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for name, (h, e, up) in BONES.items():
    q = arm.data.edit_bones.new(name)
    q.head, q.tail = V(h) * PUP, V(e) * PUP
    q.parent = arm.data.edit_bones[up] if up else None
bpy.ops.object.mode_set(mode="OBJECT")
far = np.array([np.maximum(0.012, near(P, [(*h, 0), (*e, 0)])[0] - {"hips": 0.15, "chest": 0.16, "neck": 0.12, "head": 0.10}.get(n, 0.02)) for n, (h, e, _) in BONES.items()])
for i, n in enumerate(BONES):
    if n[-1] in "LR":  # A leg only pulls its own side
        far[i][P[:, 1] * (1 if n[-1] == "L" else -1) < 0.03] = 9
weight = far**-3.0
weight[weight < 0.02 * weight.max(0)] = 0
weight /= weight.sum(0)
for n, w in zip(BONES, weight):
    g = pup.vertex_groups.new(name=n)
    for i in np.nonzero(w > 0.01)[0]:
        g.add([int(i)], float(w[i]), "REPLACE")
pup.parent = arm
pup.modifiers.new("Rig", "ARMATURE").object = arm

# Unwrap every face on its own, so each strand knows exactly where it stands
uv = d.uv_layers.new(name="fur")
n = len(d.polygons)
side = math.ceil(math.sqrt(n / 2))
cell, slot = np.arange(n) // 2, np.arange(n) % 2
low = np.array([[(0.08, 0.05), (0.88, 0.05), (0.08, 0.85)], [(0.95, 0.95), (0.15, 0.95), (0.95, 0.15)]])[slot]
flat = (np.stack([cell % side, cell // side], 1)[:, None] + low) / side
uv.data.foreach_set("uv", flat.reshape(-1))
pup.add_rest_position_attribute = True

# Strands
tri = np.empty(n * 3, int)
d.polygons.foreach_get("vertices", tri)
tri = tri.reshape(-1, 3)
corner = P[tri]
cross = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
area = np.linalg.norm(cross, axis=1)
grow = coat(corner.mean(1))
pick = dice.choice(n, HAIRS, p=area * grow**0.7 / (area * grow**0.7).sum())
r1, r2 = np.sqrt(dice.random(HAIRS)), dice.random(HAIRS)
bary = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
root = (corner[pick] * bary[..., None]).sum(1)
nv = np.empty(len(d.vertices) * 3)
d.vertices.foreach_get("normal", nv)
up = (nv.reshape(-1, 3)[tri[pick]] * bary[..., None]).sum(1)
up /= np.linalg.norm(up, axis=1, keepdims=True)
x, y, z = root.T
flow = np.stack([-np.ones(HAIRS), np.sign(y) * 0.25 * smooth(0, 0.08, np.abs(y)), -0.55 * smooth(0.02, 0.14, np.abs(y))], 1)
on_leg = (np.abs(y) > 0.13) & (z < 0.12)
flow[on_leg] = (-0.3, 0, -1)
swirl = np.array([noise.noise_vector(V(q) * 5) for q in root])
flow += swirl * 0.55 + dice.normal(size=(HAIRS, 3)) * 0.16
flow -= up * (flow * up).sum(1, keepdims=True)
flow /= np.linalg.norm(flow, axis=1, keepdims=True)
long = 0.031 * (0.35 + 0.65 * grow[pick]) * (0.72 + 0.5 * dice.random(HAIRS)) * np.where(x > 0.36, 0.42 + 0.45 * (1 - smooth(0.34, 0.50, x)), 1) * np.where((z < 0.10) & (np.abs(y) < 0.12), 0.6, 1)
guard = dice.random(HAIRS) < 0.05  # A few longer, darker hairs stand through the down
long[guard] *= 1.55
steps = np.linspace(0, 1, 6)
lift = (0.62 + 0.22 * dice.random(HAIRS))[:, None] * (1 - 0.62 * steps) + 0.05  # Rises, then lies down along the body
seg = up[:, None] * np.sin(lift)[..., None] + flow[:, None] * np.cos(lift)[..., None]
points = np.concatenate([root[:, None], root[:, None] + np.cumsum(seg[:, :-1] * (long / 5)[:, None, None], 1)], 1)
h = bpy.data.hair_curves.new("Fur")
h.add_curves([6] * HAIRS)
h.attributes["position"].data.foreach_set("vector", (points * PUP).astype("f4").ravel())
thick = np.outer(np.where(guard, 0.014, 0.0095), (0.9, 1.0, 0.92, 0.72, 0.42, 0.06))
h.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", thick.astype("f4").ravel())
h.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE").data.foreach_set("vector", (flat[pick] * bary[..., None]).sum(1).astype("f4").ravel())
h.attributes.new("guard", "FLOAT", "CURVE").data.foreach_set("value", guard.astype("f4"))
h.surface, h.surface_uv_map = pup, "fur"
fur = bpy.data.objects.new("Fur", h)
scene.collection.objects.link(fur)
fur.parent = pup
with bpy.data.libraries.load(bpy.utils.resource_path("LOCAL") + "/datafiles/assets/nodes/procedural_hair_node_assets.blend") as (_, got):
    got.node_groups = ["Clump Hair Curves", "Frizz Hair Curves"]


def styled(name, **values):
    g = bpy.data.node_groups[name]
    q = fur.modifiers.new(name, "NODES")
    q.node_group = g
    for i in g.interface.items_tree:
        if i.item_type == "SOCKET" and i.in_out == "INPUT" and i.name in values:
            getattr(q.properties.inputs, i.identifier).value = values.pop(i.name)
    assert not values, values


styled("Clump Hair Curves", **{"Factor": 0.42, "Shape": 0.4, "Tip Spread": 0.05, "Guide Distance": 0.30, "Preserve Length": True})
styled("Frizz Hair Curves", **{"Factor": 0.6, "Distance": 0.03, "Shape": 0.5})
g = bpy.data.node_groups.new("Pin to skin", "GeometryNodeTree")
g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"), g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
i, o, pin = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput"), g.nodes.new("GeometryNodeDeformCurvesOnSurface")
g.links.new(i.outputs[0], pin.inputs[0]), g.links.new(pin.outputs[0], o.inputs[0])
fur.modifiers.new("Pin", "NODES").node_group = g

m = bpy.data.materials.new("Fur")
m.use_nodes = True
N = m.node_tree
N.nodes.clear()
end, s = N.nodes.new("ShaderNodeOutputMaterial"), N.nodes.new("ShaderNodeBsdfHairPrincipled")
s.parametrization = "MELANIN"
for key, value in {"Melanin": 0.62, "Melanin Redness": 0.06, "Roughness": 0.38, "Radial Roughness": 0.45, "Random Color": 0.35, "Random Roughness": 0.2}.items():
    s.inputs[key].default_value = value
darker, add = N.nodes.new("ShaderNodeAttribute"), N.nodes.new("ShaderNodeMath")
darker.attribute_name, add.operation = "guard", "MULTIPLY_ADD"
add.inputs[1].default_value, add.inputs[2].default_value = 0.20, 0.56
N.links.new(darker.outputs["Fac"], add.inputs[0]), N.links.new(add.outputs[0], s.inputs["Melanin"]), N.links.new(s.outputs[0], end.inputs[0])
h.materials.append(m)

# Lashless lids, claws and a few short whiskers ride on the bones
DARKER = paint("Lid line", (0.055, 0.025, 0.022), rough=0.5)


def thread(points, thick, m, bone):
    c = bpy.data.curves.new("Thread", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", thick, 2
    sp = c.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for q, (p, w) in zip(sp.points, points):
        q.co, q.radius = (*(V(p) * PUP), 1), w
    sp.use_endpoint_u, sp.order_u = True, 3
    c.materials.append(m)
    o = bpy.data.objects.new("Thread", c)
    scene.collection.objects.link(o)
    o.parent, o.parent_type, o.parent_bone = arm, "BONE", bone
    o.matrix_parent_inverse = (arm.matrix_world @ arm.pose.bones[bone].matrix @ Matrix.Translation((0, arm.data.bones[bone].length, 0))).inverted()


WHISKER = paint("Whisker", (0.05, 0.04, 0.035), rough=0.35)
for q in (1, -1):
    line = []
    for k in np.linspace(-1, 1, 9):  # The sealed lid, laid on the skin
        hit = pup.data.vertices[int(((P - (0.453 + 0.040 * k, q * 0.16, 0.232 - 0.006 * (1 - k * k) + 0.003 * k)) ** 2 * (4, 0.3, 4)).sum(1).argmin())]
        line.append((hit.co / PUP + hit.normal * 0.0015, 0.25 + 0.75 * (1 - k * k)))
    thread(line, 0.065, DARKER, "head")
    thread([((0.688, q * 0.017, 0.176), 1), ((0.684, q * 0.027, 0.170), 0.8), ((0.674, q * 0.036, 0.170), 0.3)], 0.13, DARKER, "head")  # Nostril
    for k in range(9):
        a, b = dice.uniform(-0.5, 0.5), dice.uniform(0.75, 1.15)
        p = V((0.585 - 0.012 * (k % 3), q * 0.056, 0.155 + 0.008 * (k // 3)))
        thread([(p, 1), (p + V((0.02, q * 0.07 * b, 0.02 + 0.02 * a)), 0.7), (p + V((-0.02, q * 0.14 * b, 0.01 + 0.06 * a)), 0.12)], 0.016, WHISKER, "head")


def twin(place, turn):
    """Another pup with its own skeleton and strands."""
    new = {}
    for o in (arm, pup, fur, *[q for q in scene.objects if q.parent == arm and q != pup]):
        k = new[o] = o.copy()
        scene.collection.objects.link(k)
    for o, k in new.items():
        k.parent = new.get(o.parent)
        if o.parent:
            k.parent_type, k.parent_bone, k.matrix_parent_inverse = o.parent_type, o.parent_bone, o.matrix_parent_inverse
    new[pup].modifiers["Rig"].object = new[arm]
    new[fur].data = h.copy()
    new[fur].data.surface = new[pup]
    new[arm].location, new[arm].rotation_euler = place, turn
    return new[arm]


LITTER = int(ARGS[7]) if len(ARGS) > 7 else 1


def pose(t, arm=arm):
    b = arm.pose.bones
    for q in b:
        q.rotation_mode = "XYZ"
    turn = lambda name, x, y, z: setattr(b[name], "rotation_euler", (x, y, z))
    w = 2 * pi * t / 2
    turn("hips", 0, 0, 0.10 + 0.05 * math.sin(w)), turn("chest", 0.05 + 0.03 * math.sin(w * 2), 0, 0.16 + 0.10 * math.sin(w)), turn("neck", 0.06 * math.sin(w), 0, 0.14 + 0.16 * math.sin(w - 0.6))
    turn("head", -0.05 + 0.13 * math.sin(w * 1 + 0.5), 0.10 * math.sin(w), 0.10 + 0.18 * math.sin(w - 1.0))
    turn("tail1", 0, 0, -0.25 + 0.2 * math.sin(w - 0.8)), turn("tail2", 0, 0, -0.45 + 0.35 * math.sin(w - 1.6))
    for k, name in enumerate(("foreL", "foreR", "hindL", "hindR")):
        turn(name, 0.22 * math.sin(w + k * 1.7), 0, 0)
    b["chest"].scale = (1 + 0.012 * math.sin(w * 3),) * 3


AT = V((3, 122, 0))
arm.location, arm.rotation_euler = V((AT.x, AT.y, bowl_height(AT.x, AT.y) + 1.7)), (0, 0, -pi / 2 + 0.10)
others = [(twin(V((x, y, bowl_height(x, y) + 1.7 + up)), (0, roll, yaw)), 0.3 * k + 0.2) for k, (x, y, up, yaw, roll) in enumerate([(-15, 131, 0, 0.5, 0), (15, 131, 0, 2.0, 0), (1, 134, 5.5, -1.1, 0.15), (-4, 141, 1, 0.3, 0), (13, 142, 2, 2.6, 0), (4, 126, 6.5, 2.9, -0.2)][: LITTER - 1])]
inside.energy, glow.energy, shaft.energy, hush.energy = 1.3e4, 0, 3e3, 0
light("AREA", (22, 104, 20), (3, 118, -6), (1.0, 0.78, 0.55), 1.9e4, 7)  # Warm key, high to the right
light("AREA", (-24, 134, 14), (3, 120, -5), (0.62, 0.80, 1.0), 2.6e4, 6)  # Cool edge from behind

cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera = cam
for q in [q for q in scene.objects if q.name.startswith("Scrap")]:
    bpy.data.objects.remove(q)  # The flat rags are only stand-ins
for q, k in ((SOFT, 0.42), (STRAW, 0.45), (HAY, 0.7)):  # Darker straw, so the pup is what we look at
    b = q.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
    b.default_value = (*[w * k for w in b.default_value[:3]], 1)
VIEWS = {"nest": ((-6, 86, 8), (6.6, 116.0, -5.2), 47, 0.16), "face": ((-5, 92, 5), (6.6, 111, -6.6), 62, 0.30), "side": ((-26, 106, 2), (4, 112, -7), 40, 0.4), "top": ((6, 106, 26), (6, 112, -8), 38, 0.4)}
at, aim, cam.data.lens, stop = next(v for k, v in VIEWS.items() if NAME.startswith(k) or k == "nest" and not any(NAME.startswith(q) for q in VIEWS))
cam.location = at
cam.rotation_euler = (V(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.clip_start, cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = 0.5, True, (V(aim) - cam.location).length - 1.5, stop

r, c = scene.render, scene.cycles
r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps, r.use_persistent_data = "CYCLES", 1080, 1920, SIZE, 24, True
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for q in prefs.devices:
    q.use = q.type == "OPTIX"
c.device, c.samples, c.use_denoising, c.denoiser, c.denoising_use_gpu, c.max_bounces = "GPU", SAMPLES, True, "OPENIMAGEDENOISE", True, 10
scene.cycles_curves.shape = "RIBBONS"
scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", 0.4
print("FUR faces", n, "strands", HAIRS, flush=True)
first, last = (int(ARGS[4]), int(ARGS[5])) if len(ARGS) > 5 else (1, 1)
for q in range(first, last + 1):
    t = float(ARGS[3]) + (q - 1) / 24
    pose(t)
    for rig, late in others:
        pose(t + late * 3, rig)
    r.filepath = str(OUT / (NAME if NAME.endswith(".png") else f"{NAME}/{q:04d}.png"))
    start = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"FUR frame {q}: {time.time() - start:.1f} s", flush=True)

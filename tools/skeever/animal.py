"""Turn the two Skeever models into clean, furred animals. Free and local; our own models, no game files.

Run: blender -b --factory-startup -P tools/skeever/animal.py -- mother 60 48 face      who, size %, samples, view (face, side, front, back)
Saves pipeline/skeever/model/<who>.blend and a portrait pipeline/skeever/model/<who>_<view>.png
Model space: nose at y = 0, tail at +y, feet at z = 0. One unit in the scene is one game unit, about 1.43 cm.
"""

import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ARGS = sys.argv[sys.argv.index("--") + 1 :]
WHO, SIZE, SAMPLES, VIEW = ARGS[0], int(ARGS[1]), int(ARGS[2]), ARGS[3]
MUM = WHO == "mother"
OUT = Path(__file__).resolve().parents[2] / "pipeline/skeever/model"
SCALE = 64.5 if MUM else 16.4  # Nose to tail root: 80 units for her, 21 for a pup
dice = np.random.default_rng(11 if MUM else 12)
step = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1))
bump = lambda p, at, r: np.exp(-(((p - np.array(at)) / np.array(r)) ** 2).sum(1))

bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(OUT / f"{WHO}_1.glb"))
raw = next(o for o in scene.objects if o.type == "MESH")
raw.data.transform(raw.matrix_world)
raw.parent, raw.matrix_world = None, Matrix()
d = raw.data


def coords(mesh):
    a = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


# Skin colour from the painted texture, one value per corner
P0 = coords(d)
P0 -= np.array([(P0[:, 0].min() + P0[:, 0].max()) / 2, P0[:, 1].min(), P0[:, 2].min()])
d.vertices.foreach_set("co", P0.ravel())
picture = next(n.image for n in d.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and any(k.to_socket.name == "Base Color" for k in n.outputs[0].links))
w, h = picture.size
px = np.empty(w * h * 4, "f4")
picture.pixels.foreach_get(px)
px = px.reshape(h, w, 4)[..., :3]
uv, corner = np.empty(len(d.loops) * 2), np.empty(len(d.loops), int)
d.uv_layers.active.data.foreach_get("uv", uv)
d.loops.foreach_get("vertex_index", corner)
uv = uv.reshape(-1, 2) % 1
tone0 = np.zeros((len(P0), 3))
tone0[corner] = px[(uv[:, 1] * (h - 1)).astype(int), (uv[:, 0] * (w - 1)).astype(int)]
tone0 = np.where(tone0 <= 0.04045, tone0 / 12.92, ((tone0 + 0.055) / 1.055) ** 2.4)
print("ANIMAL", WHO, "size", P0.max(0).round(3), flush=True)

# Whiskers modelled as thin wires come off; real ones go on later
b = bmesh.new()
b.from_mesh(d)
bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
if not MUM:
    b.normal_update()
    tree = BVHTree.FromBMesh(b)
    thin = []
    for v in b.verts:
        if v.co.y < 0.34:
            hit = tree.ray_cast(v.co - v.normal * 1e-4, -v.normal, 0.02)
            if hit[0] is not None and hit[3] < 0.009:
                thin.append(v)
    print("ANIMAL whisker points", len(thin), flush=True)
    bmesh.ops.delete(b, geom=thin, context="VERTS")
    b.verts.ensure_lookup_table()
    seen, groups = set(), []
    for v in b.verts:
        if v in seen:
            continue
        stack, group = [v], []
        seen.add(v)
        while stack:
            q = stack.pop()
            group.append(q)
            for e in q.link_edges:
                k = e.other_vert(q)
                if k not in seen:
                    seen.add(k)
                    stack.append(k)
        groups.append(group)
    groups.sort(key=len)
    bmesh.ops.delete(b, geom=[v for g in groups[:-1] for v in g], context="VERTS")
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
# Skeevers have four hind toes; the models came with five. The odd one is drawn back into the foot
stub, tip, wide = ((0.126, 1.111), (0.096, 1.075), 0.0145) if MUM else ((0.350, 1.122), (0.420, 1.118), 0.019)
line = (V(tip) - V(stub)).normalized()
for v in b.verts:
    s = math.copysign(1, v.co.x)
    q = V((abs(v.co.x), v.co.y)) - V(stub)
    along = q.dot(line)
    if along > 0 and v.co.z < (0.075 if MUM else 0.055) and (q - line * along).length < wide and along < (0.075 if MUM else 0.10):
        q = V(stub) + (q - line * along) * 0.75 + line * along * 0.06
        v.co.x, v.co.y = s * q.x, q.y
b.normal_update()
for v in b.verts:  # Ears are thinner than the grid below: thicken them first, or their tips get lost
    x, y, z = v.co
    if (z > 0.67 and abs(x) > 0.07 and 0.18 < y < 0.45) if MUM else (z > 0.30 and abs(x) > 0.11 and 0.25 < y < 0.56):
        v.co += v.normal * (0.0055 if MUM else 0.004)
b.to_mesh(d)
b.free()
m = raw.modifiers.new("Even skin", "REMESH")
m.mode, m.voxel_size = "VOXEL", 0.0036 if MUM else 0.0046
skin = bpy.data.meshes.new_from_object(raw.evaluated_get(bpy.context.evaluated_depsgraph_get()))
o = bpy.data.objects.new(WHO.title(), skin)
scene.collection.objects.link(o)
P = coords(skin)
tree = KDTree(len(P0))
for i, q in enumerate(P0):
    tree.insert(q, i)
tree.balance()
tone = tone0[[tree.find(q)[1] for q in P]]

# Landmarks, read off the model
x, y, z = P.T
if MUM:
    dark = (y > 0.10) & (y < 0.27) & (np.abs(x) > 0.03) & (z > 0.52) & (z < 0.72) & (tone.max(1) < 0.022)
else:
    dark = np.zeros(len(P), bool)
EYES = []
for s in (1, -1):
    q = P[dark & (x * s > 0)]
    if len(q) > 12:
        c = np.median(q, 0)
        q = q[np.linalg.norm(q - c, axis=1) < 0.03]
        EYES.append((q.mean(0), float(np.percentile(np.linalg.norm(q - q.mean(0), axis=1), 90))))
print("ANIMAL eyes", [(e[0].round(3), round(e[1], 4)) for e in EYES], flush=True)
TAIL = 1.24 if MUM else 1.28
END = P[:, 1].max()
if MUM:
    ear = step(0.665, 0.70, z + 0.10 * np.clip(np.abs(x) - 0.08, 0, 1)) * (np.abs(x) > 0.062) * (y > 0.20) * (y < 0.42)
    bridge = np.clip(bump(P, (0, 0.02, 0.50), (0.075, 0.10, 0.09)) * 1.5 + bump(P, (0, 0.11, 0.585), (0.052, 0.075, 0.045)) * 1.25, 0, 1)
    shin = 1 - step(0.13, 0.25, z)
    shin[(y > TAIL - 0.02) & (np.abs(x) < 0.09)] = 0
    tip = step(TAIL + 0.44, TAIL + 0.52, y)
else:
    ear = step(0.285, 0.315, z) * (np.abs(x) > 0.115) * (y > 0.345) * (y < 0.55)
    shell = BVHTree.FromPolygons([V(q) for q in P], [tuple(q.vertices) for q in skin.polygons])
    for i in np.nonzero(ear > 0)[0]:  # Only the thin flap is ear; the neck behind it keeps its fur
        n = skin.vertices[i].normal
        hit = shell.ray_cast(V(P[i]) - n * 1e-3, -n, 0.06)
        ear[i] *= hit[0] is not None
    bridge = np.clip(bump(P, (0, 0.0, 0.10), (0.075, 0.06, 0.08)) * 1.5 + bump(P, (0, 0.065, 0.165), (0.032, 0.05, 0.04)), 0, 1)
    shin = 1 - step(0.035, 0.085, z)
    shin[np.abs(x) < 0.17] = 0
    tip = step(TAIL + 0.01, TAIL + 0.13, y)
lid = np.zeros(len(P))
for c, r in EYES:
    lid = np.maximum(lid, 1 - step(r * 1.25, r * 1.9, np.linalg.norm(P - c, axis=1)))
if not MUM:  # Her pup's sealed lids stay almost bare
    for s in (1, -1):
        lid = np.maximum(lid, 0.85 * bump(P, (s * 0.115, 0.17, 0.185), (0.03, 0.035, 0.022)))
bare = np.clip(np.maximum.reduce([ear, bridge, shin, tip, lid]), 0, 1)
fur = 1 - bare

# Reshape: smooth the sculpted fur so real strands can replace it, and give her head more weight
b = bmesh.new()
b.from_mesh(skin)
b.verts.ensure_lookup_table()
soft = [v for v in b.verts if fur[v.index] > 0.6]
for _ in range(14 if MUM else 5):
    bmesh.ops.smooth_vert(b, verts=soft, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
b.to_mesh(skin)
b.free()
P = coords(skin)
if MUM:
    k = (1 - step(0.27, 0.46, P[:, 1]))[:, None]
    root = np.array((0, 0.40, 0.565))
    P = P + k * (P - root) * np.array((0.14, 0.08, 0.15))
    muzzle = np.exp(-(((P[:, 1] - 0.05) / 0.12) ** 2))[:, None]  # A deeper, blunter nose
    P[:, 2:] += muzzle * (P[:, 2:] - 0.53) * 0.10
    P[:, :1] += muzzle * P[:, :1] * 0.10
    P[:, :1] *= 1 - 0.24 * np.exp(-(((P[:, 1:2] + 0.03) / 0.075) ** 2))  # Narrow at the very tip, or she looks like a pig
    EYES = [(c + (1 - step(0.27, 0.46, c[1])) * (c - root) * np.array((0.14, 0.08, 0.15)), r * 1.12) for c, r in EYES]
skin.vertices.foreach_set("co", (P * SCALE).ravel())
skin.update()
o.data.shade_smooth()
nv = np.empty(len(P) * 3)
skin.vertices.foreach_get("normal", nv)
nv = nv.reshape(-1, 3)
if MUM:  # Fine, crossing wrinkles on the bare bridge of the muzzle
    def crease(q):
        w = 3.0 * noise.noise(V(q * 11))
        a = 1 - abs(noise.noise(V((q[0] * 9, q[1] * 70 + w, q[2] * 14))))
        c = 1 - abs(noise.noise(V((q[0] * 60 + w, q[1] * 105, q[2] * 62 + 7))))
        return a**9 + 0.25 * c**6

    fold = np.array([crease(q) for q in P]) * np.clip(bridge * 1.3, 0, 1) * step(-0.024, 0.004, P[:, 1])
    P = P - nv * (0.0026 * fold)[:, None]
    skin.vertices.foreach_set("co", (P * SCALE).ravel())
    skin.update()

# Colour
mix = lambda a, c, k: a * (1 - k[:, None]) + np.array(c) * k[:, None]
grain = np.array([noise.noise(V(q * 22)) for q in P])
if MUM:
    tone = np.clip(tone * 1.05, 0, 1)
    grey = 1 - step(0.12, 0.36, P[:, 1])
    tone *= (1 - 0.38 * grey)[:, None]  # Her face is greyer than her back
    tone = mix(tone, (0.225, 0.135, 0.120), np.clip(bridge * 0.88 + 0.12 * grain * bridge, 0, 1))
    tone *= (1 - 0.34 * np.clip(fold, 0, 1))[:, None]
    rim = np.maximum.reduce([np.exp(-(((np.linalg.norm(P - c, axis=1) - r * 1.25) / (r * 0.55)) ** 2)) for c, r in EYES])
    tone = mix(tone, (0.030, 0.020, 0.018), 0.85 * rim)
    tone = mix(tone, (0.19, 0.10, 0.085), 0.5 * ear)
    tone = mix(tone, (0.17, 0.095, 0.08), 0.60 * shin)
    tone = mix(tone, (0.42, 0.20, 0.17), 0.85 * tip)
else:
    tone = mix(tone, (0.30, 0.165, 0.125), 0.55 * bridge)  # Softens the bright pink stripe
strand_tone = tone.copy()
layer = skin.color_attributes.new("skin", "FLOAT_COLOR", "POINT")
under = mix(tone, (0.17, 0.11, 0.095) if MUM else (0.30, 0.17, 0.135), 0.55 * fur)
layer.data.foreach_set("color", np.c_[under, np.ones(len(P))].ravel())


def shade(name, rough, sss, attribute=None, color=(0.5, 0.5, 0.5)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = m.node_tree
    s = N.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value, s.inputs["Roughness"].default_value = (*color, 1), rough
    if attribute:
        a = N.nodes.new("ShaderNodeVertexColor")
        a.layer_name = attribute
        N.links.new(a.outputs["Color"], s.inputs["Base Color"])
    s.inputs["Subsurface Weight"].default_value, s.inputs["Subsurface Radius"].default_value, s.inputs["Subsurface Scale"].default_value = sss, (1, 0.35, 0.2), 0.012 * SCALE
    return m, N, s


m, N, s = shade("Skin", 0.50 if MUM else 0.46, 0.08 if MUM else 0.25, "skin")
t, bmp, at = N.nodes.new("ShaderNodeTexNoise"), N.nodes.new("ShaderNodeBump"), N.nodes.new("ShaderNodeTexCoord")
t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 150 / SCALE, 7, 0.45, 0.004 * SCALE
N.links.new(at.outputs["Object"], t.inputs["Vector"]), N.links.new(t.outputs["Fac"], bmp.inputs["Height"]), N.links.new(bmp.outputs["Normal"], s.inputs["Normal"])
skin.materials.clear()
skin.materials.append(m)

# Eyes: amber-brown, dark pupil, wet
for c, r in EYES:
    n = nv[np.linalg.norm(P - c, axis=1).argmin()]
    n = V(n * (1, 0.6, 0.6)).normalized()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48, radius=r * 1.30 * SCALE, location=V((c - np.array(n) * r * 0.72) * SCALE))
    e = bpy.context.object
    e.name, e.rotation_mode, e.rotation_quaternion = "Eye", "QUATERNION", n.to_track_quat("Z", "Y")
    e.data.shade_smooth()
    m, N, s = shade("Eye", 0.03, 0)
    s.inputs["Coat Weight"].default_value = 1
    g, k, ramp, sep = N.nodes.new("ShaderNodeTexCoord"), N.nodes.new("ShaderNodeSeparateXYZ"), N.nodes.new("ShaderNodeValToRGB"), None
    N.links.new(g.outputs["Generated"], k.inputs[0]), N.links.new(k.outputs["Z"], ramp.inputs[0]), N.links.new(ramp.outputs[0], s.inputs["Base Color"])
    c0 = ramp.color_ramp
    c0.elements[0].position, c0.elements[0].color = 0.60, (0.012, 0.006, 0.004, 1)
    c0.elements[1].position, c0.elements[1].color = 0.95, (0.002, 0.001, 0.001, 1)
    for p, v in ((0.74, (0.018, 0.007, 0.002, 1)), (0.83, (0.120, 0.040, 0.008, 1)), (0.905, (0.070, 0.022, 0.004, 1)), (0.928, (0.002, 0.001, 0.001, 1))):
        c0.elements.new(p).color = v
    e.data.materials.append(m)
    e.parent = o

# Strands grow from triangles; each remembers its place on the skin so it can follow a moving body
b = bmesh.new()
b.from_mesh(skin)
bmesh.ops.triangulate(b, faces=b.faces)
b.to_mesh(skin)
b.free()
n = len(skin.polygons)
tri = np.empty(n * 3, int)
skin.polygons.foreach_get("vertices", tri)
tri = tri.reshape(-1, 3)
C = P[tri]
area = np.linalg.norm(np.cross(C[:, 1] - C[:, 0], C[:, 2] - C[:, 0]), axis=1)
grow = fur[tri].mean(1)
HAIRS = 620000 if MUM else 260000
chance = area * np.clip(grow, 0.025 if MUM else 0.03, 1) ** 0.8  # Even bare skin carries a little down
pick = dice.choice(n, HAIRS, p=chance / chance.sum())
r1, r2 = np.sqrt(dice.random(HAIRS)), dice.random(HAIRS)
bary = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)[..., None]
on = lambda a: (a[tri[pick]] * (bary if a.ndim == 2 else bary[..., 0])).sum(1)
root, up, g, tint = on(P), on(nv), grow[pick], on(strand_tone)
up /= np.linalg.norm(up, axis=1, keepdims=True)
x, y, z = root.T
side = np.sign(x) * step(0, 0.07, np.abs(x))
flow = np.stack([0.30 * side, np.ones(HAIRS), -0.55 * np.abs(side)], 1)
leg = (z < (0.36 if MUM else 0.07)) & (y < TAIL)
flow[leg] = (0, 0.35, -1)
tail = y > TAIL
flow[tail] = (0, 1, -0.55 if MUM else -0.1)
head = y < (0.24 if MUM else 0.3)
flow[head] = np.stack([0.45 * side, np.ones(HAIRS), 0.25 - 0.35 * np.abs(side)], 1)[head]
flow += np.array([noise.noise_vector(V(q) * (9 if MUM else 6)) for q in root]) * (0.45 if MUM else 0.5) + dice.normal(size=(HAIRS, 3)) * 0.15
flow -= up * (flow * up).sum(1, keepdims=True)
flow /= np.linalg.norm(flow, axis=1, keepdims=True)
if MUM:
    long = 0.026 + 0.042 * step(0.20, 0.42, y) * step(0.24, 0.44, z)
    ruff = np.exp(-(((y - 0.42) / 0.10) ** 2)) * step(0.30, 0.42, z)
    ridge = np.exp(-((x / 0.026) ** 2)) * step(0.30, 0.40, y) * (1 - step(1.08, 1.22, y)) * (up[:, 2] > 0.4)
    long = long * (1 + 0.45 * ruff + 0.95 * ridge)
    long[tail] = 0.020
    long[head] = 0.011 + 0.018 * step(0.12, 0.24, y[head])
else:
    ridge = np.zeros(HAIRS)
    long = np.where(head, 0.020, 0.034)
    long[tail] = 0.014
long = long * (0.30 + 0.70 * g) * (0.70 + 0.5 * dice.random(HAIRS))
guard = dice.random(HAIRS) < 0.06
long[guard] *= 1.45
K = 7
along = np.linspace(0, 1, K)
lift = (0.50 + 0.25 * dice.random(HAIRS) + 0.55 * ridge)[:, None] * (1 - 0.60 * along) + 0.05
seg = up[:, None] * np.sin(lift)[..., None] + flow[:, None] * np.cos(lift)[..., None]
seg[..., 2] -= (0.10 if MUM else 0.03) * along
pts = np.concatenate([root[:, None], root[:, None] + np.cumsum(seg[:, :-1] * (long / (K - 1))[:, None, None], 1)], 1)
hair = bpy.data.hair_curves.new("Fur")
hair.add_curves([K] * HAIRS)
hair.attributes["position"].data.foreach_set("vector", (pts * SCALE).astype("f4").ravel())
fat = (0.030 if MUM else 0.0098) * np.where(guard, 1.5, 1.0)
hair.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", np.outer(fat, 0.06 + 0.94 * (1 - along**2.2)).astype("f4").ravel())
if MUM:  # Pale back, charcoal below, silver mixed through
    tint = tint * (0.80 + 0.5 * dice.random(HAIRS))[:, None]
    silver = dice.random(HAIRS) < 0.16
    tint[silver] = tint[silver] * 0.4 + np.array((0.50, 0.48, 0.45)) * 0.6
else:
    tint = tint * (0.95 + 0.5 * dice.random(HAIRS))[:, None]
tint = np.clip(tint, 0, 1) ** (1.45 if MUM else 1.55) * (1.0 if MUM else 1.25)
tint[guard] *= 0.55
hair.attributes.new("tint", "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.c_[np.clip(tint, 0.004, 0.9), np.ones(HAIRS)].astype("f4").ravel())
flat = skin.uv_layers.new(name="fur")
cols = math.ceil(math.sqrt(n / 2))
cell, slot = np.arange(n) // 2, np.arange(n) % 2
place = (np.stack([cell % cols, cell // cols], 1)[:, None] + np.array([[(0.08, 0.05), (0.88, 0.05), (0.08, 0.85)], [(0.95, 0.95), (0.15, 0.95), (0.95, 0.15)]])[slot]) / cols
flat.data.foreach_set("uv", place.reshape(-1))
hair.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE").data.foreach_set("vector", (place[pick] * bary).sum(1).astype("f4").ravel())
hair.surface, hair.surface_uv_map, o.add_rest_position_attribute = o, "fur", True
coat = bpy.data.objects.new("Fur", hair)
scene.collection.objects.link(coat)
coat.parent = o
with bpy.data.libraries.load(bpy.utils.resource_path("LOCAL") + "/datafiles/assets/nodes/procedural_hair_node_assets.blend") as (_, got):
    got.node_groups = ["Clump Hair Curves", "Frizz Hair Curves"]


def styled(name, **values):
    group = bpy.data.node_groups[name]
    q = coat.modifiers.new(name, "NODES")
    q.node_group = group
    for i in group.interface.items_tree:
        if i.item_type == "SOCKET" and i.in_out == "INPUT" and i.name in values:
            getattr(q.properties.inputs, i.identifier).value = values.pop(i.name)
    assert not values, values


styled("Clump Hair Curves", **{"Factor": 0.62 if MUM else 0.4, "Shape": 0.4, "Tip Spread": (0.10 if MUM else 0.045), "Guide Distance": 0.95 if MUM else 0.28, "Preserve Length": True})
styled("Frizz Hair Curves", **{"Factor": 0.7, "Distance": 0.14 if MUM else 0.03, "Shape": 0.5})
m = bpy.data.materials.new("Fur")
m.use_nodes = True
N = m.node_tree
N.nodes.clear()
end, s, a = N.nodes.new("ShaderNodeOutputMaterial"), N.nodes.new("ShaderNodeBsdfHairPrincipled"), N.nodes.new("ShaderNodeAttribute")
s.parametrization, a.attribute_name = "COLOR", "tint"
s.inputs["Roughness"].default_value, s.inputs["Radial Roughness"].default_value = 0.42, 0.5
N.links.new(a.outputs["Color"], s.inputs["Color"]), N.links.new(s.outputs[0], end.inputs[0])
hair.materials.append(m)

# Whiskers: a few, dark and wiry
wire, _, _ = shade("Whisker", 0.35, 0, color=(0.03, 0.024, 0.02))
for q in (1, -1):
    for k in range(13 if MUM else 9):
        at = np.array((q * (0.058 if MUM else 0.06), (0.055 if MUM else 0.035) + 0.013 * (k % 4), (0.485 if MUM else 0.075) + 0.013 * (k // 4)))
        i = np.linalg.norm(P - at, axis=1).argmin()
        p, u = P[i], nv[i]
        ln = (0.21 if MUM else 0.09) * dice.uniform(0.6, 1.1)
        out = u * 0.8 + np.array((q * 0.5, 0.75, dice.uniform(-0.35, 0.25)))
        out /= np.linalg.norm(out)
        c = bpy.data.curves.new("Whisker", "CURVE")
        c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", (0.075 if MUM else 0.013), 2
        sp = c.splines.new("NURBS")
        sp.points.add(3)
        for v, t in zip(sp.points, (0, 0.35, 0.7, 1)):
            v.co, v.radius = (*((p + out * ln * t + np.array((0, 0.25, -0.35)) * ln * t * t) * SCALE), 1), 1 - 0.92 * t
        sp.use_endpoint_u, sp.order_u = True, 3
        c.materials.append(wire)
        k0 = bpy.data.objects.new("Whisker", c)
        scene.collection.objects.link(k0)
        k0.parent = o
bpy.data.objects.remove(raw)
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{WHO}.blend"), compress=True)

# Portrait
L = 100 if MUM else 25.4
views = {"face": ((-0.34, -0.42, 0.10), (0, 0.20, 0.60), 0.80) if MUM else ((-0.42, -0.42, 0.24), (0, 0.33, 0.14), 0.95), "side": ((-1, -0.02, 0.10), (0, 0.80, 0.42), 1.75), "front": ((0, -1, 0.10), (0, 0.2, 0.42), 1.05), "back": ((-0.6, 0.8, 0.5), (0, 0.9, 0.40), 1.7)}
d0, aim, wide = views[VIEW]
if not MUM and VIEW != "face":
    aim, wide = (0, 0.75, 0.14), 1.7
d0, aim = V(d0).normalized(), V(aim) * SCALE
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera, cam.data.lens = cam, 85
far = wide * SCALE * 85 / 36
cam.location = aim + d0 * far
cam.rotation_euler = (-d0).to_track_quat("-Z", "Y").to_euler()
cam.data.clip_end, cam.data.clip_start = far * 10, far * 0.02
cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = VIEW == "face", far - 0.12 * SCALE, 85 / 1000 / 0.0025 / SCALE * 0.9
bpy.ops.mesh.primitive_plane_add(size=60 * SCALE)
floor, _, _ = shade("Floor", 0.9, 0, color=(0.045, 0.038, 0.032))
bpy.context.object.data.materials.append(floor)


def lamp(place, power, color, size):
    q = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "AREA"))
    scene.collection.objects.link(q)
    q.location = aim + V(place) * SCALE
    q.rotation_euler = (aim - q.location).to_track_quat("-Z", "Y").to_euler()
    q.data.energy, q.data.color, q.data.size = power * SCALE**2, color, size * SCALE


lamp((-1.3, -1.0, 1.3), 32, (1.0, 0.86, 0.70), 0.9), lamp((1.2, 1.2, 1.1), 15, (0.80, 0.89, 1.0), 0.8), lamp((0.9, -1.6, 0.3), 7, (1.0, 0.93, 0.85), 1.6)
scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.020, 0.022, 0.026, 1)
r, c = scene.render, scene.cycles
r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", 1400, 1100, SIZE
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for q in prefs.devices:
    q.use = q.type == "OPTIX"
c.device, c.samples, c.use_denoising, c.denoiser, c.denoising_use_gpu, c.max_bounces = "GPU", SAMPLES, True, "OPENIMAGEDENOISE", True, 12
scene.cycles_curves.shape = "RIBBONS"
scene.view_settings.view_transform = "AgX"
r.filepath = str(OUT / f"{WHO}_{VIEW}.png")
start = time.time()
bpy.ops.render.render(write_still=True)
print(f"ANIMAL {WHO} {len(P)} points, {HAIRS} strands, frame {time.time() - start:.1f} s", flush=True)

"""Turn the generated crab into the film's crab: six walking legs, two claws.

Run: blender -b --factory-startup -P tools/mudcrab/clean_crab.py
The generated model has a fourth pair of leg stubs. They are cut at the socket.
"""
from pathlib import Path

import bpy
import numpy as np

OUT = Path(__file__).resolve().parents[2] / "pipeline" / "mudcrab"
STUB = np.array([0.62, 0.24, 0.12])  # A point on the stub, before scaling
FACES = 400_000

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(OUT / "crab_meshy.glb"))
crab = next(o for o in bpy.data.objects if o.type == "MESH")
bpy.context.view_layer.objects.active = crab
crab.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=1e-6)
bpy.ops.object.mode_set(mode="OBJECT")

mesh = crab.data
co = np.empty(len(mesh.vertices) * 3, "f4")
mesh.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
edges = np.empty(len(mesh.edges) * 2, "i4")
mesh.edges.foreach_get("vertices", edges)
edges = edges.reshape(-1, 2)


both = np.concatenate([edges, edges[:, ::-1]])
both = both[np.argsort(both[:, 0], kind="stable")]
first = np.searchsorted(both[:, 0], np.arange(len(co) + 1))


def reach(seed, allowed):
    """Every vertex joined to the seed through allowed vertices."""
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


def nearest(point):
    return np.argmin(np.linalg.norm(co - np.array(point), axis=1))


def stub(side):
    """The furthest-in cut that still separates the stub from its neighbours."""
    best = None
    for cut in np.arange(0.5, 0.2, -0.02):
        part = reach(nearest(STUB * [side, 1, 1]), co[:, 0] * side > cut)
        if np.ptp(co[part, 1]) > 0.25:  # It has joined another leg or the shell
            break
        best = cut, part
    return best


for side in (1, -1):  # Is the front walking leg joined to the claw?
    leg = reach(nearest([side * 0.7, -0.23, -0.08]), co[:, 0] * side > 0.42)
    print("FRONT LEG side", side, "vertices", int(leg.sum()), "reaches y", np.round(co[leg, 1].min(), 2), "to", np.round(co[leg, 1].max(), 2), "inner x", np.round((co[leg, 0] * side).min(), 2))

gone = np.zeros(len(co), bool)
for side in (1, -1):
    cut, part = stub(side)
    gone |= part
    print("STUB side", side, "cut at", round(float(cut), 2), "vertices", int(part.sum()))
mesh.vertices.foreach_set("select", gone)
mesh.edges.foreach_set("select", gone[edges].all(1))
mesh.polygons.foreach_set("select", np.zeros(len(mesh.polygons), bool))
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_mode(type="VERT")
bpy.ops.mesh.delete(type="VERT")
bpy.ops.mesh.select_all(action="DESELECT")
bpy.ops.mesh.select_non_manifold(extend=False, use_wire=False, use_multi_face=False, use_non_contiguous=False, use_verts=False)
bpy.ops.mesh.fill_holes(sides=0)
bpy.ops.object.mode_set(mode="OBJECT")
small = crab.modifiers.new("Lighter", "DECIMATE")
small.ratio = min(1, FACES / len(mesh.polygons))
bpy.ops.object.modifier_apply(modifier=small.name)
crab.name = crab.data.name = "Mudcrab"
print("CLEAN faces", len(crab.data.polygons), "size", [round(x, 2) for x in crab.dimensions])
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "crab.blend"))

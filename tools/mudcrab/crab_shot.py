"""Put the cleaned crab in the set and render the standoff's start frame (shot 5).

Run: blender -b --factory-startup -P tools/mudcrab/crab_shot.py -- <percent> <samples>
Needs mudcrab_set.blend and crab.blend. Writes shot5_start.png and shot5.blend to pipeline/mudcrab/.
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, noise

OUT = Path(__file__).resolve().parents[2] / "pipeline" / "mudcrab"
PERCENT, SAMPLES = (int(a) for a in sys.argv[-2:])
SCALE, TURN, LEDGE = 0.55, math.radians(20), -0.05  # Leg span about 1 m; feet just under water
AT = Vector((0.0, -0.12, 0.0))
random.seed(11)

bpy.ops.wm.open_mainfile(filepath=str(OUT / "mudcrab_set.blend"))
scene = bpy.context.scene
for name in ("STAND-IN crab stone", "Moss tufts"):
    bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)


def ledge(x, y, z):
    """How far to move the ground so the crab stands on a small flat of gravel."""
    r = math.hypot((x - AT.x) / 0.85, (y - AT.y) / 0.7)
    t = min(max((1.55 - r) / 0.75, 0), 1)
    bumps = 0.02 * noise.fractal(Vector((x * 5, y * 5, 2)), 1, 2, 4)
    return (LEDGE + bumps - z) * t * t * (3 - 2 * t)


for name in ("Bank near", "Bank far"):
    for v in bpy.data.objects[name].data.vertices:
        if abs(v.co.x) < 1.6 and abs(v.co.y) < 1.6:
            v.co.z += ledge(*v.co) - (0.04 if name == "Bank far" else 0)
for o in scene.objects:
    if o.name.startswith(("Pebble", "Cobble")) and o.location.z > -40 and abs(o.location.x) < 1.6 and abs(o.location.y) < 1.6:
        o.location.z += ledge(*o.location)
stones = [o for o in scene.objects if o.name.startswith("Pebble") and o.location.z > -40]
for _ in range(420):  # Fine gravel on the ledge
    x, y = AT.x + random.gauss(0, 0.6), AT.y + random.gauss(0, 0.45)
    s = random.choice(stones).copy()
    k = 0.008 * math.exp(random.gauss(0.3, 0.5))
    s.scale, s.location = (k * 1.2, k, k), (x, y, LEDGE + 0.02 * noise.fractal(Vector((x * 5, y * 5, 2)), 1, 2, 4))
    if math.hypot((x - AT.x) / 0.85, (y - AT.y) / 0.7) < 0.8:
        scene.collection.objects.link(s)

with bpy.data.libraries.load(str(OUT / "crab.blend")) as (src, dst):
    dst.objects = ["Mudcrab"]
crab = dst.objects[0]
scene.collection.objects.link(crab)
low = min(v.co.z for v in crab.data.vertices)
crab.scale = (SCALE,) * 3
crab.rotation_euler = (math.radians(-3), 0, TURN)
crab.location = (AT.x, AT.y, LEDGE - low * SCALE - 0.012)
bpy.context.view_layer.update()

skin = crab.data.materials[0]
n, l = skin.node_tree.nodes, skin.node_tree.links
out = next(k for k in n if k.type == "BSDF_PRINCIPLED")
link = out.inputs["Roughness"].links[0] if out.inputs["Roughness"].links else None
wet = n.new("ShaderNodeMath")
wet.operation, wet.inputs[1].default_value = "MULTIPLY", 0.62
if link:
    l.new(link.from_socket, wet.inputs[0])
    l.new(wet.outputs[0], out.inputs["Roughness"])
out.inputs["Coat Weight"].default_value, out.inputs["Coat Roughness"].default_value = 0.35, 0.18

v, f = [], []
turn = crab.matrix_world.to_3x3().normalized()
for face in crab.data.polygons:  # Moss in patches on the back of the shell
    c = face.center
    if face.normal.z < 0.45 or c.z < 0.17 or (c.x / 0.42) ** 2 + ((c.y - 0.08) / 0.36) ** 2 > 1:
        continue
    if noise.noise(c * 5.5 + Vector((3, 8, 1))) < -0.05 or random.random() > 0.8:
        continue
    at = crab.matrix_world @ c
    lean = (turn @ face.normal + Vector([random.gauss(0, 0.45) for _ in range(3)])).normalized() * random.uniform(0.003, 0.012)
    side = lean.cross(Vector([random.gauss(0, 1) for _ in range(3)])).normalized() * 0.0007
    b = len(v)
    v += [at - side, at + side, at + lean]
    f.append((b, b + 1, b + 2))
tufts = bpy.data.meshes.new("Shell moss")
tufts.from_pydata(v, [], f)
tufts.materials.append(bpy.data.materials["Moss"])
scene.collection.objects.link(bpy.data.objects.new("Shell moss", tufts))

cam = bpy.data.objects["HERO shot 5"]
eye, look = Vector((1.32, -2.32, 0.15)), Vector((0.0, -0.12, 0.30))
cam.location, cam.rotation_euler = eye, (look - eye).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 46
cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = (look - eye).length - 0.28, 1.5
scene.camera = cam
for o in list(scene.objects):  # Nothing between the lens and the crab
    if o.name.startswith(("Pebble", "Cobble")) and o.location.z > -40:
        ahead = (o.location - eye).dot((look - eye).normalized())
        if ahead < 1.5 and (o.location - eye).length < 1.7:
            bpy.data.objects.remove(o, do_unlink=True)
for _ in range(700):  # A stonier bank behind
    x, y = random.uniform(-3, 2.3), random.uniform(0.75, 2.3)
    s = bpy.data.objects.new("Bank stone", bpy.data.objects[f"Pebble {random.randrange(6)}"].data)
    hit, spot, *_ = bpy.data.objects["Bank near"].ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))
    if hit:
        k = 0.013 * math.exp(random.gauss(0.4, 0.6))
        s.scale, s.location, s.rotation_euler.z = (k * 1.2, k, k), spot, random.uniform(0, 6.28)
        scene.collection.objects.link(s)
fill = bpy.data.objects.new("Sky bounce", bpy.data.lights.new("Sky bounce", "AREA"))
fill.data.energy, fill.data.size, fill.data.color = 55, 3, (0.9, 0.95, 1)
fill.location = eye + Vector((-0.9, -0.6, 1.9))
fill.rotation_euler = (look - fill.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(fill)
scene.view_settings.exposure = 0.45
bpy.data.objects["Low sun"].visible_glossy = False  # No white glint on the water
scene.cycles.samples, scene.render.resolution_percentage = SAMPLES, PERCENT
scene.render.filepath = str(OUT / "shot5_start.png")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "shot5.blend"))
bpy.ops.render.render(write_still=True)
print("SHOT moss", len(f), "crab low", round(min((crab.matrix_world @ q.co).z for q in crab.data.vertices), 3))

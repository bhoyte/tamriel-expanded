"""Put the rigged crab in the set and animate the standoff (shot 5, 14 seconds).

Run: blender -b --factory-startup -P tools/mudcrab/crab_shot.py
Needs mudcrab_set.blend and crab_rig.blend. Writes shot5.blend; render it with film.py.
"""

import math
import random
from pathlib import Path

import bpy
from mathutils import Vector, noise

OUT = Path(__file__).resolve().parents[2] / "pipeline" / "mudcrab"
FPS, SECONDS = 24, 14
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

with bpy.data.libraries.load(str(OUT / "crab_rig.blend")) as (src, dst):
    dst.objects = ["Crab rig", "Mudcrab", "Eye L", "Eye R", "Shell moss"]
for o in dst.objects:
    scene.collection.objects.link(o)
rig, crab = dst.objects[:2]
low = min(v.co.z for v in crab.data.vertices)
rig.scale = (SCALE,) * 3
rig.rotation_euler = (math.radians(-3), 0, TURN)
rig.location = (AT.x, AT.y, LEDGE - low * SCALE - 0.012)

# Seconds, then degrees about the model's x, y and z. The larger claw covers one eye at 2.9 and 11.7 seconds.
CROSS, HIGH = ((-38, 0, 0), (0, 20, 0), (0, 8, 0)), ((-45, 0, 14), (0, 75, 0), (0, 10, 0))
REST = ((0, 0, 0),) * 3
SMALL = ((-42, 0, -14), (0, -70, 0), (0, -10, 0))
big = [(0, REST), (1.7, REST), (2.0, ((4, 0, 0), (0, -3, 0), (0, 0, 0))), (2.9, CROSS), (3.9, HIGH),
       (6.0, ((-42, 0, 12), (0, 71, 0), (0, 10, 0))), (8.0, ((-46, 0, 15), (0, 76, 0), (0, 9, 0))), (10.8, HIGH),
       (11.7, CROSS), (13.0, REST), (14, REST)]
little = [(0, REST), (3.0, REST), (4.3, SMALL), (6.4, ((-39, 0, -12), (0, -66, 0), (0, -9, 0))), (8.6, ((-43, 0, -14), (0, -71, 0), (0, -10, 0))),
          (9.9, SMALL), (11.2, REST), (14, REST)]


def key(bone, t, turn=None, move=None):
    b = rig.pose.bones[bone]
    if turn is not None:
        b.rotation_euler = [math.radians(q) for q in turn]
        b.keyframe_insert("rotation_euler", frame=1 + t * FPS)
    if move is not None:
        b.location = move
        b.keyframe_insert("location", frame=1 + t * FPS)


for side, poses in (("L", big), ("R", little)):
    for t, pose in poses:
        for part, turn in zip(("arm", "hand"), pose):
            key(f"{part}.{side}", t, turn)
        key(f"finger.{side}", t, pose[2])
for t in (5.0, 6.9):  # Two hard snaps
    for dt, deg in ((0, 10), (0.10, -17), (0.22, -17), (0.6, 10)):
        key("finger.L", t + dt, (0, deg, 0))
for t, lift, lean in ((0, 0, 0), (1.3, 0, 0), (1.9, -0.03, 1), (3.9, 0.035, -4), (5.0, 0.03, -4), (5.12, 0.022, -3), (5.6, 0.035, -4), (8, 0.03, -4), (10.4, 0.035, -4), (12.8, 0, 0), (14, 0, 0)):
    key("body", t, (lean, 0, 0), (0, 0, lift))
for side, s in (("L", 1), ("R", -1)):  # Eyes lift when the shadow comes, with small separate twitches
    for t, deg in ((0, 0), (1.0, 0), (1.12, -10), (4.6, -8), (4.7 + 0.2 * s, -2), (5.3, -9), (7.6 - 0.3 * s, -9), (7.7, -3), (8.4, -8), (12.4, -8), (13.2, 0), (14, 0)):
        key(f"eye.{side}", t, (0, deg * s, 0))

# A shadow slides over from the right, stays, and moves on. One card hides the sky above, one the low sun behind.
sun = bpy.data.objects["Low sun"]
toward = sun.matrix_world.to_3x3() @ Vector((0, 0, 1))
for name, at, size, face in (("Shadow", Vector((0, 0.2, 1.75)), (7, 6.5, 1), (0, 0, 0)), ("Shadow of the sun", AT + toward * 5, (7, 5, 1), sun.rotation_euler)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=at, rotation=face)
    card = bpy.context.object
    card.name, card.scale = name, size
    card.visible_camera = card.visible_glossy = card.visible_transmission = False
    for t, x in ((0, 7.5), (0.6, 7.0), (2.3, 0.5), (10.3, -0.5), (12.4, -7), (14, -7.5)):
        card.location.x = at.x + x
        card.keyframe_insert("location", index=0, frame=1 + t * FPS)
for name in [o.name for o in scene.objects if o.name.startswith("Mist")]:  # Out of this shot's view, and slow
    bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)

ripple = next(n for n in bpy.data.materials["River water"].node_tree.nodes if n.type == "TEX_NOISE")
ripple.noise_dimensions = "4D"
for t in (0, SECONDS):
    ripple.inputs["W"].default_value = 0.45 * t
    ripple.inputs["W"].keyframe_insert("default_value", frame=1 + t * FPS)
for f in bpy.data.materials["River water"].node_tree.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for k in f.keyframe_points:
        k.interpolation = "LINEAR"
for i, o in enumerate(o for o in scene.objects if o.name.startswith("Reeds")):  # A light breeze
    o.shape_key_add(name="Still")
    sway = o.shape_key_add(name="Sway")
    for k, q in enumerate(sway.data):
        q.co.x += 0.045 * ((k % 12) // 2 / 5) ** 2
    for t in range(0, SECONDS * 2 + 1):
        sway.value = 0
        sway.slider_min = -1
        sway.value = 0.6 * math.sin(t * 0.9 + i) + 0.3 * math.sin(t * 0.37 + 2 * i)
        sway.keyframe_insert("value", frame=1 + t * FPS / 2)

cam = bpy.data.objects["HERO shot 5"]
eye, look = Vector((1.48, -2.52, 0.15)), Vector((0.04, -0.10, 0.34))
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
for t, power in ((0, 55), (0.9, 55), (2.2, 24), (10.6, 24), (12.2, 55), (14, 55)):
    fill.data.energy = power
    fill.data.keyframe_insert("energy", frame=1 + t * FPS)
scene.view_settings.exposure = 0.45
bpy.data.objects["Low sun"].visible_glossy = False  # No white glint on the water
scene.frame_start, scene.frame_end = 1, SECONDS * FPS
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "shot5.blend"))
print("SHOT", scene.frame_end, "frames")

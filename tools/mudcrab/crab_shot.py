"""Put the rigged crab in the set and animate one shot.

Run: blender -b --factory-startup -P tools/mudcrab/crab_shot.py -- 5
Shots: 1 the stone opens its eyes, 2 it digs free, 4 it feeds in the shallows, 5 the standoff, 6 it buries itself again.
Shot 6 ends one frame before shot 1 begins, so the film loops.
Needs mudcrab_set.blend and crab_rig.blend. Writes shot<number>.blend; render it with film.py.
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, noise

OUT = Path(__file__).resolve().parents[2] / "pipeline" / "mudcrab"
SHOT = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 5
FPS, SECONDS = 24, {1: 8, 2: 9, 4: 9, 5: 14, 6: 10}[SHOT]
CLOCK = {1: 0, 2: 8, 4: 27, 5: 0, 6: -10}[SHOT]  # Where the water and wind are when the shot starts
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


def standoff():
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


# Shots 1, 2 and 6: the crab under the silt, with only its shell showing.
DROP, TUCK = 0.258, 72
silt = None


def mound(x, y):
    """How much higher the silt lies while it covers the claws and legs."""
    x, y = x - AT.x, y - AT.y
    u, w = x * math.cos(TURN) + y * math.sin(TURN), y * math.cos(TURN) - x * math.sin(TURN)
    t = min(max((1.5 - math.hypot(u / 0.52, (w + 0.04) / 0.42)) / 0.6, 0), 1)
    face = math.exp(-((u / 0.17) ** 2) - ((w + 0.27) / 0.09) ** 2)
    rough = 0.014 * noise.fractal(Vector((x * 7, y * 7, 5)), 1, 2, 4)
    return t * t * (3 - 2 * t) * (0.062 + rough) - 0.045 * face


def bury(steps):
    """Steps of (seconds, share still buried). The shell, the silt and its stones move together."""
    global silt
    bank = bpy.data.objects["Bank near"]
    bank.shape_key_add(name="Dug out")
    cover = bank.shape_key_add(name="Buried")
    for v in cover.data:
        v.co.z += mound(v.co.x, v.co.y)
    near = [(o, o.location.z, mound(o.location.x, o.location.y)) for o in scene.objects if o.name.startswith("Pebble") and o.location.z > -40]
    up = rig.location.z
    for t, share in steps:
        f = 1 + t * FPS
        rig.location.z = up - DROP * share
        rig.keyframe_insert("location", index=2, frame=f)
        cover.value = share ** 0.8
        cover.keyframe_insert("value", frame=f + 2)
        for o, z, m in near:
            if m > 0.004:
                o.location.z = z + m * share ** 0.8
                o.keyframe_insert("location", index=2, frame=f + 2)
        for side, s in (("L", 1), ("R", -1)):
            key(f"arm.{side}", t, (20 * share, 0, -6 * s * share))
        silt.outputs[0].default_value = 0.1 + 0.75 * share
        silt.outputs[0].keyframe_insert("default_value", frame=f + 4)


def eyes(steps):
    for side, s, t, deg in steps:
        key(f"eye.{side}", t, (0, deg * s, 0))


def dirty():
    """A film of silt on the shell, thickest in patches."""
    global silt
    tree = crab.data.materials[0].node_tree
    n, l = tree.nodes, tree.links
    skin = next(k for k in n if k.type == "BSDF_PRINCIPLED")
    silt = n.new("ShaderNodeValue")
    spots, cut, mix = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMath"), n.new("ShaderNodeMix")
    spots.inputs["Scale"].default_value, spots.inputs["Detail"].default_value = 7, 8
    where = n.new("ShaderNodeTexCoord")
    l.new(where.outputs["Object"], spots.inputs["Vector"])
    amount = n.new("ShaderNodeMapRange")
    amount.inputs["From Min"].default_value, amount.inputs["From Max"].default_value = 0.35, 0.62
    l.new(spots.outputs["Fac"], amount.inputs["Value"])
    cut.operation = "MULTIPLY"
    l.new(amount.outputs["Result"], cut.inputs[0])
    l.new(silt.outputs[0], cut.inputs[1])
    mix.data_type = "RGBA"
    l.new(cut.outputs[0], mix.inputs["Factor"])
    l.new(skin.inputs["Base Color"].links[0].from_socket, mix.inputs["A"])
    mix.inputs["B"].default_value = (0.045, 0.038, 0.027, 1)
    l.new(mix.outputs["Result"], skin.inputs["Base Color"])


def wake():
    bury([(0, 1), (3.6, 1), (4.6, 0.965), (6.2, 0.975), (8, 0.965)])
    eyes([("L", 1, 0, TUCK), ("L", 1, 3.85, TUCK), ("L", 1, 4.25, -4), ("L", 1, 4.5, 2), ("L", 1, 6.1, 2), ("L", 1, 6.2, 14), ("L", 1, 6.9, 13), ("L", 1, 7.05, 0),
          ("R", -1, 0, TUCK), ("R", -1, 4.3, TUCK), ("R", -1, 4.75, -5), ("R", -1, 5.0, 1), ("R", -1, 6.25, 1), ("R", -1, 6.35, -9), ("R", -1, 7.1, -8), ("R", -1, 7.25, 1)])


def dig():
    heaves = [(0, 0.965), (1.2, 0.965), (1.45, 0.985), (2.0, 0.80), (2.7, 0.83), (2.95, 0.85), (3.6, 0.56), (4.3, 0.60), (4.6, 0.61), (5.3, 0.24), (5.9, 0.28), (6.2, 0.29), (7.0, 0), (9, 0)]
    bury(heaves)
    for t, lean, roll, lift in ((0, 0, 0, 0), (1.3, 0, 0, 0), (2.0, -4, 4, 0.02), (2.8, -1, 1, 0), (3.6, -4, -5, 0.025), (4.4, -1, -1, 0), (5.3, -5, 4, 0.03), (6.0, -1, 1, 0), (7.0, -3, -1, 0.02), (8.0, 0, 0, 0), (9, 0, 0, 0)):
        key("body", t, (lean, roll, 0), (0, 0, lift))
    eyes([("L", 1, 0, 0), ("L", 1, 1.3, 2), ("L", 1, 1.9, 22), ("L", 1, 2.6, 0), ("L", 1, 3.5, 12), ("L", 1, 4.2, 0), ("L", 1, 7.6, 0), ("L", 1, 7.7, -8), ("L", 1, 8.6, -6),
          ("R", -1, 0, 1), ("R", -1, 1.4, 2), ("R", -1, 2.0, 18), ("R", -1, 2.7, 0), ("R", -1, 3.6, 20), ("R", -1, 4.4, 0), ("R", -1, 7.9, 0), ("R", -1, 8.0, 9), ("R", -1, 8.7, 7)])
    shed()


def shed():
    """Lumps of silt ride up on the shell, then slide off and drop."""
    top = [v.co.copy() for v in crab.data.vertices if v.normal.z > 0.55 and v.co.z > 0.16 and abs(v.co.x) < 0.42 and v.co.y > -0.2]
    lump = [bpy.data.objects[f"Pebble {k}"].data.copy() for k in range(6)]
    for d in lump:
        d.materials.clear()
        d.materials.append(bpy.data.materials["Silt"])
    lumps = []
    for k in range(130):
        at, size = random.choice(top), 0.0045 * math.exp(random.gauss(0.35, 0.55))
        o = bpy.data.objects.new("Silt lump", lump[k % 6])
        o.scale, o.rotation_euler.z = (size * 1.3, size, size), random.uniform(0, 6.28)
        scene.collection.objects.link(o)
        lumps.append((o, at, random.choice((1.7, 1.85, 3.3, 3.45, 5.0, 5.15, 6.5)) + random.uniform(0, 0.5)))
    crab.hide_viewport = bpy.data.objects["Shell moss"].hide_viewport = True
    bone = rig.pose.bones["body"]
    fall = {}
    for f in range(1, SECONDS * FPS + 1):
        scene.frame_set(f)
        now = rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted()
        for o, at, leave in lumps:
            if f <= 1 + leave * FPS:
                o.location = now @ at
                out = rig.matrix_world.to_3x3() @ Vector((at.x, at.y - 0.05, 0))
                fall[o.name] = (f, o.location.copy(), out.normalized() * random.uniform(0.25, 0.6))
            else:
                began, start, push = fall[o.name]
                s = (f - began) / FPS
                p = start + push * s
                slide = max(0, 0.42 - math.hypot((p.x - AT.x), (p.y - AT.y)))
                p.z = max(start.z - 4.9 * max(0, s - 0.12 - slide * 0.5) ** 2, -0.06)
                if p.z <= -0.06:
                    continue  # Under the water and gone
                o.location = p
            o.keyframe_insert("location", frame=f)
        if f % 24 == 1:
            print("LUMPS", f, flush=True)
    for o, *_ in lumps:
        f = o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0].keyframe_points[-1].co.x
        o.keyframe_insert("hide_render", frame=1)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f + 1)
    crab.hide_viewport = bpy.data.objects["Shell moss"].hide_viewport = False


def feed():
    """The small claw picks at the gravel and lifts food to the mouth."""
    pick, bite = ((9, 0, 4), (0, 6, 0), (0, -12, 0)), ((-20, 0, 26), (0, 24, 0), (0, 2, 0))
    for t, pose in ((0, REST), (1.0, pick), (1.4, pick), (2.4, bite), (3.3, bite), (4.4, pick), (4.9, pick), (5.9, bite), (6.9, bite), (8.2, REST), (9, REST)):
        for part, turn in zip(("arm", "hand"), pose):
            key(f"{part}.R", t, turn)
        key("finger.R", t, pose[2])
    for t, lift, lean in ((0, 0, 0), (1.2, -0.02, 1.5), (2.4, 0, 0), (4.6, -0.022, 1.5), (5.9, 0.005, -0.5), (9, 0, 0)):
        key("body", t, (lean, 0, 0), (0, 0, lift))
    eyes([("L", 1, 0, 0), ("L", 1, 3.0, 0), ("L", 1, 3.1, 11), ("L", 1, 3.9, 10), ("L", 1, 4.05, 0), ("L", 1, 7.2, 0), ("L", 1, 7.3, -8), ("R", -1, 0, 0), ("R", -1, 5.2, 0), ("R", -1, 5.3, 12), ("R", -1, 6.1, 10), ("R", -1, 6.2, 0)])


def sleep():
    bury([(0, 0), (1.2, 0), (2.0, 0.20), (2.5, 0.18), (3.3, 0.48), (3.8, 0.46), (4.7, 0.78), (5.2, 0.76), (6.4, 1), (10, 1)])
    for t, lean, roll in ((0, 0, 0), (1.2, 0, 0), (2.0, 1, 4), (2.5, 0, 3), (3.3, 1, -4), (3.8, 0, -3), (4.7, 1, 3), (5.2, 0, 2), (6.4, 0, 0), (10, 0, 0)):
        key("body", t, (lean, roll, 0))
    eyes([("L", 1, 0, 0), ("L", 1, 7.4, 0), ("L", 1, 8.0, TUCK), ("L", 1, 10, TUCK), ("R", -1, 0, 0), ("R", -1, 6.8, 0), ("R", -1, 7.4, TUCK), ("R", -1, 10, TUCK)])


if SHOT != 5:  # Closer to the mud here: hide the square cells in its pattern and give it grit
    for n in bpy.data.materials["Silt"].node_tree.nodes:
        if n.type == "TEX_NOISE":
            n.inputs["Distortion"].default_value, n.inputs["Roughness"].default_value = 0.4, 0.68
        elif n.type == "BUMP":
            n.inputs["Strength"].default_value = 0.75
if SHOT in (1, 2, 6):
    dirty()
{1: wake, 2: dig, 4: feed, 5: standoff, 6: sleep}[SHOT]()
for name in [o.name for o in scene.objects if o.name.startswith("Mist")]:  # Out of this shot's view, and slow
    bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)

ripple = next(n for n in bpy.data.materials["River water"].node_tree.nodes if n.type == "TEX_NOISE")
ripple.noise_dimensions = "4D"
for t in (0, SECONDS):
    ripple.inputs["W"].default_value = 0.45 * (CLOCK + t)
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
        at = t + 2 * CLOCK
        sway.value = 0
        sway.slider_min = -1
        sway.value = 0.6 * math.sin(at * 0.9 + i) + 0.3 * math.sin(at * 0.37 + 2 * i)
        sway.keyframe_insert("value", frame=1 + t * FPS / 2)

cam = bpy.data.objects["HERO shot 5"]
eye, look, lens, end, look_end = {
    1: ((0.25, -2.75, 0.34), (0.03, -0.10, 0.20), 46, (0.24, -1.85, 0.26), (0.02, -0.12, 0.13)),
    2: ((1.95, -1.95, 0.20), (0.02, -0.10, 0.22), 46, None, None),
    4: ((-1.75, -2.35, 0.20), (0.02, -0.12, 0.27), 38, (-1.55, -2.05, 0.19), (0.02, -0.14, 0.26)),
    5: ((1.48, -2.52, 0.15), (0.04, -0.10, 0.34), 46, None, None),
    6: ((0.25, -2.75, 0.34), (0.03, -0.10, 0.20), 46, None, None),
}[SHOT]
eye, look = Vector(eye), Vector(look)
cam.location, cam.rotation_euler = eye, (look - eye).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = lens
cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = (look - eye).length - 0.28, 1.5
if end:  # A slow push in
    for t in (0, SECONDS):
        a, b = (eye, look) if not t else (Vector(end), Vector(look_end))
        cam.location, cam.rotation_euler = a, (b - a).to_track_quat("-Z", "Y").to_euler()
        cam.data.dof.focus_distance = (b - a).length - 0.28
        for owner, path in ((cam, "location"), (cam, "rotation_euler"), (cam.data.dof, "focus_distance")):
            owner.keyframe_insert(path, frame=1 + t * FPS)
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
for t, power in ((0, 55), (0.9, 55), (2.2, 24), (10.6, 24), (12.2, 55), (14, 55)) if SHOT == 5 else ():
    fill.data.energy = power
    fill.data.keyframe_insert("energy", frame=1 + t * FPS)
scene.view_settings.exposure = 0.45
bpy.data.objects["Low sun"].visible_glossy = False  # No white glint on the water
scene.frame_start, scene.frame_end = 1, SECONDS * FPS
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"shot{SHOT}.blend"))
print("SHOT", SHOT, scene.frame_end, "frames")

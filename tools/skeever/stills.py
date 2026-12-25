"""Stills of the finished Skeever set with the real animals in it. Free and local.

Run: blender -b --factory-startup -P tools/skeever/stills.py -- 50 32 cellar hole nest call      size %, samples, views
Writes pipeline/skeever/stills/<view>.png
"""

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
exec(compile((HERE.parent / "den.py").read_text(encoding="utf-8"), "den.py", "exec"))
HERE = Path(__file__).resolve()
exec(compile((HERE.parent / "cast.py").read_text(encoding="utf-8"), "cast.py", "exec"))
SIZE, SAMPLES, VIEWS = int(ARGS[0]), int(ARGS[1]), ARGS[2:]
OUT = HERE.parents[2] / "pipeline/skeever/stills"
OUT.mkdir(parents=True, exist_ok=True)
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_start, cam.data.clip_end, cam.data.dof.use_dof = 1, 3000, True
sky = next(o for o in scene.objects if o.type == "LIGHT" and o.data.energy > 1e6).data
inside.color, inside.shadow_soft_size = (1.0, 0.80, 0.58), 12
extra = []


def film(at, look, lens, focus, stop):
    at, look = V(at), V(look)
    cam.location, cam.rotation_euler = at, (look - at).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = lens, focus, stop


def lights(cellar=0.7, nest=0, close=0, way=0, bend=0):
    sky.energy, inside.energy, near.energy, shaft.energy, hush.energy = 1.1e6 * cellar, nest, close, way, bend
    while extra:
        bpy.data.objects.remove(extra.pop())


def lamp(at, to, colour, power, size):
    light("AREA", at, to, colour, power, size)
    extra.append(scene.objects[-1] if scene.objects[-1].type == "LIGHT" else max((o for o in scene.objects if o.type == "LIGHT"), key=lambda o: o.name))


# Heads in, noses over backs: middle of each pup from the middle of the nest, heading, height, tilt of nose, roll
HEAP = [(-1, -11.5, 2.95, 0.0, 0.00, 0.0), (-12.5, -3, 0.45, 0.3, 0.05, 0.10), (12.5, -4, 2.45, 0.3, 0.05, -0.10), (-8, 8.5, -0.75, 1.0, 0.08, 0.0), (9, 8.5, -2.35, 1.0, 0.08, 0.0), (0.5, 1.5, -1.25, 5.6, -0.10, 0.12), (3.5, 9.5, -1.9, 6.6, -0.16, -0.15)]


def huddle(pups, t):
    for i, (p, (x, y, head, up, nose, roll)) in enumerate(zip(pups, HEAP)):
        a = lambda rate, late=0.0: math.sin(rate * t + i * 2.399 + late)
        at = V((x + 0.5 * a(1.4), ROOM.y - 6 + y + 0.4 * a(1.1, 1), 0))
        at.z = bowl_height(at.x, at.y) + 1.0 + up + 0.25 * a(2.0, 2)
        lay(p, at, head + 0.10 * a(1.2, 0.5), nose + 0.03 * a(1.7), roll + 0.06 * a(1.3, 2))
        squirm(p, t, i + 1.0, 0.7)


pups, mum = [], None
if "nest" in VIEWS or "call" in VIEWS:
    first = Beast("pup")
    pups = [first] + ([first.twin() for _ in HEAP[1:]] if "nest" in VIEWS else [])
if "call" in VIEWS:
    mum = Beast("mother")


def show(beasts, yes):
    for b in beasts:
        for o in b.parts:
            o.hide_render = not yes


def cellar():
    show(pups + [mum] * bool(mum), False)
    lights(0.8, 2e3, 0, 1.8e4)
    film((2, -258, 12.5), (3, 0, 47), 25, 215, 0.05)


def hole():
    show(pups + [mum] * bool(mum), False)
    lights(0.8, 3e3, 0, 1.4e4)
    film((7, -74, 10), (-1, 0, 15), 27, 70, 0.10)


def nest():
    show(pups, True)
    huddle(pups, 3.1)
    lights(0.5, 3.2e4, 0, 2e3)
    lamp((20, 100, 22), (1, 122, -6), (1.0, 0.80, 0.58), 2.3e4, 8)
    lamp((-26, 138, 16), (0, 124, -4), (0.66, 0.82, 1.0), 2.0e4, 7)
    film((-6, 85, 14), (0.5, 123.5, -7.5), 30, 36, 0.28)


def call():
    """The lost pup calls from the cold bend; beyond it, in the hole, its mother stops."""
    show(pups[1:], False), show([pups[0], mum], True)
    one = pups[0]
    lay(one, RIM + V((0.5, -1.5, 0.6)), -pi / 2 - 0.55, 0.10)
    squirm(one, 1.3, 2.0, 0.8)
    one.bones["neck"].rotation_euler.x, one.bones["head"].rotation_euler.x = 0.40, 0.34
    mum.arm.rotation_quaternion = Quaternion((0, 0, 1), pi - 0.35 + pi / 2)
    mum.arm.location = (0, 0, 0)
    walk(mum, 9.0, 0, 0)
    mum.turn("chest", -0.10), mum.turn("neck", -0.34), mum.turn("head", 0.10), mum.turn("earL", 0.1), mum.turn("earR", 0.1)
    mum.arm.location = V((3, -118, 0)) - mum.where("head", V((0, 0.16, 0.55)) * BIG)
    mum.arm.location.z = 0
    lights(0.5, 5e2, 0, 0, 0)
    lamp((0, -300, 170), (0, -450, 60), (0.55, 0.75, 1.0), 1.5e6, 120)  # The far wall, so she stands dark against it
    lamp((-58, -72, 46), (-2, -118, 28), (1.0, 0.76, 0.50), 2.8e4, 12)  # The lantern finds her eye
    lamp((1, 6, 20), (0, 60, -20), (0.62, 0.80, 1.0), 1.6e4, 14)
    lamp((-7, 80, -4), (0, 58, -20), (0.75, 0.85, 1.0), 2.2e3, 6)
    film((-4.5, 87, -5.5), (0.2, 40, -7.6), 31, 34, 0.75)
    cam.data.clip_start = 13  # Straw right against the lens is left out


r, c = scene.render, scene.cycles
r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_persistent_data = "CYCLES", 1080, 1920, SIZE, True
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for q in prefs.devices:
    q.use = q.type == "OPTIX"
c.device, c.samples, c.use_denoising, c.denoiser, c.denoising_use_gpu, c.max_bounces = "GPU", SAMPLES, True, "OPENIMAGEDENOISE", True, 10
scene.cycles_curves.shape = "RIBBONS"
scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", 0.4
for name in VIEWS:
    start = time.time()
    {"cellar": cellar, "hole": hole, "nest": nest, "call": call}[name]()
    r.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("STILL", name, round(time.time() - start, 1), "s", flush=True)

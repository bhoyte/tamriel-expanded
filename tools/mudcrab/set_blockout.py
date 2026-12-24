"""Rough mudcrab set in Blender: bank, water, stones, a stand-in stone and the locked 9:16 camera.

Run: blender -b --factory-startup -P tools/mudcrab/set_blockout.py -- <samples>
Everything here is made in code. No game shapes, downloads or paid calls. Writes to pipeline/mudcrab/.
"""

import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, noise

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "pipeline/mudcrab"
SAMPLES = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 48
random.seed(7)
bank = json.loads((OUT / "bank.json").read_text(encoding="utf-8"))
HALF, GAP, H = bank["half_m"], bank["gap_m"], bank["height_m"]
STONE = Vector((0.0, -0.12, 0.0))  # The crab's place, half in the water

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def height(x, y):
    """Surveyed bank, with small bumps the survey is too coarse to hold."""
    u, v = (min(max((q + HALF) / GAP, 0), len(H) - 1.001) for q in (x, y))
    i, j = int(v), int(u)
    a, b = v - i, u - j
    base = (H[i][j] * (1 - b) + H[i][j + 1] * b) * (1 - a) + (H[i + 1][j] * (1 - b) + H[i + 1][j + 1] * b) * a
    return base + 0.05 * noise.fractal((x * 0.9, y * 0.9, 3), 1, 2, 5) + 0.012 * noise.fractal((x * 9, y * 9, 8), 1, 2, 3)


def material(name, dark, light, rough, scale, bump=0.4, wet=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    out = n["Principled BSDF"]
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = scale, 12
    geo = n.new("ShaderNodeNewGeometry")
    l.new(geo.outputs["Position"], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.68
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*dark, 1), (*light, 1)
    l.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    b = n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.008
    l.new(tex.outputs["Fac"], b.inputs["Height"])
    l.new(b.outputs["Normal"], out.inputs["Normal"])
    colour = ramp.outputs["Color"]
    out.inputs["Roughness"].default_value = rough
    if wet:  # Darker and shinier within a hand of the water.
        split = n.new("ShaderNodeSeparateXYZ")
        l.new(geo.outputs["Position"], split.inputs["Vector"])
        band = n.new("ShaderNodeMapRange")
        band.inputs["From Min"].default_value, band.inputs["From Max"].default_value = 0.06, 0.22
        l.new(split.outputs["Z"], band.inputs["Value"])
        shine = n.new("ShaderNodeMapRange")
        shine.inputs["To Min"].default_value, shine.inputs["To Max"].default_value = 0.3, rough
        l.new(band.outputs["Result"], shine.inputs["Value"])
        l.new(shine.outputs["Result"], out.inputs["Roughness"])
        shade = n.new("ShaderNodeMix")
        shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
        shade.inputs["Factor"].default_value = 1
        tint = n.new("ShaderNodeMapRange")
        tint.inputs["To Min"].default_value = 0.5
        l.new(band.outputs["Result"], tint.inputs["Value"])
        l.new(ramp.outputs["Color"], shade.inputs["A"])
        l.new(tint.outputs["Result"], shade.inputs["B"])
        colour = shade.outputs["Result"]
    l.new(colour, out.inputs["Base Color"])
    return m


def mesh(name, verts, faces, mat, smooth=True):
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.materials.append(mat)
    if smooth:
        d.shade_smooth()
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    return o


def grid(name, x0, x1, y0, y1, step, z, mat):
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    v = [(x0 + i * step, y0 + j * step, z(x0 + i * step, y0 + j * step)) for j in range(ny + 1) for i in range(nx + 1)]
    f = [(k, k + 1, k + nx + 2, k + nx + 1) for j in range(ny) for k in range(j * (nx + 1), j * (nx + 1) + nx)]
    return mesh(name, v, f, mat)


def boulder(name, at, size, flat, mat, detail, seed):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1)
    o = bpy.context.object
    o.name = name
    for v in o.data.vertices:
        p = v.co.copy()
        v.co = p * (1 + 0.32 * noise.fractal(p * 0.9 + Vector((seed, 0, 0)), 1, 2, 4) + 0.05 * noise.fractal(p * 5 + Vector((0, seed, 0)), 1, 2, 3))
        v.co.z *= flat
    o.scale = (size * random.uniform(0.85, 1.2), size, size)
    o.rotation_euler.z = random.uniform(0, 6.28)
    o.location = at
    o.data.materials.append(mat)
    o.data.shade_smooth()
    return o


mud = material("Silt", (0.030, 0.024, 0.017), (0.115, 0.096, 0.070), 0.85, 5)
rock = material("River stone", (0.07, 0.072, 0.07), (0.27, 0.26, 0.235), 0.8, 14)
moss = material("Mossy stone", (0.045, 0.046, 0.036), (0.23, 0.215, 0.175), 0.88, 22, 0.9)
tuft = material("Moss", (0.035, 0.055, 0.012), (0.12, 0.15, 0.035), 0.9, 30, 0, wet=False)
grid("Bank far", -HALF, HALF, -HALF, HALF, 0.1, lambda x, y: height(x, y) - 0.03 * (abs(x) < 2.4 and abs(y) < 2.4), mud)
grid("Bank near", -2.4, 2.4, -2.4, 2.4, 0.015, height, mud)

shapes = [boulder(f"Pebble {k}", (0, 0, -50), 1, random.uniform(0.45, 0.75), rock, 3, k * 9.7) for k in range(6)]
for k in range(900):  # Thick near the shoreline, thin elsewhere
    x, y = random.uniform(-3.2, 3.2), random.gauss(0.1, 0.9)
    if (Vector((x, y, 0)) - STONE).length < 0.52:
        continue
    size = 0.011 * math.exp(random.gauss(0.45, 0.65))
    o = bpy.data.objects.new("Pebble", shapes[k % 6].data)
    o.scale, o.location = (size * random.uniform(0.8, 1.3), size, size), (x, y, height(x, y) + size * 0.2)
    o.rotation_euler.z = random.uniform(0, 6.28)
    scene.collection.objects.link(o)
for k, (x, y, s) in enumerate([(-0.95, 0.55, 0.17), (0.85, -0.25, 0.13), (1.25, 0.8, 0.24), (-1.5, -0.35, 0.2), (0.62, 0.62, 0.09)]):
    boulder(f"Cobble {k}", (x, y, height(x, y) + s * 0.15), s, 0.6, rock, 5, 40 + k * 3.1)
stone = boulder("STAND-IN crab stone", (STONE.x, STONE.y, 0.03), 0.33, 0.62, moss, 6, 91.0)
bpy.context.view_layer.update()
v, f = [], []
for face in stone.data.polygons:  # Short moss in patches on the upper side
    if face.normal.z < 0.35 or noise.noise(face.center * 2.3 + Vector((5, 1, 0))) < -0.02:
        continue
    for _ in range(2):
        at = stone.matrix_world @ (face.center + Vector([random.uniform(-0.02, 0.02) for _ in range(3)]))
        lean = Vector((random.gauss(0, 0.4), random.gauss(0, 0.4), 1)).normalized() * random.uniform(0.006, 0.019)
        side = Vector((random.gauss(0, 1), random.gauss(0, 1), 0)).normalized() * 0.0014
        b = len(v)
        v += [at - side, at + side, at + lean]
        f.append((b, b + 1, b + 2))
mesh("Moss tufts", v, f, tuft, smooth=False)

water = bpy.data.materials.new("River water")
water.use_nodes = True
w = water.node_tree
p = w.nodes["Principled BSDF"]
p.inputs["Base Color"].default_value = (0.62, 0.72, 0.68, 1)
p.inputs["Roughness"].default_value, p.inputs["IOR"].default_value = 0.03, 1.333
p.inputs["Transmission Weight"].default_value = 1
ripple = w.nodes.new("ShaderNodeTexNoise")
ripple.inputs["Scale"].default_value, ripple.inputs["Detail"].default_value = 3.2, 4
where = w.nodes.new("ShaderNodeNewGeometry")
w.links.new(where.outputs["Position"], ripple.inputs["Vector"])
lift = w.nodes.new("ShaderNodeBump")
lift.inputs["Strength"].default_value, lift.inputs["Distance"].default_value = 0.25, 0.03
w.links.new(ripple.outputs["Fac"], lift.inputs["Height"])
w.links.new(lift.outputs["Normal"], p.inputs["Normal"])
mesh("River", [(-80, -160, 0), (80, -160, 0), (80, HALF, 0), (-80, HALF, 0)], [(0, 1, 2, 3)], water)
bed = material("Riverbed", (0.010, 0.012, 0.010), (0.028, 0.030, 0.024), 0.9, 0.5, wet=False)
mesh("Deep bed", [(-80, -160, -2.2), (80, -160, -2.2), (80, -HALF + 0.2, -2.2), (-80, -HALF + 0.2, -2.2)], [(0, 1, 2, 3)], bed)
far = material("Far bank", (0.020, 0.026, 0.022), (0.05, 0.058, 0.05), 1, 0.08, wet=False)
line = [(x, -62 + 5 * noise.noise((x * 0.05, 0, 0)), 5 + 7 * noise.fractal((x * 0.06, 4, 1), 1, 2, 5)) for x in range(-80, 81, 2)]
mesh("Far bank", [(x, y, -1) for x, y, _ in line] + [(x, y - 8, max(2, z)) for x, y, z in line], [(k, k + 1, k + 1 + len(line), k + len(line)) for k in range(len(line) - 1)], far)
mesh("Far bank west", [(-70, y, -1) for y in range(-80, 41, 4)] + [(-78, y, 7 + 6 * noise.noise((y * 0.05, 9, 0))) for y in range(-80, 41, 4)], [(k, k + 1, k + 32, k + 31) for k in range(30)], far)

reed = material("Dead reed", (0.10, 0.085, 0.04), (0.24, 0.20, 0.10), 0.7, 20, 0.1, wet=False)


def reeds(cx, cy, count, spread, tall):
    v, f = [], []
    for _ in range(count):
        x, y = random.gauss(cx, spread), random.gauss(cy, spread * 0.6)
        lean, turn, h, wide = random.uniform(0.05, 0.35), random.uniform(0, 6.28), tall * random.uniform(0.6, 1.1), 0.004
        z = height(x, y)
        for s in range(6):
            t = s / 5
            px, py = x + math.cos(turn) * lean * h * t * t, y + math.sin(turn) * lean * h * t * t
            half = wide * (1 - 0.9 * t)
            v += [(px - half, py, z + h * t), (px + half, py, z + h * t)]
        b = len(v) - 12
        f += [(b + 2 * s, b + 2 * s + 1, b + 2 * s + 3, b + 2 * s + 2) for s in range(5)]
    mesh("Reeds", v, f, reed)


reeds(-1.9, -0.7, 90, 0.22, 0.75)
reeds(1.62, 0.36, 9, 0.035, 0.34)
reeds(1.45, -0.02, 7, 0.03, 0.30)
reeds(-1.2, 1.3, 120, 0.4, 0.6)

# A pale, even sky, brighter low down where the mist is.
world = scene.world = bpy.data.worlds.new("Overcast dawn")
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
ray, part, sky = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ"), wn.new("ShaderNodeValToRGB")
sky.color_ramp.elements[0].color, sky.color_ramp.elements[1].color = (0.72, 0.75, 0.76, 1), (0.30, 0.36, 0.42, 1)
sky.color_ramp.elements[0].position, sky.color_ramp.elements[1].position = 0.02, 0.7
wl.new(ray.outputs["Generated"], part.inputs["Vector"])
wl.new(part.outputs["Z"], sky.inputs["Fac"])
wl.new(sky.outputs["Color"], wn["Background"].inputs["Color"])
wn["Background"].inputs["Strength"].default_value = 2.0
sun = bpy.data.objects.new("Low sun", bpy.data.lights.new("Low sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.color = 2.2, math.radians(18), (1, 0.93, 0.84)
sun.rotation_euler = (math.radians(66), 0, math.radians(205))
scene.collection.objects.link(sun)
mist = bpy.data.materials.new("Mist")
mist.use_nodes = True
mn = mist.node_tree
mn.nodes.remove(mn.nodes["Principled BSDF"])
fog = mn.nodes.new("ShaderNodeVolumeScatter")
fog.inputs["Density"].default_value = 0.018
mn.links.new(fog.outputs["Volume"], mn.nodes["Material Output"].inputs["Volume"])
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -45, 4))
bpy.context.object.name, bpy.context.object.scale = "Mist over the river", (160, 72, 9.9)
bpy.context.object.data.materials.append(mist)


def camera(name, at, look, lens, stop):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    c.location = at
    c.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    c.data.lens, c.data.sensor_fit, c.data.sensor_height = lens, "VERTICAL", 36
    c.data.dof.use_dof, c.data.dof.aperture_fstop = True, stop
    c.data.dof.focus_distance = (Vector(look) - Vector(at)).length - 0.2
    scene.collection.objects.link(c)
    return c


low = max(0.0, height(2.3, 0.28)) + 0.17
views = {
    "locked": camera("LOCKED shots 1 and 6", (2.3, 0.28, low), (0.0, -0.1, 0.24), 58, 2.8),
    "hero": camera("HERO shot 5", (0.75, -1.35, 0.13), (0, -0.08, 0.27), 45, 2.8),
}

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "GPU", SAMPLES, True
scene.cycles.volume_bounces, scene.cycles.max_bounces = 0, 8
scene.render.resolution_x, scene.render.resolution_y, scene.render.fps = 1080, 1920, 24
scene.render.resolution_percentage = 50
scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
scene.camera = views["locked"]
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "mudcrab_set.blend"))
for name, cam in views.items():
    scene.camera = cam
    scene.render.filepath = str(OUT / f"blockout_{name}.png")
    bpy.ops.render.render(write_still=True)
print("SET DONE", len(bpy.data.objects), "objects")

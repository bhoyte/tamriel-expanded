"""Close-ups of the mudcrab's brood, built from sourced freshwater crab anatomy. 1 unit = 1 cm.

Run: blender -b --factory-startup -P tools/mudcrab/brood.py -- eggs
Writes pipeline/mudcrab/brood_<shot>.blend; render it with film.py.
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
SHOT = sys.argv[sys.argv.index("--") + 1]
FPS = 24
random.seed(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def shell(name, colour, rough=0.3, sss=0.0, radius=(1, 0.4, 0.2), scale=0.3, transmission=0.0, ior=1.45, coat=0.0, spots=None, bump=0.0, grain=6, pits=0):
    """A wet, slightly see-through living surface, with optional second colour in patches."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    put = lambda k, v: setattr(p.inputs[k], "default_value", v)
    put("Base Color", (*colour, 1)), put("Roughness", rough), put("IOR", ior), put("Transmission Weight", transmission)
    put("Subsurface Weight", sss), put("Subsurface Radius", radius), put("Subsurface Scale", scale)
    put("Coat Weight", coat), put("Coat Roughness", 0.04)
    if spots or bump:
        where, tex = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = grain, 8
        l.new(where.outputs["Object"], tex.inputs["Vector"])
        if spots:
            ramp = n.new("ShaderNodeValToRGB")
            a, b = ramp.color_ramp.elements
            a.position, b.position, a.color, b.color = 0.42, 0.66, (*colour, 1), (*spots, 1)
            l.new(tex.outputs["Fac"], ramp.inputs["Fac"])
            l.new(ramp.outputs["Color"], p.inputs["Base Color"])
        if bump:
            b = n.new("ShaderNodeBump")
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.03
            l.new(tex.outputs["Fac"], b.inputs["Height"])
            l.new(b.outputs["Normal"], p.inputs["Normal"])
            if pits:  # The pebbled grain of crab shell
                cell, fine = n.new("ShaderNodeTexVoronoi"), n.new("ShaderNodeBump")
                cell.feature = "SMOOTH_F1"
                cell.inputs["Scale"].default_value = pits
                fine.inputs["Strength"].default_value, fine.inputs["Distance"].default_value, fine.invert = 0.4, 0.05, True
                l.new(where.outputs["Object"], cell.inputs["Vector"])
                l.new(cell.outputs["Distance"], fine.inputs["Height"])
                l.new(b.outputs["Normal"], fine.inputs["Normal"])
                l.new(fine.outputs["Normal"], p.inputs["Normal"])
    return m


CASE = shell("Egg case", (1.0, 0.93, 0.80), 0.03, transmission=1, ior=1.12)
YOLK = shell("Yolk", (0.86, 0.26, 0.025), 0.22, 1, (1, 0.35, 0.08), 0.10, spots=(0.95, 0.42, 0.06), bump=0.25, grain=9)
BODY = shell("Embryo", (0.96, 0.80, 0.58), 0.16, 1, (1, 0.6, 0.4), 0.10, transmission=0.55, ior=1.2, spots=(0.80, 0.42, 0.20), grain=14)
FILM = shell("Embryo back", (1.0, 0.90, 0.76), 0.10, transmission=1, ior=1.05)
RUST = shell("Colour cells", (0.33, 0.05, 0.015), 0.4)
EYE = shell("Embryo eye", (0.008, 0.005, 0.006), 0.06, coat=1)
HEART = shell("Heart", (0.80, 0.16, 0.08), 0.2, 1, (1, 0.3, 0.2), 0.05)
STALK = shell("Stalk", (0.93, 0.80, 0.58), 0.18, 0.8, (1, 0.7, 0.4), 0.05, transmission=0.45, coat=0.4)
SLIME = shell("Slime", (1.0, 0.95, 0.85), 0.02, transmission=1, ior=1.2)
HAIR = shell("Hair", (0.30, 0.17, 0.075), 0.35, coat=0.3)
GRIT = shell("Grit", (0.07, 0.055, 0.035), 0.6)
LIMB = shell("Brood limb", (0.80, 0.60, 0.38), 0.26, 0.7, (1, 0.5, 0.3), 0.15, coat=0.5, spots=(0.50, 0.28, 0.15), bump=0.3, grain=5)
SKIN = shell("Inner flap", (0.66, 0.42, 0.29), 0.24, 0.6, (1, 0.4, 0.3), 0.25, coat=0.6, spots=(0.38, 0.17, 0.12), bump=0.5, grain=1.4)


def ball(name, size, at, mat, detail=3, lumps=0.0, seed=0.0, grain=2.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1)
    o = bpy.context.object
    o.name = name
    for v in o.data.vertices:
        v.co *= 1 + lumps * noise.noise(v.co * grain + Vector((seed, 0, 0)))
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(at)
    o.data.materials.append(mat)
    o.data.shade_smooth()
    return o


def tubes(name, lines, mat, sides=3):
    """Many tapering strands in one object. Each line is a list of (point, radius)."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", 1, sides, True
    for line in lines:
        s = c.splines.new("POLY")
        s.points.add(len(line) - 1)
        for p, (at, r) in zip(s.points, line):
            p.co, p.radius = (*at, 1), r
        s.use_smooth = True
    c.materials.append(mat)
    o = bpy.data.objects.new(name, c)
    scene.collection.objects.link(o)
    return o


def bend(points, radii, steps=6):
    """Smooth a few points into a rounded line."""
    out = []
    n = len(points) - 1
    for i in range(n):
        p0, p1, p2, p3 = (Vector(points[min(max(q, 0), n)]) for q in (i - 1, i, i + 1, i + 2))
        for k in range(steps + (i == n - 1)):
            t = k / steps
            at = 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t**3)
            out.append((at, radii[i] + (radii[i + 1] - radii[i]) * t))
    return out


def egg(seed, age):
    """One late egg, radius 1. Front is +y and the belly +z. Yolk fills the back; the limbs lie folded flat over the belly."""
    parts = [ball("Case", (1, 1, 1), (0, 0, 0), CASE, 4, 0.015, seed)]
    full = 1 - 0.22 * age  # Yolk shrinks as the embryo grows
    for x in (-1, 1):
        parts.append(ball("Yolk", (0.45 * full, 0.66 * full, 0.56 * full), (0.29 * x * full, -0.02, -0.14), YOLK, 4, 0.16, seed + x, 1.9))
    parts.append(ball("Back", (0.80, 0.80, 0.68), (0, -0.02, -0.06), FILM, 4, 0.05, seed, 1.7))
    parts.append(ball("Chest", (0.46, 0.50, 0.20), (0, -0.02, 0.44), BODY, 4, 0.12, seed, 2.2))
    for k in range(5):  # The tail folds forward along the middle of the belly, ring by ring
        parts.append(ball("Tail", (0.17 - 0.012 * k, 0.095, 0.075), (0, -0.60 + 0.145 * k, 0.55 + 0.055 * k - 0.004 * k * k), BODY, 3))
    for x in (-1, 1):
        e = ball("Eye", (0.085, 0.215, 0.125), (0, 0, 0), EYE, 4)
        e.data.transform(Matrix.Translation((0.60 * x, 0.42, 0.30)) @ Matrix.Rotation(0.55 * x, 4, "Z"))
        parts.append(e)
        legs = []
        for k in range(3):  # Three walking legs a side, as in the game, bent double and lying side by side
            y, w = 0.10 - 0.19 * k, 1 - 0.07 * k
            legs.append(bend([(0.42 * x, y + 0.10, 0.50), (0.72 * x * w, y - 0.02, 0.40), (0.60 * x * w, y - 0.17, 0.60), (0.24 * x, y - 0.27, 0.74)], [0.060, 0.066, 0.052, 0.018], 6))
        legs.append(bend([(0.36 * x, 0.30, 0.55), (0.62 * x, 0.20, 0.58), (0.46 * x, 0.02, 0.76), (0.20 * x, -0.06, 0.80)], [0.075, 0.085, 0.10, 0.02], 6))
        parts.append(tubes("Legs", legs, BODY))
    for _ in range(26):  # Rust-red colour cells on the back
        d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(-0.5, 0.8))).normalized()
        s = random.uniform(0.012, 0.03)
        parts.append(ball("Cell", (s, s, s), (d.x * 0.80, d.y * 0.80 - 0.02, d.z * 0.68 - 0.06), RUST, 1))
    heart = ball("Heart", (0.17, 0.12, 0.07), (0, -0.40, -0.66), HEART, 3, 0.2, seed)
    return parts, heart


def bake(parts, name):
    """Join the pieces of one egg into a single mesh that can be copied cheaply."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        if o.type == "CURVE":
            bpy.ops.object.convert(target="MESH")
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    d = o.data
    bpy.data.objects.remove(o)
    return d


def look(cam, at, target, lens, stop, focus=None):
    cam.location, cam.rotation_euler = at, (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.sensor_fit, cam.data.sensor_height = lens, "VERTICAL", 36
    cam.data.dof.use_dof, cam.data.dof.aperture_fstop = True, stop
    cam.data.dof.focus_distance = focus or (Vector(target) - Vector(at)).length


def lamp(name, at, target, power, size, colour):
    o = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    o.data.energy, o.data.size, o.data.color, o.data.shape = power, size, colour, "DISK"
    o.location, o.rotation_euler = at, (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)
    return o


def finish(seconds):
    scene.render.engine = "CYCLES"
    scene.cycles.use_denoising, scene.cycles.max_bounces, scene.cycles.transmission_bounces = True, 14, 12
    scene.cycles.transparent_max_bounces = 12
    scene.render.resolution_x, scene.render.resolution_y, scene.render.fps = 1080, 1920, FPS
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.frame_start, scene.frame_end = 1, seconds * FPS
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"brood_{SHOT}.blend"))
    print("BROOD", SHOT, scene.frame_end, "frames", len(scene.objects), "objects")


def eggs():
    """3e: eggs hung by stalks on bristled limbs, eyes inside, hearts beating, water moving through."""
    R = 1.0
    kinds, hearts = [], []
    for k in range(6):
        parts, h = egg(k * 7.3, k / 5)
        hearts.append(h.data)
        bpy.data.objects.remove(h)
        kinds.append(bake(parts, f"Egg {k}"))
    # Two brood limbs cross the frame; long bristles leave them and the eggs crowd along the bristles.
    limbs = [bend([(-9, 3.0, 5.5), (-3, 2.6, 6.6), (3, 2.8, 5.8), (9, 3.4, 3.8)], [0.75, 0.62, 0.50, 0.32], 10), bend([(-9, 4.6, -4.5), (-2, 4.4, -3.2), (4, 4.3, -3.6), (9, 4.8, -5.6)], [0.75, 0.62, 0.48, 0.30], 10)]
    tubes("Brood limbs", limbs, LIMB, 8)
    strands, anchor = [], []
    for limb in limbs:
        for _ in range(95):
            p, r = random.choice(limb)
            way = Vector((random.gauss(0, 0.35), random.gauss(-0.75, 0.4), random.gauss(-1.0, 0.45))).normalized()
            long = random.uniform(4.5, 8.5)
            pts = [p, p + way * long * 0.35 + Vector((random.gauss(0, 0.3), 0, 0)), p + way * long * 0.7 + Vector((random.gauss(0, 0.6), random.gauss(0, 0.4), -0.4)), p + way * long + Vector((random.gauss(0, 0.9), random.gauss(0, 0.5), -1.2))]
            line = bend(pts, [0.055, 0.045, 0.03, 0.008], 6)
            strands.append(line)
            anchor += [q for q, _ in line[5:]]
    tubes("Bristles", strands, STALK, 2)
    spots = []
    for _ in range(26000):
        p = random.choice(anchor) + Vector([random.gauss(0, 0.8) for _ in range(3)])
        if abs(p.x) > 8 or abs(p.z) > 11 or p.y < -3.2:
            continue
        if all((p - q).length > 1.86 * R for q in spots):
            spots.append(p)
    stalks = []
    for i, p in enumerate(spots):
        k = random.randrange(6)
        o = bpy.data.objects.new("Egg", kinds[k])
        face = Vector([random.gauss(0, 1) for _ in range(3)]) + Vector((0, -0.7, 0.2))  # Every way up, a few more bellies towards us
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = face.normalized().to_track_quat("Z", "Y") @ Matrix.Rotation(random.uniform(0, 6.28), 4, "Z").to_quaternion()
        o.location, o.scale = p, (R * random.uniform(0.93, 1.05),) * 3
        scene.collection.objects.link(o)
        h = bpy.data.objects.new("Heart", hearts[k])
        h.parent = o
        scene.collection.objects.link(h)
        near = min(anchor, key=lambda q: abs((q - p).length - 1.25))
        way = (near - p).normalized()
        stalks.append(bend([p + way * 0.96, p + way * 1.15 + Vector((0, 0, 0.05)), near], [0.10, 0.045, 0.05], 5))
        beat = random.uniform(0, 1)
        for f in range(1, 9 * FPS + 1, 3):  # About two beats a second
            t = (f - 1) / FPS * 2.1 + beat
            s = 1 - 0.28 * max(0, math.sin(2 * math.pi * t)) ** 2
            h.scale = (s, s, 1 + (1 - s) * 0.4)
            h.keyframe_insert("scale", frame=f)
    tubes("Stalks", stalks, STALK, 3)
    ball("Fold behind", (16, 2.5, 17), (0, 11, 0), SKIN, 5, 0.12, 3, 1.5)
    world = scene.world = bpy.data.worlds.new("Under the flap")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.075, 0.08, 1)
    lamp("Key", (-9, -15, 15), (0, 0, 0), 9000, 5, (1, 0.95, 0.88))
    lamp("Through the flap", (7, 9, 9), (0, 0, 0), 9500, 5, (1, 0.72, 0.45))
    lamp("River light", (13, -7, -5), (0, 0, 0), 3500, 6, (0.62, 0.85, 1))
    cam = bpy.data.objects.new("Close", bpy.data.cameras.new("Close"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    look(cam, (1.5, -23, 2.0), (0, 0, 0.3), 62, 0.9, 23.5)
    cam.data.dof.aperture_fstop = 0.14
    print("EGGS", len(spots))
    finish(9)


BIG = 55  # The crab model's unit, in centimetres, at the film's size
FOOT, LONG = -16.8, 19.0  # Where the flap hinges, and its length
HINGE = Vector((0, -3.4, FOOT))  # Its depth is set once the body is measured


def grid(name, nu, nv, at, mats, tint=None):
    """A smooth sheet: at(u, v) gives the place for u and v from 0 to 1; tint(u, v) mixes in a second colour."""
    v = [at(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    f = [(k, k + 1, k + nu + 2, k + nu + 1) for j in range(nv) for k in range(j * (nu + 1), j * (nu + 1) + nu)]
    d = bpy.data.meshes.new(name)
    d.from_pydata(v, [], f)
    for m in mats:
        d.materials.append(m)
    d.shade_smooth()
    if tint:
        c = d.attributes.new("tint", "FLOAT", "POINT")
        c.data.foreach_set("value", [tint(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)])
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    return o


def blush(m, colour, name="tint"):
    """Let a value stored on the sheet mix in another colour."""
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    mix, tint = n.new("ShaderNodeMix"), n.new("ShaderNodeAttribute")
    tint.attribute_name, mix.data_type = name, "RGBA"
    l.new(tint.outputs["Fac"], mix.inputs["Factor"])
    l.new(p.inputs["Base Color"].links[0].from_socket, mix.inputs["A"])
    mix.inputs["B"].default_value = (*colour, 1)
    l.new(mix.outputs["Result"], p.inputs["Base Color"])
    return m


def pebble(m, dark, size, share=None):
    """The crab's own skin: pale beads with dark gaps. A stored value can limit where it shows."""
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    where, warp, cell, ramp, mix, bump = (n.new(f"ShaderNode{k}") for k in ("TexCoord", "TexNoise", "TexVoronoi", "ValToRGB", "Mix", "Bump"))
    warp.inputs["Scale"].default_value = 0.8
    add = n.new("ShaderNodeVectorMath")
    l.new(where.outputs["Object"], add.inputs[0]), l.new(where.outputs["Object"], warp.inputs["Vector"]), l.new(warp.outputs["Color"], add.inputs[1])
    cell.inputs["Scale"].default_value = size
    l.new(add.outputs[0], cell.inputs["Vector"]), l.new(cell.outputs["Distance"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.30, (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.68, (1, 1, 1, 1)
    amount = n.new("ShaderNodeMath")
    amount.operation = "MULTIPLY"
    l.new(ramp.outputs["Color"], amount.inputs[0])
    amount.inputs[1].default_value = 0.85
    if share:
        a = n.new("ShaderNodeAttribute")
        a.attribute_name = share
        l.new(a.outputs["Fac"], amount.inputs[1])
    mix.data_type = "RGBA"
    l.new(amount.outputs[0], mix.inputs["Factor"])
    l.new(p.inputs["Base Color"].links[0].from_socket, mix.inputs["A"])
    mix.inputs["B"].default_value = (*dark, 1)
    l.new(mix.outputs["Result"], p.inputs["Base Color"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value, bump.invert = 0.6, 0.07, True
    l.new(amount.outputs[0], bump.inputs["Height"])
    if p.inputs["Normal"].links:
        l.new(p.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    l.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


PLATE = shell("Chest plate", (0.70, 0.53, 0.39), 0.25, 0.85, (1, 0.45, 0.28), 0.55, coat=0.75, spots=(0.56, 0.345, 0.25), bump=0.7, grain=0.8)
PLATE = blush(PLATE, (0.30, 0.29, 0.30), "vein")  # Crab blood is bluish, so its vessels show slate under thin skin
PLATE = blush(pebble(blush(PLATE, (0.25, 0.22, 0.125), "near"), (0.06, 0.058, 0.036), 4.2, "near"), (0.23, 0.075, 0.045))  # Shell at the rim, raw red-brown in the creases
_show = PLATE.node_tree.nodes.new("ShaderNodeAttribute")
_show.attribute_name = "show"
PLATE.node_tree.links.new(_show.outputs["Fac"], PLATE.node_tree.nodes["Principled BSDF"].inputs["Alpha"])
OUTER = pebble(shell("Flap shell", (0.25, 0.22, 0.125), 0.38, 0.1, coat=0.35, spots=(0.19, 0.175, 0.105), bump=0.6, grain=0.7), (0.06, 0.058, 0.036), 4.2)
JOINT = shell("Hinge skin", (0.36, 0.25, 0.15), 0.34, 0.5, (1, 0.5, 0.3), 0.2, coat=0.4, spots=(0.20, 0.13, 0.08), bump=0.5, grain=2)


def crab():
    """The film's crab. Everything is built with her belly flat towards us, then she is posed as one."""
    with bpy.data.libraries.load(str(OUT / "crab_rig.blend")) as (src, dst):
        dst.objects = ["Crab rig", "Mudcrab", "Eye L", "Eye R", "Shell moss"]
    for o in dst.objects:
        scene.collection.objects.link(o)
    rig, body = dst.objects[:2]
    rig.scale, rig.rotation_euler = (BIG,) * 3, (math.radians(-90), 0, 0)
    measure(body)
    cut_hollow(body)
    return rig, body


def turned(v, axis, angle):
    """Turn each place about an axis by its own angle."""
    c, s = np.cos(angle)[:, None], np.sin(angle)[:, None]
    return v * c + np.cross(axis, v) * s + axis * (v @ axis)[:, None] * (1 - c)


def swing(a, b):
    """The shortest turn that takes one direction to another."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    axis = np.cross(a, b)
    size = np.linalg.norm(axis)
    return (axis / size if size > 1e-6 else np.array([1.0, 0, 0])), math.atan2(size, a @ b)


# Hip, knee and foot in the model, for her left side; and where each foot is planted: out to the side, and forwards (-) or back
LEGS = {"front": ((0.43, -0.02, -0.03), (0.655, -0.17, 0.01), (0.474, -0.336, -0.37), (17, -31)),
        "middle": ((0.43, 0.125, -0.015), (0.70, 0.052, 0.135), (0.801, 0.121, -0.36), (35, -13)),
        "rear": ((0.42, 0.366, 0.09), (0.60, 0.378, 0.15), (0.524, 0.597, -0.322), (34, 21))}


def ramp(v, a, b):
    k = np.clip((v - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def to_world(p, lean, high):
    """From the model's own units to the riverbed, when she leans forward over her brood."""
    q = np.stack([p[:, 0] * BIG, p[:, 2] * BIG - HINGE.y, -p[:, 1] * BIG - HINGE.z], 1)
    c, s = math.cos(lean), math.sin(lean)
    return np.stack([q[:, 0], q[:, 1] * c - q[:, 2] * s, q[:, 1] * s + q[:, 2] * c + high], 1)


def to_model(p, lean, high):
    c, s = math.cos(lean), math.sin(lean)
    y, z = p[:, 1], p[:, 2] - high
    y, z = y * c + z * s + HINGE.y, -y * s + z * c + HINGE.z
    return np.stack([p[:, 0], -z, y], 1) / BIG


def crouched(co, legs, lean, high):
    """Bend every leg at hip and knee so its foot stays planted while the body leans."""
    out = to_world(co, lean, high)
    for (name, s), who in legs.items():
        hip, knee, foot, (side, along) = LEGS[name]
        h, k, f = to_world(np.array([hip, knee, foot]) * [s, 1, 1], lean, high)
        goal = np.array([side * s, along * 1.0, bed_height(side * s, along) + 0.05])
        upper, lower, way = np.linalg.norm(k - h), np.linalg.norm(f - k), goal - h
        far = np.linalg.norm(way)
        assert abs(upper - lower) < far < upper + lower, (name, upper, lower, far)
        way /= far
        pole = np.array([0.75 * s, 0, 1.0])  # Knees up and out
        pole -= way * (pole @ way)
        pole /= np.linalg.norm(pole)
        a = (upper**2 - lower**2 + far**2) / (2 * far)
        bent = h + way * a + pole * math.sqrt(upper**2 - a * a)
        axis1, angle1 = swing(k - h, bent - h)
        shin = turned((f - k)[None], axis1, np.array([angle1]))[0]  # The shin after the hip has turned
        axis2, angle2 = swing(shin, goal - bent)
        rest = to_world(co[who], lean, high)
        reach = np.abs(co[who, 0])
        split = (f - k) / lower - (h - k) / upper
        past = (rest - k) @ (split / np.linalg.norm(split))
        v = turned(rest - h, axis1, angle1 * ramp(reach, 0.36, 0.46)) + h
        w = ramp(past, -2.2, 2.2) * ramp(reach, 0.42, 0.50)
        out[who] = turned(v - bent, axis2, angle2 * w) + bent
    return to_model(out, lean, high)


def leg_parts(co, mesh, claws):
    """Which places belong to which leg: walk along the skin from each shin, stopping at the body."""
    e = np.empty(len(mesh.edges) * 2, "i4")
    mesh.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    b = np.concatenate([e, e[:, ::-1]])
    b = b[np.argsort(b[:, 0], kind="stable")]
    first = np.searchsorted(b[:, 0], np.arange(len(co) + 1))
    legs = {}
    for name, (hip, knee, foot, _) in LEGS.items():
        for s in (1, -1):
            free = (co[:, 0] * s > 0.36) & ~claws
            start = np.flatnonzero(free)[np.linalg.norm(co[free] - (np.array(knee) + foot) / 2 * [s, 1, 1], axis=1).argmin()]
            # Beyond x = 0.42 the legs are separate; nearer in, take only what lies close to this hip
            line = np.array(knee) - hip
            q = co * [s, 1, 1] - hip
            off = np.linalg.norm(q - np.clip(q @ line / (line @ line), -0.3, 1)[:, None] * line, axis=1)
            free &= (co[:, 0] * s > 0.42) | (off < 0.085)
            seen = np.zeros(len(co), bool)
            seen[start] = True
            edge = np.array([start])
            while len(edge):
                n = first[edge + 1] - first[edge]
                at = np.repeat(first[edge], n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
                nxt = np.unique(b[at, 1])
                edge = nxt[free[nxt] & ~seen[nxt]]
                seen[edge] = True
            legs[name, s] = np.flatnonzero(seen)
    return legs


def mother(rig, body, moves, arms, eased, ease):
    """Lean her over the brood with bent legs, claws folded, and let her duck. moves: (seconds, 0 raised to 1 ducked).
    arms shield her; eased is where they go once she trusts us, over the times in ease."""
    names = {g.index: g.name for g in body.vertex_groups}
    claws = np.zeros(len(body.data.vertices), bool)
    for v in body.data.vertices:
        claws[v.index] = any(names[g.group][:3] in ("arm", "han", "fin") and g.weight > 0.01 for g in v.groups)
    got = []
    for pose in (eased, arms):
        for name, turn in pose.items():
            rig.pose.bones[name].rotation_euler = [math.radians(q) for q in turn]
        bpy.context.view_layer.update()
        view = bpy.context.evaluated_depsgraph_get()
        posed = bpy.data.meshes.new_from_object(body.evaluated_get(view), preserve_all_data_layers=True, depsgraph=view)
        co = np.empty(len(claws) * 3, "f4")
        posed.vertices.foreach_get("co", co)
        got.append(co.reshape(-1, 3).astype(float))
    open_co, co = got
    body.modifiers.clear()
    body.vertex_groups.clear()
    rest = np.empty(len(claws) * 3, "f4")
    body.data.vertices.foreach_get("co", rest)
    legs = leg_parts(rest.reshape(-1, 3), body.data, claws)
    body.data = posed
    up, down = (math.radians(LEAN[0]), HIGH[0]), (math.radians(LEAN[1]), HIGH[1])
    body.shape_key_add(name="Raised").data.foreach_set("co", crouched(co, legs, *up).ravel())
    duck = body.shape_key_add(name="Ducked")
    duck.data.foreach_set("co", crouched(co, legs, *down).ravel())
    trust = body.shape_key_add(name="Claw eased")
    trust.data.foreach_set("co", crouched(open_co, legs, *up).ravel())
    for t, k in ease:
        trust.value = k
        trust.keyframe_insert("value", frame=1 + t * FPS)
    root = bpy.data.objects.new("Mother", None)
    scene.collection.objects.link(root)
    for o in list(scene.objects):
        if o.parent is None and o is not root:
            o.parent, o.matrix_parent_inverse = root, Matrix.Translation(-HINGE)
    for t, k in moves:
        root.location, root.rotation_euler = (0, 0, up[1] + (down[1] - up[1]) * k), (up[0] + (down[0] - up[0]) * k, 0, 0)
        duck.value = k
        root.keyframe_insert("location", frame=1 + t * FPS), root.keyframe_insert("rotation_euler", frame=1 + t * FPS)
        duck.keyframe_insert("value", frame=1 + t * FPS)
    print("MOTHER legs", {f"{n} {s}": len(w) for (n, s), w in legs.items()})
    return root


LEAN, HIGH = (56, 61), (12.5, 11.0)  # How far she leans, and how high her flap's hinge sits: raised, ducked


def belly(x, z):
    """The model's underside, measured down the middle, as a depth from us."""
    y = -z / BIG
    known = [(-0.30, 0.103), (-0.24, -0.003), (-0.18, -0.036), (-0.12, -0.063), (-0.06, -0.082), (0, -0.096), (0.06, -0.105), (0.12, -0.093), (0.18, -0.072), (0.24, -0.052), (0.30, -0.023), (0.36, 0.060)]
    for (a, p), (b, q) in zip(known, known[1:]):
        if y <= b:
            break
    k = min(max((y - a) / (b - a), 0), 1)
    return (p + (q - p) * k) * BIG


OPEN = (1.35, -2.45)  # From the midline, and up the body: on the seam between the fifth and sixth plates


def opening(x, z):
    """How far a place is from the nearer opening's middle (1 is its edge), and how far to its outer side."""
    s = 1 if x > 0 else -1
    a, b = abs(x) - OPEN[0], z - OPEN[1]
    along, across = -0.5 * a + 0.866 * b, 0.866 * a + 0.5 * b  # Slanted, with the tops leaning together
    return math.hypot(along / 0.66, across / 0.43), across


def bed_height(x, y):
    return 1.1 * noise.fractal(Vector((x * 0.035, y * 0.035, 3)), 1, 2, 5) - 0.6


def riverbed():
    """Silt and stones under her feet."""
    bed = shell("Bed silt", (0.085, 0.072, 0.045), 0.55, coat=0.2, spots=(0.045, 0.042, 0.028), bump=0.8, grain=0.35)
    ground = bed_height
    grid("Riverbed", 260, 260, lambda u, v: ((u - 0.5) * 340, (v - 0.4) * 340, ground((u - 0.5) * 340, (v - 0.4) * 340)), [bed])
    with bpy.data.libraries.load(str(OUT / "shot5.blend")) as (src, dst):
        dst.objects = [f"Pebble {k}" for k in range(6)]
    kinds = [o.data for o in dst.objects]
    for k in range(1500):
        x, y = random.gauss(0, 60), random.uniform(-75, 150)
        size = min(random.lognormvariate(-0.2, 0.75), 6)
        if math.hypot(x / 20, (y + 12) / 26) < 1 and size > 0.8:  # Room for the flap
            continue
        if size > 1.6 and -75 < y < -18 and -16 < x < 44:  # And a clear way in for the camera
            continue
        o = bpy.data.objects.new("Bed stone", random.choice(kinds))
        o.location, o.scale = (x, y, ground(x, y) + size * 0.12), (size * random.uniform(0.9, 1.4), size, size * random.uniform(0.6, 1))
        o.rotation_euler = (random.gauss(0, 0.2), random.gauss(0, 0.2), random.uniform(0, 6.28))
        scene.collection.objects.link(o)
    return kinds


BODYTREE, LEVEL = None, None


def ring_of(x, z):
    """The hollow's outline is 1, its middle near 0. The flap is the same shape, a little smaller."""
    s = (z - FOOT) / LONG
    f = (x / 7.95) ** 2 + (abs(s - 0.42) / 0.605) ** 2.6
    return (f * f + max(0, 1 - s / 0.22) ** 4) ** 0.25


def hug(x, z):
    """The model's own surface, seen from the front."""
    hit = BODYTREE.ray_cast(Vector((x, -40, z)), Vector((0, 1, 0)), 90)[0]
    return hit.y if hit else None


def terms(x, z):
    return (1, x * x / 50, z / 10, z * z / 100, x * x * z / 500, x**4 / 5000)


def measure(crab):
    """Fit one smooth surface to the body around the hollow, for the rim and the flap to share."""
    global BODYTREE, LEVEL
    bpy.context.view_layer.update()
    e = crab.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    w = e.matrix_world
    BODYTREE = BVHTree.FromPolygons([w @ v.co for v in m.vertices], [tuple(q.vertices) for q in m.polygons])
    a, b = [], []
    for i in range(70):
        for j in range(70):
            x, z = -11 + 22 * i / 69, -16.5 + 22.5 * j / 69
            if 1.02 < ring_of(x, z) < 1.25:
                y = hug(x, z)
                if y is not None and abs(y - belly(x, z)) < 5:
                    a.append(terms(x, z)), b.append(y)
    LEVEL = np.linalg.lstsq(np.array(a), np.array(b), rcond=None)[0].tolist()
    off = np.array(a) @ np.array(LEVEL) - np.array(b)
    HINGE.y = level(0, FOOT) - 0.2
    back = BODYTREE.ray_cast(Vector((0, 60, -6)), Vector((0, -1, 0)), 90)[0]
    print(f"BODY rim fit {len(b)} places, typical miss {np.abs(off).mean():.2f}, level at middle {level(0, -6):.2f}, back shell {back.y if back else None}, hinge {HINGE.y:.2f}")


def level(x, z):
    return sum(k * q for k, q in zip(LEVEL, terms(x, z)))


DEEP = 6.6


def floor(x, z):
    """The hollow: a sunken bowl with a raised rim."""
    q = ring_of(x, z)
    return level(x, z) + DEEP * max(0, 1 - q**4) ** 1.2 - 0.32 * math.exp(-(((q - 1.04) / 0.05) ** 2))


def cut_hollow(crab):
    """Make the model's flat chest see-through inside the hollow's outline."""
    ring = [ring_of(v.co.x * BIG, -v.co.y * BIG) if v.co.z * BIG < 3 else 9.0 for v in crab.data.vertices]
    crab.data.attributes.new("ring", "FLOAT", "POINT").data.foreach_set("value", ring)
    for m in {s.material for s in crab.material_slots if s.material}:
        n, l = m.node_tree.nodes, m.node_tree.links
        out = next(q for q in n if q.type == "OUTPUT_MATERIAL" and q.is_active_output)
        a, inside, mix, clear = n.new("ShaderNodeAttribute"), n.new("ShaderNodeMath"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeBsdfTransparent")
        a.attribute_name, inside.operation, inside.inputs[1].default_value = "ring", "LESS_THAN", 1.045
        l.new(a.outputs["Fac"], inside.inputs[0]), l.new(inside.outputs[0], mix.inputs["Fac"])
        l.new(out.inputs["Surface"].links[0].from_socket, mix.inputs[1])
        l.new(clear.outputs[0], mix.inputs[2])
        l.new(mix.outputs[0], out.inputs["Surface"])


def steps(a, b, n, fine):
    """n + 1 places from a to b, crowded together inside the fine spans."""
    q = np.linspace(a, b, 4000)
    weight = np.ones_like(q)
    for lo, hi in fine:
        weight += 5 / (1 + np.exp(-(q - lo) / 0.08)) / (1 + np.exp((q - hi) / 0.08))
    total = np.cumsum(weight)
    return np.interp(np.linspace(total[0], total[-1], n + 1), total, q).tolist()


def chest():
    """The sunken hollow with its plates, seams, raised rim and two openings, melting into the shell around it."""
    seams = (1.0, -1.9, -6.1, -10.4, -14.0)
    xs = steps(-11.5, 11.5, 380, [(-2.2, -0.6), (0.6, 2.2)])
    zs = steps(-17.6, 6.5, 460, [(-3.6, -1.3)])
    v, tint, near, show, vein, swell = [], [], [], [], [], []
    ease = lambda k: (lambda c: c * c * (3 - 2 * c))(min(1, max(0, k)))
    for z in zs:
        for x in xs:
            q = ring_of(x, z)
            y, silt = floor(x, z), 0.0
            side, inside = (1 if x > 0 else 7), 1 - ease((q - 0.92) / 0.12)
            if inside:
                for s in seams:  # Each side wanders on its own, so nothing mirrors
                    wander = 0.42 * noise.noise(Vector((x * 0.33, s * 1.7, side))) + 0.12 * noise.noise(Vector((x * 1.4, s, side + 3)))
                    c = s + 0.05 * x * x * (0.5 if s > 0 else 0.22) + wander * min(1, abs(x) / 3)
                    k = min(1, max(0, (abs(x) - 0.9) / 1.6)) * inside * (0.75 + 0.5 * noise.noise(Vector((x * 0.5, s, side + 5))))
                    groove = math.exp(-(((z - c) / 0.17) ** 2))
                    y += k * (0.40 * groove - 0.16 * math.exp(-(((z - c - 0.55) / 0.42) ** 2)))
                    silt += 0.75 * k * math.exp(-(((z - c + 0.05) / 0.26) ** 2))
                gap = min(abs(z - s - 0.05 * x * x * (0.5 if s > 0 else 0.22)) for s in seams)
                y -= 0.42 * inside * ease(gap / 1.7) * ease((abs(x) - 0.2) / 1.6) * (0.8 + 0.5 * noise.noise(Vector((x * 0.4, z * 0.4, side + 11))))  # Soft pads between the creases
                mid = 0.10 * noise.noise(Vector((0, z * 0.5, 2)))
                y += 0.24 * inside * math.exp(-(((x - mid) / 0.13) ** 2))
                silt += 0.5 * inside * math.exp(-(((x - mid) / 0.17) ** 2))
                o, outer = opening(x, z)
                lip = 1 / (1 + math.exp(-outer / 0.09))
                y -= 0.30 * math.exp(-(((o - 1.22) / 0.30) ** 2)) * lip  # An arched cover on the outer side
                y += 0.42 * math.exp(-((o / 1.7) ** 2)) * (1 - lip)  # A smooth slope in from the middle
                if o < 1.06:
                    y += 2.4 * (1 - (o / 1.06) ** 2) ** 1.25
                    silt += 1.2 * ease((1.0 - o) / 0.35)
            y += 0.18 * noise.noise(Vector((x * 0.35, z * 0.35, 9))) + 0.05 * noise.fractal(Vector((x * 0.7, z * 0.7, 4)), 1, 2, 5)
            w, seen = ease((q - 0.985) / 0.07), 1.0
            if w:
                skin = hug(x, z)
                if skin is None or abs(skin - level(x, z)) > 3.5:
                    seen = 0.0 if q > 1.06 else 1.0
                else:
                    y += (skin - 0.07 - y) * w
            ragged = 0.05 * noise.fractal(Vector((x * 0.6, z * 0.6, 21)), 1, 2, 4)
            seen *= 1 - ease((q + ragged - 1.075) / 0.10)
            silt += 0.35 * max(0, noise.fractal(Vector((x * 0.45, z * 0.45, 33)), 1, 2, 4))
            bent = Vector((x * 0.30 + 0.5 * noise.noise(Vector((x * 0.3, z * 0.3, 71))), z * 0.30 + 0.5 * noise.noise(Vector((x * 0.3, z * 0.3, 81))), 5))
            big, small = abs(noise.noise(bent)), abs(noise.noise(bent * 2.7 + Vector((9, 4, 0))))
            vein.append(inside * ((0.45 * math.exp(-((big / 0.03) ** 2)) + 0.22 * math.exp(-((small / 0.04) ** 2))) * ease(0.6 + 1.6 * noise.noise(bent * 0.9 + Vector((3, 0, 8))))) * ease((opening(x, z)[0] - 1.3) / 1))
            swell.append(inside * (0.10 + 0.16 * math.exp(-((opening(x, z)[0] / 3.2) ** 2))) * ease(abs(x) / 0.8))
            v.append((x, y, z)), tint.append(min(0.95, max(0, silt)))
            near.append(0.92 * ease((q + ragged - 0.80) / 0.24)), show.append(seen)
    n = len(xs)
    f = [(k, k + 1, k + n + 1, k + n) for j in range(len(zs) - 1) for k in range(j * n, j * n + n - 1)]
    f = [q for q in f if max(show[k] for k in q) > 0]
    d = bpy.data.meshes.new("Chest")
    d.from_pydata(v, [], f)
    d.materials.append(PLATE)
    d.shade_smooth()
    for name, values in (("tint", tint), ("near", near), ("show", show), ("vein", vein)):
        d.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", values)
    o = bpy.data.objects.new("Chest", d)
    scene.collection.objects.link(o)
    o.shape_key_add(name="Rest")
    beat = o.shape_key_add(name="Pulse")
    beat.data.foreach_set("co", [c for (x, y, z), s in zip(v, swell) for c in (x, y - s, z)])
    for k in range(16):  # A slow pulse under the skin
        for t, value in ((0, 0), (0.22, 1), (0.40, 0.35), (0.52, 0.6), (0.80, 0)):
            beat.value = value
            beat.keyframe_insert("value", frame=1 + (k * 1.15 + t) * FPS)
    hairs, specks = [], []
    for k in range(16000):  # Fine hairs along the rim, and silt lying in the creases
        x, z = random.uniform(-9, 9), random.uniform(-16, 4)
        q = ring_of(x, z)
        if 0.96 < q < 1.03 and noise.noise(Vector((x * 0.9, z * 0.9, 50))) > random.uniform(-0.5, 0.35):
            root = Vector((x, floor(x, z) - 0.02, z))
            way = Vector((-x / 9, -0.55, -(z + 8) / 12)) + Vector([random.gauss(0, 0.35) for _ in range(3)])
            way = way.normalized() * random.triangular(0.3, 2.0, 0.7)
            hairs.append([(root, 0.016), (root + way * 0.55, 0.011), (root + way + Vector((0, 0.12, -0.06)), 0.003)])
        elif q < 0.9 and random.random() < 0.03:
            i, j = min(range(n), key=lambda i: abs(xs[i] - x)), min(range(len(zs)), key=lambda j: abs(zs[j] - z))
            if tint[j * n + i] > 0.35 and opening(x, z)[0] > 1.8:
                specks.append(v[j * n + i])
    tubes("Rim hairs", hairs, HAIR, 1)
    for at in specks:
        s = random.uniform(0.015, 0.05)
        ball("Fleck", (s * 1.6, s, s), Vector(at), GRIT, 1, 0.5, random.random() * 9)
    return BVHTree.FromPolygons(v, f)


def wide(s):
    """Half the flap's width along its length: broad in the female, for holding eggs."""
    return 7.6 * max(0, 1 - (abs(s - 0.42) / 0.58) ** 2.6) ** 0.5 + 0.02


def flap(share_open, hollow=None):
    """Her flap, shaped to close over the hollow, with rings, a bristled rim and four pairs of brood limbs."""
    fold = []  # Soft pleated skin joins the flap to the body
    for k in range(7):
        a = k / 6 * 2.6 - 0.9
        fold.append([(Vector((x, level(x, FOOT) + 0.35 - 0.75 * math.cos(a) + 0.08 * noise.noise(Vector((x, k, 3))), FOOT - 0.1 + 0.75 * math.sin(a))), 0.30 * (1 - (abs(x) / 5.9) ** 8) + 0.02) for x in np.linspace(-5.8, 5.8, 50).tolist()])
    tubes("Hinge skin", fold, JOINT, 6)
    pivot = bpy.data.objects.new("Hinge", None)
    pivot.location = HINGE
    scene.collection.objects.link(pivot)
    rings = 6.5

    def side(u, s):
        """The inner face when shut, measured from the hinge. Its edge lies just inside the hollow's rim."""
        s = min(max(s, 0.004), 0.9995)
        x, z, e, q = (u * 2 - 1) * wide(s), FOOT + s * LONG, abs(u * 2 - 1), (s * rings) % 1
        dome = 2.3 * (1 - e**2.4) * (1 - max(0, (s - 0.70) / 0.30) ** 2) * min(1, 0.35 + s / 0.2)
        ring = (0.24 * q**6 - 0.12 * math.sin(math.pi * q)) * (1 - e**6)
        return Vector((x, level(x, z) - 0.15 - dome - ring + 0.05 * noise.fractal(Vector((x * 0.6, s * 11, 2)), 1, 2, 4), z)) - HINGE

    def tuck(p):
        """Keep a soft part inside the hollow when the flap is shut."""
        w = p + HINGE
        front = side(min(max(p.x / wide(p.z / LONG) / 2 + 0.5, 0), 1), p.z / LONG).y + 0.1
        return Vector((p.x, max(front, min(p.y, floor(w.x, w.z) - 0.2 - HINGE.y)), p.z))

    inner = grid("Flap inside", 90, 240, lambda u, v: side(u, 1 - (1 - v) ** 1.7), [SKIN])
    outer = grid("Flap outside", 90, 240, lambda u, v: side(u, 1 - (1 - v) ** 1.7) + Vector(((u * 2 - 1) * 0.03, -0.45 * (1 - abs(u * 2 - 1) ** 6) * (1 - (1 - (1 - v) ** 1.7) ** 14) - 0.01, 0)), [OUTER])
    hairs = []
    for k in range(520):
        s, u = random.uniform(0.06, 0.985), random.choice((0, 1))
        p = side(u, s)
        out = Vector((u * 2 - 1, random.gauss(0, 0.3), random.gauss(0.25, 0.3))).normalized()
        long = random.uniform(0.6, 1.5)
        hairs.append([(p, 0.028), (p + out * long * 0.5, 0.02), (p + out * long + Vector((0, 0.15, -0.1)), 0.004)])
    fringe = tubes("Rim bristles", hairs, STALK, 1)
    limbs, bristles, anchor = [], [], []
    for k in range(4):
        s = 0.20 + 0.165 * k
        for x in (-1, 1):
            base = side(0.5 + 0.27 * x, s)
            at = base + HINGE
            deep = min(1, (floor(at.x, at.z) - at.y - 0.7) / 5.2)  # As tall as the hollow allows
            root = base + Vector((0, 0.35, 0))
            rod = bend([root, base + Vector((0.9 * x, 1.5 * deep, 0.5)), base + Vector((0.2 * x, 3.6 * deep, 1.0)), base + Vector((-1.4 * x, 5.2 * deep, 1.6))], [0.55, 0.42, 0.30, 0.10], 8)
            blade = bend([base + Vector((0.2 * x, max(0.6, 0.6 * deep), 0)), base + Vector((1.5 * x, 1.7 * deep, 0.6)), base + Vector((1.9 * x, 3.0 * deep, 1.7)), base + Vector((1.0 * x, 4.2 * deep, 2.6))], [0.45, 0.40, 0.30, 0.06], 8)
            limbs += [rod, blade]
            for q, r in blade[4:]:  # Feathery edge
                for _ in range(5):
                    d = Vector((x * random.uniform(0.3, 1), random.gauss(0.2, 0.4), random.gauss(0, 0.6))).normalized() * random.uniform(0.6, 1.3)
                    bristles.append([(q, 0.022), (tuck(q + d), 0.004)])
            for _ in range(34):
                q, r = random.choice(rod[3:])
                d = Vector((random.gauss(0, 0.8), random.gauss(0.15, 0.5), random.gauss(0, 0.8))).normalized() * random.uniform(1.5, 3.4)
                line = bend([q, tuck(q + d * 0.5 + Vector((0, 0.2, 0))), tuck(q + d)], [0.045, 0.035, 0.01], 4)
                bristles.append(line)
                anchor += [w for w, _ in line[2:]]
    parts = [inner, outer, fringe, tubes("Brood limbs", limbs, LIMB, 6), tubes("Bristles", bristles, STALK, 1)]
    kinds = egg_kinds()
    spots, stalks = [], []
    for _ in range(60000):
        p = random.choice(anchor) + Vector([random.gauss(0, 0.95) for _ in range(3)])
        s = p.z / LONG
        if not 0.10 < s < 0.93 or abs(p.x) > wide(s) - 0.9 or p.y < side(min(max(p.x / wide(s) / 2 + 0.5, 0), 1), s).y + 0.95:
            continue
        w = p + HINGE  # Room for the whole egg when the flap is shut
        if ring_of(w.x, w.z) > 0.95 or w.y > floor(w.x, w.z) - 1.0:
            continue
        if all((p - q).length > 1.60 for q in spots) and (not hollow or hollow.find_nearest(w)[3] > 1.02):
            spots.append(p)
    for p in spots:
        parts.append(place(random.choice(kinds), p, 0.94, Vector([random.gauss(0, 1) for _ in range(3)])))
        near = min(anchor, key=lambda q: abs((q - p).length - 1.1))
        way = (near - p).normalized()
        stalks.append(bend([p + way * 0.9, p + way * 1.05, near], [0.09, 0.04, 0.045], 4))
    parts.append(tubes("Stalks", stalks, STALK, 2))
    slime = []
    for _ in range(170):  # Strings of slime between neighbours
        p = random.choice(spots)
        q = min((w for w in spots if w is not p), key=lambda w: abs((w - p).length - random.uniform(1.7, 3.2)))
        a, b = p + (q - p).normalized() * 0.8, q - (q - p).normalized() * 0.8
        a, b = a + Vector((0, 0.45, 0)), b + Vector((0, 0.45, 0))
        slime.append(bend([a, (a + b) / 2 + Vector((0, -0.15, -0.22)), b], [0.13, 0.03, 0.12], 5))
    parts.append(tubes("Slime", slime, SLIME, 2))
    for _ in range(130):  # Silt and flecks caught in it
        p, s = random.choice(spots) + Vector((random.gauss(0, 0.8), random.uniform(0.2, 0.95), random.gauss(0, 0.8))), random.uniform(0.03, 0.10)
        parts.append(ball("Fleck", (s * 1.5, s, s), p, GRIT, 1, 0.5, random.random() * 9))
    for o in parts:
        o.parent = pivot
    for t, share in share_open:
        pivot.rotation_euler = (math.radians(share), 0, 0)
        pivot.keyframe_insert("rotation_euler", frame=1 + t * FPS)
    print("FLAP eggs", len(spots))
    if hollow:  # Does it all fold in? Try the swing, a step at a time
        edge = [side(u, k / 40) for u in (0, 1) for k in range(2, 40)]
        for turn in (0, 5, 15, 30, 50, 80, 112):
            m = Matrix.Rotation(math.radians(turn), 3, "X")
            gaps = [(HINGE + m @ p - hollow.find_nearest(HINGE + m @ p)[0]).length - 0.99 for p in spots]
            rim = [hollow.find_nearest(HINGE + m @ p)[3] for p in edge]
            print(f"FIT {turn:3d} deg: tightest egg gap {min(gaps):+.2f}, eggs touching {sum(g < 0 for g in gaps)}, flap edge to rim {min(rim):.2f} to {max(rim):.2f}")
    return pivot


def egg_kinds():
    got = []
    for k in range(6):
        parts, h = egg(k * 7.3, k / 5)
        got.append(bake(parts + [h], f"Egg {k}"))
    return got


def place(data, at, size, face):
    o = bpy.data.objects.new("Egg", data)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = face.normalized().to_track_quat("Z", "Y") @ Matrix.Rotation(random.uniform(0, 6.28), 4, "Z").to_quaternion()
    o.location, o.scale = at, (size * random.uniform(0.94, 1.05),) * 3
    scene.collection.objects.link(o)
    return o


def water_dark():
    """A riverbed far out of focus: dim olive and brown, with no detail to pull the eye."""
    world = scene.world = bpy.data.worlds.new("Deep water")
    world.use_nodes = True
    n, l = world.node_tree.nodes, world.node_tree.links
    where, spots, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    spots.inputs["Scale"].default_value, spots.inputs["Detail"].default_value = 3, 0
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.25, (0.016, 0.022, 0.017, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.78, (0.046, 0.050, 0.033, 1)
    l.new(where.outputs["Generated"], spots.inputs["Vector"])
    l.new(spots.outputs[0], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], n["Background"].inputs["Color"])


def camera():
    cam = bpy.data.objects.new("Close", bpy.data.cameras.new("Close"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def door():
    """3a and 3b: a wary mother, hunched over her brood, cracks her flap. We creep in underneath."""
    rig, body = crab()
    hollow = chest()
    flap([(0, 0), (0.5, 0), (1.3, 14), (1.8, 4), (2.5, 6), (4.4, 57), (9, 60)], hollow)  # She cracks it, flinches, waits, then gives
    mother(rig, body, [(0, 0.25), (1.2, 0.1), (1.75, 1), (2.5, 0.9), (4.4, 0.15), (6.5, 0.3), (9, 0.2)],
           {"arm.L": (26, 0, 0), "arm.R": (14, 0, 0), "hand.L": (6, 0, 0), "hand.R": (4, 0, 0)},
           {"arm.L": (4, 0, -6), "arm.R": (6, 0, 4), "hand.L": (0, 0, 0), "hand.R": (0, 0, 0)}, [(0, 0), (2.7, 0), (4.8, 1), (9, 1)])
    riverbed()
    water_dark()
    lamp("Key", (-52, -70, 22), (0, -10, 18), 80000, 16, (1, 0.95, 0.88))
    lamp("Rim", (46, 48, 84), (0, 0, 34), 90000, 20, (0.7, 0.88, 1))
    lamp("Warm under", (26, -56, 15), (0, -10, 20), 14000, 7, (1, 0.78, 0.58))
    lamp("Peek", (-15, -46, 9), (0, -9, 23), 15000, 5, (1, 0.93, 0.84))  # The light that finds its way in under her
    cam = camera()
    for t in [0] + [2.6 + 5.4 * n / 24 for n in range(25)] + [9]:  # Low and still while she decides, then creep in
        k = min(1, max(0, (t - 2.6) / 5.4))
        k = k * k * (3 - 2 * k)
        at, to = Vector((52, -112, 10)).lerp(Vector((3.5, -34, 5)), k), Vector((-3, -12, 24)).lerp(Vector((0, -10, 19.5)), min(1, k * 1.6))
        look(cam, at, to, 42, 4)
        cam.data.dof.aperture_fstop = 0.45
        cam.keyframe_insert("location", frame=1 + t * FPS), cam.keyframe_insert("rotation_euler", frame=1 + t * FPS)
        cam.data.dof.keyframe_insert("focus_distance", frame=1 + t * FPS)
    finish(9)


{"eggs": eggs, "door": door}[SHOT]()


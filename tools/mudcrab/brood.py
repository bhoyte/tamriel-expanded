"""Close-ups of the mudcrab's brood, built from sourced freshwater crab anatomy. 1 unit = 1 cm.

Run: blender -b --factory-startup -P tools/mudcrab/brood.py -- eggs
Writes pipeline/mudcrab/brood_<shot>.blend; render it with film.py.
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, noise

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
HOLE = bpy.data.materials.new("Nothing")
HOLE.use_nodes = True
HOLE.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0
SLIME = shell("Slime", (1.0, 0.95, 0.85), 0.02, transmission=1, ior=1.2)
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
    o.data.energy, o.data.size, o.data.color = power, size, colour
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
HINGE = Vector((0, -3.4, -16.8))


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


def blush(m, colour):
    """Let the sheet's tint colour its raw places."""
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    mix, tint = n.new("ShaderNodeMix"), n.new("ShaderNodeAttribute")
    tint.attribute_name, mix.data_type = "tint", "RGBA"
    l.new(tint.outputs["Fac"], mix.inputs["Factor"])
    l.new(p.inputs["Base Color"].links[0].from_socket, mix.inputs["A"])
    mix.inputs["B"].default_value = (*colour, 1)
    l.new(mix.outputs["Result"], p.inputs["Base Color"])
    return m


PLATE = blush(shell("Chest plate", (0.56, 0.45, 0.28), 0.34, 0.3, (1, 0.6, 0.4), 0.2, coat=0.45, spots=(0.33, 0.27, 0.17), bump=0.9, grain=1.1, pits=5), (0.13, 0.07, 0.035))
OUTER = shell("Flap shell", (0.17, 0.165, 0.10), 0.36, 0.1, coat=0.45, spots=(0.36, 0.31, 0.20), bump=0.9, grain=1.0, pits=4)


def crab_on_its_back():
    """The film's crab, belly towards us and head up."""
    with bpy.data.libraries.load(str(OUT / "crab_rig.blend")) as (src, dst):
        dst.objects = ["Crab rig", "Mudcrab", "Eye L", "Eye R"]
    for o in dst.objects:
        scene.collection.objects.link(o)
    rig = dst.objects[0]
    rig.scale, rig.rotation_euler = (BIG,) * 3, (math.radians(-90), 0, 0)
    d = dst.objects[1].data
    d.materials.append(HOLE)  # The model's plain chest goes; ours replaces it
    for f in d.polygons:
        c = f.center
        if abs(c.x) < 0.095 and -0.15 < c.y < 0.28 and c.z < 0.02:
            f.material_index = len(d.materials) - 1
    for side, s in (("L", 1), ("R", -1)):  # Claws held clear of the view
        rig.pose.bones[f"arm.{side}"].rotation_euler = (0, 0, math.radians(8 * s))
    return rig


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


def chest():
    """Chest plates with their seams, the hollow that holds the flap, and the two openings."""
    seams = (5.2, 1.0, -1.9, -6.1, -10.4, -14.0)

    def half(v):  # A shield: narrow at the mouth, broad at the legs
        return 8.3 - 4.6 * max(0, (v - 0.52) / 0.48) ** 1.5 - 2.4 * max(0, (0.42 - v) / 0.42) ** 1.6

    def at(u, v):
        x, z = (u * 2 - 1) * half(v), -17.2 + 27.5 * v
        d = belly(x, z) - 1.75
        edge = max(0, abs(u * 2 - 1) - 0.80) / 0.2
        ends = max(0, abs(v * 2 - 1) - 0.90) / 0.1
        d += 2.6 * edge**2 + 2.4 * ends**2 + 0.25 * noise.noise(Vector((x * 0.35, z * 0.35, 9)))
        d += 1.15 * math.exp(-((x / 4.4) ** 4)) * min(1, max(0, (4.5 - z) / 4))  # The hollow
        for s in seams:
            c = s + 0.05 * x * x * (0.5 if s > 0 else 0.22)
            d += 0.42 * math.exp(-(((z - c) / 0.17) ** 2)) * min(1, max(0, (abs(x) - 0.9) / 1.6))
            d -= 0.16 * math.exp(-(((z - c - 0.55) / 0.42) ** 2)) * min(1, max(0, (abs(x) - 0.9) / 2))
        d += 0.26 * math.exp(-((x / 0.13) ** 2))
        q, outer = opening(x, z)
        lip = 1 / (1 + math.exp(-outer / 0.09))
        d -= 0.30 * math.exp(-(((q - 1.18) / 0.30) ** 2)) * lip  # An arched cover on the outer side
        d += 0.42 * math.exp(-((q / 1.7) ** 2)) * (1 - lip)  # A smooth slope in from the middle
        if q < 1:
            d += 2.2 * (1 - q * q) ** 0.65
        return (x, d + 0.05 * noise.fractal(Vector((x * 0.7, z * 0.7, 4)), 1, 2, 5), z)

    def tint(u, v):
        x, z = (u * 2 - 1) * half(v), -17.2 + 27.5 * v
        return 0.85 * math.exp(-((opening(x, z)[0] / 0.86) ** 6)) + 0.08 * math.exp(-((x / 3.6) ** 4))

    hairs = []
    for _ in range(46):  # A few long golden bristles lie across the hollow
        x, z = random.choice((-1, 1)) * random.uniform(3.2, 5.4), random.uniform(-9, 1)
        p, out = Vector((x, belly(x, z) - 0.9, z)), Vector((-0.8 * math.copysign(1, x), -0.35, random.gauss(0.3, 0.4))).normalized() * random.uniform(0.7, 1.7)
        hairs.append([(p, 0.016), (p + out * 0.55 + Vector((0, 0, 0.05)), 0.012), (p + out + Vector((0, 0.1, -0.05)), 0.003)])
    tubes("Hollow bristles", hairs, STALK, 1)
    return grid("Chest", 460, 700, at, [PLATE], tint)


def wide(s):
    """Half the flap's width along its length: broad in the female, for holding eggs."""
    return 7.6 * (1 - (abs(s - 0.42) / 0.60) ** 2.6) ** 0.5 if s < 1 else 0.05


def flap(share_open):
    """Her flap, built flat from the hinge, with rings, a bristled rim and four pairs of brood limbs. Returns its hinge."""
    pivot = bpy.data.objects.new("Hinge", None)
    pivot.location = HINGE
    scene.collection.objects.link(pivot)
    LONG, rings = 19.0, 6.5

    def sheet(lift):
        def at(u, s):
            s = min(s * 0.99 + 0.005, 0.995)
            x = (u * 2 - 1) * wide(s)
            q = (s * rings) % 1
            cup = 1.5 * (abs(u * 2 - 1) ** 2.2) + 2.1 * s**2
            ring = 0.26 * (q**6) - 0.12 * math.sin(math.pi * q)
            return (x, cup * -1 + ring * (1 if lift else -1) + lift + 0.06 * noise.fractal(Vector((x * 0.6, s * 11, 2 + lift)), 1, 2, 4) + 3.2, s * LONG)
        return at

    # Local space: +z runs from hinge to tip along the closed flap, -y is away from the body.
    inner = grid("Flap inside", 90, 220, lambda u, s: (lambda q: (q[0], -q[1], q[2]))(sheet(0)(u, s)), [SKIN])
    outer = grid("Flap outside", 90, 220, lambda u, s: (lambda q: (q[0] * 1.012, -q[1] - 0.45 * (1 - abs(u * 2 - 1) ** 6), q[2]))(sheet(0)(u, s)), [OUTER])
    side = lambda u, s: Vector((lambda q: (q[0], -q[1], q[2]))(sheet(0)(u, s)))
    hairs = []
    for k in range(520):
        s, u = random.uniform(0.06, 0.985), random.choice((0, 1))
        p = side(u, s)
        out = Vector((u * 2 - 1, random.uniform(0.1, 0.9), random.gauss(0.25, 0.3))).normalized()
        long = random.uniform(0.6, 1.5)
        hairs.append([(p, 0.028), (p + out * long * 0.5, 0.02), (p + out * long + Vector((0, 0.15, -0.1)), 0.004)])
    fringe = tubes("Rim bristles", hairs, STALK, 1)
    limbs, bristles, anchor = [], [], []
    for k in range(4):
        s = 0.20 + 0.165 * k
        for x in (-1, 1):
            base = side(0.5 + 0.27 * x, s)
            rod = bend([base, base + Vector((0.9 * x, 1.5, 0.5)), base + Vector((0.2 * x, 3.6, 1.0)), base + Vector((-1.4 * x, 5.2, 1.6))], [0.55, 0.42, 0.30, 0.10], 8)
            blade = bend([base + Vector((0.2 * x, 0.6, 0)), base + Vector((2.0 * x, 1.7, 0.6)), base + Vector((2.6 * x, 3.4, 1.7)), base + Vector((1.5 * x, 4.9, 2.9))], [0.45, 0.40, 0.30, 0.06], 8)
            limbs += [rod, blade]
            for q, r in blade[4:]:  # Feathery edge
                for _ in range(5):
                    d = Vector((x * random.uniform(0.3, 1), random.gauss(0.2, 0.4), random.gauss(0, 0.6))).normalized() * random.uniform(0.6, 1.3)
                    bristles.append([(q, 0.022), (q + d, 0.004)])
            for _ in range(34):
                q, r = random.choice(rod[3:])
                d = Vector((random.gauss(0, 0.8), random.gauss(0.15, 0.5), random.gauss(0, 0.8))).normalized() * random.uniform(1.5, 3.4)
                line = bend([q, q + d * 0.5 + Vector((0, 0.2, 0)), q + d], [0.045, 0.035, 0.01], 4)
                bristles.append(line)
                anchor += [w for w, _ in line[2:]]
    parts = [inner, outer, fringe, tubes("Brood limbs", limbs, LIMB, 6), tubes("Bristles", bristles, STALK, 1)]
    kinds = egg_kinds()
    spots, stalks = [], []
    for _ in range(16000):
        p = random.choice(anchor) + Vector([random.gauss(0, 0.6) for _ in range(3)])
        s = p.z / LONG
        if not 0.10 < s < 0.93 or abs(p.x) > wide(s) - 0.9 or p.y < side(min(max(p.x / wide(s) / 2 + 0.5, 0), 1), s).y + 0.9:
            continue
        if all((p - q).length > 1.60 for q in spots):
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


def water_dark(colour=(0.012, 0.022, 0.022)):
    world = scene.world = bpy.data.worlds.new("Deep water")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (*colour, 1)


def camera():
    cam = bpy.data.objects.new("Close", bpy.data.cameras.new("Close"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def door():
    """3a and 3b: the flap swings down with the eggs, and the two openings show in the chest behind."""
    crab_on_its_back()
    chest()
    flap([(0, 14), (1.2, 14), (4.6, 112), (12, 118)])
    water_dark()
    lamp("Key", (-28, -52, 40), (0, -4, -6), 52000, 16, (1, 0.96, 0.9))
    lamp("Rim", (34, 6, 30), (0, -6, -8), 34000, 12, (0.7, 0.88, 1))
    lamp("Warm under", (10, -38, -44), (0, -8, -16), 16000, 14, (1, 0.72, 0.5))
    cam = camera()
    look(cam, (9, -62, 20), (0, -7, -8.5), 52, 4)
    cam.data.dof.aperture_fstop = 0.35
    for t in (0, 5.2, 10.5, 12):  # Watch the flap open, then close in on the openings
        k = min(1, max(0, (t - 5.2) / 5.3))
        at, to = Vector((9, -62, 20)).lerp(Vector((2.6, -24, 1.5)), k), Vector((0, -7, -8.5)).lerp(Vector((0, -5.5, -2.9)), k)
        look(cam, at, to, 52, 4)
        cam.data.dof.aperture_fstop = 0.35
        cam.keyframe_insert("location", frame=1 + t * FPS), cam.keyframe_insert("rotation_euler", frame=1 + t * FPS)
        cam.data.dof.keyframe_insert("focus_distance", frame=1 + t * FPS)
    finish(12)


{"eggs": eggs, "door": door}[SHOT]()


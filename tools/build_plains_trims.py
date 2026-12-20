"""Run in Blender background with factory settings. Coordinates in metres, Z up."""

import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from math import cos, sin, pi, tau

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "pipeline/urban/ue5-plains-pla/trims"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
palette = {}


def material(name, color, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    shader = m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = m.diffuse_color
    shader.inputs["Roughness"].default_value = 0.48 if metal else 0.72
    shader.inputs["Metallic"].default_value = metal
    palette[name] = m
    return name


oak = material("SilverOak", (0.235, 0.138, 0.071))
dark = material("Heartwood", (0.092, 0.046, 0.026))
stone = material("TundraGranite", (0.31, 0.32, 0.295))
slate = material("CutStone", (0.18, 0.198, 0.19))
iron = material("ForgedIron", (0.066, 0.078, 0.087), 0.68)
gold = material("AgedBronze", (0.59, 0.315, 0.077), 0.56)
tile = material("GoldShingle", (0.56, 0.337, 0.098))
blue = material("Woad", (0.034, 0.114, 0.188))


# Closed profiles, independent joinery and concentric masonry courses.
def loft(mat, a, b):
    n, k = len(a), len(verts)
    verts.extend(a + b)
    faces.extend([list(range(k, k + n)), list(range(k + n, k + 2 * n))])
    for i in range(n):
        j = (i + 1) % n
        faces.append((k + i, k + j, k + j + n, k + i + n))
    slots.extend([mat] * (n + 2))


def panel(mat, outline, y, depth):
    loft(
        mat, *[[(x, v, z) for x, z in outline] for v in (y - depth / 2, y + depth / 2)]
    )


def box(mat, x, y, z, w, d, h):
    panel(
        mat,
        [
            (x + i * w / 2, z + j * h / 2)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ],
        y,
        d,
    )


def rod(mat, a, b, r, n=24, end=None):
    a, b = Vector(a), Vector(b)
    q = (b - a).to_track_quat("Z", "Y")
    loft(
        mat,
        *[
            [
                tuple(
                    p
                    + q
                    @ Vector((radius * cos(tau * i / n), radius * sin(tau * i / n), 0))
                )
                for i in range(n)
            ]
            for p, radius in ((a, r), (b, r if end is None else end))
        ],
    )


def beam(mat, a, b, y, width, depth):
    p, q = Vector(a), Vector(b)
    d = (q - p).normalized()
    v = Vector((-d.y, d.x)) * width / 2
    panel(mat, [p - v, p + v, q + v, q - v], y, depth)


def pin(x, y, z, r, mat=gold):
    rod(mat, (x, y - r * 0.4, z), (x, y + r * 0.4, z), r, 16)


def segments(mat, count, ri, ro, z, h, phase=0, wheel=False):
    for i in range(count):
        t = tau * (i + phase) / count
        u = t + tau / count
        gap = 0.004 / ro
        section = [
            (r * cos(a), r * sin(a))
            for a, r in ((t + gap, ri), (t + gap, ro), (u - gap, ro), (u - gap, ri))
        ]
        if wheel:
            panel(mat, section, z, h)
        else:
            loft(mat, *[[(x, y, v) for x, y in section] for v in (z, z + h)])


def dragon():
    panel(
        oak,
        [
            (-0.71, 0),
            (-0.19, 0),
            (-0.13, 0.42),
            (0.08, 0.84),
            (0.39, 0.97),
            (0.66, 0.91),
            (0.78, 1.05),
            (0.49, 1.08),
            (0.21, 1.19),
            (0.57, 1.17),
            (0.75, 1.11),
            (0.8, 1.35),
            (0.64, 1.48),
            (0.5, 1.39),
            (0.13, 1.6),
            (-0.33, 1.51),
            (-0.8, 1.8),
            (-0.56, 1.38),
            (-0.78, 1.44),
            (-0.55, 1.14),
            (-0.73, 1.13),
            (-0.52, 0.81),
            (-0.68, 0.84),
            (-0.48, 0.5),
        ],
        0,
        0.25,
    )
    box(iron, -0.45, 0, 0.105, 0.59, 0.4, 0.21)
    for s in (-1, 1):
        y = s * 0.142
        panel(
            dark,
            [
                (-0.44, 1.34),
                (-0.72, 1.74),
                (-0.22, 1.48),
                (0.15, 1.53),
                (0.44, 1.34),
                (0.14, 1.36),
                (-0.18, 1.23),
                (-0.34, 0.91),
            ],
            y,
            0.055,
        )
        panel(
            tile,
            [(-0.52, 1.59), (-0.18, 1.46), (0.08, 1.47), (-0.17, 1.34)],
            s * 0.173,
            0.02,
        )
        pin(0.07, y, 1.344, 0.09)
        pin(0.07, s * 0.182, 1.344, 0.039, iron)
        pin(0.65, y, 1.33, 0.048, iron)
        for i in range(7):
            x, z = -0.44 + 0.009 * i * i, 0.27 + 0.138 * i
            panel(
                dark if i % 2 else gold,
                [(x - 0.109, z + 0.12), (x, z), (x + 0.107, z + 0.12), (x, z + 0.058)],
                y,
                0.04,
            )
        for x in (-0.62, -0.28):
            pin(x, s * 0.192, 0.112, 0.039)
    for x, z in ((0.42, 1.17), (0.62, 1.15)):
        rod(gold, (x, 0, z + 0.04), (x, 0, z - 0.087), 0.045, 12, 0.009)


def dormers():
    box(dark, 0, 0, 0.11, 10, 2.8, 0.22)
    for x in (-3.75, -1.25, 1.25, 3.75):
        panel(
            oak,
            [
                (x - 1.05, 0.2),
                (x + 1.05, 0.2),
                (x + 1.05, 0.95),
                (x, 2.42),
                (x - 1.05, 0.95),
            ],
            0,
            2.42,
        )
        box(iron, x, -1.22, 0.86, 1.3, 0.06, 1.2)
        for i in range(-3, 4):
            box(oak, x + i * 0.213, -1.27, 0.87, 0.042, 0.08, 1.18)
        for z in (0.28, 0.86, 1.46):
            box(dark, x, -1.28, z, 1.53, 0.14, 0.091)
        for s in (-1, 1):
            box(dark, x + s * 0.78, -1.245, 0.75, 0.146, 0.16, 1.18)
            beam(dark, (x + s * 1.17, 0.84), (x, 2.5), 0, 0.16, 2.73)
            beam(oak, (x + s * 1.17, 0.85), (x, 2.51), -1.376, 0.09, 0.044)
            for j in range(8):
                for k in range(10):
                    p = 1 - j / 8
                    beam(
                        tile if (j + k) % 5 else gold,
                        (x + s * 1.17 * p, 0.936 + 1.66 * (1 - p)),
                        (x + s * 1.17 * (p - 0.124), 0.936 + 1.66 * (1.124 - p)),
                        (k - 4.5) * 0.262,
                        0.065,
                        0.256,
                    )
        pin(x, -1.284, 1.88, 0.16)
        pin(x, -1.35, 1.88, 0.078, iron)


def well():
    for i, r in enumerate((4.2, 3.82)):
        rod(slate, (0, 0, 0.18 * i), (0, 0, 0.18 * (i + 1)), r, 8)
        segments(stone, 8, r - 0.34, r, 0.18 * i + 0.01, 0.175)
    segments(iron, 48, 2.33, 2.58, 0.36, 0.033)
    for i in range(96):
        a = i * tau / 96
        rod(
            gold,
            (2.34 * cos(a), 2.34 * sin(a), 0.395),
            (2.57 * cos(a), 2.57 * sin(a), 0.395),
            0.014,
            8,
        )
    for i in range(4):
        segments(
            (slate, stone, stone, slate)[i],
            20,
            1.28,
            1.85 if i in (0, 3) else 1.73,
            0.36 + i * 0.235,
            0.233,
            (i % 2) / 2,
        )
    for i in range(4):
        a = i * pi / 2

        def p(r, z):
            return (r * cos(a), r * sin(a), z)

        rod(iron, p(1.65, 1), p(1.8, 1), 0.211)
        rod(gold, p(1.74, 1), p(2.13, 1), 0.107)
        rod(gold, p(2.09, 1.04), p(2.2, 0.82), 0.117, 24, 0.077)
    for s in (-1, 1):
        box(oak, s * 1.7, 0, 1.92, 0.24, 0.26, 1.4)
        beam(dark, (s * 1.7, 2.04), (s * 1.08, 2.64), 0, 0.143, 0.21)
        for z in (1.47, 2.47):
            box(iron, s * 1.7, 0, z, 0.27, 0.29, 0.11)
    box(oak, 0, 0, 2.67, 4.14, 0.31, 0.26)
    for i in range(-18, 19):
        box(gold, i * 0.1, -0.162, 2.66, 0.018, 0.02, 0.16 if i % 5 == 0 else 0.074)


def flume():
    for s in (-1, 1):
        for i in range(16):
            x, h = -6 + i * 0.8, 0.15 + i * 0.06
            box(slate, x, s * 1.46, h / 2, 0.799, 1.08, h)
            for y in (1, 1.92):
                box(stone, x, s * y, h + 0.15, 0.798, 0.16, 0.3)
                box(slate, x, s * y, h + 0.267, 0.79, 0.171, 0.055)
            box(stone, x - 0.36, s * 1.46, h + 0.021, 0.07, 0.765, 0.042)
        for x in (-6.2, 6.2):
            box(iron, x, s * 1.46, 0.115, 0.144, 0.99, 0.061)


def wheel():
    for s in (-1, 1):
        y = s * 0.412
        for m, r1, r2 in ((oak, 1.82, 2.18), (iron, 2.12, 2.175), (iron, 1.82, 1.877)):
            segments(m, 32, r1, r2, y, 0.13 if m == oak else 0.16, 0.5, True)
        for i in range(12):
            a = i * tau / 12
            beam(
                oak,
                (0.15 * cos(a), 0.15 * sin(a)),
                (1.94 * cos(a), 1.94 * sin(a)),
                y,
                0.15,
                0.126,
            )
            pin(1.93 * cos(a), y + s * 0.068, 1.93 * sin(a), 0.057)
        pin(0, y, 0, 0.38, dark)
        pin(0, s * 0.492, 0, 0.255, iron)
    for i in range(32):
        a = i * tau / 32
        beam(
            oak,
            (1.84 * cos(a - 0.104), 1.84 * sin(a - 0.104)),
            (2.243 * cos(a), 2.243 * sin(a)),
            0,
            0.067,
            0.838,
        )
        beam(
            dark,
            (1.828 * cos(a), 1.828 * sin(a)),
            (1.828 * cos(a + tau / 32), 1.828 * sin(a + tau / 32)),
            0,
            0.061,
            0.81,
        )
    rod(iron, (0, -0.6, 0), (0, 0.6, 0), 0.157, 32)


def basin():
    box(slate, 0, 0, 0.084, 7.5, 3.2, 0.168)
    for x in (-3.38, 0, 3.38):
        box(slate, x, 0, 0.61, 0.32, 2.9, 0.902)
        box(stone, x, 0, 1.061, 0.44, 2.99, 0.078)
    for s in (-1, 1):
        for i in range(10):
            x = (i - 4.5) * 0.644
            box(stone, x, s * 1.32, 0.532, 0.635, 0.25, 0.73)
            box(slate, x, s * 1.32, 0.94, 0.635, 0.36, 0.094)
        for j in range(2):
            box(
                slate,
                s * 1.75,
                -0.92 + j * 0.245,
                0.25 - 0.055 * j,
                2.91,
                0.26,
                0.26 - 0.11 * j,
            )
        box(slate, s * 1.75, 0, 0.243, 0.76, 1.81, 0.166)
        for j in range(28):
            box(stone, s * 1.75, (j - 13.5) * 0.064, 0.339, 0.72, 0.038, 0.055)
        rod(iron, (s * 2.8, 0.72, 0.16), (s * 2.8, 0.72, 0.184), 0.14)
        for k in range(-3, 4):
            box(gold, s * 2.8 + 0.032 * k, 0.72, 0.19, 0.013, 0.17, 0.014)


def sign(emblem="Horse"):
    box(iron, -0.668, 0, 0.6, 0.064, 0.2, 1.2)
    box(iron, 0, 0, 1.065, 1.4, 0.07, 0.061)
    beam(iron, (-0.65, 0.51), (-0.06, 1.055), 0, 0.042, 0.05)
    for x in (-0.174, 0.48):
        for i in range(5):
            rod(iron, (x, 0, 0.797 + i * 0.051), (x, 0, 0.851 + i * 0.051), 0.018, 12)
            pin(x, 0, 0.816 + i * 0.051, 0.025)
    for x, z, r in ((-0.18, 0.87, 0.182), (0.53, 1.126, 0.064)):
        for i in range(40):
            a, b = tau * i / 40, tau * (i + 1) / 40
            beam(
                iron,
                (x + r * cos(a), z + r * sin(a)),
                (x + r * cos(b), z + r * sin(b)),
                0,
                0.026,
                0.036,
            )
    outline = [(-0.315, 0.82), (0.61, 0.82), (0.61, 0.24), (0.15, 0), (-0.315, 0.24)]
    panel(gold, outline, 0, 0.072)
    panel(
        blue,
        [(0.15 + (x - 0.15) * 0.93, 0.427 + (z - 0.427) * 0.92) for x, z in outline],
        0,
        0.085,
    )
    pin(0.645, 0, 1.066, 0.052)
    for s in (-1, 1):
        y = s * 0.048
        if emblem == "Horse":
            panel(
                tile,
                [
                    (-0.108, 0.248),
                    (0.04, 0.444),
                    (-0.125, 0.414),
                    (-0.183, 0.494),
                    (0.018, 0.627),
                    (0.009, 0.746),
                    (0.114, 0.68),
                    (0.216, 0.722),
                    (0.38, 0.59),
                    (0.473, 0.243),
                    (0.268, 0.348),
                    (0.34, 0.204),
                    (0.15, 0.142),
                ],
                y,
                0.02,
            )
            pin(0.074, s * 0.061, 0.573, 0.026, iron)
        elif emblem == "Anvil":
            panel(
                tile,
                [
                    (-0.23, 0.6),
                    (0.49, 0.6),
                    (0.49, 0.48),
                    (0.35, 0.47),
                    (0.24, 0.37),
                    (0.41, 0.24),
                    (-0.067, 0.24),
                    (0.07, 0.36),
                    (0.02, 0.46),
                    (-0.11, 0.48),
                ],
                y,
                0.02,
            )
        elif emblem == "Boot":
            panel(
                tile,
                [
                    (-0.15, 0.26),
                    (0.37, 0.26),
                    (0.36, 0.69),
                    (0.057, 0.69),
                    (0.08, 0.409),
                    (-0.16, 0.35),
                ],
                y,
                0.02,
            )
            box(gold, 0.205, y, 0.63, 0.373, 0.03, 0.06)
        elif emblem == "Shears":
            for i in (-1, 1):
                beam(
                    tile,
                    (0.15 + 0.12 * i, 0.3),
                    (0.15 - 0.22 * i, 0.69),
                    y,
                    0.054,
                    0.021,
                )
                pin(0.15 + 0.12 * i, y, 0.288, 0.088, tile)
                pin(0.15 + 0.12 * i, s * 0.085, 0.288, 0.045, blue)
            pin(0.15, s * 0.062, 0.44, 0.028, iron)
        elif emblem == "Stag":
            panel(
                tile,
                [(0.15, 0.138), (-0.025, 0.455), (0.15, 0.54), (0.325, 0.455)],
                y,
                0.02,
            )
            for i in (-1, 1):
                beam(tile, (0.15, 0.41), (0.15 + 0.34 * i, 0.65), y, 0.052, 0.022)
                for j in (1, 2, 3):
                    beam(
                        tile,
                        (0.15 + 0.1 * i * j, 0.41 + 0.07 * j),
                        (0.15 + 0.09 * i * j, 0.56 + 0.06 * j),
                        y,
                        0.036,
                        0.021,
                    )
                pin(0.15 + 0.076 * i, s * 0.059, 0.393, 0.022, iron)
        for x in (-0.253, 0.543):
            pin(x, s * 0.048, 0.756, 0.022)


def make_mesh(name, dims, axle=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    materials = sorted(set(slots))
    for key in materials:
        mesh.materials.append(palette[key])
    for f, key in zip(mesh.polygons, slots):
        f.material_index = materials.index(key)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    # Restrict bevels to the hard edges, leave turned cylinders smooth.
    edges = [e for e in bm.edges if e.calc_face_angle(0) > 0.52]
    bmesh.ops.bevel(
        bm,
        geom=edges,
        offset=min(dims) * 0.009,
        segments=5,
        affect="EDGES",
        clamp_overlap=True,
        profile=0.57,
    )
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.context.view_layer.update()
    lo, hi = Vector(obj.bound_box[0]), Vector(obj.bound_box[6])
    origin = (lo + hi) * 0.5
    if not axle:
        origin.z = lo.z
    for v in mesh.vertices:
        v.co = Vector(
            [(v.co[i] - origin[i]) * dims[i] / (hi[i] - lo[i]) for i in range(3)]
        )
    mesh.update()
    # Planar stone/timber mapping in metres, with tiling across UV seams.
    uv = mesh.uv_layers.new(name="Metres")
    for f in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(f.normal[i]))
        for i in f.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            uv.data[i].uv = (p[(axis + 1) % 3], p[(axis + 2) % 3])
    return obj


def export(obj, dims):
    path = OUT / (obj.name + ".fbx")
    bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        axis_forward="-Y",
        axis_up="Z",
        mesh_smooth_type="FACE",
        bake_anim=False,
        use_custom_props=True,
    )
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    (check,) = bpy.context.selected_objects
    bpy.context.view_layer.update()
    assert max(abs(a - b) for a, b in zip(dims, check.dimensions)) < 0.001
    assert len(check.data.polygons) == len(obj.data.polygons)
    assert len(check.data.uv_layers) and len(check.data.materials) == len(
        obj.data.materials
    )
    assert (
        max(
            (check.matrix_world @ Vector(p) - Vector(q)).length
            for p, q in zip(check.bound_box, obj.bound_box)
        )
        < 0.001
    )
    bpy.data.objects.remove(check, do_unlink=True)
    return dict(
        id=obj.name,
        dimensions_m=dims,
        triangles=len(obj.data.polygons),
        materials=[m.name for m in obj.data.materials],
        pivot=obj["pivot"],
    )


def studio():
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 10
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 900, 640
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("Slate")
    scene.world.color = (0.21, 0.247, 0.305)
    bpy.ops.object.camera_add()
    scene.camera = cam = bpy.context.object
    cam.data.type = "ORTHO"
    for direction, power, hue in (
        ((4, -6, 8), 3.6, (1, 0.86, 0.69)),
        ((-3, 4, 4), 2.6, (0.84, 0.92, 1)),
    ):
        bpy.ops.object.light_add(type="SUN", location=direction)
        light = bpy.context.object
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = power
        light.data.color = hue
        light.data.angle = 0.25
    bpy.ops.mesh.primitive_plane_add(size=180)
    floor = bpy.context.object
    floor.data.materials.append(palette[material("Ground", (0.04, 0.056, 0.071))])
    for obj in objects:
        for other in objects:
            other.hide_render = other != obj
        center = obj.location + sum(map(Vector, obj.bound_box), Vector()) / 8
        floor.location.z = center.z - obj.dimensions.z / 2 - 0.003
        view = Vector((0.62, -1, 0.74) if obj.dimensions.x > 5 else (0.42, -1, 0.28))
        cam.location = center + view * 22
        rot = (-view).to_track_quat("-Z", "Y")
        cam.rotation_euler = rot.to_euler()
        corners = [
            rot.inverted() @ (Vector(v) + obj.location - center) for v in obj.bound_box
        ]
        cam.data.ortho_scale = 2.16 * max(
            max(abs(p.x), abs(p.y) * 900 / 640) for p in corners
        )
        scene.render.filepath = str(OUT / (obj.name + ".png"))
        bpy.ops.render.render(write_still=True)


DESIGNS = {
    "DragonProwFinial": (dragon, (1.6, 0.4, 1.8)),
    "4DormerCap": (dormers, (10, 2.8, 2.6)),
    "ConduitWellCurb": (well, (8.4, 8.4, 2.8)),
    "WaterStairFlume": (flume, (12.8, 4, 1.4)),
    "OvershotWheel": (wheel, (4.5, 1.2, 4.5)),
    "LavoirBasin": (basin, (7.5, 3.2, 1.1)),
    "SignBracket_Kit": (sign, (1.4, 0.2, 1.2)),
}
objects, report = [], []
spec = json.loads((ROOT / "state/asset_dictionary.json").read_text(encoding="utf8"))
for entry in spec["custom_nordic_trims"]:
    name = entry["id"]
    build, dims = DESIGNS[name.removeprefix("TRIM_WR_")]
    verts, faces, slots = [], [], []
    build()
    obj = make_mesh(name, dims, build == wheel)
    obj["pivot"] = "axle Y" if build == wheel else "base centre"
    report.append(export(obj, dims))
    obj.location.x = len(objects) * 15
    if build == wheel:
        obj.location.z = dims[2] * 0.5
    objects.append(obj)
assert len(objects) == len(DESIGNS)
dims = DESIGNS["SignBracket_Kit"][1]
for emblem in ("Stag", "Anvil", "Boot", "Shears"):
    verts, faces, slots = [], [], []
    sign(emblem)
    obj = make_mesh("TRIM_WR_SignBracket_" + emblem, dims)
    obj["pivot"] = "base centre"
    report.append(export(obj, dims))
    obj.location.x = len(objects) * 15
    objects.append(obj)
(OUT / "checks.json").write_text(json.dumps(report, indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Plains_Trims.blend"))
if "--preview" in sys.argv:
    studio()


# Export at native sample resolution with explicit diagonals. FBX Y reflects into UE Y.
if (OUT.parent / "ground.npy").exists():
    import numpy as np

    z = np.load(OUT.parent / "ground.npy")
    ny, nx = z.shape
    pts = [(i * 1.2, j * 1.2, float(z[j, i])) for j in range(ny) for i in range(nx)]
    tris = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            tris.extend([(a, a + 1, a + nx), (a + nx + 1, a + nx, a + 1)])
    bpy.ops.object.select_all(action="DESELECT")
    mesh = bpy.data.meshes.new("SM_WR_PlainsGround")
    mesh.from_pydata(pts, [], tris)
    mesh.materials.append(palette[stone])
    mesh.polygons.foreach_set("use_smooth", np.ones(len(tris), dtype=bool))
    patch = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(patch)
    patch.select_set(True)
    bpy.context.view_layer.objects.active = patch
    bpy.ops.export_scene.fbx(
        filepath=str(OUT.parent / "SM_WR_PlainsGround.fbx"),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        axis_forward="-Y",
        axis_up="Z",
        bake_anim=False,
        mesh_smooth_type="FACE",
    )

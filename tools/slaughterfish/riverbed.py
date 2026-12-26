"""The real riverbed for the Slaughterfish film: gravel and silt, river stones, two kinds of water weed, rippling light and wispy blood.

graybox.py calls this when SET=real. Same staging, same places for the big stones and the weed beds, so every camera still works. All made
here from noise and simple shapes: nothing downloaded, nothing from the game. Centimetres.
The weeds are tape-grass (long straps) and a leafy pondweed, both plants of slow, cold, clear rivers.
"""

import math
import random

import bpy
import numpy as np
from mathutils import Vector, noise

A = np.array
LIGHT = {}  # The handles draw() moves: the ripples' clock and how fast red fades with distance


def add(n, *kinds):
    return [n.new(f"ShaderNode{k}") for k in kinds]


# ---- Light through moving water: brighter lines on whatever faces up, and red lost first with distance
def underwater():
    g = bpy.data.node_groups.new("Underwater", "ShaderNodeTree")
    g.interface.new_socket("Light", in_out="OUTPUT", socket_type="NodeSocketColor")
    n, l = g.nodes, g.links
    geo, split, lean, flat, warp, move, up, side, level, tint, view = add(n, "NewGeometry", "SeparateXYZ", "VectorMath", "VectorMath", "TexNoise", "VectorMath", "SeparateXYZ", "MapRange", "Mix", "Mix", "CameraData")
    out = n.new("NodeGroupOutput")
    l.new(geo.outputs["Position"], split.inputs[0])
    lean.operation, lean.inputs[1].default_value = "MULTIPLY", (0.29, 0.25, 0)  # The pattern slides down the sunbeams, so it falls true on tall things
    three = n.new("ShaderNodeCombineXYZ")
    l.new(split.outputs["Z"], three.inputs[0]), l.new(split.outputs["Z"], three.inputs[1])
    l.new(three.outputs[0], lean.inputs[0])
    flat.operation = "ADD"
    l.new(geo.outputs["Position"], flat.inputs[0]), l.new(lean.outputs[0], flat.inputs[1])
    warp.noise_dimensions = "4D"
    warp.inputs["Scale"].default_value, warp.inputs["Detail"].default_value = 0.034, 2
    l.new(flat.outputs[0], warp.inputs["Vector"])
    move.operation, move.inputs[1].default_value = "MULTIPLY_ADD", (44, 44, 0)
    l.new(warp.outputs["Color"], move.inputs[0]), l.new(flat.outputs[0], move.inputs[2])
    total = None
    for scale, low, high, gain in ((0.032, 0.40, 0.88, 2.3), (0.071, 0.42, 0.95, 1.1)):
        cell, line, sharp = n.new("ShaderNodeTexVoronoi"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeMath")
        cell.voronoi_dimensions, cell.feature = "2D", "SMOOTH_F1"
        cell.inputs["Scale"].default_value, cell.inputs["Smoothness"].default_value = scale, 0.35
        l.new(move.outputs[0], cell.inputs["Vector"]), l.new(cell.outputs["Distance"], line.inputs["Value"])
        line.inputs["From Min"].default_value, line.inputs["From Max"].default_value = low, high
        sharp.operation, sharp.inputs[1].default_value = "POWER", 1.7
        l.new(line.outputs["Result"], sharp.inputs[0])
        both = n.new("ShaderNodeMath")
        both.operation, both.inputs[1].default_value = "MULTIPLY_ADD", gain
        l.new(sharp.outputs[0], both.inputs[0])
        both.inputs[2].default_value = 0.62
        if total:
            l.new(total.outputs[0], both.inputs[2])
        total = both
    l.new(geo.outputs["Normal"], up.inputs[0]), l.new(up.outputs["Z"], side.inputs["Value"])
    side.inputs["From Min"].default_value, side.inputs["From Max"].default_value = -0.1, 0.6
    level.data_type = "FLOAT"
    level.inputs["A"].default_value = 0.8
    l.new(side.outputs["Result"], level.inputs["Factor"]), l.new(total.outputs[0], level.inputs["B"])
    fade = n.new("ShaderNodeCombineColor")
    LIGHT["fade"] = []
    for k, base in enumerate((0.9962, 0.9992, 0.9986)):
        power = n.new("ShaderNodeMath")
        power.operation, power.inputs[0].default_value = "POWER", base
        l.new(view.outputs["View Distance"], power.inputs[1]), l.new(power.outputs[0], fade.inputs[k])
        LIGHT["fade"].append(power.inputs[0])
    tint.data_type, tint.blend_type, tint.inputs["Factor"].default_value = "RGBA", "MULTIPLY", 1
    l.new(level.outputs["Result"], tint.inputs["A"]), l.new(fade.outputs[0], tint.inputs["B"]), l.new(tint.outputs["Result"], out.inputs[0])
    LIGHT["clock"] = warp.inputs["W"]
    LIGHT["group"] = g


def soak(m):
    """Put a painted material into that light. It multiplies the colour, so shadows stay dark under the ripples."""
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n.get("Principled BSDF")
    if not p or m.get("soaked"):
        return
    m["soaked"] = 1
    glow = p.inputs["Emission Strength"]
    if glow.is_linked:
        l.remove(glow.links[0])
        glow.default_value = 0
    w, mul = n.new("ShaderNodeGroup"), n.new("ShaderNodeMix")
    w.node_tree = LIGHT["group"]
    mul.data_type, mul.blend_type, mul.inputs["Factor"].default_value = "RGBA", "MULTIPLY", 1
    base = p.inputs["Base Color"]
    if base.is_linked:
        l.new(base.links[0].from_socket, mul.inputs["A"])
    else:
        mul.inputs["A"].default_value = base.default_value
    l.new(w.outputs[0], mul.inputs["B"]), l.new(mul.outputs["Result"], base)


# ---- Paints
def ramp(n, *stops):
    r = n.new("ShaderNodeValToRGB")
    while len(r.color_ramp.elements) < len(stops):
        r.color_ramp.elements.new(0.5)
    for e, (at, c) in zip(r.color_ramp.elements, stops):
        e.position, e.color = at, (*c, 1)
    return r


def blend(n, l, a, b, k, how="MIX"):
    m = n.new("ShaderNodeMix")
    m.data_type, m.blend_type = "RGBA", how
    for v, s in ((a, "A"), (b, "B"), (k, "Factor")):
        if isinstance(v, bpy.types.NodeSocket):
            l.new(v, m.inputs[s])
        else:
            m.inputs[s].default_value = (*v, 1) if s != "Factor" else v
    return m.outputs["Result"]


def spots(n, l, where, scale, detail=6, rough=0.6, twist=0.0):
    t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Roughness"].default_value, t.inputs["Distortion"].default_value = scale, detail, rough, twist
    l.new(where, t.inputs["Vector"])
    return t.outputs["Fac"]


def span(n, l, v, a, b, c=0.0, d=1.0):
    m = n.new("ShaderNodeMapRange")
    m.interpolation_type = "SMOOTHSTEP"
    for k, q in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
        m.inputs[k].default_value = q
    l.new(v, m.inputs["Value"])
    return m.outputs["Result"]


PEBBLES = ((0.0, (0.060, 0.050, 0.038)), (0.22, (0.115, 0.095, 0.068)), (0.42, (0.095, 0.098, 0.094)), (0.62, (0.165, 0.135, 0.095)), (0.80, (0.135, 0.085, 0.058)), (0.93, (0.150, 0.150, 0.140)), (1.0, (0.330, 0.310, 0.265)))


def bed_paint(paint, name, dim=1.0):
    """Gravel packed in silt: two sizes of pebble, each its own colour, sinking under drifts of fine brown mud."""
    m = paint(name, (0.1, 0.09, 0.06), 0.85)
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    at = n.new("ShaderNodeNewGeometry").outputs["Position"]
    wob = n.new("ShaderNodeVectorMath")
    wob.operation, wob.inputs[1].default_value = "MULTIPLY_ADD", (2.2, 2.2, 2.2)
    t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value = 0.5
    l.new(at, t.inputs["Vector"]), l.new(t.outputs["Color"], wob.inputs[0]), l.new(at, wob.inputs[2])
    colour, high = None, None
    for size, shade in ((0.42, 1.0), (0.95, 0.85)):
        cell, one = n.new("ShaderNodeTexVoronoi"), n.new("ShaderNodeSeparateColor")
        cell.voronoi_dimensions = "2D"
        cell.inputs["Scale"].default_value, cell.inputs["Randomness"].default_value = size, 0.85
        l.new(wob.outputs[0], cell.inputs["Vector"])
        l.new(cell.outputs["Color"], one.inputs[0])
        r = ramp(n, *[(a, tuple(c * shade * dim for c in col)) for a, col in PEBBLES])
        l.new(one.outputs[0], r.inputs["Fac"])
        dome = span(n, l, cell.outputs["Distance"], 0.16, 0.60, 1.0, 0.0)  # Round, and sunk in silt between
        c = blend(n, l, (0.050 * dim, 0.042 * dim, 0.030 * dim), r.outputs["Color"], span(n, l, cell.outputs["Distance"], 0.36, 0.52, 1.0, 0.0))
        if colour is None:
            colour, high = c, dome
        else:
            pick = span(n, l, spots(n, l, at, 0.09, 3), 0.44, 0.56)
            colour = blend(n, l, colour, c, pick)
            h = n.new("ShaderNodeMix")
            l.new(pick, h.inputs["Factor"]), l.new(high, h.inputs["A"]), l.new(dome, h.inputs["B"])
            high = h.outputs["Result"]
    silt = span(n, l, spots(n, l, at, 0.022, 5, 0.62, 0.5), 0.43, 0.60)
    fine = spots(n, l, at, 0.9, 8, 0.7)
    mud = ramp(n, (0.3, (0.060 * dim, 0.050 * dim, 0.034 * dim)), (0.7, (0.135 * dim, 0.115 * dim, 0.080 * dim)))
    l.new(fine, mud.inputs["Fac"])
    colour = blend(n, l, colour, mud.outputs["Color"], silt)
    moss = span(n, l, spots(n, l, at, 0.05, 6, 0.7, 1.0), 0.56, 0.72, 0, 0.6)
    colour = blend(n, l, colour, (0.040 * dim, 0.055 * dim, 0.018 * dim), moss)
    l.new(colour, p.inputs["Base Color"])
    lift = n.new("ShaderNodeMix")
    l.new(silt, lift.inputs["Factor"]), l.new(high, lift.inputs["A"]), l.new(fine, lift.inputs["B"])
    b = n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.8, 0.7
    l.new(lift.outputs["Result"], b.inputs["Height"]), l.new(b.outputs[0], p.inputs["Normal"])
    return m


def stone_paint(paint, name, dim=1.0):
    """Each stone its own colour, speckled, with a brown-green film and settled silt on top."""
    m = paint(name, (0.1, 0.1, 0.1), 0.7)
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    own, geo, up = add(n, "ObjectInfo", "NewGeometry", "SeparateXYZ")
    r = ramp(n, *[(a, tuple(c * dim * 0.95 for c in col)) for a, col in PEBBLES])
    l.new(own.outputs["Random"], r.inputs["Fac"])
    at = geo.outputs["Position"]
    grain = spots(n, l, at, 1.4, 10, 0.72)
    colour = blend(n, l, r.outputs["Color"], (0.5, 0.5, 0.5), 1.0, "MULTIPLY")
    speck = ramp(n, (0.34, (0.9, 0.9, 0.9)), (0.55, (2.0, 2.0, 2.0)), (0.72, (3.4, 3.3, 3.1)))
    l.new(grain, speck.inputs["Fac"])
    colour = blend(n, l, colour, speck.outputs["Color"], 1.0, "MULTIPLY")
    l.new(geo.outputs["Normal"], up.inputs[0])
    top = span(n, l, up.outputs["Z"], 0.25, 0.95)
    film = n.new("ShaderNodeMath")
    film.operation = "MULTIPLY"
    l.new(top, film.inputs[0]), l.new(span(n, l, spots(n, l, at, 0.16, 6, 0.65, 0.8), 0.40, 0.62, 0.05, 0.75), film.inputs[1])
    dust = ramp(n, (0.35, (0.036 * dim, 0.046 * dim, 0.017 * dim)), (0.65, (0.115 * dim, 0.100 * dim, 0.066 * dim)))
    l.new(spots(n, l, at, 0.07, 3), dust.inputs["Fac"])
    colour = blend(n, l, colour, dust.outputs["Color"], film.outputs[0])
    l.new(colour, p.inputs["Base Color"])
    b = n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.45, 0.35
    l.new(grain, b.inputs["Height"]), l.new(b.outputs[0], p.inputs["Normal"])
    return m


def weed_paint(paint, name="Water weed", dim=1.0):
    """Leaves that let light through, browner toward old tips, with a dusting of algae."""
    m = paint(name, (0.06, 0.09, 0.03), 0.42)
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    own, high, geo = add(n, "Attribute", "Attribute", "NewGeometry")
    own.attribute_name, high.attribute_name = "own", "high"
    p.inputs["Specular IOR Level"].default_value, p.inputs["Roughness"].default_value = 0.10, 0.6
    green = ramp(n, (0.0, (0.030 * dim, 0.055 * dim, 0.014 * dim)), (0.45, (0.060 * dim, 0.095 * dim, 0.022 * dim)), (0.75, (0.105 * dim, 0.120 * dim, 0.030 * dim)), (1.0, (0.130 * dim, 0.085 * dim, 0.034 * dim)))
    l.new(own.outputs["Fac"], green.inputs["Fac"])
    at = geo.outputs["Position"]
    old = n.new("ShaderNodeMath")
    old.operation = "MULTIPLY"
    l.new(span(n, l, high.outputs["Fac"], 0.45, 1.0), old.inputs[0]), l.new(span(n, l, own.outputs["Fac"], 0.2, 0.9, 0.15, 0.8), old.inputs[1])
    colour = blend(n, l, green.outputs["Color"], (0.115 * dim, 0.075 * dim, 0.030 * dim), old.outputs[0])
    colour = blend(n, l, colour, (0.120 * dim, 0.110 * dim, 0.070 * dim), span(n, l, spots(n, l, at, 0.35, 8, 0.7), 0.52, 0.72, 0, 0.30))
    foot = span(n, l, high.outputs["Fac"], 0.0, 0.35, 0.35, 1.0)  # Dark down among the stems
    dark = n.new("ShaderNodeCombineColor")
    for k in range(3):
        l.new(foot, dark.inputs[k])
    colour = blend(n, l, colour, dark.outputs[0], 1.0, "MULTIPLY")
    l.new(colour, p.inputs["Base Color"])
    soak(m)
    through, mix = n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.42
    l.new(p.inputs["Base Color"].links[0].from_socket, through.inputs["Color"])
    goes = p.outputs[0].links[0].to_socket
    l.new(p.outputs[0], mix.inputs[1]), l.new(through.outputs[0], mix.inputs[2]), l.new(mix.outputs[0], goes)
    return m


# ---- Shapes
def shapes(paint, dim, tag):
    """A small box of stones, twigs and dead leaves to scatter from. The box itself is never in the scene."""
    box = bpy.data.collections.new(f"Box {tag}")
    rock, bark, leaf = stone_paint(paint, f"River stone {tag}", dim), paint(f"Twig {tag}", tuple(c * dim for c in (0.060, 0.042, 0.026)), 0.8), paint(f"Dead leaf {tag}", tuple(c * dim for c in (0.120, 0.062, 0.022)), 0.6)
    r = random.Random(12)
    unit = bpy.data.meshes.new("Unit")
    import bmesh

    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=4, radius=1)
    b.to_mesh(unit), b.free()
    ico, faces = A([v.co[:] for v in unit.vertices]), [tuple(p.vertices) for p in unit.polygons]
    for k in range(12):
        shape = A((1, r.uniform(0.62, 0.92), r.uniform(0.42, 0.66)))
        rough = 0.34 if k % 4 == 3 else 0.16  # Mostly worn round; every fourth one more broken
        v = []
        for p in ico:
            s = Vector(p) * 0.9 + Vector((k * 9.1, k * 3.3, 0))
            d = 1 + rough * noise.noise(s) + 0.45 * rough * noise.noise(s * 2.6) + 0.12 * rough * noise.noise(s * 7)
            v.append(np.sign(p) * np.abs(p) ** (0.86 if k % 3 else 1.0) * shape * d)
        put(box, f"0{k:02d} stone", v, faces, rock)
    for k in range(3):  # Twigs, one long each
        a, ring, v, f = 0.0, 6, [], []
        path = [A((-1 + 2 * i / 8, 0.12 * math.sin(i * 0.9 + k), 0.05 * math.sin(i * 1.7))) for i in range(9)]
        for i, q in enumerate(path):
            w = 0.055 * (1 - 0.6 * i / 8) * r.uniform(0.8, 1.25)
            v += [q + A((0, w * math.cos(j * math.tau / ring), w * math.sin(j * math.tau / ring))) for j in range(ring)]
        f = [(ring * i + j, ring * i + (j + 1) % ring, ring * i + ring + (j + 1) % ring, ring * i + ring + j) for i in range(8) for j in range(ring)]
        put(box, f"1{k:02d} twig", v, f, bark)
    for k in range(3):
        v, f = [], []
        for i in range(9):
            q = i / 8
            w = 0.42 * math.sin(math.pi * min(1, q * 1.02 + 0.02)) ** 0.8
            for j in (-1, 0, 1):
                v.append(A((2 * q - 1, j * w, 0.07 * abs(j) + 0.07 * math.sin(q * 3 + k))))
        f = [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3) for i in range(8) for j in range(2)]
        put(box, f"2{k:02d} leaf", v, f, leaf)
    return box


def put(box, name, v, f, mat):
    d = bpy.data.meshes.new(name)
    d.from_pydata([tuple(p) for p in v], [], f)
    d.materials.append(mat)
    d.shade_smooth()
    box.objects.link(bpy.data.objects.new(name, d))


def scatter(name, box, at, size, turn, kind, home):
    """Thousands of things from the box, held as points so they cost almost nothing."""
    d = bpy.data.meshes.new(name)
    d.from_pydata([tuple(p) for p in at], [], [])
    for key, vals in (("size", size), ("turn", turn)):
        d.attributes.new(key, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", A(vals, "f4").ravel())
    d.attributes.new("kind", "INT", "POINT").data.foreach_set("value", A(kind, "i4"))
    o = bpy.data.objects.new(name, d)
    home.objects.link(o)
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"), g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n, l = g.nodes, g.links
    a, z, on, info = n.new("NodeGroupInput"), n.new("NodeGroupOutput"), n.new("GeometryNodeInstanceOnPoints"), n.new("GeometryNodeCollectionInfo")
    info.inputs["Collection"].default_value, info.inputs["Separate Children"].default_value, info.inputs["Reset Children"].default_value = box, True, True
    on.inputs["Pick Instance"].default_value = True
    l.new(a.outputs[0], on.inputs["Points"]), l.new(info.outputs[0], on.inputs["Instance"])
    for key, kind_, to in (("size", "FLOAT_VECTOR", "Scale"), ("turn", "FLOAT_VECTOR", "Rotation"), ("kind", "INT", "Instance Index")):
        q = n.new("GeometryNodeInputNamedAttribute")
        q.data_type, q.inputs["Name"].default_value = kind_, key
        l.new(next(s for s in q.outputs if s.enabled and s.name == "Attribute"), on.inputs[to])
    l.new(on.outputs[0], z.inputs[0])
    o.modifiers.new("Scatter", "NODES").node_group = g
    return o


def ground(name, xs, ys, high, mat, home):
    v = [(x, y, high(x, y)) for y in ys for x in xs]
    w = len(xs)
    d = bpy.data.meshes.new(name)
    d.from_pydata(v, [], [(j * w + i, j * w + i + 1, j * w + i + w + 1, j * w + i + w) for j in range(len(ys) - 1) for i in range(w - 1)])
    d.materials.append(mat)
    d.shade_smooth()
    home.objects.link(bpy.data.objects.new(name, d))


def bumps(x, y):
    return 0.9 * noise.fractal(Vector((x * 0.035, y * 0.035, 21)), 1, 2, 4)


def bed_and_stones(scene, paint, bed, floor, X0, LONG, big, long_big):
    """Both places: under the fight, and along the chase. Returns the two collections, so each shot shows only its own."""
    homes = []
    r = random.Random(31)
    grow = lambda a, b, fine: sorted({*np.arange(a, b + 0.1, fine).round(2)})
    for tag, dim in (("near", 1.0), ("course", 0.80)):
        home = bpy.data.collections.new(f"Set {tag}")
        scene.collection.children.link(home)
        homes.append(home)
        box = shapes(paint, dim, tag)
        mat = bed_paint(paint, f"Gravel {tag}", dim)
        if tag == "near":
            high = lambda x, y: bed(x, y) + bumps(x, y)
            edge = [-560, -480, -400, -330, -280, -240]
            xs = [*edge, *grow(-200, 200, 2.5), *[-q for q in reversed(edge)]]
            ys = [-440, -360, -280, -220, *grow(-180, 340, 2.5), 380, 440, 520, 600]
            stones, count = big, 24000
            place = lambda: (r.gauss(0, 95), r.uniform(-150, 330), min(2.6, 0.75 * math.exp(r.gauss(0, 0.45))))
        else:
            high = lambda x, y: floor(x - X0, y) + bumps(x, y)
            xs, ys = [X0 + q for q in grow(-300, 300, 5)], grow(-500, LONG, 5)
            stones, count = long_big, 34000
            place = lambda: (X0 + r.uniform(-215, 215), r.uniform(-450, LONG - 40), min(4.0, 1.25 * math.exp(r.gauss(0, 0.45))))
        ground(f"Ground {tag}", xs, ys, high, mat, home)
        at, size, turn, kind = [], [], [], []
        for x, y, s in stones:
            at.append((x, y, high(x, y) + s * 0.10))
            size.append(tuple(s * r.uniform(0.9, 1.15) for _ in range(3)))
            turn.append((r.gauss(0, 0.14), r.gauss(0, 0.14), r.uniform(0, 6.28))), kind.append(r.randrange(12))
        for _ in range(count):
            x, y, s = place()
            if noise.noise(Vector((x * 0.018, y * 0.018, 40))) < -0.12 and r.random() < 0.85:  # Gravel gathers in bars, with bare silt between
                continue
            at.append((x, y, high(x, y) + s * 0.12)), size.append((s, s, s)), kind.append(r.randrange(12))
            turn.append((r.gauss(0, 0.3), r.gauss(0, 0.3), r.uniform(0, 6.28)))
        for _ in range(int(count * 0.035)):
            x, y, _s = place()
            twig = r.random() < 0.45
            s = r.uniform(4, 13) if twig else r.uniform(1.4, 3.2)
            at.append((x, y, high(x, y) + (0.5 if twig else 0.3))), size.append((s, s * (0.8 if twig else 1), s * (0.8 if twig else 1)))
            turn.append((r.uniform(-0.2, 0.2), r.gauss(0, 0.10), r.uniform(0, 6.28))), kind.append(r.randrange(12, 15) if twig else r.randrange(15, 18))
        scatter(f"Scatter {tag}", box, at, size, turn, kind, home)
    return homes


def weeds(beds, bed, floor, X0):
    """Straps and leafy stems. Returns points, faces, each point's root (x, y, how far up 0 to 1, how tall) and each point's own tint."""
    r = random.Random(77)
    v, f, root, own = [], [], [], []

    def strip(line, wide, side, x, y, tall, ups, tint, fold=0.18):
        b = len(v)
        for i, (p, w, s, q) in enumerate(zip(line, wide, side, ups)):
            n_ = A((-s[1], s[0], 0.0))
            for e in (-1, 0, 1):
                v.append(p + s * e * w + n_ * (fold * w * abs(e))), root.append((x, y, q, tall)), own.append(tint)
            if i:
                a = b + 3 * i
                f.extend([(a - 3, a - 2, a + 1, a), (a - 2, a - 1, a + 2, a + 1)])

    for cx, cy, many in beds:
        course = cx > 900
        leafy = r.random() < 0.38
        for _ in range(int(many * (1.5 if course else 1.25) if leafy else many * (2.6 if course else 2.4))):
            x, y, tall = r.gauss(cx, 13), r.gauss(cy, 13), r.uniform(45, 130) * (0.8 if leafy else 1)
            low = (floor(x - X0, y) if course else bed(x, y)) - 0.5
            turn, tint, lean = r.uniform(0, 6.28), min(1, max(0, r.gauss(0.45, 0.22))), r.uniform(0.02, 0.20) * tall
            out = A((math.cos(turn), math.sin(turn), 0))
            wave, ph = r.uniform(0.8, 3.2), r.uniform(0, 6)
            stem = lambda q: A((x, y, low)) + out * lean * q**2 + A((math.cos(turn + 1.6), math.sin(turn + 1.6), 0)) * wave * math.sin(q * 5 + ph) * q + A((0, 0, tall * q * (1 - 0.10 * q)))
            if not leafy:
                seg = 14
                w0, twist, face = r.uniform(0.34, 0.85), r.gauss(0, 1.6), r.uniform(0, 3.14)
                qs = [i / seg for i in range(seg + 1)]
                side = [A((math.cos(face + twist * q), math.sin(face + twist * q), 0)) for q in qs]
                wide = [w0 * min(1, 0.55 + 2 * q) * (1 - q**5) * (1 + 0.07 * math.sin(q * 31 + ph)) + 0.03 for q in qs]
                strip([stem(q) for q in qs], wide, side, x, y, tall, qs, tint)
                continue
            qs = [i / 9 for i in range(10)]
            strip([stem(q) for q in qs], [0.16] * 10, [out] * 10, x, y, tall, qs, tint * 0.6 + 0.4, 0)
            step, q, turn_ = 3.6 / tall, 0.10, turn
            while q < 0.985:
                turn_ += 2.4 + r.gauss(0, 0.3)
                long, fat = r.uniform(4.2, 7.5) * (1 - 0.35 * q), r.uniform(0.55, 0.85)
                way, foot, rise = A((math.cos(turn_), math.sin(turn_), 0)), stem(q), r.uniform(0.35, 0.9)
                across = A((-way[1], way[0], 0))
                ks = [i / 5 for i in range(6)]
                strip([foot + way * long * k + A((0, 0, long * (rise * k - 0.75 * k * k))) for k in ks], [fat * math.sin(math.pi * min(1, 0.06 + 0.93 * k)) ** 0.7 + 0.02 for k in ks], [across] * 6, x, y, tall, [q] * 6, min(1, tint + r.gauss(0, 0.07)), -0.25)
                q += step
    return A(v), f, A(root), A(own)


def air(m):
    """A bubble under water: a bright silver rim, a clear middle, and a glint."""
    n, l = m.node_tree.nodes, m.node_tree.links
    p, face, clear, mix = n["Principled BSDF"], *add(n, "LayerWeight", "BsdfTransparent", "MixShader")
    face.inputs["Blend"].default_value = 0.35
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value = (0.75, 0.90, 0.86, 1), 0.06, 0.85
    goes = p.outputs[0].links[0].to_socket
    l.new(span(n, l, face.outputs["Facing"], 0.15, 0.80, 0.10, 0.95), mix.inputs["Fac"])
    l.new(clear.outputs[0], mix.inputs[1]), l.new(p.outputs[0], mix.inputs[2])
    fog = goes.node  # The haze would fill a clear bubble with green, so it goes on the shell only
    l.new(p.outputs[0], fog.inputs[2])
    l.new(fog.outputs[0], mix.inputs[2]), l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    m["soaked"] = 1


# ---- Blood: torn, stringy and dark where it's thick, instead of round red puffs
def wisps(m):
    n, l = m.node_tree.nodes, m.node_tree.links
    at, thick = (next(q for q in n if q.type == "ATTRIBUTE" and q.attribute_name == k) for k in ("spot", "thick"))
    glow, mix = (next(q for q in n if q.type == k) for k in ("EMISSION", "MIX_SHADER"))
    part, flat, far = add(n, "SeparateXYZ", "CombineXYZ", "VectorMath")
    l.new(at.outputs["Vector"], part.inputs[0]), l.new(part.outputs["X"], flat.inputs["X"]), l.new(part.outputs["Y"], flat.inputs["Y"])
    bend, push = add(n, "TexNoise", "VectorMath")
    bend.inputs["Scale"].default_value, bend.inputs["Detail"].default_value = 1.1, 3
    push.operation, push.inputs[1].default_value = "MULTIPLY_ADD", (1.5, 1.5, 0.4)
    l.new(at.outputs["Vector"], bend.inputs["Vector"]), l.new(bend.outputs["Color"], push.inputs[0]), l.new(at.outputs["Vector"], push.inputs[2])
    ridge = n.new("ShaderNodeTexNoise")
    ridge.noise_type = "RIDGED_MULTIFRACTAL"
    for k, q in (("Scale", 1.15), ("Detail", 5), ("Roughness", 0.55), ("Lacunarity", 2.1), ("Offset", 0.85), ("Gain", 1.6)):
        ridge.inputs[k].default_value = q
    l.new(push.outputs[0], ridge.inputs["Vector"])
    # The edge of each piece is pushed in and out too, so no two are round
    far.operation = "LENGTH"
    l.new(flat.outputs[0], far.inputs[0])
    rim = n.new("ShaderNodeMath")
    rim.operation, rim.inputs[1].default_value = "MULTIPLY_ADD", 0.9
    l.new(bend.outputs["Fac"], rim.inputs[0]), l.new(far.outputs["Value"], rim.inputs[2])
    body = span(n, l, rim.outputs[0], 0.55, 1.30, 1.0, 0.0)
    hard = span(n, l, far.outputs["Value"], 0.70, 1.0, 1.0, 0.0)
    string = span(n, l, ridge.outputs["Fac"], 0.25, 1.35, 0.10, 1.0)
    total = None
    for v in (body, hard, string, thick.outputs["Fac"]):
        if total is None:
            total = v
            continue
        q = n.new("ShaderNodeMath")
        q.operation = "MULTIPLY"
        l.new(total, q.inputs[0]), l.new(v, q.inputs[1])
        total = q.outputs[0]
    l.new(total, mix.inputs["Fac"])
    red = ramp(n, (0.0, (0.105, 0.012, 0.008)), (0.6, (0.075, 0.004, 0.003)), (1.0, (0.030, 0.001, 0.001)))
    l.new(total, red.inputs["Fac"]), l.new(red.outputs["Color"], glow.inputs["Color"])

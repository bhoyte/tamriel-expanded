"""The river scene: she leaves the male, crawls in, holds one spot, opens, lets every youngster go, and meets the shadow.

Run: blender -b --factory-startup -P tools/mudcrab/river.py -- still 40 24 1 200 400      chosen frames: size %, samples, frames
     blender -b --factory-startup -P tools/mudcrab/river.py -- rough 1 912 40 16          a run of frames: size %, samples
     blender -b --factory-startup -P tools/mudcrab/river.py -- final 1 912 100 48         skips frames already done, unless "again" comes last
Frames 1 to 912 are the scene; 1001 to 1204 are the sweep down her eggs, filmed in the same place while she holds open.
Centimetres. Staged after graybox2.py. Everything that moves is worked out for each frame, so nothing is keyed or saved.
Writes pipeline/mudcrab/river_<mode>/.
"""

import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

ARGS = sys.argv[sys.argv.index("--") + 1 :]
code = (Path(__file__).parent / "brood.py").read_text(encoding="utf-8").replace("Path(__file__)", f"Path(r'{Path(__file__).parent / 'brood.py'}')")
exec(code[: code.rindex('{"eggs": eggs')].replace('SHOT = sys.argv[sys.argv.index("--") + 1]', 'SHOT = "river"'))
V = Vector
LONG_S = 38.0  # Seconds
W, BACK, RISE, TALL = 5.0, 6.0, 16.0, 78  # The river's surface; how far her back stands clear of it; how far she lifts, and how level she comes, for the standoff
DEEP_BED = -40.0  # Set once she is measured
SHORE, SPOT = V((30, 64)), V((8, -80))  # Where she starts, and the one place she stays
APRON = [(0, 0), (13.7, 0), (14.2, 7), (14.7, 3), (16.2, 57), (24.3, 57), (25.7, 0), (LONG_S, 0)]
SNAPS = 27.75, 28.95  # In step with rough_cut.py
SWEEP, SWEEP_S = 1000, 8.5  # Frames past this one are the sweep
HIS_SIZE, HIS_ARMS = 1.0, {"arm.L": (-16, 0, -2), "arm.R": (2, 0, 0), "hand.L": (0, 22, 30), "hand.R": (0, 0, -32), "finger.L": (0, 8, 0)}  # Bigger than before, holding his large claw off the stones
AFTER = 19.5  # From here on it is days later


def track(keys, t):
    """A smooth value between (seconds, value) keys."""
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return x + (y - x) * ease((t - a) / (b - a))
    return keys[-1][1]


def ground(x, y):
    """A bank, a slope into the water, and the flat bed where she stops."""
    base = DEEP_BED + (W + 5 - DEEP_BED) * ease((y + 52) / 92) + 0.17 * max(0, y - 40)
    far = min(1, max(0, (y - 60) / 200))
    near_her = min(1, math.hypot(x - SPOT.x, y - SPOT.y) / 60)
    return base + 14 * far * noise.fractal(V((x * 0.006, y * 0.006, 4)), 1, 2, 4) + (0.5 + 1.6 * near_her) * noise.fractal(V((x * 0.03, y * 0.03, 8)), 1, 2, 4)


def earth(name, dark, light, rough, scale, bump=0.5, wet=True):
    """The set's own soil and stone, in centimetres: noise in place, darker and shinier near and under the water."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    geo, size, tex, ramp, b = (n.new(f"ShaderNode{k}") for k in ("NewGeometry", "VectorMath", "TexNoise", "ValToRGB", "Bump"))
    size.operation, size.inputs[1].default_value = "SCALE", (0, 0, 0)
    size.inputs["Scale"].default_value = 0.01
    l.new(geo.outputs["Position"], size.inputs[0]), l.new(size.outputs[0], tex.inputs["Vector"])
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value, tex.inputs["Roughness"].default_value, tex.inputs["Distortion"].default_value = scale, 12, 0.66, 0.4
    a, c = ramp.color_ramp.elements
    a.position, c.position, a.color, c.color = 0.35, 0.68, (*dark, 1), (*light, 1)
    l.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.8
    l.new(tex.outputs["Fac"], b.inputs["Height"]), l.new(b.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = rough
    colour = ramp.outputs["Color"]
    if wet:
        split, band, shine, tint, shade = (n.new(f"ShaderNode{k}") for k in ("SeparateXYZ", "MapRange", "MapRange", "MapRange", "Mix"))
        l.new(geo.outputs["Position"], split.inputs["Vector"]), l.new(split.outputs["Z"], band.inputs["Value"])
        band.inputs["From Min"].default_value, band.inputs["From Max"].default_value = W + 3, W + 16
        shine.inputs["To Min"].default_value, shine.inputs["To Max"].default_value = 0.35, rough
        tint.inputs["To Min"].default_value = 0.62
        l.new(band.outputs["Result"], shine.inputs["Value"]), l.new(shine.outputs["Result"], p.inputs["Roughness"])
        l.new(band.outputs["Result"], tint.inputs["Value"])
        shade.data_type, shade.blend_type, shade.inputs["Factor"].default_value = "RGBA", "MULTIPLY", 1
        l.new(colour, shade.inputs["A"]), l.new(tint.outputs["Result"], shade.inputs["B"])
        colour = shade.outputs["Result"]
    l.new(colour, p.inputs["Base Color"])
    return m


def sheet(name, x0, x1, y0, y1, step, mat, drop=lambda x, y: 0):
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    at = lambda i, j: (x0 + i * step, y0 + j * step)
    v = [(*at(i, j), ground(*at(i, j)) - drop(*at(i, j))) for j in range(ny + 1) for i in range(nx + 1)]
    f = [(k, k + 1, k + nx + 2, k + nx + 1) for j in range(ny) for k in range(j * (nx + 1), j * (nx + 1) + nx)]
    d = bpy.data.meshes.new(name)
    d.from_pydata(v, [], f)
    d.materials.append(mat)
    d.shade_smooth()
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    return o


def set_dressing():
    """The bank, the bed, the stones and the reeds."""
    mud = earth("Silt", (0.034, 0.028, 0.020), (0.125, 0.105, 0.077), 0.85, 5, 0.75)
    rock = earth("River stone", (0.075, 0.077, 0.075), (0.30, 0.29, 0.26), 0.8, 14)
    inside = lambda x, y: 4.0 * (-152 < x < 168 and -262 < y < 148)
    sheet("Bed near", -156, 172, -266, 152, 1.6, mud)
    sheet("Bed far", -900, 900, -900, 700, 12, mud, inside)
    rng = random.Random(6)
    shapes = []
    for k in range(7):
        o = ball(f"Stone {k}", (1, 0.86, rng.uniform(0.5, 0.72)), (0, 0, 0), rock, 4, 0.55, k * 9.7, 0.9)
        o.location.z = -5000
        shapes.append(o.data)
    count = 0
    for k in range(5200):
        thick = k % 2
        x, y = rng.gauss(0, 150), (rng.gauss(18, 62) if thick else rng.uniform(-330, 330))
        size = min(1.15 * math.exp(rng.gauss(0.30, 0.68)), 17)
        r = math.hypot(x - SPOT.x, (y - SPOT.y + 10) * 0.85)
        if r < 40 and size > 1.1 or r < 14 and size > 0.6:  # Room for her, her flap and the young
            continue
        if size > 3 and abs(x - SPOT.x - 8) < 26 and -330 < y < SPOT.y:  # And for the camera
            continue
        way = (V((x, y)) - SHORE).dot(SPOT - SHORE) / (SPOT - SHORE).length_squared  # Her path stays clear of big ones
        if size > 2.4 and -0.2 < way < 1.1 and ((V((x, y)) - SHORE) - (SPOT - SHORE) * way).length < 44:
            continue
        if size > 3 and math.hypot(x + 66, y - 74) < 46:  # And the male's
            continue
        o = bpy.data.objects.new("Bed stone", shapes[k % 7])
        o.location, o.scale = (x, y, ground(x, y) + size * 0.16), (size * rng.uniform(0.85, 1.35), size, size * rng.uniform(0.8, 1.1))
        o.rotation_euler = (rng.gauss(0, 0.15), rng.gauss(0, 0.15), rng.uniform(0, 6.28))
        scene.collection.objects.link(o)
        count += 1
    reed = earth("Dead reed", (0.10, 0.085, 0.04), (0.24, 0.20, 0.10), 0.7, 20, 0.1, False)
    got = []
    for cx, cy, many, wide_, tall in ((-150, 150, 150, 34, 62), (96, 175, 130, 36, 58), (-30, 250, 120, 60, 60), (178, 96, 40, 14, 44)):
        v, f = [], []
        for _ in range(many):
            x, y, lean, turn, h = rng.gauss(cx, wide_), rng.gauss(cy, wide_ * 0.6), rng.uniform(0.05, 0.35), rng.uniform(0, 6.28), tall * rng.uniform(0.6, 1.1)
            for s in range(6):
                q = s / 5
                px, py, half = x + math.cos(turn) * lean * h * q * q, y + math.sin(turn) * lean * h * q * q, 0.32 * (1 - 0.9 * q)
                v += [(px - half, py, ground(x, y) + h * q), (px + half, py, ground(x, y) + h * q)]
            b = len(v) - 12
            f += [(b + 2 * s, b + 2 * s + 1, b + 2 * s + 3, b + 2 * s + 2) for s in range(5)]
        d = bpy.data.meshes.new("Reeds")
        d.from_pydata(v, [], f)
        d.materials.append(reed)
        o = bpy.data.objects.new("Reeds", d)
        scene.collection.objects.link(o)
        o.shape_key_add(name="Still")
        sway = o.shape_key_add(name="Sway")
        sway.slider_min = -1
        for k, q in enumerate(sway.data):
            q.co.x += 4.5 * ((k % 12) // 2 / 5) ** 2
        got.append(sway)
    print("SET stones", count, flush=True)
    return got


def river_water():
    """One body of water. Its skin bends and mirrors light for the eye; daylight passes through it, dappled. Inside, a green haze."""
    m = bpy.data.materials.new("River water")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.remove(n["Principled BSDF"])
    out = n["Material Output"]
    geo, size, ripple, bump, glass, clear, path, up, split, pick, side, either = (n.new(f"ShaderNode{k}") for k in (
        "NewGeometry", "VectorMath", "TexNoise", "Bump", "BsdfGlass", "BsdfTransparent", "LightPath", "Math", "SeparateXYZ", "MixShader", "MixShader", "Math"))
    size.operation = "SCALE"
    size.inputs["Scale"].default_value = 0.01
    l.new(geo.outputs["Position"], size.inputs[0]), l.new(size.outputs[0], ripple.inputs["Vector"])
    ripple.noise_dimensions = "4D"
    ripple.inputs["Scale"].default_value, ripple.inputs["Detail"].default_value = 4.2, 4
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.30, 3.0
    l.new(ripple.outputs["Fac"], bump.inputs["Height"]), l.new(bump.outputs["Normal"], glass.inputs["Normal"])
    glass.inputs["Color"].default_value, glass.inputs["Roughness"].default_value, glass.inputs["IOR"].default_value = (0.90, 0.96, 0.94, 1), 0.02, 1.333
    # Bright wandering lines, laid over the daylight that gets through
    warp, add, cell, line, gain = (n.new(f"ShaderNode{k}") for k in ("TexNoise", "VectorMath", "TexVoronoi", "ValToRGB", "VectorMath"))
    warp.noise_dimensions = "4D"
    warp.inputs["Scale"].default_value = 5
    l.new(size.outputs[0], warp.inputs["Vector"])
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = (0.16, 0.16, 0)
    l.new(warp.outputs["Color"], add.inputs[0]), l.new(size.outputs[0], add.inputs[2]), l.new(add.outputs[0], cell.inputs["Vector"])
    cell.voronoi_dimensions, cell.feature = "2D", "SMOOTH_F1"
    cell.inputs["Scale"].default_value = 9
    l.new(cell.outputs["Distance"], line.inputs["Fac"])
    line.color_ramp.elements[0].position, line.color_ramp.elements[0].color = 0.25, (0.42, 0.42, 0.42, 1)
    line.color_ramp.elements[1].position, line.color_ramp.elements[1].color = 0.78, (1, 1, 1, 1)
    gain.operation = "SCALE"
    gain.inputs["Scale"].default_value = 1.0
    l.new(line.outputs["Color"], gain.inputs[0]), l.new(gain.outputs[0], clear.inputs["Color"])
    either.operation = "MAXIMUM"
    l.new(path.outputs["Is Shadow Ray"], either.inputs[0]), l.new(path.outputs["Is Diffuse Ray"], either.inputs[1])
    l.new(either.outputs[0], pick.inputs["Fac"]), l.new(glass.outputs[0], pick.inputs[1]), l.new(clear.outputs[0], pick.inputs[2])
    l.new(geo.outputs["Position"], split.inputs[0])
    up.operation, up.inputs[1].default_value = "GREATER_THAN", W - 8  # The sides and floor of the box are not water skin
    l.new(split.outputs["Z"], up.inputs[0])
    plain = n.new("ShaderNodeBsdfTransparent")
    l.new(up.outputs[0], side.inputs["Fac"]), l.new(plain.outputs[0], side.inputs[1]), l.new(pick.outputs[0], side.inputs[2])
    l.new(side.outputs[0], out.inputs["Surface"])
    soak, glow, both = n.new("ShaderNodeVolumeAbsorption"), n.new("ShaderNodeEmission"), n.new("ShaderNodeAddShader")
    soak.inputs["Color"].default_value = (0.30, 0.62, 0.54, 1)
    l.new(soak.outputs[0], both.inputs[0]), l.new(glow.outputs[0], both.inputs[1]), l.new(both.outputs[0], out.inputs["Volume"])
    # The skin: finely rippled where the camera passes through it, then a plain box below
    v, f, nx, ny = [], [], 150, 170
    xs = [900 * (abs(q) ** 1.7) * (1 if q > 0 else -1) for q in np.linspace(-1, 1, nx + 1)]
    ys = [-190 + (710 if q > 0 else 640) * (abs(q) ** 1.7) * (1 if q > 0 else -1) for q in np.linspace(-1, 1, ny + 1)]
    v = [(x, y, W) for y in ys for x in xs]
    f = [(k, k + 1, k + nx + 2, k + nx + 1) for j in range(ny) for k in range(j * (nx + 1), j * (nx + 1) + nx)]
    edge = [i for i in range(nx + 1)] + [j * (nx + 1) + nx for j in range(1, ny + 1)] + [ny * (nx + 1) + i for i in range(nx - 1, -1, -1)] + [j * (nx + 1) for j in range(ny - 1, 0, -1)]
    low = len(v)
    v += [(v[i][0], v[i][1], -400) for i in edge]
    e = len(edge)
    f += [(edge[(k + 1) % e], edge[k], low + k, low + (k + 1) % e) for k in range(e)] + [tuple(low + k for k in reversed(range(e)))]
    d = bpy.data.meshes.new("River")
    d.from_pydata(v, [], f)
    d.materials.append(m)
    d.shade_smooth()
    o = bpy.data.objects.new("River", d)
    scene.collection.objects.link(o)
    flat = np.array(v)
    top = np.arange(low)

    def move(t, light):
        x, y = flat[top, 0], flat[top, 1]
        fade = np.clip(1 - np.hypot(x, y + 190) / 700, 0, 1)
        wave = 0.42 * np.sin(x * 0.071 + y * 0.043 + t * 1.5) + 0.30 * np.sin(-x * 0.047 + y * 0.095 + t * 1.9 + 1) + 0.16 * np.sin(x * 0.19 - y * 0.13 + t * 2.7)
        flat[top, 2] = W + wave * fade
        d.vertices.foreach_set("co", flat.ravel())
        d.update()
        ripple.inputs["W"].default_value, warp.inputs["W"].default_value = 0.45 * t, 0.55 * t
        soak.inputs["Density"].default_value = HAZE
        glow.inputs["Color"].default_value, glow.inputs["Strength"].default_value = (*FOG, 1), HAZE * light

    return move


HAZE, FOG = 0.0038, (0.062, 0.140, 0.122)  # How much of the view each centimetre of water takes, and what it gives back


def sky():
    world = scene.world = bpy.data.worlds.new("Overcast dawn")
    world.use_nodes = True
    n, l = world.node_tree.nodes, world.node_tree.links
    ray, part, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    a, b = ramp.color_ramp.elements
    a.color, b.color, a.position, b.position = (0.72, 0.75, 0.76, 1), (0.30, 0.36, 0.42, 1), 0.02, 0.7
    l.new(ray.outputs["Generated"], part.inputs["Vector"]), l.new(part.outputs["Z"], ramp.inputs["Fac"]), l.new(ramp.outputs["Color"], n["Background"].inputs["Color"])
    sun = bpy.data.objects.new("Low sun", bpy.data.lights.new("Low sun", "SUN"))
    sun.data.angle, sun.data.color, sun.rotation_euler = math.radians(18), (1, 0.93, 0.84), (math.radians(66), 0, math.radians(205))
    dapple = bpy.data.objects.new("Dapples", bpy.data.lights.new("Dapples", "SUN"))
    dapple.data.angle, dapple.data.color, dapple.rotation_euler = math.radians(4), (0.86, 1, 0.94), (math.radians(16), math.radians(-14), 0)
    scene.collection.objects.link(sun), scene.collection.objects.link(dapple)
    card = grid("Shadow", 1, 1, lambda u, v: ((u - 0.5) * 760, (v - 0.5) * 900, 0), [SKIN])
    card.visible_camera = card.visible_glossy = card.visible_transmission = False
    return n["Background"].inputs["Strength"], sun, dapple, card


def pines():
    """Riverwood's forest in the mist: a wooded ridge behind the bank and a mountain beyond it. Seen only from above the water."""
    m = bpy.data.materials.new("Misty pine")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (0.030, 0.045, 0.030, 1), 0.9
    geo, split, far, low, thick, mist, mix = (n.new(f"ShaderNode{k}") for k in ("NewGeometry", "SeparateXYZ", "MapRange", "MapRange", "Math", "Emission", "MixShader"))
    l.new(geo.outputs["Position"], split.inputs[0])
    l.new(split.outputs["Y"], far.inputs["Value"]), l.new(split.outputs["Z"], low.inputs["Value"])
    for q, a, b, c, d in ((far, 2600, 8000, 0.36, 0.90), (low, 140, 560, 0.50, 0.0)):  # Thicker far away, and pooled at the foot of the trees
        q.inputs["From Min"].default_value, q.inputs["From Max"].default_value, q.inputs["To Min"].default_value, q.inputs["To Max"].default_value = a, b, c, d
    thick.operation, thick.use_clamp = "ADD", True
    l.new(far.outputs["Result"], thick.inputs[0]), l.new(low.outputs["Result"], thick.inputs[1]), l.new(thick.outputs[0], mix.inputs["Fac"])
    mist.inputs["Color"].default_value, mist.inputs["Strength"].default_value = (0.70, 0.74, 0.76, 1), 1.75
    l.new(p.outputs[0], mix.inputs[1]), l.new(mist.outputs[0], mix.inputs[2]), l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    rng, shapes, all_ = random.Random(21), [], []
    for _ in range(6):  # One unit tall: a trunk, and drooping boughs with ragged sides
        v, f = [(-0.008, 0, 0), (0.008, 0, 0), (0, 0, 1)], [(0, 1, 2)]
        z = 0.10
        while z < 0.985:
            reach = 0.20 * (1 - z) ** 0.85 * rng.uniform(0.75, 1.15) + 0.006
            spin = rng.uniform(0, 6.28)
            for k in range(8):
                a, r = spin + k * 0.785 + rng.uniform(-0.25, 0.25), reach * rng.uniform(0.65, 1.15)
                along, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
                droop = lambda q: V((0, 0, z)) + along * r * q - V((0, 0, r * (0.55 * q * q - 0.05 * q)))
                for s in range(7):
                    q, w = s / 7, r * 0.34 * (1 - s / 8) * rng.uniform(0.7, 1.3)
                    b = len(v)
                    v += [tuple(droop(q)), tuple(droop(q + 0.17)), tuple(droop(q + 0.2) + side * w - V((0, 0, w * 0.5))), tuple(droop(q + 0.2) - side * w - V((0, 0, w * 0.5)))]
                    f += [(b, b + 1, b + 2), (b, b + 3, b + 1)]
            z += 0.030 * (1.25 - z)
        d = bpy.data.meshes.new("Pine")
        d.from_pydata(v, [], f)
        d.materials.append(m)
        shapes.append(d)
    crest = lambda x: 1 + 0.30 * noise.noise(V((x * 0.0007, 3.3, 0))) + 0.12 * noise.noise(V((x * 0.003, 9.1, 0)))
    for y, many, tall, wide_, base in ((3300, 70, 430, 2600, 120), (4600, 110, 620, 3600, 170), (6300, 170, 860, 5000, 260)):
        for _ in range(many):
            x, y_ = rng.uniform(-wide_, wide_), y + rng.uniform(-500, 500)
            h = tall * crest(x + y) * rng.uniform(0.62, 1.12)
            o = bpy.data.objects.new("Pine", rng.choice(shapes))
            o.location, o.scale, o.rotation_euler = (x, y_, base), (h * rng.uniform(0.85, 1.15), h, h), (0, rng.gauss(0, 0.015), rng.uniform(0, 6.28))
            all_.append(o)
    v = [(x, 9500, z) for x in range(-9000, 9001, 60) for z in (-100, 1150 + 900 * noise.fractal(V((x * 0.00022 + 1.7, 5, 0)), 0.9, 2.1, 7) - abs(x - 1500) * 0.10)]
    d = bpy.data.meshes.new("Mountain")
    d.from_pydata(v, [], [(k, k + 2, k + 3, k + 1) for k in range(0, len(v) - 2, 2)])
    d.materials.append(m)
    all_.append(bpy.data.objects.new("Mountain", d))
    for o in all_:
        scene.collection.objects.link(o)
        o.visible_shadow = o.visible_diffuse = False
    return all_


def youngsters(pile):
    """One freshly hatched crab, made solid in four walking steps, then a place, a time to go and a way off for each egg."""
    for m, a, b in ((SOFTBACK, (0.80, 0.40, 0.15), (0.42, 0.17, 0.06)), (SOFT, (0.74, 0.44, 0.22), (0.44, 0.21, 0.09))):  # Warm enough to follow against the green
        ramp = next(n for n in m.node_tree.nodes if n.type == "VALTORGB").color_ramp.elements
        ramp[0].color, ramp[1].color = (*a, 1), (*b, 1)
    steps_ = []
    for g in range(4):
        old = set(scene.objects)

        def grip(k, side, t, g=g):
            if k == 3:
                return 1.0, V((0.62 * side, -1.05, -0.1))
            swing = math.sin(math.pi / 2 * g + (math.pi if (k + (side > 0)) % 2 else 0))
            return 1.0, V((1.2 * side, -0.55 + 0.5 * k + 0.20 * swing, -0.6 + 0.16 * max(0, math.cos(math.pi / 2 * g + (math.pi if (k + (side > 0)) % 2 else 0)))))

        random.seed(3)
        newborn(lambda t: Matrix.Identity(4), grip, [0], 1.05, True)
        bpy.context.view_layer.update()
        parts = [o for o in scene.objects if o not in old]
        for o in parts:
            if o.type == "MESH":
                place_ = o.matrix_world.copy()
                o.parent = None
                o.matrix_world = Matrix.Identity(4)
                o.data = o.data.copy()
                o.data.transform(place_)
        solid = [o for o in parts if o.type == "MESH"]
        for o in parts:
            if o.type != "MESH":
                bpy.data.objects.remove(o)
        steps_.append(bake(solid, f"Youngster {g}"))
    pick, got = random.Random(4), []
    order = sorted(range(len(pile)), key=lambda i: -(pile[i][1] * 0.8 + pile[i][2] * 0.35 + pick.uniform(-1.6, 1.6)))  # Outermost and nearest the lip go first
    troops = [V((-62, -118)), V((-38, -170)), V((22, -196)), V((70, -150)), V((58, -96)), V((-70, -70)), V((84, -210))]  # They leave in loose bands
    for n, i in enumerate(order):
        p = V(pile[i])
        troop = pick.choices(troops, (5, 4, 3, 6, 4, 2, 2))[0]
        end = troop + V((pick.gauss(0, 15), pick.gauss(0, 13)))
        side = max(-1, min(1, (end.x - SPOT.x) / 60 + pick.gauss(0, 0.45)))
        got.append(dict(on=p, turn=pick.uniform(0, 6.28), go=AFTER + 0.2 + 2.35 * (n / len(order)) ** 0.9 + pick.uniform(0, 0.15), edge=V((side * 5.2, 1.0, LONG + 0.3)), size=pick.uniform(0.88, 1.1),
                        land=V((SPOT.x + side * 9 + pick.gauss(0, 1), SPOT.y + pick.uniform(-30, -17))), end=end, pace=pick.lognormvariate(3.0, 0.28), stop=pick.random(), step=pick.random(),
                        wander=pick.uniform(-1, 1), move=0.55 + 0.045 * (LONG - p.z)))
    crowd = []
    for y in got:
        o = bpy.data.objects.new("Young", steps_[0])
        o.rotation_mode = "QUATERNION"
        scene.collection.objects.link(o)
        crowd.append(o)
    print("YOUNG", len(got), "last leaves at", round(max(y["go"] + y["move"] for y in got), 2), flush=True)
    return got, crowd, steps_


def build():
    global DEEP_BED, LEGS, bed_height
    rig, body = crab()
    hollow = chest()
    random.seed(5)
    pivot = flap([(0, 0)], hollow)
    pivot.animation_data_clear()
    pile = np.array(pivot["pile"]).reshape(-1, 3)
    young, crowd, steps_ = youngsters(pile)

    # Her body: standing, eight moments of a walk, the crouch over her brood, and the threat
    names = {g.index: g.name for g in body.vertex_groups}
    claws = np.array([any(names[g.group][:3] in ("arm", "han", "fin") and g.weight > 0.01 for g in v.groups) for v in body.data.vertices])
    rest = np.empty(len(claws) * 3, "f4")
    body.data.vertices.foreach_get("co", rest)
    UP = {"arm.L": (-45, 0, 30), "hand.L": (0, 80, 0), "finger.L": (0, 14, 0), "arm.R": (-42, 0, -28), "hand.R": (0, -74, 0), "finger.R": (0, -10, 0)}
    poses = {}
    for name, pose in (("shield", SHIELD), ("easy", EASED), ("raised", UP), ("snap", UP | {"finger.L": (0, -17, 0)})):
        for b in rig.pose.bones:
            b.rotation_mode, b.rotation_euler = "XYZ", (0, 0, 0)
        for bone, turn in pose.items():
            rig.pose.bones[bone].rotation_euler = [math.radians(q) for q in turn]
        bpy.context.view_layer.update()
        view = bpy.context.evaluated_depsgraph_get()
        posed = bpy.data.meshes.new_from_object(body.evaluated_get(view), preserve_all_data_layers=True, depsgraph=view)
        co = np.empty(len(claws) * 3, "f4")
        posed.vertices.foreach_get("co", co)
        poses[name] = co.reshape(-1, 3).astype(float)
    body.modifiers.clear()
    body.vertex_groups.clear()
    legs = leg_parts(rest.reshape(-1, 3), body.data, claws)
    body.data = posed
    lean = math.radians(84)
    foot = {n: np.array(q[2]) for n, q in LEGS.items()}
    high = -float(np.mean([to_world(f[None], lean, 0)[0][2] for f in foot.values()]))
    STRIDE = np.array([-4.6, -29.6])  # How far she goes in one walking cycle

    def feet(phase):
        got = {}
        for i, n in enumerate(foot):
            for s in (1, -1):
                p = to_world((foot[n] * [s, 1, 1])[None], lean, high)[0]
                q = (phase + (0.5 if (i + (s > 0)) % 2 else 0)) % 1  # Three feet down while three swing
                along, lift = (0.5 - q / 0.6, 0) if q < 0.6 else ((q - 0.6) / 0.4 - 0.5, 7 * math.sin(math.pi * (q - 0.6) / 0.4))
                got[n, s] = (p[0] + STRIDE[0] * along * 0.6, p[1] + STRIDE[1] * along * 0.6, lift)
        return got

    def bent(co, goals):
        """Like crouched(), with any foot places."""
        global LEGS, bed_height
        keep, bed, out = LEGS, bed_height, co.copy()
        for (n, s), who in legs.items():
            x, y, z = goals[n, s]
            LEGS = {n: (*keep[n][:3], (x * s, y))}
            bed_height = lambda a, b, z=z: z
            out[who] = crouched(co, {(n, s): who}, lean, high)[who]
        LEGS, bed_height = keep, bed
        return out

    still = {(n, s): (*to_world((foot[n] * [s, 1, 1])[None], lean, high)[0][:2], 0) for n in foot for s in (1, -1)}
    up, tall = (math.radians(LEAN[0]), HIGH[0]), (math.radians(TALL), HIGH[0] + RISE)
    keep, bed_height = bed_height, lambda x, y: 0.0
    keys = {}
    shapes = [("Stand", bent(poses["easy"], still))] + [(f"Walk {i}", bent(poses["easy"], feet(i / 8))) for i in range(8)]
    shapes += [("Crouch", crouched(poses["shield"], legs, *up)), ("Eased", crouched(poses["easy"], legs, *up)), ("Raised", crouched(poses["raised"], legs, *tall)), ("Snap", crouched(poses["snap"], legs, *tall))]
    bed_height = keep
    for name, co in shapes:
        keys[name] = body.shape_key_add(name=name)
        keys[name].data.foreach_set("co", co.ravel())
        keys[name].value = 0
    peak = lambda co, a, h: float(np.percentile(to_world(co, a, h)[~claws, 2], 99.9))
    low_top, high_top = peak(poses["easy"], lean, high), peak(poses["shield"], *up)
    DEEP_BED = W + BACK - high_top
    middle = ~claws
    points = {n: co[middle][::7] for n, co in shapes}

    def settle(at, mix):
        """How far she has leaned up at this point of the crawl: just enough that her back never sinks lower than it will rest."""
        floor_, slope = ground(*at), math.atan((ground(at.x, at.y + 12) - ground(at.x, at.y - 12)) / 24)

        def top(d):
            co = sum(points[n] * v for n, v in mix.items()) * (1 - d) + points["Crouch"] * d
            return floor_ + float(np.percentile(to_world(co, lean + (up[0] - lean) * d + slope * (1 - d), high + (up[1] - high) * d)[:, 2], 99.9))

        lo, hi = 0.0, 1.0
        if top(0) >= W + BACK:
            return 0.0
        for _ in range(12):
            d = (lo + hi) / 2
            lo, hi = (lo, d) if top(d) >= W + BACK else (d, hi)
        return hi

    print("TOP standing", round(low_top, 1), "crouched", round(high_top, 1), "bed", round(DEEP_BED, 1), flush=True)
    root = bpy.data.objects.new("Mother", None)
    scene.collection.objects.link(root)
    for o in list(scene.objects):
        if o.parent is None and o is not root and o.name.split(".")[0] != "Young":
            o.parent, o.matrix_parent_inverse = root, Matrix.Translation(-HINGE)

    # The male: his own body, standing on the same feet, with his chest left whole
    him = bpy.data.objects.new("Him", None)
    scene.collection.objects.link(him)
    with bpy.data.libraries.load(str(OUT / "crab_him.blend")) as (src, dst):
        dst.objects = ["Crab rig", "Mudcrab", "Eye L", "Eye R", "Shell moss"]
    his = dst.objects
    for o in his:
        scene.collection.objects.link(o)
    his[0].scale, his[0].rotation_euler = (BIG,) * 3, (math.radians(-90), 0, 0)
    for b in his[0].pose.bones:
        b.rotation_mode, b.rotation_euler = "XYZ", [math.radians(q) for q in HIS_ARMS.get(b.name, (0, 0, 0))]
    bpy.context.view_layer.update()
    view = bpy.context.evaluated_depsgraph_get()
    kinds = {g.index: g.name[:3] for g in his[1].vertex_groups}
    his_claws = np.array([any(kinds[g.group] in ("arm", "han", "fin") and g.weight > 0.01 for g in v.groups) for v in his[1].data.vertices])
    co = np.empty(len(his_claws) * 3, "f4")
    his[1].data.vertices.foreach_get("co", co)
    legs = leg_parts(co.reshape(-1, 3).astype(float), his[1].data, his_claws)
    for o in his[1:]:
        c = bpy.data.objects.new("Male " + o.name, bpy.data.meshes.new_from_object(o.evaluated_get(view), preserve_all_data_layers=True, depsgraph=view))
        c.matrix_world = Matrix.Translation(-HINGE) @ o.matrix_world
        c.parent = him
        scene.collection.objects.link(c)
        if o is his[1]:
            c.data.vertices.foreach_get("co", co)
            keep, bed_height = bed_height, lambda x, y: 0.0
            c.data.vertices.foreach_set("co", bent(co.reshape(-1, 3).astype(float), still).astype("f4").ravel())
            bed_height = keep
            c.data.update()
    for o in reversed(his):
        bpy.data.objects.remove(o, do_unlink=True)
    him.scale = (HIS_SIZE,) * 3
    reeds = set_dressing()
    forest = pines()
    move_water = river_water()
    bright, sun, dapple, card = sky()
    P = V((*SPOT, ground(*SPOT)))
    lamps = [(lamp("Key", (-52, -70, 22), (0, -10, 18), 1, 16, (0.94, 1, 0.95)), 42000), (lamp("Warm under", (26, -56, 15), (0, -10, 20), 1, 7, (1, 0.84, 0.68)), 12000), (lamp("Peek", (-15, -46, 9), (0, -9, 23), 1, 5, (1, 0.94, 0.86)), 13000)]
    for o, _ in lamps:
        o.location += P
        o.visible_glossy = False
    motes = []
    rng = random.Random(8)
    for k in range(170):  # Silt drifting in the water
        s = rng.lognormvariate(-2.9, 0.45)
        o = ball("Mote", (1, 0.7, 0.5), (0, 0, 0), STALK, 1) if not motes else bpy.data.objects.new("Mote", motes[0][0].data)
        if motes:
            scene.collection.objects.link(o)
        o.scale = (s,) * 3
        motes.append((o, V((rng.uniform(-75, 90), rng.uniform(-235, -50), rng.uniform(DEEP_BED + 2, W - 3))), rng.uniform(0, 6.28)))

    eggs = [(o, o.location.copy(), o.rotation_quaternion.copy(), [rng.uniform(0, 6.28) for _ in range(4)]) for o in scene.objects if o.name.split(".")[0] == "Egg"]
    hearts = [o for o in scene.objects if o.name.startswith("Heart")]
    ties = [o for o in scene.objects if o.name.startswith(("Stalks", "Slime"))]  # Gone with the eggs
    print("EGGS", len(eggs), "HEARTS", len(hearts), flush=True)
    beats = [(o, rng.random()) for o in hearts]
    glow = lamp("Glow", P + V((15, -4, 17)), P + V((0, -8, 9)), 0, 3, (1, 0.70, 0.42))  # Comes through the eggs from behind
    glow.visible_glossy = False
    cam = camera()
    cam.data.clip_start, cam.data.clip_end = 0.5, 20000
    her = lambda x, y, z: P + V((x, y, z))
    top = lambda x, y, z: V((SPOT.x + x, SPOT.y + y, W + z))  # Measured from the surface above her
    wide = V((-14, -430, W + 62)), V((-16, 40, W + 14)), 30.5, 0.10
    first = [(0, *wide), (1.2, *wide), (6.8, top(0, -300, 26), top(0, 0, 2), 40, 0.09), (9.3, top(0, -270, 20), top(0, 0, 1), 42, 0.09), (11.2, top(0, -165, 8), top(0, 0, 0), 38, 0.12),
             (13.0, her(14, -140, 13), her(0, -8, 21), 38, 0.25), (15.8, her(4, -54, 5), her(0, -10, 21), 38, 0.35), (17.0, her(2.5, -47, 7), her(0, -8, 20.5), 38, 0.35), (19.5, her(2, -42, 7.5), her(0, -8, 21.5), 38, 0.35)]
    then = [(19.5, her(8, -62, 17), her(0, -16, 11), 38, 0.35), (21.0, her(9, -68, 18), her(0, -18, 10), 38, 0.35), (23.4, her(11, -88, 24), her(0, -18, 12), 38, 0.35), (24.3, her(10, -86, 22), her(0, -14, 15), 38, 0.35),
            (26.0, her(11, -160, 27), her(0, -10, 22), 37, 0.2), (27.6, top(0, -255, 13), top(0, 0, 10), 36, 0.10), (32.4, top(0, -265, 13), top(0, 0, 10), 36, 0.10), (LONG_S, *wide)]

    hero = pile[np.argmin((pile[:, 2] - 15.6) ** 2 + pile[:, 0] ** 2 - 1.5 * pile[:, 1])]  # The egg the sweep ends on, near the lip
    glide = []

    def swept(s):
        """Down over the whole brood, from the top of the pile to the last egg: (place, target, lens, focus distance)."""
        if not glide:
            m, last = Matrix.Translation(HINGE_AT) @ Matrix.Rotation(up[0], 4, "X") @ Matrix.Rotation(math.radians(57), 4, "X"), None
            for n in range(35):
                k = ease((n / 4 - 0.5) / 6.6)
                z, x = 1.2 + 15.2 * k, 2.4 * math.sin(k * 5.2) * (1 - k * 0.6)
                close = pile[(np.abs(pile[:, 0] - x) < 1.8) & (np.abs(pile[:, 2] - z) < 1.8)]
                high_ = close[:, 1].max() if len(close) else pile[:, 1].min()
                last = high_ if last is None else last + (high_ - last) * 0.25
                to = m @ V((x, last + 0.4, z)).lerp(V(hero), ease((k - 0.72) / 0.28))
                away = V((0.10 + 0.25 * math.sin(k * 3.1), -0.90 + 0.12 * k, 0.12 + 0.55 * k)).normalized()
                far = 21 - 9.5 * min(1, k * 1.5) - 2.5 * max(0, k - 0.75) / 0.25
                dive = ease((n / 4 + 0.35) / 2.0)
                at, to = (P + V((3.5, -34, 5))).lerp(to + away * far, dive), (P + V((0, -10, 19.5))).lerp(to, dive)
                glide.append((at, to, 42 + 8 * dive, (to - at).length - 0.6 * dive))
        n = min(int(s * 4), len(glide) - 2)
        a, b, k = glide[n], glide[n + 1], s * 4 - n
        before, later = glide[max(0, n - 1)], glide[min(n + 2, len(glide) - 1)]
        curve = lambda i: 0.5 * (2 * a[i] + (b[i] - before[i]) * k + (2 * before[i] - 5 * a[i] + 4 * b[i] - later[i]) * k * k + (3 * a[i] - before[i] - 3 * b[i] + later[i]) * k**3)
        return [curve(i) for i in range(4)]

    HINGE_AT = V((SPOT.x, SPOT.y, ground(*SPOT) + up[1]))

    def pose(t):
        """Everything, at this moment."""
        sweep_s = t - SWEEP / FPS  # Seconds into the sweep, or less than nothing
        if sweep_s >= 0:
            t = 16.4 + sweep_s * 0.3  # She holds open: her own small movements go on, the scene's clock hardly moves
        after = t >= AFTER
        k = min(1, max(0, (t - 1.2) / 5.8))
        at = SHORE.lerp(SPOT, k)
        floor_ = ground(*at)
        yes = track([(0, 0), (14.2, 0), (16.2, 1), (24.6, 1), (26.0, 0), (LONG_S, 0)], t)
        lifted = track([(0, 0), (26.5, 0), (27.6, 1), (31.7, 1), (33.2, 0), (LONG_S, 0)], t)
        bite = max([0] + [track([(0, 0), (0.1, 1), (0.25, 1), (0.6, 0)], t - q) for q in SNAPS if 0 <= t - q < 0.6])
        moving = max(0, min(1, (t - 1.2) / 0.3, (7.0 - t) / 0.4))
        steps8 = (at - SHORE).length / 30.0 * 8
        mix = {f"Walk {i}": max(0, 1 - abs((steps8 - i + 4) % 8 - 4)) * moving for i in range(8)} | {"Stand": 1 - moving}
        d = settle(at, mix) if t < 7.2 else 1.0
        for n, v in mix.items():
            keys[n].value = v * (1 - d)
        keys["Crouch"].value, keys["Eased"].value = d * (1 - yes) * (1 - lifted), d * yes
        keys["Raised"].value, keys["Snap"].value = lifted * (1 - bite), lifted * bite
        breath = 0.22 * math.sin(t * 2.4)
        slope = math.atan((ground(at.x, at.y + 12) - ground(at.x, at.y - 12)) / 24) * (1 - d)
        root.location = (at.x, at.y, floor_ + high + (up[1] - high) * d + (tall[1] - up[1]) * lifted + breath)
        root.rotation_euler = (lean + (up[0] - lean) * d + (tall[0] - up[0]) * lifted + slope, 0, 0)
        clock = sweep_s + 40 if sweep_s >= 0 else t  # For water, silt and the brood
        pivot.rotation_euler = (math.radians(track(APRON, t)), 0, 0)
        him.location = (-66, 74, ground(-66, 74) + high * HIS_SIZE + 0.2 * math.sin(t * 1.9))
        him.rotation_euler = (lean + 0.02 * math.sin(t * 1.3), 0, 0.12 + 0.05 * math.sin(t * 0.5))

        for o in hearts + ties:
            o.hide_render = after
        for o, w in beats:
            b = 1 - 0.30 * max(0, math.sin(2 * math.pi * (clock * 2.1 + w))) ** 2
            o.scale = (b, b, 1 + (1 - b) * 0.4)
        for o, base, face, w in eggs:
            o.hide_render = after
            lag = 0.12 * math.exp(-max(0, t - 16.2) * 1.9) * math.cos((t - 16.2) * 9) * (t > 15.6) * (sweep_s < 0)
            o.location = base + V((0.05 * math.sin(clock * 1.7 + w[0]), lag + 0.04 * math.sin(clock * 2.3 + w[1]), 0.05 * math.sin(clock * 1.3 + w[2])))
            o.rotation_quaternion = Matrix.Rotation(0.09 * math.sin(clock * 1.5 + w[1]), 4, (math.cos(w[0]), math.sin(w[0]), 0.3)).to_quaternion() @ face
        bpy.context.view_layer.update()
        hold, left = pivot.matrix_world.copy(), 0
        out = hold.to_3x3() @ V((0, 1, 0))
        for y, o in zip(young, crowd):
            o.hide_render = not after
            if not after:
                continue
            q = t - y["go"]
            on, edge = hold @ y["on"], hold @ y["edge"] + out * 0.7
            land = V((*y["land"], ground(*y["land"]) + 0.62))
            upward, walked = out, max(0, q) * 9
            if q < y["move"]:  # Along the flap to its lip
                left += 1
                place_, go = on.lerp(edge, ease(q / y["move"])), edge - on
            elif q < y["move"] + 0.45:  # Down to the stones
                k = ease((q - y["move"]) / 0.45)
                place_, go, upward = edge.lerp(land, k) + V((0, 0, 1.3 * math.sin(math.pi * k))), land - edge, out.lerp(V((0, 0, 1)), k)
            else:  # And away, with a rest on the way for some
                s, way = q - y["move"] - 0.45, y["end"] - y["land"]
                rest_ = 0.5 + y["stop"] * 1.6
                s = s if y["stop"] > 0.6 else min(s, rest_) + max(0, s - rest_ - 0.5)
                far = min(1, s * y["pace"] / way.length)
                bow = y["wander"] * 9 * math.sin(math.pi * far)
                xy = y["land"] + way * far + V((-way.y, way.x)).normalized() * bow
                place_ = V((*xy, ground(*xy) + 0.62 * y["size"]))
                go, upward = V((*way, 0)) + V((-way.y, way.x, 0)).normalized() * y["wander"] * 28 * math.cos(math.pi * far), V((0, 0, 1))
                walked = s * y["pace"] if far < 1 else 0
            upward = upward.normalized()
            ahead = go - upward * go.dot(upward)
            ahead = ahead.normalized() if ahead.length > 0.01 else V((0, -1, 0))
            turn = y["turn"] * (1 - ease(q / 0.3)) + (0.7 if y["wander"] > 0 else -0.7)  # Crabs go half sideways
            ahead = Matrix.Rotation(turn, 3, upward) @ ahead
            o.location, o.scale = place_, (y["size"],) * 3
            o.rotation_quaternion = Matrix((upward.cross(-ahead) * -1, -ahead, upward)).transposed().to_quaternion()
            o.data = steps_[int(walked * 1.6 + y["step"] * 4) % 4]

        path = first if t < AFTER else then
        spot = lambda j: V([track([(q[0], q[j][i]) for q in path], t) for i in range(3)])
        eye, look_at = spot(1), spot(2)
        cam.location, cam.rotation_euler = eye, (look_at - eye).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens, cam.data.dof.aperture_fstop = track([(q[0], q[3]) for q in path], t) * 1.5, track([(q[0], q[4]) for q in path], t)
        cam.data.sensor_fit, cam.data.sensor_height, cam.data.dof.use_dof = "VERTICAL", 36, True
        front = V((at.x, at.y - 16, min(max(eye.z, W), floor_ + 30))) if eye.z > W or abs(t - 12) < 1 else look_at
        cam.data.dof.focus_distance = max(10, (front - eye).length)
        if sweep_s >= 0:
            eye, look_at, lens, focus = swept(sweep_s)
            cam.location, cam.rotation_euler = eye, (look_at - eye).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = lens, 0.22, focus
        for o in forest:
            o.hide_render = 14 < t < 25
        glow.visible_glossy = sweep_s >= 0
        glow.data.energy = 26000 if sweep_s >= 0 else 0
        shade = track([(0, 0), (23.0, 0), (24.4, 1), (31.4, 1), (33.4, 0), (LONG_S, 0)], t)
        card.location = (SPOT.x + (560 if t < 28 else -560) * (1 - shade) * 1.7, SPOT.y - 40, W + 165)
        light = 1 - 0.50 * shade
        under = ease((W + 6 - eye.z) / 12)
        bright.default_value, sun.data.energy, dapple.data.energy = 2.0, 2.2, (1.2 if sweep_s >= 0 else 5.0) * under * light
        for o, power in lamps:
            o.data.energy = power * under * (1 - 0.55 * shade) * (1.7 if sweep_s >= 0 else 1)
            o.visible_glossy = sweep_s >= 0  # Wet highlights; elsewhere the lamps would show in the water's mirror
        move_water(clock, light)
        for i, sway in enumerate(reeds):
            sway.value = 0.6 * math.sin(t * 1.8 + i) + 0.3 * math.sin(t * 0.74 + 2 * i)
        for o, base, w in motes:
            o.location = base + V((3 * math.sin(clock * 0.3 + w) + 1.6 * clock - 20, 2 * math.sin(clock * 0.23 + 2 * w), 1.5 * math.sin(clock * 0.4 + 3 * w)))
        return dict(eye=round(eye.z - W, 2), left=left, back=round(root.location.z + (low_top - high) * (1 - d) + (high_top - up[1]) * d - W, 1))

    return pose


def render(pose):
    mode = ARGS[0]
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.fps, r.use_persistent_data = "CYCLES", 1080, 1920, FPS, True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    c = scene.cycles
    c.device, c.use_denoising, c.denoiser, c.denoising_use_gpu = "GPU", True, "OPENIMAGEDENOISE", True
    c.max_bounces, c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces, c.sample_clamp_indirect = 12, 10, 16, 0, 6
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    if mode == "still":
        size, samples, frames = int(ARGS[1]), int(ARGS[2]), [int(q) for q in ARGS[3:]]
    else:
        frames, size, samples = range(int(ARGS[1]), int(ARGS[2]) + 1), int(ARGS[3]), int(ARGS[4])
    r.resolution_percentage, c.samples = size, samples
    out = OUT / f"river_{mode}"
    out.mkdir(exist_ok=True)
    log = out / "notes.jsonl"
    known = {json.loads(q)["frame"] for q in log.read_text().splitlines()} if log.exists() else set()
    for f in frames:
        path = out / f"{f:04d}.png"
        done = mode != "still" and path.exists() and "again" not in ARGS
        if done and f in known:
            continue
        began = time.time()
        scene.frame_set(f)
        note = pose((f - 1) / FPS)
        with log.open("a") as q:
            q.write(json.dumps(dict(frame=f, **note)) + "\n")
        if done:
            continue
        r.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, round(time.time() - began, 1), "s", note, flush=True)


render(build())

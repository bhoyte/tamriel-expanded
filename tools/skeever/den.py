"""The real cellar, tunnel and nest for the Skeever film. Free and local; everything is made here, no game files.

This file is run by others (see stills.py): it needs ARGS and builds the set into the open scene.
It keeps the approved grey layout (graybox.py: sizes, path, bowl, lights) and replaces every surface.
"""

from pathlib import Path

HERE = Path(__file__).resolve()
exec(compile((HERE.parent / "graybox.py").read_text(encoding="utf-8").split("# The family\n")[0], "graybox.py", "exec"))
GONE = ("Floor", "Under", "Wall", "Smeared stones", "Slipped stone", "Bowl", "Strands", "Stones in the earth", "Scrap", "Barrel", "Hoop", "Thrown earth", "Clods", "Loose strands", "Root", "Collar", "Far end")
for o in [o for o in scene.objects if o.name.split(".")[0] in GONE]:
    bpy.data.objects.remove(o)
luck = np.random.default_rng(21)
soft = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1))


def bumps(p, size, layers=4, seed=0):
    """Smooth random relief, about -1 to 1, for many points at once."""
    p, total, much = np.asarray(p, float) / size + seed * 17.31, 0.0, 1.0
    for _ in range(layers):
        cell = np.floor(p).astype(np.int64)
        f = p - cell
        u = f * f * f * (f * (f * 6 - 15) + 10)
        value = 0
        for i in range(8):
            c = np.array([i & 1, i >> 1 & 1, i >> 2 & 1])
            q = cell + c
            h = (q[:, 0] * 374761393 + q[:, 1] * 668265263 + q[:, 2] * 2147483647 % 1000003) & 0xFFFFFFFF
            h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
            h ^= h >> 16
            a, z = (h & 0xFFFF) / 65535 * 2 * pi, (h >> 16) / 65535 * 2 - 1
            s = np.sqrt(1 - z * z)
            d = f - c
            value = value + np.prod(np.where(c, u, 1 - u), 1) * (s * np.cos(a) * d[:, 0] + s * np.sin(a) * d[:, 1] + z * d[:, 2])
        total, much, p = total + value * much * 1.6, much * 0.5, p * 2.03 + 5.7
    return total


def build(name, v, f, material, smooth=True, **layers):
    """A mesh from arrays, with one number or colour per point."""
    d = bpy.data.meshes.new(name)
    v, f = np.asarray(v, "f4"), np.asarray(f, "i4")
    n, k = f.shape
    d.vertices.add(len(v)), d.loops.add(n * k), d.polygons.add(n)
    d.vertices.foreach_set("co", v.ravel()), d.loops.foreach_set("vertex_index", f.ravel())
    d.polygons.foreach_set("loop_start", np.arange(0, n * k, k, "i4"))
    d.update(calc_edges=True)
    for key, a in layers.items():
        a = np.asarray(a, "f4")
        if a.ndim == 1:
            d.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", a)
        else:
            d.attributes.new(key, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.ravel())
    d.materials.append(material)
    if smooth:
        d.shade_smooth()
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    return o


class Look:
    """A small helper for building materials out of noise."""

    def __init__(self, name, rough=0.8):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.N = self.m.node_tree
        self.s = self.N.nodes["Principled BSDF"]
        self.s.inputs["Roughness"].default_value = rough
        self.at = self.add("ShaderNodeNewGeometry").outputs["Position"]
        self.normal = None

    def add(self, kind, **settings):
        n = self.N.nodes.new(kind)
        for k, v in settings.items():
            setattr(n, k, v)
        return n

    def join(self, a, b):
        self.N.links.new(a, b)

    def value(self, name, what="Fac"):
        return self.add("ShaderNodeAttribute", attribute_name=name).outputs[what]

    def math(self, how, a, b=0.0, c=0.0):
        n = self.add("ShaderNodeMath", operation=how)
        for k, q in enumerate((a, b, c)):
            if isinstance(q, (int, float)):
                n.inputs[k].default_value = q
            else:
                self.join(q, n.inputs[k])
        return n.outputs[0]

    def noise(self, size, detail=6, rough=0.55, stretch=None, at=None, twist=0.0):
        n = self.add("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = 1 / size, detail, rough, twist
        at = at or self.at
        if stretch:
            q = self.add("ShaderNodeVectorMath", operation="MULTIPLY")
            q.inputs[1].default_value = stretch
            self.join(at, q.inputs[0])
            at = q.outputs[0]
        self.join(at, n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(self, x, *stops):
        n = self.add("ShaderNodeValToRGB")
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for q, (p, c) in zip(e, stops):
            q.position, q.color = p, (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        self.join(x, n.inputs[0])
        return n.outputs[0]

    def mix(self, k, a, b, how="MIX"):
        n = self.add("ShaderNodeMix", data_type="RGBA", blend_type=how)
        for q, x in zip((n.inputs[0], n.inputs[6], n.inputs[7]), (k, a, b)):
            if isinstance(x, (int, float)):
                q.default_value = x
            elif isinstance(x, tuple):
                q.default_value = (*x, 1)
            else:
                self.join(x, q)
        return n.outputs[2]

    def bump(self, height, deep):
        n = self.add("ShaderNodeBump")
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = 1.0, deep
        self.join(height, n.inputs["Height"])
        if self.normal:
            self.join(self.normal, n.inputs["Normal"])
        self.normal = n.outputs[0]

    def done(self, colour, rough=None):
        self.join(colour, self.s.inputs["Base Color"])
        if rough is not None:
            self.join(rough, self.s.inputs["Roughness"])
        if self.normal:
            self.join(self.normal, self.s.inputs["Normal"])
        return self.m


def stone_look(name, dark, pale, damp):
    k = Look(name)
    each, smear = k.value("each"), k.value("smear")
    shift = k.add("ShaderNodeVectorMath", operation="ADD")  # Every stone gets its own piece of the pattern
    many = k.math("MULTIPLY", each, 900.0)
    k.join(k.at, shift.inputs[0]), k.join(many, shift.inputs[1])
    at = shift.outputs[0]
    broad, fine, grit = k.noise(16, 8, 0.62, at=at, twist=0.6), k.noise(2.2, 8, 0.65, at=at), k.noise(0.35, 4, 0.6, at=at)
    tone = k.ramp(broad, (0.30, dark), (0.52, tuple(0.5 * (a + b) for a, b in zip(dark, pale))), (0.74, pale))
    tone = k.mix(0.55, tone, k.ramp(fine, (0.32, 0.35), (0.66, 1.0)), "MULTIPLY")
    tone = k.mix(0.6, tone, k.ramp(each, (0.0, 0.55), (1.0, 1.25)), "MULTIPLY")
    pits = k.ramp(k.noise(0.8, 5, 0.65, at=at, twist=1.5), (0.27, 0.0), (0.46, 1.0))
    tone = k.mix(0.35, tone, pits, "MULTIPLY")
    lichen = k.ramp(k.noise(5.5, 9, 0.72, at=at, twist=0.9), (0.56, 0.0), (0.68, 1.0))
    tone = k.mix(k.math("MULTIPLY", lichen, 0.35), tone, (0.20, 0.19, 0.155))
    tone = k.mix(k.math("MULTIPLY", smear, 0.85), tone, (0.012, 0.010, 0.009))
    wet = k.ramp(k.noise(34, 5, 0.6), (0.46 - damp, 0.0), (0.60 - damp, 1.0))
    tone = k.mix(k.math("MULTIPLY", wet, 0.55), tone, (0.012, 0.013, 0.013))
    k.bump(broad, 1.6), k.bump(fine, 0.75), k.bump(pits, 0.14), k.bump(grit, 0.10)
    rough = k.math("SUBTRACT", k.math("MULTIPLY_ADD", fine, 0.35, 0.62), k.math("MULTIPLY", k.math("MAXIMUM", wet, smear), 0.42))
    return k.done(tone, rough)


def earth_look(name, dark, pale, damp=0.0):
    k = Look(name)
    broad, clod, grit = k.noise(20, 7, 0.6, twist=0.8), k.noise(3.2, 9, 0.68), k.noise(0.45, 5, 0.65)
    tone = k.ramp(broad, (0.32, dark), (0.70, pale))
    tone = k.mix(0.75, tone, k.ramp(clod, (0.30, 0.25), (0.62, 1.1)), "MULTIPLY")
    tone = k.mix(0.35, tone, k.ramp(grit, (0.35, 0.3), (0.65, 1.4)), "MULTIPLY")
    k.bump(clod, 1.5), k.bump(grit, 0.16)
    return k.done(tone, k.ramp(broad, (0.35, 0.50 - damp), (0.6, 0.93)))


PAVING, BLOCKS = stone_look("Flagstone", (0.040, 0.038, 0.035), (0.150, 0.138, 0.120), 0.02), stone_look("Wall stone", (0.045, 0.042, 0.038), (0.165, 0.148, 0.125), -0.02)
SOIL, DUG, MORTAR = earth_look("Soil", (0.022, 0.015, 0.010), (0.085, 0.056, 0.036), 0.15), earth_look("Dug earth", (0.050, 0.031, 0.019), (0.150, 0.096, 0.058)), earth_look("Old mortar", (0.055, 0.047, 0.038), (0.155, 0.135, 0.108))

# One worn block, made once: a cube cut finely near its edges, then rounded, chipped and set at its own angle
b = bmesh.new()
bmesh.ops.create_cube(b, size=2)
bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=15, use_grid_fill=True)
CUBE = np.array([q.co for q in b.verts])
CUBE = np.sign(CUBE) * (1 - (1 - np.abs(CUBE)) ** 1.55)
SIDES = np.array([[q.index for q in face.verts] for face in b.faces])
b.free()


class Masonry:
    def __init__(self):
        self.v, self.f, self.each, self.smear, self.n = [], [], [], [], 0

    def lay(self, at, half, edge=1.7, wear=0.55, turn=(0, 0, 0), flat=False):
        half, me = np.array(half, float), luck.random()
        p = CUBE * half
        chip = edge * (1 + 1.3 * np.clip(bumps(p + me * 500, 7, 3) + 0.05, 0, 1)) + 0.001
        chip = np.minimum(chip, half.min() * 0.75)[:, None]
        core = np.clip(p, -(half - chip), half - chip)
        n = p - core
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        p = core + n * chip
        push = wear * (1.1 * bumps(p + me * 900, 13, 5) + 0.35 * bumps(p + me * 300, 3, 3))
        if flat:  # Trodden on: the top stays nearly level
            push = np.where(n[:, 2] > 0.5, push * 0.55, push)
        p = p + n * push[:, None]
        p = p @ np.array(Euler(turn).to_matrix()).T + np.array(at)
        self.v.append(p), self.f.append(SIDES + self.n), self.each.append(np.full(len(p), me))
        self.n += len(p)

    def set(self, name, material, smear=None):
        v = np.concatenate(self.v)
        return build(name, v, np.concatenate(self.f), material, each=np.concatenate(self.each), smear=smear(v) if smear else np.zeros(len(v)))


paving, y = Masonry(), 4.0
while y > -430:  # Flagstones, no two courses alike
    deep, x = luck.uniform(24, 40), -250 + luck.uniform(-30, 0)
    while x < 250:
        wide = luck.uniform(24, 58)
        paving.lay((x + wide / 2, y - deep / 2, -3.6 + luck.uniform(-0.5, 0.25)), (wide / 2 - luck.uniform(0.35, 0.9), deep / 2 - luck.uniform(0.35, 0.9), 3.6), 1.1, 0.42, (luck.normal(0, 0.008), luck.normal(0, 0.008), luck.normal(0, 0.012)), True)
        x += wide
    y -= deep
paving.set("Flagstones", PAVING, lambda v: 0.55 * np.exp(-((v[:, 0] / 13) ** 2)) * soft(-150, -10, v[:, 1]))  # Her beaten track
n = 260
gx, gy = [a.ravel() for a in np.meshgrid(np.linspace(-250, 250, n), np.linspace(-430, 8, n))]
low = np.c_[gx, gy, np.zeros(n * n)]
low[:, 2] = -1.5 + 0.7 * bumps(low, 18, 3) + 0.25 * bumps(low, 3, 3)
grid = lambda n, m: np.array([(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(n - 1) for i in range(m - 1)])
build("Joints", low, grid(n, n), SOIL)

courses, z, row = Masonry(), 0.0, 0
while z < 330:
    high = (13, 14.5)[row] if row < 2 else 17 if row == 2 else luck.uniform(15, 27)
    for side in (1, -1):
        x = HOLE + 0.4 if row < 2 else 27 if row == 2 else 0 if side > 0 else 0
        while x < 250:
            wide = luck.uniform(20, 46)
            split = row > 2 and luck.random() < 0.18  # Two thin stones in place of a thick one
            for q in range(2 if split else 1):
                h = high / (2 if split else 1)
                courses.lay((side * (x + wide / 2), 9 + luck.uniform(-2.2, 1.8), z + h * (q + 0.5)), (wide / 2 - luck.uniform(0.4, 1.0), 9, h / 2 - luck.uniform(0.35, 0.9)), 2.0, 1.15, (luck.normal(0, 0.02), luck.normal(0, 0.018), luck.normal(0, 0.03)))
            x += wide
    z += high
    row += 1
GREASE = lambda v: soft(17.5, 11, np.hypot(v[:, 0], v[:, 2] - 13)) * (0.65 + 0.5 * np.clip(bumps(v, 5, 3), -1, 1))
for q in range(-6, 7):  # The far side of the cellar, only ever seen through the hole
    for w in range(7):
        courses.lay((q * 46 + 23 * (w % 2), -452, 14 + w * 28), (22.4, 9, 13.4), 2.5, 1.6)
courses.set("Courses", BLOCKS, lambda v: np.clip(GREASE(v), 0, 1))
slipped = Masonry()
slipped.lay((1, 5.2, 32.2), (27, 11, 5.4), 1.8, 1.0, (0, 0.14, 0.02))
slipped.set("Slipped", BLOCKS, lambda v: np.clip(GREASE(v) * 1.2, 0, 1))
o = bpy.data.objects["Mortar"]  # Bring the bedding up behind the faces, clear of the hole
v = np.empty(len(o.data.vertices) * 3)
o.data.vertices.foreach_get("co", v)
v = v.reshape(-1, 3)
far = np.hypot(v[:, 0], v[:, 2] - 11.5)
v[:, 1] -= 6.2 * soft(17, 24, far) + 0.8 * bumps(v, 9, 3)
o.data.vertices.foreach_set("co", v.ravel())
o.data.materials.clear(), o.data.materials.append(MORTAR)

# The dug earth
o = bpy.data.objects["Den"]
m = o.modifiers.new("Finer", "SUBSURF")
m.subdivision_type, m.levels = "SIMPLE", 1
d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
o.modifiers.clear()
o.data = d
v, nv = np.empty(len(d.vertices) * 3), np.empty(len(d.vertices) * 3)
d.vertices.foreach_get("co", v), d.vertices.foreach_get("normal", nv)
v, nv = v.reshape(-1, 3), nv.reshape(-1, 3)
way = soft(94, 80, v[:, 1])  # The tunnel is rubbed smooth by her body; the chamber stays rough
under = soft(-0.2, -0.7, np.where(np.abs(nv[:, 2]) > 0, -np.abs(nv[:, 2]), 0)) * way
claw = 0.30 * np.abs(bumps(v * (1, 0.22, 1), 1.6, 2)) * way * (1 - under)  # Scratches run along the way she dug
v += nv * ((0.75 - 0.45 * way) * bumps(v, 4.5, 4, 3) + (0.30 - 0.15 * way) * bumps(v, 1.3, 3, 5) + claw)[:, None]
d.vertices.foreach_set("co", v.ravel())
d.update()
d.materials.clear(), d.materials.append(DUG)
v = np.array([(r * math.cos(a), y, (11.5 if k == 0 else mid(y)) + r * math.sin(a)) for k, (y, r) in enumerate(COLLAR) for a in np.linspace(0, 2 * pi, 96, endpoint=False)])
v += 0.5 * np.c_[bumps(v, 4, 3, 1), np.zeros(len(v)), bumps(v, 4, 3, 2)]
build("Lip", v, [(k * 96 + j, k * 96 + (j + 1) % 96, (k + 1) * 96 + (j + 1) % 96, (k + 1) * 96 + j) for k in range(11) for j in range(96)], DUG)

STUB8 = [np.array(q) for q in ball(12)]


def pebbles(name, spots, sizes, material):
    v, f, each = [], [], []
    for i, (p, s) in enumerate(zip(spots, sizes)):
        q = STUB8[0] * s * luck.uniform(0.6, 1.1, 3)
        v.append(q * (1 + 0.30 * bumps(q + i * 31.7, s * 1.1, 3))[:, None] @ np.array(Euler(luck.uniform(0, 6, 3)).to_matrix()) + p)
        f.append(STUB8[1] + i * len(q)), each.append(np.full(len(q), luck.random()))
    each = np.concatenate(each)
    return build(name, np.concatenate(v), np.concatenate(f), material, each=each, smear=0 * each)


mids, room = np.array([q.center[:] for q in d.polygons]), np.array(ROOM)
near_way = (mids[:, 1] < 88) & ((mids[:, 2] < np.array([mid(q) for q in mids[:, 1]]) + 5) | (np.abs(mids[:, 0]) > 9))
bed = np.nonzero(near_way | ((mids[:, 1] > 100) & (mids[:, 2] > 10)))[0]
q = luck.choice(bed, 420)
pebbles("Stones in the wall", mids[q] + 0.25 * (mids[q] - np.c_[0 * q, mids[q][:, 1], [mid(w) for w in mids[q][:, 1]]]) / 14, 0.2 + 1.5 * luck.random(420) ** 3.5, earth_look("Small stones", (0.060, 0.048, 0.037), (0.180, 0.150, 0.120)))

# What she has thrown out
n = 220
gx, gy = [a.ravel() for a in np.meshgrid(np.linspace(-66, 66, n), np.linspace(-84, 13, n))]
rise = lambda x, y: (7.0 * np.exp(-((x / 24) ** 2) - ((y + 17) / 16) ** 2) + 1.4 * np.exp(-((x / 40) ** 2) - ((y + 20) / 26) ** 2)) * (1 - 0.75 * np.exp(-((x / 11) ** 2)))
v = np.c_[gx, gy, np.zeros(n * n)]
v[:, 2] = -1.0 + rise(gx, gy) * (1 + 0.35 * bumps(v, 7, 4)) + 0.32 * bumps(v, 2.4, 4, 2)
build("Thrown out", v, grid(n, n), DUG)
x, y = luck.normal(0, 27, 900), -8 - np.abs(luck.normal(0, 26, 900))
s = 0.18 + 1.25 * luck.random(900) ** 4
pebbles("Crumbs", np.c_[x, y, np.maximum(0, rise(x, y) - 1) + s * 0.4], s, DUG)

# Straw: real stalks with a bend in them, every one its own colour
k = Look("Straw stalk", 0.42)
each = k.value("each")
tone = k.ramp(each, (0.0, (0.070, 0.050, 0.028)), (0.35, (0.185, 0.140, 0.075)), (0.75, (0.33, 0.265, 0.145)), (1.0, (0.46, 0.39, 0.235)))
tone = k.mix(0.5, tone, k.ramp(k.noise(1.3, 4), (0.3, 0.45), (0.65, 1.1)), "MULTIPLY")
k.bump(k.noise(0.12, 2), 0.02)
STALK = k.done(tone)
STALK.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.12


def stalks(name, at, along, up, long, thick, material=STALK, droop=0.10):
    """Bent tubes, five sides each. at, along and up have one row per stalk."""
    N, R, K = len(at), 7, 5
    along = along / np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(along, up)
    side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    lift = np.cross(side, along)
    t = np.linspace(-0.5, 0.5, R)
    kink, where, bow, curl = luck.normal(0, 0.10, N) * (luck.random(N) < 0.35), luck.uniform(-0.3, 0.3, N), luck.normal(0, droop, N), luck.normal(0, 0.10, N)
    rise = bow[:, None] * (0.25 - t**2) * 4 * 0.5 + kink[:, None] * np.maximum(0, 0.3 - np.abs(t - where[:, None]))
    mid_line = at[:, None] + (along[:, None] * t[None, :, None] + lift[:, None] * rise[..., None] + side[:, None] * (curl[:, None] * (0.25 - t**2) * 2)[..., None]) * long[:, None, None]
    a = np.arange(K) * 2 * pi / K
    fat = (thick[:, None] * (1 - 0.35 * (t + 0.5)))[..., None, None]
    squash = luck.uniform(0.35, 1.0, N)[:, None, None, None]  # Many are trodden flat
    ring = mid_line[:, :, None] + fat * (side[:, None, None] * np.cos(a)[None, None, :, None] + lift[:, None, None] * np.sin(a)[None, None, :, None] * squash)
    one = np.array([(r * K + j, r * K + (j + 1) % K, (r + 1) * K + (j + 1) % K, (r + 1) * K + j) for r in range(R - 1) for j in range(K)])
    f = (one[None] + (np.arange(N) * R * K)[:, None, None]).reshape(-1, 4)
    return build(name, ring.reshape(-1, 3), f, material, each=np.repeat(np.clip(luck.normal(0.55, 0.24, N), 0, 1), R * K))


def heap(count, r0, r1, deep, long, thick, turn, name, material=STALK, front=1.0):
    """Stalks laid round the bowl, as an animal turning in it would press them."""
    r, a = np.sqrt(luck.uniform(r0**2, r1**2, count)), luck.uniform(0, 2 * pi, count)
    x, y = r * np.cos(a), ROOM.y + r * np.sin(a)
    keep = luck.random(count) < np.where(y < ROOM.y - 16, front, 1)
    x, y, a, r, count = x[keep], y[keep], a[keep], r[keep], int(keep.sum())
    height = lambda x, y: np.array([bowl_height(p, q) for p, q in zip(x, y)])
    z = height(x, y)
    e = 0.6
    up = np.c_[-(height(x + e, y) - z) / e, -(height(x, y + e) - z) / e, np.ones(count)]
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    head = a + pi / 2 + luck.normal(0, turn, count)
    along = np.c_[np.cos(head), np.sin(head), luck.normal(0, 0.12, count)]
    along -= up * (along * up).sum(1, keepdims=True)
    return stalks(name, np.c_[x, y, z] + up * luck.uniform(0, deep, count)[:, None], along, up, luck.uniform(*long, count), luck.uniform(*thick, count), material)


n = 110
v = np.array([(r * math.cos(a), ROOM.y + r * math.sin(a), 0) for r in np.linspace(0, 42, n) for a in np.linspace(0, 2 * pi, n, endpoint=False)])
v[:, 2] = [bowl_height(x, y) for x, y, _ in v]
v[:, 2] += 0.7 * bumps(v, 7, 4) - 0.3
build("Bed", v, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(n - 1) for j in range(n)], earth_look("Matted straw", (0.030, 0.019, 0.009), (0.105, 0.068, 0.028)))
heap(30000, 0, 41, 2.0, (3, 11), (0.035, 0.085), 0.60, "Woven straw", front=0.55)
heap(4200, 22, 41, 3.6, (6, 15), (0.045, 0.095), 0.95, "Loose rim", front=0.12)
k = Look("Shreds", 0.9)
SHRED = k.done(k.ramp(k.value("each"), (0.0, (0.10, 0.075, 0.050)), (0.5, (0.27, 0.205, 0.135)), (1.0, (0.44, 0.37, 0.27))))
heap(26000, 0, 27, 1.5, (1.8, 5.5), (0.022, 0.050), 1.3, "Chewed lining", SHRED)
q = luck.choice(np.nonzero((mids[:, 1] > 96) & (mids[:, 2] > -8) & (mids[:, 2] < 16))[0], 700)  # A few stalks caught in the walls
out = room - mids[q]
out /= np.linalg.norm(out, axis=1, keepdims=True)
stalks("Caught straw", mids[q] + out * 0.7, luck.normal(size=(700, 3)) * (1, 1, 0.35) + out * 0.15, out, luck.uniform(2.5, 8, 700), luck.uniform(0.04, 0.085, 700), droop=0.45)
count = 420  # Dropped along her way
y = np.r_[luck.uniform(8, 92, 150), -4 - np.abs(luck.normal(0, 34, 270))]
x = np.r_[luck.normal(0, 4.5, 150), luck.normal(0, 21, 270)]
z = np.array([floor(q) + 0.5 + 0.03 * p * p if q > 0 else max(0, rise(p, q) - 0.8) + 0.35 for p, q in zip(x, y)])
a = luck.uniform(0, 2 * pi, count)
stalks("Dropped straw", np.c_[x, y, z], np.c_[np.cos(a), np.sin(a), luck.normal(0, 0.07, count)], np.tile((0.0, 0, 1), (count, 1)), luck.uniform(5, 17, count), luck.uniform(0.07, 0.15, count))
count = 34  # Hanging from the slipped stone, stirred by the draught
x = luck.choice((-1, 1), count) * luck.uniform(2, 13, count)
stalks("Hanging straw", np.c_[x, luck.uniform(-4, 1, count), 25.0 - 0.02 * x * x + 0.14 * x], np.c_[luck.normal(0, 0.45, count), luck.normal(-0.2, 0.3, count), -np.ones(count)], np.tile((0.0, -1, 0), (count, 1)), luck.uniform(5, 10, count), luck.uniform(0.045, 0.09, count), droop=0.55)

# Chewed sacking and wool, crumpled into the bowl
weave = Look("Sacking", 0.95)
threads = weave.add("ShaderNodeTexWave", bands_direction="X")
threads.inputs["Scale"].default_value, threads.inputs["Distortion"].default_value = 2.4, 2.5
weave.join(weave.at, threads.inputs["Vector"])
weave.bump(threads.outputs["Fac"], 0.08), weave.bump(weave.noise(0.5, 5), 0.12)
CLOTH = weave.done(weave.mix(0.6, weave.ramp(weave.value("each"), (0.0, (0.095, 0.050, 0.042)), (0.5, (0.075, 0.082, 0.090)), (1.0, (0.150, 0.120, 0.078))), weave.ramp(weave.noise(3, 5), (0.3, 0.35), (0.7, 1.15)), "MULTIPLY"))
for i in range(11):
    n, a, r = 40, luck.uniform(-0.3, pi + 0.3), luck.uniform(19, 33)
    gx, gy = [q.ravel() for q in np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))]
    size = luck.uniform(4, 7.5)
    ragged = 1 + 0.25 * bumps(np.c_[np.sign(gx) * 0 + gx * 3, gy * 3, gx * 0], 1, 3, i + 3)
    p = np.c_[gx * size * ragged, gy * size * 0.7 * ragged, 0 * gx]
    crumple = 1.5 * np.abs(bumps(p, 3.2, 4, i)) + 0.5 * np.abs(bumps(p, 1.1, 2, i))
    c, s = math.cos(a + 1), math.sin(a + 1)
    x, y = r * math.cos(a) + c * p[:, 0] * 0.8 - s * p[:, 1] * 0.8, ROOM.y + r * math.sin(a) + s * p[:, 0] * 0.8 + c * p[:, 1] * 0.8
    build("Sacking", np.c_[x, y, np.array([bowl_height(u, w) for u, w in zip(x, y)]) + 1.0 + crumple - 1.6 * soft(0.6, 1.0, np.maximum(np.abs(gx), np.abs(gy)))], grid(n, n), CLOTH, each=np.full(n * n, luck.random()))

# Fine roots through the roof
count = 240
bed = np.nonzero(((mids[:, 1] > 98) & (mids[:, 2] > 20)) | ((mids[:, 1] < 88) & (np.abs(mids[:, 0]) > 7) & (mids[:, 2] > np.array([mid(q) for q in mids[:, 1]]) + 6)))[0]
q = luck.choice(bed, count)
long = np.where(mids[q][:, 1] > 98, luck.uniform(3, 11, count), luck.uniform(1.5, 4, count))
down = np.c_[luck.normal(0, 0.35, (count, 2)), -np.ones(count)]
ROOT = Look("Root", 0.8)
ROOT = ROOT.done(ROOT.ramp(ROOT.noise(2, 4), (0.3, (0.050, 0.030, 0.018)), (0.7, (0.17, 0.115, 0.070))))
stalks("Roots", mids[q] + down * long[:, None] * 0.45, down, np.tile((0.0, 1, 0), (count, 1)), long, luck.uniform(0.02, 0.09, count) * np.sqrt(long / 5), ROOT, 0.75)

# Barrels: staves, hoops and age
k = Look("Oak", 0.6)
line, each = k.value("grain", "Vector"), k.value("each")
grain, broad = k.noise(0.9, 8, 0.65, (1, 1, 0.045), line, 0.4), k.noise(9, 5, 0.6, (1, 1, 0.3), line)
tone = k.ramp(grain, (0.30, (0.030, 0.018, 0.010)), (0.55, (0.105, 0.062, 0.032)), (0.75, (0.185, 0.118, 0.066)))
tone = k.mix(0.65, tone, k.ramp(each, (0.0, 0.55), (1.0, 1.2)), "MULTIPLY")
tone = k.mix(0.6, tone, k.ramp(broad, (0.32, 0.30), (0.65, 1.1)), "MULTIPLY")
tone = k.mix(k.value("raw"), tone, (0.30, 0.19, 0.095))
k.bump(grain, 0.35)
OAK = k.done(tone, k.ramp(broad, (0.35, 0.45), (0.65, 0.85)))
k = Look("Old iron", 0.5)
k.s.inputs["Metallic"].default_value = 0.6
rust = k.noise(4, 9, 0.7)
k.bump(k.noise(0.8, 6), 0.12)
RUST = k.done(k.ramp(rust, (0.38, (0.050, 0.048, 0.046)), (0.55, (0.095, 0.042, 0.018)), (0.72, (0.16, 0.070, 0.026))), k.ramp(rust, (0.4, 0.40), (0.6, 0.9)))


def cask(at, high=82, wide=27, gnawed=None):
    staves, per, rows = int(luck.integers(18, 23)), 12, 60
    around = staves * per
    j, i = np.meshgrid(np.arange(around), np.arange(rows + 1))
    j, i = j.ravel(), i.ravel()
    a, h = 2 * pi * j / around, i / rows
    which, across = j // per, (j % per) / per - 0.5
    tone, stick, long = luck.random(staves), luck.normal(0, 0.12, staves), luck.normal(0, 0.35, staves)
    r = wide * (0.82 + 0.18 * np.sin(pi * h)) + stick[which] - 0.55 * np.exp(-(((0.5 - np.abs(across)) / 0.05) ** 2)) + 0.10 * np.cos(across * pi)
    p = np.c_[r * np.cos(a), r * np.sin(a), high * h + long[which] * (h > 0.99)]
    r_in = 0.30 * bumps(p * (1, 1, 0.12), 2.2, 4, wide)
    raw = np.zeros(len(p))
    if gnawed is not None:  # Skeever teeth, low on the side that faces the hole
        off = np.abs((a - gnawed + pi) % (2 * pi) - pi) * wide
        bite = soft(9.5, 5.5, off + 0.5 * p[:, 2] + 3.5 * bumps(p, 3.5, 3))
        r_in -= bite * (2.2 + 1.2 * bumps(p, 1.2, 3))
        raw = bite * 0.8
    p[:, :2] += np.c_[np.cos(a), np.sin(a)] * r_in[:, None]
    turn = luck.uniform(0, 6)
    f = np.array([(q * around + w, q * around + (w + 1) % around, (q + 1) * around + (w + 1) % around, (q + 1) * around + w) for q in range(rows) for w in range(around)])
    build("Cask", p + np.array(at), f, OAK, each=tone[which], raw=raw, grain=np.c_[a * wide + turn * 40, which * 13.0, p[:, 2]])
    n = 40  # Its head, a little below the rim
    gx, gy = [q.ravel() for q in np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))]
    s = np.maximum(np.abs(gx), np.abs(gy)) / np.maximum(np.hypot(gx, gy), 1e-9)
    x, y = gx * s * wide * 0.80, gy * s * wide * 0.80
    build("Cask head", np.c_[x, y, np.full(n * n, high - 3.0) - 0.4 * (np.abs(x / 7 % 1 - 0.5) > 0.46)] + np.array(at), grid(n, n), OAK, each=(np.floor(x / 7) * 0.37) % 1, raw=0 * x, grain=np.c_[x, np.floor(x / 7) * 11, y])
    for h in (0.07, 0.24, 0.74, 0.92):
        ring, base = 96, wide * (0.82 + 0.18 * math.sin(pi * h)) + 0.35
        prof = np.array([(-2.1, -0.4), (-2.0, 0.55), (0, 0.75), (2.0, 0.55), (2.1, -0.4)])
        t = np.linspace(0, 2 * pi, ring, endpoint=False)
        slope = wide * 0.18 * pi * math.cos(pi * h) / high
        v = np.array([((base + q + slope * w) * math.cos(u), (base + q + slope * w) * math.sin(u), high * h + w) for w, q in prof for u in t])
        v += 0.12 * np.c_[bumps(v, 5, 3, 1), bumps(v, 5, 3, 2), bumps(v, 5, 3, 3)]
        build("Band", v + np.array(at), np.array([(q * ring + w, q * ring + (w + 1) % ring, (q + 1) * ring + (w + 1) % ring, (q + 1) * ring + w) for q in range(4) for w in range(ring)]), RUST)


cask((-58, -34, -0.4)), cask((57, -31, -0.4), 92, 28, math.radians(178)), cask((-112, -42, -0.4), 74), cask((116, -36, -0.4)), cask((-86, -96, -0.4), 70, 24)
for o in scene.objects:
    if o.name.split(".")[0] == "Rod":
        o.data.materials.clear(), o.data.materials.append(RUST)
SET_READY = True

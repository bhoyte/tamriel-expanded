"""The furred animals and how they move. Run by motion.py and stills.py after the set is built; the models come from rig.py."""

MODEL = HERE.parents[2] / "pipeline/skeever/model"
BIG, SMALL = 64.5, 16.4  # Model units to game units
DOWN = V((0, -1, 0))


class Beast:
    """A furred animal with its own skeleton. Model space: nose at the origin, body along +y."""

    def __init__(self, who):
        with bpy.data.libraries.load(str(MODEL / f"{who}_rig.blend")) as (there, got):
            got.objects = there.objects
        self.parts = [o for o in got.objects if o]
        for o in self.parts:
            scene.collection.objects.link(o)
        self.sort()

    def sort(self):
        self.arm = next(o for o in self.parts if o.type == "ARMATURE")
        self.skin = next(o for o in self.parts if o.type == "MESH" and not o.name.startswith("Eye"))
        self.coat = next(o for o in self.parts if o.type == "CURVES")
        self.bones = self.arm.pose.bones
        self.arm.rotation_mode = "QUATERNION"

    def twin(self):
        new = Beast.__new__(Beast)
        same = {o: o.copy() for o in self.parts}
        for o, k in same.items():
            scene.collection.objects.link(k)
            k.parent = same.get(o.parent)
            if o.parent:
                k.parent_type, k.parent_bone, k.matrix_parent_inverse = o.parent_type, o.parent_bone, o.matrix_parent_inverse
        new.parts = list(same.values())
        new.sort()
        new.skin.modifiers["Rig"].object = new.arm
        new.coat.data = self.coat.data.copy()
        new.coat.data.surface = new.skin
        return new

    def turn(self, name, x=0.0, y=0.0, z=0.0):
        self.bones[name].rotation_euler = (x, y, z)

    def shift(self, name, by):
        """Move a bone by a distance given in model directions."""
        q = self.bones[name]
        q.location = q.bone.matrix_local.to_3x3().inverted() @ V(by)

    def where(self, bone, point):
        """Where a point of the resting model ends up, worked out without redrawing the fur."""
        chain, q = [], self.bones[bone]
        while q:
            chain.append(q)
            q = q.parent
        m = Matrix()
        for q in reversed(chain):
            rest = q.bone.matrix_local if not q.parent else q.parent.bone.matrix_local.inverted() @ q.bone.matrix_local
            m = m @ rest @ Matrix.LocRotScale(q.location, q.rotation_euler, q.scale)
        return self.world() @ (m @ q_inverse(self.bones[bone]) @ V(point))

    def world(self):
        return Matrix.LocRotScale(self.arm.location, self.arm.rotation_quaternion, self.arm.scale)


def q_inverse(b):
    return b.bone.matrix_local.inverted()


STRIDE, STANCE = 35.0, 0.64
FEET = {"hindL": 0.0, "foreL": 0.27, "hindR": 0.5, "foreR": 0.77}  # The order a rat puts them down
HEEL = {"fore": V((0.094, 0.545, 0.075)) * BIG, "hind": V((0.128, 1.15, 0.155)) * BIG}
BALL_OF = {"fore": V((0.116, 0.480, 0.0)) * BIG, "hind": V((0.169, 1.04, 0.0)) * BIG}


def walk(m, gone, speed, t):
    """Paws stay where they land. The body rides over them: one roll and one bend of the spine each stride."""
    k = min(1, speed / 26)
    for name, late in FEET.items():
        f = (gone / STRIDE - late) % 1
        side, end = (1 if name[-1] == "L" else -1), name[:4]
        if f < STANCE:
            u = f / STANCE
            along, up = 0.5 - u, 0.0
            tilt = 0.55 * ease((u - 0.62) / 0.38)  # The heel peels off before the toes
        else:
            u = (f - STANCE) / (1 - STANCE)
            along, up = -0.5 + ease(u), (6.2 if end == "hind" else 5.4) * math.sin(pi * u) ** 1.2
            tilt = 0.55 * (1 - ease(u * 1.4)) - 0.30 * math.sin(pi * u) * (u > 0.4)
        tilt, up = tilt * (0.35 + 0.65 * k), up * (0.12 + 0.88 * k)
        forward = along * STRIDE * STANCE
        lever = HEEL[end] - BALL_OF[end]
        lever.x = 0
        lifted = Matrix.Rotation(tilt, 3, "X") @ lever - lever
        m.shift("foot." + name, V((0, -forward, up)) + lifted)
        m.turn("foot." + name, *foot_turn(m, "foot." + name, tilt))
    w = 2 * pi * gone / STRIDE
    m.turn("spine", 0, 0, 0.055 * k * math.sin(w + 0.6)), m.turn("chest", 0.02 * k * math.sin(2 * w), 0, -0.06 * k * math.sin(w))
    for i in range(1, 7):
        m.turn(f"tail{i}", 0.02 * math.sin(2 * w - i * 0.5) * k + (0.10 if i == 2 else 0), 0, (0.05 * k * math.sin(w - 0.7 * i) + 0.03 * math.sin(t * 1.3 - 0.6 * i)))
    return V((0.7 * k * math.sin(w), 0, 0.75 * k * math.cos(2 * w + 0.4) - 1.0))


def foot_turn(m, name, tilt):
    rest = m.bones[name].bone.matrix_local.to_3x3()
    return (rest.inverted() @ Matrix.Rotation(tilt, 3, "X") @ rest).to_euler()


def breathe(m, name, t, much=0.012, rate=2.2):
    k = 1 + much * math.sin(2 * pi * rate * t)
    m.bones[name].scale = (k, 1, k)


def lay(p, at, heading, pitch=0.0, roll=0.0, pivot=(0, 0.62, 0)):
    """Put a pup's middle at a place, facing along a heading."""
    q = Quaternion((0, 0, 1), heading + pi / 2) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, 1, 0), roll)
    p.arm.rotation_quaternion = q
    p.arm.location = V(at) - q @ (V(pivot) * SMALL)


def squirm(p, t, seed, much=1.0):
    """Blind paddling: the head hunts from side to side, the legs row out of step."""
    a = lambda rate, late=0.0: math.sin(rate * t + seed * 2.399 + late)
    p.turn("hips", 0, 0, 0.10 * much * a(1.9)), p.turn("chest", 0.03 * a(2.7), 0, 0.15 * much * a(1.9, -0.7))
    p.turn("neck", 0.06 + 0.12 * much * a(2.3, 0.4), 0, 0.18 * much * a(1.6, -1.2)), p.turn("head", 0.05 + 0.13 * much * a(2.9), 0.08 * much * a(1.3), 0.20 * much * a(1.6, -1.7))
    for i in range(1, 5):
        p.turn(f"tail{i}", 0, 0, 0.13 * a(1.7, -0.8 * i) + 0.08 * math.sin(seed))
    for i, n in enumerate(("fore1L", "fore1R", "hind1L", "hind1R")):
        p.turn(n, 0.20 * much * a(4.1, i * 1.9), 0, 0.10 * much * a(4.1, i * 1.9 + 1))
    for i, n in enumerate(("fore3L", "fore3R", "hind3L", "hind3R")):
        p.turn(n, 0.25 * much * a(4.1, i * 1.9 - 0.8))
    breathe(p, "chest", t + seed, 0.018, 1.9)

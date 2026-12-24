"""A cheap grey version of the new story beats, to judge the staging before any real render. Grey shapes, no materials.

Run: blender -b --factory-startup -P tools/mudcrab/graybox.py -- river [frames...]     walk in, open, tuck in, stand off, settle
     blender -b pipeline/mudcrab/brood_male.blend -P tools/mudcrab/graybox.py -- him [frames...]
Writes pipeline/mudcrab/gray_<shot>/. gray_cut.py puts it together.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

WHAT = sys.argv[sys.argv.index("--") + 1]
ONLY = [int(q) for q in sys.argv[sys.argv.index("--") + 2 :]]
code = (Path(__file__).parent / "brood.py").read_text(encoding="utf-8").replace("Path(__file__)", f"Path(r'{Path(__file__).parent / 'brood.py'}')")
code = code[: code.rindex('{"eggs": eggs')].replace('SHOT = sys.argv[sys.argv.index("--") + 1]', 'SHOT = "gray"')
if WHAT == "him":
    code = code.replace("bpy.ops.wm.read_factory_settings", "(lambda **k: None)")
FPS, W, SINK = 24, 5.0, 9.0  # W: the river's surface, in centimetres above the ledge


def ease(k):
    k = min(1, max(0, k))
    return k * k * (3 - 2 * k)


def track(keys, t):
    """A smooth value between (seconds, value) keys."""
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            k = ease((t - a) / (b - a))
            return x + (y - x) * k
    return keys[-1][1]


def paint(o, colour):
    o.color = (*colour, 1) if len(colour) == 3 else colour


def shoot(seconds, out, before=None):
    scene = bpy.context.scene
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = "BLENDER_WORKBENCH", 1080, 1920, 50, FPS
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    s = scene.display.shading
    s.light, s.color_type, s.show_shadows, s.shadow_intensity, s.show_cavity = "STUDIO", "OBJECT", True, 0.35, True
    s.show_object_outline = False
    scene.display.render_aa = "8"
    out.mkdir(exist_ok=True)
    for f in ONLY or range(1, int(seconds * FPS) + 1):
        scene.frame_set(f)
        if before:
            before((f - 1) / FPS)
        r.filepath = str(out / f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    print("GRAY", out.name, "done", flush=True)


def ground(x, y):
    """A flat ledge just under the surface, a bank behind it and a pool in front."""
    return -75 * ease((-y - 18) / 88) + 0.16 * max(0, y - 42) + 0.8 * math.sin(x * 0.11) * math.sin(y * 0.09)


def river():
    exec(code, globals())
    scene = bpy.context.scene
    rig, body = crab()
    hollow = chest()
    pivot = flap([(0, 0), (6.0, 0), (8.2, 57), (10.6, 57), (12.9, 17), (32, 13)], hollow)
    pile = np.array(pivot["pile"]).reshape(-1, 3)
    young = []
    for x, z, turn in ((-2.6, 5.2, 20), (2.4, 7.4, -50), (-0.6, 10.2, 100), (3.4, 12.2, 10), (-3.6, 13.0, -120), (0.8, 15.4, 60)):
        near = pile[(np.abs(pile[:, 0] - x) < 1.6) & (np.abs(pile[:, 2] - z) < 1.6)]
        m = Matrix.Translation((x, (near[:, 1].max() if len(near) else 2) + 1.15, z)) @ Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Rotation(math.radians(turn), 4, "Z")
        old = set(scene.objects)
        newborn(lambda t, m=m: m, lambda k, side, t, m=m: (1.0, m @ (Vector((1.2 * side, -0.55 + 0.5 * k, -0.6)) if k < 3 else Vector((0.62 * side, -1.05, -0.1)))), [0], 1.05, True)
        young += [o for o in scene.objects if o not in old]
    for o in young:
        if o.parent is None:
            o.parent = pivot

    # Her body: a standing pose, eight moments of a walk, and the crouch over her brood
    names = {g.index: g.name for g in body.vertex_groups}
    claws = np.array([any(names[g.group][:3] in ("arm", "han", "fin") and g.weight > 0.01 for g in v.groups) for v in body.data.vertices])
    rest = np.empty(len(claws) * 3, "f4")
    body.data.vertices.foreach_get("co", rest)
    poses = {}
    UP = {"arm.L": (-45, 0, 14), "hand.L": (0, 75, 0), "finger.L": (0, 14, 0), "arm.R": (-42, 0, -14), "hand.R": (0, -70, 0), "finger.R": (0, -10, 0)}
    for key_, pose in (("shield", SHIELD), ("easy", EASED), ("raised", UP), ("snap", UP | {"finger.L": (0, -8, 0)})):
        for b in rig.pose.bones:
            b.rotation_mode, b.rotation_euler = "XYZ", (0, 0, 0)
        for n, turn in pose.items():
            rig.pose.bones[n].rotation_euler = [math.radians(q) for q in turn]
        bpy.context.view_layer.update()
        view = bpy.context.evaluated_depsgraph_get()
        posed = bpy.data.meshes.new_from_object(body.evaluated_get(view), preserve_all_data_layers=True, depsgraph=view)
        co = np.empty(len(claws) * 3, "f4")
        posed.vertices.foreach_get("co", co)
        poses[key_] = co.reshape(-1, 3).astype(float)
    body.modifiers.clear()
    body.vertex_groups.clear()
    legs = leg_parts(rest.reshape(-1, 3), body.data, claws)
    body.data = posed
    lean = math.radians(84)
    foot = {n: np.array(q[2]) for n, q in LEGS.items()}
    high = -float(np.mean([to_world(f[None], lean, 0)[0][2] for f in foot.values()]))
    STRIDE = np.array([-15.0, -26.0])  # How far she goes in one walking cycle, over the ground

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

    body.shape_key_add(name="Stand").data.foreach_set("co", bent(poses["easy"], {k: (*v[:2], 0) for k, v in feet(0.05).items()} | {(n, s): (*to_world((foot[n] * [s, 1, 1])[None], lean, high)[0][:2], 0) for n in foot for s in (1, -1)}).ravel())
    still = {(n, s): (*to_world((foot[n] * [s, 1, 1])[None], lean, high)[0][:2], 0) for n in foot for s in (1, -1)}
    raised, snap = body.shape_key_add(name="Raised"), body.shape_key_add(name="Snap")
    raised.data.foreach_set("co", bent(poses["raised"], still).ravel())
    snap.data.foreach_set("co", bent(poses["snap"], still).ravel())
    walk = []
    for i in range(8):
        k = body.shape_key_add(name=f"Walk {i}")
        k.data.foreach_set("co", bent(poses["easy"], feet(i / 8)).ravel())
        walk.append(k)
    crouch, trust = body.shape_key_add(name="Crouch"), body.shape_key_add(name="Eased")
    up = (math.radians(LEAN[0]), HIGH[0])
    flat = bed_height
    globals()["bed_height"] = lambda x, y: 0.0
    crouch.data.foreach_set("co", crouched(poses["shield"], legs, *up).ravel())
    trust.data.foreach_set("co", crouched(poses["easy"], legs, *up).ravel())
    globals()["bed_height"] = flat
    root = bpy.data.objects.new("Mother", None)
    scene.collection.objects.link(root)
    for o in list(scene.objects):
        if o.parent is None and o is not root:
            o.parent, o.matrix_parent_inverse = root, Matrix.Translation(-HINGE)

    shore, deep = Vector((0, 0)), Vector((-46, -128))
    P = Vector((*deep, ground(*deep)))
    gone = [(0, 0), (0.5, 0), (3.9, 1), (14.7, 1), (17.4, 0.38), (32, 0.38)]
    down = [(0, 0), (3.6, 0), (5.0, 1), (14.4, 1), (15.2, 0), (32, 0)]
    # River, bank and stones
    grid("Bed", 160, 220, lambda u, v: ((u - 0.5) * 900, -520 + 900 * v, ground((u - 0.5) * 900, -520 + 900 * v)), [None])
    paint(bpy.data.objects["Bed"], (0.50, 0.50, 0.48))
    water = grid("Water", 90, 90, lambda u, v: ((u - 0.5) * 900, -520 + 640 * v, W + 0.7 * math.sin(u * 60 + 9 * math.sin(v * 14)) * math.sin(v * 47)), [None])
    random.seed(5)
    lump = ball("Stone", (1, 0.85, 0.6), (0, 0, 0), None, 3, 0.25, 2)
    lump.location.z, lump = -900, lump.data
    for _ in range(420):
        x, y = random.gauss(-15, 95), random.uniform(-300, 130)
        size = min(random.lognormvariate(1.0, 0.7), 14)
        if math.hypot(x - deep.x, (y - deep.y + 8) * 0.8) < 34 and size > 1.5 or abs(x - deep.x - 24) < 30 and -260 < y < deep.y and size > 3:
            continue
        o = bpy.data.objects.new("Stone", lump)
        o.location, o.scale, o.rotation_euler.z = (x, y, ground(x, y) + size * 0.2), (size,) * 3, random.uniform(0, 6)
        scene.collection.objects.link(o)
        paint(o, (random.uniform(0.52, 0.68),) * 3)
    for o in scene.objects:
        n = o.name
        if o.type != "MESH" or n.startswith(("Bed", "Water", "Stone")):
            continue
        paint(o, (0.80, 0.80, 0.77))
        if n.startswith("Egg"):
            paint(o, (0.90, 0.52, 0.16))
        elif n.startswith(("Eye", "Newborn eye")):
            paint(o, (0.03, 0.03, 0.03))
        elif o in young or n.startswith(("Newborn", "Tail", "Mouth", "Cell", "Yolk left")):
            paint(o, (0.97, 0.90, 0.72))
        elif n.startswith(("Chest", "Flap inside", "Hinge")):
            paint(o, (0.80, 0.68, 0.63))
        elif n.startswith("Shell moss"):
            paint(o, (0.45, 0.52, 0.38))
    for o in young:
        o.color = (0.03, 0.03, 0.03, 1) if o.name.startswith("Newborn eye") else (0.97, 0.90, 0.72, 1)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.sensor_fit, cam.data.clip_start, cam.data.clip_end = "VERTICAL", 0.5, 5000
    scene.world = bpy.data.worlds.new("Sky")
    V = Vector
    # From, to, then (seconds, camera, looks at, lens). "her" places move with her; the others stay put.
    her = lambda x, y, z: ("her", V((x, y, z)))
    shots = [
        (0, 4.5, [(0, V((30, -330, W + 44)), her(0, 0, 20), 33), (1.5, V((26, -330, W + 26)), her(0, 0, 16), 33), (2.8, V((12, -322, W - 18)), her(0, 0, 18), 34), (4.5, P + V((44, -190, 20)), her(0, -4, 22), 34)]),
        (4.5, 10.5, [(4.5, P + V((44, -190, 20)), her(0, -4, 22), 34), (6.4, P + V((44, -150, 12)), her(-1, -8, 23), 36), (9.6, P + V((5, -52, 4)), her(0, -12, 17), 36), (10.5, P + V((5, -50, 4)), her(0, -12, 17), 36)]),
        (10.5, 14.5, [(10.5, P + V((6, -46, 12)), her(0, -16, 9), 42), (11.4, P + V((7, -48, 12)), her(0, -15, 10), 42), (14.5, P + V((44, -170, 22)), her(0, -6, 24), 34)]),
        (14.5, 17.5, [(14.5, P + V((44, -170, 22)), her(0, -6, 24), 34), (16.2, V((10, -330, W - 16)), her(0, 0, 22), 34), (17.5, V((2, -345, W + 10)), her(0, 0, 24), 34)]),
        (17.5, 25.5, [(17.5, V((2, -345, W + 10)), her(0, 0, 24), 34), (20.0, V((-4, -335, W + 9)), her(0, 0, 27), 34), (25.5, V((-10, -320, W + 9)), her(0, 0, 26), 34)]),
        (25.5, 32, [(25.5, V((-10, -320, W + 9)), her(0, 0, 26), 34), (32, V((-6, -400, W + 26)), her(0, 0, 24), 34)])]
    notes = {}

    def before(t):
        k, d = track(gone, t), track(down, t)
        for o in young:
            o.hide_render = o.hide_viewport = t < 10.5  # None until the first has hatched
        at = shore.lerp(deep, k)
        steps = (at - shore).length / 30.0
        moving = 0 if not (0.5 < t < 3.9 or 14.7 < t < 17.4) else min(1, (t - 0.5) / 0.3, (3.9 - t) / 0.3) if t < 5 else min(1, (t - 14.7) / 0.3, (17.4 - t) / 0.3)
        body.data.shape_keys.key_blocks["Stand"].value = 1
        for i, w in enumerate(walk):
            gap = abs((steps * 8 - i + 4) % 8 - 4)
            w.value = max(0, 1 - gap) * moving * (1 - d)
        yes = track([(0, 0), (6.2, 0), (8.2, 1), (11.5, 1), (13.2, 0), (32, 0)], t)
        crouch.value, trust.value = d * (1 - yes), d * yes
        lifted = track([(0, 0), (17.9, 0), (19.2, 1), (24.0, 1), (25.4, 0), (32, 0)], t)
        bite = max([0] + [track([(0, 0), (0.1, 1), (0.25, 1), (0.6, 0)], t - q) if 0 <= t - q < 0.6 else 0 for q in (20.2, 21.8)])
        raised.value, snap.value = lifted * (1 - bite), lifted * bite
        breath = 0.25 * math.sin(t * 2.4)
        root.location = (at.x, at.y, ground(at.x, at.y) + high + (up[1] - high) * d + breath - track([(0, 0), (25.8, 0), (30.2, SINK), (32, SINK)], t))
        root.rotation_euler = (lean + (up[0] - lean) * d, 0, 0)
        keys = next(q for a, b, q in shots if t < b or q is shots[-1][2])
        now = V((at.x, at.y, ground(at.x, at.y)))
        put = lambda q: now + q[1] if q[0] == "her" else q
        path = lambda j: V([track([(q[0], put(q[j])[i]) for q in keys], t) for i in range(3)])
        cam.location = path(1)
        cam.rotation_euler = (path(2) - path(1)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = track([(q[0], q[3]) for q in keys], t)
        under = cam.location.z < W
        scene.world.color = (0.40, 0.50, 0.50) if under else (0.80, 0.82, 0.83)
        water.color = (0.86, 0.95, 0.95, 0.88) if under else (0.50, 0.58, 0.60, 0.62)
        if ONLY and t > 17.5:
            view = bpy.context.evaluated_depsgraph_get()
            tall = {n: [(o.evaluated_get(view).matrix_world @ v.co).z - W for o in scene.objects if o.type == "MESH" and o.name.startswith(n) for v in o.evaluated_get(view).data.vertices] for n in ("Mudcrab", "Egg", "Flap")}
            print("HEIGHT", round(t, 1), {n: (round(min(q), 1), round(max(q), 1)) for n, q in tall.items() if q}, flush=True)
        notes[round(t * FPS) + 1] = cam.location.z - W

    out = OUT / "gray_river"
    shoot(32, out, before)
    if notes:
        (out / f"depth_{min(notes)}.json").write_text(json.dumps(notes))


def him():
    scene = bpy.context.scene
    for o in scene.objects:
        if o.type != "MESH":
            continue
        n = o.name
        paint(o, (0.36, 0.35, 0.34) if n.startswith(("Riverbed", "Bed")) else (0.93, 0.82, 0.62) if "rod" in n.lower() and "hair" not in n.lower() else (0.03,) * 3 if n.startswith("Eye")
              else (0.80, 0.68, 0.63) if n.startswith(("Chest", "Flap inside", "Hinge")) else (0.50, 0.49, 0.47))
    cam = scene.camera
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.data.dof.use_dof = False
    scene.world.color = (0.55, 0.55, 0.54)
    V = Vector
    keys = [(0, V((-96, -205, 34)), V((0, 6, 27)), 50), (1.1, V((-90, -190, 32)), V((0, 4, 26)), 50), (3.3, V((-7.5, -33, 9.5)), V((0, -14, 12)), 46), (4, V((-7, -31, 9.5)), V((0, -14, 12)), 46)]

    def before(t):
        path = lambda j: V([track([(q[0], q[j][i]) for q in keys], t) for i in range(3)])
        cam.location, cam.data.lens = path(1), track([(q[0], q[3]) for q in keys], t)
        cam.rotation_euler = (path(2) - path(1)).to_track_quat("-Z", "Y").to_euler()

    shoot(4, Path(bpy.data.filepath).parent / "gray_him", before)


{"river": river, "him": him}[WHAT]()

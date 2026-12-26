"""Grey version of the Slaughterfish film: a lakebed, a long course for the chase, one prey fish and three hunters. Free.

Run: blender -b --factory-startup -P tools/slaughterfish/graybox.py -- 1 1440         frames from and to; finished ones are skipped
     blender -b --factory-startup -P tools/slaughterfish/graybox.py -- pick 1 300 ...     just these, made again
     python tools/slaughterfish/graybox.py -- check                                       room between teeth and prey, no pictures
Set FISH=real to put the real fish (real.py) in the same poses; that writes gray_real/ instead.
Add SET=real for the real riverbed, weeds, light and blood (riverbed.py); that writes film/. ENGINE=cycles and SAMPLES=n choose how it's drawn.
Writes pipeline/slaughterfish/gray/. gray_cut.py adds the voice, sound and words.

Centimetres. The bed is at z 0. The hunter is 120 cm long and the smaller fish 60 cm. The strike's time and direction follow Florida gar
(Porter and Motta 2004, 32 ms on average); the hunt itself is invented. See reviews/slaughterfish_short_brief.md.
"""

import math
import os
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
sys.dont_write_bytecode = True
import fish as F

REAL = os.environ.get("FISH") == "real"
SET = REAL and os.environ.get("SET") == "real"
if REAL:
    import real as live

    SKIN = live.fit(F)

ARGS = sys.argv[sys.argv.index("--") + 1 :]
OUT = Path(__file__).resolve().parents[2] / f"pipeline/slaughterfish/{'film' if SET else 'gray'}{'_mid' if os.environ.get('CATCH') == 'mid' else '_real' if REAL and not SET else ''}"
FPS, BIG, SMALL = 24, 1.0, 0.5
MISS, SLOW, LAUNCH = 2.45, 20, 0.032  # Film seconds; how much slower the replay runs; how long the strike really takes
BITE, AGAIN, RAMP = 15.0, 17.3, 19.3  # The bite at full speed; the same bite in the slowed replay; when the replay speeds up again
SHIFT, LOOSE, CLEAR = (33.0, 34.1), (41.7, 43.9), 44.35  # In the fight's own clock: the one good shift of grip; the jaws opening for the second; out
OLD_HIT = 23.55
GRIPS = -46.0, -33.0  # Where along the smaller fish the teeth hold, first and second
WIDE, SHUT, SECOND_SHUT = 44, 19.0 if REAL else 22.5, 26.5 if REAL else 29.5  # The jaws open for the strike, and closed on the first and second grip
CUTS = [0, 5.95, 8, 11.2, 13.6, 15.9, 20.4, 24.9, 26.6, 29.6, 31.9, 38.0]
FREE, RUSH, CHASE, STILL = 29.25, 29.6, 31.9, 38.0
X0, SPEED = 2000.0, 340.0  # The chase has its own strip of lakebed; cm a second
SECOND, GIANT = 1.33, 2.0  # 160 and 240 cm
END = 59.0
A = np.array


def ease(k):
    k = min(1, max(0, k))
    return k * k * (3 - 2 * k)


def track(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return x + (y - x) * ease((t - a) / (b - a))
    return keys[-1][1]


def path(keys, t):
    return A([track([(k[0], k[1][i]) for k in keys], t) for i in range(3)], float)


def real(t):
    """Real seconds since the launch. Full speed for the first bite, then the replay: slowed, and back to full speed."""
    if t < CUTS[5]:
        return t - BITE + LAUNCH
    if t < RAMP:
        return (t - AGAIN) / SLOW + LAUNCH
    k = min(t, RAMP + 0.4) - RAMP
    return (RAMP - AGAIN) / SLOW + LAUNCH + k / SLOW + (1 - 1 / SLOW) * k * k / 0.8 + max(0, t - RAMP - 0.4)


def fight(t):
    """The struggle keeps its own clock, so parts of it can be left out at the cuts."""
    return t + (9.6 if t < CUTS[7] else 13.7 if t < CUTS[8] else 15.1)


def water(t):
    """The clock for everything loose in the water, which slows down with the replay."""
    return CUTS[5] + real(t) - real(CUTS[5]) if CUTS[5] <= t < CUTS[6] else t


def flee(t):
    """Where the smaller fish is on the course, and which way it points."""
    at = lambda q: A((X0 + 13 * math.sin(q * 1.9 + 0.7) * ease((38.6 - q) / 1.5), SPEED * (q - CHASE), 90 + 5 * math.sin(q * 1.3)))
    d = at(t + 0.02) - at(t - 0.02)
    return at(t), math.degrees(math.atan2(d[1], d[0]))


HOLD = A((X0, SPEED * (38.85 - CHASE), 450))  # The still camera, straight above the way it goes


def glide(s, beat, much):
    """The second hunter's way in: from the side, round, and up the trail. The body follows its own path like a train."""
    r, y0 = 74.0, HOLD[1] - 84
    line, arc = 210 - r, r * math.pi / 2

    def where(q):
        if q < line:
            return A((X0 + 210 - q, y0)), 180.0
        if q < line + arc:
            a = (q - line) / r
            return A((X0 + r - r * math.sin(a), y0 + r - r * math.cos(a))), 180 - math.degrees(a)
        return A((X0, y0 + r + q - line - arc)), 90.0

    spot, yaw = where(s)
    lead = np.array([where(s + (g - 5) * SECOND)[1] for g in F.GRID]) - yaw
    return F.Pose((*spot, 96), yaw, lead + F.swim(beat, much, 0.5), 5, SECOND, 5)


def snap(u, reach, wind=0.0):
    """A sideways strike: u runs 0 to 1 from launch to contact, then the bend relaxes."""
    return F.curl(reach * F.smooth(u), reach * 0.35 * F.smooth(u) + wind)


def held(t):
    """The hunter with the smaller fish in its teeth, from the catch to the escape: jaw angle, station held, how far it has turned."""
    grip = track([(SHIFT[0] + 0.25, GRIPS[0]), (SHIFT[1] - 0.25, GRIPS[1])], t)
    rel = track([(OLD_HIT, 62), (28, 88), (SHIFT[0] + 0.2, 92), (SHIFT[1] - 0.2, 124), (40, 128), (43.9, 136)], t)
    jaw = track([(OLD_HIT, SHUT), (SHIFT[0], SHUT), (SHIFT[0] + 0.22, 42), (SHIFT[1] - 0.22, 42), (SHIFT[1], SECOND_SHUT), (LOOSE[0], SECOND_SHUT), (LOOSE[0] + 0.7, 38), (LOOSE[1], 45), (CLEAR + 0.3, 50), (CLEAR + 0.9, 14), (47, 6)], t)
    return jaw, grip, rel


def struggle(t):
    """The front half thrashes while the tail end is pinned. Bursts, with short rests."""
    burst = 0.35 + 0.65 * abs(math.sin(t * 1.15)) ** 1.5
    if 41.2 < t < CLEAR:
        burst *= 0.55
    a = burst * math.sin(2 * math.pi * 2.1 * t)
    return F.smooth((F.GRID + 14) / 40) * (46 * a + 10 * math.sin(t * 5.3))


def missing(t):
    """1: the first miss."""
    M = 1.2
    u = (t - M) / 0.10
    after = track([(M + 0.14, 1), (M + 1.2, 0)], t)
    bend = snap(max(0, u), -58) * (1 if t < M + 0.14 else after) + F.swim(t, 0.5, 0.45)
    jaw = track([(0, 7), (M - 0.05, 9), (M + 0.03, 46), (M + 0.07, 46), (M + 0.12, 3), (M + 1.5, 6), (5, 10), (8, 6)], t)
    go = ease((t - M + (0.225 if REAL else 0.17)) / 0.44)  # It is already leaving as the jaws come round
    h = F.Pose((-2 + 5 * after * ease(u), 2 + 1.6 * t + 3 * ease(u), 46 + math.sin(t) * 0.7), 90, bend, jaw, BIG, 5)
    flick = math.exp(-max(0, t - M) * 2.4) if t > M - 0.02 else 0
    s = F.Pose((19 + 27 * go + 6 * max(0, t - 2), 55 + 47 * go + 2.5 * max(0, t - 2), 46 - 3 * go), 88 - 34 * go * (1 - ease((t - 2) / 3)), F.swim(t, 0.6 + 2.2 * flick, 0.7) + F.swim(t, 2.4 * flick, 4.2), 4, SMALL, 5)
    if t < 4.7:
        cam, aim, lens = path([(0, (36, 136, 66)), (4.7, (27, 128, 63))], t), path([(0, (9, 48, 43)), (1.2, (14, 54, 44)), (2, (11, 58, 45))], t), 34
    else:  # Its face, still turned after the one that got away
        cam, aim, lens = path([(4.7, (-29, 98, 57)), (8, (-24, 92, 54))], t), path([(4.7, (1, 52, 47)), (8, (1, 55, 47))], t), 30
    return h, s, cam, aim, lens


def struggling(t):
    """4 and 5: in the teeth, the shift, and out. Runs on the fight's own clock."""
    shake = 0.6 + 0.4 * math.sin(t * 0.9)
    jaw, grip, rel = held(t)
    heave = 9 * shake * math.sin(t * 3.4) - 22 * math.sin(math.pi * ease((t - SHIFT[0]) / (SHIFT[1] - SHIFT[0])))
    h = F.Pose((2 * math.sin(t * 1.7), 50 + 0.4 * (t - 28), 50 + 1.6 * math.sin(t * 1.3)), 90 + 3 * math.sin(t * 1.1), F.curl(heave, -0.7 * heave) + F.swim(t, 0.7, 0.8), jaw, BIG, 5, 0, 9 * math.sin(t * 1.9))
    if t < CLEAR:
        loose = ease((t - LOOSE[0] - 0.9) / (CLEAR - LOOSE[0] - 0.9))
        reach = 19 + 11.5 * loose  # It works itself out past the tips
        s = F.Pose(h.bite(reach), h.facing + rel, struggle(t), 7 + 5 * abs(math.sin(t * 2.3)), SMALL, grip, 0, 14 * math.sin(t * 2.6))
    else:
        at = struggling(CLEAR - 1e-4)[1]
        q = t - CLEAR
        yaw = at.yaw - 30 * ease(q / 0.12) - 12 * ease((q - 0.10) / 0.5)  # It turns away from the hunter
        far = 26 * ease(q / 0.25) + 150 * max(0, q - 0.12) ** 1.15
        way = math.radians(at.yaw - 40)
        coil = -105 * math.exp(-((q - 0.10) / 0.09) ** 2)
        s = F.Pose(at.place([(5, 0, 0)])[0] + A((math.cos(way), math.sin(way), 0.10)) * far, yaw, F.curl(coil, coil * 0.5, -5) + F.swim(q, 2.3, 4.5), 6, SMALL, 5)
    cam = path([(28, (-104, 132, 128)), (34, (-98, 122, 122)), (41, (-92, 112, 118)), (44.2, (-94, 110, 118)), (45.2, (-122, 112, 158))], t)
    aim, lens = path([(28, (-14, 100, 46)), (34, (-14, 93, 45)), (41, (-14, 90, 45)), (44.2, (-16, 92, 45)), (45.2, (-26, 88, 48))], t), track([(28, 40), (34, 45), (44.2, 45), (45.2, 34)], t)
    if 36.2 <= t < 41:
        cam, aim, lens = path([(36.2, (44, 162, 84)), (41, (38, 152, 78))], t), path([(36.2, (-7, 92, 52)), (41, (-7, 91, 51))], t), 45
    return h, s, cam, aim, lens


def striking(t):
    """3: the snap, seen from above, twice."""
    w = real(t)
    u = w / LAUNCH
    reach = -62 * F.smooth(max(0, u)) if u < 1 else -62 + 40 * ease((w - LAUNCH) / 1.6)
    bend = F.curl(reach, -0.35 * reach) + F.swim(w, 0.4, 0.5)
    jaw = 7 if u < 0 else 7 + (WIDE - 7) * F.smooth(u / 0.45) if u < 0.7 else track([(LAUNCH - 0.0065, WIDE), (LAUNCH + 0.0035, SHUT)], w)
    h = F.Pose((0, 52 + 3 * F.smooth(max(0, u)), 46), 90, bend, jaw, BIG, 5)
    catch = F.Pose((0, 55, 46), 90, F.curl(-62, 21.7) + F.swim(LAUNCH, 0.4, 0.5), WIDE, BIG, 5)  # The hunter at contact: where the tail has to be
    if u < 1:
        tail = catch.bite() - A((0, 9.0 * (LAUNCH - w), 0))
        tick = math.exp(-((t - 14.15) / 0.11) ** 2) - 0.6 * math.exp(-((t - 14.4) / 0.12) ** 2) if t < CUTS[5] else 0
        s = F.Pose(tail, 91, F.swim(w, 0.35, 0.6), 4, SMALL, GRIPS[0])
        if abs(tick) > 1e-4:  # One flick of the tail; the rest of it stays still
            s = F.Pose(s.place([(-10, 0, 0)])[0], 91, F.swim(w, 0.35, 0.6) - 34 * tick * F.smooth((-22 - F.GRID) / 26), 4, SMALL, -10)
    else:
        q = w - LAUNCH
        shock = 1 - math.exp(-q * 16)
        thrash = F.smooth((F.GRID + 14) / 40) * (58 * math.exp(-q * 1.2) * math.sin(q * 26) + 34 * math.sin(q * 13.2) * shock)
        start = 91 - catch.facing
        s = F.Pose(h.bite(), h.facing + start + (88 - start) * ease(q / 1.6), thrash, 5 + 14 * shock, SMALL, GRIPS[0])
    if t < CUTS[5]:
        return h, s, path([(13.6, (24, 126, 140)), (15.9, (22, 124, 130))], t), A((22, 104, 46.0)), 33
    return h, s, path([(15.9, (21, 122, 128)), (17.3, (19, 118, 112)), (19.3, (18, 118, 116)), (20.4, (12, 124, 146))], t), path([(15.9, (17, 105, 46)), (17.3, (23, 105, 46)), (19.3, (23, 105, 46)), (20.4, (15, 108, 46))], t), 28


def dress(t, h, s, second, giant):
    """The real fish's fins: tucked for speed, flared in turns, and pressed flat where teeth close on them."""
    hot = t >= RUSH
    if s is not None:
        held_ = BITE - 0.02 < t < CUTS[5] or AGAIN - 0.35 < t < FREE
        s.tuck, s.flutter, s.beat, s.crest = (38, 4, t * 4.6, 0.45) if hot else (2, 20, water(t) * 2.7, 0.25) if held_ else (8, 7, water(t) * 1.3, 0.10)
        if CUTS[4] <= t < RUSH:  # Held by the middle of its tail
            s.sink = -1.9 * (1 - ease((t - FREE) / 0.35))
            s.spot = s.spot + A((0, 0, track([(28.2, 0), (28.85, 2.2), (29.35, 2.2), (29.75, 0)], t)))  # Up off the lower teeth as the jaws open
        if held_ or FREE <= t < RUSH:
            grip = held(fight(t))[1] if t > CUTS[6] else GRIPS[0]
            s.press = (grip + 1, 8.5, 1.0 if held_ else 1 - ease((t - FREE) / 0.3))
    if h is not None:
        rush = max(math.exp(-(((t - at) / 0.35) ** 2)) for at in (1.2 + 0.1, BITE, AGAIN))
        h.tuck, h.flutter, h.beat, h.crest = (30, 4, t * 2.6, 0.35) if hot else (8 + 18 * rush, 6, water(t) * 0.8, 0.08 + 0.3 * rush)
    if second is not None:
        second.tuck, second.flutter, second.beat = track([(42.4, 10), (43.6, -14), (44.6, -14), (46, 16)], t), 4, t * 0.5
    if giant is not None:
        giant.tuck, giant.flutter, giant.beat = 4, 5, t * 0.33


def state(t):
    """Every fish and the camera at one film second, fins and all."""
    got = staged(t)
    if REAL:
        dress(t, *got[:4])
    return got


def staged(t):
    """Every fish and the camera at one film second: the scarred hunter, its prey, the second hunter, the giant."""
    h = s = second = giant = None
    if t < 8:
        h, s, cam, aim, lens = missing(t - 1.25)
    elif t < CUTS[4]:  # 2: edging alongside
        h = F.Pose((0, track([(8, 2), (10.8, 27), (13.6, 52)], t), 46 + 0.6 * math.sin(t)), 90 - 1.5 * math.sin(t * 0.6), F.swim(t, 0.55, 0.5), track([(8, 8), (10, 12), (13.6, 7)], t), BIG, 5)
        s = F.Pose((19, 127 + 1.6 * (t - 8), 46), 90 + 2 * math.sin(t * 0.8), F.swim(t, 0.55, 0.65), 4, SMALL, 5)
        if t < CUTS[3]:  # From above first, so this doesn't cut from one close-up of its face to another
            cam, aim, lens = path([(8, (20, 186, 214)), (11.2, (17, 180, 196))], t), path([(8, (8, 78, 46)), (11.2, (9, 88, 46))], t), 30
        else:
            cam, aim, lens = A((-40, h.spot[1] + track([(11.2, 82), (13.6, 72)], t), 53)), A((3, h.spot[1] + 42, 46)), 30
    elif t < CUTS[6]:
        h, s, cam, aim, lens = striking(t)
    elif t < RUSH:
        h, s, cam, aim, lens = struggling(fight(t))
    elif t < CHASE:  # 6: free, and straight at us, with the hunter coming round behind it
        q = t - RUSH
        go = 60 * q + 70 * q * q
        veer = ease((q - 0.60) / 0.62)  # Past the lens, not through it: the eye and flank go by on our right
        s = F.Pose((-13 + 9 * ease(q / 0.9) - 13 * veer, 122 + go, 47 + 9 * ease(q / 1.0) + 6 * veer + 30 * max(0, q - 0.95) ** 1.5), 90 + 7 * math.sin(q * 9) * (1 - ease(q)) + 5 * math.sin(math.pi * np.clip((q - 0.60) / 0.62, 0, 1)), F.swim(q, 2.0, 4.2), 8, SMALL, 5, 6 * ease((q - 0.6) / 0.5))
        surge = max(0, q - 0.7)
        h = F.Pose((1 - 5 * ease(q / 2), 57 + 12 * q + 38 * surge**2, 50 + 5 * ease(q / 2)), 90 + 2 * math.sin(q * 5), F.swim(q, 0.8 + 0.9 * ease(q - 0.6), 0.8 + 0.7 * ease(q - 0.6)), track([(0, 50), (0.35, 50), (0.5, 4), (1.7, 6), (2.2, 48)], q), BIG, 5)
        cam, aim, lens = A((-4, 278, 60.0)), path([(29.6, (-6, 120, 50)), (31.9, (-4, 130, 55))], t), 32
    elif t < STILL:  # 7: from straight above, up the frame, pulling away
        spot, yaw = flee(t)
        s = F.Pose(spot, yaw, F.swim(t, 1.9, 4.6), 7, SMALL, 5)
        back = track([(31.9, 97), (32.9, 91.5), (33.2, 91), (33.6, 107), (35.4, 270), (36, 330)], t)
        if back < 300:
            was, way = flee(t - back / SPEED)
            h = F.Pose(was + A((4, 0, 2)), way, F.swim(t, 1.5, 2.6), track([(32.6, 8), (32.95, 44), (33.1, 44), (33.2, 3)], t), BIG, 5)
        cam = A((X0 + 0.5 * (spot[0] - X0), spot[1] - track([(31.9, 14), (34, 10), (37.6, 44)], t), 330))
        aim, lens = None, 40
    else:  # 8: still, from above: the prey, the trail, then the others
        spot, yaw = flee(t)
        if t < 40.2:
            s = F.Pose(spot, yaw, F.swim(t, 1.9, 4.6), 7, SMALL, 5)
        if 41.6 < t < 50.5:
            go = track([(41.8, 0), (43.3, 94), (44.3, 100)], t) + 470 * ease((t - 44.1) / 6.2)
            second = glide(go, t, 0.45 + 0.5 * ease((t - 44.2) / 1.5))
        if t > 48.0:  # Its snout comes in at 50.8, soon after the second has gone
            k = track([(48.0, 0), (50.8, 0.354), (58.6, 1)], t)
            y = HOLD[1] - 285 + 285 * (0.75 * k + 0.25 * ease(k))
            giant = F.Pose((X0 + 9 * (1 - ease(k)), min(y, HOLD[1] + 4), track([(48.0, 215), (51.0, 240), (58.4, HOLD[2] - 65)], t)), 90, F.swim(t, 0.55, 0.36), 6, GIANT, 5, 3 * math.sin(math.pi * min(1, max(0, k))))
        cam, aim, lens = HOLD, None, 40
    return h, s, second, giant, cam, aim, lens


def room(t):
    """How far the nearest teeth are from the smaller fish, in cm: (upper row, lower row), without and with its fins. Negative means they are in it."""
    h, s, *_ = state(t)
    if REAL:
        up, low = live.room(F, h, s)
        return [up.min(), low.min(), int((up < 0).sum()), int((low < 0).sum())]
    got = []
    for fins in (False, True):
        for part, tips in enumerate(TIPS, 1):
            got.append(-F.depth_inside(s, h.place(tips, np.full(len(tips), part)), fins).max())
    return got


VERTS, FACES, MATS, PART, TIPS = F.build()

if ARGS[0] == "check":
    for name, times in (("strike", np.arange(AGAIN - 0.45, AGAIN + 0.2, 1 / 24)), ("shift", np.arange(23.3, 24.65, 1 / 12)), ("release", np.arange(26.6, FREE, 1 / 6))):
        print(name)
        for t in times:
            a = room(t)
            print(f"  {t:6.2f}  jaw {state(t)[0].jaw:4.1f}  body: upper {a[0]:5.1f} lower {a[1]:5.1f}   {'teeth in it' if REAL else 'with fins'}: upper {a[2]:5.1f} lower {a[3]:5.1f}")
    raise SystemExit

import bpy
from mathutils import Matrix, Vector, noise

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rng = random.Random(9)
LOW_FOG, HIGH_FOG = ((0.016, 0.030, 0.026), (0.060, 0.135, 0.118)) if SET else ((0.014, 0.034, 0.031), (0.085, 0.165, 0.145))


def paint(name, colour, rough=0.6, light=False, dapple=True):
    """A plain colour that fades into green water with distance. The fade is in the paint, so it costs nothing to render."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p, out = n["Principled BSDF"], n["Material Output"]
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*colour, 1), rough
    view, far, geo, ray, split, tone, fog, mix = (n.new(f"ShaderNode{k}") for k in ("CameraData", "Math", "NewGeometry", "SeparateXYZ", "MapRange", "Mix", "Emission", "MixShader"))
    far.operation, far.inputs[0].default_value = "POWER", 0.9945
    CLARITY.append(far.inputs[0])
    l.new(view.outputs["View Distance"], far.inputs[1])
    l.new(geo.outputs["Incoming"], ray.inputs[0]), l.new(ray.outputs["Z"], split.inputs["Value"])
    split.inputs["From Min"].default_value, split.inputs["From Max"].default_value = 0.75, -0.45
    tone.data_type = "RGBA"
    tone.inputs["A"].default_value, tone.inputs["B"].default_value = (*LOW_FOG, 1), (*HIGH_FOG, 1)
    l.new(split.outputs["Result"], tone.inputs["Factor"]), l.new(tone.outputs["Result"], fog.inputs["Color"])
    l.new(far.outputs[0], mix.inputs["Fac"]), l.new(fog.outputs[0], mix.inputs[1])
    if dapple:  # Wandering bright lines from the surface, on whatever faces up
        warp, add, cell, line, mul, up, side, keep = (n.new(f"ShaderNode{k}") for k in ("TexNoise", "VectorMath", "TexVoronoi", "MapRange", "Mix", "SeparateXYZ", "MapRange", "Math"))
        warp.noise_dimensions = "4D"
        warp.inputs["Scale"].default_value = 0.03
        l.new(geo.outputs["Position"], warp.inputs["Vector"])
        add.operation, add.inputs[1].default_value = "MULTIPLY_ADD", (34, 34, 0)
        l.new(warp.outputs["Color"], add.inputs[0]), l.new(geo.outputs["Position"], add.inputs[2]), l.new(add.outputs[0], cell.inputs["Vector"])
        cell.voronoi_dimensions, cell.feature = "2D", "SMOOTH_F1"
        cell.inputs["Scale"].default_value = 0.040
        l.new(cell.outputs["Distance"], line.inputs["Value"])
        line.inputs["From Min"].default_value, line.inputs["From Max"].default_value, line.inputs["To Min"].default_value, line.inputs["To Max"].default_value = 0.35, 0.85, 0.0, 1.0
        l.new(geo.outputs["Normal"], up.inputs[0]), l.new(up.outputs["Z"], side.inputs["Value"])
        keep.operation = "MULTIPLY"
        l.new(line.outputs["Result"], keep.inputs[0]), l.new(side.outputs["Result"], keep.inputs[1])
        p.inputs["Emission Color"].default_value = (*[min(1, c * 2.2 + 0.02) for c in colour], 1)
        l.new(keep.outputs[0], p.inputs["Emission Strength"])
        WARPS.append(warp.inputs["W"])
    if light:
        p.inputs["Emission Color"].default_value, p.inputs["Emission Strength"].default_value = (*colour, 1), 1.0
    l.new(p.outputs[0], mix.inputs[2]), l.new(mix.outputs[0], out.inputs["Surface"])
    return m


WARPS, CLARITY = [], []


def mesh(name, v, f, mats, which=None, soft=True):
    d = bpy.data.meshes.new(name)
    d.from_pydata([tuple(p) for p in v], [], f)
    for m in mats:
        d.materials.append(m)
    if which is not None:
        d.polygons.foreach_set("material_index", which)
    if soft:
        d.shade_smooth()
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    return o


red, black, tooth, scar = paint("Eye flesh", (0.30, 0.03, 0.02), 0.3, dapple=False), paint("Eye", (0.10, 0.09, 0.03), 0.08, dapple=False), paint("Tooth", (0.72, 0.66, 0.50), 0.35, dapple=False), paint("Scar", (0.62, 0.50, 0.46), 0.6)
dark, pale, rust, dull = paint("Charcoal", (0.050, 0.056, 0.060), 0.42), paint("Slate", (0.30, 0.33, 0.33), 0.45), paint("Rust", (0.24, 0.055, 0.035), 0.5), paint("Pale rust", (0.42, 0.19, 0.14), 0.5)
if REAL:
    def hide(name, picture, light, rich, warm=(1, 1, 1)):
        """The real skin, in the same water as everything else, made paler or darker for each fish."""
        m = paint(name, [c * light for c in (0.10, 0.08, 0.075)], 0.40)
        n, l = m.node_tree.nodes, m.node_tree.links
        folder = OUT.parent / "model"
        skin, tone, tint, bump, lump = (n.new(f"ShaderNode{k}") for k in ("TexImage", "HueSaturation", "Mix", "TexImage", "NormalMap"))
        skin.image, bump.image = bpy.data.images.load(str(folder / picture), check_existing=True), bpy.data.images.load(str(folder / "raw/Image_2.png"), check_existing=True)
        bump.image.colorspace_settings.name = "Non-Color"
        tone.inputs["Saturation"].default_value, tone.inputs["Value"].default_value = rich, light
        tint.data_type, tint.blend_type, tint.inputs["Factor"].default_value, tint.inputs["B"].default_value = "RGBA", "MULTIPLY", 1, (*warm, 1)
        lump.inputs["Strength"].default_value = 0.5
        l.new(skin.outputs[0], tone.inputs["Color"]), l.new(tone.outputs[0], tint.inputs["A"]), l.new(tint.outputs["Result"], n["Principled BSDF"].inputs["Base Color"])
        l.new(bump.outputs[0], lump.inputs["Color"]), l.new(lump.outputs[0], n["Principled BSDF"].inputs["Normal"])
        return m

    ivory = paint("Real tooth", (0.60, 0.50, 0.33), 0.28, dapple=False)
    root, blend = ivory.node_tree.nodes.new("ShaderNodeAttribute"), ivory.node_tree.nodes.new("ShaderNodeMix")
    root.attribute_name, blend.data_type = "rise", "RGBA"
    blend.inputs["A"].default_value, blend.inputs["B"].default_value = (0.20, 0.12, 0.06, 1), (0.66, 0.58, 0.42, 1)
    ivory.node_tree.links.new(root.outputs["Fac"], blend.inputs["Factor"]), ivory.node_tree.links.new(blend.outputs["Result"], ivory.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    whole = bpy.data.meshes.new("Real fish")
    whole.from_pydata(F.VERTS.tolist(), [], SKIN["f"].tolist() + (SKIN["tf"] + F.BODY).tolist())
    whole.uv_layers.new().data.foreach_set("uv", np.concatenate([SKIN["uv"].reshape(-1), np.zeros(len(SKIN["tf"]) * 8)]))
    whole.attributes.new("rise", "FLOAT", "POINT").data.foreach_set("value", np.concatenate([np.ones(F.BODY), SKIN["rise"] ** 0.7]).astype("f4"))
    whole.shade_smooth()

    def real_fish(name, skin):
        d = whole.copy()
        d.materials.append(skin), d.materials.append(ivory)
        d.polygons.foreach_set("material_index", np.r_[np.zeros(len(SKIN["f"]), int), np.ones(len(SKIN["tf"]), int)])
        o = bpy.data.objects.new(name, d)
        scene.collection.objects.link(o)
        return o


HUNTER = mesh("Hunter", VERTS, FACES, [dark, rust, tooth, black, red, scar], MATS)
PREY = mesh("Smaller", VERTS, FACES, [pale, dull, tooth, black, red, pale], MATS)
brown, black_ = paint("Brown", (0.085, 0.066, 0.046), 0.42), paint("Giant", (0.030, 0.033, 0.036), 0.40)
OTHER = mesh("Second", VERTS, FACES, [brown, rust, tooth, black, red, brown], MATS)
BIGGEST = mesh("Giant", VERTS, FACES, [black_, rust, tooth, black, red, black_], MATS)


def bed(x, y):
    return 7 * noise.fractal(Vector((x * 0.008, y * 0.008, 3)), 1, 2, 4) + 0.0007 * max(0, abs(x) - 60) ** 2


def floor(x, y):  # The course's bed: flatter, and no banks
    return 9 * noise.fractal(Vector((x * 0.007, y * 0.007, 11)), 1, 2, 4)


mud, stone, weed = paint("Mud", (0.115, 0.105, 0.075), 0.9), paint("Stone", (0.16, 0.165, 0.15), 0.85), paint("Weed", (0.060, 0.090, 0.030), 0.6)
n = 130
side = [(-520 + 1040 * i / n) for i in range(n + 1)]
mesh("Bed", [(x, y + 80, bed(x, y + 80)) for y in side for x in side], [(k, k + 1, k + n + 2, k + n + 1) for j in range(n) for k in range(j * (n + 1), j * (n + 1) + n)], [mud])
LONG = STILL * SPEED - CHASE * SPEED + 900
gx, gy = np.linspace(-300, 300, 61), np.linspace(-500, LONG, int((LONG + 500) / 10) + 1)
mesh("Course", [(X0 + x, y, floor(x, y)) for y in gy for x in gx], [(j * 61 + i, j * 61 + i + 1, j * 61 + i + 62, j * 61 + i + 61) for j in range(len(gy) - 1) for i in range(60)], [paint("Dark mud", (0.062, 0.058, 0.044), 0.9)])
BIG_STONES, LONG_STONES = [], []
v, f = [], []
base = [(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)) for b in (-0.9, -0.2, 0.5, 1.1) for a in np.arange(7) * math.tau / 7] + [(0, 0, 1)]
for k in range(1500):
    x, y, r = rng.uniform(-330, 330), rng.uniform(-240, 400), min(15, math.exp(rng.gauss(0.7, 0.75)))
    if r > 6 and abs(x) < 70:
        continue
    b = len(v)
    BIG_STONES.append((x, y, r))
    v += [(x + r * p[0] * rng.uniform(0.8, 1.2), y + r * p[1] * rng.uniform(0.8, 1.2), bed(x, y) + r * 0.62 * p[2]) for p in base]
    f += [(b + 7 * j + i, b + 7 * j + (i + 1) % 7, b + 7 * j + 7 + (i + 1) % 7, b + 7 * j + 7 + i) for j in range(3) for i in range(7)] + [(b + 21 + i, b + 21 + (i + 1) % 7, b + 28) for i in range(7)]
mesh("Stones", v, f, [stone], soft=False)
v, f = [], []
for k in range(4600):
    x, y, r = rng.uniform(-230, 230), rng.uniform(-450, LONG - 40), min(26, math.exp(rng.gauss(1.0, 0.85)))
    if abs(x) < 48:
        r = min(r, 4)
    b, z = len(v), floor(x, y)
    LONG_STONES.append((X0 + x, y, r))
    v += [(X0 + x + r * p[0] * rng.uniform(0.8, 1.2), y + r * p[1] * rng.uniform(0.8, 1.2), z + r * 0.62 * p[2]) for p in base]
    f += [(b + 7 * j + i, b + 7 * j + (i + 1) % 7, b + 7 * j + 7 + (i + 1) % 7, b + 7 * j + 7 + i) for j in range(3) for i in range(7)] + [(b + 21 + i, b + 21 + (i + 1) % 7, b + 28) for i in range(7)]
mesh("Course stones", v, f, [paint("Dark stone", (0.085, 0.090, 0.082), 0.85)], soft=False)
v, f, root = [], [], []
beds = [(X0 + side_ * rng.uniform(58, 150), y, rng.randint(14, 34)) for side_ in (-1, 1) for y in np.arange(-300, LONG - 100, 95)]
WEED_BEDS = (*beds, (-62, 60, 26), (58, 20, 24), (-88, 150, 30), (84, 120, 26), (-50, -70, 26), (40, -95, 30), (-120, 10, 30), (125, 40, 26), (66, 215, 12), (-72, 250, 14))
for cx, cy, many in WEED_BEDS:
    for _ in range(many):
        x, y, tall, turn = rng.gauss(cx, 13), rng.gauss(cy, 13), rng.uniform(45, 130), rng.uniform(0, 3.14)
        b, low = len(v), bed(x, y) if x < 900 else floor(x - X0, y)
        for s in range(9):
            w = 1.5 * (1 - (s / 8) ** 3) + 0.1
            for e in (-1, 1):
                v.append((x + e * w * math.cos(turn), y + e * w * math.sin(turn), low + tall * s / 8))
                root.append((x, y, s / 8, tall))
        f += [(b + 2 * s, b + 2 * s + 1, b + 2 * s + 3, b + 2 * s + 2) for s in range(8)]
CLEARED = {}  # Reeds that would stand between the lens and the fish, worked out once per shot so none pops in or out


def in_the_way(t):
    if t >= CHASE:
        return np.zeros(len(ROOT), bool)
    every = CUTS
    cut = max(c for c in every if c <= t)
    if cut not in CLEARED:
        gone = np.zeros(len(ROOT), bool)
        for q in np.linspace(cut, min([c for c in every if c > cut] + [END]) - 0.05, 6):
            *_, cam, aim, _ = state(q)
            run = (aim - cam)[:2]
            k = np.clip(((ROOT[:, :2] - cam[:2]) @ run) / run.dot(run), -0.3, 1)
            gone |= np.hypot(*(ROOT[:, :2] - cam[:2] - k[:, None] * run).T) < 34
        CLEARED[cut] = gone
    return CLEARED[cut]


if SET:
    import riverbed as wet

    wet.underwater()
    for name in ("Bed", "Stones", "Course", "Course stones"):
        bpy.data.objects.remove(bpy.data.objects[name])
    HOMES = wet.bed_and_stones(scene, paint, bed, floor, X0, LONG, BIG_STONES, LONG_STONES)
    v, f, root, OWN = wet.weeds(WEED_BEDS, bed, floor, X0)
    weed = wet.weed_paint(paint)
WEED_AT, ROOT = A(v), A(root)
REEDS = []  # The two sets keep their own reeds, so only the ones in view are redrawn; those by the still camera sway, the rest rush past
for name, mine in (("Weed", ROOT[:, 0] < 900), ("Course weed, passing", (ROOT[:, 0] > 900) & (np.abs(ROOT[:, 1] - HOLD[1]) >= 260)), ("Course weed, still", (ROOT[:, 0] > 900) & (np.abs(ROOT[:, 1] - HOLD[1]) < 260))):
    which = np.flatnonzero(mine)
    new = np.full(len(ROOT), -1)
    new[which] = np.arange(len(which))
    REEDS.append((mesh(name, WEED_AT[which], [tuple(int(new[q]) for q in face) for face in f if mine[face[0]]], [weed]), which))
    if SET:
        for key, vals in (("own", OWN), ("high", ROOT[:, 2])):
            REEDS[-1][0].data.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", vals[which].astype("f4"))
spot = A([(rng.uniform(-150, 150), rng.uniform(-60, 330), rng.uniform(6, 190)) for _ in range(2600)])
size = A([0.10 * math.exp(rng.gauss(0, 0.5)) for _ in spot])
tet = A([(1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1)], float)
speck = paint("Speck", (0.34, 0.40, 0.33), 1, True, False)
MOTES = mesh("Specks", (spot[:, None] + tet[None] * size[:, None, None]).reshape(-1, 3), [tuple(4 * i + k for k in q) for i in range(len(spot)) for q in ((0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2))], [speck], soft=False)


def cloud(name, colour, strength):
    """A soft round puff that always faces the camera."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n_, l = m.node_tree.nodes, m.node_tree.links
    n_.remove(n_["Principled BSDF"])
    uv, dist, ramp, tex, mul, glow, clear, mix, info, k2 = (n_.new(f"ShaderNode{k}") for k in ("TexCoord", "VectorMath", "MapRange", "TexNoise", "Math", "Emission", "BsdfTransparent", "MixShader", "ObjectInfo", "Math"))
    dist.operation = "LENGTH"
    l.new(uv.outputs["Object"], dist.inputs[0]), l.new(dist.outputs["Value"], ramp.inputs["Value"])
    ramp.interpolation_type = "SMOOTHSTEP"
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 1, 0
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 1.7, 5
    l.new(uv.outputs["Object"], tex.inputs["Vector"])
    mul.operation = k2.operation = "MULTIPLY"
    l.new(ramp.outputs["Result"], mul.inputs[0]), l.new(tex.outputs["Fac"], mul.inputs[1])
    l.new(mul.outputs[0], k2.inputs[0]), l.new(info.outputs["Alpha"], k2.inputs[1])
    glow.inputs["Color"].default_value, glow.inputs["Strength"].default_value = (*colour, 1), strength
    l.new(k2.outputs[0], mix.inputs["Fac"]), l.new(clear.outputs[0], mix.inputs[1]), l.new(glow.outputs[0], mix.inputs[2]), l.new(mix.outputs[0], n_["Material Output"].inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


silt = cloud("Silt", (0.085, 0.085, 0.062), 1.0)
PUFFS = []  # start, where, how big, how long, how thick
for k in range(5):
    PUFFS.append((MISS + 0.02, (rng.uniform(2, 34), rng.uniform(30, 74), rng.uniform(8, 26)), rng.uniform(16, 26), 4.5, 0.8))
for k in range(9):
    PUFFS.append((19.6 + 0.35 * k, (rng.uniform(-32, 22), rng.uniform(70, 124), rng.uniform(4, 20)), rng.uniform(20, 34), 7, 0.6))
for k in range(8):
    PUFFS.append((FREE + 0.02 * k, (rng.uniform(-60, -4), rng.uniform(70, 124), rng.uniform(8, 40)), rng.uniform(20, 36), 5, 0.9))
CARDS = [mesh(f"Puff {k}", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], [silt]) for k in range(len(PUFFS))]


def ribbon():
    """Blood: one sheet of soft squares, each with its own cloudiness, so hundreds cost no more than one."""
    m = bpy.data.materials.new("Blood")
    m.use_nodes = True
    n_, l = m.node_tree.nodes, m.node_tree.links
    n_.remove(n_["Principled BSDF"])
    at, thick, part, flat, dist, ramp, tex, cut_, mul, k2, glow, clear, mix = (n_.new(f"ShaderNode{k}") for k in ("Attribute", "Attribute", "SeparateXYZ", "CombineXYZ", "VectorMath", "MapRange", "TexNoise", "MapRange", "Math", "Math", "Emission", "BsdfTransparent", "MixShader"))
    at.attribute_name, thick.attribute_name = "spot", "thick"
    l.new(at.outputs["Vector"], part.inputs[0]), l.new(part.outputs["X"], flat.inputs["X"]), l.new(part.outputs["Y"], flat.inputs["Y"])
    dist.operation = "LENGTH"
    l.new(flat.outputs[0], dist.inputs[0]), l.new(dist.outputs["Value"], ramp.inputs["Value"])
    ramp.interpolation_type = "SMOOTHSTEP"
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 1, 0
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value, tex.inputs["Distortion"].default_value = 1.5, 5, 1.2
    l.new(at.outputs["Vector"], tex.inputs["Vector"]), l.new(tex.outputs["Fac"], cut_.inputs["Value"])
    cut_.inputs["From Min"].default_value, cut_.inputs["From Max"].default_value = 0.24, 0.62
    mul.operation = k2.operation = "MULTIPLY"
    l.new(ramp.outputs["Result"], mul.inputs[0]), l.new(cut_.outputs["Result"], mul.inputs[1])
    l.new(mul.outputs[0], k2.inputs[0]), l.new(thick.outputs["Fac"], k2.inputs[1])
    glow.inputs["Color"].default_value = (0.120, 0.005, 0.004, 1)
    l.new(k2.outputs[0], mix.inputs["Fac"]), l.new(clear.outputs[0], mix.inputs[1]), l.new(glow.outputs[0], mix.inputs[2]), l.new(mix.outputs[0], n_["Material Output"].inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


BLEED = []  # When, where, which way it drifts, how big at first, how thick
bl = random.Random(4)
for when in np.arange(BITE + 0.05, 45, 1 / 48):
    if CUTS[5] <= when < AGAIN or CUTS[5] <= when < CUTS[6] and int(when * 48) % 3 or when < RUSH and int(when * 48) % 3 or when > 39.9:
        continue
    prey = state(when)[1]
    if prey is None:
        continue
    pulse = 0.62 + 0.38 * math.sin(when * 21) if when > RUSH else 0.55
    where = prey.place([(-38 + bl.uniform(-4, 4), bl.uniform(-2, 2), bl.uniform(-3, 3))])[0]
    BLEED.append((when, where, A([bl.gauss(0, 1) for _ in range(3)]) * 1.0, bl.uniform(4.0, 6.5) if when > RUSH else bl.uniform(2.6, 4.2), pulse))
for k in range(130):  # What it had already lost before the chase picks it up
    when = CHASE - k / 48
    where, _ = flee(when)
    BLEED.append((when, where - A((0, 21, 0)), A([bl.gauss(0, 1) for _ in range(3)]), bl.uniform(4.0, 6.5), 0.62 + 0.38 * math.sin(when * 21)))
WHEN, WHERE, DRIFT, WIDTH, THICK = (A([b[k] for b in BLEED]) for k in range(5))
COURSE = WHERE[:, 0] > 900
if SET:  # From above the pulses read as separate blots, so the flow between them never drops as low
    THICK = np.where(COURSE, 0.52 + 0.42 * THICK, THICK)
BLOOD = mesh("Blood", np.zeros((4 * len(BLEED), 3)), [tuple(4 * i + k for k in range(4)) for i in range(len(BLEED))], [ribbon()], soft=False)
corner = A([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
tag = BLOOD.data.attributes.new("spot", "FLOAT_VECTOR", "POINT")
tag.data.foreach_set("vector", np.concatenate([np.tile(corner, (len(BLEED), 1)), np.repeat(np.arange(len(BLEED)) * 0.37, 4)[:, None]], 1).astype("f4").ravel())
BLOOD.data.attributes.new("thick", "FLOAT", "POINT")
NEARBY = 26.0  # How far off its path a passing hunter stirs the trail


def bleed(t, second, giant):
    """The trail at this moment: every puff spreads, thins and drifts, and the hunters stir it as they go through."""
    age = np.where(WHEN < CUTS[5], water(t) - WHEN, np.where(WHEN < CUTS[6], water(t) - A([water(q) for q in WHEN]), t - WHEN))
    here = (age > 0) & (COURSE == (t >= CHASE)) & ((t < RUSH) | (WHEN >= RUSH - 0.5)) & ((t < CUTS[5]) | (WHEN >= AGAIN)) & (np.abs(WHERE[:, 1] - (CAM.location.y if t >= CHASE else WHERE[:, 1])) < 420)
    k = np.clip(age, 0, None)
    r = WIDTH * (1 + 1.1 * k**0.40 * np.where(COURSE, 1, 0.75))
    a = THICK * np.clip(age * 14, 0, 1) * np.where(COURSE, 1.05 / (1 + 0.03 * k), np.where(WHEN < CUTS[6], 0.75, 0.5) * np.exp(-k / 1.5))
    p = WHERE + DRIFT * (3.0 * k**0.6)[:, None]
    p[:, 0] += np.where(COURSE, 5 * np.sin(WHERE[:, 1] * 0.045 + t * 0.35) * np.clip(k / 5, 0, 1), 0)
    p[:, 2] += np.where(COURSE, 0, 7 * k**0.7)
    if SET:  # Hanging in slow water: the older it is, the thinner it gets and the farther the current has carried it
        old = np.where(COURSE, np.clip(k - 3, 0, None), 0)
        p[:, 0] += 0.75 * old + 0.35 * old * np.sin(WHERE[:, 1] * 0.031 + 1.3)
        p[:, 1] -= 0.30 * old
        a, r = a / (1 + 0.035 * old), r * (1 + 0.012 * old)
    for f_ in (second,):
        if f_ is not None:
            body = f_.place(np.stack([np.linspace(-55, 55, 24), np.zeros(24), np.zeros(24)], 1))[:, :2]
            gap = p[:, None, :2] - body[None]
            d = np.hypot(gap[..., 0], gap[..., 1])
            i = d.argmin(1)
            push = np.clip(1 - d.min(1) / NEARBY, 0, 1)
            p[:, :2] += gap[np.arange(len(p)), i] / np.maximum(d.min(1), 1)[:, None] * (push * 11)[:, None]
    if t < CHASE:  # Nothing red pressed against the lens
        a = a * np.clip((np.linalg.norm(p - A(CAM.location), axis=1) - (25 if CUTS[7] <= t < CUTS[8] else 60)) / (25 if CUTS[7] <= t < CUTS[8] else 70), 0, 1)
    r = np.where(here & (a > 0.012), r, 0)  # What has faded out isn't drawn at all
    face = CAM.rotation_euler.to_matrix()
    right, up = A(face.col[0]), A(face.col[1])
    v_ = p[:, None] + (corner[None, :, 0, None] * right + corner[None, :, 1, None] * up) * r[:, None, None]
    BLOOD.data.vertices.foreach_set("co", v_.astype("f4").ravel())
    BLOOD.data.attributes["thick"].data.foreach_set("value", np.repeat(np.clip(a, 0, 1), 4).astype("f4"))
    BLOOD.data.update()


ball = A([(0, 0, 1), *[(math.cos(q) * c, math.sin(q) * c, z) for z, c in ((0.5, 0.866), (-0.5, 0.866)) for q in np.arange(8) * math.tau / 8], (0, 0, -1)])
if SET:  # Rounder, and wobbling out of true the way big bubbles do
    rings, around = 9, 16
    ball = A([(math.cos(q) * math.sin(z), math.sin(q) * math.sin(z), 0.86 * math.cos(z)) for z in np.linspace(0.02, math.pi - 0.02, rings) for q in np.arange(around) * math.tau / around])
skin = [(0, 1 + k, 1 + (k + 1) % 8) for k in range(8)] + [(1 + k, 9 + k, 9 + (k + 1) % 8, 1 + (k + 1) % 8) for k in range(8)] + [(17, 9 + (k + 1) % 8, 9 + k) for k in range(8)]
if SET:
    skin = [(16 * i + k, 16 * i + 16 + k, 16 * i + 16 + (k + 1) % 16, 16 * i + (k + 1) % 16) for i in range(rings - 1) for k in range(16)]
AIR = [(A([bl.gauss(0, 1), bl.gauss(0, 1), bl.gauss(0.3, 1)]), bl.uniform(10, 55), math.exp(bl.gauss(-0.9, 0.55))) for _ in range(120)]
BUBBLES = mesh("Bubbles", np.zeros((len(ball) * len(AIR), 3)), [tuple(len(ball) * i + k for k in q) for i in range(len(AIR)) for q in skin], [paint("Bubble", (0.55, 0.68, 0.62), 0.08, dapple=False)])
BURST = striking(BITE)[0].bite()


def bubbles(t):
    """Air torn loose by the jaws. In the replay it hangs still, which is what says slow motion."""
    q = real(t) - LAUNCH if CUTS[4] <= t < CUTS[6] else -1
    BUBBLES.hide_render = q <= 0
    if q > 0:
        v_ = [BURST + way / np.linalg.norm(way) * far * (1 - math.exp(-q * 13)) + A((0, 0, 16 * q)) + ball * r for way, far, r in AIR]
        BUBBLES.data.vertices.foreach_set("co", np.concatenate(v_).astype("f4").ravel())
        BUBBLES.data.update()


shaft = cloud("Shaft", (0.20, 0.34, 0.28), 1.0)
SHAFTS = [(mesh(f"Shaft {k}", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], [shaft]), rng.uniform(-110, 110), rng.uniform(-60, 60), rng.uniform(9, 24)) for k in range(9)]

world = scene.world = bpy.data.worlds.new("Water")
world.use_nodes = True
nodes, links = world.node_tree.nodes, world.node_tree.links
co, part, ramp, lit, seen, pick, back = (nodes.new(f"ShaderNode{k}") for k in ("TexCoord", "SeparateXYZ", "MapRange", "Mix", "LightPath", "MixShader", "Background"))
links.new(co.outputs["Generated"], part.inputs[0]), links.new(part.outputs["Z"], ramp.inputs["Value"])
ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = -0.75, 0.45
lit.data_type = "RGBA"
lit.inputs["A"].default_value, lit.inputs["B"].default_value = (*LOW_FOG, 1), (*HIGH_FOG, 1)
links.new(ramp.outputs["Result"], lit.inputs["Factor"]), links.new(lit.outputs["Result"], back.inputs["Color"])
nodes["Background"].inputs["Color"].default_value, nodes["Background"].inputs["Strength"].default_value = (0.30, 0.46, 0.42, 1), 0.55
links.new(seen.outputs["Is Camera Ray"], pick.inputs["Fac"]), links.new(nodes["Background"].outputs[0], pick.inputs[1]), links.new(back.outputs[0], pick.inputs[2]), links.new(pick.outputs[0], nodes["World Output"].inputs["Surface"])
for name, turn, power, colour in (("Day", (14, -16, 0), 3.4, (0.80, 1, 0.92)), ("Edge", (68, 0, 160), 1.1, (0.62, 0.86, 0.90))):
    lamp = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
    lamp.data.energy, lamp.data.color, lamp.data.angle, lamp.rotation_euler = power, colour, 0.12, [math.radians(q) for q in turn]
    scene.collection.objects.link(lamp)
CAM = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(CAM)
scene.camera = CAM
CAM.data.sensor_fit, CAM.data.sensor_height, CAM.data.clip_start, CAM.data.clip_end = "VERTICAL", 36, 1, 3000
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
scene.eevee.taa_render_samples = 12
scene.eevee.shadow_pool_size = "1024"
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", 0.9


if REAL:
    for o in (HUNTER, PREY, OTHER, BIGGEST):
        bpy.data.objects.remove(o)
    HUNTER, PREY = real_fish("Hunter", hide("Hunter skin", "skin_scar.png", 0.85, 1.0)), real_fish("Smaller", hide("Smaller skin", "skin.png", 1.9, 1.05, (0.97, 1.0, 1.0)))
    OTHER, BIGGEST = real_fish("Second", hide("Second skin", "skin.png", 0.80, 0.9, (1, 0.94, 0.84))), real_fish("Giant", hide("Giant skin", "skin.png", 0.62, 0.8))


if SET:
    wet.wisps(BLOOD.active_material), wet.air(BUBBLES.active_material)
    for name in ("Hunter skin", "Smaller skin", "Second skin", "Giant skin"):  # Water takes most of the shine off a wet fish
        gloss = bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs
        gloss["Specular IOR Level"].default_value, gloss["Roughness"].default_value = 0.20, 0.46
    for m in bpy.data.materials:
        if m.use_nodes:
            wet.soak(m)
    if os.environ.get("ENGINE") == "cycles":
        scene.render.engine = "CYCLES"
        bpy.context.preferences.addons["cycles"].preferences.compute_device_type = "OPTIX"
        bpy.context.preferences.addons["cycles"].preferences.get_devices()
        for d in bpy.context.preferences.addons["cycles"].preferences.devices:
            d.use = d.type == "OPTIX"
        scene.cycles.device, scene.cycles.use_denoising, scene.cycles.denoiser = "GPU", True, "OPTIX"
        scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces, scene.cycles.transparent_max_bounces = 4, 2, 2, 48
        scene.render.use_persistent_data = True
    scene.render.resolution_percentage = int(os.environ.get("SIZE", 100))  # 150 is full film size, 1080 by 1920
    scene.cycles.samples = int(os.environ.get("SAMPLES", 32))
    scene.eevee.taa_render_samples = int(os.environ.get("SAMPLES", 24))
    CAM.data.dof.use_dof = True
    size *= 0.55
    scene.view_settings.look, scene.view_settings.exposure = "AgX - Medium High Contrast", 1.05
    nodes["Background"].inputs["Strength"].default_value = 0.34
    for lamp in bpy.data.objects:
        if lamp.type == "LIGHT" and lamp.name == "Day":
            lamp.data.energy, lamp.data.color, lamp.data.angle = 5.2, (1.0, 0.98, 0.84), 0.07


def put(o, pose):
    o.hide_render = pose is None
    if pose is not None:
        o.data.vertices.foreach_set("co", (pose.whole() if REAL else pose.place(VERTS, PART)).astype("f4").ravel())
        o.data.update()


bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
scene.render.motion_blur_shutter = 0.5


def blur(t):
    """Real motion blur for the overhead shots, where the bed would otherwise judder past."""
    on = CHASE <= t < 40.2
    scene.render.use_motion_blur = on
    for o in (CAM, PREY, HUNTER):
        o.animation_data_clear()
    if not on:
        return
    a, b = state(max(CHASE, t - 1 / FPS) if t < STILL else max(STILL, t - 1 / FPS)), state(min(t + 1 / FPS, (STILL if t < STILL else 60) - 1e-4))
    span = {id(CAM): (a[4], b[4])}
    for o, i in ((PREY, 1), (HUNTER, 0)):
        span[id(o)] = (a[i].spot, b[i].spot) if a[i] is not None and b[i] is not None else (A((0, 0, 0)), A((0, 0, 0)))
    for o in (CAM, PREY, HUNTER):
        x, y = span[id(o)]
        mid = Vector(o.location) if o is CAM else Vector((0, 0, 0))
        for n_, way in ((0, -1), (2, 1)):
            o.location = mid + Vector((y - x) / 2 * way)
            o.keyframe_insert("location", frame=n_)
    scene.frame_set(1)


def focus(h, s, cam, aim):
    """What the eye goes to: whichever fish's head is nearest the middle of the picture, the smaller one if it's close."""
    way = (aim - cam) / np.linalg.norm(aim - cam)
    best = []
    for fish, less in ((h, 0.0), (s, 0.06)):
        if fish is not None:
            for at in (30, 45, -20):
                p = fish.place([(at, 0, 0)])[0] - cam
                if p @ way > 15:
                    best.append((1 - p @ way / np.linalg.norm(p) - less * 0.2, tuple(cam + p)))
    return A(min(best)[1]) if best else aim


def draw(frame):
    t = (frame - 1) / FPS
    h, s, second, giant, cam, aim, lens = state(t)
    put(HUNTER, h), put(PREY, s), put(OTHER, second), put(BIGGEST, giant)
    w = water(t)
    if SET:
        HOMES[0].hide_render, HOMES[1].hide_render = t >= CHASE, t < CHASE
        wet.LIGHT["clock"].default_value = w * 0.55 / 0.034  # Blender scales this clock along with the pattern
    else:
        for name in ("Bed", "Stones", "Course", "Course stones"):
            bpy.data.objects[name].hide_render = (t >= CHASE) != name.startswith("Course")
    above = aim is None
    if above:
        aim = cam - A((0, 0, 100.0))
    for q in CLARITY:
        q.default_value = 0.9984 if above else 0.9968 if t >= RUSH else 0.9945
    jolt = sum(math.exp(-max(0, t - at) * k) * (t > at) for at, k in ((MISS + 0.08, 5), (BITE, 4), (RAMP + 0.35, 4), (FREE + 0.12, 4))) if t < CHASE else 0
    sway = A([noise.noise(Vector((t * 0.55, k, 0))) for k in (1.5, 7.5, 13.5)])
    kick = A([noise.noise(Vector((t * 11, k, 5))) for k in (2.5, 8.5, 14.5)]) * jolt
    pos, to = Vector(cam + sway * 1.6 + kick * 2.2), Vector(aim + sway * 0.8)
    CAM.location = pos
    CAM.rotation_euler = (0, 0, 0) if above else (to - pos).to_track_quat("-Z", "Y").to_euler()
    if above:
        CAM.location = pos = Vector(cam + sway * (0.8 if t < STILL else 0))
    CAM.data.lens = lens
    if SET:
        for q, base in zip(wet.LIGHT["fade"], (0.9992, 0.9999, 0.9996) if above else (0.9976, 0.9996, 0.9988)):
            q.default_value = base
        CAM.data.dof.focus_distance = float(np.linalg.norm(cam - (A((*cam[:2], 95.0)) if above else focus(h, s, cam, aim))))
        CAM.data.dof.aperture_fstop = lens * 0.001 / (0.6 if above else 0.8)  # An opening this many centimetres across
    push = ROOT[:, 2] ** 1.6 * ROOT[:, 3] * 0.13
    x = WEED_AT.copy()
    x[:, 0] += push * (np.sin(w * 0.9 + ROOT[:, 0] * 0.05 + ROOT[:, 2] * 1.6) + 0.4)
    x[:, 1] += push * 0.6 * np.sin(w * 0.7 + ROOT[:, 1] * 0.06 + ROOT[:, 2] * 1.3)
    for at, hub in ((MISS + 0.06, (14, 56)), (FREE + 0.1, (-20, 100))):
        if t > at:
            far = np.hypot(ROOT[:, 0] - hub[0], ROOT[:, 1] - hub[1])
            x[:, 0] += push * 2.2 * np.sign(ROOT[:, 0] - hub[0]) * np.exp(-far / 60) * math.exp(-(t - at) * 1.3) * math.sin(min(1.57, (t - at) * 9))
    x[in_the_way(t), 2] = -300
    for (o, which), on, moves in zip(REEDS, (t < CHASE, CHASE <= t < STILL + 0.1, t >= CHASE), (True, False, t >= STILL)):
        o.hide_render = not on
        if on and moves:
            o.data.vertices.foreach_set("co", x[which].astype("f4").ravel())
            o.data.update()
    loose = spot
    if above:  # The same specks, wrapped round the camera wherever it goes
        loose = np.stack([X0 + spot[:, 0], cam[1] + (spot[:, 1] - cam[1]) % 390 - 195, spot[:, 2] * 1.7], 1)
    close = np.linalg.norm(loose - cam, axis=1) < 55
    MOTES.data.vertices.foreach_set("co", (loose[:, None] + tet[None] * np.where(close, 0, size)[:, None, None]).astype("f4").ravel())
    MOTES.data.update()
    MOTES.location = (3.0 * math.sin(w * 0.4), 4.0 * math.sin(w * 0.23), 3.0 * math.sin(w * 0.31))
    for q in WARPS:
        q.default_value = w * 0.35
    face = CAM.matrix_world.to_quaternion() if False else CAM.rotation_euler.to_quaternion()
    for o, (at, where, big, last, thick) in zip(CARDS, PUFFS):
        k = (t - at) / last
        o.hide_render = not 0 < k < 1 or (at < 8 <= t) or t >= CHASE or (at < RUSH <= t and at < FREE)
        if not o.hide_render:
            r = big * (0.45 + 1.0 * k**0.5)
            o.matrix_world = Matrix.LocRotScale(Vector(where) + Vector((0, 0, 9 * k)), face, (r, r, r))
            o.color = (1, 1, 1, thick * min(1, k * 9) * (1 - k) ** 1.2)
    bleed(t, second, giant), bubbles(t)
    flat = Vector((to.x - pos.x, to.y - pos.y, 0))
    steep = 0 if above else flat.length / (to - pos).length
    flat.normalize()
    for k, (o, across, deep, r) in enumerate(SHAFTS):
        o.hide_render = steep < 0.6
        mid = pos + flat * (190 + deep) + Vector((-flat.y, flat.x, 0)) * across
        mid.z = 150
        o.matrix_world = Matrix.Translation(mid) @ Matrix.Rotation(math.radians(13), 4, flat) @ face.to_matrix().to_4x4() @ Matrix.Diagonal((r, 190, 1, 1))
        o.color = (1, 1, 1, (0.10 + 0.07 * math.sin(w * 0.8 + k * 2.1)))
    blur(t)
    scene.render.filepath = str(OUT / f"{frame:04d}.png")
    bpy.ops.render.render(write_still=True)


OUT = Path(os.environ.get("OUT", OUT)).resolve()
OUT.mkdir(parents=True, exist_ok=True)
frames = [int(q) for q in ARGS[1:]] if ARGS[0] == "pick" else [q for q in range(int(ARGS[0]), int(ARGS[1]) + 1, int(ARGS[2]) if len(ARGS) > 2 else 1) if not (OUT / f"{q:04d}.png").exists()]
for q in frames:
    if (q - 1) / FPS < END:
        draw(q)
print("DONE", len(frames), flush=True)

"""Paint the construction sequence from the same properties and engineering surface as the scene."""

from survey import OUT, read, save, wall_paths
from plan import rect
from shapely import LineString, Point, Polygon
import shapely as sh
import math as m
import sys
import numpy as np
from whiterun_relief import (
    Relief,
    land,
    color,
    point,
    stations,
    rand,
    pick,
    SLATE,
    TILE,
    LIGHT,
    GOLD,
    BLACK,
    STONE,
    POOL,
    OAK,
    STRAW,
)
import random
from PIL import Image

D = read(OUT / "city.json")
s = D["scale"]
P = D["buildings"]
E = D["streets"]
im = Relief()
ground = np.load(OUT / "grade.npy")
water = np.load(OUT / "wet.npy")


def plate(i):
    out = Image.fromarray(im.expose(terrain))
    if i == 8:
        out.save(OUT / "Whiterun.png", compress_level=2)
        out.resize((1450, 1373), Image.Resampling.LANCZOS).save(OUT / "overview.jpg", quality=93)
        out.crop((1640, 2310, 3490, 3600)).resize((1300, 906), Image.Resampling.LANCZOS).save(
            OUT / "quarter.jpg", quality=95
        )
    out.save(OUT / (str(i) + ".webp"), quality=89, method=2)
    print("plate", i, flush=True)


def landscape():
    # Carve the open-field strips around the actual public rights of way.
    from scipy.spatial import Voronoi

    rnd = random.Random(81)
    seeds = [(rnd.uniform(-210, 1070), rnd.uniform(-580, -184)) for i in range(77)]
    seeds.extend([(rnd.uniform(838, 1110), rnd.uniform(-174, 465)) for i in range(35)])
    vs = Voronoi(seeds + [(-2000, 0), (3000, 0), (0, 3000), (0, -2500)])
    occupied = [LineString([p[:2], q[:2]]).buffer(w / 2 / s + 2) for _, _, w, p, q in E]
    occupied.extend(LineString([p[:2] for p in ps]).buffer(w / 2 / s + 5) for _, w, ps in D["water"])
    occupied.extend(rect(b["xy"], m.radians(b["yaw"]), b["w"] / s + 6, b["d"] / s + 6) for b in P)
    occupied.extend(LineString([p[:2] for p in w["ps"]]).buffer(5) for w in D["walls"])
    occupied.extend(
        Point(v).buffer(r)
        for v, r in [((484, 327), 32), ((477, 144), 23), ((640, 608), 20), ((185, 142), 14)]
    )
    occupied.extend(LineString([b["door"], b["station"]]).buffer(1.2) for b in P)
    free = Polygon(
        [
            (-215, -540),
            (1030, -540),
            (1050, -173),
            (1110, 144),
            (1070, 360),
            (900, 320),
            (845, 80),
            (815, -122),
            (697, -195),
            (484, -211),
            (321, -172),
            (183, -162),
            (-54, -167),
            (-195, -240),
        ]
    ).difference(sh.union_all(occupied))
    fields = []
    for i, p in enumerate(seeds):
        region = vs.regions[vs.point_region[i]]
        shape = Polygon(vs.vertices[region]).intersection(free).buffer(-2)
        for piece in sh.get_parts(shape):
            if piece.area < 490:
                continue
            poly = list(piece.simplify(0.8).exterior.coords)
            if any(len(r.coords) > 5 for r in piece.interiors):
                continue
            zs = [float(ground[859 - round(y), 240 + round(x)]) for x, y in poly]
            if max(zs) - min(zs) > 21:
                continue
            fields.append(
                dict(
                    ps=poly,
                    area=round(piece.area * s * s),
                    crop=rnd.choice(["pasture", "oats", "barley", "rye", "fallow"]),
                    a=rnd.uniform(-0.6, 0.6),
                )
            )
    # Keep meadow and lanes visible. Irregular stands cluster on unused slopes.
    avoid = sh.STRtree(occupied + [Polygon(f["ps"]) for f in fields])
    trees = []
    yards = []
    yard_shapes = []
    from scipy.ndimage import maximum_filter, minimum_filter

    relief = maximum_filter(ground, 7) - minimum_filter(ground, 7)
    for b in P:
        if b["phase"] < 6 and b["ward"] != "Farms":
            continue
        a = m.radians(b["yaw"])
        w = b["w"] / s - 0.8
        for length in [12, 8, 5]:
            c = point(b["xy"], a, 0, b["d"] / 2 / s + length / 2 + 3.2)
            shape = rect(c, a, w, length)
            if len(avoid.query(shape, predicate="intersects")) or any(
                shape.intersects(t) for t in yard_shapes
            ):
                continue
            if relief[859 - round(c[1]), 240 + round(c[0])] > 3.5:
                continue
            yard_shapes.append(shape)
            yards.append(
                dict(
                    owner=b["id"],
                    xy=c,
                    w=w,
                    d=length,
                    a=a,
                    kind=rnd.choice(["herbs", "wood", "greens", "vegetables"]),
                )
            )
            break
    avoid = sh.STRtree(occupied + yard_shapes + [Polygon(f["ps"]) for f in fields])
    for _ in range(2000):
        x, y = rnd.uniform(170, 780), rnd.uniform(-30, 730)
        r = rnd.uniform(1.5, 3.6)
        if not Polygon(wall_paths()[0]).contains(Point(x, y)):
            continue
        if len(avoid.query(Point(x, y), predicate="dwithin", distance=r + 1)):
            continue
        if relief[859 - round(y), 240 + round(x)] > 5:
            continue
        trees.append([x, y, r, int(rnd.random() < 0.36)])
    for _ in range(155):
        x = rnd.uniform(-233, 1250)
        y = rnd.uniform(-550, 845)
        for i in range(rnd.randint(10, 80)):
            t = (rnd.gauss(x, 24), rnd.gauss(y, 24))
            if not (-232 < t[0] < 1250 and -550 < t[1] < 850):
                continue
            r = rnd.uniform(1.5, 4.6)
            if len(avoid.query(Point(t), predicate="dwithin", distance=r + 1)):
                continue
            trees.append([*t, r, int(rnd.random() < 0.16)])
    save("landscape.json", dict(fields=fields, trees=trees, yards=yards))
    return fields, trees, yards


def countryside(fields, trees, yards):
    for y in yards:
        c = y["xy"]
        a = y["a"]
        w = y["w"]
        d = y["d"]
        im.box(c, a, w, d, OAK, 3)
        im.box(c, a, w - 0.6, d - 0.6, (127, 94, 59), 2)
        for j in np.arange(-d * 0.5 + 0.8, d * 0.5 - 0.6, 1.1):
            im.box(
                point(c, a, 0, j),
                a,
                w - 1.25,
                0.72,
                color((97, 124, 58) if y["kind"] != "wood" else (189, 141, 82), rand(0.75, 1.25)),
                3,
            )
    for field in fields:
        ps = field["ps"]
        a = field["a"]
        c = color(
            dict(
                rye=(177, 134, 66),
                oats=(188, 151, 75),
                barley=(193, 154, 91),
                pasture=(116, 126, 72),
                fallow=(135, 95, 62),
            )[field["crop"]],
            rand(0.85, 1.09),
        )
        im.poly(ps, c, 1)
        shape = Polygon(ps).buffer(-1.5)
        p = shape.centroid.coords[0]
        for i in np.arange(-200, 200, 1.7):
            line = LineString([point(p, a, -240, i), point(p, a, 240, i)])
            for part in sh.get_parts(line.intersection(shape)):
                if part.length < 3:
                    continue
                im.line(list(part.coords), color(c, rand(0.58, 0.92)), 0.56)
        im.line(ps, OAK, 0.74, 2)
        for q, _ in stations(ps, 4):
            im.disc(q, 0.46, STONE, 3)
    for x, y, r, k in trees:
        im.tree((x, y), r, k)


def masonry():
    for wall in D["walls"]:
        ps = [p[:2] for p in wall["ps"]]
        w = wall["w"] / s
        h = round(wall["h"] * 2 / s)
        for width, col, z in [
            (w + 1.6, BLACK, 4),
            (w + 0.8, (124, 111, 92), h - 2),
            (w, STONE, h),
            (w * 0.52, (108, 96, 78), h),
        ]:
            im.line(ps, col, width, z)
        for p, a in stations(ps, 2):
            for side in [-1, 1]:
                im.box(point(p, a, 0, w * 0.4 * side), a, 1, 0.64, color(STONE, rand(0.8, 1.2)), h + 3)
        if wall["name"] == "Curtain":
            for j in np.arange(20, LineString(ps).length - 14, 54):
                im.turret(LineString(ps).interpolate(j).coords[0], 3.45, 23)
    # Masonry footings on the difficult sites appear before the roofs.
    for b in P:
        fit = b["foundation"]
        w, d, a = b["w"] / s, b["d"] / s, m.radians(b["yaw"])
        if max(fit["cut"], fit["fill"]) < 2.8:
            continue
        im.box(b["xy"], a, w + 0.82, d + 0.82, (90, 78, 65), 4)
        im.box(b["xy"], a, w + 0.29, d + 0.29, (184, 167, 138), 5)
        for j in np.arange(-d * 0.41, d * 0.42, 2.6):
            im.box(point(b["xy"], a, 0, j), a, w + 0.9, 0.44, (120, 110, 92), 6)
    for p in [(185, 142), (464, -53), (115.6, 247), (-9, 224)]:
        a = 0 if p[0] == 185 else m.pi / 2
        for sign in [-1, 1]:
            im.turret(point(p, a, 0, sign * 7.25 / s), 4.4 / s, 25, TILE if p[0] == 185 else SLATE)


def roads():
    for p, r in [((477, 144), 18 / s), ((484, 327), 29 / s), ((185, 142), 10 / s), ((464, -53), 9 / s)]:
        im.disc(p, r, OAK, 2)
        im.disc(p, r - 0.5, (191, 165, 124), 3)
        for j in range(5, int(r), 2):
            for t in np.arange(0, 6.28, 1.45 / j):
                im.box(point(p, t, j), t, 1.7, 1.25, color(STONE, rand(0.8, 1.1)), 3)
    for expand in [1.05, 0.56, 0]:
        for name, k, w, p, q in E:
            col = (159, 132, 97) if k == "lane" else (193, 159, 110) if k == "cart" else (186, 170, 140)
            im.line([p, q], BLACK if expand > 1 else STONE if expand else col, w / s + expand, 3)
    for name, k, w, p, q in E:
        for pt, a in stations([p[:2], q[:2]], 1 if k == "steps" else 2.3):
            if k in ("steps", "bridge"):
                im.box(pt, a, 0.32, w / s, BLACK, 4)
                im.box(point(pt, a, 0.32), a, 0.22, w / s, LIGHT, 5)
            else:
                for j in [-0.31, 0.31]:
                    im.box(point(pt, a, 0, w * j / s), a, 2.2, 0.21, (138, 112, 85))
                im.disc(point(pt, a, rand(-1, 1), rand(-1, 1)), 0.17, color(STONE, rand(0.6, 1.2)))
    # Buttress shadows and dressed parapets for engineered spans.
    for bay in D["viaducts"]:
        name, k, w, p, q = E[bay["edge"]]
        a = m.atan2(q[1] - p[1], q[0] - p[0])
        run = m.dist(p[:2], q[:2])
        for j in [-1, 1]:
            start, end = [point(p, a, t * run, j * w * 0.485 / s) for t in (bay["start"], bay["end"])]
            im.line([start, end], BLACK, 0.53, 6)
            im.line([start, end], STONE, 0.29, 8)
            for t in np.linspace(bay["start"], bay["end"], bay["bays"] + 1):
                c = point(p, a, t * run, j * w * 0.54 / s)
                im.box(c, a, 1.46, 1.15, BLACK, 6)
                im.box(c, a, 1.18, 0.87, LIGHT, 9)
    for b in D["crossings"]:
        p, a, w = b["xy"], b["angle"], b["w"] / s
        L = b["length"] / s
        if p == [115.6, 257]:
            L = 32
        im.box(p, a, L, w + 0.8, BLACK, 6)
        for j in np.arange(-L * 0.5, L * 0.5, 0.7):
            im.box(point(p, a, j), a, 0.54, w, color((171, 126, 78), rand(0.82, 1.14)), 7)
        for j in [-1, 1]:
            im.box(point(p, a, 0, j * w * 0.47), a, L, 0.3, STONE, 9)


def structure(b):
    p, a, w, d = b["xy"], m.radians(b["yaw"]), b["w"] / s, b["d"] / s
    u = b["use"]
    h = round(b["eaves"] * 2 / s) + 3
    im.line([b["door"], b["station"]], (188, 160, 115), 1.38, 3)
    im.box(p, a, w + 1.25, d + 1.25, BLACK, 4)
    im.box(p, a, w + 0.68, d + 0.68, STONE, 5)

    for step in range(b["foundation"]["steps"]):
        im.box(
            point(b["door"], a, 0, -(0.28 + 0.31 * step) / s),
            a,
            1.65 / s,
            0.22,
            LIGHT if step % 2 else BLACK,
            6,
        )

    def t(x, y):
        return point(p, a, x * w, y * d)

    if u == "windmill":
        im.turret(p, w * 0.44, 22, STRAW)
        for j in range(4):
            b = a + j * m.pi / 2
            im.box(point(p, b, 3.4), b, 6.7, 0.53, OAK, 30)
            im.box(point(p, b, 4.2, 0.76), b, 4.7, 1.14, LIGHT, 31)
        im.disc(p, 1, GOLD, 32)
    elif u == "citadel":
        for x in [-1, 1]:
            im.roof(t(x * 0.34, 0.025), a + m.pi / 2, d * 0.78, w * 0.24, (94, 106, 106), 24, True)
            for y in [-0.32, 0.35]:
                im.turret(t(x * 0.38, y), w * 0.105, 39)
        im.roof(p, a + m.pi / 2, d * 0.99, w * 0.52, (138, 91, 47), 40, True)
        im.roof(t(0, 0.17), a, w * 0.76, d * 0.22, (164, 115, 52), 54, True)
        im.roof(t(0, -0.34), a + m.pi / 2, d * 0.34, w * 0.26, GOLD, 45, True)
    elif u == "mead hall":
        for j in range(19):
            x = j / 18 - 0.5
            span = d * (1 - 2.25 * x * x)
            im.box(t(x, 0), a, w / 18 + 0.1, span, (106, 59, 29), h + 3)
            for k in (-1, 1):
                im.box(
                    point(t(x, 0), a, 0, k * span * 0.24),
                    a,
                    w / 18 - 0.5,
                    span * 0.44,
                    color(STRAW, 1 + 0.35 * k),
                    h + 6,
                )
        im.box(p, a, w + 1, 1.3, OAK, h + 11)
        im.box(p, a, w + 1, 0.5, GOLD, h + 12)
    elif u in ("shrine", "forge", "collection court", "stock pens", "timber yard", "cistern"):
        im.box(p, a, w - 0.4, d - 0.4, (155, 125, 86), 4)
        if u in ("forge", "shrine"):
            im.disc(p, w * 0.36, BLACK, 7)
            im.disc(p, w * 0.30, STONE, 10)
            im.disc(p, w * 0.2, (206, 83, 26) if u == "forge" else SLATE, 12)
            im.disc(p, w * 0.11, GOLD, 14)
        elif u == "cistern":
            im.roof(t(0, 0.12), a + m.pi / 2, d * 0.68, w * 0.91, (77, 112, 116), 10)
            im.pool(t(0, -0.32), 1.4)
        else:
            im.roof(t(0, 0.24), a, w * 0.91, d * 0.42, SLATE, 9)
            for j in range(3):
                im.box(t((j - 1) * 0.28, -0.18), a, w * 0.18, d * 0.39, OAK, 6)
    else:
        grand = b["phase"] == 5 and min(w, d) > 8
        c = (
            pick([STRAW, (149, 99, 57), (152, 120, 78), (175, 143, 86), (119, 95, 71)])
            if not b.get("mixed")
            else pick([TILE, (162, 89, 48), SLATE])
        )
        if u in ("temple", "chapel", "granary", "watch", "bakehouse", "clan hall"):
            c = SLATE
        if grand and u not in ("chapel", "temple", "watch"):
            c = (185, 124, 55)
        if w > d:
            im.roof(p, a, w, d, c, h, grand)
        else:
            im.roof(p, a + m.pi / 2, d, w, c, h, grand)
        if grand:
            im.roof(t(0, -0.33), a + m.pi / 2, d * 0.36, w * 0.32, c, h + 4, True)
        if u in ("temple", "chapel"):
            im.turret(t(0.2, 0.22), w * 0.18, h + 10)
        if b.get("mixed"):
            im.box(t(0, -0.56), a, w * 0.68, 0.95, pick([GOLD, TILE, LIGHT]), 9)


def commons():
    p = (484, 327)
    im.disc(p, 15, STONE, 4)
    im.disc(p, 14, (87, 105, 55), 5)
    for j in range(28):
        a = j * m.pi / 14
        im.box(point(p, a, 12), a, 1, 2, STONE, 5)
    im.tree(p, 11, 2)
    im.pool(D["market"]["well"], 1.35)
    for j, stall in enumerate(D["market"]["stalls"]):
        a = stall["a"]
        q = stall["xy"]
        im.box(q, a, stall["w"] / s, stall["d"] / s, OAK, 7)
        for i in range(5):
            im.box(
                point(q, a, 0, (i - 2) * 0.56),
                a,
                2.3,
                0.55,
                LIGHT if i % 2 else TILE if j % 2 else GOLD,
                9,
            )


if __name__ == "__main__":
    terrain = land(np.load(OUT / "bluff.npy"), np.zeros_like(water))
    redo = "--detail" not in sys.argv
    if redo:
        plate(1)
    terrain = land(np.load(OUT / "bluff.npy"), water)
    for name, w, ps in D["water"]:
        if w < 6:
            im.line(ps, STONE, w / s + 1.3, 2)
            im.line(ps, POOL, w / s, 1)
        for p, a in stations([p[:2] for p in ps], 2):
            im.box(
                point(p, a, 0, rand(-0.32, 0.32) * w / s), a, rand(0.32, 2.4), 0.23, (133, 186, 172), 1
            )
    if redo:
        plate(2)
    terrain = land(ground, water)
    masonry()
    if redo:
        plate(3)
    roads()
    if redo:
        plate(4)
    commons()
    for i in [5, 6, 7]:
        for b in P:
            if b["phase"] == i:
                structure(b)
        plate(i)
    countryside(*landscape())
    plate(8)

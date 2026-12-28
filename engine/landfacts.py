"""Answer the land questions a drawing sheet leaves open: winter sun, floods, falling rock, views and closed sides.

python -m engine.landfacts riverwood

Reads the atlas data and the wider terrain. Writes facts.json, sun_hours.png and flood_m.png beside them.
"""

from __future__ import annotations

import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, label, map_coordinates

from engine import atlas, terrain
from engine import hinterland as hl
from engine.schema import load_yaml


class Land:
    def __init__(self, city):
        self.out, self.drafts = atlas.paths(city)
        self.data = self.out / "data"
        self.sheet = json.loads((self.data / "land.json").read_text(encoding="utf-8"))
        w, g = self.sheet["window"], self.sheet["ground"]
        self.west, self.north, self.step = w["west"], w["north"], w["step_m"]
        code = np.asarray(Image.open(self.data / g["file"])).astype(float)
        self.z = g["low"] + code / 65535 * (g["high"] - g["low"])
        self.wet = np.asarray(Image.open(self.data / "slope_class.png")) == 255
        dy, dx = np.gradient(self.z, self.step)
        self.slope = 100 * np.hypot(dx, dy)
        rock = np.asarray(Image.open(self.data / "rock.png")) > 0
        i, j = np.indices(self.z.shape) * self.step
        gap = self.sheet["rock"]["step_m"]
        self.rock = rock[np.minimum((i / gap).astype(int), rock.shape[0] - 1), np.minimum((j / gap).astype(int), rock.shape[1] - 1)]
        folder = self.out.parent
        far = json.loads((folder / "landscape/report.json").read_text(encoding="utf-8"))["far"]
        raw = np.asarray(Image.open(folder / "landscape/far_height.png")).astype(float)
        self.far = far["centre_z_m"] + (raw - 32768) / 128 * far["scale_z"] / 100
        self.far_at = far["west_m"], -far["north_m"], far["quad_m"]

    def cell(self, x, y):
        return (self.north - np.asarray(y)) / self.step, (np.asarray(x) - self.west) / self.step

    def near(self, x, y):
        i, j = self.cell(x, y)
        return int(np.clip(round(float(i)), 0, len(self.z) - 1)), int(np.clip(round(float(j)), 0, self.z.shape[1] - 1))

    def height(self, x, y):
        """Ground height, from the detailed survey where it reaches and the wider terrain beyond."""
        if not np.ndim(x):
            return float(self.height(np.array([x], float), np.array([y], float))[0])
        i, j = self.cell(x, y)
        n, m = self.z.shape
        fine = (i >= 0) & (i <= n - 1) & (j >= 0) & (j <= m - 1)
        west, north, (qx, qy) = self.far_at
        wide = map_coordinates(self.far, [(north - y) / qy, (x - west) / qx], order=1, mode="constant", cval=-1e4)
        return np.where(fine, map_coordinates(self.z, [i, j], order=1, mode="nearest"), wide)


def sun(lat, dec, hour):
    """Sun height and compass bearing in degrees, for solar hours from noon."""
    p, d, h = np.radians(lat), np.radians(dec), np.radians(15 * np.asarray(hour, float))
    up = np.arcsin(np.sin(p) * np.sin(d) + np.cos(p) * np.cos(d) * np.cos(h))
    round_ = np.arctan2(np.sin(h), np.cos(h) * np.sin(p) - np.tan(d) * np.cos(p))
    return np.degrees(up), np.degrees(round_) + 180


def horizon(height, x, y, bearing, reach=3200, eye=1.5):
    """Angle of the skyline from each point in one direction, in degrees."""
    dist = np.unique(np.r_[np.arange(4, 60, 4), np.geomspace(60, reach, 110)])
    base = height(x, y) + eye
    dx, dy = np.sin(np.radians(bearing)), np.cos(np.radians(bearing))
    top = np.full(np.shape(x), -90.0)
    for d in dist:
        top = np.maximum(top, np.degrees(np.arctan2(height(x + d * dx, y + d * dy) - base, d)))
    return top


def sun_hours(height, x, y, lat, dec, minutes=10):
    """Hours of direct sun in a cloudless day, and the hours a flat open plain would get."""
    hour = np.arange(-12, 12, minutes / 60) + minutes / 120
    up, way = sun(lat, dec, hour)
    lit = up > 0
    skies = {b: horizon(height, x, y, b) for b in np.unique((way[lit] / 5).round() * 5)}
    total = sum((skies[round(b / 5) * 5] < u).astype(float) for u, b in zip(up[lit], way[lit])) * minutes / 60
    return total, float(lit.sum() * minutes / 60)


def shade_season(height, x, y, lat, minutes=10):
    """Days a year without any direct sun at each point, and the longest run of them."""
    skies = {b: horizon(height, x, y, b) for b in range(0, 360, 5)}
    hour = np.arange(-12, 12, minutes / 60) + minutes / 120
    dark = []
    for day in range(365):
        up, way = sun(lat, -23.44 * np.cos(2 * np.pi * (day + 10) / 365), hour)
        lit = np.zeros(np.shape(x), bool)
        for u, b in zip(up[up > 0], way[up > 0]):
            lit |= skies[int(round(b / 5) * 5) % 360] < u
        dark.append(~lit)
    dark = np.array(dark)
    twice, run, best = np.concatenate([dark, dark]), np.zeros(np.shape(x), int), np.zeros(np.shape(x), int)
    for row in twice:
        run = np.where(row, run + 1, 0)
        best = np.maximum(best, run)
    return dark.sum(0), np.minimum(best, 365)


def flooded(z, wet, level, start):
    """Depth of water joined to the river once it stands at one level."""
    low = z < level
    ids, _ = label(low | wet)
    joined = np.isin(ids, np.unique(ids[start & (low | wet)])) & (ids > 0) & low
    return np.where(joined, level - z, 0.0)


def beside(z, wet, start, level=0.0):
    """Ground whose nearest water is the pool holding the start, leaving out rock that drops away below it.

    Without this a rise in one pool would seem to fill the canyon under its waterfall.
    """
    ids, _ = label(wet)
    near = distance_transform_edt(~wet, return_distances=False, return_indices=True)
    below = [k for k in np.unique(ids[wet]) if z[ids == k].max() < level - 1.5]
    pool = np.isin(ids[tuple(near)], np.unique(ids[start & wet])) | ~np.isin(ids[tuple(near)], below)
    return pool & (wet | (z > level - 1.5))


def way_out(open_, x, y, centre, ring):
    """Compass bearings at which open ground joined to the centre crosses a ring around it."""
    r = np.hypot(x - centre[0], y - centre[1])
    ids, _ = label(open_ & (r <= ring + 6))
    home = np.bincount(ids[(r < 40) & (ids > 0)])
    if not home.size:
        return []
    edge = (ids == home.argmax()) & (np.abs(r - ring) < 4)
    way = (np.degrees(np.arctan2(x[edge] - centre[0], y[edge] - centre[1])) + 360) % 360
    return sorted({int(b // 10 * 10) for b in way})


def seen(height, eye, target, samples=220):
    f = np.linspace(0.01, 0.985, samples)
    line = eye[:, None] + (target - eye)[:, None] * f
    return bool((height(line[0], line[1]) <= line[2]).all())


def spots(land):
    for r in land.sheet["landmarks"]:
        yield r["name"], np.array(r["at_m"], float), np.array(r.get("footprint_m") or [r["at_m"]], float)


def winter(land, cfg):
    k = cfg["grid_px"]
    n = np.arange(0, len(land.z), k)
    x, y = np.meshgrid(land.west + n * land.step, land.north - n * land.step)
    found, maps = {}, []
    names = list(spots(land))
    px, py = np.array([p for _, p, _ in names]).T
    for lat in cfg["latitudes"]:
        each = {}
        for day, dec in (("midwinter", -23.44), ("equinox", 0.0)):
            hours, plain = sun_hours(land.height, px, py, lat, dec)
            each[day] = dict(open_plain_h=round(plain, 1), at={m[0]: round(float(h), 1) for m, h in zip(names, hours)})
        days, _ = shade_season(land.height, px, py, lat)
        each["days_a_year_without_sun"] = {m[0]: int(d) for m, d in zip(names, days)}
        grid, _ = sun_hours(land.height, x, y, lat, -23.44, 20)
        gentle = (land.slope < 15)[::k, ::k] & ~land.wet[::k, ::k] & (np.hypot(x - 728, y + 1500) < 200)
        each["village_bench_h"] = dict(zip(("low", "middle", "high"), np.percentile(grid[gentle], [10, 50, 90]).round(1).tolist()))
        each["noon_sun_deg"] = round(float(sun(lat, -23.44, 0)[0]), 1)
        found[f"{lat} north"] = each
        maps.append(grid)
    Image.fromarray((np.clip(maps[0], 0, 10) * 25).astype(np.uint8)).save(land.data / "sun_hours.png")
    return found


def floods(land, cfg, spec, peak):
    near = np.zeros_like(land.wet)
    a, b = land.near(560, -1240), land.near(900, -1640)
    near[a[0] : b[0], a[1] : b[1]] = True
    start = land.wet & near & (land.z < 0)
    pool = beside(land.z, land.wet, start)
    ground = np.where(pool, land.z, np.inf)
    rows, deep = {}, np.zeros_like(land.z)
    margin = {}
    for name, _, foot in spots(land):
        margin[name] = round(min(float(land.z[land.near(*p)]) for p in foot), 1)
    for level in cfg["levels_m"]:
        wet = flooded(ground, land.wet & pool, level, start)
        rows[f"+{level} m"] = dict(
            new_ground_ha=round(float(((wet > 0) & ~land.wet).sum() * land.step**2 / 1e4), 2),
            near_village_ha=round(float(((wet > 0) & ~land.wet & near).sum() * land.step**2 / 1e4), 2),
            touches=[n for n, _, foot in spots(land) if max(wet[land.near(*p)] for p in foot) > 0 and n != "Stone bridge"],
        )
        deep = np.where((deep == 0) & (wet > 0) & ~land.wet, level, deep)
    Image.fromarray((deep * 50).astype(np.uint8)).save(land.data / "flood_m.png")
    result = json.loads((land.out.parent / "hinterland.json").read_text(encoding="utf-8"))
    sill = spec["hinterland"]["village_sill_width_m"]
    through = result["trials"]["wetter, Maine"]["highest_day_m3s"]
    burst = peak * result["needed_basin_km2"]
    normal = result["normal_sill_depth_m"]  # Rises count from the game's level, which is the average flow
    rise = {f"{s:.0%} below the lake": round(float(hl.crest_depth(through + s * burst, sill)) - normal, 2) for s in cfg["below_lake_share"]}
    return dict(lowest_ground_under_m=margin, at_level=rows, short_peak_m3s_per_km2=round(peak, 2), short_peak_rise_m=rise,
                note="A short storm peak on top of the highest day through the lake. Ice and log jams are not included.")


def rockfall(land, cfg):
    ids, _ = label(~land.wet)
    village = ids[land.near(728, -1500)]
    k = 3
    cut = np.s_[::k, ::k]
    n = np.arange(0, len(land.z), k)
    x, y = np.meshgrid(land.west + n * land.step, land.north - n * land.step)
    cliff = ((land.slope > cfg["cliff_pct"]) & (ids == village))[cut]
    sx, sy, sz = x[cliff], y[cliff], land.z[cut][cliff]

    def steepest(px, py, pz):
        d = np.hypot(sx - px, sy - py)
        ok = (d < cfg["search_m"]) & (d > 4) & (sz > pz + 5)
        return float(np.degrees(np.arctan2(sz[ok] - pz, d[ok])).max()) if ok.any() else 0.0

    here = {name: round(steepest(*p, land.z[land.near(*p)]), 1) for name, p, _ in spots(land) if ids[land.near(*p)] == village}
    bench = ((land.slope < 15) & (ids == village))[cut] & (np.hypot(x - 728, y + 1500) < 200)
    angle = np.array([steepest(a, b, c) for a, b, c in zip(x[bench], y[bench], land.z[cut][bench])])
    ha = (k * land.step) ** 2 / 1e4
    return dict(bench_ha=round(float(bench.sum() * ha), 1), within_reach_ha={str(t): round(float((angle >= t).sum() * ha), 1) for t in cfg["reach_deg"]}, angle_to_cliff_deg=here)


def closed(land, cfg):
    n, m = land.z.shape
    y, x = np.meshgrid(land.north - np.arange(n) * land.step, land.west + np.arange(m) * land.step, indexing="ij")
    got = {}
    for who, steep in cfg["steepest_pct"].items():
        ground = (land.slope <= steep) & ~land.wet
        got[who] = {
            "bare ground": way_out(ground, x, y, cfg["centre_m"], cfg["ring_m"]),
            "round the rocks": way_out(ground & ~land.rock, x, y, cfg["centre_m"], cfg["ring_m"]),
        }
    return dict(ring_m=cfg["ring_m"], open_bearings_deg=got, note="0 is north and 90 is east, in 10 degree steps. The bridge is not counted.")


def views(land, cfg):
    study = json.loads((land.data / "rough_study.json").read_text(encoding="utf-8"))["roads_xyz_m"]
    p = np.array(study[cfg["route"]], float)[:, :2]
    top = {r["id"]: np.array(r["at_m"]) for r in land.sheet["landmarks"]}
    if np.hypot(*(p[0] - top["0004D7DC"])) < np.hypot(*(p[-1] - top["0004D7DC"])):
        p = p[::-1]
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    walk = np.arange(0, along[-1], 5)
    q = np.stack([np.interp(walk, along, p[:, k]) for k in (0, 1)], 1)
    goal = {}
    for name, t in cfg["targets"].items():
        a = top[t["at"]]
        goal[name] = np.array([*a, t["level"] if "level" in t else float(land.height(*a)) + t["up"]])
    for name, spot in falls(land).items():
        goal[name] = spot
    first = {}
    for name, g in goal.items():
        hit = [bool(seen(land.height, np.array([*e, float(land.height(*e)) + cfg["eye_m"]]), g)) for e in q]
        runs = np.flatnonzero(hit)
        k = int(runs[0]) if runs.size else None
        first[name] = dict(at_m=g.round(1).tolist(), seen_share=round(float(np.mean(hit)), 2),
                           first=None if k is None else dict(walked_m=int(walk[k]), route_left_m=int(along[-1] - walk[k]), from_m=q[k].round(0).tolist(), distance_m=int(np.hypot(*(q[k] - g[:2])))))
    return dict(route_m=int(along[-1]), start_m=p[0].round(0).tolist(), end_m=p[-1].round(0).tolist(), targets=first,
                note="Earliest possible sight over bare ground. Trees, rocks and houses will hide more.")


def falls(land):
    """Middle of each fall's lip: the lowest still water of the pool above, nearest the pool below."""
    out, plane = {}, json.loads((land.data / "land.json").read_text(encoding="utf-8"))["water"]
    x0, z0 = land.west, land.north
    s = terrain.build(land.sheet["city"])[0]
    level, wet = s.plot["plane"], s.plot["wet"]
    for f in plane["falls"]:
        mid = (level < f["high_m"] - 0.5) & (level > f["low_m"] + 0.5) & wet
        if not mid.any():
            high = wet & (np.abs(level - f["high_m"]) < 0.5)
            low = wet & (np.abs(level - f["low_m"]) < 0.5)
            gap = np.where(high, distance_transform_edt(~low), np.inf)
            mid = gap <= gap.min() + 8
        i, j = (float(np.median(v)) for v in np.nonzero(mid))
        out[f"{f['name'].capitalize()} fall lip"] = np.array([x0 + j * land.step, z0 - i * land.step, f["high_m"] + 0.2])
    return out


def run(city, only=()):
    land = Land(city)
    cfg = load_yaml(land.drafts / "landfacts.yaml")
    spec = load_yaml(land.drafts.parent / "city.yaml")
    gauge = spec["seasonal"]["gauge"]
    rows = [r.split("\t") for r in (land.out.parent / "research/swift_peaks.rdb").read_text(encoding="utf-8").splitlines() if r.startswith("USGS")]
    peak = max(float(r[4]) for r in rows if r[4]) * hl.FOOT**3 / (gauge["area_sq_mi"] * hl.SQ_MILE)
    jobs = dict(winter_sun=lambda: winter(land, cfg["sun"]), flood=lambda: floods(land, cfg["flood"], spec, peak), rockfall=lambda: rockfall(land, cfg["rockfall"]),
                closed_sides=lambda: closed(land, cfg["closed"]), views=lambda: views(land, cfg["views"]))
    facts = {k: job() for k, job in jobs.items() if not only or k in only}
    if not only:
        (land.data / "facts.json").write_text(json.dumps(facts, indent=1), encoding="utf-8")
    return facts


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1], sys.argv[2:]), indent=1))

"""Riverwood's visible water surface, for Unreal.

Pools stand at the game's own water levels. Falls sit where the game places its
waterfall effects and follow the finished ground. Speeds carry the river flow
from `engine.hinterland` through the wet channel. Foam and ripples are for the
camera, and none of this is a flood model.
"""

from __future__ import annotations

import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, label
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

from engine import fieldwork as fw
from engine import hydrology as hy
from engine import seasonal, terrain
from engine.adapters import skyrim as sk
from engine.schema import load_yaml


def pour(ground, high, low, lip, step, speed, film):
    """Surface along axis 0, downstream, for water leaving a pool at row `lip`.

    `lip` holds one row per column. The water falls free, then runs down the rock
    as a thin sheet that follows the steepest way to the lower pool. Cells it
    never reaches are -inf, unless they lie under the lower pool.
    """
    rows = np.arange(ground.shape[0])[:, None]
    u = np.maximum(rows - lip, 0) * step
    wet_lip = ground[lip, np.arange(ground.shape[1])] < high
    pool = (rows <= lip) & (ground < high)
    air = high - 4.905 * (u / speed) ** 2
    free = (rows > lip) & wet_lip & (air > ground)
    free &= np.cumprod(free | (rows <= lip), axis=0).astype(bool)
    # Every cell where the falling water lands sends its share downhill.
    filled = fw.spill_surface(ground, ground < low)
    start = np.where(free | (pool & (rows == lip)), 1.0, 0.0).ravel()
    rng, tries = np.random.default_rng(5), 12
    share = np.zeros(ground.shape)
    for _ in range(tries):
        to, _ = terrain.receivers(filled, step, rng)
        share += terrain.drainage(to, start).reshape(ground.shape) / tries
    # A bigger share of the flow makes a wider sheet.
    run = np.clip((gaussian_filter(share, 2.2) - 0.25) * 3, 0, 1)
    sheet = np.where(run > 0, filled + film * run, -np.inf)
    top = np.where(pool, high, np.where(rows > lip, np.minimum(np.maximum(np.where(free, air, -np.inf), sheet), high), -np.inf))
    return np.maximum(top, low)


def ribbon(points, shape, origin, step, half, depth, ground):
    """Shallow stream hugging the ground along a line. Dry cells are -inf."""
    y, x = np.indices(shape)
    p = np.stack([origin[0] + x * step, origin[1] + y * step], axis=-1)
    away = np.full(shape, np.inf)
    for a, b in zip(points[:-1], points[1:]):
        a, d = np.array(a, float), np.subtract(b, a)
        t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
        away = np.minimum(away, np.linalg.norm(p - a - t[..., None] * d, axis=-1))
    return np.where(away < half, ground + depth * (1 - (away / half) ** 2), -np.inf)


def flow(depth, wet, source, sink):
    """Steady flow through the wet cells: unit supply at `source`, out at `sink`."""
    ids = -np.ones(wet.shape, int)
    ids[wet] = np.arange(wet.sum())
    k = np.where(wet, np.maximum(depth, 0.2), 0) ** (5 / 3)
    rows, cols, vals = [], [], []
    for a, b in ((np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, :-1], np.s_[:, 1:])):
        both = wet[a] & wet[b]
        i, j = ids[a][both], ids[b][both]
        w = 2 * k[a][both] * k[b][both] / (k[a][both] + k[b][both])
        rows += [i, j]
        cols += [j, i]
        vals += [w, w]
    n = int(wet.sum())
    link = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
    fixed = (source | sink)[wet]
    head = source[wet].astype(float)
    free = ~fixed
    lap = (diags(np.asarray(link.sum(axis=1)).ravel()) - link).tocsr()
    head[free] = spsolve(lap[free][:, free], -lap[free][:, fixed] @ head[fixed])
    field = np.zeros(wet.shape)
    field[wet] = head
    out = np.zeros((2, *wet.shape))
    for axis in (0, 1):
        f = np.moveaxis(field, axis, 0)
        c = np.moveaxis(np.where(wet, k, 0), axis, 0)
        w = np.moveaxis(wet, axis, 0)
        q = np.where(w[1:] & w[:-1], (f[:-1] - f[1:]) * 2 * c[1:] * c[:-1] / np.maximum(c[1:] + c[:-1], 1e-9), 0)
        mid = np.zeros_like(f)
        mid[:-1] += q / 2
        mid[1:] += q / 2
        out[axis] = np.moveaxis(mid, 0, axis)
    return out[::-1] / np.maximum(depth, 0.2), field


def quads(use):
    """Triangles over grid cells whose four corners are used, facing up in Unreal."""
    a = np.arange(use.size).reshape(use.shape)
    ok = use[:-1, :-1] & use[1:, :-1] & use[:-1, 1:] & use[1:, 1:]
    p, q, r, t = a[:-1, :-1][ok], a[:-1, 1:][ok], a[1:, 1:][ok], a[1:, :-1][ok]
    return np.concatenate([np.stack([p, r, q], 1), np.stack([p, t, r], 1)])


def build(city):
    folder = sk.ROOT / "pipeline" / "cities" / city
    spec = load_yaml(sk.ROOT / "cities" / city / "city.yaml")
    land, cfg = spec["terrain"]["landscape"], spec["water_surface"]
    s = hy.Survey(spec, folder / "base")
    plan = json.loads((folder / "landscape/report.json").read_text(encoding="utf-8"))["main"]
    code = np.asarray(Image.open(folder / "landscape/height.png")).astype(float)
    ground = (code - 32768) * land["scale_z"] / 12800 + land["centre_z_m"]
    n = len(ground)
    step = plan["size_m"] / (n - 1)
    west, north = plan["west_m"], plan["north_m"]
    x, y = west + np.arange(n) * step, north + np.arange(n) * step

    # One flat level per game cell.
    tile = sk.CELL * s.factor
    level = np.full((n, n), -np.inf)
    a, b = np.floor(x / tile + 1e-9).astype(int), np.floor(-y / tile - 1e-9).astype(int)
    for (i, j), cell in s.cells.items():
        raw = cell["xclw_raw_gu"]
        if raw is not None and s.meta["z_min_game_units"] <= raw <= s.meta["z_max_game_units"]:
            level[np.ix_(b == j, a == i)] = (raw - s.datum) * s.factor
    top = level.copy()
    steep = np.zeros((n, n), bool)
    falls = []
    for f in cfg["falls"]:
        # Work in rows running downstream.
        turn = f["toward"] in ("east", "west")
        flip = f["toward"] in ("north", "west")
        along, across = (x, y) if turn else (y, x)
        lo, hi = sorted((f["lip_m"] - cfg["lead_m"] * (-1 if flip else 1), f["lip_m"] + cfg["reach_m"] * (-1 if flip else 1)))
        i = np.flatnonzero((along >= lo) & (along <= hi))
        j = np.flatnonzero((across >= f["span_m"][0]) & (across <= f["span_m"][1]))
        i = i[::-1] if flip else i
        pick = np.ix_(j, i) if turn else np.ix_(i, j)
        g = ground[pick].T if turn else ground[pick]
        z = level[pick].T if turn else level[pick]
        high, low = float(np.median(z[0])), float(np.median(z[-1]))
        if not high > low > -1e3:
            raise ValueError(f"{f['name']} fall does not step down between two pools")
        lip = int(np.argmin(abs(along[i] - f["lip_m"])))
        # Real rock lips are ragged. Step the crest back by up to `ragged_m`.
        back = terrain.noise(max(g.shape[1], 64), 6, cfg["seed"] + len(falls), 3)[0][: g.shape[1]]
        back = (back - back.min()) / np.ptp(back) * cfg["ragged_m"] / step
        crest = np.maximum(lip - back.round().astype(int), 1)
        t = pour(g, high, low, crest, step, cfg["fall_speed_m_s"], cfg["film_m"])
        band = (t < high - 0.05) & (t > low + 0.05) & (g < t)
        top[pick] = t.T if turn else t
        steep[pick] |= band.T if turn else band
        width = float((g[lip] < high).sum() * step)
        falls.append(dict(name=f["name"], high_m=high, low_m=low, drop_m=high - low, lip_width_m=width, box=[int(v) for v in (min(np.r_[j if turn else i]), max(np.r_[j if turn else i]), min(np.r_[i if turn else j]), max(np.r_[i if turn else j]))]))
    side = cfg["side_stream"]
    brook = ribbon(side["line_m"], (n, n), (west, north), step, side["half_width_m"], side["depth_m"], ground)
    brook[brook <= level] = -np.inf
    river = top > ground
    ids, _ = label(river)
    at = lambda p: (round((p[1] - north) / step), round((p[0] - west) / step))
    home = ids[at(cfg["pool_m"])]
    if home == 0:
        raise ValueError("The village pool is dry")
    river = ids == home
    creek = np.isfinite(brook) & (brook > ground) & ~river
    surface = np.where(creek, brook, top)
    wet = river | creek
    s.plot.update(ground=ground, surface=surface, wet=wet, river=river, creek=creek, steep=steep, level=level)
    return s, cfg, dict(x=x, y=y, step=step, n=n, folder=folder, falls=falls, at=at, tile=tile)


def dress(s, cfg, g):
    """Flow vector and foam for each cell, on every second point."""
    p = {k: s.plot[k][::2, ::2] for k in ("ground", "surface", "wet", "river", "creek", "steep")}
    step = 2 * g["step"]
    depth = np.where(p["wet"], p["surface"] - p["ground"], 0)
    ids, _ = label(p["river"])
    i, j = (round(v / 2) for v in g["at"](cfg["pool_m"]))
    river = ids == ids[i, j]
    source, sink = np.zeros_like(river), np.zeros_like(river)
    source[:, 0], sink[0] = river[:, 0], river[0]
    if not (source.any() and sink.any()):
        raise ValueError("The river does not cross the terrain")
    v, head = flow(depth, river, source, sink)
    speed = np.hypot(*v)
    unit = v / np.maximum(speed, 1e-12)
    # Scale the unit flow to the calculated river flow.
    gate = np.where(river, np.abs(v[0]) * depth, 0)[:, 2].sum() * step
    speed *= cfg["flow_m3s"] / gate
    s.plot["pool_speed"] = [float(q) for q in np.percentile(speed[river & ~p["steep"]], [10, 50, 90])]
    # Falls and the side stream run straight down the surface.
    z = np.where(p["wet"], p["surface"], p["ground"])
    dz = np.stack(np.gradient(gaussian_filter(z, 1.0), step)[::-1])
    grade = np.hypot(*dz)
    down = p["steep"] | p["creek"]
    unit = np.where(down, -dz / np.maximum(grade, 1e-6), unit)
    speed = np.where(down, 2 + 4 * np.clip(grade, 0, 1), np.clip(speed, 0.05, 2.5))
    for k in (0, 1):
        soft = gaussian_filter(unit[k] * p["wet"], 1.5) / np.maximum(gaussian_filter(p["wet"].astype(float), 1.5), 1e-6)
        unit[k] = soft
    foam = np.where(p["steep"], 1.0, 0)
    foam = np.maximum(foam, np.exp(-distance_transform_edt(~(p["steep"] & river)) * step / cfg["foam_reach_m"]) * 0.9)
    foam = np.where(p["creek"], np.clip(0.25 + grade, 0, 1), foam)
    yy, xx = np.meshgrid(g["y"][::2], g["x"][::2], indexing="ij")
    rough = [r for r in s.refs.values() if r["name"].lower().startswith("fxrapids") and not r["disabled"]]
    for r in rough:
        q = np.array(r["game_xyz"][:2]) * s.factor
        foam = np.maximum(foam, 0.55 * r["scale"] * np.exp(-(((xx - q[0]) ** 2 + (yy + q[1]) ** 2) / cfg["rapid_radius_m"] ** 2)))
    s.plot.update(unit=unit, speed=speed, foam=np.clip(gaussian_filter(foam, 0.8), 0, 1), head=head, coarse_wet=p["wet"], rapids=len(rough))
    return depth


def meshes(s, g):
    """Coarse sheet for pools, fine patches for falls and the side stream."""
    p = s.plot
    n, wet = g["n"], p["wet"]
    # Carry the nearest wet level under the banks so no edge shows.
    near = distance_transform_edt(~wet, return_distances=False, return_indices=True)
    z = np.where(wet, p["surface"], np.minimum(p["surface"][tuple(near)], p["ground"] - 0.15))
    use = binary_dilation(wet, iterations=4)
    fine = np.zeros((n, n), bool)
    for f in g["falls"]:
        a, b, c, d = f["box"]
        fine[a - a % 2 : b + b % 2 + 1, c - c % 2 : d + d % 2 + 1] = True
    i, j = np.nonzero(p["creek"])
    fine[i.min() // 2 * 2 - 4 : i.max() // 2 * 2 + 6, j.min() // 2 * 2 - 4 : j.max() // 2 * 2 + 6] = True
    big = lambda a: np.repeat(np.repeat(a, 2, 0), 2, 1)[:n, :n]
    # A coarse quad belongs to the fine patch only if all of it does.
    half = fine[::2, ::2]
    inner = np.zeros_like(half)
    inner[:-1, :-1] = half[:-1, :-1] & half[1:, :-1] & half[:-1, 1:] & half[1:, 1:]
    out = {}
    from scipy.ndimage import map_coordinates

    for name, k in (("pools", 2), ("falls", 1)):
        zz, u = z[::k, ::k], use[::k, ::k]
        tri = quads(u)
        corner = tri.min(axis=1)
        r, c = np.divmod(corner, zz.shape[1])
        mine = inner if k == 2 else big(inner)
        keep = ~mine[r, c] if k == 2 else mine[r, c]
        tri = tri[keep]
        ids, tri = np.unique(tri, return_inverse=True)
        tri = tri.reshape(-1, 3)
        r, c = np.divmod(ids, zz.shape[1])
        q = [r * k / 2, c * k / 2]
        get = lambda a: map_coordinates(a, q, order=1, mode="nearest")
        xyz = np.stack([g["x"][c * k], g["y"][r * k], zz[r, c]], 1)
        depth = np.clip(get(np.where(s.plot["coarse_wet"], (p["surface"] - p["ground"])[::2, ::2], 0)), 0, 5) / 5
        out[name] = dict(xyz=xyz, tri=tri, flow=np.stack([get(p["unit"][0]), get(p["unit"][1])], 1), colour=np.stack([get(p["foam"]), np.clip(get(p["speed"]) / 6, 0, 1), depth], 1))
    return out


def distant(s, cfg, g):
    """Game water on the wider backdrop: the lake upstream and the river below."""
    seasonal.regional_grid(s, sk.DEFAULT_ESM, woodland=s.spec["woodland"]["region"])
    z, corner = s.plot["region"][:2]
    raw, tile = sk.STEP * s.factor, g["tile"]
    origin = np.array(corner) * s.factor
    x, y = origin[0] + np.arange(z.shape[1]) * raw, -origin[1] + np.arange(z.shape[0]) * raw
    level = np.full(z.shape, -np.inf)
    a, b = np.floor(x / tile + 1e-6).astype(int), np.floor(-y / tile - 1e-6).astype(int)
    for cell in s.plot["regional_context"][1]:
        v = cell["xclw_raw_gu"]
        if v is not None and abs(v) < 1e5:
            level[np.ix_(b == cell["cell"][1], a == cell["cell"][0])] = (v - s.datum) * s.factor
    wet = level > z
    # The main surface covers its own square. Overlap by one cell.
    near = (x[None] > g["x"][0] + raw) & (x[None] < g["x"][-1] - raw) & (y[:, None] > g["y"][0] + raw) & (y[:, None] < g["y"][-1] - raw)
    ids, count = label(wet)
    size = np.bincount(ids.ravel(), minlength=count + 1) * raw**2
    wet &= (size >= cfg["smallest_lake_m2"])[ids] & (ids > 0)
    nearest = distance_transform_edt(~wet, return_distances=False, return_indices=True)
    top = np.where(wet, level, np.minimum(level[tuple(nearest)], z - 0.3))
    use = binary_dilation(wet, iterations=2)
    tri = quads(use)
    tri = tri[~near.ravel()[tri].any(axis=1)]
    ids, tri = np.unique(tri, return_inverse=True)
    r, c = np.divmod(ids, z.shape[1])
    n = len(ids)
    s.plot["distant_m2"] = float((wet & ~near).sum() * raw**2)
    return dict(xyz=np.stack([x[c], y[r], top[r, c]], 1), tri=tri.reshape(-1, 3), flow=np.tile([0.7, -0.7], (n, 1)), colour=np.tile([0, 0.06, 1.0], (n, 1)))


def check(s, cfg, g):
    """Compare the finished water with the game's levels and the earlier study."""
    p = s.plot
    pools = {}
    for name, point in cfg["levels_at_m"].items():
        i, j = g["at"](point)
        want = float((s.water(np.array([point[0], -point[1]]) / s.factor) - s.datum) * s.factor)
        pools[name] = dict(game_m=want, built_m=float(p["surface"][i, j]) if p["wet"][i, j] else None, depth_m=float(p["surface"][i, j] - p["ground"][i, j]))
    dry = []
    for r in s.spec["terrain"]["required_refs"]:
        q = s.point(r["id"]) * s.factor
        i, j = g["at"]([q[0], -q[1]])
        if p["wet"][i, j]:
            dry.append(r["label"])
    marks = []
    for r in s.refs.values():
        if r["name"].startswith("FXWaterfallBody") and not r["disabled"]:
            q = np.array(r["game_xyz"]) * s.factor
            i, j = g["at"]([q[0], -q[1]])
            if 0 <= i < g["n"] and 0 <= j < g["n"]:
                box = np.s_[max(i - 12, 0) : i + 13, max(j - 12, 0) : j + 13]
                marks.append(dict(id=r["form_id"], x=float(q[0]), y=float(-q[1]), on_fall=bool(p["steep"][box].any())))
    drop = p["head"][p["coarse_wet"]]
    return dict(
        pools=pools,
        pool_error_m=max(abs((q["built_m"] if q["built_m"] is not None else 1e3) - q["game_m"]) for q in pools.values()),
        landmarks_in_water=dry,
        falls=[{k: v for k, v in f.items() if k != "box"} for f in g["falls"]],
        waterfall_markers=marks,
        river_area_m2=float(p["river"].sum() * g["step"] ** 2),
        side_stream_m2=float(p["creek"].sum() * g["step"] ** 2),
        ground_below_pool_not_river_m2=float(((p["level"] > p["ground"]) & ~p["wet"] & ~p["steep"]).sum() * g["step"] ** 2),
        head_range=[float(drop.min()), float(drop.max())],
        rapids_markers=p["rapids"],
        flow_m3s=cfg["flow_m3s"],
        pool_speed_p10_p50_p90_m_s=p["pool_speed"],
    )


def write(folder, name, m):
    parts = dict(xyz=(m["xyz"] * 100, "<f4"), tri=(m["tri"], "<i4"), flow=(m["flow"], "<f4"), colour=(m["colour"], "<f4"))
    for key, (a, kind) in parts.items():
        np.asarray(a).astype(kind).tofile(folder / f"{name}_{key}.bin")
    return dict(vertices=len(m["xyz"]), triangles=len(m["tri"]))


def draw(s, g, out):
    from matplotlib.colors import LightSource
    from matplotlib.figure import Figure

    p = s.plot
    ground = p["ground"][::2, ::2]
    shade = LightSource(310, 40).hillshade(ground, dx=2 * g["step"], dy=2 * g["step"])
    rgb = np.repeat((0.35 + 0.6 * shade)[..., None], 3, 2) * [0.95, 0.93, 0.85]
    wet = p["coarse_wet"]
    foam = p["foam"][..., None]
    rgb[wet] = (np.array([0.16, 0.42, 0.52]) * (1 - foam) + foam * 0.97)[wet]
    fig = Figure(figsize=(11, 11), dpi=120, facecolor="#fbfaf4")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.92])
    box = [g["x"][0], g["x"][-1], g["y"][-1], g["y"][0]]
    ax.imshow(np.clip(rgb, 0, 1), extent=box)
    k = 14
    xx, yy = np.meshgrid(g["x"][::2][::k], g["y"][::2][::k])
    w = wet[::k, ::k] & (p["foam"][::k, ::k] < 0.6)
    ax.quiver(xx[w], yy[w], p["unit"][0][::k, ::k][w], -p["unit"][1][::k, ::k][w], color="white", scale=60, width=0.0016)
    ax.set_title("Riverwood's water: pools at game levels, falls at game markers", loc="left", color="#173936", weight="bold")
    ax.set_axis_off()
    fig.savefig(out / "review.png")


def run(city):
    s, cfg, g = build(city)
    dress(s, cfg, g)
    report = check(s, cfg, g)
    out = g["folder"] / "water"
    out.mkdir(exist_ok=True)
    sheets = {**meshes(s, g), "distant": distant(s, cfg, g)}
    report["distant_m2"] = s.plot["distant_m2"]
    report["meshes"] = {name: write(out, name, m) for name, m in sheets.items()}
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    draw(s, g, out)
    return s, report, g


if __name__ == "__main__":
    _, result, _ = run(sys.argv[1])
    print(json.dumps(result, indent=1))

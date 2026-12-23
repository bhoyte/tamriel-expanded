"""Turn the surveyed heights into an Unreal landscape with visual erosion.

The survey is one height every 4.2 m. This adds gullies and small relief between
those points for the camera. Water, banks, buildings and the pack trail keep the
surveyed ground. The village's cart roads are then cut and filled to a slope that
loaded carts can climb. The added detail is not measured terrain.
"""

from __future__ import annotations

import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from engine import fieldwork as fw
from engine import hydrology as hy
from engine import roads as rd
from engine import seasonal
from engine.adapters import skyrim as sk
from engine.schema import load_yaml


def upsample(z, n):
    t = np.linspace(0, z.shape[0] - 1, n)
    u = np.linspace(0, z.shape[1] - 1, n)
    return map_coordinates(z, np.stack(np.meshgrid(t, u, indexing="ij")), order=3, mode="nearest")


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def noise(n, cells, seed, octaves=5):
    """Smooth fractal noise with unit deviation."""
    rng = np.random.default_rng(seed)
    total = np.zeros((n, n))
    for k in range(octaves):
        m = min(n, cells * 2**k)
        total += upsample(rng.standard_normal((m, m)), n) * 0.5**k
    return (total - total.mean()) / total.std()


def receivers(z, step, rng=None):
    """Steepest lower neighbour of each cell. A cell with none points to itself.

    A random generator varies the choice between lower neighbours, so channels on
    even slopes do not all follow the grid.
    """
    n, m = z.shape
    pad = np.pad(z, 1, constant_values=np.inf)
    ids = np.pad(np.arange(z.size).reshape(z.shape), 1, constant_values=-1)
    slope, best = np.zeros(z.shape), np.zeros(z.shape)
    to = np.arange(z.size).reshape(z.shape).copy()
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if not (di or dj):
                continue
            near = np.s_[1 + di : 1 + di + n, 1 + dj : 1 + dj + m]
            fall = (z - pad[near]) / (step * np.hypot(di, dj))
            pull = fall if rng is None else fall * rng.uniform(0.6, 1.4, z.shape)
            better = pull > best
            best[better] = pull[better]
            slope[better] = fall[better]
            to[better] = ids[near][better]
    return to.ravel(), slope


def drainage(to, area):
    """Upstream total of `area` (one value or one per cell) at every cell. Receivers must form trees."""
    size = to.size
    total = np.broadcast_to(np.asarray(area, float), size).copy()
    jump = np.where(to == np.arange(size), size, to)
    for _ in range(64):
        live = jump < size
        if not live.any():
            return total
        total = total + np.bincount(jump[live], total[live], size)
        jump = np.append(jump, size)[jump]
    raise ValueError("Water paths form a loop")


def erode(z, step, water, cfg):
    """Cut gullies where water gathers on slopes and settle some of it lower down."""
    rough = noise(z.shape[0], cfg["noise_cells"], cfg["seed"])
    grade = np.hypot(*np.gradient(z, step))
    h = z + rough * cfg["roughness_m"] * np.clip(grade / cfg["full_grade"], 0.1, 1)
    # Broken ledges and crags on steep rock, where the survey is one smooth ramp.
    n, steep = z.shape[0], smooth((grade - cfg["crag_grade"][0]) / np.ptp(cfg["crag_grade"]))
    ledge = (z / cfg["ledge_m"] + 1.6 * noise(n, 70, cfg["seed"] + 2, 4)) % 1
    crag = noise(n, 160, cfg["seed"] + 3, 3)
    h += steep * (cfg["ledge_height_m"] * (np.minimum(ledge * 3, (1 - ledge) * 1.5) - 0.5) + cfg["crag_m"] * crag)
    flow = np.zeros_like(z)
    rng = np.random.default_rng(cfg["seed"])
    for _ in range(cfg["passes"]):
        filled = fw.spill_surface(h, water)
        to, slope = receivers(filled, step, rng)
        gathered = drainage(to, step**2).reshape(z.shape)
        flow = np.maximum(flow, gathered)
        cut = cfg["strength"] * np.sqrt(gathered) * np.minimum(slope, cfg["max_grade"])
        cut = np.minimum(cut, cfg["max_cut_m"] / cfg["passes"] * 1.6)
        cut[water] = 0
        cut = (gaussian_filter(cut, 0.8) + gaussian_filter(cut, 2.2)) / 2
        # A share of the soil settles on gentler ground just below.
        load = gaussian_filter(cut, 5.0) * cfg["settle_share"]
        h = h - cut + load * np.clip(1 - grade / cfg["settle_grade"], 0, 1)
    return h, flow


def rasterise(refs, shape, origin, step, factor):
    """Cells inside each object's turned footprint."""
    mask = np.zeros(shape, bool)
    for r in refs:
        lo = np.array(r["bounds_gu"][:2]) * r["scale"] * factor
        hi = np.array(r["bounds_gu"][3:5]) * r["scale"] * factor
        if min(hi - lo) <= 0:
            continue
        right, ahead = hy.axes(r)
        centre = np.array(r["game_xyz"][:2]) * factor
        reach = np.abs(np.array([lo, hi])).max(axis=0) @ np.array([1, 1])
        j0, j1 = ((centre[0] + np.array([-reach, reach]) - origin[0]) / step).astype(int) + [0, 2]
        i0, i1 = ((origin[1] - centre[1] + np.array([-reach, reach])) / step).astype(int) + [0, 2]
        i0, j0 = max(i0, 0), max(j0, 0)
        i, j = np.mgrid[i0 : min(i1, shape[0]), j0 : min(j1, shape[1])]
        if not i.size:
            continue
        d = np.stack([origin[0] + j * step, origin[1] - i * step], axis=-1) - centre
        u, v = d @ right, d @ ahead
        mask[i, j] |= (u >= lo[0]) & (u <= hi[0]) & (v >= lo[1]) & (v <= hi[1])
    return mask


def line_mask(points, shape, origin, step):
    mask = np.zeros(shape, bool)
    for a, b in zip(points[:-1], points[1:]):
        p = a + np.linspace(0, 1, int(np.linalg.norm(b - a) / step) + 2)[:, None] * (b - a)
        i, j = np.rint((origin[1] - p[:, 1]) / step).astype(int), np.rint((p[:, 0] - origin[0]) / step).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < shape[0]) & (j < shape[1])
        mask[i[ok], j[ok]] = True
    return mask


def road_path(points, inner, wet, origin, step, skip=2):
    """Path along the middle of the surveyed road pieces, through each named stop."""
    depth = inner[::skip, ::skip]
    cost = np.where(depth > 0, 1 + 12 / (1 + depth), 40.0) + 60.0 * wet[::skip, ::skip]
    n, m = cost.shape
    ids = np.arange(n * m).reshape(n, m)
    rows = []
    for di, dj in ((0, 1), (1, 0), (1, 1), (1, -1)):
        a = np.s_[: n - di, max(0, -dj) : m - max(0, dj)]
        b = np.s_[di:, max(0, dj) : m + min(0, dj)]
        rows.append((ids[a].ravel(), ids[b].ravel(), (np.hypot(di, dj) * (cost[a] + cost[b]) / 2).ravel()))
    i, j, w = map(np.concatenate, zip(*rows))
    graph = coo_matrix((w, (i, j)), (n * m, n * m)).tocsr()
    grid = step * skip
    rc = np.rint([(origin[1] - points[:, 1]) / grid, (points[:, 0] - origin[0]) / grid]).astype(int)
    stops = ids[np.clip(rc[0], 0, n - 1), np.clip(rc[1], 0, m - 1)]
    _, before = dijkstra(graph, directed=False, indices=stops[:-1], return_predecessors=True)
    path = []
    for k, end in enumerate(stops[1:]):
        leg = [end]
        while leg[-1] != stops[k]:
            leg.append(before[k][leg[-1]])
        path += leg[::-1]
    path = np.array(path)
    xy = np.c_[origin[0] + (path % m) * grid, origin[1] - (path // m) * grid]
    return np.c_[gaussian_filter(xy[:, 0], 4, mode="nearest"), gaussian_filter(xy[:, 1], 4, mode="nearest")]


def stored(z, centre, scale):
    """Unreal's 16-bit height, where 32768 is the landscape's own level."""
    v = np.rint((z - centre) * 100 * 128 / scale + 32768)
    if v.min() < 0 or v.max() > 65535:
        raise ValueError("Terrain exceeds the landscape height range")
    return v.astype(np.uint16)


def surfaces(z, base, step, flow, road, wet, bank, cfg):
    """Paint weights that add up to 255 in every cell."""
    grade = np.hypot(*np.gradient(gaussian_filter(z, 1), step))
    n = z.shape[0]
    patch = noise(n, cfg["patch_cells"], cfg["seed"] + 1, 4)
    rock = smooth((grade - cfg["rock_grade"][0]) / np.ptp(cfg["rock_grade"]) + 0.12 * patch)
    mud = np.maximum(smooth(1 - bank / cfg["bank_m"]), road)
    mud = np.maximum(mud, 0.55 * smooth((np.log10(flow) - cfg["flow_log10"][0]) / np.ptp(cfg["flow_log10"])))
    mud[wet] = 1
    mud *= 1 - rock * (road < 0.05)
    rock = np.minimum(rock, 1 - mud)
    rest = 1 - mud - rock
    ground = rest * smooth(cfg["soil_base"] + 0.25 * patch + 0.5 * np.clip(grade - 0.35, 0, 0.6))
    parts = dict(Rock=rock, Mud=mud, ground=ground)
    out = {k: np.rint(v * 255).astype(int) for k, v in parts.items()}
    grass = 255 - sum(out.values())
    out["ground"] += np.minimum(grass, 0)
    out["Grass"] = np.maximum(grass, 0)
    return {k: v.astype(np.uint8) for k, v in out.items()}


def build(city):
    folder = sk.ROOT / "pipeline" / "cities" / city
    spec = load_yaml(sk.ROOT / "cities" / city / "city.yaml")
    cfg = spec["terrain"]["landscape"]
    s = hy.Survey(spec, folder / "base")
    hy.cascade(s)
    fac = s.factor
    origin = np.array(s.meta["origin_nw_game_xy"]) * fac
    size = (s.z.shape[0] - 1) * s.meta["pixel_step_game_xy"][0] * fac

    # Work at half density, then add the result to the full grid.
    n = (cfg["vertices"] + 1) // 2
    step = size / (n - 1)
    base = upsample(s.z, n)
    t = np.minimum(np.linspace(0, s.z.shape[0] - 1, n).astype(int), s.z.shape[0] - 2)
    plane = s.plot["reach_water"][np.ix_(t, t)]
    wet = base < plane
    refs = [r for r in s.refs.values() if not r["disabled"] and not r["enable_parent"]]
    roads = [r for r in refs if r["name"].startswith(tuple(cfg["road_prefixes"]))]
    built = [r for r in refs if r["kind"] in cfg["built_kinds"] and not r["name"].startswith(tuple(cfg["natural_prefixes"]))]
    road = rasterise(roads, base.shape, origin, step, fac)
    keep = road | wet | rasterise(built, base.shape, origin, step, fac)
    study = folder / "fieldwork.json"
    trail = []
    if study.exists():
        rows = json.loads(study.read_text(encoding="utf-8"))["drains"]["sections"]
        trail = np.array([r["outlet"]["start_m"] for r in rows if r["outlet"]])
        keep |= line_mask(trail, base.shape, origin, step)
    away = distance_transform_edt(~keep) * step
    i, j = np.indices(base.shape)
    edge = np.minimum.reduce([i, j, n - 1 - i, n - 1 - j]) * step
    free = smooth((away - cfg["protect_m"]) / cfg["fade_m"]) * smooth(edge / cfg["fade_m"])

    worn, flow = erode(base, step, wet, cfg["erosion"])
    change = np.clip(worn - base, -cfg["max_change_m"], cfg["max_change_m"]) * free
    full = upsample(s.z, cfg["vertices"]) + upsample(change, cfg["vertices"])

    near = distance_transform_edt(road) * step
    design = rd.design(s, lambda keys: road_path(np.array([s.point(k) for k in keys]) * fac, near, wet, origin, step))
    fine = size / (cfg["vertices"] - 1)
    i, j = np.indices(full.shape)
    freight, shape = spec["infrastructure"]["freight"], spec["roads"]
    half = freight["road_width_primary_m"] / 2 + shape["shoulder_m"]
    shaped = rd.carve(full, origin[0] + j * fine, origin[1] - i * fine, design.values(), half, shape, spec["fieldwork"]["bridge_crown_pct"])
    k = np.arange(cfg["vertices"]) // 2
    under = (full < plane[np.ix_(k, k)]) | wet[np.ix_(k, k)]
    drowned = float(abs(shaped - full)[under].max())
    shaped[under] = full[under]
    built_up, full = shaped - full, shaped

    bank = distance_transform_edt(~wet) * step
    # The game's road pieces include wide verges. Paint only a cart-width strip.
    line = np.zeros_like(road)
    tracks = [road_path(np.array([s.point(key) for key in stops]) * fac, near, wet, origin, step) for stops in cfg["road_lines"]]
    for xy in tracks + [r["xy"] for r in design.values()]:
        line |= line_mask(xy, base.shape, origin, step)
    road = np.clip(1.5 - distance_transform_edt(~line) * step / cfg["paint"]["road_width_m"] * 2, 0, 1)
    paint = surfaces(full[::2, ::2], base, step, flow, road, wet, bank, cfg["paint"])
    s.plot.update(base=base, change=change, wet=wet, road=road, free=free, plane=plane, flow=flow, full=full, trail=trail, built=built, roads=design, shaped=built_up, drowned=drowned)
    return s, cfg, dict(origin=origin, size=size, step=step, n=n, folder=folder, paint=paint)


def check(s, cfg, g):
    """Compare the finished heights with the survey at its own points and landmarks."""
    full, n = s.plot["full"], cfg["vertices"]
    fine = g["size"] / (n - 1)

    def at(points):
        ij = np.array([(g["origin"][1] - points[:, 1]) / fine, (points[:, 0] - g["origin"][0]) / fine])
        return map_coordinates(full, ij, order=1)

    marks = []
    for r in s.spec["terrain"]["required_refs"]:
        p = s.point(r["id"])
        marks.append(dict(label=r["label"], change_m=float(at(p[None] * s.factor)[0] - s.ground(p))))
    trail = s.plot["trail"]
    inside = [p for p in trail if g["origin"][1] - g["size"] < p[1] < g["origin"][1]]
    delta = at(np.array(inside)) - s.ground(np.array(inside) / s.factor) if len(inside) else np.zeros(1)
    step = round((n - 1) / (s.z.shape[0] - 1), 9)
    t = np.arange(s.z.shape[0]) * step
    samples = map_coordinates(full, np.stack(np.meshgrid(t, t, indexing="ij")), order=1) - s.z
    change = s.plot["change"]
    return dict(
        landmarks=marks,
        landmark_max_m=max(abs(m["change_m"]) for m in marks),
        trail_max_m=float(abs(delta).max()),
        sample_mean_m=float(samples.mean()),
        sample_p95_m=float(np.percentile(abs(samples), 95)),
        change_range_m=[float(change.min()), float(change.max())],
        changed_share=float((abs(change) > 0.1).mean()),
        protected_share=float((s.plot["free"] == 0).mean()),
        wet_changed_m=float(abs(change[s.plot["wet"]]).max()),
        roads=[r["report"] for r in s.plot["roads"].values()],
        road_shaped_ha=float((abs(s.plot["shaped"]) > 0.1).sum() * fine**2 / 1e4),
        road_shaped_m=[float(s.plot["shaped"].min()), float(s.plot["shaped"].max())],
        road_in_water_m=s.plot["drowned"],
    )


def backdrop(s, cfg, g):
    """Wider surveyed valley and mountains, sunk below the main landscape."""
    seasonal.regional_grid(s, sk.DEFAULT_ESM, woodland=s.spec["woodland"]["region"])
    z, corner = s.plot["region"][:2]
    raw = sk.STEP * s.factor
    origin = np.array(corner) * s.factor
    counts = [63 * c + 1 for c in cfg["backdrop"]["components"]]
    size = np.array([z.shape[1] - 1, z.shape[0] - 1]) * raw
    step = size / (np.array(counts) - 1)
    i, j = np.mgrid[0 : counts[1], 0 : counts[0]]
    x, y = origin[0] + j * step[0], origin[1] - i * step[1]
    out = map_coordinates(z, [(origin[1] - y) / raw, (x - origin[0]) / raw], order=1, mode="nearest")
    a, b = g["origin"], g["size"]
    deep = np.minimum.reduce([x - a[0], a[0] + b - x, a[1] - y, y - a[1] + b])
    out -= np.clip(deep / cfg["backdrop"]["lap_m"], 0, 1) * cfg["backdrop"]["sink_m"]
    grade = np.hypot(np.gradient(out, step[1], axis=0), np.gradient(out, step[0], axis=1))
    rock = np.rint(smooth((grade - 0.6) / 0.5) * 255).astype(np.uint8)
    return out, rock, origin, size, step


def run(city):
    s, cfg, g = build(city)
    report = check(s, cfg, g)
    out = g["folder"] / "landscape"
    out.mkdir(exist_ok=True)
    full = s.plot["full"]
    Image.fromarray(stored(full, cfg["centre_z_m"], cfg["scale_z"])).save(out / "height.png")
    for name, w in g["paint"].items():
        big = np.asarray(Image.fromarray(w).resize((cfg["vertices"],) * 2, Image.BILINEAR))
        Image.fromarray(big).save(out / f"{name}.png")
    far, rock, origin, size, step = backdrop(s, cfg, g)
    Image.fromarray(stored(far, cfg["backdrop"]["centre_z_m"], cfg["backdrop"]["scale_z"])).save(out / "far_height.png")
    Image.fromarray(rock).save(out / "far_Rock.png")
    Image.fromarray(255 - rock).save(out / "far_Grass.png")
    # Unreal centimetres: x east, y south, z above the village water level.
    data = dict(
        **report,
        paint_share={k: float(v.mean() / 255) for k, v in g["paint"].items()},
        main=dict(west_m=float(g["origin"][0]), north_m=float(-g["origin"][1]), size_m=g["size"], vertices=cfg["vertices"], scale_z=cfg["scale_z"], centre_z_m=cfg["centre_z_m"]),
        far=dict(west_m=float(origin[0]), north_m=float(-origin[1]), size_m=size.tolist(), quad_m=step.tolist(), components=cfg["backdrop"]["components"], scale_z=cfg["backdrop"]["scale_z"], centre_z_m=cfg["backdrop"]["centre_z_m"], range_m=[float(far.min()), float(far.max())]),
    )
    (out / "report.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    # Centre lines for later layers: metres east and north, and level.
    lines = {k: np.column_stack([r["xy"], r["z"]]).round(3).tolist() for k, r in s.plot["roads"].items()}
    (out / "roads.json").write_text(json.dumps(lines), encoding="utf-8")
    draw(s, g, out)
    return s, data, g


def draw(s, g, out):
    from matplotlib.colors import LightSource
    from matplotlib.figure import Figure

    ink, paper = "#173936", "#fbfaf4"
    fig = Figure(figsize=(15, 5.6), dpi=130, facecolor=paper)
    light = LightSource(310, 40)
    change, base = s.plot["change"], s.plot["base"]
    p = {k: v[:, :, None] / 255 for k, v in g["paint"].items()}
    tint = p["Grass"] * [0.45, 0.55, 0.30] + p["ground"] * [0.50, 0.44, 0.31] + p["Mud"] * [0.36, 0.27, 0.19] + p["Rock"] * [0.58, 0.58, 0.57]
    tint[s.plot["wet"]] = [0.35, 0.60, 0.72]
    for k, (title, h) in enumerate([("Surveyed heights", base), ("With erosion and surfaces", base + change), ("Height change (m)", None)]):
        ax = fig.add_axes([0.02 + k * 0.325, 0.03, 0.31, 0.83])
        ax.set_title(title, loc="left", color=ink, fontsize=13, weight="bold")
        ax.set_axis_off()
        if h is None:
            view = ax.imshow(change, cmap="RdBu_r", vmin=-3, vmax=3)
            fig.colorbar(view, ax=ax, fraction=0.04)
        else:
            shade = light.hillshade(h, dx=g["step"], dy=g["step"])
            ax.imshow(shade, cmap="gray") if k == 0 else ax.imshow(np.clip(tint * (0.45 + 0.8 * shade[:, :, None]), 0, 1))
    fig.savefig(out / "review.png")


if __name__ == "__main__":
    _, result, _ = run(sys.argv[1])
    print(json.dumps({k: v for k, v in result.items() if k != "landmarks"}, indent=1))

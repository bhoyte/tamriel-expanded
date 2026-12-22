"""Evaluate catchments and daily water budgets. All rates are scenarios, not local observations."""

import datetime as dt
import json
import math
import mmap
import sys
from collections import deque
from heapq import heappush, heappop

import numpy as np
from scipy.ndimage import label
from scipy.signal import lfilter

from engine.adapters import skyrim as sk
from engine.hydrology import Survey, mill, distribution
from engine.layers.checks import water_demand
from engine.schema import load_yaml


def basin(z, seed):
    # Priority flood outlet labels with FIFO queue in filled depressions.
    z = np.pad(z, 1, constant_values=np.inf)
    seed = np.pad(seed, 1)
    h, w = z.shape
    rim = np.ones((h, w), bool)
    rim[2:-2, 2:-2] = False
    seen = rim | seed
    inside = seed.ravel().copy()
    seen = seen.ravel()
    elev = z.ravel()
    heap = []
    queue = deque()
    for i in np.flatnonzero(seen):
        heappush(heap, (float(elev[i]), int(i)))
    while heap or queue:
        level, k = queue.popleft() if queue else heappop(heap)
        if k < w or k >= elev.size - w or k % w in (0, w - 1):
            continue
        for j in (
            k - w,
            k + w,
            k - 1,
            k + 1,
            k - w - 1,
            k + w + 1,
            k + w - 1,
            k - w + 1,
        ):
            if seen[j]:
                continue
            seen[j] = True
            inside[j] = inside[k]
            if elev[j] <= level:
                queue.append((level, j))
            else:
                heappush(heap, (float(elev[j]), j))
    return inside.reshape(z.shape)[1:-1, 1:-1]


def downhill(z):
    h, w = z.shape
    parent = np.arange(z.size).reshape(z.shape)
    best = np.zeros_like(z)
    for i in [-1, 0, 1]:
        for j in [-1, 0, 1]:
            if i == j == 0:
                continue
            slope = (
                z[1:-1, 1:-1] - z[1 + i : h - 1 + i, 1 + j : w - 1 + j]
            ) / np.hypot(i, j)
            win = slope > best[1:-1, 1:-1]
            parent[1:-1, 1:-1][win] = np.flatnonzero(np.pad(win, 1)) + i * w + j
            best[1:-1, 1:-1][win] = slope[win]
    return parent


def contributors(parent, rc):
    # Walk the reverse tree, without filling local hollows or importing distant runoff.
    order = np.argsort(parent.ravel())
    limits = np.searchsorted(parent.ravel(), np.arange(parent.size + 1), sorter=order)
    queue = [np.ravel_multi_index(rc, parent.shape)]
    result = np.zeros(parent.size, bool)
    while queue:
        i = queue.pop()
        if result[i]:
            continue
        result[i] = True
        queue.extend(order[limits[i] : limits[i + 1]])
    return result.reshape(parent.shape)


def regional_grid(s, src, *, woodland=None):
    cfg = s.spec["seasonal"]["region"]
    terrain = {**s.spec["terrain"], **cfg, **(woodland or {})}
    xs, ys = sk._ranges(terrain)
    with (
        src.open("rb") as file,
        mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as buf,
    ):
        if woodland:
            tiles, refs, cells = sk._survey(buf, terrain, regional_tiles=True, regional_refs=True)
            s.plot["regional_context"] = (refs,cells)
        else:
            tiles, cells = sk._survey(buf, terrain, regional_tiles=True)
    n = sk.QUADS
    lower = np.full((n * len(ys) + 1, n * len(xs) + 1), np.nan)
    upper = lower.copy()
    for (x, y), block in tiles.items():
        i = (y - ys.start) * n
        j = (x - xs.start) * n
        sl = np.s_[i : i + n + 1, j : j + n + 1]
        lower[sl] = np.fmin(lower[sl], block)
        upper[sl] = np.fmax(upper[sl], block)
    origin = np.array([xs.start, ys.stop]) * sk.CELL

    def ix(pt):
        i, j = np.rint((np.array(pt) - origin) / [sk.STEP, -sk.STEP]).astype(int)[::-1]
        if not (0 <= i < lower.shape[0] and 0 <= j < lower.shape[1]):
            raise ValueError("Control outside regional grid")
        return i, j

    i, j = ix(s.meta["origin_nw_game_xy"])
    for grid in (upper, lower):
        if not np.array_equal(
            np.flipud(grid)[i : i + s.raw.shape[0], j : j + s.raw.shape[1]], s.raw
        ):
            raise ValueError("Regional stitch changed the hero survey")
    z = (np.flipud(upper) - s.datum) * s.factor
    step = sk.STEP * s.factor
    r, c = ix(cfg["outlet_xy_gu"])
    nside = round(cfg["section_half_width_m"] / step)
    seed = np.zeros(z.shape, bool)
    section = np.s_[r - nside : r + nside + 1, c]
    seed[section] = z[section] < (s.water(cfg["outlet_xy_gu"]) - s.datum) * s.factor
    if not seed[r, c] or seed[section][[0, -1]].any():
        raise ValueError("North-south intake section not bracketed by banks")
    mask = basin(z, seed)
    alt = (np.flipud(lower) - s.datum) * s.factor
    other = basin(alt, seed)
    if not mask[ix(cfg["lake_xy_gu"])] or mask[ix(s.point(s.cal["bridge"]))]:
        raise ValueError(
            "Catchment misses the upstream lake or includes downstream bridge"
        )

    def clipped(m):
        return bool(m[[1, -2], :].any() or m[:, [1, -2]].any())

    if clipped(mask) or clipped(other):
        raise ValueError("Regional divide truncated")
    info = dict(
        tiles=len(cells),
        seam_samples=int((upper != lower).sum()),
        max_delta_gu=float(np.max(upper - lower)),
        area_km2=float(mask.sum() * step**2 / 1e6),
        alternate_km2=float(other.sum() * step**2 / 1e6),
        changed_samples=int((mask != other).sum()),
    )
    parent = downhill(z)
    patches = {}
    sites = {}
    hcfg = s.spec["seasonal"]["groundwater"]
    supply = s.spec["infrastructure"]["water"]
    tank = supply["tank"]
    for key, pt in hcfg["sites_xy_gu"].items():
        rc = ix(pt)
        piece = contributors(parent, rc)
        if (
            clipped(piece)
            or (mask & piece).any()
            or any((a & piece).any() for a in patches.values())
        ):
            raise ValueError("Overlapping or truncated source area")
        if ((z != alt) & piece).any():
            raise ValueError("Source area intersects terrain seam")
        patches[key] = piece
        # Controlled flow in a closed line, with excess head dissipated at the tank.
        d, path = s.trace([pt, tank["site_xy_gu"]])
        g = s.ground(path)
        bore = hcfg["pipe_bore_mm"] / 1000
        v = hcfg["line_test_lps"] * 0.001 / (math.pi * bore**2 / 4)
        head = g[0] - supply["distribution"]["friction_factor"] * d / bore * v**2 / (
            2 * 9.81
        )
        margin = head[-1] - tank["max_level_m"] - hcfg["terminal_loss_m"]
        sites[key] = dict(
            ha=float(piece.sum() * step**2 / 10000),
            elevation_m=g[0],
            length_m=d[-1],
            tank_margin_m=margin,
            min_line_head_m=(head - g).min(),
            max_static_bar=(g[0] - g.min()) * 0.0981,
        )
    s.plot.update(region=(z, origin, mask, patches))
    return info, sites


def smooth_period(inputs, days):
    """Daily release of a first-order store with cyclic boundary conditions."""
    q = np.asarray(inputs, float)
    if days == 0:
        return q.copy()
    if days < 0 or np.any(q < 0):
        raise ValueError("Invalid store inputs")
    k = math.exp(-1 / days)
    initial = lfilter([1 - k], [1, -k], q)[-1] / (1 - k ** len(q))
    return lfilter([1 - k], [1, -k], q, zi=[k * initial])[0]


def tank_balance(inflow, needs, capacity, steps=1):
    # A periodic tank starts at the end of its prior year, including any unrecovered draw.
    tank = capacity

    def year(tank):
        missing = []
        storage = []
        for balance in inflow - needs:
            tank += balance
            missing.append(max(0, -tank))
            tank = max(0, min(tank, capacity))
            storage.append(tank)
        return tank, np.array(missing), np.array(storage)

    for _ in range(100):
        end, missing, storage = year(tank)
        if abs(end - tank) < 1e-5:
            break
        tank = end
    else:
        raise ValueError("Storage balance did not converge")
    return dict(
        unmet_l=float(missing.sum()),
        days_short=int((missing.reshape(-1, steps).sum(axis=1) > 1e-6).sum()),
        min_store_l=float(min(storage)),
    )


def groundwater(s, sites):
    cfg = s.spec["seasonal"]["groundwater"]
    fractions = np.array(cfg["monthly_fraction"])
    if len(fractions) != 12 or not np.isclose(fractions.sum(), 1) or min(fractions) < 0:
        raise ValueError("Invalid monthly recharge")
    days = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    month = np.repeat(np.arange(12), days)
    budgets = water_demand(s.spec)
    normal, busy = [budgets[k]["gross_l_day"] for k in ("normal", "busy")]
    cap = s.spec["infrastructure"]["water"]["tank"]["usable_m3"] * 1000
    schedules = dict(
        normal=np.full(365, normal),
        busy=np.full(365, busy),
        weekly_peak=np.where(np.arange(365) % 7 == 6, busy, normal),
    )
    water = s.spec["infrastructure"]["water"]
    carry = water["collection"]
    count = s.spec["enlargement"]["target_population"]
    basic_l = carry["basic_l_person_day"]
    basic = (
        (count + water["provision"]["busy"]["guests"])
        * basic_l
        / (1 - water["losses_fraction"])
    )
    schedules["basic_busy_people_only"] = np.full(365, basic)
    schedules["hydration_residents_only"] = np.full(
        365, count * carry["hydration_l_person_day"] / (1 - water["losses_fraction"])
    )
    results = {}
    s.plot["springs"] = {}
    for name, mm, tau, omit in [
        ("reference", cfg["annual_mm"], cfg["recession_days"], None),
        ("dry", cfg["dry_mm"], cfg["recession_days"], None),
        ("drought", cfg["drought_mm"], cfg["recession_days"], None),
        ("fast", cfg["annual_mm"], cfg["fast_days"], None),
        ("drought_fast", cfg["drought_mm"], cfg["fast_days"], None),
        *[(f"without_{k}", cfg["annual_mm"], cfg["recession_days"], k) for k in sites],
    ]:
        usable = np.repeat(fractions / days, days) * mm * 10000 * cfg["usable_fraction"]
        rate = smooth_period(usable, tau) / 86400
        feeds = np.array(
            [rate * site["ha"] for key, site in sites.items() if key != omit]
        )
        flows = np.minimum(feeds, cfg["line_test_lps"]).sum(axis=0)
        s.plot["springs"][name] = flows
        # Put half of the full gross draw into the peak hour, the rest over the remaining day.
        peak = carry["peak_share"]
        period = carry["peak_hours"] / 24
        inputs = (flows[:, None] * 86400 * np.array([period, 1 - period])).ravel()
        draws = np.tile([busy * peak, busy * (1 - peak)], 365)
        sizes = {}
        for volume in [cap, *[v * 1000 for v in cfg["larger_tanks_m3"]]]:
            sizes[str(int(volume))] = tank_balance(inputs, draws, volume, 2)
        results[name] = dict(
            peak_busy_by_tank_l=sizes,
            peak_basic=tank_balance(inputs, draws * basic / busy, cap, 2),
            peak_weekly=tank_balance(
                inputs,
                np.repeat(schedules["weekly_peak"], 2) * np.tile([peak, 1 - peak], 365),
                cap,
                2,
            ),
            low_lps=flows.min(),
            mean_lps=flows.mean(),
            monthly_min_lps=[min(flows[month == i]) for i in range(12)],
            monthly_mean_lps=[flows[month == i].mean() for i in range(12)],
            **{
                key: tank_balance(flows * 86400, needs, cap)
                for key, needs in schedules.items()
            },
        )
    base = results["reference"]
    # The low-day threshold rescales linearly only below the first line cap.
    if busy / 86400 >= cfg["line_test_lps"] or base["low_lps"] >= cfg["line_test_lps"]:
        raise ValueError("Resolve individual line caps before rescaling low-day yield")
    return dict(
        scenarios=results,
        required_low_lps=busy / 86400,
        required_fraction=cfg["usable_fraction"] * busy / 86400 / base["low_lps"],
        threshold_mm=cfg["annual_mm"] * busy / 86400 / base["low_lps"],
        basic=dict(
            resident_l_day=count * basic_l,
            busy_people_gross_l_day=basic,
            busy_people_lps=basic / 86400,
            reserve_hours=24 * cap / basic,
            hydration_l_day=count * carry["hydration_l_person_day"],
        ),
    )


def gauge_data(file, cfg):
    dates = []
    values = []
    estimates = 0
    for row in file.read_text(encoding="utf-8-sig").splitlines():
        if not row.startswith("USGS\t"):
            continue
        _, site, day, value, flag = row.split("\t")
        date = dt.date.fromisoformat(day)
        if (
            site != cfg["id"]
            or flag not in ("A", "A:e")
            or float(value) < 0
            or not math.isfinite(float(value))
        ):
            raise ValueError("Unapproved or invalid gauge value")
        if dates and (date - dates[-1]).days != 1:
            raise ValueError("Non-contiguous daily gauge data")
        dates.append(date)
        values.append(float(value))
        estimates += flag == "A:e"
    if (
        not dates
        or dates[0].isoformat() != cfg["start"]
        or dates[-1].isoformat() != cfg["end"]
    ):
        raise ValueError("Missing gauge period")
    if not any(
        "00060" in r and "00003" in r and "cubic feet per second" in r
        for r in file.read_text().splitlines()
    ):
        raise ValueError("Expected USGS daily mean discharge in ft3/s")
    return dates, np.array(values), estimates


def pond(s, mechanism):
    cfg = s.spec["seasonal"]["operation"]
    race = s.cfg["mill"]["race"]
    path = cfg["race"]
    xy = race["banks_xy_gu"][path][0]
    high = s.water(xy)
    wet = np.zeros_like(s.z, bool)
    step = sk.QUADS
    for (x, y), cell in s.cells.items():
        if cell.get("xclw_raw_gu") == high:
            j, i = s.grid_xy([x * sk.CELL, (y + 1) * sk.CELL]).astype(int)
            wet[i : i + step, j : j + step] = s.raw[i : i + step, j : j + step] < high
    ids = label(wet)[0]
    cid = ids[tuple(np.rint(s.grid_xy(xy)).astype(int)[::-1])]
    if not cid:
        raise ValueError("Dry intake")
    depth = (high - s.raw[ids == cid]) * s.factor
    area = (sk.STEP * s.factor) ** 2
    drop = cfg["drawdown_m"]
    cap = np.minimum(depth, drop).sum() * area
    trough = mechanism["races"][path]
    prime = race["width_m"] * race["flow_depth_m"] * trough["length_m"]
    shift = cfg["diversion_lps"] * 3.6 * cfg["shift_hours"] + prime
    fall = trough["gross_head_m"] - race["intake_loss_m"] - race["delivery_level_m"]
    min_rate = (
        1000 * trough["uniform_capacity_m3s"] * math.sqrt(max(0, 1 - drop / fall))
    )
    power = (
        9.81
        * cfg["wheel_lps"]
        * 0.001
        * mechanism["comparison_head_m"]
        * cfg["efficiency"]
    )
    if cfg["wheel_lps"] > cfg["diversion_lps"]:
        raise ValueError("Wheel receives more than intake")
    return dict(
        area_m2=len(depth) * area,
        usable_m3=cap,
        prime_m3=prime,
        shift_m3=shift,
        capacity_low_lps=min_rate,
        shaft_kw=power,
        minimum_efficiency=cfg["efficiency"]
        * s.cfg["mill"]["comparison_shaft_kw"]
        / power,
        geometry_ok=bool(
            cap >= shift
            and min_rate >= cfg["diversion_lps"]
            and power >= s.cfg["mill"]["comparison_shaft_kw"]
        ),
    )


def schedule(inflow, ice, high, pond, cfg):
    """Save a limited share after work. Never borrow today's refill for today's cut."""
    q = np.asarray(inflow)
    if not 0 <= cfg["max_share"] <= 1:
        raise ValueError("Invalid diversion share")
    refill = (
        np.minimum(np.maximum(0, q - cfg["hands_off_lps"]), q * cfg["max_share"]) * 86.4
    )
    full = pond["usable_m3"]
    use = pond["shift_m3"]
    runs = np.zeros(len(q), bool)
    level = 0.0
    for i, available in enumerate(refill):
        if ice[i] or q[i] >= high:
            # Lose any banked water when bypass gates open. No credit during closure.
            level = 0.0
            continue
        if level >= use and available > 0 and pond["geometry_ok"]:
            level -= use
            runs[i] = True
        level = min(full, level + available)
    if runs.sum() * use > refill.sum() + 1e-6:
        raise ValueError("Negative water budget")
    return runs


def seasons(s, region, folder, mechanism):
    cfg = s.spec["seasonal"]["operation"]
    gauge = s.spec["seasonal"]["gauge"]
    dates, cfs, estimates = gauge_data(folder / "research" / gauge["file"], gauge)
    month = np.array([d.month for d in dates])
    years = np.array([d.year + int(d.month >= 10) for d in dates])
    ice = np.array(
        [
            d.isoformat()[5:] >= cfg["ice_first_day"]
            or d.isoformat()[5:] <= cfg["ice_last_day"]
            for d in dates
        ]
    )
    # The distant station supplies a sequence of runoff depths only.
    raw = (
        cfs * 28.316846592 * region["area_km2"] / (gauge["area_sq_mi"] * 2.589988110336)
    )
    pool = pond(s, mechanism)
    rates = smooth_period(raw, cfg["smoothing_days"])
    high = float(np.quantile(rates, cfg["high_flow_quantile"]))

    def trial(q, closed=ice, op=cfg):
        runs = schedule(q, closed, high, pool, op)
        annual = np.bincount(years - years.min(), weights=runs.astype(float))
        return dict(
            mean_shifts=annual.mean(),
            p10_median_p90=np.percentile(annual, [10, 50, 90]).tolist(),
            minimum=int(min(annual)),
            maximum=int(max(annual)),
            mean_shifts_month=[
                float(runs[month == m].sum() / len(annual)) for m in range(1, 13)
            ],
        )

    months = range(1, 13)
    return dict(
        days=len(dates),
        estimated_days=estimates,
        years=int(years.max() - years.min() + 1),
        mean_cfs=[cfs[month == m].mean() for m in months],
        mean_lps=rates.mean(),
        depth_mm_year=raw.sum()
        * 86.4
        / (region["area_km2"] * 1000 * len(np.unique(years))),
        intake_lps_p10_p50_p90=[
            np.percentile(rates[month == m], [10, 50, 90]).tolist() for m in months
        ],
        flood_pause_lps=high,
        pool=pool,
        reference=trial(rates),
        half_runoff=trial(rates * 0.5),
        double_runoff=trial(rates * 2),
        no_lake_lag=trial(raw),
        long_lag=trial(smooth_period(raw, 45)),
        smaller_share=trial(rates, op={**cfg, "max_share": 0.1}),
        long_ice=trial(rates, np.isin(month, [11, 12, 1, 2, 3, 4])),
        no_storage_days=int(
            np.sum(
                (
                    np.minimum(rates * cfg["max_share"], rates - cfg["hands_off_lps"])
                    >= cfg["diversion_lps"]
                )
                & ~ice
                & (rates < high)
            )
        ),
    )


def run(city):
    folder = sk.ROOT / "pipeline/cities" / city
    spec = load_yaml(sk.ROOT / "cities" / city / "city.yaml")
    s = Survey(spec, folder / "base")
    info, sites = regional_grid(s, sk.DEFAULT_ESM)
    m = mill(s)
    distribution(s)
    return (
        s,
        dict(
            region=info,
            sites=sites,
            water=groundwater(s, sites),
            mill=seasons(s, info, folder, m),
        ),
        folder,
    )


def draw(s, data, folder):
    from matplotlib.figure import Figure
    from matplotlib.colors import LightSource, LinearSegmentedColormap
    from matplotlib.ticker import MaxNLocator
    from calendar import month_abbr

    paper, ink, blue, amber, green = (
        "#f8f6ee",
        "#183936",
        "#2c7285",
        "#ba592b",
        "#007369",
    )
    fig = Figure(figsize=(15, 10), facecolor=paper)

    def note(x, y, msg, size=11, bold=False):
        fig.text(
            x, y, msg, fontsize=size, weight="bold" if bold else "normal", color=ink
        )

    note(0.04, 0.946, "Riverwood    /    Water through the year", 24, True)
    note(
        0.04,
        0.906,
        f"{s.spec['enlargement']['target_population']} residents     •     Modelled on the base terrain     •     Runoff sequence from the Swift River, Maine, 1930–2000 water years",
        12,
    )
    note(0.04, 0.85, "01    Drainage to the mill intake", 14, True)
    note(0.55, 0.85, "02    Two possible spring collection areas", 14, True)
    z, origin, mask, patches = s.plot["region"]
    step = sk.STEP * s.factor
    shade = LightSource(azdeg=315, altdeg=45).shade(
        z,
        dx=step,
        dy=step,
        cmap=LinearSegmentedColormap.from_list(
            "land", ["#c3d4b9", "#c8c6b3", "#ece4cb"]
        ),
        vmin=0,
        vmax=500,
    )
    base_shade = shade.copy()
    for part, color in [
        (mask, [0.07, 0.44, 0.53]),
        *zip(patches.values(), [[0, 0.45, 0.35], [0.82, 0.42, 0.15]]),
    ]:
        shade[part, :3] = shade[part, :3] * 0.36 + np.array(color) * 0.64
    extent = np.array(
        [
            origin[0] - 64,
            origin[0] + (z.shape[1] - 0.5) * 128,
            origin[1] - (z.shape[0] - 0.5) * 128,
            origin[1] + 64,
        ]
    )
    cfg = s.spec["seasonal"]
    tank = s.plot["tank"]

    def tag(ax, pt, msg, off):
        ax.annotate(
            msg,
            pt,
            xytext=off,
            textcoords="offset points",
            ha="center",
            va="center",
            color="white",
            fontsize=9,
            bbox=dict(boxstyle="round,pad=.32", fc=ink, ec="none"),
            arrowprops=dict(arrowstyle="-", color=ink),
        )

    left = fig.add_axes([0.04, 0.482, 0.46, 0.34])
    right = fig.add_axes([0.55, 0.482, 0.41, 0.34])
    for ax, box, bar in [
        (left, [-61000, 32000, -82700, -33000], 500),
        (right, [12400, 48300, -66700, -43200], 200),
    ]:
        image = shade.copy()
        if ax is left:
            image[~mask] = base_shade[~mask]
        else:
            image[mask] = base_shade[mask]
        ax.imshow(image, extent=extent)
        ax.set(xlim=box[:2], ylim=box[2:])
        ax.set_axis_off()
        x = box[0] + 0.04 * (box[1] - box[0])
        y = box[2] + 0.06 * (box[3] - box[2])
        ax.plot([x, x + bar / s.factor], [y, y], lw=3, c=ink)
        ax.text(x, y + (box[3] - box[2]) * 0.03, f"{bar} m", weight="bold", color=ink)
    tag(left, cfg["region"]["lake_xy_gu"], "Lake", (-55, 45))
    tag(left, cfg["region"]["outlet_xy_gu"], "Intake", (10, -52))
    tag(left, s.plot["centre"], "Mill", (-48, 21))
    path = s.plot["routes"][cfg["operation"]["race"]][0]
    left.plot(*path.T, c=amber, lw=2)
    for key, pt in cfg["groundwater"]["sites_xy_gu"].items():
        right.plot(*np.array([tank, pt]).T, c=ink, lw=1.6, marker="o")
        tag(
            right,
            pt,
            f"{key.title()}   {data['sites'][key]['ha']:.1f} ha",
            (64, -20 if key == "south" else 10),
        )
    tag(right, tank, "Tank", (-45, -33))
    for pts in s.plot["sites"]:
        right.scatter(*pts.mean(axis=0), c=ink, s=11)
    note(
        0.04,
        0.45,
        f"Blue    {data['region']['area_km2']:.2f} km² upstream      •      Orange    Trial elevated flume",
        10,
        True,
    )
    note(
        0.55,
        0.45,
        "Surface drainage only    •    No spring or safe yield confirmed",
        10,
        True,
    )
    note(0.04, 0.39, "03    Four-hour cutting shifts per month", 14, True)
    note(0.55, 0.39, "04    Lowest combined spring flow each month", 14, True)
    cuts = fig.add_axes([0.065, 0.142, 0.416, 0.21], facecolor=paper)
    supply = fig.add_axes([0.58, 0.142, 0.39, 0.21], facecolor=paper)
    m = np.arange(1, 13)
    for ax in (cuts, supply):
        ax.set_xticks(m, list(month_abbr)[1:], fontsize=9)
        ax.spines[["right", "top", "left"]].set_visible(False)
        ax.tick_params(length=0, pad=6, colors=ink)
        ax.grid(axis="y", color="#d8dbd4", lw=0.8)
        ax.set_axisbelow(True)
        ax.set_xlim(0.5, 12.5)
    ms = data["mill"]
    cuts.bar(m, ms["reference"]["mean_shifts_month"], color=blue, width=0.65)
    cuts.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    cuts.set_ylim(0, 21)
    for x, y in zip(m, ms["reference"]["mean_shifts_month"]):
        cuts.text(x, y + 0.55, f"{y:.1f}", ha="center", color=ink, fontsize=9)
    w = data["water"]
    for key, col in [("reference", green), ("dry", amber)]:
        supply.plot(
            m, w["scenarios"][key]["monthly_min_lps"], lw=2.3, c=col, marker="o", ms=4
        )
    supply.axhline(w["required_low_lps"], c=ink, ls="--", lw=1.4)
    supply.set_ylim(bottom=0)
    supply.set_ylabel("L/s", color=ink)
    note(
        0.04,
        0.085,
        f"Average of {ms['years']} trials    •    {ms['reference']['mean_shifts']:.0f} shifts/year with a controlled upper pool",
        10,
        True,
    )
    note(
        0.55,
        0.085,
        "Green    Reference      Orange    Dry      Dashed    Busy-day need",
        10,
        True,
    )
    note(
        0.04,
        0.028,
        "North up    /    Trial yields depend on underground storage, capture and recharge. Mill shifts assume working gates, a bucket wheel and ice closures.",
        10,
    )
    fig.savefig(folder / "seasonal.png", dpi=115)


if __name__ == "__main__":
    survey, report, folder = run(sys.argv[1])
    (folder / "seasonal.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    draw(survey, report, folder)
    print("Saved seasonal trials in", folder)

"""Conditional forest, fuel and single-blade mill budgets on a regional survey."""

import datetime as dt
import json
import math
import sys


import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label

from engine.adapters import skyrim as sk
from engine.hydrology import Survey, mill
from engine.schema import load_yaml
from engine.seasonal import regional_grid, schedule, seasons, smooth_period


def patch_filter(test, pixel_ha, minimum):
    parts, n = label(test)
    sizes = np.bincount(parts.ravel())
    return test & (sizes[parts] * pixel_ha >= minimum)


def forest_map(s):
    z, o, _, patches = s.plot["region"]
    refs, cells = s.plot["regional_context"]
    refs = [r for r in refs if not r["disabled"] and not r["enable_parent"]]
    cfg = s.spec["woodland"]["access"]
    step = sk.STEP * s.factor
    pixel_ha = step**2 / 10000

    def ix(pt):
        return tuple(
            np.rint((np.asarray(pt) - o) / [sk.STEP, -sk.STEP]).astype(int)[::-1]
        )

    def distance(points):
        if not points:
            raise ValueError("Missing reference group for woodland screen")
        mask = np.ones_like(z, bool)
        for pt in points:
            mask[ix(pt)] = False
        return distance_transform_edt(mask) * step

    def points(prefix):
        return [r["game_xyz"][:2] for r in refs if r["name"].startswith(prefix)]

    pines = [
        r["game_xyz"][:2]
        for r in refs
        if r["name"].startswith("TreePineForest") and "Dead" not in r["name"]
    ]
    trees = distance(pines)
    roads = distance(
        points(("RoadStraight", "RoadCurve", "RoadSCurve", "Road3way", "Road4way"))
    )
    building = distance(
        points(
            (
                "Farmhouse",
                "FarmLumbermill",
                "Cabin",
                "Whiterun",
                "FortWall",
                "WRHouse",
                "Helgen",
                "WRFarm",
                "NordicTower",
            )
        )
    )
    key = s.cfg["mill"]["building"]
    xy = s.point(key)
    mills = [
        r["game_xyz"][:2]
        for r in refs
        if r["name"] == s.refs[key]["name"] and r["form_id"] != key
    ]
    d = distance([xy])
    nearby = d <= cfg["radius_m"]
    if any(e.any() for e in (nearby[0], nearby[-1], nearby[:, 0], nearby[:, -1])):
        raise ValueError("Woodland search reaches the edge of the survey")
    water = np.zeros_like(z, bool)
    for cell in cells:
        x, y = cell["cell"]
        i, j = ix([x * sk.CELL, (y + 1) * sk.CELL])
        raw = cell.get("xclw_raw_gu", math.inf)
        sl = np.s_[i : i + sk.QUADS, j : j + sk.QUADS]
        if abs(raw) < 1e5:
            water[sl] = z[sl] < (raw - s.datum) * s.factor
    wet = distance_transform_edt(~water) * step
    spring = (
        distance_transform_edt(~np.logical_or.reduce(list(patches.values()))) * step
    )
    slope = 100 * np.hypot(
        *np.gradient(gaussian_filter(z, cfg["slope_smoothing_m"] / step), step)
    )
    keep = (
        nearby
        & (d < distance(mills))
        & (d > cfg["core_clear_m"])
        & (spring > cfg["source_buffer_m"])
        & (wet > cfg["water_buffer_m"])
        & (building > cfg["structure_buffer_m"])
        & (roads > cfg["road_buffer_m"])
    )
    i, j = ix(s.meta["origin_nw_game_xy"])
    hero = np.s_[i : i + s.raw.shape[0] - 1, j : j + s.raw.shape[1] - 1]
    masks = {}
    areas = {}
    for case, (grade, pine, road) in cfg["screens"].items():
        test = keep & (slope <= grade) & (trees <= pine) & (roads <= road)
        land = patch_filter(test, pixel_ha, cfg["minimum_patch_ha"])
        masks[case] = land
        areas[case] = dict(
            ha=float(land.sum() * pixel_ha),
            hero_ha=float(land[hero].sum() * pixel_ha),
            beyond_1km_ha=float((land & (d > 1000)).sum() * pixel_ha),
            before_patch_filter_ha=float(test.sum() * pixel_ha),
        )
    s.plot.update(wood=(water, masks, mills))
    return dict(screens=areas, regional_pine_markers=len(pines), other_mills=len(mills))


def series(file, start, end):
    rows = file.read_text(encoding="utf-8-sig").splitlines()
    if rows[:2] != ["Date,Q", "YYYY-MM-DD,l/s"]:
        raise ValueError("Unexpected gauge units")
    first = dt.date(start, 1, 1)
    last = dt.date(end, 12, 31)
    days = []
    flows = []
    for row in rows[2:]:
        date, val = row.split(",")
        day = dt.date.fromisoformat(date)
        if first <= day <= last:
            if (
                day != first + dt.timedelta(days=len(days))
                or float(val) < 0
                or not math.isfinite(float(val))
            ):
                raise ValueError("Missing day or invalid discharge")
            days.append(day)
            flows.append(float(val))
    if not days or days[-1] != last:
        raise ValueError("Incomplete gauge years")
    return days, np.array(flows)


def gauges(s, area, flow, folder):
    op = s.spec["seasonal"]["operation"]
    out = {}
    for name, (km2, start, end) in s.spec["woodland"]["gauges"].items():
        dates, q = series(folder / "research" / (name + ".dat"), start, end)
        ice = np.array(
            [
                d.isoformat()[5:] >= op["ice_first_day"]
                or d.isoformat()[5:] <= op["ice_last_day"]
                for d in dates
            ]
        )
        years = np.array([d.year - start for d in dates])
        stats = {}
        for model, delay in [
            ("observed_timing", 0),
            ("extra_lag", op["smoothing_days"]),
        ]:
            scaled = smooth_period(q * area / km2, delay)
            cuts = schedule(scaled, ice, flow["flood_pause_lps"], flow["pool"], op)
            annual = np.bincount(years, weights=cuts.astype(float))
            stats[model] = dict(
                mean=float(annual.mean()), shifts=annual.astype(int).tolist(),
                monthly_shifts=np.bincount(
                    years*12 + np.array([d.month-1 for d in dates]),
                    weights=cuts.astype(int), minlength=len(annual)*12,
                ).reshape(-1,12).astype(int).tolist(),
            )
        out[name] = dict(
            days=len(q),
            annual_runoff_mm=float(q.sum() * 0.0864 / km2 / (end - start + 1)),
            **stats,
        )
    return out


def saw(cfg):
    length, width, thick = cfg["finished_board_m"]
    n = cfg["boards_per_log"]
    diam = cfg["log_diameter_m"]
    log_length = cfg["log_length_m"]
    height = n * thick + (n - 1) * cfg["kerf_m"]
    if length > log_length or math.hypot(width, height) > diam:
        raise ValueError("Board pack does not fit log")
    volume = math.pi * diam**2 / 4 * log_length
    board = length * width * thick
    recovery = n * board / volume
    if not 0 <= cfg["usable_offcut_share_of_log"] <= 1 - recovery:
        raise ValueError("Excess residue credit")
    return dict(
        log_m3=volume, board_m3=board, recovery=recovery, cut_m=(n + 3) * log_length
    )


def budget(
    spec,
    mech,
    ha,
    shifts,
    *,
    growth=None,
    house=None,
    forge=None,
    feed=None,
    build=False,
    residue=None,
    hewn=False,
    fixed_handling=False,
):
    w = spec["woodland"]
    f = w["forest"]
    a = w["demand"]
    c = w["saw"]
    scenario = spec["enlargement"]
    hours = spec["seasonal"]["operation"]["shift_hours"]
    machine = saw(c)
    if growth is None:
        growth = f["increment_m3sk_ha_year"]
    if house is None:
        house = spec["infrastructure"]["fuel"]["design_solid_m3_per_household_year"]
    if forge is None:
        forge = a["charcoal_kg_day"]
    if feed is None:
        feed = c["feed_m_min"]
    if residue is None:
        residue = c["usable_offcut_share_of_log"]
    rate = growth * f["delivered_share"] * f["wood_fraction"]
    available = ha * rate
    fire = house * (scenario["target_households"] + a["extra_inn_households"])
    charcoal = forge * a["forge_days"]
    kiln = charcoal * a["wood_per_charcoal_kg"] / f["solid_kg_m3"]
    if not (
        0 <= residue <= 1 - machine["recovery"]
        and 0 < f["saw_grade_share"] <= 1
        and 0 < c["cutting_share"] <= 1
        and 0 < f["delivered_share"] <= 1
        and 0 < f["wood_fraction"] <= 1
        and min(growth, feed) > 0
    ):
        raise ValueError("Invalid yield or rate")
    materials = (
        (a["normal_person_total_m3"] - a["normal_person_fuel_m3"])
        * scenario["target_population"]
        * f["wood_fraction"]
    )
    direct = materials * (1 - a["sawlog_share_nonfuel"])
    race = spec["hydrology"]["mill"]["race"]
    length = mech["races"][spec["seasonal"]["operation"]["race"]]["length_m"]
    trough = length * (2 * a["trough_side_m"] + race["width_m"]) * a["trough_wall_m"]
    deck = (
        spec["hydrology"]["bridge"]["opening_m"]
        * scenario["human_scale_caps_m"]["bridge_deck_width_m"]
        * a["bridge_plank_m"]
    )
    capital = (trough + deck) * a["structure_multiplier"]
    annual = capital / a["replacement_years"]
    household_boards = materials * a["sawlog_share_nonfuel"] * machine["recovery"]
    # Keep deck and trough skins sawn. Substitute hand-worked timber for supports
    # and part of the household order, paying for its roundwood independently.
    substitution = 0.0
    if hewn:
        substitution = (
            annual
            - (trough + deck) / a["replacement_years"]
            + household_boards * a["hewn_share_of_household_boards"]
        )
        direct += substitution / a["hewn_conversion"]
    boards = household_boards + annual - substitution
    if build:
        new = sum(scenario["new_home_roles"].values())
        boards += new * a["new_build_board_m3_per_home"] / a["build_years"]
    need = math.ceil(boards / (machine["board_m3"] * c["boards_per_log"]))
    cut_minutes = machine["cut_m"] / feed
    baseline = machine["cut_m"] / c["feed_m_min"]
    handling = (baseline if fixed_handling else cut_minutes) * (
        1 / c["cutting_share"] - 1
    )
    logs_shift = hours * 60 / (cut_minutes + handling)
    capacity = math.floor(shifts * logs_shift)
    fixed = fire + kiln + direct
    # Prioritize direct uses. Only usable slabs displace firewood. No credit for sawdust or bark.
    log = machine["log_m3"]
    timber_limit = math.floor(max(0, available - fixed) / ((1 - residue) * log))
    timber_limit = min(
        timber_limit,
        math.floor(max(0, available - kiln - direct) / log),
        math.floor(
            max(
                0,
                available * f["saw_grade_share"] - substitution / a["hewn_conversion"],
            )
            / log
        ),
    )
    actual = min(timber_limit, capacity)
    fuel_credit = min(fire, actual * log * residue)
    local_required = fixed + need * log - min(fire, need * log * residue)
    target_ha = (
        max(
            local_required,
            (need * log + substitution / a["hewn_conversion"]) / f["saw_grade_share"],
        )
        / rate
    )
    cut = fixed + actual * log - fuel_credit
    output = actual * c["boards_per_log"]
    local = math.ceil(boards / machine["board_m3"])
    sell = math.floor(max(0, output - local) * c["export_grade_share"])
    stack = fire * f["stock_years"] * f["solid_kg_m3"] / f["stacked_kg_m3"]
    return dict(
        ha=ha,
        shifts=shifts,
        available_m3=available,
        delivered_m3_ha=rate,
        fire_m3=fire,
        forge_charcoal_kg=charcoal,
        kiln_m3=kiln,
        other_round_m3=direct,
        works_initial_sawn_m3=capital,
        works_annual_sawn_m3=annual,
        hand_hewn_m3=substitution,
        local_boards_m3=boards,
        local_boards=local,
        local_logs=need,
        local_wood_m3=local_required,
        area_required_ha=target_ha,
        rotation_block_ha=target_ha / f["rotation_years"],
        wood_balance_m3=available - local_required,
        stack_m3=stack,
        stack_footprint_m2=stack / f["stack_height_m"],
        logs_per_shift=logs_shift,
        handling_min_log=handling,
        active_min_log=cut_minutes,
        minimum_shifts=math.ceil(need / logs_shift),
        saw_capacity_logs=capacity,
        forest_capacity_logs=timber_limit,
        processed_logs=actual,
        slab_credit_m3=fuel_credit,
        harvest_needed_m3=cut,
        unfilled_direct_m3=max(0, cut - available),
        potential_boards_m3=capacity * machine["board_m3"] * c["boards_per_log"],
        missing_boards=max(0, local - output),
        export_boards=sell,
        export_m3=sell * machine["board_m3"],
        cart_trips=math.ceil(sell * machine["board_m3"] / c["cart_payload_m3"]),
    )


def annual_series(spec, mech, ha, shifts, feed, build=False, hewn=False):
    # Each year must satisfy local orders first. Also test banking every surplus
    # board for future short years before selling anything.
    rows = [
        budget(spec, mech, ha, n, feed=feed, build=build, hewn=hewn) for n in shifts
    ]
    cfg = spec["woodland"]["saw"]
    size = saw(cfg)["board_m3"]
    balances = [
        x["processed_logs"] * cfg["boards_per_log"] - x["local_boards"] for x in rows
    ]
    prefix = np.cumsum([0, *balances])
    bank = max(0, -int(min(prefix)))
    target = math.ceil(cfg["board_reserve_m3"] / size)
    inventory = 0
    ledger = []
    for year, net in zip(rows, balances):
        inventory += net
        excess = max(0, inventory - target)
        sales = math.floor(excess * cfg["export_grade_share"])
        ledger.append(
            dict(
                produced=year["processed_logs"] * cfg["boards_per_log"],
                local_orders=year["local_boards"],
                unfilled=max(0, -inventory),
                sold=sales,
                rejects=excess - sales,
                ending_stock=min(target, max(0, inventory)),
            )
        )
        inventory = ledger[-1]["ending_stock"]
    return dict(
        start_empty=ledger,
        start_empty_mean_sales_m3=sum(r["sold"] for r in ledger) * size / len(ledger),
        annual_board_balance=balances,
        years_surplus=sum(x["export_boards"] > 0 for x in rows),
        annual_shortfall_m3=[r["missing_boards"] * size for r in rows],
        mean_balance_m3=float(np.mean(balances) * size),
        initial_reserve_m3=bank * size,
        largest_drawdown_m3=float(
            np.max(np.maximum.accumulate(prefix) - prefix) * size
        ),
        banked_export_m3_year=math.floor(
            max(0, sum(balances)) * cfg["export_grade_share"]
        )
        * size
        / len(rows),
    )


def compare(spec, mech, land, flow, g):
    w = spec["woodland"]
    sawcfg = w["saw"]
    loads = w["demand"]
    plots = land["screens"]
    working = plots["working"]["ha"]
    wide = plots["wider"]["ha"]
    fast = sawcfg["fast_feed_m_min"]
    ordinary = sawcfg["feed_m_min"]

    def case(area, n, **kw):
        return budget(spec, mech, area, n, **kw)

    mean = g["c6"]["observed_timing"]["mean"]
    lag = g["c6"]["extra_lag"]["mean"]
    swift = flow["reference"]["mean_shifts"]
    trials = dict(
        working=case(working, mean),
        strict=case(plots["strict"]["ha"], mean),
        wider=case(wide, mean),
        fast=case(wide, mean, feed=fast),
        stored=case(wide, lag, feed=fast),
        hewn=case(wide, mean, feed=fast, hewn=True),
        hewn_fixed=case(wide, mean, feed=fast, hewn=True, fixed_handling=True),
        hewn_build=case(wide, mean, feed=fast, hewn=True, build=True),
        swift=case(wide, swift),
        swift_fast=case(wide, swift, feed=fast),
        construction=case(wide, lag, feed=fast, build=True),
        cold=case(wide, lag, feed=fast, house=loads["cold_household_m3"]),
        per_person=case(
            working,
            mean,
            house=loads["normal_person_fuel_m3"]
            * spec["enlargement"]["target_population"]
            / spec["enlargement"]["target_households"],
        ),
        no_offcuts=case(working, mean, residue=0),
        double_forge=case(working, mean, forge=2 * loads["charcoal_kg_day"]),
    )
    years = {}
    for site, series_data in g.items():
        years[site] = {}
        for delay in ("observed_timing", "extra_lag"):
            shifts = series_data[delay]["shifts"]
            years[site][delay] = dict(
                ordinary=annual_series(spec, mech, wide, shifts, ordinary),
                fast=annual_series(spec, mech, wide, shifts, fast),
                hewn=annual_series(spec, mech, wide, shifts, fast, hewn=True),
                hewn_build=annual_series(
                    spec, mech, wide, shifts, fast, build=True, hewn=True
                ),
                construction=annual_series(spec, mech, wide, shifts, fast, True),
            )
    return dict(
        saw=saw(sawcfg),
        scenarios=trials,
        annual=years,
        ha_by_growth={
            str(r): case(working, mean, growth=r)["area_required_ha"]
            for r in w["forest"]["increment_trials"]
        },
    )


def run(city, *, region=None):
    folder = sk.ROOT / "pipeline/cities" / city
    spec = load_yaml(sk.ROOT / "cities" / city / "city.yaml")
    s = Survey(spec, folder / "base")
    info, _ = regional_grid(s, sk.DEFAULT_ESM, woodland=region or spec["woodland"]["region"])
    mech = mill(s)
    flow = seasons(s, info, folder, mech)
    g = gauges(s, info["area_km2"], flow, folder)
    land = forest_map(s)
    data = dict(
        land=land,
        regional_info=info,
        gauges=g,
        swift_shifts=flow["reference"]["mean_shifts"],
        **compare(spec, mech, land, flow, g),
    )
    return s, data, folder


def draw(s, data, folder):
    from matplotlib.figure import Figure
    from matplotlib.colors import LightSource, LinearSegmentedColormap
    from matplotlib.patches import Rectangle

    paper, ink, green, amber, blue = (
        "#f8f6ee",
        "#143b36",
        "#12634b",
        "#c36a32",
        "#34778a",
    )
    fig = Figure(figsize=(15, 10), facecolor=paper)

    def note(x, y, t, size=11, bold=False, color=ink):
        fig.text(
            x, y, t, fontsize=size, weight="bold" if bold else "normal", color=color
        )

    scenarios = data["scenarios"]
    w = scenarios["working"]
    wide = scenarios["wider"]
    note(0.045, 0.932, "Riverwood    /    Can the village export lumber?", 24, True)
    note(
        0.045,
        0.89,
        "Annual trial for 74 residents     •     18 occupied properties     •     Local heat, repairs and building timber take priority",
        12,
    )
    note(0.045, 0.825, "01    Where timber might come from", 15, True)
    z, origin, _, patches = s.plot["region"]
    water, masks, mills = s.plot["wood"]
    step = s.factor * sk.STEP
    rgb = LightSource(azdeg=320, altdeg=44).shade(
        z,
        dx=step,
        dy=step,
        cmap=LinearSegmentedColormap.from_list(
            "hills", ["#d7ddcd", "#c8c5ad", "#d6caba"]
        ),
        blend_mode="soft",
    )
    for mask, col in [
        (masks["wider"], [0.86, 0.54, 0.26]),
        (masks["working"], [0.06, 0.38, 0.26]),
        (np.logical_or.reduce(list(patches.values())), [0.41, 0.57, 0.69]),
        (water, [0.13, 0.38, 0.48]),
    ]:
        rgb[mask, :3] = 0.14 * rgb[mask, :3] + 0.86 * np.array(col)
    millxy = s.point(s.cfg["mill"]["building"])
    x, y = (origin - millxy) * s.factor
    ax = fig.add_axes([0.043, 0.215, 0.46, 0.58])
    ax.imshow(
        rgb,
        extent=[
            x - step / 2,
            x + step * (z.shape[1] - 0.5),
            y - step * (z.shape[0] - 0.5),
            y + step / 2,
        ],
    )
    ax.set(xlim=(-2280, 2280), ylim=(-2040, 2040))
    ax.set_axis_off()
    x0, y0 = (s.meta["origin_nw_game_xy"] - millxy) * s.factor
    ax.add_patch(
        Rectangle(
            (x0, y0 - (s.z.shape[0] - 1) * step),
            (s.z.shape[1] - 1) * step,
            (s.z.shape[0] - 1) * step,
            fill=False,
            edgecolor=ink,
            lw=1.5,
            ls="--",
        )
    )

    def tag(pt, text, offset):
        ax.scatter(*pt, color=ink, s=40, ec=paper)
        ax.annotate(
            text,
            pt,
            xytext=offset,
            textcoords="offset points",
            ha="center",
            color="white",
            fontsize=9,
            weight="bold",
            bbox=dict(fc=ink, ec="none", boxstyle="round,pad=.32"),
            arrowprops=dict(arrowstyle="-", color=ink),
        )

    tag((0, 0), "Riverwood", (5, 35))
    for pt in mills:
        q = (pt - millxy) * s.factor
        if abs(q[0]) < 2100 and abs(q[1]) < 1700:
            tag(q, "Other mill", (-15 if q[0] > 0 else 32, -26))
    ax.plot([-1930, -1430], [-1690, -1690], color=ink, lw=3)
    ax.text(-1930, -1610, "500 m", weight="bold", color=ink)
    note(0.048, 0.172, f"Green    {w['ha']:.1f} ha working screen", 11, True, green)
    note(0.26, 0.172, f"With orange    {wide['ha']:.1f} ha", 11, True, amber)
    note(
        0.048,
        0.136,
        "Blue    Water and spring areas      Dashed    Original survey      North up",
        9.8,
    )
    note(0.55, 0.825, "02    Wood available versus local use", 15, True)

    def bars(rect, rows, target):
        a = fig.add_axes(rect, facecolor=paper)
        top = max(target, max(v for _, v, _ in rows)) * 1.16
        for i, (key, val, col) in enumerate(rows):
            a.barh(i, val, color=col, height=0.56)
            a.text(
                -top * 0.026, i, key, ha="right", va="center", color=ink, fontsize=10
            )
            inside = val < target and target - val < top * 0.19
            a.text(
                val + top * (-0.018 if inside else 0.018),
                i,
                f"{val:.1f}",
                va="center",
                size=10,
                weight="bold",
                ha="right" if inside else "left",
                color="white" if inside else ink,
            )
        a.axvline(target, ls="--", lw=1.4, color=ink, zorder=0)
        a.set(xlim=(0, top), ylim=(len(rows) - 0.5, -0.5))
        a.set_axis_off()

    bars(
        [0.69, 0.612, 0.27, 0.165],
        [
            (k, scenarios[v]["available_m3"], c)
            for k, v, c in [
                ("Strict", "strict", blue),
                ("Working", "working", green),
                ("Wider", "wider", amber),
            ]
        ],
        w["local_wood_m3"],
    )
    note(
        0.55,
        0.567,
        f"Dashed    {w['local_wood_m3']:.1f} m³ of usable wood needed before exports",
        10,
        True,
    )
    note(0.55, 0.488, "03    Can the mill cut enough boards?", 15, True)
    bars(
        [0.69, 0.24, 0.27, 0.218],
        [
            (k, scenarios[v]["potential_boards_m3"], c)
            for k, v, c in [
                ("C6   /   regular", "wider", green),
                ("C6   /   faster", "fast", green),
                ("C6   /   faster + lag", "stored", amber),
                ("Maine   /   regular", "swift", blue),
            ]
        ],
        w["local_boards_m3"],
    )
    note(
        0.55,
        0.192,
        f"Dashed    {w['local_boards_m3']:.1f} m³ local sawn requirement",
        10,
        True,
    )
    note(
        0.55, 0.153, "C6 is a small Swedish stream below a lake. The lag trial adds", 10
    )
    note(
        0.55,
        0.128,
        "14 days of smoothing. Faster feed assumes twice the cutting rate.",
        10,
    )
    note(
        0.045,
        0.051,
        "Terrain and tree markers screen possible supply. Forest rights, age, real routes, mill power and market demand remain unverified.",
        10,
        True,
    )
    fig.savefig(folder / "woodland.png", dpi=117)


if __name__ == "__main__":
    survey, result, out = run(sys.argv[1])
    (out / "woodland.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    draw(survey, result, out)
    print("Saved woodland and production trials in", out)

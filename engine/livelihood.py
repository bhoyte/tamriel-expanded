"""Join regional supply screens, seasonal work, freight and settlement accounts."""

from copy import deepcopy
import datetime as dt
import json
import math
import sys

import numpy as np
from engine import food, woodland
from engine.adapters import skyrim as sk
from engine.schema import load_yaml

MONTH = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])


def network(s):
    cfg = s.spec["livelihood"]
    land = s.spec["provisioning"]["land"]
    cap = s.spec["infrastructure"]["freight"]["max_cart_grade_pct"] / 100
    z, o, *_ = s.plot["region"]
    refs, cells = s.plot["regional_context"]
    clear, gentle, _ = s.plot["farmland"]
    distance = s.plot["farm"][0]
    _, path, _, road = s.plot["approaches"]["far"]
    step = sk.STEP * s.factor
    ha = step**2 / 10000
    col, row = np.meshgrid(
        o[0] + np.arange(z.shape[1]) * sk.STEP, o[1] - np.arange(z.shape[0]) * sk.STEP
    )
    nearest = np.full(z.shape, np.inf)
    owner = np.zeros(z.shape, int)
    nodes = {}
    for i, (name, (label, ref)) in enumerate(cfg["suppliers"].items(), 1):
        (cell,) = [c for c in cells if c["name"] == label]
        if ref:
            (r,) = [
                r
                for r in refs
                if r["form_id"] == ref and not r["disabled"] and not r["enable_parent"]
            ]
            if list(r["cell"]) != cell["cell"] or r["name"] != "FarmhouseWindMillWR":
                raise ValueError("Market anchor mismatch")
            xy = np.array(r["game_xyz"][:2])
        else:
            xy = (np.array(cell["cell"]) + 0.5) * sk.CELL
        d = np.hypot(col - xy[0], row - xy[1]) * s.factor
        if (
            min(d[0].min(), d[-1].min(), d[:, 0].min(), d[:, -1].min())
            <= land["windmill_radius_m"]
        ):
            raise ValueError("Clipped farm search")
        owner[d < nearest] = i
        nearest = np.minimum(nearest, d)
        elevation = z[np.unravel_index(d.argmin(), d.shape)]
        rise = road[-1] - elevation
        direct = float(np.linalg.norm(path[-1] - xy) * s.factor)
        nodes[name] = dict(
            cell=cell["cell"],
            form_id=ref,
            xy=xy.tolist(),
            rise_m=float(rise),
            direct_m=direct,
            minimum_run_m=float(max(direct, abs(rise) / cap)),
            direct_grade_pct=float(100 * abs(rise) / direct),
        )
    district = (nearest <= land["windmill_radius_m"]) & (
        distance > land["local_radius_m"]
    )
    fields = woodland.patch_filter(district & gentle & clear, ha, land["field_min_ha"])
    for i, node in enumerate(nodes.values(), 1):
        node["ha"] = float((fields & (owner == i)).sum() * ha)
    s.plot["supply"] = fields
    broader = woodland.patch_filter(
        clear & gentle & (distance > land["local_radius_m"]), ha, land["field_min_ha"]
    )
    return dict(
        all_screened_ha=float(broader.sum() * ha),
        cells=len(cells),
        refs=len(refs),
        nodes=nodes,
        ha=float(fields.sum() * ha),
        before_exclusions_ha=float((district & gentle).sum() * ha),
    )


def sources(spec, row, land):
    a = spec["livelihood"]["produce"]
    p = spec["provisioning"]

    harvest = row["harvest"]

    # Gross sold fractions include seed in the denominator. Do not deduct it twice.
    def market_yield(gross, seed, sold):
        gross *= harvest
        return min(gross - seed, gross * sold)

    wheat = market_yield(
        p["land"]["wheat_gross_kg_ha"], p["land"]["seed_kg_ha"], a["wheat_gross_sold"]
    )
    oats = market_yield(
        a["oats_gross_kg_ha"], a["oats_seed_kg_ha"], a["oats_gross_sold"]
    )
    pulse = (
        harvest
        * a["pulse_net_hl_ha"]
        * 100
        / a["bushel_l"]
        * p["traffic"]["peas_bushel_kg"]
        * a["pulse_net_sold"]
    )
    if min(wheat, oats, pulse) <= 0:
        return None
    kg = row["kg"]
    arable = dict(
        wheat=row["wheat_equivalent_kg"] / wheat,
        oats=kg["oats"] / oats,
        peas=kg["peas"] / pulse,
    )
    rotation = sum(arable.values()) / p["land"]["cropped_share"]
    other = dict(
        hay=kg["hay"] / (harvest * a["hay_kg_ha"] * a["hay_sold"]),
        vegetables=kg["vegetables"]
        / (harvest * p["land"]["vegetable_kg_ha"] * a["vegetable_sold"]),
    )
    total = rotation + sum(other.values())
    cows = {
        k: math.ceil(kg[k] * a["cows"] / (food.LB * a[k][0] * a[k][1]))
        for k in ("butter", "cheese")
    }
    return dict(
        sown_ha=arable,
        rotation_ha=rotation,
        other_ha=other,
        total_ha=total,
        missing_ha=max(0, total - land["ha"]),
        wheat_only_kg=land["ha"] * wheat * p["land"]["cropped_share"],
        cow_equivalents=cows,
        dairy_herd=max(cows.values()),
    )


def day(md):
    return dt.date.fromisoformat("2001-" + md).timetuple().tm_yday - 1


def delivery(spec, row, traffic):
    """Run April to March in a common year. Each cargo arrives before that day's use."""
    cfg = spec["livelihood"]["calendar"]
    opening = day(cfg["open_day"])
    opened = 365 - traffic["bulk_closed_days"]
    if not 0 < opened <= 365 or not 0 < traffic["buffer_days"]:
        raise ValueError("Invalid delivery calendar")
    when = np.arange(traffic["lots"]) * opened // traffic["lots"]
    if len(set(when)) != len(when):
        raise ValueError("Duplicate order date")
    days = (np.arange(365) + opening) % 365
    month = np.repeat(np.arange(12), MONTH)[days]
    open_days = np.bincount(month[:opened], minlength=12)
    orders = np.bincount(month[when], minlength=12)
    guests = (
        open_days * traffic["guests"][0] + (MONTH - open_days) * traffic["guests"][1]
    )
    if guests.sum() != row["guest_days"]:
        raise ValueError("Annual visitors changed")
    inventory = {}
    failed = {}
    extra = {}
    missing = cfg["lost_lot"] - 1
    if not 0 <= missing < len(when):
        raise ValueError("Invalid omitted order")
    for k, annual in row["kg"].items():
        buffer = row["initial_buffer"]["kg"][k]
        winter = buffer / traffic["buffer_days"]
        summer = (annual - winter * (365 - opened)) / opened
        balance = -np.where(np.arange(365) < opened, summer, winter)
        balance[when] += row["lot"]["kg"][k]
        stock = buffer + balance.cumsum()
        if abs(stock[-1] - buffer) > 1e-5 or stock.min() < -1e-5:
            raise ValueError("Unbalanced inventory")
        inventory[k] = [float(stock[np.where(month == i)[0][-1]]) for i in range(12)]
        balance[when[missing]] -= row["lot"]["kg"][k]
        extra[k] = float(max(0, -(buffer + balance.cumsum()).min()))
        below = np.where(buffer + balance.cumsum() < -1e-5)[0]
        if len(below):
            failed[k] = (
                dt.date(2001, 1, 1) + dt.timedelta(days=int(days[below[0]]))
            ).strftime("%m-%d")
    old = int(np.sum(when < (day(cfg["new_crop_day"]) - opening) % 365))
    contingency = food.carts(extra, traffic, row["prices"]["farm"])
    contingency["bill_d"] = contingency["freight_d"] + sum(
        m * row["prices"][k] for k, m in extra.items()
    )
    return dict(
        emergency_top_up=contingency,
        open_days=open_days.tolist(),
        orders=orders.tolist(),
        guests=guests.tolist(),
        month_end_kg=inventory,
        first_short_if_lost=failed,
        prior_crop_lots=old,
        prior_crop_wheat_kg=old * row["lot"]["kg"]["wheat"],
    )


def allocate(
    spec,
    row,
    wood,
    ship,
    shifts,
    produced,
    *,
    work="seasonal",
    home=None,
    workers=None,
    extra=0,
):
    """Pool equivalent days, give local tasks first call, then constrain paid absences."""
    cfg = spec["livelihood"]["calendar"]
    p = spec["provisioning"]
    trade = p["trade"]
    people = trade["labour_equivalents"] if workers is None else workers
    if not 0 < people <= spec["enlargement"]["target_population"]:
        raise ValueError("Invalid labour pool")
    hours = trade["hours_per_day"]
    roster = np.array(cfg["workdays"])
    if sum(roster) != trade["working_days"] or sum(cfg["winter_wood_pct"]) != 100:
        raise ValueError("Check roster and harvest calendar")
    saw = spec["woodland"]["saw"]
    hewn = wood["scenarios"][trade["production"]]
    log = wood["saw"]["log_m3"]
    stem = (
        hewn["fire_m3"]
        + hewn["kiln_m3"]
        + hewn["other_round_m3"]
        + produced
        / saw["boards_per_log"]
        * log
        * (1 - saw["usable_offcut_share_of_log"])
    )
    winter = np.array(cfg["winter_wood_pct"]) * stem / 100
    guests = np.array(ship["guests"])
    visits = guests * p["traffic"]["visiting_horses_per_guest"]
    mouths = MONTH * spec["enlargement"]["target_population"] + guests
    loads = np.array(ship["orders"]) * row["lot"]["loads"]
    if "monthly_arrivals" in ship:
        actual = np.asarray(ship["monthly_arrivals"])
        if (
            actual.shape != loads.shape
            or actual.sum() != loads.sum()
            or (actual < 0).any()
        ):
            raise ValueError("Arrival calendar changed total loads")
        loads = actual
    forge = spec["woodland"]["demand"]["forge_days"]
    local = dict(
        home=MONTH
        * spec["enlargement"]["target_households"]
        * (home or cfg["home_hours_per_premise_day"])
        / hours,
        inn_team=MONTH
        * (cfg["inn_and_store_hours_day"] + cfg["resident_team_hours_day"])
        / hours,
        visiting=(guests * trade["guest_hours"] + visits * trade["visitor_horse_hours"])
        / hours,
        grinding=mouths * row["quern_days"] / row["person_days"],
        forge=np.full(12, forge / 12),
        forestry=winter
        * (cfg["harvest_worker_days_m3"] + cfg["splitting_handling_days_m3"]),
        mill=np.array(shifts)
        * cfg["mill_crew"]
        * spec["seasonal"]["operation"]["shift_hours"]
        / hours,
        kiln_hewing=np.array(cfg["kiln_and_hewing_days"]),
        gardens=np.array(cfg["garden_preserving_days"]),
        maintenance=np.array(cfg["works_days"]),
        deliveries=loads * cfg["handling_hours_load"] / hours,
    )
    used = np.ceil(sum(local.values()) - 1e-8).astype(int)
    horse = winter * cfg["harvest_horse_days_m3"]
    free = roster * people - used
    crew = min(people, p["tests"]["contract"]["crew"])
    if work == "all_year":
        offers = roster
    elif work == "road":
        offers = np.minimum(roster, np.array(ship["open_days"]))
    elif work == "seasonal":
        offers = np.array(cfg["forest_hire_days"]) + cfg["harvest_hire_days"]
        idx = np.array(cfg["additional_months"]) - 1
        if offers[idx].any():
            raise ValueError("Duplicate hiring season")
        offers[idx] = extra
    elif work == "forest":
        offers = np.array(cfg["forest_hire_days"])
    else:
        raise ValueError("Unknown hiring calendar")
    capacity = np.minimum(np.maximum(0, free), crew * np.minimum(roster, offers))
    target = min(int(capacity.sum()), crew * trade["days_per_worker"])
    # Spread capped contracts proportionally, preserving whole days by largest remainders.
    quota = target * capacity / max(1, int(capacity.sum()))
    away = np.floor(quota).astype(int)
    away[np.argsort(away - quota)[: target - int(away.sum())]] += 1
    return dict(
        tasks={k: v.tolist() for k, v in local.items()},
        monthly_local=used.tolist(),
        labour_days=(roster * people).tolist(),
        paid_days=away.tolist(),
        uncapped_days=capacity.tolist(),
        local_shortfall=np.maximum(-free, 0).tolist(),
        free_days=free.tolist(),
        horse_days=horse.tolist(),
        horse_shortfall=np.maximum(
            0, horse - roster * p["traffic"]["resident_horses"]
        ).tolist(),
        harvest_m3=float(stem),
        wood_gap_m3=max(0, stem - hewn["available_m3"]),
        total_paid=target,
        unused_days=int((free - away).sum()),
        local_total=int(used.sum()),
    )


def account(spec, row, ship, labour, tariff, stable):
    ratio = spec["provisioning"]["traffic"]["visiting_horses_per_guest"]
    receipts = row["receipts_d"]
    order = np.array(ship["orders"]) * row["lot"]["bill_d"]
    inn = np.array(ship["guests"]) * (tariff + stable * ratio)
    external = np.array(labour["paid_days"]) * row["net_day_d"]
    earnings = inn + external + receipts["repair"] / 12
    # Initial stores bought separately. Pay for loads before that month's income.
    start = (
        dt.date.fromisoformat(
            "2001-" + spec["livelihood"]["calendar"]["open_day"]
        ).month
        - 1
    )
    prepay = np.cumsum(np.roll(earnings - order, -start)) - np.roll(earnings, -start)
    balance = float(earnings.sum() - order.sum())
    if abs(balance - (labour["total_paid"] * row["net_day_d"] - row["gap_d"])) > 1e-5:
        raise ValueError("Seasonal ledger drift")
    net = max(0, -balance)
    price = row["prices"]["wheat"]
    return dict(
        month_income_d=earnings.tolist(),
        month_outlay_d=order.tolist(),
        net_d=balance,
        opening_d=float(row["initial_buffer"]["bill_d"] - min(0, prepay.min())),
        paid_days_short=max(0, row["paid_days_needed"] - labour["total_paid"]),
        transfer_wheat_kg=net / price,
        required_net_d_per_day=row["gap_d"] / labour["total_paid"]
        if labour["total_paid"]
        else None,
    )


def compare(spec, wood, land, garden):
    p = spec["provisioning"]
    cfg = spec["livelihood"]
    cal = cfg["calendar"]
    trade = p["trade"]
    g, t = trade["gauge"], trade["timing"]
    first = spec["woodland"]["gauges"][g][1]
    shifts = wood["gauges"][g][t]["monthly_shifts"]
    stream = wood["annual"][g][t][trade["production"]]["start_empty"]
    shifts = woodland.scheduled_shifts(shifts, stream)
    cases = {}
    for name, options in cfg["tests"].items():
        settings = {**p["tests"].get(options["food"], {})}
        scenario = spec
        if options.get("dairy"):
            scenario = deepcopy(spec)
            for k, v in cfg["produce"]["alternate_dairy_g"].items():
                scenario["provisioning"]["diet"]["basket"][k][0] = v
        if options.get("ceiling"):
            settings["stable"] = cal["high_stable_d"]
        if options.get("farm_only"):
            scenario = deepcopy(scenario)
            scenario["provisioning"]["trade"]["external_craft_share"] = 0
        row = food.year(scenario, garden, **settings)
        traffic = {**p["traffic"], **settings.get("road", {})}
        ship = delivery(spec, row, traffic)
        records = []
        for i, (monthly, production) in enumerate(zip(shifts, stream, strict=True)):
            labour = allocate(
                spec,
                row,
                wood,
                ship,
                monthly,
                production["produced"],
                work=options.get("work", "seasonal"),
                home=cal["home_high_hours"] if options.get("care") else None,
                workers=options.get("workers"),
                extra=options.get("additional_days", 0),
            )
            cash = account(
                spec,
                row,
                ship,
                labour,
                settings.get("tariff", trade["guest_pence"]),
                settings.get("stable", 0),
            )
            records.append(
                dict(
                    year=first + i,
                    shifts=monthly,
                    boards_short=production["unfilled"],
                    **labour,
                    **cash,
                )
            )
        cases[name] = dict(
            kg=row["kg"],
            menu=row["menu"],
            imports_t=row["inbound_t"],
            total_d=row["total_d"],
            need_days=row["paid_days_needed"],
            loads=row["loads"],
            receipts=row["receipts_d"],
            delivery=ship,
            years=records,
            source=sources(scenario, row, land),
        )
    return cases


def draw(s, data, folder, filename):
    from matplotlib.figure import Figure
    from matplotlib.colors import LightSource
    from matplotlib.patches import Circle
    from matplotlib import patheffects
    import calendar

    paper, ink, green, amber, blue = (
        "#faf8ef",
        "#203235",
        "#126a60",
        "#b84a29",
        "#2b5976",
    )
    fig = Figure(figsize=(13.6, 10), dpi=120, facecolor=paper)

    def note(x, y, label, size=11, color=ink, bold=False):
        fig.text(
            x, y, label, color=color, size=size, weight="bold" if bold else "normal"
        )

    cases = data["cases"]
    case = cases["seasonal"]
    r = case["years"][0]
    note(
        0.055,
        0.933,
        s.spec["meta"]["display_name"] + "    /    The working year",
        24,
        bold=True,
    )
    note(
        0.055,
        0.892,
        f"{data['residents']} residents    /    Busy inn, two-penny stable fee    /    {r['year']} flow replay    /    No board sales credited",
        12,
    )
    note(0.055, 0.827, "Where the work falls", 15, bold=True)
    note(0.055, 0.795, "Equivalent workdays per month", 10)
    ax = fig.add_axes([0.087, 0.535, 0.505, 0.216], facecolor=paper)
    x = np.arange(12)
    bottom = np.zeros(12)
    for key, col in [("monthly_local", green), ("paid_days", blue), (None, "#deddd4")]:
        v = r[key] if key else np.array(r["labour_days"]) - bottom
        ax.bar(x, v, bottom=bottom, color=col, width=0.74)
        bottom += v
    ax.spines[:].set_visible(False)
    ax.set_xticks(x, [calendar.month_abbr[m] for m in range(1, 13)])
    ax.set_yticks([0, 200, 400, 600, 800])
    ax.tick_params(length=0, colors=ink)
    note(0.078, 0.481, "■  Local duties", 11, green, True)
    note(0.225, 0.481, "■  Outside pay", 11, blue, True)
    note(0.377, 0.481, "□  No paid work assigned", 11, ink)
    note(0.65, 0.827, "Can wages cover the balance?", 14, bold=True)
    note(
        0.65,
        0.79,
        f"{case['need_days']:,} paid days needed after inn and forge income",
        10,
    )
    for i, (label, k) in enumerate(
        [
            ("Forest work", "forest_only"),
            ("Forest and harvest", "seasonal"),
            ("Open road every workday", "road"),
            ("Seasonal plus six months of contracts", "add16"),
            ("Full contract across seasons", "flexible"),
        ]
    ):
        y = 0.74 - 0.057 * i
        rec = cases[k]["years"][0]
        note(0.65, y, label, 10.6, bold=True)
        note(0.65, y - 0.027, f"{rec['total_paid']:,} paid days", 10)
        note(
            0.815,
            y - 0.027,
            f"{rec['net_d']:+,.0f} d  /  year",
            10,
            amber if rec["net_d"] < 0 else green,
            True,
        )
    note(0.055, 0.412, "Five possible supply districts", 15, bold=True)
    left = fig.add_axes([0.055, 0.083, 0.55, 0.303])
    z, origin, *_ = s.plot["region"]
    step = s.factor * sk.STEP
    origin_m = origin * s.factor
    water = s.plot["wood"][0]
    rgb = np.zeros((*z.shape, 3)) + [0.91, 0.89, 0.82]
    rgb *= (0.62 + 0.54 * LightSource(315, 40).hillshade(z, dx=step, dy=step))[
        ..., None
    ]
    rgb[water] = [0.42, 0.64, 0.75]
    rgb[s.plot["supply"]] = [0.73, 0.25, 0.08]
    x0, y0 = origin_m
    left.imshow(
        np.clip(rgb, 0, 1),
        extent=(
            x0 - step / 2,
            x0 + (z.shape[1] - 0.5) * step,
            y0 - (z.shape[0] - 0.5) * step,
            y0 + step / 2,
        ),
    )
    points = {k: np.array(v["xy"]) * s.factor for k, v in data["land"]["nodes"].items()}
    points[s.spec["meta"]["display_name"]] = s.plot["farm"][2] * s.factor
    for i, (name, pt) in enumerate(points.items()):
        if i < len(points) - 1:
            left.add_patch(
                Circle(
                    pt,
                    s.spec["provisioning"]["land"]["windmill_radius_m"],
                    fill=False,
                    edgecolor=green,
                    alpha=0.55,
                    ls="--",
                )
            )
        left.plot(*pt, "o", color=ink, ms=5)
        offset = {0: (-52, -10), 1: (7, -8)}.get(i, (6, 6))
        tag = left.annotate(
            name,
            pt,
            xytext=offset,
            textcoords="offset points",
            size=9,
            color=ink,
            weight="bold",
        )
        tag.set_path_effects([patheffects.withStroke(linewidth=2.5, foreground=paper)])
    left.plot([-3240, -2240], [-1530, -1530], color=ink, lw=2.5)
    left.text(-3240, -1400, "1 km", color=ink)
    left.text(-3370, 1260, "N ↑", color=ink, weight="bold")
    left.set(xlim=(-3520, 2470), ylim=(-1800, 1650))
    left.axis("off")
    note(
        0.055,
        0.042,
        "Red areas pass the field screen. Circles overlap, each parcel counts once.",
        10,
        amber,
    )
    note(0.65, 0.412, "Food still needs a wider market", 14, bold=True)
    for i, (val, desc) in enumerate(
        [
            (f"{data['land']['ha']:.1f} ha", "possible fields around the five centres"),
            (
                f"{case['source']['total_ha']:.0f} ha",
                "crop and hay area at trial sale shares",
            ),
            (
                f"{case['delivery']['prior_crop_wheat_kg'] / 1000:.1f} t",
                "wheat due before September",
            ),
            (
                f"{case['source']['dairy_herd']:,} cows",
                "dairy comparison, pasture additional",
            ),
        ]
    ):
        note(0.65, 0.351 - i * 0.076, val, 15, green, True)
        note(0.65, 0.322 - i * 0.076, desc, 10)
    note(
        0.65,
        0.042,
        "Trial only. No verified route or employment agreement.",
        9.2,
        amber,
    )
    fig.savefig(folder / filename)


def run(city):
    folder = sk.ROOT / "pipeline/cities" / city
    spec = load_yaml(sk.ROOT / "cities" / city / "city.yaml")
    s, wood, _ = woodland.run(city, region=spec["livelihood"]["region"])
    gardens = food.farmland(s)
    land = network(s)
    from engine.options import study_cases

    data = dict(land=land, gardens=gardens, stages={})
    for pop, (case, workers) in study_cases(spec).items():
        trial = wood["stages"][pop]
        cases = compare(
            case, {**trial, "gauges": wood["gauges"]}, land, gardens["garden_ha"]
        )
        row = dict(residents=int(pop), main=trial["main"], workers=workers, cases=cases)
        data["stages"][pop] = row
        if row["main"]:
            draw(
                s, {**data, **row}, folder, woodland.chart_name("livelihood", spec, pop)
            )
        print(pop, workers, cases["seasonal"]["need_days"])
    (folder / "livelihood.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return data


if __name__ == "__main__":
    run(sys.argv[1])

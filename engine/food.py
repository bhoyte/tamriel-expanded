"""Land, ration, cart and external purchasing power screens for a mill settlement."""

import json
import math
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
from engine import woodland
from engine.adapters import skyrim as sk
from engine.hydrology import bridge, distribution

LB = 0.45359  # Clark workbook
VEG = ("potato", "cabbage", "leek")


def roofs(spec, buildings):
    """Estimate equivalent ordering area of two simple roof planes per premise."""
    cfg = spec["provisioning"]["roofs"]
    ids = {
        x["id"]
        for x in spec["atlas"]["landmarks"]
        if x.get("footprint") and x["what"] != "mill"
    }
    retained = {b["id"]: b for b in buildings if b["id"] in ids}
    if retained.keys() != ids:
        raise ValueError("Incomplete survey of thatched premises")

    def area(walls, pitch):
        length, width = sorted(walls, reverse=True)
        if not (0 < pitch < 90 and width > 0):
            raise ValueError("Invalid roof geometry")
        return (
            2
            * length
            * (width / (2 * math.cos(math.radians(pitch))) + cfg["extra_rafter_m"])
        )

    old = sum(area(b["walls_m"], b["roof_deg"][1]) for b in retained.values())
    new = area(cfg["new_walls_m"], cfg["new_pitch_deg"])
    results = {}
    for homes in spec["enlargement"]["population_range"]["homes"]:
        added = (homes - len(retained)) * new
        total = old + added
        straw = total * cfg["straw_kg_m2"] / 1000
        bundles = [math.ceil(total * rate) for rate in cfg["reed_bundles_m2"]]
        annual = [n / cfg["reed_years"] for n in bundles]
        results[str(homes)] = dict(
            order_m2=total,
            added_m2=added,
            retained_m2=old,
            new_straw_t=added * cfg["straw_kg_m2"] / 1000,
            full_straw_t=straw,
            straw_t_year=straw / cfg["straw_years"],
            full_reed_bundles=bundles,
            reed_bundles_year=annual,
            cut_ha_year=[
                n / rate
                for n, rate in zip(
                    annual, reversed(cfg["reed_bundles_ha"]), strict=True
                )
            ],
        )
    return results


def roof_report(city):
    from engine.schema import load_yaml

    spec = load_yaml(sk.ROOT / "cities" / city / "city.yaml")
    survey = sk.ROOT / "pipeline/cities" / city / "atlas/data/buildings.json"
    buildings = json.loads(survey.read_text(encoding="utf8"))["buildings"]
    return roofs(spec, buildings)


def farmland(s):
    cfg = s.spec["provisioning"]["land"]
    access = s.spec["woodland"]["access"]
    z, origin, _, patches = s.plot["region"]
    water, forest, _ = s.plot["wood"]
    refs = [
        r
        for r in s.plot["regional_context"][0]
        if not r["disabled"] and not r["enable_parent"]
    ]
    step = sk.STEP * s.factor
    ha = step**2 / 10000
    centre = s.point(s.cfg["mill"]["building"])

    def distance(pts):
        pts = np.asarray(pts)
        col, row = np.rint((pts - origin) / [sk.STEP, -sk.STEP]).astype(int).T
        free = np.ones_like(z, bool)
        free[row, col] = False
        return distance_transform_edt(free) * step

    def objects(prefix):
        return [r["game_xyz"][:2] for r in refs if r["name"].startswith(prefix)]

    def metres(pts):
        return np.linalg.norm(np.asarray(pts) - centre, axis=1) * s.factor

    counts = {}
    for name in (
        "TreeFloraPotatoPlant01",
        "TreeFloraCabbage01",
        "TreeFloraLeek01",
        "TreeFloraWheat01",
    ):
        pts = [r["game_xyz"][:2] for r in refs if r["name"] == name]
        counts[name] = int((metres(pts) <= cfg["marker_radius_m"]).sum()) if pts else 0
    windmills = objects("FarmhouseWindMillWR")
    distribution(s)
    bridge(s)
    works = np.vstack(
        [
            *s.plot["sites"],
            s.plot["tank"],
            *s.plot["feeds"],
            *[p[0] for p in s.plot["routes"].values()],
            *[p[1] for p in s.plot["approaches"].values()],
        ]
    )
    d = distance([centre])
    roads = distance(
        objects(("RoadStraight", "RoadCurve", "RoadSCurve", "Road3way", "Road4way"))
    )
    slope = 100 * np.hypot(
        *np.gradient(gaussian_filter(z, access["slope_smoothing_m"] / step), step)
    )
    near = (d <= cfg["local_radius_m"]) & (d > cfg["core_m"])
    protected = np.logical_or.reduce(list(patches.values()))
    keep = (
        (distance_transform_edt(~water) * step > access["water_buffer_m"])
        & (distance_transform_edt(~protected) * step > access["source_buffer_m"])
        & (distance(works) > cfg["works_buffer_m"])
        & (roads > access["road_buffer_m"])
        & (roads <= cfg["road_reach_m"])
        & (
            distance(
                objects(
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
            > cfg["structure_buffer_m"]
        )
    )
    open_land = (
        keep
        & ~np.logical_or.reduce(list(forest.values()))
        & (distance(objects("TreePineForest")) > cfg["pine_buffer_m"])
    )
    garden = woodland.patch_filter(
        near & open_land & (slope <= cfg["garden_grade_pct"]), ha, cfg["garden_min_ha"]
    )
    gentle = slope <= cfg["grain_grade_pct"]
    fields = woodland.patch_filter(near & open_land & gentle, ha, cfg["field_min_ha"])
    belt = (distance(windmills) <= cfg["windmill_radius_m"]) & (
        d > cfg["local_radius_m"]
    )
    market = woodland.patch_filter(belt & open_land & gentle, ha, cfg["field_min_ha"])
    s.plot["farm"] = (d, garden, centre, windmills, market)
    s.plot["farmland"] = (open_land, gentle, roads)
    return dict(
        markers=counts,
        windmill_distance_m=sorted(metres(windmills).tolist()),
        garden_ha=float(garden.sum() * ha),
        alternative_fields_ha=float(fields.sum() * ha),
        market_fields_ha=float(market.sum() * ha),
        gentle_before_exclusions_ha=float((near & gentle).sum() * ha),
        forest_overlap_ha=float((garden & forest["wider"]).sum() * ha),
    )


def ration(diet, kcal):
    basket = diet["basket"]
    grams = {k: v[0] for k, v in basket.items() if k != "wheat"}
    gap = kcal - sum(g * basket[k][1] / 100 for k, g in grams.items())
    if gap <= 0:
        raise ValueError("Fixed foods exceed energy target")
    grams["wheat"] = 100 * gap / basket["wheat"][1]
    energy, protein, fat = [
        sum(g * basket[k][i] / 100 for k, g in grams.items()) for i in (1, 2, 3)
    ]
    return dict(
        edible_g=grams,
        kcal=energy,
        protein_g=protein,
        fat_g=fat,
        protein_pct=400 * protein / energy,
        fat_pct=900 * fat / energy,
    )


def prices(t, quoted):
    # Eight bushels per quarter. Keep freight and commodity weights consistent.
    p = dict(quoted)
    for k in ("wheat", "oats"):
        p[k] *= 12 * 8 / (t[k + "_quarter_lb"] * LB)
    p["peas"] *= 12 / t["peas_bushel_kg"]
    p["hay"] *= 12 / 1016
    p["salt"] /= 50.802
    for k in ("butter", "cheese", "iron"):
        p[k] /= LB
    p["vegetables"] = p["peas"]  # proxy only
    return p


def carts(kg, t, farm):
    hay = kg["hay"]
    dense = sum(v for k, v in kg.items() if k != "hay")
    per_kg = (
        t["paid_miles"]
        * t["pence_per_wheat_quarter_mile"]
        / (t["wheat_quarter_lb"] * LB)
    )
    trips = 0
    cost = 0
    for mass, limit in [(hay, t["hay_payload_kg"]), (dense, t["payload_kg"])]:
        n = math.ceil(mass / limit)
        trips += n
        cost += max(mass * per_kg, n * farm * t["minimum_farm_days_per_load"])
    return dict(kg=kg, loads=trips, freight_d=cost)


def year(spec, garden_ha, **change):
    cfg = spec["provisioning"]
    d, a, trade = (cfg[k] for k in ("diet", "land", "trade"))
    t = {**cfg["traffic"], **change.get("road", {})}
    pop = spec["enlargement"]["target_population"]
    p = prices(t, trade["prices"][change.get("period", "late")])
    for k in ("wheat", "peas", "vegetables", "oats", "hay"):
        p[k] *= change.get("crop_price", 1)
    closed = t["bulk_closed_days"]
    opened = 365 - closed
    go, gc = t["guests"]
    nights = opened * go + closed * gc
    mouths = pop * 365 + nights
    menu = ration(d, change.get("kcal", d["kcal"]))
    g = menu["edible_g"]
    vegetables = sum(g[k] for k in VEG) / 1000 / d["vegetable_retained"]
    local = min(
        mouths * vegetables,
        garden_ha
        * a["planted_share"]
        * a["vegetable_kg_ha"]
        * change.get("harvest", 1),
    )
    horses = t["resident_horses"]
    visitors = t["visiting_horses_per_guest"]
    milled = change.get("milled", False)
    recovery = d["meal_recovery"]
    if milled:
        p["meal"] = p["wheat"] * (1 + trade["milling_premium"]) / recovery

    def demand(days, guests):
        people = days * (pop + guests)
        kg = {
            k: g[k] * people / 1000 / d["retained"]
            for k in ("peas", "butter", "cheese")
        }
        meal = people * g["wheat"] / 1000 / d["retained"]
        kg["wheat"] = people * d["brew_grain_g_day"] / 1000 / d["retained"]
        if milled:
            kg["meal"] = meal
        else:
            kg["wheat"] += meal / recovery
        kg["vegetables"] = people * max(0, vegetables - local / mouths)
        kg["salt"] = people * d["salt_g_day"] / 1000
        kg["iron"] = days * trade["iron_kg"] / 365
        for i, k in enumerate(("oats", "hay")):
            kg[k] = (
                days
                * (
                    horses * t["resident_oats_hay_kg"][i]
                    + guests * visitors * t["visitor_oats_hay_kg"][i]
                )
                / d["retained"]
            )
        return kg

    def combine(*rows):
        return {k: sum(row[k] for row in rows) for k in rows[0]}

    def bill(kg):
        lot = carts(kg, t, p["farm"])
        lot["bill_d"] = lot["freight_d"] + sum(q * p[k] for k, q in kg.items())
        return lot

    # Equal call-offs over the open season. Each lot includes a slice of winter stores.
    kg = combine(demand(opened, go), demand(closed, gc))
    n = t["lots"]
    shipment = bill({k: v / n for k, v in kg.items()})
    reserve = bill(demand(t["buffer_days"], gc))
    winter = combine(demand(closed, gc), reserve["kg"])
    peak = combine(winter, demand(opened / n, go))
    total = shipment["bill_d"] * n
    repairs = trade["outside_repair_days"]
    if repairs > spec["woodland"]["demand"]["forge_days"]:
        raise ValueError("Outside work exceeds forge calendar")
    receipts = dict(
        inn=nights * change.get("tariff", trade["guest_pence"]),
        stable=nights * visitors * change.get("stable", 0),
        repair=repairs * p["craft"],
    )
    gap = total - sum(receipts.values())
    craft = trade["external_craft_share"]
    wage = ((1 - craft) * p["farm"] + craft * p["craft"]) * trade["external_retained"]
    quern_days = (
        0
        if milled
        else mouths
        * g["wheat"]
        / 1000
        / change.get("quern", trade["quern_kg_hour"])
        / trade["hours_per_day"]
    )
    service_days = (
        nights
        * (trade["guest_hours"] + visitors * trade["visitor_horse_hours"])
        / trade["hours_per_day"]
    )
    capacity = (
        trade["labour_equivalents"] * trade["working_days"]
        - trade["local_days"]
        - math.ceil(quern_days + service_days)
    )
    if capacity < 0:
        raise ValueError("Local labour exceeds available days")
    crew = min(
        capacity,
        change.get("crew", trade["trial_crew"]) * min(opened, trade["days_per_worker"]),
    )
    need = max(0, math.ceil(gap / wage))
    farm_net = a["wheat_gross_kg_ha"] * change.get("harvest", 1) - a["seed_kg_ha"]
    # Trial wages and repair fees settled at the end of each open-road interval.
    # Start with the buffer already bought and no other stores.
    daily_income = (crew * wage + receipts["repair"]) / opened + go * (
        change.get("tariff", trade["guest_pence"]) + visitors * change.get("stable", 0)
    )
    wheat_equivalent = kg["wheat"] + kg.get("meal", 0) / recovery
    float_d = max(
        (i + 1) * shipment["bill_d"] - i * daily_income * opened / n for i in range(n)
    )
    return dict(
        harvest=change.get("harvest", 1),
        menu=menu,
        person_days=mouths,
        guest_days=nights,
        quern_days=quern_days,
        guest_service_days=service_days,
        wheat_equivalent_kg=wheat_equivalent,
        winter_meal_m3=winter.get("meal", 0) / t["meal_bulk_kg_m3"],
        horse_days=horses * 365 + nights * visitors,
        winter_wheat_m3=winter["wheat"] / t["wheat_bulk_kg_m3"],
        winter_hay_m3=winter["hay"] / t["hay_bulk_kg_m3"],
        garden_gross_kg=local,
        garden_share=local / (mouths * vegetables),
        local_kcal_pct=100
        * local
        / (mouths * vegetables)
        * sum(g[k] * d["basket"][k][1] / 100 for k in VEG)
        / menu["kcal"],
        wheat_sown_ha=wheat_equivalent / farm_net if farm_net > 0 else None,
        wheat_rotation_ha=wheat_equivalent / farm_net / a["cropped_share"]
        if farm_net > 0
        else None,
        kg=kg,
        inbound_t=sum(kg.values()) / 1000,
        lot=shipment,
        loads=n * shipment["loads"],
        winter_kg=winter,
        peak_kg=peak,
        initial_buffer=reserve,
        prices=p,
        cost_d={k: p[k] * v for k, v in kg.items()},
        freight_d=shipment["freight_d"] * n,
        total_d=total,
        receipts_d=receipts,
        gap_d=gap,
        net_day_d=wage,
        paid_days_needed=need,
        crew_needed=math.ceil(need / min(opened, trade["days_per_worker"])),
        available_days=capacity,
        trial_days=crew,
        trial_balance_d=crew * wage - gap,
        full_balance_d=capacity * wage - gap,
        break_even_guest_d=(
            total - receipts["repair"] - receipts["stable"] - crew * wage
        )
        / nights
        if nights
        else None,
        startup_d=reserve["bill_d"] + float_d,
    )


def model(spec, land, wood):
    cfg = spec["provisioning"]
    trade = cfg["trade"]
    cases = {
        k: year(spec, land["garden_ha"], **v)
        for k, v in {"base": {}, **cfg["tests"]}.items()
    }
    trials = wood["annual"][trade["gauge"]][trade["timing"]]
    stream = trials[
        "working_hewn" if trade["production"] == "local" else trade["production"]
    ]["start_empty"]
    size = wood["saw"]["board_m3"]
    volume = sum(r["sold"] for r in stream) * size
    for row in cases.values():
        value = row["prices"]["craft"] * trade["board_net_craft_days_m3"]
        row["with_optional_boards_d"] = [
            row["trial_balance_d"] + yr["sold"] * size * value for yr in stream
        ]
        row["board_price_needed_d_m3"] = (
            max(0, -row["trial_balance_d"]) * len(stream) / volume if volume else None
        )
        row["market_wheat_fraction"] = (
            land["market_fields_ha"] / row["wheat_rotation_ha"]
            if row["wheat_rotation_ha"]
            else 0
        )
    return dict(
        land=land, optional_board_m3=[r["sold"] * size for r in stream], cases=cases
    )


def draw(s, data, folder, filename):
    from matplotlib.figure import Figure
    from matplotlib.colors import LightSource
    from matplotlib.patches import Circle

    paper, ink, green, amber, blue = (
        "#faf8ef",
        "#202f32",
        "#147264",
        "#ad4c2a",
        "#285974",
    )
    fig = Figure(figsize=(12.6, 7.7), dpi=125, facecolor=paper)

    def note(x, y, st, size=11, color=ink, bold=False):
        fig.text(x, y, st, size=size, color=color, weight="bold" if bold else "normal")

    cases = data["cases"]
    b = cases["contract"]
    cfg = s.spec["provisioning"]
    note(
        0.05,
        0.925,
        f"{s.spec['meta']['display_name']}    /    Who pays for winter?",
        24,
        bold=True,
    )
    note(
        0.05,
        0.873,
        f"{data['residents']} residents    +    {b['guest_days']:,} guest-days     /     {b['inbound_t']:.1f} t inbound     /     {b['loads']} loaded arrivals per year     /     no guaranteed lumber sales",
        12,
    )
    left = fig.add_axes([0.045, 0.154, 0.37, 0.66])
    z, origin, *_ = s.plot["region"]
    _, gardens, centre, windmills, market = s.plot["farm"]
    water, woods, _ = s.plot["wood"]
    step = s.factor * sk.STEP
    x, y = (origin - centre) * s.factor
    rgb = np.zeros((*z.shape, 3)) + [0.92, 0.89, 0.81]
    rgb[woods["wider"]] = [0.58, 0.71, 0.59]
    rgb *= (0.66 + 0.44 * LightSource(315, 40).hillshade(z, dx=step, dy=step))[
        ..., None
    ]
    rgb[water] = [0.4, 0.63, 0.74]
    rgb[market] = [0.86, 0.51, 0.1]
    left.imshow(
        np.clip(rgb, 0, 1),
        extent=(
            x - step / 2,
            x + (z.shape[1] - 0.5) * step,
            y - (z.shape[0] - 0.5) * step,
            y + step / 2,
        ),
    )
    for m in windmills:
        left.plot(*((np.array(m) - centre) * s.factor), "^", color=ink, ms=6)
    i, j = np.nonzero(gardens)
    left.scatter(x + j * step, y - i * step, s=7, c="#ae3222", linewidths=0)
    left.add_patch(
        Circle(
            (0, 0), cfg["land"]["local_radius_m"], fill=False, edgecolor=ink, ls="--"
        )
    )
    left.plot(0, 0, "o", color=ink)
    left.text(55, 0, "Mill", color=ink, va="center", weight="bold")
    left.plot([-760, -260], [-700, -700], lw=3, color=ink)
    left.text(-760, -650, "500 m", color=ink)
    left.text(-760, 1590, "N ↑", color=ink, weight="bold")
    left.set(xlim=(-880, 1340), ylim=(-820, 1760))
    left.axis("off")
    note(
        0.05,
        0.11,
        f"Red   /   {data['land']['garden_ha']:.2f} ha of possible gardens",
        10,
        amber,
        True,
    )
    note(
        0.05,
        0.076,
        f"Gold   /   {data['land']['market_fields_ha']:.1f} ha near northern windmills",
        10,
        ink,
        True,
    )
    note(0.05, 0.042, "Green   /   woodland kept for fuel and timber", 10, green)
    note(0.46, 0.793, "Annual imports    /    tonnes delivered", 14, bold=True)
    kg = b["kg"]
    top = fig.add_axes([0.575, 0.558, 0.33, 0.194], facecolor=paper)
    values = [
        kg["wheat"],
        kg["hay"] + kg["oats"],
        kg["vegetables"] + kg["peas"],
        kg["butter"] + kg["cheese"],
        kg["salt"] + kg["iron"],
    ]

    def bars(ax, names, values, col, fmt):
        ax.barh(names, values, color=col, height=0.56)
        ax.invert_yaxis()
        for i, v in enumerate(values):
            ax.text(
                v + max(values) * 0.022,
                i,
                format(v, fmt),
                va="center",
                color=ink,
                size=10,
            )
        ax.spines[:].set_visible(False)
        ax.set_xticks([])
        ax.tick_params(axis="y", length=0, pad=8, colors=ink, labelsize=10)

    bars(
        top,
        ["Wheat", "Hay & oats", "Veg & peas", "Dairy", "Salt & iron"],
        np.array(values) / 1000,
        blue,
        ".1f",
    )
    note(0.46, 0.482, "Outside work needed    /    paid days per year", 14, bold=True)
    bottom = fig.add_axes([0.575, 0.224, 0.33, 0.214], facecolor=paper)
    bars(
        bottom,
        ["Busy", "Quiet", "Busy, poor crop", "Earlier prices"],
        [
            cases[k]["paid_days_needed"]
            for k in ["contract", "contract_quiet", "contract_lean", "high_trade_early"]
        ],
        [green, amber, amber, amber],
        ",d",
    )
    for i, key in enumerate(
        ["contract", "contract_quiet", "contract_lean", "high_trade_early"]
    ):
        bottom.vlines(cases[key]["available_days"], i - 0.36, i + 0.36, lw=2, color=ink)
    note(
        0.46,
        0.157,
        "Black marks show the days left after local work",
        11,
        ink,
        True,
    )
    note(0.46, 0.102, "Each case includes visitor food and fodder. Income from", 10)
    note(
        0.46, 0.071, "the inn and repairs is credited before calculating paid days.", 10
    )
    note(
        0.46,
        0.034,
        "Trial only. Land rights, traffic and contracts remain unverified.",
        10,
        amber,
    )
    fig.savefig(folder / filename)


def run(city):
    s, wood, folder = woodland.run(city)
    from engine.options import study_cases

    land = farmland(s)
    data = dict(land=land, stages={})
    for pop, (case, _) in study_cases(s.spec).items():
        trial = wood["stages"][pop]
        row = model(case, land, trial)
        row.update(residents=int(pop), main=trial["main"])
        data["stages"][pop] = row
        if row["main"]:
            draw(s, row, folder, woodland.chart_name("food", s.spec, pop))
    (folder / "food.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    for pop, result in data["stages"].items():
        row = result["cases"]["contract"]
        print(pop, round(row["inbound_t"], 2), row["loads"], row["paid_days_needed"])
    return data


if __name__ == "__main__":
    if sys.argv[2:] == ["--roofs"]:
        print(json.dumps(roof_report(sys.argv[1]), indent=2))
    else:
        run(sys.argv[1])

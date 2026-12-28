"""Water, waste, ash, snow and firefighting for a village, measured on its own ground. Data for sheet S8.

python -m engine.services riverwood        (after engine.movement, engine.infill, engine.grading and a drafted S4)

Walks from every door with the S4 buildings standing. Writes services.json beside the atlas data. All rates are in
services.yaml. It says what each service would take. It does not say what a real village did.
"""

from __future__ import annotations

import json
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt

from engine import movement as mv
from engine.infill import stand, walls
from engine.schema import load_yaml


def bucket_rate(people, metres, cfg):
    """Litres a minute when everyone walks their own two buckets, and when the first water arrives."""
    trip = metres / cfg["walk_m_s"][0] + metres / cfg["walk_m_s"][1] + cfg["fill_s"]
    first = cfg["rouse_s"] + metres / cfg["walk_m_s"][0] + cfg["fill_s"] + metres / cfg["walk_m_s"][1]
    return dict(litres_a_minute=round(people * cfg["buckets_each"] * cfg["bucket_l"] / trip * 60), first_water_min=round(first / 60, 1))


def line_people(metres, gap):
    """People needed to stand in line and pass full buckets one way, with the empties walked back by others."""
    return int(np.ceil(metres / gap)) + 1


def pit_years(users, cfg):
    """How long one lined pit lasts before it has to be emptied."""
    return float(np.prod(cfg["pit_m"]) / (users * cfg["solids_m3_person_year"] * (1 + cfg["cover_share"])))


def edge_at(g, rise, reach_m, most_pct):
    """Dry cells a bucket can be filled from when the river stands this much higher."""
    under = g.wet | ((g.flood > 0) & (g.flood <= rise))
    return ~under & g.free & ~g.deck & (g.slope <= most_pct) & (distance_transform_edt(~under) * g.step <= reach_m)


def south_of(mouths, gap):
    """The line that keeps clear of everything washing into the village arm. The river runs north here."""
    return min(y for _, y in mouths) - gap


def run(city):
    s = mv.survey(city)
    g, out, drafts, foot = s["g"], s["out"], s["drafts"], s["cfg"]["foot"]
    cfg = load_yaml(drafts / "services.yaml")
    rows = load_yaml(drafts / "draft/S4.yaml")["buildings"]
    data = out / "data"
    read = lambda n: json.loads((data / f"{n}.json").read_text(encoding="utf-8"))
    people, before = read("people"), read("movement")
    people = people["stages"][people["now"]]
    stand(g, [r["footprint_m"] for r in rows if not r.get("known") and r["id"] not in s["cfg"]["infill"]["walk_through"]])

    known = {h["name"]: h["residents"] for h in read("people")["known_homes"]}
    new = [r["id"] for r in rows if r["kind"] == "home" and not r.get("known")]
    lives = known | {n: people["people_per_new_home"] for n in new}
    spare = people["people"] - sum(lives.values())
    door = {r["id"]: r["door_m"] for r in rows if r.get("door_m")}
    built = [r for r in rows if r["kind"] != "yard" and not r["id"].startswith("FW")]
    at = {r["id"]: door.get(r["id"]) or np.mean(r["footprint_m"], axis=0) for r in built}
    names = list(at)
    cost, back = g.reach([g.cell(at[n]) for n in names], foot)

    def way(name, goal):
        i = names.index(name)
        if goal is None or not np.isfinite(cost[i, goal]):
            return None
        d = mv.describe(g, g.path(back[i], goal))
        return {k: d[k] for k in ("length_m", "climb_m", "steepest_pct", "line_m")}

    def nearest(name, mask):
        c = np.where(mask.ravel(), cost[names.index(name)], np.inf)
        return int(c.argmin()) if np.isfinite(c.min()) else None

    short = lambda w: w and {k: w[k] for k in ("length_m", "climb_m", "steepest_pct")}
    homes = list(lives)

    # Water: one shared clean spot upstream for each height of the river
    clean, w = {}, cfg["water"]
    graded, bank = read("grading"), (w["bank_reach_m"], w["bank_most_pct"])
    into = {q["id"]: q["ends_at_m"] for q in graded["rain"]["dirty_water"]} | {q["name"]: q["ends_at_m"] for q in graded["rain"]["drains"] if not q["joins"]} | {"Log strip": w["log_strip_m"]}
    limit = south_of(into.values(), w["clear_of_mouths_m"])
    for rise in w["rises_m"]:
        shore = edge_at(g, rise, *bank) & g.bank & (g.xy[..., 1] < limit)
        ask = sum(cost[names.index(h)] * n for h, n in lives.items())
        c = np.where(shore.ravel(), ask, np.inf)
        k = int(c.argmin()) if np.isfinite(c.min()) else None
        cut = [h for h in homes if k is None or not np.isfinite(cost[names.index(h), k])]
        under = [h for h in homes if 0 < g.flood.ravel()[g.cell(at[h])] <= rise]
        clean[f"+{rise} m"] = dict(at_m=k is not None and g.xy.reshape(-1, 2)[k].round(1).tolist(), walk_m={h: way(h, k)["length_m"] for h in homes if h not in cut}, no_way=cut, door_under_water=under)
    a_day = people["carried_water_l_day"]
    guests = max(people["months"]["guests"][m] / d for m, d in enumerate((31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)))  # A usual night in season
    drink = round((people["people"] + guests) * w["drink_and_cook_l"])
    infill = {r["start"]: r["length_m"] for r in read("infill")["ways"] if r["kind"] == "water for homes"}
    every_day = dict(at_m=before["bucket_marker"]["at_m"], why="On the far arm, which nothing from the village drains into", walk_m=infill, trip_min=read("infill")["water_trip_min"], cut_off_at_rise_m=min(r["floods_at_m"] for r in before["routes"] if r["end"] == "Bucket marker"))
    water = dict(every_day=every_day, drains_into_village_arm=into, flood_spot=clean, season_l_day=a_day["residents"] + a_day["guests_in_season"], drink_and_cook_l_day=drink, waste_water_l_day=round(a_day["residents"] + a_day["guests_in_season"] - drink))

    # Privies
    p = cfg["privy"]
    block = {b: g.cell(at[b]) for b in p["blocks"]}
    uses, load = {}, {b: 0 for b in block}
    for h, n in lives.items():
        ways = {b: way(h, k) for b, k in block.items()}
        b = min((b for b in ways if ways[b]), key=lambda b: ways[b]["length_m"])
        uses[h] = dict(block=b, **ways[b])
        load[b] += n + (spare + people["year"]["guests"] / 365 if h == "Sleeping Giant Inn" else 0)  # Embry has no house and sleeps at the Inn
    privy = dict(homes=uses, blocks={b: dict(users=round(n, 1), users_a_stall=round(n / p["blocks"][b], 1), pit_m3=round(float(np.prod(p["pit_m"])), 1), fills_in_years=round(pit_years(n, p), 1), out_m3_year=round(n * p["solids_m3_person_year"] * (1 + p["cover_share"]), 2)) for b, n in load.items()})

    # Dung, with the horses that stay overnight. The pack string goes home the same day
    d, horses = cfg["dung"], people["horses"]
    days = people["year"]["visiting_horse_days"] + 365 * horses["resident"]
    fresh = days * d["kg_horse_day"] / 1000
    pen = next(r for r in rows if r["id"] == "YD-manure")
    room = float(np.prod(pen["size_m"])) * d["heap_high_m"]
    beds = sum(load_yaml(drafts / "goods.yaml")["garden"]["fenced_gross_m2"]) / 1e4
    garden_ha = read("people")["garden_ha"]
    rotted = fresh * d["rots_to"]
    pack_back = sum(people["year"]["brought_in_kg"].values()) / 1000
    dung = dict(horse_days=round(days), fresh_t=round(fresh, 1), rotted_t=round(rotted, 1), rotted_m3=round(rotted * 1000 / d["heap_kg_m3"], 1), clamp_m3=round(room, 1), clamp_holds_months=round(room * d["heap_kg_m3"] / (rotted * 1000 / 12), 1), fenced_beds_take_t=round(beds * d["garden_t_ha_year"], 1), all_garden_would_take_t=round(garden_ha * d["garden_t_ha_year"], 1), left_over_t=round(rotted - beds * d["garden_t_ha_year"], 1), pack_string_goes_home_empty_t=round(pack_back, 1))

    # Ash
    a, wood = cfg["ash"], people["year"]["wood_m3"]["fires"]
    kg = [wood * a["dry_wood_kg_m3"] * x for x in a["share"]]
    ash = dict(kg_year=[round(k) for k in kg], m3_year=[round(k / a["heap_kg_m3"], 1) for k in kg], privy_cover_needs_m3=round(sum(load.values()) * p["solids_m3_person_year"] * p["cover_share"], 1))

    # Fire: everyone carries from the nearest open water, by night and on a harvest afternoon
    f, who = cfg["fire"], cfg["people"]
    adults = people["full_time_workers"]
    night = round(people["people"] * who["helpers_share"])
    day = round((people["people"] - who["away_most"]) * who["helpers_share"])
    shore, burn = edge_at(g, 0, *bank), []
    for r in built:
        k = nearest(r["id"], shore)
        x = way(r["id"], k) if k is not None else None
        if not x:
            burn.append(dict(id=r["id"], burns_easily=bool(r.get("burns_easily")), to_water=None))
            continue
        m = x["length_m"]
        burn.append(dict(id=r["id"], burns_easily=bool(r.get("burns_easily")), to_water=x, line_would_take=line_people(m, f["chain_gap_m"]), night=bucket_rate(night, m, f), harvest_day=bucket_rate(day, m, f)))
    close = [q for q in walls([r for r in rows if r["kind"] != "yard"]) if q["both_burn"] and q["gap_m"] < 12]
    fire = dict(helpers=dict(night=night, harvest_day=day), buildings=sorted(burn, key=lambda r: -(r["to_water"] or {"length_m": 0})["length_m"]), close_and_both_burn=close, casks=dict(homes=len(homes), litres=f["cask_l"] * len(homes), one_cask_is_buckets=f["cask_l"] // f["bucket_l"]))

    # Snow: every way a home needs in winter, drawn once where they share
    n = cfg["snow"]
    need = np.zeros(g.z.size, bool)
    ends = {"water": g.cell(before["bucket_marker"]["at_m"])}
    for h in homes:
        for k in (ends["water"], g.cell(at[uses[h]["block"]]), g.cell(at["Sleeping Giant Inn"])):
            if np.isfinite(cost[names.index(h), k]):
                need[g.path(back[names.index(h)], k)] = True
    for x, y in (("Sleeping Giant Inn", "WK-stables"), ("WK-stables", "ST-hay-barn"), ("Riverwood Trader", "ST-granary"), ("Riverwood Trader", "ST-cellar"), ("Alvor's house and forge", "ST-charcoal"), ("WK-stables", "YD-manure")):
        goal = g.cell(at[y] if y in at else np.mean(next(r for r in rows if r["id"] == y)["footprint_m"], axis=0))
        need[g.path(back[names.index(x)], goal)] = True
    metres = float(need.sum() * g.step * 1.15)                     # Steps run straight or slantwise
    area = metres * n["path_m"]
    street = next(r for r in graded["ways"] if r["id"] == "KC-1")["length_m"]
    area += street * (n["street_m"] - n["path_m"])
    snow = dict(ways_m=round(metres), area_m2=round(area), fresh_m3=round(area * n["fresh_m"]), clearing_hours=round(area * n["fresh_m"] / n["clear_m3_hour"]), treading_hours=round(area / n["tread_m2_hour"], 1), cells_m=g.xy.reshape(-1, 2)[need].round(1).tolist())

    # Rain caught from one side of a new, shingled roof
    body = load_yaml(drafts / "buildings.yaml")["new_home"]["shells"][0]  # S12's roof, with 0.45 m of eave and 0.4 m past each gable
    one = (np.ptp(body["y"]) / 2 + 0.45) * (np.ptp(body["x"]) + 0.8)
    rain = dict(roof_plan_m2=round(one, 1), litres=round(one * cfg["roof_rain_mm"] * 0.8), at_mm=cfg["roof_rain_mm"])
    answer = dict(note="Walks use the game's ground at our size with the S4 buildings standing. S6's cuts, fences and snow are not in them. All rates are trials.", lives=lives, not_housed=spare, water=water, privy=privy, dung=dung, ash=ash, fire=fire, snow=snow, rain=rain)
    (data / "services.json").write_text(json.dumps(answer, ensure_ascii=False, indent=1), encoding="utf-8")
    return answer


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k not in ("line_m", "cells_m")}
    return [strip(v) for v in x] if isinstance(x, list) else x


if __name__ == "__main__":
    for k, v in strip(run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")).items():
        if isinstance(v, dict):
            print(f"\n== {k}")
            for a, b in v.items():
                print(a, *(b if isinstance(b, list) and b and isinstance(b[0], dict) else [b]), sep="\n   " if isinstance(b, list) and b and isinstance(b[0], dict) else " ")
        else:
            print(k, v)

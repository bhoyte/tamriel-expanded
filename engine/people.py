"""Who lives in Riverwood, what they do each month and what the work has to store.

Run: python -m engine.people riverwood        (a few seconds, after engine.options and engine.livelihood)

Reads the checked budget results and replays the chosen year for its monthly work, so the
drawing and the budget cannot drift apart. Writes people.json beside the atlas data.
"""

import json
import math
import sys
from copy import deepcopy

import numpy as np

from engine import atlas
from engine import options as o
from engine.schema import load_yaml


def lumber(pack, spec, loss_d, wage_d):
    """What spare sawn boards would have to fetch to close the gap, if someone bought them all."""
    mill, saw = pack["production"], spec["woodland"]["saw"]
    local, log = mill["scenarios"]["local"], mill["saw"]
    cal, op = spec["livelihood"]["calendar"], spec["seasonal"]["operation"]
    logs = max(0, min(local["saw_capacity_logs"], local["forest_capacity_logs"]) - local["processed_logs"])
    boards = logs * log["board_m3"] * saw["boards_per_log"] * saw["export_grade_share"]
    shifts = logs / local["logs_per_shift"]
    felled = logs * log["log_m3"] * (1 - saw["usable_offcut_share_of_log"])
    days = shifts * cal["mill_crew"] * op["shift_hours"] / spec["provisioning"]["trade"]["hours_per_day"]
    days += felled * (cal["harvest_worker_days_m3"] + cal["splitting_handling_days_m3"])
    return dict(
        spare_logs=int(logs), boards_m3=round(boards, 1), extra_shifts=round(shifts), work_days=round(days),
        break_even_d_per_m3=round((loss_d + days * wage_d) / boards) if boards else None,
        note="Uses all the forest can regrow or the saw can cut. The extra work takes the place of paid work outside. Nothing is left for new buildings, and filling the board reserve first is not counted.",
    )


def room(peak, local, horses, spec, cfg):
    """Floor in square metres for each store and yard, from the volumes and the trial sizes."""
    r, bulk, saw = cfg["room"], spec["provisioning"]["traffic"], spec["woodland"]["saw"]
    goods = sum(v for k, v in peak.items() if k not in ("wheat", "hay", "iron")) / r["goods_kg_m3"]
    length, width, thick = saw["finished_board_m"]
    layers = math.floor(r["board_stack_m"] / (thick + r["board_gap_m"]))
    each = r["horse_m"][0] * r["horse_m"][1]
    net = dict(
        wheat=peak["wheat"] / bulk["wheat_bulk_kg_m3"] / r["grain_depth_m"],
        oats_and_foods=goods / r["goods_height_m"],
        hay=peak["hay"] / bulk["hay_bulk_kg_m3"] / r["hay_height_m"],
        charcoal=local["forge_charcoal_kg"] / cfg["charcoal_kg_m3"] / r["charcoal_height_m"],
        firewood=local["stack_footprint_m2"],
        boards=local["local_logs"] * saw["boards_per_log"] * length * width / layers,
    )
    floor = {k: v / r["share_used"] for k, v in net.items()}
    floor["logs"] = local["local_logs"] * saw["log_length_m"] * saw["log_diameter_m"] / r["log_share_used"]
    floor["stables"] = (horses["resident"] + horses.get("visitor_stalls", horses["visiting_in_season"])) * each
    floor["pack_string_ties"] = horses["pack_string"] * each
    return {k: math.ceil(v) for k, v in floor.items()} | dict(total=math.ceil(sum(floor.values())))


def stage(pop, case, workers, saved, land, garden, route, cfg):
    pack, months = saved["pack"], []
    check = o.balance(case, workers, pack["production"], land, garden, "pack", route)
    if not math.isclose(check["min_net_d"], pack["busy"]["min_net_d"], abs_tol=0.01):
        raise ValueError(f"{pop}: the replay does not match options.json. Run engine.options again")
    # Keep the saved capacity study intact. Replay both harvests at the same occupancy.
    case = deepcopy(case)
    inn = cfg["inn"]
    if not 0 <= min(inn["guests"]) <= max(inn["guests"]) <= inn["beds"]:
        raise ValueError("Inn guests exceed the beds available")
    for test in ("contract", "contract_lean"):
        case["provisioning"]["tests"][test]["road"]["guests"] = inn["guests"]
    if pop in cfg["our_size"]:
        case["livelihood"]["calendar"]["works_days"] = cfg["our_works"]
    args = (case, workers, pack["production"], land, garden, "pack", route)
    again = o.balance(*args, months=months)
    lean = o.balance(*args, food_case="contract_lean")
    row, e, p = months[0]["row"], case["enlargement"], case["provisioning"]
    season, winter = {**p["traffic"], **p["tests"]["contract"].get("road", {})}["guests"]
    local = pack["production"]["scenarios"]["local"]
    mean = lambda f: np.mean([f(m) for m in months], axis=0).round(1).tolist()
    peak, bulk = row["peak_kg"], p["traffic"]
    dense = {k: round(peak[k]) for k in peak if k not in ("wheat", "oats", "hay", "iron")}
    horses = dict(resident=bulk["resident_horses"], visiting_in_season=season * bulk["visiting_horses_per_guest"], visiting_in_winter=winter * bulk["visiting_horses_per_guest"], pack_string=case["access_options"]["routes"]["pack"]["carrier"]["animals"])
    horses["visitor_stalls"] = inn["visitor_stalls"]
    return dict(
        guest_beds=inn["beds"], people=int(pop), homes=e["target_households"], new_homes=e["new_home_roles"],
        people_per_new_home=e["people_per_new_household"],
        full_time_workers=workers, can_work_away_at_once=workers // 2,
        months=dict(
            work_days={k: mean(lambda m, k=k: m["tasks"][k]) for k in cfg["tasks"]},
            days_available=months[0]["labour_days"], days_at_home=mean(lambda m: m["monthly_local"]),
            days_paid_outside=mean(lambda m: m["paid_days"]), guests=months[0]["guests"],
            pack_loads=months[0]["arrivals"], saw_shifts=np.mean(pack["production"]["shifts"], axis=0).round(1).tolist(),
        ),
        year=dict(
            guests=row["guest_days"], visiting_horse_days=row["guest_days"] * bulk["visiting_horses_per_guest"],
            brought_in_kg={k: round(v) for k, v in row["kg"].items()},
            wood_m3=dict(fires=round(local["fire_m3"], 1), charcoal=round(local["kiln_m3"], 1), other=round(local["other_round_m3"], 1),
                         sawlogs=local["local_logs"], total=round(local["local_wood_m3"], 1), forest_can_give=round(local["available_m3"], 1)),
            money_d={k: round(v) for k, v in dict(bill=again["bill_d"], **again["receipts_d"], outside_wages=again["min_paid"] * again["wage_d"], balance=again["min_net_d"], poor_harvest=lean["min_net_d"]).items()},
        ),
        stores_at_peak=dict(
            wheat_m3=round(peak["wheat"] / bulk["wheat_bulk_kg_m3"], 1), hay_m3=round(peak["hay"] / bulk["hay_bulk_kg_m3"], 1), oats_kg=round(peak["oats"]), cool_or_dry_kg=dense,
            firewood_stack_m3=round(local["stack_m3"]), firewood_covered_m2=round(local["stack_footprint_m2"]),
            charcoal_year_m3=round(local["forge_charcoal_kg"] / cfg["charcoal_kg_m3"], 1),
        ),
        horses=horses,
        room_m2=room(peak, local, horses, case, cfg),
        carried_water_l_day=dict(residents=int(pop) * cfg["water_l_person_day"], guests_in_season=season * cfg["water_l_person_day"]),
        soldiers_lumber=lumber(pack, case, -again["min_net_d"], again["wage_d"]),
    )


def export(city):
    out, drafts = atlas.paths(city)
    cfg, spec = load_yaml(drafts / "people.yaml"), load_yaml(drafts.parent / "city.yaml")
    read = lambda name: json.loads((out.parent / name).read_text(encoding="utf-8"))
    saved, land = read("options.json"), read("livelihood.json")["land"]
    cfg["our_works"] = load_yaml(drafts / "goods.yaml")["upkeep"]["existing_works_days"]
    now = str(load_yaml(drafts / "next.yaml")["people"]["residents"])
    cfg["our_size"] = (now, "44")  # Worked out for 44. A smaller village has a little less to mend, so this errs on the safe side
    known = sum(h["residents"] for h in cfg["known_homes"]) + cfg["no_known_home"]
    if known != spec["enlargement"]["vanilla_approx_residents"]:
        raise ValueError("People in people.yaml do not add up to the town roster")
    main = {str(n) for n in spec["enlargement"]["population_range"]["residents"]}
    data = dict(
        now=now, known_homes=cfg["known_homes"], no_known_home=cfg["no_known_home"], mill_workers_in_game=cfg["mill_workers_in_game"], tasks=cfg["tasks"],
        stages={pop: stage(pop, case, workers, saved["stages"][pop], land, saved["garden_ha"], saved["routes"]["pack"], cfg) for pop, (case, workers) in o.study_cases(spec).items() if pop in main},
        garden_ha=round(saved["garden_ha"], 3),
        note="Calculated from trial settings, except known_homes. Months run January to December. Money is historical comparison pence.",
    )
    (out / "data/people.json").write_text(json.dumps(data, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    return data


if __name__ == "__main__":
    print(json.dumps(export(sys.argv[1])["stages"], indent=None))

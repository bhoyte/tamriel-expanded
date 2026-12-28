"""How did the village grow, if the same trees have to pay for grain and build homes?

python -m engine.growth riverwood

Starts from the game's 14 people and adds one home at a time, up to the full village. Each year's wood, hands and money are used once:
spare trees either become boards to sell or part of a home, and the home's own planks wait their turn at the saw.
The old homes stand already, because they do in the game.
Writes atlas/data/growth.json (local only). engine.fit reads it.
"""

from __future__ import annotations

import json
import math
import sys
from copy import deepcopy

from engine import atlas, food, woodland
from engine import options as o
from engine.schema import load_yaml

STEP = 0.25  # Years


def books(city, cfg, spec):
    """The yearly books at each size, from the same budget as S2 and S9."""
    out, _ = atlas.paths(city)
    saved = json.loads((out.parent / "options.json").read_text(encoding="utf-8"))
    land = json.loads((out.parent / "livelihood.json").read_text(encoding="utf-8"))["land"]
    district, wood, _ = woodland.run(city, region=spec["livelihood"]["region"])
    log_m3 = woodland.saw(spec["woodland"]["saw"])["log_m3"]
    mech, route = woodland.mill(district), saved["routes"]["pack"]
    days = json.loads((out / "data/mill.json").read_text(encoding="utf-8"))["wheel"]["can_saw_days"]  # One half-day shift on each day the river can turn the saw
    trial = deepcopy(spec)
    old, each = spec["enlargement"]["vanilla_approx_residents"], spec["enlargement"]["people_per_new_household"]
    sizes = [old + sum(r) * each for r in cfg["roles"]]
    trial["access_options"].update(stages=cfg["roles"], comparison_residents=sizes[:-1])
    trial["enlargement"]["population_range"] = dict(residents=sizes[-1:], homes=[trial["enlargement"]["target_households"] - sum(spec["enlargement"]["new_home_roles"].values()) + sum(cfg["roles"][-1])])
    cases, rows = o.study_cases(trial), []
    area = o.forest_ha(spec, wood["land"]["screens"]["working"]["ha"] - route["clearing_ha"]["working"] - saved["yard"]["area_m2"] / 10000)
    for people in sizes:
        case, workers = cases[str(people)]
        prod = o.production(case, wood, mech, area)
        local, by_guests = prod["scenarios"]["local"], {}
        for pair in [*cfg["guests"], cfg["full_guests"]]:
            months, trial = [], deepcopy(case)
            trial["access_options"]["operations"]["intermediate_guests"] = pair
            b = o.balance(trial, workers, prod, land, saved["garden_ha"], "pack", route, intermediate=True, months=months)
            by_guests[pair[0]] = dict(loss_d=-b["min_net_d"], paid=b["min_paid"], short=b["max_local_deficit"], bill_d=b["bill_d"])
        rows.append(dict(
            people=people, homes=case["enlargement"]["target_households"], workers=workers, wage_d=b["wage_d"], guests=by_guests,
            maintenance_days=sum(months[0]["tasks"]["maintenance"]), days_each=sum(months[0]["labour_days"]) / workers,
            spare_m3=local["available_m3"] - local["local_wood_m3"],
            saw_room=int(days * local["logs_per_shift"]) - local["local_logs"], logs_per_shift=local["logs_per_shift"], own_shifts=local["local_logs"] / local["logs_per_shift"],
            good_logs=local["forest_capacity_logs"] - local["local_logs"], log_m3=log_m3,
            saw_days=spec["livelihood"]["calendar"]["mill_crew"] * spec["seasonal"]["operation"]["shift_hours"] / spec["provisioning"]["trade"]["hours_per_day"] / local["logs_per_shift"],
        ))
    return rows


def year(row, books_, c, log, upkeep_m3, build_m3, build_days, full_homes, board_d, plank_m3=0.0):
    """One year of selling and building at the same time, or None when wood, hands or the saw run out."""
    wage, saving = row["wage_d"], row["maintenance_days"] * (1 - row["homes"] / full_homes)
    idle = saving - books_["short"] + (c["builders"] * row["days_each"] if build_m3 else 0)  # Hands that earn nothing elsewhere
    planks = plank_m3 / row["log_m3"]  # Logs sawn for the village's own building and repairs, on top of what it sells
    build_days += planks * row["saw_days"]
    sled = c.get("sled") or dict(logs=0, load=1, crew=0, trim_days=0)
    near = max(0, min(row["good_logs"] - planks, (row["spare_m3"] - build_m3 - upkeep_m3) / log["wood_m3"]))  # Beyond these, logs come by sled from further off
    from_far = lambda n: max(0, math.ceil(n - near - 1e-6))
    labour = lambda n: n * log["days"] + from_far(n) * sled["trim_days"] + sled["crew"] * math.ceil(from_far(n) / sled["load"]) + build_days
    fixed = books_["loss_d"] + (c["builders"] * board_d if build_m3 else 0)
    earns = log["export_boards"] * c["board_price_d"]
    logs = fixed / earns
    for _ in range(60):  # Days beyond the idle ones come out of paid work, so they must be earned back
        logs = (fixed + max(0, labour(logs) - idle) * wage) / earns
    logs = max(0, math.ceil(logs - 1e-6))
    cost = lambda n: fixed + max(0, labour(n) - idle) * wage
    while int(logs * log["export_boards"]) * c["board_price_d"] < cost(logs):  # Only whole boards are paid for
        logs += 1
    far = min(from_far(logs), sled["logs"])
    days, wood = labour(logs), (logs - far) * log["wood_m3"] + build_m3 + upkeep_m3
    fits = dict(wood=wood <= row["spare_m3"] + 1e-6, hands=days <= idle + books_["paid"], saw=logs + planks <= row["saw_room"], good_logs=logs - far + planks <= row["good_logs"] + 1e-6)
    return dict(
        ok=all(fits.values()), stops=[k for k, v in fits.items() if not v], boards=int(logs * log["export_boards"]), sled_logs=far, sled_m3=round(far * row["log_m3"], 1), near_sold_m3=round((logs - far) * log["wood_m3"], 1), sold_m3=round(logs * log["wood_m3"], 1),
        built_m3=round(build_m3, 1), upkeep_m3=round(upkeep_m3, 1), spare_m3=round(row["spare_m3"], 1), left_m3=round(row["spare_m3"] - wood, 1),
        plank_logs=round(planks), saw_shifts=round(row["own_shifts"] + (logs + planks) / row["logs_per_shift"]), days_used=round(days), days_free=round(idle + books_["paid"]),
    )


def plan(rows, c, log, upkeep_m3, homes_m3, shared_m3, board_d, sawn=None):
    """The shortest time for each home, then the full village's settled year."""
    steps, when, full = [], 0.0, rows[-1]["homes"]
    sawn = sawn or dict(homes={}, shared=0.0, upkeep=0.0)
    for row, home in zip(rows[:-1], c["homes"], strict=True):
        wood = homes_m3[home] + shared_m3 / len(c["homes"])
        cut = sawn["homes"].get(home, 0) + sawn["shared"] / len(c["homes"])
        work, best = wood * c["build_days_m3"] + c["stone_days"], None
        for n in range(1, 81):
            t = n * STEP
            for guests, _ in c["guests"]:
                got = year(row, row["guests"][guests], c, log, upkeep_m3, wood / t, work / t, full, board_d, cut / t + sawn["upkeep"])
                if got["ok"]:
                    best = dict(got, home=home, people_before=row["people"], guests=guests, years=t, wood_m3=round(wood, 1), work_days=round(work))
                    break
            if best:
                break
        if not best:
            return steps, None, [f"{home} can never be built at {row['people']} people: no {', '.join(got['stops'])}"]
        when += best["years"]
        steps.append(best | dict(done_after_years=when, held_back_by=limit(row, c, log, upkeep_m3, wood, work, best["years"], full, board_d, cut, sawn["upkeep"])))
    last = rows[-1]
    settled = year(last, last["guests"][c["full_guests"][0]], c, log, upkeep_m3, 0, 0, full, board_d, sawn["upkeep"]) | dict(people=last["people"])
    return steps, settled, [] if settled["ok"] else [f"The full village can't pay its way: no {', '.join(settled['stops'])}"]


def limit(row, c, log, upkeep_m3, wood, work, t, full, board_d, cut=0, mend=0):
    """What ran out when we tried to build this home a quarter of a year faster."""
    if t <= STEP:
        return []
    tries = [year(row, row["guests"][g], c, log, upkeep_m3, wood / (t - STEP), work / (t - STEP), full, board_d, cut / (t - STEP) + mend)["stops"] for g, _ in c["guests"]]
    return min(tries, key=len)


def run(city):
    out, src = atlas.paths(city)
    c, goods = load_yaml(src / "growth.yaml"), load_yaml(src / "goods.yaml")
    spec, log = load_yaml(src.parent / "city.yaml"), load_yaml(src / "founding.yaml")["constants"]["spare_log"]
    read = lambda n: json.loads((out / "data" / f"{n}.json").read_text(encoding="utf-8"))
    rows = books(city, c, spec)
    new = [b for b in read("rooms")["buildings"] if not b["known"]]
    logs = {b["id"]: b["logs_m3"]["all"] for b in new}
    cut = {b["id"]: b["logs_m3"]["floors"] + b["logs_m3"]["walls"] * (c["plank_share_of_log_walls"] if b["walls"] == "log and plank" else 1) for b in new}
    mends = {j["name"]: j["additional_m3"] for j in goods["upkeep"]["jobs"]}
    sawn = dict(homes={h: cut[h] for h in c["homes"]}, shared=sum(v for k, v in cut.items() if k not in c["homes"]), upkeep=sum(mends[n] for n in c["sawn_repairs"]))
    fences = sum(b["timber_m3"] for b in load_yaml(src / "draft/S5.yaml")["boundaries"]) + read("ground")["totals"]["fence_wood_m3"]
    shared = sum(v for k, v in logs.items() if k not in c["homes"]) + fences
    up = goods["upkeep"]["additional_wood_m3"]
    most = c["full_guests"][0]
    board = (rows[-1]["guests"][most]["bill_d"] - rows[0]["guests"][most]["bill_d"]) / (rows[-1]["people"] - rows[0]["people"])
    # S9 books the full village's upkeep month by month, so its loss and its days for hire replace the budget's
    rows[-1]["guests"][most] |= dict(loss_d=-goods["trade"]["balance_d"], paid=goods["trade"]["outside_days"])
    steps, settled, problems = plan(rows, c, log, up, logs, shared, board, sawn)
    data = dict(
        note="Each year's wood, hands and money are used once. The old homes are the game's own and already stand.",
        steps=steps, settled=settled, years=steps[-1]["done_after_years"] if settled else None, board_price_d=c["board_price_d"],
        all_m3=round(sum(logs[h] for h in c["homes"]) + shared, 1), sizes=[dict(people=r["people"], spare_m3=round(r["spare_m3"], 1)) for r in rows], problems=problems,
    )
    (out / "data/growth.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return data


if __name__ == "__main__":
    d = run(sys.argv[1])
    for s in d["steps"]:
        print(s)
    print(d["settled"], d["years"], d["all_m3"], d["sizes"], d["problems"] or "No problems")
    raise SystemExit(bool(d["problems"]))

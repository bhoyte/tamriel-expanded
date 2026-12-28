"""Sheet S16: do Riverwood's layers agree with each other?

python -m engine.fit riverwood

Reads every layer's data and compares numbers, names and places that appear on more than one sheet.
Writes atlas/data/fit.json (local only). Exits 1 while any check fails.
"""

from __future__ import annotations

import json
import re
import sys

import numpy as np
from PIL import Image

from engine import founding
from engine.atlas import paths
from engine.ground import Grid
from engine.schema import load_yaml
from engine.shots import COLOURS, Scene

OWN_COLOUR = set(COLOURS)  # Doors, windows and the like

MADE_FROM = {  # Each data file and the layers it must be newer than
    "rooms": ["buildings.yaml", "goods.yaml", "grading"],
    "services": ["services.yaml", "movement"],
    "grading": ["grading.yaml"],
    "mill": ["mill.yaml", "grading"],
    "helgen": ["helgen.yaml"],
    "firegap": ["buildings.yaml", "rooms"],
    "ground": ["ground.yaml", "views.yaml", "grading", "services", "mill", "helgen"],
    "shots": ["views.yaml", "rooms", "ground", "mill"],
    "growth": ["growth.yaml", "goods.yaml", "rooms", "ground"],
}


class Layers:
    def __init__(self, city):
        self.out, self.src = paths(city)
        self.data = self.out / "data"
        read = lambda n: json.loads((self.data / f"{n}.json").read_text(encoding="utf-8"))
        for n in ("people", "bounds", "grading", "services", "rooms", "ground", "shots", "mill", "helgen", "firegap", "growth", "movement"):
            setattr(self, n, read(n))
        for n in ("fit", "goods", "days", "buildings", "views"):
            setattr(self, n + "_y", load_yaml(self.src / f"{n}.yaml"))
        self.services_y = load_yaml(self.src / "services.yaml")
        for n in ("S4", "S5", "S11", "S13"):
            setattr(self, n, load_yaml(self.src / "draft" / f"{n}.yaml"))

    def when(self, name):
        return (self.src / name if name.endswith(".yaml") else self.data / f"{name}.json").stat().st_mtime


def same(values):
    """True when every sheet gives the same value."""
    return len(set(values.values())) == 1


def people(L):
    homes = {h["id"]: h["people"] for h in L.days_y["homes"]}
    lives = L.services["lives"]
    rooms = {b["id"]: b["people"] for b in L.rooms["buildings"] if b.get("people")}
    total = {
        "S2": L.people["stages"][L.people["now"]]["people"],
        "S8": sum(lives.values()) + L.services["not_housed"],
        "S10": L.days_y["population"]["total"],
        "S10 homes and Embry": sum(homes.values()) + 1,
        "S15 caption": int(re.match(r"\d+", L.views_y["shots"][0]["caption"])[0]),
    }
    yield "How many people live here?", same(total), total, ""
    odd = sorted(n for n in set(homes) | set(lives) | set(rooms) if not homes.get(n) == lives.get(n) == rooms.get(n))
    yield "Does each home hold the same people on every sheet?", not odd, {"homes": len(homes), "differ": odd}, "S8, S10 and S12"
    c, t = L.goods_y["calendar"], L.days_y["totals"]
    hours = {k: round(sum(sum(h["monthly_hours"].get(k, [0])) for h in L.days_y["homes"]) / 8) for k in ("maintenance", "outside")}
    got = {"S9 local": sum(c["local"]), "S10 local": t["local_days"], "S9 paid work": sum(c["outside"]), "S10 paid work": t["outside_days"], "S10 homes, paid work": hours["outside"], "S9 upkeep": sum(c["task_days"]["maintenance"]), "S10 homes, upkeep": hours["maintenance"]}
    yield "Does the year's work add up the same way?", got["S9 local"] == got["S10 local"] and got["S9 paid work"] == got["S10 paid work"] == hours["outside"] and got["S9 upkeep"] == hours["maintenance"], got, "S9 and S10"
    guests = sum(b.get("guests") or 0 for b in L.rooms["buildings"])
    yield "Does everyone have a bed?", L.rooms["totals"]["beds"] >= total["S2"] + guests, {"beds": L.rooms["totals"]["beds"], "people": total["S2"], "guests": guests}, ""


def places(L, g):
    plan = {b["id"]: b for b in L.S4["buildings"]}
    lines = {b["id"] for b in L.S5["boundaries"]}
    gardens = {x["id"] for x in L.ground["gardens"]}
    used = {i["place"] for i in L.goods_y["items"] + L.goods_y["tools"]}
    lost = sorted(used - set(plan) - lines - gardens)
    yield "Is every store on S9 a real place on the plan?", not lost, {"stores": len(used), "not on the plan": lost}, ""

    floors = {l["id"]: l["floor_m"] for l in L.grading["levels"] if l.get("floor_m") is not None}
    slack = L.fit_y["rules"]["floor_slack_m"]
    off = [b["id"] for b in L.rooms["buildings"] if b["id"] in floors and abs(floors[b["id"]] - b["floor_m"]) > slack]
    yield "Do the floors sit at S6's levels?", not off, {"checked": sum(b["id"] in floors for b in L.rooms["buildings"]), "differ": off}, "S6 and S12"
    wrong = []
    for b in L.rooms["buildings"]:
        mid = np.mean(plan[b["id"]]["footprint_m"], axis=0)
        if np.hypot(*(mid - b["middle_m"])) > 0.3:
            wrong.append(b["id"])
    yield "Do the drawn buildings stand where the plan puts them?", not wrong, {"checked": len(L.rooms["buildings"]), "moved": wrong}, "S4 and S12"

    solid = g.empty()
    for b in plan.values():
        if b["kind"] != "yard":
            solid |= g.inside(b["footprint_m"])
    far, trees = g.away(solid), np.array([t["at_m"] for t in L.ground["trees"]])
    clear = L.fit_y["rules"]["place_clear_m"]
    look = np.asarray(Image.open(L.data / "surface.png"))
    names = [s["id"] for s in L.ground["surfaces"]]
    bad = {}
    for i in L.S11["items"]:
        if i["id"] not in ("S11-burial-ground", "S11-gathering-green", "S11-rowan-bench", "S11-bridge-shrine"):
            continue  # The others are at a door or a gate
        p, why = i["at_m"], []
        k = g.at(p)
        if g.wet[k] or g.flood[k] <= 3:
            why.append("floods")
        if names[look[k]] in ("channel", "street", "beds", "building", "water"):
            why.append("on " + names[look[k]])
        if far[k] < clear["building"] and i["id"] != "S11-bridge-shrine":
            why.append(f"{far[k]:.1f} m from a building")
        near = np.hypot(*(trees - p).T).min()
        if near < clear["tree"] and i["id"] != "S11-rowan-bench":
            why.append(f"{near:.1f} m from a tree")
        if why:
            bad[i["id"]] = why
    yield "Is there clear, dry ground for each custom?", not bad, bad or {"checked": 4}, "S11 and S14"

    pens = {i["id"]: i["place"] for i in L.goods_y["items"] if i["id"] == "hens"}
    stand = {t["id"]: t["beside"] for t in L.ground["things"] if t["id"] == "hens"}
    yield "Do the hens sleep in one place?", pens == stand, {"S9": pens.get("hens"), "S14": stand.get("hens")}, "S5, S9 and S14"

    ladder = {t["place"] for t in L.goods_y["tools"] if "ladder" in t["name"].lower()}
    to = {m["to"] for m in L.buildings_y["moves"] if m["goods"] == "ladders"}
    yield "Are the fire ladders in one agreed place?", ladder <= to, {"S9": sorted(ladder), "S12": sorted(to)}, ""


def food(L):
    t, garden = L.ground["totals"], L.goods_y["garden"]
    yield "Is there enough garden?", t["new_garden_m2"] >= garden["gap_m2"], {"needed_m2": garden["gap_m2"], "found_m2": t["new_garden_m2"]}, "Same soil as the plants beside the mill"
    roots = next(i for i in L.goods_y["items"] if i["id"] == "crop-unplaced")
    c = load_clamps(L)
    yield "Is there room for the extra roots?", c * len(L.ground["clamps"]) >= max(roots["end_month"]) and roots["place"] in {x["id"] for x in L.ground["gardens"]}, {
        "most_kg": round(max(roots["end_month"])), "heaps_hold_kg": c * len(L.ground["clamps"]), "S9 says": roots["place"], "S12 and S14 say": "Earth heaps by the gardens"}, ""

    cow, meadow = L.fit_y["cow"], next(s["area_m2"] for s in L.ground["surfaces"] if s["id"] == "meadow") / 1e4
    graze = cow["days_on_grass"] * cow["dry_kg_day"] / cow["meadow_kg_ha"]
    hay_kg = (365 - cow["days_on_grass"]) * cow["dry_kg_day"]
    cut = hay_kg / cow["meadow_kg_ha"]
    booked = next((i for i in L.goods_y["items"] if i["id"] == "cow-hay"), dict(received=0))
    stack = cow["stack_m3"] * cow["hay_kg_m3"] if any(t["id"] == "haystack" for t in L.ground["things"]) else 0
    yield "Can the village feed its cow?", graze + cut <= cow["gentle_meadow_ha"] <= meadow and abs(booked["received"] - hay_kg) < 50 and stack >= 0.95 * hay_kg, {
        "grazing_ha": round(graze, 2), "hay_ha": round(cut, 2), "gentle_meadow_ha": cow["gentle_meadow_ha"], "winter_hay_kg": round(hay_kg), "S9 books_kg": booked["received"], "stack_holds_kg": stack}, "Trial figures"
    d = L.services["dung"]
    yield "Does all the dung go somewhere?", d["all_garden_would_take_t"] + d["pack_string_goes_home_empty_t"] >= d["rotted_t"], {
        "made_t": d["rotted_t"], "gardens_take_t": d["all_garden_would_take_t"], "must_leave_t": round(d["rotted_t"] - d["all_garden_would_take_t"], 1)}, "S8 and S14"


def load_clamps(L):
    """What one root heap holds, in kg."""
    c = load_yaml(L.src / "ground.yaml")["clamps"]
    return round(0.5 * float(np.prod(c["core_m"])) * c["kg_per_m3"])


def work_and_wood(L):
    r, up, t = L.fit_y["rules"], L.goods_y["upkeep"], L.ground["totals"]
    wattle = next(j for j in up["jobs"] if j["name"] == "Wattle")
    booked = any(n.startswith("GD-") for n in wattle["where"])
    weave = 0 if booked else t["new_fence_m"] * r["weave_share"] / r["weave_m_day"]
    cow = L.fit_y["cow"]
    hay = (365 - cow["days_on_grass"]) * cow["dry_kg_day"] / cow["meadow_kg_ha"] / cow["mow_ha_day"] * (1 + cow["turn_and_carry"])
    hay = 0 if up.get("cow_hay_days") else hay
    need = up["works_used"] + weave + hay
    yield "Does the yearly upkeep fit the days set aside?", need <= r["works_days"] == sum(up["existing_works_days"]), {
        "S9 books": up["works_used"], "not booked, garden fences": round(weave), "not booked, cow's hay": round(hay), "total": round(need), "allowed": r["works_days"]}, f"{r['works_days'] - round(need)} days to spare. If roofing goes at half speed, it misses by {up['stress_gap_days']}"

    mend = 0 if booked else t["new_fence_m"] * r["weave_share"] * r["wattle_m3_m"]
    spare = up["headroom_after_m3"] - mend
    totals = L.rooms["totals"]
    yield "Does S12 count the same spare wood as S9?", abs(totals["spare_logs_m3_year"] - up["headroom_after_m3"]) < 0.1, {"S9 m3_year": round(up["headroom_after_m3"], 1), "S12 m3_year": totals["spare_logs_m3_year"]}, ""
    L.first_build = first_build(L, spare)

    g = L.growth
    yield "Can the same trees pay for grain and build the homes?", not g["problems"], {
        "years to build all four": g["years"], "boards sold a year at full size": g["settled"] and g["settled"]["boards"], "wood left that year m3": g["settled"] and g["settled"]["left_m3"]}, "Each tree, each day and each penny is used once"

    m, w = L.mill, L.mill["wheel"]
    hung = [s for s in L.goods_y["upkeep"]["jobs"] if s["name"] == "Mill wheel, weirs and walkways"]
    yield "Does the river turn the mill wheel?", not m["problems"] and w["kw"] >= w["needs_kw"], {"kW": w["kw"], "needs kW": w["needs_kw"], "days a year": w["turns_days"], "river m3/s": m["river"]["mean_m3s"]}, "S1, S6 and S15"
    shifts = sum(L.people["stages"][L.people["now"]]["months"]["work_days"]["mill"])
    settled, busiest = g["settled"]["saw_shifts"] if g["settled"] else 1e9, max(r["saw_shifts"] for r in g["steps"])  # Its own boards, the ones it sells and new homes' planks
    warm = sum(w["can_saw_by_month"][2:11])
    runs, short = w["can_saw_by_year"], lambda days, need: f"{sum(d < need for d in days)} of {len(days)}"
    yield "Can the saw do an ordinary year's work?", all(d > 0 for d in w["can_saw_by_month"][2:5]) and warm >= settled and w["hard_winter_saw_days"] >= busiest, {"can saw, days": w["can_saw_days"], "March to November": warm, "shifts once built": settled, "of those, its own boards": shifts, "days in a hard winter": w["hard_winter_saw_days"], "shifts in the busiest building year": busiest, "years too dry for the finished village, March to November": short(runs["march_to_november"], settled), "over the whole year": short(runs["whole_year"], settled), "years too dry for the busiest building year": short(runs["whole_year"], busiest)}, "S9 and S10. A dry year delays the next home"
    h = L.helgen
    slope = max(w["steepest_pct"] for w in L.grading["ways"] if w["id"] == "KC-1")
    yield "Can a loaded cart get from Helgen to the Inn?", not h["problems"] and max(slope, h["steepest_pct"]) <= 12, {"road m": h["length_m"], "steepest %": h["steepest_pct"], "gate to Inn %": slope, "two horses pull kg": h["uphill_kg"]["2"], "four pull kg": h["uphill_kg"]["4"]}, "S1, S3 and S5"
    leg = next(r for r in L.movement["routes"] if r["start"] == "Far side of the bridge" and r["end"] == "Sleeping Giant Inn")
    bars = [b["openings"][0]["width_m"] for b in L.S5["boundaries"] if b["id"] in ("BR-north-cart", "BR-south-cart")]
    bridge = next(w["steepest_pct"] for w in L.grading["ways"] if w["id"] == "KC-2")  # On the finished ground
    steep, tight = max(bridge, slope, h["steepest_pct"]), min(leg["narrowest"]["clear_width_m"], *bars)
    yield "Can a loaded cart carry on through the village and over the bridge?", steep <= 12 and len(bars) == 2 and tight >= h["wide_m"], {"steepest %": steep, "narrowest place m": tight, "cart road m": h["wide_m"]}, "S3, S5 and S6. Both directions, except in snow from December to February"
    yield "Are the wheel, weirs and walkways kept in repair?", bool(hung) and hung[0]["annual"] >= m["timber_a_year_m3"] and hung[0]["person_days"] >= m["weir_days"], {"S9 wood m3": hung and hung[0]["annual"], "wheel and weirs need m3": m["timber_a_year_m3"], "S9 days": hung and hung[0]["person_days"]}, "S6 and S9"


def fire(L):
    bare = [f"{p['burning']} would light {p['next_to_it']}" for p in L.firegap["pairs"] if p["lights"]]
    kept = {p["next_to_it"]: p["walls_that_would_light"] for p in L.firegap["pairs"] if p["walls_that_would_light"]}
    yield "Is every wall that a burning neighbour could light covered?", not bare, {"plastered": kept, "bare": bare}, "Heat only. Sparks and wind are left out"


def first_build(L, spare):
    """Wood to put up everything we added, against what the village has spare in a year."""
    added = {b["id"]: b["logs_m3"]["all"] for b in L.rooms["buildings"] if not b["known"]}
    homes = sum(v for k, v in added.items() if k.startswith("NH-"))
    parts = {"New homes": homes, "Stores, stables and privies": sum(added.values()) - homes, "Gates and fences": sum(b["timber_m3"] for b in L.S5["boundaries"]), "Garden fences": L.ground["totals"]["fence_wood_m3"]}
    return dict(parts_m3={k: round(v, 1) for k, v in parts.items()}, all_m3=round(sum(parts.values()), 1), spare_m3_year=round(spare, 1), years=L.growth["years"], without="Walkways, wheel, firewood racks and the bridge's scaffolding")


def words(L):
    text = {s["id"]: " ".join([s["teaches"], s["differs"], s["caption"], *s["notice"]]) for s in L.views_y["shots"]}
    guests = next(b["guests"] for b in L.rooms["buildings"] if b["id"] == "Sleeping Giant Inn")
    first = [b["night"]["first_water_min"] for b in L.services["fire"]["buildings"]]
    wall = next(r for r in json.loads((L.data / "bounds.json").read_text(encoding="utf-8"))["shut"] if r["who"] == "climb" and r["river"] == "open")["timber_m3"]["log_wall"]
    told = {
        "S01 homes": (len(L.days_y["homes"]), f"{len(L.days_y['homes'])} homes" in text["S01"]),
        "S04 guest beds": (guests, f"{guests} guest beds" in text["S04"]),
        "S03 minutes for river water": ([min(first), max(first)], f"{round(min(first))} to {round(max(first))} minutes" in text["S03"]),
        "S07 hours to clear snow": (L.services["snow"]["clearing_hours"], f"{L.services['snow']['clearing_hours']} hours" in text["S07"]),
        "S02 wall, years of wood": (round(wall / L.goods_y["upkeep"]["headroom_before_m3"], 1), f"{wall} m3" in text["S02"] and 3 < wall / L.goods_y["upkeep"]["headroom_before_m3"] < 4),
    }
    wrong = [k for k, (_, ok) in told.items() if not ok]
    yield "Do the captions match the sheets?", not wrong, {k: v for k, (v, _) in told.items()} | {"wrong": wrong}, "S15"
    known = {s["id"] for s in L.S13["surfaces"]}
    used = {f["kind"] for f in Scene(L.out.parent.name).faces if not f.get("colour")}
    yield "Does every material we draw have a colour on S13?", used <= known | OWN_COLOUR, {"used": len(used), "missing": sorted(used - known - OWN_COLOUR)}, "S13 and S15"


def reason(L):
    f = founding.run(L.out.parent.name)
    lost = [r["line"] for r in f["game"] if not r["ok"]]
    lost += [p for p in f["problems"] if "nothing guards" in p or "missing or replaced" in p or "no number to test" in p]
    yield "Does everything that works in the game work here?", not lost, {"works": sum(r["ours"] == "works" for r in f["game"]), "changed for a reason": sum(r["ours"] == "changed" for r in f["game"]), "broken": lost}, "The place itself"
    lost = [f"{r['what']}: {', '.join(r['why'])}" for r in f["sizes"] if not r["ok"]]
    yield "Did enlarging the village break anything?", not lost, {"numbers tested at both sizes": len(f["sizes"]), "broken": lost}, "Anything over twice as bad needs an answer"
    lost = [r["sheet"] for r in f["reviews"] if not r["ok"]]
    yield "Would the founders have stayed, sheet by sheet?", not lost, {"read": len(f["reviews"]) - len(lost), "not read, or no": lost}, "Each sheet read as a family deciding whether to unpack"


def health(L):
    left = {n: getattr(L, n)["problems"] for n in ("rooms", "ground", "shots") if getattr(L, n)["problems"]}
    yield "Do the layers' own tests pass?", not left, left or {"S12": 0, "S14": 0, "S15": 0}, ""
    stale = [f"{n} is older than {s}" for n, src in MADE_FROM.items() for s in src if L.when(n) < L.when(s)]
    yield "Is every drawing made from the newest data?", not stale, {"run again": stale}, ""
    answers = {a["id"]: a for a in L.services_y["answers"]}
    items = {i["id"] for i in L.S11["items"]}
    missing = []
    for need, where in L.fit_y["needs"].items():
        for i in where.get("services", []):
            if i not in answers or answers[i].get("where") == "open":
                missing.append(f"{need}: {i}")
        missing += [f"{need}: {i}" for i in where.get("S11", []) if i not in items]
    yield "Does every daily need have an answer?", not missing, {"needs": len(L.fit_y["needs"]), "without one": missing}, "S8 and S11"


def run(city):
    L, g = Layers(city), Grid(city)
    groups = {"A reason to be here": reason(L), "People": people(L), "Places": places(L, g), "Food": food(L), "Work and wood": work_and_wood(L), "Fire": fire(L), "Words and colours": words(L), "Loose ends": health(L)}
    checks = [dict(group=k, question=q, ok=bool(ok), values=v, note=n) for k, rows in groups.items() for q, ok, v, n in rows]
    stops = [o for o in L.fit_y["open"] if o["stops"]]
    out = dict(
        note="Compares what the sheets say. It can't tell whether a shared figure is true.",
        first_build=L.first_build, growth=L.growth, checks=checks, passed=sum(c["ok"] for c in checks), failed=[c["question"] for c in checks if not c["ok"]],
        answered=L.fit_y["answered"], open=L.fit_y["open"], challenge=L.fit_y["challenge"], stops_a_builder=len(stops), fits=all(c["ok"] for c in checks) and not stops,
    )
    (L.data / "fit.json").write_text(json.dumps(out, ensure_ascii=False, default=lambda x: x.item()), encoding="utf-8")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    done = run(sys.argv[1])
    for c in done["checks"]:
        print("ok  " if c["ok"] else "FAIL", c["question"], "" if c["ok"] and "-v" not in sys.argv else c["values"])
    print(f"{done['passed']} of {len(done['checks'])} agree. {len(done['answered'])} questions settled, {done['stops_a_builder']} left that would stop a builder.")
    sys.exit(not done["fits"])

"""Why does this place exist, and did our own enlargement break it?

python -m engine.founding riverwood

Reads atlas/founding.yaml, which comes before every other layer, and tests four things:
  1. Everything that visibly works in the game works here, or is a change with a reason.
  2. Nothing works at the game's size and fails at ours, or gets more than twice as bad without an answer.
  3. Someone read each finished sheet as a founder and would have stayed.
  4. Everything we enlarged has a real, measured place like it at our size.
Writes atlas/data/founding.json (local only). Exits 1 if anything fails. engine.atlas --check, validate_city.py and engine.fit
all call problems(), so no sheet passes while the place itself doesn't work.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

from engine.schema import load_yaml

ROOT = Path(__file__).resolve().parents[1]
YEAR = 365.25 * 86400


def measured_slope(level, over=10):
    """The steepest stretch of a finished road in percent, measured along the road itself over 10 m."""
    run = [0.0]
    for a, b in zip(level, level[1:]):
        run.append(run[-1] + math.dist(a[:2], b[:2]))
    worst, j = 0, 0
    for i in range(len(level)):
        while j < len(level) - 1 and run[j] - run[i] < over:
            j += 1
        if run[j] - run[i] >= over:
            worst = max(worst, abs(level[j][2] - level[i][2]) / (run[j] - run[i]) * 100)
    return worst


def facts(c, atlas, data):
    """Numbers the tests use, for one version of the design. `atlas` holds its settings, `data` what the engines worked out.

    Without `data` only the river and the road are known, which is enough to judge an old version from its settings alone.
    """
    from engine.hinterland import area_for_width

    def read(name):
        file = Path(data) / f"{name}.json" if data else None
        return json.loads(file.read_text(encoding="utf-8")) if file and file.exists() else None

    spec = load_yaml(Path(atlas).parent / "city.yaml")
    size, k, h = spec["enlargement"]["linear_scale_multiplier"], c["constants"], spec["hinterland"]
    flow = area_for_width(h["river_width_m"], h["width_curve"]) * 1e6 * k["runoff_mm"] / 1000 / YEAR
    river = dict(ours=flow / h["section_m2"], game=flow / k["game_section_m2"])
    mill = read("mill") if (Path(atlas) / "mill.yaml").exists() else None
    road = read("helgen") if (Path(atlas) / "helgen.yaml").exists() else None
    channel = (Path(atlas) / "flume.yaml").exists()
    got = dict(
        river_speed=river,
        wheel_speed=dict(ours=mill["gap"]["speed_m_s"] if mill else river["ours"], game=river["game"]),
        wheel_drive="river" if mill and not channel else "channel" if channel else "river, too slowly",
        helgen_slope=dict(ours=round(measured_slope(road["level_m"][0]), 1) if road else k["game_helgen_pct"], game=k["game_helgen_pct"]),
        helgen_ok=bool(road) and not road["problems"],
        size=size,
    )
    if road:
        got["helgen_climb"] = dict(ours=road["cart_up_min"], game=road["cart_up_min"] / size, estimate=True)
    if mill:
        got["wheel_ok"] = not mill["problems"] and mill["wheel"]["kw"] >= mill["wheel"]["needs_kw"] and min(mill["wheel"]["can_saw_by_month"][2:5]) > 0
        got["dry_floor"] = dict(ours=mill["storm"]["floor_above_water_m"])
    if data:
        serve, rooms, ground = read("services"), read("rooms"), read("ground")
        homes = {b["id"] for b in rooms["buildings"] if b["people"]}
        trips = serve["water"]["every_day"]["walk_m"]
        far = max(trips.values()) if homes <= set(trips) else float("inf")  # Every home, not just the game's six
        got["water_walk"] = dict(ours=far, game=far / size, estimate=True)
        inn = next(b for b in rooms["buildings"] if b["id"] == "Sleeping Giant Inn")
        got["inn_beds"], got["inn_people"] = inn["sleeps"], inn["people"]
        got["garden"], got["ground_ok"] = ground["totals"], not ground["problems"]
        first = max(b["night"]["first_water_min"] for b in serve["fire"]["buildings"])
        got["first_fire_water"] = dict(ours=first)
        got["snow"] = dict(ours=serve["snow"]["treading_hours"], game=serve["snow"]["treading_hours"] / size, estimate=True)
        got["pack_climb"] = dict(ours=k["pack_trail_m"], game=k["pack_trail_m"] / size, estimate=True)
        got["bridge_arch"] = dict(ours=k["bridge_arch_m"], game=k["bridge_arch_m"] / size)
        grown = read("growth")
        got["board_sale"] = (grown["settled"] or {}) | dict(ok=bool(grown["settled"]) and not grown["problems"], price_d=grown["board_price_d"], low_d=k["real_board_d"][0], high_d=k["real_board_d"][1])
    return got


def sale(s):
    """Whether a full village's boards cover an ordinary year's loss at a price someone really paid."""
    if not s["ok"]:
        return False, "Selling boards can't cover an ordinary year's loss"
    text = (
        f"At 44 people about {round(s['boards'], -1):,} boards a year go out at {s['price_d']}d each, which covers an ordinary year's loss with only "
        f"three guests a night at the Inn. About {round(s['sled_logs'], -1)} of the logs come down by sled in winter from further off. Real boards fetched {s['low_d']}d to {s['high_d']}d"
    )
    return s["price_d"] <= s["high_d"], text


def between(a, b):
    """The gap between two outlines that don't overlap."""
    def off(p, s, e):
        x, y = e[0] - s[0], e[1] - s[1]
        t = max(0, min(1, ((p[0] - s[0]) * x + (p[1] - s[1]) * y) / (x * x + y * y or 1)))
        return math.dist(p, (s[0] + t * x, s[1] + t * y))

    return min(off(p, r[k - 1], r[k]) for q, r in ((a, b), (b, a)) for p in q for k in range(len(r)))


def spacing(atlas, homes):
    """The gap from each home to its nearest neighbour, wall to wall."""
    at = {b["id"]: b["footprint_m"] for b in load_yaml(Path(atlas) / "draft/S4.yaml")["buildings"] if b["id"] in homes}
    return sorted(min(between(p, q) for m, q in at.items() if m != n) for n, p in at.items())


def our_size(atlas, data):
    """What the engines worked out for each enlarged feature, so nobody has to type it."""
    read = lambda file: json.loads(Path(file).read_text(encoding="utf-8"))
    spec, out = load_yaml(Path(atlas).parent / "city.yaml")["hinterland"], Path(data).parents[1]
    land, mill, bed = read(out / "hinterland.json"), read(Path(data) / "mill.json"), read(Path(data) / "grading.json")["river"]
    falls = {f["name"]: f for f in read(out / "water/report.json")["falls"]}
    flow = mill["river"]["mean_m3s"]
    gaps = spacing(atlas, {b["id"] for b in read(Path(data) / "rooms.json")["buildings"] if b["people"]})
    got = dict(
        river=dict(width_m=spec["pool_width_m"], depth_m=round(spec["section_m2"] / spec["pool_width_m"], 2), drawn_depth_m=bed["depth_m"], speed_m_s=mill["river"]["speed_m_s"], flow_m3s=flow, basin_km2=round(land["needed_basin_km2"])),
        river_in_spring=dict(width_m=spec["pool_width_m"], speed_m_s=mill["river"]["spring_speed_m_s"], flow_m3s=mill["river"]["spring_m3s"]),
        lake=dict(lake_km2=round(land["lake_km2"]), basin_km2=round(land["needed_basin_km2"]), flow_m3s=flow),
        winter=dict(usual_ice_days=mill["wheel"]["ice_days"], hard_winter_ice_days=mill["wheel"]["hard_winter_ice_days"]),
        three_falls=dict(falls=len(falls), total_drop_m=round(sum(f["drop_m"] for f in falls.values()), 1)),
        ledge=dict(width_m=spec["pool_width_m"], flow_m3s=flow),
        house_gaps=dict(usual_gap_m=round(gaps[len(gaps) // 2], 1), wide_gap_m=round(gaps[-1], 1)),
    )
    return got | {f"{n}_fall": dict(height_m=round(f["drop_m"], 1), width_m=round(f["lip_width_m"]), flow_m3s=flow) for n, f in falls.items()}


def apart(ours, real):
    """How many times our number is above or below the real one. Inside a real spread it is 1."""
    low, high = real if isinstance(real, list) else (real, real)
    if low <= ours <= high:
        return 1.0
    a, b = (ours, high) if ours > high else (low, ours)
    return a / b if b > 0 else math.inf


def real_places(c, sizes):
    """Each enlarged feature against real places. One place has to agree with every number at once."""
    most = c["real_within"]
    for f in c["enlarged"]:
        ours, why, close = {**f.get("ours", {}), **sizes.get(f["id"], {})}, [], []
        if f.get("invented"):
            if len(str(f["invented"])) < 30:
                why.append("our own invention, with no reason given")
        elif not f.get("exists") or any("-REC-" in s for s in f["exists"]):
            why.append("neither the game nor lore says it exists")
        lost = [k for k in f["match"] if k not in ours]
        if lost or len(f["match"]) < 2:
            why.append(f"nothing measures our {', '.join(lost)}" if lost else "one number is not enough to compare")
        for p in f.get("places") or []:
            if not lost and p.get("sources") and all(k in p for k in f["match"]):
                close.append((max(apart(ours[k], p[k]) for k in f["match"]), max(f["match"], key=lambda k: apart(ours[k], p[k])), p["name"]))
        best = min(close, default=None)
        if not best:
            why.append("no real place has all of these numbers")
        elif best[0] > most:
            why.append(f"the closest real place, {best[2]}, is {best[0]:.1f} times off in {best[1]}")
        yield dict(id=f["id"], what=f["what"], invented=f.get("invented"), ours={k: ours.get(k) for k in f["match"]}, place=best and best[2], off_times=best and round(best[0], 2), off_in=best and best[1],
                   places=f.get("places") or [], differs=f.get("differs"), ok=not why, why=why)


def unmatched(c):
    """Every kind of stretching has to name its real places, or say why it needs none."""
    known = {f["id"] for f in c["enlarged"]}
    for s in c["stretch"]:
        if not s.get("real") and not s.get("no_place"):
            yield f"{s['what']}: enlarged, with no real place like it"
        for r in set(s.get("real") or []) - known:
            yield f"{s['what']}: {r} is not listed under enlarged"


# Tests a line in the game comparison can name. Each returns whether it holds and the number behind it.
TESTS = {
    "river_turns_wheel": lambda f: (f["wheel_drive"] == "river" and f.get("wheel_ok", False), f"{f['wheel_speed']['ours']:.1f} m/s at the wheel, driven by the {f['wheel_drive']}"),
    "inn_open": lambda f: ("inn_beds" in f and f["inn_beds"] >= f["inn_people"] + 10, f"It sleeps {f.get('inn_beds', 0)}: the {f.get('inn_people', 0)} who live there, ten guests, and one more who has no home of their own"),
    "gardens_grow": lambda f: (f.get("ground_ok", False) and f["garden"]["new_garden_m2"] >= f["garden"]["needed_m2"], f"The food plan needs {f.get('garden', {}).get('needed_m2', 0):,} m² of new beds, and {f.get('garden', {}).get('new_garden_m2', 0):,} m² have a place and enough sun"),
    "boards_sold": lambda f: sale(f["board_sale"]) if "board_sale" in f else (False, "No books to read"),
    "cart_from_helgen": lambda f: (f["helgen_ok"], f"No slope on it is over {f['helgen_slope']['ours']:.0f}%"),
}


def compare(c, f, sheets=None):
    """Each thing that works in the game, and whether it works here."""
    for line in c["works_in_game"]:
        row = dict(id=line["id"], line=line["line"], ours=line["ours"])
        if line["ours"] == "changed":
            yield row | dict(ok=len(str(line.get("why") or "")) > 30 and bool(line.get("sources")), value=line.get("why") or "No reason given")
        elif line.get("test"):
            ok, value = TESTS[line["test"]](f)
            yield row | dict(ok=bool(ok), value=value)
        else:
            yield row | dict(ok=(sheets is None or line.get("shown_on") in sheets) and len(str(line.get("value") or "")) > 20, value=line.get("value") or "Nothing shows this")


def worse(m, v):
    """How many times worse it is at our size."""
    if "game" not in v or not v["game"] or not v["ours"]:
        return None
    return v["game"] / v["ours"] if m["better"] == "more" else v["ours"] / v["game"]


def enlarge(c, f):
    """Each key number at both sizes."""
    for m in c["measures"]:
        v = f.get(m["id"])
        if v is None:
            continue
        fits = lambda x: x is None or (("at_least" not in m or x >= m["at_least"]) and ("at_most" not in m or x <= m["at_most"]))
        times, said, why = worse(m, v), m.get("accepted") or {}, []
        if not (math.isfinite(v["ours"]) and v["ours"] > 0):
            why.append("this isn't a real amount")
        elif not fits(v["ours"]):
            why.append("our enlargement broke it" if fits(v.get("game")) and "game" in v else "fails at our size")
        if times and times > c["twice_as_bad"] and times > said.get("up_to", 0):
            why.append(f"{times:.1f} times worse than at the game's size" + ("" if said else ", and nobody has said why that's fine"))
        yield dict(id=m["id"], what=m["what"], unit=m["unit"], game=v.get("game"), ours=v["ours"], estimate=v.get("estimate", False), times_worse=times, answer=said.get("why"), ok=not why, why=why)


def fingerprint(c, atlas, sheet):
    """A short mark of what a sheet is made from. It changes when the design does, so an old reading stops counting."""
    text = "".join((Path(atlas) / n).read_text(encoding="utf-8") for n in c["read_from"][sheet])
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def signed(c, sheets, atlas=None):
    """Sheets that count as finished must have been read by a founder who would stay, as they are now."""
    by = {r["sheet"]: r for r in c.get("reviews") or []}
    for s in sheets:
        if s["status"] in ("waiting", "ready", "drafted"):
            continue
        r = by.get(s["id"])
        ok = bool(r and r.get("stay") is True and r.get("by") and r.get("read_on") and len(str(r.get("why") or "")) > 30)
        yield dict(sheet=s["id"], ok=ok, by=r and r.get("by"), on=r and str(r.get("read_on")), why=(r and r.get("why")) or "Nobody has read this sheet as a founder") | stale(c, atlas, r)


def stale(c, atlas, r):
    if not atlas or not r or str(r.get("seen")) == fingerprint(c, atlas, r["sheet"]):
        return {}
    return dict(ok=False, why=f"The sheet changed after {r['by']} read it. Read it again")


def judge(c, atlas, data):
    f = facts(c, atlas, data)
    sheets = {s["id"] for s in load_yaml(Path(atlas) / "sheets.yaml")["sheets"]} if (Path(atlas) / "sheets.yaml").exists() else None
    return list(compare(c, f, sheets)), list(enlarge(c, f))


def problems(city):
    """Everything that stops the place from making sense, as text."""
    atlas = ROOT / "cities" / city / "atlas"
    if not atlas.exists():
        return []
    if not (atlas / "founding.yaml").exists():
        return ["founding.yaml is missing. Say why the place exists before drawing any layer"]
    data = ROOT / "pipeline/cities" / city / "atlas/data"
    if not (data / "movement.json").exists():
        return []  # A fresh copy without the game's data can't measure anything
    c = load_yaml(atlas / "founding.yaml")
    lines, sizes = judge(c, atlas, data)
    bad = [f"In the game: {r['line']}. Here: {r['value']}" for r in lines if not r["ok"]]
    bad += [f"{r['what']}: {', '.join(r['why'])}" for r in sizes if not r["ok"]]
    bad += [f"{r['what']}: {', '.join(r['why'])}" for r in real_places(c, our_size(atlas, data)) if not r["ok"]] + list(unmatched(c))
    bad += [f"{m['id']}: no number to test" for m in c["measures"] if m["id"] not in {r["id"] for r in sizes}]
    known = {r["id"] for r in lines} | {r["id"] for r in sizes}
    for n in c["never_break"]:
        lost = [g for g in n["guarded_by"] if g not in known]
        if lost or not n["guarded_by"]:
            bad.append(f"{n['what']}: nothing guards this ({', '.join(lost) or 'empty'})")
    claims = {d["id"]: d for d in map(json.loads, (atlas.parent / "claims.jsonl").read_text(encoding="utf-8").splitlines())}
    for row in c["came_for"] + c["never_break"] + c["works_in_game"] + c["enlarged"] + [p | dict(what=p["name"]) for f in c["enlarged"] for p in f.get("places") or []]:
        for s in (row.get("sources") or []) + (row.get("exists") or []):
            if s not in claims or claims[s]["notes"].startswith("SUPERSEDED"):
                bad.append(f"{row.get('id') or row['what']}: {s} is missing or replaced")
    bad += [f"{r['sheet']}: {r['why']}" for r in signed(c, load_yaml(atlas / "sheets.yaml")["sheets"], atlas) if not r["ok"]]
    return bad


def run(city):
    atlas, data = ROOT / "cities" / city / "atlas", ROOT / "pipeline/cities" / city / "atlas/data"
    c = load_yaml(atlas / "founding.yaml")
    lines, sizes = judge(c, atlas, data)
    out = dict(
        note="Tests whether the place works, not whether it is beautiful. Reasons are ours unless a source is named.",
        question=c["question"], came_for=c["came_for"], keeps_them=c["keeps_them"], never_break=c["never_break"], stretch=c["stretch"], twice_as_bad=c["twice_as_bad"],
        game=lines, sizes=sizes, real=list(real_places(c, our_size(atlas, data))), reviews=list(signed(c, load_yaml(atlas / "sheets.yaml")["sheets"], atlas)), problems=problems(city),
    )
    (data / "founding.json").write_text(json.dumps(out, ensure_ascii=False, default=str), encoding="utf-8")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--seen" in sys.argv:  # What to write as `seen` after reading a sheet
        where = ROOT / "cities" / sys.argv[1] / "atlas"
        rules = load_yaml(where / "founding.yaml")
        print("\n".join(f"{n}: {fingerprint(rules, where, n)}" for n in rules["read_from"]))
        sys.exit()
    got = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    for r in got["game"]:
        print("ok  " if r["ok"] else "FAIL", r["line"], "|", r["ours"], "|", r["value"])
    for r in got["sizes"]:
        number = lambda x: "-" if x is None else f"{x:.2f}"
        print("ok  " if r["ok"] else "FAIL", r["what"], f"| game size {number(r['game'])}, ours {number(r['ours'])} {r['unit']}", f"| {r['times_worse']:.1f}x worse" if r["times_worse"] else "", "|", "; ".join(r["why"]))
    for r in got["real"]:
        print("ok  " if r["ok"] else "FAIL", r["what"], "|", r["ours"], "|", f"{r['place']}, {r['off_times']}x off in {r['off_in']}" if r["place"] else "no real place", "|", "ours, invented" if r["invented"] else "", "; ".join(r["why"]))
    print("\n".join(got["problems"]) or "Nothing here would have made the founders leave.")
    sys.exit(bool(got["problems"]))

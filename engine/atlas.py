"""Plan data for a place's drawing sheets, and the checks every sheet must pass.

python -m engine.atlas riverwood           write the land and water data
python -m engine.atlas riverwood --check   test the drafted sheets
"""

from __future__ import annotations

import json
import re
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, label, map_coordinates

from engine import cliffs, terrain
from engine.adapters import meshes
from engine.adapters import skyrim as sk
from engine.layout import Layout, narrow
from engine.schema import load_yaml

KINDS = {"game", "measured", "calculated", "source", "design", "open"}
SLOPE = (5, 7.5, 15, 30, 60)


def paths(city):
    return sk.ROOT / "pipeline/cities" / city / "atlas", sk.ROOT / "cities" / city / "atlas"


def outline(model, ref, load, scale):
    """Wall footprint of a game building as a rectangle, at its own size in metres."""
    tri = load(model) * ref["scale"]
    low = tri[(tri[:, :, 2].mean(1) > 0) & (tri[:, :, 2].mean(1) < 2 * scale)].reshape(-1, 3)
    (x0, y0), (x1, y1) = np.percentile(low[:, :2], [1, 99], axis=0)
    box = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
    spin = cliffs.turn(np.array([0, 0, ref["rot_rad"][2]]))[:2, :2]
    return box @ spin.T / scale


def lines(z, levels, x, y):
    from contourpy import contour_generator

    made = contour_generator(x=x, y=y, z=z)
    return {float(v): [p.round(1).tolist() for p in made.lines(v) if len(p) > 12] for v in levels}


def rings(mask, x, y, least=40):
    from contourpy import contour_generator

    pad = np.pad(mask.astype(float), 1)
    step = x[1] - x[0]
    gx, gy = np.r_[x[0] - step, x, x[-1] + step], np.r_[y[0] + step, y, y[-1] - step]
    out = contour_generator(x=gx, y=gy, z=pad).lines(0.5)
    return [p.round(1).tolist() for p in out if len(p) > least]


def inside(p, x, y):
    return x[0] <= p[0] <= x[-1] and y[-1] <= p[1] <= y[0]


def export(city):
    s, cfg, g = terrain.build(city)
    out, drafts = paths(city)
    core = load_yaml(drafts / "next.yaml")["core"]
    move = Layout(core)
    folder = out / "data"
    folder.mkdir(parents=True, exist_ok=True)
    spec, fac, step, origin = s.spec, s.factor, g["step"], g["origin"]
    natural = s.plot["base"]  # Surveyed ground, before erosion, roads or gates.
    n = natural.shape[0]
    x, y = origin[0] + np.arange(n) * step, origin[1] - np.arange(n) * step
    wet, plane = s.plot["wet"], s.plot["plane"]
    natural, wet = narrow(natural, wet, plane, step, core["bank_in_m"])

    low, high = float(natural.min()), float(natural.max())
    code = np.round((natural - low) / (high - low) * 65535).astype(np.uint16)
    Image.fromarray(code).save(folder / "ground_16bit.png")

    dy, dx = np.gradient(natural, step)
    slope = 100 * np.hypot(dx, dy)
    classes = np.digitize(slope, SLOPE).astype(np.uint8)
    classes[wet] = 255
    Image.fromarray(classes).save(folder / "slope_class.png")

    refs = [r for r in s.refs.values() if not r["disabled"] and not r["enable_parent"]]
    data = dict(load=cliffs.library())
    dry = ~wet
    ids, _ = label(wet)
    reach = [k for k in np.unique(ids) if k and (ids == k).sum() * step**2 > 200]
    water = [
        dict(area_m2=round(float((ids == k).sum() * step**2)), rings=rings(ids == k, x, y), low_m=round(float(plane[ids == k].min()), 2), high_m=round(float(plane[ids == k].max()), 2))
        for k in reach
    ]

    scale = spec["terrain"]["game_units_per_m"]
    load = meshes.library(sk.DEFAULT_ESM.parent)
    here = lambda r: (np.array(r["game_xyz"][:2]) * fac).round(2).tolist()
    level = lambda r: round(float((r["game_xyz"][2] - s.datum) * fac), 2)
    plan = spec["atlas"]
    # Parts of one building keep their real distance from it. Only the ground between buildings is enlarged.
    beside = lambda k, home: (np.array(here(s.refs[home])) + (np.array(s.refs[k]["game_xyz"][:2]) - s.refs[home]["game_xyz"][:2]) / scale).round(2).tolist()
    kept = []
    for row in plan["landmarks"]:
        r = s.refs[row["id"]]
        item = dict(id=row["id"], name=row["name"], what=row["what"], at_m=here(r), level_m=level(r), basis="game")
        if row.get("part_of"):
            item.update(at_m=beside(row["id"], row["part_of"]), part_of=row["part_of"])
        if row.get("door"):
            item["door"] = dict(id=row["door"], at_m=beside(row["door"], row["id"]))
        if row.get("footprint"):
            box = outline(r["model"], r, load, scale)
            item["footprint_m"] = (box + here(r)).round(2).tolist()
            item["size_m"] = np.linalg.norm(np.diff(box[:3], axis=0), axis=1).round(1).tolist()
        kept.append(item)
    home = {}
    for item in kept:  # Draw the village in. A part goes with its building
        shape = item.get("footprint_m") or [item["at_m"]]
        by = home[item["part_of"]] if item.get("part_of") in home else np.zeros(2) if item["name"] in core["keep"] or item.get("part_of") else move.shift(shape)
        home[item["id"]] = by
        add = lambda p: (np.array(p) + by).round(2).tolist()
        item.update(game_at_m=item["at_m"], at_m=add(item["at_m"]))
        if "door" in item:
            item["door"]["at_m"] = add(item["door"]["at_m"])
        if "footprint_m" in item:
            item["footprint_m"] = add(item["footprint_m"])
    traces = {
        k: [move(here(r)).round(2).tolist() for r in refs if re.search(p, r["name"]) and inside(here(r), x, y)] for k, p in plan["traces"].items()
    }
    gap = plan["rock_step_m"]
    top, *_ = cliffs.rock_top(refs, data["load"], fac, s.datum, [x[0], y[-1]], [x[-1], y[0]], gap)
    top = top[::-1]  # Row 0 at the north edge, like every other grid here.
    rows, cols = (np.arange(k) + 0.5 for k in top.shape)
    at = np.stack(np.meshgrid(x[0] + cols * gap, y[0] - rows * gap), -1).reshape(-1, 2)
    under = map_coordinates(natural, [(y[0] - at[:, 1]) / step, (at[:, 0] - x[0]) / step], order=1, mode="nearest").reshape(top.shape)
    rock = top - under > plan["rock_height_m"]
    Image.fromarray((rock * 255).astype(np.uint8)).save(folder / "rock.png")
    chains = [[here(s.refs[k]) for k in c] for c in spec["calibration"]["road_chains"]]
    built = json.loads((g["folder"] / "water/report.json").read_text(encoding="utf-8"))
    sheet = dict(
        city=city,
        axes="metres east (x) and metres north (y, negative here); z above the village water level",
        window=dict(west=float(x[0]), east=float(x[-1]), north=float(y[0]), south=float(y[-1]), pixels=n, step_m=float(step)),
        ground=dict(file="ground_16bit.png", formula="z = low + pixel / 65535 * (high - low)", low=low, high=high, basis="game",
                    note="The game's own ground at the enlarged size. No erosion, roads or gates. Survey points are 4.2 m apart."),
        slope=dict(file="slope_class.png", water=255, upper_pct=[*SLOPE, None], basis="calculated"),
        contours_m=lines(np.where(wet, np.nan, natural), range(5 * int(np.ceil(low / 5)), int(high), 5), x, y),
        water=dict(basis="game", bodies=water, pool_levels_m={k: v["game_m"] for k, v in built["pools"].items()}, falls=built["falls"]),
        landmarks=kept,
        traces=dict(basis="game", points=traces),
        rock=dict(file="rock.png", step_m=gap, basis="game", note="Rock and cliff models standing over 0.5 m above the ground. The ground alone hides them."),
        game_road_points=chains,
        enlargement=spec["enlargement"]["linear_scale_multiplier"],
    )
    (folder / "land.json").write_text(json.dumps(sheet), encoding="utf-8")
    study = {k: v for k, v in json.loads((g["folder"] / "landscape/roads.json").read_text(encoding="utf-8")).items()}
    (folder / "rough_study.json").write_text(json.dumps(dict(status="rough study, not approved", roads_xyz_m=study)), encoding="utf-8")
    dist = distance_transform_edt(dry) * step
    return sheet, dict(dry_ha=round(float(dry.sum() * step**2 / 1e4), 1), rock_share=round(float(rock.mean()), 3), traces={k: len(v) for k, v in traces.items()}, gentle_near_river_ha=round(float((dry & (slope < 15) & (dist < 150)).sum() * step**2 / 1e4), 1))


def ledger(file):
    """Every claim, and the ones a newer claim replaced."""
    rows = {}
    for text in file.read_text(encoding="utf-8").splitlines():
        if text.strip():
            row = json.loads(text)
            rows[row["id"]] = row
    old = set()
    for key, row in rows.items():
        note = row.get("notes") or ""
        old |= set(re.findall(r"Supersedes (RW-[A-Z]+-\d+)", note))
        if re.match(r"Superseded by RW-", note):
            old.add(key)
    return rows, old


def cited(item, claims, old):
    """What is wrong with the claims an item leans on."""
    given = item.get("sources") or []
    for key in re.findall(r"RW-[A-Z]+-\d+", " ".join(map(str, given if isinstance(given, list) else [given]))):
        if key not in claims:
            yield f"{key} is not in the claims ledger"
        elif key in old:
            yield f"{key} has been replaced by a newer claim"
        elif claims[key]["tier"] == "tier4_reconstruction":
            if item.get("basis") in ("source", "game", "measured"):
                yield f"{key} is our own hypothesis, so the basis should be calculated or design"
        elif not claims[key]["verified"]:
            yield f"{key} is not verified, so do not use it"


def strips(draft, data):
    """Problems with the ways a sheet asks others to keep clear, and with map points that have no card of their own."""
    file = data / "movement.json"
    if not draft.get("keep_clear") or not file.exists():
        return
    moves = json.loads(file.read_text(encoding="utf-8"))
    if "walkable" not in moves:
        return
    grid = moves["walkable"]
    code = np.asarray(Image.open(data / grid["file"]))
    lines = []
    for strip in draft["keep_clear"]:
        p = np.array(strip["path_m"], float)
        p = np.vstack([np.linspace(a, b, max(2, int(np.hypot(*(b - a))) + 1)) for a, b in zip(p[:-1], p[1:])])
        lines.append(p)
        i = np.clip(((grid["north"] - p[:, 1]) / grid["step_m"]).round().astype(int), 0, code.shape[0] - 1)
        j = np.clip(((p[:, 0] - grid["west"]) / grid["step_m"]).round().astype(int), 0, code.shape[1] - 1)
        for value, what in ((1, "water"), (2, "rock"), (3, "a building")):
            share = float((code[i, j] == value).mean())
            if share > 0.02:  # Two points in a hundred allows for the size of a survey cell.
                yield f"{strip['id']}: {share:.0%} of the strip crosses {what}"
    shown = [str(i["shows"]) for i in draft.get("items") or [] if i.get("shows")]
    left = draft.get("left_behind") or {}
    for name, new in left.items():
        if new not in [k["id"] for k in draft["keep_clear"]]:
            yield f"{name}: said to be replaced by {new}, which isn't on the sheet"
    for spot in moves["pinch_points"] + moves["tight_spots"]:
        if spot["id"] in left:
            continue
        gap = min(np.hypot(*(p - spot["at_m"]).T).min() for p in lines)
        if gap > 6 and spot.get("passes_a_day", 8) >= 8:  # A quiet path needs no strip of its own
            yield f"{spot['id']}: {gap:.0f} m from the nearest keep-clear strip"
    for name in [s["id"] for s in moves["pinch_points"] + moves["tight_spots"]] + list(moves["buildings"]):
        if shown.count(name) != 1:
            yield f"{name}: needs one card of its own (shows: {name}), has {shown.count(name)}"


def check(city):
    """Problems in the drafted sheets, as text."""
    out, drafts = paths(city)
    claims, old = ledger(drafts.parent / "claims.jsonl")
    land = json.loads((out / "data/land.json").read_text(encoding="utf-8"))
    register = load_yaml(drafts / "sheets.yaml")
    known = {r["id"]: np.array(r["at_m"]) for r in land["landmarks"]}
    w = land["window"]
    code = np.asarray(Image.open(out / "data/ground_16bit.png")).astype(float)
    z = land["ground"]["low"] + code / 65535 * (land["ground"]["high"] - land["ground"]["low"])
    from engine import founding

    bad, seen = [f"Why it exists: {text}" for text in founding.problems(city)], set()
    for sheet in register["sheets"]:
        file = drafts / "draft" / f"{sheet['id']}.yaml"
        if sheet.get("drawn_from"):  # Drawn straight from a data file, which has its own engine and tests
            if not (drafts / sheet["drawn_from"]).exists():
                bad.append(f"{sheet['id']}: {sheet['drawn_from']} is missing")
            continue
        if not file.exists():
            if sheet["status"] not in ("waiting", "ready"):
                bad.append(f"{sheet['id']}: status is {sheet['status']} but {file.name} is missing")
            continue
        draft = load_yaml(file)
        items = draft.get("items") or []
        bad += [f"{sheet['id']} {text}" for text in strips(draft, out / "data")]
        if sheet.get("places_buildings"):
            from engine import plots  # It builds on this file, so it cannot load first.

            bad += [f"{sheet['id']} {text}" for text in plots.problems(draft, city)]
        if sheet.get("draws_boundaries"):
            from engine import bounds

            bad += [f"{sheet['id']} {text}" for text in bounds.problems(draft, city)]
        if sheet.get("shapes_ground"):
            from engine import grading

            bad += [f"{sheet['id']} {text}" for text in grading.problems(draft, city)]
        shown = {i.get("game_ref") for i in items}
        bad += [f"{sheet['id']}: {r['name']} ({r['id']}) is missing" for r in land["landmarks"] if sheet.get("show_landmarks") and r["id"] not in shown]
        for k, item in enumerate(items):
            name = f"{sheet['id']} {item.get('id', k)}"
            if item.get("id") in seen:
                bad.append(f"{name}: id used twice")
            seen.add(item.get("id"))
            for field in ("id", "name", "job", "why", "basis"):
                if not str(item.get(field) or "").strip():
                    bad.append(f"{name}: no {field}")
            bad += [f"{name}: {text}" for text in cited(item, claims, old)]
            basis = item.get("basis")
            if basis not in KINDS:
                bad.append(f"{name}: basis must be one of {', '.join(sorted(KINDS))}")
            if basis in ("source", "calculated") and not item.get("sources"):
                bad.append(f"{name}: basis is {basis} but no sources are given")
            if basis == "open" and not str(item.get("question") or "").endswith("?"):
                bad.append(f"{name}: an open item needs a question")
            if basis != "open" and re.search(r"\b(tbd|todo|unknown)\b", json.dumps(item, default=str), re.I):
                bad.append(f"{name}: says it is unknown, so its basis should be open")
            at = item.get("at_m")
            if at is None:
                continue
            p = np.array(at, float).reshape(-1, 2)
            if ((p[:, 0] < w["west"]) | (p[:, 0] > w["east"]) | (p[:, 1] > w["north"]) | (p[:, 1] < w["south"])).any():
                bad.append(f"{name}: outside the window")
                continue
            ref = item.get("game_ref")
            if ref and (ref not in known or np.linalg.norm(known[ref] - p.mean(0)) > 1 + float(item.get("moved_m") or 0)):
                bad.append(f"{name}: not where {ref} is in the game data. Give moved_m and say why if this is deliberate")
            if item.get("footprint"):
                i = np.clip(((w["north"] - p[:, 1]) / w["step_m"]).round().astype(int), 0, w["pixels"] - 1)
                j = np.clip(((p[:, 0] - w["west"]) / w["step_m"]).round().astype(int), 0, w["pixels"] - 1)
                fall = float(np.ptp(z[i, j]))
                if fall > 0.5 and not item.get("ground_treatment"):
                    bad.append(f"{name}: ground falls {fall:.1f} m under it, so say how it meets the ground")
    return bad


def main(argv):
    city = argv[0]
    if "--check" in argv:
        bad = check(city)
        drafts = sorted(f.stem for f in (paths(city)[1] / "draft").glob("*.yaml"))
        fine = f"OK: {', '.join(drafts)} complete and consistent. This does not judge the design." if drafts else "Nothing has been drafted yet."
        print("\n".join(bad) or fine)
        return int(bool(bad))
    sheet, facts = export(city)
    print(json.dumps(dict(facts, water_bodies=[{k: b[k] for k in ("area_m2", "low_m", "high_m")} for b in sheet["water"]["bodies"]], landmarks=[(r["name"], r["at_m"], r["level_m"], r.get("size_m")) for r in sheet["landmarks"]], contour_levels=len(sheet["contours_m"])), indent=0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

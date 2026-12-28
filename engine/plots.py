"""Where new homes really fit in Riverwood, for sheet S4.

Run: python -m engine.plots riverwood        (under a minute, after engine.movement and an S3 with keep-clear strips)

Slides a real house footprint over the village ground in every direction and keeps the places that stay dry, need
little digging and miss water, rock, buildings, the forge hearth and the S3 strips. It also tests pulling the street
buildings back to the game's distances, and looks for a log-rolling bank and a path to water the horses.
Writes plots.json beside the atlas data. It offers sites. It does not choose them.
"""

import json
import math
import re
import sys

import numpy as np
from matplotlib.path import Path as Shape
from PIL import Image
from scipy.ndimage import distance_transform_edt, maximum_filter, minimum_filter
from scipy.signal import fftconvolve
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from engine import hydrology as hy
from engine import movement as mv
from engine.landfacts import shade_season, sun_hours
from engine.schema import load_yaml

TURN_DEG = 15


def box(size, deg, at=(0, 0)):
    """Corners of a rectangle whose long side points deg anticlockwise from east."""
    a, b = np.array(size, float) / 2
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[a, b], [-a, b], [-a, -b], [a, -b]]) @ np.array([[c, s], [-s, c]]) + np.asarray(at, float)


def stamp(size, deg, step):
    """Cells a rectangle touches, as a mask centred on one cell. Rows run south, like the survey."""
    n = math.ceil(math.hypot(*size) / 2 / step) + 1
    k = np.arange(-n, n + 1) * step
    x, y = np.meshgrid(k, -k)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    grow = step / 2 * (abs(c) + abs(s))  # Half a cell, seen along the wall. A turned wall clips more corners.
    return (np.abs(x * c + y * s) <= size[0] / 2 + grow) & (np.abs(y * c - x * s) <= size[1] / 2 + grow)


def off_lines(g, strips, half):
    """Metres from each cell to the edge of the nearest strip. Negative inside one."""
    gap = np.full(g.z.shape, np.inf)
    for s in strips:
        d = cKDTree(mv.even(np.array(s["path_m"], float))).query(g.xy.reshape(-1, 2))[0].reshape(g.z.shape)
        gap = np.minimum(gap, d - half[s["id"]])
    return gap


def ring(corners):
    """Points every half metre round a building."""
    return mv.even(np.vstack([corners, corners[:1]]))


def off_buildings(g, footprints):
    """Metres from each cell to the nearest wall, and zero inside a building."""
    flat = g.xy.reshape(-1, 2)
    gap = np.full(len(flat), np.inf)
    for f in footprints:
        gap = np.minimum(gap, np.where(Shape(f).contains_points(flat), 0, cKDTree(ring(f)).query(flat)[0]))
    return gap.reshape(g.z.shape)


def buildable(g, cfg, hearth, strip_gap, footprints):
    """Cells a house may stand on, before asking how much the ground falls."""
    far = lambda mask: distance_transform_edt(~mask) * g.step if mask.any() else np.full(mask.shape, np.inf)
    dry = (g.flood == 0) | (g.flood > cfg["stay_dry_m"])
    ok = dry & ~g.wet & ~g.deck & (off_buildings(g, footprints) >= cfg["building_gap_m"]) & (far(g.rock) >= cfg["rock_gap_m"]) & (strip_gap >= 0)
    return ok & (np.hypot(*np.moveaxis(g.xy - np.asarray(hearth, float), -1, 0)) >= cfg["hearth"]["clear_m"])


def fits(z, ok, size, deg, step, fall_m):
    """Middles where a whole house of this size and direction can stand, and the fall of the ground under it."""
    foot = stamp(size, deg, step)
    fall = maximum_filter(z, footprint=foot) - minimum_filter(z, footprint=foot)
    return minimum_filter(ok, footprint=foot, mode="constant", cval=False) & (fall <= fall_m), fall


def share(mask, size, deg, step):
    foot = stamp(size, deg, step).astype(float)
    return np.clip(fftconvolve(mask.astype(float), foot[::-1, ::-1], mode="same") / foot.sum(), 0, 1)


def choose(xy, score, apart, most):
    """Best places first, leaving a gap between them."""
    kept = []
    for k in np.argsort(score, kind="stable"):
        if not np.isfinite(score[k]) or len(kept) == most:
            break
        if all(math.dist(xy[k], xy[j]) >= apart for j in kept):
            kept.append(int(k))
    return kept


def find_sites(g, cfg, ok, gentle, daily):
    """The best direction at every cell, then the sites with the least daily walking."""
    best = np.full(g.z.shape, -1.0)
    turn, fall = np.zeros(g.z.shape), np.full(g.z.shape, np.nan)
    turns = {}
    long_ok = np.zeros(g.z.shape, bool)
    for deg in range(0, 180, TURN_DEG):
        yes, drop = fits(g.z, ok, cfg["house_m"], deg, g.step, cfg["fall_m"])
        long_ok |= fits(g.z, ok, cfg["long_house_m"], deg, g.step, cfg["fall_m"])[0]
        turns[deg] = yes
        yard = share(gentle, cfg["yard_m"], deg, g.step)
        worth = np.where(yes & (yard >= cfg["yard_least"]), yard + 1e-3 * (cfg["fall_m"] - drop), -1)
        better = worth > best
        best[better], turn[better], fall[better] = worth[better], deg, drop[better]
    x, y = g.xy[..., 0], g.xy[..., 1]
    west, east, south, north = cfg["box_m"]
    good = (best >= 0) & (x > west) & (x < east) & (y > south) & (y < north)
    kept = choose(g.xy.reshape(-1, 2), np.where(good, daily, np.inf).ravel(), cfg["site_apart_m"], cfg["most_sites"])
    return kept, good, best, turn, fall, long_ok, turns


def street_line(strips, cfg):
    return mv.even(np.array(next(s for s in strips if s["id"] == cfg["street"])["path_m"], float))


def under(g, corners):
    """Cells inside a footprint."""
    return Shape(corners).contains_points(g.xy.reshape(-1, 2)).reshape(g.z.shape)


def pull_in(g, cfg, marks, line, strips, hearth):
    """Slide each street building straight towards the street until its door is as far from it as in the game.

    clear_move_m is how far it gets before it stands on a strip it did not already touch, on water or on rock.
    """
    zone = {s["id"]: off_lines(g, [s], cfg["strip_half_m"]) < 0 for s in strips}
    zone |= dict(water=g.wet, rock=g.rock & ~g.house)
    hits = lambda f: {k for k, bad in zone.items() if (under(g, f) & bad).any()}
    rows = []
    for name, want in cfg["street_buildings"].items():
        foot, door = np.array(marks[name]["footprint_m"], float), np.array(marks[name]["door"]["at_m"], float)
        d = np.linalg.norm(line - door, axis=1)
        toward = (line[d.argmin()] - door) / max(d.min(), 1e-9)
        move = max(0.0, float(d.min()) - want["door_m"])
        now, clear = hits(foot), 0.0
        for far in np.arange(0.5, move + 0.25, 0.5):
            if hits(foot + toward * far) - now:
                break
            clear = min(float(far), move)
        end = foot + toward * move
        z, flood = g.z[under(g, end)], g.flood[under(g, end)]
        row = dict(
            name=name, door_to_street_m=round(float(d.min()), 1), door_to_street_in_game_m=want["door_m"], move_m=round(move, 1), clear_move_m=round(clear, 1),
            touches_now=sorted(now), touches_moved=sorted(hits(end)), footprint_m=end.round(1).tolist(), fall_m=round(float(np.ptp(z)), 1),
            floods_at_m=int(flood[flood > 0].min()) if (flood > 0).any() else None,
        )
        if name == cfg["hearth"]["goes_with"]:  # The hearth moves with its house, towards other people's thatch.
            others = {n: ring(np.array(marks[n]["footprint_m"], float)) for n in cfg["street_buildings"] if n != name}
            row["hearth_to_other_roofs_m"] = {n: round(float(np.linalg.norm(w - (np.array(hearth) + toward * move), axis=1).min()), 1) for n, w in others.items()}
        rows.append(row)
    return rows


def gaps(rows):
    """Least distance between the walls of each pair of buildings, in metres."""
    wall = {r["name"]: ring(np.array(r["footprint_m"])) for r in rows}
    names = list(wall)
    return {f"{a} to {b}": round(float(cKDTree(wall[a]).query(wall[b])[0].min()), 1) for i, a in enumerate(names) for b in names[i + 1 :]}


def log_banks(g, cfg, cost, strip_gap, count=5):
    """Dry, gentle places on the village side beside the mill arm where logs could be rolled in."""
    c = cfg["log_bank"]
    edge = distance_transform_edt(~g.wet) * g.step
    ok = g.bank & g.free & ~g.deck & (edge <= c["reach_m"]) & (g.slope <= c["gentle_pct"]) & (g.xy[..., 0] > c["west"]) & (g.xy[..., 0] < c["east"])
    kept = choose(g.xy.reshape(-1, 2), np.where(ok, cost, np.inf).ravel(), c["apart_m"], count)
    return [dict(at_m=g.xy.reshape(-1, 2)[k].round(1).tolist(), above_water_m=round(float(g.z.ravel()[k]), 1), slope_pct=round(float(g.slope.ravel()[k])),
                 from_south_road_m=round(float(cost.ravel()[k])), to_strip_edge_m=round(float(strip_gap.ravel()[k]), 1)) for k in kept]


def lead_horses(g, shore, start, caps):
    """The gentlest way to lead a horse to water, and the shortest line that keeps to it."""
    flat = g.xy.reshape(-1, 2)
    for cap in caps:
        ok = g.free & (g.deck | (g.slope <= cap))
        a = g.cell(start, ok)
        if math.dist(flat[a], start) > 8 or not (shore & ok).any():
            continue
        cost, back = dijkstra(hy.street_graph(ok).tocsr() * g.step, directed=False, indices=a, return_predecessors=True)
        cost = np.where((shore & ok).ravel(), cost, np.inf)
        if np.isfinite(cost.min()):
            k = int(cost.argmin())
            nodes = g.path(back, k)
            return dict(bank_m=flat[k].round(1).tolist(), length_m=round(float(mv.chain(flat[nodes])[-1])), steepest_ground_pct=cap, floods_at_m=mv.cut_at(g, nodes),
                        line_m=flat[np.r_[nodes[:: max(1, len(nodes) // 40)], nodes[-1]]].round(1).tolist())
    return None


def run(city):
    s = mv.survey(city)
    out, drafts, move, land, at, g, marks = (s[k] for k in ("out", "drafts", "cfg", "land", "at", "g", "marks"))
    cfg = load_yaml(drafts / "plots.yaml")
    strips = load_yaml(drafts / "draft/S3.yaml")["keep_clear"]
    moved = json.loads((out / "data/movement.json").read_text(encoding="utf-8"))
    flat = g.xy.reshape(-1, 2)
    strip_gap = off_lines(g, strips, cfg["strip_half_m"])
    hearth = marks[cfg["hearth"]["name"]]["at_m"]
    standing = {n: np.array(m["footprint_m"], float) for n, m in marks.items() if m.get("footprint_m")}
    ok = buildable(g, cfg, hearth, strip_gap, standing.values())
    gentle = g.free & (off_buildings(g, standing.values()) > 0) & ~g.deck & (g.slope <= cfg["yard_pct"]) & (strip_gap >= 0)

    door = lambda n: marks[n].get("door", {}).get("at_m", marks[n]["at_m"])
    south = next(r for r in moved["routes"] if r["start"] == "South road")["line_m"][0][:2]
    ends = {"bucket marker": at(move["draw"]["fill"]), "Trader": door("Riverwood Trader"), "Inn": door("Sleeping Giant Inn"), "Sawmill": marks["Sawmill"]["at_m"], "South road": south, "Horse trough": at(move["draw"]["pour"])}
    names = list(ends)
    cost, back = g.reach([g.cell(p) for p in ends.values()], move["foot"])
    away = dict(zip(names, cost))
    daily = (away["bucket marker"] + away["Trader"]).reshape(g.z.shape)
    kept, good, best, turn, fall, long_ok, turns = find_sites(g, cfg, ok, gentle, daily)
    length = lambda n, k: round(float(mv.chain(flat[g.path(back[names.index(n)], k)])[-1]))

    x, y = flat[kept].T
    lit = {d: sun_hours(land.height, x, y, 45, dec)[0] for d, dec in (("midwinter", -23.44), ("equinox", 0.0))}
    dark, _ = shade_season(land.height, x, y, 45)  # In steps as fine as S1, or the two sheets disagree
    walls = {n: ring(f) for n, f in standing.items()}
    line = street_line(strips, cfg)
    speed = s["spec"]["infrastructure"]["water"]["collection"]
    pace, fill_s = speed["speeds"]["clear"], speed["river_service_s"]["clear"]
    sites = []
    for n, k in enumerate(kept):
        i = np.unravel_index(k, g.z.shape)
        foot = box(cfg["house_m"], turn[i], flat[k])
        near = {b: float(cKDTree(w).query(ring(foot))[0].min()) for b, w in walls.items()}
        who = min(near, key=near.get)
        water = length("bucket marker", k)
        tangent = np.degrees(np.arctan2(*(line[min(len(line) - 1, (q := np.linalg.norm(line - flat[k], axis=1).argmin()) + 6)] - line[max(0, q - 6)])[::-1]))
        off = abs((turn[i] - tangent + 90) % 180 - 90)
        sites.append(dict(
            id=f"H{n + 1}", at_m=flat[k].round(1).tolist(), turn_deg=int(turn[i]), turns_that_fit_deg=[d for d, yes in turns.items() if yes[i]], footprint_m=foot.round(1).tolist(), ground_m=round(float(g.z[i]), 1), fall_m=round(float(fall[i]), 1),
            useful_yard_pct=round(100 * float(best[i])), long_house_fits=bool(long_ok[i]), nearest_building=who, nearest_building_m=round(near[who], 1),
            to_street_m=round(float(np.linalg.norm(line - flat[k], axis=1).min()), 1), long_side_off_street_deg=round(float(off)),
            on_island=not bool(g.bank[i]), way_to_trader_floods_at_m=mv.cut_at(g, g.path(back[names.index("Trader")], k)), hearth_m=round(math.dist(flat[k], hearth)), water_trip_min=round((water / pace[0] + water / pace[1] + fill_s) / 60, 1),
            walk_m={n_: length(n_, k) for n_ in names if n_ != "Horse trough"}, sun_midwinter_h=round(float(lit["midwinter"][n]), 1), sun_equinox_h=round(float(lit["equinox"][n]), 1), days_without_sun=int(dark[n]),
        ))

    street = pull_in(g, cfg, marks, line, strips, hearth)
    today = [dict(name=n, footprint_m=marks[n]["footprint_m"]) for n in cfg["street_buildings"]]
    shore, _ = mv.banks(g, move)
    lead = []
    for a in cfg["horses"]["start"]:
        n = "Inn" if "Inn" in a else a
        k = int(np.where(shore.ravel(), away[n], np.inf).argmin())
        nodes = g.path(back[names.index(n)], k)
        side = np.where(g.deck, 0, g.slope).ravel()[nodes]
        lead.append(dict(start=a, choice="nearest bank", bank_m=flat[k].round(1).tolist(), length_m=length(n, k), steepest_ground_pct=round(float(side.max())), over_30_pct_m=round(float((side > 30).mean()) * length(n, k)),
                         floods_at_m=mv.cut_at(g, nodes), line_m=flat[np.r_[nodes[:: max(1, len(nodes) // 40)], nodes[-1]]].round(1).tolist()))
        if r := lead_horses(g, shore, ends[n], cfg["horses"]["try_pct"]):
            lead.append(dict(start=a, choice="gentlest ground", **r))
    x_, y_ = g.xy[..., 0], g.xy[..., 1]
    west, east, south_, north = cfg["box_m"]
    useful = gentle & g.bank & ((g.flood == 0) | (g.flood > cfg["stay_dry_m"])) & (x_ > west) & (x_ < east) & (y_ > south_) & (y_ < north)
    data = dict(
        note="Sites that pass the ground tests, listed by the least daily walking. The order is not a recommendation. Walks follow today's ground, before new houses stand on it. Sun assumes 45 degrees north and no trees.",
        tests={k: cfg[k] for k in ("house_m", "long_house_m", "fall_m", "stay_dry_m", "building_gap_m", "rock_gap_m", "hearth", "yard_m", "yard_pct", "yard_least", "strip_half_m", "site_apart_m")},
        sites=sites, useful_dry_ground_village_side_m2=round(float(useful.sum()) * g.step**2),
        street=dict(line=cfg["street"], moved=street, gaps_now_m=gaps(today), gaps_moved_m=gaps(street), gaps_in_game_to_trader_m={n: v["gap_to_trader_m"] for n, v in cfg["street_buildings"].items() if "gap_to_trader_m" in v}),
        log_banks=log_banks(g, cfg, away["South road"].reshape(g.z.shape), strip_gap), horses=lead,
    )
    (out / "data/plots.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def problems(draft, city):
    """What is wrong with the buildings drawn on S4, as text. The sheet checker calls this."""
    out, drafts = mv.atlas.paths(city)
    cfg = load_yaml(drafts / "plots.yaml")
    strips = load_yaml(drafts / "draft/S3.yaml")["keep_clear"]
    marks = {m["name"]: m for m in json.loads((out / "data/land.json").read_text(encoding="utf-8"))["landmarks"]}
    grid = json.loads((out / "data/movement.json").read_text(encoding="utf-8"))["walkable"]
    window = json.loads((out / "data/land.json").read_text(encoding="utf-8"))["window"]
    code, flood = np.asarray(Image.open(out / "data" / grid["file"])), np.asarray(Image.open(out / "data/flood_m.png")) / 50.0
    rows = draft.get("buildings") or []
    levels = json.loads((out / "data/land.json").read_text(encoding="utf-8"))["ground"]
    z = levels["low"] + np.asarray(Image.open(out / "data/ground_16bit.png")).astype(float) / 65535 * (levels["high"] - levels["low"])
    place = (window["west"], window["north"], window["step_m"])
    bad = drawn_wrong(rows, draft.get("items") or [], cfg, strips, marks, (code, grid["west"], grid["north"], grid["step_m"]), (flood, *place), (z, *place))
    return bad + said_wrong(rows, draft.get("storage_ledger") or [], (flood, *place), cfg["stay_dry_m"])


def read(layer, p):
    a, west, north, step = layer
    i, j = ((north - p[:, 1]) / step).round().astype(int), ((p[:, 0] - west) / step).round().astype(int)
    inside = (i >= 0) & (i < a.shape[0]) & (j >= 0) & (j < a.shape[1])
    return a[i[inside], j[inside]]


def filled(corners):
    """Points every half metre over a footprint, walls included."""
    f = np.array(corners, float)
    x, y = np.meshgrid(np.arange(f[:, 0].min(), f[:, 0].max(), 0.5), np.arange(f[:, 1].min(), f[:, 1].max(), 0.5))
    p = np.column_stack([x.ravel(), y.ravel()])
    return np.vstack([ring(f), p[Shape(f).contains_points(p)]])


def door_side_deg(corners, door):
    """Compass bearing out of the wall the door is nearest to."""
    f, d = np.array(corners, float), np.array(door, float)
    best = None
    for a, b in zip(f, np.roll(f, -1, axis=0)):
        t = np.clip((d - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        out = np.array([(b - a)[1], -(b - a)[0]])
        out = out * np.sign(out @ ((a + b) / 2 - f.mean(0)))
        far = np.linalg.norm(d - a - t * (b - a))
        if best is None or far < best[0]:
            best = far, out
    return math.degrees(math.atan2(best[1][0], best[1][1])) % 360


def said_wrong(rows, ledger, flood, dry_m):
    """Where the words on a card disagree with the drawing."""
    names = ["north", "north-northeast", "northeast", "east-northeast", "east", "east-southeast", "southeast", "south-southeast", "south", "south-southwest", "southwest", "west-southwest", "west", "west-northwest", "northwest", "north-northwest"]
    bad = []
    for r in rows:
        word = str(r.get("facing", "")).lower().split(" ")[0].strip(",.")
        if r.get("kind") != "yard" and r.get("door_m") and word in names:
            true = door_side_deg(r["footprint_m"], r["door_m"])
            if abs((true - names.index(word) * 22.5 + 180) % 360 - 180) > 60:
                bad.append(f"{r['id']}: the card says it faces {word}, but its door is on the {names[round(true / 22.5) % 16]} side")
    by = {r["id"]: r for r in rows}
    for row in ledger:
        if row.get("target_id") in by and "dry" in str(row.get("flood", "")):
            rise = read(flood, filled(by[row["target_id"]]["footprint_m"]))
            said = re.search(r"\+(\d)", str(row["flood"]))
            if (wet := rise[(rise > 0) & (rise <= (int(said[1]) if said else dry_m))]).size:
                bad.append(f"{row['target_id']}: the ledger says '{row['flood']}', but it floods at +{math.ceil(wet.min())} m")
    return bad


def drawn_wrong(rows, items, cfg, strips, marks, ground, flood, height=None):
    if height:
        z, *place = height
        slope = (100 * np.hypot(*np.gradient(z, place[2])), *place)
    bad, shape = [], {}
    shown = [str(i["shows"]) for i in items if i.get("shows")]
    homes = [r for r in rows if r.get("kind") == "home" and not r.get("known")]
    if len(homes) != cfg["new_homes"]:
        bad.append(f"{len(homes)} new homes drawn, the user chose {cfg['new_homes']}")
    bad += [f"{n}: known building is missing from buildings" for n, m in marks.items() if m.get("footprint_m") and n not in [r["id"] for r in rows]]
    for r in rows:
        n, f = r["id"], np.array(r["footprint_m"], float)
        if shown.count(n) != 1:
            bad.append(f"{n}: needs one card of its own (shows: {n}), has {shown.count(n)}")
        wall = ring(f)
        p = filled(f)
        if r.get("kind") != "yard":
            shape[n] = f, wall
        if r.get("known") and math.dist(f.mean(0), np.mean(marks[n]["footprint_m"], axis=0)) < 0.5:
            continue  # It stands where the game put it.
        bad += [f"{n}: stands on {what}" for value, what in ((1, "water"), (2, "rock")) if (read(ground, p) == value).mean() > 0.02]
        for s in strips:
            if s["id"] == "KC-7" and n == "YD-horse-bank":
                continue  # The horse way ends on this bank.
            if cKDTree(mv.even(np.array(s["path_m"], float))).query(p)[0].min() < cfg["strip_half_m"][s["id"]] - 0.25:
                bad.append(f"{n}: stands on keep-clear strip {s['id']}")
        rise = read(flood, p)
        if r.get("kind") in ("home", "store") and ((rise > 0) & (rise <= cfg["stay_dry_m"])).any():
            bad.append(f"{n}: floods at +{rise[(rise > 0)].min():.0f} m")
        if height and r.get("kind") != "yard" and (fall := np.ptp(read(height, p))) > cfg["fall_m"] + 0.25:
            bad.append(f"{n}: the ground falls {fall:.1f} m under it")
        if height and r.get("kind") == "yard" and n not in cfg["yards_cut_level"] and (steep := (read(slope, p) > cfg["yard_steep_pct"]).mean()) > cfg["yard_steep_share"]:
            bad.append(f"{n}: {steep:.0%} of the yard is steeper than {cfg['yard_steep_pct']}%")
        hearth = np.array(marks[cfg["hearth"]["name"]]["at_m"], float)
        if r.get("burns_easily") and n != cfg["hearth"]["goes_with"] and np.linalg.norm(p - hearth, axis=1).min() < cfg["hearth"]["clear_m"]:
            bad.append(f"{n}: closer than {cfg['hearth']['clear_m']} m to the forge hearth")
    names = list(shape)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            if Shape(shape[a][0]).contains_points(shape[b][1]).any() or Shape(shape[b][0]).contains_points(shape[a][1]).any():
                bad.append(f"{a} and {b} overlap")
            elif (gap := cKDTree(shape[a][1]).query(shape[b][1])[0].min()) < cfg["building_gap_m"] - 0.25 and not {a, b} <= {r["id"] for r in rows if r.get("known")}:
                bad.append(f"{a} and {b} stand only {gap:.1f} m apart")
    return bad


if __name__ == "__main__":
    d = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    for r in d["sites"]:
        print({k: v for k, v in r.items() if k != "footprint_m"})
    print("useful dry ground m2", d["useful_dry_ground_village_side_m2"])
    print(*[{k: v for k, v in r.items() if k != "footprint_m"} for r in d["street"]["moved"]], sep="\n")
    print({k: v for k, v in d["street"].items() if k != "moved"})
    print(*d["log_banks"], sep="\n")
    print(*[{k: v for k, v in r.items() if k != "line_m"} for r in d["horses"]], sep="\n")

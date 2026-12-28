"""Every building in 2D: rooms, furniture, a section and four sides, and whether they work.

python -m engine.rooms riverwood

Reads atlas/buildings.yaml, S4's shapes, S6's floor levels and S9's stock. Writes atlas/data/rooms.json (local only),
with ready-to-draw shapes in metres for each plan, section and side.
"""

from __future__ import annotations

import copy
import json
import math
import sys

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, label

from engine.atlas import paths
from engine.schema import load_yaml

GRID = 0.05
EAVE = {"thatch": 0.9, "shingle": 0.45, "turf": 0.3}
THICK = {"thatch": 0.4, "shingle": 0.15, "turf": 0.5}


def rect(x, y):
    return [[x[0], y[0]], [x[1], y[0]], [x[1], y[1]], [x[0], y[1]]]


def flipped(b):
    """Mirror a building left to right. Its front door sits in the middle, so the door stays put."""
    long = b["size"][0]
    turn = lambda x: [round(long - x[1], 3), round(long - x[0], 3)]
    for s in b["shells"] + b["decks"] + b["rooms"]:
        s["x"] = turn(s["x"])
    for r in b["rooms"]:
        for i in r["items"]:
            i["x"] = turn(i["x"])
    for d in b["doors"]:
        d["at"][0] = round(long - d["at"][0], 3)
    for o in b["openings"]:
        if o["wall"] in ("front", "back"):
            o["at"] = round(long - o["at"], 3)
        else:
            o["wall"] = {"left": "right", "right": "left"}[o["wall"]]
    if b.get("smoke"):
        b["smoke"]["x"] = round(long - b["smoke"]["x"], 3)
    return b


def spread(items, kinds):
    """Turn each line of furniture into boxes with a place, a height and a note."""
    out = []
    for i in items or []:
        k = kinds[i["k"]]
        w, d, h = k["size"]
        if i.get("turn"):
            w, d = d, w
        nx, ny = i.get("n", [1, 1])
        gap = i.get("gap", 0)
        for a in range(nx):
            for c in range(ny):
                x, y = i["at"][0] + a * (w + gap), i["at"][1] + c * (d + gap)
                out.append(dict(k=i["k"], x=[round(x, 3), round(x + w, 3)], y=[round(y, 3), round(y + d, 3)], h=h, sleeps=k.get("sleeps", 0), fire=k.get("fire"), deep=k.get("deep")) | {n: i[n] for n in ("note", "to", "spare") if n in i})
    return out


def build(name, cfg):
    """One building with its base shape filled in, its additions merged and its furniture spread out."""
    raw = copy.deepcopy(cfg["buildings"][name])
    if raw.get("same_as"):
        raw = copy.deepcopy(cfg["buildings"][raw["same_as"]]) | {k: v for k, v in raw.items() if k != "same_as"} | ({} if raw.get("plaster") else {"plaster": []})
    if raw.get("base"):
        b = copy.deepcopy(cfg[raw["base"]])
        add = raw.pop("add", {})
        for r in b["rooms"]:
            r["items"] = r.get("items", []) + add.pop(r["id"], [])
            if r["id"] == "trade":
                r["name"] = raw["trade"]
        if add:
            raise ValueError(f"{name}: no room called {list(add)}")
        gone = [tuple(d) for d in raw.pop("drop", [])]
        b["openings"] = [o for o in b["openings"] if (o["wall"], o["at"]) not in gone] + raw.pop("more_openings", [])
        if raw.pop("steep", False):
            b["shells"][0] |= dict(top=3.3, ridge=6.88)
        for s in b["shells"][:1]:
            s["walls"] = raw.pop("walls", s["walls"])
        raw = b | raw
    raw["id"] = name
    for key in ("decks", "doors", "openings", "stock", "bulk"):
        raw.setdefault(key, [])
    for r in raw["rooms"]:
        r["items"] = spread(r.get("items"), cfg["kinds"])
    return flipped(raw) if raw.get("flip") else raw


def under_roof(b, x, y):
    """Height of the underside of the roof above the main floor, or -inf where nothing covers the point."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    top = np.full(x.shape, -np.inf)
    for s in b["shells"]:
        inside = (x >= s["x"][0]) & (x <= s["x"][1]) & (y >= s["y"][0]) & (y <= s["y"][1])
        if s.get("lean"):
            t = (y - s["y"][0]) / np.ptp(s["y"])
            z = s["low"] + (s["top"] - s["low"]) * (t if s["lean"] == "front" else 1 - t)
        else:
            across, span = (y, s["y"]) if s["ridge_dir"] == "x" else (x, s["x"])
            half = np.ptp(span) / 2
            z = s["top"] + (s["ridge"] - s.get("sag", 0) - s["top"]) * (1 - np.abs(across - np.mean(span)) / half)
        top = np.where(inside, np.maximum(top, z - THICK[s["cover"]]), top)
    return top


def headroom(b, room, x, y):
    """Clear height above a room's floor, under the roof or the floor of a room above."""
    lid = under_roof(b, x, y)
    for r in b["rooms"]:
        if r["z"] > room["z"] + 0.5:
            over = (x >= r["x"][0]) & (x <= r["x"][1]) & (y >= r["y"][0]) & (y <= r["y"][1])
            lid = np.where(over, np.minimum(lid, r["z"] - 0.15), lid)
    return np.where(np.isinf(lid) & bool(room.get("outside")), 9.0, lid) - room["z"]


def overlap(a, b, slack=0.011):
    return all(min(a[k][1], b[k][1]) - max(a[k][0], b[k][0]) > slack for k in "xy")


def apart(a, b):
    return math.hypot(*(max(0, a[k][0] - b[k][1], b[k][0] - a[k][1]) for k in "xy"))


def shell_of(b, o):
    """The wall an opening sits in. The first walled shell, unless the opening names another."""
    return next(s for s in b["shells"] if (s["id"] == o["shell"] if o.get("shell") else s["walls"] != "none"))


def reach(b, rules):
    """Everything a person can get to from the outside doors. Returns what can't be reached."""
    wide, deep = b["size"]
    shape = (int(deep / GRID) + 2, int(wide / GRID) + 2)
    yy, xx = (np.indices(shape) + 0.5) * GRID
    at = lambda x, y: (xx > x[0]) & (xx < x[1]) & (yy > y[0]) & (yy < y[1])
    missed, start, todo = [], {}, []
    levels = sorted({r["z"] for r in b["rooms"]}, key=lambda z: (z != 0, abs(z)))
    ways = {}
    for z in levels:
        rooms = [r for r in b["rooms"] if r["z"] == z]
        free = np.zeros(shape, bool)
        for r in rooms:
            head = headroom(b, r, xx, yy)
            free |= at(r["x"], r["y"]) & (head > (rules["loft_head_m"] if z > 0 and not r.get("open_to_roof") else rules["walk_head_m"]))
        for d in b["doors"]:
            pair = [r for r in rooms if r["id"] in d["between"]]
            if len(pair) == 2:
                gap = 0.35
                side = abs(d["at"][0] - np.mean(pair[0]["x"])) > np.ptp(pair[0]["x"]) / 2 - 0.05 or min(pair[0]["x"][1], pair[1]["x"][1]) <= max(pair[0]["x"][0], pair[1]["x"][0])
                h = d["w"] / 2
                free |= at([d["at"][0] - gap, d["at"][0] + gap], [d["at"][1] - h, d["at"][1] + h]) if side else at([d["at"][0] - h, d["at"][0] + h], [d["at"][1] - gap, d["at"][1] + gap])
        solid = np.zeros(shape, bool)
        for r in rooms:
            for i in r["items"]:
                solid |= at(i["x"], i["y"])
        room_to_pass = distance_transform_edt(np.pad(free & ~solid, 1))[1:-1, 1:-1] * GRID >= rules["body_m"] / 2 - 0.02
        ways[z] = label(room_to_pass)[0]
        start.setdefault(z, np.zeros(shape, bool))
    near = lambda mask, m: binary_dilation(mask, iterations=int(m / GRID))
    for o in b["openings"]:
        if o["kind"] in ("door", "open") and o["z"][0] in levels:
            s = shell_of(b, o)
            h = o["w"] / 2
            x, y = dict(front=([o["at"] - h, o["at"] + h], [s["y"][0], s["y"][0] + 0.7]), back=([o["at"] - h, o["at"] + h], [s["y"][1] - 0.7, s["y"][1]]), left=([s["x"][0], s["x"][0] + 0.7], [o["at"] - h, o["at"] + h]), right=([s["x"][1] - 0.7, s["x"][1]], [o["at"] - h, o["at"] + h]))[o["wall"]]
            start[o["z"][0]] |= at(x, y)
    for r in b["rooms"]:
        if r.get("outside"):
            start[r["z"]] |= at([r["x"][0], r["x"][1]], [r["y"][0], r["y"][0] + 0.7])
    for _ in range(4):  # Ladders and stairs carry the search between floors
        been = {z: np.isin(ways[z], np.setdiff1d(np.unique(ways[z][start[z]]), 0)) for z in levels}
        for r in b["rooms"]:
            for i in r["items"]:
                if i.get("to"):
                    q = next(q for q in b["rooms"] if q["id"] == i["to"])
                    foot = near(at(i["x"], i["y"]), 0.6)
                    ends = [(m["z"], foot & at(m["x"], m["y"])) for m in (r, q)]  # Never through a wall
                    for (a, here), (c, there) in (ends, ends[::-1]):
                        if (been[a] & here).any():
                            start[c] |= there
    for r in b["rooms"]:
        if not (been[r["z"]] & at(r["x"], r["y"])).any() and r["items"]:
            missed.append(f"no way into {r['name']}")
            continue
        for i in r["items"]:
            if not (near(at(i["x"], i["y"]), 0.95 if i["deep"] else 0.45) & been[r["z"]] & at(r["x"], r["y"])).any():
                missed.append(f"{r['name']}: can't get to the {i['k']} at {i['x'][0]}, {i['y'][0]}")
    return missed


def place(b, row, level):
    """Turn S4's shape into this building's own frame, and check that the front door agrees."""
    f, door = np.array(row["footprint_m"], float), np.array(row["door_m"], float)
    mid, (wide, deep) = f.mean(0), b["size"]
    best = None
    for i in range(4):
        a, c = f[i], f[(i + 1) % 4]
        out = (a + c) / 2 - mid
        out /= np.hypot(*out)
        face = math.degrees(math.atan2(out[0], out[1])) % 360
        if abs(np.hypot(*(c - a)) - wide) > 0.35 and abs(wide - deep) > 0.5:
            continue
        off = abs((face - b["faces"] + 180) % 360 - 180) if "faces" in b else -float((door - mid) @ out)
        if best is None or off < best[0]:
            best = (off, out, face)
    out, right = best[1], np.array([-best[1][1], best[1][0]])
    local = lambda p: [round(float((p - mid) @ right + wide / 2), 2), round(float(deep / 2 - (p - mid) @ out), 2)]
    corners = [local(p) for p in f]
    drop = {}
    for c, h in zip(corners, level.get("corners_m") or [0] * 4):
        drop[("left" if c[0] < wide / 2 else "right", "front" if c[1] < deep / 2 else "back")] = h
    return dict(faces_deg=round(best[2]), middle_m=mid.round(2).tolist(), right=right.round(4).tolist(), out=out.round(4).tolist(), door_m=local(door), base_m={f"{a}_{c}": h for (a, c), h in drop.items()}, steps=level.get("steps", 0), door_rise_m=level.get("door_rise_m", 0))


OPENING = {"wall", "at", "w", "z", "kind", "shell"}


def check(b, spot, floor, cfg, goods, need_beds):
    """Everything wrong with one building, in plain words."""
    rules, bad, facts = cfg["rules"], [], {}
    boxes = [(r, i) for r in b["rooms"] for i in r["items"]]
    for r in b["rooms"]:
        if r["x"][0] < 0 or r["y"][0] < 0 or r["x"][1] > b["size"][0] or r["y"][1] > b["size"][1]:
            bad.append(f"{r['name']} runs outside the building")
        for q in b["rooms"]:
            if q is not r and abs(q["z"] - r["z"]) < 1 and overlap(q, r) and r["id"] < q["id"]:
                bad.append(f"{r['name']} and {q['name']} overlap")
        for n, i in enumerate(r["items"]):
            if i["x"][0] < r["x"][0] - 0.01 or i["x"][1] > r["x"][1] + 0.01 or i["y"][0] < r["y"][0] - 0.01 or i["y"][1] > r["y"][1] + 0.01:
                bad.append(f"{r['name']}: the {i['k']} at {i['x'][0]}, {i['y'][0]} goes through a wall")
            bad += [f"{r['name']}: the {i['k']} and the {j['k']} at {j['x'][0]}, {j['y'][0]} overlap" for j in r["items"][n + 1:] if overlap(i, j)]
            x, y = np.meshgrid(np.linspace(i["x"][0] + 0.05, i["x"][1] - 0.05, 5), np.linspace(i["y"][0] + 0.05, i["y"][1] - 0.05, 5))
            head = float(headroom(b, r, x, y).min())
            if not (i.get("to") or i["k"] in ("stair", "flue", "hoodhearth")) and head < i["h"] + (rules["bed_head_m"] if i["sleeps"] and i["h"] < 1.5 else 0):
                bad.append(f"{r['name']}: only {head:.2f} m above the floor for the {i['k']} at {i['x'][0]}, {i['y'][0]}")
            if i["fire"]:
                if i["fire"] == "open" and head < rules["hearth_clear_up_m"]:
                    bad.append(f"{r['name']}: only {head:.1f} m above the open fire")
                bad += [f"{q['name']}: the {j['k']} is {apart(i, j):.2f} m from the fire" for q, j in boxes if j["sleeps"] and q["z"] == r["z"] and q is r and apart(i, j) < rules["hearth_to_bed_m"]]
    for o in b["openings"]:
        if set(o) - OPENING:
            bad.append(f"unknown setting {set(o) - OPENING} on an opening")  # YAML reads a bare `on` as true
        s = shell_of(b, o)
        span = s["x"] if o["wall"] in ("front", "back") else s["y"]
        if not span[0] <= o["at"] - o["w"] / 2 <= o["at"] + o["w"] / 2 <= span[1]:
            bad.append(f"the {o['wall']} {o['kind']} at {o['at']} misses its wall")
        if o["kind"] == "door":
            s, h = shell_of(b, o), o["w"] / 2
            along, deep = ("x", "y") if o["wall"] in ("front", "back") else ("y", "x")
            edge = s[deep][0] if o["wall"] in ("front", "left") else s[deep][1]
            swing = {along: [o["at"] - h, o["at"] + h], deep: [edge - 0.75, edge + 0.75]}
            bad += [f"the {i['k']} blocks the {o['wall']} door" for r, i in boxes if abs(r["z"] - o["z"][0]) < 0.3 and overlap(i, swing)]
    bad += reach(b, rules)
    beds = sum(i["sleeps"] for _, i in boxes if not i.get("spare"))
    facts["sleeps"] = beds
    if beds != need_beds:
        bad.append(f"sleeps {beds}, needs {need_beds}")
    if need_beds and b["size"][1] > 5:
        for k in ("cask200", "pails", "ashbox"):
            if not any(i["k"] == k for _, i in boxes):
                bad.append(f"no {k}")
        doors = [o for o in b["openings"] if o["kind"] == "door" and o["wall"] == "front"]
        if min(abs(o["at"] - spot["door_m"][0]) for o in doors) > rules["door_match_m"]:
            bad.append(f"front door is not where S4 puts it, {spot['door_m'][0]} m from the left")
    if b.get("game"):
        ours = sum(i["k"] in ("bed1", "bed2") for _, i in boxes)
        if b["game"].get("bed", 0) > ours:
            bad.append(f"the game has {b['game']['bed']} beds, this has {ours}")
    holds = []
    for s in b["stock"]:
        ids = s["goods"] if isinstance(s["goods"], list) else [s["goods"]]
        want = s.get("need") or sum(goods[g].get("capacity") or goods[g]["owned"] for g in ids)
        has = s["each"] * sum(i["k"] == s["k"] for _, i in boxes)
        holds.append(dict(goods=ids, holds=has, needs=want, most=round(sum(goods[g].get("peak_before_use_kg") or max(goods[g].get("stock") or [0]) for g in ids))))
        if has < want:
            bad.append(f"holds {has} of {want} for {', '.join(ids)}")
    for s in b["bulk"]:
        r = next(q for q in b["rooms"] if q["id"] == s["room"])
        n = 40
        x, y = np.meshgrid(np.linspace(*r["x"], n), np.linspace(*r["y"], n))
        space = float(np.maximum(headroom(b, r, x, y), 0).mean() * np.ptp(r["x"]) * np.ptp(r["y"]) - sum(np.ptp(i["x"]) * np.ptp(i["y"]) * i["h"] for i in r["items"])) * s["pack"]
        want = goods[s["goods"]]["capacity"] * s["each_m3"]
        holds.append(dict(goods=[s["goods"]], room_m3=round(space, 1), needs_m3=round(want, 1)))
        if space < want:
            bad.append(f"{r['name']} has {space:.0f} m3 for {want:.0f} m3 of {s['goods']}")
    facts["holds"] = holds
    inside = [r for r in b["rooms"] if not r.get("outside")]
    facts["floor_m2"] = round(sum(np.ptp(r["x"]) * np.ptp(r["y"]) for r in inside if r["z"] == 0), 1)
    facts["window_m2"] = round(sum(o["w"] * (o["z"][1] - o["z"][0]) for o in b["openings"] if o["kind"] == "window"), 2)
    if floor is not None:
        facts["rooms_above_water_m"] = {r["name"]: round(floor + r["z"], 2) for r in b["rooms"]}
        facts["floods"] = [r["name"] for r in b["rooms"] if floor + r["z"] < rules["flood_m"]]
    return bad, facts


def wood(b, rules):
    """Logs needed to build it once, by part. Every thickness is a trial."""
    logs = dict(frame=0.0, walls=0.0, floors=0.0, roof=0.0)
    for s in b["shells"]:
        wide, deep = np.ptp(s["x"]), np.ptp(s["y"])
        rise = s["ridge"] - s["top"] if not s.get("lean") else s["top"] - s["low"]
        half = (deep if s.get("ridge_dir") == "x" or s.get("lean") else wide) / (1 if s.get("lean") else 2)
        long = wide if s.get("ridge_dir") == "x" or s.get("lean") else deep
        slope = math.hypot(half, rise) + EAVE[s["cover"]]
        area = slope * (long + 0.8) * (1 if s.get("lean") else 2)
        posts = max(2, round(long / 2.5) + 1) * 2
        logs["frame"] += posts * s["top"] * 0.22**2 + 3 * (long + 0.8) * 0.2**2 + area * 0.018
        if s["cover"] == "shingle":
            logs["roof"] += area * rules["shingle_log_m3_m2"]
        if s["walls"] in ("plank", "tarred plank", "log and plank", "slats"):
            face = 2 * (wide + deep) * s["top"] + half * rise * (0 if s.get("lean") else 2)
            logs["walls"] += face * (0.05 if s["walls"] != "log and plank" else 0.09) * (0.6 if s["walls"] == "slats" else 1) / rules["sawn_yield"]
    for r in b["rooms"]:
        logs["floors"] += np.ptp(r["x"]) * np.ptp(r["y"]) * 0.045 / rules["sawn_yield"] * (r["z"] > -1)
    for d in b["decks"]:
        logs["floors"] += np.ptp(d["x"]) * np.ptp(d["y"]) * 0.05 / rules["sawn_yield"]
    return {k: round(float(v), 1) for k, v in logs.items()} | dict(all=round(float(sum(logs.values())), 1))


def ridge_line(s, long, n=13):
    """Points along a ridge that dips in the middle."""
    t = np.linspace(-1, 1, n)
    return [[round(float(long[0] + (u + 1) / 2 * np.ptp(long)), 3), round(float(s["ridge"] - s.get("sag", 0) * (1 - u * u)), 3)] for u in t]


def gable(s, span, grow=0.0):
    """Roof outline seen from its end. `grow` lifts it to the outer skin."""
    mid, half, out = np.mean(span), np.ptp(span) / 2, EAVE[s["cover"]]
    pitch = (s["ridge"] - s["top"]) / half
    low = s["top"] - out * (pitch * 1.5 if s["cover"] == "thatch" else pitch)
    return [[span[0] - out, low - grow], [span[0], s["top"] - grow], [mid, s["ridge"] - grow], [span[1], s["top"] - grow], [span[1] + out, low - grow]]


def side_view(b, spot, side):
    """What you see from one side, far things first, as shapes with a material."""
    wide, deep = b["size"]
    along, away = ("x", "y") if side in ("front", "back") else ("y", "x")
    total = wide if along == "x" else deep
    mirror = side in ("back", "left")
    h = lambda v: round(float(total - v if mirror else v), 3)
    near_low = side in ("front", "left")
    depth = lambda s: s[away][0] if near_low else -s[away][1]
    shapes = []
    add = lambda d, m, p, **k: shapes.append((d, dict(m=m, p=[[h(q[0]), round(float(q[1]), 3)] for q in p], **k)))
    base = spot["base_m"]
    ends = [base.get(f"{e}_{side}", 0) for e in ("left", "right")] if along == "x" else [base.get(f"{side}_{e}", 0) for e in ("front", "back")]
    ground = lambda v: -(ends[0] + (ends[1] - ends[0]) * v / total)
    for d in b["decks"]:
        for v in np.linspace(d[along][0] + 0.1, d[along][1] - 0.1, max(2, round(np.ptp(d[along]) / 3) + 1)):
            add(depth(d), "post", rect([v - 0.1, v + 0.1], [min(ground(v), d["z"] - 0.2), d["z"] - 0.1]))
        add(depth(d) - 0.01, "deck", rect(d[along], [d["z"] - 0.18, d["z"]]))
        if d.get("rail"):
            doors = sorted(o["at"] for o in b["openings"] if o["kind"] == "door" and o["wall"] == "front" and abs(o["z"][0] - d["z"]) < 0.3) if side == "front" and d["z"] == 0 else []
            cuts = [d[along][0]] + [v for at in doors for v in (at - 0.7, at + 0.7)] + [d[along][1]]
            for a, c in zip(cuts[::2], cuts[1::2]):
                if c > a:
                    add(depth(d) - 0.02, "rail", rect([a, c], [d["z"] + 0.85, d["z"] + 0.95]))
    for s in b["shells"]:
        lo, hi = s[along]
        wall = "plaster" if side in b.get("plaster", []) else s["walls"]
        d = depth(s)
        eave = EAVE[s["cover"]]
        if s["walls"] == "none":
            for v in np.linspace(lo + 0.1, hi - 0.1, max(2, round((hi - lo) / 3) + 1)):
                add(d, "post", rect([v - 0.11, v + 0.11], [-0.1, s.get("low", s["top"])]))
        else:
            add(d + 0.02, "stone", [[lo, 0], [hi, 0], [hi, min(ground(hi), -0.15)], [lo, min(ground(lo), -0.15)]])
        if s.get("lean"):
            faces_us = side == s["lean"]
            if along == "x":
                if s["walls"] != "none":
                    add(d, wall, rect(s["x"], [0, s["low"]]))
                if faces_us or s["walls"] == "none":
                    add(d - 0.1, s["cover"], rect([lo - 0.3, hi + 0.3], [s["low"] - 0.35, s["top"]]))
            else:
                a, c = (s["low"], s["top"]) if s["lean"] == "front" else (s["top"], s["low"])
                if s["walls"] != "none":
                    add(d, wall, [[lo, 0], [hi, 0], [hi, c], [lo, a]])
                add(d - 0.1, s["cover"], [[lo, a], [hi, c], [hi, c - THICK[s["cover"]]], [lo, a - THICK[s["cover"]]]])
        elif s["ridge_dir"] == along:
            pitch = (s["ridge"] - s["top"]) / (np.ptp(s[away]) / 2)
            low = s["top"] - eave * (pitch * 1.5 if s["cover"] == "thatch" else pitch)
            if s["walls"] != "none":
                add(d, wall, rect([lo, hi], [0, s["top"]]))
            line = ridge_line(s, [lo - 0.4, hi + 0.4])
            add(d - 0.1, s["cover"], [[lo - 0.4, low]] + line + [[hi + 0.4, low]])
            if b.get("smoke") and s is b["shells"][0] and along == "x" and "louvre" in b["smoke"]["how"]:
                x = b["smoke"]["x"]
                top = float(np.interp(x, *zip(*line)))
                add(d - 0.12, "louvre", rect([x - 0.6, x + 0.6], [top - 0.05, top + 0.45]))
        else:
            if s["walls"] != "none":
                add(d, wall, [[lo, 0], [hi, 0], [hi, s["top"]], [(lo + hi) / 2, s["ridge"]], [lo, s["top"]]])
            skin, under = gable(s, [lo, hi]), gable(s, [lo, hi], THICK[s["cover"]])
            add(d - 0.1, s["cover"], skin + under[::-1])
            if b.get("people") or b.get("game"):
                add(d - 0.11, "horns", [[(lo + hi) / 2 - 0.45, s["ridge"] + 0.55], [(lo + hi) / 2, s["ridge"] - 0.1], [(lo + hi) / 2 + 0.45, s["ridge"] + 0.55]], line=True)
    for o in b["openings"]:
        if o["wall"] == side:
            s = shell_of(b, o)
            add(depth(s) - 0.05, o["kind"], rect([o["at"] - o["w"] / 2, o["at"] + o["w"] / 2], o["z"]))
    if side == "front" and spot.get("steps") and b["openings"]:
        door = next((o for o in b["openings"] if o["kind"] == "door" and o["wall"] == "front" and o["z"][0] == 0), None)
        if door and spot["door_rise_m"] > 0:
            for n in range(spot["steps"]):
                z = -spot["door_rise_m"] * (n + 1) / spot["steps"]
                add(-1 - n * 0.1, "step", rect([door["at"] - 0.6, door["at"] + 0.6], [z, z + spot["door_rise_m"] / spot["steps"]]))
    if b.get("outside_stair") and along == "y":
        t = b["outside_stair"]
        add(t["x"][0] if near_low else -t["x"][1], "stair", [[t["y"][0], t["to"]], [t["y"][1], 0], [t["y"][1], -0.2], [t["y"][0], t["to"] - 0.25]])
    shapes.sort(key=lambda s: -s[0])
    land = [[h(-1.5), round(ground(0), 2)], [h(total + 1.5), round(ground(total), 2)]]
    return dict(shapes=[s for _, s in shapes], ground=land, wide_m=total)


def section(b, spot):
    """A cut from front to back, through the hearth, looking left. The first shell sets the main roof."""
    fires = [(r, i) for r in b["rooms"] for i in r["items"] if i["fire"] and not r.get("outside")]
    x = float(np.mean(fires[0][1]["x"])) if fires else float(np.mean(b["rooms"][0]["x"]))
    base, wide = spot["base_m"], b["size"][0]
    ground = lambda y: -np.interp(y, [0, b["size"][1]], [np.interp(x, [0, wide], [base.get(f"left_{e}", 0), base.get(f"right_{e}", 0)]) for e in ("front", "back")])
    shapes = []
    add = lambda m, p, **k: shapes.append(dict(m=m, p=[[round(float(q[0]), 3), round(float(q[1]), 3)] for q in p], **k))
    for r in b["rooms"]:  # Floors beyond the cut show as pale bands
        cut = r["x"][0] <= x <= r["x"][1]
        if r["x"][0] <= x + 0.1:
            add("room" if cut else "beyond", rect(r["y"], [r["z"], r["z"] + 0.02]), t=r["name"], cut=cut)
            add("floor", rect(r["y"], [r["z"] - 0.12, r["z"]]), cut=cut)
    for d in b["decks"]:
        if d["x"][0] <= x <= d["x"][1]:
            add("deck", rect(d["y"], [d["z"] - 0.18, d["z"]]))
    for s in b["shells"]:
        if not s["x"][0] <= x <= s["x"][1]:
            continue
        lo, hi = s["y"]
        if s["walls"] != "none":
            for y in (lo, hi):
                blocked = s["id"] in ("hall", "front_aisle", "back_aisle", "wing", "main") and any(q is not s and q["walls"] != "none" and q["y"][0] < y < q["y"][1] and q["x"][0] <= x <= q["x"][1] for q in b["shells"])
                side = [y, y + 0.2] if y == lo else [y - 0.2, y]
                if not blocked:
                    add("wall", rect(side, [0, s["top"] if not s.get("lean") else (s["low"] if (y == lo) == (s["lean"] == "front") else 0)]))
                    add("stone", rect([side[0] - 0.1, side[1] + 0.1], [min(ground(y), -0.2) - 0.4, 0]))
        t = THICK[s["cover"]]
        if s.get("lean"):
            a, c = (s["low"], s["top"]) if s["lean"] == "front" else (s["top"], s["low"])
            add(s["cover"], [[lo - 0.3 * (a < c), a], [hi + 0.3 * (c < a), c], [hi + 0.3 * (c < a), c - t], [lo - 0.3 * (a < c), a - t]])
        elif s["ridge_dir"] == "x":
            dip = dict(s, ridge=s["ridge"] - s.get("sag", 0) * (1 - (2 * (x - np.mean(s["x"])) / np.ptp(s["x"])) ** 2))
            add(s["cover"], gable(dip, [lo, hi]) + gable(dip, [lo, hi], t)[::-1])
        else:
            add(s["cover"], rect([lo - 0.3, hi + 0.3], [s["top"] - t, s["ridge"]]), beyond=True)
    for r in b["rooms"]:
        for i in r["items"]:
            if r["x"][0] <= x <= r["x"][1] and i["x"][0] <= x + 0.6:
                add("fire" if i["fire"] else "thing", rect(i["y"], [r["z"], r["z"] + i["h"]]), t=i["k"], cut=i["x"][0] <= x <= i["x"][1])
    return dict(shapes=shapes, at_x_m=round(x, 2), ground=[[y, round(float(ground(y)), 2)] for y in (-1.5, 0, b["size"][1], b["size"][1] + 1.5)], wide_m=b["size"][1], bar_m=1.8)


def plans(b):
    """One plan for each floor: outer walls, rooms, furniture, doors and windows."""
    out = []
    for z in sorted({r["z"] for r in b["rooms"]}):
        rooms = [r for r in b["rooms"] if r["z"] == z]
        shapes = [dict(m="deck", p=rect(d["x"], d["y"])) for d in b["decks"] if abs(d["z"] - z) < 0.3]
        for s in b["shells"]:
            if s["walls"] != "none":
                if z >= 0:
                    shapes.append(dict(m="wall", p=rect(s["x"], s["y"])))
            elif z == 0:
                shapes.append(dict(m="roof_edge", p=rect(s["x"], s["y"]), line=True))
        if z > 0:
            shapes += [dict(m="open_below", p=rect(r["x"], r["y"]), t=f"Open to the {r['name'].lower()} below") for r in b["rooms"] if r["z"] < z and r.get("open_to_roof")]
        if z < 0:
            shapes += [dict(m="stone", p=rect([r["x"][0] - 0.4, r["x"][1] + 0.4], [r["y"][0] - 0.4, r["y"][1] + 0.4])) for r in rooms]
        shapes += [dict(m="ground_floor" if r.get("outside") else "room", p=rect(r["x"], r["y"]), t=r["name"], room=r["id"]) for r in rooms]
        ids = {r["id"] for r in rooms}
        for d in b["doors"]:
            if set(d["between"]) <= ids:
                a, c = (next(r for r in rooms if r["id"] == n) for n in d["between"])
                side = min(a["x"][1], c["x"][1]) <= max(a["x"][0], c["x"][0])
                w, g = d["w"] / 2, 0.16
                x, y = ([d["at"][0] - g, d["at"][0] + g], [d["at"][1] - w, d["at"][1] + w]) if side else ([d["at"][0] - w, d["at"][0] + w], [d["at"][1] - g, d["at"][1] + g])
                shapes.append(dict(m="doorway", p=rect(x, y)))
        for o in b["openings"]:
            if z <= o["z"][0] < z + (2.2 if any(r["z"] > z for r in b["rooms"]) else 9) and z >= 0:
                s, w = shell_of(b, o), o["w"] / 2
                y = {"front": s["y"][0], "back": s["y"][1]}.get(o["wall"])
                x = {"left": s["x"][0], "right": s["x"][1]}.get(o["wall"])
                g = 0.22
                shapes.append(dict(m=o["kind"], p=rect([o["at"] - w, o["at"] + w], [y, y + g] if o["wall"] == "front" else [y - g, y]) if y is not None else rect([x, x + g] if o["wall"] == "left" else [x - g, x], [o["at"] - w, o["at"] + w])))
        shapes += [dict(m="fire" if i["fire"] else "bed" if i["sleeps"] else "thing", p=rect(i["x"], i["y"]), k=i["k"], t=i.get("note", "")) for r in rooms for i in r["items"]]
        if b.get("outside_stair") and z == 0:
            shapes.append(dict(m="stair", p=rect(b["outside_stair"]["x"], b["outside_stair"]["y"])))
        out.append(dict(z=z, name="Main floor" if z == 0 else "Below" if z < 0 else "Upper floor" if any(r.get("open_to_roof") for r in rooms) else "Loft", shapes=shapes))
    return out


def facing(all_, pair, limit):
    """Openings above `limit` in the walls two close buildings turn to each other."""
    found = []
    for a, c in (pair, pair[::-1]):
        way = np.array(all_[c]["spot"]["middle_m"]) - np.array(all_[a]["spot"]["middle_m"])
        out, right = (np.array(all_[a]["spot"][k]) for k in ("out", "right"))
        sides = dict(front=out, back=-out, right=right, left=-right)
        wall = max(sides, key=lambda s: sides[s] @ way)
        found += [f"{a}: a {o['kind']} in the {wall} wall looks at {c}" for o in all_[a]["b"]["openings"] if o["wall"] == wall and o["z"][1] > limit]
    return found


def cut_short(data, where=""):
    """Settings with no value. An unquoted comma inside {...} cuts a sentence in two and leaves one behind."""
    if isinstance(data, dict):
        return [f"{where}/{k}" for k, v in data.items() if v is None] + [f for k, v in data.items() for f in cut_short(v, f"{where}/{k}")]
    return [f for n, v in enumerate(data) for f in cut_short(v, f"{where}[{n}]")] if isinstance(data, list) else []


def run(city):
    out, drafts = paths(city)[:2]
    cfg = load_yaml(drafts / "buildings.yaml")
    if cut_short(cfg):
        raise ValueError(f"Quote the text with commas in it: {cut_short(cfg)}")
    rows = {r["id"]: r for r in load_yaml(drafts / "draft/S4.yaml")["buildings"]}
    levels = {r["id"]: r for r in json.loads((out / "data/grading.json").read_text(encoding="utf-8"))["levels"]}
    stock = load_yaml(drafts / "goods.yaml")
    goods = {i["id"]: i for i in stock["items"] + stock["tools"]}
    days = {h["id"]: h["people"] for h in load_yaml(drafts / "days.yaml")["homes"]}
    done, result, wrong = {}, [], {}
    for name in cfg["buildings"]:
        b = build(name, cfg)
        spot = place(b, rows[name], levels.get(name, {}))
        floor = levels.get(name, {}).get("floor_m")
        beds = days.get(name, 0) + b.get("guests", 0) + (1 if name == "Sleeping Giant Inn" else 0)  # Embry sleeps there
        bad, facts = check(b, spot, floor, cfg, goods, beds)
        if days.get(name, 0) != b.get("people", 0):
            bad.append(f"S10 has {days.get(name, 0)} people here")
        done[name] = dict(b=b, spot=spot)
        wrong[name] = bad
        first = b["shells"][0]
        result.append(dict(id=name, known=bool(b.get("game")), size_m=b["size"], floor_m=floor, ridge_m=first["ridge"], wall_top_m=first["top"], cover=first["cover"], walls=first["walls"], people=b.get("people", 0), guests=b.get("guests", 0), work=b.get("work"), game=b.get("game"), ours=b.get("ours"), smoke=b.get("smoke"), logs_m3=wood(b, cfg["rules"]), **facts, **spot,
            plans=plans(b), section=section(b, spot), sides={s: side_view(b, spot, s) for s in ("front", "back", "left", "right")}, rooms=[dict(id=r["id"], name=r["name"], z=r["z"], m2=round(float(np.ptp(r["x"]) * np.ptp(r["y"])), 1), items=[dict(k=i["k"], note=i.get("note", "")) for i in r["items"]]) for r in b["rooms"]], problems=bad))
    wrong["between buildings"] = [f for pair in (("Sleeping Giant Inn", "NH-2"), ("Sven's house", "NH-1"), ("Faendal's house", "NH-1")) for f in facing(done, pair, 2.3)]
    missing = [n for n, r in rows.items() if r["kind"] != "yard" and n not in done]
    if missing:
        wrong["not drawn"] = missing
    new = [r for r in result if r["id"].startswith("NH-")]
    totals = dict(beds=sum(r["sleeps"] for r in result), new_homes_logs_m3=round(sum(r["logs_m3"]["all"] for r in new), 1), spare_logs_m3_year=round(stock["upkeep"]["headroom_after_m3"], 1))  # What S9 has left once repairs are done
    totals["years_of_spare_wood"] = round(totals["new_homes_logs_m3"] / totals["spare_logs_m3_year"], 1)
    return dict(note="Metres on the building. Rooms are our design. Wood figures are trials.", totals=totals, problems={k: v for k, v in wrong.items() if v}, buildings=result), out / "data/rooms.json"


def main(city):
    data, file = run(city)
    file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    for r in data["buildings"]:
        print(r["id"], "| floor", r["floor_m2"], "m2 | sleeps", r["sleeps"], "| logs", r["logs_m3"]["all"], "| floods", r.get("floods"))
    print(data["totals"])
    for k, v in data["problems"].items():
        print("PROBLEM", k, *(f"\n   {t}" for t in v))
    return 1 if data["problems"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

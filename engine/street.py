"""Measure what S7 draws from: the building parts we own, how they fit S4's buildings, and where the street sees the river.

    python -m engine.street riverwood

Part sizes come from the size tag Unreal writes in each mesh file, so Unreal can stay closed. The tag gives a box, not a shape.
Writes kit.json and street.json next to the other data. Nothing here opens or changes the Unreal project.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

from engine import grading, movement as mv, plots
from engine.schema import load_yaml


def box_of(data):
    """Length, width and height in metres from a mesh file's size tag, or None."""
    k = data.find(b"ApproxSize\0")
    if k < 0:
        return None
    n = int.from_bytes(data[k + 11 : k + 15], "little", signed=True)
    found = re.fullmatch(rb"(\d+)x(\d+)x(\d+)\0", data[k + 15 : k + 15 + n]) if 0 < n < 60 else None
    return [int(v) / 100 for v in found.groups()] if found else None


def pitch(wide, high):
    """Slope in degrees of an even gable."""
    return round(math.degrees(math.atan2(high, wide / 2)), 1)


def parts(content, packs):
    out = []
    for pack in packs:
        for f in sorted((content / pack).rglob("*.uasset")):
            size = box_of(f.read_bytes())
            if size:
                out.append(dict(pack=pack, name=f.stem, group=f.parent.name, size_m=size))
    return out


def fit(b, cfg):
    """How a building's body divides into the kit's whole bays, and which gable is nearest its roof."""
    deep, long, bay = *sorted(b["size_m"]), cfg["bay_m"]
    roof = cfg.get("main_roof_m", {}).get(b["id"], deep)  # The part under the gable. A side gallery is not under it
    gable = min(cfg["gables"], key=lambda g: abs(g["deg"] - b["roof_deg"]))
    return dict(id=b["id"], size_m=b["size_m"], roof_deg=b["roof_deg"], bays=round(long / bay), length_left_over_m=round(long - bay * round(long / bay), 2), gable=gable["name"], gable_deg=gable["deg"],
                deep_bays=round(deep / bay), depth_left_over_m=round(deep - bay * round(deep / bay), 2), gable_span_m=gable["span_m"], needs_span_m=roof,
                fits=abs(gable["span_m"] - roof) <= 0.3 and abs(gable["deg"] - b["roof_deg"]) <= 3)  # Width and angle both have to match


def sees(p, eye, target, tops, step=1.0):
    """Whether straight lines from an eye reach each target point over the ground and the buildings."""
    away = np.linalg.norm(target[:, :2] - eye[:2], axis=1)
    out = np.ones(len(target), bool)
    for t in np.arange(step, away.max(), step):
        on = out & (away > t + step)
        if not on.any():
            break
        q = eye + (target[on] - eye) * (t / away[on])[:, None]
        k = np.flatnonzero(on)
        out[k[np.maximum(p.at(q[:, :2]), p.sample(tops, p, q[:, :2])) > q[:, 2]]] = False
    return out


def solid(p, blocks):
    """The top of every building, on the ground's own grid."""
    top = np.full(p.z.shape, -99.0)
    for b in blocks:
        top[plots.Shape(b["corners"]).contains_points(p.xy.reshape(-1, 2)).reshape(top.shape)] = b["top_m"]
    return top


def building_views(p, route, blocks, name, cfg):
    """How much of one building shows from each step along the street, from knee height to near the ridge."""
    it = next(b for b in blocks if b["id"] == name)
    ring = plots.ring(it["corners"])[::4]
    marks = np.vstack([np.column_stack([ring, np.full(len(ring), h)]) for h in np.linspace(it["floor_m"] + 0.5, it["top_m"] - 1.5, 5)])
    rest = [b for b in blocks if b is not it]
    grids = dict(all=solid(p, rest), known=solid(p, [b for b in rest if b["known"]]))
    rows = []
    for at in route:
        eye = np.r_[at, p.at(at[None])[0] + cfg["eye_m"]]
        rows.append(dict(at_m=at.round(1).tolist(), away_m=round(float(np.linalg.norm(it["corners"].mean(0) - at)))) | {f"{k}_share": round(float(sees(p, eye, marks, top).mean()), 2) for k, top in grids.items()})
    return rows


def river_views(p, route, blocks, cfg):
    """From each step along the street, the widest unbroken view of open water, with and without the new buildings."""
    grids = dict(all=solid(p, blocks), known=solid(p, [b for b in blocks if b["known"]]))
    turn = np.radians(np.arange(0, 360, cfg["turn_deg"]))
    far = np.arange(5, cfg["far_m"], 4.0)
    rows = []
    for at in route:
        eye = np.r_[at, p.at(at[None])[0] + cfg["eye_m"]]
        q = at + (far[:, None, None] * np.stack([np.cos(turn), np.sin(turn)], -1)[None]).reshape(-1, 2)
        ok = (q[:, 0] > p.x[0]) & (q[:, 0] < p.x[-1]) & (q[:, 1] > p.y[-1]) & (q[:, 1] < p.y[0])
        ok[ok] = plots.read((p.wet, p.west, p.north, p.step), q[ok]).astype(bool)
        row = dict(at_m=at.round(1).tolist())
        for name, tops in grids.items():
            seen = np.zeros(len(q), bool)
            if ok.any():
                seen[ok] = sees(p, eye, np.column_stack([q[ok], np.zeros(ok.sum())]), tops)
            way = seen.reshape(len(far), len(turn)).any(0)
            runs, best, end = 0, 0, 0
            for k, v in enumerate(np.r_[way, way]):
                runs = runs + 1 if v else 0
                if runs > best:
                    best, end = runs, k
            best = min(best, len(turn))
            row[f"{name}_deg"] = best * cfg["turn_deg"]
            if name == "all" and best:
                row["middle_deg"] = round(math.degrees(turn[(end - best // 2) % len(turn)]))  # Anticlockwise from east
        rows.append(row)
    return rows


def framed(rows, least):
    """Stretches of street with a river view at least this wide."""
    out, run = [], []
    for r in rows + [None]:
        if r and r["all_deg"] >= least:
            run.append(r)
        elif run:
            out.append(dict(from_m=run[0]["at_m"], to_m=run[-1]["at_m"], steps=len(run), best_deg=max(q["all_deg"] for q in run), looks_deg=max(run, key=lambda q: q["all_deg"])["middle_deg"]))
            run = []
    return out


def run(city):
    s = mv.survey(city)
    drafts, data = s["drafts"], s["out"] / "data"
    cfg = load_yaml(drafts / "street.yaml")
    kit = parts(Path(cfg["content"]).expanduser(), cfg["packs"])
    by = {k["name"]: k["size_m"] for k in kit}
    gables = [dict(name=n, span_m=by[n][1], high_m=by[n][2], deg=pitch(by[n][1], by[n][2])) for n in cfg["gable_parts"]]
    s4 = load_yaml(drafts / "draft/S4.yaml")["buildings"]
    rows = [fit(b, dict(bay_m=cfg["bay_m"], gables=gables, main_roof_m=cfg["main_roof_m"])) for b in s4 if b["kind"] in ("home", "work", "store") and b["size_m"] and not b["id"].startswith("FW-")]
    kit_out = dict(note="Boxes from the mesh files. A box does not show a shape, so look at each part before using it.", counts={n: sum(k["pack"] == n for k in kit) for n in cfg["packs"]}, gables=gables, fits=rows, parts=kit)
    (data / "kit.json").write_text(json.dumps(kit_out, indent=1), encoding="utf-8")

    ground = json.loads((data / "grading.json").read_text(encoding="utf-8"))
    gcfg = load_yaml(drafts / "grading.yaml")
    p = grading.Patch(s["land"], gcfg["box_m"], gcfg["grid_m"])
    from PIL import Image

    f = ground["finished"]
    p.z = np.asarray(Image.open(data / f["file"])) / 65535 * (f["high"] - f["low"]) + f["low"]
    level = {r["id"]: r.get("floor_m", r["ground_high_m"]) for r in ground["levels"]}
    blocks = []
    for b in s4:
        high = cfg["heights_m"].get(b["id"], cfg["heights_m"].get(b["kind"]))
        if high:
            blocks.append(dict(id=b["id"], floor_m=level[b["id"]], corners=np.array(b["footprint_m"], float), known=bool(b.get("known")), top_m=level[b["id"]] + high))
    lines = {k["id"]: np.array(k["path_m"], float) for k in load_yaml(drafts / "draft/S3.yaml")["keep_clear"]}
    street = mv.even(lines[cfg["street"]], cfg["every_m"])
    views = river_views(p, street, blocks, cfg)
    out = dict(note="Trees, fences, smoke and rock pieces are not in the way here, so real views are narrower.", eye_m=cfg["eye_m"], buildings={n: building_views(p, street, blocks, n, cfg) for n in cfg["look_for"]}, views=views, framed=framed(views, cfg["least_deg"]), seen_share=round(float(np.mean([r["all_deg"] >= cfg["least_deg"] for r in views])), 2), seen_share_known_only=round(float(np.mean([r["known_deg"] >= cfg["least_deg"] for r in views])), 2))
    (data / "street.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return kit_out, out


if __name__ == "__main__":
    k, v = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    print(k["counts"], *k["gables"], *k["fits"], sep="\n")
    print("river: widest view in degrees", max(r["all_deg"] for r in v["views"]), "with only the known buildings", max(r["known_deg"] for r in v["views"]), "framed", v["framed"])
    for n, rows in v["buildings"].items():
        print(n, "steps showing at least a third:", sum(r["all_share"] >= 0.33 for r in rows), "of", len(rows), "known only", sum(r["known_share"] >= 0.33 for r in rows), "best", max(rows, key=lambda r: r["all_share"]))

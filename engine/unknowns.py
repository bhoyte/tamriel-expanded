"""Best answers for the things we are not sure about in Riverwood.

Run: python -m engine.unknowns riverwood        (a few seconds, after engine.people)

Each answer is a range from published figures or trial settings, never a finding about the
game. Writes unknowns.json beside the atlas data, which sheet S2 reads.
"""

import json
import math
import sys

import numpy as np

from engine import atlas
from engine import hydrology as hy
from engine import seasonal
from engine.adapters import skyrim as sk
from engine.schema import load_yaml

ACRE = 0.40468564224  # hectares


def spoilage(cfg):
    """Days of supply lost over the winter closure, beside the days held in reserve."""
    held = cfg["closed_days"] + cfg["reserve_days"]
    return dict(held_days=held, reserve_days=cfg["reserve_days"], **{f"{k}_days": [round(held * share, 1) for share in v] for k, v in cfg["loss_share"].items()})


def reeds(cfg, thatch, roof_m2, shallow_ha):
    """Reedbed cut each year to keep the roofs going, and a shingle roof for comparison."""
    bundles = [roof_m2 * n / thatch["reed_years"] for n in thatch["reed_bundles_m2"]]
    poor, good = thatch["reed_bundles_ha"]
    return dict(
        roof_m2=roof_m2, bundles_year=[round(b) for b in bundles],
        cut_ha_year=[round(bundles[0] / good, 1), round(bundles[1] / poor, 1)], lake_shallow_ha=round(shallow_ha, 1),
        shingle_logs_m3_year=round(roof_m2 * cfg["shingle_log_m3_per_m2"] / cfg["shingle_years"], 1),
    )


def hiring(cfg, paid_days, wood_m3_ha):
    """Land it would take to give the village all the outside work the budget sells."""
    harvest = sum(paid_days[m - 1] for m in cfg["harvest_months"])
    winter = sum(paid_days[m - 1] for m in cfg["winter_months"])
    per_ha = cfg["reap_days_acre"] / ACRE
    return dict(
        paid_days=round(sum(paid_days)), harvest_days=round(harvest), winter_days=round(winter), other_days=round(sum(paid_days) - harvest - winter),
        nearby_harvest_days=round(cfg["nearby_farm_ha"] * cfg["sown_share"] * per_ha),
        farmland_needed_ha=round(harvest / per_ha / cfg["sown_share"]), region_farmland_ha=cfg["region_farm_ha"],
        forest_needed_ha=sorted(round(winter / days / wood_m3_ha) for days in cfg["felling_days_m3"]),
    )


def sales(cfg, spare, wage_d, loss_d):
    """What the spare boards might bring in after the paid work given up to cut them."""
    net = {k: round(spare["boards_m3"] * p - spare["work_days"] * wage_d) for k, p in cfg["board_prices_d_m3"].items()}
    return dict(boards_m3=spare["boards_m3"], net_d=net, loss_after_d={k: round(loss_d - v) for k, v in net.items()})


def edge_distance(point, ring):
    """Shortest distance from a point to the sides of a closed outline."""
    best = math.inf
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        dx, dy = bx - ax, by - ay
        t = min(1, max(0, ((point[0] - ax) * dx + (point[1] - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(point[0] - ax - t * dx, point[1] - ay - t * dy))
    return best


def forge(cfg, landmarks):
    hearth = next(l for l in landmarks if l["id"] == cfg["hearth"])["at_m"]
    gaps = {l["name"]: round(edge_distance(hearth, l["footprint_m"]), 1) for l in landmarks if l.get("footprint_m")}
    return dict(clear_m=cfg["clear_m"], hearth_to_walls_m=dict(sorted(gaps.items(), key=lambda g: g[1])))


def lake_shallows(spec, folder, depth):
    """Hectares of the lake no deeper than this, at the size the village is built."""
    cfg = spec["hinterland"]
    s = hy.Survey(spec, folder / "base")
    seasonal.regional_grid(s, sk.DEFAULT_ESM)
    z, corner, basin = s.plot["region"][:3]
    level = (s.water(cfg["lake_level_xy_gu"]) - s.datum) * s.factor
    east = (corner[0] + np.arange(z.shape[1]) * sk.STEP) * s.factor
    wet = basin & (east < cfg["sill_east_m"]) & (z < level)
    return float((wet & (level - z <= depth)).sum() * (sk.STEP * s.factor) ** 2 / 1e4)


def export(city):
    out, drafts = atlas.paths(city)
    cfg, spec = load_yaml(drafts / "people.yaml")["unknowns"], load_yaml(drafts.parent / "city.yaml")
    read = lambda name: json.loads((out / "data" / name).read_text(encoding="utf-8"))
    town = read("people.json")["stages"][cfg["people"]]
    money, wood = town["year"]["money_d"], town["year"]["wood_m3"]
    paid = town["months"]["days_paid_outside"]
    thatch = next(v for v in _dicts(spec) if "reed_bundles_ha" in v)
    data = dict(
        forge=forge(cfg["forge"], read("land.json")["landmarks"]),
        spoilage=spoilage(cfg["spoilage"]),
        reeds=reeds(cfg["reeds"], thatch, cfg["reeds"]["roof_m2"], lake_shallows(spec, out.parent, cfg["reeds"]["depth_m"])),
        hiring=hiring(cfg["hiring"], paid, wood["forest_can_give"] / cfg["hiring"]["forest_ha"]),
        sales=sales(cfg["sales"], town["soldiers_lumber"], money["outside_wages"] / sum(paid), -money["balance"]),
        note="Ranges from published figures and trial settings. None of them is a finding about the game.",
    )
    (out / "data/unknowns.json").write_text(json.dumps(data, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    return data


def _dicts(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from _dicts(v)


if __name__ == "__main__":
    print(json.dumps(export(sys.argv[1]), indent=1))

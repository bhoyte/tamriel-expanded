"""Make Riverwood's wide river work: lore sets its size, hydrology explains it.

The village and its valley are enlarged for people. The land beyond is a
compressed game map, so its size is read from the journeys lore describes. This
module asks what catchment the river needs, whether those journeys allow it, and
how the lake and the falls would then behave through real years of weather.
"""

from __future__ import annotations

import json
import sys

import numpy as np

from engine import hydrology as hy
from engine import seasonal, woodland
from engine.adapters import skyrim as sk
from engine.schema import load_yaml

SQ_MILE = 2.589988110336
FOOT = 0.3048
# Critical flow over a broad crest: (2/3)^1.5 * sqrt(g).
CREST = (2 / 3) ** 1.5 * 9.81**0.5


def bankfull_width(area_km2, cfg):
    """Regional curve: bankfull width in metres from catchment area."""
    return cfg["coefficient"] * (area_km2 / SQ_MILE) ** cfg["exponent"] * FOOT


def area_for_width(width_m, cfg):
    return (width_m / FOOT / cfg["coefficient"]) ** (1 / cfg["exponent"]) * SQ_MILE


def journey(trip):
    """Lowest and highest stretch of the map that a described ride allows."""
    ride = [h * v for h, v in zip(trip["hours"], trip["speed_km_h"])]
    map_km = trip["straight_game_m"] / 1000
    return [ride[0] / (map_km * trip["winding"]), ride[1] / map_km]


def crest_depth(flow, width):
    return (np.asarray(flow) / (CREST * width)) ** (2 / 3)


def lake(inflow, area_m2, width, dt=86400.0, spin=3):
    """Route daily inflow through a lake that drains over a rock sill.

    Implicit steps, solved by bisection. The series repeats until it settles.
    """
    head = float(crest_depth(np.mean(inflow), width))
    for _ in range(spin):
        out = np.empty(len(inflow))
        for k, q in enumerate(inflow):
            low, high = 0.0, head + q * dt / area_m2 + 1e-9
            for _ in range(45):
                mid = (low + high) / 2
                if mid + CREST * width * mid**1.5 * dt / area_m2 > head + q * dt / area_m2:
                    high = mid
                else:
                    low = mid
            head = (low + high) / 2
            out[k] = CREST * width * head**1.5
    return out


def quantiles(q):
    return {name: float(np.percentile(q, p)) for name, p in (("p5", 5), ("median", 50), ("p95", 95))}


def frozen(day_of_year, ice, hard=False):
    """Days when hard frost stops the mill. The big lake just upstream keeps the river open the rest of the winter."""
    first = ice["from_day"]
    return (np.asarray(day_of_year) >= first) & (np.asarray(day_of_year) < first + ice["hard_winter_days" if hard else "usual_days"])


def run(city):
    folder = sk.ROOT / "pipeline" / "cities" / city
    spec = load_yaml(sk.ROOT / "cities" / city / "city.yaml")
    cfg = spec["hinterland"]
    s = hy.Survey(spec, folder / "base")
    info, _ = seasonal.regional_grid(s, sk.DEFAULT_ESM)
    z, corner, basin = s.plot["region"][:3]
    cell = (sk.STEP * s.factor) ** 2 / 1e6
    # The lake shares its level with the pool above the upper fall.
    level = (s.water(cfg["lake_level_xy_gu"]) - s.datum) * s.factor
    east = corner[0] + np.arange(z.shape[1]) * sk.STEP
    lake_km2 = float((basin & (z < level) & (east * s.factor < cfg["sill_east_m"])).sum() * cell)
    local = spec["enlargement"]["linear_scale_multiplier"]
    game_basin, game_lake = info["area_km2"] / local**2, lake_km2 / local**2

    width = cfg["river_width_m"]
    curve = cfg["width_curve"]
    need = area_for_width(width, curve)
    stretch = float((need / game_basin) ** 0.5)
    error = [float((area_for_width(width / (1 + e), curve) / game_basin) ** 0.5) for e in curve["standard_error"][::-1]]
    trips = {name: journey(t) for name, t in cfg["journeys"].items()}
    allowed = [max(t[0] for t in trips.values()), min(t[1] for t in trips.values())]
    if not allowed[0] <= stretch <= allowed[1]:
        raise ValueError("Lore journeys do not allow the catchment this river needs")
    clock = game_basin * cfg["game_clock"] ** 2
    wide = area_for_width(cfg["pool_width_m"], curve)

    years = {}
    gauge = spec["seasonal"]["gauge"]
    dates, cfs, _ = seasonal.gauge_data(folder / "research" / gauge["file"], gauge)
    years["wetter, Maine"] = (dates, cfs * FOOT**3 / (gauge["area_sq_mi"] * SQ_MILE))
    for name, (km2, start, end) in spec["woodland"]["gauges"].items():
        days, q = woodland.series(folder / "research" / f"{name}.dat", start, end)
        years[f"colder, Krycklan {name}"] = (days, np.asarray(q) / 1000 / km2)
    lake_real = game_lake * stretch**2
    sill = cfg["sill_width_m"]
    op = spec["seasonal"]["operation"]
    trials, daily, dated = {}, {}, {}
    for name, (days, per_km2) in years.items():
        raw = np.asarray(per_km2) * need
        out = lake(raw, lake_real * 1e6, sill)
        daily[name] = out.astype(np.float32)
        dated[name] = np.array([d.timetuple().tm_yday for d in days], np.int16)
        ice = frozen(dated[name], cfg["ice"])
        month = np.array([d.month for d in days])
        spare = np.minimum(out * op["max_share"], out - op["hands_off_lps"] / 1000)
        high = out >= np.quantile(out, op["high_flow_quantile"])
        fit = (spare >= op["diversion_lps"] / 1000) & ~ice
        trials[name] = dict(
            days=len(out),
            runoff_mm=float(np.mean(per_km2) * 86.4 * 365.25),
            mean_m3s=float(out.mean()),
            **{f"{k}_m3s": v for k, v in quantiles(out).items()},
            inflow_p95_m3s=float(np.percentile(raw, 95)),
            lowest_m3s=float(out.min()),
            highest_day_m3s=float(out.max()),
            village_rise_m={k: float(crest_depth(v, cfg["village_sill_width_m"])) for k, v in dict(p95=np.percentile(out, 95), highest_day=out.max()).items()},
            mill_share_of_lowest=op["diversion_lps"] / 1000 / float(out[~ice].min()),
            monthly_m3s=[float(out[month == m].mean()) for m in range(1, 13)],
            sill_depth_m={k: float(crest_depth(v, sill)) for k, v in dict(mean=out.mean(), **quantiles(out)).items()},
            mill_water_days=float(fit.sum() / len(out) * 365.25),
            mill_working_days=float((fit & ~high).sum() / len(out) * 365.25),
        )
    ref = trials["wetter, Maine"]
    result = dict(
        surveyed_basin_km2=info["area_km2"],
        surveyed_lake_km2=lake_km2,
        game_basin_km2=game_basin,
        river_width_m=width,
        needed_basin_km2=need,
        needed_stretch=stretch,
        needed_stretch_range=error,
        pool_width_case=dict(width_m=cfg["pool_width_m"], basin_km2=wide, stretch=float((wide / game_basin) ** 0.5)),
        journeys=trips,
        lore_stretch_range=allowed,
        clock_only=dict(stretch=cfg["game_clock"], basin_km2=clock, width_m=bankfull_width(clock, curve)),
        lake_km2=lake_real,
        normal_sill_depth_m=float(crest_depth(ref["mean_m3s"], cfg["village_sill_width_m"])),  # The game's water level is this deep over the lower fall
        mean_section_speed_m_s={k: v / cfg["section_m2"] for k, v in dict(mean=ref["mean_m3s"], high=ref["p95_m3s"]).items()},
        trials=trials,
    )
    np.savez_compressed(folder / "river_days.npz", flow_m3s=daily["wetter, Maine"], day_of_year=dated["wetter, Maine"])  # For the mill
    (folder / "hinterland.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]), indent=1))

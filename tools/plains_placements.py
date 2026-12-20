"""Read the L4 contracts and stage a north-up L3 terrain patch for Plains review."""

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "pipeline/urban/ue5-plains-pla"
L3 = OUT.parent / "ue5-layer3"
SPEC = ROOT / "state/asset_dictionary.json"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def placements():
    data = read(SPEC)
    designs = {a["id"]: a for a in data["archetypes"]}
    require(
        len(designs) == 33 and data["version"] == "1.2", "Review updated asset contract"
    )
    with (OUT / "Whiterun_Plains_PLA_Instances.csv").open(
        encoding="utf-8-sig", newline=""
    ) as f:
        rows = list(csv.DictReader(f))
    yaw = {}
    for row in rows:
        key = row["Building_ID"]
        a = designs[row["Archetype_ID"]]
        require(key not in yaw and a["shape"] != "stall", key)
        (item,) = [i for i in a["instances"] if i["id"] == key]
        require(
            [float(row["UE5_" + k + "_cm"]) for k in "XYZ"] == item["ue5_cm"]
            and [float(row[k + "_m"]) for k in "WDH"] == item["dims_m"]
            and row["District"] == item["district"]
            and a["pla_name"] == row["UE5_PLA_Name"],
            "CSV mismatch " + key,
        )
        yaw[key] = float(row["Rot_Z_deg"])
    (stall_source,) = [
        a
        for a in read(ROOT / "state/layer4_conveyance.json")["placed_assets"]
        if a["id"] == "WR_MKT_02_MarketStalls_Cluster"
    ]
    stalls = {i["id"]: i for i in stall_source["stalls"]}
    result = {}
    for a in designs.values():
        for item in a["instances"]:
            k = item["id"]
            require(k not in result and min(item["dims_m"]) > 0, k)
            rec = dict(item, design=a["id"])
            if a["shape"] == "stall":
                st = stalls[k]
                require(st["ue5_cm"] == item["ue5_cm"], k)
                rec.update(
                    yaw=st["rot_deg"], tint=st["awning_hex"], quadrant=st["quadrant"]
                )
            else:
                rec["yaw"] = yaw[k]
            result[k] = rec
    require(
        (len(rows), len(stalls), len(result)) == (143, 36, 179),
        "Plains register changed",
    )
    return designs, result


def prepare():
    import numpy as np
    from PIL import Image

    designs, rows = placements()
    meta = read(L3 / "Whiterun_L3_UE5_Spec.json")
    raw = np.asarray(Image.open(L3 / meta["heightmap_file"]))
    require(
        raw.shape == (1420, 1500)
        and raw.max() > 255
        and meta["meters_per_pixel"] == 1.2,
        "Expected 16-bit L3 DEM at 1.2 m per sample",
    )
    low, high = meta["heightmap_z_range_m"]
    # Match poly_px_nu in build_layer3_fortifications. Zero in UE is the survey origin.
    # Crop has 40+ metres of context around the outermost plots.
    x0, y0 = 140, 300
    z = (
        raw[860 - y0 : 860 + 100 + 1, x0 + 240 : 660 + 240 + 1].astype(float)
        * (high - low)
        / 65535
        + low
    )
    np.save(OUT / "ground.npy", z)

    def sample(x, y):
        u, v = x / 120 - x0, y0 - y / 120
        require(
            0 <= u < z.shape[1] - 1 and 0 <= v < z.shape[0] - 1, "Outside terrain patch"
        )
        i, j = int(u), int(v)
        a, b = u - i, v - j
        # Interpolate on the same diagonal as the two FBX faces.
        h = z[j, i] * (1 - a - b) + a * z[j, i + 1] + b * z[j + 1, i]
        if a + b > 1:
            h += (a + b - 1) * (z[j, i] + z[j + 1, i + 1] - z[j, i + 1] - z[j + 1, i])
        return round(float(h) * 100, 2)

    for row in rows.values():
        x, y, source = row["ue5_cm"]
        w, d, _ = row["dims_m"]
        t = math.radians(row["yaw"])
        corners = [
            sample(
                x + 50 * (u * w * math.cos(t) - v * d * math.sin(t)),
                y + 50 * (v * d * math.cos(t) + u * w * math.sin(t)),
            )
            for u in (-1, 1)
            for v in (-1, 1)
        ]
        ground = sample(x, y)
        row.update(
            ground_cm=ground,
            delta_cm=round(ground - source, 2),
            corner_range_cm=round(max(corners) - min(corners), 2),
        )
    report = dict(
        origin_cm=[x0 * 120, y0 * 120, 0],
        rows=rows,
        residents_assigned=sum(i["residents"] for i in rows.values()),
        arcade_pool_households=22,
        units="cm",
    )
    (OUT / "placements.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(
        len(designs),
        len(rows),
        "sites, assigned",
        report["residents_assigned"],
        "worst centre offset",
        max(abs(i["delta_cm"]) for i in rows.values()),
        "cm, corner range > 50 cm",
        sum(i["corner_range_cm"] > 50 for i in rows.values()),
    )


if __name__ == "__main__":
    prepare()

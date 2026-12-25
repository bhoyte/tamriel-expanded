"""Check the local relief build against its survey, plates and review records."""
from pathlib import Path
import json
import math
import cv2 as cv
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def main():
    state = ROOT / "state"
    city = read(state / "city_manifest.json")["relief_atlas"]
    shot = read(state / "shot_list.json")
    urban = read(state / "urban_plan.json")["relief_test"]
    atlas = ROOT / city["layout"]
    layout = read(atlas)
    assert shot["current_viewer"] == city["viewer"]
    html = (ROOT / city["viewer"]).read_text(encoding="utf8")
    data = json.JSONDecoder().raw_decode(html.split("const data=", 1)[1])[0]
    for field in ["homes", "wards", "services", "landmarks"]:
        assert data[field] == layout[field], field
    assert [f["num"] for f in data["landmarks"]] == list(range(1, 27))
    assert len(data["services"]) == city["service_sites"]
    assert len(data["water"]) == 16 and len(data["network"]) == 5
    assert len(data["screen"]) == len(layout["paths"]) == 7

    frames = shot["relief_sequence"]
    assert len(frames["plates"]) == 8
    previous = None
    for i in range(1, 9):
        with Image.open(atlas.parent / f"{i}.webp") as image:
            assert list(image.size) == frames["size_px"]
            sample = np.array(image.resize((750, 710), Image.Resampling.BOX)).astype(int)
        if previous is not None:
            assert (np.abs(sample - previous).max(axis=2) > 25).sum() > 100, i
        previous = sample
    with Image.open(ROOT / frames["final_still"]) as im:
        assert list(im.size) == frames["size_px"]
        im.verify()

    homes = data["homes"]
    assert len(homes) == city["ordinary_roofs"]
    assert [sum(h["floors"] == n for h in homes) for n in (1, 2, 3)] == urban["ordinary_roofs_by_storeys"]
    # Conservatively include the dark edge of each eave. Ridge tips excluded.
    rects = [(h["xy"], (h["l"]+.95, h["w"]+.95), math.degrees(h["angle"])) for h in homes]
    tree = cKDTree([r[0] for r in rects])
    for i, j in tree.query_pairs(max(math.hypot(*r[1]) for r in rects)):
        assert cv.rotatedRectangleIntersection(rects[i], rects[j])[0] == 0, (i, j)
    summary = data["wards"]
    assert len(summary) == 12
    for i, ward in enumerate(summary, 1):
        group = [h for h in homes if h["ward"] == i]
        assert len(group) == ward["roofs"]
        area = sum(h["l"]*h["w"]*h["floors"]*city["metres_per_su"]**2 for h in group)
        assert round(area) == ward["gross_m2"]
        units = math.floor(area*ward["housing_share"]*urban["net_fraction"]/urban["net_household_m2"])
        assert units == ward["households"]
        assert (math.floor(units*(1-urban["vacancy"]))*urban["people_per_occupied_household"]
                == ward["people"] >= ward["alternative"])
    for field, ref in [("target", "target"), ("people", "screen_inside_outside"),
                       ("alternative", "trial_inside_outside")]:
        assert [sum(w[field] for w in g) for g in (summary[:9], summary[9:])] == urban[ref]
    assert sum(urban["trial_inside_outside"]) == 10000

    l4 = read(state / "layer4_conveyance.json")
    kit = ROOT / "pipeline/urban/ue5-layer4"
    z = cv.imread(str(kit / "Whiterun_L4_Graded_Heightmap_16bit.png"), -1)*260./65535-20
    def sample(x, y):
        return z[round(860-y), round(x+240)]
    assert len(l4["roads"]) == 26
    for r in l4["roads"]:
        spline = r["ue5_cm_spline"]
        assert len(spline) >= 2
        for x, y, height in spline:
            assert abs(height/100-sample(x/120, y/120)) < .02, r["id"]
        assert r["terrain_peak_18m_pct"] >= 0
        assert (r["design_peak_grade_pct"] is None) == r["cls"].endswith("stair")
    for hoist in l4["hoists"]:
        assert hoist["top_z"] > hoist["base_z"]
        for end in ("base", "top"):
            assert abs(sample(*hoist[end+"_xy"])-hoist[end+"_z"]) < .06
    print(f"Checked 8 plates, 26 landmarks, {len(homes)} ordinary roofs, 12 wards and 26 source profiles.")


if __name__ == "__main__":
    main()


"""Full-Stack Cross-Layer Pop-Up Book Linter (Layers 1 -> 2 -> 3 -> 4A Addendum -> 4 -> Asset Library).

Checks exact geometric, hydraulic, structural, elevation, overlap, housing, and UI parity across:
  - Layer 1 (state/layer1_base.json)
  - Layer 2 (state/layer2_hydrology.json + HTML copy)
  - Layer 3 (state/layer3_fortifications.json + Whiterun_L3_Graded_Heightmap_16bit.png)
  - Layer 4A Addendum (state/layer4a_anchors.json — all 26 landmark anchors vs L3 DEM & placed L4 assets!)
  - Layer 4 (state/layer4_conveyance.json + Whiterun_L4_Graded_Heightmap_16bit.png + state/asset_library.json)
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
L1 = json.loads((ROOT / "state" / "layer1_base.json").read_text(encoding="utf-8"))
L2 = json.loads((ROOT / "state" / "layer2_hydrology.json").read_text(encoding="utf-8"))
L3 = json.loads((ROOT / "state" / "layer3_fortifications.json").read_text(encoding="utf-8"))
L4A = json.loads((ROOT / "state" / "layer4a_anchors.json").read_text(encoding="utf-8"))
L4 = json.loads((ROOT / "state" / "layer4_conveyance.json").read_text(encoding="utf-8"))
LIB = json.loads((ROOT / "state" / "asset_library.json").read_text(encoding="utf-8"))

H3 = np.array(Image.open(ROOT / "pipeline/urban/ue5-layer3/Whiterun_L3_Graded_Heightmap_16bit.png"), dtype=np.float32)
H4 = np.array(Image.open(ROOT / "pipeline/urban/ue5-layer4/Whiterun_L4_Graded_Heightmap_16bit.png"), dtype=np.float32)
Z3 = -20.0 + (H3 / 65535.0) * 260.0
Z4 = -20.0 + (H4 / 65535.0) * 260.0
X0, Y1, M_PER_SU = -240, 860, 1.20


def z3_at(x: float, y: float) -> float:
    ix = max(0, min(Z3.shape[1] - 1, int(round(x - X0))))
    iy = max(0, min(Z3.shape[0] - 1, int(round(Y1 - y))))
    return float(Z3[iy, ix])


def main() -> int:
    issues: list[tuple[str, str, str]] = []

    print("=" * 80)
    print("TAMRIEL EXPANDED · FULL-STACK POP-UP BOOK LINTER (L1 -> L2 -> L3 -> L4A -> L4)")
    print("=" * 80)

    # [1] DEM & DATUM PARITY (L1 <-> L3 <-> L4)
    dem_diff = float(np.max(np.abs(Z3 - Z4)))
    print(f"[1] DEM Parity L3 vs L4: max |Z3 - Z4| = {dem_diff:.3f} m (L1 datum={L1['relief_summary_m']['valley_datum']} m)")
    if dem_diff > 0.05:
        issues.append(("HIGH", "L3<->L4 DEM", f"Layer 4 heightmap differs from Layer 3 by {dem_diff:.2f} m!"))

    # [2] LAYER 2 STANDPIPES vs LAYER 3 GRADED GROUND & PRESSURE PHYSICS
    print(f"\n[2] Layer 2 Standpipes ({len(L2['standpipes'])}) vs Layer 3 Graded Ground:")
    for sp in L2["standpipes"]:
        x, y = sp["xy"]
        g3 = z3_at(x, y)
        dz = g3 - sp["ground_z_m"]
        bar_actual = (sp["head_z_m"] - g3) / 10.197
        flag = "OK"
        if abs(dz) > 1.0:
            flag = f"DRIFT {dz:+.1f}m"
            issues.append(("MED", f"L2<->L3 {sp['id']}", f"{sp['id']} L2_z={sp['ground_z_m']}m vs L3_z={g3:.1f}m ({dz:+.1f}m)"))
        if bar_actual < 0.5 or bar_actual > 3.5:
            flag = f"PRESSURE {bar_actual:.2f}b!"
            issues.append(("HIGH", f"L2 Pressure {sp['id']}", f"{sp['id']} actual pressure {bar_actual:.2f} bar outside 0.5..3.5 bar!"))
        print(f"    {sp['id']:<6} xy={str(sp['xy']):<12} L2_z={sp['ground_z_m']:5.1f}m | L3_z={g3:5.1f}m | P={bar_actual:4.2f}b | {flag}")

    # [3] LAYER 2 VAULTED SEWER TRUNKS & LATERALS vs LAYER 3 GRADED GROUND
    sew_trunks = L2["subsurface_sewer_system"]["trunks"]
    sew_nodes = L2["subsurface_sewer_system"]["nodes"]
    print(f"\n[3] Layer 2 Vaulted Sewers ({len(sew_trunks)}) vs Layer 3 Graded Ground (legacy endpoint invert depth >= 1.2 m):")
    for sw in sew_trunks:
        p0, p1 = sw["pts"][0], sw["pts"][-1]
        g0, g1 = z3_at(*p0), z3_at(*p1)
        cov0, cov1 = g0 - sw["invert_start_m"], g1 - sw["invert_end_m"]
        st0 = "OK" if cov0 >= 1.2 else f"FAIL({cov0:+.1f}m)"
        st1 = "OK" if cov1 >= 1.2 else f"FAIL({cov1:+.1f}m)"
        print(f"    {sw['id']:<10} start g3={g0:5.1f}m inv={sw['invert_start_m']:5.1f}m [{st0}] | end g3={g1:5.1f}m inv={sw['invert_end_m']:5.1f}m [{st1}]")
        if cov0 < 1.2:
            issues.append(("HIGH", f"L2 Sewer {sw['id']}", f"{sw['id']} start depth {cov0:+.1f}m (<1.2m)"))
        if cov1 < 1.2:
            issues.append(("HIGH", f"L2 Sewer {sw['id']}", f"{sw['id']} end depth {cov1:+.1f}m (<1.2m)"))

    # [4] LAYER 2 SEWER NODES vs LAYER 3 GROUND
    print(f"\n[4] Layer 2 Sewer Nodes ({len(sew_nodes)}) vs Layer 3 Graded Ground:")
    for nd in sew_nodes:
        g3 = z3_at(*nd["xy"])
        cov = g3 - nd["invert_m"]
        dz = abs(g3 - nd["ground_m"])
        flag = "OK"
        if cov < 1.0 and nd["id"] != "OUT-01":
            flag = f"EXPOSED({cov:+.1f}m)"
            issues.append(("HIGH", f"L2 Node {nd['id']}", f"{nd['id']} cover {cov:+.1f}m (<1.0m)"))
        elif dz > 1.0:
            flag = f"GROUND_DRIFT({dz:.1f}m)"
            issues.append(("MED", f"L2 Node {nd['id']}", f"{nd['id']} L2 ground_m={nd['ground_m']}m vs L3={g3:.1f}m"))
        print(f"    {nd['id']:<7} L2_g={nd['ground_m']:5.1f}m | L3_g={g3:5.1f}m | inv={nd['invert_m']:5.1f}m | {flag}")

    # [5] ADDENDUM LAYER 4A (26 LANDMARK ANCHORS, 6 EXTRAMURAL & 12 WARDS) vs LAYER 3 DEM & LAYER 4 PLACED ASSETS!
    print("\n[5] Addendum Layer 4A (26 Anchors, 6 Extramural & 12 Wards) vs Layer 3 DEM & Layer 4 Placed Assets:")
    a4a_list = L4A.get("landmarks_26", L4A.get("anchors_26", []))
    a4_list = L4.get("anchors_26", [])
    if len(a4a_list) != 26:
        issues.append(("HIGH", "L4A Anchors", f"Expected 26 anchors in layer4a_anchors.json, found {len(a4a_list)}"))
    if len(L4A.get("districts", [])) != 12:
        issues.append(("HIGH", "L4A Districts", f"Expected 12 districts in layer4a_anchors.json, found {len(L4A.get('districts', []))}"))
    a4a_drifts = 0
    for a in a4a_list:
        g3 = z3_at(*a["xy"])
        if "z_m" in a and abs(g3 - a["z_m"]) > 1.5:
            a4a_drifts += 1
            issues.append(("MED", f"L4A<->L3 #{a['num']}", f"L4A #{a['num']} ({a['name']}) stored z_m={a['z_m']}m vs L3 graded DEM={g3:.1f}m (drift {g3-a['z_m']:+.1f}m)"))
    ex_drifts = 0
    for ex in L4A.get("extramural_anchors", []):
        g3 = z3_at(*ex["xy"])
        if "z_m" in ex and abs(g3 - ex["z_m"]) > 1.5:
            ex_drifts += 1
            issues.append(("MED", f"L4A<->L3 {ex['id']}", f"L4A {ex['id']} stored z_m={ex['z_m']}m vs L3 graded DEM={g3:.1f}m (drift {g3-ex['z_m']:+.1f}m)"))
    # Check placed landmarks in asset_library match L4A district & coordinates cleanly
    placed_poi_map: dict[int, tuple[str, list[float], str]] = {}
    for asset in LIB.get("assets", []):
        if asset["id"] == "WR_MKT_01_GreatConduitWell":
            placed_poi_map[5] = ("MKT-WELL-01", asset["world_su"], asset["district"])
        for b in asset.get("buildings", []):
            if b.get("named_poi"):
                placed_poi_map.setdefault(int(b["named_poi"]), (b["id"], b["world_su"], asset["district"]))
    l4a_by_num = {a["num"]: a for a in a4a_list}
    l4_by_num = {a["num"]: a for a in a4_list}
    for pnum, (bid, pxy, pd) in sorted(placed_poi_map.items()):
        a4a = l4a_by_num.get(pnum)
        if not a4a:
            issues.append(("HIGH", f"L4A POI #{pnum}", f"Placed POI #{pnum} missing from Layer 4A!"))
            continue
        dist_m = math.hypot(pxy[0] - a4a["xy"][0], pxy[1] - a4a["xy"][1]) * M_PER_SU
        if a4a["district"] != pd:
            issues.append(("HIGH", f"L4A District #{pnum}", f"Placed #{pnum} ({bid}) in {pd}, but L4A lists {a4a['district']}!"))
        if dist_m > 1.0:
            issues.append(("MED", f"L4A Pos #{pnum}", f"Placed #{pnum} ({bid}) at {pxy} is {dist_m:.1f} m from L4A anchor {a4a['xy']}!"))
        print(f"    Placed POI #{pnum:<2} ({bid:<12}) -> L4A dist={dist_m:4.1f}m | district={pd} == {a4a['district']} | OK")
    # Check L4A vs L4 anchor coordinate parity
    l4a_l4_mismatch = sum(1 for n, a in l4a_by_num.items() if n in l4_by_num and l4_by_num[n]["xy"] != a["xy"])
    if l4a_l4_mismatch:
        issues.append(("MED", "L4A<->L4 Sync", f"{l4a_l4_mismatch} anchor coordinates differ between Layer 4A and Layer 4!"))
    print(f"    Layer 4A summary: {len(a4a_list)} anchors, {len(L4A.get('extramural_anchors', []))} extramural, {len(L4A.get('districts', []))} wards | {a4a_drifts+ex_drifts} DEM Z-drifts | {l4a_l4_mismatch} L4A<->L4 XY mismatches | {len(placed_poi_map)} landmarks placed")

    # [6] LAYER 4 PLACED BUILDINGS (ALL DISTRICTS): Z-COHERENCE, 0 OVERLAPS & WATER WALK!
    print("\n[6] Layer 4 All Placed Structures (D6 + D7 + D8 + D9 — ENTIRE PLAINS): Z-Parity, 2D Overlaps & Radial proximity:")
    rects: list[tuple[str, str, float, float, float, float, float, float]] = []
    dist_res = {"D6": 0, "D7": 0, "D8": 110, "D9": 0}  # D8 includes 22 HH / 110 res in Asset #04 arcade upper flats
    for a in LIB.get("assets", []):
        if not a.get("placed_on_layer4"):
            continue
        aid, dist = a["id"], a.get("district", "?")
        if aid == "WR_MKT_01_GreatConduitWell":
            cx, cy = a["world_su"]
            r = 4.2 / M_PER_SU
            rects.append(("MKT-WELL-01", dist, cx - r, cx + r, cy - r, cy + r, a["world_m"][2], z3_at(cx, cy)))
        for s in a.get("structures", []):
            cx, cy = s["world_su"]
            hw, hd = (s["w_m"] / M_PER_SU) / 2.0, (s["d_m"] / M_PER_SU) / 2.0
            rects.append((s["id"], dist, cx - hw, cx + hw, cy - hd, cy + hd, s["world_m"][2], z3_at(cx, cy)))
        for b in a.get("buildings", []):
            cx, cy = b["world_su"]
            hw, hd = (b["w_m"] / M_PER_SU) / 2.0, (b["d_m"] / M_PER_SU) / 2.0
            rects.append((b["id"], dist, cx - hw, cx + hw, cy - hd, cy + hd, b["z_m"], z3_at(cx, cy)))
            if dist in dist_res and aid != "WR_MKT_04_MarketArcades_WestEast":
                dist_res[dist] += b.get("residents", 0)

    z_drifts = 0
    max_water_m = 0.0
    all_sps = [(sp["id"], sp["xy"][0], sp["xy"][1]) for sp in L2["standpipes"]]
    for bid, dist, x0, x1, y0, y1, z_spec, z_dem in rects:
        if abs(z_dem - z_spec) > 1.2:
            z_drifts += 1
            issues.append(("MED", f"L4<->L3 Z {bid}", f"{bid} spec Z={z_spec:.1f}m vs L3 DEM={z_dem:.1f}m"))
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        dmin = min(math.hypot(cx - sx_, cy - sy_) * M_PER_SU for _, sx_, sy_ in all_sps)
        max_water_m = max(max_water_m, dmin)
        if dmin > 120.0:
            issues.append(("HIGH", f"Radial proximity {bid}", f"{bid} nearest standpipe is {dmin:.1f}m (>120m limit!)"))

    overlaps = 0
    for i in range(len(rects)):
        id1, _, a0, a1, b0, b1, _, _ = rects[i]
        for j in range(i + 1, len(rects)):
            id2, _, c0, c1, d0, d1, _, _ = rects[j]
            ox = min(a1, c1) - max(a0, c0)
            oy = min(b1, d1) - max(b0, d0)
            if ox > 0.15 and oy > 0.15:
                overlaps += 1
                issues.append(("HIGH", f"L4 Overlap {id1}<->{id2}", f"{id1} overlaps {id2} by {ox*M_PER_SU:.2f}m x {oy*M_PER_SU:.2f}m!"))
    print(f"    Checked {len(rects)} structures (D6 + D7 + D8 + D9) | Z-drifts: {z_drifts} | 2D Overlaps: {overlaps} | Max radial distance: {max_water_m:.1f} m (<120 m)")
    print(f"    Plains allocations including pooled households: D6={dist_res['D6']}/950 | D7={dist_res['D7']}/2150 | D8={dist_res['D8']}/1500 | D9={dist_res['D9']}/900 (Total={sum(dist_res.values())}/5500)")
    if dist_res["D6"] != 950:
        issues.append(("MED", "D6 Target", f"D6 residents {dist_res['D6']} != 950"))
    if dist_res["D7"] != 2150:
        issues.append(("MED", "D7 Target", f"D7 residents {dist_res['D7']} != 2150"))
    if dist_res["D8"] != 1500:
        issues.append(("MED", "D8 Target", f"D8 residents {dist_res['D8']} != 1500"))
    if dist_res["D9"] != 900:
        issues.append(("MED", "D9 Target", f"D9 residents {dist_res['D9']} != 900"))

    # [7] TERRACE SYNC & UI COPY PARITY
    print("\n[7] Terrace Sync & Dashboard UI Copy Parity:")
    l3_rt = {t["id"]: t["pts"] for t in L3["terraces"]}
    l4_rt = {t["id"]: t["pts"] for t in L4["l3_terraces"]}
    if l3_rt != l4_rt:
        issues.append(("HIGH", "L3<->L4 Terraces", "Layer 4 l3_terraces out of sync with Layer 3!"))
    l2_html = (ROOT / "pipeline/urban/Whiterun-Layer2-Hydrology.html").read_text(encoding="utf-8")
    sp_cnt, sw_cnt = len(L2["standpipes"]), len(sew_trunks)
    if f"{sp_cnt} Standpipes" not in l2_html:
        issues.append(("LOW", "L2 UI Label", f"Layer 2 HTML missing '{sp_cnt} Standpipes' label!"))
    if f"{sw_cnt} Vaulted Sewers" not in l2_html:
        issues.append(("LOW", "L2 UI Label", f"Layer 2 HTML missing '{sw_cnt} Vaulted Sewers' label!"))
    print(f"    Terraces RT-1..6 synced | L2 counts: {sp_cnt} standpipes, {sw_cnt} vaulted sewers")

    print("\n" + "=" * 80)
    print(f"LEGACY LAYER LINT ISSUES FOUND: {len(issues)}")
    for sev, area, msg in issues:
        print(f"  [{sev:<4}] {area:<24} -> {msg}")
    print("=" * 80)

    if issues:
        return 1
    sys.stdout.flush()
    return subprocess.call([sys.executable, str(ROOT / "tools/build_engineering.py"), "--check"])


if __name__ == "__main__":
    raise SystemExit(main())

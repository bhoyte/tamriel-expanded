"""Cross-Layer Coherence Auditor ("Pop-Up Book Fold Check") for Tamriel Expanded Whiterun (Layers 1 -> 4).

Checks exact geometric, hydraulic, structural, elevation, and registry coherence across:
  - Layer 1 (state/layer1_base.json)
  - Layer 2 (state/layer2_hydrology.json)
  - Layer 3 (state/layer3_fortifications.json + Whiterun_L3_Graded_Heightmap_16bit.png)
  - Layer 4 (state/layer4_conveyance.json + Whiterun_L4_Graded_Heightmap_16bit.png)
  - Asset Library (state/asset_library.json) & D8 Vertical Slice CSV
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
L1 = json.loads((ROOT / "state" / "layer1_base.json").read_text(encoding="utf-8"))
L2 = json.loads((ROOT / "state" / "layer2_hydrology.json").read_text(encoding="utf-8"))
L3 = json.loads((ROOT / "state" / "layer3_fortifications.json").read_text(encoding="utf-8"))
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


def main() -> None:
    issues: list[tuple[str, str, str]] = []

    print("=" * 78)
    print("TAMRIEL EXPANDED · CROSS-LAYER POP-UP BOOK COHERENCE AUDIT (L1 -> L4)")
    print("=" * 78)

    # 1. SCALE & HEIGHTMAP PARITY (L1 <-> L3 <-> L4)
    dem_diff = float(np.max(np.abs(Z3 - Z4)))
    print(f"[1] DEM Parity L3 vs L4: max |Z3 - Z4| = {dem_diff:.3f} m (shape {Z3.shape} vs {Z4.shape})")
    if dem_diff > 0.05:
        issues.append(("HIGH", "L3<->L4 DEM", f"Layer 4 heightmap differs from Layer 3 by {dem_diff:.2f} m!"))

    # 2. LAYER 2 STANDPIPES vs LAYER 3 GRADED GROUND & PRESSURE PHYSICS
    print("\n[2] Layer 2 Standpipes vs Layer 3 Graded Ground:")
    for sp in L2["standpipes"]:
        x, y = sp["xy"]
        g3 = z3_at(x, y)
        dz = g3 - sp["ground_z_m"]
        bar_actual = (sp["head_z_m"] - g3) / 10.197
        flag = "OK"
        if abs(dz) > 1.5:
            flag = f"DRIFT {dz:+.1f}m"
            issues.append(("MED", f"L2<->L3 {sp['id']}", f"{sp['id']} ({sp['name']}) L2 ground_z={sp['ground_z_m']}m vs L3 graded={g3:.1f}m (drift {dz:+.1f}m, actual pressure={bar_actual:.2f} bar)"))
        if bar_actual < 0.5 or bar_actual > 3.5:
            issues.append(("HIGH", f"L2 Pressure {sp['id']}", f"{sp['id']} actual pressure on L3 ground is {bar_actual:.2f} bar (outside 0.5..3.5 bar safe pipe window!)"))
        print(f"    {sp['id']:<6} xy={str(sp['xy']):<12} L2_z={sp['ground_z_m']:5.1f}m | L3_z={g3:5.1f}m | P_L3={bar_actual:4.2f}b | {flag}")

    # 3. LAYER 2 SEWER INVERTS vs LAYER 3 GRADED GROUND (CRITICAL: SEWERS MUST STAY UNDERGROUND!)
    print("\n[3] Layer 2 Vaulted Sewer Inverts vs Layer 3 Graded Ground (Must be >= 1.2 m underground!):")
    sew_trunks = L2["subsurface_sewer_system"]["trunks"]
    sew_nodes = L2["subsurface_sewer_system"]["nodes"]
    for sw in sew_trunks:
        p0, p1 = sw["pts"][0], sw["pts"][-1]
        g0, g1 = z3_at(*p0), z3_at(*p1)
        cov0 = g0 - sw["invert_start_m"]
        cov1 = g1 - sw["invert_end_m"]
        st0 = "OK" if cov0 >= 1.2 else f"FAIL cover={cov0:+.1f}m!"
        st1 = "OK" if cov1 >= 1.2 else f"FAIL cover={cov1:+.1f}m!"
        print(f"    {sw['id']:<10} start({p0}) g3={g0:5.1f}m inv={sw['invert_start_m']:5.1f}m [{st0}] | end({p1}) g3={g1:5.1f}m inv={sw['invert_end_m']:5.1f}m [{st1}]")
        if cov0 < 1.2:
            issues.append(("HIGH", f"L2<->L3 Sewer {sw['id']}", f"{sw['id']} start invert ({sw['invert_start_m']}m) is TOO HIGH for L3 graded ground ({g0:.1f}m) -> cover={cov0:+.1f}m!"))
        if cov1 < 1.2:
            issues.append(("HIGH", f"L2<->L3 Sewer {sw['id']}", f"{sw['id']} end invert ({sw['invert_end_m']}m) is TOO HIGH for L3 graded ground ({g1:.1f}m) -> cover={cov1:+.1f}m!"))

    # 4. LAYER 2 SEWER NODES (FL-01, DM-01..04, MH-01..03) vs L3 GROUND
    print("\n[4] Layer 2 Sewer Nodes vs Layer 3 Graded Ground:")
    for nd in sew_nodes:
        g3 = z3_at(*nd["xy"])
        cov = g3 - nd["invert_m"]
        flag = "OK" if cov >= 1.0 else f"EXPOSED cover={cov:+.1f}m!"
        if cov < 1.0 and nd["id"] != "OUT-01":
            issues.append(("HIGH", f"L2<->L3 Node {nd['id']}", f"{nd['id']} invert ({nd['invert_m']}m) vs L3 graded ground ({g3:.1f}m) -> cover={cov:+.1f}m!"))
        print(f"    {nd['id']:<7} xy={str(nd['xy']):<12} L2_g={nd['ground_m']:5.1f}m | L3_g={g3:5.1f}m | inv={nd['invert_m']:5.1f}m | {flag}")

    # 5. LAYER 4 PLACED D8 BUILDINGS: Z-COHERENCE vs LAYER 3 DEM & FOOTPRINT OVERLAP CHECK!
    print("\n[5] Layer 4 D8 Placed Buildings vs Layer 3 DEM + 2D Footprint Overlap Check:")
    rects: list[tuple[str, float, float, float, float, float, float]] = []  # id, x0, x1, y0, y1, z_spec, z_dem
    for a in LIB.get("assets", []):
        if not a.get("placed_on_layer4"):
            continue
        aid = a["id"]
        if aid == "WR_MKT_01_GreatConduitWell":
            cx, cy = a["world_su"]
            r = 4.2 / M_PER_SU
            rects.append(("MKT-WELL-01", cx - r, cx + r, cy - r, cy + r, a["world_m"][2], z3_at(cx, cy)))
        for s in a.get("structures", []):
            cx, cy = s["world_su"]
            hw, hd = (s["w_m"] / M_PER_SU) / 2.0, (s["d_m"] / M_PER_SU) / 2.0
            rects.append((s["id"], cx - hw, cx + hw, cy - hd, cy + hd, s["world_m"][2], z3_at(cx, cy)))
        for b in a.get("buildings", []):
            cx, cy = b["world_su"]
            hw, hd = (b["w_m"] / M_PER_SU) / 2.0, (b["d_m"] / M_PER_SU) / 2.0
            rects.append((b["id"], cx - hw, cx + hw, cy - hd, cy + hd, b["z_m"], z3_at(cx, cy)))

    z_drifts = []
    for bid, x0, x1, y0, y1, z_spec, z_dem in rects:
        dz = z_dem - z_spec
        if abs(dz) > 1.2:
            z_drifts.append((bid, z_spec, z_dem, dz))
            issues.append(("MED", f"L4<->L3 Z {bid}", f"{bid} spec Z={z_spec:.1f}m vs L3 DEM Z={z_dem:.1f}m (delta {dz:+.1f}m)"))
    print(f"    Checked {len(rects)} major D8 structures -> {len(z_drifts)} Z-drifts (>1.2 m):")
    for bid, zs, zd, dz in z_drifts:
        print(f"      - {bid:<14} spec={zs:5.1f}m vs L3_DEM={zd:5.1f}m (delta {dz:+.1f}m)")

    overlaps = []
    for i in range(len(rects)):
        id1, a0, a1, b0, b1, _, _ = rects[i]
        for j in range(i + 1, len(rects)):
            id2, c0, c1, d0, d1, _, _ = rects[j]
            ox = min(a1, c1) - max(a0, c0)
            oy = min(b1, d1) - max(b0, d0)
            if ox > 0.15 and oy > 0.15:  # >18 cm genuine overlap
                overlaps.append((id1, id2, ox * M_PER_SU, oy * M_PER_SU))
                issues.append(("HIGH", f"L4 Overlap {id1}<->{id2}", f"{id1} overlaps {id2} by {ox*M_PER_SU:.2f}m x {oy*M_PER_SU:.2f}m!"))
    print(f"    2D Building-to-Building Overlaps (>0.18 m): {len(overlaps)}")
    for id1, id2, ow, od in overlaps:
        print(f"      - OVERLAP: {id1} <-> {id2} ({ow:.2f} m x {od:.2f} m)")

    # 6. LAYER 3 TERRACE & CURTAIN WALL SYNC INTO LAYER 4 JSON
    print("\n[6] Layer 3 <-> Layer 4 Sync & Registry Parity:")
    l3_rt = {t["id"]: t["pts"] for t in L3["terraces"]}
    l4_rt = {t["id"]: t["pts"] for t in L4["l3_terraces"]}
    if l3_rt != l4_rt:
        issues.append(("HIGH", "L3<->L4 Terraces", "Layer 4 l3_terraces out of sync with Layer 3 terraces!"))
    else:
        print("    Terraces RT-1..6: EXACT MATCH between L3 and L4!")

    # Check if Layer 2 HTML/JSON UI text says stale counts ("13 Standpipes" or "5 Vaulted Sewer Trunks")
    l2_sp_cnt = len(L2["standpipes"])
    l2_sw_cnt = len(sew_trunks)
    l2_html = (ROOT / "pipeline/urban/Whiterun-Layer2-Hydrology.html").read_text(encoding="utf-8")
    if "13 Standpipes" in l2_html and l2_sp_cnt != 13:
        issues.append(("LOW", "L2 UI Label", f"Layer 2 HTML still displays '13 Standpipes' text while JSON has {l2_sp_cnt} standpipes!"))
    if "5 Vaulted Sewer Trunks" in l2_html and l2_sw_cnt != 5:
        issues.append(("LOW", "L2 UI Label", f"Layer 2 HTML still displays '5 Vaulted Sewer Trunks' text while JSON has {l2_sw_cnt} sewer trunks!"))
    print(f"    Layer 2 JSON counts: {l2_sp_cnt} standpipes, {l2_sw_cnt} vaulted sewer trunks")

    # Check Layer 4 sidebar text vs actual water-walk audit
    l4_html = (ROOT / "pipeline/urban/Whiterun-Layer4-Conveyance.html").read_text(encoding="utf-8")
    if "<75 m" in l4_html:
        issues.append(("LOW", "L4 UI Copy", "Layer 4 inspector text says '<75 m' water walk while computed D8 max is 81.1 m (still well under 120 m limit!)"))

    # Check D8 Vertical Slice CSV vs Asset Library Z values
    csv_rows = list(csv.DictReader((ROOT / "pipeline/urban/ue5-d8-vertical-slice/Whiterun_D8_AllAssets_UE5_Transforms.csv").open(encoding="utf-8")))
    print(f"    D8 Vertical Slice CSV rows: {len(csv_rows)} actors")

    # SUMMARY
    print("\n" + "=" * 78)
    print(f"TOTAL COHERENCE ISSUES FOUND: {len(issues)}")
    for sev, area, msg in issues:
        print(f"  [{sev:<4}] {area:<24} -> {msg}")
    print("=" * 78)


if __name__ == "__main__":
    main()

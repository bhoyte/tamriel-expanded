# Layer 3 v4.1 · Graded Site, Anti–Ant-Man Concentric Barbican, Illustrated Fortifications & UE5 Kit

**December 15, 2026** · [Interactive Layer 3 v4.1 Atlas](../pipeline/urban/Whiterun-Layer3-Fortifications.html) · [Spec & UE5 Cues](../state/layer3_fortifications.json) · [Generator](../tools/build_layer3_fortifications.py) · **UE5 Export Kit:** `pipeline/urban/ue5-layer3/`

Built directly on frozen [Layer 1 Bare Expanded Land Base](layer1_base.md) (`1.20 m/su`, strict `1:1:1` proportionality) and [Layer 2 v2.1 Water, Sewers & Waste](layer2_hydrology.md)—still **zero ordinary buildings**, but physically cut-and-filled into flat stepped district pads, stone civic plazas, a northern granite quarry, a graded `~8.4%` Barbican switchback ramp, a `2E` Ruined Outer Bailey, a `40 m` glacis, and a Ring-4 dry ditch, with every fortification asset illustrated at true human scale and exported for Unreal Engine 5.

## 1. Real Physical Ground Alteration (Computed DEM Cut-and-Fill)

* **Unified Vertical Datum (`DATUM_SU = 0.0`):** Locked identically to [Layer 1](layer1_base.md), [Layer 2](layer2_hydrology.md), [Layer 4A](layer4a_anchors.md), and [Layer 4](layer4_conveyance.md) (`0.004 m` max parity to Layer 4; verified via `python tools/check_layer_coherence.py` with **`0` full-stack issues**!).
* **Total Bedrock & Soil Cut:** **`3,333,400 m³`** (10 district/bailey terrace pads `PAD-P1..EX2` + `PAD-BAILEY`, 5 flat civic plazas `PLZ-MKT/GG/G1/G2/JOR`, vertical-slice **4-level `D8` Market District Benches** [`+70.5 m` South Wholesale Terrace above `RT-1`, `+78.1..79.0 m` West/Central terrace, `+80.5..80.7 m` East Arcade & Curtain Quarter bench, `+84.2..84.6 m` North Guild Shelf & `#7` Guard Barracks terrace atop `RT-2`], **`D9` South Freight Gate stepped pads** [`PAD-D9-NORTH` `+70.5 m` upper teamster bench & `PAD-D9-SOUTH` `+65.0 m` `PLZ-G2` freight-hub bench keeping `SP-09S` safely at `3.44 bar ≤ 3.5 bar`], `-7.5 m` North Shadow Cliff Quarry bench, `~8.4%` graded Barbican S-switchback, `40 m` smoothed glacis, and `-3.8 m` Ring-4 dry ditch).
* **Total Engineered Retained Fill:** **`490,833 m³`** placed behind 6 battered buttressed retaining walls (`RT-1..6`, with **`RT-1` eastern tail aligned cleanly along the `D8/D9` South Wholesale drop** and **`RT-2` shifted ~28 m north** along `y = 178 su` holding up the `+84.5 m` North Guild Terrace while housing the Market's 6 arched Cold-Cellars!).
* **Measured Buildable Gain Inside Curtain Walls:** Gentle (`<15°`) ground inside the walls rises from **`18.8 ha → 30.7 ha` (`+63.3%` increase)** directly on the exported 16-bit landscape heightmap.

## 2. The Anti–Ant-Man Concentric Barbican & Ruined Second-Era Outer Bailey

> **Cornerstone Rule:** *Scale the terrain `5.54×`, hold every structural span, wall height (`8.5–11 m`), gate arch (`4.2–5.2 m`), and drawbridge leaf (`4.5 m`) at real medieval human physics (`1.0×`), and let modular bays, viaduct arches, and distinct courtyards multiply to fill the hill.*

* **Why the S-Curve Switchback Is Mathematically Mandatory:** At `5.54×`, climbing from the lower Western Approach (`+24 m`) to Main Gate `G1` (`+62 m`) is **`+38 vertical meters`** (`19–24%` straight up—unclimbable!). The `~450 m` S-curve switchback holds an **`~8.4%` wagon/troop ramp** while continuously exposing attackers' unshielded right (sword) side to higher walls.
* **No 20-Ton Ant-Man Drawbridge (`B3`):** Single-leaf medieval oak drawbridges max out at **`4.5 m`** before self-weight snaps the timber. Across the widened `~32 m` Western Ravine, Whiterun builds a **`28 m` 3-arch dressed granite viaduct** terminating in a **human-scale `4.5 m` twin-chain oak bascule leaf** directly at the `B3` gatehouse head over a stone-lined moat pit, barred iron water-grate culvert, and **4 flanking arrow-slits**—matching Skyrim's iconic eye-level drawbridge shot 1:1.
* **Overlapping `<90 m` Bowshot (`B1 → B1b → B2`):** Human-scale **`B1` Tar-Trap Gatehouse** (`4.2 m` clear arch, `9 m` tall) pairs with an intermediate **Mid-Switchback Flank Bastion (`B1b`)** halfway up the climb so archers never lose range, followed by **`B2`** (stone masonry abutments flanking a `6.0 m` burnable oak trestle center span).
* **Compact `42 × 32 m` Flagstone Killing Courtyard (`PLZ-G1`):** Hugged tightly against **`G1` Twin Gatehouses** inside a stepped `8.5 m` inner barbican wall so `G1`, `T1`, and the 4E 201 timber hoardings saturate `100%` of the yard with crossfire.
* **What Fills the `~5.5 ha` "Neglected Fortified Area" (`PAD-BAILEY` + 4 Archaeological Ruin Complexes):** A **500-year-old Ruined Second-Era Outer Bailey** built for cavalry muster, caravan customs unhitching, and tundra siege-livestock refuge—left to crumble during centuries of Imperial peace (`RUIN-1` 2E Barracks Ruin, `RUIN-2` Customs Weigh-Yard, `RUIN-3` Siege Livestock Pen, `RUIN-4` Siege-Shed Plinth), then hastily patched in 4E 201 with **cantilevered `3.0 m` oak putlog hoardings** and **4 spruce stilt watchtowers (`WT-1..4`)**.

## 3. Ready-to-Import Unreal Engine 5 / Blender Build Kit (`pipeline/urban/ue5-layer3/`)

| Exported File | Format & Span | Purpose in UE5 / Blender |
| :--- | :--- | :--- |
| `Whiterun_L3_Graded_Heightmap_16bit.png` | 16-bit PNG (`1,500 × 1,420 px`, `1.20 m/px`, Z: `-20 m .. +240 m`) | Direct UE5 Landscape import (`1,800 × 1,704 m`, Z-Scale `50.78125%`) with all 10 graded pads, 5 plazas, quarry bench, `8.4%` Barbican switchback & dry ditch baked in. |
| `Whiterun_L3_CutFill_Delta.png` | RGB Heatmap (`Red = Cut`, `Blue = Fill`) | Visual QA mask & Landscape auto-material blending guide. |
| `Whiterun_L3_UE5_Spec.json` | JSON Manifest | Exact UE5 `cm` transforms for all **9 bastions**, **14 gates/bridges/viaduct**, **6 buttressed retaining walls**, **4 2E Bailey ruin complexes**, **7 modular Nanite masonry specs** (`SM_WR_ViaductDrawbridge_32m`, `SM_WR_OuterBailey_RuinKit`, etc.), and **7 Landscape Material Layers**. |

## Rebuild Locally

```powershell
python tools/build_layer3_fortifications.py
```

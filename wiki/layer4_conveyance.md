# Layer 4 v5.0 · Planned Stone Road Network, Conveyance Infrastructure, Cliff Hoists, Timber Boom & UE5 Spline Kit

**December 15, 2026** · [Interactive Layer 4 v5.0 Atlas](../pipeline/urban/Whiterun-Layer4-Conveyance.html) · [Conveyance & Spline Spec](../state/layer4_conveyance.json) · [Generator](../tools/build_layer4_conveyance.py) · **UE5 Export Kit:** `pipeline/urban/ue5-layer4/`

Built cumulatively directly on top of [Layer 3 v4.1's Graded 16-Bit DEM & Illustrated Fortifications](layer3_fortifications.md) and aligned to all **26 Landmark District Anchors & 12 Living Wards** from [Layer 4A](layer4a_anchors.md)—banishing abstract "rainbow spaghetti" lines in favor of true physical-width kerbed granite carriageways, cobble block collectors, Pomerium fire-watch ring roads, drawn granite stair treads, mechanical cliff hoists, the White River timber boom, and ready-to-import **Unreal Engine 5 Landscape Splines**.

## 1. Planned Street Hierarchy (`12.09 km` Total Network — Zero Spaghetti)

* **Class 1 · Primary Stone Carriageways (`4.59 km`, `5.6–7.0 m` wide, crowned granite setts + `1.0 m` raised kerbs):**
  * **Regional & South Freight Spine (`R-REG-W`, `R-REG-S`, `R-FRT-SE`):** Brings heavy `2–3 ton` ox-wagons from `TB-W`/`TB-S` across `BR-0` & `BR-1`, climbs the **`≤6.8%` SE Windmill Freight Switchback** (with Rest Apron `YD-SW`) straight through **South Gate `G2`** into Ysolda Broker Plaza (`PLZ-G2`) & **Grand Market Receiving Yard (`#5`)**.
  * **White River Timber Haul Road (`R-TIMBER`):** Links **`BOOM-1` / `DOCK-1`** across **`BR-2`** straight onto the SE Switchback.
  * **Anti–Ant-Man Barbican Switchback (`R-BARB`, `~8.4%`):** Climbs `+38 m` via `B1 → B1b → B2 → B3 (28 m 3-arch viaduct + 4.5 m drawbridge) → Killing Yard → G1 → Gate-to-Market Boulevard (`R-MAIN-P`)`.
  * **West Tier Freight Ramp (`R-G4-RAMP`, `≤7.6%` ribbed non-slip granite setts):** The ONLY wheeled road into Wind District—linking Market Square through `YD-G4` & `G4` past Carlotta (`#23`), Uthgerd (`#21`), Amren (`#22`), and Kynareth Infirmary (`#15`) directly to **`HOIST-1` Lower Freight Yard**.
* **Class 2 · Pomerium Military/Fire Ring, Block Collectors & Arkay Slate Funeral Lane (`6.31 km`, `3.8–5.0 m` wide):**
  * **Pomerium Wall-Walk Ring (`R-POM-SW/E/NW`):** `5.0 m` military, fire-bucket, and `03:00–05:30` pre-dawn gong-farmer loop hugging the entire `2.90 km` stone curtain.
  * **Closed Urban Block Collectors (`R-PL-LOW/NORTH/X1/X2`, `R-WIND-CLAN/RING`, `R-JORR`, `R-CITADEL`, `R-EX-SUBURB`):** Carve clean `55–70 m` walkable, fire-accessible medieval city blocks around all 26 reserved landmark anchor footprints (`#1–#26`).
  * **Arkay Funeral & Cold-Cliff Way (`R-ARKAY`, `3.8 m` cool slate flagstones):** Links the North Shadow Chapel (`#25`) cleanly out East Postern `G3` to the Extramural Barrow-Field (`EX-6`), keeping `~380` annual processions off Market Square.
* **Class 3 · Monumental Ceremonial Stairs & Pedestrian Terrace Cut-Throughs (`1.19 km`, `0%` carts):**
  * **Central Water Stair (`ST-WATER`, `6.2 m` wide + twin `14 L/s` geothermal cascades):** `100%` pedestrian from Market (`#5`) → `G5` → Gildergreen (`#14`) → `G7` High Bridge → Dragonsreach (`#26`).
  * **Jorrvaskr Ceremonial Stair (`ST-JORR`) + 4 Terrace Shortcut Stairs (`ST-P1/P2/W1/W2`)** slicing cleanly across retaining walls `RT-1..4`.

## 2. All Physical Conveyance Infrastructure Assets

* **`HOIST-1` · Dragonsreach `32 m` Treadwheel Cliff Hoist (`550 kg`, `22 t/day`):** Mont-Saint-Michel twin-man oak treadwheel crane cantilevered off the Citadel plinth lifting palace grain, firewood, mead, and repair stone straight up from Upper Wind Freight Yard.
* **`HOIST-2` · Skyforge `19 m` Ore & Charcoal Hoist (`400 kg`, `6 t/day`):** Feeds charcoal sacks, iron ingots, and quench water up the eastern basalt crag to `#19` Skyforge.
* **`BOOM-1` + `DOCK-1` · White River `72 m` Chained Log Boom & Capstan Sawpit (`45 t/day`):** Diagonal floating spruce boom moored to twin stone river dolphins across the `54 m` White River, eliminating `~120` heavy log wagons/week.
* **4 Heavy Wagon Turning Aprons (`YD-STAB`, `YD-SW`, `YD-G4`, `YD-MKT`, `15–22 m` radius for 4-oxen rigs), 3 Customs Toll-Bars (`TB-W/S/E`) & 7 Stone Roadside Water Troughs (`TR-1..7`).**
* **Winter `-15°C` Ice-Road & Runner-Sledge Operations:** Frozen White River carries iron-shod sledges at **`2.0×` payload**, while the **`+4°C` Gildergreen geothermal halo** melts snow right off the Central Water Stair.

## 3. Ready-to-Import Unreal Engine 5 / Blender Build Kit (`pipeline/urban/ue5-layer4/`)

| Exported File | Format & Contents | Purpose in UE5 / Blender |
| :--- | :--- | :--- |
| `Whiterun_L4_Graded_Heightmap_16bit.png` | 16-bit PNG (`1,500 × 1,420 px`, Z `-20..+240 m`) | Layer 3 DEM further smooth-graded along all `12.09 km` of carriageways, turning aprons & slipways. |
| `Whiterun_L4_RoadMask_RGB.png` | RGB Landscape Splat Mask | `R` = Primary Dressed Cobble, `G` = Collector Setts/Pomerium, `B` = Stairs & Stone Plazas. |
| `Whiterun_L4_UE5_Splines.json` | JSON Spline & Kit Manifest | Exact `cm` XYZ spline vertices, widths, grades & materials for all 26 routes + 8 modular conveyance assets (`SM_WR_CobbleRoad_6m`, `SM_WR_TreadwheelHoist_32m`, `SM_WR_LogBoom_Dolphin`, etc.). |

## Rebuild Locally

```powershell
python tools/build_layer4_conveyance.py
```

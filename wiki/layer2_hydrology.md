# Layer 2 · Hydrology, Artesian Supply, Pressure Physics & Sanitation

**December 14, 2026** · [Interactive Layer 2 Hydrology Atlas](../pipeline/urban/Whiterun-Layer2-Hydrology.html) · [Hydraulic Spec](../state/layer2_hydrology.json) · [Generator](../tools/build_layer2_hydrology.py)

Built strictly on top of the frozen [Layer 1 Bare Expanded Land Base](layer1_base.md) (`1:1:1` proportionality at `1.20 m/su`, zero buildings/walls/roads). Every hydraulic node, drop-shaft, standpipe pressure (`bar`), waterwheel head, and storm sub-basin is computed directly from the Layer 1 DEM.

## Key Engineering Results

* **Artesian Fault Springhead (`+166.0 m`, `32.0 L/s` nominal, `12.0°C`):** Pressurized, lightly geothermal fault spring rising beneath the summit bluff gives `2,764,800 L/day` supply against `482,000 L/day` (`5.58 L/s`) consumptive demand for 10,000 residents + 1,800 livestock + crafts/baths (**`5.74×` safety margin**). Vaulted storage across C1–C4 totals **`19,100 m³` (`39.6` days full siege autonomy)**.
* **Pressure-Break Physics (Why 4 Stepped Castella Are Mandatory):** Over the real `153.8 m` drop from Summit Spring (`+166 m`) to the SW Apron (`+12.2 m`), an unbroken pipe would hit **`15.08 bar` (`219 psi`)**—bursting medieval bored-larch or clay pipes (`~3.5 bar` limit). Four atmospheric **Castella Aquae** (`C1 @ +158 m`, `C2 @ +126 m`, `C3 @ +100 m`, `C4 @ +38 m`) reset static head to `0 bar` via baffled stone drop-shafts, keeping all **13 gravity standpipes (`120 m` walk/fire radius)** safely within **`0.78–3.21 bar`** and strictly downhill!
* **Gildergreen Geothermal Microclimate:** Continuous `14 L/s` lightly warm (`~10°C`) artesian cascade circling the middle-shelf basin (`+102.6 m`) sustains a **`+4°C` frost-free soil halo** during `-15°C` Nordic winters while keeping all 13 standpipes ice-free.
* **Hydropower (`~50.4 kW` total continuous mechanical power):**
  * **Western Forge Waterwheels (`1.4 kW` combined):** Two `11 m` overshot drops on the `10 L/s` western industrial branch powering bellows, grindstones & trip-hammers.
  * **White River Mill-Leat (`49.0 kW`):** Contour headrace canal tapping the SE White River rapids (`+38 m → +3 m`, `0.35 m³/s`, `22 m` net head) driving 4 stepped overshot gristmills & fulling mills to grind 7–10 tons/day of flour.
* **4-Class Purity Governance & Honningbrew-Safe Nutrient Loop:** Shared pixel-identical DEM waterway base (`tools/whiterun_hydro_mask.py`) feeds both bluff surface cascades cleanly into the canonical **Forked Whiterun Creek** (`West Fork @ 234,28` + `East Fork @ 497,-59` → united creek → **Y-Confluence at `1055,-265`** into the `50–68 m` White River). Strict spatial separation keeps all greywater & sanitation off Whiterun Creek: a contour interceptor drain north of the creek carries greywater strictly **downstream of Honningbrew & the Y-Confluence** to reed settling ponds & downwind NE compost beds (`12 tons/day` / `4,380 tons/yr` organic fertilizer for `~220 ha` of farms).

## Rebuild Locally

```powershell
python tools/build_layer2_hydrology.py
```

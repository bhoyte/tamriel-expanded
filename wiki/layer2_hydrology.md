# Layer 2 v2.1 · Water, Sub-Surface Vaulted Sewers, Waste & Script Studio

**December 15, 2026** · [Interactive Layer 2 v2.1 Atlas](../pipeline/urban/Whiterun-Layer2-Hydrology.html) · [Scale Guide & Script Assistant](layer2_script_assistant.md) · [Hydraulic & Waste Spec](../state/layer2_hydrology.json) · [Generator](../tools/build_layer2_hydrology.py)

Built strictly on top of the frozen [Layer 1 Bare Expanded Land Base](layer1_base.md) (`1:1:1` proportionality at `1.20 m/su`, zero buildings/walls/roads). Every reservoir head, baffled drop-shaft, pipe pressure (`bar`), waterwheel head, storm sub-basin, vaulted sewer invert, and waste transfer haul is computed directly from the Layer 1 DEM.

## 1. Potable Supply, Pressure Physics & Hydropower

* **Artesian Fault Springhead (`+166.0 m`, `32.0 L/s` nominal, `12.0°C`):** Pressurized, lightly geothermal fault spring rising beneath the summit bluff delivers `2,764,800 L/day` against `482,000 L/day` (`5.58 L/s`) consumptive demand for 10,000 residents + 1,800 livestock + crafts/baths (**`5.74×` safety margin**). Vaulted storage across C1–C4 totals **`19,100 m³` (`39.6` days full siege autonomy)**.
* **Pressure-Break Physics (Why 4 Stepped Castella Are Mandatory):** Over the `153.8 m` drop from Summit Spring (`+166 m`) to the SW Apron (`+12.2 m`), an unbroken pipe would reach **`15.08 bar` (`219 psi`)**—bursting medieval bored-larch or clay pipes (`~3.5 bar` limit). Four atmospheric **Castella Aquae** (`C1 @ +166 m`, `C2 @ +126 m`, `C3 @ +100 m`, `C4 @ +38 m`) reset static head to `0 bar` via baffled stone drop-shafts, keeping all **21 gravity standpipes/cisterns (`120 m` walk/fire radius, sampled directly off Layer 3's graded `DATUM_SU = 0.0` DEM, including `D8` cisterns `SP-06W/E/N/S`, `SP-07`, `D9` cisterns `SP-09S` `3.44 bar` & `SP-09E` `2.89 bar`, and `D7` cisterns `SP-08` `2.25 bar`, `SP-08W` `2.27 bar`, `SP-08N` `1.97 bar` & `SP-10` `3.04 bar`)** strictly downhill within **`0.66–3.44 bar`**.
* **Gildergreen Geothermal Microclimate:** Continuous `14 L/s` lightly warm (`~10°C`) artesian cascade circling the middle-shelf basin (`+102.6 m`) sustains a **`+4°C` frost-free soil halo** during `-15°C` Nordic winters while keeping all 13 standpipes ice-free.
* **Hydropower (`~50.4 kW` total continuous mechanical power):**
  * **Western Forge Waterwheels (`1.4 kW` combined):** Two `11 m` overshot drops on the `10 L/s` western industrial branch powering bellows, grindstones & trip-hammers.
  * **White River Mill-Leat (`49.1 kW`):** Contour headrace canal tapping the SE White River rapids (`+38 m → +3 m`, `0.35 m³/s`, `22 m` net head) driving 4 stepped overshot gristmills & fulling mills to grind 7–10 tons/day of flour.

## 2. Sub-Surface Vaulted Sewers & Drop-Manholes (Mode 6 · X-Ray)

* **Why Whiterun Has No Navigable "Ratway" (Series Foreshadowing for Riften):** Smooth storm/greywater tunnels running straight down Whiterun's `12–25%` bedrock bluff cliffs (`SEW-C` plunges `48.2 m` in `115 m` = `41.9%` grade) would hit `6–10 m/s` supercritical velocity and shred stone masonry. Whiterun's engineers therefore built **compact, non-navigable `1.0×1.4 m` to `1.6×2.0 m` vaulted stone culverts** held strictly to **`1.47–3.1%` self-cleansing grades** (`1.15–1.35 m/s`), linked by **4 baffled bedrock Drop-Manholes (`DM-01..04`, `21–46 m` stepped cascade shafts)** that kill vertical energy safely inside solid granite—fitted with iron security grates at every outfall and manhole. By contrast, a future **Riften** episode sits on flat, marshy Lake Honrich (`<0.5%` grade), forcing wide, slow, silted, navigable canal-sewers that inevitably became the criminal **Ratway**.
* **5 Gravity-Verified Vaulted Sewer Trunks:**
  * `SEW-N` (*Wind District Vaulted Collector*, `inv +111.5 → +82.0 m`, `2.4%` + `DM-01` `21 m` cascade shaft)
  * `SEW-C` (*Central Market & Shambles Flushing Cloaca*, `inv +75.2 → +18.0 m`, `2.8%` + `DM-02` 4-stage `46 m` bluff cascade shaft), fed directly by **`SEW-MKT-W`** (`inv +76.2 → +67.2 m`), **`SEW-MKT-E`** (`inv +77.6 → +67.2 m`), **`SEW-MKT-N`** (*North Guild Terrace & Water-Stair Lateral Vault*, `inv +81.5 → +75.2 m`), and **`SEW-D9-W`** (*D9 South Gate, Ox-Yard & Latrine Lateral Vault*, `inv +67.2 → +46.0 m`, making **`10` vaulted sewers total**, all verified strictly underground beneath Layer 3's graded benches!).
  * `SEW-W` (*West Gate-Ward & Smiths' Runoff Trunk*, `inv +66.5 → +18.0 m`, `2.5%` + `DM-03` `34 m` SW bluff drop-shaft + heavy Slag & Grit Trap), fed by **`SEW-D7-M`** (*D7 Gate-Street, Dyer & Sun-Terrace Lateral Vault*, `inv +73.5 → +58.0 m`, `2.4%`, bringing the system to **`11` vaulted sewers total**, all verified strictly underground beneath Layer 3's graded benches!).
  * `SEW-E` (*East Terrace & Inn Service Culvert*, `inv +92.5 → +17.5 m`, `3.1%` + `DM-04` `30 m` East escarpment drop-shaft), fed by **`SEW-MKT-EC`** (*East Curtain Quarter & `#7` Barracks Lateral Vault*, `inv +83.0 → +78.0 m`, `2.4%`)
  * `SEW-INT` (*Honningbrew-Protection Contour Interceptor Vault*, `625 m`, `inv +20.0 → +10.8 m`, `1.47%` continuous self-cleansing grade tunneling `2.5–10 m` beneath the SE windmill ridge shoulder at `MH-01`/`MH-03` to keep all urban effluent off the **Forked Whiterun Creek** and strictly **downstream of Honningbrew Meadery & the Y-Confluence** into the **Reed Bio-Filtration Lagoons** at `OUT-01`).
* **Twice-Daily Hydraulic Flushing (`FL-01`, `FL-02`):** Bronze flushing sluices at the Wind-to-Plains and West Gate-Ward heads release a `14 L/s` pressurized scour wave at **`05:30` and `21:00` daily** from surplus artesian cascade flow, preventing dry-weather sewage stagnation.
* **Street & Sewer Cutaway Standard:** Crowned cobblestone street (`2.5%` crossfall to side gutters → iron grate + silt trap) places the **pressurized bored-larch potable pipe (`-1.1 m`) strictly above** the **vaulted stone sewer (`-2.8 m`, `1.4×1.8 m` ovoid barrel with cunette invert)** inside compacted puddled clay, with **`≥15 m` clay separation** to stone-lined rear-yard cesspit vaults.

## 3. Municipal Waste Removal & 5-Stream Circular Economy (Mode 7 · `41.0 t/day`)

Whiterun recycles **`41.0 tons/day` (`~14,380 tons/year`)** of solid municipal waste across 5 distinct medieval streams—keeping human solids out of the storm/greywater sewers and feeding the hold's agricultural & craft economy:

| Stream | Daily / Annual Mass | Collection & Containment | Circular Recovery Loop |
| :--- | :---: | :--- | :--- |
| **W1 · Human Night-Soil** | `12.0 t/d` (`4,380 t/yr`) | `~450` stone-lined rear-yard cesspits + 3 ward public privies (`LAT-1..3`); emptied by **18 gong-farmer honey-carts** during `02:00–05:30 AM` curfew | 9–12 month aerobic curing in **`3.8 ha` NE Compost Windrows** (strictly downwind & downstream of Honningbrew) → fertilizes `~220 ha` of Pelagia / Battle-Born / Chillfurrow cropland |
| **W2 · Livestock & Draft Manure** | `18.5 t/d` (`6,750 t/yr`) | 1,800 horses/oxen/pack animals; swept into walled **Midden Transfer Pens** (`MID-1`, `MID-2`) | Back-hauled free by returning empty grain & hay wagons → enriches `~340 ha` of Whiterun Hold fields |
| **W3 · Winter Wood Ash & Soot** | `4.2 t/d` (`950 t/yr`) | Covered fire-safe **Dry Ash-Houses** (`ASH-1`, `ASH-2`)—strictly separated from wet mud | Leached into **potash lye** for soap-boilers, glassmakers, wool fullers, tanners + spread on icy steep cobbles for winter traction |
| **W4 · Slaughter Offal, Bones & Urine Vats** | `2.8 t/d` (`1,020 t/yr`) | Heavy slaughter banned inside walls → **Downstream SE Shambles, Tannery & Glue-Works** (`SHAM-1`); public alley fullers' urine vats | Aged ammonia degreases Nordic wool & fixes dyes; tallow → candles/soap; bones/horns → glue & comb-makers |
| **W5 · Forge Slag, Clinker & Rubble** | `3.5 t/d` (`1,280 t/yr`) | Smiths' slag bins & `SLAG-1` **SW Slag Road-Metalling Depot** | Crushed iron slag forms frost-resistant aggregate for muddy SW Stables freight roads & White River flood levees |

## Rebuild Locally

```powershell
python tools/build_layer2_hydrology.py
```

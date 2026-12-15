# Layer 1 · Bare Expanded Whiterun Land Base

**December 14, 2026** · [Interactive Layer 1 Base Atlas](../pipeline/urban/Whiterun-Layer1-Base.html) · [Geotechnical Spec](../state/layer1_base.json) · [Generator](../tools/build_layer1_base.py)

**Strict Layer 1 Standard:** Zero buildings, zero walls, zero roads, zero urban footnotes. Pure expanded geographic landform at strict **1:1:1 uniform proportionality** to vanilla Skyrim SE bare terrain (`5.54×` linear enlargement = `1.20 m` per survey unit on X, Y, and Z; `30.7×` area enlargement).

## Proportions & Real-World Scale Proof

* **Study Window:** `1,800 m × 1,704 m` (**306.7 ha**) seamless exterior topography (`terrain.npz`) + bare bedrock crag outcrops (`projections.npz` `rock` group only) + DEM-extracted natural waterways (`tools/whiterun_hydro_mask.py`): the **proportionate `50–68 m` wide White River** sweeping NNE, the **Forked Whiterun Creek** (uniting the twin southern bluff falls at `(500, -210)` and flowing east along the exact carved valley bed into the **Y-shaped White River confluence at `(1055, -265)`** north of Honningbrew), and the western ravine stream.
* **Hilltop Bluff Core:** Expands from **`1.5 ha`** (vanilla `1×` human-door scale, `152 m` Gate→Summit run, `+22.8 m` rise) to **`46.7 ha`** (`844 m` Gate→Summit run, **`+126.1 m`** rise), preserving the exact **`1 : 6.69`** rise-to-run silhouette with zero vertical distortion.
* **Historical / Topographic Benchmarks:** Edinburgh Castle Rock (`~120 m` relief), Salzburg Hohensalzburg (`~120 m`), Tallinn Toompea + Lower Town (`~42 ha` walled core), Orvieto bluff (`~195 m`).

## Interactive Base Modes Included

1. **Relief Topography (4 Seasons):** Swiss Imhof multi-directional hillshade, hypsometric elevation bands, `10 m` minor / `25 m` major contours, bare crag rock shading, winter lee snowdrifts, and spring thaw mud pockets.
2. **Geotechnical Slope & Buildability:** Exact 5-class gradient analysis across both the `46.7 ha` bluff core and `306.7 ha` valley window—showing that **48.5% of the bluff is >18° steep slope or sheer cliff** while **128.1 ha of 0–10° flat/gentle ground** wraps the lower valley.
3. **Geological & Substrate Composition:** Exposed fractured bedrock crag, cliff-base colluvium/talus scree, glacial till & firm loam shelves, fertile alluvial river silt/gravel, seasonal wet peat hollows, and the SW→NE deep bedrock fault strike.
4. **Pre-Urban Ecological Landcover:** Bare crag lichen, wind-scoured tundra grass, sheltered Nordic pine stands, fertile valley meadow, and riparian willow/birch corridor.
5. **Solar Aspect & 60°N Thermal Insolation:** Computed Nordic winter sun physics showing sunlit south/SW melt terraces versus permanently shadowed north/NW crag cold-traps.
6. **Wind Exposure (`WNW → ESE`) & Natural Drainage:** Topographic wind-scoured ridges versus sheltered SE lee pockets (snowdrift/smoke traps) plus steepest-descent pre-urban surface runoff channels.
7. **True 1:1 Orthogonal Cross-Sections (`A–A′` SW→NE & `B–B′` NW→SE):** Unexaggerated `1:1` profiles (with optional `2×` toggle) showing glacial till over fractured bedrock strata.

## Rebuild Locally

```powershell
python tools/build_layer1_base.py
```

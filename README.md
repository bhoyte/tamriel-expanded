# Tamriel Expanded

**City planning meets Tamriel.** *"Lore is the brick, science and engineering is the mortar."*

Reconstruct a recognizable Elder Scrolls city like a primetime historical/engineering documentary, then use topography, hydrology, logistics, and real medieval urbanism to explain how it could function at a believable population.

## Current Study · Whiterun (10,000 Residents)

**[Climb to Dragonsreach](pipeline/urban/Whiterun-Terrain.html)** · [Full overhead](pipeline/urban/whiterun-terrain/Whiterun.png) · [Blender](pipeline/urban/whiterun-terrain/Whiterun.blend) · [Engine and agent guide](wiki/terrain_city.md)

Look below the high street just inside the gate. The survey drops 33 m beneath the road. Follow the eight stops to the summit, compare the earlier register and pick any building for foundation sections and service walks. WR/3.0 tests 5,200 people behind the curtain and 4,800 below it. Every one of the [205 earlier sites](pipeline/urban/whiterun-terrain/205-sites.csv) has a recorded outcome.

### Previous register at 1.15 m per survey unit

[WR/2.0](pipeline/urban/Whiterun-City.html) remains the baseline for the terrain review. [Earlier method](wiki/whiterun_city.md)

### Earlier comparisons at 1.20 m per survey unit

The studies below preserve their original status labels and assumptions. Use the current register for placement.

**[Open the cumulative atlas](pipeline/urban/Whiterun-Expanded.html)** · [Full overhead](pipeline/urban/whiterun-atlas/Whiterun.png) · [Method and review findings](wiki/relief_atlas.md)

Use **Follow the grain** for the six-stop tour. Switch between eight stages at the same camera position, compare two plates, or inspect a roof. Keep the local `whiterun-atlas/` directory beside the HTML file. The individual dashboards below remain available for technical review.

| Layer | Status | Spec & Notes | Generator |
| :--- | :--- | :--- | :--- |
| **Layer 1 · Bare Expanded Land Base** | Locked | [layer1_base.json](state/layer1_base.json) · [layer1_base.md](wiki/layer1_base.md) | [build_layer1_base.py](tools/build_layer1_base.py) |
| **Layer 2 v2.1 · Water, Sewers, Waste & Script Studio** | Locked | [layer2_hydrology.json](state/layer2_hydrology.json) · [layer2_hydrology.md](wiki/layer2_hydrology.md) · [Script Assistant](wiki/layer2_script_assistant.md) | [build_layer2_hydrology.py](tools/build_layer2_hydrology.py) |
| **Layer 3 v4.1 · Graded Site, Anti–Ant-Man Barbican & UE5 Kit** | Locked | [layer3_fortifications.json](state/layer3_fortifications.json) · [layer3_fortifications.md](wiki/layer3_fortifications.md) · `pipeline/urban/ue5-layer3/` | [build_layer3_fortifications.py](tools/build_layer3_fortifications.py) |
| **Layer 4A · 26 District Anchors & 12 Living Wards** | Locked Reference | [layer4a_anchors.json](state/layer4a_anchors.json) · [layer4a_anchors.md](wiki/layer4a_anchors.md) | [build_layer4a_anchors.py](tools/build_layer4a_anchors.py) |
| **Layer 4 · Physical Assets & Urban Architecture** | Active · **ENTIRE PLAINS `D6–D9` 100% Complete** (`15` Placed · `143` Structs · `1,100 HH / 5,500 Res` · `0` Lint Issues) | [layer4_conveyance.json](state/layer4_conveyance.json) · [layer4_conveyance.md](wiki/layer4_conveyance.md) · [asset_library.json](state/asset_library.json) | [build_layer4_conveyance.py](tools/build_layer4_conveyance.py) · [check_layer_coherence.py](tools/check_layer_coherence.py) |
| **Plains Asset Dictionary & 3D Studio Library** | Active · **`33` Archetypes (`143` Bldgs + `36` Stalls · `5` Overrides · `7` Custom Trims)** | [asset_dictionary.json](state/asset_dictionary.json) · `pipeline/urban/Whiterun-Asset-Dictionary.html` · `ue5-plains-pla/` | [build_asset_dictionary.py](tools/build_asset_dictionary.py) · [render_asset_dictionary_blender.py](tools/render_asset_dictionary_blender.py) · [build_asset_dictionary_html.py](tools/build_asset_dictionary_html.py) |
| **Shared DEM Waterway Extractor** | Locked | Exact forked Whiterun Creek + Y-confluence + `50–68 m` White River | [whiterun_hydro_mask.py](tools/whiterun_hydro_mask.py) |
| **Cumulative plates 1–8** | Illustrated review | [Landmarks, services, housing and hinterland](wiki/relief_atlas.md) · Occupancy and year-round supply remain open | [build_whiterun_atlas.py](tools/build_whiterun_atlas.py) |

## Viewing the Dashboards

Interactive HTML dashboards and rendered PNG review plates live locally under `pipeline/urban/` (Git-ignored so local working media stays out of Git).

* **Local interactive atlases:**
  * `pipeline/urban/Whiterun-Layer1-Base.html`
  * `pipeline/urban/Whiterun-Layer2-Hydrology.html`
  * `pipeline/urban/Whiterun-Layer3-Fortifications.html`
  * `pipeline/urban/Whiterun-Layer4A-District-Anchors.html`
  * `pipeline/urban/Whiterun-Layer4-Conveyance.html`
* **Private on-the-go Drive mirror (owner-only):** https://drive.google.com/drive/folders/1t6K7LgbxDKC3E5fUCzgX4qQTG9CgfhM5 (contains all 46 high-res PNG review plates for mobile swiping + all 5 self-contained offline HTML dashboards + Script Cue Sheet).

### Rebuild Locally

Requires Python 3.11+ (`numpy`, `scipy`, `opencv-python`, `pillow`) and the local survey cache under `pipeline/survey/city/`:

```powershell
python tools/build_layer1_base.py
python tools/build_layer2_hydrology.py
python tools/build_layer3_fortifications.py
python tools/build_layer4a_anchors.py
python tools/build_layer4_conveyance.py
python tools/build_whiterun_atlas.py
python tools/check_whiterun_atlas.py
```

## Project Navigation & Guardrails

* Start with [wiki/index.md](wiki/index.md) and the JSON state files under `state/`.
* Do not commit game files (`.esm`, `.bsa`, `.nif`, `.dds`), local working media (`pipeline/`), or API credentials (`.local-keys/`).
* `gate-study/` is a preserved earlier pipeline test and is retired as a design brief.

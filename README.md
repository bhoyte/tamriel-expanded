# Tamriel Expanded

**City planning meets Tamriel.** *"Lore is the brick, science and engineering is the mortar."*

Reconstruct a recognizable Elder Scrolls city like a primetime historical/engineering documentary, then use topography, hydrology, logistics, and real medieval urbanism to explain how it could function at a believable population.

## Current Study · Whiterun (10,000 Residents)

We are building Whiterun **one engineered 2D layer at a time** at strict `1:1:1` uniform proportionality (`5.54×` linear / `30.7×` area = **`46.9 ha` bluff core** inside a **`306.7 ha` valley window**, `1.20 m` per survey unit) before any further 3D/UE5 production.

| Layer | Status | Spec & Notes | Generator |
| :--- | :--- | :--- | :--- |
| **Layer 1 · Bare Expanded Land Base** | Locked | [layer1_base.json](state/layer1_base.json) · [layer1_base.md](wiki/layer1_base.md) | [build_layer1_base.py](tools/build_layer1_base.py) |
| **Layer 2 v2.1 · Water, Sewers, Waste & Script Studio** | Locked | [layer2_hydrology.json](state/layer2_hydrology.json) · [layer2_hydrology.md](wiki/layer2_hydrology.md) · [Script Assistant](wiki/layer2_script_assistant.md) | [build_layer2_hydrology.py](tools/build_layer2_hydrology.py) |
| **Layer 3 v4.1 · Graded Site, Anti–Ant-Man Barbican & UE5 Kit** | Locked | [layer3_fortifications.json](state/layer3_fortifications.json) · [layer3_fortifications.md](wiki/layer3_fortifications.md) · `pipeline/urban/ue5-layer3/` | [build_layer3_fortifications.py](tools/build_layer3_fortifications.py) |
| **Layer 4A · 26 District Anchors & 12 Living Wards** | Locked Reference | [layer4a_anchors.json](state/layer4a_anchors.json) · [layer4a_anchors.md](wiki/layer4a_anchors.md) | [build_layer4a_anchors.py](tools/build_layer4a_anchors.py) |
| **Layer 4 v5.0 · Planned Stone Roads, Conveyance & UE5 Splines** | Ready for Review | [layer4_conveyance.json](state/layer4_conveyance.json) · [layer4_conveyance.md](wiki/layer4_conveyance.md) · `pipeline/urban/ue5-layer4/` | [build_layer4_conveyance.py](tools/build_layer4_conveyance.py) |
| **Shared DEM Waterway Extractor** | Locked | Exact forked Whiterun Creek + Y-confluence + `50–68 m` White River | [whiterun_hydro_mask.py](tools/whiterun_hydro_mask.py) |
| **Layers 5–8** | Queued | Urban Metabolism & Supply → Burgage Housing (10k math + All 26 Landmarks) → Amenities & Seasons → Hinterland | — |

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
python tools/build_layer4_conveyance.py
```

## Project Navigation & Guardrails

* Start with [wiki/index.md](wiki/index.md) and the JSON state files under `state/`.
* Do not commit game files (`.esm`, `.bsa`, `.nif`, `.dds`), local working media (`pipeline/`), or API credentials (`.local-keys/`).
* `gate-study/` is a preserved earlier pipeline test and is retired as a design brief.

# Tamriel Expanded · Whiterun Layered Masterplan & 9-Pack Asset Dictionary Handoff

**Updated:** 2026-12-19  
**Branch / Repo:** `main` (`https://github.com/bhoyte/tamriel-expanded`)  
**Scope:** Standalone handoff for the **Whiterun L1 → L2 → L3 → 4A → L4 + Plains Asset Dictionary v1.2** workstream. *(Do **not** edit the parallel study's `HANDOFF.md` or its uncommitted files — see [Git Guardrails](#5-critical-git-guardrail-parallel-study-files) below.)*

**Current revision · M1.1** — [Open the engineering map](pipeline/urban/Whiterun-Engineering.html) · [Method and limits](wiki/engineering.md) · [Results](state/engineering_status.json)

Start with the South freight trip, then compare West at B3. The proposed deck is 48.9 m above the ravine floor at the crossing. Resolve the span and test the southern cart turn by the granary before accepting either route for production. Keep the Unreal R04 exterior blockout for comparison. Its ground, buildings and cameras have not been restaged.

Run `python tools/build_engineering.py` to publish after an intentional design change. Run `python tools/check_layer_coherence.py` and `python tools/test_engineering.py` to verify. Treat the older layer viewers as source records. Use M1.1 for combined geometry and the associated measurements.

**The Whiterun Unreal project was deleted on 2026-12-25 at the user's request, to free 15 GB.** Links to `pipeline/unreal/Whiterun/` no longer work, and scripts that open it will fail. The plans, data and review images remain.

---

## 1. Project Thesis & Non-Negotiable Rules

Read `AGENTS.md` first. Core user-locked creative decisions:

- **Show Format:** Primetime historical/engineering documentary — *"History Channel medieval show meets How-They-Built-It / How-They-Lived"* (16:9 long-form + 9:16 Shorts).
- **Creative Thesis:** *"Lore is the brick, science and engineering is the mortar."* Never compromise lore away — use real medieval hydrology, civil engineering, and logistics to bring the lore to life.
- **2.5-Second Recognizability:** Every iconic skyline and hero shot must read as **Whiterun** in under 2.5 seconds (gold shingles + dragon prows + tundra granite + Water-Stair axis + Dragonsreach crown).
- **Honest Medieval Scale (No Magnate Bloat):** Named Skyrim NPC shops/homes (Belethor, Arcadia, Ysolda, Breezehome, Pelagia, Olava) stay scaled to their actual social class and business footprint — treat them as ordinary working businesses inside Whiterun's history, not palaces.
- **Living Nordic Aesthetics & Civic Joy:** Not everything is purely functional. Pair logistics with golden birch/rowan pocket-gardens, carved First-Era waystones, oak banner-arches, minstrels' stoops, dyed-cloth tenter-frames, warm porch lanterns, painted wrought-iron trade signs, and sunset belvederes.
- **Strict Constraints:**
  - Leave **characters, citizens, and crowds out** (architecture, landscape, logistics, data, and environmental changes carry the story).
  - **No paid generation** is authorized.
  - Preserve `gate-study/` untouched (retired pipeline test).
  - **Never commit or upload** game files, proprietary Fab binaries (`.uasset`, `.uexp`, `.fbx`), `pipeline/` working media, or `.local-keys/` credentials.
  - Surface reasoning effort **only** when the user asks.

---

## 2. Coordinate & Geometry Invariants

All layers share **one locked coordinate system**:

- **Uniform Proportionality:** `1:1:1` scaling from vanilla Skyrim = **`5.543×` linear / `30.72×` area** = **`1.20 m/su`** (`1 su = 1.20 m`).
- **Unified Vertical Datum:** **`DATUM_SU = 0.0`** across **L1 → L2 → L3 → 4A → L4**.
- **UE5 Centimeter Conversion:**
  `UE5_cm = [X_su * 120, Y_su * 120, Z_m * 100]`
- **Full-Stack Linter:** Always run after any L1/L2/L3/4A/L4 edit:
  ```powershell
  python tools\check_layer_coherence.py
  ```
  Require both zero legacy issues and a verified M1.1 rebuild. A nonzero exit code blocks publication.

---

## 3. Source snapshot before M1.1 (2026-12-19)

### A. Plains District (`D6 + D7 + D8 + D9`) · placement register
- **Placed Layer-4 Assets:** `15` placed assets, **`143` zero-overlap buildings + `36` daily market stalls** (+ 12 Loredas overflow).
- **Population allocation:** **`1,100` households / `5,500` residents**. Capacity is unverified. Of these, 110 people have yet to be assigned to a doorway.
- **Landmarks Synced (`0.0 m` L4A parity):** All **`13` Plains landmarks `#1–#13`** placed cleanly (`#1` G1 Main Gate, `#2` West Barracks, `#3` Drunken Huntsman, `#4` Pelagia, `#5` Great Conduit-Well, `#6` Bannered Mare, `#7` East Barracks, `#8` Arcadia's Cauldron, `#9` Ysolda's, `#10` Belethor's, `#11` Olava's, `#12` Breezehome, `#13` Warmaiden's).
- **Water, Sewers & Earthworks:**
  - `23` standpipes (legacy endpoint estimates, `93.1 m` maximum radial distance).
  - `11` sewer alignments and `9` historical nodes. Use the revised invert and shaft schedule for sections.
  - Layer 3 DEM: `Cut = 3,363,573 m³ | Fill = 575,572 m³ | Gentle in walls: 18.8 → 31.5 ha (+67.6%)`.
- **Wards Breakdown:**
  - `D8` Grand Market (`300` HH / `1,500` res, `ue5-d8-vertical-slice/`) — commit `9a3fb2b`
  - `D9` South Freight Gate & `#9` Ysolda (`180` HH / `900` res) — commit `5ce20de`
  - `D8–D9` Civic Life & 5 Inter-District Seams (Asset `#11`, geothermal lavoir, flume bridges, `MID-G2`, `05:30 AM` honey-cart → `06:00 AM` Arkay funeral wash-down) — commit `f33d029`
  - `D7` Artisan & Sun-Terrace Quarter (`44` blocks, `22.2%` coverage, `13.3 m²/res`, `430` HH / `2,150` res, `#12/#4/#11`, pocket-gardens, tenter-frames, waystone, sunset belvedere) — commits `825d89d` → `2ee969b`
  - `D6` West Gate Garrison & Smiths' Row (`31` blocks, `190` HH / `950` res, `#1/#2/#3/#13`, twin `0.7 kW` overshot waterwheel mills `HYD-FORGE-1/2`, 360° Plains Curtain Pomerium lock) — commit `530c1df`

### B. Whiterun Plains Asset Dictionary `v1.2` (All 9 On-Disk Fab Packs Verified!)
- **Generator:** `tools/build_asset_dictionary.py`
  - Output JSON: `state/asset_dictionary.json` (`v1.2`)
  - Output UE5 CSV: `pipeline/urban/ue5-plains-pla/Whiterun_Plains_PLA_Instances.csv` (**`143` rows**)
  - **Archetypes:** **`33` reusable Packed Level Actors** (`13` Tier-3 Hero `HERO_01..13`, `14` Tier-2 Civic/Trade `CIV_01..14`, `6` Tier-1 Background Housing `RES_01..06` including `RES_06` pre-staged for Wind District `D4`).
  - **Disk Verification:** Strict `.uasset` existence validator checks **every** `/Game/<Pack>/...` reference directly against `pipeline/unreal/Whiterun/Content/`.
    - **`278` verified `/Game/<Pack>/...` `.uasset` references across `9` installed Fab packs (`0` missing!)**
    - **`~98%` Fab coverage** — only `7` small custom Nordic trims (`TRIM_WR_*`) remain to sculpt in Blender.
- **3D Whole-Building Previews:** `tools/render_asset_dictionary_blender.py` → `33` Blender 5.3.1 `BLENDER_EEVEE` studio cards (`800×520`, cobblestone turntable plinth, `1.8 m` cyan human scale silhouette) in `pipeline/urban/asset-dictionary-cards/`.
- **Interactive Offline Browser:** `tools/build_asset_dictionary_html.py` → `pipeline/urban/Whiterun-Asset-Dictionary.html` (`18.03 MB`, embedded base64 renders, multi-pack color badges, Tier/Mod filters, search, BOM drawer, `localStorage` approval gate, CSV export, `node --check` clean) + 3 plates in `pipeline/urban/Asset-Dictionary-Plate-0*.png`.
- **5 Unifying Material Overrides (`MI_WR_*`):** `MI_WR_TundraGranite`, `MI_WR_SilverOak`, `MI_WR_NordicCedarRoof` (quiet Tier-1 roofs `#4d4b48`), `MI_WR_GoldShingle_Hero` (straw-gold `#b8963e` strictly for Tier-2/3 landmarks), `MI_WR_Cloth_Palette` (4 muted heraldic colors).
- **7 Small Custom Nordic Trims (`TRIM_WR_*`):**
  1. `TRIM_WR_DragonProwFinial` (`1.6 × 0.4 × 1.8 m`)
  2. `TRIM_WR_4DormerCap` (`10.0 × 2.8 × 2.6 m`)
  3. `TRIM_WR_ConduitWellCurb` (`8.4 Ø × 2.8 m`)
  4. `TRIM_WR_WaterStairFlume` (`12.8 × 4.0 × 1.4 m`)
  5. `TRIM_WR_OvershotWheel` (`4.5 Ø × 1.2 m`)
  6. `TRIM_WR_LavoirBasin` (`7.5 × 3.2 × 1.1 m`)
  7. `TRIM_WR_SignBracket_Kit` (`1.4 × 0.2 × 1.2 m`)

### C. All 9 Verified On-Disk Fab Packs (`pipeline/unreal/Whiterun/Content/`)

| UE5 Content Folder | Fab Pack Name | Total `.uasset` | Non-Tex | Role in Whiterun |
| --- | --- | ---: | ---: | --- |
| `/Game/Medieval_Town_kit/` | Medieval Fantasy City Kit | 277 | 173 | Primary architecture, houses, walls, roofs, market stalls & props |
| `/Game/Legendary_Forge/` | Modular Legendary Forge | 332 | 203 | Warmaiden's & ward smithies, anvils, bellows, braziers, fire/sparks/smoke VFX & Skyforge |
| `/Game/Old_Windmill/` | Old Windmills Modular | 214 | 126 | D6 waterwheel mill mechanics, millstones, SE Windmill Ridge (`BP_windmill` / `BPP_L_PLA_Mill`) |
| `/Game/Abandonned_Temple/` | Abandoned Temple | 252 | 151 | *(Note double-`n`!)* Mara Chapel, shrines, carved pillars/benches, Kynareth & Hall of the Dead |
| `/Game/Modular_Sewer_Kit/` | Sewers Modular Kit | 161 | 102 | 11 vaulted subterranean sewers, canal arches, pipes, water splines & winter steam |
| `/Game/Cave_Camp/` | Medieval Fantasy Cave Camp | 242 | 147 | Cordwood stacks, timber planks, tavern tables/bottles/plates, Loredas tents & waterfall VFX |
| `/Game/Frostscape/` | Frostscape | 186 | 111 | Dynamic 4-season `MPC_Season` / `MF_Snow`, tundra cliffs, Giant-Breaker boulders & Nordic conifers |
| `/Game/Forest_village/` | Fantasy Forest Village Kit | 254 | 160 | Warm porch lanterns, timber canal bridges (`BP_bridge`), paddock fences, ropes & pocket-garden trees |
| `/Game/Fantasy_ruins/` | Fantasy Ruins | 133 | 69 | 2E ruined outer barbican stubs, weathered ashlar foundations, waystones & cliff rocks |

*(Note: `pipeline/unreal/Whiterun/Content/__ExternalActors__/` and `EP01/` are UE5 editor actors / legacy EP01 files — do not treat as Fab packs.)*

---

## 4. Local Toolchain & Windows Gotchas

- **Blender 5.3.1:** `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`
  - **Gotcha:** Render engine ID is **`'BLENDER_EEVEE'`** (`'BLENDER_EEVEE_NEXT'` was removed in 5.3!).
- **Unreal Engine 5.9.0:** `C:\Users\bento\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe`
  - **Active Project:** `pipeline/unreal/Whiterun/Whiterun.uproject` (`EngineAssociation: "5.9"`).
  - Already enabled plugins: `PythonScriptPlugin`, `EditorScriptingUtilities`, `PCG`, `MovieRenderPipeline`, `ModelContextProtocol`, `AllToolsets`.
  - **Skip** `gate-study/Unreal/GateStudy.uproject` (archived pipeline test).
- **Windows PowerShell 5.1:** Use `;` and check `$LASTEXITCODE` (never `&&` or `||`).
- **Headless Edge Screenshots:** Do **not** invoke `& msedge.exe` directly from PowerShell (GUI-subsystem binary returns immediately and mangles quotes). Always call `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe` via Python `subprocess.run(...)` with a fresh `tempfile.TemporaryDirectory()` for `--user-data-dir=...`.
- **HTML JS Validation:** Extract inline `<script>` to a temp `.js` file and run `node --check`. Inside Python triple-quoted HTML strings, always double-escape JS newlines (`\\n`).
- **Google Drive Mirror:** Folder ID `1t6K7LgbxDKC3E5fUCzgX4qQTG9CgfhM5`. Use `gdrive mutate update <id> <path>` / `gdrive mutate upload <path> --parent 1t6K7LgbxDKC3E5fUCzgX4qQTG9CgfhM5`. Avoid >6 calls/min bursts (`RATE_LIMIT_EXCEEDED`).

---

## 5. Critical Git Guardrail (Parallel Study Files)

There are **unrelated uncommitted parallel-study files** in the working tree (`HANDOFF.md`, `state/city_manifest.json`, `state/shot_list.json`, `state/urban_plan.json`, `wiki/index.md`, `tools/build_whiterun_atlas.py`, `tools/check_whiterun_atlas.py`, `tools/city/`, `tools/whiterun_atlas.html.in`, `tools/whiterun_relief.py`, `wiki/relief_atlas.md`, `wiki/terrain_city.md`, `wiki/whiterun_city.md`).

- **NEVER run `git add -A` or `git add .`!**
- Always stage **explicit file paths only**, and run `git diff --cached --name-only` before every commit.
- Never commit `pipeline/`, `.uasset`, `.uexp`, `.fbx`, or `.local-keys/`.

---

## 6. Plains review · December 19, 2026

Open the [studio gallery and terrain exceptions](pipeline/urban/ue5-plains-pla/Plains.html) and the [Unreal review guide](wiki/plains_review.md). The first two milestones below have reached a verified exterior blockout. The 33 packed kits, four cloth variations and 179 placements reopen in the separate Plains map. The earlier gate episode stays paused.

R04 flagged 39 sites by corners. The full M1.1 surface survey adds D6-RES-S4. Review the 40 proposed treatments, especially **D6-RES-S5**, before accepting the geometry. Check the stall bases and WS-01 flume in the next scene revision. Gate and Market recognizability, finishes and occupancy remain open.

### Original milestone list

1. **Generate the 7 Custom Nordic Trims (`TRIM_WR_*`) in Blender 5.3:**
   Sculpt high-poly Nanite-ready `.fbx` meshes (`TRIM_WR_DragonProwFinial`, `TRIM_WR_4DormerCap`, `TRIM_WR_ConduitWellCurb`, `TRIM_WR_WaterStairFlume`, `TRIM_WR_OvershotWheel`, `TRIM_WR_LavoirBasin`, `TRIM_WR_SignBracket_Kit`) into `pipeline/urban/ue5-plains-pla/trims/` (keep local in `pipeline/`, git-ignored).
2. **Write the 1-Click UE5 5.9 Python Editor Importer & PLA Spawner (`tools/ue5_spawn_plains_pla.py`):**
   Read `state/asset_dictionary.json` + `pipeline/urban/ue5-plains-pla/Whiterun_Plains_PLA_Instances.csv` inside `Whiterun.uproject` to:
   - Create the 5 shared `MI_WR_*` Material Instance Overrides,
   - Assemble all `33` reusable Packed Level Actors from the `9` verified `/Game/<Pack>/...` packs,
   - Import the 7 `TRIM_WR_*` `.fbx` meshes as Nanite static meshes,
   - Spawn all `143` Plains buildings + `36` market stalls onto Layer 3's graded heightmap (`Whiterun_L3_Graded_Heightmap_16bit.png`) with `Frostscape` `MPC_Season` hooked up for instant 4-season toggles.
3. **Continue Layer 4 Urban Placement Beyond Plains:**
   - **Wind District:** `D3` (Jorrvaskr `#18` & Skyforge `#19`), `D4` (Noble Terraces `#20–#24`, reuse `RES_06_PatricianManor_Ready`), `D5` (Gildergreen `#14`, Kynareth `#15`, Talos `#17`, Hall of the Dead `#25` using `Abandonned_Temple`).
   - **Cloud District:** `D1–D2` (Dragonsreach `#26`).
   - **Extramural:** `D10–D12` (Stables, Pelagia/Battle-Born/Chillfurrow farms, Honningbrew Meadery, SE Windmill Ridge using `Old_Windmill/Blueprint/BP_windmill` & `BPP_L_PLA_Mill`).
   - Re-run `python tools\check_layer_coherence.py` after every ward and require **`0` issues**.

---

## 7. Review Verdict & R05 Photoreal Roadmap (2026-12-19)

- **Kept:**
  - `M1.1` civil-engineering solvers (`SEW-W` daylight reroute into `SEW-C`, `BR-1 → G2` passing bay at `931.3 m / 6.8%`, `14 → 0` street-building conflicts, `40` stepped foundation/undercroft schedules, honest `B3` `48.9 m` ravine flag).
  - `state/districts.json` decoupling (eliminates circular `L3 ↔ 4A` dependency; `L2`/`L4A` now fail loudly if L3 heightmap is missing).
  - UE 5.9 headless PLA & season automation pipeline (`R04` baseline preserved: `33` native PLAs, `4` persistent stall cloth variants, `179` placements, `Frostscape` `MPC_Season` presets).
  - Base geometry of 4 trims: `TRIM_WR_OvershotWheel`, `TRIM_WR_ConduitWellCurb`, `TRIM_WR_WaterStairFlume`, and `TRIM_WR_LavoirBasin`.
- **Must Replace in `R05` (Photorealism Pass):**
  1. Replace flat-color `M_WR_Season` material overrides in `tools/ue5_spawn_plains_pla.py` with real PBR Material Instances inheriting from `Medieval_Town_kit/Materials/Master/M_Master_kit_detail` + `Frostscape` `MF_Snow` so 4K stone/wood/shingle detail survives.
  2. Eliminate non-uniform X/Y/Z box stretching and `/Engine/BasicShapes/Cube` in `tools/plains_kit.py` (tile modular bays at uniform `1.0` scale; replace cubes with `SM_market_table` & `Old_Windmill` beams).
  3. Treat `TRIM_WR_DragonProwFinial`, `TRIM_WR_4DormerCap`, and `TRIM_WR_SignBracket_Kit` as greybox placeholders only until replaced with sculpted/textured photoreal assets.
  4. Feed `M1.1`'s `UE5_Engineering_cm.json` stepped foundations + leveled market stall pad + true UE5 Landscape into `R05`, and capture real lit viewport frames (not `-NullRHI` only).
- **Cleaned:** Removed local scratch/superseded artifacts (`diagnostics/`, `plains-audit/`, `R03.json`, `Plains_Trims.blend1`, `Content/WR_Plains/R03/`, `Content/__ExternalActors__/WR_Plains/R03/`, and `Content/__ExternalActors__/WR_Plains_Dev/`).

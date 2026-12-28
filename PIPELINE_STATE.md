# Tamriel Expanded · PIPELINE_STATE (Riverwood Reboot)

**Updated:** 2026-12-22
**Branch / Repo:** `main` (`https://github.com/bhoyte/tamriel-expanded`)  
**Lead agent:** see [.agents/board/baton.md](.agents/board/baton.md). Only the lead edits project files.  
**Previous R&D Archive:** Whiterun (`c261132`) — preserved intact, do **not** resume unless directed.

---

## 1. Active Pivot: Riverwood Reboot (Episode 1)

- **Design population: 44 people in 12 occupied homes, six known and six new.** The user decided this on 23 December 2026 ([reasons](cities/riverwood/atlas/research.md)). Twelve homes is the firm part, and household sizes can vary. Keep the 14 named town members. The 34 and 74 trials in [access and occupation](cities/riverwood/options.md) are now comparisons, and so is 54. The village loses money at every size ([budget](cities/riverwood/budget.md)). `target_population` stays at 74 as the full roster that every budget cuts its cases from. Use 2.75× uniform XYZ terrain at 83.81 game units per baseline metre, keeping human-scale doors and bridge width. See [research and calibration](cities/riverwood/calibration.md) and the [local trial](pipeline/cities/riverwood/calibration.png). The previous 480-person scenario is superseded.
- **Goal:** Prove the reusable, multi-game **Jarvis MCP pipeline** end-to-end (Skyrim.esm → Perplexity claims ledger → Gaea 3 CLI → UE 5.9 Landscape + live MCP → DaVinci Resolve Free `.fcpxml`) on a tight **60–90 s Episode 1 segment (`7` shots)** before scaling back up.
- **Runbook Skill:** `.agents/skills/city-doc-pipeline/SKILL.md` (read before making changes!).

---

## 2. Live Status Snapshot (2026-12-22)

### Design first: the Riverwood atlas · started 22 December 2026

- The user paused building in Unreal. Riverwood is now designed sheet by sheet, as Whiterun was, before anything new is built. [Guide](cities/riverwood/atlas/README.md) · [Sheets](cities/riverwood/atlas/sheets.yaml) · [Building language](cities/riverwood/atlas/language.md) · [Whiterun lessons](cities/riverwood/atlas/lessons.md)
- Claude is civil engineer and keeps the data. Gemini is draftsman. Codex has redone the village budgets. The user approves each sheet.
- **Sheet S1, land and water, was approved by the user on 22 December 2026.** **S2, people and work, was approved on 23 December.** **S3, movement, was approved on 25 December.** With it, visitors' horses are led to the river while the game's trough keeps working for the village's own two (settled later that day) and the south road stayed a pack trail until 27 December, when it became a cart road to Helgen, which the user chose to keep. **S4, plots and buildings, was approved on 25 December** with layout B (the known buildings stay where the game puts them) and wood shingles on the six new homes. S5, boundaries and gates, was revised and rechecked on 27 December. The user chose plain timber frames for the three gates that day and left the remaining detail to Claude, who settled it as drawn. S1 to S5 are done. **Later that day the user paused the [Unreal build plan](cities/riverwood/build_plan.md) to finish two more sheets first:** S6, shaping the ground, and S7, buildings, parts and street. **Both were drawn and checked on 27 December. The user then ruled out all 3D work, in Unreal or Blender, until every 2D layer is 100% done. The layers and the finish line are in [layers.md](cities/riverwood/layers.md).** The user also asked not to be brought small design questions: decide them with the brick-and-mortar rule and report the choice. Its data comes from `python -m engine.bounds riverwood`. `python -m engine.infill riverwood` retests it with the buildings standing. Tested sites for it come from `python -m engine.plots riverwood`. The movement data comes from `python -m engine.movement riverwood`. Our best answers to S2's open questions come from `python -m engine.unknowns riverwood`. The user is happy to say on screen what we are not sure about (2026-12-23).
- **We may change the game's design where it is a real fire, health or safety risk (user, 2026-12-23).** Source the reason and discuss it on screen as a talking point. First case: Alvor's thatch becomes shingles, because his hearth burns right under it (RW-REC-041). The homes, monthly work and stores come from `python -m engine.people riverwood`.
- **Soldiers' lumber orders stay out of the budget (user, 2026-12-23).** The game says they now buy all of it (RW-LORE-006). The narration may mention that as a recent change, without an income figure and without saying the war keeps Riverwood afloat. Lumber sold before the war is not counted either, so the yearly loss may be too high. See [the price review](reviews/riverwood_lumber_price.md).
- **Agreed story, 22 December 2026:** Riverwood barely gets by. It has enough wood but depends on travellers and outside work, and one poor harvest could break it. Do not invent a patron or surplus.
- Run `python -m engine.atlas riverwood` for the land data, `python -m engine.vernacular riverwood` for building sizes and `python -m engine.atlas riverwood --check` for the drafts.
- **The roads, bridge, drain and gates in Unreal are a rough study.** The gates have no agreed purpose yet.
- At 2.75 times, neighbours that stood 4 to 7 m apart stand 35 to 52 m apart. How the village closes that gap is the first big design question.

### A. Reusable Engine & Riverwood Spec — base survey verified, Layer 1 proposed
- `engine/schema.py` — `city.yaml` validator, `claims.jsonl` Tier 1–4 citation audit, 3-part Layer Gate (`data_ok` + `check_ok` + lit UE `look_frame` before `approved_by_user`).
- `engine/layers/checks.py` checks population arithmetic, human scale, available placement inputs and infrastructure assumptions. L2 requires the gross water budget including visitors, horses, workshop and losses, seasonal supply, referenced hydraulic reviews and a separate fuel balance. These remain open.
- `engine/adapters/skyrim.py` decoded 100 compressed LAND tiles with 180 matching edges and 6,435 placed references, including 304 persistent references. All bases resolved. See the [local terrain survey](pipeline/cities/riverwood/terrain_review.png) and [measurements](pipeline/cities/riverwood/base/metadata.json).
- `engine/research/perplexity.py` — citation-backed Perplexity researcher → `cities/<slug>/claims.jsonl` (uses `PERPLEXITY_API_KEY` via `gate-study/local_keys.py`, never prints/commits keys) + offline `--validate`.
- `engine/validate_city.py` — single CLI gate check (`python engine/validate_city.py riverwood` → **`OK: 0 errors`**).
- `cities/riverwood/city.yaml` — single human-edited source of truth (all 5 Layer Gates honestly `proposed`).
- `cities/riverwood/shots.yaml` — 7 hero shots totaling 78 seconds at 24 fps (`RW_S01..RW_S07`, 16:9 + 9:16).
- `cities/riverwood/claims.jsonl` contains 24 game-data entries, 10 lore and dialogue entries, 108 historical or engineering comparisons and 62 reconstruction scenarios. RW-REC-001, 022 and 026 are superseded. Hold RW-HIST-007 and 010 from narration pending a durable museum source.

### Visible water (part of Layer 2) · look approved by the user on 22 December 2026, layer still proposed

- [Water notes](cities/riverwood/water.md) · [Falls](pipeline/cities/riverwood/water/L2_falls.png) · [Village reach](pipeline/cities/riverwood/water/L2_village.png). Pools match the game's levels, with three falls, a side stream and the upstream lake. Run `python -m engine.water riverwood`, then `python -m engine.unreal_water riverwood`.
- **Gray box (27 December):** the user wants the whole settlement in plain gray before any finished house. `python -m engine.graybox riverwood` writes `pipeline/cities/riverwood/graybox/index.html` (local only, because it holds the game's ground). Plain names are in `cities/riverwood/atlas/graybox.yaml`. Waiting for the user's look.
- **Why Riverwood exists, and the safeguards (27 December):** `cities/riverwood/atlas/founding.yaml` and `growth.yaml`. Run `python -m engine.founding riverwood` and `python -m engine.growth riverwood`. The village grows from the game's 14 people to 44 in about 11 years, selling about 1,100 to 1,580 boards a year to pay for grain, with only three guests a night at the Inn. Since 28 December every enlarged feature also needs a real, measured place like it (`enlarged:` in `founding.yaml`). No tree, saw shift, working day or penny is used twice.
- [Why the river is so big](cities/riverwood/river.md). Run `python -m engine.hinterland riverwood`. A 53 m river needs about 1,050 km² of land (changed 27 December). Journeys in the game's own books allow it. Use that scale only for the catchment, lake and river flow. The [village budgets](cities/riverwood/budget.md) use it too. Springs and plots stay on the map's own 1.7 km².
- The Layer 2 gate also needs seasonal supply, flood, mill drive, water quality and crossing evidence. Approving the look does not close it.

### Cart roads (part of Layer 3) · proposed, built in Unreal

- [Road notes](cities/riverwood/roads.md) · [South bend](pipeline/cities/riverwood/roads/L3_south.png) · [Bridge approach](pipeline/cities/riverwood/roads/L3_bridge.png). Designed at 7.5% or less, under 3.5 m of cut or fill. The southern road rounds a hump instead of climbing it. The game's Helgen descent reaches 46% on our ground, so since 27 December a cart road winds round it at 12% (`python -m engine.helgen riverwood`).
- The user agreed on 22 December 2026 that approved work may change when it fits the principles. Report each change and show a new frame.
- [Bridge, drain and gates](cities/riverwood/crossing.md) · [Bridge](pipeline/cities/riverwood/crossing/L3_span.png) · [South gate](pipeline/cities/riverwood/palisade/L3_southgate.png). The game's bridge is stone with three arches. Its three gates close gaps between river and cliff, with no ring wall. Run `python -m engine.unreal_bridge riverwood` and `python -m engine.unreal_palisade riverwood`.
- Still needed for Layer 3: road surface detail, bridge foundations and flood evidence.

### Base terrain (Layer 1) · approved by the user on 22 December 2026

- [Terrain notes](cities/riverwood/terrain.md) · [Lit frame](pipeline/cities/riverwood/landscape/L1_look.png). Real UE landscape in `/Game/Riverwood/Maps/L_Riverwood`, with a surveyed backdrop and sky. Landmarks stay within 0.24 m of the survey, apart from two raised for the new roads. `Main` is unchanged.
- Gaea's command-line builder needs Professional Edition, so erosion runs in `engine/terrain.py`. Added relief is visual detail, not survey.
- Real cliff shapes blocked 605 m of the first pack trail. It now follows a new 1,581 m line with no rock over 0.5 m high. Run `python -m engine.cliffs riverwood` to repeat the search.

### First occupation field study · proposed

- [Study](cities/riverwood/fieldwork.md) · [Local map](pipeline/cities/riverwood/fieldwork.png) · [Results](pipeline/cities/riverwood/fieldwork.json). Run `python -m engine.fieldwork riverwood` (about 45 seconds). Begun by Codex, finished by Claude. Four relocated homes fit for 34 residents. With 20 visitors the icy water trial fails at 0.2 L/s per tap and passes at 0.3 L/s.
- The pack trail passes the 50 mm/h rain trial with 75 outlets, 60 stone-lined sections, four stone fords and two drains inside the river setback. Lead animals in groups of four. The trail, street and bridge approaches clear the real rock shapes. The yard and three home plots have loose rocks to remove.
- After animal hire at 3.1d plus feed, the busy inn at 4d per horse clears 416d in the worst year. Paying for idle days leaves −827d, and a 2d fee leaves −2,274d. 40 kg of loose hay may exceed the pack volume. No supply, carrier or placement approved.

### Access and staged occupation · proposed

- [Comparison](cities/riverwood/options.md) · [Local map](pipeline/cities/riverwood/options.png) · [Accounts](pipeline/cities/riverwood/options.json). Run `python -m engine.options riverwood`. Wider road and light cart trials exceed the single-tier limit. Test a 16 m square valley yard and 1.58 km seasonal pack trail. The 1.8 m tread peaks at 3.03 m of vertical departure.
- At 34 and 44, peak operating harvest fits the working woodland. No pack stage balances at 2d per visiting horse-day in the busy trial. At 34 the worst deficit is 1,056d. A 4d combined horse fee works with intermittent carriers but loses 37d if hired throughout each delivery window. Keep all placements and gates proposed.
- At 34, the three-outlet winter collection trial passes at 0.2 L/s per outlet with two or ten visitors. The 20-visitor peak needs at least 0.3 L/s among tested rates. At 44 even two visitors miss the target at 0.2 L/s. No safe yield verified.

### Northern freight · proposed

- [Road and carrier review](cities/riverwood/freight.md) · [local map](pipeline/cities/riverwood/freight.png) · [profile](pipeline/cities/riverwood/freight_profile.csv). Run `python -m engine.freight riverwood`. The 1,327 m road marker chain rises 146 m from the farm road. A 2,774 m switchback trial with 21 rests can meet the sampled 7.5% grade but requires up to 9.55 m of cut and fill. Hold the alignment. Both crossings, restarts and winter travel remain unresolved.
- Model 540 kg as a dry-road trial with an outside two-horse carrier. At a three-wage minimum, three of six years fail even with the busy inn and extra 16-day hiring offer. No change to the 74-person upper trial or layer gates.

### Village budgets · proposed

- **Read [the one-page budget](cities/riverwood/budget.md) first.** Run `python -m engine.options riverwood`. It covers 44 and 54 people with the large river and stone bridge, and was checked with a separate calculation.
- The village cuts its own timber but falls 2,410d a year short at 44 people and 2,832d at 54. No arrangement we tried survives a poor harvest.
- The 74-person figures in the three sections below are older comparisons.

### Seasonal labour and suppliers · proposed

- [Working calendar and research](cities/riverwood/livelihood.md) · [local chart](pipeline/cities/riverwood/livelihood.png) · [monthly accounts](pipeline/cities/riverwood/livelihood.json). Run `python -m engine.livelihood riverwood`. Keep 74 as an upper trial. Across six C6 replays the busy inn needs 3,353 outside paid days and the seasonal hiring trial supplies 1,628–1,641. Six more months offering 16 days per worker just clear ordinary costs. The margin disappears with quieter traffic, poorer crops or higher local demands.
- The expanded 2,142-cell survey gives 20.26 ha around five possible suppliers against a trial 344 ha for crops and hay before dairy pasture. Test a wider buying network. Pelagia's 138 m loaded climb needs at least 1.84 km of horizontal run. A missed final autumn order exhausts oats first. Reserve 4.56 additional tonnes for this contingency, taking peak imported storage to about 27.12 t in the busy case. No verified route, warehouse, employer or supply commitment.

### Food and freight · proposed

- [Study and sources](cities/riverwood/food.md) · [local map](pipeline/cities/riverwood/food.png) · [budgets](pipeline/cities/riverwood/food.json). Run `python -m engine.food riverwood` after the woodland prerequisites. About 0.31 ha of possible gardens cover less than 1% of dietary energy under the test. Wheat alone needs 49 ha sown. Do not assign the nearby farms' output to Riverwood.
- With 74 residents, visitors and fodder, the working case needs 43.04 t of imports on 105 loads and 4,694 paid days outside against 3,970 available. The 20-worker contract with a busy inn and separate horse fees clears the ordinary bill narrowly. It fails with less traffic, higher energy needs or a poor harvest. No reliable lumber income. Reserve space for up to 22.56 t of imported stock in that ordinary contract trial. Show inbound freight at the bridge in shot 6.

### Woodland, fuel and saw production · proposed

- [Woodland study](cities/riverwood/woodland.md) · [local map](pipeline/cities/riverwood/woodland.png) · [annual ledgers](pipeline/cities/riverwood/woodland.json). Regenerate with `python -m engine.woodland riverwood`. The extended 1,394-cell survey preserves the original terrain. The adapter separates the persistent world container at (0, 0) from its landscape tile.
- The 85.7 ha working selection supplies an estimated 312 m³/year against 383 m³ local demand. The 141.6 ha wider selection can cover that demand at the stated growth and recovery. About 108 effective hectares would support the mean improved cutting case. Do not set verified fuel supply from a proximity map.
- The original Krycklan records in Claude’s support review were replayed independently. Prefer 41–45 mean four-hour shifts for production tests, retaining the wetter Maine case. The wider district, hand-hewing and faster feed **and** handling allow two selling years in six, 11.22 m³ total, starting with an empty board reserve in the C6 trial. No dependable exports during expansion. Check routes, forest rights, stocking, forge demand and actual handling times before commitment.

### Catchment, supply and seasonal operations · proposed

- [Seasonal study](cities/riverwood/seasonal.md) · [local map](pipeline/cities/riverwood/seasonal.png) · [daily model summary](pipeline/cities/riverwood/seasonal.json). Run `python -m engine.seasonal riverwood` with the base master and cached USGS record. The survey uses Skyrim.esm alone, before update and DLC overrides. Regional routing uses 405 cells. The four inconsistent regional seam samples did not affect intake area in the high and low trials.
- Retain bucket carriage as the game reference. Compare 20 L/person/day for people with 50 L in the full service test. The protected spring pair, gravity lines, 12 m³ tank and three draw points are hypotheses. The busy winter peak takes 4.63 minutes at 20 L and 65.45 minutes at 50 L. The latter falls to 4.62 minutes with 0.4 L/s taps. A combined drought and fast-drainage trial interrupts even the smaller service on 34 days.
- **Replaced on 27 December:** the river itself turns the wheel ([river](cities/riverwood/river.md), `python -m engine.mill riverwood`). The older test was a controlled upper pool, 603 m north flume and bucket wheel. The Maine analogue gives 89 four-hour shifts per year on average. No approved spring, reservoir, diversion, winter calendar or production capacity. See the later woodland study for the smaller stream comparisons.

### Hydrology and infrastructure feasibility · Layer 2 proposed

- [Review and original sources](cities/riverwood/hydrology.md) · [local map](pipeline/cities/riverwood/hydrology.png) · [results](pipeline/cities/riverwood/hydrology.json). Regenerate with `python -m engine.hydrology riverwood`. No approved works or new Unreal placement.
- Retain 74 for testing. The full service busy day needs 7,035 L gross, or a continuous target of 0.082 L/s rounded up. Three trial outlets give a longest boundary walk of 61 m. No safe seasonal source has been identified.
- Preserve both arms. At the upstream waterfall markers the raw water planes disconnect. A trial 9.19 m fall over 25.2 m reconnects them without changing LAND. Re-anchor the human-scale mill and wheel together around the paddles. Neither current nor diverted flow is established. Check the eastern handcart link and protect the forge and island access against high water. The main bridge passes the trial clearance at +2 m and fails at +3 m. Road grades need up to 3 m of fill. Flood, scour, loads, drainage, waste and winter operation remain unresolved.

### Survey coverage and reuse

The survey spans inclusive Tamriel cells X `[-1, 8]`, Y `[-17, -8]`. This is a terrain context window. Derive the buildable area separately. The original 5×5 crop missed 13 required references. Shifting it north still missed five on the southern approach. The selected survey covers the Helgen fork, Guardian Stones bend, valley road, three gates, forge, inn, trader, mill, wheel, bridge, both banks and road beyond. All 20 reference IDs and base names matched. Conservative bounds leave at least 1.52 cells of clearance, including 2.20 cells for the bridge.

- Rebuild with `python engine/adapters/skyrim.py cities/riverwood/city.yaml`, run `python engine/validate_city.py riverwood` and redraw with `python -m engine.terrain_review riverwood`. Run `python -m unittest engine.test_skyrim` for synthetic regression tests. For other Skyrim surveys configure the world, inclusive ranges, landmark IDs and margins in that city's YAML.
- Local outputs live in `pipeline/cities/riverwood/base/`. Use north-up `height_gu.npy` for native measurements and `heightmap_16bit.png` for interchange. The 321×321 samples span 320 intervals per side. The NW vertex is at game XY (−4096, −28672). Each column adds 128 to X and each row subtracts 128 from Y. Recover elevation as `z_min_game_units + pixel * (z_max_game_units - z_min_game_units) / 65535`. A separate scalar decode matched all 108,900 source samples including borders. Maximum PNG error was below 0.148 game units.
- `cells.json` records cell and LAND IDs and raw XCLW values, including sentinels. Review shading approximates water using local elevations. `refs.json` gives object origins, scales, rotations, bounds and enable flags. Road origins do not establish a graded centreline. Keep native data intact and use a separate working grid for design. The recalibrated survey is 1,344 m wide with 4.2 m between samples. Do not infer fine drainage, foundation levels, water yield or mill power from this resolution.
- Run `python -m engine.calibrate riverwood` to reproduce the local plot study. The 182 m gate separation is about 8% smaller than before. The 2.50 ha core is a trial boundary. No parcel layout or production layer has been approved.

### B. Local Toolchain & Live MCP Status
| Tool | Exact Path / Endpoint | Status (2026-12-21) |
| --- | --- | --- |
| **Unreal 5.9 (`Riverwood`)** | `C:\Users\bento\Documents\Unreal Projects\Riverwood\Riverwood.uproject` | Eight packs installed. MCP confirmed 197 entries in `/Game/Runic_Forest` including five stone meshes for optional dressing, sky and weather Blueprints, `Scene_Banquet` props and 157 entries in `/Game/Lumber_Mill`. Check the [mill pack](https://fab.com/s/9c53438d01d8) for scale, wheel and saw compatibility before RW_S05. |
| **Blender 5.3.1 (`mcp-for-blender`)** | `localhost:9876` (`BLENDER_MCP_SAFE_MODE=1`) | User reports Blender running. Check MCP status before use. |
| **Gaea 3.0.0.3000** | `C:\Program Files\QuadSpinner\Gaea 3\Gaea.Swarm.exe` | Headless CLI verified. |
| **DaVinci Resolve Free 21.2** | `C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe` | Free edition disables external MCP scripting → deliver `.fcpxml` timelines + rendered clips + audio stems for 2-click import. |
| **API Keys (`gate-study/local_keys.py`)** | Windows DPAPI | Four Perplexity Sonar Pro responses each for calibration, hydrology, seasonal modelling and woodland. Never print, log or commit keys. No paid generation without explicit user approval. |

---

## 3. Exact Next Steps for Next Agent

1. **Pre-flight checks (no spend):**
   - City and offline claims validation passed on 2026-12-21. No lots exist yet. All five layers remain proposed.
2. **Research and scale pass completed for the working scenario.**
   - The yard, trail, drainage, crossings and home plots for 34 have been screened in the [field study](cities/riverwood/fieldwork.md). Check bridge landings and the two riverside drains by eye in Unreal. Verify carrier availability, paid work, rider traffic, grain advances and regional dairy surplus. Check the door proxy, protected water supply, saw drive and mill access before placement. Perplexity results remain leads until the original sources have been checked.
3. **Layer 1 (`L1_base_terrain`):**
   - Test sightlines from the southern approach. Preserve the mill island, both channels, bridge landings and approach bends during terrain work. Recheck landmark registration after resampling.
   - Done: `python -m engine.terrain riverwood` makes the heights, erosion and surface masks. The Gaea 3 command line is not available on the installed edition.
   - Done: `python -m engine.unreal_terrain riverwood` imports the landscape, surfaces and sky through the live **Unreal MCP** (`localhost:8000/mcp`).
   - Capture a **lit viewport frame** via `SceneCaptureToolset` and show the user before marking `L1_base_terrain` `approved_by_user`.
4. **Build strictly to `cities/riverwood/shots.yaml`** (`RW_S01..RW_S07`) — zero flat-color overrides, zero non-uniform mesh stretching, zero status inflation.

---

## 4. Git Hygiene (Parallel Study Files)
- **NEVER run `git add -A`.** Always stage explicit paths only.
- Leave unrelated uncommitted parallel-study files (`HANDOFF.md`, `state/city_manifest.json`, `state/shot_list.json`, `wiki/index.md`, `tools/city/`, etc.) untouched unless directed.
- Never commit `pipeline/`, `.local-keys/`, `.esm`/`.esp`/`.bsa`/`.nif`/`.dds`/`.uasset`/`.fbx`.

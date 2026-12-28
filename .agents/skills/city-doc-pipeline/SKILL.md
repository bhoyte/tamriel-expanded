---
name: city-doc-pipeline
description: Reusable multi-game documentary city-building workflow for Tamriel Expanded (single city.yaml spec, Perplexity claims ledger, 3-part Layer Gate, live UE 5.9 MCP + Gaea 3 + Blender MCP, zero status inflation).
---

# City Documentary Pipeline Skill

Use this workflow for **Riverwood** and every future city or game. Do **not** fork bespoke per-city scripts when `engine/` can take `cities/<slug>/city.yaml`.

## 1. Single Source of Truth
- `cities/<slug>/city.yaml` — ONLY file a human edits (enlargement strategy, Anti-Ant-Man human-scale caps, rational placement rules, infrastructure resource budgets, installed UE asset packs, 3-part Layer Gates).
- `cities/<slug>/shots.yaml` — Define 6–8 hero shots FIRST; build only what those cameras see.
- `cities/<slug>/claims.jsonl` — Every factual statement in a script needs a tier:
  - `tier1_game_data` (extracted from game files)
  - `tier2_lore_source` (UESP / in-game books)
  - `tier3_historical_parallel` (academic / historical engineering sources)
  - `tier4_reconstruction` (our explicit hypothesis)
  - **Rule:** Never cite a `tier1–3` claim in narration unless `verified: true` AND `sources` is non-empty.

## 1a. The Order of Work, Every Settlement
1. **Dossier first.** Read every lore page for the place and its neighbours, then write `cities/<slug>/dossier.md`. Grade each line SAID (dialogue, in-game book), WIKI (an editor's words) or NONE (looked for, not found). Nothing is designed before it exists.
   **Open every source.** Read the passage itself before citing it. Search results, search summaries and Perplexity answers only help you find sources. If a page won't open, mark the claim `verified: false`, say "unread" in its notes, don't build on it, and give the user the link and what you need from it. Perplexity runs on the user's key, so ask few, narrow questions.
   **Then the place portrait, from the next settlement on.** Before any land, size or population, write `cities/<slug>/atlas/portrait.yaml` by hand: the few features that make the place itself, why each matters, and how they sit together. For each, say what holds, what bends and what is free. Keep order, side and sight, not distances. The ground between is free. Run its four tests. Method: [place portrait](../../../wiki/place_portrait.md). Not yet tried, and Riverwood doesn't need one.
2. **Land and water.** Choose a real, measured place that fits the dossier and the portrait. Then lock it. Don't look at what any building needs while choosing.
3. **What people built.** Fit the mill, bridge and roads to that land. A builder can change the machine, or dig and dam at a cost in labour and timber. Nature is never reshaped to rescue a building. If nothing buildable works, tell the user.
4. **How many people.** Population is a result of wood, food, work and trade. It is never the starting number.
5. **How close together.** Yards, gardens, fire and real villages set the spacing.
6. **Would a distracted viewer know it?** Film the best-known views upright (`phone:` in `atlas/views.yaml`, S15) and compare them with the game's (`python -m engine.recognise <slug>`). Every viewpoint must be a place a person can stand. This is the test for "looks right". Don't ask the user to judge it. Where there is a portrait, check its signatures and its **must** relationships too.
The game's map is a sketch. What exists, what it does, who runs it, where it stands relative to the rest and rankings such as "the biggest" are binding. Measured sizes are not, and "the game times 2.75" is not a reason.

## 1b. Six Safeguards, Before Any Layer
Write `cities/<slug>/atlas/founding.yaml` first. Copy Riverwood's as the pattern. `python -m engine.founding <slug>` tests it, and `engine.atlas --check`, `validate_city.py` and `engine.fit` all fail with it.
1. **Why it exists:** `came_for`, `keeps_them` and `never_break`. Each `never_break` line names the tests that guard it. Later layers protect that list.
2. **Game comparison (`works_in_game`):** everything that visibly works in the game, worded as the exact thing you see ("The river turns the wheel", "A loaded cart can get from Helgen to the bridge"). Each one works here, or is `changed` with a reason and a source.
3. **Size test (`measures`, `stretch`):** key numbers at the game's size and ours. Works there and fails here: fix the land or the water. More than `twice_as_bad` (2): it needs an `accepted` reason with a ceiling, even if it was already bad in the game.
4. **Would they have stayed? (`reviews`):** An agent reads each sheet as a founder and signs it, best of all one who did not make it. No sheet is `checked` without that.
5. **Nothing is spent twice (`atlas/growth.yaml`):** `python -m engine.growth <slug>` grows the place from the game's size to ours, one home at a time. Each year's trees, saw shifts, working days and money are used once. Run it after `goods`, `rooms` and `ground`, and before `engine.fit`.
6. **Everything enlarged has a real place (`enlarged`, `stretch.real`):** lore and the game decide what exists, never our enlargement. Then one real, measured place must agree with every number at our size at once (width, depth, speed and flow together), within `real_within` times. Our numbers come from the drawn ground, not from a description. Our own repairs are marked `invented`, give a reason and never count as evidence. Look for the real place before you change the land.

When a result makes the place absurd, suspect our own numbers first and tell the user plainly. Don't build a machine to work around them.

## 2. Three-Part Layer Gate (Zero Status Inflation)
A layer may only move `proposed → checked → approved_by_user` when:
1. **`data_ok: true`** — generated cleanly from `city.yaml` (no hand-drifted duplicate files).
2. **`check_ok: true`** — `python engine/validate_city.py <slug>` exits `0` (enlargement, Anti-Ant-Man, uniform scale, overlap, slope/undercroft flags, seasonal water/fuel/drainage budgets).
3. **`look_frame`** — actual lit **Unreal 5.9** screenshot captured via MCP (`SceneCaptureToolset`) and **explicitly approved by the user**.

Never call a city "100% complete" just because a Python script exited `0`.

## 3. Tool Division of Labor
- **Game adapter** (`engine/adapters/skyrim.py`): Extracts raw 16-bit heightmap + reference placements into `pipeline/cities/<slug>/base/`. Never commit game files.
- **Research** (`engine/research/perplexity.py`): Uses `PERPLEXITY_API_KEY` via `gate-study/local_keys.py`. Never print/log/commit keys.
- **Gaea 3 CLI** (`Gaea.Swarm.exe`): Erosion + rock/dirt/road/water splat masks for real **UE5 Landscape**.
- **Unreal 5.9 MCP (`localhost:8000/mcp`)**: Sole assembly & render home. Preserve 4K Fab PBR textures (zero flat-color overrides!), zero non-uniform mesh stretching, `UltraDynamicSky` for lighting/4-season snow.
- **Blender 5.3 MCP (`localhost:9876`)**: One-off hero props only (call `get_addon_status` first; verify with `look`).
- **Meshy / FAL**: Hero props only, **only with explicit user spend approval**.
- **DaVinci Resolve Free**: Export `.fcpxml` timelines + rendered clips + audio stems for 2-click import.

## 4. Verification Commands
```powershell
python -m engine.founding <slug>
python -m engine.growth <slug>
python -m engine.graybox <slug>   # Last: the whole settlement in gray, and what a person would trip over
python engine/validate_city.py <slug>
python engine/research/perplexity.py <slug> --validate
python gate-study/local_keys.py --status
```

## 5. Git Hygiene
- Never run `git add -A`.
- Never commit `pipeline/`, `.local-keys/`, `.esm`/`.esp`/`.bsa`/`.nif`/`.dds`/`.uasset`/`.fbx`, or unrelated parallel-study files.

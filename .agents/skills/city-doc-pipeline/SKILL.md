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
python engine/validate_city.py <slug>
python engine/research/perplexity.py <slug> --validate
python gate-study/local_keys.py --status
```

## 5. Git Hygiene
- Never run `git add -A`.
- Never commit `pipeline/`, `.local-keys/`, `.esm`/`.esp`/`.bsa`/`.nif`/`.dds`/`.uasset`/`.fbx`, or unrelated parallel-study files.

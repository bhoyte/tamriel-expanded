# Tamriel Expanded · PIPELINE_STATE (Riverwood Reboot)

**Updated:** 2026-12-21  
**Branch / Repo:** `main` (`https://github.com/bhoyte/tamriel-expanded`)  
**Previous R&D Archive:** Whiterun (`c261132`) — preserved intact, do **not** resume unless directed.

---

## 1. Active Pivot: Riverwood Reboot (Episode 1)

- **Target:** Modest, shippable, broadcast-quality **Riverwood** (~`480` residents / `96` HH, `2.5×` linear uniform `1:1:1` enlargement, strict Anti-Ant-Man human-scale doors/bridges, 1 river, 1 sawmill, 1 bridge, 1 timber palisade).
- **Goal:** Prove the reusable, multi-game **Jarvis MCP pipeline** end-to-end (Skyrim.esm → Perplexity claims ledger → Gaea 3 CLI → UE 5.9 Landscape + live MCP → DaVinci Resolve Free `.fcpxml`) on a tight **60–90 s Episode 1 segment (`7` shots)** before scaling back up.
- **Runbook Skill:** `.agents/skills/city-doc-pipeline/SKILL.md` (read before making changes!).

---

## 2. Live Status Snapshot (2026-12-21)

### A. Reusable Engine & Riverwood Spec — DONE & VALIDATED (`0` errors)
- `engine/schema.py` — `city.yaml` validator, `claims.jsonl` Tier 1–4 citation audit, 3-part Layer Gate (`data_ok` + `check_ok` + lit UE `look_frame` before `approved_by_user`).
- `engine/layers/checks.py` — enlargement (`1:1:1` + Anti-Ant-Man caps), rational placement (zero non-uniform stretch, zero 2D overlap, undercroft relief flags), infrastructure (4-season water balance, pressure ceiling, full-polyline drainage cover, cart grade/turning radius, annual firewood cords).
- `engine/adapters/skyrim.py` — reusable `Skyrim.esm` extractor (`worldspace` + `cell_range` → 16-bit north-up heightmap PNG, `metadata.json`, `refs.json` under `pipeline/cities/<slug>/base/`). `Skyrim.esm` **confirmed present** on disk.
- `engine/research/perplexity.py` — citation-backed Perplexity researcher → `cities/<slug>/claims.jsonl` (uses `PERPLEXITY_API_KEY` via `gate-study/local_keys.py`, never prints/commits keys) + offline `--validate`.
- `engine/validate_city.py` — single CLI gate check (`python engine/validate_city.py riverwood` → **`OK: 0 errors`**).
- `cities/riverwood/city.yaml` — single human-edited source of truth (all 5 Layer Gates honestly `proposed`).
- `cities/riverwood/shots.yaml` — `7` hero shots (`RW_S01..RW_S07`, 16:9 + 9:16).
- `cities/riverwood/claims.jsonl` — `4` starter claims (`tier2: 2`, `tier3: 1`, `tier4: 1`; zero fabricated citations).

### B. Local Toolchain & Live MCP Status
| Tool | Exact Path / Endpoint | Status (2026-12-21) |
| --- | --- | --- |
| **Unreal 5.9 (`Riverwood`)** | `C:\Users\bento\Documents\Unreal Projects\Riverwood\Riverwood.uproject` | **MCP LIVE** (`http://localhost:8000/mcp`, `list_toolsets` verified!). **Installed packs:** `NordicVillage`, `Legendary_Forge`, `Old_Windmill`, `Frostscape`. **Still to add from Fab:** `UltraDynamicSky` (user already owns it in Whiterun project). |
| **Blender 5.3.1 (`mcp-for-blender`)** | `localhost:9876` (`BLENDER_MCP_SAFE_MODE=1`) | **Disconnected / addon outdated** (expected protocol 23). Fix: run `uvx mcp-for-blender install-addon`, restart/re-enable addon in Blender, click Start MCP Server. |
| **Gaea 3.0.0.3000** | `C:\Program Files\QuadSpinner\Gaea 3\Gaea.Swarm.exe` | Headless CLI verified. |
| **DaVinci Resolve Free 21.2** | `C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe` | Free edition disables external MCP scripting → deliver `.fcpxml` timelines + rendered clips + audio stems for 2-click import. |
| **API Keys (`gate-study/local_keys.py`)** | Windows DPAPI in git-ignored `gate-study/.local-keys/` | `Higgsfield: Saved locally` · `ElevenLabs: Saved locally` · **`Perplexity: Empty`** (user to paste via `Setup-API-Keys.cmd`). Never print/log/commit keys. No paid generation without explicit user OK. |

---

## 3. Exact Next Steps for Next Agent

1. **Pre-flight checks (no spend):**
   - Run `python engine/validate_city.py riverwood` and `python gate-study/local_keys.py --status`.
   - Confirm whether user has added `PERPLEXITY_API_KEY` and `UltraDynamicSky` into `Riverwood`.
   - If using Blender, run `uvx mcp-for-blender install-addon` first.
2. **Research Pass (once `PERPLEXITY_API_KEY` is saved):**
   - Use `engine/research/perplexity.py riverwood --ask "..." --id ... --tier ...` to populate & verify `RW-LORE-001` (Riverwood economy/buildings), `RW-LORE-002` (named vanilla NPC census), and `RW-HIST-001` (historical cold-climate firewood cords/household/yr).
3. **Layer 1 (`L1_base_terrain`):**
   - Run `python engine/adapters/skyrim.py cities/riverwood/city.yaml` (verify `cell_range_x: [3, 7]`, `cell_range_y: [-16, -12]` actually centers Riverwood in `refs.json` — adjust in `city.yaml` if offset!).
   - Run erosion + river/road/rock splat masks via **Gaea 3 CLI** (`Gaea.Swarm.exe`).
   - Import real **UE5 Landscape** + **`UltraDynamicSky`** into `Riverwood` via live **Unreal MCP** (`localhost:8000/mcp`).
   - Capture a **lit viewport frame** via `SceneCaptureToolset` and show the user before marking `L1_base_terrain` `approved_by_user`.
4. **Build strictly to `cities/riverwood/shots.yaml`** (`RW_S01..RW_S07`) — zero flat-color overrides, zero non-uniform mesh stretching, zero status inflation.

---

## 4. Git Hygiene (Parallel Study Files)
- **NEVER run `git add -A`.** Always stage explicit paths only.
- Leave unrelated uncommitted parallel-study files (`HANDOFF.md`, `state/city_manifest.json`, `state/shot_list.json`, `wiki/index.md`, `tools/city/`, etc.) untouched unless directed.
- Never commit `pipeline/`, `.local-keys/`, `.esm`/`.esp`/`.bsa`/`.nif`/`.dds`/`.uasset`/`.fbx`.

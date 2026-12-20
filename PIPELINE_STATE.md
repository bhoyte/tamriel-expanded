# Tamriel Expanded · PIPELINE_STATE (Riverwood Reboot)

**Updated:** 2026-12-20  
**Branch / Repo:** `main` (`https://github.com/bhoyte/tamriel-expanded`)  
**Previous R&D Archive:** Whiterun (`c261132`) — preserved intact, do **not** resume unless directed.

---

## 1. Active Pivot: Riverwood Reboot (Episode 1)

- **Target:** Modest, shippable, broadcast-quality **Riverwood** (~25–35 buildings, ~350–600 realistic residents, 1 river, 1 lumber sawmill, 1 bridge, 1 timber palisade).
- **Goal:** Prove the full reusable, multi-game **Jarvis MCP pipeline** end-to-end (Gaea 3 → Blender 5.3 → Unreal 5.9 → DaVinci Resolve 21.2) before scaling back up to Whiterun or other games.
- **Core Style:** *"History Channel medieval show meets How-They-Built-It / How-They-Lived"* (16:9 YouTube + 9:16 Shorts). *"Lore is the brick, science and engineering is the mortar."* Leave characters/crowds out.

---

## 2. Verified Local Jarvis Toolchain (Tested 2026-12-20)

| Tool | Exact Path / Endpoint | Status & Agent Hook |
| --- | --- | --- |
| **Unreal Engine 5.9.0** | `C:\Users\bento\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe` | Native `ModelContextProtocol` + `AllToolsets` (47 toolsets: `EditorToolset`, `PCGToolset`, `SceneCaptureToolset`, `NiagaraToolsets`, `GeometryToolset`, `MovieRenderPipelineToolset`, etc.). Registered in `~/.gemini/config/mcp_config.json` as `unreal` at `http://localhost:8000/mcp`. |
| **Blender 5.3.1 + `mcp-for-blender`** | `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (`BLENDER_EEVEE`) | `uvx`: `C:\Users\bento\AppData\Local\Programs\Python\Python311\Scripts\uvx.exe`. Registered in `~/.gemini/config/mcp_config.json` as `blender` on `localhost:9876` with `BLENDER_MCP_SAFE_MODE=1`. Single-client socket rule! Supports BYOK **Meshy** (`generate_3d`) + **FAL** (`generate_image` Nano Banana / `generate_video` MiniMax H3 Max) stored in Blender Add-on Preferences. |
| **Gaea 3.0.0.3000** | `C:\Program Files\QuadSpinner\Gaea 3\Gaea.Swarm.exe` | Headless CLI verified (`--Filename`, `--BuildPath`, `--Resolution`, `--Seed`, `--Silent`, `--V Key=Value`). Generates eroded 16-bit heightmaps + rock/dirt/road/water splat masks. |
| **DaVinci Resolve 21.2** | `C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe` | SDK present at `C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules`. External scripting returned `None` during probe (Free edition disables external scripting, OR Studio needs `Preferences → System → General → External scripting using: Local`). FCPXML export works in both Free & Studio. |
| **Local Key Store** | `gate-study/local_keys.py --status` | Higgsfield & ElevenLabs saved via Windows DPAPI in git-ignored `gate-study/.local-keys/`. **Never print, log, or commit keys. No paid generation without explicit user approval.** |

---

## 3. Owned Photoreal Fab Packs Ready for `Riverwood` (UE 5.9)

All currently live inside `pipeline/unreal/Whiterun/Content/` — add these to the fresh `Riverwood` project via Epic Launcher Fab:

- **`NordicVillage`** *(Befour Studios — 399 `.uasset`s)*: Weathered Nordic log buildings *with interiors*, timber palisades & gates (`DefensiveWall`), distant `Mountains` vista ring, `Landscape` materials (`Grass`, `Ground`, `Mud`, `Rock`), `Decals`, `Niagara` fire/smoke, `WheelCart`, `RopeLantern`, `FirePit`, `ThatchRoof`.
- **`UltraDynamicSky`**: `Blueprints/Ultra_Dynamic_Sky` + `Ultra_Dynamic_Weather` — 1-property volumetric clouds, golden hour, fog, and 4-season snow/rain/puddles across *every* future city & game.
- **`Old_Windmill`**: Gerdur's Lumber Sawmill wheel & mechanics.
- **`Legendary_Forge`**: Alvor's open-air blacksmith forge, anvils, bellows & VFX.
- **`Frostscape`**: Nordic pines/conifers, tundra rocks & `MPC_Season` / `MF_Snow`.
- **`Cave_Camp`**: Cordwood stacks, waterfall FX & rustic tavern props.
- **Quixel Megascans (Free):** Pull **on-demand only** as needed — do **not** front-load.

*(Houdini Indie deferred until after Riverwood proves audience traction.)*

---

## 4. Hard-Won Rules From Whiterun (Do Not Repeat)

1. **Clean dedicated `Riverwood` UE 5.9 project** with `ModelContextProtocol`, `AllToolsets`, `PCG`, `MovieRenderPipeline`, and `PythonScriptPlugin` enabled from minute one.
2. **Zero flat-color material overrides** — preserve 4K Fab PBR Albedo/Normal/Roughness textures; drive atmosphere & snow via `UltraDynamicSky` + real material layering.
3. **Zero non-uniform mesh stretching** — assemble modular bays at uniform `1.0` scale; use a real **UE5 Landscape** (never a bare smooth static mesh).
4. **Closed Visual Loop:**
   - Blender startup: always call `get_addon_status` first; verify every edit with `look`.
   - Unreal live MCP: verify every edit via `SceneCaptureToolset` before presenting.
5. **One Lean Game-Agnostic `city_spec`:** Replace per-ward bespoke scripts with 5 files reusable across any game:
   `heightmap_16bit.png` + Gaea splat masks + `splines.json` + `lots.csv` + `story_beats.json`.
6. **Git Guardrail:** Never run `git add -A`. Never commit `pipeline/`, `.uasset`, `.uexp`, `.fbx`, `.local-keys/`, or the uncommitted parallel-study files (`HANDOFF.md`, `state/city_manifest.json`, `state/shot_list.json`, `wiki/index.md`, `tools/city/`, etc.).

---

## 5. Next Session Launch Checklist (Day 1 on Riverwood)

1. **One-time user toggles (~5 min):**
   - **Blender:** *Edit → Preferences → Add-ons* → enable **Interface: MCP for Blender**; paste Meshy & FAL keys inside the add-on's preferences panel (do **not** paste keys into chat or Git).
   - **Unreal 5.9:** Create clean **`Riverwood`** project → enable `ModelContextProtocol`, `AllToolsets`, `PCG`, `MovieRenderPipeline`, `PythonScriptPlugin` → *Edit → Editor Preferences → Model Context Protocol* → check **Auto Start Server** (port `8000`) → add `NordicVillage`, `UltraDynamicSky`, `Old_Windmill`, `Legendary_Forge`, `Frostscape` from Fab.
   - **DaVinci Resolve (if Studio):** *Preferences → System → General → External scripting using → Local*.
2. **Agent boot checks:**
   - Call `blender` MCP `get_addon_status`.
   - Verify `unreal` MCP (`http://localhost:8000/mcp`) + test `SceneCaptureToolset` capture.
3. **First playable slice:**
   - Build Riverwood valley heightmap + river/road/rock splat masks via **Gaea 3 CLI** (`Gaea.Swarm.exe`).
   - Import into UE 5.9 **Landscape** + drop **`Ultra_Dynamic_Sky`** + mountain vista ring.
   - Block out & dress **South Timber Gate → Alvor's Forge → Sleeping Giant Inn → Lumber Sawmill** live via MCP!

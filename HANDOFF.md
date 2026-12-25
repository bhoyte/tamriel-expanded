# Tamriel Expanded | Current direction

**December 16, 2026** · Read [the index](wiki/index.md) and the three study files in [state](state/). Use the terrain entries for WR/3.0. [Open the atlas](pipeline/urban/Whiterun-Terrain.html) and [review the evidence and build steps](wiki/terrain_city.md).

The eight-stop climb and the grain journey share the same street network. Inspect the underside of the high street, then compare the foundations of Jorrvaskr and Skyforge. The earlier 205 sites are reconciled across 852 current properties. Keep the WR/2.0 city.json under pipeline/urban/whiterun-city as the baseline. New products live in pipeline/urban/whiterun-terrain. The Blender file includes five cameras. Unreal contains property volumes only. Keep the prior native projects intact.

Next production tests cover arch bearings and channel clearance along the spans, winter water, cart turns, waste transfer and a human-eye survey of the silhouette. The allocation fits 10,000 at five per household. Interior layouts and final photographic work remain open.

## Previous 3D handoff · paused

Resume episode work only when directed. Start from [Gate to Market](wiki/episode_01.md) in Unreal 5.9. Preserve [Craft05](wiki/architecture.md) as the Blender source and comparison. Use the architecture viewer and per-tile work copies. Keep [Flow04](wiki/water_stair.md) as the route baseline. Preserve the street and water reservations. Run the footprint check before placing new facades. Review the full walking route, side clearances and drainage before more finish work. The 10,000-resident case remains a scenario. No new footage has been commissioned. Do not run the pilot.

**Gate ward · December 14, 2026.** The active GateToMarket level has 96 actors. Start at Lens_Smith or Lens_Yard. The [review](pipeline/unreal/review/Gate-to-Market.html) includes the original smithy comparison and a cart path. Follow [the ward rebuild notes](wiki/episode_01.md) before changing the nine custom assets. The town kit is installed. Keep its files local. The cart reaches the bottom of an eleven-step stair in the geometry check. Test unloading, the return turn, the road crown beyond the sampled route and exposed earth at the set edges next.

## Archived gate study | Superseded in full

The following handoff predates the change in direction. Its authorizations and resume checklist are retired. One test video and three voice lines were generated before the change. No further work on this set is planned.

Updated December 12, 2026. Read AGENTS.md, this file and gate-study/README.md first. Verify live state before resuming.

## Objective and user preferences

Create cinematic Elder Scrolls travel and history documentaries exploring expanded cities through lore, plausible population, food supply, economy and urban layout. First validate a short finished film before building a full city generator.

The user authorized proceeding with the next milestone after saving Higgsfield and ElevenLabs credentials. They want direct execution, minimal setup work and economical quota use. Avoid further launcher scripts and permission requests for work already authorized. Recommended effort is Medium for environment checks and High for the production work. Announce recommendations without claiming to change the client setting.

The initial Whiterun choice, grain scenario, winter sequence and voice choice were agent decisions and remain provisional. The user's only fixed outcome requirement is success. Blender, Unreal, Higgsfield, ElevenLabs and Resolve are available options.

## Workspace and repository

- Workspace is C:\Users\bento\Desktop\tamriel-expanded
- Remote is https://github.com/bhoyte/tamriel-expanded
- Current local branch is main with no commits. Origin was configured by the desktop script. No fetched remote branch or completed synchronization has been verified. Inspect origin, remote HEAD, refs and working files before changing history.
- Existing project files must be preserved when incorporating the barebones remote.
- This Work session could edit project files but could not resolve external API/GitHub hosts, request sandbox elevation or write protected Git metadata. Desktop scripts reported successful connectivity to all three services. This indicates separate execution permissions. Retest from Codex first. Do not assume the restriction persists there.
- The user is moving to Codex to use its permissions selector. They should not need to edit a large TOML file. Prior suggestions that the UI would definitely solve every restriction were not verified.

## Credentials and spending

- Credentials were saved using gate-study/local_keys.py. It uses Windows DPAPI in gate-study/.local-keys, which is Git-ignored. Run local_keys.py --status to check presence.
- Never read key values into chat or logs. Do not commit or archive .local-keys. Import local_keys.get_key within provider code when needed.
- out/connections.json records successful Higgsfield upload-slot access, ElevenLabs subscription read and GitHub connectivity from the desktop. The connection check itself sends no media.
- No job.json, street.mp4, generated narration folder or variant film was found in out/ at this handoff. Check again before submitting anything.
- Prior published list estimate for one standard, silent 10-second Kling O3 clip was USD 0.683. Verify current price before spending. The approximately USD 0.71 combined estimate in chat was not an account-specific quote.
- Generation and narration were already authorized as part of the milestone. Existing command-line VIDEO/VOICE prompts were implementation choices. They do not require the user to operate launchers when Codex has working direct access.
- Preserve the request markers and uncertain-submission handling in street.py and pilot.py. A timeout can follow a billable submission. Inspect provider history before retrying uncertain requests.

## Installed tools

| Tool | Path |
| --- | --- |
| Blender 5.3.1 | C:\Program Files\Blender Foundation\Blender 5.3\blender.exe |
| Unreal 5.9.0 | C:\Users\bento\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe |
| Unreal commandlet | Same directory, UnrealEditor-Cmd.exe |
| DaVinci Resolve 21.2 | C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe |
| Skyrim SE | C:\Program Files (x86)\Steam\steamapps\common\Skyrim Special Edition |

Python 3.11, FFmpeg 8 and Git are on PATH. GPU is an RTX 3060 Ti with 8 GB VRAM. DaVinci scripting documentation is in C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting.

## Existing deliverables

- gate-study/out/Whiterun.mp4 is a 30-second Blender storyboard at 1280 by 720, 24 fps. Original low-detail geometry, temporary Windows David narration, synthetic music/wind, graphics and winter weather. It is not the final cinematic visual standard. No Skyrim assets were extracted.
- gate-study/out/Gate.blend is editable. scene.py builds it, shots.json specifies camera endpoints and scratch narration, and edit.py assembles the film. out/frames contains 720 PNGs.
- Three shots cover an aerial approach (8 s), an unloading yard (10 s) and a winter pullback (12 s).
- out/start.png and out/end.png are 1920 by 1080 clean plates for the second shot. They were visually inspected.
- Grain example assumes 10,000 residents, 0.5 kg grain per person daily and 500 kg per delivery. Arithmetic gives ten loads daily and 35 metric tonnes for seven days. These are illustrative assumptions, not established lore or historical findings.
- Unreal/GateStudy.uproject opens /Game/Gate/Market. /Game/Gate/LS_Approach contains the three camera moves, 720 frames at 24 fps. The single combined mesh uses vertex colours and six endpoint CameraActors. Winter effects, sound and titles belong to the Blender/Python version.
- The saved map, material connection, camera coordinates, fields of view and sequence were reopened and checked in fresh Unreal commandlets. Final check returned zero errors. Rendered Unreal appearance is still unverified.
- out/Resolve/Whiterun.fcpxml describes three edits of Gate-clean.mov, with separate Narration.wav and Wind-and-score.wav tracks. Media duration, decoding, frame count and XML references passed verify_edit.py. Actual import and playback in Resolve remain unverified.

## Key implementation files

- street.py supplies one Higgsfield first/last-frame request, status polling and download. Model is kling-video/o3/first-last-frame with std mode, sound off and 10 seconds.
- pilot.py checks connectivity, calls street.py and synthesizes three shortened lines. Default voice is George, JBFqnCBsd6RMkjVDRZzb, with eleven_multilingual_v2. It preserves original MP3s and adjusts WAV duration by at most 20 percent. Live generation is still untested.
- edit.py --variant replaces only the second shot with out/street.mp4. --voices points to a folder of 01.wav, 02.wav and 03.wav. Baseline and variant filenames are separate, but both edits use out/mix.wav as scratch.
- export_gate.py exports Gate.fbx and cameras.json from Gate.blend. build_market.py creates a missing market map. market_sequence.py verifies the map and creates a missing sequence. Existing saved assets are preserved by the checker.
- unreal_check.py is the tested commandlet entry point. It uses -multiprocess to get past the startup stall seen in this session, NullRHI and a project-local filesystem cache. The filesystem cache raises a deprecation warning. Rendered material appearance and future cache migration remain outstanding.
- resolve_cut.py generates ProRes, separate audio stems and FCPXML. --relink updates paths after moving the project. --voices can supply final narration.
- Eight offline tests in test_street.py and test_pilot.py passed. They cover consent, response handling, uncertain submissions, duplicate prevention and audio conversion. They do not establish live API output quality.
- connect_repo.py was tested with simulated remote refs and real local Git operations. Its external fetch path remains unverified here. It stops on overlapping top-level paths. Incorporate a remote manually and carefully if necessary.

## Resume in this order

1. Verify Codex can reach GitHub and both providers, decrypt the saved keys and work with Git. Keep this brief. Report a specific permission failure promptly if one occurs.
2. Inspect the remote and incorporate its files without overwriting local work. Review staged content before any commit. Exclude keys, out/, build caches and logs.
3. Check current provider state, price and existing outputs. Submit one controlled street clip and three narration lines using the existing adapters. No blind retries. Verify generated media, listen to the voice and assess timing and pronunciation.
4. Build the variant film and compare gate geometry, wheel positions, camera direction and people handling the sack. The current prompt requests animation of the blockout. Photorealism will likely need a detailed or visually enhanced source plate before a final-quality generation.
5. Review the Resolve import and Unreal rendered appearance if helpful. Move toward one convincing finished ten-second documentary shot. Full city automation remains deferred until quality, cost and repeatability have been demonstrated.

Do not rebuild completed scaffolding or ask the user to re-enter working credentials. Continue the production milestone with direct tools wherever permissions allow.

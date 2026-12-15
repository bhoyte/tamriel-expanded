# Tamriel Expanded | How do you feed Whiterun?

## Production handoff

Open `Unreal/GateStudy.uproject` with Unreal 5.9. The editor startup map is `/Game/Gate/Market`. Open `LS_Approach` in the Gate folder and enable the Sequencer camera lock. The 720 frames cover three camera moves at 24 fps on a single static painted mesh. Frame names use the original one-based Blender numbering. The Unreal cut is a staging reference. Winter shading, snowfall, sound and graphics belong to the Blender and Python version. The material compiles when opened in a rendering editor.

For DaVinci Resolve use File → Import → Timeline and select `out/Resolve/Whiterun.fcpxml`. Keep the MOV and both WAV files beside it. The baseline has three edits of a clean ProRes video with separate scratch narration and wind/music. Titles are omitted to let the editor add graphics. After moving the project, run `python resolve_cut.py --relink` to correct local paths, then `python verify_edit.py`. Rebuild from the Blender frames with `python resolve_cut.py`.

From the parent folder, `Connect-Repo.cmd` checks the target repository, initializes Git if needed and fetches the default branch. It stops on overlapping top-level names. For a nonempty, non-overlapping repo it opens a local pilot/whiterun branch. It never stages changes, commits or pushes. Do not stage local keys or generated outputs.

`Run-Pilot.cmd` checks API access and GitHub. The connection check requests a signed upload slot, reads subscription metadata and queries the remote HEAD. No media is sent during that check. Review the plates before entering VIDEO. The paid test sends those two PNGs and the prompt. Enter VOICE at the next prompt to synthesize the three lines in pilot.py using George and Multilingual v2, or press Enter to retain the scratch voice. The script polls and builds `out/Whiterun-variant.mp4`. The baseline remains separate. It saves request markers before sending billable calls. If a request is uncertain, inspect provider history before any retry. Keep all of out/ out of Git. The low-level street commands below remain available.

The local presence check can be run with `python local_keys.py --status`. Run `python pilot.py` to check connectivity only. The local Windows key manager and these checks never print key values.

A 30-second film study. Watch `out/Whiterun.mp4` first. Open `out/Gate.blend` for the editable scene. For the portable bundle the movie is supplied separately. Choose the camera view in Blender and use Rendered shading for the materials. Titles, falling snow, grade, wind, score and voice are added in the edit.

**Editorial premise.** Reimagine the outer gate as a place to transfer grain from carts to porters. If the road closes, where does the city keep a week's supply? The gate, unloading yard, banners and hill are original stand-ins. The shot tests a proposed layout. The inner streets, the people and the detailed historical design remain to be built. No game files are included.

| Time | What to watch | Decision |
| --- | --- | --- |
| 0–8 s | Oblique approach | Can you see the relationship between the road, market and high hall? |
| 8–18 s | Eye-level move past the cart | Can you follow the load from the left of frame toward the gate? |
| 18–30 s | Same camera position, winter pullback | Does the snow make the need for a grain reserve clear? |

## The numbers are a scenario

Assume 10,000 residents and a daily grain allocation of 0.5 kg each. That gives 5,000 kg a day. With 500 kg per delivery it would take ten loads a day. Seven days without deliveries require **35 metric tonnes** on hand if nothing is lost. These are illustrative inputs, with no claim about canon, historical rations, vehicle capacity or a complete diet. This simplified calculation excludes spoilage, feed and other uses. At 5,000 residents the same assumptions yield 17.5 tonnes for the week. Research the inputs before publishing.

## The next experiment

Change only shot 02. Keep the Blender cut as a control. Have two porters lift a sack at the parked cart while the camera follows the same path. The proposed first/last frames are `out/start.png` and `out/end.png`. Review the result at 8, 13 and just before 18 seconds, then watch the winter cut at normal speed.

- Pass if the two towers, hanging red banner, gate opening and wheel positions stay consistent with the camera move. Hands should meet the sack, and the sack should have weight.
- Reject if the buildings drift, people materialize in the road, a wheel changes shape or the animation introduces a cut. Try a shorter insert of the unloading work before paying for another full pass.
- If the comparison succeeds, develop one detailed wall, cart and roof section. Compare the same camera and lighting in Blender and Unreal before investing in a district generator. Record elapsed work, render time and cost per usable second.
- If viewers cannot explain why the yard is outside the gate, revise the staging and script first. Next, trace a single sack to a granary or a mill.

## Local build

Tested with Windows, Blender 5.3.1, Python 3.11, FFmpeg 8 on PATH, and the Windows Georgia, Segoe UI and David desktop voice resources. Run from this folder. Blender uses its own Python. The full render writes 720 PNGs. Keep about 1 GB free. The source of a new render is `scene.py` and `shots.json`. Save hand edits to the Blender file under another name before rebuilding.

```powershell
# Install requirements in a separate Python environment if missing.
python -m pip install -r requirements.txt
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P scene.py -- proof
& $blender -b --factory-startup --python-exit-code 1 -P scene.py -- plates
& $blender -b --factory-startup --python-exit-code 1 -P scene.py -- cut
python scratch_voice.py
python edit.py
python -m unittest -v
```

The six proof images check the camera endpoints. Plates are clean 1920 × 1080 references. The edit is 1280 × 720 at 24 fps. Use the included scratch WAVs or run the voice script again. The spelling “White Run” cues the local speech engine. For the final voice use “Whiterun” and check pronunciation. To replace the voice, supply three WAVs named `01.wav`, `02.wav` and `03.wav` in a separate folder and run `python edit.py --voices out/final-voice`. Keep them under 7.2, 9.7 and 11.25 seconds respectively. The final voice can come from a microphone or [ElevenLabs](https://elevenlabs.io/docs/api-reference/text-to-speech/convert/).

## Local credentials on Windows

Double-click `Setup-API-Keys.cmd` in the parent project folder or run `python local_keys.py` from this directory. Paste the full provider key into each masked field. Save keys, then close the window. Blank fields preserve stored keys. Forget removes the local copy only. Revoke compromised keys with the provider.

Encrypted values live in the Git-ignored `.local-keys/` folder. Exclude that folder from archives and shared copies. Code running as this Windows user can decrypt them. The saved value takes precedence over the HF_KEY or ELEVENLABS_API_KEY environment variable. The scratch narrator remains offline.

Verified local tools

- `C:\Users\bento\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe`
- `C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe`

## Optional paid comparison

`python street.py plan` is offline. It fingerprints the two reference frames and the exact request. It shows the prompt and an approval code. The live path uses [Kling O3 first/last frame](https://open.higgsfield.ai/models/kling-video/o3/first-last-frame/api-reference) in standard mode, 10 seconds, no generated sound. The [REST workflow](https://open.higgsfield.ai/quick-start) uses signed uploads. Integration tests use simulated responses. The desktop checks verified upload-slot access and subscription read access. Billing and generation quality require a live test.

**Only after reviewing the frames and the current price**, save the Higgsfield key in the setup window described above. Keep it out of chat and Git. Run `python street.py submit --approve-paid PLAN_CODE` with the exact code from plan. This sends the two images and prompt to the provider and can incur charges. There is no automatic dollar cap or retry. Use `python street.py sync` to check once and download a completed job. An uncertain submission leaves a lock in `out/job.json`. Check the provider dashboard before starting anything else.

With a downloaded 10-second 16:9 `out/street.mp4`, run `python edit.py --variant` to create `out/Whiterun-variant.mp4`. The baseline movie stays untouched. Keep the source folder in the repository and keep generated media, credentials and provider state out of Git. Rebuild after moving the folder if the saved Blender output path still points to the original machine.

## Recheck the Unreal scene

Close this project in the editor first. To regenerate the interchange files after a Blender build and verify the saved map and sequence, run the following commands from the gate-study folder. The checker creates missing assets and leaves the saved map and sequence intact.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup out\Gate.blend --python-exit-code 1 -P export_gate.py
python unreal_check.py
```
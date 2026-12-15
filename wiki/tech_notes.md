# Production notes

Read [the shot list](../state/shot_list.json) and [set guide](set_desk.md) first. The current phase is macro set planning. The following notes describe earlier scene studies. No changes were published.

Run `python tools/whiterun.py` from the root to rebuild the viewer and vector plan. Requires the two early concept PNGs in pipeline/whiterun and the survey data, fourteen native PNGs in pipeline/entrance. The single-file viewer embeds all sixteen images. Source prompts live in [approach-prompts.md](approach-prompts.md). The photorealistic interpretation used only our Blender still as a reference. No game files were uploaded. Do not use the sparse image as a record of the vanilla game.

The main hall and temple share rounded XYZ coordinates with their exterior level-of-detail records. The castle bridge shares XY but differs by 17 game units in Z. Wall, temple and hall alignment support the plan registration. The road alignment between anchors, wall and camera remain proposals.

## Rebuilding the local study

From the repo root use system Python with NumPy, SciPy and OpenCV for the first two commands, then Blender 5.3. Save any hand edits under another name before rebuilding. Generated files are local and ignored.

```powershell
python tools/site_survey.py
python tools/fit_plots.py
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --python-exit-code 1 -P tools/whiterun_scene.py -- review
python tools/whiterun.py
```

The base master is read in memory. The survey checks 20 landmarks, verifies exterior cell seams, and uses 110 exterior cells for the slope screen. Only the exterior terrain is used. The city worldspace has local overrides, and some structures sit on artificial platforms. Smoothed terrain sampled at about 49 m spacing guides a new landscape with additional noise, terraces, bridge depressions and graded streets. The scene uses a 2 m grid, X east and Y north. The game point (16000, -10000, -4800) maps to the design origin. Horizontal and vertical factors are 0.055 and 0.032 respectively. This deliberate vertical compression changes slope estimates.

The curve from the road by the stables to the gate runs 681.8 m in plan and rises 39.3 m. The underlying road pieces have different pivots. See [the record checks and design elevations](../pipeline/survey/measurements.json). The two bridge decks require separate height treatment. The roof shapes, construction, ramp widths, mountain skyline and vegetation are original work. No game mesh or texture import occurred. The blend contains meshes grouped by feature or district and fourteen cameras. Press Numpad 0 for the active camera. Rendered shading shows the procedural materials. No movie has been scheduled.

## Landmark revision

The Blender builder now reads from pipeline/survey and writes to pipeline/entrance. Keep pipeline/survey and pipeline/fidelity as archives. Use `-- draft focus` in place of `-- review` for four low-resolution views. Both modes rebuild and replace the local blend. The gate is authored in tools/landmarks.py. Review the [landmark evidence](lore_bible.md) and [open issues by camera](../state/shot_list.json). Use the Blender images for proportions and the AI still for surface direction only.

The drawbridge uses the road station in land.npz. Reference points live in the city manifest. The gate and channel walls are in tools/landmarks.py. The stream in tools/watercourse.py is a sloping water mesh with ripples, rocks, localized foam and moving surface noise. Its displacement and current are illustrative. The scene covers the crossing, without simulating the entire drainage network.

In Blender, use rendered shading and play frames 1–241 for the surface motion. The viewer contains stills. Cameras 12 and 14 share their transform and lens. The builder hides the object named `Drawbridge | oak deck and chains` only for the camera 12 render and restores it afterward. Hide that object manually for a cutaway when working directly in Blender. Camera 13 looks beneath the intact deck.

The viewer calls tools/climb.py to compute the greatest 10 m rise along the last 50 m before the surveyed gate station. It tests both endpoints against every knot of the piecewise linear design profile. The current 19.6% grade is a reason to compare unloading sites. Historical cart capacity and the practical limits of the climb are unverified.

## Reference survey

Skyrim SE, its base master and both mesh archives are present. The first survey read selected placement metadata from Skyrim.esm in memory. It did not extract meshes or textures. No update or mod overrides were applied. The before and after drawbridge records share an origin. Use one bridge in the plan. The main gate door differs slightly across worldspaces. Use the wall origin as a cross-check and verify rotation and scale with additional landmarks before registration.

Next, survey the approach from several fixed views, with road edges, elevation and sightlines. Verify the geometry around the stables, bridge and gate, including the ground between them. Check distances against known dimensions before assuming any game-unit conversion. Keep raw reference files local. For the current [market block](market_block.md), SSE-BSA and the PyNifly reader now work locally with Blender's Python 3.13. The standalone Blender add-on and NifCity batch import have not been tested. The [NifCity description](https://www.nexusmods.com/skyrimspecialedition/mods/149772?tab=description) remains a lead for broader surveys.

## Visual test

Use a new scene. Match the road-level view, horizon, roof silhouettes and terrain first. Use original high-detail architecture and materials. Check believable construction, drainage, road wear, lighting and atmospheric depth in one full-resolution still before motion. Favor native UE rendering for stable architecture. Use aligned camera cuts, graphic routes, timed building reveals, sectional diagrams and moving light to explain change without people. Test the view with all graphics disabled.

Working media stays under the ignored pipeline/ folder. Keep any reference scene separate from production files. Record future asset provenance and usage terms. The current JSON records intent and status. The old pilot scripts do not read it and should remain idle.

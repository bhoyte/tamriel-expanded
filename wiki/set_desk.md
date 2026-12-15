# Whiterun as a standing film set

[Open the set desk](../pipeline/set/Whiterun-Set.html) · [Registry](../production/whiterun.json) · [Human scale](human_scale.md) · [Survey](city_survey.md)

## Start here

For street episodes, open the [architecture guide](architecture.md) and [tile inventory](../pipeline/set/art/facade/Architecture.html) first. Choose **Market and working streets** for the matched camera set. The local copy option makes selected street objects editable.

1. Choose **Whiterun from afar**. The desk uses reference surfaces. Open [Citywide architecture](../pipeline/set/art/Whiterun-Wide.html) to compare both aerials with the shared draft. See the [review notes](skyline.md) for changes in camera projection and which work copies include the art.
2. Select **Through the gate**. Camera checkboxes include frames. Camera names preview one frame and highlight its sampled tiles in gold. Click **Episode** to see the combined requirements. Choose G08 at the market and H08 at the inn. Both occupy substantial parts of the market shot.
3. **Isolate frame** starts a single-shot draft with just that camera. It retains a separate full episode draft. Select the west gate for one close tile and eight adjoining tiles to inspect. Only build the parts of those neighbors that can contribute to the shot. Pin any additional reflected, shaded or reverse-angle surfaces. Choose **Auto** to clear a pin.
4. Add director notes, then **Build brief** to copy the handoff or save Markdown. **Save plan** writes a portable JSON selection. Local browser drafts are convenient and can disappear when switching browsers or paths. Load the JSON to resume. A plan records choices, never a completed review.
5. Use the matching work copy below. For a custom plan create a fresh copy with the command below. The two-digit row and column letter are the same in the map, brief, coverage file and Blender Outliner.

| Starting job | Blender work copy | Brief | Requested coverage |
| --- | --- | --- | --- |
| Market and working streets | [Street 05](../pipeline/set/work/WR-market-street-05/WR-market-street-05.blend) | [Market brief](../pipeline/set/work/WR-market-street-05/brief.md) | Current shared library and six editable tiles |
| Roads and water | [Flow 04](../pipeline/set/work/WR-flow-04/WR-flow-04.blend) | [Water brief](../pipeline/set/work/WR-flow-04/brief.md) | Previous library, [street plan and review](water_stair.md) |
| Western approach | [West 03](../pipeline/set/work/WR-west-03/WR-west-03.blend) | [Freight brief](../pipeline/set/work/WR-west-03/brief.md) | Previous library, [five comparison views](west_approach.md) |
| Earlier city envelope | [Weather 02](../pipeline/set/work/WR-weather-02/WR-weather-02.blend) | [Wide brief](../pipeline/set/work/WR-weather-02/brief.md) | SW and SE with [weathered summit](dragonsreach_weather.md) |
| Delivery episode | [Freight 01](../pipeline/set/work/WR-freight-01/WR-freight-01.blend) | [Freight brief](../pipeline/set/work/WR-freight-01/brief.md) | 3 close, 22 frontage, 96 skyline only |
| One gate view | [Gate 01](../pipeline/set/work/WR-gate-01/WR-gate-01.blend) | [Gate brief](../pipeline/set/work/WR-gate-01/brief.md) | D08 close, eight neighbors for edge checks |
| One market view | [Market 01](../pipeline/set/work/WR-market-01/WR-market-01.blend) | [Market brief](../pipeline/set/work/WR-market-01/brief.md) | G08 close, ten frontages and one skyline tile |

## How to spend the first art pass

**Whole city.** Preserve the original terrain, landmark envelopes and intervals. Agree on a wide lens pair, time of day and test resolution. Establish summit, stepped walls, waterways, roof rhythm and landscape depth first. Use original low-cost roof and wall assemblies, eaves, chimney groups and tree masses. Vary roofs by use and district. Retain public courts and working gaps. Test the two wides in silhouette, then in daylight at delivery size. Flag exposed plot backs, disconnected paths and repetition. Check the outer landscape past the board edges. No detailed interiors in this pass.

**First connected location.** Start at D10, follow the turn and crossing at D07, enter D08 and climb toward G08. Check the sequence against the approach survey. The gate angle alone can go to camera once that frame and its full move pass, even if the citywide pass is in progress. Complete visible wall returns, roof shapes, recesses, reflected surfaces, shadows and the far end of the street. Test transfer space, drainage and access before filling gaps. Confirm the scale with the gate and a familiar home before committing modular dimensions.

**Close work.** Spend detail on the element that explains the episode. At the gate that might be the pedestrian entrance, threshold and masonry courses. At the market it might be the distance from a delivery stop to storage. Reuse the same original construction kit across shots. Test the final lens, focus, weather, movement, reverse, shadow and reflection paths. Keep people out. Review every affected wide again. The planning tool cannot certify a frame.

## Where changes live

- [Whiterun-Set.blend](../pipeline/set/Whiterun-Set.blend) is a clean starting file with a relative link to [Reference-WR-01.blend](../pipeline/set/Reference-WR-01.blend). Keep the folder together. The survey layer is a tiled upper surface sampled every two survey units. It fills underpasses, canopies and doorways. Use the measured street previews in the desk for those references. Hide replaced REF objects before review. These files contain no imported game mesh objects, textures, actors or production materials.
- In Blender use solid view. Enable overlays for anchor labels. Frames switch cameras, with only the selected frames on a shot copy. Use **03 | Local work by tile**. Red requests close work, yellow requests frontage, blue requests skyline. In a work copy read the **EPISODE BRIEF** text block. Work outside tile seams when a single building crosses them. Give that assembly one owner and record adjacent dependencies.
- Keep shared original collections in a dedicated local Blender library under `pipeline/set/`. Give collections unique versioned names and world coordinates. After review add a record such as `{"path":"pipeline/set/art/Roofs-v01.blend","collection":"WR.Roofs.v01"}` to `shared_layers` in the registry. New work copies link those collections under **04 | Shared skyline and routes**. Existing copies stay pinned. An episode file is a snapshot. Do not promote experiments automatically or link a whole episode back into the master.
- Record completed work under `production` keyed by tile in the registry. An example of the shape is `"D08":{"level":2,"views":["SW","SE","GATE"],"evidence":"pipeline/set/review/your-review.md"}`. Record actual viewed frames, build version, notes, unresolved edges and evidence in the local review. Leave a tile at the lower level if work is only partial. If the camera changes, check it again. A new angle requests review even on a high-detail tile. Rebuild the desk to reflect the record.
- The original survey uses one Blender unit per atlas coordinate, east X and north Y. The survey datum is game XYZ (16000, −10000, −4800). One survey unit is 1/0.055 game units. For a trial world multiplier M, one survey unit represents M × 2.10 / 9.70 design metres. A 2.10 m door therefore spans 9.70 / M survey units. M remains open. The street depth cameras use M = 1. Reset eye height relative to the ground before shooting at another scale. Never deform the hill to achieve density.

## Agent handoff

From the project root with Node, system Python, NumPy, SciPy, OpenCV and Blender 5.3 installed, use the commands below. The first three are read-only. Substitute the actual JSON file path and an unused work name when creating a new job.

```powershell
node tools/set_plan.js list
node tools/set_plan.js freight
node tools/set_plan.js single --json
python tools/set_copy.py "C:\path\to\WR-freight.json" freight-02
python tools/set_desk.py
python tools/check_set.py
```

The work-copy command also takes a preset in place of the JSON path. It refuses existing folders. It writes plan.json, brief.md, scope.json and the Blender work file together. Use the saved plan to regenerate the brief with the latest registry. Names, notes, camera targets, routes, review records and presets live in the registry. For geometry, cameras or anchor changes, increment the revision and regenerate coverage with `python tools/set_desk.py --index` in a separate staging folder or checkout. Keep older libraries available to their work copies. `tools/set_blender.py` is a one-time bootstrap for an empty set directory after indexing, never a routine update.

## Coverage assumptions

The board spans −200 to 900 on both survey axes. A01 is northwest. Six perspective depth buffers and two projected aerial surfaces use 864 × 486 samples. The desk assigns the closest sample to its world tile. A street target and explicit close choices require close work. The surrounding eight tiles, route stops and any street-view tile covering at least 2,100 pixels get a frontage check. Other visible cells get skyline coverage. A full episode carries the whole city baseline. Single-shot mode omits untouched cells. These are editable planning heuristics. A tile requirement covers the visible contribution of that tile. A narrow but important spire or a shadow cast from offscreen may need a manual pin.

The routes list narrative dependencies. No connected cart road, watercourse, supply estimate or housing capacity is inferred. All media and work files remain local under pipeline. No paid generation or publication.

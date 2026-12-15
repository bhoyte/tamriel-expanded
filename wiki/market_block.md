# Market terrace · December 13, 2026

[Interactive comparison](../pipeline/urban/Market-Block.html) · [Editable original model](../pipeline/urban/Market-pair.blend) · [Earlier atlas](../pipeline/urban/Whiterun-Atlas.html)

## What the new survey changed

The earlier land-only screen missed the built platforms. At the three north sites immediately west of the market, the median sampled road or base surface lies 7.06, 7.38 and 5.95 design metres above the old proposed shop floor. These are medians over each footprint. The atlas reported the maximum absolute gap to terrain, a different quantity. Keep the atlas as a dated baseline.

The measured road and navigation heights at the 26 proposed connections differ by at most 0.79 design metres. That agreement at the road says little about ground at the rear. Five of the old footprints intersect the projected gate or surveyed buildings at one or more samples. Atlas indices 3, 483, 484, 485 and 524 require review. This test includes eaves and porches and omits unmeasured objects.

## Proposal

Place two 8.5 by 11.5 m shops on a shared high walk, with their first upper floors accessible from the rear court. Each shop and stockroom takes the ground level. Allow one home on each upper storey, with roughly 76 m² usable per floor at the earlier 78% assumption. Do not count the loft. Internal stairs and partition layouts remain untested. These are original design dimensions in the expanded frame. The extracted architecture supplies site measurements only.

The front threshold is 82.9 and the rear is 86.2. At E409 and E419 the diagram shows both original ground and rendered surface along a northward cut. Cutting into the bench requires retaining walls and drainage. The stair occupies the east opening. At 48 risers to the shop walk and another 20 to the back court, carrying heavy goods from the road would impose a serious cost. Test an upper delivery lane or use the high shops for light goods. The channel is schematic and its discharge point remains unverified.

The local 51 m road strip runs at a proposed 8.2% longitudinal grade. The 1,339 half-metre samples all have both mesh and navigation coverage, with 0.13 m median absolute difference and 0.69 m maximum. The proposal would regrade by up to 1.57 m. The Blender cutaway shows a shorter portion of this route. Transitions to the wider street, cart turning and grade feasibility remain open.

| Earlier plots | Original allowance | Revision |
| --- | ---: | ---: |
| 9, 10 and 11 | 12 homes | 4 homes |
| 13, 14 and 461 | 11 homes | Held for road review |

The six plots lose 19 counted homes under this alternative. Do not subtract them from the ground-screened scenario, which already excluded the trade road. Keep citywide numbers frozen pending road tie-ins, relocation, eaves checks and a count of existing residential buildings.

## Measurement method

- Read the local base master without load-order overrides. Use the [xEdit Skyrim record definition](https://github.com/TES5Edit/TES5Edit/blob/dev-4.1.6/Core/wbDefinitionsTES5.pas#L5262-L5300) for version 12 navigation geometry. This uses the documented layout directly. No plugin editing or load-order changes. Navigation triangles provide independent height evidence, with no filtering for gameplay flags or proof of cart access.
- Use [SSE-BSA](https://github.com/Cutleast/sse-bsa) to read selected archive members and [PyNifly](https://github.com/BadDogSkyrim/PyNifly/releases/tag/V30.4.0) to inspect the shapes. A temporary NIF in the ignored tools directory is removed after each read. Keep only local height samples and aggregate results. The 22 selections include the intact market stall and Grey-Mane house as assumed conditional variants. A full city import is unnecessary to answer this block question.
- Apply each reference's world transform with nested shape transforms. The WRDrunkenHuntsmanBase root and placement both contain the same yaw. Applying both gave a median absolute discrepancy of 2.43 design metres with navigation where they overlapped. Replacing the root with the placement gave 0.35 m across its revised overlap. This informed the transform choice for this sample. Check tilted references and other model families separately before extending it.
- Intersect vertical lines with model triangles at 0.5 m spacing and retain the highest hit per object. Keep road and base hits separate from building envelopes. Navigation and surface heights may diverge near stacked geometry, cliffs and props. Samples outside the grid or without a hit cannot establish absence. The original mixed city/exterior land grid remains the lower reference. The scale of 0.055 m per unit is a design convention. Calibrate thresholds and door sizes independently before making real-world claims.
- The Blender block is built entirely from original primitives. It contains no NIF imports or extracted materials. Its colors, framing, pitch, stairs and masonry illustrate a spatial hypothesis. Use the two cameras for critique only. Photorealism and shot approval remain open.

## Local reproduction

The ignored pipeline/modtools folder holds the PyNifly 30.4.0 release, unpacked as io_scene_nifly. Its zip SHA-256 is `7156102c73009c6e0199664892498e8b264aa0f48e96f60a7e10a29f81068d14`. The libs subdirectory contains Python 3.13 wheels for sse-bsa 1.1.0, lz4 4.4.5 and virtual-glob 0.2.0. No installed add-on is required. Set WHITERUN_BLENDER_PYTHON if Blender's bundled Python is elsewhere.

With the earlier terrace outputs present, run these commands from the project root. The Blender script regenerates just the two study views and their editable scene. Preserve manual edits in a separate file.

```powershell
python tools/market_survey.py
python tools/market_block.py
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --python-exit-code 1 -P tools/market_pair.py
python tools/check_market.py
python tools/check_terraces.py
```

Keep the viewer and its two adjacent PNG files together under pipeline/urban. Keep raw game data out of shared artifacts. Recheck reported numbers in state/urban_plan.json when changing the design.

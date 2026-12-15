# The western approach

**December 13, 2026 · West03** · [Compare five views](../pipeline/set/art/west/West-Approach.html) · [Art file](../pipeline/set/art/Whiterun-West03.blend) · [Linked freight workfile](../pipeline/set/work/WR-west-03/WR-west-03.blend)

Use **West face** to compare with [the director’s screenshot](../pipeline/whiterun/Sky_Whiterun.jpg). Select **Earlier set** to compare with Weather02 under identical west daylight. Select **Trace route** and move the slider over [the map](../pipeline/whiterun/whiterunpls.jpg). The earlier wide pass used two short curtains, invented galleries and a ground texture to carry most of the approach. Its cameras and files remain available.

## Evidence and reconstruction

- The [mesh survey](city_survey.md) supplies the land, placements and rock projections. Private PyNifly and sse-bsa measurements give three aperture intervals, the upper wall contour and the two deck levels. The 44 overlapping rock projections inform the shelf and ridges. The individual crags, ruined courses, scaffold spans and structural supports are interpretations.
- Preserve the double turn. The first portal opens north to the lower wooden bridge. The road turns east around a rocky spine, turns south over the drawbridge, then turns east to the main gate. The [lowered bridge](../pipeline/whiterun/Whiterun_Drawbridge.jpg) and [missing deck](../pipeline/whiterun/Whiterun_Drawbridge_Missing.jpg) constrain the transverse channel. The water surface and its path beyond the outlet are inferred. Both crossings are static.
- The exterior lens is fitted from 13 approximate landmark correspondences with a median fitting residual of 11.3 pixels at 1920 × 1080. This is an in-sample camera estimate. It does not measure the accuracy of the new model. The map is translated and uniformly scaled at the west gate. The close references have different cameras. The expanded city, Gildergreen and artificial background ranges remain visible.
- Use [the scale decision](human_scale.md). The trial keeps the survey at 0.055 per game unit on all axes, equivalent to about 4.62 times the door calibration. It treats one survey unit as one design metre. The upper portal spans 35 units, with an inset 2.10 high pedestrian door, 0.34 masonry courses, side stair rises up to 0.173 and individual deck planks. All are design assumptions. The gate and local openings retain their relative scale. The inner city threshold still needs a section through the closed doors.

| Point | Trial height above survey datum |
| --- | ---: |
| Outer arch | 14.60 |
| First wooden deck | 28.05 |
| High turn | 50.40 |
| Drawbridge deck | 49.05 |
| Outer main door | 66.00 |

The drawbridge pivot at 54.89 would introduce a false hump in the road. The exterior gate pivot at 70.40 also sits above the sill. [Proposed route](../pipeline/set/art/west/survey.json) and [assembled scene checks](../pipeline/set/art/west/West03-section.json) are separate. Over 687.37 units in plan, the check samples stations 25 through 685 at one-unit intervals, casting down from 4.5 above design height. All 661 readings fall within 0.67 of the proposed surface at reported precision. Rays below the two decks hit water at 22.30 and 35.12. This is a set continuity test. It leaves vehicle clearance, gradients, drainage, dry access and the worldspace seam unresolved.

## Housing and next review

The [reservation list](../pipeline/set/art/west/West03-plots.json) removes 13 proposed outer buildings in the approach corridor. This is a conservative scenery reservation. Individual collisions have not been proved for each plot. Use [the revised ledger](../pipeline/set/art/West03-floors.json) with the original plot list minus those zero-based IDs. Gross outer floor area falls by 2,577.9 to 40,858.1 trial square metres. With the existing assumptions for 2,000 outside residents and 422 dwellings, the required residential share rises from 62.3% to 66.2%. Inner totals remain unchanged. Ten thousand is a scenario.

Check the broken peaks of the long wall and cliff shoulders against a side angle. The low wall tops, blocky road shoulders, dark gate stairs, scaffold supports, stream joins and distant mountains still give away the draft. Check lateral clearances and the water path before investing in further material or motion work.

## Local rebuild

1. Use Blender 5.3’s bundled Python to run `tools/west_sections.py` with the local Skyrim SE Data directory as its only argument. It needs the existing local readers. Temporary inputs are removed. Then run `python tools/west_measure.py` with the project Python.
2. Load the original Weather02 scene in background Blender with auto-execution disabled and run `-P tools/west_build.py -- West03`. Use a fresh West tag for a new variant. The scene keeps the local reference link and the packed surface inputs.
3. Open that derivative in background Blender and run `-P tools/check_west.py`. Render with `-P tools/sky_render.py -- west/West03 1920 12 EXTERIOR THRESHOLD CIRCUIT PLATE CROSSING`. For the before frames use Weather02 with `-P tools/west_views.py` before the render script, prefix `west/Before` and 8 samples. Run the two jobs sequentially to fit GPU memory.
4. Run `python tools/west_review.py`, `python tools/set_desk.py` and `python tools/check_set.py`. Update revision names together when promoting a new study. [Flow04](water_stair.md) now carries the western approach forward in new work copies. No shot has been approved or distributed.

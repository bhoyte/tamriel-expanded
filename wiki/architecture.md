# Whiterun in timber and stone

December 14, 2026 · Craft05 · Exterior architecture review

[Compare the twelve views](../pipeline/set/art/facade/Architecture.html) · [Open the editable set](../pipeline/set/work/WR-craft-05/WR-craft-05.blend) · [Shared library](../pipeline/set/art/Whiterun-Craft05.blend) · [Earlier streets](street_book.md) · [Route plan](water_stair.md)

## Start an episode

Use frames 1–3 to check Breezehome, Warmaiden’s and the Bannered Mare. Frame 5 looks uphill. Frames 11–12 show the district and skyline. Each comparison holds the lens and position. The new pass turns the sun and lifts exposure to reveal the north-facing timber. The supplied photographs beside each view have independent viewpoints.

Pick a view, then **Explore tile**. Filter by name, lot number, front door, side door, rear door or **check slope**. The second selector jumps straight to flagged landings across the city, steepest first. Each house lists its centre, entry coordinates and sill elevation in trial metres. Save the brief or object data for the episode. The work copy contains 141 local objects across nine tiles. Editing a house now changes the complete shell. Other tiles, the hill and the routes stay linked.

For a fresh work copy use a new slug. Keep both halves of the workshop (E08 and E09) and Breezehome (F08 and F09) together. The viewer pairs these automatically. Use the G08 square with H08 for the inn. F05 holds the Hall of the Dead.

```powershell
python tools/street_book.py F08
python tools/set_copy.py streets hearth-close --street F08 F09
```

## What changed

Street05 supplies the surveyed placement, the primary roof targets, the existing terraces and the locked Flow04 roads and waterways. The 17 landmark compounds retain their broad envelopes. Lower wall plates, secondary roofs, projecting timber bays and smaller openings break up the elevations. The 433 infill houses retain their surveyed ridge targets. The gate, Gildergreen, Skyforge and Dragonsreach remain in place. The new door leaves use 2.085 m boards. Ordinary openings use a 1.12 m leaf width and the larger Breezehome and workshop entrances use 1.66 m. The stepped flights there rise about 0.14 to 0.17 m per tread. Usable attic area and headroom must be remeasured before the 10,000-resident scenario can draw any capacity from this work.

| Supplied reference | Interpretation |
| --- | --- |
| Breezerhome.jpg | A steep framed gable over a diamond-panelled door. The steps run between planted stone cheeks. |
| Whiterunblacksmith.jpg | A lower shingled work canopy meets a tall entrance gable. A clear central bay leads through the work yard. |
| Whiterun_Skyrim_Market.png | Overlapping shop roofs, braced projecting rooms, small paired lights and some closed shutters. Three roof projections divide the enlarged inn. |
| WhiterunHallofDead.jpg and the Wind District views | Darker roof, exposed timber, truss details and a high circular opening. |

The last market arch ends in a braced masonry return. Flush paving covers an old exposed lane margin. The low retaining wall follows the bend. Four frames carry over from Craft04 because the changed bank lies outside the view of PORCH, SMITHSHOP, ALEHOUSE and WINDHALL. The inn terrace has masonry returns and the raised southern lane has a footing. These are local changes. A close camera can still pick out abrupt earth joints, repeating wall modules, simple planting and unfinished rear elevations.

## What the checks cover

The [entry report](../pipeline/set/art/facade/Craft05-doors.json) records 18,186 downward probes and 1,299 door rays after reopening the file. All 433 local approaches pass, including 207 previously deferred. There are 287 front, 124 side and 22 rear entrances relative to the previous lot axes. Side and rear entrances need a continuous path back to the lane. Check that path in both directions, particularly where a neighbouring court or grade change constrains access.

Each approach uses three tracks 0.405 m either side of centre and at centre, from 0.43 m outside the door through 0.28 m past the apron. Check the first sample against the sill within 0.074 m and successive rises within 0.217 m. Cross fall through the first eleven readings must stay within 0.24 m. The planner flags 42 with over 0.12 m of fall for close work. These tolerances are production screens. They establish neither accessibility nor interior circulation.

Lot 084 required clearing 39 loose rock components near the summit. Lots 318 and 433 take alternate doorway sites. Lot 424 has a shorter apron and needs the space just beyond its outer edge checked. Separate three-track stair checks cover 1,368 samples across the three featured approaches. They caught a centre post in the smithy and an uneven last drop at Breezehome. Both were corrected.

The [street report](../pipeline/set/art/street/Craft05-check.json) checks 6,436 samples plus 68 added parcels. The [inherited checks](../pipeline/set/art/water/Craft05-check.json) cover 6,078 surface probes and 12 water locations. Preserve these reservations. Verify unseen intersections, sill joins, door swings, shadows and drainage on each filming route.

## Rebuild locally

Use Blender in background mode with factory startup, automatic execution disabled and Python exit code 1. Keep the previous libraries. Use a fresh Craft revision for new work. All working data stays in pipeline.

1. Run tools/facade_survey.py against Whiterun-Street05.blend. The candidates are derived from its grouped meshes and floor ledger.
2. Run tools/facade_build.py against the same input with the new tag after --. It loads facade_bays.py and facade_views.py. For the eight original comparison angles, run facade_views.py before sky_render.py on Street05 in one session. The four remaining original frames live in the street folder.
3. Run tools/check_facade.py on the saved derivative. It includes facade_steps.py, check_street.py and check_water.py. Render with tools/sky_render.py using facade/TAG, 1600, 8 and the ordered camera keys in production/facade_views.json.
4. Update production/whiterun.json and state. Run tools/set_desk.py, prepare a fresh work copy, then run tools/street_book.py without a tile and tools/check_street_book.py. Keep old work copies attached to their original libraries.


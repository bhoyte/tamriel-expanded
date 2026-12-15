# Whiterun | The water stair

December 14, 2026 · Flow04 · Private structural review

[Compare the frames and test a footprint](../pipeline/set/art/water/Water-Stair.html) · [Vertical composition](../pipeline/set/art/water/Flow04-WATERSTAIR.png) · [Art scene](../pipeline/set/art/Whiterun-Flow04.blend) · [Episode work copy](../pipeline/set/work/WR-flow-04/WR-flow-04.blend)

## What to preserve

Flow04 builds on [West03](west_approach.md). Use the registered valley and city axes. Keep the original approach, the west gate turn, the market, the Gildergreen, Jorrvaskr and Dragonsreach in place. The survey uses one scale across XYZ. One survey unit represents one design metre in this trial, about 4.62 times the earlier human calibration. The city scale is still a design choice. Everyday risers, rails and lamps use human dimensions.

The local district plan and the earlier survey establish the street pattern and relative positions. The supplied lower pond images guide the angled stair, three arched outlets and divided falls. The high court image guides the sunken basins and covered crossing. The Skyforge image guides the eagle silhouette and fire. See the source names in [the manifest](../state/city_manifest.json). These are independent views. The steps, cuts, pool levels, inferred connections, cliff shapes, carvings and new lanes are our reconstruction.

## Placing a building

1. Open the street plan in the viewer. Choose a lane, toggle the water and roads, and click to try a pad. Arrow keys nudge the pad. The crosses identify draft plots held open. The viewer uses the same reservation grid as the command line.
2. For a custom pad run `python tools/route_check.py 485 456 8 12 --angle 0`. Inputs are east, north, width, depth and counterclockwise degrees. This example sits on the crossing and reports both layers. A clear result only screens the street and water corridors. Check neighbours, overhangs, actual terrain, pedestrian access, drainage, daylight and sightlines separately.
3. Read [the route lock](../production/whiterun_routes.json) and local [plan](../pipeline/set/art/water/plan.json). The original 35 street traces retain the existing smoothing. The 11 valley routes and western approach remain registered. Four new through lanes and four rear spurs use a trial width of 3.2. These are pedestrian and service links. No freight clearance has been established.
4. The one-unit grid in `pipeline/set/art/water/reserve.npz` is indexed north then east relative to its XY origin. Road is bit 1, water bit 2. A combined value of 3 marks an overlap in plan, including bridges. The grid protects proposed corridors even where the finished surface or conduit is missing. Use the union of the two exclusion lists in the manifest with the original zero-based plot array.

The [placement check](../pipeline/set/art/water/placement.json) flagged four draft houses on the Jorrvaskr stair and two on the outer approach. Flow04 removes these six from the shared scene and [floor ledger](../pipeline/set/art/Flow04-floors.json), keeping 231 inner and 202 outer draft pads. The 14 mixed compounds and three public envelopes are separate. Removing 1,279.5 gross trial square metres raises the required residential share to 59.9% inside and 66.9% outside under the earlier assumptions. Capacity for 10,000 remains unproved.

## Following the climb

| Section | Start → finish | Steps | Flights |
| --- | --- | ---: | ---: |
| Market to Wind District | 76.7 → 98.7 | 128 | 8 |
| Gildergreen to lower crossing | 98.7 → 121 | 128 | 8 |
| North above the pond | 121 → 131.6 | 60 | 3 |
| East above the outlets | 131.6 → 146.6 | 85 | 5 |
| Diagonal to high bridge | 146.6 → 167.88 | 120 | 6 |
| Side route to the hall | 98.7 → 122 | 135 | 9 |
| East ledge to Skyforge | 127 → 146.7 | 114 | 6 |

The main ascent uses 521 steps and two large turning platforms above the pond. The last 265 steps rise 46.88 units in 14 flights. The high bridge ends on a short grade up to the threshold. A separate pair of service stairs descends from the forecourt towards the upper pools. The earlier survey samples and the designed surfaces are distinct.

Water sits at 157.14 on either side of the covered bridge and at 117.91 below the falls. Look for the three mouths under the traverse, two east falls, split west channel, twin lower runs, four crossings at the tree and the separate west canal. The exterior drawbridge still has water beneath it. The ribbons and foam are static geometry. Sources, concealed passages, flow rates, downstream outfalls and connections between separate reaches remain hypotheses.

The east path climbs beside Jorrvaskr. Use UPLAND for the relationship between hall and forge, CARVING for the relief and RIDGELINE for the skyline. The full Gildergreen still screens the forge in EXTERIOR. Do not shrink the tree for that shot.


## Verification and next pass

[Assembled scene checks](../pipeline/set/art/water/Flow04-check.json) cover 6,078 surface probes along 40 sampled paths. These include three lines per main stair, both walks around the Gildergreen, landings, the last bridge joint, the east path, western gate segment and all eight new lane centre lines. Twelve probes sample the water corridors, including decks. Seven camera tests check that the eagle and hearth targets fall inside the frame and the first visible object belongs to the forge. The Gildergreen envelope remains 118.3 × 123.6 × 80.58.

The next structural check is a continuous camera walk with a width and overhead clearance sweep. Verify the market connection, access to the service stairs, cliff seams, banks and conduit routes before motion or material work. Close views still expose faceted rocks, abrupt channel edges and simplified stonework. Keep the 10,000-resident case provisional. No production tile receives automatic approval.

## Rebuild locally

1. Keep the city survey, registered West03 scene, its ledger, terrain grids and reference images under the private pipeline directory. Run `python tools/water_plan.py` and `python tools/route_check.py`. The lock checks the original street file, plan and reservation digest. Use `python tools/water_plan.py --propose` for a separate lane search. It only writes proposals. Review and version any deliberate route edits before replacing the digest.
2. In background Blender 5.3, use factory startup, disabled auto-execution and Python exit code 1. Load the West03 art scene with `-P tools/water_build.py -- Flow04`. Use a fresh tag for another iteration. Reopen the new scene with `-P tools/check_water.py`. Inspect the JSON and compare it with the ledger. The extra geometry lives under **08 | Survey streets and water**. Preserve the input files.
3. With the new scene open in background Blender, render `-P tools/sky_render.py -- water/Flow04 1920 12 SWITCHBACK WEIR CARVING UPLAND RIDGELINE COURTYARD MARKETWAY LANES NETWORK`. For the 9:16 frame run `-P tools/water_portrait.py -P tools/sky_render.py -- water/Flow04 1920 20 WATERSTAIR`. This adds a render-session camera only. Generate matched views from West03 with `-P tools/water_views.py -P tools/sky_render.py -- water/West03 1920 8 WEIR UPLAND LANES NETWORK`. Run jobs sequentially.
4. Run `python tools/water_review.py`, `python tools/set_desk.py`, `python tools/check_set.py`, `python tools/check_city.py` and `python tools/check_scale.py`. When promoting a new revision, update the review scripts and registry together. Use `python tools/set_copy.py water new-name` for a fresh linked workfile. The set desk still uses survey coverage for episode planning. The extra review cameras live in the art scene, separate from episode cameras.


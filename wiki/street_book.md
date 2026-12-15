# Whiterun | The street book

December 14, 2026 · Street05 · Structural scenery

[Compare twelve views and find a tile](../pipeline/set/art/street/Street-Book.html) · [Editable market episode](../pipeline/set/work/WR-market-street-05/WR-market-street-05.blend) · [Shared art library](../pipeline/set/art/Whiterun-Street05.blend) · [Water and roads](water_stair.md)

For current episodes use [Craft05 and its paired tiles](architecture.md). The notes below describe the archived Street05 build.

## Starting from the earlier build

1. Open the street book. Click a tile or choose its ID. Check its named anchors, adjoining tiles, street inventory and survey cameras. Save the Markdown brief for planning and the JSON for object coordinates. The tile of a long object is its ownership key. Its geometry can extend into a neighbour.
2. In the [set desk](../pipeline/set/Whiterun-Set.html), choose **Market and working streets** for the walking route or select the appropriate episode. Save any custom plan. Survey coverage is still based on WR-01. Street cameras require their own coverage review.
3. For a new local copy, run `python tools/set_copy.py streets episode-shop-01 --street F08 G08 H08`. Substitute a fresh slug, selected tiles and optionally a saved plan path for the preset. Leave off the street option to keep all street objects linked. For a quick inventory use `python tools/street_book.py G08`. The script also accepts other tile IDs or Fringe.
4. The workfile stores the requested street meshes under **03 | Local work by tile**. They have local origins and editable geometry. Their materials remain shared. The matching linked street collections are excluded to avoid double rendering. The linked terrain and older architecture remain under **04 | Shared skyline and routes**. Local copies capture the current street revision. They will not pick up future street geometry changes on those tiles. Use the saved source_object property for matching.
5. The generated folder also contains street.json, scope.json, plan.json and brief.md. Work under a fresh name and preserve the source art library. Keep the set and survey private. Confirm new pads with `python tools/route_check.py 485 456 8 12 --angle 0` using your survey coordinates. Respect the existing route lock.

The prepared episode has 91 locally editable objects across E08, F08, G08, H08, F07 and D10. Frames 1 through 12 are the street lenses. Use frame 1 for the bank arcade, 2 for the well, 3 for the gate road, 4 for the inn, 5 for the market overhead, 6 for Breezehome, 7 for the workshop, 8 for the courts and 9 for the outer transfer yard. Frames 10–12 show the plan, lower city and skyline. Four survey cameras follow. The street book uses the same lenses in editorial order.

## What changed

The registered axes, equal XYZ scale, existing route plan, landmark roof positions, tree envelope, Skyforge and summit remain inherited from Flow04. One survey unit is one design metre in the trial. Keep fittings human-sized. The ordinary door leaf is about 1.23 wide and 2.06 high. The 7.50 rise to the inn uses 45 steps in three flights, each riser about 0.167 high. Receiving doors face the lower square. How goods reach the kitchen or lodging floors remains open.

The supplied market image guided the blue and cream awnings, open well and three stall groups. The Plains, Wind, smithy and Breezehome images guided roof rhythm, timber bays and thresholds. The arcade, loading arrangements, yards and additional buildings are proposals. The scene has no people. The ten arcade bays include six trading counters and four storage or receiving bays. Four further receiving doors sit below the inn.

| New sites | Inside | Outside |
| --- | ---: | ---: |
| Small shops and workshops | 11 | 25 |
| Lodging and tenement shells | 2 | 7 |
| Walled work and garden courts | 6 | 5 |
| Covered stores | 9 | 3 |

These 68 pads occupy about 3,717 trial square metres including aprons. Pad area does not measure usable floor area. The 10,000-person scenario still uses the separate Flow04 floor sensitivity. The earlier 433 draft buildings have individual frontage objects, including 56 beyond the tile grid grouped under Fringe. The 226 short entrance aprons passed a local fit screen. The other 207 are unresolved at the threshold. Thirteen landmark compounds have additional framing. The total of 535 objects includes goods, site work and assemblies. It is not a building count.

## Read the checks

[Street probes](../pipeline/set/art/street/Street05-check.json) · [Inherited checks](../pipeline/set/art/water/Street05-check.json) · [New sites](../pipeline/set/art/street/sites.json) · [Object registry](../pipeline/set/art/street/Street05-index.json)

The assembled scene passed 6,436 downward probes on 15 lines. These cover the shopping street east of the canal from east 231 to 463, a path around the well towards the market stair, the inn stair and the four delivery thresholds. Horizontal rays also reached the door panels. All 68 pad entrances were sampled separately at 0.22-unit spacing. The largest adjacent height difference was 0.307 against a 0.32 screening threshold. The 6,078 prior checks still pass. These tolerances detect large discontinuities. They do not certify accessible routes, stair compliance, headroom, freight movement, full-width clearance or unseen foundation joins.

Prioritize the unfinished retaining returns alongside the inn, the transition from the covered bays to the road, older upper windows and the service side of the workshop. The loading doors are facade geometry. Resolve basement and kitchen connections only when needed. Work on the adjacent tile edges before close shots. No tile has been approved for filming.

## Rebuild

Use Blender 5.3 in background mode with factory startup, disabled auto-execution and Python exit code 1. Keep outputs in the private pipeline. Never overwrite a reviewed library.

1. Load Flow04 and run `-P tools/street_scan.py` for the ground and roof sample. The scan omits the earlier market prop mesh. The planner separately protects both stable sites. Then run `python tools/street_plan.py` with project Python. It fits candidate pads along the road normals, checking the existing roof projections, reservations, approach grades and neighbouring pads.
2. Load Flow04 again with `-P tools/street_build.py -- Street05` using a fresh tag for a new iteration. Reopen the derivative with `-P tools/check_street.py`. This also runs the earlier water checks.
3. Render with `-P tools/sky_render.py -- street/Street05 1600 8 RECEIVING WELL BAYS MARKETS CARTWAY SMITHY HEARTH YARDS FLAX LANES RIDGELINE STREETPLAN`. For comparison, open Flow04 and run the street_views.py script before sky_render.py in the same session using prefix street/Flow04 and the same camera names. No changes are saved to Flow04.
4. Promote only a verified derivative. Update the registry, linked review workfile and project state. Run `python tools/street_book.py`, `python tools/set_desk.py`, `python tools/check_set.py`, `python tools/check_city.py` and `python tools/check_scale.py`. Check the offline comparison and the saved episode file.


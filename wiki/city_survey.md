# The city and the hill

**December 13, 2026** · [Survey viewer](../pipeline/urban/Whiterun-Survey.html) · [Site review](../pipeline/survey/city/site-review.csv) · [Measurement summary](../pipeline/survey/city/findings.json)

Use the survey to decide what must remain visible and where additions are plausible. The [earlier city plan](../pipeline/urban/Whiterun-Atlas.html) remains available as a hypothesis. Its boxes substantially underestimated the area occupied by some architecture.

## Reproduce the comparison

Choose **High bridge** and **Compare**. Drag the divider. At E593 N558 the highest intersection is the canopy at 220.40 design metres. The deck measures 167.56 and the navigation surface 167.59. Bare terrain is at 126.11. These four heights answer different questions. A roof height would put the ascent at the wrong level. The terrain alone would sink it.

Switch to **Drawbridge**. The timber portion is separate from the gatehouse above it. Its sampled surface is 48.73, close to the navigation height of 48.60. The raw land is 6.16 here. The difference is not a measurement of water depth. Retain the [missing-deck reference](../pipeline/whiterun/Whiterun_Drawbridge_Missing.jpg) for the transverse channel. The survey does not settle the water level, flow rate or upstream link.

**Terrain** and **Full terrain window** show the wider plateau and valley. Click a point to move the section, and change the axis for an orthogonal cut. The section span responds to zoom and the axes scale independently. The chart displays a tenth of a design metre. The summary retains two decimals at selected pins for comparisons. Numerical precision does not establish real-world dimensions.

## What was read

- The local base master and both mesh archives were read with the [same community tools as the market block](market_block.md). No mods, plugin overrides or live save state. No game meshes, textures or plugins are in the viewer. Temporary NIFs are removed after inspection. Local survey data, images, tools and viewers stay under the ignored pipeline folder.
- The selection spans all of WhiterunWorld and the surrounding Tamriel window. It covers architecture, gates, terraces, roads, bridges, stairs, water-related surfaces, the Gildergreen variants and structural landscape pieces. Interior room cells, characters, movable clutter, most vegetation, invisible collision, distant proxies and destroyed alternatives are outside the study. This is a survey of the city as seen outdoors.
- There are 503 registered city placements and 1,947 exterior placements within the window, spanning 289 distinct models. The count describes placements across two worlds with overlapping coverage. Eight coincident references were collapsed, preferring enabled records. A further 363 candidate bounds fell outside. All selected city models fit within the grid. Of the 2,450, thirteen narrow details had no hit at one-metre spacing. They were rechecked at 1/16 m and retained in the inventory only.
- There are 138 conditional placements. The display selects one mature Gildergreen and skips initially disabled records. Conditional geometry is provisional. PyNifly reported an unknown BSDamageStage block on the farmhouse windmill model. Its ordinary geometry was measured. Damage and animation states remain unverified.
- The design scale remains 0.055 m per unit in each direction, anchored to the previous atlas. The world reference replaces the NIF root. Child transforms and object scale are retained. The new survey includes tilted models. A rotation-order check against exterior navigation reduced the median absolute difference on tilted straight road pieces from 1.47 to 0.84 m using negative intrinsic XYZ. This changed one edge-of-window inclusion. The final count supersedes the first run.
- The earlier 22-model market slice and the new city survey agree at all 57,410 common mesh hits within 0.001 m. The independent navigation raster also agrees on the common market grid. The base-game navigation comparison is a registration check. It cannot confirm accessibility, grade, stair safety or cart clearance.

## Terrain and layers

The exterior includes 90 complete cells from X 2–10 and Y −6–3. All seven city land overrides are inside the window. Four match the exterior heights. The other three generate twelve discontinuous tile edges when placed against neighbouring cells. The map marks these joins in the terrain layer. Check the original surface and neighbouring architecture at these edges before proposing earthworks.

The native LAND samples are spaced 7.04 design metres apart. Each tile is reconstructed independently from 33 × 33 vertices with two triangles per quad and alternating diagonals. Reversing diagonals changes interior heights by 0.097 m at the median and 0.975 m at the 95th percentile, with a 10.863 m extreme. One-metre sampling adds no new native land detail. The full window is 2,028 × 2,253 samples. Data for both terrain versions and both navigation surfaces remain separate in [the terrain cache](../pipeline/survey/city/terrain.npz).

The interactive composite uses the old schematic perimeter to choose city land and navigation inside and exterior data outside. Exterior pieces are masked within that line. City architecture may extend over it. This is a display and comparison choice. The original projections remain separate for review. The terrain delta at the pin compares city overrides with exterior land even outside the line.

The surface layer uses selected road, stair, bridge and platform hits. The drawbridge timber, upper bridge floor and hall entrance step are isolated separately from their structures. The highest-hit layer includes roofs, trees and outcrops. Uppermost samples can hide a lower passage. The blue water layer consists of selected geometry and effects. It cannot trace every water plane.

Where both navigation and selected surfaces exist, median absolute separation is 0.254 m inside and 0.674 m outside. The 90th percentiles are 0.988 m and 3.182 m. Prioritise exterior road edges and abrupt level changes for manual inspection.

## Implications for 10,000 residents

| Proposed stock | Tested | Touch building or wall | At least half covered |
| --- | ---: | ---: | ---: |
| Stepped interior | 336 | 132 | 73 |
| Broad interior | 382 | 154 | 87 |
| Shared outskirts | 211 | 19 | 8 |

An overlap counts a grid hit anywhere within a proposed footprint on a projected building or wall. This includes balconies, eaves, gate openings and the rocky Skyforge base. It identifies potential conflicts. It does not prove a structural collision. Fences, loose rubble and similar obstructions have separate counts in the CSV. Green plots can still have terrain, water and access problems.

The old ground-gap screen misses 93 of the 132 flagged stepped interior sites. Start with existing envelopes, confirm overhangs and doors, then protect access. Revisit the high delivery route and the six changed plots in the [market alternative](market_block.md). Do not subtract these plot counts directly from population or add homes back before weighing existing residential floor space. Citywide rendering and capacity updates remain paused.

## Rebuild and maintain

Use the local dependencies in [the market setup notes](market_block.md#local-reproduction). From the repository root with the earlier market and terrace measurements present, run the following commands.

```powershell
python tools/whiterun_survey.py
python tools/city_review.py
python tools/survey_atlas.py
python tools/check_city.py
python tools/check_market.py
python tools/check_terraces.py
```

The launcher paths in tools end in .html. Build inputs end in .html.in. Open the generated files under pipeline/urban or use the launchers. Current Chrome and Edge can read the embedded map data offline. Preserve the interactive format for the channel. This edition is a private reference. Prepare original audience-facing graphics separately and remove local dependencies and private data before considering publication.

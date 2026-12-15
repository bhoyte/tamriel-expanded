# How much hill does Whiterun need?

**December 13, 2026** · [Open the local comparison](../pipeline/urban/Whiterun-Hill.html) · [Underlying survey](city_survey.md) · [Previous plans](terraces.md)

Start with the gate, market, Gildergreen court and climb to Dragonsreach. A house can gain a floor. A cart route needs a continuous surface and a place to turn. Widening the hill creates land for both, at the cost of longer trips. Increasing the rise in the same proportion preserves the grades and the stepped profile.

## Two experiments

Choose **Earlier plots** and compare 1× with 1.75×. Move the same 336 centres with the land while retaining their angles and dimensions. Red marks at least one sample under a projected building or wall. The 1× case reproduces the [city review](city_survey.md) count, including 73 plots with at least half their samples covered. At 1.75× eight still meet that threshold. These are plan overlaps. A projecting eave may leave space underneath.

Choose **Test sites** for an independent street layout. Each candidate has the same 8 × 12 design metre footprint. The table counts sites here, before any assumptions about households. A different street layout can change the count.

| Linear factor | Enclosed ha | Overlaps among 336 | Sites keeping slopes | Sites keeping height | Gate to upper court in plan | Rise keeping slopes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1× | 31.3 | 132 | 90 | 90 | 868 m | 105 m |
| 1.25× | 48.9 | 79 | 237 | 260 | 1,085 m | 132 m |
| 1.5× | 70.5 | 48 | 416 | 489 | 1,302 m | 158 m |
| 1.75× | 95.9 | 28 | 607 | 729 | 1,518 m | 184 m |
| 2× | 125.3 | 15 | 765 | 968 | 1,735 m | 211 m |
| 2.25× | 158.5 | 12 | 958 | 1,952 m | 237 m |

**1.75× is a useful comparison.** It is the first of the six slope-preserving trials to cross the illustrative inner target at three homes per site. It more than triples the land inside the provisional perimeter. Holding the rise at 105 m instead adds 122 candidate sites while reducing the average grade by 43%. The profile uses a common horizontal and vertical scale across trials, with vertical exaggeration. Distances follow the sampled centreline in plan, including the stairs and grid zigzags. Rise is the end-to-end difference.

## How much room is left for real life?

The premise assigns 8,000 residents inside and 2,000 outside. Under the earlier convention, five people live in each occupied home and at least 5% of the homes remain vacant. The inside target requires 1,685 homes. Existing landmarks contribute no assumed households here. The lower town has not been redesigned.

At 1.75×, two homes on every candidate site yield 5,765 people. Three yield 8,645. For a mix of two and three, at least 471 of 607 buildings need a third home. Even if all offer three homes, losing 46 sites drops the test below target. A shop, stair or shared court can consume the margin. Verify the floor plans, freight route, water supply, drainage, fire spacing and foundations before counting residents.

## A scale problem to resolve first

Choose **Landmarks**. One atlas unit of distance is already 0.055 design metres per game unit. Breezehome's minimum rotated rectangle around sampled hits measures about 37.4 × 49.6 design metres, including projections. The median full mesh height of 21 WRDragonDoor01 instances is 9.68 design metres. This includes trim and geometry beyond the opening. Neither is a physical field measurement. The full-size roof stamps deliberately preserve the survey for the overlap comparison. Small new footprints beside them expose the mismatch.

Next, measure the clear doorway, threshold, steps and frontage at Breezehome and a shop. Establish a common architectural scale separately from the landscape. Compare the gate sightline, court enclosure and upper hall silhouette. Consider expanding buildable shoulders selectively while retaining the close spacing around the market and tree. Keep the current Blender scene and earlier studies intact during this work.

## Local method and reproduction

1. Start with the [city survey](city_survey.md) and the earlier atlas in the local pipeline. Run `python tools/hill.py`, then `python tools/hill_view.py` and `python tools/check_hill.py`. The [launcher](../tools/hill_view.html) redirects to the local HTML with embedded measurements. Keep these files private. No new game extraction is needed.
2. [Street coordinates](../pipeline/survey/terrain-study/streets.json) are offsets from E142 N−90 at the reference scale. Scale the hill, wall reservation, water mask and street axes. Shift existing buildings rigidly on the metre grid. Keep joined castle, barracks, Jorrvaskr and Skyforge pieces together. Wall bands scale conservatively in width. Their final thickness and the junctions with fixed buildings require design.
3. Route 35 waypoint chains on the gate-connected navigation surface, preferring clearance and avoiding abrupt changes. Reject adjacent rises above 1.25 times the horizontal step to prevent false connections between levels. This permits steep stairs. Street reservations are roughly 9 m on the trade spine, 7 m on the climb and 5 m elsewhere. Branches can share segments. The routes have no clearance guarantee through gates or under eaves.
4. Admit connected navigation samples and nearby measured platforms within 10 reference metres and 2 m of the nearest connected level vertically. Keep out of walls, surveyed buildings, water, the summit and principal public spaces. Leave about 2 m beside exclusions. Keep street ribbons clear. Test frontage first and then rear sites. Allow up to 3.5 m across a footprint, a nominal 2 m access strip with at most 2 m relief, and at most 2 m between median plot and street level. This greedy search depends on order and raster rounding.
5. [Results](../pipeline/survey/terrain-study/tests.json) retain polygons, associated street samples, route indices and rear flags. The viewer uses a smoothed relief, schematic roof heights, selected water surfaces and simplified street ribbons. Small gaps are blended only for display. Use the survey for the drawbridge and water channel. The comparison does not simulate flow or validate individual stair risers.

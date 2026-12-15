# Whiterun on the hill

**Planning review · December 12, 2026** · [Open the local atlas](../pipeline/urban/Whiterun-Atlas.html)

The test allocates 8,000 residents within the walls and 2,000 on the built-up approach. Keep the 10,000-person question open. Both plans run out of counted housing inside the walls. The lower approach only clears its target by 45 people. This is a capacity check for proposed infill. Named buildings and other protected structures contribute zero until their uses and usable floor areas are known.

## How to read the map

Start in **Local survey**. The shapes around building origins are rotated record bounds and can include platforms. The dashed squares identify cells where the city terrain differs from the exterior. The label gives the largest absolute difference in each cell, including ground outside the walls. Switch to **Streets** to see where the design departs from those records. Water reaches end where the trace is uncertain. The stream crosses beneath the drawbridge, separately from the wooden crossing farther west. No connection from the upper pools to the drawbridge has been established.

**Buildings** shows proposed footprints with schematic roofs. Dark green symbols indicate protected landmark sites. Choose **Gate to market**, then select a small roof on either side of the road. The section starts at the lane centre and ends at the rear wall. Storey height is illustrative. The reported gap checks the whole footprint. **Ground gaps** colours the sites. The checkbox also removes flagged sites from the totals. Adjusting household size or floor area changes the count on the same parcels.

## Evidence and interpretation

- The local base master supplies 41 selected origins, including paired interior and exterior references, plus grouped placement measurements. The unmodded records give relative positions. The director's map and [local photographs and game views](whiterun-references.html) guide the landmark order, district division, winding approach and water crossings.
- The working scale is 0.055 design metres per game unit on all axes. This restores the vertical proportions compressed in the older scene. The gate and hall origins differ by 128.04 design metres. A building origin may be above or below its actual entrance. The profile connects origins and gives no walkable grade.
- Seven city terrain cells were found. Four match the exterior. Inside the proposed perimeter, city terrain takes priority where available. The approach uses exterior terrain. The land grid excludes many platforms, foundations, bridges and rocks. A large gap may point to a missing structure or a faulty proposed level. It cannot establish the fill required. Contours smooth the chart only.
- [UNESCO's account of Tallinn](https://whc.unesco.org/en/list/822/) describes a high administrative centre and a lower trading town with winding streets. Keep the summit free of speculative housing and let the market streets turn around existing uses. [The Estonian Academy of Arts](https://www.artun.ee/en/curricula/cultural-heritage-conservation/hidden-heritage/) documents the mix of merchant space, storage and domestic uses in Tallinn. Reserve work and storage space when estimating homes.
- [Bryggen in Bergen](https://whc.unesco.org/en/list/59/) gives a precedent for long rows and narrow passages. [The Norwegian heritage assessment, pp. 15–16](https://riksantikvaren.no/content/uploads/2024/12/Application-of-the-CVI-to-Bryggen_final.pdf#page=16) describes two- and three-storey construction and the history of rebuilding after fire. The trial uses deeper plots and shared passages to reach rear buildings. Historic commercial floors cannot all be counted as dwellings. These precedents inform form and access only. The figures below are design assumptions.

## Two terrain tests

Both keep the wall, district stairs, market, Gildergreen, Jorrvaskr, Skyforge, summit, approach, water reservations and street network fixed. Broad terraces interpolate levels between proposed civic platforms. Stepped lanes blend those levels to local two-metre benches over 48 m from the main route and stairs. A 10 m smoothing radius parameter reduces local terrain noise before rounding. Both fall back to sampled terrain beyond the design height network. Footprints are fitted afresh on each surface using the same candidate sequence. The lower approach is identical.

| Proposed stock | Buildings | Homes before vacancy | Residents | Buildings over 4 m gap | Residents excluding those sites |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stepped, Plains and Wind | 336 | 1,027 | 4,875 | 115 | 3,200 |
| Broad, Plains and Wind | 382 | 1,176 | 5,585 | 325 | 795 |
| Lower approach, either plan | 211 | 431 | 2,045 | 0 | 2,045 |

Allow one to three storeys, with 55% of the ground floor reserved for work on mixed sites. Take 78% of the remaining gross floor area, divide by 50 m² and round down per building, capped at four households. Pool the two inner districts, reserve 5% vacancy, round occupied units down and allow five residents each. Apply vacancy separately outside. Smaller homes of 40 m² bring the stepped interior to 5,645 before ground screening. At 60 m² the same interior holds 4,020 and the approach drops to 1,600.

At five people per household the interior needs 1,685 homes before vacancy. The stepped case is 658 short. Even if all 336 buildings contained four homes each, the ceiling would be 6,380 residents after vacancy. The minimum at four homes each is 422 buildings. Inventory existing housing and test actual courtyard wings and upper floors before moving the wall or shifting the population split.

## What remains unresolved

The half-metre plan checks one connected street raster and keeps street centre lines clear of reserved buildings. The generator excludes overlapping new footprints, protects 1.5 m access strips and rejects sites with over 3.5 m of relief on the proposed surface. Routes can cross water and walls where a bridge, arch or stair is still needed. Horizontal connection cannot prove cart access or an acceptable door step. The outer plots already use raw terrain for the 3.5 m test, so their zero flags under the 4 m test are expected. Roads, roof overlap, fire separation, actual doorways, water balance, sewage, food supply and freight throughput still need testing.

**Next block**. Keep the stepped side lanes. All 26 proposed buildings assigned to the main trade road exceed the 4 m gap screen, including those reached by rear passages. Start just west of the market near design eastings 409–428. Three shop fronts on the north side sit within 0.3 m of the road level, yet their footprints have maximum ground gaps of 6.18–8.06 m. Locate existing platform tops and check a continuous section from street through shop to rear service lane. Compare a lower rear entrance with a supported terrace, including drainage, storage and stairs. Resolve that section before spending time on detailed citywide imagery.

## Rebuild locally

Run `python tools/terraces.py` then `python tools/check_terraces.py` from the project root with the local game installation, NumPy, SciPy and OpenCV. The first command reads the master in memory and creates the offline HTML and measurements in the ignored pipeline/urban folder. The second checks the saved baseline, scope, cell counts, sections, population totals and trade street finding. Deliberate changes to assumptions or geometry require review of the recorded results. Keep game data and local media private. The previous geometry, old street test and Blender cameras remain available for comparison.

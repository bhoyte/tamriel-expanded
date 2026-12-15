# How the expansion earns its footprint

The [population scenario](../state/urban_plan.json) describes residents of the urban settlement. The provisional boundary includes the built-up approaches and excludes the wider farming population. Test a walled-only alternative. Do not count the same residents twice. Identify exactly which premises drive visible changes.

## Episode planning

Preserve the recognizable site, approach, sightline and civic hierarchy. A named property may contain several human-scale buildings. Reserve exceptional size for structures that warrant it. For each place identify the anchor, trace its supplies, allocate land, fit households, then verify doors, routes and capacity. Document bulk arrival, processing, exchange, winter stock, clean water and waste. Keep game observations, historical evidence and production proposals distinct. See [Gate to Market](episode_01.md).

## First tests

1. **Where do people sleep?** Vary residents per occupied household. At four, five and six people the scenario needs 2,500, 2,000 and 1,667 households respectively. These are sensitivity tests. Shared buildings, households above shops, collective housing and vacancies affect the actual structure count. Compare residential floor area against mapped parcels before committing to a skyline.
2. **Where do loads go?** Follow the route from the stables to the bridge, gate and lower market. Measure road width, slope and turns. Compare through-delivery against breaking loads below the climb. Handling goods twice costs time and needs storage. Test a market day separately from daily averages. Do not assume a new depot without a demonstrated benefit.
3. **What else needs land?** Trace water, drainage, milling, hay, pasture, firewood and waste. Check gradient and access before siting trades. Count usable space left after circulation, nonresidential plots, open ground and unbuildable slopes. Show which needs extend beyond the frame.

## Evidence standard

For each number record unit, time period, geographic scope, source and uncertainty. Prefer archaeological plans, tax rolls, household surveys and transport accounts from specific comparable towns. Use a range where evidence varies. Explain adjustments for climate, crops, institutions and magic. The transcript's density ratios, distance limits and vendor formulas are research leads. The old grain arithmetic was illustrative and has no standing here.

For screen graphics identify observed features, assumptions and proposals separately. Use a common view for the original extent and expansion so the extra ground and changed routes can be compared directly.

## First land budget

The figures below precede the [fitted case](../state/urban_plan.json). Use the revised case for the current study.

The plan tests an expanded horizontal scale of 1.10 metres per 20 game units. We chose the scale to test capacity with room on the lower slopes. The resulting 61.84 ha covers all five districts, including the 8.46 ha summit without allocated households. The land budget does not prove the hill was this large. A 10% smaller horizontal scale reduces the land available by 19%. Area, occupancy, household count and terrain fit need independent checks.

The proposed 2,000 households divide into 500 in Wind, 800 in Plains, 610 in the lower town and 90 by the stables. The plan reserves 38–65% of each inhabited zone for other functions. It assumes shared plots and residential upper floors in the core. The gross capacity estimate of 2,091 households leaves little margin for vacant or unusable plots. The proposed lower road would let arrivals serve the outer settlement without passing the drawbridge. Yard economics, hydrology and serviced access remain unresolved.

Three comparisons inform the design. [Petter Molaug's Norwegian town study](https://www.medievalists.net/2010/04/occupying-town-plots-on-the-early-development-of-habitation-in-norwegian-medieval-towns/) gives a precedent for testing 8 m frontages in a central district. [Coppergate excavations](https://her.york.gov.uk/Monument/MYO5075) show plots extending back from the street. [Smithfield](https://www.londonmuseum.org.uk/collections/london-stories/history-smithfield-market/) provides a case of an extramural market. Plot depths, housing shares, occupancy and freight arrangements are our assumptions.

## Fitted case

The survey uses the unmodified exterior master to screen slopes and the graded design terrain to test individual plots. The rows reserve lanes and exclude known major roads and landmark sites. They do not establish a connected street network. The layout is one trial, with the search capped at each district’s initial plot requirement. It does not establish a maximum.

| District | Plots | Proposed two-household plots | Households | Residents |
| --- | ---: | ---: | ---: | ---: |
| Wind | 334 | 166 | 500 | 2,500 |
| Plains | 387 | 387 | 774 | 3,870 |
| Lower town | 436 | 200 | 636 | 3,180 |
| Stable quarter | 90 | 0 | 90 | 450 |
| Total | 1,247 | 753 | 2,000 | 10,000 |

The Plains layout falls 26 households short. The new case assigns those households to shared plots in the lower town. This assumes that the relevant buildings can accommodate two households. The current exterior roof masses do not prove internal capacity. Check access, stairs, living space above shops, usable courtyards, utilities and vacancies before claiming a viable population.

## Market road test

December 12, 2026. The director flagged the flat terrain and scattered housing in the overhead view. Preserve Whiterun's compact sequence of public places when expanding. Test the wall between Plains and Wind with its two crossings, paired water channels, Gildergreen court, Jorrvaskr and the upper pools before adding housing to these spaces. Use the supplied district plans for relationships. They do not calibrate metres.

The design uses 0.055 m per horizontal unit and 0.032 m vertically. A given source slope retains about 58% of its original grade before smoothing. The builder also samples terrain at about 49 m spacing and uses exterior elevations for the city. The fitted plots prioritise count and low grades. Each district has one row orientation and its reverse. Open space left between the rows is largely unmodelled. The median lower-town house centre is about 172 m in plan from the nearest sampled point on the three modeled routes. That measures separation, not walking distance.

[Compare the layouts](../pipeline/urban/Market-Street.html). The baseline measures 1,247 main dwelling boxes from the saved Blender scene. The street test selects 28 on a 180 m stretch of the Plains road. All three layouts keep 2,127 m² of enclosed ground footprint, rounded. Both proposed layouts turn and reshape the buildings. One puts them close to the road, the other moves the steepest groups down to lower lanes.

| Case | Edge within 4 m of a house | Sites over 3 m of relief |
| --- | ---: | ---: |
| Current | 0% | 0 |
| Street edge | 78.1% | 15 |
| Stepped lanes | 35.9% | 0 |

The frontage and relief limits are design tests. Five stair links make the grade change visible. One crosses 8 m vertically in 13.4 m horizontally. Test access to the lower lanes, including delivery routes, before adopting them. Model one complete block from the road down to a rear door, including retaining walls, stairs, workshop space, eaves and drains. Test it at walking height and from the approach before expanding the method.

Run Blender with the current scene and `-b --python-exit-code 1 -P tools/measure_homes.py`, then run `python tools/street_study.py` from the project root. The survey and fitted plot data are required. The reader checks the dwelling builder's foundation and wall box order. Revisit those checks if construction changes.

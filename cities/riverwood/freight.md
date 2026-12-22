# Can loaded carts reach Riverwood?

**Hold the road design.** A switchback road can meet the grade target on the surveyed hillside, but this alignment needs about 9.55 m of cut and fill at successive legs of one bend. A single retaining tier is limited to 3.5 m. Keeping the same line and changing only the vertical profile cannot solve it. The annual budget for 74 also depends on low cart charges.

[Route and grade plot](../../pipeline/cities/riverwood/freight.png) · [Calculation](../../pipeline/cities/riverwood/freight.json) · [Survey stations](../../pipeline/cities/riverwood/freight_profile.csv) · [Inputs](city.yaml) · [Model](../../engine/freight.py)

## Reconnect the game road first

Start at the terminal point of the previous [north bridge approach](hydrology.md), road reference 0002B8E4. Trace 24 enabled, unconditional road pivots to 0003AB23, a road marker north of Pelagia. This common transfer point is 8.24 m lower than the farm's mill ground. The difference explains why the climb here is **146 m**, compared with **138 m** from the mill in the [earlier supplier study](livelihood.md). All distances follow the 2.75× uniform terrain trial. The 84 m Riverwood crossing, its ramps and the farm links are additional to the climb.

The pivot line runs 1,327 m. Ten of 23 chords exceed 7.5% using sampled ground. Between 0002C697 and 00067572 the ground falls 42.93 m in 153.17 m, or 28%. Missing road pieces, in-between curves and rock surfaces can change local grades. Even spreading the full rise evenly over the pivot length requires 11%. A route at 7.5% needs at least 1,947 m before rest sections or reverse grades.

| Supplier link to the transfer point | Plan length | Maximum chord grade in trial |
| --- | ---: | ---: |
| Pelagia mill, direct connector | 138 m | 5.95% |
| Chillfurrow via the eastern fork | 790 m | 5.88% |
| Battle-Born via the eastern fork | 848 m | 5.86% |

These are preliminary links. The last metres to the mills are straight trial connectors. For the two eastern suppliers, crossing 0003ACAE is a separate Bridge01 in cell (8, −4). The submerged riverbed would introduce a false dip. Project its long-axis bounds to a trial 97.06 m level crossing. The adjacent approach chords permit deck elevations between −138.21 and −136.73 m relative to the Riverwood datum. At their midpoint the bank ends need about 1.47 and 1.85 m of fill. The object bounds do not establish the span, deck height, scour clearance, or carrying capacity. Both bridges, gate passage, crossings of smaller drains, access from each farm and the depot turnaround remain open.

## The alternative alignment

The dashed line on the map is the marker comparison. The solid line is a new trial in the same valley. It leaves the bridge approach on its existing bearing, crosses the hillside in a series of bends and rejoins the farm road. It would change the approach significantly. Preserve the marker corridor for comparison.

1. Rebuild the 1,394-cell [woodland grid](woodland.md) with the original 100 tiles checked. Start with the control points in city.yaml. Fit a smooth path using approximately 7 m control spacing, discouraging sharp turns, closely spaced legs, earthworks and incursions into selected building and water buffers. This local fit depends on the starting path.
2. Sample a cubic spline at about 2 m intervals, with 11 ground points across the 4.8 m carriageway on the 4.2 m LAND grid. Interpolation adds no survey detail. Limit station elevation differences using the shortest corresponding step across the strip, including the inside of curves. Limit change in grade to 0.8 percentage points per metre. Provide 21 intermediate rest sections at about 126 m intervals, each nominally 14 m long at up to 0.5% grade.
3. Solve for elevations at fixed endpoints, minimizing absolute centreline departures plus a penalty on the largest departure across the strip. Solve again for the smallest possible worst departure. Both give **9.55 m**. At station 1,744 m the high edge needs cutting and around 1,792 m the low edge needs filling. The result applies only to this plan and these constraints.

| Test | Result |
| --- | --- |
| Road length and rise from the farm road | 2,774 m, 146 m net and 149.5 m cumulative uphill |
| Maximum grade across sampled wheel paths | 7.50% |
| Minimum centreline radius | 7.72 m against 6.5 m requested |
| Same line limited to 5% | At most 117.1 m vertical change even before smoothing constraints |
| One-tier height exceeded somewhere across carriageway | 695 m of route |
| Approximate carriageway earthworks | 11,019 m³ cut and 9,826 m³ fill |

The closest separated legs are about 13 m apart in plan. The smallest centreline radius within a rest is 9 m. A stopped wagon may block a bend. No passing bay or swept wheel and harness envelope has yet been demonstrated. The water mask is at least about 16.7 m from the sampled edges, subject to raw water-plane gaps. Ten rock or mountain trim pivots, 18 pine pivots and three fence pivots lie within road and shoulder reach. Object origins miss overhanging bounds. About 1.14 km of centreline crosses the wider woodland selection, roughly 0.78 ha including two 1 m shoulders before grading. Debit any actual clearing before claiming the forest surplus.

Quantities integrate sampled cross sections with a flat road across the width. They exclude batter slopes, side drains, walls, bank reinforcement, rock quality, shrinkage, frost and road surfacing. The 3.5 m test flags where the cross section needs redesign. It cannot identify an actual wall from a vertical difference.

## Check the team and the price

The [agent review](../../reviews/riverwood_uphill_freight.md) led to [Baker, §§38–41 and Table 12](https://upload.wikimedia.org/wikipedia/commons/c/cf/A_treatise_on_roads_and_pavements_%28IA_treatiseonroadsp00bakerich%29.pdf#page=44) and [§77 on resting places](https://upload.wikimedia.org/wikipedia/commons/c/cf/A_treatise_on_roads_and_pavements_%28IA_treatiseonroadsp00bakerich%29.pdf#page=74). Baker treats about 10% of horse weight as working effort and 25% as an ordinary short maximum. The 95% pairing factor is his estimate. He discusses a maximum pull over 400–500 ft, longer when infrequent, and a starting resistance up to four or five times normal. These are historical rules of thumb. No measured repeated climb supports a guaranteed safe payload.

The [Commercial Dictionary entry CART-LOAD](https://bsi.gov.in/uploads/userfiles/file/Rare%20Books/The%20Commercial%20Dictionary%20Of%20Trade%20Products.pdf#page=76) describes seven-hundredweight Scottish carriers' carts. Using the British long hundredweight gives 356 kg rounded. A [Scottish husbandry account](https://electricscotland.com/books/pdf/husbandry_scotland.pdf#page=86) gives 5 cwt 32 lb wheels and axle plus 3 cwt 16 lb body, about 428 kg together. These are comparison vehicles. Add a trial 80 kg driver and gear, with 500 kg per horse. A 540 kg shipment therefore puts 976 kg on the lighter cart including tare, and about 1,976 kg gross across a bridge with both horses. This total cannot determine axle or dynamic loads.

For grade g, resistance r, gross vehicle mass M, team mass W and pairing efficiency e, use Baker's approximate equation rearranged as **(g + (r + g) M / W) / e**. Applying the pairing discount to all effort is conservative. The results reproduce the review’s unadjusted single-horse 29.75% at 890 kg on ordinary ground. The higher gross load and pairing allowance matter in mud.

| Payload at 7.5% | One horse, ordinary | Pair, ordinary | Pair, muddy |
| --- | ---: | ---: | ---: |
| 540 kg | 31.9% | 20.7% | 25.9% |
| 360 kg | 27.4% | 18.4% | 22.6% |
| 250 kg hay | 24.6% | 16.9% | 20.5% |

Baker's ordinary and muddy resistances are 5% and 10%. [Harrigan et al., Table 4](https://tillersinternational.org/wp-content/uploads/2025/01/EstimatingWagonDraftTechGuide.pdf#page=4) report steel-wheel level draft around 6.5–6.7% on dry hard ground, and 9.5–11.7% on frozen ground with a sticky surface. Their slope figures are estimates. With 6.7% resistance the pair needs 22.5% at 540 kg. With the heavier Scottish cart it needs 23.6%. Do not extrapolate to ice.

**Treat 540 kg as a dry-road trial with two horses.** Resting alone cannot establish feasibility. At the fivefold restart stress even the ordinary surface requires 26.7% on a 0.5% rest, above the normal short benchmark. Test hard level starting pads or rolling recovery and lighter loads. On a 7.5% descent and 5% resistance, steady gravitational overrun is about 239 N loaded and 107 N returning empty. This omits stopping distance and brake heating. [Gardner, NPS p. 33](https://www.nps.gov/safe/learn/historyculture/upload/Wagons-on-the-Santa-Fe-Trail-by-Mark-Gardner-508.pdf#page=40) records historical drags and rough locks. It provides no brake rating.

## Delivery and settlement budget

The two-wage minimum is interpreted as **one outside carrier with a pair and cart**, paid as a package. It is a price hypothesis. The village team remains on local work. The ten paid miles in the [food model](food.md) cover the commercial journey and are independent of the game-scale climb.

At assumed speeds of 2.4 km/h loaded and 4 km/h returning, the climb takes 69 minutes moving, the return 42 minutes. Adding five minutes per rest and an hour for loading and turnaround gives **276 minutes**. One full cycle fits an eight-hour shift on this segment. About 204 minutes remain for farm links, both crossings, town access, queues and other delays. The calculation does not guarantee a round trip over the whole paid distance.

Spread each of seven orders over consecutive days within a 35-day window. One cart arrives per day, spacing nine hay loads among eleven mixed loads. Daily inventory remains positive and restores the 30-day buffer under those assumptions. This leaves 15 spare days per window. The bad-road comparison uses 360 kg dense loads, 170 kg hay and 20 paid miles, leaving six days. It needs 203 annual arrivals. Weather closures, horse welfare, extra handling labour and simultaneous outward traffic could reduce these margins.

| Carrier minimum | Annual freight, comparison pence | Outside days needed | Annual balance with six extra contract months |
| --- | ---: | ---: | ---: |
| Two farm-day wages | 1,044 | 3,353 | +161 to +276d |
| Three | 1,284 | 3,431 | −78 to +36d |
| Four | 1,711 | 3,569 | −506 to −392d |
| Bad road, two-wage minimum | 1,874 | 3,622 | −669 to −554d |

Use the [16-day calendar](livelihood.md) with 3,405–3,442 paid days at 3.0893d net. At three wages three of six flow years fail. Hold paid days constant for comparison, which favours the bad-road case. The original case with seasonal jobs alone already fails. Road construction and debt service are additional.

**Next design comparison.** Keep the bridge and town fixed. Compare a wider contour route around the difficult hillside against a transfer yard with lighter loads. Require full-width earthworks, room to restart and turn, and a labour and freight budget for each. Leave all placements and gates proposed.

Run `python -m engine.freight riverwood` after the base extraction. No external gauge downloads are needed for this step. The six-year margin comparison uses the existing livelihood results. Run `python -m unittest engine.test_freight` for synthetic checks. Local research leads are sonar-24 through sonar-26. The original manual text, wagon guide and NPS study were checked directly. Cart tare came from additional source searches. See the [claims ledger](claims.jsonl).

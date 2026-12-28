# Riverwood through the water year

> **Changed on 27 December 2026.** The mill runs on the river itself and is stopped by frost for only about 6 days in an ordinary winter. The channel and its spring season below are the older case.

**Working reconstruction · 74 residents · Layer 2 remains proposed**

This study reads the enlarged game map literally, with 1.7 km² feeding the river. Keep it as the cautious case. [Why the river is so big](river.md) gives the lore-scale case, with a larger catchment and steadier flow. The spring results here are unaffected.

The [woodland and production review](woodland.md) adds three smaller Swedish catchments. Their daily timing gives about 41–45 four-hour shifts annually. Use those for the main timber trial and retain the Maine series below as a wetter comparison.

[Seasonal map](../../pipeline/cities/riverwood/seasonal.png) · [Full results](../../pipeline/cities/riverwood/seasonal.json) · [Queue and route tests](../../pipeline/cities/riverwood/hydrology.json) · [Earlier feasibility study](hydrology.md)

## What to show

Keep the bucket landing and the troughs. The game locates a bucket fill marker at the mill arm and a pour marker near a trough (000AAA10 and 000AAA11, troughs 00053826 and 0005157B). The closest of the seven surveyed house doors lies 93 m away in plan. The marker pair supports an animal-watering chore. Household intake, litres collected and drinking quality remain unknown.

For the enlarged village, test **two protected hillside outlets feeding a covered 12 m³ tank and three public draw points**. Prioritize 20 L/person/day for people and keep horse, mill and workshop water on separate routes. This preserves hand carriage. A move to 50 L throughout the year needs faster service and stronger dry-season evidence. Keep the inn yard accessible for deliveries when paths ice over. Show the water shortfall in the story. A population cut alone would not resolve a contaminated or frozen source.

At the island, show a gated race feeding a bucket wheel in short batches. Leave the wheel idle when the gates are shut. The construction cost of a long flume is the first challenge to this interpretation.

## What is in the terrain

The regional pass reads 405 Skyrim.esm LAND cells, X −15 to 11 and Y −22 to −8, without applying later master overrides. It preserves every height in the 100-cell hero survey. Four regional edge samples disagree by up to 24 GU. Repeating the upstream divide with the lower and higher seam choices changed zero basin samples. The hero survey still requires exact seams.

- [Priority-Flood](https://arxiv.org/abs/1511.04463) labels the terrain draining to the north–south intake section near (7100, −52600) against exits around the model boundary. The **1.701 km²** basin contains the lake control and excludes the downstream bridge. A second, 1,215-cell exploratory window gave the same area. Terrain resolution is 4.2 m. Game compression, channel art, absent rock barriers and uncertain lake outlets limit interpretation. The blue area on the map is contributing land and water combined.
- For potential spring sites, trace the steepest drop to eight neighbours on the unfilled grid. Stop at flats or pits. The two upstream patches share no grid samples with each other or the mill basin. Neither touches the model edge. These are *surface* drainage areas. Underground boundaries could overlap, fracture paths could carry recharge elsewhere and either spring could be absent.
- The selected coordinates are search areas in drainage hollows. Look for a side-slope emergence protected from the stream of runoff. Avoid collecting the hollow’s surface drainage as drinking water. Recheck area, elevation, line clearance and protection after moving a candidate. See [WHO spring sanitary inspection](https://cdn.who.int/media/docs/default-source/wash-documents/water-safety-and-quality/water-safety-planning/sanitary-inspection-packages/3.-spring_web.pdf#page=9) and [small supply guidance](https://www.who.int/publications/i/item/9789240088740). Test seasonal low yield, source quality, protection from animals and waste, treatment, independent verification, winter access and frost protection before claiming safe service.

| Candidate | Game XY | Surface area | Ground above pool | Feed length | Head left at full tank |
| --- | --- | ---: | ---: | ---: | ---: |
| South | 23680, −50048 | 13.68 ha | 25.79 m | 49.5 m | 6.27 m |
| East | 25856, −47872 | 9.44 ha | 25.53 m | 122.1 m | 5.97 m |

Assume a water surface at sampled ground elevation, a controlled 0.12 L/s per independent closed line, 40 mm bore, Darcy factor 0.04, terminal loss 0.5 m and tank high water +19 m. The hydraulic grade remains at or above sampled ground along the straight traces. Excess head is taken at the tank. Routing, burial, historical pipe and joint performance, air locks and storm separation remain unresolved.

## How much comes through in a dry September?

The [USGS Maine recharge study](https://pubs.usgs.gov/publication/sir20195125) reports a statewide 25-year median potential recharge of 7.5 inches in its abstract, about 190 mm. Its wide spatial range matters more than that single number. The [New Hampshire Seacoast groundwater study](https://www.usgs.gov/publications/assessment-ground-water-resources-seacoast-region-new-hampshire) puts about half its recharge in March–April and a fifth in November–February. The model adopts those seasonal shares, including a zero July, and distributes the rest as explicit choices. Neither location measures Riverwood.

Daily recharge = area × annual depth × monthly share ÷ days in month. Assume **12%** reaches the two intakes as usable production, prior to 15% distribution losses. The rest remains unavailable. Pass this through a [linear store](https://www.hec.usace.army.mil/confluence/hmsdocs/hmsguides/applying-baseflow-methods-in-hec-hms/applying-the-linear-reservoir-baseflow-method) with a 120-day time constant, testing 45 days for faster drainage. The daily release follows yesterday’s rate weighted by exp(−1/τ) plus today's input weighted by the remainder. Start in periodic equilibrium. Cap each line separately. At the reference recession rate the full continuous busy load needs 9.1% capture at 190 mm, or 144 mm/year at 12% capture. These are break-even conditions. No geology or local monitoring constrains either parameter yet.

| Test | Lowest combined L/s | 20 L people only | 50 L full budget, one busy day/week | 50 L full budget, busy every day |
| --- | ---: | ---: | ---: | ---: |
| Reference, 190 mm | 0.107 | 0 | 0 | 0 |
| Dry, 125 mm | 0.071 | 0 | 0 | 19 |
| Drought, 60 mm | 0.034 | 0 | 266 | 323 |
| Fast recession, 190 mm | 0.040 | 0 | 36 | 48 |
| South out of service | 0.044 | 0 | 215 | 246 |
| East out of service | 0.063 | 0 | 0 | 88 |

The last three columns count **days with a supply interruption** in a repeating 365-day year with a 12 m³ tank. Half the gross draw is in the peak hour and the remainder in the other 23 hours. Excess spills, unmet demand is counted, and the ending volume carries into the next cycle. The raw daily-only results in JSON understate interruptions. At 125 mm with sustained busy demand, 18 m³ still leaves six interruption days. A 20 m³ tank clears that particular trial with only 1.08 m³ remaining at its lowest point. Its footprint would need 10 m² at the same 2 m working depth.

**Compound failure.** Combine 60 mm and 45-day drainage. The people-only option falls to 0.0125 L/s at minimum and loses 28.2 m³ across 34 interruption days. The separate resident hydration comparison (392 L/day at 5.3 L/person) still balances by daily volume. That leaves out guests and hygiene. A contaminated or completely frozen intake could produce nothing. Reserve an independent verified backup or imported clean water before claiming year-round reliability.

## Collection is the other constraint

[WHO chapter 5, §5.3.2 and table 5.1](https://www.ncbi.nlm.nih.gov/books/NBK579449/) distinguishes basic access, typically no more than 20 L/person/day, from intermediate access, about 50 L. The 5.3 L hydration comparison is for most conditions. These are modern comparisons. The project tests both distance and a five-minute round trip, including queues. WHO offers alternative distance or time indicators. Five minutes is not a physiological cutoff.

- **20 L carried.** Residents alone need 1,480 L/day, or 74 full 20 L trips. With 20 guests the delivered total reaches 1,880 L. If supplied by the tank, allowing 15% losses gives 2,212 L/day or 0.0256 L/s. A full tank supplies 130 hours at that draw with inflow cut. Separately account for 780 L for horses and 500 L of workshop water on a busy day. No drinking quality for humans or animals is inferred from river proximity.
- **One river landing.** Straight-line boundary distances span 79–209 m. A single accessible station taking 30 s per container in clear weather or 60 s in winter gives worst idealized times of 7.5 and 11.2 minutes. Real paths, slippery banks, bathing, other users and closure could make this much worse. An inaccessible landing provides no service.
- **Three draw points.** Use the routed walks from the earlier study, speeds 1.1 m/s out and 0.9 loaded or 0.8 and 0.6 on ice. Concentrate half the people’s draw into an hour. Evenly space the arrivals at each assigned tap. For N trips, the last waits max(0, (N−1) × (fill seconds − 3600/N)). This is a stress test with a concentrated peak and regular arrivals. The inn absorbs all guest demand and one floating resident for workload accounting.
- **The queue result.** At 20 L and 0.2 L/s, the busiest winter round trip is 4.63 minutes. With 50 L and 20 guests, the three taps take 23, 73 and 23 peak trips. The busiest has only 36 fills/hour. The last winter trip reaches 65.45 minutes. Residents alone reach 24.21 minutes. The first passing tested rate for the busy case is 0.4 L/s per tap, giving 4.62 minutes and at least 7.45 m residual head on the independent lines. This assumes horses and workshops draw off peak or separately. Test valve and fitting capacity before promising that rate. Alternatives are staggered collection or dedicated connections to the affected inn and new plots 2, 3, 4, 6, 8, 9 and 10 (one-based new plot numbers).

## What makes the mill work

[Old Sturbridge Village](https://www.osv.org/building/sawmill/) describes a rural sawmill busiest in late winter and early spring. This supports seasonal work, while the exact local closure dates are our choice. Herb Crosby's [Leonard mill account, page 1](https://www.maineforestandloggingmuseum.org/wp-content/uploads/2020/04/Leonards-Mills-Sawmill-Description-.pdf#page=1) describes an overshot wheel, gears, crank, connecting rod and reciprocating saw frame. The original indexed document was read, but its live link failed on recheck. Treat 2.24 kW as a sensitivity target and hold any museum production number out of narration until a durable copy is available.

1. Keep the main channel flowing. Test an outlet control at the **upper pool** near the falls. The mapped reference footprint is about 9,914 m². Integrating up to 0.18 m of active depth over wet terrain gives a theoretical 1,784 m³. Actual retention needs a sill and controllable outlet, a spill path, and a survey of the pool margins and leakage. No existing dam or controllable storage was verified.
2. Admit the stored water to the 603 m north flume. Its trial capacity at full design depth remains about 164 L/s after drawdown. Budget 95 m³ to prime it each shift, then 110 L/s for four hours. That uses **1,679 m³**, leaving only 105 m³ of theoretical margin. This is a uniform-flow check. Flume joints, supports nearly 9 m tall, starts and stops, sediment, ice and intake isolation remain substantial construction questions.
3. Deliver 100 L/s to a new bucket wheel with up to 5.21 m effective fall. At 50% conversion this gives 2.56 kW at shaft. The comparison needs about 44% conversion at that flow. At 35% it misses. Use reduction or step-up gearing to suit the measured wheel speed, a counterbalanced crank to move the saw frame and an indexed log carriage. Return water below the wheel and provide a shutoff and bypass. Inspect the actual Fab assembly, torque, gearing and blade load before animating. No timber output or continuous rotation is implied.
4. Stop at low water, on ice, during high water or whenever access or debris makes operation doubtful. The mean modelled intake flow of 39 L/s is far below the 110 L/s shift draw. With the assumed reserve and closures, there were **zero eligible direct-feed days** using daily means. This is why the controllable pool is decisive. Without it, show an idle wheel or redesign the drive.

### Seventy-one analogue water years

The [original USGS daily mean record](https://waterservices.usgs.gov/nwis/dv/?format=rdb&sites=01055000&startDT=1929-10-01&endDT=2000-09-30&parameterCd=00060&statCd=00003) for station 01055000 contains 25,933 consecutive daily entries from October 1929 through September 2000, including 1,402 flagged estimates. [The station description](https://pubs.usgs.gov/wri/wri934076/stations/01055000.html) gives 97.8% forest, just 0.33% lakes and 96.9 square miles. Use that historical area consistently with the [2000 yearbook, printed pp. 132–133](https://pubs.usgs.gov/wdr/2000/me-00-1/report.pdf#page=154). Recalculated monthly means include April 622.7 and May 487.8 ft³/s, matching the published rounded 623 and 488. The yearbook also describes ice effects in one winter.

**This is a climate analogy with very high transfer uncertainty.** The Maine basin is about 148 times larger. [USGS discussion of area transfer](https://pubs.usgs.gov/of/2011/1176/pdf/ofr2011-1176_text_508.pdf#page=13) cautions against transferring flow statistics between unlike basins. Convert the daily sequence to runoff depth (723 mm/year mean), apply that depth to the reconstructed basin, then test half and twice this runoff. Neither flood probabilities nor a measured rating curve can be transferred. A 14-day linear store represents an uncertain lake delay. Retain this as a timing test, without a lake level, evaporation or explicit snowpack model. The domestic patches are outside this surface basin, so their water is never counted as mill supply.

Credit up to 25% of daily flow while leaving at least 10 L/s whenever available. Set aside the whole natural flow below that point. This follows the concept of a [hands-off flow](https://www.naturalresourceswales.gov.uk/permits-and-permissions/water-abstraction-and-impoundment/hydropower/abstraction-rates-for-hydropower/?lang=en), with trial values only. Start empty. Use previously banked water, then credit the day’s refill. At most one shift per day. Bypass and reset storage during the assumed 18 December–15 March closure and at or above 130 L/s, the rounded 95th percentile of the reference smoothed sequence. This is an operational pause, not a bridge design flood. The bridge, forge and eastern access still require the [separate level and scour checks](hydrology.md).

| Calendar | Mean four-hour shifts | What the audience sees |
| --- | ---: | --- |
| January–February | 0 | Closed gate, protected machinery, stacks and repairs |
| March | 3.7 | Cautious restart after thaw |
| April–June | 47.2 | Main cutting season, pauses for high water and debris |
| July–September | 14.4 | Short batches between refills, stacking and maintenance |
| October–November | 16.9 | Autumn recovery and winter stock |
| December | 6.4 | Last cuts, drain and secure the race |

Mean **88.6 shifts/year**, about 355 shaft-hours. The median year gives 91 shifts. The 10th–90th percentile range is 61–114 shifts in this sequence. Half runoff gives 57 mean shifts, double gives 97 as more days cross the fixed high-flow pause. No additional lake delay gives 58 and a 45-day delay gives 120. A 10% refill share gives 40 and a November–April ice closure gives 52. Most importantly, accept these as conditional water windows. They omit breakdowns, loading time, milling demand, freight and labour.

## Reproduction and review

Run `python -m engine.hydrology riverwood` and `python -m engine.seasonal riverwood` with the local base survey and master available. The ignored gauge input is `pipeline/cities/riverwood/research/swift.dat`, the linked USGS tab-delimited response. The historical PDF is cached as `me00.dat`. The four local Perplexity responses `sonar-8.json` to `sonar-11.json` supplied leads. The station record overrules the suggested 96.4 mi² for this historical series. A thermal spring example was unsuitable. An agent review prompted the collection-time, line capacity and source checks.

The outputs never populate verified seasonal supply, approve a layer or modify the live scene. Priorities are evidence for emergent groundwater and low-season recession, a smaller lake-outlet analogue, detailed upper pool and flume sections, safe alternate water access and a real saw load. Keep fuel and timber demand separate.

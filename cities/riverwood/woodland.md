# Can Riverwood sell lumber?

> **Being replaced, 28 December 2026.** The forest is now matched to a real valley: about 355 m³ a year for the village ([forest.md](forest.md)). The figures below still use the older 311 m³ and Swedish growth, until the sheets are redrawn.

> **Changed on 27 December 2026.** The village no longer needs the 603 m mill channel. Its yearly wood allowance now renews the walkways and keeps the wheel and its gap. The totals stay the same. Frost stops the saw for only about 6 days in an ordinary winter, so logs limit it, not water.

**In the 44-person trial, winter fuel and local orders take 264.5 m³ a year. At 54 they take 303.0 m³.** The working forest after pack access could deliver 310.5 m³. The upper case depends on nearly every hectare performing as assumed. The [village budget](budget.md) books no exports.

[44 residents](../../pipeline/cities/riverwood/woodland.png) · [54 residents](../../pipeline/cities/riverwood/woodland_54.png) · [Calculated scenarios](../../pipeline/cities/riverwood/woodland.json) · [Seasonal study](seasonal.md) · [Inputs](city.yaml) · [Model](../../engine/woodland.py)

Read `stages → 44 / 54 → scenarios → local` for the mature village. The 34 and 74 rows are comparisons. All figures are proposed.

## What the camera should see

- Keep working woods beyond the village boundary. Reserve two upland catchments, streamside trees and the existing approach. Hauling poles down an untested slope or across a channel still needs an actual route.
- Allow about **199 / 230 m²** under cover for a year’s firewood stacked 1.5 m high, before aisles. Split storage among premises.
- Give the forge a separate covered charcoal store. Keep log landings and hand-hewing space, a return path for the carriage, dry board racks and a clearly separate local reserve. Use offcuts for heat. The model has no committed firewood or charcoal exports.
- Show an idle saw after the village order is filled. Water can still be flowing.

## 1. The annual wood bill

The primary [Värmland survey, table 6](https://filedn.com/ljdBas5OJsrLJOq6KhtBYC4/forarbeten/sou/1924/sou-1924-42.pdf#page=33) reports 14.82 solid m³ per household for fuel, including cooking. [Its weather correction](https://filedn.com/ljdBas5OJsrLJOq6KhtBYC4/forarbeten/sou/1924/sou-1924-42.pdf#page=63) identifies 1920–21 as the mildest winter of eleven. [The authors' normal-year calculation](https://filedn.com/ljdBas5OJsrLJOq6KhtBYC4/forarbeten/sou/1924/sou-1924-42.pdf#page=65) gives 3.44 m³ of fuel and 4.55 m³ of total household wood per person on permanently occupied farms. Use the household rate plus one extra share for the inn. The difference of 1.11 m³/person supplies the gross nonfuel allowance. These are analogues from another climate and economy.

| Annual local order | 44 people | 54 people |
|---|---:|---:|
| Heat and cooking before slabs | 192.66 m³ | 222.30 m³ |
| Wood for charcoal | 26.56 m³ | 26.56 m³ |
| Other roundwood including hand conversion | 32.67 m³ | 39.37 m³ |
| Sawlogs at 0.2895 m³ each | 58 | 68 |
| Usable slabs returned to fuel | −4.20 m³ | −4.92 m³ |
| **Total delivered wood** | **264.48 m³** | **302.99 m³** |
| Forest needed at trial growth | 72.77 ha | 83.37 ha |

All figures are planning equivalents. Reserve fuel first. Converting Swedish gross stems to 88% wood-only volume is a trial allowance. Apply it to gross growth and gross nonfuel use. Retain the household fuel measurement as a conservative solid wood requirement. The survey discusses old fencing and reused building wood on [printed pp. 42–44](https://filedn.com/ljdBas5OJsrLJOq6KhtBYC4/forarbeten/sou/1924/sou-1924-42.pdf#page=44). There is no separate demolition credit. Only logs actually sawn release slabs.

**Forge.** An assumed repair forge burns 12 kg of charcoal on 180 days. No matching primary daily smithy log was found. This excludes smelting ore. [FAO chapter 6](https://www.fao.org/4/X5328E/x5328e07.htm) gives 6 to 1 as a common mound wood-to-charcoal mass ratio and 4 to 1 with air-dried wood as good practice. Use 6 to 1 as a scenario, with no claim of exact moisture equivalence. At 488 kg/m³ that is 26.56 m³ of wood. Doubling that fuel adds 26.56 m³ and puts 54 over the working limit. The [Wood Fuels Handbook, table 7](https://www.bioenergy.org.nz/documents/resource/Reports/wood-fuels-handbook-fao.pdf#page=15) gives spruce at 20% moisture as 488 kg per solid m³ and 315 kg per stacked m³. One year's stock is a planning allowance. Drying time and shrinkage depend on location, species and storage.

**Works.** The 603 m flume takes 34.98 m³ of boards for its 0.45 m floor and two 0.50 m sides at 40 mm thick. Double for supports and framing, giving 69.97 m³ initially and 3.50 m³/year over 20 years before hewing. The [stone bridge](crossing.md) has no timber deck charge. Its upkeep is open.

**Optional gates** would consume about 390 m³ once. Leave them out pending redesign.

The existing saw cannot supply its own unbuilt race. Initial construction needs staged hand conversion, older equipment, salvaged material or imports. The growth trial adds just 3 m³ of sawn work per new home, six or eight homes over ten years. It excludes the rest of the initial log walls, palisade and foundations. Treat its exports as an upper estimate.

## 2. Where the wood could grow

The [Swedish National Forest Inventory, table 3.31a](https://skogsstatistik.slu.se/pxweb/en/OffStat/OffStat__ProduktivSkogsmark__Tillvaxt/PS_Tillvaxt_a_tab.px/) returns **5.9 m³sk/ha/year** for productive forest in Värmland across all species, midpoint 2020 covering growth years 2016–24. The [SLU unit definition](https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/skogsdata/skogsdata_2012_webb.pdf#page=35) includes stem, bark and top above the stump, excluding branches. This is observed growth in modern managed forests. A historical woodlot may produce much less.

Retain 30% for mortality, protection and extraction losses in the trial. Apply 88% to the remainder for wood without bark, yielding **3.6344 usable m³/ha/year**. Limit suitable sawlogs to 30% of delivered wood. No high-grade timber is created by counting branchwood. The near-term age distribution and actual increment remain unknown.

| Terrain trial inside 2 km | Maximum smoothed grade | Pine marker within | Road marker within | Candidate ha | Usable m³/year |
| --- | ---: | ---: | ---: | ---: | ---: |
| Strict | 25% | 35 m | 250 m | 28.89 | 105.0 |
| Working | 35% | 45 m | 500 m | 85.71 | 311.5 |
| Wider | 45% | 65 m | 500 m | 141.58 | 514.6 |

These are alternative estimates of the same land. The original 100-cell survey contains only 28.71 ha of the working selection. Of the wider 141.58 ha, 69.71 ha is more than a kilometre from the mill. The wider case admits steeper slopes and sparser evidence of tree cover. It is an optimistic boundary, not acquired forest.

- Read 1,394 exterior LAND tiles and 69,615 reference records from Skyrim.esm. The full village grid matches the original. Twelve regional edge samples differ by up to 24 game units. Use the higher seam value for terrain. Ignore the persistent world container when counting LAND at (0, 0), retaining its reference children. No later overrides.
- At 4.2 m spacing, locate enabled, unconditional pine markers excluding dead variants, plus roads, a selected list of building types and three other mill references. Smooth heights with a 6.3 m Gaussian before measuring grades. Each marker is evidence of the intended landscape. It is unsuitable for calculating merchantable stem counts.
- Exclude land at least as close to another mapped mill, within 210 m of the Riverwood mill, within 75 m of selected structures, 30 m of identified wet ground, 25 m of either surface recharge patch or 10 m of the road markers. Remove patches under 0.25 ha using edge connectivity. Some unmarked surface water, settlements, other claims and impassable routes will remain. Euclidean distances are optimistic. Neither river crossings nor skid grades, workforce, animal feed or cutting rights are demonstrated.

The [pack trial](options.md) debits the yard, spur and corridor, leaving 85.44 ha. A balanced 80-year rotation would bring about 0.91 / 1.04 ha due each year for local needs. At 4 m³sk/ha/year, those needs take about 107 / 123 ha. The [northern Värmland comparison, table 1](https://journals.ub.umu.se/index.php/jns/article/download/639/338#page=5) of 21.30 m³ per household would add 84 / 97 m³ of household and inn fuel. Both cases then fail on the working ground.

## 3. How much cutting time exists?

**Main case.** The [471 km² river](river.md) feeds the same mill. Replay the three daily Swedish records through the lake in `engine.hinterland`, checking flow and usable days against [hinterland.json](../../pipeline/cities/riverwood/hinterland.json). Respect ice, the upper 5% flow pause, the 10 L/s reserve and the 25% cap for a 110 L/s diversion. C6 allows 250–272 water days per year, averaging 258.6 on the river study’s 365.25-day basis. Maine gives 259.2. Neither scales up the woodland.

One four-hour shift on each eligible roster day caps C6 at 174–184 shifts. Two people work the first 40 / 47 shifts to fill local orders, then return to other duties. Both villages fill the order in all six years. The assembly, drive, diversion and actual work calendar remain unverified.

**Small-river comparison.** Claude's [support review](../../reviews/riverwood_small_catchment_and_saw.md) identified the three Krycklan records. I retrieved the raw daily flows, checked the site areas in the [SLU field guide, p. 4](https://slu.se/contentassets/5c3a8fb485df42fdbf66bba98ceeac9e/krycklan_field-guide_2025.pdf#page=4), and replayed the existing [operating rules](seasonal.md) independently. C5 gauges the lake outlet, C6 is downstream and C9 provides a larger comparison. The [guide, p. 36](https://slu.se/contentassets/5c3a8fb485df42fdbf66bba98ceeac9e/krycklan_field-guide_2025.pdf#page=36) describes the lake monitoring. The Swedish records already include local storage effects. Use their actual timing first. Adding a further 14-day smoothing period is an optimistic sensitivity.

| SLU record, complete calendar years | Area | Runoff depth | Mean four-hour shifts | With extra smoothing |
| --- | ---: | ---: | ---: | ---: |
| [C5, 2015–20](https://dataportal.eu-interact.org/dataset/timeseries-stream-water-regular-site-5-stortjarn-outlet-2015-01-01-2021-01-24-csv) | 0.65 km² | 381 mm/yr | 40.8 | 59.3 |
| [C6, 2015–20](https://dataportal.eu-interact.org/dataset/timeseries-stream-water-regular-site-6-stortjarnbacken-2015-01-01-2021-01-24-csv) | 1.10 km² | 365 mm/yr | 44.0 | 59.0 |
| [C9, 2008–14](https://dataportal.eu-interact.org/dataset/timeseries-stream-water-regular-site-9-nyangesbacken-2008-01-01-2014-12-31-csv) | 2.88 km² | 340 mm/yr | 44.7 | 58.3 |

Krycklan Catchment Study, Svartberget Research Station, SLU via INTERACT. See [Laudon et al., 2013](https://doi.org/10.1002/wrcr.20520) for project attribution. The three records cover related catchments with different periods and are not independent samples. Their six or seven years are too short to price drought risk. The 71-year Maine sequence remains a wetter case at 723 mm/year and 88.6 mean shifts with the extra delay. Prioritize C6 because its size and position below the lake are closer to the 1.701 km² intake.

The small case needs the controlled upper pool and its 1,679 m³ shift budget. Its C6 sequence gives 55, 36, 61, 18, 28 and 66 shifts. At regular feed, with no initial stock and no deliberate reserve cutting, both populations miss local orders in three years. A common ice calendar and omitted evaporation limit both flow trials.

## 4. Which work should the saw do?

At [Ledyard's operating mill](https://www.ledyardsawmill.org/sash-sawmills/how-the-ledyard-sawmill-works) the demonstration feed is about 0.305 m/min. It has a turbine and a different carriage. Use its feed as a comparison, independent of the inaccessible production claim at Leonard's Mills. At Riverwood, doubling the rate would need a real feed, blade and torque trial. The previous 2.56 kW shaft calculation cannot establish this.

Use a cylindrical log 0.32 m in usable diameter and 3.6 m long. Four squaring passes and five separating passes total 32.4 m of blade travel. Six boards each 3.4 × 0.21 × 0.032 m fit the cross-section with 5 mm kerfs. The log supplies 0.1371 m³ in finished boards from 0.2895 m³, or 47.35% recovery. [FAO's account of Swedish sawmilling](https://www.fao.org/4/x5376e/x5376e03.htm) gives 44–54% across three other systems. It supports a comparison of recovery only. Credit 25% of log volume as usable offcuts. Leave the other 27.65% uncredited for fines, trim, shrinkage and losses. Actual log taper, defects, thickness schedules and dry grades remain open. All board counts below are equivalent units, including thicker local trough stock.

| C6 mean year, wider forest | Usable shifts | Mill output | Local sawn need | Result |
| --- | ---: | ---: | ---: | --- |
| Demonstration feed at 65% cutting time | 44 | 8.77 m³ | 20.02 m³ | Local shortfall |
| Double feed and faster handling | 44 | 17.68 m³ | 20.02 m³ | Local shortfall |
| Faster with extra lake delay | 59 | 23.72 m³ | 20.02 m³ | 3.11 m³ saleable before reserves |
| Hand-hewn framing and faster feed, original handling | 44 | 13.02 m³ | 13.43 m³ | Local shortfall |
| Hand-hewn framing, faster feed and handling | 44 | 17.68 m³ | 13.43 m³ | 3.61 m³ saleable before reserves |

**Working design to test.** Shape supports and a quarter of ordinary household board orders by hand where sections permit. Retain trough skins and thin stock on the saw. [Historic bridge documentation](https://tile.loc.gov/storage-services/master/pnp/habshaer/mn/mn0600/mn0622/data/mn0622data.pdf#page=15) distinguishes heavy hewn timbers from sawn planks. Use 60% of household nonfuel wood directly and 40% as sawlogs before substitution. Hew 3.78 / 4.25 m³ of finished stock at 55% conversion, charging the logs separately. That leaves 7.85 / 9.24 m³ on the saw.

At 0.305 m/min each log consumes 106 minutes cutting plus 57 minutes for returns, positioning, handling and downtime. At double feed the cutting time falls to 53 minutes. The favourable case also reduces other time to 29 minutes per log. These faster trials require a winch, return and staffing test.

### What could be sold?

The `large_river → working_hewn` sensitivity keeps cutting at ordinary speed before access clearing. It banks 12 m³ rounded up to 526 boards, then accepts 85% of excess for sale. The first year offers 13.50 m³ at 44 and zero at 54. At 54 the first sale comes only in year three. These are physical ceilings. Extra felling, saw shifts, drying, a buyer and transport would compete with [paid work](livelihood.md). The main `local` ledger stops at whole logs for local orders.


## Reproduction

Run `python -m engine.woodland riverwood` after the base survey with the existing river study JSON. Run `python -m unittest engine.test_woodland` for regression tests. The study command reruns the regional and mill calculations, reads the local Swift record and the linked SLU CSV downloads in `pipeline/cities/riverwood/research/{c5,c6,c9}.dat`, and writes the ignored map and JSON. The SLU [PxWeb API table](https://skogsstatistik.slu.se/api/v1/en/OffStat/ProduktivSkogsmark/Tillvaxt/PS_Tillvaxt_a_tab.px) query uses mean year code 18, county 17, per-hectare content 1 and species 7. Local metadata and result are `api2.dat` and `varmland.json`. Perplexity leads are `sonar-12.json` through `sonar-15.json`. The original Swedish survey and field guide are cached as `sou.dat` and `guide.dat`. The source links above and [claim ledger](claims.jsonl) distinguish the underlying observations from the design assumptions.

The mapped growth remains a hypothesis. Leave verified annual supply unset. Before booking lumber sales, check woodland tenure, a sample of age classes and grades, a viable haul path, the initial works bill, actual forge and mill duty, and reserve space above high water.

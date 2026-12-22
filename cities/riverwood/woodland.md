# Can Riverwood sell lumber?

**Woodland and production review · 21 December 2026 · 74 residents · proposed**

[Map and comparison](../../pipeline/cities/riverwood/woodland.png) · [Calculated scenarios](../../pipeline/cities/riverwood/woodland.json) · [Seasonal study](seasonal.md) · [Inputs](city.yaml) · [Model](../../engine/woodland.py)

**Keep 74 as a conditional reconstruction.** The working district falls about 72 m³ of wood short each year. A larger managed district could close that gap. Selling boards also requires a faster mill crew, hand-worked framing and a dry reserve. Plan for shipments after good seasons. During construction assume no dependable exports. The analysis establishes neither profitability nor a reliable timber entitlement.

## What the camera should see

- Keep working woods beyond the village boundary. Reserve two upland catchments, streamside trees and the existing approach. Hauling poles down an untested slope or across a channel still needs an actual route.
- A year's firewood allowance fills about **436 stacked m³**, or **291 m² of stack footprint** at 1.5 m high before aisles. One household equivalent is about 23 stacked m³, a row 15.3 m long, 1 m deep and 1.5 m high. Distribute wood between household sheds, the inn and reserve yards. Do not put everything beside the wheel.
- Give the forge a separate covered charcoal store. Keep log landings and hand-hewing space, a return path for the carriage, dry board racks and a clearly separate local reserve. Use offcuts for heat. The model has no committed firewood or charcoal exports.
- In a good season show a modest shipment after restocking. In a poor season show an idle saw and the same racks partly emptied for repairs. Keep actual saw movement and loaded bridge scenes conditional on the outstanding mechanical and structural checks.

## 1. The annual wood bill

The primary [Värmland survey, table 6](https://filedn.com/ljdBas5OJsrLJOq6KhtBYC4/forarbeten/sou/1924/sou-1924-42.pdf#page=33) reports 14.82 solid m³ per household for fuel, including cooking. [Its weather correction](https://filedn.com/ljdBas5OJsrLJOq6KhtBYC4/forarbeten/sou/1924/sou-1924-42.pdf#page=63) identifies 1920–21 as the mildest winter of eleven. [The authors' normal-year calculation](https://filedn.com/ljdBas5OJsrLJOq6KhtBYC4/forarbeten/sou/1924/sou-1924-42.pdf#page=65) gives 3.44 m³ of fuel and 4.55 m³ of total household wood per person on permanently occupied farms. Those imply 255 m³ for 74 people before extra hospitality, compared with 267 m³ using 18 household equivalents. The working case keeps the latter. The difference of 1.11 m³/person provides an independent nonfuel allowance covering buildings, fences and sundries. The Swedish agricultural economy and climate differ from Riverwood.

| Mature village, annual trial | Solid wood equivalent |
| --- | ---: |
| 18 occupied properties × 14.82 | 266.76 m³ |
| Additional common-room and guest cooking allowance at the inn | 14.82 m³ |
| Wood for 2.16 t of forge charcoal | 26.56 m³ |
| Poles, fencing, direct repairs and other unsawn uses | 43.37 m³ |
| 147 sawlogs to supply about 20 m³ of local finished orders | 42.56 m³ |
| Usable slab credit against firewood | −10.64 m³ |
| **Total needed before exports** | **383.43 m³** |

All figures are planning equivalents. Reserve fuel first. Converting Swedish gross stems to 88% wood-only volume is a trial allowance. Apply it to gross growth and gross nonfuel use. Retain the household fuel measurement as a conservative solid wood requirement. The survey discusses old fencing and reused building wood on [printed pp. 42–44](https://filedn.com/ljdBas5OJsrLJOq6KhtBYC4/forarbeten/sou/1924/sou-1924-42.pdf#page=44). There is no separate demolition credit. Only logs actually sawn release slabs. The 383 m³ requirement assumes local production succeeds. If the full local order cannot be cut, unprocessed logs produce no fuel credit.

**Forge.** An assumed repair forge burns 12 kg of charcoal on 180 days. No matching primary daily smithy log was found. This excludes smelting ore. [FAO chapter 6](https://www.fao.org/4/X5328E/x5328e07.htm) gives 6 to 1 as a common mound wood-to-charcoal mass ratio and 4 to 1 with air-dried wood as good practice. Use 6 to 1 as a scenario, with no claim of exact moisture equivalence. At 488 kg/m³ that is 26.56 m³ of wood. Doubling forge days' fuel raises total demand to 410 m³. The [Wood Fuels Handbook, table 7](https://www.bioenergy.org.nz/documents/resource/Reports/wood-fuels-handbook-fao.pdf#page=15) gives spruce at 20% moisture as 488 kg per solid m³ and 315 kg per stacked m³. One year's stock is a planning allowance. Drying time and shrinkage depend on location, species and storage.

**Construction and upkeep.** Assign 60% of nonfuel wood directly and 40% to sawlogs. This split is a hypothesis. Ordinary sawn needs equal 13.69 m³. The 603 m trough, 0.45 m wide with two 0.50 m sides and 40 mm boards, adds 34.98 m³ at first build. The 84 × 4.5 m bridge deck at 75 mm adds 28.35 m³. Double those volumes for a placeholder allowance for supports and framing. That makes **126.67 m³ initially**, or 6.33 m³/year over 20 years. These are quantity allowances only. The actual trestles, piers, abutments, ice loads, rotor, roof, gates and spoilage need a detailed bill.

The existing saw cannot supply its own unbuilt race. Initial construction needs staged hand conversion, older equipment, salvaged material or imports. The growth trial adds just 3 m³ of sawn work per new home, 12 homes over ten years. It excludes the rest of the initial log walls, palisade and foundations. Treat its exports as an upper estimate.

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

The mature baseline needs **105.5 ha**, about 20 ha beyond the working area. A hypothetical 80-year rotation means about 1.32 ha coming due annually with balanced age classes. At 4 m³sk/ha/year the same requirement needs 155.6 ha, exceeding even the wider case. At 2 it needs 311 ha. Even 7.2 needs 86.5 ha. With no slab credit the base requirement grows to 108.4 ha. The [northern Värmland comparison, table 1](https://journals.ub.umu.se/index.php/jns/article/download/639/338#page=5) of 21.30 per household raises this to 139.4 ha, leaving almost no margin in the wider area.

## 3. How much cutting time exists?

Claude's [support review](../../reviews/riverwood_small_catchment_and_saw.md) identified the three Krycklan records. I retrieved the raw daily flows, checked the site areas in the [SLU field guide, p. 4](https://slu.se/contentassets/5c3a8fb485df42fdbf66bba98ceeac9e/krycklan_field-guide_2025.pdf#page=4), and replayed the existing [operating rules](seasonal.md) independently. C5 gauges the lake outlet, C6 is downstream and C9 provides a larger comparison. The [guide, p. 36](https://slu.se/contentassets/5c3a8fb485df42fdbf66bba98ceeac9e/krycklan_field-guide_2025.pdf#page=36) describes the lake monitoring. The Swedish records already include local storage effects. Use their actual timing first. Adding a further 14-day smoothing period is an optimistic sensitivity.

| SLU record, complete calendar years | Area | Runoff depth | Mean four-hour shifts | With extra smoothing |
| --- | ---: | ---: | ---: | ---: |
| [C5, 2015–20](https://dataportal.eu-interact.org/dataset/timeseries-stream-water-regular-site-5-stortjarn-outlet-2015-01-01-2021-01-24-csv) | 0.65 km² | 381 mm/yr | 40.8 | 59.3 |
| [C6, 2015–20](https://dataportal.eu-interact.org/dataset/timeseries-stream-water-regular-site-6-stortjarnbacken-2015-01-01-2021-01-24-csv) | 1.10 km² | 365 mm/yr | 44.0 | 59.0 |
| [C9, 2008–14](https://dataportal.eu-interact.org/dataset/timeseries-stream-water-regular-site-9-nyangesbacken-2008-01-01-2014-12-31-csv) | 2.88 km² | 340 mm/yr | 44.7 | 58.3 |

Krycklan Catchment Study, Svartberget Research Station, SLU via INTERACT. See [Laudon et al., 2013](https://doi.org/10.1002/wrcr.20520) for project attribution. The three records cover related catchments with different periods and are not independent samples. Their six or seven years are too short to price drought risk. The 71-year Maine sequence remains a wetter case at 723 mm/year and 88.6 mean shifts with the extra delay. Prioritize C6 because its size and position below the lake are closer to the 1.701 km² intake.

Apply daily litres per second per km² to Riverwood. The controlled upper pool is still essential, with a 1,679 m³ shift budget, a 25% maximum daily refill share, low-flow reserve, winter closure and the same Maine-derived high-flow pause for comparability. Repeating an ice rule across climates, missing evaporation and uncertain intake works limit precision. Without storage control and a working drive, these shifts cannot be credited.

## 4. Which work should the saw do?

At [Ledyard's operating mill](https://www.ledyardsawmill.org/sash-sawmills/how-the-ledyard-sawmill-works) the demonstration feed is about 0.305 m/min. It has a turbine and a different carriage. Use its feed as a comparison, independent of the inaccessible production claim at Leonard's Mills. At Riverwood, doubling the rate would need a real feed, blade and torque trial. The previous 2.56 kW shaft calculation cannot establish this.

Use a cylindrical log 0.32 m in usable diameter and 3.6 m long. Four squaring passes and five separating passes total 32.4 m of blade travel. Six boards each 3.4 × 0.21 × 0.032 m fit the cross-section with 5 mm kerfs. The log supplies 0.1371 m³ in finished boards from 0.2895 m³, or 47.35% recovery. [FAO's account of Swedish sawmilling](https://www.fao.org/4/x5376e/x5376e03.htm) gives 44–54% across three other systems. It supports a comparison of recovery only. Credit 25% of log volume as usable offcuts. Leave the other 27.65% uncredited for fines, trim, shrinkage and losses. Actual log taper, defects, thickness schedules and dry grades remain open. All board counts below are equivalent units, including thicker local deck and trough stock.

| C6 mean year, wider forest | Usable shifts | Mill output | Local sawn need | Result |
| --- | ---: | ---: | ---: | --- |
| Demonstration feed at 65% cutting time | 44 | 8.77 m³ | 20.02 m³ | Local shortfall |
| Double feed and faster handling | 44 | 17.68 m³ | 20.02 m³ | Local shortfall |
| Faster with extra lake delay | 59 | 23.72 m³ | 20.02 m³ | 3.11 m³ saleable before reserves |
| Hand-hewn framing and faster feed, original handling | 44 | 13.02 m³ | 13.43 m³ | Local shortfall |
| Hand-hewn framing, faster feed and handling | 44 | 17.68 m³ | 13.43 m³ | 3.61 m³ saleable before reserves |

**Working design to test.** Shape supports and a quarter of ordinary household board orders by hand where sections permit. Retain the deck, trough skins and thin stock on the saw. [Historic bridge documentation](https://tile.loc.gov/storage-services/master/pnp/habshaer/mn/mn0600/mn0622/data/mn0622data.pdf#page=15) distinguishes heavy hewn timbers from sawn planks. The trial substitutes 6.59 m³ of finished timber at 55% conversion, charging 11.98 m³ of suitable logs separately. That leaves 13.43 m³ of local sawn orders and requires 384.8 m³ of wood before exports. A typical 44-shift year at higher productivity takes about 391.5 m³ including the extra logs, or about 108 effective hectares. Plan more for ecological and route uncertainty.

At 0.305 m/min each log consumes 106 minutes cutting plus 57 minutes for returns, positioning, handling and downtime. At double feed the cutting time falls to 53 minutes. The favourable case also reduces other time to 29 minutes per log. Keeping it at 57 minutes raises the local break-even from 34 to 46 shifts. Test the winch, skid ramp, log turn, carriage return and staffing. Hand-hewing also takes labour from four proposed woodland and hauling households and two mill and carpentry households. No free labour or proven staffing schedule is implied.

### Why the village needs a board reserve

Start with no boards, satisfy local orders, restock to 12 m³ rounded up to 526 boards, then sell 85% of any excess, rounding down. The remainder is downgraded and gets no further credit. The model carries stock across years without decay and conservatively floors the log count each year. The C6 sequence below assumes the improved crew, hand-hewing and wider forest.

| Analogue year | Shifts | Boards made | Used locally | Sold | Downgraded | Closing stock |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2015 | 55 | 966 | 588 | 0 | 0 | 378 |
| 2016 | 36 | 630 | 588 | 0 | 0 | 420 |
| 2017 | 61 | 1,074 | 588 | 323 | 57 | 526 |
| 2018 | 18 | 312 | 588 | 0 | 0 | 250 |
| 2019 | 28 | 492 | 588 | 0 | 0 | 154 |
| 2020 | 66 | 1,158 | 588 | 168 | 30 | 526 |

Sales total **491 boards or 11.22 m³ over six years**, averaging **1.87 m³/year** while building the reserve. The two short years use 8.50 m³ of prior production. The 3.57 m³/year net surplus in the JSON assumes the starting stock is restored over the full sequence without building a new reserve. It cannot be promised each year. The lower C5 sequence sells just 1.04 m³/year starting empty. C9 starts with a 96-board shortage even though later years have a surplus. A 0.75 m³ nominal cart would require roughly ten and six trips for the two C6 sales, subject to actual board packing, wagon dimensions, weight and bridge checks.

During the twelve-home expansion the improved C6 sequence still leaves 256 board equivalents unfilled across the short years from an empty start. Prioritize work on the village and expect outside timber or a longer construction period. Export only stock independently verified as surplus. Neither market price nor food imports can be inferred from this volume.

## Reproduction

Run `python -m engine.woodland riverwood` after the base survey. It reruns the regional and mill calculations, reads the local Swift record and the linked SLU CSV downloads in `pipeline/cities/riverwood/research/{c5,c6,c9}.dat`, and writes the ignored map and JSON. The SLU [PxWeb API table](https://skogsstatistik.slu.se/api/v1/en/OffStat/ProduktivSkogsmark/Tillvaxt/PS_Tillvaxt_a_tab.px) query uses mean year code 18, county 17, per-hectare content 1 and species 7. Local metadata and result are `api2.dat` and `varmland.json`. Perplexity leads are `sonar-12.json` through `sonar-15.json`. The original Swedish survey and field guide are cached as `sou.dat` and `guide.dat`. The source links above and [claim ledger](claims.jsonl) distinguish the underlying observations from the design assumptions.

The mapped growth remains a hypothesis. Leave verified annual supply unset. Before booking lumber sales, check woodland tenure, a sample of age classes and grades, a viable haul path, the initial works bill, actual forge and mill duty, and reserve space above high water.

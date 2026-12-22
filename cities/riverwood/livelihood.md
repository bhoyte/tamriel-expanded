# Can Riverwood keep 74 residents through winter?

**Keep 74 as the upper design trial. Hold the additional homes at proposal stage.** The village can cover its modelled local chores with 40 full work equivalents and access to the wider forest. In the busy inn case it needs 3,353 paid days outside. Seasonal forest and harvest jobs provide about 1,630. The village also needs suppliers well beyond the five farm districts screened here.

[Calendar and supply map](../../pipeline/cities/riverwood/livelihood.png) · [All cases and monthly accounts](../../pipeline/cities/riverwood/livelihood.json) · [Inputs](city.yaml) · [Engine](../../engine/livelihood.py) · [Claims](claims.jsonl)

## The decision

Use the [previous food study](food.md) as the annual shopping list. Its positive case assumed 20 workers could each find 180 days of paid work. The new test asks when the work is offered, how many people can leave and whether payment comes before the next purchase. The earlier 3,800-day local allowance and opening cash estimate give way to task budgets and monthly settlement here. The alternative calendars share the same 74 residents and 18 premises. No hired help, fish, unproven board revenue or payment between neighbours counts as outside income.

The favourable comparison uses ten guest-days daily when open and two when bulk carts stop. It charges 2d for a meal and bed and **2d gross** per visiting horse-day. Imported hay and oats, including loss, stay in the bill. The inn brings in 5,380d and horses 2,690d. Sixty paid repairs bring 274d within the 180 forge days. Against 18,702d delivered, outside earnings must cover 10,358d. The unit d compares English purchasing power at the later [Clark prices and wages](food.md#who-pays). The 3.089d net outside day assumes one quarter craft work, three quarters farm work and 10% costs.

| Hiring pattern, same busy inn unless indicated | Paid days across six replays | Annual margin, d |
| --- | ---: | ---: |
| Earlier ordinary traffic and fee, seasonal work | 1,633–1,646 | −9,453 to −9,413 |
| Winter forest only | 908–921 | −7,553 to −7,513 |
| Winter forest plus late harvest | 1,628–1,641 | −5,328 to −5,288 |
| Same, 4d gross per visiting horse | 1,628–1,641 | −2,638 to −2,598 |
| Jobs every available open-road workday, winter jobs excluded | 2,718–2,761 | −1,961 to −1,828 |
| Same open-road work, 4d horse charge | 2,718–2,761 | +729 to +862 |
| Seasonal plus 15 days offered per worker in each of six other months | 3,339–3,366 | −43 to +41 |
| Seasonal plus 16 days offered per worker in each of those months | 3,405–3,442 | **+161 to +276** |
| Flexible annual contract including winter | 3,600 | +764 |

These are different model years from the [2015–20 C6 flow sequence](woodland.md), with the same prices, population and weather assumptions for farming. They sample saw workload, not the probability of a famine. The favourable 16-day case leaves just 0.9–1.5% of the bill. In that case every replay loses money if any one of these changes applies.

| Change on its own | Yearly loss, d |
| --- | ---: |
| All outside days at farm rates | 891–993 |
| Home duties rise from 2 h 40 min to 3 h 30 min per premise daily | 861–1,096 |
| Average food energy rises to 2,800 kcal | 1,138–1,286 |
| Guest traffic falls to four daily when open and one in winter | 2,054–2,131 |
| Garden harvest halves and crops and fodder cost 50% more | 5,804–5,919 |

In the first flow year, the seasonal budget alone lacks the value of **15.24 t of wheat** at the comparison price. A grant or a contract paid in grain would have to replace that much purchasing power, with carriage still paid. Do not count the same grain as both wages and a free shipment. The six-year woodland sale trial adds only about 512d across all six years. Even a balanced recurring budget leaves taxes, clothing, debt service, replacement stock and initial construction to fund.

## The working calendar

One work equivalent supplies 220 eight-hour days. Test ten equivalents across the retained premises and 8, 5, 2, 8 and 7 across the five proposed household groups in city.yaml. These are pooled adult workloads. The model has no age census or proof that every skill, team and family obligation can be covered on a particular day. Reducing the pool to 34 leaves 1,166–1,208 seasonal paid days. Any shortage in local tasks is reported separately.

The table is the actual first model year. The last two work columns compare alternative schedules. An order is 20 loaded arrivals in the busy trial. Work is counted in whole days after rounding monthly local totals up.

| Month | Capacity | Local | Mill shifts within local | Seasonal paid | With 16-day offer | Orders |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Jan | 720 | 438 | 0 | 240 | 240 | 0 |
| Feb | 640 | 397 | 0 | 240 | 240 | 0 |
| Mar | 720 | 436 | 0 | 240 | 240 | 0 |
| Apr | 720 | 422 | 9 | 0 | 298 | 1 |
| May | 760 | 457 | 20 | 0 | 303 | 1 |
| Jun | 760 | 419 | 7 | 0 | 320 | 1 |
| Jul | 800 | 419 | 5 | 0 | 320 | 1 |
| Aug | 840 | 408 | 4 | 360 | 360 | 1 |
| Sep | 800 | 402 | 4 | 360 | 360 | 1 |
| Oct | 760 | 415 | 1 | 0 | 320 | 1 |
| Nov | 640 | 415 | 3 | 0 | 225 | 0 |
| Dec | 640 | 446 | 2 | 194 | 194 | 0 |
| **Total** | **8,800** | **5,074** | **55** | **1,634** | **3,420** | **7** |

The tight months are visible in the gaps. December can release only 194 of the 240 offered days. April, May and November use their full remaining labour in the 16-day case. The crew needs paid assignments in **April–July and October–November**, on top of the winter and harvest opportunities. A district road, bridge, cart or timber contract could employ them on other estates with employer-supplied teams. No employer, lawful timber rights or regular demand has been established. Internal road upkeep is already an expense.

### Basis for the work windows

- [Birrell, printed p. 106](https://www.bahs.org.uk/AGHR/PDFS/VOLUMES/AGHR17.pdf#page=123) infers roughly 48 days of paid fencing, felling and other work for one Longden smallholder in 1308–09. Use 48 as a test, distributed over December–March. [Swedish farm diary study, p. 324](https://zalozba.upr.si/ISBN/978-961-7023-03-9/files/basic-html/page327.html) reports winter charcoal delivery and logging in those months. Its nineteenth-century circumstances differ from medieval England.
- [Claridge, Delabastita and Gibbs, p. 26](https://www.lse.ac.uk/asset-library/information/wp360.pdf#page=28) describe a six- or eight-week harvest. Test 18 paid days in August and 18 in September for each of 20 people. [Whittle and Jiang, Tables 5 and 11](https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/72_2_Whittle&Jiang.pdf#page=11) show 4,864 of 6,691.25 equivalent days of recorded **women’s** agricultural work in July–September. The original table resolves an ambiguity in the search summary. A named worker’s days at one estate cannot establish annual employment across all employers.
- [Helander’s Finnish forestry study](https://www.silvafennica.fi/article/7089/select) reports 0.3 worker-days and 0.2 horse-days per harvested m³, with about 90–100 days of felling available. The village trial adds 0.6 worker-days/m³ for splitting and handling. It uses both resident horses as available work animals and gives no outside employer their services. The match between twentieth-century state forestry and local tools is uncertain. The light resident ration and travel effort still need a haul test.
- [London Roll A 19, 1373–74](https://www.british-history.ac.uk/plea-memoranda-rolls/vol2/pp163-181) limits hay to 2d per day and night per horse and prices oats at 6d/bushel. At 5.44 kg of oats a day the combined trial is about 4d gross. This is an urban regulated price. At Clark prices those oats and 6.35 kg of hay cost about 1.62d including losses before carriage or labour. No rural occupancy record supports ten paying guests every open day.

### Local work comes first

Use the wider forest, hand-hewing and fast handling scenario. Count all the wood processed in each replay, even if no sale income is credited. Annual harvesting varies from 375 to 405 m³, beyond the 312 m³ working woodland estimate. Assign 92% to December–March, the rest to November. Timber, dry fuel and board stocks must carry between seasons. The monthly calendar presumes those stores already exist. Each recorded four-hour saw shift takes two workers. Count 120 days for kilns and hewing, 100 for gardens and preservation, 250 for works and two hours per inbound load for handling. Each month also carries forge time, resident team care, store and inn overhead, domestic chores including water, guest service and grinding from the food model. The 34-equivalent and extra-care tests show the risk of undercounting domestic labour. Daily peaks, injuries, travel between sites and individual skills can only tighten the pooled calendar.

## Where food would come from

The 2,142-cell survey covers Tamriel X −30 to 20, Y −28 to 13. It checked the enlarged grid against the original 100 tiles and retained the same 0.307 ha garden result. Apply the [food study ground exclusions](food.md#what-the-ground-can-supply) to five 600 m search circles outside the local 650 m. Assign overlapping ground once to the nearest centre and reject connected pieces smaller than 0.25 ha. The first three centres are verified windmill pivots. The last two are named exterior cell centres with less positional precision.

| Possible source | Candidate ha | Direct distance from outer bridge approach | Minimum horizontal run at 7.5% |
| --- | ---: | ---: | ---: |
| Pelagia | 5.19 | 620 m | 1,838 m |
| Chillfurrow | 1.05 | 848 m | 1,754 m |
| Battle-Born | 5.39 | 1,042 m | 1,838 m |
| Loreius | 3.04 | 2,107 m | 2,821 m |
| Rorikstead | 5.58 | 3,860 m | 3,860 m |

Compare the designed approach endpoint to nearest sampled ground at each centre. Take the larger of plan distance and absolute elevation change divided by 0.075. Pelagia lies about 138 m below the approach. The loaded climb needs almost three times the straight-line distance. No route through the bends, water crossings, snow, walls or switchbacks is proved. Retain the ten paid miles sensitivity from the earlier price exercise pending an actual road solution.

Together the circles contain **20.26 ha** of candidates, or 60.34 ha using slope alone. Dropping the circles and applying the field filter to the whole survey outside the local ring gives **85.06 ha**. The regional screen is sensitive to road markers and compressed geography. It cannot establish the total arable area of Whiterun Hold. Even granting every qualifying hectare in the five circles to a wheat rotation yields only 2.32 t of saleable wheat under the trial shares. The busy inn case imports 19.82 t.


### Marketable output

A retail buyer needs the share that producers actually sell. The first food estimate asked how much land would grow the grain after seed. This one reserves a share for growers and other uses. Each number is a comparison, with no proof these farms sold to Riverwood.

- The [Harmondsworth account synthesis](https://www.british-history.ac.uk/vch/middx/vol4/pp10-15) reports roughly a third of gross wheat sold in the late fourteenth century. [Winchester’s Wiltshire estates](https://www.british-history.ac.uk/vch/wilts/vol4/pp7-42) sold 12–50% of oats. Use a third and a quarter of [Pretty’s 515 and 530 kg/ha gross yields](https://www.bahs.org.uk/AGHR/PDFS/VOLUMES/AGHR38.pdf#page=4), capped at gross less seed. Charging seed against the sale share again would count it twice.
- [Broadberry, Campbell and van Leeuwen, Table 4C](https://www.basvanleeuwen.net/bestanden/agricenglandpre1500.pdf#page=18) estimate 5.61 hL/ha pulses after seed in 1350–99. Use 26 kg/35.239 L as a pea proxy and sell 30%. For the busy case this means 115.46 ha wheat, 76.66 ha oats and 19.93 ha pulses sown annually. Two thirds cropped brings rotation to **318.07 ha**. Add separate hay at 1.5 t/ha with 40% sold and vegetables at 8 t/ha with 50% sold. The total is **344.41 ha**, or 269.71 ha at ordinary traffic. Those sale fractions, meadow productivity and separate parcels are assumptions. Lower visitor demand reduces land needs and income simultaneously.
- [Biddick, Peterborough Abbey accounts, Table 26](https://publishing.cdlib.org/ucpressebooks/public/book/the-other-economy-pastoral-husbandry-on-a-medieval-estate.html) gives 247 lactating cows in 1307–08. Of 3,290 lb butter and 16,342 lb cheese, the estate sold 37.9% and 50.9%. That is about 2.29 kg marketed butter and 15.28 kg marketed cheese per lactating cow. The larger of the two required herds controls because the products share cows. At the busy inn the original basket implies **577 cow equivalents** across suppliers. Replacing 40 g butter and 45 g cheese with 15 g and 90 g daily gives **217**, still 2,500 kcal and about 20% of energy from fat with the recalculated wholemeal. This saves only about 241d a year. It does reduce pressure on the scarcest dairy product. Dairy pasture, winter feed for those herds, cattle replacements and competing buyers remain additional constraints.

The more plausible direction is procurement through a wider Whiterun market, with feed and bulk grain contracted separately and preserved dairy pooled across many holdings. The trader would also need outside salt and repair iron suppliers. The survey establishes none of their surpluses, concessions or prices.

## Carrying the winter

Use a common 365-day provision year from 1 April. Bulk wagons run through 1 December. Seven equal orders arrive at 35-day intervals on 1 April, 6 May, 10 June, 15 July, 19 August, 23 September and 28 October. These are accounting dates for batches of carts. Actual dispatch and unloading need staggering. A 1 September grain release leaves **five orders, 14.16 t of wheat**, dependent on last year's crop and its storage. Harvest wages earned in September cannot fund the first five purchases without credit.

Daily stock after use returns to the initial 30-day buffer by 31 March with all deliveries. If order seven fails, modelled oats run short on **26 December**, hay on **25 January** and human staples on **6 March**. This assumes unchanged inn custom, continued demand and no relief shipment. A ration change or early warning changes those dates.

To survive that missed order with zero stock left at reopening, pre-position another **4.56 t** beyond the normal buffer, including 1.10 t oats, 1.49 t hay and 1.31 t wheat. That is twelve additional loads costing about 1,363d once at the comparison prices. Allow about **27.12 t peak imported capacity** if everything arrives and the extra stock stays in reserve. Rotate the stock and replace it after a loss. This allowance does not cover two missed orders or spoilage beyond the annual model.

The cash test buys the normal opening buffer separately, prepays each order before that month's earnings and settles outside work, guest receipts and one twelfth of repairs at month end. At the 16-day offer the maximum first-year cash requirement is about **8,325d** before the extra contingency. A seasonal-only opening float of 12,159d still ends the year with a recurring deficit. These are liquidity tests, independent of whether a lender is willing to advance them.

## What to show and what to verify

Keep the original mill and farm identities. Allow space for an uphill staging yard, covered grain bins, a separate fodder barn and a cellar. Show seasonal stack depletion and inward traffic at the bridge. Avoid assigning a named farm a guaranteed harvest, showing uninterrupted winter milling or promising a specific population in narration.

First test the loaded route from the three northern farms to the bridge. Then establish a credible outside employer, grain advances and winter access, or compare smaller occupied stages with their own workforce and service demand. Earlier spring yield, winter collection, forest tenure and structural load questions remain open. No placement or layer approval follows from this exercise.

### Reproduction

Run `python -m engine.livelihood riverwood` after the [woodland prerequisites](woodland.md#reproduction). This rebuilds the expanded map and recomputes the C6 monthly shifts from daily flow. It uses the same local Skyrim.esm master and keeps the map and JSON under the ignored pipeline folder. Run `python -m unittest engine.test_livelihood` for synthetic conservation tests. All scenario inputs live in city.yaml.

The [agent review](../../reviews/riverwood_inn_and_outside_work.md) and four Perplexity queries in research/sonar-20.json through sonar-23.json supplied leads. The text uses the linked studies and account editions checked directly. The translated embassy page was inaccessible and has no role in the prices. The diary and estate studies are historical analogues. No original manuscript inspection is claimed.

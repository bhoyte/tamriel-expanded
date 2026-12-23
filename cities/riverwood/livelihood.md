# How much paid work can Riverwood spare?

**At 44 residents, seasonal offers fill 850 paid days. At 54 they fill 1,056.** Even before the uphill transfer, the busy inn needs 1,600 / 2,184 days at the assumed wage. Six extra months of employment bring the smaller case just above water until the carrier is paid. See the [full budget](budget.md).

[44 residents](../../pipeline/cities/riverwood/livelihood.png) · [54 residents](../../pipeline/cities/riverwood/livelihood_54.png) · [All cases and monthly accounts](../../pipeline/cities/riverwood/livelihood.json) · [Inputs](city.yaml) · [Engine](../../engine/livelihood.py) · [Claims](claims.jsonl)

## The decision

This calendar unpacks the [annual food screen](food.md). It keeps the two-wage cart minimum and whole-lot delivery dates. The [pack study](options.md) changes the minimum to three, adds the transfer and reschedules unloading. Use that study for the village bill.

The favourable comparison uses ten guest-days daily when open and two when bulk carts stop. It charges 2d for a meal and bed and **2d gross** per visiting horse-day. Imported hay and oats, including loss, stay in the bill. The inn brings in 5,380d and horses 2,690d. Sixty paid repairs bring 274d within the 180 forge days. Food, fodder, salt, iron and delivery cost 13,284d / 15,090d. The unit d compares English purchasing power at the later [Clark prices and wages](food.md#who-pays). The 3.089d net outside day assumes one quarter craft work, three quarters farm work and 10% costs.

| Preliminary cart case | 44 paid days | 44 balance | 54 paid days | 54 balance |
|---|---:|---:|---:|---:|
| Winter forest work only | 442 | −3,575d | 561 | −5,013d |
| Add August and September harvest | 850 | −2,315d | 1,056 | −3,484d |
| Also offer 16 days in each remaining month | 1,662 | +194d | 2,112 | −222d |
| Same extended offer, quiet inn | 1,833 | −1,768d | 2,255 | −2,270d |
| Same extended offer, half harvest and dear crops | 1,662 | −4,224d | 2,112 | −5,194d |

In `stages → 44 / 54 → cases`, compare `seasonal`, `add16`, `add16_quiet` and `add16_lean`. All six large-river C6 replays meet local saw orders on the same monthly schedule. The poor harvest holds employer demand constant. A regional shortage could also cut hiring.

## The working calendar

One work equivalent supplies 220 eight-hour days. Test ten equivalents across the retained premises and prorate the upper trial’s 8, 5, 2, 8 and 7 by the five occupied household groups in city.yaml. These are pooled adult workloads. The model has no age census or proof that every skill, team and family obligation can be covered on a particular day. The resulting 25 / 29 equivalents can supply 5,500 / 6,380 days. At most 12 / 14 can work away at once.

Each row gives local days and paid days under the extended offer (`add16`). In the seasonal case only December–March and August–September pay. Local work takes 3,838 / 4,249 days annually in this cart trial.

| Month | 44 local | 44 paid | 54 local | 54 paid |
|---|---:|---:|---:|---:|
| Jan | 315 | 135 | 355 | 167 |
| Feb | 287 | 113 | 322 | 142 |
| Mar | 335 | 115 | 373 | 149 |
| Apr | 340 | 110 | 370 | 152 |
| May | 349 | 126 | 388 | 163 |
| Jun | 321 | 154 | 351 | 200 |
| Jul | 320 | 180 | 352 | 224 |
| Aug | 310 | 215 | 342 | 252 |
| Sep | 307 | 193 | 337 | 243 |
| Oct | 320 | 155 | 352 | 199 |
| Nov | 313 | 87 | 346 | 118 |
| Dec | 321 | 79 | 361 | 103 |

### Basis for the work windows

- [Birrell, printed p. 106](https://www.bahs.org.uk/AGHR/PDFS/VOLUMES/AGHR17.pdf#page=123) infers roughly 48 days of paid fencing, felling and other work for one Longden smallholder in 1308–09. Use 48 as a test, distributed over December–March. [Swedish farm diary study, p. 324](https://zalozba.upr.si/ISBN/978-961-7023-03-9/files/basic-html/page327.html) reports winter charcoal delivery and logging in those months. Its nineteenth-century circumstances differ from medieval England.
- [Claridge, Delabastita and Gibbs, p. 26](https://www.lse.ac.uk/asset-library/information/wp360.pdf#page=28) describe a six- or eight-week harvest. Test 18 paid days in August and 18 in September for each available worker. [Whittle and Jiang, Tables 5 and 11](https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/72_2_Whittle&Jiang.pdf#page=11) show 4,864 of 6,691.25 equivalent days of recorded **women’s** agricultural work in July–September. The original table resolves an ambiguity in the search summary. A named worker’s days at one estate cannot establish annual employment across all employers.
- [Helander’s Finnish forestry study](https://www.silvafennica.fi/article/7089/select) reports 0.3 worker-days and 0.2 horse-days per harvested m³, with about 90–100 days of felling available. The village trial adds 0.6 worker-days/m³ for splitting and handling. It uses both resident horses as available work animals and gives no outside employer their services. The match between twentieth-century state forestry and local tools is uncertain. The light resident ration and travel effort still need a haul test.
- [London Roll A 19, 1373–74](https://www.british-history.ac.uk/plea-memoranda-rolls/vol2/pp163-181) limits hay to 2d per day and night per horse and prices oats at 6d/bushel. At 5.44 kg of oats a day the combined trial is about 4d gross. This is an urban regulated price. At Clark prices those oats and 6.35 kg of hay cost about 1.62d including losses before carriage or labour. No rural occupancy record supports ten paying guests every open day.

### Local work comes first

The [working forest](woodland.md) supplies 264.5 / 303.0 m³ in the mature trial. Hew supports and a quarter of the household board order. Book only the first 40 / 47 regular shifts required for the remainder. Assign 92% to December–March, the rest to November. Timber, dry fuel and board stocks must carry between seasons. The monthly calendar presumes those stores already exist. Each recorded four-hour saw shift takes two workers. Count 120 days for kilns and hewing, 100 for gardens and preservation, 250 for works and two hours per inbound load for handling. Each month also carries forge time, resident team care, store and inn overhead, domestic chores including water, guest service and grinding from the food model. The reduced labour and extra-care tests show the risk of undercounting domestic labour. Daily peaks, injuries, travel between sites and individual skills can only tighten the pooled calendar.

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

Together the circles contain **20.26 ha** of candidates, or 60.34 ha using slope alone. Dropping the circles and applying the field filter to the whole survey outside the local ring gives **85.06 ha**. The regional screen is sensitive to road markers and compressed geography. It cannot establish the total arable area of Whiterun Hold. Even granting every qualifying hectare in the five circles to a wheat rotation yields only 2.32 t of saleable wheat under the trial shares. The busy inn case imports 12.51 / 14.95 t.


### Marketable output

A retail buyer needs the share that producers actually sell. The first food estimate asked how much land would grow the grain after seed. This one reserves a share for growers and other uses. Each number is a comparison, with no proof these farms sold to Riverwood.

- The [Harmondsworth account synthesis](https://www.british-history.ac.uk/vch/middx/vol4/pp10-15) reports roughly a third of gross wheat sold in the late fourteenth century. [Winchester’s Wiltshire estates](https://www.british-history.ac.uk/vch/wilts/vol4/pp7-42) sold 12–50% of oats. Use a third and a quarter of [Pretty’s 515 and 530 kg/ha gross yields](https://www.bahs.org.uk/AGHR/PDFS/VOLUMES/AGHR38.pdf#page=4), capped at gross less seed. Charging seed against the sale share again would count it twice.
- [Broadberry, Campbell and van Leeuwen, Table 4C](https://www.basvanleeuwen.net/bestanden/agricenglandpre1500.pdf#page=18) estimate 5.61 hL/ha pulses after seed in 1350–99. Use 26 kg/35.239 L as a pea proxy and sell 30%. The busy case needs 72.89 / 87.08 ha wheat, 76.66 ha oats and 12.58 / 15.03 ha peas. At two thirds cropped, rotation takes **243.20 / 268.16 ha**. Add hay at 1.5 t/ha with 40% sold and vegetables at 8 t/ha with 50% sold. The total is **268.99 / 294.13 ha**. Halving cereal gross yields before seed, net pulse yields, hay and vegetables raises this to **744 / 794 ha**. Market shares and separate parcels are assumptions.
- [Biddick, Peterborough Abbey accounts, Table 26](https://publishing.cdlib.org/ucpressebooks/public/book/the-other-economy-pastoral-husbandry-on-a-medieval-estate.html) gives 247 lactating cows in 1307–08. Of 3,290 lb butter and 16,342 lb cheese, the estate sold 37.9% and 50.9%. That is about 2.29 kg marketed butter and 15.28 kg marketed cheese per lactating cow. The larger of the two required herds controls because the products share cows. At the busy inn the original basket implies **364 / 435 cow equivalents** across suppliers. Replacing 40 g butter and 45 g cheese with 15 g and 90 g daily gives **137 / 164**, still 2,500 kcal and about 20% of energy from fat with the recalculated wholemeal. This saves about 153 / 182d a year on the preliminary bill. It does reduce pressure on the scarcest dairy product. Dairy pasture, winter feed for those herds, cattle replacements and competing buyers remain additional constraints.

The more plausible direction is procurement through a wider Whiterun market, with feed and bulk grain contracted separately and preserved dairy pooled across many holdings. The trader would also need outside salt and repair iron suppliers. The survey establishes none of their surpluses, concessions or prices.

## Carrying the winter

Use a common 365-day provision year from 1 April. Bulk wagons run through 1 December. Seven equal orders arrive at 35-day intervals on 1 April, 6 May, 10 June, 15 July, 19 August, 23 September and 28 October. These are accounting dates for batches of carts. Actual dispatch and unloading need staggering. A 1 September grain release leaves **five orders, 8.94 / 10.68 t of wheat**, dependent on last year's crop and its storage. Harvest wages earned in September cannot fund the first five purchases without credit.

With all seven lots, the opening stock remains at the end of March. Miss the last batch and both busy cases run out of oats on 26 December and hay on 25 January. The first shortages of human staples follow on 3 / 4 March.

To reach reopening with no remaining buffer after a missed order, pre-position another 3.86 / 4.09 t, with enough space and credit to carry it. This tests one lost lot only.

The cash test buys the normal opening buffer separately, prepays each order before that month's earnings and settles outside work, guest receipts and one twelfth of repairs at month end. The [pack comparison](options.md) also prices the initial uphill delivery. A loan solves only the timing problem.

## What to show and what to verify

Keep the original mill and farm identities. Allow space for an uphill staging yard, covered grain bins, a separate fodder barn and a cellar. Show seasonal stack depletion and inward traffic at the bridge. Avoid assigning a named farm a guaranteed harvest, showing uninterrupted winter milling or promising a specific population in narration.

First test the loaded route from the three northern farms to the bridge. Then establish a credible outside employer, grain advances and winter access, or compare smaller occupied stages with their own workforce and service demand. Earlier spring yield, winter collection, forest tenure and structural load questions remain open. No placement or layer approval follows from this exercise.

### Reproduction

Run `python -m engine.livelihood riverwood` after the [woodland prerequisites](woodland.md#reproduction). This rebuilds the expanded map and recomputes the C6 monthly shifts from daily flow. It uses the same local Skyrim.esm master and keeps the map and JSON under the ignored pipeline folder. Run `python -m unittest engine.test_livelihood` for synthetic conservation tests. All scenario inputs live in city.yaml.

The [agent review](../../reviews/riverwood_inn_and_outside_work.md) and four Perplexity queries in research/sonar-20.json through sonar-23.json supplied leads. The text uses the linked studies and account editions checked directly. The translated embassy page was inaccessible and has no role in the prices. The diary and estate studies are historical analogues. No original manuscript inspection is claimed.

# Who feeds Riverwood?

The later [monthly study](livelihood.md) replaces the flat local labour allowance and refines the credit and storage estimates. Both horse fees here are gross receipts. Imported fodder is charged separately in the purchase bill.

**Keep 74 as a conditional trade settlement. The working budget fails.** Even at the later, more favourable wage comparison the village runs out of available labour before it pays for the basket. A busy inn, separately billed stabling and a large outside contract can cover an ordinary year. One poor harvest wipes out nearly seven such years of surplus. The extra 12 homes should depend on evidence for customers, farms, credit and a workable calendar.

See the [local map and comparison](../../pipeline/cities/riverwood/food.png), [annual balances](../../pipeline/cities/riverwood/food.json), [inputs](city.yaml), [calculation](../../engine/food.py) and [claims](claims.jsonl). The model covers recurring food, preservation, fodder, repair iron and inbound carriage once the village is built. Housing construction, rents, taxes, clothing, replacement animals, initial works and debt service are still outside this bill. Even the positive case has little room for them.

## What the ground can supply

The base master contains ten potato, ten cabbage and nine leek plant references and no wheat plants within 250 trial metres of the mill, filtering disabled and parent-controlled references. These are garden cues. Three FarmhouseWindMillWR references lie 838, 1,110 and 1,311 m away in plan at the chosen scale. No cart route, harvest, particular supplier or ownership follows from those distances. Credit zero fish, hunting, household livestock products and wild food until there is a catch or feed balance.

The [woodland survey](woodland.md) supplies the height grid, water approximation and forest masks. In a 180–650 m ring, 6.23 ha meet a 12% grade limit even before exclusions. Smooth heights over 6.3 m. Keep out of all three woodland selections, within 12 m of pine markers, 30 m of water, 25 m of possible spring areas, 45 m of selected structures, 12 m of trial sites and works, and 10 m of roads. Require a road marker within 300 m. These point buffers miss hazards and do not trace actual paths. The inner 180 m remains for the settlement, yards and small uncredited kitchen beds.

- A 20% grade limit and at least 250 m² connected leave **0.307 ha** of possible garden ground. At 70% planted and a trial gross 8 t/ha, that gives 1.72 t before trimming and storage. About 31% of vegetable weight, **0.79% of energy**, with no loss of counted woodland. Soil, frost, irrigation, fencing, manure and title are unknown. No garden water is drawn from the drinking system in this test.
- At 12% and a quarter-hectare minimum, no grain patch survives. In the union of 600 m circles around the three northern windmills outside the village ring the same filter leaves **11.82 ha**. Even assigning it all to Riverwood would cover only 16% of the trial wheat rotation. This screen misses smaller parcels, cleared land and more distant districts. It also ignores the food needs of Whiterun and the farms themselves.
- [Pretty, Table 2, printed p. 2](https://www.bahs.org.uk/AGHR/PDFS/VOLUMES/AGHR38.pdf#page=4) gives 515 kg/ha gross and 385 after seed on fourteen Winchester manors in 1283–1349. The trial withholds 130 kg even when yields fall. For 18.76 t wheat, sow 48.72 ha annually or keep 73.09 ha in rotation at two thirds sown to wheat. This is wheat alone. The model does not give free peas, oats or grazing on the balance. Halving gross yield leaves 127.5 kg/ha after seed and requires 221 ha in rotation. A broader network of suppliers is essential under these assumptions.

## Food and labour

The [joint UN emergency guide, pp. 7–9](https://emergency.unhcr.org/sites/default/files/2024-01/Food%20and%20nutrition%20needs%20in%20emergencies%202004.pdf#page=12) starts at 2,100 kcal and discusses cold, workload, protein and fat. The working 2,500 kcal and 2,800 stress are population averages chosen for testing. No local age, temperature or workload measurements establish them. The basket screens annual energy and macronutrients only. It cannot establish micronutrient adequacy, safety or individual rations.

The [UK CoFID 2021 workbook](https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid), table 1.3 Proximates, supplies energy, protein and fat per 100 g. Model daily edible amounts with 527 g wholemeal flour equivalent (11-889), 75 g dry peas (13-130), 40 g salted butter (17-685), 45 g hard cheese (12-346) and 50 g each of potato, cabbage and leek (13-489, 13-509, 13-624). These proxies give 91 g protein and 61 g fat, about 14.6% and 22.0% of energy. Charge 10% loss on staples and fodder, 25% on vegetables, 90% milling recovery, 15 g brewing grain without energy credit and 8 g salt including processing. Winter greens need preservation. Salted butter and hard cheese need cool storage.

| Working year | Tonnes arriving | Cost in comparison pence |
| --- | ---: | ---: |
| Wheat including brewing | 18.76 | 6,538 |
| Dry peas | 2.34 | 587 |
| Butter and cheese | 2.65 | 4,814 |
| Vegetables after garden credit | 3.90 | 979 |
| Oats and hay | 14.91 | 1,614 |
| Salt and repair iron | 0.47 | 1,082 |
| Carriage | | 809 |
| **Total from unrounded quantities** | **43.04** | **16,422** |

74 residents consume 27,010 person-days. Add four guests daily over 245 open days and one over 120 days closed to bulk wagons, giving 28,110 total. Reserves are separate. With residents alone and the village team, deliveries fall to 34.68 t, including 18.02 t wheat. Two resident horses use a light-duty trial of 2.5 kg oats and 7 kg hay each per day. Half a visiting horse-day per guest adds 550 horse-days. [Kansas Agricultural Experiment Station Bulletin 186, PDF p. 5](https://extension.k-state.edu/historicpublications/pubs/SB186.pdf#page=5) includes a work-horse treatment of 12 lb oats and 14 lb prairie hay, here 5.44 and 6.35 kg for visitors. Carrier teams are paid through freight and provisioned outside the village. A larger resident logging team or overnight carriers would add demand. The busy trade case has ten guests and seven horses on open days, within the normal water headcount trial. Water safety and yield remain open.

Keep the saw drive free of a second untested load. [Johnson et al., p. 2](https://nora.nerc.ac.uk/id/eprint/526402/1/Johnson_et_al-2019-Archaeometry.pdf#page=2) summarize Peacock’s quern range of 0.5–4 kg flour/hour. At 2 kg/hour the village needs 926 eight-hour days grinding, about 68 minutes per occupied premise daily. The slow and fast limits leave 1,193 and 4,433 days for external work. At a 15% milling premium on grain equivalent, delivered wholemeal frees grinding time but raises the bill to 17,348d and still falls short by 299d at full employment. Test flour shelf life before choosing this route.

## Carriage and winter

[Kitsikopoulos, PDF p. 8 n. 18 and p. 24](https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/56_202Kitsikopoulos.pdf#page=8) adopts 0.317d per wheat quarter per mile in his London study. His two 1,200 lb field loads per labour day inform a rounded 540 kg payload trial. Neither number establishes a mountain crossing. Allow 250 kg for a bulky hay load. On each of seven equal orders, round hay and all other goods separately up to whole carts. Charge each group the higher of two farm wages per cart and the weight rate over ten paid miles. The distance is a commercial sensitivity independent of the compressed terrain scale. This minimum stands in for team, return and loading time. No backhaul credit.

- **105 inbound loads** over 245 open days, 15 per 35-day interval, nine mixed dense loads and six hay. Spread the deliveries within each order before its consumption period. Return movements, local logging traffic, deck load, grades, ice, turning space and access beyond the northern approach still need a route test. A two-mile tariff saves just 167d. At 20 miles and 360/170 kg payloads the year needs 161 arrivals.
- Each lot pays for a seventh of winter as well as current use. A 30-day opening buffer costs 1,266d and eight extra carts once. Replenish consumed stock after disruption. At closure hold 150 days at reduced traffic, **15.41 t imported stores**, including 7.51 t wheat and 2.86 t hay. At 680 and 100 kg/m³ those two require 11.0 and 28.6 m³ before access, containers and separation. The peak just after the last order is 19.80 t. Keep additional space for the local harvest. Continuous annual garden credit assumes preserved supplies carried across the season.
- Provide a raised grain store at the trader, a cool dairy and root cellar, and a separate ventilated hay barn away from the forge and drinking intakes. The busier contract case needs **22.56 t peak** imported storage and 140 loads per year. Show an incoming grain cart at the bridge in shot 6. Seasonal closure, warehouse sites and winter spoilage remain assumptions.


## Who pays

Use a common historical purchasing-power comparison. The unit **d** is an English penny in that comparison. There is no exchange rate to septims. In [Clark’s workbook at UC Davis](https://gpih.ucdavis.edu/files/England_1209-1914_(Clark).xls), take unweighted medians of numeric annual entries in the main data sheet for 1350–1399 and repeat for 1300–1349. Read the series list for shillings versus pence. These are synthetic baskets across English sources. A particular village would face different prices and transport terms.

| Series | Later median | Earlier median | Original unit |
| --- | ---: | ---: | --- |
| 75 Wheat | 0.6982 | 0.6060 | shillings/bushel |
| 49 Peas | 0.5432 | 0.5256 | shillings/bushel |
| 8 Butter | 1.1279 | 1.0768 | d/lb |
| 12 Cheese | 0.5511 | 0.5921 | d/lb |
| 58 Salt | 15.8917 | 7.9957 | d/hundredweight |
| 45 Oats | 0.2767 | 0.2461 | shillings/bushel |
| 31 Hay | 4.6550 | 4.4580 | shillings/ton |
| 37 Manufactured iron | 1.8355 | 1.1271 | d/lb |
| 81 Farm labour | 3.0560 | 1.4692 | d/day |
| 82 Craft labour | 4.5621 | 3.1527 | d/day |

Use 12d per shilling, 0.45359 kg/lb, 50.802 kg/hundredweight and 1,016 kg/ton as in the workbook. Eight bushels to the quarter and 424/288 lb wheat/oats per quarter follow the weight comparison in [Kitsikopoulos, PDF p. 24](https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/56_202Kitsikopoulos.pdf#page=24). Assume 26 kg per pea bushel. Price missing vegetables as peas per kg and use manufactured iron for bought repair stock. No matching wood observations were found in series 77 for either period.

The board’s [forge review](../../reviews/riverwood_saw_cycle_and_forge.md) prompted a check of [Monticello’s published account summary](https://www.monticello.org/encyclopedia/charcoal) and [FAO bulk density](https://www.fao.org/4/x5328e/x5328e0j.htm). At 666 bushels per ton of nailrod, a trial 35–38 L bushel and commercial charcoal at 250–300 kg/m³ imply 5.8–7.6 t charcoal per historical ton of rod. Even interpreting the ton as 907 kg, 250 kg of rod takes at most about 2.10 t in that range against the 2.16 t budget. The account concerns a plantation nailery using enslaved labour, with different fuel and operations. No daily village forge productivity is verified. Credit just 60 of the 180 forge days at a craft rate for outside repairs with materials in the iron budget. No separate markup, ore smelting or additional smith shifts.

Only outside customers bring purchasing power. The working inn charge is 1.5d per guest-day including meals. Test 2d plus 2d per visiting horse separately. [Jusserand’s published account of the 1331 Merton journey](https://upload.wikimedia.org/wikipedia/commons/9/98/English_Warfaring_Life_in_the_Middle_Ages_%28XIVth_Century%29_%28IA_englishwarfaring01juss%29.pdf#page=131) distinguishes party bed and fodder expenses. The figures here are hypotheses. The underlying account roll was not inspected and a party expense is no local tariff. The working 1,100 visits bring 1,650d, repairs another 274d. The remaining **14,498d** must come from elsewhere.

Try paid forestry, cartage or carpentry on other estates using the employer’s stock and teams. Avoid reselling the same logs or counting household payments to the trader. A quarter of outside days earn the craft rate and the rest farm pay, with 10% withheld for travel and costs, giving 3.089d net per day. Goods received in kind offset the bill at the same valuation. Forty labour equivalents at 220 days give 8,800 days. Reserve 3,800 for domestic work, wood, smithing, water, gardens, resident horses, inn overhead, repairs and care. Add grinding and half an hour per visitor and visiting horse each. This is an optimistic annual ceiling. No household roster or seasonal overlap test yet demonstrates that many people can leave.

| Scenario | Days needed outside | Days available | Balance with trial crew, d |
| --- | ---: | ---: | ---: |
| Working, 18 × 180 days | 4,694 | 3,970 | −4,489 |
| Earlier prices and wages | 7,636 | 3,970 | −7,477 |
| Half garden crop, grain, peas, vegetables and fodder 50% dearer | 6,375 | 3,970 | −9,685 |
| Ten guests when open, two in winter, same fee | 4,659 | 3,769 | −4,383 |
| Same traffic, separate fees | 3,353 | 3,769 | −348 |
| **Separate fees and 20 × 180 contracted days** | **3,353** | **3,769** | **+764** |
| Contract, working traffic returns | 4,159 | 3,970 | −1,727 |
| Contract, 2,800 kcal | 3,751 | 3,599 | −467 |
| Contract, poor crop and prices above | 5,321 | 3,769 | −5,316 |

Trial days stop at available capacity. The contract at 2,500 kcal gives 11,121d net wages, 5,380d inn, 2,690d stabling and 274d smithing against 18,702d delivered, using unrounded figures. The 3,600 contracted days leave only 169 days of labour slack. A fully staffed inn at these prices and outside employment for nearly half the assumed workforce are demanding conditions. With four guests and one in winter, separate charges and bought meal could instead close at 4,459 paid days out of 4,896. That takes 25 people at 180 days. Neither contract is evidenced.

Pay for each order up front and collect open-season wages, repair fees and guest money at each interval end. The largest cumulative shortfall including purchase of the initial buffer is about **3,980d** for the 20-worker contract, or **10,432d** if the poor year comes first. Winter receipts arrive later. This is a first-year liquidity requirement and excludes interest. A permanent annual loss consumes capital even with a full granary.

[Woodland replay](woodland.md) supplies the conditional C6 sale sequence, starting with an empty board reserve. At an assumed ten craft days net per m³, the two selling years add 337d and 175d. The other four contribute zero. Even the six-year mean price required to rescue the ordinary 18-worker budget would be 2,401d per m³, roughly 526 craft days. During expansion leave this revenue out entirely.

## Decision and audit

Keep the enlargement provisional. Before committing, demonstrate a supplier network beyond the nearby farms, a winter reserve lender or paid-in-kind agreement, an inn with stalls and paying demand, and a monthly roster covering local work and paid contracts. Test whether the nearby districts can actually spare the grain, dairy and hay simultaneously. If those checks fail, reduce the proposed homes or stage their occupation. No village capacity follows from scaling down imports alone because fewer residents also means fewer earners.

Run `python -m engine.food riverwood` after the [woodland prerequisites](woodland.md#reproduction) and `python -m unittest engine.test_food`. Inputs stay in city.yaml. Output and source caches stay under pipeline/cities/riverwood. Four Perplexity searches in research/sonar-16.json through sonar-19.json supplied leads. The checked price workbook, food table, original yield scan, freight analysis and horse bulletin are cached as clark.dat, cofid.xlsx, pretty.dat, haul.dat and horse.dat. The estimates in RW-REC-012 through 014 remain reconstruction only.

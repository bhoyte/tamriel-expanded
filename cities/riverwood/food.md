# Who feeds Riverwood?

**Budget for 43.60 t of imports at 44 residents and 47.45 t at 54 in a busy year.** A poor crop lifts those figures to 44.46 and 48.31 t. The larger danger is the price of almost everything the village eats.

Read `stages → 44 / 54 → cases → contract` for a busy inn, `contract_lean` for the poor harvest and `contract_quiet` for quieter trade. These are annual purchases at the early transport estimate. The [monthly study](livelihood.md) checks the hours. The [pack account](options.md) prices the actual transfer trial used in the [budget](budget.md).

See the [44-person map](../../pipeline/cities/riverwood/food.png), [54-person map](../../pipeline/cities/riverwood/food_54.png), [annual balances](../../pipeline/cities/riverwood/food.json), [inputs](city.yaml), [calculation](../../engine/food.py) and [claims](claims.jsonl). The model covers recurring food, preservation, fodder, repair iron and inbound carriage once the village is built. Housing construction, rents, taxes, clothing, replacement animals, initial works and debt service are still outside this bill.

## What the ground can supply

The base master contains ten potato, ten cabbage and nine leek plant references and no wheat plants within 250 trial metres of the mill, filtering disabled and parent-controlled references. These are garden cues. Three FarmhouseWindMillWR references lie 838, 1,110 and 1,311 m away in plan at the chosen scale. No cart route, harvest, particular supplier or ownership follows from those distances. Credit zero fish, hunting, household livestock products and wild food until there is a catch or feed balance.

The [woodland survey](woodland.md) supplies the height grid, water approximation and forest masks. In a 180–650 m ring, 6.23 ha meet a 12% grade limit even before exclusions. Smooth heights over 6.3 m. Keep out of all three woodland selections, within 12 m of pine markers, 30 m of water, 25 m of possible spring areas, 45 m of selected structures, 12 m of trial sites and works, and 10 m of roads. Require a road marker within 300 m. These point buffers miss hazards and do not trace actual paths. The inner 180 m remains for the settlement, yards and small uncredited kitchen beds.

- A 20% grade limit and at least 250 m² connected leave **0.307 ha** of possible garden ground. At 70% planted and a trial gross 8 t/ha, that gives 1.72 t before trimming and storage. That covers 46% / 38% of vegetable weight but only **1.18% / 0.99% of energy** in the busy trial. Soil, frost, irrigation, fencing, manure and title are unknown. No garden water is drawn from the drinking system in this test.
- At 12% and a quarter-hectare minimum, no grain patch survives. In the union of 600 m circles around the three northern windmills outside the village ring the same filter leaves **11.82 ha**. Even assigning it all to Riverwood would cover about 24% / 20% of the busy trial wheat rotation. This screen misses smaller parcels, cleared land and more distant districts. It also ignores the food needs of Whiterun and the farms themselves.
- [Pretty, Table 2, printed p. 2](https://www.bahs.org.uk/AGHR/PDFS/VOLUMES/AGHR38.pdf#page=4) gives 515 kg/ha gross and 385 after seed on fourteen Winchester manors in 1283–1349. The trial withholds 130 kg even when yields fall. The busy case needs 32.50 / 38.83 ha sown to wheat, or 48.75 / 58.24 ha in rotation at two thirds cropped. Half gross yield leaves 127.5 kg/ha after seed, raising sown area alone to 98 / 117 ha. This assumes the buyer gets all the net crop. See the [supplier shares](livelihood.md#marketable-output) for the wider requirement.

## Food and labour

The [joint UN emergency guide, pp. 7–9](https://emergency.unhcr.org/sites/default/files/2024-01/Food%20and%20nutrition%20needs%20in%20emergencies%202004.pdf#page=12) starts at 2,100 kcal and discusses cold, workload, protein and fat. The working 2,500 kcal and 2,800 stress are population averages chosen for testing. No local age, temperature or workload measurements establish them. The basket screens annual energy and macronutrients only. It cannot establish micronutrient adequacy, safety or individual rations.

The [UK CoFID 2021 workbook](https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid), table 1.3 Proximates, supplies energy, protein and fat per 100 g. Model daily edible amounts with 527 g wholemeal flour equivalent (11-889), 75 g dry peas (13-130), 40 g salted butter (17-685), 45 g hard cheese (12-346) and 50 g each of potato, cabbage and leek (13-489, 13-509, 13-624). These proxies give 91 g protein and 61 g fat, about 14.6% and 22.0% of energy. Charge 10% loss on staples and fodder, 25% on vegetables, 90% milling recovery, 15 g brewing grain without energy credit and 8 g salt including processing. Winter greens need preservation. Salted butter and hard cheese need cool storage.

| Busy contract, annual imports | 44 people | 54 people |
|---|---:|---:|
| Wheat including brewing | 12.51 t | 14.95 t |
| Peas | 1.56 t | 1.87 t |
| Butter and cheese | 1.77 t | 2.12 t |
| Vegetables | 2.03 t | 2.76 t |
| Salt and iron | 0.40 t | 0.43 t |
| Oats and hay | 25.33 t | 25.33 t |
| **Total** | **43.60 t** | **47.45 t** |

Ten guests daily for 245 days and two for 120 days bring the total to 18,750 / 22,400 person-days. Two resident horses use a light-duty trial of 2.5 kg oats and 7 kg hay each per day. Half a visiting horse-day per guest adds 1,345 horse-days. [Kansas Agricultural Experiment Station Bulletin 186, PDF p. 5](https://extension.k-state.edu/historicpublications/pubs/SB186.pdf#page=5) includes a work-horse treatment of 12 lb oats and 14 lb prairie hay, here 5.44 and 6.35 kg for visitors. Carrier teams are paid through freight and provisioned outside the village. A larger resident logging team or overnight carriers would add demand. The busy trade case has ten guests and seven horses on open days, within the normal water headcount trial. Water safety and yield remain open.

Keep the saw drive free of a second untested load. [Johnson et al., p. 2](https://nora.nerc.ac.uk/id/eprint/526402/1/Johnson_et_al-2019-Archaeometry.pdf#page=2) summarize Peacock’s quern range of 0.5–4 kg flour/hour. At 2 kg/hour the busy inn and village need 618 / 738 eight-hour days of grinding. Buying wholemeal instead adds a trial 15% milling premium. Test storage life before relying on it.

## Carriage and winter

[Kitsikopoulos, PDF p. 8 n. 18 and p. 24](https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/56_202Kitsikopoulos.pdf#page=8) adopts 0.317d per wheat quarter per mile in his London study. His two 1,200 lb field loads per labour day inform a rounded 540 kg payload trial. Neither number establishes a mountain crossing. Allow 250 kg for a bulky hay load. On each of seven equal orders, round hay and all other goods separately up to whole carts. Charge each group the higher of two farm wages per cart and the weight rate over ten paid miles. The distance is a commercial sensitivity independent of the compressed terrain scale. This minimum stands in for team, return and loading time. No backhaul credit.

- Seven orders of 17 / 18 carts make 119 / 126 arrivals over the open season. Each order includes a share of winter stores.
- The 120 closed days plus a 30-day buffer require 11.87 / 13.44 t. Adding one open-season lot of consumption gives **16.74 / 18.68 t** as a conservative storage allowance. This excludes extra insurance against a missed order.
- Provide a raised grain store at the trader, a cool dairy and root cellar, and a separate ventilated hay barn away from the forge and drinking intakes. Allow space for inbound pack strings. Warehouse sites, dry hay volume and winter spoilage remain open.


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

The busy contract charges 2d per guest-day plus 2d per visiting horse-day. [Jusserand’s published account of the 1331 Merton journey](https://upload.wikimedia.org/wikipedia/commons/9/98/English_Warfaring_Life_in_the_Middle_Ages_%28XIVth_Century%29_%28IA_englishwarfaring01juss%29.pdf#page=131) distinguishes party bed and fodder expenses. The figures here are hypotheses. The underlying account roll was not inspected and a party expense is no local tariff. That brings in 8,070d before expenses. The quieter contract with four guests on open days and one on closed days brings 3,300d.

Try paid forestry, cartage or carpentry on other estates using the employer’s stock and teams. Avoid reselling the same logs or counting household payments to the trader. A quarter of outside days earn the craft rate and the rest farm pay, with 10% withheld for travel and costs, giving 3.089d net per day. Goods received in kind offset the bill at the same valuation. The rough annual screen scales 3,800 local days at 18 premises by home count, then adds grinding and visitor care. This misses seasonal clashes. Use the monthly pack accounts for feasibility.

| Preliminary cart trial | 44 people | 54 people |
|---|---:|---:|
| Busy, annual bill | 13,284d | 15,090d |
| Busy, outside days needed | 1,600 | 2,184 |
| Half harvest, 50% dearer crops, annual bill | 17,702d | 20,062d |
| Half harvest, outside days needed | 3,030 | 3,794 |
| Quiet contract, outside days needed | 2,406 | 2,990 |

The optional [board calculation](woodland.md#what-could-be-sold) values each cubic metre at ten craft days net, an assumption. It has no allowance for the work displaced by export production. Keep it outside receipts.


## Where would the thatch come from?

**Try reed first, subject to a winter survey of sheltered Lake Ilinalta margins.** Look for straight stems, a dry store and access for bundles. The [river study](river.md) establishes no reedbed, yield or cutting rights. If the beds fail, ask northern grain suppliers to set aside carefully threshed wheat straw. Grain sacks arriving in the village bring no roofing straw with them.

| Full renewal trial | 12 premises | 14 premises |
|---|---:|---:|
| Ordering area including ridge and eaves | 2,504 m² | 2,728 m² |
| Straw for the six or eight new roofs alone | 33.6 t | 44.8 t |
| Straw for all roofs at once | 125 t | 136 t |
| Straw averaged over 20 years | 6.26 t/year | 6.82 t/year |
| Reed instead, full order | 25,044–27,548 bundles | 27,282–30,010 bundles |
| Reed averaged over 24 years | 1,044–1,148 bundles/year | 1,137–1,250 bundles/year |
| Bed cut each year at the trial yields | 1.04–4.59 ha | 1.14–5.00 ha |

Run `python -m engine.food riverwood --roofs` with the existing [atlas measurements](../../pipeline/cities/riverwood/atlas/data/buildings.json). Approximate the [six retained roofs](atlas/language.md) by rectangles at median pitch, excluding the shingled mill. Try 10 × 6.5 m at 45° for each new cottage. Multiply twice the long wall by half the short wall divided by the cosine of pitch plus a metre for thicker eaves and ridge. Irregular wings can make bounding rectangles generous. A single cottage needs about 5.6 t in the full straw trial. Stagger replacements and plan separately for construction.

The [Irish heritage guide, printed p. 55](https://www.buildingsofireland.ie/app/uploads/2019/10/Thatch-A-Guide-to-the-Repair-of-Thatched-Roofs-2015.pdf#page=56) gives 50 kg/m² for a full straw coat, about half for a lighter coat, up to 20 years for good wheat straw and 10–11 reed bundles/m². **Its example is inconsistent.** At the stated rate, 160 m² takes 8 t, whereas the text gives 4–5 t. Use 50 kg/m² as a high material trial. The [reed example on p. 30](https://www.buildingsofireland.ie/app/uploads/2019/10/Thatch-A-Guide-to-the-Repair-of-Thatched-Roofs-2015.pdf#page=31) assumes about 24 years at 150 mm cover. [Page 44](https://www.buildingsofireland.ie/app/uploads/2019/10/Thatch-A-Guide-to-the-Repair-of-Thatched-Roofs-2015.pdf#page=45) advises renewing exposed ridge and eave rod fixings every six to seven years or after damage. Shallow pitches, shade and storms could shorten these intervals.

The [Defra paludiculture report, PDF p. 37](https://lowlandpeat.ceh.ac.uk/sites/default/files/2022-07/Defra-LP2-paludiculture-report-April-2020.pdf#page=37) gives 250–1,000 bundles/ha depending on quality, productivity and bundle size. The table shows annual harvested area under staggered renewal. Resting beds, losses, specialist labour and freight need separate provision. None is priced into the food or pack accounts.

## Decision and audit

Keep the enlargement provisional. Before committing, demonstrate a supplier network beyond the nearby farms, a winter reserve lender or paid-in-kind agreement, an inn with stalls and paying demand, and a monthly roster covering local work and paid contracts. Test whether the nearby districts can actually spare the grain, dairy and hay simultaneously. If those checks fail, reduce the proposed homes or stage their occupation. No village capacity follows from scaling down imports alone because fewer residents also means fewer earners.

Run `python -m engine.food riverwood` after the [woodland prerequisites](woodland.md#reproduction) and `python -m unittest engine.test_food`. Inputs stay in city.yaml. Output and source caches stay under pipeline/cities/riverwood. Four Perplexity searches in research/sonar-16.json through sonar-19.json supplied leads. The checked price workbook, food table, original yield scan, freight analysis and horse bulletin are cached as clark.dat, cofid.xlsx, pretty.dat, haul.dat and horse.dat. The estimates in RW-REC-012 through 014 remain reconstruction only.

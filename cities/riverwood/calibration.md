# Riverwood | How large should the mill village be?

**Working reconstruction, 21 December 2026.** Keep 14 named locals, add 12 homes averaging five people and plan for **74 permanent residents across 18 occupied premises**. Give the village 182 m between the south and north gate pivots. Keep the island for the mill and its yard. Review the [plot comparison](../../pipeline/cities/riverwood/calibration.png) alongside the [valley survey](../../pipeline/cities/riverwood/terrain_review.png).

The number 74 makes the arithmetic traceable. For narration, “about 75 in our reconstruction” reflects the uncertainty. Neither the game nor the historical parallels prescribe a population. The design deliberately keeps one mill and one trading street. It leaves space for the timber business, passing carts and winter storage before adding more households.

## Resident count

I checked the local base master directly. The inclusion rule is membership in TownRiverwoodFaction (FACT 00013481) on NPC_ records. The six house and business factions (00035D3F through 00035D44) give these groupings.

| Premise | Members | Count |
| --- | --- | ---: |
| Alvor's house | Alvor, Sigrid, Dorthe | 3 |
| Faendal's house | Faendal | 1 |
| Gerdur's house | Gerdur, Hod, Frodnar | 3 |
| Riverwood Trader | Lucan and Camilla Valerius | 2 |
| Sven's house | Sven, Hilde | 2 |
| Sleeping Giant Inn | Delphine, Orgnar | 2 |
| Town membership only | Embry | 1 |

Embry counts once without assuming where he sleeps or adding a seventh property. Neither Hadvar nor Ralof has town membership. This excludes visitors, later guard deployments and animals. The six occupied premises are a planning convention for resource accounting. House factions alone do not prove sleeping arrangements.

The original English dialogue in the local Interface archive confirms Gerdur's ownership, Hod's work and the smith's income from axes and saw repairs. See RW-LORE-001 in the [source ledger](claims.jsonl) for string IDs. These relationships support a small supply chain. No line supplies a payroll, annual output or total population.

## Why twelve new homes?

The working allowance gives four homes mixed woodland and hauling work, two mill-yard and carpentry work, one cart and stable service, three gardening, fishing or food preservation, and two inn, trade or other services. These are new livelihoods alongside the named residents. Households may combine jobs seasonally. This allocation is a design choice, with no assumed job per adult. Harvest areas, pasture, grain imports, freight demand and seasonal employment need separate tests.

Four Perplexity searches located or suggested sources for the roster, comparable villages, mill operation and fuel. The local master resolves the roster directly, including the distinction between Embry's town and inn memberships. I checked the sources below independently. The local search notes in `pipeline/cities/riverwood/research/` are discovery records only.

- [Swedish government survey, SOU 1924:42, tables 6–8](https://filedn.com/ljdBas5OJsrLJOq6KhtBYC4/forarbeten/sou/1924/sou-1924-42.pdf#page=33) reports 3,422 people in 716 households across 613 farms in the fuel sample, about 4.78 per household. Table 8 uses a larger housing sample. The study covered farms with more than 0.25 ha cultivated. This is a later rural comparison for occupancy. The [published analysis by Lindmark and Andersson](https://journals.ub.umu.se/index.php/jns/article/download/639/338#page=5) also describes the sample.
- [Martin Andersson, A Population History of Sixteenth-Century Sweden](https://research.slu.se/ws/portalfiles/portal/19228073/fulltext.pdf#page=72) adopts six people per household because regional variation is uncertain. That is a model input. At four, five and six occupants per added home Riverwood would have 62, 74 and 86 people. These are scenarios with the same 12 houses, not a probability interval.
- [Stackpole's account of Great Works](https://www.oldberwick.org/history-articles/historic-publications/the-first-permanent-settlement-in-maine-by-everett-s-stackpole-1926.html) records just four houses alongside declining mills in 1638–51. [English Heritage at Wharram Percy](https://www.english-heritage.org.uk/visit/places/wharram-percy-deserted-medieval-village/history/description) describes about 40 peasant house remains in rows built in stages. [The University of Nottingham at Laxton](https://www.nottingham.ac.uk/manuscriptsandspecialcollections/exhibitions/online/laxton/livingandworkinginlaxton.aspx) estimates 120 inhabitants for 1086. These sites show how widely settlement size varies. Averaging them or treating house remains as a simultaneous census would be misleading.
- The [Maine Forest and Logging Museum](https://www.maineforestandloggingmuseum.org/wp-content/uploads/2020/04/Leonards-Mills-Sawmill-Description-.pdf#page=3) describes roughly 1,000 board feet per operating day for a typical water-driven sash saw. It gives no reason to assign a fixed number of families to a saw. Riverwood needs its own head, flow, operating days, log supply and market model.

## Physical calibration

Seven local door references use one FarmhouseLDoor01 model at scale 1. Its object bounds are 176 game units high. Equating that height to the project's 2.10 m door cap gives 83.81 game units/m. This is one repeated proxy. Clear openings, hinges and trim remain unmeasured. Keep the native heights unchanged. Apply the same multiplier to terrain X, Y and Z and to distances between landmarks. Keep actual doors, houses and cart clearances at human scale.

| Measure | Previous proposal | Working proposal |
| --- | ---: | ---: |
| Game units per baseline metre | 70 | 83.81 |
| Uniform terrain multiplier | 2.50× | 2.75× |
| Expanded metres per 1,000 game units | 35.71 | 32.81 |
| Gate separation, straight line | 198.1 m | 182.0 m |
| Core study envelope | 2.96 ha | 2.50 ha |
| Complete context width | 1,462.9 m | 1,344 m |

The physical change is **8.1% smaller linearly** because the baseline changed. The new transform is equivalent to 2.297× under the former 70-unit convention. Retain 4.5 m as a proposed deck width. The terrain transect along Bridge01 crosses about 64 m of ground below the local water datum. The scaled 97 m long object bounds include the approaches. Neither value specifies a structural clear span. A crossing with multiple supports needs hydraulic and structural review.

## What fits on the settled bank?

The screen uses the convex hull of six native building bounds, gate pivots and wall references listed in [city.yaml](city.yaml). It excludes the island and far bank by construction. It approximates a study area and may include land outside the original enclosure. The original 35 m²/person shortcut ignored the shape of the remaining ground.

1. Interpolate the north-up survey onto a gate-aligned 1 m working grid. Native spacing is 4.2 m at the selected scale. Test a 1 m height allowance above the mill cell datum and up to 15% ground slope. This is a preliminary wet-ground screen. It cannot establish flood safety.
2. Reserve the six unexpanded building bounds with 2 m buffers and a 4.8 m road with 1 m shoulders on both sides. Road pivots give approximate corridors. Retain at least 35% of residual eligible land for shared uses.
3. Fit non-overlapping 12 × 18 m plots in two orientations, with a 7 × 10 m cottage pad rounded out to 8 × 10 m on the grid. Require at most 1.5 m pad relief, plot centres within 35 m of a road reserve and a connected path to a road with a grid step clear on either side. This tests potential local access. It does not certify route length, cart grades or whole-network connectivity.
4. Prefer pads with at most 0.5 m relief, then shorter straight-line distance to the road. The illustrated twelve meet the 0.5 m screen. The drawing is one packing example. There are no approved parcels. Additional plots found in each independent trial follow below.

| Multiplier | Gates | Base | Relief ≤0.5 m | Grade ≤12% and distance ≤25 m | Same tighter limits plus 14 × 20 m plots |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2.25× | 148.9 m | 11 | 8 | 6 | 4 |
| 2.50× | 165.4 m | 15 | 11 | 8 | 8 |
| **2.75×** | **182.0 m** | **23** | **15** | **12** | **7** |
| 3.00× | 198.5 m | 28 | 20 | 15 | 10 |

**2.75× is the smallest tested multiplier that finds twelve additional plots in both the low-relief and tighter access trials separately.** The layouts differ. The greedy search finds feasible rectangles and can miss alternatives. Counts can fall between adjacent scales. The largest-plot combined test finds only seven at 2.75×. If those stricter criteria prove necessary, test a smaller village of 49 people (14 + 7 × 5) before pushing construction uphill.

At the old 70-unit, 2.5× setting, the same screen found 26 connected additional plots, or 32 premises in all. Even the area budget allowed only 59 additional standard plots against 90 required for 96 total. A population of 480 would require a different settlement pattern, substantial outlying housing, or much more shared accommodation. There is no evidence here to justify that expansion.

## Resource limits and next checks

The original Swedish table 6 gives 14.82 solid m³ of fuelwood per household over the survey year. At 18 premises that comparison gives about 267 solid m³. It cannot establish a cord requirement, charcoal demand, sustainable harvest or inn and forge consumption. At an assumed 50 L per person daily, domestic demand is 3,700 L/day before visitors, livestock, firefighting and work uses. Spring yield and seasonal supply remain unknown. No fuel or water surplus is claimed.

Before fixing a design, check a full-size doorway against Unreal assets, preserve island channels and landing levels, trace secondary access, and test food, heating, woodland regrowth and drainage. The three standing stone references sit in cell (0, −15). The installed [Runestone Forest pack](https://fab.com/s/a3da37a56762) supplies optional dressing there. The game survey determines positions.

Reproduce from the repository root with `python engine/adapters/skyrim.py cities/riverwood/city.yaml`, `python -m engine.calibrate riverwood` and `python engine/validate_city.py riverwood`. The [trial data](../../pipeline/cities/riverwood/calibration.json) and [plot figure](../../pipeline/cities/riverwood/calibration.png) remain local.

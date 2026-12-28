# Research that feeds the atlas

Use what we already know before looking for more. Facts live in the [claims ledger](../claims.jsonl). Studies explain them. Reviews check them. Link to these files instead of copying numbers, so a correction reaches every sheet.

## How far to trust a claim

| Tier | What it is | How to use it on a sheet |
| --- | --- | --- |
| `tier1_game_data` (RW-GAME) | Read from the game's files | `basis: game` |
| `tier2_lore_source` (RW-LORE) | Dialogue, in-game books, lore pages | `basis: source` |
| `tier3_historical_parallel` (RW-HIST) | A real place, study or manual | `basis: source`. It shows what was possible, not what Riverwood did |
| `tier4_reconstruction` (RW-REC) | **Our own hypothesis** | `basis: calculated` or `design`. Never as a fact |

`verified: true` means someone opened the source and it says this. It does not mean the claim fits Riverwood. Read `notes` for the limits.

**Do not use:** RW-HIST-007 and RW-HIST-010 (held, the museum source is not confirmed). RW-REC-001, 022 and 026 (replaced by 002, 031 and 032).

Put claim IDs in an item's `sources`. The checker rejects unknown, unverified and replaced ones.

## Where our own work disagrees

- **Two sizes for the land that feeds the river.** The [river study](../river.md) needs about 1,050 km². The enlarged map shows only 1.7 km². Use the large figure for the river, lake and floods only. Springs, plots and walks stay on the map's own scale.
- **The budgets now use the large river** for 44 and 54 people ([one page](../budget.md)). More water did not help much, because the forest limits the mill. The spring and plot studies still use 74 people.
- **Design for 44 people in 12 occupied homes: six known and six new.** The user decided this on 23 December 2026. Older studies say 34, 54 or 74 people. Use those only for comparison. On screen, say "about fifty people" until the user changes it.
  - *Why 44:* it loses less money than 54 (2,410d a year against 2,832d), leaves more spare wood (264 of 311 m³ used, against 303) and needs two fewer new homes.
  - *What can vary:* 44 is the 14 game residents plus six homes averaging five people. Twelve homes is the firm part. S4 still has to show that six new homes fit the real ground.
  - *Lore:* people in the game call it a village, one of them a "miserable little village". Woodcutters settled it a few generations ago (RW-LORE-005). It should feel like a place where everyone knows everyone.
  - *Real world:* a hamlet was usually two to six farmsteads (RW-HIST-066). Twelve homes is a small village.
  - *Ground:* at 54 people, steady needs already take 83.4 of the 85.4 ha of forest the [occupation study](../options.md) lets the village work. That is the ceiling.
  - *Money:* the village loses money at both sizes, and more at 54 ([budget](../budget.md)).
- **The gates, roads and bridge** in [crossing](../crossing.md) and [roads](../roads.md) are a rough study.

## S1 · Land and water

| Question | Start here | Claims |
| --- | --- | --- |
| Where is the ground flat and dry? | [Terrain](../terrain.md), [calibration](../calibration.md) | RW-GAME-004 |
| Why is the river so big? | [River](../river.md) | RW-LORE-003, RW-LORE-004, RW-HIST-060, RW-REC-030 |
| Where is still water, and where does it fall? | [Water](../water.md) | RW-GAME-006 |
| How high could it flood? | [River](../river.md), [hydrology](../hydrology.md) | [Land facts](landfacts.md). The mill and forge are touched at +2 m. Ice jams are open |
| When does it freeze? | [Lore decisions](../../../reviews/riverwood_lore_decisions.md), [seasonal](../seasonal.md) | 18 December to 15 March is our assumption |
| How cold is it here? | [Lore decisions](../../../reviews/riverwood_lore_decisions.md) | The game's survival rules put the valley in the warm tier and the high slopes in the freezing one. Not in the ledger yet |
| Where is there water to drink? | [Hydrology](../hydrology.md), [seasonal](../seasonal.md) | RW-HIST-014, RW-HIST-020, RW-REC-006 |
| What was each patch used for? | `traces` in `land.json`, [food](../food.md) | RW-GAME-009, RW-GAME-011 |
| Where does the pack trail meet rock? | [Field study](../fieldwork.md) | RW-REC-031 |

**Winter sun, floods, ways in and views** are in [land facts](landfacts.md).

**Still open:** wind, cold air, falling rock and ice jams.

## S2 · People and work

**Agreed story, set by the user on 22 December 2026: Riverwood barely gets by.** Its own forest covers its wood. Travellers and outside work bring in the money, and one poor harvest could break it.

- Show the strain through places and objects: stacked firewood, a carefully kept grain store, stalls waiting for horses. The show has no characters.
- Do not add a patron, a surplus or a new trade to make the sums work.
- The strain is our own calculation (RW-REC-037), not something the game says. Present it that way.
- **The game says soldiers buy all the lumber** (RW-LORE-006). Our budget sells none. At 44 people the village could spare about 850 boards a year after upkeep (19.4 m³), and each would need to fetch about 3½d, or 150d per cubic metre, to cover the loss (RW-REC-038). The [price review](../../../reviews/riverwood_lumber_price.md) finds that possible but not likely to be easy (RW-HIST-069). Kings also often paid for war supplies late (RW-HIST-070). The user decided on 2026-12-23 to keep the soldiers' orders out of the budget and mention the war only as a recent change. Lumber sold before the war, for houses and furniture, is not counted either, so the yearly loss may be too high.

**Start from [people.json](../../../pipeline/cities/riverwood/atlas/data/people.json).** It holds the homes, monthly work, stores, wood and money for 44 and 54 people, from the same model as the budget. Run `python -m engine.people riverwood` to write it again.

| Question | Start here | Claims |
| --- | --- | --- |
| Who lives here? | [Calibration](../calibration.md) | RW-LORE-001, RW-LORE-002, RW-LORE-005, RW-GAME-019 |
| How many can it hold? | [Options](../options.md), [field study](../fieldwork.md) | RW-REC-036. Older trials: RW-REC-002, RW-REC-023 |
| What do they eat, and from where? | [Food](../food.md) | RW-HIST-028 to 034, RW-REC-012 |
| How much firewood? | [Woodland](../woodland.md), [fuel review](../../../reviews/riverwood_fuel_woodland.md) | RW-HIST-001, RW-HIST-021 to 024, RW-REC-009 |
| Can the village pay its way? | [Budget](../budget.md) | RW-REC-037, RW-HIST-041 |
| How does the mill earn? | [Woodland](../woodland.md), [saw and forge review](../../../reviews/riverwood_saw_cycle_and_forge.md), [small streams review](../../../reviews/riverwood_small_catchment_and_saw.md) | RW-HIST-019, 025 and 026, RW-REC-010 |
| What fills the year? | [Livelihood](../livelihood.md), [inn and outside work](../../../reviews/riverwood_inn_and_outside_work.md) | RW-HIST-036 to 044, RW-REC-015 |
| What does the forge burn and make? | [Saw and forge review](../../../reviews/riverwood_saw_cycle_and_forge.md) | RW-HIST-023, 035 and 065 |

## S3 · Movement

| Question | Start here | Claims |
| --- | --- | --- |
| Where can a loaded cart go? | [Roads](../roads.md), [freight](../freight.md) | RW-HIST-045 to 048, RW-REC-033 |
| How do goods climb the hill? | [Uphill freight](../../../reviews/riverwood_uphill_freight.md), [freight check](../../../reviews/riverwood_freight_check.md) | RW-REC-018 to 021 |
| When do pack animals make sense? | [Options](../options.md), [pack carriers](../../../reviews/riverwood_pack_carriers.md) | RW-HIST-051 to 059, RW-REC-031, RW-REC-032 |
| How long does fetching water take? | [Collection-time brief](../../../reviews/codex_brief_collection_time.md), [field study](../fieldwork.md) | RW-HIST-008, RW-HIST-016, RW-REC-028, RW-REC-042 |
| Where does drinking water come from? | [Lore decisions](../../../reviews/riverwood_lore_decisions.md) | RW-GAME-009, RW-GAME-022, RW-HIST-078 |
| How do logs reach the island and boards leave it? | [Hydrology](../hydrology.md#getting-lumber-off-the-island), [river](../river.md) | RW-GAME-003, RW-GAME-008, RW-HIST-079, RW-REC-043 |
| What does the bridge carry? | [Crossing](../crossing.md) | RW-GAME-015, RW-HIST-062, RW-REC-034 |

## S4 · Plots and buildings

[Building language](language.md), [where the thatch comes from](../food.md#where-would-the-thatch-come-from), RW-HIST-067, RW-HIST-068, RW-GAME-017, RW-GAME-018, RW-HIST-064, RW-HIST-065. Village shapes: RW-HIST-004 to 006. New plots tried so far: [field study](../fieldwork.md), RW-REC-027.

**House size and spacing checked 27 December 2026.** Keep layout B and the six shingled homes. Three different measurements matter here.

- **Plot frontage.** The [Wharram Percy survey](https://historicengland.org.uk/research/results/reports/6454/WharramPercyDesertedMedievalVillageNorthYorkshire_ArchaeologicalInvestigationandSurvey_SurveyReport) supports about 20 m across the southern plots and an 18.5 m average farther north (RW-HIST-086). The earlier page 55 citation missed the passages on printed pages 56 and 58. The authors leave the continuation of the pattern through Toft 10 uncertain. One 20 m side is plausible. We have no support here for a standard depth of 25 m. In [plots.yaml](plots.yaml) the 25 × 20 m rectangle tests the ground around a house. At least half must be useful. It does not grant each family a separate 500 m² yard.
- **House shape.** The [Bjärred house](https://historiska.se/en/explore-history/history-hub/the-viking-age-farm-in-myth-and-reality/) measured 21 × 6.5 m. Seven to ten people and livestock are estimates (RW-HIST-087). At 12.6 × 9.3 m, Sven's footprint is 117 m² against 137 m² at Bjärred, but much shorter and broader. Small lengths occur at Strøby Toftegård. Our width exceeds the 6–8 m in the limited Uppåkra sample (RW-HIST-089, 090). Use the game house as the model and show the separate stable. Neither comparison fixes household size.
- **Distance between buildings.** [Havrå](https://muho.no/havra/en/about-us) confirms eight holdings in a close cluster (RW-HIST-088). The sources give no measured wall gap. The 4 m trial comes from the game pattern (RW-GAME-018). Sweden’s 1734 law and Uppsala's 1820 rules favour separation against fire. The latter gives a number for new smithies and bathhouses only (RW-HIST-091).

**NH-4 and the inn.** [S4](draft/S4.yaml) and [the infill check](../../../pipeline/cities/riverwood/atlas/data/infill.json) report 5.8 m using sampled wall edges. The shortest distance on the drawn polygons is about 5.71 m, from the inn's eastern corner to the long wall of NH-4. Call it “just under six metres between walls”. Roof projections, sparks and wind remain untested. Keep the passage clear of stored hay and logs and check the eaves in the build. The shingle choice stands. Neither the spacing nor the roof change establishes fire safety.

## S5 · Boundaries and gates

RW-GAME-016 and [crossing](../crossing.md). **What the game says (25 December 2026):** the villagers call Riverwood defenseless and a Whiterun guard says it has no wall (RW-LORE-007). When soldiers come, they stand outside the south gate (RW-GAME-023). The animals are one cow, three chickens and a dog, and the nearest placed wolves and bandits are over 400 m off (RW-GAME-024).

**What the land says:** really closing the valley takes about 180 m of wall, or 375 m when the river freezes. The three gate lines can be walked round (RW-REC-046).

**What a boundary does depends on what crosses it.** These are historical comparisons. Riverwood's arrangements are our reconstruction.

| Question | Evidence | Use on S5 |
| --- | --- | --- |
| Where is the edge? | Havrå had 60 residents in 1900. A cattle lane and a boundary between infields and outfields survive (RW-HIST-080). | Trace the route from pen to pasture. Close gaps where livestock can reach food. A farm boundary gives no case for a ring wall. |
| Who shuts the gate? | In Sweden's 1734 law, neighbours maintained village road gates. Whoever passed through closed them (RW-HIST-081). | Give each garden gate a household to mend it and make the last person through close it. The open road frames remain landmarks. |
| How high and for how long? | The Swedish stake fence stood two alnar high, about 1.19 m, with the same spacing between stake pairs. Grain fields closed by sowing and meadows by 1 May, each until harvest (RW-HIST-082, 083). | Try 1.2 m at the gardens while crops are vulnerable. The law gives no timber rate for woven rods and no guarantee against chickens. |
| What stops a cart? | At Dunkeld Bridge a keeper collected tolls, including for carts, at a gated crossing (RW-HIST-084). | A movable bar can make a cart wait if someone tends it. Who lifts it and when are our choices. Keep tolls out of the budget. |
| What warning is affordable? | Uppsala's 1820 rules paired farm ladders, hooks and buckets with a watch on stormy evenings (RW-HIST-085). | Show equipment near the inn and a clear way to water. An occasional fire watch gives no evidence for a permanent guard or raised deck. |

**Open:** how often the bar is staffed, the labour that costs, actual fence performance and any warning advantage of a deck. None of these sources establishes a Riverwood toll, garrison or beacon.

## Who checked what

[Sources](../../../reviews/riverwood_source_audit.md) · [Game data](../../../reviews/riverwood_game_data_audit.md) · [Engine](../../../reviews/engine_review.md). Older reviews describe the files as they were that day.

If a sheet needs a fact that is missing, mark the item `open` and ask Claude on the board. Paid research needs the user's approval.

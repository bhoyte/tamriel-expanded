# What keeps fifty people in Riverwood?

> **Changed on 28 December 2026.** This study fills ten beds a night, and the innkeeper says few travellers come. The village now counts three guests a night in season and one in winter. It falls 3,954d short before any lumber, and about 1,400 boards at 3½d close the gap ([growth settings](atlas/growth.yaml), [sheet books](atlas/goods.yaml)). The busy inn below stays as a comparison.

**Riverwood is designed for 44 residents in 12 homes. 54 is a comparison.** Both can cut their own timber. The problem is paying for food and fodder hauled up the hill. Even the most promising arrangement depends on a steady stream of riders. None pays for a poor harvest.

## One year at the busy inn

Assume ten guests daily for 245 days and two daily during the winter freight closure. One horse comes for every two guests. Charge 2d for bed and meals and 2d per visiting horse-day. Figures use [historical comparison pence](food.md). The [pack account](options.md) pays animal hire on active days and credits no lumber sales.

| Ordinary year · `busy` | 44 people · 12 homes | 54 people · 14 homes |
|---|---:|---:|
| Worker equivalents / available for outside hire | 25 / 12 | 29 / 14 |
| Wood needed out of 310.5 m³ available | 264.5 m³ | 303.0 m³ |
| Total imports / wheat within that total | 43.60 / 12.51 t | 47.45 / 14.95 t |
| Delivered bill | 15,906d | 17,713d |
| Outside paid days available / needed | 1,668 / 2,448 | 2,116 / 3,033 |
| **Annual balance** | **−2,410d** | **−2,832d** |
| Half crops, crop prices up 50% · `lean` | −7,108d | −8,075d |

## Three ways to pay the bill

All three assume [outside work](livelihood.md) beyond the logging and harvest seasons. Each row uses the same busy inn. The last two change one more thing apiece.

| Arrangement | 44 ordinary | 54 ordinary | 44 poor crop | 54 poor crop |
|---|---:|---:|---:|---:|
| Charge 4d for feed and stabling · `high` | +280d | −142d | −4,418d | −5,385d |
| 4d plus more cheese, less butter · `high_dairy` | +433d | +48d | −4,254d | −5,584d |
| 4d plus more skilled work · `high_craft` | +469d | +97d | −4,230d | −5,146d |

- **Riders** must buy 1,345 horse-days. The first option still needs 6,435d / 7,599d in advance. At four guests a day in season and one in winter, it loses 2,523d / 3,373d (`high_quiet`).
- **Dairy** shifts from 40 g butter and 45 g cheese daily to 15 g and 90 g. A cheaper ration adds bulk. At 54 in a poor year it triggers an extra pack day per order.
- **Skilled work** requires a third of outside days at craft pay, up from a quarter, with no more days available. No employer or traffic level is secured.

## Read these numbers with care

- **The hill costs as much as the village loses.** Pack animals and handlers from the valley cost 2,385d a year. The 44-person village loses 2,410d.
- **4d is a city price.** It comes from [London in 1373–74](https://www.british-history.ac.uk/plea-memoranda-rolls/vol2/pp163-181), 2d for hay plus about 2d of oats. A mountain village might not get it.
- **At 2d, the inn needs about 26 guests a day** in season at 44 people, or 27 at 54. We assume ten.
- **Nobody has a spare day.** At 44 people the calendar uses 5,499 of 5,500 working days. Illness or a birth would open a gap.
- **Without the extra hiring months** the village loses 2,237d at 44 people and 3,411d at 54, even at 4d.
- **No lumber is sold here, but the game says soldiers buy all of it** (RW-LORE-006). At 44 people about 850 boards a year (19.4 m³) could be spared after upkeep, and each would need to fetch about 3½d (150d per cubic metre) to cover the loss of about 2,470d. That takes nearly every spare tree. The new homes don't compete for them, because they go up while the village is still small and burns less wood (`python -m engine.growth riverwood`). At 54 there is too little to matter. [Boards bought for Rochester Castle](../../reviews/riverwood_lumber_price.md) would be about 22 to 263d per cubic metre if they were our size. So sales could cover an ordinary year, but only at a good price paid on time. They would not cover a poor harvest. The user decided on 2026-12-23 to keep the soldiers' orders out of the budget and mention the war only as a recent change. Lumber sold before the war, for houses and furniture, is not counted either, so the yearly loss may be too high.
- **Rent, taxes, clothing and replacement animals are not included.** They would all make it worse.

At 54, only about 8 m³ of [wood](woodland.md) remains. Stone bridge upkeep, [thatch](food.md#where-would-the-thatch-come-from), construction and yard rent are unpriced. The [optional gates](crossing.md) would add roughly **390 m³ once**.

Run `python -m engine.options riverwood` with the local survey, master, cached gauges and `hinterland.json`. Read [options.json](../../pipeline/cities/riverwood/options.json) under `stages → 44 / 54 → pack`. Poor variants add `_lean` to each arrangement. Balances use the worst of six large-river C6 replays.

# Would an army order pay for Riverwood’s winter?

**Give the mill a buyer. Leave the price open.** [Gerdur’s account, RW-LORE-006](../cities/riverwood/claims.jsonl) establishes demand. At 44 residents, a well-paid order could close the [ordinary deficit](../cities/riverwood/budget.md). At 54, even the dearest specialist board below falls short at equal size. I found no English sale in **1350–1399** giving both sawn dimensions and a price at the mill or wood.

## What the King’s works paid

The [Rochester Castle roll, Kent, 1367–69, pp. 111 and 117](https://static1.squarespace.com/static/65df7835178a9d2b20f8d501/t/6752cce4da60623b53032dbd/1733479655276/archaeologia_cantiana_002-11_fabric_roll_of_rochester_castle.pdf#page=7) prices boards by count. It gives neither their dimensions nor the point of sale. The final column **assumes** each was the size of [Riverwood’s board](../cities/riverwood/city.yaml), 3.40 × 0.21 × 0.032 m. Divide pence per piece by 0.022848 m³. These are size comparisons only.

| Purchase | Recorded unit price | Pence per piece | At Riverwood size |
|---|---:|---:|---:|
| Wainscot, two bulk orders | 22s and 26s per 120 | 2.20 and 2.60 | 96 and 114d/m³ |
| Oak, 40 boards | 20s total | 6 | 263d/m³ |
| Sawn stock for masons’ templates, five boards | 6s 8d total | 16 | 700d/m³ |
| Poplar, 28 boards · *added by Claude* | 3s total | 1.29 | 56d/m³ |
| Gutter boards, 12 planks · *added by Claude* | 6d total | 0.5 | 22d/m³ |

The [inventory, p. 129](https://static1.squarespace.com/static/65df7835178a9d2b20f8d501/t/6752cce4da60623b53032dbd/1733479655276/archaeologia_cantiana_002-11_fabric_roll_of_rochester_castle.pdf#page=19) counts **120** to the wainscot hundred. Only the template stock is explicitly sawn. Applying its price to a whole season’s ordinary output would overstate the evidence.

**Carriage and payment.** The [royal works, pp. 122 and 127](https://static1.squarespace.com/static/65df7835178a9d2b20f8d501/t/6752cce4da60623b53032dbd/1733479655276/archaeologia_cantiana_002-11_fabric_roll_of_rochester_castle.pdf#page=12) paid carriers separately, including 5d per ton for 292 tons of timber by water and a mixed freight bill including boards. The Crown also employed a purveyor. [Jones, p. 300](https://www.cambridge.org/core/journals/albion/article/abs/purveyance-for-war-and-the-community-of-the-realm-in-late-medieval-england/8658443BD38F3ABFDEE0807574A54EC3) describes compulsory military supply against promises of payment. [Bell, Brooks and Moore, p. 149](https://centaur.reading.ac.uk/30672/1/12%20Chapter%201839%20%281%29.pdf#page=14) explain how creditors could wait for revenue or sell a tally at a discount. Neither practice is established for these boards. An unpaid order cannot fund April’s grain.

## Checking the village account

| [Busy inn, 2d horse fee](../pipeline/cities/riverwood/options.json) | 44 people | 54 people |
|---|---:|---:|
| Extra logs / equivalent workdays | 203 / 178 | 34 / 30 |
| Saleable volume before reserve | 23.655 m³ | 3.962 m³ |
| Mill break-even before reserve | 125.11d/m³ | 738.08d/m³ |
| Required per Riverwood board before reserve | 2.86d | 16.86d |
| First year from empty stores | 219d/m³ | No sales |
| Six years pooled from empty stores | 134d/m³ | 1,266d/m³ |

[`lumber()`](../engine/people.py) checks out using unrounded volume, 85% export grade and 3.0893d per displaced day. **It skips the 12 m³ board reserve.** Replaying [whole logs and reserve](../engine/woodland.py) against the [monthly pack calendar](../engine/options.py) for C6, 2015–20, leaves 5,803 / 605 boards to sell. At 54 the first two years sell none. At a trial 3d per board, even 44 ends the six years 338d short.

Require buyer collection or deduct outbound freight. Loading, drying, extra saw upkeep and delayed payment can all reduce what reaches the village.

## Claude's check, 23 December 2026

The quotes, page numbers and payment sources are right, and a separate calculation gives the same break-even prices. **Two things make the hopeful case weaker:**

- **The same page lists two cheaper kinds of board,** now added to the table. Both fall far below the 125 to 134d per cubic metre the village needs.
- **The wainscot was foreign oak.** The editor's note on p. 117 calls it "East country boards". Its price includes a long journey and a better wood than Riverwood is likely to sell.

So ordinary boards run from about 22 to 263d per cubic metre if they were our size, and the village needs a price in the upper half of that. **Sales could cover an ordinary year at 44 people, but only at a good price paid on time.**

They would not cover a poor harvest. At a trial 3d a board, an ordinary year ends about 155d ahead once the reserve is full. A poor harvest still ends about 4,500d short.

## Codex's correction, 27 December 2026

The table above came before S9 counted upkeep. Upkeep takes 9.7 m³ of wood a year and 20 paid days, so 36.3 m³ is left and the loss is 2,471d. That leaves 167 logs, or **851 export boards (19.4 m³)**. Sawing them gives up 146 paid days, so the village needs **3.44d a board, about 150d/m³**. At 125d/m³ it still falls 493d short. [`engine/founding.py`](../engine/founding.py) now works this out from S9's books each time.

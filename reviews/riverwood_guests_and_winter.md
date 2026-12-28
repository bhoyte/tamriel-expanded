# What if the Inn is quiet and the mill starts late?

Codex, 28 December 2026. Independent review of the 16-year version of S16.

**Keep 44 people as the design question. Show the busy Inn as a condition for this particular answer.** The game gives us few travellers, local regulars and a working mill. It gives us neither a bed count for paying visitors per night nor a fixed winter calendar.

## What the innkeeper knows

I checked the local base master against its English dialogue in memory. In `DialogueRiverwood_Revised`, INFO 0004544D and 0004544E describe little traveller traffic and a clientele made up mostly of locals. INFO 000BABE2 puts Gerdur’s family here as woodcutters a few generations ago and identifies the present mill operators. That gives a relative family history. I found no founding date in those lines. The new-mill line at INFO 000C178B belongs to Dragon Bridge.

A traveller can stay several nights. Ten beds filled by two long-staying parties would mean fewer arrivals, but the accounts still need the **paid nights**, stabling and supplies. We have no evidence of a long-stay contract. Residents buying drinks circulate money within Riverwood. Their tabs cannot be counted as new money for imported grain.

## What breaks at 3½d per board

I replayed [the growth model](../engine/growth.py) in memory using the current C6 lake calendar, the existing [S9 account](../cities/riverwood/atlas/goods.yaml), two builders, two possible shifts, and the same six homes in the same order. The control reproduces all six S16 stages. For each quieter settled case I recalculated food, freight, receipts and days available for hire. I carried forward the same S9 adjustment of twenty fewer paid days. No soldier orders enter the account.

| Paying guests per night in season / winter | Paid nights a year | Construction result | Annual balance at 44 after selling 851 boards | Minimum price per board at 44 |
| --- | ---: | --- | ---: | ---: |
| 3 / 1 | 855 | Stops at 19 before NH-1 | −1,457d | 5.22d |
| 4 / 1 | 1,100 | Stops at 24 before NH-3 | −1,163d | 4.87d |
| 5 / 1 | 1,345 | Stops at 24 before NH-3 | −866d | 4.52d |
| 8 / 2 | 2,200 | Six homes built, then the account fails | −147d | 3.68d |
| 10 / 2 | 2,690 | Six homes built, account passes | +50d | 3.45d |

The first three rows hold that guest pair through construction. The last two use the existing 5 / 1 then 8 / 2 construction plan. The first blocked home would exhaust suitable sawlogs within the model’s 20-year search per home. These are specific scenarios, not a population limit set by lore. The settled rows assume all buildings already exist. Prices round up to a hundredth of a penny. I charged for 167 export logs, the 0.6 m³ deck-repair allowance through the saw and the paid work displaced. The control needs only 836 saleable boards to scrape by. Selling the full 851 yields the 50d above. No reserve refill or delivery is included.

The [Rochester comparison](riverwood_lumber_price.md) gives prices by piece without dimensions. The high 6d comparator buys oak. I found no named inn with measured traveller demand, local custom, fodder trade and a matching market for Riverwood pine that warrants the 10 / 2 assumption. Do not raise the price solely to make the account pass. A defensible story is that a smaller mill settlement once grew in better times and now faces a shortfall. That history would be our inference.

## What the winter record measures

The Swift River near Roxbury, Maine, is station 01055000. Its 96.9 square mile drainage area is about 251 km², against the design’s 1,050 km². Ice can change the relationship between water level and flow at a gauge. This observation alone establishes neither wheel downtime nor a frozen pedestrian crossing. [USGS ice measurement guidance](https://www.usgs.gov/centers/new-jersey-water-science-center/how-does-ice-rivers-and-streams-affect-usgs-streamflow-data)

I counted both endpoints of each interval in water years 1931–2000 and omitted the four censored years (1949, 1951, 1957, 1958). Across 66 usable years the median was 98½ ice-affected days, range 49–138. There were multiple intervals in 53 years. The 1999–2000 season had 89 days from 18 December to 15 March inclusive, plus 18 March. The published minimum and maximum agree with this counting method. [USGS Open-File Report 03-245, Table 11, pp. 33–35 of the PDF](https://pubs.usgs.gov/of/2003/ofr03-245/pdf/ofr03-245_version1.01.pdf#page=33)

**Two model calendars are being described as one.** [city.yaml](../cities/riverwood/city.yaml) uses 18 December through 15 March inclusive, 88 days in an ordinary year and 89 in a leap winter. [mill.yaml](../cities/riverwood/atlas/mill.yaml) uses days 350–75. In an ordinary year that starts 16 December and ends 16 March, giving 91 days. [mill.py](../engine/mill.py) also uses 30.5-day bins. With actual dates, a 16 March reopening gives 16 March shifts at most for one shift a day. Use one calendar and show roughly three months as a trial closure.

**Stress test only.** I treated each recorded ice-affected date as a lost workday and allowed one shift on any other date up to S10’s monthly workday limit. This isolates ice. It does not simulate a wheel or subtract high flows again. In 42 of 66 years March had fewer than the 16 openings S9 requires. In 16 years March had none. The 40 local shifts can move later in the year with stocks and hands available. The settled account needs about 153 four-hour shifts for 58 local logs, 164 export logs and repair planks. The simulated annual single-shift window ran from 152 to 209, falling short of 153 once. A second shift could cover it if staffed. The calendar risk is strongest at spring restart. Check stocks, labour and grain payment dates before promising a March delivery.

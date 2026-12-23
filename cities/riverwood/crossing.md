# Riverwood's stone bridge, drain and gates

**The bridge, its stone ends, a drain under the road and the three village gates are in Unreal.** Layer 3 stays `proposed`. **These are a rough study.** On 22 December 2026 the user questioned the logic of the gates and paused building. Their purpose and form go back to the [atlas](atlas/README.md), sheet S5.

Frames: [bridge](../../pipeline/cities/riverwood/crossing/L3_span.png) · [deck](../../pipeline/cities/riverwood/crossing/L3_deck.png) · [drain](../../pipeline/cities/riverwood/crossing/L3_culvert.png) · [south gate](../../pipeline/cities/riverwood/palisade/L3_southgate.png) · [north gate](../../pipeline/cities/riverwood/palisade/L3_northgate.png) · [east gate](../../pipeline/cities/riverwood/palisade/L3_eastgate.png) · [valley](../../pipeline/cities/riverwood/palisade/L3_gates.png). [Settings](city.yaml)

## Two corrections from the game's own models

- **The bridge is stone, not timber.** Bridge01 has three arches, solid ends, pointed piers and a humped deck. The earlier six-span timber trial is replaced.
- **Riverwood has no ring wall.** It has three gates, each part of a short, roofed timber walkway. At the enlarged size they stand in the gaps between river and cliff.

## The bridge

| | Game, at door scale | Ours |
| --- | ---: | ---: |
| Length | 35 m | 84 m |
| Main arch | about 7 m | 18 m |
| Side arches | about 5.7 m | 15.5 m |
| Roadway between the parapets | about 4.4 m | 4.5 m |

- **Lengths follow the river. Width, parapets and stones stay at human size.**
- **Slope:** the deck climbs at up to 7%, from 4.5 m above the village water at each end to 6.7 m in the middle.
- **Piers** are 4.5 m thick, a quarter of the main arch. Alberti's rule in 1452 was a quarter. Later rules went as low as an eleventh ([Politecnico di Torino thesis, table 3.3](https://webthesis.biblio.polito.it/32729/1/tesi.pdf#page=58)).
- **Arch stones** are 1 m deep. Gautier's rule gives 1.5 m for this span and Perronet's gives 0.96 m (table 3.1).
- **Load:** the UK arch formula ([BA 16/97, 3.10](https://www.standardsforhighways.co.uk/tses/attachments/6b7d2550-822b-49dd-85ea-d93e1dfded98)) gives 33.9 t per axle for an ideal arch. With the lowest material and joint factors, plus assumed factors for condition and several spans, it falls to about 5.9 t. A 540 kg load on a 430 kg cart is about 1 t. That guide is superseded and covers the arch only, so this is a sense check, not a design.
- **Water:** the arches keep 181 m² of the river's 208 m² open at village level. At +1 m they pass 228 m². The main arch is still 4.3 m above the water there.
- **Stone:** about 1,850 m³ above the riverbed, including the fill. That is far beyond a village of 34. Treat the bridge as older than the village or paid for from outside. That is our inference, not game lore.

## The drain under the road

The road to the bridge closes off a hollow on its inland side. A 19 m stone drain, 0.6 m square, carries that water under the road to a natural pit at about river level.

- It carries about 223 L/s when half blocked. The heavy rain trial brings 27 L/s.
- The pit holds about 96 m³ below 2.4 m. That is an hour of the heavy trial from the hollow alone, before counting the pit's own runoff. The road is 1.7 m higher. How fast the pit soaks away is unknown.
- Only the two stone ends are modelled.

## The gates

| | Walkway | Room under the gate | Steepest deck | Timber |
| --- | ---: | ---: | ---: | ---: |
| South | 81 m | 2.8 m | 13% | 152 m³ |
| East | 60 m | 2.8 m | 10% | 113 m³ |
| North | 65 m | 2.8 m | 9% | 121 m³ |

- Each stands on the game's line, and each road passes within about 1 m of the game's gate.
- Openings are 6 m wide, as in the game. The earlier 3.8 m figure is replaced. The game has no gate doors, so none are built.
- Posts, boards and stairs stay at human size. The extra length is filled with more bays, not stretched ones.
- **They control carts, not people.** The lines leave gaps, as the game's do. At the south line's hill end, steep ground starts 54 m away.
- **The timber is real money.** About 390 m³ is close to a year and a half of the mature village's firewood (267 m³ a year).
- The nearest house is 23 m away. The nearest new home plot is 4.7 m from the east walkway's centre line.

## Still open

- Foundations, scour, ice and flood loads. The river's flood level is still not established.
- The far-bank wing walls stand a little proud of the ground behind them.
- One boulder in the game overlaps the river end of the south walkway.
- Timber upkeep and the bridge's stone are not in the village budgets. Those budgets still charge the village for a timber bridge deck and use the old, smaller water supply.
- Roadside stone walls, garden fences and road signs come with the buildings.

## Run it

After the terrain and water steps, with Unreal open:

1. `python -m engine.unreal_bridge riverwood`, then the same command with `span`, `upstream`, `deck`, `arch` or `culvert` for a frame
2. `python -m engine.unreal_palisade riverwood`, then with `southgate`, `northgate`, `eastgate` or `gates`

Tests: `python -m unittest engine.test_crossing`.

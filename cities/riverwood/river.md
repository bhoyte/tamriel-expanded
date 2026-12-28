# Why Riverwood's river is so big

**Lore sets the size of the river. The land that feeds it has to be about 1,050 km², not the 1.7 km² drawn on our enlarged map, and the journeys described in Skyrim's own books allow that.** This is a reconstruction. It does not close Layer 2, which stays `proposed`.

> **Changed on 27 December 2026.** We first sized the river from its 35 m mill arm and let the enlargement deepen it. That gave a slow river that could not turn the mill the game shows. We now use its own middle width, 53 m, and keep the game's depth. This is our choice, not evidence. Older studies that quote 471 km² or 10.8 m³/s used the first case.
>
> **Changed on 28 December 2026.** Real rivers now back the size. Two in Maine measure almost the same. The drawn bed was still 3.2 m deep and is now 1.15 m. The mill no longer stops for three months, because rivers just below big lakes hardly freeze.

> **Checked by Codex on 28 December 2026.** It agrees with the width, depth and speed at average flow, from its own reading of the USGS measurements. The slope is still our trial figure. Two things to remember:
>
> - **Let the banks show in a dry shot.** On the middle day of the year about 16 m³ a second goes by, 0.47 m deep. At 7 m³ the water would be only 0.28 m deep across the full width, and the real rivers shrink to about 35 m wide.
> - **Vanceboro is good evidence for size and weaker evidence for ice.** A dam stands about 120 m upstream, all 98 of its yearly floods are marked as regulated, and the ice count uses days USGS estimated, which aren't sightings of ice.

> **Replaced on 28 December 2026.** The river now comes first, from real ones: 45 m wide, 0.59 m deep, 0.9 m a second, with 24 m³ going by. The mill was then fitted to it with two low weirs ([settings](atlas/mill.yaml), RW-REC-064 and 073). The text below is the older version with a rock ledge, kept for the reasoning about lake and catchment.

[Results](../../pipeline/cities/riverwood/hinterland.json) · [Settings](city.yaml) · [Model](../../engine/hinterland.py) · [Visible water](water.md) · [Literal-map study](seasonal.md)

## Real rivers this size

| River | Land | Average flow | Width | Depth | Speed |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Ours, both arms at the island** | 1,047 km² | 24 m³/s | 67 m | 0.9 m, 1.15 m as drawn | 0.40 m/s |
| Carrabassett, near North Anson, Maine | 912 km² | 21 m³/s | 65 m | 0.90 m | 0.39 m/s |
| Sandy, near Mercer, Maine | 1,336 km² | 29 m³/s | 64 m | 0.87 m | 0.39 m/s |
| Clyde, just below the Falls of Clyde | 933 km² | 26 m³/s | about 60 m | not given | not given |

Widths, depths and speeds in Maine are the middle of 18 and 22 measurements at 18 to 32 m³/s (RW-HIST-109). `python -m engine.founding riverwood` tests ours against them every time.

A river like this is waist deep at normal water, 0.3 to 0.5 m deep in a dry spell and 1.3 m deep in a high spring. People can wade its shallow places in dry weeks. An average depth doesn't prove a safe crossing.

## The brick: what lore fixes

- [Lake Ilinalta is the source of the White River](https://en.uesp.net/wiki/Lore:Lake_Ilinalta), the [longest river in Skyrim](https://en.uesp.net/wiki/Lore:White_River). It passes through Riverwood.
- The game draws a broad river, three falls and a large lake upstream. We keep all of them where they are.
- [An Explorer's Guide to Skyrim](https://en.uesp.net/wiki/Lore:An_Explorer%27s_Guide_to_Skyrim), a book in the game, calls the ride from Helgen to the Guardian Stones an afternoon's ride, and puts the Ritual Stone a few hours east of Whiterun. In the game those places are only 260 m and 350 m apart in a straight line.

So the country in the books is far larger than the map. The map is a compressed drawing of it.

## The mortar: what makes it work

**1. The land is bigger than the map.** A horse walks at [4 to 6.4 km/h](https://www.fs.usda.gov/t-d/pubs/htmlpubs/htm07232816/page07.htm). We read "an afternoon" as 3 to 5 hours and "a few hours" as 2 to 4, and let roads wind up to 1.5 times the straight distance. Both journeys then fit a country **31 to 73 times** the map's width.

**2. That is enough land for the river.** A [US Geological Survey study of rivers in Maine](https://pubs.usgs.gov/sir/2004/5042/) relates a river's width to the land draining into it. Its rivers drain 8 to 770 km².

| River width used | Land needed | Stretch of the map | Inside the 31 to 73 range? |
| --- | ---: | ---: | --- |
| **53 m, the middle width of the whole river (used)** | **1,047 km²** | **68 times** | Yes |
| Same, with the study's standard error | 564 to 1,943 km² | 50 to 93 times | Partly |
| 35 m, the mill arm and narrow reaches (first case) | 471 km² | 46 times | Yes |
| 67 m, both arms at the island added together | about 1,640 km² | 85 times | **No** |

Our choice reaches past the largest river in the Maine study, 770 km².

The game clock alone, which runs 20 times faster than real time, gives only 90 km² and a 15 m river. It is not enough by itself.

**3. Rock lips hold the pools, and the river still moves.** Each fall works like a natural weir. Because we keep the game's own depth, the river passes the village at about 0.4 m a second on average and 0.84 in spring.

**4. The lake steadies it.** On the lore scale Lake Ilinalta covers about 290 km². It fills in wet weeks and drains slowly over the upper fall. We ran real daily records through it:

| Climate used | Average flow | Lowest day | High spring water | Highest day | Pool rise that day, below the mill |
| --- | ---: | ---: | ---: | ---: | ---: |
| Wetter, Swift River in Maine, 71 years | 24.0 m³/s | 2.6 m³/s | 70 m³/s | 141 m³/s | 0.75 m |
| Colder, three Krycklan streams in Sweden, 6 to 7 years | 11.3 to 12.6 m³/s | 2.1 to 3.0 m³/s | 25 to 38 m³/s | 50 to 62 m³/s | 0.2 to 0.3 m |

"High spring water" is exceeded on 5% of days. Pool rise is measured from the normal level, treating the lower fall as a 74 m weir.

**5. A rock ledge turns that into power.** A line of natural rock crosses both arms at the island and holds the water back by half a metre. Beside the wheel a timber gap 1.6 m wide lets a fifth of the river through at 2.8 m a second. That gives the wheel about 3.7 kW, and the saw needs about 2.2. [Mill step](../../engine/mill.py) · [Settings](atlas/mill.yaml)

## What it changes

- **The river turns the mill wheel.** The wheel stands in the river, as in the game, with no channel. It can saw on about 358 days in an ordinary year and 335 in a hard winter. Rivers just below big lakes in Maine and New Hampshire lose 0 to 6 days to ice in a middling winter and 19 to 29 in a hard one (RW-HIST-111). With half the river it still saws on about 320 days. In the colder Swedish climate the river is about half as big, so it would have less water to spare.
- **The forest is the limit, not the water.** The [woodland study](woodland.md) leaves no logs to spare in its main case. The village has logs for about 40 shifts of its own.
- **Household water is unchanged.** The two hillside springs keep their surveyed areas. A bigger river does not make its water safe to drink.
- **The falls change with the seasons.** Average flow is about 32 cm deep over the upper lip, high spring water 66 cm and dry spells 12 cm or less, so rock shows through in a dry summer.
- **Floods matter, and no floor gets wet.** Even in the worst storm we could make up, 850 m³/s, the water below the ledge rises 3.24 m and above it 4 m. Alvor's forge comes closest, with 11 cm to spare.

## Where this rule stops

Use the lore scale only for the catchment, the lake and river flow. The village, its valley, roads, plots, springs and journeys on screen stay at 2.75 times the game's size. Heights are not stretched.

## What could be wrong

- The hours, road winding and the choice of the middle width are our readings. A width of 67 m would not fit.
- The rock ledge is ours. The game shows a working mill and no ledge.
- One scale is applied evenly to the whole catchment. Its shape comes from the compressed map.
- The Maine curve describes free-flowing rivers that shape their own beds. Riverwood's pools are held by rock.
- The runoff records come from streams without such a large lake, so evaporation from it is not counted. Real rivers below big lakes in New England carry up to 30% less for their land. The wheel would still have enough.
- The climate records stand in for Skyrim's weather, which has no measurements.

## Run it

`python -m engine.hinterland riverwood` takes about 10 seconds. `python -m unittest engine.test_hinterland` runs the synthetic checks.

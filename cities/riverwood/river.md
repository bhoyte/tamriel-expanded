# Why Riverwood's river is so big

> **Changed on 27 December 2026.** We now size the river from its middle width of 53 m, not the 35 m mill arm, and we keep the game's own depth when we widen it. It averages about 24 m³ a second and moves at about 0.4 m a second, 0.8 in spring. The land feeding it becomes about 1,050 km², still inside the range the books allow. This size is our choice. The smaller figures below are the older case.

**Lore sets the size of the river. The land that feeds it has to be about 470 km², not the 1.7 km² drawn on our enlarged map, and the journeys described in Skyrim's own books allow that.** This is a reconstruction. It does not close Layer 2, which stays `proposed`.

[Results](../../pipeline/cities/riverwood/hinterland.json) · [Settings](city.yaml) · [Model](../../engine/hinterland.py) · [Visible water](water.md) · [Literal-map study](seasonal.md)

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
| 35 m, the mill arm and narrow reaches | 471 km² | 46 times | Yes |
| Same, with the study's standard error | 254 to 875 km² | 34 to 62 times | Yes |
| 53 m, the middle width of the whole river | 1,047 km² | 68 times | Yes, but beyond the Maine rivers' size |
| 67 m, both arms at the island added together | about 1,640 km² | 85 times | **No** |

The game clock alone, which runs 20 times faster than real time, gives only 90 km² and a 15 m river. It is not enough by itself.

**3. The rock lips hold the water wide.** Each fall works like a natural weir, with a still pool behind it. That is why the pools are broader than the narrow reaches, and why we size the river from the narrow ones. At average flow the water at the island moves only about 6 cm a second.

**4. The lake steadies it.** On the lore scale Lake Ilinalta covers about 130 km². It fills in wet weeks and drains slowly over the upper fall. We ran real daily records through it:

| Climate used | Average flow | Lowest day | High spring water | Highest day | Village pool rise that day |
| --- | ---: | ---: | ---: | ---: | ---: |
| Wetter, Swift River in Maine, 71 years | 10.8 m³/s | 0.9 m³/s | 35 m³/s | 101 m³/s | 0.9 m |
| Colder, three Krycklan streams in Sweden, 6 to 7 years | 5.1 to 5.7 m³/s | 0.5 to 0.9 m³/s | 13 to 21 m³/s | 33 to 42 m³/s | 0.4 to 0.5 m |

"High spring water" is exceeded on 5% of days. Pool rise treats the lower fall as a 74 m weir.

## What it changes

- **The mill can run on most ice-free days.** It takes 110 litres a second, 12 to 22% of the river on the driest ice-free day. That allows about 259 working days a year, stopping for ice and high water. The literal map gave 41 to 45 four-hour shifts, or about 89 in the wetter climate.
- **The forest becomes the limit, not the water.** The [woodland study](woodland.md) already leaves no logs to spare in its main case. A better-fed mill does not create more timber. The [village budgets](budget.md) now use this larger river for 44 and 54 people.
- **Household water is unchanged.** The two hillside springs keep their surveyed areas. A bigger river does not make its water safe to drink.
- **The falls change with the seasons.** Full curtains, as shown in Unreal, are high spring water at about 40 m³/s, 45 cm deep over the upper lip. At average flow the sheet is 11 to 19 cm deep, and in dry spells 4 to 6 cm, so rock would show through.
- **Floods now matter.** A wide lower fall keeps the rise small, but these are daily averages. Short peaks, ice jams and log jams could be higher. A 1 m rise already comes within about 2 cm of the eastern footway to the island ([hydrology](hydrology.md)).

## Where this rule stops

Use the lore scale only for the catchment, the lake and river flow. The village, its valley, roads, plots, springs and journeys on screen stay at 2.75 times the game's size. Heights are not stretched.

## What could be wrong

- The hours, road winding and the choice of the narrow width are our readings. A width of 67 m would not fit.
- One scale is applied evenly to the whole catchment. Its shape comes from the compressed map.
- The Maine curve describes free-flowing rivers that shape their own beds. Riverwood's pools are held by rock.
- The runoff records come from streams without such a large lake, so evaporation from it is not counted. It would lower the flow.
- The climate records stand in for Skyrim's weather, which has no measurements.

## Run it

`python -m engine.hinterland riverwood` takes about 10 seconds. `python -m unittest engine.test_hinterland` runs the synthetic checks.

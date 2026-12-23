# Can the first 34 residents move in?

**The layout works on the sampled ground, with conditions.** Four new homes fit, every home can reach a tap in time if the taps run faster, and the pack trail can drain once four stone fords are added. The money is the weak point: the village stays solvent only if the inn is busy and charges about 4d per visiting horse.

This is a design trial. Nothing here is approved for placement.

[Map](../../pipeline/cities/riverwood/fieldwork.png) · [Calculation](../../pipeline/cities/riverwood/fieldwork.json) · [Inputs](city.yaml) · [Model](../../engine/fieldwork.py) · [Earlier access study](options.md) · [Carrier evidence](../../reviews/riverwood_pack_carriers.md)

Codex designed the yard, trail, bridge, street, home and carrier checks. Claude added the drainage network, map, tests and this report on 2026-12-22, then moved the trail and yard clear of the real rock.

## Homes and water

The first four plots each hit something the earlier screen missed: the forge area, the gate walls, a rock, or stonework. They were moved.

| New household | Walk to street | Walk to tap |
| --- | ---: | ---: |
| Woodland and hauling | 3 m | 34 m |
| Mill yard and carpentry | 3 m | 16 m |
| Food and preservation | 9 m | 25 m |
| Inn and services | 28 m | 21 m |

Paths are 2 m wide with a clear shoulder and no step steeper than 15%. Plots clear the +3 m flood screen.

Three of the four plots have small loose rocks on them, 1.2 to 1.6 m tall over 2–9% of the plot. Clear them or build around them. No cliff touches a plot.

Winter water collection must take under five minutes. On the busiest day, with 20 visitors:

- At 0.2 L/s per tap the worst trip takes **13.6 minutes**. It fails because one tap serves too many people.
- At **0.3 L/s per tap it takes 3.7 minutes**, measured from the new doors. Use this rate for the trial. No spring yield has been verified to supply it.

## The trail had to move

**The first route was blocked by cliffs.** The game places rock and cliff models on top of its ground survey, and the first design only read the ground. Tested against the real model shapes, 605 m of the 1,404 m route had rock standing more than 0.5 m above the tread, up to 25 m high.

The new route is 1,581 m long, 177 m more. It was found by searching for a line that handles height, turning and rock together. [Map of both routes](../../pipeline/cities/riverwood/trail_rock.png).

| Against real rock over 0.5 m | Result |
| --- | --- |
| New trail, 3 m cleared strip | Clear. The tallest rock is 0.47 m |
| Street and both bridge approaches | Clear |
| Yard | One loose rock pile, 1.4 m tall, to remove |

- **The yard moved 3 m toward the road.** That clears a 5.6 m cliff piece and cuts its earthwork from 2.92 to 2.43 m.
- **The bends are tighter.** The tightest is a 4.0 m radius. The [Equestrian Design Guidebook, chapter 4](https://www.fs.usda.gov/t-d/pubs/htmlpubs/htm07232816/page08.htm) gives 1.5 m as the smallest comfortable turn, but suggests at least 6.1 m for climbing turns, so the tight ones need care on site.
- **Two parts of the trail pass 9.9 m apart** at one loop.
- Shapes come from the installed game files, read locally by `engine/cliffs.py`. Nothing is copied out. Two cloth banner models have no fixed shape and were skipped.

## Trail drainage

The trail drops 143 m over 1,581 m. Water from the slope above has to cross it without washing it out.

**The first rain estimate was too low.** It stopped counting water at every small dip in the terrain. Real dips fill and spill over, so the model now fills them. The largest catchment above one 20 m section of the new route is 1.25 ha. Water leaving one drain is also followed downhill, because it often reaches a lower bend of the same trail.

| Check | Moderate rain, 25 mm/h | Heavy rain, 50 mm/h |
| --- | ---: | ---: |
| Largest flow at one section | 76 L/s | 151 L/s |
| Sections over capacity, earth drain | 10 | 14 |
| Sections over capacity, stone-lined drain | 1 | **4** |

There are 80 sections.

**Proposed drainage**

- **75 drain outlets**, about one every 21 m. Most are 1 to 4 m long and the longest on the open hillside is 15 m. The trench stays under 1.2 m deep. Of these, 52 pass under or across the tread.
- **Four stone fords** in the sections starting at 0, 660, 720 and 980 m from the bridge. The tread dips and is paved so heavy flow can cross it.
- **Stone lining for 60 of 80 sections.** The trail is steep enough that water in a side drain could exceed the 1.2 m/s trial limit for bare earth.
- **Two drains end inside the 12 m river setback:** a 10 m one about 62 m from the bridge and a 28 m one at the yard. Both need their own check for erosion and river levels.

Five sections have no outlet of their own and pass water to the next one. None is left trapped.

**How this compares with real practice**

- The [US Forest Service trail manual, PDF pp. 30–31](https://foresthistory.org/wp-content/uploads/2017/01/Trail_Construction_on_the_National_Forests.pdf#page=30) puts water bars about 100 yards apart on graded hillsides, closer where sudden heavy rain is common. This trail needs them much closer.
- The same manual, PDF p. 15, accepts fords where high water is rare and brief.
- The modern [Equestrian Design Guidebook, chapter 4](https://www.fs.usda.gov/t-d/pubs/htmlpubs/htm07232816/page08.htm) suggests a 5–10% outward slope on simple horse trails. The trial uses 5%. It also warns that water bars often clog and wash out, so budget for upkeep.

Rain intensity, 50% runoff, drain roughness and the earth speed limit are trial values with no local record. Flow storage in the dips is ignored, which errs on the wet side.

## Trail and yard

- **Lead animals in two groups of four.** Rest areas of 14 m keep the peak cut or fill at 3.03 m, under the 3.5 m limit. Resting all eight together needs 28 m, which raises it to 3.90 m and puts 29 m of trail over the limit.
- **The rests are short.** The Equestrian Design Guidebook suggests level stretches of at least 30 m for packstock. The 14 m rests are a compromise for this hillside.
- **627 m of trail has a low edge still inside a cut.** This is why so many drains must cross the tread.
- **Trees in the way.** The 3 m strip crosses the outer boxes of 60 trees and plants and 7 fence pieces. Those trees would need clearing. Rock is covered by the real-shape test above.
- **The 16 m yard fits** its hay, goods, unloading, lane and tie areas without overlap. It peaks at 2.43 m of cut or fill.
- **Bridge and street.** Both bridge approaches stay under 7.5%, with up to 3 m of fill. A single group of four weighs about 24 kN. The street to the trader needs up to 1.6 m of regrading, because the ground there reaches 42% in one place. Bridge strength is not established.

## Carrier and hay

Pack work is grouped into two blocks per order, days 7–9 and 14–17. Animal hire is tested at 3.1d a day on top of feed.

| Trial | Peak goods in yard | Oats left at lowest point | Busy inn, 4d horse fee | Also paying for idle days | Busy inn, 2d fee |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Two blocks, 40 kg hay** | 2.73 t | 3.7 days | **+416d** | −827d | −2,274d |
| One block, 40 kg hay | 3.95 t | **runs out** | +416d | −827d | −2,274d |
| Two blocks, 30 kg hay | 2.73 t | 3.7 days | +66d | −1,053d | −2,624d |

Figures are the worst of six flow years, in comparison pence.

- **40 kg of loose hay may not fit on an animal.** [NDSU Extension, Table 1](https://www.library.nd.gov/statedocs/NDSUExtensionService/AS-128220100324.pdf) gives loose grass hay as 53–70 kg/m³. At the loose end 40 kg fills 0.75 m³, over the 0.60 m³ trial limit. At 30 kg it fits, but the surplus almost disappears. Tightly bundled hay would solve this.
- **The village cannot afford both hire and idle days.** It needs a carrier with other work.
- **Two trips a day fit.** With both bridge approaches and staggered groups, a round trip takes 187 minutes. Two leave about 106 minutes in an eight-hour day.
- The yard has room: 2.1 t of loose hay against a 0.76 t peak.

Trail building, drain upkeep, yard rent and losses are not included.

## What this means for the build

1. Keep 34 residents as the first stage, with the four moved plots.
2. Use 0.3 L/s taps in the trial and look for a source that could supply them.
3. Show the trail with regular drains and stone fords. They are honest detail and give the approach shot something to read.
4. Tell the inn's horse trade as the thing that keeps the village alive.
5. Check bridge landings and the two riverside drains by eye in Unreal before placing anything.

Still open: spring yield, river levels, bridge strength, winter use, rider numbers, a willing carrier and full-width earthworks.

Run `python -m engine.fieldwork riverwood` with the base extraction, installed master and cached gauge series. Run `python -m unittest engine.test_fieldwork` for synthetic checks.

# Can the first 34 residents move in?

**The layout works on the sampled ground, with conditions.** Four new homes fit, every home can reach a tap in time if the taps run faster, and the pack trail can drain once five stone fords are added. The money is the weak point: the village stays solvent only if the inn is busy and charges about 4d per visiting horse.

This is a design trial. Nothing here is approved for placement.

[Map](../../pipeline/cities/riverwood/fieldwork.png) · [Calculation](../../pipeline/cities/riverwood/fieldwork.json) · [Inputs](city.yaml) · [Model](../../engine/fieldwork.py) · [Earlier access study](options.md) · [Carrier evidence](../../reviews/riverwood_pack_carriers.md)

Codex designed the yard, trail, bridge, street, home and carrier checks. Claude added the drainage network, map, tests and this report on 2026-12-22.

## Homes and water

The first four plots each hit something the earlier screen missed: the forge area, the gate walls, a rock, or stonework. They were moved.

| New household | Walk to street | Walk to tap |
| --- | ---: | ---: |
| Woodland and hauling | 3 m | 34 m |
| Mill yard and carpentry | 3 m | 16 m |
| Food and preservation | 9 m | 25 m |
| Inn and services | 28 m | 21 m |

Paths are 2 m wide with a clear shoulder and no step steeper than 15%. Plots clear the +3 m flood screen.

Winter water collection must take under five minutes. On the busiest day, with 20 visitors:

- At 0.2 L/s per tap the worst trip takes **13.6 minutes**. It fails because one tap serves too many people.
- At **0.3 L/s per tap it takes 3.7 minutes**, measured from the new doors. Use this rate for the trial. No spring yield has been verified to supply it.

## Trail drainage

The trail drops 142 m over 1,404 m. Water from the slope above has to cross it without washing it out.

**The first rain estimate was too low.** It stopped counting water at every small dip in the terrain. Real dips fill and spill over, so the model now fills them. The largest catchment above one 20 m section rises from 1.20 to 1.83 ha. Water leaving one drain is also followed downhill, because it often reaches a lower bend of the same trail.

| Check | Moderate rain, 25 mm/h | Heavy rain, 50 mm/h |
| --- | ---: | ---: |
| Largest flow at one section | 95 L/s | 190 L/s |
| Sections over capacity, earth drain | 8 | 19 |
| Sections over capacity, stone-lined drain | 0 | **5** |

There are 71 sections.

**Proposed drainage**

- **59 drain outlets**, about one every 24 m. Most are 1 to 4 m long and the longest on the hillside is 10 m. The trench stays under 1.2 m deep. Of these, 47 pass under or across the tread.
- **Five stone fords** in the sections starting at 520, 540, 660, 960 and 1,080 m from the bridge. The first two are neighbours and could be one wider ford. The tread dips and is paved so heavy flow can cross it.
- **Stone lining for 57 of 71 sections.** The trail is steep enough that water in a side drain could exceed the 1.2 m/s trial limit for bare earth.
- **One 24 m drain at the bridge end.** The trail has a low point there with no other way out. It ends about 9.5 m from the water, inside the 12 m setback, so it needs its own check for erosion and river levels.

Twelve sections have no outlet of their own and pass water to the next one. None is left trapped.

**How this compares with real practice**

- The [US Forest Service trail manual, PDF pp. 30–31](https://foresthistory.org/wp-content/uploads/2017/01/Trail_Construction_on_the_National_Forests.pdf#page=30) puts water bars about 100 yards apart on graded hillsides, closer where sudden heavy rain is common. This trail needs them much closer.
- The same manual, PDF p. 15, accepts fords where high water is rare and brief.
- The modern [Equestrian Design Guidebook, chapter 4](https://www.fs.usda.gov/t-d/pubs/htmlpubs/htm07232816/page08.htm) suggests a 5–10% outward slope on simple horse trails. The trial uses 5%. It also warns that water bars often clog and wash out, so budget for upkeep.

Rain intensity, 50% runoff, drain roughness and the earth speed limit are trial values with no local record. Flow storage in the dips is ignored, which errs on the wet side.

## Trail and yard

- **Lead animals in two groups of four.** Rest areas of 14 m keep the peak cut or fill at 3.33 m, under the 3.5 m limit. Resting all eight together needs 28 m, which raises it to 4.87 m and puts 168 m of trail over the limit.
- **The rests are short.** The Equestrian Design Guidebook suggests level stretches of at least 30 m for packstock. The 14 m rests are a compromise for this hillside.
- **708 m of trail has a low edge still inside a cut.** This is why so many drains must cross the tread.
- **Objects in the way.** The 3 m cleared strip touches 75 placed objects: 43 trees and plants, and 32 rock or cliff pieces. The rocks and cliffs matter most. A [later check](terrain.md) found about 940 m of the trail inside their outer boxes, so the route may need to move.
- **The 16 m yard fits** its hay, goods, unloading, lane and tie areas without overlap. It peaks at 2.92 m of cut or fill, and touches two rock piles, a thicket and a cliff piece.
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
- **Two trips a day fit.** With both bridge approaches and staggered groups, a round trip takes 175 minutes. Two leave about 130 minutes in an eight-hour day.
- The yard has room: 2.1 t of loose hay against a 0.76 t peak.

Trail building, drain upkeep, yard rent and losses are not included.

## What this means for the build

1. Keep 34 residents as the first stage, with the four moved plots.
2. Use 0.3 L/s taps in the trial and look for a source that could supply them.
3. Show the trail with regular drains and stone fords. They are honest detail and give the approach shot something to read.
4. Tell the inn's horse trade as the thing that keeps the village alive.
5. Check rocks, bridge landings and the bridge-end drain by eye in Unreal before placing anything.

Still open: spring yield, river levels, bridge strength, winter use, rider numbers, a willing carrier and full-width earthworks.

Run `python -m engine.fieldwork riverwood` with the base extraction, installed master and cached gauge series. Run `python -m unittest engine.test_fieldwork` for synthetic checks.

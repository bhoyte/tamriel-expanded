# Riverwood's cart roads

**The village's roads are in Unreal, shaped so a loaded cart can use them.** They run from the lower southern road through the south gate and crossroad to both ends of the bridge, with a branch to the east gate. Layer 3 stays `proposed`. The [bridge, drain and gates](crossing.md) followed the same day.

On 22 December 2026 the user agreed that approved ground may change when the change fits the project's principles. This is the first such change.

Frames: [south bend](../../pipeline/cities/riverwood/roads/L3_south.png) · [gate approach](../../pipeline/cities/riverwood/roads/L3_gate.png) · [crossroad](../../pipeline/cities/riverwood/roads/L3_crossroad.png) · [bridge approach](../../pipeline/cities/riverwood/roads/L3_bridge.png). [Settings](city.yaml) · [Design step](../../engine/roads.py) · [Measurements](../../pipeline/cities/riverwood/landscape/report.json)

## What was built

| Road | Length | Steepest design slope | Deepest cut or fill |
| --- | ---: | ---: | ---: |
| South, lower road to the street | 537 m | 7.5% | 3.31 m |
| Street, trader to north gate | 112 m | 7.5% | 1.63 m |
| East branch | 113 m | 7.5% | 1.28 m |
| Bridge approach, village side | 91 m | 6.7% | 2.94 m |
| Bridge approach, far side | 42 m | 3.4% | 2.33 m |

- The roads are 4.8 m wide with a 0.6 m verge each side. Banks rise 1 m in 1.5 m on fill and 1 in 1 on cuts.
- Every road stays under the 3.5 m limit for a single retaining wall across its width.
- About 0.7 ha of ground changed for the roads. The largest change, on the banks outside the road, is 3.8 m.
- Measured in Unreal every 4 m, the surface is within 3 cm of the design. The steepest 4 m stretch measures 8.1%, slightly over the 7.5% target.

## The southern road takes a new line

The game's road climbs a 12 m hump about 250 m before the gate, at 22–27%. Holding 7.5% on that line needs 5.45 m of digging. The new line rounds the river side of the hump instead. It keeps the bend by the river and the view into the village.

About 45 m of it has loose boulders in the way, up to 3.2 m tall in the game. A road crew would have to clear them. No boulders have been placed in Unreal yet. The other roads are clear of real rock.

## The road from Helgen

**Carts can reach Helgen (changed on 27 December 2026, and the user chose to keep it).** The game's own line reaches 46% on our enlarged ground, which no cart could climb. A cart road now winds down beside it.

| Road | Length | Steepest | Most cut or fill | Tightest bend |
| --- | ---: | ---: | ---: | ---: |
| Crossroads to the south gate, past the Guardian Stones | 1,444 m | 12% | 3.2 m | 6.7 m |

- It is 3.6 m wide, one cart, with ten passing places and a stone drain every 40 m.
- **It goes round every cliff.** The first version, drawn earlier the same day, cut through about 144 m of rock more than 2 m high. We had only checked the ground, not the game's rock shapes. Now loose boulders are all that has to be broken up, the tallest 1.1 m.
- About 1.2 km of its edges need dry stone walls, roughly 1,600 m³ of stone. The road is older than the village, so none of that is Riverwood's work.
- Two horses pull about 180 kg up it. Four pull about 730 kg. The climb takes about 36 minutes without rests.
- Packed snow closes it to carts from December to February, when freight already rests.
- The steep old line stays as a short cut for walkers and pack animals.
- Soil and rain on the hill have not been surveyed.

**The Whiterun side keeps its pack trail.** Goods change to pack animals at the valley yard, and the village's food, freight and work are all counted that way. A 12% cart road there is possible: a trial line of about 1.6 km clears the cliffs. It would be a big job for a poor village, so it makes a good question for viewers.

[Settings](atlas/helgen.yaml) · [Design step](../../engine/helgen.py)

## What else changed

- No doorway or building footing in the survey moved. One new home plot has up to 0.4 m of change at its edge, beside the east road.
- Riverbed and water levels are unchanged. The water mesh was rebuilt where the bank beside the road changed.
- The ground along the new pack trail is now held to within 0.18 m of the survey. The old trail's ground got the normal erosion, up to about 1.5 m of change on the hillside north of the bridge.

## Still open

- **Roadside drains are not designed.** A [stone drain](crossing.md) now empties the hollow beside the bridge road.
- Bridge foundations and the river's flood level are not established.
- The surface is painted earth, with no ruts, stones or planks yet.
- Bank slopes and boulder clearing are trial choices with no soil evidence.

## Run it

With Unreal open on the project:

1. `python -m engine.terrain riverwood`
2. `python -m engine.unreal_terrain riverwood`
3. `python -m engine.water riverwood`, then `python -m engine.unreal_water riverwood`
4. `python -m engine.unreal_roads riverwood`, then the same command with `south`, `gate`, `crossroad` or `bridge` for a frame

Tests: `python -m unittest engine.test_roads`.

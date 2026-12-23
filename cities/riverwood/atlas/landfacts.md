# What the land does to Riverwood

Answers to the questions sheet S1 left open. All are calculated from the game's ground at 2.75 times its size.

[Results](../../../pipeline/cities/riverwood/atlas/data/facts.json) · [Settings](landfacts.yaml) · [Model](../../../engine/landfacts.py)

## The village loses the sun in winter

A mountain wall stands south and east of the village. From the Trader it fills the sky up to 27° due south and 47° due east. The low winter sun stays behind it.

| Place | Midwinter sun, 45° north | Days a year with no sun, 45° north | Same, 60° north |
| --- | ---: | ---: | ---: |
| Sawmill, on the island | 3.7 h | 0 | 101 |
| Stone bridge | 3.3 h | 0 | 101 |
| Alvor's forge | 0.3 h | 0 | 109 |
| Sleeping Giant Inn | 0.2 h | 0 | 113 |
| Riverwood Trader | 0 h | 25 | 117 |
| Sven's house | 0 h | 27 | 119 |
| Faendal's house | 0 h | 79 | 147 |
| Gerdur's house | 0 h | 83 | 139 |

A flat open plain would get 8.7 hours at 45° and 5.7 at 60°. In mid-March the village gets 5 to 8 hours either way.

**The pattern matters more than the numbers.** The river side is the sunny side and the back of the bench is the dark side. That holds at both latitudes. Skyrim's true latitude is not known. We tried Maine and central Sweden because our climate studies borrow from them. Trees and clouds are left out, so real sun would be less.

## The river can reach the forge and the mill

| Place | Lowest ground under it, above the pool |
| --- | ---: |
| Sawmill | 1.7 m |
| Alvor's house and forge | 1.9 m |
| Trader | 3.4 m |
| Sven's house | 3.6 m |
| Inn | 5.3 m |

- **At +1 m** no building is touched. **At +2 m** the mill and Alvor's are. **At +4 m** the Trader and Sven's are too.
- **Along the whole village pool**, from the middle fall to the lower fall, a 4 m rise covers 4.8 ha of new ground. About 3.0 ha of that is around the village. The level is treated as flat, so it is least certain close to the falls.
- **A short storm peak** could reach 0.9 m if all the water passes through the lake, 1.5 m if a tenth of the catchment joins below it, and 2.2 m if a quarter does. This uses the highest peak in 96 years at the [Swift River gauge in Maine](https://nwis.waterdata.usgs.gov/nwis/peak?site_no=01055000&agency_cd=USGS&format=rdb), 680 m³/s in December 2023. The share below the lake is not known.
- **Ice and log jams are still open.** They could go higher than any of these.

## The easy way in is from the southwest

We followed open ground from the village to a ring 250 m out.

| Ground no steeper than | Ways out |
| --- | --- |
| 15% | None |
| 30% | One, to the west-southwest along the river |
| 60% | Northeast by the river, and most of the south side |

So the land does not leave three equal openings. It leaves one easy one. This tests how steep the ground is. A path can cross steep ground at a slant, so "closed" means hard going, not a wall. The bridge is not counted.

## Falling rock

A [common first check](https://doi.org/10.1139/t93-054) says rare falling rocks stop where the line back up to the foot of the cliff drops below about 27.5°. We measured to any ground steeper than 45°, which is stricter. By that test the **whole bench** is within reach, so it cannot tell safe ground from unsafe. This stays open. We have read only a summary of that paper.

## What the southern road shows first

This follows the last 536 m of the rough-study road over bare ground. Trees and houses would hide more.

1. The **middle and upper falls** are close by at the start, beside and behind the traveller.
2. The **sawmill roof** can appear about 270 m before the end, then the **inn roof**, then the **south gate**.
3. The **lower fall and the bridge** come into line only in the last 120 m.

From the Guardian Stones bend, bare ground hides all three falls. From the south gate it hides the upper and middle falls. The upper and lower falls are 1.1 km apart, so no single normal view can hold all three.

## Run it

`python -m engine.landfacts riverwood` takes about a minute, after `python -m engine.atlas riverwood`. Add `winter_sun`, `flood`, `rockfall`, `closed_sides` or `views` to run one part. The gauge peaks sit in `pipeline/cities/riverwood/research/swift_peaks.rdb`, from the link above. `python -m unittest engine.test_landfacts` runs the synthetic checks.

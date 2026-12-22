# Riverwood's visible water

**The river, three falls and the upstream lake are in Unreal at the game's water levels, enlarged 2.75 times with the terrain.** Layer 2 stays `proposed`. The look needs the user's approval, and the supply evidence below is still missing.

[Falls](../../pipeline/cities/riverwood/water/L2_falls.png) · [Village reach](../../pipeline/cities/riverwood/water/L2_village.png) · [Map](../../pipeline/cities/riverwood/water/review.png) · [Measurements](../../pipeline/cities/riverwood/water/report.json) · [Settings](city.yaml) · [Water step](../../engine/water.py) · [Unreal step](../../engine/unreal_water.py)

## What was built

| Fall | Level above | Level below | Drop | Lip width |
| --- | ---: | ---: | ---: | ---: |
| Upper | 27.9 m | 9.2 m | 18.7 m | 77 m |
| Middle | 9.2 m | 0 m | 9.2 m | 65 m |
| Lower | 0 m | −33.8 m | 33.8 m | 74 m |

Heights are relative to the pool at the mill and bridge, at 2.75 times the game's size.

- **Pools** match the enlarged game level at all five places checked, including the mill arm and the bridge.
- **Falls** follow the finished ground. All 10 large waterfall markers around these three falls sit on built falling water.
- **Side stream:** the game places a thin waterfall and creek on the bank opposite the village, starting at about (617, 1276) and joining the river just above the bridge. It is now modelled.
- **Mill channel:** this is the natural river arm beside the wheel. The separate timber channel in the [hydrology study](hydrology.md) is not built, because the wheel drive is still undecided.
- **Backdrop water** covers the lake upstream and the reaches below.

The approved terrain was not changed.

## Not evidence

- **The river is far bigger than its catchment.** About 1.7 km² drains to the surveyed intake ([seasonal study](seasonal.md)), enough for only a small stream. The river is about 35 m wide here, which is about 13 m at the game's own size. The mismatch exists at both sizes, because the valley was enlarged by the same factor. Do not use this surface to judge mill power or supply.
- Flow direction, speed, ripples and foam are for the camera. Flow follows the wet channel, but its speed is set by eye.
- The ragged lips and the depth of the falling sheet are assumed.

## Known limits

- There is no spray or mist at the falls yet.
- A small fourth drop, at the north edge of the detailed terrain, is only a steep join in the backdrop water. Two game markers there are not matched.
- The motion was built from the flow map but has only been checked in still frames.
- The side stream's source and yield are unknown. It is worth checking as a water supply, but nothing here shows it is reliable or safe to drink.

## Still needed for the Layer 2 gate

Seasonal spring yield, flood levels, the mill drive, water quality and the crossing loads. See `hydrology.evidence` in `city.yaml`.

## Run it

1. `python -m engine.water riverwood` takes about 15 seconds. Run it after the terrain step.
2. With `L_Riverwood` open, `python -m engine.unreal_water riverwood` takes about 40 seconds. It replaces only the `L2_Water` folder.
3. `python -m engine.unreal_water riverwood falls` or `village` takes a lit frame.
4. `python -m unittest engine.test_water` runs the synthetic checks.

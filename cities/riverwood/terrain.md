# Riverwood's base terrain

**The valley is in Unreal and matches the survey.** The river, mill island, road and mountains sit where the game puts them, at 2.75 times the game's size. The user approved the lit frame on 22 December 2026. The village roads have since been [cut and filled](roads.md) for carts.

[Lit frame](../../pipeline/cities/riverwood/landscape/L1_look.png) · [Before and after map](../../pipeline/cities/riverwood/landscape/review.png) · [Measurements](../../pipeline/cities/riverwood/landscape/report.json) · [Settings](city.yaml) · [Terrain step](../../engine/terrain.py) · [Unreal step](../../engine/unreal_terrain.py)

## What was built

The level is `/Game/Riverwood/Maps/L_Riverwood`. `Main` was not changed.

| Part | Size | Detail |
| --- | --- | --- |
| Main landscape | 1,344 m square | One height every 0.67 m |
| Backdrop | 5.5 by 4.6 km of the surveyed game world | One height about every 4.3 m |
| Surfaces | Grass 49%, rock 24%, soil 20%, mud and road 7% | NordicVillage textures, toned down in our own material copy |
| Sky | Ultra Dynamic Sky, 14:30, light cloud | |

Water is a separate step. See [water](water.md).

Unreal's x is east and y is south. Height zero is the village water level.

## Erosion

The survey has one height every 4.2 m, which looks too smooth up close. The terrain step adds gullies, settled soil, ledges and crags. **This detail is for the camera. It is not measured ground.**

- No height changes by more than 3 m. About 59% of the area changes by more than 10 cm.
- Water, buildings and the pack trail keep the surveyed ground, with a 6 m margin and a 24 m blend. The cart roads are shaped on top.
- 18 of the 20 named landmarks stay within 0.24 m of the survey, and the pack trail within 0.18 m. That is the smooth curve between survey points, not erosion. The approach bend rises 1.1 m and the near bank road 2.7 m, where the new road is filled.

**Gaea was not used.** `Gaea.Swarm.exe` stops with "Build Swarm only works with Professional Edition and higher". The erosion runs in our own code, so it repeats exactly.

## Checks from the field study

- **The pack trail has moved.** Real cliff shapes blocked 605 m of the first route, so a [new route](fieldwork.md#the-trail-had-to-move) goes round them. About 460 m of it lies on the detailed ground, which was rebuilt to protect the new line.
- **The bridge-end drain** runs through the gap between two dirt-cliff boxes. The ground falls about 1 m along it, toward the river.
- **Bridge landings** are now raised for the [bridge approaches](roads.md). The [stone bridge](crossing.md) now stands between them.

## Known limits

- Rock texture stretches on the steepest cliffs. The game hides this with cliff models, which belong to a later layer.
- The backdrop has no added erosion, so it looks smoother than the main area.
- There are no trees yet. The survey holds the position of every game tree for later.

## Run it

1. `python -m engine.terrain riverwood` takes about 45 seconds.
2. Open the Riverwood project in Unreal, then run `python -m engine.unreal_terrain riverwood`. It takes about 100 seconds. It replaces only what is in the `L1_BaseTerrain` folder, so keep manual work out of that folder.
3. `python -m unittest engine.test_terrain` runs the synthetic checks.

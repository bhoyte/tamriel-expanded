# Building Riverwood in 3D

**Status, 27 December 2026: the gray box is built and waits for the user's look. No finished models, and nothing in Unreal or Blender, until the user has seen it and said go.** The user chose this order: a plain gray box of the whole settlement first, because modelling houses one at a time was premature. The 2D is finished: 16 [atlas sheets](atlas/README.md), 30 of 31 cross-checks agreeing. The last is S14, which Codex reads again because the gray box moved a few things off the paths. This page says in what order the 3D happens, what each step takes from the sheets, how it is checked and what the user sees.

**How choices get made:** lore is the brick, real engineering, science and culture are the mortar. The lead makes the calls and reports them. Where nobody can know, we choose what makes sense for the place and invite people to argue.

**Two rules for the whole stage**
1. **No design work in 3D.** If a model needs an answer the sheets don't have, the answer goes on the sheet first.
2. **Build what the seven shots can see, and no more.** Rooms get built only where a camera looks through a door or a lit window.

## Order of work

| Step | What happens | Where it comes from | Done when |
| --- | --- | --- | --- |
| 0. Gray box | The whole settlement in plain gray: ground, river, Helgen road, all 22 buildings, fences, placed things and trees. `python -m engine.graybox riverwood` makes it from the sheets as a page to fly over or walk through | S1 to S15 | Its own check finds nothing to trip over, and each camera matches its S15 drawing. **The user walks through it** |
| 1. Keep the old | Copy today's level to `L_Riverwood_RoughStudy`. Photograph the building parts we own, in Unreal, in S13's light | S7, S13 | The copy opens, and each of S7's 382 parts is marked use, repaint or skip |
| 2. Ground and water | The shaped ground, river, five rain channels, the rock ledge and the Helgen cart road, with the 21 ground surfaces | S1, S6, S14 | Heights match the sheet, rain runs clear of every floor, and carts can enter only by the bridge and the south gate |
| 3. Grey village | The gray box brought into Unreal at full size, with the seven cameras | Step 0 | Each camera matches the gray box |
| 4. One finished house | Sven's house, stone base to thatch, in its own yard with its woodpile, path and lit window | S12, S13, S14 | It reads as Riverwood at eye height. **The user sees it** |
| 5. Landmarks | Inn, Trader, Alvor's house and forge, sawmill with wheel and gap, Gerdur's, Faendal's | S12 | Each matches its plan, section and four sides |
| 6. The rest | Six new homes, then stores, stables, barn and privies | S9, S12 | Every door, path and water trip stays open |
| 7. Edges | Three gate frames, two cart bars, fences, pens, screens, rails, forge kerb | S5 | Each opening is as wide as S5 says |
| 8. Signs of life | The 30 placed things, stores at the right fill for the season, holiday traces, the small customs | S8 to S11, S14 | Every object has a reason on a sheet |
| 9. Light and seasons | 788 standing trees, smoke, wind, lamps, then autumn and winter | S13, S15 | **The user sees all seven finished shots** |

The gray box comes first because size, spacing and paths are cheap to change while everything is a plain shape. It checks for bases that end in the air, doors over a drop, blocked paths, touching roofs and trees through roofs. The first pass found ten faults, and all ten are fixed at their source. One finished house comes after it and answers the next question: do the parts we own look like Riverwood up close?

**If a step fails its check, the next one waits.** The user can stop or change direction at any of the three looks.

## What the sheets hand over

| Need | File |
| --- | --- |
| Building plans, sections, sides, rooms, steps, smoke outlets | `data/rooms.json` |
| Ground heights and channels | `data/finished_16bit.png`, `data/grading.json` |
| Ground surfaces, trees, gardens and placed things | `data/surface.png`, `data/ground.json` |
| Rock ledge, gap, wheel and water levels | `data/mill.json` |
| Helgen cart road: line, levels, passing places | `data/helgen.json` |
| Which walls get plaster | `data/firegap.json` |
| Cameras, light, wind and captions | `atlas/views.yaml`. Where it differs from `shots.yaml`, `views.yaml` wins |
| Materials and colours: new, weathered, wet and under snow | `atlas/draft/S13.yaml` |

The data files are in `pipeline/cities/riverwood/atlas/`, on this computer only, because they hold shapes measured from the game. A script reads them, so positions are never typed by hand.

## Choices already made

| Question | Choice | Why |
| --- | --- | --- |
| Old and new homes | Five old buildings keep thatch at 42 to 45°. Alvor's has shingles. The six new homes have shingles at about 49° | You can see which came later |
| Storeys | Most homes have one floor and a loft. The Inn and Trader are the tall ones | S12 measured the game's own buildings |
| Alvor's forge | Shingles, a clay hood, a stone kerb, a water cask and a sand box | In the game his hearth burns under thatch |
| Fire walls | Lime plaster on one wall each of the stables, the granary, NH-2 and NH-4 | A burning Inn or Trader would light them |
| The mill | The wheel stands in the river beside a rock ledge and turns on every ice-free day | The ledge holds the water back half a metre, and all its force goes through one gap |
| Winter | 25 cm of snow, trodden paths, ice along the banks, open water down the middle | S8 and S13 |
| Wind | Smoke leans up the valley on autumn afternoons and down the gorge in winter | S13 and `views.yaml` |
| The cliff | The kept wood stands unfelled behind the village, with one old mossy block at its foot | Rocks reach the bench, so nobody cuts there |
| Gates | Plain dark timber frames, 7 m wide, with a small shingle cap | They mark the edge and stop nobody |
| South road | The cart road from Helgen, 3.6 m wide, never over 12%. The game's steep line stays as a footpath | Helgen has to be reachable by cart |
| Soldiers | One cold campfire ring outside the south gate | Episode 1 shows an ordinary day |
| Signs of life | Smoke, lit windows, tools, washing, worn paths. No people | The show has no characters |
| An extra shot | Harvest's End: benches outside the Inn, a sheaf over the door, mugs on the wall | Gemini's idea for a closing card. It reuses shot 4, so it costs little. Built only if step 9 goes well |

## Parts

We already own most of what this needs. Nothing has to be bought or downloaded to start.

- **NordicVillage:** walls, doors, windows, thatch and tile roofs, store pillars, fences, barrels, carts
- **Lumber_Mill:** beams, roof and mill parts
- **Legendary_Forge:** forge, anvil, bellows, charcoal
- **Frostscape and Runic_Forest:** trees, rocks, plants
- **UltraDynamicSky:** weather, snow and light

Three rules carry over from Whiterun: use whole bays, never stretch a part in one direction, and never paint a part flat.

**To make ourselves**, as far as names and sizes show. Step 1 may shorten the list:
1. Roof ends for the older homes, the sawmill, stores and sheds
2. Split-pine shingles
3. Stepped fieldstone bases
4. Gate frames
5. Woven fences
6. The half-sunk, turf-roofed cellar
7. The horse trough
8. Plank crossings
9. The rock ledge across both arms, with white water below it
10. The timber gap beside the wheel, with its lifting board

These are modelled outside Unreal by script from the same data, then brought in. The trial models from 27 December stay parked: they gave every house two full floors, and S12 found that most have one.

## Checks at every step

- **Position:** read each piece back and compare it with the sheet. More than 0.25 m off fails.
- **Ground:** no floating floors, no buried doors.
- **Ways:** nothing stands in S3's kept-clear routes.
- **Eyes:** a lit frame from the real camera beside its S15 drawing, looked at before the step is called done.
- **Second opinion:** Gemini or Codex reviews every frame for look. Whoever built a thing doesn't sign it off.
- **Data:** `python -m engine.fit riverwood` still agrees, and the engine tests pass.

## What could go wrong, and what we do

- **The parts look too clean or too log-cabin.** Step 1 tests that on one house. If they fail, we repaint first, then make our own walls from S13's materials.
- **The village feels empty.** Homes stand 35 to 52 m apart in places. S14's paths, racks and gardens are there to fill it, and step 3 shows whether they do.
- **Grass between houses looks empty.** Put ladders, casks, wood racks and signs near the camera in Shot 4 and the closing card.
- **Pale plaster pulls the eye.** Keep it dirty near the stone base on the four plastered walls.
- **The falling water is new work.** White water at the ledge must look right close up, because the mill shot depends on it.
- **It runs slowly.** Trees, thatch and shingles are the heavy parts. Distant ones get simpler versions, and we measure at step 3 and step 8.
- **Disk space.** The project takes 13 GB and C had about 190 GB free on 27 December. We check again before step 4.

## Not in this plan

Narration, music, the edit and anything that costs money. Paid generation still needs the user's yes each time.

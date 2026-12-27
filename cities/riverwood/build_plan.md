# Building Riverwood in Unreal

**Status, 27 December 2026: parked by the user. Nothing here gets built.** Every layer is finished in 2D first, following [layers.md](layers.md), and no 3D work starts in any program before that. This plan gets rewritten afterwards. The [atlas sheets](atlas/README.md) say what goes where. This page says in what order it gets built, how each step is checked and what the user sees.

**The rule for every choice:** lore is the brick, real engineering, science and culture are the mortar. The lead makes the small calls with that rule and reports them (user, 27 December 2026).

**The limit:** build what the seven [shots](shots.yaml) can see, and no more.

## Order of work

| Step | What gets built | Done when |
| --- | --- | --- |
| 0. Keep the old | A copy of today's level, `L_Riverwood_RoughStudy`, before anything changes | The copy opens |
| 1. Ground | The southern cart road and its digging come out, so the game's ground and pack trail return. The street and east branch lose their digging too. Then S6 goes in: 12 house floors, the stable and pack yard pads, the horse ramp, the water path and five rain channels | Heights match `finished_16bit.png`, rain still runs clear of the floors, and S5's cart test still finds one way in |
| 2. Grey village | All 41 building, yard and store shapes at true size in plain grey, with S5's 14 lines and the seven cameras | Every shape sits where S4 and S5 put it. **The user sees all seven shots** |
| 3. One finished house | Sven's house, from stone base to thatch, in its yard | It reads as Riverwood at eye height. **The user sees it** |
| 4. The landmarks | Inn, Trader, Alvor's forge, sawmill, Gerdur's and Faendal's | Each matches its S4 card |
| 5. The rest of the village | Six new homes, then stores, stables, wood racks and privies | Doors, paths and water trips stay open |
| 6. Edges | Three gate frames, the cart bar, fences, pens, screens, rails and the forge's stone kerb | Each opening is as wide as S5 says |
| 7. Life and light | Trees, smoke, lanterns, tools and firewood, then autumn and winter light | **The user sees all seven finished shots** |

Step 2 comes before any detail because it is the cheapest place to find out that a view is dull or a street feels empty.

Sven's house comes first because the six new homes share its shape: a main body about 6 m wide with a gallery along one side, 12.6 × 9.3 m in all. Once it works, most of seven homes is solved. Only the roof ends and finishes differ.

## Choices already made

| Question | Choice | Why |
| --- | --- | --- |
| The gates | Dark timber frames, 7 m wide, with a small sagging shingle roof and crossed gable ends | The village's own roof shape keeps them recognisable. The wood stays at about 4.5 m³ each |
| The southern road | A pack trail on the game's ground | S3 settled it. The rough study needed up to 3.3 m of cut or fill for a cart road |
| The bridge | Keep the three-arched stone bridge. Keep its approach only if the cart test still passes | It is the game's own bridge, enlarged. The approach came from the rough study |
| The narrow water path (T5) | An even 4.8 m path cut 18 m through the hump, up to 1.3 m deep, with the low rail | About 92 passes a day (46 round trips) squeeze through 3.3 m, by our estimate |
| Old homes and new homes | Five old ones keep thatch at 42 to 45°. Alvor's gets shingles at 42°. New ones get shingles at about 49°, the angle of the roof ends we own | You can see which came later |
| Alvor's forge | Shingles, plaster over the hearth, a stone kerb, a water cask and a sand bucket | His hearth burns under thatch in the game. This is a talking point |
| The mill wheel | Built, but still | We haven't shown that the river can drive it |
| Soldiers | None, and no camp | Episode 1 shows an ordinary day |
| Signs of life | Smoke, lit windows, tools, washing, worn paths. No people | The show has no characters |
| The unplaced gardens and the cow's pasture | Left out of shot | Both are still open on the sheets |
| Hills without walls | Dense dark pines on the steep banks | They dress the slopes. The banks narrow the ways in, but walkers can get round the gates |

## To carry in from S4 to S7

- The horse ramp is 3 m wide and 21.5 m long at 16.7%, and runs along the bank. It closes when the river ices over.
- Logs roll into the river at [627.5, -1513.5], where 13 m is free of rock. No channel crosses their way.
- The back garden is 532 m².
- The granary stands on piers and has no cellar. The cool cellar is a separate, half-sunk building.
- The Trader has two street doors, one above the other, and no rear door.
- The game's bare ground dips up to 3 m under its road pieces. Lay the street surface before judging any dip.
- Five stone-lined channels, 481 m in all, carry the hillside's rain past the houses. They need plank crossings on KC-1, KC-2 (twice), KC-4, KC-5 and KC-6, and a sled-wide one on the way to the east gate.
- The east gate stands 2 m southeast of where S5 first drew it, clear of the main channel.
- Rain from Alvor's forge reaches the river 14 m upstream of the horse ramp. Keep ash and slag inside the stone kerb.
- The sawmill is the view to protect. At least a third of it shows from 26 of 41 steps along the street. The river hardly shows at all.

## Parts

We already own most of what this needs. Nothing has to be bought or downloaded to start.

- **Sizes:** 382 parts measured from their files on 27 December 2026. Wall panels are 2 m long and 2.2 or 2.7 m high, the door is 0.9 × 1.87 m, and gables span 6 m at 36° or 49°
- **NordicVillage:** log and plank walls, doors, windows, thatch and tile roofs, raised store pillars, fences, barrels, carts
- **Lumber_Mill:** beams, roof and mill parts. Their fit with S4's sawmill hasn't been checked
- **Legendary_Forge:** forge, anvil, bellows, charcoal
- **Frostscape and Runic_Forest:** trees, rocks, plants
- **UltraDynamicSky:** weather, snow and light

Three rules carry over from Whiterun: use whole bays, never stretch a part in one direction, and never paint a part flat. If the packs can't make a shape, our own code builds it, as it did for the bridge.

### To make ourselves

S7 lists eight things the packs don't have, as far as their names and sizes show:

1. Sagging roof ends for the older homes and the sawmill, at 42 to 45°. The stores and sheds need their own too, because no owned roof end fits them
2. Split-pine shingles
3. Stepped fieldstone bases, 0.2 to 1.66 m high
4. The three gate frames
5. Woven fences, 1.2 m high
6. The half-sunk cellar
7. The horse trough
8. Plank crossings

Look at the owned parts in Unreal before making any of these.

## Checks at every step

- **Position:** read each piece back from Unreal and compare it with the sheet. More than 0.25 m off fails.
- **Ground:** no floating floors, no buried doors.
- **Ways:** no wall or prop inside S3's kept-clear routes.
- **Eyes:** a lit frame from the real camera, looked at before the step is called done.
- **Second opinion:** Gemini reviews the frames for look. Codex checks claims and counts.
- `python -m engine.atlas riverwood --check` and the engine tests still pass.

## Risks

- **Disk space:** solved for now. A clean-up on 27 December 2026 took the free space from 39 GB to more than 180 GB. The project takes 13 GB.
- **The packs may look too clean or too log-cabin.** We have measured the parts but not looked at them. Step 3 tests that on one house before twelve depend on it.
- **The wide spacing may feel empty.** Neighbours stand 35 to 52 m apart in places. Step 2 tests it from the cameras.
- **The Inn and the Trader may not share a picture.** From the crossroads they are about 90° apart, and shot 4 asks for both. Step 2 looks for a spot that shows them together, or splits the shot.
- **The main rain channel overflows in the bigger test storm.** The storms are trials, not Riverwood's weather.
- **Still open from the sheets:** rockfall, flood height, wind, ice dates and a safe fire distance between homes. None blocks the build. Don't state any of them as fact on screen.

## Not in this plan

Narration, music, the edit and anything that costs money. Paid generation still needs the user's yes each time.

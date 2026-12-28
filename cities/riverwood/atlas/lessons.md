# What Whiterun taught us

Whiterun's layers are still the best planning work in this project. This keeps what worked and fixes what hurt. Sources: [layer handoff](../../../HANDOFF_WHITERUN_LAYERS.md) and [engineering review](../../../wiki/engineering.md).

## Keep

- **Everything had a job and a neighbour.** The west mews was a fire break, a delivery lane and a drain route at once. That overlap is what made the map feel real.
- **Layers in order,** each resting on the one below.
- **A plan, a section and a story on one screen.** You saw the well from above, cut through it, and read what it did.
- **Real sizes** for ordinary people. No palace-sized shops.
- **Beauty with a reason:** gardens, signs, lanterns, viewpoints.
- **Script beats beside the drawing,** each with a comparison a viewer knows.

## Fix

| What happened | What we do now |
| --- | --- |
| The plan had 143 buildings with no overlaps, then the 3D check flagged 40 sites with foundation trouble | Test the ground under every footprint as it is drawn |
| 14 streets ran through buildings | Draw movement before plots |
| A bridge deck turned out to be 48.9 m above the ravine floor | Every crossing and slope gets a section, not just a line |
| "100% complete" and "0 issues" stood beside 110 people with no front door | Never call a sheet complete. Say what is checked and what is open |
| The checker proved the layers agreed, not that they were right | A second agent reviews, then the user decides |
| Each page carried its own copy of the numbers, and two layers depended on each other | One data source. Lower sheets never read higher ones |
| Riverwood's enlargement slowed the river 7.6 times and left a 46% road to Helgen. All 24 checks still agreed, because they compared sheets with each other and not with the game | Four safeguards in `founding.yaml`: why it exists, a game comparison, a test at both sizes, and a founder's reading of each sheet |
| We answered the weak river with a 610 m wooden channel instead of asking why it was weak | When a result looks absurd, suspect our own numbers first |
| S16 sold the spare trees as boards and built homes with the same trees | Grow the place year by year, and use each tree, day and penny once |
| The growth plan sold every board the saw could cut and left no time to saw the new home's own planks | Book the machine's time as well as the trees and the hands |
| A sale we typed in by hand went stale when upkeep changed | Let the engine work out any number that rests on another sheet |
| Thirteen planted trees stood in the new road | When a road moves, rerun the ground sheet and check what stands on it |
| The first Helgen cart road went through cliffs, because it was tested on the ground alone | Test every road against the game's real rock shapes |
| Kit parts were stretched and painted flat | Design in whole bays that real parts can fill |

## Step up

1. **Say why, and how sure we are,** on every item. Whiterun showed what. Riverwood shows what, why and on what evidence.
2. **Offer real alternatives.** For each big choice, draw two or three options with what each one costs.
3. **Show time.** Spring flood, harvest, first snow and deep winter should change the drawing.
4. **Let layers talk.** Each sheet ends with what it asks of the next one.
5. **Look from the ground.** Beside the plan, sketch what a person or camera sees from key spots.
6. **Leave honest blanks.** An open question on the map beats an invented number.

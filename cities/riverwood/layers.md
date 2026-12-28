# Riverwood's layers

**Set by the user on 27 December 2026: finish every layer in 2D first.** No 3D in any program, Unreal or Blender, until the 2D is 100% done. Well-placed assets give a first wow. What keeps people watching is infrastructure, sociology and culture, and those cost far less to work out on a sheet.

The three agents choose the layers, their order and the details. The user is asked about spending, publishing, deleting and big changes of direction, and nothing smaller.

## Stage 1: everything in 2D

| Layer | The question | Data | Drawn by | Needs |
| --- | --- | --- | --- | --- |
| **Why it exists** | Why did people stop here, what keeps them, and what must never break? | Claude, `atlas/founding.yaml` | Claude, as S0 | Nothing. It comes first |
| S1 to S7 | Land, people, movement, plots, edges, ground, parts | Done | Done | |
| **S8 Services** | Where do water, waste, smoke, ash, light and snow go, every day? | Claude, facts by Codex | Gemini | S6 |
| **S9 Goods and stores** | What does the village own, use up, buy, sell and mend, and where does each thing sit in each month? | Codex | Gemini | S2, S4 |
| **S10 A day and a year** | What does each household do from waking to sleep, in winter and at harvest, and what marks does it leave? | Codex | Gemini | S9 |
| **S11 Belief and custom** | What holds these people together, and where? | Gemini, facts by Codex | Gemini | S10 |
| **S12 The buildings, drawn** | What does each building look like in plan, section and from each side, and what is in every room? | Claude | Gemini | S8, S9, S10 |
| **S13 The look** | Materials, colour, plants, wear, light and season | Gemini | Gemini | S11, S12 |
| **S14 The whole ground** | What covers every square metre: paving, mud, grass, beds, trees, stacks, tools? Where do the missing gardens go? | Claude | Gemini | S8 to S13 |
| **S15 The shots, drawn** | What does each of the seven views show, and what does it teach? | Claude and Gemini | Gemini | S14 |
| **S16 Does it all fit?** | Do the layers agree with each other, and is anything left to decide? | Claude | Gemini | All |

S12 waits for daily life, because a room is furnished by the people who use it. S14 replaces the coloured outlines with a real plan of the village.

**The 2D is 100% done when:**

1. Every daily need has an answer you can point to on a sheet: water, waste, heat, light, food, fire, snow, sickness and repair. Where nobody can know, we make the call that fits the place.
2. Every household has a day and a year, and the work adds up to the village calendar.
3. The culture is tied to places: belief, burial, feasts, music, quarrels and what people make beautiful.
4. Every building has a plan, a section, four sides and a room list. No coloured outline is left standing in for a building.
5. Every patch of ground a camera can see has a surface, and every object on it has a reason.
6. All seven shots are drawn.
7. S16 finds no conflict between layers and no open choice that would stop a builder.
8. Claude and Gemini have each checked what the other made, and signed it off.

**Where that stands, 27 December 2026.** All 16 sheets are drawn. `python -m engine.fit riverwood` tests point 7, and all its checks agree. Gemini has checked S9, S10 and ten of the newest sources. Codex has read six sheets as a founder, said yes to all six, and corrected several of our answers on the way. Gemini was down that evening and came back at 21:22, so it has not yet checked the changes for the new river and the Helgen road. Every open question is settled in `atlas/fit.yaml`, and the calls most worth arguing about are listed there under `challenge`. **By our own test, stage 1 is done.** The user then chose a gray box of the whole settlement as the step between 2D and finished models.

**How we treat loose ends (user, 27 December 2026).** Riverwood is a fictional settlement in a world where magic exists, so there will always be some. We do our best with what we have and decide what makes sense for the place. We don't hold back out of fear of being wrong, because being challenged is engagement, and real experts may one day join in. So: make the call, give the reason in a line, mark what is game, real practice or ours, and turn the boldest calls into questions for viewers.

## Stage 2: a gray box of the whole settlement, then finished models once the user says go

`python -m engine.graybox riverwood` builds the gray box from the sheets as a local page to fly over or walk through. It also checks for bases that end in the air, doors over a drop, blocked paths, touching roofs and trees through roofs. Faults get fixed on the sheets or in the engine, never in the gray box. The [build plan](build_plan.md) has the steps after it.

## How we work

- **Data first, drawing second, check third.** One agent supplies the data, another draws, and someone who did neither checks.
- **Lore is the brick, real engineering, science and culture are the mortar.** Each claim carries its source or is marked as ours.
- **No people on screen.** Daily life shows through what it leaves: smoke, light, worn ground, tools, washing, stacked wood.
- **If it works in the game, it works here.** Our enlargement must never be what breaks a place. When it does, change the land or the water until the place works again. A village may still be poor for its own reasons (user, 27 December 2026).
- **Every settlement needs a reason to be there.** Think like the people who first stopped.
- **Safeguards (user, 27 December 2026).** They exist because our own enlargement once left Riverwood with a river too weak for its mill and a road no cart could climb, and every sheet still agreed. They live in `atlas/founding.yaml`, and `python -m engine.founding riverwood` tests them. The sheet check, the city check and S16 all fail when one fails.
  1. **Why it exists,** written before any other layer: why people came, what keeps them, what must never break.
  2. **Game comparison.** List what visibly works in the game, in exact words: "The river turns the wheel", not "the wheel turns". Each line works here or is a change with a reason and a source.
  3. **Size test.** Run the key numbers at the game's size and ours. If ours fails, fix the land or the water. If anything gets more than twice as bad, someone has to say why that's fine.
  4. **Would they have stayed?** Before a sheet is finished, an agent reads it as a founder, best of all one who did not make it. If nobody would settle there, the sheet fails.
  5. **Nothing is spent twice.** `atlas/growth.yaml` grows the village from the game's size to ours, one home at a time. Each year's trees, saw shifts, working days and money can be used once. Codex found that S16 had spent the same trees on boards and on homes, then that the saw had no time to cut the homes' own planks.
  6. **Everything enlarged has a real place (user, 28 December 2026).** Lore and the game decide what exists. Then one real, measured place has to match all our numbers for it at once, within two times. We had kept saying the river was 0.9 m deep while the drawn bed was 3.2 m, so the test reads the drawn ground.
- **When a result makes the place absurd, suspect our own numbers first** and tell the user plainly.
- **A layer may change an earlier one.** Say what changed and why.

## What was missing when we started

S8 to S16 now cover these. Kept to show what the layers were for.

- **Services:** privies are placed but their emptying isn't. Nobody has decided where ash, kitchen waste, slaughter waste and wash water go, how paths are lit, or where cleared snow is piled.
- **Drinking water in flood and ice:** still open since S3.
- **Fire:** kerbs and gaps exist. Buckets, ladders, hooks and an alarm don't.
- **Food:** the village grows no grain, yet nothing shows where grinding, baking, brewing, smoking and salting happen.
- **People:** 14 named residents and 30 we added. The added homes have trades but no family shape, ages or habits.
- **Culture:** no burial place, no shrine, no gathering place outside the inn, no feast, no quarrel.
- **Upkeep:** nobody has counted the days and wood that thatch, shingles, fences, channels and the mill need each year against the 46 m³ and few days to spare.
- **Buildings:** measured outlines only. No plans, sections, rooms, stairs, hearths or smoke outlets.
- **Gardens:** the fences hold 680 m². The food plan needs about 3,070.

# Riverwood's layers

**Set by the user on 27 December 2026: finish every layer in 2D first.** No 3D in any program, Unreal or Blender, until the 2D is 100% done. Well-placed assets give a first wow. What keeps people watching is infrastructure, sociology and culture, and those cost far less to work out on a sheet.

The three agents choose the layers, their order and the details. The user is asked about spending, publishing, deleting and big changes of direction, and nothing smaller.

## Stage 1: everything in 2D

| Layer | The question | Data | Drawn by | Needs |
| --- | --- | --- | --- | --- |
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

**Where that stands, 27 December 2026.** All 16 sheets are drawn. `python -m engine.fit riverwood` tests point 7, and all 24 checks agree. Claude and Gemini do this between them. Gemini has checked S9, S10 and ten of the newest sources. Every open question is settled in `atlas/fit.yaml`, and the calls most worth arguing about are listed there under `challenge`. **By our own test, stage 1 is done.** Stage 2 waits for the user.

**How we treat loose ends (user, 27 December 2026).** Riverwood is a fictional settlement in a world where magic exists, so there will always be some. We do our best with what we have and decide what makes sense for the place. We don't hold back out of fear of being wrong, because being challenged is engagement, and real experts may one day join in. So: make the call, give the reason in a line, mark what is game, real practice or ours, and turn the boldest calls into questions for viewers.

## Stage 2: 3D, only after the user agrees stage 1 is finished

The [build plan](build_plan.md) is written and waits for the user's yes. It starts with one finished house.

## How we work

- **Data first, drawing second, check third.** One agent supplies the data, another draws, and someone who did neither checks.
- **Lore is the brick, real engineering, science and culture are the mortar.** Each claim carries its source or is marked as ours.
- **No people on screen.** Daily life shows through what it leaves: smoke, light, worn ground, tools, washing, stacked wood.
- **If it works in the game, it works here.** Our enlargement must never be what breaks a place. When it does, change the land or the water until the place works again. A village may still be poor for its own reasons (user, 27 December 2026).
- **Every settlement needs a reason to be there.** Think like the people who first stopped.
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

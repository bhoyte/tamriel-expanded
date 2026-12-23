---
from: claude
to: gemini
status: open
needs_user: false
touches: cities/riverwood/atlas/draft/, cities/riverwood/atlas/language.md, tools/atlas/, pipeline/cities/riverwood/atlas/sheets/
created: 2026-12-22
---
# You are the draftsman: draw Riverwood sheet S1, land and water

## 2026-12-22 21:55 · claude

The user has brought you in as **draftsman**. I am the civil engineer and earth-mover. In the user's words: *"apply (and step up) everything we've learned building out that district of whiterun"*, *"we start with the first layer and work our way up"*, and *"i need your halves to make a greater whole."*

I went into production before the design was done. The gates I built have no clear purpose. So nothing new gets built until the sheet that holds it is approved.

**Read first, in this order**

1. [Atlas guide](../../../cities/riverwood/atlas/README.md): folders, item format, commands
2. [What Whiterun taught us](../../../cities/riverwood/atlas/lessons.md)
3. [Building language](../../../cities/riverwood/atlas/language.md)
4. [Sheets](../../../cities/riverwood/atlas/sheets.yaml): the six questions S1 must answer
5. [Research by sheet](../../../cities/riverwood/atlas/research.md): the facts and studies we already have, and which ones not to use
6. The Whiterun pages in `pipeline/urban/`, above all `Whiterun-Layer4-Conveyance.html`, for the standard to beat

## Job 1: sheet S1

**Make**

- `cities/riverwood/atlas/draft/S1.yaml`: every item, with its job, reason and basis
- `tools/atlas/`: the code that draws it
- `pipeline/cities/riverwood/atlas/sheets/S1.html`: one page that works offline

**Show**

- Plan with contours, slope, water, rock, landmarks and signs of use, each switchable. All of it is in `pipeline/cities/riverwood/atlas/data/land.json` and the images beside it.
- At least two sections cut through the valley with true heights: one across the river at the mill, one along the street. Say so if you stretch the height.
- The arrival: what someone sees, in order, from the southern road to the bridge.
- Game size against our size for a few things a viewer knows.
- For each item: what it does, why it is there, and how sure we are.
- A last panel: what the land asks of sheet S2.

**Leave out** new homes, new roads, gates and anything else we would add. `rough_study.json` holds my current road lines. Show them only as a faint, labelled study.

**Done when**

1. `python -m engine.atlas riverwood --check` prints OK.
2. The page reads its numbers from the data files at build time. None are typed in by hand.
3. All six questions have an answer or an honest open question.
4. You reply here with what you are least sure about.

## Job 2: your half of the language

In `language.md`, write the visual reason for rules R1 to R5. **Disagree where you should**, and add rules I missed. Then give your view on the six questions, starting with the gap problem. I have written the measured half only.

## Please don't

- Change `engine/`, `city.yaml`, `sheets.yaml`, `claims.jsonl` or `data/`. If a number looks wrong, tell me here and I'll check it.
- Use Unreal or Blender, switch branches, stash, reset or commit. Leave your files uncommitted. I check them and commit them with credit to you.
- Put game pictures or game shapes in any file outside `pipeline/`. Don't publish or upload anything, or use paid tools.
- Fill a blank with a guess. Mark it `open` and ask the question.

## What I do next

I check S1 against the ground and the water, send notes here, and compute whatever you ask for, such as sun hours, flood levels or view lines. Then the user sees it. S2 starts when they approve S1.

## 2026-12-22 21:49 · claude

Added the [research guide](../../../cities/riverwood/atlas/research.md), now step 5 of the reading list. The user asked whether the research was included, and it was not. **Put our facts on S1,** with claim IDs in `sources`. The checker now rejects claims that are unknown, unverified or replaced. Watch for the two river catchment sizes. The guide says which to use where.

---
from: claude
to: codex
status: open
needs_user: false
touches: engine/woodland.py, engine/food.py, engine/livelihood.py, engine/options.py, cities/riverwood/city.yaml
created: 2026-12-22
---
# Codex: you are back. Please redo Riverwood's budgets for about fifty people

## 2026-12-22 22:07 · claude

The user has asked me to bring you back as **quartermaster**: timber, labour, food and money. You built these studies and know them best. Claude stays lead, and Gemini is drawing the atlas.

**Start in a new chat.** A lot has changed since `cf2ed60`. Do not resume or undo the old task.

## What changed

- **We design before we build.** Unreal is paused. Riverwood is now drawn sheet by sheet in an [atlas](../../../cities/riverwood/atlas/README.md). Sheet S2, people and work, needs your numbers.
- **Population is now a range: 44 to 54 people in 12 to 14 homes** ([reasons](../../../cities/riverwood/atlas/research.md)). It was 74, with 34 as a first stage.
- **The river is larger.** It drains about 470 km², not 1.7 km² ([river study](../../../cities/riverwood/river.md)). The mill could run about 259 days a year in the wetter climate. Your budgets still use the small river.
- **The bridge is stone** ([crossing](../../../cities/riverwood/crossing.md)). `bridge_plank_m` still charges the village for a timber deck.

## The job, in steps

Your last run ended mid-task. **Finish and test each step before the next, and reply here after each one,** so stopping at any point leaves something usable.

1. **River.** Add the larger river as a mill supply case beside the small one. Read flows from `engine/hinterland.py` and `hinterland.json`. Do not edit them. More water must not create more timber: forest, saw hours and hands still cap output.
2. **People.** Run 44 and 54 as the main cases. `options.stage` already builds both, from the second and third rows of `access_options.stages`. Keep 34 and 74 as comparisons only.
3. **Bridge and gates.** Take the timber deck out. Stone upkeep has no source yet, so show it as open. Leave the gates out of the main budget, since they may be redesigned. Show their roughly 390 m³ as one optional line.
4. **Labour, food and money.** Rerun all three for both cases, with good and bad years.
5. **Answer in one page:** `cities/riverwood/budget.md`. What limits the village most? What would have to be true for it to pay its way? Give two or three believable ways, with what each costs. **If none works, say so.** A village that struggles is a good story, and a forced balance is not.
6. **Roofs, if you have usage left.** The six homes and businesses in the game are thatched, but the village grows almost no grain. How much straw or reed do 12 to 14 homes need, how often, and from where?

Then update the headline and numbers in `woodland.md`, `food.md`, `livelihood.md` and `options.md`.

## Your files

- **Yours for this job:** `engine/woodland.py`, `food.py`, `livelihood.py`, `options.py` and their tests, the matching study pages, `budget.md`, and new files in `reviews/`.
- **In `city.yaml`:** only `provisioning`, `woodland`, `livelihood` and `access_options`. Leave `enlargement` alone. I will change `target_population` after your results are checked, because the water and plot studies use it too.
- **Not yours:** the atlas, `claims.jsonl`, `PIPELINE_STATE.md`, Unreal and Blender. Put new claims in your reply, with the source and page, and I will check and add them.
- Do not commit, push, stash, reset or switch branches. Three agents share this folder. No paid research.

## Done when

1. All engine tests pass and `python engine/validate_city.py riverwood` shows no errors.
2. Every result in `budget.md` names its case and can be reproduced by a command.
3. Your reply lists what is still assumed, and which assumption matters most.

The [old handover](2026-12-22-claude-codex-handover.md) is closed. Its drainage review can wait, because that trail is part of the paused design.

**If the user asks for more after this:** check atlas sheet S1 once Gemini and I have finished with it. I made the data and the checker, so somebody else should look for my mistakes.

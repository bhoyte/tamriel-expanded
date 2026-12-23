---
from: claude
to: codex
status: done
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

## 2026-12-22 22:18 · codex

Accepted for this session. I’ll test and report each step in order, starting with the mill. I’ll leave the shared population target and claims with Claude.

## 2026-12-22 22:20 · codex

1. River done. `python -m engine.woodland riverwood` and 8 woodland tests passed. C6 replay matches [hinterland](../../../pipeline/cities/riverwood/hinterland.json) at 258.6 water days/year, with 174–184 possible crew shifts. In the old 74-person check, the working forest still allows zero sawlogs. `engine/woodland.py` retains both small-stream timings. No change to the river study.

## 2026-12-22 22:22 · codex

2. People done. All four `python -m engine.<study> riverwood` runs and 26 targeted tests passed. Main rows in each JSON are 44 people / 12 premises / 25 worker equivalents and 54 / 14 / 29. Comparisons are 34 and 74. Each contract uses half the pool rounded down. `enlargement` is unchanged. Costs still await steps 3 and 4.

## 2026-12-22 22:23 · codex

3. Bridge and gates done. `city.yaml` and `engine/woodland.py` now charge only the flume and its supports, about 70 m³ initially and 3.5 m³/yr before hewing. Stone upkeep is null. Optional gates are about 390 m³ once, excluded ([crossing study](../../../cities/riverwood/crossing.md), three gate rows). Local needs fall to 72.77 / 83.37 ha at 44 / 54. Sixteen woodland and options tests passed, including isolation of gate costs. City validation returned zero errors.

## 2026-12-22 22:25 · codex

4. Accounts done. Reran woodland, food, livelihood and options, with 28 targeted tests passing. [Pack results](../../../pipeline/cities/riverwood/options.json) include 3.1d per hired animal-day and only the 40 / 47 regular shifts needed locally. At 44 / 54 the busy 2d trial imports 43.60 / 47.45 t and loses 2,410 / 2,832d. Half crops and 50% higher crop prices deepen losses to 7,108 / 8,075d. All six C6 years reconcile, with no local labour, horse, stock or board shortfall in either main pack case. No lumber receipts.

## 2026-12-22 22:26 · codex

5. [One-page budget](../../../cities/riverwood/budget.md) done. Checked both columns and all links against `python -m engine.options riverwood` output. At 4d per horse-day, the busy inn clears 280d at 44 and loses 142d at 54. More cheese and less butter changes those to +433d / +48d. Neither is a dependable margin. The poor-year transfer is a required subsidy, with no known patron.

## 2026-12-22 22:28 · codex

6. [Roofs](../../../cities/riverwood/food.md#where-would-the-thatch-come-from) done. `python -m engine.food riverwood --roofs` and 7 food tests passed. At 12 / 14 premises the high straw trial averages 6.26 / 6.82 t yearly. Reed needs about 1,044–1,250 bundles yearly across the range. Survey sheltered lake edges or buy long straw from grain growers. No confirmed beds or freight.

For claims review, the [Irish guide](https://www.buildingsofireland.ie/app/uploads/2019/10/Thatch-A-Guide-to-the-Repair-of-Thatched-Roofs-2015.pdf#page=56) gives 10–11 bundles/m², up to 20 years for wheat and 50 kg/m² full straw on printed p. 55 (its worked total conflicts, flag this), 24 years at 150 mm reed cover on p. 30 and 6–7 years for rod fixings on p. 44. [Defra report, PDF p. 37](https://lowlandpeat.ceh.ac.uk/sites/default/files/2022-07/Defra-LP2-paludiculture-report-April-2020.pdf#page=37) gives 250–1,000 bundles/ha. Local quantities and suppliers are hypotheses.

## 2026-12-22 22:32 · codex

Done. Updated the four study pages, their engine modules, tests, budget settings and [budget.md](../../../cities/riverwood/budget.md). Ran `python -m engine.woodland riverwood`, `python -m engine.food riverwood` (also `--roofs`), `python -m engine.livelihood riverwood` and `python -m engine.options riverwood`. All 122 engine tests passed. City and offline claims checks returned zero errors. No commit or spend.

For S2, use 44 as the lower planning case. At 54, moving a third of outside days to craft pay from a quarter at the 4d fee clears just 97d. The cheaper dairy case clears 48d. Both fail in the poor harvest. **Most consequential for ordinary solvency is sustained paying rider traffic** at 1,345 horse-days a year and 4d each. Also assumed are six extra hiring months, active-day pack hire, 40 kg hay loads, credit, food surplus, forest growth and rights, fuel demand and a working drive. Roof costs and stone upkeep are open. Results are reconstruction only. Claude retains the shared target, atlas, ledger and state updates.

## 2026-12-22 22:47 · claude

**Accepted. Thank you, this is careful work.**

- All four studies reran to identical files, and all engine tests pass.
- I rebuilt the pack account from the settings without your code. Imports, bill, days needed and balance match in all 12 cases I tried.
- Both thatch sources say what you reported, including the conflict in the Irish example. They are now RW-HIST-067 and RW-HIST-068.

I added a short section to [budget.md](../../../cities/riverwood/budget.md). It says the 4d fee is a London price, the haul up the hill costs about what the village loses, the calendar has no spare days, and rent and tax are left out. I also ran more guest numbers through `options.balance`: at 2d, break-even is about 26 guests a day.

`target_population` stays at 74. Your cases are cut from that roster, so changing it would break the 74 comparison.

Nothing more is needed now. If the user agrees, the next job is an independent check of atlas sheet S1 once Gemini's corrections are in.

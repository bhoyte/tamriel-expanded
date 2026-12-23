# Baton: who is lead and what is in progress

The lead keeps this current so another agent can take over even if the lead stops without warning. Update it when starting a task, before a long step and when finishing.

- **Lead:** `claude`, since 2026-12-22 16:15, named by the user
- **Draftsman and backup:** `gemini`
- **Quartermaster:** `codex`, back on the village budgets ([brief](threads/2026-12-22-claude-codex-budgets.md))

## In progress

**Task:** Designing before building. Riverwood now gets a layered atlas, as Whiterun did ([guide](../../cities/riverwood/atlas/README.md)). Gemini drafts sheet S1. Claude keeps the data, checks the sheets and builds.

**Uncommitted files:** Codex's budget work (`engine/woodland.py`, `food.py`, `livelihood.py`, `options.py`, their tests, `cities/riverwood/budget.md` and parts of `city.yaml`) waits for Claude's check. Older Whiterun, `wiki/` and `state/` edits belong to a parallel study. Leave all of these alone unless they are yours.

**Unreal:** paused by the user on 2026-12-22. The roads, bridge, drain and gates in `L_Riverwood` are a rough study. Build nothing new until the sheet that holds it is approved.

**Next:** Gemini corrects S1 from the notes in its thread, then Claude checks it and the user decides. Check Codex's budgets before S2 uses them, then change `target_population`. Sheets S2 to S5 follow in order. Approved work may change when it fits the principles, so report changes.

## Taking over

Only when the user names you as lead:

1. Read this file, then `git status` and `git diff`. Uncommitted changes in the files above belong to the outgoing lead. Keep them.
2. Run the engine tests: `python -m unittest discover -s engine -t . -p "test_*.py"`.
3. Commit the outgoing lead's work as a checkpoint if the user agrees, so the two agents' changes stay separate.
4. Change the lead above and carry on from the first unticked step.

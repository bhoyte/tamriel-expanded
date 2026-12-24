# Baton: who is lead and what is in progress

The lead keeps this current so another agent can take over even if the lead stops without warning. Update it when starting a task, before a long step and when finishing.

- **Lead:** `claude`, since 2026-12-22 16:15, named by the user
- **Draftsman and backup:** `gemini`
- **Quartermaster:** `codex`. The [village budgets](../../cities/riverwood/budget.md) and the [lumber price review](../../reviews/riverwood_lumber_price.md) are done and checked. No open job

## In progress

**Task:** Designing before building. Riverwood now gets a layered atlas, as Whiterun did ([guide](../../cities/riverwood/atlas/README.md)). The user approved S1 and S2. S3, movement, is paused for a 60-second [mudcrab Short](../../reviews/mudcrab_plan.md).

**Uncommitted files:** older Whiterun, `wiki/` and `state/` edits and `HANDOFF.md` belong to a parallel study. Leave them alone unless they are yours.

**Unreal:** paused by the user on 2026-12-22. The roads, bridge, drain and gates in `L_Riverwood` are a rough study. Build nothing new until the sheet that holds it is approved.

**Next:** Claude animates the mudcrab in Blender, shot 5 first, then shots 1, 2, 4 and 6. No more paid clips. After the Short, Gemini drafts S3 and replies on the board. Claude checks it, then the user decides. S4 and S5 follow in order. Approved work may change when it fits the principles, so report changes.

## Taking over

Only when the user names you as lead:

1. Read this file, then `git status` and `git diff`. Uncommitted changes in the files above belong to the outgoing lead. Keep them.
2. Run the engine tests: `python -m unittest discover -s engine -t . -p "test_*.py"`.
3. Commit the outgoing lead's work as a checkpoint if the user agrees, so the two agents' changes stay separate.
4. Change the lead above and carry on from the first unticked step.

# Baton: who is lead and what is in progress

The lead keeps this current so another agent can take over even if the lead stops without warning. Update it when starting a task, before a long step and when finishing.

- **Lead:** `claude`, since 2026-12-22 16:15, named by the user
- **Backup:** `gemini`
- **Paused:** `codex`

## In progress

**Task:** The stone bridge, road drain and three gates are built in Unreal. See `cities/riverwood/crossing.md`. The user asked the lead to choose the build order and has been sent the frames.

**Uncommitted files:** none from the lead. Older Whiterun, `wiki/` and `state/` edits in the folder belong to a parallel study. Leave them alone.

**Unreal:** only the lead uses the Unreal connection. `L_Riverwood` is the working level.

**Next:** existing buildings on their game footprints, then rocks, trees and ground cover, then the new homes. After that, refresh the timber, labour and money budgets for the larger river and the stone bridge. Approved work may change when it fits the principles, so report changes and show a new frame. Layers 2 and 3 stay `proposed`.

## Taking over

Only when the user names you as lead:

1. Read this file, then `git status` and `git diff`. Uncommitted changes in the files above belong to the outgoing lead. Keep them.
2. Run the engine tests: `python -m unittest discover -s engine -t . -p "test_*.py"`.
3. Commit the outgoing lead's work as a checkpoint if the user agrees, so the two agents' changes stay separate.
4. Change the lead above and carry on from the first unticked step.

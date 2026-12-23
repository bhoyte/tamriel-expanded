# Baton: who is lead and what is in progress

The lead keeps this current so another agent can take over even if the lead stops without warning. Update it when starting a task, before a long step and when finishing.

- **Lead:** `claude`, since 2026-12-22 16:15, named by the user
- **Backup:** `gemini`
- **Paused:** `codex`

## In progress

**Task:** The user approved the look of the water on 22 December 2026. The pack trail and yard have been moved clear of the real cliffs. See `cities/riverwood/fieldwork.md`.

**Uncommitted files:** none from the lead. Older Whiterun, `wiki/` and `state/` edits in the folder belong to a parallel study. Leave them alone.

**Unreal:** only the lead uses the Unreal connection. `L_Riverwood` is the working level.

**Next:** Layer 3 roads. Build what the planned shots show: the main road, south gate, crossroad and bridge approaches. No shot shows the pack trail. Grading roads would change the approved terrain, so ask the user first. Layer 2 stays `proposed` until its supply evidence exists.

## Taking over

Only when the user names you as lead:

1. Read this file, then `git status` and `git diff`. Uncommitted changes in the files above belong to the outgoing lead. Keep them.
2. Run the engine tests: `python -m unittest discover -s engine -t . -p "test_*.py"`.
3. Commit the outgoing lead's work as a checkpoint if the user agrees, so the two agents' changes stay separate.
4. Change the lead above and carry on from the first unticked step.

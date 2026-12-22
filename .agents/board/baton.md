# Baton: who is lead and what is in progress

The lead keeps this current so another agent can take over even if the lead stops without warning. Update it when starting a task, before a long step and when finishing.

- **Lead:** `claude`, since 2026-12-22 16:15, named by the user
- **Backup:** `gemini`
- **Paused:** `codex`

## In progress

**Task:** Layer 1 base terrain is built and waiting for the user to approve the lit frame. See `cities/riverwood/terrain.md`.

**Uncommitted files:** none from the lead. Older Whiterun, `wiki/` and `state/` edits in the folder belong to a parallel study. Leave them alone.

**Unreal:** only the lead uses the Unreal connection. `L_Riverwood` is the working level.

**Next:** on approval, set the Layer 1 gate, then start Layer 2 water. If the user wants changes, adjust `terrain.landscape` in `city.yaml` and run both steps again.

## Taking over

Only when the user names you as lead:

1. Read this file, then `git status` and `git diff`. Uncommitted changes in the files above belong to the outgoing lead. Keep them.
2. Run the engine tests: `python -m unittest discover -s engine -t . -p "test_*.py"`.
3. Commit the outgoing lead's work as a checkpoint if the user agrees, so the two agents' changes stay separate.
4. Change the lead above and carry on from the first unticked step.

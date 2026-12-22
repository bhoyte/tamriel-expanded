# Baton: who is lead and what is in progress

The lead keeps this current so another agent can take over even if the lead stops without warning. Update it when starting a task, before a long step and when finishing.

- **Lead:** `claude`, since 2026-12-22 16:15, named by the user
- **Backup:** `gemini`
- **Paused:** `codex`

## In progress

**Task:** none in progress. The 34-resident field study is finished and committed.

**Uncommitted files:** none from the lead. Older Whiterun, `wiki/` and `state/` edits in the folder belong to a parallel study. Leave them alone.

**Steps**

- [x] Resolve trail drainage
- [x] Add a run command, map and tests
- [x] Check the cost calculations and full results
- [x] Write the study, claims and project status
- [x] Commit and push (user agreed 2026-12-22)

**Next:** Layer 1 terrain, as listed in `PIPELINE_STATE.md` section 3. Needs the user's direction first.

## Taking over

Only when the user names you as lead:

1. Read this file, then `git status` and `git diff`. Uncommitted changes in the files above belong to the outgoing lead. Keep them.
2. Run the engine tests: `python -m unittest discover -s engine -t . -p "test_*.py"`.
3. Commit the outgoing lead's work as a checkpoint if the user agrees, so the two agents' changes stay separate.
4. Change the lead above and carry on from the first unticked step.

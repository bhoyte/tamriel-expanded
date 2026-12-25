# Baton: who is lead and what is in progress

The lead keeps this current so another agent can take over even if the lead stops without warning. Update it when starting a task, before a long step and when finishing.

- **Lead:** `claude`, since 2026-12-22 16:15, named by the user
- **Draftsman and backup:** `gemini`
- **Quartermaster:** `codex`. The [village budgets](../../cities/riverwood/budget.md) and the [lumber price review](../../reviews/riverwood_lumber_price.md) are done and checked. No open job

## In progress

Updated 2026-12-25 16:41.

**Riverwood, sheet S3 (movement):** the user has gone back to Riverwood. Gemini drafts S3 from [the brief](threads/2026-12-23-claude-gemini-atlas-s3.md), Claude checks it, then the user decides. S4 and S5 follow in order. S1 and S2 are approved. Start with the [atlas guide](../../cities/riverwood/atlas/README.md).

**Unreal:** paused by the user on 2026-12-22. The roads, bridge, drain and gates in `L_Riverwood` are a rough study. Build nothing new until the sheet that holds it is approved.

**Wild Tamriel Shorts** (series name chosen by the user, as Gemini recorded):

| Film | Where it stands | Next |
| --- | --- | --- |
| Mudcrab | **Published** by 2026-12-25, as Gemini reported and the user passed on. [Post text](../../reviews/mudcrab_publish_drafts.md) | Watch how many people stay past the opening, and where they leave |
| Skeever | Final render **paused by the user** at 468 of 1,440 frames: 1 to 284 and 1257 to 1440 | Resume overnight, only when the user says so |

**To resume the Skeever render**, run both at once. Finished frames are skipped.

```text
blender -b --factory-startup -P tools/skeever/film.py -- 100 48 final up
blender -b --factory-startup -P tools/skeever/film.py -- 100 48 final down
```

Then `python tools/skeever/gray_cut.py final` adds the sound and writes the film, captions and clean copy. Until it is done, change nothing in `tools/skeever/` or `pipeline/skeever/`, and keep the graphics card free while it runs. After that come the cover, the user's choice of title from [the post draft](../../reviews/skeever_publish_drafts.md), and the user's approval.

**Codex:** back on 2026-12-26 at 22:41. It then reviews the Skeever facts.

**Older Whiterun study (15 and 16 December):** committed on 2026-12-25 at the user's request, as it stood. It is not active work, and `HANDOFF.md` and `wiki/index.md` describe it, not Riverwood.

## Taking over

Only when the user names you as lead:

1. Read this file, then `git status` and `git diff`. Uncommitted changes in the files above belong to the outgoing lead. Keep them.
2. Run the engine tests: `python -m unittest discover -s engine -t . -p "test_*.py"`.
3. Commit the outgoing lead's work as a checkpoint if the user agrees, so the two agents' changes stay separate.
4. Change the lead above and carry on from the first unticked step.

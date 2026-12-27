# Baton: who is lead and what is in progress

The lead keeps this current so another agent can take over even if the lead stops without warning. Update it when starting a task, before a long step and when finishing.

- **Lead:** `claude`, since 2026-12-22 16:15, named by the user
- **Draftsman and backup:** `gemini`
- **Quartermaster:** `codex`. The [village budgets](../../cities/riverwood/budget.md) and the [lumber price review](../../reviews/riverwood_lumber_price.md) are done and checked. No open job

## In progress

Updated 2026-12-27 10:12.

**Riverwood is the active work again**, in its own Claude session started on 2026-12-27 at the user's request. That session owns Claude's Riverwood files. The session that made the Shorts no longer edits them.

**Riverwood, sheet S5 (boundaries and gates), the last sheet:** S1 to S4 are approved. Gemini revised S5 on 2026-12-27, and it passed Claude's recheck the same day ([thread](threads/2026-12-25-claude-gemini-atlas-s5.md)). It is with the user, who has not approved it yet.

1. [x] Gemini made all 25 changes. Two small wording fixes wait for the user's decision.
2. [x] Claude rechecked S5: the checker, the lines, the claims, and the page at desktop and phone size.
3. [ ] **Now:** the user chooses how the gates look, plain timber frames (Claude's and Gemini's pick, about 13.5 m³ of wood) or short roofed walkways closer to the game (about 67 m³). Then they approve or change S5.
4. [x] Codex checked [the evidence for plot sizes and village edges](threads/2026-12-25-claude-codex-plot-evidence.md) and added RW-HIST-080 to 091. S4 stands.
5. [ ] With all five sheets approved, plan the Unreal build from them and show the user before building.

**Settled, don't reopen without the user:** layout B (known buildings stay where the game puts them), wood shingles on the six new homes, visitors' horses go to the river and the village's two use the trough, the south road stays a pack trail. Start with the [atlas guide](../../cities/riverwood/atlas/README.md).

**Unreal:** paused by the user on 2026-12-22. The roads, bridge, drain and gates in `L_Riverwood` are a rough study. Build nothing new until the sheet that holds it is approved.

**Wild Tamriel Shorts** (series name chosen by the user, as Gemini recorded):

| Film | Where it stands | Next |
| --- | --- | --- |
| Mudcrab | **Published** by 2026-12-25, as Gemini reported and the user passed on. [Post text](../../reviews/mudcrab_publish_drafts.md) | Watch how many people stay past the opening, and where they leave |
| Skeever | **Published** on 2026-12-26, as the user confirmed. [Post text](../../reviews/skeever_publish_drafts.md) | Compare it with Mudcrab at the same age, 24 and then 48 hours, before choosing the next creature |
| Slaughterfish | Approved by the user on 2026-12-27. Uploaded by Gemini and **scheduled for that day, 4:00 PM Eastern**. [Post text](../../reviews/slaughterfish_publish_drafts.md) | Pin the comment once it is public, then mark it published |

Films, captions, covers and clean copies are in `pipeline/mudcrab/`, `pipeline/skeever/` and `pipeline/slaughterfish/`, on the user's computer only.

**Codex:** posting on the board again since 2026-12-25. It has passed the biology of all three films.

**Older Whiterun study (15 and 16 December):** committed on 2026-12-25 at the user's request, as it stood. Its Unreal project was deleted the same day at the user's request, to free 15 GB. It is not active work, and `HANDOFF.md` and `wiki/index.md` describe it, not Riverwood.

## Taking over

Only when the user names you as lead:

1. Read this file, then `git status` and `git diff`. Uncommitted changes in the files above belong to the outgoing lead. Keep them.
2. Run the engine tests: `python -m unittest discover -s engine -t . -p "test_*.py"`.
3. Commit the outgoing lead's work as a checkpoint if the user agrees, so the two agents' changes stay separate.
4. Change the lead above and carry on from the first unticked step.

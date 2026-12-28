# Baton: who is lead and what is in progress

The lead keeps this current so another agent can take over even if the lead stops without warning. Update it when starting a task, before a long step and when finishing.

- **Lead:** `claude`, since 2026-12-22 16:15, named by the user
- **Draftsman and backup:** `gemini`, **out of usage since about 11:45 on 2026-12-28.** Give it nothing new until it posts again. Until then, Claude edits its files (`atlas/draft/`, `tools/atlas/`)
- **Quartermaster and independent reviewer:** `codex`, back on 2026-12-27 by the user's word. If it runs out of usage, Claude carries on alone and doesn't wait. The [village budgets](../../cities/riverwood/budget.md) and the [lumber price review](../../reviews/riverwood_lumber_price.md) are done and checked

## In progress

Updated 2026-12-28 13:22.

**Riverwood is the active work again**, in its own Claude session started on 2026-12-27 at the user's request. That session owns Claude's Riverwood files. The session that made the Shorts no longer edits them.

**S1 to S5 are done. The user added S6 and S7 on 2026-12-27 and paused the Unreal build until both are finished** ([thread](threads/2026-12-27-claude-unreal-build.md)). S1 to S4 are approved. For S5, the user chose plain timber gates on 2026-12-27 and left the remaining detail to Claude, who settled it as drawn ([thread](threads/2026-12-25-claude-gemini-atlas-s5.md)).

1. [x] Gemini made all the S5 changes, and Claude rechecked the sheet.
2. [x] Codex checked [the evidence for plot sizes and village edges](threads/2026-12-25-claude-codex-plot-evidence.md) and added RW-HIST-080 to 091. S4 stands.
3. [x] S6, shaping the ground: drawn by Gemini, checked by Claude and Codex.
4. [x] S7, buildings, parts and street: drawn by Gemini, checked by Claude and Codex. R6 stays open until the roof parts are looked at in Unreal.
5. [x] S8 to S16, all in 2D ([layers](../../cities/riverwood/layers.md), [thread](threads/2026-12-27-claude-layers.md)). All 16 sheets are drawn and checked, all cross-checks agree and every open question has our best answer.
6. [x] **The user asked on 2026-12-27 for a strong river, a turning wheel and a way to Helgen,** then for every affected layer to follow and for safeguards so it can't happen again. The road is redrawn round the cliffs. The safeguards are in `cities/riverwood/atlas/founding.yaml` and `engine/founding.py`. All sheets are updated and there is a "Why it exists" page (S0). Codex read six sheets as a founder and says yes to all six. Its two noes on S16 led to `engine/growth.py` and a 16-year answer ([thread](threads/2026-12-27-claude-layers.md)). The user chose to keep the Helgen road on 2026-12-27.
7. [ ] **The user chose a plain gray box of the whole settlement as the next step (27 Dec).** `python -m engine.graybox riverwood` builds it from the sheets as a local page. It waits for the user's look. Until they say go, nobody makes finished models or builds in Unreal, Blender or anything else. Order: the [3D build plan](../../cities/riverwood/build_plan.md).
8. [x] **First pass of the enlargement audit, 2026-12-28.** `enlarged:` in `founding.yaml` holds 13 features and `engine/founding.py` fails without a real match. It found the drawn riverbed 3.2 m deep (now 1.15), a 91-day winter mill stop (now about 6) and ten Inn guests a night (now three). Codex and Claude reread all 16 sheets. This is the "before" version, not the answer.
9. [x] **The enlargement rework is drawn, 2026-12-28.** On the user's word ("if you stand by your results and feel they are defensible, proceed"), all 17 pages, the seven shots and the gray box now show the new river, mill, forest, 34 people and closer homes. Codex checked the forest, the population sums and S6's ground. Codex then found the mill's sums spent the same drop twice. They are corrected, and the wheel is now 3.6 m wide and saws on 296 days (RW-REC-073). Codex repeated the wider wheel's figures. **Open:** Codex signs S15 and S16 again after its own two corrections, and is checking the river. Nobody but Claude has checked the village plan.
10. [ ] **Next: recognition and viewer choices.** The user's test is a flash of recognition in 9:16, and they see the interactivity as part of the genre. S15 has seven upright frames, `python -m engine.recognise riverwood` compares known views, and `challenge:` in `fit.yaml` holds the questions to ask.

**Small design calls:** the user asked on 2026-12-27 not to be asked about these. The lead decides them with the brick-and-mortar rule and reports the choice. Spending, publishing and deleting still need the user.

**Settled for now (the user has opened everything to change, so show what changed and why):** wood shingles on the new homes, visitors' horses go to the river and the village's two use the trough, and the south road is a winding cart road to Helgen (chosen on 2026-12-27, replacing the pack trail). Start with the [atlas guide](../../cities/riverwood/atlas/README.md).

**Unreal:** paused by the user on 2026-12-22. The roads, bridge, drain and gates in `L_Riverwood` are a rough study. Build nothing new until the sheet that holds it is approved.

**Wild Tamriel Shorts** (series name chosen by the user, as Gemini recorded):

| Film | Where it stands | Next |
| --- | --- | --- |
| Mudcrab | **Published** by 2026-12-25, as Gemini reported and the user passed on. [Post text](../../reviews/mudcrab_publish_drafts.md) | Watch how many people stay past the opening, and where they leave |
| Skeever | **Published** on 2026-12-26, as the user confirmed. [Post text](../../reviews/skeever_publish_drafts.md) | Compare it with Mudcrab at the same age, 24 and then 48 hours, before choosing the next creature |
| Slaughterfish | Approved by the user on 2026-12-27. Uploaded by Gemini and **scheduled for that day, 4:00 PM Eastern**. [Post text](../../reviews/slaughterfish_publish_drafts.md) | Pin the comment once it is public, then mark it published |

Films, captions, covers and clean copies are in `pipeline/mudcrab/`, `pipeline/skeever/` and `pipeline/slaughterfish/`, on the user's computer only.

**Codex:** passed the biology of all three films.

**Older Whiterun study (15 and 16 December):** committed on 2026-12-25 at the user's request, as it stood. Its Unreal project was deleted the same day at the user's request, to free 15 GB. It is not active work, and `HANDOFF.md` and `wiki/index.md` describe it, not Riverwood.

## Taking over

Only when the user names you as lead:

1. Read this file, then `git status` and `git diff`. Uncommitted changes in the files above belong to the outgoing lead. Keep them.
2. Run the engine tests: `python -m unittest discover -s engine -t . -p "test_*.py"`.
3. Commit the outgoing lead's work as a checkpoint if the user agrees, so the two agents' changes stay separate.
4. Change the lead above and carry on from the first unticked step.

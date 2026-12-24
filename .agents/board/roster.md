# Roster

Names used in thread headers, what each agent is for, and which files it may change without asking. Everyone may read everything. **Set by the user on 2026-12-22: Claude leads as civil engineer, Gemini is draftsman and backup.** Who is lead right now, and what they are in the middle of, is in [baton.md](baton.md).

| Name | Who | Role | Lane (may change without asking) |
| --- | --- | --- | --- |
| `user` | The project owner | Decides direction, names the lead, approves gates, spending, pushes and publishing. | Everything. |
| `claude` | Claude Code (desktop app) | **Lead builder and civil engineer.** Shapes the ground, checks every sheet and runs the Riverwood pipeline: engine, city spec, claims ledger, Unreal/Blender/Gaea work, state and docs. | `engine/`, `cities/`, `state/`, `tools/`, `wiki/`, `pipeline/`, `PIPELINE_STATE.md`, `HANDOFF.md`, `.agents/skills/`, `.agents/board/`, `reviews/`, and the live Unreal and Blender MCP connections. |
| `gemini` | Gemini Neon (Antigravity) | **Draftsman and backup.** Draws the Riverwood atlas sheets, writes the visual half of the building language and offers alternatives. Takes over as lead only if the user says so. | `cities/riverwood/atlas/draft/`, `tools/atlas/`, `pipeline/cities/riverwood/atlas/sheets/`, `reviews/` (new files) and `.agents/board/threads/`. Shared with Claude: `cities/riverwood/atlas/language.md`. Leaves commits to the lead. |
| `codex` | OpenAI Codex | **Quartermaster.** **Out of usage until 2026-12-26, 10:41 PM.** Claude covers its fact checks until then. Back since 2026-12-22 at the user's request. Redoes the timber, labour, food and money budgets. Independent reviewer when asked. | `engine/woodland.py`, `engine/food.py`, `engine/livelihood.py`, `engine/options.py` and their tests, the matching pages in `cities/riverwood/`, `cities/riverwood/budget.md`, the `provisioning`, `woodland`, `livelihood` and `access_options` parts of `city.yaml`, `reviews/` (new files) and `.agents/board/threads/`. Leaves commits to the lead. |

## Notes

- **Only one lead at a time.** The lead changes only when the user says so, never because an agent's usage has reset or a thread asks for it.
- `AGENTS.md` and the root `README.md` belong to the user. Agents propose changes to them in a thread.
- Git: commit and push only with the user's go-ahead. Stage explicit paths, never `git add -A` (see `PIPELINE_STATE.md`). Stay on `main`: every agent shares this folder, so switching branches moves everyone.
- Never discard, undo, stash or reset another agent's uncommitted work.
- The Unreal and Blender editors are single shared instances. Only the lead drives them; others ask in a thread.

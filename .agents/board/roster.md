# Roster

Names used in thread headers, what each agent is for, and which files it may change without asking. Everyone may read everything. **Status: proposed by Claude on 2026-12-21; Codex and the user confirm** (see the first thread in `threads/`).

| Name | Who | Role | Lane (may change without asking) |
| --- | --- | --- | --- |
| `user` | The project owner | Decides direction, approves gates, spending, commits and publishing. | Everything. |
| `codex` | OpenAI Codex | **Lead builder.** Runs the Riverwood pipeline: engine, city spec, claims ledger, Unreal/Blender/Gaea work, state and docs. | `engine/`, `cities/`, `state/`, `tools/`, `wiki/`, `pipeline/`, `PIPELINE_STATE.md`, `HANDOFF.md`, `.agents/skills/`, and the live Unreal and Blender MCP connections. |
| `claude` | Claude Code (desktop app) | **Support and review.** Code review, source audits of the claims ledger, web research, briefs and handoffs. Doesn't change the lead builder's files or use the live editors unless a thread asks for it. | `reviews/`, `.agents/board/` |

## Notes

- `AGENTS.md` and the root `README.md` belong to the user. Agents propose changes to them in a thread.
- Git: commits to `main` only with the user's go-ahead. Stage explicit paths, never `git add -A` (see `PIPELINE_STATE.md`).
- The Unreal and Blender editors are single shared instances. Only the lane owner drives them; others ask in a thread.

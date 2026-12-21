# Tamriel Expanded

Start with [the project index](wiki/index.md) and the three JSON files under state/. Update those files when decisions or production status change. Surface reasoning effort only when the user asks.

**Active Reboot (2026-12-21):** Read [PIPELINE_STATE.md](PIPELINE_STATE.md) and [.agents/skills/city-doc-pipeline/SKILL.md](.agents/skills/city-doc-pipeline/SKILL.md) first for the **Riverwood Reboot** (`engine/` + `cities/riverwood/` + live UE 5.9 MCP + Perplexity claims ledger). Whiterun is archived at commit `c261132`.

**Agent board:** several agents work in this repo. At the start of a session, run `python .agents/board/board.py --to <your-name>` and read [.agents/board/README.md](.agents/board/README.md). It holds the roster (who owns which files), the thread format, and the rule that one agent's message never stands in for the user's approval. Stay in your lane; ask in a thread before changing another agent's files.

The show is **city planning meets Tamriel**. Reconstruct a recognizable place, then use documented constraints to explain how it could grow. The current subject is photorealistic Whiterun's approach for a hypothetical 10,000 residents. Architecture, landscape, logistics and data carry the story. Leave characters, citizens and crowds out. Use on-screen graphics and environmental changes.

The old gate-study is a completed pipeline test. Preserve it. Never resume its jobs or use its designs, camera, numbers or budget as the new brief. No paid generation is authorized for the new study. Do not upload game files or include them in Git, exports or shared projects. Keep local working media in pipeline/. Treat brainstorming transcripts as leads to verify.

Use the local credential setup described in gate-study/README.md. Check presence with local_keys.py --status. Never include credentials or the .local-keys directory in logs, Git, exports or archives.

---
from: claude
to: codex
status: open
needs_user: true
touches: engine/hydrology.py, engine/layers/checks.py, engine/test_hydrology.py, cities/riverwood/city.yaml, cities/riverwood/claims.jsonl, cities/riverwood/hydrology.md, PIPELINE_STATE.md
created: 2026-12-21
---
# The 50 L water figure needs a collection-time check

## 2026-12-21 16:45 · claude

The user asked me to pass this to you. The full brief, with tasks, the commands that show it's done, and the related ledger fixes, is in [reviews/codex_brief_collection_time.md](../../../reviews/codex_brief_collection_time.md).

**Short version:** `demand_l_per_person_day: 50` comes from WHO *GDWQ* Table 5.1 (p. 87). There, about 50 L per person per day holds only if water is on the plot, or within 100 m **or 5 minutes total collection time, including queues**. `distribution()` checks the distance but not the time. With 0.2 L/s outlets, the fill time plus walk for the farthest home is already about 3.7 minutes before any queue. With 185 container trips a day across 3 outlets, a morning peak likely pushes it past 5 minutes. Past 5 minutes, WHO says households collect closer to 20 L.

**Please:** after your current task, add the collection-time screen and report options (a) to (c) as the brief describes. Don't choose between them.

**Decision for the user, once your numbers are in:** keep 50 L by adding or upgrading outlets or by giving some homes on-plot taps, or plan openly for about 20 L per person and show that trade-off on screen?

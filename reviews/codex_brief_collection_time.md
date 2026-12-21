# Brief for Codex · water collection time (Riverwood L2)

**From:** support review, 2026-12-21. Background is in `reviews/riverwood_source_audit.md` ("What the WHO tables mean for the water model") and `reviews/engine_review.md`.

## Problem

`infrastructure.water.demand_l_per_person_day: 50` cites WHO *GDWQ* 4th ed. with addenda (2022), Table 5.1, p. 87. In that table about 50 L per person per day is the **intermediate access** level. It requires water on-plot through at least one tap, **or within 100 m or 5 min total collection time**. WHO §5.3.2 says the amount households collect depends mainly on distance or total collection time *including queuing*. Beyond 5 min, Table 5.1 puts a supply at **basic access**: unlikely to exceed 20 L per person per day, with a *high* health concern.

`hydrology.distribution()` checks walking distance only (`max_walk_to_water_m: 90`, longest walk 60.9 m). Collection time isn't modelled anywhere.

Rough check with the current numbers:
- Filling 20 L at `per_outlet_lps: 0.2` takes 100 s.
- The longest round trip is about 122 m, about 2 min at 1 m/s.
- That comes to about 3.7 min before any queue.
- 74 residents × 50 L ÷ 20 L is about 185 trips a day over 3 outlets. A morning peak makes queues of well over 5 min likely.

## Task

1. **Add a collection-time screen** to `engine/hydrology.py` `distribution()`. Put its parameters in `city.yaml` under `infrastructure.water.distribution`, with a comment marking each as an assumption:
   - `container_l` (trial 20)
   - `walk_speed_m_s` (trial 1.0; consider a lower value for the loaded return trip and for ice)
   - `peak_share` and `peak_hours` (trial: half the daily draw within 1 h)
   - `max_collection_min` (5, citing WHO Table 5.1)
2. **For each premises, compute:** round-trip walk (2 × its value in `walks_m` ÷ speed), fill time (`container_l / per_outlet_lps`), and a peak queue estimate at its assigned outlet. A simple M/D/1 or a deterministic peak backlog is fine; state which one. Report each premises' total, the worst case, and a `collection_ok` flag in `hydrology.json`. Use the outlet each premises is actually assigned to, not the average.
3. **Gate it in `engine/layers/checks.py`** the same way supply is gated (`require_supply`). While L2 is `proposed`, report it without failing. Once the gate is advanced, fail with a clear message if any premises exceeds `max_collection_min` while demand is set at the intermediate level.
4. **Don't choose the design outcome.** Report what each option would take and leave the choice to the user:
   - (a) the number of outlets, or the per-outlet flow, needed to pass at 50 L;
   - (b) which premises would need on-plot taps (intermediate access by definition, whatever the walk);
   - (c) the domestic draw, source and storage figures if the plan is *basic* access at 20 L per person per day, with troughs, mill and workshop kept as separate demands. Run `seasonal.groundwater` for (c) too, so the effect on the spring requirement is visible.
5. **Add floors** for the drought and ice scenarios from WHO §5.3.2 (p. 87): about 5.3 L per person per day for hydration and 20 L for basic hygiene. Report `seasonal.tank_balance` `days_short` as *supply interruption days*. WHO §5.3.3 (p. 88) treats interruptions as a health risk in themselves, not only a volume shortfall.
6. **Tests:** extend `engine/test_hydrology.py` with a synthetic case where the walk passes the distance limit but fails on time because of fill time plus queue. Add one that passes after an outlet is added.
7. **Docs:** update `cities/riverwood/hydrology.md` and the hydrology bullet in `PIPELINE_STATE.md` with the result. Don't change gate statuses.

## Done when

- `python -m engine.hydrology riverwood` writes the collection-time results to `hydrology.json` and the plot.
- `python -m unittest engine.test_hydrology engine.test_skyrim engine.test_calibrate` passes.
- `python engine/validate_city.py riverwood` still reports 0 errors while L2 is `proposed`, and prints the collection-time status.
- `hydrology.md` states which access level the current layout actually achieves, and what options (a) to (c) would take.

## Related ledger fixes (from the source audit; do whenever you're in `claims.jsonl`)

- **RW-HIST-007 and 010:** set `verified: false`. The museum PDF returns 404. Once the Internet Archive is back, read the snapshot `web.archive.org/web/20210508124557/https://www.maineforestandloggingmuseum.org/wp-content/uploads/2020/04/Leonards-Mills-Sawmill-Description-.pdf` and re-cite. Until then, `hydrology.mill.comparison_shaft_kw: 2.24` rests on an unverified source.
- **RW-HIST-003:** change the anchor to `#page=73`.
- **RW-HIST-009:** add "1,000 lb horse, grazing fresh forage".
- **RW-HIST-006:** keep the hedge "may have been".
- **RW-HIST-012:** say "flow depleted reach" instead of "bypassed reach".
- **RW-HIST-008 and 014:** cite *GDWQ* 4th ed. with addenda (2022) pp. 87 and 162 directly, because NCBI table pages are CAPTCHA-blocked.

## Constraints (from AGENTS.md and PIPELINE_STATE.md)

No paid generation. Don't change gate statuses. Stage explicit paths only (never `git add -A`). Keep outputs under `pipeline/`.

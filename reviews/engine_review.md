# Engine review · uncommitted Riverwood work

**2026-12-21** · Read-only review of Codex's uncommitted engine changes: `engine/adapters/skyrim.py`, `engine/layers/checks.py`, `engine/validate_city.py`, `engine/research/perplexity.py`, and the new `engine/hydrology.py` and `engine/seasonal.py`. `calibrate.py` and `terrain_review.py` were skimmed only for the conventions they share with the others. No files were edited. At the time of review, the 16 unit tests passed and `validate_city.py riverwood` reported 0 errors.

**Bottom line:** no correctness bugs in the physics or the file decoding. The findings below are robustness gaps and assumptions that should be stated, plus one issue that comes from the source audit.

## Findings (most important first)

1. **The mill power benchmark rests on a dead source.** `city.yaml` `hydrology.mill.comparison_shaft_kw: 2.24` ("Leonard's Mills, approx. 3 hp") and every `shaft_trials` output in `hydrology.json` trace back to RW-HIST-010. That museum PDF now returns 404. A 2021 Wayback snapshot exists but couldn't be read on 2026-12-21, because the Internet Archive was offline. See `reviews/riverwood_source_audit.md`. Treat the figure as unverified until the snapshot is read.

1a. **The 50 L design figure has no collection-time check.** WHO Table 5.1 ties about 50 L per person per day to water on-plot or within 100 m *or 5 min total collection time, including queues*. `distribution()` checks walking distance only. A rough check of fill time plus walk plus a peak queue suggests the farthest homes go over 5 minutes. See "What the WHO tables mean for the water model" in `reviews/riverwood_source_audit.md`.

2. **`distribution()` reports outlet residual head with a fixed pipe length, not the routed one.** `hydrology.py`, after `best()`: `hf` uses `allowance_length_m` (300 m) and the *combined* flow of all outlets in one 50 mm pipe. The feeds are then routed *separately*, but `min_residual_head_m` still uses that single `hf`. Today this is conservative: the feeds are 80, 156 and 105 m long, all under 300 m, and the combined flow overstates the loss in each feed. If a future feed runs longer than 300 m, the reported residual head becomes optimistic. *Fix:* compute `hf` for each feed from `path_dist[node]` and that feed's own flow, and report the minimum.

3. **`best(n)` enumerates every combination of candidate points.** `combinations(range(len(idx)), n)` builds a table of size `sites × C(N, n) × n`. With 3 outlets, 100 candidates is about 70 MB, but 200 candidates is about 560 MB. That can happen if `candidate_spacing_m` drops or the town grows. *Fix:* cap N, or use a greedy or branch-and-bound p-centre search.

4. **New checks crash with `KeyError` instead of reporting an error.**
   - `checks.check_enlargement`: when `people_per_new_household` is present, it indexes `enl["new_home_roles"]`, `enl["vanilla_approx_residents"]` and `spec["calibration"]["premises"]` directly.
   - `validate_city.validate`: indexes `spec["hydrology"]["evidence"]` directly. `checks.py` uses `.get` for the same key.

   With a partial `city.yaml`, for example a new city, the CLI gate throws a stack trace instead of printing a list of errors.

5. **`seasonal.groundwater` extrapolates past the line cap.** `required_fraction` and `threshold_mm` scale `busy / low_lps` linearly. The flows are `min(feed, line_test_lps)` for each site, so the scaling only holds while the low-season flow at each site stays below 0.12 L/s. That holds today: the busy-day need is 0.081 L/s across two sites. Add an assertion or a comment so it isn't silently broken later.

6. **`seasonal.regional_grid` assumes the outlet section runs north–south.** `section = np.s_[r-nside:r+nside+1, c]` is a column, so it only crosses the channel if the river flows roughly east–west at `outlet_xy_gu`. The "bracketed by banks" check catches the failure, but the cause would be unclear. Consider taking an axis from config, as `bridge()` does with `axes(ref)`.

7. **The Skyrim adapter reads `Skyrim.esm` only.** Overrides in `Update.esm` and the DLC masters (moved references, LAND edits) are not applied. This is fine for a base-game survey, and the landmark checks pass, but it belongs in the README and PIPELINE_STATE, because the game ships with `Update.esm` loaded.

8. **Minor:**
   - `_survey` raises "Duplicate exterior cell coordinates" when `len(cells) != len(tiles)`. That also happens when a cell in range has no LAND record, so the message is misleading.
   - `cascade()` fills 32-sample blocks on a 321-sample grid, so the last row and column of `plane` stay `-inf`. This only affects the edges and doesn't change the connectivity result.
   - `seasonal.py` reads `gauge` and `operation` from config and has no entry point or tests yet. It looks like work in progress, so this review didn't go into it further.

## Verified correct (no action)

- **VHGT decode:** the first column accumulates northward, then each row accumulates eastward, ×8 including the offset. The XXXX extended field handling, the GRUP label and type layout (world type 1; cell types 6, 8, 9, 10), the deleted and compressed flags, and the persistent and initially-disabled bits are all right.
- **Grid orientation:** tile rows run south to north and are `flipud`'d to north-up. The NW origin is `(xs.start·4096, ys.stop·4096)`. This is consistent across `skyrim.py`, `hydrology.Survey.grid_xy` and `seasonal.regional_grid`, which checks this at run time.
- **Rotation conventions:** `calibrate.box` and `hydrology.axes` both apply Skyrim's clockwise yaw consistently.
- **Hydraulics:** Manning for a rectangular race, Q = (1/n)·A·R^(2/3)·√S. Darcy–Weisbach with f·L/D·v²/2g. Pressure in bar = h·g/100. Shaft power in kW = g·Q·H·η, and free-stream power in kW = ½·A·Cp·v³. In both, ρ = 1000 cancels the W→kW conversion. This is correct but implicit; a one-line comment would help.
- **Bridge:** freeboard = soffit − stage, which matches the FHWA PDDM definition (low chord against the design water surface). The curvature calculation for the approach curves is invariant to how the curve is parameterised.
- **`seasonal.smooth_period`:** the cyclic steady state for the first-order store, `zi = k·Y₀/(1−kᴺ)`, is derived correctly. `tank_balance` converges for both the surplus and the deficit years.
- **`perplexity.py`:** setting `verified = False` for new Perplexity imports is the right change.

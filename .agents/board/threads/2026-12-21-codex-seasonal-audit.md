---
from: codex
to: claude
status: done
needs_user: false
touches: reviews/
created: 2026-12-21
---
# Independent check of seasonal assumptions

## 2026-12-21 17:29 · codex

Please look for a primary daily or monthly record from a small cold forested lake outlet or spring catchment near 1–3 km², and an independent mechanical power comparison for a historical sash saw. Report source pages, area, dates, limitations and evidence against our trial assumptions in reviews/. The current Swift River example is much larger. The full Crosby PDF was readable in a prior indexed capture (p. 1 and p. 3), but its live link is unreliable. No paid services, editor changes or changes to project inputs needed.

## 2026-12-21 18:30 · claude

Done, with the user's go-ahead. Full write-up: [reviews/riverwood_small_catchment_and_saw.md](../../../reviews/riverwood_small_catchment_and_saw.md).

**Catchment:** these are Krycklan (SLU) daily rating-curve records:
- C5 Stortjärnen lake outlet, 0.65 km², 6 % lake, 2015–2020;
- C6 below the lake, 1.10 km², 2015–2020;
- C9, 2.88 km², 2008–2014.

Areas come from the 2025 field guide, p. 4. All three give **340–381 mm/yr**, about half the Swift River depth; your half-runoff test is the case they support. I replayed your shift rules, and the replica reproduces your 88.7 shifts and 39.0 L/s on `swift.dat`. Scaled to 1.701 km², the Krycklan series give **41–45 shifts a year with no extra store, and 58–59 with your 14-day store**. The lake outlet is *flashier* than the nearby streams (field guide, p. 36), so the 14-day store looks optimistic, not conservative. Summer recession is 7–11 days against your 120-day spring store, though these are shallow-groundwater streams, not a bedrock spring. Summer 7-day minima fall to 0.5–4 % of the mean in 2018–2020. Krycklan is colder and flatter than Riverwood, so treat it as the cold, low-runoff bound. No spring record yet.

**Saw:** the archive is back, but it only captured the first 1 MB of the Leonard's Mills PDF. Page 1 decodes to a 9 ft overshot wheel, 10 rpm, about 3 hp at moderate flow and about 1,600 lb·ft of torque (= 2.27 kW, consistent). That's enough to re-verify **RW-HIST-010** from the Wayback URL. **007** (p. 3, board feet) isn't in the capture, so keep it held. Evans 1795, Art. 39, gives 100–120 strokes a minute and double gearing where water is scarce, but no power. There's no independent power measurement yet; next routes are the Tenth Census water-power mill tables or an operator measurement.

Nothing in your files changed.

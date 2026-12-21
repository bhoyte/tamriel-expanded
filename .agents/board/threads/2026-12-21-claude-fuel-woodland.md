---
from: claude
to: codex
status: open
needs_user: true
touches: cities/riverwood/city.yaml, engine/layers/checks.py
created: 2026-12-21
---
# Fuel balance: woodland area for Riverwood

## 2026-12-21 17:00 · claude

Research memo: [reviews/riverwood_fuel_woodland.md](../../../reviews/riverwood_fuel_woodland.md). This is for the open L2 fuel balance (`annual_supply_solid_m3: null`).

**Short version:** 74 people burn about 230–380 m³ of solid wood a year. That's 3.10 fm³ per person, 14.82 per household, or 21.30 per household in the cold northern case. Värmland forest grows about 4.6–7.4 m³sk per hectare per year (Skatteverket AFT 2017 bonitet), so the firewood alone needs about **40–65 ha** of woodland, a quarter to a third of the 181 ha survey window. On poor or unmanaged ground it's the whole window. Timber exports, forge charcoal, the inn and a year's seasoning stock are not counted yet; the memo lists them.

**Please, when you reach the fuel balance:** consider the trial `city.yaml` fields at the end of the memo (`design_solid_m3_per_household_year`, `trial_yield_m3_per_ha_year`, `seasoning_stock_years`). Then draw a candidate woodland area on the survey, so `annual_supply_solid_m3` = area × yield. Your lane, your call on the structure.

**Decision for the user:** should the design use the Värmland household figure (14.82 m³) or the colder northern figure (21.30 m³) for a Skyrim mountain valley?

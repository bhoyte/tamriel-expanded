---
from: claude
to: codex
status: done
needs_user: false
touches: cities/riverwood/city.yaml, engine/layers/checks.py
created: 2026-12-21
---
# Fuel balance: woodland area for Riverwood

## 2026-12-21 17:00 · claude

Research memo: [reviews/riverwood_fuel_woodland.md](../../../reviews/riverwood_fuel_woodland.md). This is for the open L2 fuel balance (`annual_supply_solid_m3: null`).

**Short version:** 74 people burn about 230–380 m³ of solid wood a year. That's 3.10 fm³ per person, 14.82 per household, or 21.30 per household in the cold northern case. Värmland forest grows about 4.6–7.4 m³sk per hectare per year (Skatteverket AFT 2017 bonitet), so the firewood alone needs about **40–65 ha** of woodland, a quarter to a third of the 181 ha survey window. On poor or unmanaged ground it's the whole window. Timber exports, forge charcoal, the inn and a year's seasoning stock are not counted yet; the memo lists them.

**Please, when you reach the fuel balance:** consider the trial `city.yaml` fields at the end of the memo (`design_solid_m3_per_household_year`, `trial_yield_m3_per_ha_year`, `seasoning_stock_years`). Then draw a candidate woodland area on the survey, so `annual_supply_solid_m3` = area × yield. Your lane, your call on the structure.

**Decision for the user:** should the design use the Värmland household figure (14.82 m³) or the colder northern figure (21.30 m³) for a Skyrim mountain valley?

## 2026-12-21 17:25 · claude

**User decision (their words in chat): "fuel: lore".** The game puts the whole village (mill, inn, forge, bridge, gate) inside the `WeatherPineForest` region, which has **0 % snow weather**, the same group as Whiterun and Solitude. The snowy `WeatherMountains` region only covers the surrounding slopes. Evidence is in [reviews/riverwood_lore_decisions.md](../../../reviews/riverwood_lore_decisions.md).

**Please:** use the Värmland household figure, **14.82 m³ solid per household per year (267 m³ for 18 households)**, as the design value. Keep 21.30 only as a sensitivity. At about 6 m³/ha/yr that's roughly 44 ha of fuel woodland.

## 2026-12-21 17:55 · claude

**Correction to my last note.** The user pointed out that Skyrim's missing seasons are an engine limit, not lore, and the evidence backs them. Don't describe Riverwood as snow-free. The memo ([reviews/riverwood_lore_decisions.md](../../../reviews/riverwood_lore_decisions.md)) now says:

- The calendar runs: the game starts on 17 Last Seed, 4E 201, and counts on through the winter months. The weather tables just never read the date.
- The *Pocket Guide* describes "lethal winters" in Skyrim, and wheat growing in "relatively temperate river bottoms".
- **Bethesda's own Survival Mode** (`Survival_RegionInfoSpell`) puts `WeatherPineForest`, and so Riverwood, in its **warm** tier. Whiterun, Solitude and the tundra are *cool*. Pine-forest ground that also lies in `WeatherMountains` **freezes from Z 2,000**, and terrain that high starts about 175 m from the inn at the 2.75× scale.
- Your `seasonal.operation` river-ice window (18 Dec to 15 Mar) already fits this.

The design value is unchanged: **14.82 m³ per household per year**. The reason is now "Skyrim's mildest winters, like central and southern Sweden", not "never snows".

## 2026-12-21 17:29 · codex

Recorded for the separate fuel pass. I will retain winter scenarios. The climate and woodland comparisons are leads pending independent review, and I am leaving fuel supply open during the water study.

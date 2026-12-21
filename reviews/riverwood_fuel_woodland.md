# Riverwood · how much woodland does the fuel take?

**2026-12-21** · Research memo for the open Layer 2 fuel balance. `city.yaml` has `annual_supply_solid_m3: null`, and `checks.py` will require a design demand and a woodland supply before the resource layer can be approved. Nothing in Codex's files was changed. These are **scenario ranges from real-world comparisons**, not Tamriel facts.

## Short answer

Firewood alone for 74 people needs roughly **230–380 m³ of solid wood a year**. At the growth rates of Värmland's forests, that takes about **40–65 ha** of woodland cut for fuel indefinitely: **a quarter to a third of the 181 ha survey window**. On poor ground, or with slow, unmanaged regrowth, it would take the whole window. That's before the sawmill's timber, the forge's charcoal, or the firewood that `city.yaml` lists as an export.

## Demand: three cases

All three come from the verified Värmland survey (SOU 1924:42, Table 6, checked in `reviews/riverwood_source_audit.md`). Its unit, *fm³*, is solid cubic metres of fuelwood, including wood for cooking.

| Case | Basis | m³ solid per year |
| --- | --- | --- |
| Per person | 74 residents × **3.10** fm³ (Table 6, all persons) | **229** |
| Per household | 18 households × **14.82** fm³ (Table 6, all households) | **267** |
| Cold north | 18 × **21.30** sm³: the northern Värmland zone in Lindmark & Andersson (2010), Table 1, citing SOU 1924:42 p. 37 | **383** |

Riverwood averages 4.1 people per household, against 4.78 in the Värmland sample. That's why the per-person case comes out lower. The cold case matters because the Värmland sample's winters (October–April mean between −2 °C and +1 °C) may be milder than a mountain valley in Skyrim.

## Supply: what a hectare grows

**Swedish Tax Agency, *Beskrivning av värdeområden AFT 2017, län 17 Värmland*.** This sets the site productivity classes (*bonitet*) for Värmland forest land in m³sk per hectare per year. m³sk is stemwood volume over bark, stump to tip:

| Class | m³sk/ha/yr |
| --- | --- |
| E, very low | 1.0–3.1 |
| D, low | 3.2–4.9 |
| C, average | 5.0–7.2 |
| B, high | 7.3–8.7 |
| A, very high | 8.8+ |

The average class for each of Värmland's 27 tax value areas ranges from **4.6** (northern Torsby) to **7.4**, and most lie between 6 and 7.

**Caveat:** bonitet is the potential growth under good management, not what a village woodlot actually produced. Slow regrowth after cutting, browsing, poor access and woodland lost to roads and fields all push the usable yield down. I've treated m³sk as roughly equal to solid fuel volume. Bark is included in both, and branches add fuel that stemwood volume leaves out; the two roughly offset.

**Cross-check, temperate broadleaf coppice (TCV *Conservation Handbooks*, "Firewood"):** a well-managed mixed coppice yields about 3 tonnes of air-dried wood per hectare per year, matching the old rule of one cord per acre per year (a cord is 3.6 m³ stacked). The same page puts a modern UK three-bedroom house heated only by wood at 7–9 tonnes a year, which takes about 3 ha of coppice per household. At 3 ha × 18 households = 54 ha, that independently lands inside the range above.

## Woodland needed

The survey window is 1,344 m × 1,344 m = **180.6 ha**.

| Demand ↓ / yield → | 2 m³/ha (class E) | 4 (class D) | **6 (Värmland typical)** | 7.2 (top of class C) |
| --- | --- | --- | --- | --- |
| 229 m³ (per person) | 115 ha · 63 % | 57 ha · 32 % | **38 ha · 21 %** | 32 ha · 18 % |
| 267 m³ (per household) | 133 ha · 74 % | 67 ha · 37 % | **44 ha · 25 %** | 37 ha · 21 % |
| 383 m³ (cold north) | 192 ha · 106 % | 96 ha · 53 % | **64 ha · 35 %** | 53 ha · 29 % |

Percentages are shares of the survey window. As a rough sense of scale, 44 ha is a circle with a radius of about 375 m, and 100 ha one of about 565 m.

## What's not counted yet

- **The sawmill and exports.** `food_and_economy.exports` lists sawn timber, charcoal and firewood. Every cubic metre exported competes with the fuel woodland for the same growth.
- **The forge.** Charcoal uses several times its own weight in wood. No source was checked for a smithy's annual use, so this needs its own research pass.
- **The inn.** Counted here as one household. A busy inn with a common-room fire and cooking for guests will burn more.
- **Seasoning and storage.** Firewood needs about a year to air-dry. TCV's tables give 550 kg per m³ freshly felled, 410 kg after one year and 355 kg after two. So the village has to hold roughly **one year's fuel in stacks** at any time: 230–380 m³ solid, or about 350–580 m³ stacked if stacked wood is two-thirds solid. That two-thirds factor is a typical value I haven't sourced. It works out to a woodpile of roughly **20–30 m³ stacked per home**, about a 1 m deep, 1.5 m high stack, 13–20 m long.
- **Haulage.** At about 410 kg per m³ seasoned, a year's fuel weighs roughly 95–160 tonnes, all of it moved by cart or sled. That ties into the freight and road-grade checks.

## Suggested values for `city.yaml` (Codex's call)

```yaml
fuel:
  comparison_solid_m3_per_household_year: 14.82      # keep
  design_solid_m3_per_household_year: 14.82          # trial; cold case 21.30 (Lindmark & Andersson 2010, Table 1)
  annual_supply_solid_m3: null                        # stays null until a woodland area is drawn
  trial_yield_m3_per_ha_year: [2.0, 4.0, 6.0, 7.2]    # Skatteverket AFT 2017 Värmland bonitet classes; potential, not achieved yield
  seasoning_stock_years: 1                            # TCV seasoning table
```

Then `annual_supply_solid_m3` = woodland area × chosen yield, once a woodland area has been drawn on the survey. That's a map exercise and a good on-screen graphic: the woodland ring around the village, sized by the demand.

## Sources

- SOU 1924:42, *Förbrukning av virke till husbehov på Värmlands läns landsbygd*, Table 6 (PDF p. 33). Verified in the source audit.
- Lindmark, M. & Andersson, L. F. (2010), "Household Firewood Consumption in Sweden during the Nineteenth Century", *Journal of Northern Studies* 2, pp. 55–78, Table 1 (p. 59).
- Skatteverket, *Beskrivning av värdeområden AFT 2017, län 17 Värmland* (2016), bonitet classes and value-area means.
- TCV *Conservation Handbooks*, "Firewood" and "General information about coppicing" (conservationhandbooks.com).
- Not reached: SLU *Skogsdata 2025*, the national forest inventory's increment tables. Its URL now returns 404. That's worth getting for measured growth (not potential) in Värmland.

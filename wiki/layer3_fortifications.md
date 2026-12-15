# Layer 3 · Fortifications, Engineered Retaining Terraces, Gates, Glacis & Growth Rings

**December 15, 2026** · [Interactive Layer 3 Fortifications Atlas](../pipeline/urban/Whiterun-Layer3-Fortifications.html) · [Fortification Spec & Script Cues](../state/layer3_fortifications.json) · [Generator](../tools/build_layer3_fortifications.py)

Built strictly on top of frozen [Layer 1 Bare Expanded Land Base](layer1_base.md) (`1.20 m/su`, strict `1:1:1` proportionality) and [Layer 2 v2.1 Water, Sewers & Waste](layer2_hydrology.md)—still **zero ordinary houses or streets**. Every bastion tower, curtain wall sector, gate elevation, and 4E 201 rubble/stockade marker is locked directly to Skyrim SE's surveyed `inventory.json` worldspace.

## Key Engineering & Historical Proofs

* **The Human-Scale Fortification Rule (`5.54×` Hill, `1.0×` Wall Height):** While Whiterun's hillside footprint (`44.7 ha` walled core inside `87.6 ha` total 4-ring footprint) and stone curtain perimeter (`523 m → 2,897 m / 2.90 km`, matching medieval Carcassonne's `3.0 km`) scale uniformly by `5.543×`, **wall heights stay grounded at human medieval `8.5–11.0 m`** (`2.6–3.2 m` rubble-core ashlar) and gate widths stay true ox-cart clearance (`4.4–5.2 m`)—preventing absurd `50 m` anime walls!
* **4 Concentric Historic Growth Rings (`87.6 ha` Total):**
  * **Ring 1 · Cloud District Citadel (`6.5 ha`, `+144–214 m`):** First Era summit crag behind sheer `30–48°` cliffs and the single removable **High Bridge (`G7`)** choke point, housing the `15,000 m³` C1 siege cistern beneath its forecourt.
  * **Ring 2 · Wind District Noble Plateau (`23.1 ha`, `+96–136 m`):** Second Era expansion sealed south by the **`8 m` Plains–Wind Stone Divider Wall** (doubling as an urban fire-wall) + **`45 m` Gildergreen water plaza firebreak**.
  * **Ring 3 · Plains Commercial Core (`15.2 ha`, `+52–88 m`):** Third Era `2,897 m` stone curtain wall, **9 surveyed stone bastions (`T1–T9`, `120–165 m` optimal longbow spacing)**, barred waterfall grates, and a strictly enforced **`40 m` cleared defensive glacis**.
  * **Ring 4 · Extramural Lower Town, Stables & River Strip (`42.6 ha`, `+4–38 m`):** Fourth Era suburban spillover protected by a **`2,549 m` earthen bank, dry ditch & timber palisade**, **3 Highway Toll Bars (`TB-W/S/E`)**, and **granite giant-breaker boulder bollards**.
* **Engineered Cut-and-Fill Retaining Terraces (Solving the `49.5%` Steep Bluff):** Six battered ashlar retaining walls (`RT-1..6`, **`2,456 m`** total, `3.5–12.0 m` tall with frost weep-holes every `4 m` for `-15°C` Nordic freeze-thaw) rescue **`+11.1 ha`** of steep `>18°` cliffside (`23.7 → 34.8 ha` buildable inside walls = **`+46.8%` gain**) while quarrying **`~215,000 m³`** of granite right on site to build the walls!
* **4-Stage Western Barbican, Chain-Winch Drawbridge Moat & Neglected Outer Bailey (`7.87 ha`, `568 m` gauntlet):** Anchored directly to all 94 surveyed wall, bridge, hoarding, and watchtower meshes west of Main Gate `#1` (`inventory.json`), this concentric bent-entrance fortress forces attackers through four sequential traps before touching Main Gate `G1`:
  1. **`B1` · Tar-Trap Outer Gatehouse (`WRWallGateTarTrap01`, `(5.3, 110.0)`):** Vaulted stone breastwork with overhead boiling-pitch trap, barred drainage arch, and timber catwalk to `WT-1`.
  2. **`B2` · Lower Wooden Ravine Bridge (`WRWoodBridge01`, `(-8.8, 224.4)`):** Replaceable/burnable timber span across the Western Ravine Stream under fire from the middle breastwork wall & `WT-3`.
  3. **`B3` · Chain-Winch Drawbridge Gatehouse & Barred Ravine Moat (`WRDrawBridge01`, `(115.3, 256.8)`):** `12 m` timber drawbridge lifted in 45 seconds by twin overhead chains above a stone-lined ravine moat with a **barred iron water-grate culvert** (passing Layer 2's Western Ravine Stream) and **4 flanking arrow-slits (embrasures)** raking the deck.
  4. **`B5` · Upper Barbican Killing Courtyard (`(126, 152)`):** Double 90° turn (south then east) across a cobbled apron exposed on three sides to `G1`, `T1`, and the middle hoarding parapet—making battering-ram runs impossible.
  * **4E 201 Neglect & Civil War Refit (`B4` · `(164.6, 287.8)` + `WT-1..4`):** Centuries of peace let the outer bailey stone parapets crumble (`WRWallTowerRubbled01`, `WRWallStrRubbled01Free`) while the inner curtain stayed intact; in 4E 201 Balgruuf's garrison hastily crowned the ruins with elevated timber hoardings, spiked catwalks (`WRScafStr*`), and 4 wooden stilt watchtowers (`WT-1..4`).
* **Activated South Freight Gate (`G2`):** User-locked Decision 1.a activates the canonical South Wall Bastion for Honningbrew mead drays, river timber carts, bulk grain, and pre-dawn gong-farmers—keeping heavy freight off the tight Western Barbican hairpins!
* **4E 201 Maintenance Audit (`135` Surveyed Rubble Pieces · `20` Emergency Stockades):** Explains why Whiterun's outer western curtain visibly crumbles in 4E 201—centuries of peace led to deferred masonry maintenance until the Dragon Crisis & Civil War forced overnight timber stockades and outer wooden watchtowers.

## Rebuild Locally

```powershell
python tools/build_layer3_fortifications.py
```

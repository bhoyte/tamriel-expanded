# Layer 4A · 26 Landmark District Anchors, 12 Living Wards & Emergent Street Skeleton

**December 15, 2026** · [Interactive Layer 4A District Anchors Atlas](../pipeline/urban/Whiterun-Layer4A-District-Anchors.html) · [26-Anchor Spec & Script Cues](../state/layer4a_anchors.json) · [Generator](../tools/build_layer4a_anchors.py)

Breaks out of the **"vanilla diorama scaling trap"**: instead of floating 26 lonely game cottages across an enlarged `44.7 ha` hill and drawing abstract lines over empty dirt, every single one of Whiterun's **26 canonical landmarks (`#1–#26`)** becomes a **Formal Civic/Guild Complex** or **Informal Neighborhood Anchor** placed where Layer 1–3 topography, waterwheels, shadow cliffs, gates, and Elder Scrolls lore actually make sense—and the **organic urban street skeleton** emerges naturally between them! Synced directly to the unified **`DATUM_SU = 0.0`** vertical datum and **Layer 3's graded 16-bit DEM** (`0.0 m` Z-drift across all `26` anchors & `6` extramural anchors; `0.0 m` XY match on placed landmarks `#5–#10`, verified via `tools/check_layer_coherence.py`).

## The 3-Tier Anchor Method (All 26 Landmarks Preserved)

* **Tier A · 8 Immovable Iconic Silhouette Anchors (`0 m` shift — instant 2-second recognition):**
  * `#26` **Dragonsreach** (Royal Citadel Complex + `C1` `15,000 m³` Cistern + `HOIST-1`), `#14` **Gildergreen Tree & Plaza** (`45 m` Firebreak & Geothermal Heart), `#18` **Jorrvaskr** (Companions' Martial Compound & Tiltyard), `#19` **Skyforge & Underforge** (Cliff Forge w/ `HOIST-2`), `#1` **City Gates & Western Barbican (`G1`)**, `#5` **Marketplace** (`48×36 m` Grand Stepped Square), `#15` **Temple of Kynareth** (Cathedral-Infirmary & Herb Cloister), and `#17` **Shrine of Talos** (Public Forum).
* **Tier B · 14 Evolved District Anchors (tightened onto real streets, plazas & waterwheels):**
  * `#13` **Warmaiden's** shifted `~28 m` directly onto Layer 2's **`1.4 kW` Western Forge Canal** to anchor the entire Smiths' & Wheelwrights' Row.
  * `#10` **Belethor's** (West Covered Arcade), `#8` **Arcadia's** (South Apothecary Corner), and `#6` **Bannered Mare** (East Grand Coaching Inn) pulled snugly onto **Market Square (`#5`)** to form a real medieval commercial ring.
  * `#20` **House Gray-Mane** & `#24` **Clan Battle-Born** evolve into rival walled patrician estates facing each other across the Wind District Avenue.
  * `#23` **Carlotta Valentia's** anchors the top of **`G4` West Tier Ramp** (the ONLY wheeled Plains→Wind ramp for her market produce cart!).
  * `#2` **West Guard Barracks**, `#3` **Drunken Huntsman** (Outfitters' Row), `#12` **Breezehome** (Flagship Burgage Row), `#7` **East Barracks (`G6`)**, `#21` **Uthgerd's**, `#22` **Amren's**, and `#16` **Heimskr's** anchor their surrounding street blocks.
* **Tier C · 4 Strategic Lore-Faithful Repositionings & Recategorizations:**
  * `#25` **Hall of the Dead** → shifted onto Layer 1's permanently-shaded **North Shadow Cliff** (natural cold-trap for `~380` burials/yr!) and linked via a dedicated **Arkay Funeral Procession Lane (`PD-3`)** out **East Postern `G3`** to the **Extramural Barrow-Field (`EX-6`)**—zero corpses carried through Market Square!
  * `#4` **Severio Pelagia's House** → recategorized from isolated urban farmhouse into **Pelagia's Urban Townhouse & Grain Factor's Counting-House** fronting the Market–`G4` Avenue (paired with his working estate at `EX-3` Pelagia Farm outside!).
  * `#9` **Ysolda's House** → anchors the **South Freight Gate (`G2`) Caravan-Broker Plaza**, right where Honningbrew, Riverwood & Khajiit trade wagons actually arrive!
  * `#11` **Olava the Feeble's House** → anchors the quiet, sunlit **SW Weavers' & Elders' Terrace** on Layer 1's warmest south-facing winter-sun shelf.

## 12 Functional Urban Wards (`8,000` Inner + `2,000` Extramural = `10,000` Residents)

`D1` Cloud Citadel (`250`) · `D2` Sacred Gildergreen (`350`) · `D3` Companions' Spur (`300`) · `D4` Wind Patrician Estates (`1,550`) · `D5` North Shadow Crypts (`50`) · `D6` Gate Garrison & Smiths' Row (`950`) · `D7` Plains Merchant-Artisan & Sun-Terrace (`2,150`) · `D8` Grand Market & Inns (`1,500`) · `D9` South Freight & Broker Ward (`900`) · **`D10` Stables Caravanserai & Khajiit Meadow (`750`)** · **`D11` Southbridge Teamsters' Suburb (`850`)** · **`D12` Barrows, Mill Valley & Downstream Shambles (`400`)**.

## Rebuild Locally

```powershell
python tools/build_layer4a_anchors.py
```

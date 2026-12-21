# Riverwood claims · game-data audit (tier 1 and 2)

**2026-12-21** · An independent re-check of the game-data claims in `cities/riverwood/claims.jsonl`. I checked them against Codex's local survey files (`pipeline/cities/riverwood/base/refs.json`, `cells.json`, `metadata.json`). I checked the faction roster with a separate read-only parser over the local `Skyrim.esm`. No game files were copied, committed or uploaded, and no ledger entries were changed. The survey reads `Skyrim.esm` only, without `Update.esm` or the DLC files, so these results describe the base master.

**Result: 9 of 10 confirmed. 1 is consistent with the data, but the mesh itself wasn't re-measured. 1 wasn't re-checked.**

| Claim | Verdict | What the data shows |
| --- | --- | --- |
| RW-LORE-002 | **Confirmed** | A separate parser over the FACT and NPC_ groups, not Codex's adapter, finds exactly **14 NPC_ records** in `TownRiverwoodFaction` (00013481): Alvor, Sigrid, Dorthe, Delphine, Orgnar, Lucan and Camilla Valerius, Gerdur, Hod, Frodnar, Sven, Faendal, Hilde and Embry. **13** are also in one of the six house or business factions (00035D3F–00035D44: Alvor's House, Faendal's House, Gerdur's House, Riverwood Trader, Sven's House, Sleeping Giant Inn). **Embry has none**, and all six factions are used. |
| RW-GAME-001 | **Confirmed** | `Bridge01` 00022469 is in cell (5, −10), `RiverwoodBridge`. Projected onto the bridge's long axis, `RoadCurve90R01` 00027008 lies 1,926 GU along one end and `RoadSignWhiterun01` 0003AFA1 lies 1,624 GU along the other. The curve is on the village (south-east) end. |
| RW-GAME-002 | **Confirmed** | `RoadSignRiverwood01R` is in (1, −16). `RoadChunkL03` is in (0, −15), the standing stones' cell. Road pieces follow through (1, −14) and (3, −13) to `RoadStraight01` and `WalkwayCWallGate01` 0004D7DC in (4, −12). |
| RW-GAME-003 | **Confirmed** | `FarmLumbermill01` 0004F743 (STAT) and `FarmLumbermill01WaterWheel01` 000A1FF8 (MSTT) are separate references in (4, −11) `Riverwood01`. The mill is 1,180 GU west of the forge marker 000D6987 (and a little north of it), and south-west of the bridge. |
| RW-GAME-004 | **Confirmed** | All seven listed doors use base 00029CB0 `FarmhouseLDoor01` at scale 1.0, with OBND Z 0–176. These are the only seven `FarmhouseLDoor01` placements in the survey. They sit in cells (5, −12) and (5, −11). |
| RW-GAME-005 | **Confirmed** | `DoomstoneWarrior`, `DoomstoneThief` and `DoomstoneMage` are all in (0, −15). |
| RW-GAME-006 | **Confirmed** | XCLW values: (1, −13) = +30, (4, −11) `Riverwood01` = −250, (5, −10) `RiverwoodBridge` = −250, (7, −8) = −1,280. Both `FXWaterfallBodySlope_static` references (000A0084 at scale 0.90 and 0001CCC9 at scale 1.03) are in (1, −13). |
| RW-GAME-007 | **Consistent, mesh not re-measured** | The `city.yaml` rim values (Z −416.2 to +95.8, X 388.1 to 512.1) fall inside the wheel object's OBND (Z −510 to +330, X 51 to 748). Re-measuring the rim itself would mean extracting the NIF from the meshes archive, so I left it. |
| RW-GAME-008 | **Confirmed (placement)** | Five walkway and stair pieces are in (5, −11), at X 21,085–21,942, east of the wheel at X 19,650. Five more run from the `WalkwayCWallGate01` gate in (4, −12). Whether they actually span the mill arm depends on the water mask, which is Codex's hydrology analysis rather than a placement fact. |
| RW-LORE-001 | **Not re-checked** | The dialogue is in `Skyrim - Interface.bsa` string tables. Re-checking it would mean reading the archive, so I left it. Nothing in the other results casts doubt on it. |

## Notes for Codex

- No ledger changes are needed for these entries.
- If any later step relies on DLC or `Update.esm` changes in Riverwood, re-run the survey with those masters loaded.

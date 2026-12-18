# Layer 4 · Physical Assets & Urban Architecture (Fab-First Step-by-Step Build)

**December 16, 2026** · [Interactive Layer 4 Workbench](../pipeline/urban/Whiterun-Layer4-Conveyance.html) · [Asset Library & Owned Fab Packs](../state/asset_library.json) · [Layer 4 Manifest](../state/layer4_conveyance.json) · [Generator](../tools/build_layer4_conveyance.py)

## Placed Physical Assets (`11` Placed · `D8` Grand Market + `D9` South Freight Gate **`100%` Complete** · `68` Structures · `480` HH / `2,400` Res · `5` Inter-District Seams · `0` Lint Issues)

> **Full-Stack Pop-Up Book Linter (`python tools/check_layer_coherence.py`):** Verifies **`0` issues across Layers 1 → 2 → 3 → Addendum 4A → 4** (`0.004 m` L3↔L4 DEM parity, `19/19` Layer 2 standpipes @ `0.66–3.44 bar` with `0.0 m` ground drift, `10/10` vaulted sewers strictly underground, `26/26` Layer 4A anchors + `6/6` extramural anchors synced to `DATUM_SU = 0.0` and `0.0 m` XY match on all `6` placed landmarks `#5–#10`, `68/68` structures with `0` Z-drifts & `0` 2D overlaps, `82.9 m` max water walk).
>
> **Turnkey `D8` Vertical-Slice Export Kit (`pipeline/urban/ue5-d8-vertical-slice/`):** Cropped 16-bit UE5 heightmap tile (`240×210 px` = `288×252 m`), complete **101-actor UE5/Blender cm Transform CSV**, and **1-click Blender Blockout Importer**.

| # | Asset ID | Anchor | True-Scale Footprint & Details | Owned Fab Kitbash Recipe |
| :---: | :--- | :--- | :--- | :--- |
| **01** | **`WR_MKT_01_GreatConduitWell`** | `#5` Market Center (`SP-06`) | `8.4 m Ø` 2-step podium, `3.2 m Ø` curb, 4 bronze spouts (`80k L/d`), iron fire-bucket hatch, oak measure beam & `25,000 L` underground vault (`[57260, 17220, 7850]`) | `Medieval Fantasy City Kit` + `Sewers Modular Kit` (LAYA DESIGN) |
| **02** | **`WR_MKT_02_MarketStalls_Cluster`** | `#5` Market Quadrants | **`36` permanent daily stalls** (`4 × 9` guild quadrants, `3.2 × 2.2 × 2.7 m`, `115.2 m` counter frontage) + **`12` Loredas Market-Day cobble sockets (`48` peak)** + **`12` heated inner winter stalls** around `18 m Ø` Well apron & 4 open cardinal axes (`12.8 m` N Water-Stair sightline) | `100%` `Medieval Fantasy City Kit` (on disk `1.13 GB`) w/ 4 cloth awning Material Instances |
| **03** | **`WR_MKT_03_MunicipalAmenities_Ring`** | `#5` Market North & South Civic Edges | **6 Municipal Infrastructure Structures** placed BEFORE private shops: **`MKT-WEIGH`** (`14×10×9.5 m`), **`MKT-HALL`** (`26×13×8.5 m`), **`MKT-LATRINE`** (`10×6×4.2 m`), **`MKT-VAULTS-W/E`** (`6` arched Cold/Ice/Fire Vaults carved into shifted `RT-2`), and **`MKT-SERVICE`** (`34×15 m` `YD-MKT`) | `Medieval Fantasy City Kit` + `Sewers Modular Kit` (LAYA DESIGN) |
| **04** | **`WR_MKT_04_MarketArcades_WestEast`** | `#5` Market Flanks (`#10`, `#8`, `#6`) | **13 Commercial Structures (`22` HH · `~110` Res) + 2 `4.5 m` Rear Service Mews (`MEWS-W/E`) + Continuous `3.0 m` Covered Timber Arcades + Stone Fire Party-Walls:** West row (`+78.4 m`: `#10` Belethor's modest 1-bay shop + Master Baker w/ `SP-06W`, Draper, Cordwainer, Chandler, Tinker); stepped `+2.2 m` East Terrace (`+80.6 m`: `#8` Arcadia's modest 1-bay cross-gable shop + `#6` Bannered Mare working coaching inn + rear brewhouse/6-stall stable w/ `SP-06E` + Scribe, Barber-Surgeon, Cooper, Cheesemonger). | `Medieval Fantasy City Kit` + `Sewers Modular Kit` |
| **05** | **`WR_MKT_05_NorthGuildTerrace_WaterStair`** | `D8` North Shelf (`+84.5 m` → `G5`) | **7 Civic & 3-Story Residential Blocks (`78` HH · `~390` Res) + `12.8 m` Central Water-Stair (`WS-01`):** `7.6 m` granite stair flanked by twin `1.4 m` `+4°C` cascades to `G5`, **Whiterun Merchants' Guildhall**, **Zenithar Shrine & `SP-06N` Fountain** (`1.55 bar`), **5** 3-story burgage/courtyard blocks, `4.0 m` `RT-2` overlook walk & `4.5 m` `RT-3` military fire-walk. | `Medieval Fantasy City Kit` + `Abandoned Temple` + `Sewers Modular Kit` |
| **06** | **`WR_MKT_06_EastCurtainQuarter_GuardBarracks`** | `D8` East Wedge (`#7` @ `G6`) | **10 Military, Trade, Utility & Workers' Courtyard Blocks (`104` HH · `~520` Res):** **`#7` East Guard Barracks & Muster Yard** (`+84.5 m` @ `G6`, 32-guard watch), unobstructed **`6.0 m` East Pomerium** military/funeral lane, **Overflow Caravan Livery**, **Furrier Loft**, **Rusty Tankard**, **`SP-07` Standpipe Plaza** (`2.03 bar`), **`ASH-1` Covered Dry Ash-House** at `G3`, and **5** 3-story courtyard blocks. | `Medieval Fantasy City Kit` + `Fantasy Forest Village Kit` + `Sewers Modular Kit` |
| **07** | **`WR_MKT_07_SouthWholesale_FreightTerrace`** | `D8` South Wholesale (`+70.5 m` → `D9`) | **8 Wholesale, Workshop & Over-Storage Blocks (`84` HH · `~420` Res) + Paved `6.5 m` Freight Ramp Avenue (`AVE-SOUTH @ 6.4%`):** **Municipal Bulk Grain & Flour Granary**, `+9°C` **Bonded Mead Cellar**, **Tundra Wool-Staple**, **Cartwright/Handcart Depot**, **4** 3-story `RT-1` rows, **`4.5 m` `STAIR-S1`**, **`SP-06S`** (`2.89 bar`) & **`MH-SEWC`**. | `Medieval Fantasy City Kit` + `Sewers Modular Kit` |
| **08** | **`WR_MKT_08_D8_Streets_WestStitch_VerticalSlice`** | `D8` Full Stitch & Organic Street Network | **West `D7`-Edge Stitch (`W-STITCH-S/N`, `12` HH · `~60` Res → exact `300` HH / `1,500` Res!) + Organic Negative-Space Streets (`AVE-WEST` `6.5 m`, `LANE-EAST-APPROACH` `6.0 m`, `VENNEL-G3-SP07` `4.2 m`, `VENNEL-NORTH-GUILD` `4.0 m`) + `14` Iron Street Braziers + `3` Notice Boards + Turnkey UE5/Blender Vertical-Slice Export Pack!** | All 4 Owned Fab Packs (`101`-actor CSV + Blender importer) |
| **09** | **`WR_D9_01_SouthGateFreightHub_Ysolda`** | `D9` South Freight Gate (`G2` · `#9` Ysolda) | **8 Civic, Trade & Logistics Blocks (`24` HH · `120` Res) + Paved `6.5 m` `AVE-G2-SOUTH` (`5.9%`) + `FLUME-D9` Water-Gate + `6.0 m` SE Pomerium (`G2 → G3`):** **`G2` Customs House & Axle-Weighbridge**, **`#9` Ysolda's honest `11×10 m` single-bay corner house** overlooking `PLZ-G2`, **Caravan Factors' Exchange**, **The Axle & Oat** teamsters' hostel, **4-Oxen Unhitching Pen** (`SP-09S` `3.44 bar`), **Municipal Transshipment Shed**, **Honningbrew Barrel Cooperage**, **G2 Gate Latrines** (`→ SEW-D9-W`), and `6` braziers. | `Medieval Fantasy City Kit` + `Fantasy Forest Village Kit` + `Sewers Modular Kit` |
| **10** | **`WR_D9_02_TeamstersQuarter_ResidentialBlocks`** | `D9` Residential Benches (`+70.5 / +65.0 m`) | **7 Three-Story Timber-over-Stone Teamster & Porter Courtyard Rows (`156` HH · `780` Res → exact `D9 = 180` HH / `900` Res · `D8 + D9 = 480` HH / `2,400` Res!):** NW/NE upper bench (`+70.5 m` below `RT-1` w/ `SP-09E` `2.89 bar`) and W/E lower freight-ring rows (`+65.0 m`), fire party-walls, and `82.9 m` max walk to water across all `68` structures! | `Medieval Fantasy City Kit` + `Sewers Modular Kit` |
| **11** | **`WR_D8D9_CivicLife_And_InterDistrict_Seams`** | `D8 + D9` Daily Life & All `5` Neighbor Borders (`D7/D2/D3/D12/D11`) | **6 Daily-Life Utilities (`D9-LAVOIR` Geothermal Wash-House on `FLUME-D9`, `D9-BAKEHOUSE` communal ovens, `D9-FARRIER` ox-shoeing forge, `D9-FUELYARD` cordwood depot, `MID-G2` manure/ash back-haul dock, `D9-SHRINE` Wayfarers' Arch + Hiring Board) + `2` Arched Flume Bridges (`BR-D9-N/S`) + West `RT-1` Stair (`STAIR-D9-W`) + `6` Fire-Hook Stations (`FH-01..06`) + All `5` Inter-District Seams (`SEAM-D9-D7`, `SEAM-N-D7`, `SEAM-G5`, `SEAM-G6`, `SEAM-G3` Dawn Wash-Down Apron & `SEAM-G2` Queue Bulb)!** | `Medieval Fantasy City Kit` + `Sewers Modular Kit` + `Fantasy Forest Village Kit` + `Abandoned Temple` + `Modular Legendary Forge` |

## Rebuild & Lint Locally

```powershell
python tools/build_layer3_fortifications.py
python tools/build_layer2_hydrology.py
python tools/build_layer4a_anchors.py
python tools/build_asset_02_stalls.py
python tools/build_asset_03_market_amenities.py
python tools/build_asset_04_market_arcades.py
python tools/build_asset_05_north_guild_terrace.py
python tools/build_asset_06_east_curtain_quarter.py
python tools/build_asset_07_south_wholesale.py
python tools/build_asset_08_d8_complete_slice.py
python tools/build_asset_09_d9_south_gate_ward.py
python tools/build_asset_11_civic_life_seams.py
python tools/build_layer4_conveyance.py
python tools/check_layer_coherence.py
```

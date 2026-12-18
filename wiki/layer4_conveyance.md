# Layer 4 · Physical Assets & Urban Architecture (Fab-First Step-by-Step Build)

**December 16, 2026** · [Interactive Layer 4 Workbench](../pipeline/urban/Whiterun-Layer4-Conveyance.html) · [Asset Library & Owned Fab Packs](../state/asset_library.json) · [Layer 4 Manifest](../state/layer4_conveyance.json) · [Generator](../tools/build_layer4_conveyance.py)

## Placed Physical Assets (`8` Placed · `D8` Grand Market District **`100%` Complete** · `300` HH / `1,500` Res)

> **Turnkey Functional Vertical-Slice Export Kit (`pipeline/urban/ue5-d8-vertical-slice/`):** Includes cropped 16-bit UE5 heightmap tile (`Whiterun_D8_Heightmap_16bit_Cropped.png`, `240×210 px` = `288×252 m`), complete **101-actor UE5/Blender cm Transform CSV** (`Whiterun_D8_AllAssets_UE5_Transforms.csv`), **1-click Blender Blockout Importer** (`Whiterun_D8_Blender_Blockout_Importer.py`), and live engineering audit (`max 81.1 m` walk to water across all `47` structures, `6` Layer 2 cisterns, `6` vaulted sewers, `20` stone firewalls, `6.0 m` East Pomerium).

| # | Asset ID | Anchor | True-Scale Footprint & Details | Owned Fab Kitbash Recipe |
| :---: | :--- | :--- | :--- | :--- |
| **01** | **`WR_MKT_01_GreatConduitWell`** | `#5` Market Center (`SP-06`) | `8.4 m Ø` 2-step podium, `3.2 m Ø` curb, 4 bronze spouts (`80k L/d`), iron fire-bucket hatch, oak measure beam & `25,000 L` underground vault (`[57260, 17220, 7650]`) | `Medieval Fantasy City Kit` + `Sewers Modular Kit` (LAYA DESIGN) |
| **02** | **`WR_MKT_02_MarketStalls_Cluster`** | `#5` Market Quadrants | **`36` permanent daily stalls** (`4 × 9` guild quadrants, `3.2 × 2.2 × 2.7 m`, `115.2 m` counter frontage) + **`12` Loredas Market-Day cobble sockets (`48` peak)** + **`12` heated inner winter stalls** around `18 m Ø` Well apron & 4 open cardinal axes (`12.8 m` N Water-Stair sightline) | `100%` `Medieval Fantasy City Kit` (on disk `1.13 GB`) w/ 4 cloth awning Material Instances (NW Blue Produce, NE Burgundy Wool/Jewelry, SW Ochre Meats/Cheese, SE Forest Housewares) |
| **03** | **`WR_MKT_03_MunicipalAmenities_Ring`** | `#5` Market North & South Civic Edges | **6 Municipal Infrastructure Structures** placed BEFORE private shops: **`MKT-WEIGH`** (`14×10×9.5 m` Weigh-House/Watch/Fire-Bell), **`MKT-HALL`** (`26×13×8.5 m` Covered Winter Market Hall w/ `18–22` indoor stalls & awning loft), **`MKT-LATRINE`** (`10×6×4.2 m` Well-flushed SE Latrines), **`MKT-VAULTS-W/E`** (`6` arched Cold/Ice/Fire Vaults carved into shifted `RT-2` north scarp), and **`MKT-SERVICE`** (`34×15 m` `YD-MKT` Cart/Hitching/Compost Compound) | `Medieval Fantasy City Kit` + `Sewers Modular Kit` (LAYA DESIGN) |
| **04** | **`WR_MKT_04_MarketArcades_WestEast`** | `#5` Market Flanks (Places `#10`, `#8` & `#6` honestly!) | **13 Commercial Structures (`22` HH · `~110` Res) + 2 `4.5 m` Rear Service Mews (`MEWS-W/E`) + Continuous `3.0 m` Covered Timber Arcades + Stone Fire Party-Walls:** West row (`+78.4 m`: `#10` Belethor's modest 1-bay 4-dormer shop w/ Sigurd's woodlot + Master Baker w/ `SP-06W` cistern, Draper, Cordwainer, Chandler, Tinker); stepped `+2.2 m` East Stone Terrace (`+80.6 m` w/ 3 granite stairs: `#8` Arcadia's modest 1-bay cross-gable shop w/ walled herb garden + `#6` Bannered Mare working coaching inn + rear brewhouse/6-stall stable courtyard w/ `SP-06E` + Scribe, Barber-Surgeon, Cooper, Cheesemonger). | `Medieval Fantasy City Kit` + `Sewers Modular Kit` |
| **05** | **`WR_MKT_05_NorthGuildTerrace_WaterStair`** | `D8` North Shelf (`+84.5 m` atop `RT-2` → `G5`) | **7 Civic & 3-Story Residential Blocks (`78` HH · `~390` Res) + `12.8 m` Central Water-Stair (`WS-01`):** `7.6 m` granite stair flanked by twin `1.4 m` `+4°C` cascades to `G5`, **Whiterun Merchants' Guildhall**, **Zenithar Shrine & `SP-06N` Fountain** (`1.52 bar`), **5** 3-story burgage/courtyard blocks, `4.0 m` `RT-2` overlook walk & `4.5 m` `RT-3` military fire-walk. | `Medieval Fantasy City Kit` + `Abandoned Temple` + `Sewers Modular Kit` |
| **06** | **`WR_MKT_06_EastCurtainQuarter_GuardBarracks`** | `D8` East Wedge (`MEWS-E` → East Wall · Places `#7` @ `G6`) | **10 Military, Trade, Utility & Workers' Courtyard Blocks (`104` HH · `~520` Res):** **`#7` East Guard Barracks & Muster Yard** (`+84.5 m` @ `G6`, 32-guard watch), unobstructed **`6.0 m` East Pomerium** military/funeral lane, **Overflow Caravan Livery**, **Furrier Loft**, **Rusty Tankard** porters' alehouse, **`SP-07` Standpipe Plaza** (`1.90 bar`), **`ASH-1` Covered Dry Ash-House** at `G3`, and **5** 3-story courtyard blocks. | `Medieval Fantasy City Kit` + `Fantasy Forest Village Kit` + `Sewers Modular Kit` |
| **07** | **`WR_MKT_07_SouthWholesale_FreightTerrace`** | `D8` South Wholesale Belt (`+70.5 m` above `RT-1` → `D9`/`G2`) | **8 Wholesale, Workshop & Over-Storage Blocks (`84` HH · `~420` Res) + Paved `6.5 m` Freight Ramp Avenue (`AVE-SOUTH @ 6.4%`):** **Municipal Bulk Grain & Flour Granary**, `+9°C` **Bonded Mead Cellar**, **Tundra Wool-Staple**, **Cartwright/Handcart Depot**, **4** 3-story `RT-1` rows, **`4.5 m` `STAIR-S1`**, **`SP-06S`** (`2.89 bar`) & **`MH-SEWC`**. | `Medieval Fantasy City Kit` + `Sewers Modular Kit` |
| **08** | **`WR_MKT_08_D8_Streets_WestStitch_VerticalSlice`** | `D8` Full Stitch & Organic Street Network | **West `D7`-Edge Stitch (`W-STITCH-S/N`, `12` HH · `~60` Res → exact `300` HH / `1,500` Res!) + Organic Negative-Space Streets (`AVE-WEST` `6.5 m`, `LANE-EAST-APPROACH` `6.0 m`, `VENNEL-G3-SP07` `4.2 m`, `VENNEL-NORTH-GUILD` `4.0 m`) + `14` Iron Street Braziers + `3` Notice Boards + Turnkey UE5/Blender Vertical-Slice Export Pack!** | All 4 Owned Fab Packs (`101`-actor CSV + Blender importer) |

## Rebuild Locally

```powershell
python tools/build_layer2_hydrology.py
python tools/build_layer3_fortifications.py
python tools/build_asset_02_stalls.py
python tools/build_asset_03_market_amenities.py
python tools/build_asset_04_market_arcades.py
python tools/build_asset_05_north_guild_terrace.py
python tools/build_asset_06_east_curtain_quarter.py
python tools/build_asset_07_south_wholesale.py
python tools/build_asset_08_d8_complete_slice.py
python tools/build_layer4_conveyance.py
```

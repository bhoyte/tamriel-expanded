# Whiterun 10,000 · 2D Master Floorplan (v0.1)

**December 14, 2026** · [Interactive Multi-Layer 2D Master Floorplan](../pipeline/urban/Whiterun-Masterplan.html) · [Masterplan Spec](../state/masterplan.json) · [Generator](../tools/build_masterplan_map.py)

**"Lore is the brick, science and engineering is the mortar."**

After reviewing the Unreal `GateToMarket` transfer and Blender `Craft05` builds, the director reset the planning workflow to establish a **true-to-geography, multi-layer 2D architectural floorplan first** before any further 3D city production. Every layer doubles as an animated documentary overlay (primetime History/Travel Channel edu-tainment + 9:16 short-form hooks) and the exact spatial blueprint for future selective 3D/UE5 sets.

## Locked Foundations (v0.1)

* **Scale & Datum:** `1.20 m` per survey unit horizontally (**45.1 ha walled core**, directly comparable to medieval Tallinn's ~42 ha) and `0.52 m` vertically (+80 m rise from Stables to Dragonsreach Court; +55 m inside the walls; ~3.3% average / 7.5% peak approach climb). All everyday fittings and burgage rows remain at true `1×` human scale (`2.08 m` doors, `0.17 m` stair risers, `5.5–7.5 m` shopfront frontages).
* **Population Target (10,000 Urban):** ~**6,800 inside the main stone walls** (Cloud ~300, Wind ~2,200, Plains ~4,300) + ~**3,200 in the Extramural Lower Town / Stables / White River Strip** (~32.5 ha), supported by an off-map Whiterun Hold rural hinterland of ~65,000 (~120 km²). Parcel capacity verification occurs in Layer 6.
* **All 26 Canonical Landmarks Preserved:** Every landmark (#1–#26) stays registered on the map and acts as a story anchor.

## Locked Layers (1–4)

1. **Layer 1 · Environment, Microclimate & 4-Season / Holiday Pulse:** Prevailing **WNW → ESE** tundra wind keeps Cloud/Wind upwind of Plains smoke, powers the 3 canonical ridge windmills, and pushes noxious industries strictly SE/downstream. Warm south/SW terraces melt first; the permanently shaded north crag belt behind Dragonsreach & Hall of the Dead (#25) houses municipal icehouses, cold cellars, and rock-cut catacombs. Four full seasonal & holiday map states (*Summer / Midyear Fair*, *Autumn / Hearthfire Harvest*, *Winter / New Life Lantern Spine & Snowdrifts*, *Spring / First Seed Compost Run*).
2. **Layer 2 · Unified Artesian Watershed & Sanitation:** A pressurized, lightly geothermal **artesian fault spring** (`~32 L/s`, `+82 m` head) beneath Dragonsreach feeds vaulted 30-day siege cisterns, sealed clean potable conduits to 9 ward standpipes (`120 m` walk radius), the **Gildergreen warm-water root microclimate**, and twin open surface cascades (Central Civic + Western Smiths'/Drawbridge Moat). Greywater culverts and pre-dawn night-soil carts exit strictly south/southeast to downwind composting beds fertilizing surrounding farms.
3. **Layer 3 · Defensive Rings, Gates & Glacis:** Four concentric rings (Cloud Citadel, Wind Plateau, Plains Core, Extramural Lower Town). Ring 4 is protected by an outer earthen bank, dry ditch, timber palisade, 3 Highway Toll Bars, and giant-breaker bollards—leaving a **40 m cleared defensive glacis** outside the main stone walls to preserve both siege security and Whiterun's unobstructed camera silhouette. Activates the **South Freight / River Gate (#G2)** at the canonical South Wall Bastion directly below Ysolda's (#9) plus the East Watch/Cemetery Postern (#G3).
4. **Layer 4 · Conveyance, White River Log Drive & Treadwheel Hoists:** 5-tier grade-segregated movement hierarchy separating heavy regional ox-wagons (breaking bulk at the Stables Caravanserai), city carts (timed one-way West Approach + South Freight Gate), pack-mule/handcart tier switchbacks (West & East), and the cart-free Ceremonial Axial Stair. Solves the tundra fuel crisis via **White River log-driving** (SE timber boom & seasoning yard) and solves vertical summit logistics with **Mont-Saint-Michel-style treadwheel hoists** on the hidden N/E flanks of Dragonsreach (`32 m` lift) and Skyforge (`16 m` lift).

## Queued Layers

* **Layer 5:** Urban Metabolism & Logistics (daily/seasonal tonnage, bakeries, granaries, shambles, Smiths' Row, Honningbrew flows).
* **Layer 6:** Burgage Land Use, Dense Medieval Street Fabric & Verified 10,000-Resident Housing Math.
* **Layer 7:** Civic, Social & Daily Amenities (infirmary, catacombs/burials, bathhouses, alehouses, courts, watch).
* **Layer 8:** Regional Hinterland Catchments (market gardens, grain plains, tundra pasture, forestry).

## Rebuild Locally

```powershell
python tools/build_masterplan_map.py
```

Reads local `pipeline/survey/city/` data and `state/masterplan.json` to emit the offline interactive viewer at `pipeline/urban/Whiterun-Masterplan.html`. No game assets are copied or distributed.

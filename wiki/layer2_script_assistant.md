# Whiterun Layer 2 · Vanilla vs. Expanded Scale Guide & Script Assistant

**December 15, 2026** · Companion to [Whiterun-Layer2-Hydrology.html](../pipeline/urban/Whiterun-Layer2-Hydrology.html) (Mode `8 · Vanilla vs. Expanded Scale Lab` + right-rail **`🎙️ Script Assistant`** with one-click Copy Beat & `.md` Export).

Tone lock: **History Channel medieval cinematic documentary meets upbeat How-They-Built-It / How-They-Lived primetime edu-tainment.** *"Lore is the brick, science and engineering is the mortar."*

---

## 1. Vanilla Skyrim (`1×`) vs. Expanded Whiterun (`5.543×`) Dimension Sheet

All linear dimensions preserve strict **`1:1:1` uniform proportionality** (`0.2165 m/su` vanilla human-door scale → **`1.20 m/su`** expanded = **`5.543×` linear / `30.72×` area**), measured directly from the seamless exterior DEM (`terrain.npz`) and shared waterway mask (`tools/whiterun_hydro_mask.py`).

| Category | Feature | Vanilla Skyrim (`1×`) | Expanded Whiterun (`5.543×`) | Real-World Audience Anchor | On-Camera Payoff |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **Waterways** | **White River Main Stem (Width)** | `7.8–12.1 m` (med `~10 m`) | **`43–67 m`** (med **`~58 m`**) | Two-lane driveway → 6-lane highway / Seine at Notre-Dame | Turns a jumpable trout stream into a true timber-rafting & barge river |
| **Waterways** | **White River Valley Reach & SE Rapids** | `198 m` run · `6.3 m` rapids drop | **`1,097 m`** run · **`35.0 m`** drop | 2 football fields → >1 km valley + 10-story rapids | Unlocks **`49.1 kW` (~66 hp)** of continuous gristmill hydropower |
| **Waterways** | **Forked Whiterun Creek (West + East)** | `3.0–4.8 m` wide · `228 m` long | **`17–26 m`** wide · **`1,266 m`** long | Backyard drainage ditch → twin-arch stone-bridge valley river | Exact DEM riverbed match into the Y-Confluence north of Honningbrew |
| **Waterways** | **Twin Southern Bluff Waterfalls** | `~5–8 m` rocky cascade | **`30–46 m`** foaming cliff falls | 2-story roof → 10–15 story sheer basalt plunge | Proves why bluff greywater needs baffled bedrock drop-shafts |
| **Waterways** | **City Canals & Western Ravine** | `1.5–3.9 m` ankle-deep channels | **`6–10 m`** canals · **`17–22 m`** ravine | Garden trench → dressed-stone geothermal canal & forge leat | `14 L/s` warm cascade keeps Gildergreen frost-free at `-15°C` |
| **Terrain** | **Walled Bluff Core Area** | `1.52 ha` (`3.75 acres`) | **`46.9 ha`** (`116 acres`) | 2 soccer pitches → 65 soccer pitches (medieval Tallinn `42 ha`) | Instant 2-second recognition while fitting 10,000 residents |
| **Terrain** | **Gate → Dragonsreach Climb** | `152 m` run · `+22.8 m` rise | **`844 m`** run · **`+126.1 m`** rise | 7-story building → **Edinburgh Castle Rock (`+120 m`)** / 40-story climb | Same `1:6.69` slope, but freight now demands switchbacks & hoists |
| **Terrain** | **Full Valley Study Window** | `9.98 ha` (`325 × 307 m`) | **`306.7 ha`** (`1,800 × 1,704 m`) | Small city park → nearly half of Central Park | Reveals `127 ha` of flat `0–10°` lower ground for stables & mills |
| **Civil Eng.** | **Summit → Stables Pipe Pressure** | `27.8 m` drop → `2.72 bar` (safe) | **`153.8 m`** drop → **`15.08 bar` (BURST!)** | Garden hose → stronger than a fire-engine pump (`219 psi`) | Explodes bored-larch pipes (`3.5 bar` max) without 4 Castella Aquae |
| **Civil Eng.** | **Daily Water & Siege Storage** | `~75` NPCs (`~2,250 L/d`, 1 well) | **`10,000`** pop · **`2.76M L/d`** · **`19,100 m³`** | **1.1 Olympic pools/day** supply · **7.6 Olympic pools** siege vault (`39.6 d`) | `5.74×` supply margin above `482,000 L/day` total demand |
| **Civil Eng.** | **Sub-Surface Sewers & Drop-Shafts** | `0` sewers · `0` drop-manholes | **`5` trunks · `4` drop-shafts (`21–46 m`)** | `DM-02` drops deeper than a **15-story building** inside granite | Steep `12–25%` cliffs prove why Whiterun has **NO Ratway** (vs. Riften) |
| **Civil Eng.** | **Municipal Solid Waste Metabolism** | `0` privies · `0` waste removal | **`41.0 t/day`** (`14,380 t/yr`) · 5 streams | **`~82` full two-horse wagons EVERY DAY** (18 pre-dawn gong-farmer carts) | 100% recycled into fertilizer, potash lye, fullers' ammonia & slag roads |

---

## 2. Ready-Made Documentary & Shorts Talking Points (8 Beats)

### Beat 1 · Breaking Game Compression (Vanilla vs. Expanded)
* **🎬 3-Second Hook:** *"In Skyrim, the White River is barely wider than a two-lane driveway. Scale Whiterun up for 10,000 real people—and everything changes."*
* **📱 9:16 Short (45–60s):** In vanilla Skyrim, Whiterun fits inside just two soccer fields. You can jog from the front gate to Dragonsreach in ninety seconds, and the White River is ten meters wide—you could skip a rock across it. Watch what happens when we keep the exact same hillside proportions, just scaled up 5.5 times for ten thousand real residents. Suddenly Dragonsreach towers 126 meters above the gate—higher than Edinburgh Castle Rock. The White River widens to 58 meters, big enough to float logging rafts down from Riverwood. And the water dropping off that cliff hits fifteen bar of pressure—strong enough to explode medieval wooden pipes.
* **🎥 16:9 Documentary Beat:** Video games compress geography so players don't spend twenty minutes walking to the market. At true door-height scale, vanilla Whiterun's walled bluff covers just 1.52 hectares—barely two football pitches—and the White River beside Honningbrew is a ten-meter creek. When we enlarge the exact Skyrim topography uniformly by 5.54× on every axis, the silhouette stays instantly recognizable, yet the engineering reality transforms overnight: the bluff rises 126 meters, the White River opens into a 58-meter timber corridor, and a town of 10,000 people needs 19,100 cubic meters of hidden reservoirs just to survive a siege.
* **📊 Editor Graphic Cue:** `SPLIT-SCREEN SCALE BAR: White River 10 m → 58 m (5.54×) | Bluff Area 1.52 ha → 46.9 ha (30.7×) | Pipe Head 2.7 bar → 15.1 bar BURST`
* **🛡️ Fan-Overlay Shield:** Why `5.54×` and not `10×`? At `5.54×`, Whiterun's `46.9 ha` bluff lands squarely beside real medieval northern capitals like Tallinn (`42 ha`) and Edinburgh Castle Rock (`+120 m`)—large enough for 10,000 people without turning the climb into a mountain.
* **💬 Comment Prompt:** *"Which scale shock surprised you most—the 58-meter White River or the 40-story climb to Dragonsreach? Drop your guess for Riften's true size below."*

### Beat 2 · The Invisible Engine (Master Watershed & 4 Circuits)
* **🎬 3-Second Hook:** *"Everyone notices Dragonsreach's waterfalls—almost nobody asks where 2.7 million liters of water come from on top of a dry tundra hill."*
* **📱 9:16 Short:** Whiterun sits on a rock outcrop in the middle of a cold northern plain, yet water pours endlessly out of Dragonsreach's summit. How? A pressurized geothermal artesian fault rising straight up through fractured granite at 32 liters every second—more than an Olympic swimming pool every single day. Instead of mixing drinking water with forge runoff, Whiterun's engineers split that spring into four separate circuits: sealed drinking mains, a warm civic cascade for the Gildergreen, an industrial forge canal, and a 49-kilowatt mill-leat tapping the White River rapids.
* **📊 Editor Graphic Cue:** `FLOW COUNTER: 32.0 L/s Artesian Supply (5.74× Margin) | 19,100 m³ Siege Cisterns (39.6 Days) | 50.4 kW Hydropower`
* **🛡️ Fan-Overlay Shield:** Exact forked Whiterun Creek extracted from Skyrim's heightmap—both West and East bluff falls reunite south of the walls and meet the White River at the exact Y-confluence north of Honningbrew.

### Beat 3 · Water Purity Law & Protecting Honningbrew Meadery
* **🎬 3-Second Hook:** *"Put Whiterun's tanneries or sewers in the wrong spot, and you poison Skyrim's most famous meadery."*
* **📱 9:16 Short:** In medieval cities, water law was life-or-death law. Whiterun's bluff enforces a strict four-tier purity cascade from top to bottom. Class One at the summit is sealed drinking water only. Class Two is the warm civic cascade around the Gildergreen. Class Three powers Warmaiden's smithies on the western cliff. And Class Four—slaughterhouses, tanneries, and sewer outfalls—is legally exiled downstream of the Y-confluence so not one drop of urban runoff ever touches Honningbrew Meadery's brewing water.
* **💬 Comment Prompt:** *"If Maven Black-Briar wanted to sabotage Honningbrew in real life, wouldn't bribing one sewer gatekeeper upstream be way faster than sending skeevers?"*

### Beat 4 · The 15-Bar Pipe Bomb (4 Stepped *Castella Aquae*)
* **🎬 3-Second Hook:** *"Scale Whiterun to realistic height and a single drinking-water pipe from Dragonsreach to the stables turns into a medieval bomb."*
* **📱 9:16 Short:** From Dragonsreach's summit spring down to Whiterun Stables is a 154-meter vertical drop. Run one unbroken pipe down that hill and gravity builds 15.1 bar—over 219 PSI—stronger than a modern fire engine pump. Medieval bored-larch and clay pipes burst around 3.5 bar. So Whiterun steals a Roman superpower: four vented stone pressure-break towers called *Castella Aquae*. At every terrace, water drops into open air, resetting pressure back to zero so every neighborhood standpipe stays safely between 0.8 and 3.2 bar.
* **📊 Editor Graphic Cue:** `SAW-TOOTH HGL GRAPH: Unbroken Pipe = 15.1 bar (BURST!) vs. 4 Castella Aquae = 0.78–3.21 bar Safe Zone`

### Beat 5 · Spring Snowmelt (4 DEM Storm Catchments)
* **🎬 3-Second Hook:** *"Every April in Skyrim, months of winter snow melt at once—and Whiterun's own hill turns into four giant storm funnels."*
* **🎥 16:9 Documentary Beat:** Running flow-direction analysis directly on Whiterun's heightmap reveals four natural catchment sub-basins—proving Skyrim's twin southern falls and western drawbridge ravine sit on genuine runoff saddles. During April snowmelt, when the White River surges to `14 m³/s`, these four basins dictate every retaining-wall weep-hole and storm catch-basin.

### Beat 6 · Defeating `-15°C` (The Gildergreen Geothermal Secret)
* **🎬 3-Second Hook:** *"How does a giant pink cherry-blossom tree bloom in the middle of freezing -15°C Skyrim winters? Look under its roots."*
* **📱 9:16 Short:** Whiterun's summit spring isn't rainwater—it's a 12-degree Celsius lightly geothermal artesian fault. Fourteen liters of warm mineral water circle the Gildergreen's stone basin every second, creating a frost-free +4°C root halo even when the White River freezes 60 centimeters thick—turning the frozen river below into a winter ice-harvest quarry for the city's cold cellars.

### Beat 7 · Why Whiterun Has No "Ratway" (Foreshadowing Riften)
* **🎬 3-Second Hook:** *"Ever wonder why Riften has a massive underground sewer city—the Ratway—while Whiterun has almost nothing underneath it? Gravity is the answer."*
* **📱 9:16 Short:** In Skyrim, Riften hides an entire criminal underworld inside wide, navigable tunnels called the Ratway. Whiterun doesn't—and real civil engineering proves why! Whiterun sits on a steep granite bluff with cliffs plunging 42 percent. Build a smooth walk-in sewer down that hill and storm water hits ten meters per second—shredding stone masonry like a sandblaster. So Whiterun's engineers built tight, non-navigable vaulted stone culverts at a gentle two-percent grade, linked by four vertical baffled drop-manholes up to 46 meters deep—deeper than a 15-story building—with iron security grates blocking every outfall. Save the spooky navigable sewers for flat, marshy Riften.
* **📊 Editor Graphic Cue:** `WHITERUN vs. RIFTEN: Steep 12–25% Bluff → Compact Drop-Shaft Culverts (No Ratway) | Flat <0.5% Lake Marsh → Wide Silted Ratway Canals`

### Beat 8 · 41 Tons a Day (Pre-Dawn Zero-Waste Economy)
* **🎬 3-Second Hook:** *"Ten thousand residents and 1,800 horses produce 41 TONS of waste every single day. Where does it go when nobody has plastic garbage trucks?"*
* **📱 9:16 Short:** Ten thousand people plus 1,800 horses generate 41 tons of solid waste every single day—over eighty full wagon-loads. Nothing goes to waste because every stream is worth coin. Between 2:00 and 5:30 AM, eighteen gong-farmer honey-carts empty 450 stone-lined cesspits and haul twelve tons of night-soil to downwind compost windrows feeding 220 hectares of farms. Empty grain wagons back-haul 18.5 tons of stable manure. Dry ash-houses turn hearth soot into potash soap, alley urine vats supply wool fullers, and Warmaiden's iron slag paves the muddy stables road!
* **💬 Comment Prompt:** *"Would you take the night-shift gong-farmer job in Whiterun? Historically they were paid triple a normal laborer's wage—still worth it?"*

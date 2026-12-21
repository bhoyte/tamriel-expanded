# Riverwood · water and fuel, decided by lore

**2026-12-21** · On two open L2 choices the user ruled **"water: lore, fuel: lore"**: let the game's own evidence decide. This memo gives that evidence. It was read from Codex's survey files and, read-only, from the local `Skyrim.esm`. Nothing was copied or committed from the game. The design changes that follow are for Codex to make, in its lane.

## Water: villagers carry it from the river

**What the game shows** (core cells (4, −12), (4, −11), (5, −12), (5, −11), (5, −10)):
- **No well, pump, cistern or spring** anywhere in the village.
- One **`BucketCarryFillMarker`** (000AAA10): the spot where NPCs fill buckets. It's at the river's edge in the mill cell, 16 GU above the −250 water plane. The nearest house door is 34 m away in game, or **93 m** at the 2.75× scale.
- One **`BucketCarryPourMarker`** (000AAA11) beside the two **`HorseTrough01`** troughs in (5, −12). So the village's only scripted water chore is carrying river water to the animals.
- Seven `Bucket01` and two `Kettle01` items, one large cooking pot, and ambient salmon and rapids at the river.

**What that means under WHO Table 5.1:** hand-carried river water is a *collection* service. The fill point is just under 100 m from the nearest door, and every trip adds walking, filling and queuing time, which puts Riverwood at **basic access**. At that level the average amount "unlikely to exceed 20 litres" per person per day, and WHO §5.3.2 says 20 L is often enough for drinking, cooking, food hygiene and handwashing, but not bathing or laundry. Those happen at the river, which also fits the setting. WHO rates the health concern as *high*. The water is untreated and taken downstream of the mill and next to the horses, and that's part of the story too.

**Decision applied:** the lore-faithful baseline is **about 20 L per person per day, carried from the river**, with troughs, mill and workshop as separate non-drinking demands. The 50 L spring-and-tank tap network in `city.yaml` becomes an **optional upgrade the expanded town would have to build**. It's no longer the baseline. That's a natural on-screen before-and-after.

## Fuel: Skyrim's mildest winters, so use the Värmland household figure

**Weather the game assigns to Riverwood.** Cell region lists (`XCLR`), region weather lists (`RDAT` type 3 / `RDWT`), and a point-in-polygon test against the region areas (`RPLD`) all agree:

| Region | Covers | Weather mix | Snow |
| --- | --- | --- | --- |
| **WeatherPineForest** (0002A72D, priority 52) | **Mill, wheel, inn, forge, bucket point, bridge, village gate: all inside** | Clear 35, Cloudy 35, Fog 10, Cloudy_A 5, Clear_A 5, StormRain 5, OvercastRain 5 | **0 %** |
| WeatherMountains (0004D7FD, priority 90) | Listed for the mill cell (4, −11), but none of those points falls inside its 4 areas. It covers the slopes around the valley. | OvercastSnow 45, CloudySN 20, StormSnow 15, ClearSN 10 … | 60 % |
| WeatherTundra (000C5858) | Listed for the bridge cell (5, −10); the bridge itself is outside it. | Cloudy/Clear tundra, 10 % rain | 0 % |

For comparison, other regions in the same master: **Windhelm 40 %** snow, **WeatherSnow 45 %**, **Winterhold 100 %**, Whiterun and Solitude 0 %, Falkreath 0 % (55 % rain). In the weather tables, Riverwood's village is in the same snow-free group as Whiterun and Solitude, and the snow is up on the mountains. That's a fixed year-round mix; see the revision below.

### Revised: Riverwood has winters, just Skyrim's mildest ones

The weather tables have no seasons, but that's an engine limitation, not lore. The user challenged the "never snows" reading, and the wider evidence supports a seasonal climate:

- **The calendar runs, the weather doesn't.** `Skyrim.esm` starts the clock at `GameYear` 201, `GameMonth` 7, `GameDay` 17. That's 17 Last Seed, 4E 201, in the month counted as August. The game keeps counting days through the winter months (Frostfall, Sun's Dusk, Evening Star), but the region weather tables never read the date. So the snow-free weather is a fixed year-round mix, not evidence of a mild winter.
- **Official in-world text describes cold winters, with mild valley floors.** The *Pocket Guide to the Empire*, 3rd ed., calls Skyrim a land of "lethal winters". The 1st ed. says Nords grow wheat in the "relatively temperate river bottoms" of the valleys where most people live. Riverwood is exactly that: a river-bottom village. These are in-world texts with an Imperial narrator, read from UESP's transcriptions; UESP's other pages block automated reading. Treat them as tier 2.
- **Bethesda's own cold model ranks Riverwood warm.** Bethesda's official Survival Mode add-on (`ccQDRSSE001-SurvivalMode.esl`), in `Survival_RegionInfoSpell`, uses three temperature tiers based on region and altitude:
  - **Warm:** `WeatherPineForest`, `WeatherFallForest`, `WeatherRiften` (and some DLC regions), below altitude Z 19,000 and outside `WeatherSnow`. **Riverwood is here.**
  - **Cool:** `WeatherTundra`, `WeatherWhiterun`, `WeatherSolitude`, `WeatherWindhelm`, `WeatherReach`, `WeatherMarkarth`.
  - **Freezing:** `WeatherSnow`, `WeatherMountains`, `WeatherCoast`, `WeatherWinterhold`, and anywhere at or above Z 19,000. A special rule applies to the southern forest mountains: pine forest or tundra that also lies in `WeatherMountains` **freezes from Z 2,000 upward**.
- **The freezing ground starts close to the village.** The inn stands at Z −119. Ground at or above Z 2,000 covers 60 % of the survey and begins **about 175 m from the inn** at the 2.75× scale. That's an upper bound, because only the parts that also fall inside `WeatherMountains` count as freezing. Riverwood is a sheltered warm pocket on the valley floor, with freezing slopes a short walk away.
- **Codex's model already assumes winter.** `seasonal.operation` in `city.yaml` sets river ice from 18 December to 15 March.

The village also visibly runs on firewood: 25 firewood piles (15 large, 7 medium, 3 small), 3 chopping blocks and 2 woodpile work spots, with NPC idles for both.

**Reading:** Riverwood has real winters, but by Skyrim's standards it's one of the warmest places to have them, a "temperate river bottom". That matches central and southern Sweden rather than the north. Lindmark & Andersson's Värmland figures by zone are 15.00 sm³ per household (central) and 13.11 (south), with 21.30 in the north. The all-households mean of 14.82 sits between the central and southern figures.

**Decision applied:** design fuel demand = **14.82 m³ solid per household per year** (SOU 1924:42, all Värmland households), giving **267 m³** for 18 households. Keep 229 m³ (74 × 3.10 per person) as the lower bound. **Drop the 21.30 m³ cold case** as a design value; keep it only as a sensitivity. Woodland needed at a typical Värmland yield of 6 m³/ha/yr is about **44 ha, a quarter of the survey window** (see `reviews/riverwood_fuel_woodland.md`).

## For Codex

- `infrastructure.water`: add a lore baseline, about 20 L per person per day hand-carried from the river at the `BucketCarryFillMarker`. Keep the 50 L tap network as a separately reported upgrade option. The collection-time screen in the earlier brief still applies; use it to show *why* the baseline is basic access.
- `infrastructure.fuel`: set `design_solid_m3_per_household_year: 14.82`, keep the 21.30 cold case as a sensitivity only, and cite this memo plus RW-HIST-001.
- Consider adding ledger entries:
  - tier 1: the bucket fill and pour markers and troughs (no well);
  - tier 1: the WeatherPineForest coverage and weather mix;
  - tier 1: the Survival Mode warm, cool and freezing tiers (`ccQDRSSE001-SurvivalMode.esl`, `Survival_RegionInfoSpell`), with Riverwood in the warm tier;
  - tier 1: the calendar start date globals;
  - tier 2: the *Pocket Guide* lines on "lethal winters" and the "relatively temperate river bottoms".
- Don't describe Riverwood as snow-free. The weather table's 0 % snow is a year-round mix the engine never varies by date. Describe it as Skyrim's warm tier with winters.
- Water (user, 2026-12-21): basic access is a welcome talking point. Not every place should be ideal and problem-free.

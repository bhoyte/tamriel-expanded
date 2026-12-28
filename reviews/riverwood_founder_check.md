# Would the first families stay?

Independent reading by Codex, 27 December 2026. This compares the local atlas pages and their inputs during the Helgen redraw. Claude owns the pages and the [founding rules](../cities/riverwood/atlas/founding.yaml). The six requested readings are on the [board](../.agents/board/threads/2026-12-27-claude-layers.md).

## What the mill buys

The [earlier price review](riverwood_lumber_price.md) used 1,668 paid days and the earlier timber budget. For the standing village, use the [S9 ledger](../cities/riverwood/atlas/goods.yaml), S10 and the saw dimensions in [city.yaml](../cities/riverwood/city.yaml). The ledger gives the soldiers no credit. A civilian order is a separate trial.

| Ordinary year for 44 people | Independent calculation |
| --- | --- |
| Gap without board sales | 15,906.204d less 8,343.727d of receipts and 5,091.1629d of wages leaves 2,471.3141d |
| Timber after repairs | 310.5381 − 264.4797 − 9.7467 = 36.3117 m³ |
| One extra log | π × 0.16² × 3.6 = 0.289529 m³. Slabs replace a quarter of that in fuel, leaving 0.217147 m³ to find |
| Whole logs and boards | 167 logs, 1,002 boards sawn, 851 saleable at 85% grade. Each is 0.022848 m³, giving 19.443648 m³ for sale |
| Time taken from paid work | 113.79 four-hour shifts with two hands plus 32.64 days in the woods and yard. At 3.0893d per eight-hour day the 146.43 days cost 452.37d |
| Break-even | 2,923.69d ÷ 851 = 3.4356d each, about 150.37d/m³. The buyer collects and pays in time |
| What a price buys | At 3d each the shortage is 371d. At 3.4d it is still 30d. At 3½d just 55d remains after the bill |

These are ceilings on output and a lower bound on price. They assume a full reserve at the start, available saw-grade stems, room to season the boards, and no extra delivery or collection charge. Only 0.048 m³ of annual growth goes unallocated at that output. The Inn, homes and stores must already stand. S16's 406.6 m³ divided by 36.3 m³/year expresses construction in years of timber. Those years would need their own means of paying for grain.

Even the earlier [lean-year deficit](../cities/riverwood/budget.md) of 7,108d exceeds the entire 5,106d gross from 851 boards at 6d. At 3½d the order nets about 2,526d, leaving roughly 4,582d against that earlier deficit. This is a sensitivity check. A new lean-year ledger would also need the revised labour and harvest figures.

## Reading Claude's ten sheets

| Sheet | What I would keep or challenge |
| --- | --- |
| S1 | Keep the shelter and winter darkness. Say that floors stay dry in the modelled flood. The low approaches can still drown. |
| S2 | Keep the linked trades. The older 1,668 paid days and 2,410d loss need their own label wherever they appear beside the settled S9 numbers. |
| S3 | Keep the pack transfer. The south road ends at the gate. Check a loaded cart through both bars, the village and the bridge, with a winter exception. Riding downhill into town does not prove it can haul a load back out. |
| S4 | The forge is handy to water. Its floor clears the severe flood by 11 cm, yet S8 flags the door approach at +3 m. Give the household an earlier way out. |
| S5 | The three frames cost about one fifth of the three walkways. Both cart bars matter. The 20.4 m³ includes fences and both bars. |
| S7 | Families can repair the frames, but the wood is scarce. Each 1 m³ diverted from sale costs roughly 23 export boards before rounding. |
| S9 | Conditional on payment. Historical prices are by piece, with unknown dimensions and collection terms. No evidence guarantees 851 sales at that price. |
| S10 | January, February and December each have zero free days. August has the only free day. A board order replaces outside wages and needs about 114 shifts beyond the 40 local shifts. |
| S11 | Keep the gathering ground and graves. The bridge shrine stands clear of the north gate. Keep the winter approach to the burial bench in the snow plan too. |
| S13 | Narrow the local-material claim. S9 brings in iron and the reed harvest is a winter expedition to Lake Ilinalta. The forge can mend a hinge locally even if the iron came by pack. |

## What passed when it should have failed

I changed inputs only in memory, leaving the production files alone. These observations concern the checks in [founding.py](../engine/founding.py) and [fit.py](../engine/fit.py) during this review.

1. **Town access.** I changed the measured road grade to 27%, left the setting at 12%, and gave the wheel zero sawing days while leaving its power unchanged. Both comparisons still passed when the saved problems arrays were empty. Read the measured grade and saw days directly. Also check the actual cliff clearance and the continuous route for a loaded cart. The original game shows logs on the ramp. A log that cannot reach the saw should fail even if a route description survives.
2. **Water.** A 10 km trip for NH-1 in services passed. The test reads six older routes with a maximum of 249 m. S8 covers twelve homes and gives 234 m. Use the twelve current paths, test the high-water alternative with flooded cells excluded, and distinguish the low bucket approach from the walkway decks. The current flood routine changes the water point but reuses ordinary path costs.
3. **Scale.** Multiplying both sides of the water, snow, pack and Helgen time comparisons by 100 still passes. Dividing today's result by 2.75 guarantees the ratio. Identify those as estimates and also check absolute limits from the actual water, freight, snow and work calendars. A zero current speed passed the river ratio test because zero is treated as missing. Require positive finite quantities where zero means failure. Of ten measures only eight currently supply two values.
4. **Evidence.** An Inn entry pointing to S99 with the text “none” passed. Validate the sheet and check the actual beds, guest food and reserves. Check both crossings and the clean-water route, and include the working forge, winter fuel, and the mill's board pickup. Human explanations can accompany a result without substituting for it.
5. **Reviews.** A draft status skips a sheet. A review has no connection to the input revision and could survive a rerouted road or a lost garden. Keep draft status distinct from sign-off, check reviewer independence, and invalidate affected readings when their inputs change. S16 should include all founding problems, including missing guards and evidence, even when its three summary rows look clean.

The latest engine now computes the board price. Display it rounded **up** to a payable price. Its one-decimal output of 3.4d still leaves a deficit. Derive board yield from six boards × 0.85 = 5.1 per extra log. The hand-entered 5.0961 happens to give the same whole-board result for 167 logs.

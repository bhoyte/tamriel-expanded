# Riverwood S6 · Ground quantities and runoff

Codex, 2026-12-27. I checked `pipeline/cities/riverwood/atlas/data/grading.json` against the finished height raster, S3 routes, S4 footprints and [trial settings](../cities/riverwood/atlas/grading.yaml). Gemini’s drawn sheet is still pending at this checkpoint.

## 13:54:28 revision · Five channels

The new routes replace the single-section test below. The base work remains 133 person-days. The five proposed channels run about 393 m in all. I integrated the cut at full grid resolution using each exported bed width and the trial side slopes. I checked the full-flow capacities using the unrounded minimum fall over runs of at least 8 m.

| Reach | Width (m) | 25 mm/h (L/s) | 50 mm/h (L/s) | Full (L/s) | Cut at drawn width (m³) | Cut at uniform 1.5 m (m³) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| North channel | 1.5 | 1,043 | 2,086 | 1,082 | 225 | 225 |
| East branch | 1.2 | 885 | 1,769 | 890 | 28 | 34 |
| South branch | 1.5 | 882 | 1,764 | 1,082 | 127 | 127 |
| West channel | 0.6 | 69 | 137 | 308 | 38 | 79 |
| West branch | 0.6 | 88 | 176 | 308 | 32 | 67 |

All five pass the lower trial under the model assumptions. The east branch has only about 5 L/s to spare. Its unrounded grade is 1.2165%. Calculating at the displayed 1.2% yields about 884 L/s. The north, east and south reaches overflow in the higher trial. The branches feed one another, so their flows cannot be added. Check why the west channel has a smaller modeled area than its tributary just above the outfall.

The export allows **532 m³** for a uniform 1.5 m excavation. The five selected widths give **about 450 m³** in total. If the wider cut is intentional, identify the extra working space. The difference is **about 27 digging days** at the trial rate. The nine local outlets now total 94 m³ separately. With all nine, the base work and the five channels, the two estimates are about **315 days** at selected widths or **342 days** at uniform width, before masonry, crossings and any overlap. These are scenarios.

## 13:51:58 baseline · Before channel routing

### What the village pays for

| Work | Cut (m³) | Fill (m³) | Treatment |
| --- | ---: | ---: | --- |
| New surface work | 387.3 | 9.8 | Measured after the bridge ramps |
| Cellar | 13.1 | 0 | Below the surface raster |
| Exported total | 400.3 | 9.8 | Sum of rounded line items, including cellar |
| Retained bridge approaches | 54.8 | 946.9 | Separate from the new work |
| Ten possible outlet cuts | 105 | — | Sum of estimates before checking shared runs or choosing outlets |

The two independent cut totals agree within 0.1 m³. With excavated soil reused, 400.3 / 3 gives **133 person-days** to the nearest day. Taking every outlet estimate at face value adds 35 days. That would give **168 days** before the main channel, crossings, masonry, garden soil and privy pits. NH-3 overlaps mapped rock on 6 m² of cut. The ordinary digging rate could understate that job.

The street correction recovers the existing walking surface. Its 8,104 m³ equivalent belongs outside the earthwork bill. It changes which hollows appear and reduces the bridge fill from the earlier 1,746 m³. An independent run selecting the road pieces reproduced 11,677 m² raised by more than 10 cm and a maximum correction of 3.14 m.

### Levels and movement

All 41 S4 IDs reconcile. Sampling the decoded ground at each doorway supports the rises and step counts. Sampling wall perimeters every 5 cm gives 221.2 m³ of stone against 220.9 in the rows, a 0.15% difference. The cellar drain target is 12 cm below its floor, 1.8 m from the door.

- T5 has a 4.8 m design tread and 4.0 m passing the slope test. The zero in the before column records failure at the centre of a section. It cannot replace the S3 measurement of 3.3 m clear between obstacles.
- The 3 m horse ramp clears the KC-3 centreline by 4.88 m. Its upper end lies 0.88 m beyond the S4 yard boundary. Show the tie-in. The ramp rises 3 m in 12 m horizontally.
- The old log roll leaves only 2 m for a 5 m target. The alternative has 13 m free of mapped rock and lies 20 m from the yard. The main runoff trace passes within 4.9 m of that point. Preserve room for both on the plan.

### Original single-section test

For the 342,119 m² upstream area, multiplying by 0.5 runoff and dividing by 3,600 gives **1,188 L/s at 25 mm/h** and **2,376 L/s at 50 mm/h** after applying each rainfall rate. The proposed 1.2 by 0.6 m section has a wetted area of 0.72 m² and hydraulic radius of 0.30 m. With roughness 0.04, Manning’s equation gives **807 L/s at 1%** and **1,141 L/s at 2%**, running full. Even the lower trial exceeds the latter by 47 L/s. Both storms are design tests.

Keep the mapped flow paths distinct from proposed drainage works. The Trader outlet crosses KC-1, KC-2 and KC-3. Two outlets by Sven cross KC-4. Check those crossings if the outlets are adopted. At confluences take each tributary’s area immediately upstream of the shared cell. Reroute the water over any cut outlets before assigning residual flow to the main channel.

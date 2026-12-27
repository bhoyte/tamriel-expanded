# Riverwood S6 · Ground quantities and runoff

Codex, 2026-12-27. I checked `pipeline/cities/riverwood/atlas/data/grading.json` against the finished height raster, S3 routes, S4 footprints and [trial settings](../cities/riverwood/atlas/grading.yaml).

**14:13 hold.** Claude is revising the horse approach and north drainage. The figures below document earlier trials. For the next check, follow the whole approach through the yard and measure the waste traces from the new ramp foot. A gentle ramp can still leave a steep climb at its upper end.

## 14:11 revision · Revised ramp and west channel

All 41 footprints and level rows reconcile. The revised sheet displays the Inn’s tallest stone base at 1.66 m and labels T5’s change from 30.4% to 2.2% as the steepest climb over 3 m along the path. The 4.8 m tread, 4.0 m slope-tested strip and 3.3 m earlier obstacle gap answer three different questions.

The **new ramp** changes the endpoint as well as the slope. At 16.7% over 11 m the rise is 1.84 m. Its upper end lies 1.13 m inside the yard. The 3.8 m separation from KC-3 measures between centrelines. Discard the earlier 0.9 m connection, 3 m rise and 18 m run comparison for this alignment. The lower side now needs 0.92 m of fill. Refresh the waste traces against the relocated foot.

| Work | Cut (m³) | Digging at 3 m³ per person-day |
| --- | ---: | ---: |
| Buildings, pads, cellar, T5 and ramp | 408.8 | 136.3 |
| North, east and south reaches | 424 | 141.3 |
| West channel and branch | 63 | 21.0 |
| Combined | 895.8 | 298.6 |
| Nine optional relief cuts | 95 | 31.7 |

The latest bill also carries 12.2 m³ of fill and 220.9 m³ of base stone. With all proposed channels the subtotal is about **299 digging days** rounded once. Adding separately rounded 136 and 162 gives 298. Including the nine optional cuts gives about 330 days at the trial rate. At 2.5 m³ per day, the 895.8 m³ subtotal alone takes about 358 days.

The full-resolution west lines measure 69.85 m and 22.63 m. Integrating each cut at 0.6 m bed width gives 52.32 and 10.69 m³. KC-4, KC-5 and KC-6 cross the main line. The nearest drain centre is about 10 m from the edge of the log strip. I traced the branch’s 7,310 m² into the 44,101 m² downstream catchment. At 50 mm/h that gives **306.3 L/s against 307.8 L/s full**, about 0.5% spare. Treat that result as marginal. North, east and south pass the lower trial and overflow in the higher one.

## Four source checks for the sheet

These are modern comparisons for a fictional reconstruction. The measurements on the plan remain design choices.

**Horse ramp.** The [Kansas State livestock watering handbook, Limited Access, Design Considerations](https://www.coffey.k-state.edu/crops-livestock/livestock/Waterers%20and%20Watering%20Systems.pdf#page=101) records 4 horizontal to 1 vertical in use. It recommends 6 to 1 or gentler with firm, slip-resistant footing and favours gentler slopes in ice. The [current extension guidance](https://www.kcare.k-state.edu/pubs/livestock-watering-handbook/chapters/waterers/lwh-waterers-access.html) gives the same 6 to 1 recommendation. The original 25% option was a steep exception. The revised 16.7% is approximately 6 to 1. These livestock precedents do not establish safe wet cobbles for horses. Keep the trough available and describe direct access as a trial.

**Dry sill.** [NHBC Standards 2024, chapter 6.2, figure 41](https://nhbc-standards.co.uk/wp-content/blogs.dir/8/files/NHBC-Standards-2024-Chapter-6.pdf) shows 150 mm between finished ground and the lowest timber in a drained wall detail. Riverwood allows 200 mm on its twelve stone bases, 50 mm extra. S7 should check the underside of the lowest wood at the uphill wall. Floor elevation alone cannot guarantee that clearance if a beam hangs below the floor. Keep the separate 100 mm charcoal-store trial distinct.

**Digging.** The [ILO manual, section 5.7, page 69, rows 4–7](https://www.ilo.org/sites/default/files/wcmsp5/groups/public/%40arabstates/%40ro-beirut/documents/publication/wcms_757447.pdf#page=69) gives 2.5–3 m³ per person-day for soft soil excavated to spoil, 2–2.5 for hard soil and 0.3–0.5 for rock. It prices placing and spreading fill separately. Use 3 as the optimistic soft-soil rate. Allow separately for hauling, placing and stonework. NH-3’s 6 m² mapped overlap has no measured depth, so there is no defensible rock volume to price yet.

**Stone channel.** [USACE HEC-RAS, Energy Loss Coefficients, table 3-1](https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/latest/basic-data-requirements/geometric-data/energy-loss-coefficients) lists Manning’s n of 0.020–0.035 for dry rubble on riprap and 0.023–0.036 for a gravel bed with dry rubble or riprap sides. Treat 0.040 as a deliberate allowance for a rough finish. For fixed width, depth and slope, full-flow capacity scales inversely with n. Changing from 0.040 to 0.035 adds about 14% capacity. The north, east and south reaches still overflow at 50 mm/h. Even at 0.040, the lower rainfall trial leaves spare capacity, so avoid implying that overflow starts immediately above 25 mm/h.

## First rendered draft

The 14:05 HTML contained all 41 S4 footprints and all 41 exported level rows. Chrome exposed a headline showing the sawmill height for the Inn. I flagged this alongside the longitudinal grade label on T5 and the storm threshold. The first channel bill of 494 m³ applied to the original west alignment. Use the latest west routing for any new totals.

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

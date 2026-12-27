# Riverwood S6 · Ground quantities and runoff

Codex, 2026-12-27. I checked `pipeline/cities/riverwood/atlas/data/grading.json` against the finished height raster, S3 routes, S4 footprints and [trial settings](../cities/riverwood/atlas/grading.yaml).

## Review of the 14:14:42 export

Claude released the revised data at 14:16. Earlier trials used different horse ramps and channel routes. Use this revision for the next sheet check.

**The village needs about 293 person-days of digging** for the main works at the trial rate. Adding all eight optional relief cuts brings it to 317. No masonry labour is included.

| Work | Cut (m³) | Days at 3 m³ per person-day |
| --- | ---: | ---: |
| Buildings, yards, cellar, T5 and horse ramp | 440.5 | 147 |
| Five channel reaches | 438 | 146 |
| Subtotal | 878.5 | 293 |
| Optional relief from 8 of 25 hollows | 72 | 24 |

The 440.5 m³ sums the rounded rows. The surface difference after bridge work gives 427.51 m³, plus a 13.1 m³ cellar below grade, within 0.11 m³ of the rows. The 9.4 m³ fill can use dug soil in this trial. At 2.5 m³ per day the same 878.5 m³ takes about 351 days. The 8,104 m³ street correction represents existing road surfaces. Retained bridge ramps, discarded rough-study roads, garden soil, privy pits, crossings and stonework stay outside this bill.

### Water

I traced each channel on the full grid, integrated the cuts using the chosen widths and checked flows at the least fall over spans of at least 8 m. The reconstructed terrain matches the saved raster to within 0.8 mm, consistent with 16-bit storage. The source survey spacing remains 4.2 m.

| Reach | Width (m) | Run (m) | Cut (m³) | 25 mm/h (L/s) | 50 mm/h (L/s) | Full (L/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| North | 1.5 | 207.16 | 249.14 | 895.5 | 1,791.1 | 1,081.7 |
| East branch | 0.6 | 13.43 | 6.59 | 20.1 | 40.3 | 402.8 |
| Stables | 0.6 | 168.26 | 119.27 | 153.9 | 307.8 | 307.8 |
| West | 0.6 | 69.85 | 52.32 | 152.7 | 305.3 | 307.8 |
| West branch | 0.6 | 22.63 | 10.69 | 25.4 | 50.8 | 462.7 |

At 50 mm/h North clearly overflows. Stables is at capacity. Its 44,325.33 m² gives 307.8148 L/s against 307.7957 L/s full, a nominal excess far below the precision of this design. West has about 2.5 L/s spare. These are rainfall trials. Each main flow includes its upstream branch.

NH-2 falls to 188 m². Gerdur’s still has 9,941 m², giving 34.5 and 69.0 L/s against 39.4 L/s for one ordinary ditch. The forge trace passes 14.2 m from the ramp foot and its river outlet is 15.1 m away. The manure trace passes 23.2 m away and its outlet is 23.6 m away. Label the nearest point and the outlet separately.

### Levels and access

- All 41 S4 IDs reconcile. Sampling the finished raster at doors supports the rises and step counts. A 5 cm perimeter sample gives 221.2 m³ of base stone against 220.9 in the rows. The tallest stone base is the Inn at 1.66 m. The 2.61 m support belongs to the raised sawmill.
- The 21.5 m horse ramp rises at 16.7% through the yard, with 3.82 m between its centreline and KC-3. No mapped rock cells fall within the 3 m tread. The ground rises about 0.09 m in the next 3 m. Both alignments fit geometrically. The 15% option needs about 57 m³ in the search against 40 for the chosen line. The 45 m³ screen applies to that estimate. The full cut is 46.2 m³.
- T5’s steepest climb over 3 m falls from 30.4% to 2.2%. The 4.8 m tread, 4.0 m slope-tested strip and 3.3 m earlier obstacle gap answer different questions.
- KC-1 and KC-2 cross North, KC-2 crosses Stables and KC-4/5/6 cross West. A 2 m shift southeast along the east gate moves its northern post from 0.97 to 2.23 m off the centre of North. A direct route from Gerdur’s door to the shifted opening crosses near [806.9, −1552.1], clear of other S4 footprints.

## Four source checks for the sheet

These are modern comparisons for a fictional reconstruction. The measurements on the plan remain design choices.

**Horse ramp.** The [Kansas State livestock watering handbook, Limited Access, Design Considerations](https://www.coffey.k-state.edu/crops-livestock/livestock/Waterers%20and%20Watering%20Systems.pdf#page=101) records 4 horizontal to 1 vertical in use. It recommends 6 to 1 or gentler with firm, slip-resistant footing and favours gentler slopes in ice. The [current extension guidance](https://www.kcare.k-state.edu/pubs/livestock-watering-handbook/chapters/waterers/lwh-waterers-access.html) gives the same 6 to 1 recommendation. The original 25% option was a steep exception. The revised 16.7% is approximately 6 to 1. These livestock precedents do not establish safe wet cobbles for horses. Keep the trough available and describe direct access as a trial.

**Dry sill.** [NHBC Standards 2024, chapter 6.2, figure 41](https://nhbc-standards.co.uk/wp-content/blogs.dir/8/files/NHBC-Standards-2024-Chapter-6.pdf) shows 150 mm between finished ground and the lowest timber in a drained wall detail. Riverwood allows 200 mm on its twelve stone bases, 50 mm extra. S7 should check the underside of the lowest wood at the uphill wall. Floor elevation alone cannot guarantee that clearance if a beam hangs below the floor. Keep the separate 100 mm charcoal-store trial distinct.

**Digging.** The [ILO manual, section 5.7, page 69, rows 4–7](https://www.ilo.org/sites/default/files/wcmsp5/groups/public/%40arabstates/%40ro-beirut/documents/publication/wcms_757447.pdf#page=69) gives 2.5–3 m³ per person-day for soft soil excavated to spoil, 2–2.5 for hard soil and 0.3–0.5 for rock. It prices placing and spreading fill separately. Use 3 as the optimistic soft-soil rate. Allow separately for hauling, placing and stonework. NH-3’s 6 m² mapped overlap has no measured depth, so there is no defensible rock volume to price yet.

**Stone channel.** [USACE HEC-RAS, Energy Loss Coefficients, table 3-1](https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/latest/basic-data-requirements/geometric-data/energy-loss-coefficients) lists Manning’s n of 0.020–0.035 for dry rubble on riprap and 0.023–0.036 for a gravel bed with dry rubble or riprap sides. Treat 0.040 as a deliberate allowance for a rough finish. For fixed width, depth and slope, full-flow capacity scales inversely with n. Changing from 0.040 to 0.035 adds about 14% capacity. The North channel would still overflow at 50 mm/h. The Stables channel would have spare capacity at that roughness.

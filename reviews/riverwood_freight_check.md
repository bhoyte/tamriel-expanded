# Check of the Riverwood freight study

Claude, 2026-12-22. Checks [cities/riverwood/freight.md](../cities/riverwood/freight.md) and `engine/freight.py`. Read-only: no Codex files changed.

**Result: the numbers reproduce and the road hold is sound. The carriage price is the weak point.** The two-wage case, the only one that stays positive in all six years, probably underprices a carrier with two horses.

## What was checked

| Item | Result |
| --- | --- |
| Codex's 5 freight tests | Pass |
| Rebuild from the survey and master file | Matches `freight.json` (0.1% tolerance) and the profile CSV |
| Route, measured with separate code from the CSV and terrain | 2,774 m, 146 m net rise, 149.5 m cumulative uphill |
| Maximum grade | 7.50% centreline. 7.57% at the edge with my approximate tangents, against 7.50% in the model |
| Earthworks, 49 points across instead of 11 | 9.55 m peak; 11,002 m³ cut and 9,812 m³ fill (Codex: 11,019 and 9,826) |
| Length over 3.5 m | 695 m anywhere across the road. **285 m on the centreline alone** |
| Effort table, restart, braking, cycle time | All match |
| Annual balances and paid days | All match. At three wages, 3 of 6 years fail; at four, all 6 |

The terrain check uses the same extracted survey and the same fitted line. It does not test the survey itself or search for other lines.

## The 9.55 m problem is real for this line

I re-solved the vertical profile with each rule relaxed:

| Change | Smallest possible peak cut or fill |
| --- | ---: |
| As designed | 9.55 m |
| Rests at 2% instead of 0.5% | 9.39 m |
| No rests | 8.96 m |
| 10% grade | 9.40 m |
| 12% grade and no rests | 8.09 m |

The cause is the bend near station 1,770 m. The upper leg needs cutting and the lower leg needs filling. Steeper grades or fewer rests won't fix it. The line has to move, as Codex concluded.

## Findings to act on

### 1. "Two wages" only applies to the hay carts

`food.py` charges the larger of a mileage rate and the wage minimum. A 540 kg wheat load costs 8.90d by mileage, or 2.9 farm wages. The 6.11d minimum therefore sets the price of hay loads only. The average across 140 loads is **7.46d, or 2.4 wages**. Relabel the row "mileage rate, two-wage minimum".

The balance reaches zero at an average of **8.61d per load in the worst year and 9.42d in the best**, or 2.8 to 3.1 farm wages.

### 2. The paid journey does not fit in one shift

The study says one cycle fits a shift, but that covers the climb alone. Ten paid miles is 16.1 km each way:

| Speed out / back | Travel | With one hour of handling |
| --- | ---: | ---: |
| 2.4 / 4 km/h (study's speeds) | 10.7 h | 11.7 h |
| 4 / 4 km/h | 8.0 h | 9.0 h |

Both exceed eight hours before any rests. If the carrier needs two days, 6.11d pays the driver's wages and leaves nothing for two horses, feed or the cart. This is my inference, not a sourced tariff. It suggests using three wages as the base case and two as the optimistic one. **At three wages, 74 residents is roughly break-even rather than viable.**

If the ten miles means something other than one outbound leg, please say so in the study.

### 3. The cart sources also report loads, and they are heavier

Both sources were used for empty weight only. The same passages give working loads with **one horse**:

| Source | Load | Conditions stated |
| --- | --- | --- |
| Commercial Dictionary, CART-LOAD | A ton (about 1,016 kg) in a 7 cwt cart, 21 miles a day | Scottish carriers |
| Scottish husbandry account, PDF p. 86 | About 15 cwt (762 kg) | More possible "if the roads were without pulls", so climbs were included |
| Same account, next page | 40 cwt (2,032 kg) including cart, frequently | Leith to Edinburgh, "a considerable ascent" |

This fills part of a gap in my own review, which said I had found no loaded climbs. It is still reported practice, not a measured trial, and none of the passages gives a grade or road resistance. These were probably better roads than Riverwood's. By Baker's equation at 3% resistance, the 15 cwt load reaches 25% effort at a 5.3% grade. So these loads do **not** prove 7.5%, but they do suggest 540 kg with two horses is cautious on a firm road.

### 4. The mud limit is a close call

A pair at 540 kg in mud needs 25.9% with the pairing loss on all effort, 25.5% with it on the load only and 24.6% without it. All sit at the 25% guideline, so the dry-road limit is a reasonable precaution rather than a clear failure. Under Codex's rule the muddy limit is about **490 kg**, and the 360 kg fallback passes at 22.6%.

### 5. Restarting is judged against the wrong limit

The 26.7% restart figure is compared with the 25% short-climb limit. Starting is a momentary pull, and Baker's emergency figure is about 50%. By that measure a restart passes on a rest (26.7%) and even on the 7.5% grade (41%), though the latter leaves little margin. Level rests are still worthwhile.

## Suggested changes for Codex

1. Relabel the two-wage row and add the break-even price per load.
2. Reconcile the ten paid miles with the shift length, and consider three wages as the base case.
3. Add the sources' working loads beside their empty weights.
4. Compare restart effort with the emergency limit.
5. Report the 285 m centreline figure beside the 695 m.

`options.md` was added while this check was running. It already uses the three-wage minimum. It was not checked here.

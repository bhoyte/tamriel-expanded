# Whiterun at human scale

**December 13, 2026** · [A door within a gate](../pipeline/urban/Whiterun-Scale.html) · [Measured entrances and street views](../pipeline/urban/Whiterun-Contours.html#measure)

## Director’s decision

Preserve the surveyed hill, spatial relationships, waterways and major silhouettes. Set the selective expansion aside. Test the same world at different sizes relative to an ordinary door. Keep the controls of everyday life within reach. Show the difference with masonry, treads, pedestrian entrances, upper floors, workshops, market stalls and crossings. No visible people. Keep the 10,000 premise and prospective 8,000 inside separate from any demonstrated capacity.

A familiar roof can cover several uses. Preserve the public identity, entrance position and gable of Breezehome. Test side access, a service court or additional rooms where the larger volume allows. Keep the gate’s profile, four openings and separate shelters. A pedestrian wicket can make everyday use clear without moving the full doors. Check spans, headroom and structure separately. Use a landing only where a route, depth and use justify it.

## Measurements versus design choices

Four paired facade and door meshes give a centre height of 9.70 atlas units. The ordinary reference of 2.10 m is a design assumption. Each game unit therefore corresponds to 0.0119072 design metres at 1×. Apply one common conversion to the survey axes. Changing the multiplier is equivalent to keeping all survey coordinates fixed and varying the human-sized details relative to them.

At 3× the gate masonry opening is approximately 22.5 × 12.8 m at the measured section. The mature Gildergreen’s full mesh height is about 52.3 m, including geometry near its base. Breezehome spans about 24.3 × 32.2 m including overhangs. The original perimeter encloses about 13.2 ha. At 4.62× the design scale approaches the earlier atlas. Neither number establishes housing capacity or historical accuracy. The viewer defaults to 3× for illustration.

The elevation uses the surveyed roof edge and arch profile. Its gables, four lights, pedestrian door, planks and 30 cm masonry courses are diagrammatic. The channel measurement uses consecutive samples E461–469 at N390, N405 and N420. The pool uses E436–550 at N452, N460 and N467. The corresponding outer-sample distances are 5.2 m and 74.0 m at 3×. These are sampled water surfaces. Submerged geometry, actual banks, bridge access and navigability remain open.

At 1× the inner and outer gate floor references differ by about 0.63 m. The two worldspaces place their door pivots slightly apart. Resolve the transition in one continuous survey section before building. The market and upper stairs give median rises of about 24 cm at 1×. Retain the landings, then redesign flights, intermediate landings and adjacent delivery routes. A 3× copy would give rises of roughly 72 cm.

## Archived comparison

The [selective trial](../pipeline/urban/Whiterun-Contours.html) opens on the original survey. The south and east alternative increased the land passing a local relief screen from 0.172 to 1.103 ha within two chosen bands. It moved the surrounding terrain. Farm buildings and roads outside the fixed core would need individual relocation. The 278 checked placements stayed fixed. Six perspective depth comparisons lost no selected landmark samples to the ground change. Opaque geometry, especially tree foliage cards, limits this check. It says nothing about future roof obstructions. Neither the expanded land nor the earlier 607-site test is the production basis.

## Reproduction

Use the [city survey prerequisites](city_survey.md). Local measurements and pages remain private in the ignored pipeline. The original Blender scene is unchanged.

- With existing scans and depth arrays, run `python tools/human_scale.py` to rebuild the current page. Use `python tools/court_view.py` for the architectural review.
- Only if fresh measurements are needed, `python tools/selective.py --scan` reads the local master archive directory via the existing survey configuration. It also regenerates the archived terrain comparison. Blender’s Python runs the local community readers. Temporary model files are removed. The perspective comparison uses 864 × 486 samples, a 76° horizontal field of view and a 1.65 m eye height at the 1× reference.
- `python tools/check_scale.py` checks measurements, comparisons, terrain coordinates, state and both viewers. Treat the original surveyed land as the starting surface. No paid work, external distribution or production scale has been approved.

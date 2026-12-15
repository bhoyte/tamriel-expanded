# Episode 01 · Gate to Market

[Ten Unreal views and site plan](../pipeline/unreal/review/Gate-to-Market.html) · [Launch Whiterun](../Open-Whiterun.cmd) · [Project](../pipeline/unreal/Whiterun/Whiterun.uproject) · [Building register and camera positions](../production/gate_market.json)

**How does supper reach a city of 10,000?** Follow a delivery from the west gate through the Plains District to the Bannered Mare. Leave people out of frame. Trace the load using short cuts, a route line and a scale overlay. The population and shipment remain hypotheses. Establish the route before choosing narration or quantities.

## Five segments

| Stop | Detail to reveal | Evidence still needed |
| --- | --- | --- |
| Stables and gate | Split a load below the climb or continue through the gate | Compare grade, turns, queue space and handling. The outer yard is outside this first set. |
| Warmaiden’s | The same gabled work apron serves a smaller shop with adjacent trades | Screened one approach. Test the empty return and the lift to the receiving doors. Confirm dry fuel storage. |
| Breezehome | The original porch opens into a much smaller dwelling. Show its former footprint as a translucent outline. | Check both side canopies, rear path and cellar grade. |
| Lower market | Reveal the difference between roadside shops, stores, stall space and the well | Trace a delivery to the arcade. Keep drainage and fresh water separate. |
| Bannered Mare | A public stair rises over receiving doors. The hall, lodging range, kitchen, bakehouse and cooperage split the terrace. | Test the climb from receiving to kitchen. The interiors have no continuous route yet. |

## Working set

Use Unreal 5.9 and the level /Game/EP01/Maps/GateToMarket. The Outliner has EP01 folders for context, properties, daylight and lenses. Pilot Lens_Smith first. The ten cameras use the positions in the register. The saved stills are viewport captures. Keep [Craft05](architecture.md) for comparison and inherited infrastructure. Its old doorway checks apply to the Blender study alone.

The 22 designs are grouped into five editable site meshes. Revise the input rows for individual buildings. Angles rotate local +Y into the site from its front. A zero base asks the generator to fit the ground. Heights exclude finials, small roof overruns and retained entrance assemblies. The plot screen checks the plan against the road and water mask, nearby infill and other proposed pads. It does not certify all structures, roof edges, pedestrian or cart clearance, drainage, slope stability, occupancy or buildability.

Most of the level still uses simple palette materials. The gate ward adds mapped materials, natural-scale props and five local lights. Upper neighborhoods and distant terrain need context. The smaller sites expose earth cuts and empty yards. Check posts, stairs, old canopies and ground joins from both sides before filming. There is no gameplay collision pass. The road and window geometry broke up under the automatic Nanite build on this setup. Keep Nanite off on the original 20 meshes and nine new variants and additions until a comparison passes.

## Rebuild and verify

1. Close the empty Unreal picker if it holds local MCP port 8000. Verify the project path and current level on every reconnect. The local server belongs to the Whiterun editor. Use native tool discovery and the available project skills for actor placement, materials and lighting. Save before and after asset changes.
2. Run tools/episode_extract.py in background Blender on the local Whiterun-Craft05.blend with automatic execution disabled. Only local authored geometry assigned to an explicit group enters the transfer. Linked survey objects, source textures, game files and the retired study stay out. The palette omits shader networks and bevel modifiers.
3. Run python tools/episode_houses.py for the five sites. The survey origin is (330, 130, 68) m. Subtract the origin, negate Y and multiply by 100 for Unreal centimetres. The calibration tetrahedron measured 200 × 400 × 300 cm. The registered transfer files and pivots live under pipeline/unreal/transfer.
4. For fresh mesh groups use python tools/episode_mcp.py with up to four group names to print a guarded import script. Review it and supply it to the native MCP Python tool after reading its tool instructions. Existing named actors and assets are protected. Create a versioned variant for revisions. Keep the map backed up before bulk changes.
5. Check ten camera positions and save new 1600 × 900 Unreal captures in pipeline/unreal/review. Run python tools/episode_review.py and python tools/check_set.py. Use the reviewed set for layout only. The main Blender registry remains separate.

## Gate ward · December 14, 2026

[Front](../pipeline/unreal/review/Smith.png) · [Work apron](../pipeline/unreal/review/Bench.png) · [Delivery yard](../pipeline/unreal/review/Yard.png) · [Overview](../pipeline/unreal/review/Ward.png) · [Before](../pipeline/unreal/before-ward/Smith.png)

The gable, roof pitch, main entry, road alignment and house pads stay fixed. The study takes the broad eaves, central steps, deep porch and exposed work area from the local Whiterunblacksmith reference. The hearth, sign, planted edges and side platforms are design choices. The west pier has its own stone base. The new extension ties the pier into the hearth floor. The wheelwright now has a loading apron, wheel rack, rails and a parked handcart. The saddler, fuel store and cart shed share the timber pass and still need individual access work.

**Episode beat.** Start at the doors, reveal the trade sign, then cut high enough to see the house separating the customer and goods routes. Follow the cart around the turn. Cut to the steps. Getting supplies off the road still leaves a vertical transfer of 1.92 m. The two receiving platforms suggest a place to handle goods, but the logistics of lifting and moving the heaviest loads are open.

### Access check

[Sampled approach](../pipeline/unreal/transfer/ward_access.json) · [Code](../tools/check_ward.py)

The cart envelope is a trial 1.8 × 3.2 × 2.2 m with the handles trailing. The line starts on the road crossing at (281, 135), follows the lane south, turns west at a 3.5 m radius and stops at (274.75, 113). The 26.75 m sample covers 112 positions. No screened obstructions intersected the envelope. The largest sampled centre grade was 5.2% and the largest wheel crossfall was 3.9%. The first check exposed a high join and a 24 cm step. The new crown and lower tread bring the largest measured centreline riser to 16.4 cm at receiving and 17 cm at the smithy.

This is a local screen against authored surface triangles, bounds of adjacent buildings, platforms, posts and dressing. Small surface details, suspension, wheel contact, the approach to the crown from the opposite side, the reverse move, and other traffic need separate checks. Keep route_access_verified false for the whole episode. The water reservations and source road network are unchanged. The dark trough inserts are stand-ins. Check the western verge, slope behind the forge, roof colour, grade under props and the abrupt end of dressed ground before film approval.

### Assets and repeatability

Epic Games Launcher now recognizes the local Whiterun project. On December 14 the director's Fab library showed 16 entries. Only **Medieval Fantasy City Kit** by LAYA DESIGN was added under /Game/Medieval_Town_kit. The launcher marked UE 5.9 compatibility as “May work”. The selected meshes and materials loaded and survived a level reload. No showcase level, blueprint, complete house or other kit was placed. Keep vendor content and private review captures under pipeline. A standalone source distribution has no vendor files. Recheck licensing before distributing a packaged set.

- [Build](../tools/ward_finish.py) with python tools/ward_finish.py using the existing 20 local transfers. This writes ward.json, ward_props.json and nine GLBs. The four replacements retain their original pivots. WorkApron, Warmaidens, WestRoofs and Setts stay at their registered coordinates. WestRoofs and Setts also affect neighboring street shots. The five separate new actors are WardHearth, WardLane, WardReceiving, WardTrim and WardCrossing with the EP01_ prefix. The Outliner groups them under EP01/Gate Ward.
- For a fresh restore, work from a backed-up base map. The pre-change map and seven frames are in pipeline/unreal/before-ward. Use episode_mcp.py in batches of up to four to import only missing assets. Replacement groups skip actor creation. Preserve any already populated map. [ward_mcp.py](../tools/ward_mcp.py) prints scripts for the editor MCP Python tool. Use bind for materials and swaps, dressing for missing labeled props, and lights for the five local lights. Place the three additional cameras from production/gate_market.json. The verify command checks registered mesh and material references, prop, light and camera counts.
- Run bounds through MCP when the kit changes. Save the returned JSON dictionary in pipeline/unreal/transfer/ward_bounds.json. Run python tools/check_ward.py and python tools/episode_review.py. Capture each camera with Unreal in the foreground and check the actual new file and framing before changing view. The original map and renders are kept for rollback and comparison.


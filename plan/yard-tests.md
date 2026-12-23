# Europa hangar and approach

The display add-on paints new surface details on opaque draws submitted by the installed game. The game chooses the geometry, clipping, orientation and draw order. The [materials table](../tools/glide/yard.h) matches 129 combinations using a local texture identifier, color table, dimensions and format. The [surface shader](../tools/glide/yard_shader.h) computes the finish from the surface coordinates. Several craft share these materials. A finish on a ship is insufficient to identify that ship.

## What to check

* In the rotating hangar view, switch the art off and on with Ctrl+R. Check the near apron, side walls, workshop and upper lighting, painted deck lines and hatches. The replacement hull and its contact shadow should change together.
* Accept a job at Europa and launch. Look at the deck and lock as they pass the camera, the bridge and frame as they reach the edge, then the habitat, trusses, panels, window strips and service recesses from outside. Check occlusion when the camera passes behind the gantries.
* From the Kuiper side, return through the gate, dock at Europa and recheck the ship in Personnel File. Check translucent panels, surrounding sprites and the flight displays independently. Counts below include repeated presentations of paused views.

## Results at 3840 × 2160

| Desktop | Observation | Change |
| --- | --- | --- |
| `yard-a`, CPU | Five hangar finishes drew. Repeated coordinates in transits reached −8.523 and 13.683. The opening shadow still belonged to the old hull. | Allow deck and lock repeats up to ±32. Build a contact mask from the selected studio hull. |
| `yard-b`, CPU | The new mask drew in 1,995 of 2,000 opening samples. A smaller projected card fell outside the initial bounds. | Check the standard alpha blend and accept the smaller observed extent. |
| `rtx-a`, GPU | The next opening run drew the new shadow in 4,000 of 4,000 samples. Through Investigate Mine Field the first 16 finishes appeared. The bridge drew in 600 of 601 and the frame in 175 of 176 observed groups. One interval extended to 8.015 and another to 9. | Extend just the bridge and frame to ±16. Test the retained ±8 bound for unrelated finishes. Repeat the launch on the next job. |

The [contact mask](../tools/glide/contact.h) projects the new model onto a 320 × 320 grid once when the driver loads the model. Short and broad blurs give the shadow a dark center and a softer outer edge. The driver uses the game's existing placement of the shadow surface. This approximation does not follow individual landing lights or account for adjacent machinery.

At presentation 23,520 in the first GPU flight, 5,489 of 5,640 candidate ship groups had switched. Some hulls reverted briefly at the gantry. Those remaining 151 groups, the last three finish roles and other stations need separate checks. See [device measurements](../docs/gpu.md) and [the saved pilot trial](sol-training.md#investigate-mine-field).

## First Fringe hangar

Relaunch the [Hub Escort checkpoint](mako.md#checkpoint-4-and-sable-18) on the `rtx-sable` desktop. Enter the hangar from the new control room and switch the art off and on before launching. The first berth uses a different set of floor tiles, bulkheads, rails, hazard stripes and lamps. [Yard](../tools/glide/yard.h) checks 22 surface keys against palette `84e3470c` and the expected sampling state. All seven new finish roles appeared in `sable3-yard`. The shadow used a local plan projection of Sable 18. The hangar drew the model on 413 of 413 recorded placements in this run. This observation covers the spinning preview. The departure, next station and shadows under other models need separate checks.

## Leaving Alpha and crossing Farpost

For `hub-depart` use the [first Fringe route](world-tests.md#first-fringe-route-at-2160p). Coverage here means finishes on the original surfaces. All ten finish programs appeared in flight. A surface is eligible only if its material, palette, dimensions, format, depth and sampling range agree.

| Location | Observed key combinations | Flight result |
| --- | ---: | --- |
| Alpha and shared station surfaces | 97 | All 31 opaque keys in the departure sample at index 12 had a match. The last runway view at index 23 matched 37 of 37. A different structure using the same palette in Farpost had only six matches among 12. |
| Star Patrol Farpost | 41 | Both arrival samples 17 and 19 matched 25 of 25 keys in the local station palette. The materials include window rows, radiator fins, utility bays and frame members. |
| Scrap Yards | 14 | Arrival sample 18 matched all 13 opaque salvage keys visible at that angle. Three independent finishes separate oxidized panels, bare fittings and the remnants of machinery. Wires and cutout surfaces retain the original draw. |

The initial outer launch shot exposed the original craft. The first visible material family at distance differed from the close camera. As the hull approached, 13–15 familiar patches appeared at an unsupported depth. The renderer restored those groups. The [Hub Escort tests](hub.md#the-route-and-the-camera) describe the later depth correction and the separate checks needed for this transition.

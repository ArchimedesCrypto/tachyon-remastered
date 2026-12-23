# E02 · moving material studies · 2026-12-23 UTC

## Initial three surfaces

`skin-a` used the same [Steam build and private Wine lab](glide-control.md) at 640 × 480. The [Blender recipe](../tools/studio/surfaces.py) generated original [lagoon](../assets/studies/surfaces/r01/lagoon.png), [ceramic](../assets/studies/surfaces/r01/ceramic.png) and [copper](../assets/studies/surfaces/r01/copper.png) maps. All were drawn from authored panel dimensions, bevels, hinges, topcoat, fasteners, grilles and seeded brushed grain. No retail image, mesh or audio was imported into Blender.

The three tags occurred in the Sol hangar, on the launch ramp and on the F2 exterior. After returning from Configure Ship, the steady hangar used a second palette. The initial exact-match rule left that variant stock. The launch ramp and exterior used the flight palette. The blue finish appeared on the larger curved wing, the light finish on central strips and the orange on the opposite pod. The cockpit and usual objectives remained visible. The original engine glow still appeared through exterior turns.

`f2-second`, `f2-home`, `paused-on`, `paused-off` and `mid-pause` are private evidence labels. With Pause held as a game state, the toggle changed 50,254 pixels in the close-up. The off capture matched the earlier off capture exactly. A second angle still showed the three maps. Strong illumination drove 9,413 of the changed pixels to at least 250 on every color channel in the on capture. Reduce the white point and compare at the same angle before judging the finish. Other hull panels remain visibly low resolution.

**Result.** The renderer can change individual textures on the flying craft while using the original geometry and lighting. This does not qualify as new geometry, instance identification or an approved ship. A different ship using the same material could also change. Verify the second palette and restrict the material combinations before expanding the trial. The lab session was removed and the reference scan matched.

## Second pass

[Seven original finishes](../assets/studies/surfaces/r02) were built with `python -m tools.studio finishes r02`. The second pass reduces bright paint compression under the original vertex colors. Blender regenerated both sets from code on the development machine. All ten decoded images matched the committed pixels. No human approval is recorded.

- `finish-a` at 640 × 480. The log confirmed all seven maps in the hangar. The flight retained the centered cursor, the opening view and the Glint laser. A settled F2 close view changed 125,773 pixels when switching the study. None of those pixels exceeded the previous near-white threshold on all three channels. The angle and surface coverage differed from the first trial, so this is a separate visual observation.
- `finish-b` at 3840 × 2160 with a 2880 × 2160 viewport. The test exercised both states in the hangar, launched Instructor Training, returned a 540-velocity cockpit frame, then switched off and back on at four F2 angles. The hull, drive, weapon, game lighting, camera and other scene assets remain the game's. The surface changes followed the moving geometry.
- The first table had 29 unique tags and 54 observed tag/palette combinations. The sampled hangar and first exterior matched all 25 and 27 qualifying groups respectively. An aft view had one missing single-triangle group among 29. The same 32 × 64 tag also occurred in earlier exterior runs. It is included as a rail finish in the subsequent table, now 30 tags and 55 pairs. Recheck coverage on subsequent runs. Blended effects, flat-depth cockpit parts and more distant variants remain separate.
- A paused exterior still animates its plume. The first and repeated enabled UHD frames differed at 64,327 pixels confined to a 379 × 359 area around the drive. The hangar also continues to animate. Comparing static elements or a matched pair is essential. No pixel equality is claimed for animated regions.

There are still abrupt paint transitions across UV seams, a stretched metal surface through the central strip and limited texture detail on small panels. This is a diagnostic livery. It provides no proof of individual instance recognition or replacement of the underlying model.

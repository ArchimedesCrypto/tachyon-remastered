# Ring Training Course at Letzer

[Sky](../assets/studies/orbit/r01/cinder.png) · [Ring surfaces](../tools/glide/course.h) · [Ring shading](../tools/glide/course_shader.h) · [Ship placement](../tools/glide/sable.h)

## Reproduce the run

Start with the pilot at Alpha after [Hospital Emergency](hospital.md), accept Ring Training Course and enter the hangar. The isolated `rtx-orbit` pilot has checkpoint 2 before accepting and checkpoint 3 with the job selected. Fly the Mako, use autopilot after the launch camera returns to F1 and confirm the single jump to Letzer Training Sector. The first ring starts the timer. The installed game sets the course, advances the count and awards the bonus. The add-on receives ordinary display draws.

- On the earlier `rtx-orbit` flight the first timer started at 2 minutes 5 seconds. The Mako cleared all 75 rings. The `r1-finish` result displayed 336 credits, including 36 for the 18 seconds remaining. The second course opened after the next gate. Its timer ran out following contact with a ring. The counter continued to advance on crossing rings after the timer turned red. No new pilot balance or banked reward has been confirmed for this job.
- At 3840 × 2160, the active 4:3 picture is 2880 × 2160. The `rtx-letzer` comparison at `lt2-hold` used one paused view of ring 2, 2 minutes 3 seconds left. Comparing the next rings exposed dim indicators on the first pass. The four short amber lamps now have a bright center with a softer halo. The game still draws the long navigation lights.
- In `rtx-transit` the `tp3-lit` pair shows the revision on ring 3, with 2 minutes 2 seconds left. Verify ship speed 550, the bend to the right, legible objective text, four short direction lights and a dark lower cockpit. The art switch changes the sight, lower console, star field, rail finishes and ring preview together. The driver recorded all three illuminated states and the dark state with zero reported material fallbacks. These counts include paused frames. The test covers the forward course approach. Additional rear surfaces, collisions, later courses and the final score on the revised build require separate checks.

## Rendering

The original [Cinder study](../tools/studio/fringe.py) uses a warm filament crossed by a cyan shock front. Slot 17 is a 2048 × 2048 RGB image. To regenerate it, choose an unused output path.

```powershell
python -m tools.studio.atmosphere cinder .local/studio/letzer-review.png --width 2048
python -m unittest tests.test_worlds tests.test_renderer
```

The opaque finish recognizes 21 materials at the measured distances, including three groups of synchronized light phases and one shared rest state. The checks include dimensions, palette, format, batch size, projected depth, UV range, display mode and driver state. The artist controls the colors and pattern in the shader. Independent additive lights, depth, the course trigger and collision behavior stay with the game. No timer is synthesized.

## Sable at the gate

The Mako changes detail as it approaches the gate, then changes material family in the tunnel. The two scenes need separate checks. The approach uses the cinematic frame and the ship's visible landmarks. The tunnel needs a queued wall in that same rendering group. A separate check handles the narrow visible edge of the nozzle where the aft post is independently visible. Each draw estimates a fresh orientation. No pose carries across an offscreen interval.

- The first `rtx-transit` run showed 44 restorations before entry. In the denser `tp2-passage` run, replaying the recorded bounds against the revised C++ checks accepted all 54 approach samples. Replaying 186 tunnel observations from earlier sessions accepted 168 and rejected 18 incomplete or edge-clipped groups. These are checks of bounds, without the live renderer's ordering and depth tests.
- In the fresh `tp3-hop` run the 460 candidates from the hangar and launch all drew. The gate and tunnel brought the total to 687 candidates, with 674 new hulls and 13 restorations. All 62 approach candidates and 152 tunnel views used Sable. Twelve clipped groups and one additional close view still used the original ship as it passed the camera. The deferred lights peaked at 228 calls without overflow. No aircraft identity is inferred in a crowd.
- This run used driver SHA-256 `b293292425241b9aea019e0993c0ed9dbe55cfee2cde03b3effece5e5d95efb5`, local commit `e51dc68`. Keep the general jump handoff and depth checks open. No full-campaign continuity claim follows from this shot.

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

## Alpha to Star Patrol Farpost

The first jump of Hub Escort uses the same tunnel camera family as the earlier training test. The destination and approach are different. To repeat, use the [fine Mako setup](mako.md#fine-mako-from-the-alpha-cockpit), fly out of Alpha, select F1 and engage autopilot. Compare the orange pods at entry and on the way out, the illumination at the right edge and the return of **Escort Venetian**.

1. In `rv5-jump` the camera produced 15 restorations including two during approach, one complete bow touching the bottom of the letterbox, eleven edge views and a distant exit. `rv6-jump` and `rv7-jump` recorded 23 problem groups with and without earlier F2 switches. At the extreme the renderer saw a tiny piece of one aft support and just the end of the jet.
2. The [close pass](../tools/glide/sable_pass.h) compares the current glow and plume with the stern, depth and visible surfaces. It requires the same group's tunnel wall. When the last opaque surface disappears, the light can continue briefly over a separately observed tunnel without creating another hull. No stored pose is reused. Clipped views are estimates. The gap between the two designs' silhouettes reached 70.5 logical pixels on the left edge of the visible area. That measure includes the designs' different widths.
3. Replaying the 23 groups through the C++ test accepted 22 cropped groups plus one complete group. Removing the wall or the support disabled all 22 corrections. Both bundled and fine Sable had a minimum projected depth of 5.62 or more at the vertices, and 5.35 or more over the conservative section bounds, including both levels of detail.
4. The first live pass with `483ef96` drew 666 of 667 candidates. It included 11 clipped hulls, ten glows, 11 powered jets and three separate exhaust-only views. In `rv8-jump-shots`, shots 55–61 showed Sable. Shot 62 showed a single return of the original after a tunnel particle arrived amid the distant surfaces. The next run (`rv9-jump`) drew all 167 identified tunnel groups, including eleven close corrections. Four additional frames showed only the end of the plume. The five earlier zoom restorations did not increase during the crossing.

5. Repeat with `239fc2c` (driver SHA-256 `ca8751d02567b0155d8f706f3f9dc06a52a6e01e29129dca8561b1650c7ea2b8`). In `rv10-jump` both tunnel intervals counted 155 drawings in total. The last interval included 11 clipped hulls, ten flares, 11 jets and three separate plumes. The single restoration from the [return zoom](mako.md#fine-mako-from-the-alpha-cockpit) did not increase during travel. On arrival the active objective changed to escort the Venetian.

6. On `73b34e4` (driver SHA-256 `1df46f01663fff96889b0a80d46d8178fc23afa89251fbe3f80a8baf060191a4`), `rv12-jump` ended with all 1,593 recognized groups drawn through frame 2,040. Of those, 120 were in the tunnel. The edge counter reported nine hulls, nine flares, nine jets and three separate plumes. The independent 223-sample survey timed out. The renderer log, arrival survey and 109 private camera captures survived. Keep the five observations outside the fit on the way back into F1 open.

7. Repeat the return to F1 and engage autopilot with both fine models and `d8fe934` (driver SHA-256 `7c05774219cadb5041655c3db963ede05c7b36e97fe60e2fdca32f2138b263a1`). In `rv16-jump` and `rv17-jump` all 1,674 recognized groups drew through presentation 2,160 in each run. Both surveys captured 223 samples. Both counted seven opening views, 11 clipped hulls, ten flares, 11 jets and three separate plumes with no rejected edge views. The tunnel totals were 171 and 170. Both flights arrived at Star Patrol Farpost with the escort objective. The [separate count of distant observations](mako.md#return-to-the-cockpit-before-farpost) also had no misses. Each exit retained the pilot bytes. The second run reloaded the same 26 components.

These observations use private local flight captures, with the original simulation controlling travel and objective changes. They do not establish the accuracy of every crossing or of all cinematics.

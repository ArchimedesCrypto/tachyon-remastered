# Mako side-clipped exhaust (#42)

A side cut can turn the twelve-triangle stock jet into a 15-18 triangle batch. The cutoff locates the edge of the original mesh. Let the flight shader use its own throttle curve to determine the replacement length.

Only consider a side cut in a full-sky flight view after the fitted Sable and its intact 32 px lamp have drawn in the same frame. Require the flight P8 jet, additive blend and valid modulation. The measured aft axis must exit through the observed side within the original plume length. Reject cuts near the socket, mixed edges, clipped lamps and duplicate jets. Retain the standard renderer for uncertain passes.

The side cut also requires the widened world projection. Use its horizontal bounds for this replacement only. Keep the vertical limits, depth test, throttle response, ordinary 4:3 and rear zoom paths unchanged.

During the transition from the cockpit, the renderer can fit an oblique camera angle using the existing handoff path. Accept this pose only during its original time window and with the same lamp, material, geometry and projection checks. In 160 historical summaries with a side cut, 83 passed the initial pose and lamp checks in a regular view. Another 19 needed the handoff window. The other 58 had clipped lamps. These counts describe eligibility before individual jet vertices and blend state are checked. The renderer logs successful side jet submissions at shutdown.

## Exterior brightness and the steep left view (#61)

The powered quarter views showed roughly a factor of two at the old edges. The left idle sky also stepped from about 11 to 22 blue levels across the same boundary, well above the exhaust. The central rectangle matches the game's closing brightness quad (logical 0–639, raster x=480 to about 3355). A second jet would not explain the idle sky. The driver consumes a successful effect submission, and the lamp and jet flags prevent another replacement of the same pass. A separate rejected batch can still reach the original renderer.

The cockpit already widened that final flat blend. Without a wide cabin the original quad stopped at its submitted vertices even inside a widened world projection. Apply the same blend once in a verified wide Sable exterior, including idle. Require a current flight hull, full sky, ordinary flight projection and full clip. Keep the existing cockpit path and the game's blend function. No nozzle, camera, hull scale or jet gain adjustment is needed.

The square streak and displaced orb are a separate unresolved case. The closest fit records (2156 and 2220) show the flight lamp tag next and an outgoing axis crossing about 0.88 units from the socket. This passes the pose test. The records contain no subsequent lamp or jet vertices. The appearance is consistent with stock fallback, but cannot identify a clipped lamp, a failed jet gate or an extra pass. Keep ambiguous batches on the original path.

With `LabMako.trace`, correlate `Mako light` by frame with `Mako1`. Up to 4096 records cover flight lamp and jet signatures of 1–24 triangles after a live Sable, subject to the existing candidate trace limit. `used` is the prior hexadecimal pass mask (1 lamp, 4 jet, 10 intact lamp qualification). `valid` means all vertices passed sampling, `edges` counts outgoing versus total cuts, `side` tests side eligibility and `cut` tests jet geometry. Only `result=side` confirms a replacement side draw. A failed sample has partial extrema. Missing lines cannot rule out other materials or batches filtered before effect dispatch.

## Verification

1. Run `python -m unittest tests.test_renderer.RendererTests.test_registration_rejects_ambiguous_and_incomplete_groups` for synthetic left and right cuts and rejection cases.
2. On Windows with the cached driver headers, run `python -m unittest tests.test_mako_continuity`. The x86 WGL fixture fits both broadside views, submits the light passes, clears the halo and checks the jet beyond each former edge and compares adjacent columns across it. It installs the flight projection directly because the harness stubs WorldView.
3. Run `python -m unittest tests.test_widescreen_seams` for closing-blend intensity across both margins before and after scaling. The fixture uses a synthetic doubling blend. Check the actual game blend and the steep left view in live QA.
4. In an isolated flight session, check both F2 quarter views at idle, cruise and boost. Look for a continuous fade from the three mouths without a central stock streak. A short jet may fade before crossing the former boundary. Repeat at 4:3, in rear zoom, with the scanner visible and with a different ship. Leave ambiguous clipped-halo cases on the original path.

# Mako side-clipped exhaust (#42)

A side cut can turn the twelve-triangle stock jet into a 15-18 triangle batch. The cutoff locates the edge of the original mesh. Let the flight shader use its own throttle curve to determine the replacement length.

Only consider a side cut in a full-sky flight view after the fitted Sable and its intact 32 px lamp have drawn in the same frame. Require the flight P8 jet, additive blend and valid modulation. The measured aft axis must exit through the observed side within the original plume length. Reject cuts near the socket, mixed edges, clipped lamps and duplicate jets. Retain the standard renderer for uncertain passes.

The side cut also requires the widened world projection. Use its horizontal bounds for this replacement only. Keep the vertical limits, depth test, throttle response, ordinary 4:3 and rear zoom paths unchanged.

During the transition from the cockpit, the renderer can fit an oblique camera angle using the existing handoff path. Accept this pose only during its original time window and with the same lamp, material, geometry and projection checks. In 160 historical summaries with a side cut, 83 passed the initial pose and lamp checks in a regular view. Another 19 needed the handoff window. The other 58 had clipped lamps. These counts describe eligibility before individual jet vertices and blend state are checked. The renderer logs successful side jet submissions at shutdown.

## Verification

1. Run `python -m unittest tests.test_renderer.RendererTests.test_registration_rejects_ambiguous_and_incomplete_groups` for synthetic left and right cuts and rejection cases.
2. On Windows with the cached driver headers, run `python -m unittest tests.test_mako_continuity`. The x86 WGL fixture fits both broadside views, submits the light passes, clears the halo and checks for shader output beyond each former edge. It installs the flight projection directly because the harness stubs WorldView.
3. In an isolated flight session, check both F2 quarter views at idle, cruise and boost. Look for a continuous fade from the three mouths without a central stock streak. A short jet may fade before crossing the former boundary. Repeat at 4:3, in rear zoom, with the scanner visible and with a different ship. Leave ambiguous clipped-halo cases on the original path.

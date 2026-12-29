# In-engine widescreen cameras (#38)

The launch and transit captures at 1920×1080 have content at x=242…1677
and y=137…943. The deployed build manifest matches the presentation and
staging sources at 62fc81f. The log shows a 1920×1080 presentation and
station geometry before the first cockpit. It does not record each draw's
viewport or whether `flight` was set.

Those bounds match a camera clipped to x=1…639, y=61…419 in the game's
640×480 coordinates, rendered at 2.25 pixels per unit with a 240-pixel
horizontal offset. The game has already clipped the geometry before Glide
receives it. The clipping planes also appear in `orbit::Samples` and the
launch and passage registration code.

## Why the previous expansion could still leave four bars

The generated `GLRender.cpp` asks `canopy::submit` about cockpit art, then
classifies original triangles before placement. A cockpit-less draw can set
`flight` through a dome or perspective triangle. That flag alone cannot
fill the image. The ordinary wide projection keeps the original pitch,
so x=1…639 still lands inside the safe area. The sky-only projection widens
the background independently. The old scissor explicitly retained the
vertical mask. When only the vertices were clipped, the same blank rows
remained even without scissoring. The old test supplied a wall extending
outside the game's clip and excluded the masked rows from its pixel check.

`chaseview.h` and `tunnelview.h` help match ship poses. Neither controls the
camera. A later `placement::flush` opens its own `WorldView` and can see a
restored Glide clip with no cockpit or sky argument.

## Projection and verification

In wide mode an eligible world draw can identify the camera through a
full-width inset viewport or scissor, a symmetric zero-depth backdrop,
or a perspective batch spanning the camera's vertical limits. The first
accepted world pass selects the projection through swap. The 358-unit
interior height gives a centered width of 636.44 units at 16:9. Cropping
about 0.78 units per side gives equal X and Y scale for the background,
original triangles and replacement ships. This renders directly at output
resolution without recovering any geometry outside the submitted camera.
Classic mode retains its original clip and scale.

Run `python -m unittest tests.test_widescreen_cutscenes` on Windows with
the pinned OpenGLide source cache, x86 MSVC and WGL. The synthetic fixture
checks full-frame coverage, marker proportions, deferred mesh depth, state
restoration and classic bars at three desktop sizes. For live confirmation
repeat launch and gate transit, including the transitions back to flight.
An opening wipe or a camera split across draws without an identifiable
initial clip still needs live inspection.

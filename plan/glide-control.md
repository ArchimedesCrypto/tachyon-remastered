# E02 · Glide controls · 2026-12-23 UTC

Same Steam 19321 edition, job, loadout, Wine image, fresh pilots, keyboard and virtual mouse as the [Direct3D and software controls](sol-control.md). The [local renderer build](../docs/glide.md) is OpenGLide 0.09rc9, x86. All Glide runs request `RES=0`, `USE_HARDWARE=1` and `HW_TYPE=1`. The 3dfx module alone can load without a working renderer. Require Wine's successful `glide2x.dll` load, OpenGLide's renderer report and the correct window geometry. Mesa 25.0.7 llvmpipe reported an OpenGL 4.5 compatibility context with 32 color and 24 depth bits.

| Case | Observed behavior |
| --- | --- |
| No Glide library | The 3dfx module was present but the library failed to load. Discard as evidence of acceleration. |
| dgVoodoo2 [v2.87.8](https://github.com/dege-diosg/dgVoodoo2/releases/tag/v2.87.8) | The default and experimental windowed D3D11 configurations failed before the menu on this Wine system. No native Windows conclusion. |
| `glemu`, `glide-full`, `still-640` | Windowed mode had a vertical offset. Fullscreen restored the original input origin. The fresh 640 × 480 control flew clear of the station toward the planet at 540 velocity, pointer at (320, 240). F2 and orbit worked. |
| `glide-2x` | At 1280 × 960 the menu cursor drew at twice the input coordinates. Selecting Single Player worked at (325, 209). The scaled physical point was wrong. |
| `glide-uhd`, `repeat-uhd` | At 3840 × 2160, the 2880 × 2160 client began at (480, 0). The Orion, 6,000 credits and Glint loadout appeared normally. F1, F2, Delete, Home and Insert changed views. The pointer held at (639, 500) in flight. The ship turned into the station without steering. |
| `uncentered` | Same fault with no window move. Centering the window did not cause it. |
| `small-uhd` | The same UHD desktop with a 640 × 480 client restored straight flight and the (320, 240) pointer. |

The UHD viewport is 4:3 with 480 pixels on either side. OpenGLide changes the viewport resolution. The existing art and HUD retain their original detail. The test does not establish a wider field of view. Captures remain in the ignored lab directory. No user profile or game file was changed. The controls and the first renderer checks took about 25 minutes of elapsed lab work.

**Investigate.** Keep the game's input window at the original size and test a separate drawable. Recheck straight flight, menu alignment, an intentional turn, F1 and F2 before accepting any high-resolution control. The failed variant cannot count as a passing flight. A working control still requires separate testing of live asset substitution, camera identity, depth, audio and mission parity.

## Corrected UHD control

Two fresh launches, `canvas-uhd` and `verify-uhd`, retained the game input window at 640 × 480 and presented the full 2880 × 2160 viewport within a separate 3840 × 2160 surface. Both departed the station, pointer at (320, 240), planet ahead and velocity about 540. The second used the [automated window checks](../tools/lab/session.py). Full-resolution private captures measured 3840 × 2160 including the two black bars.

The first run also exercised F1 trim, F2 exterior, Delete and Home orbit, F1 return and a deliberate mouse turn. Eight moves from the logical center to (356, 240) at 160 ms intervals moved the planet left relative to the stationary reticle. After release, the pointer returned to center, and the view stayed on the new heading. Right arrow alone gave inconclusive movement. Both sessions were removed and the baseline passed again.

**Pass for the 4:3 control only.** The experiment fixed the observed continuous turn. It leaves field of view, pixel-accurate aim, input latency, joystick, focus changes, audio, GPU performance and native Windows unverified. The captures still show original art. E02 remains under investigation.

## Material identity observations

Run `survey-a` followed the same training route at 640 × 480 with the on-demand [survey](../docs/glide.md#single-frame-material-survey). The loadout had one 256 × 256 texture, used for two triangles from (176, 50) to (332, 289), with the same tag on both samples. That tag was absent from the sampled main menu, cockpit, HUD and two exterior frames. This is a candidate for an independent image experiment.

The palette common to most of the visible hull also occurred on four cockpit materials with flat depth. Toggling off the cockpit removed those draws. The first two exterior samples had 30 distinct materials with that palette, 28 in common. A further series gave 28, 28, 32, 29, six and finally one as camera and distance changed. The corresponding submitted triangle counts were 341, 342, 531, 317, 137 and eight. The last two frames had very little visible hull. These are batch counts after projection, culling and clipping. They cannot be mapped one-to-one to archive level numbers.

The survey cannot distinguish two objects sharing a surface. It sees projected vertices without an explicit scene graph. The original Direct3D run established a working control. A [later Direct3D measurement](graphics-paths.md) found only transformed positions in the sample. The production geometry decision remains open.

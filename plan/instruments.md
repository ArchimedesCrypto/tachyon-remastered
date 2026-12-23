# Sol flight display trials

This is an original instrument design on the installed Steam build 19321. The 640 × 480 coordinate system remains fixed. The 2160p profile maps each unit to 4.5 pixels and adds 480 pixels at the left and right. No game data is written. Captured frames remain private.

## Sight and shield proof

Local x86 OpenGLide build `124125c8b1b3`, test sessions `cue-b` and `hud-b`. On a new pilot, accept Instructor Training, launch, enter the cockpit, press 0 and pause. Save the frame, use `art off`, capture again, use `art on`, then capture once more. Compare all RGB samples on the same desktop. These are paired measurements of an initial isolated implementation.

| Desktop | Changed sight pixels | Changed shield pixels | Different pixels elsewhere | First study vs restored study |
| --- | ---: | ---: | ---: | ---: |
| 640 × 480 | 301 | 2,539 | 0 | 0 |
| 3840 × 2160 | 6,556 | 52,255 | 0 | 0 |

The screen-space intercept is the game's fixed sight rectangle at (301,223) with extent 37 × 37. The new mark is centered at (319.5,241.5), the center of that rectangle. This preserves its position. Lead prediction, hit testing, heading, lock color changes and target selection remain game controlled. Unknown sight colors retain the source draw.

The independent Kite planform and two arcs take three separate RGB signals from the hull and shield regions. Their boxes must be complete, flat, correctly ordered and unchanged in size. The three components cannot be inferred from a partial batch. The underlying level must remain zero and all six colors on each rectangle have to agree. Unknown layouts and missing models retain the game display. The radar background identifies the expected HUD in the current frame. Test the palette again under damage and verify the two shield arcs independently before signoff.

In the first test the game brightened saturated colors again at the end of the frame. Measured full-green output on the custom display was (46,255,255). This motivates compensating newly designed display colors in later revisions. These measurements cover registration and reversibility. Other hulls, accuracy during combat and extended cockpit states remain under test.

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

## Radar and power panels

In the earlier `cue-b` session, use charge transfer during flight. With the afterburner active, G and a power change produced hull, forward and aft green levels of .50, .41 and .41. Holding U for one second changed these to .50, .50 and .33. Holding J for two seconds changed them to .50, .35 and .50. This confirms the indicator order. It leaves the game's recharge active.

Local build `0a69e1ee46f0` adds the radar underlay, target pane, warning and weapon wells, charge ladders and power rows. All ten groups matched for 720 consecutive observed display frames in `cue-c`. Cycling the power settings and using the afterburner gave a 43-unit right ladder, a 60-unit left ladder and 74, 74, 74 and 80-unit rows. A selected buoy, its image, navigation arrow and target markers remained visible. Some selections have an additional original outline and small auxiliary details. Lettering was still original in this trial.

A paused `hud-c` comparison changed 1,250,909 pixels at 3840 × 2160. The changed pixels were all within the sight or lower instrument envelope. Full hull green reached (22,228,138) after gain compensation. Comparing study frames before and after a toggle showed a two-pixel fluctuation between RGB 0 and 2 at (1910–1911,1441) above the center display. It also occurred comparing the two original captures. Consecutive stable study frames matched. Do not require a static world from an arbitrary pause.

## Flight lettering

Build `bad27d2613ef` renders the covered characters from Barlow Semi Condensed SemiBold. The [font builder](../tools/glide/typeface.py) rasterizes 94 printable ASCII characters with padding. The [cell table](../tools/glide/glyphs.h) identifies supported labels, small copy and speed digits by visible graphics page and cell. Each character keeps the position the client chose. Unrecognized cells, invalid quads, nonuniform colors and unavailable masks preserve their original batches. The game continues to select and time all messages.

- In `type-b` the selected buoy stayed at range 8.90, speed and thrust stayed zero, and the study returned identically after a paired toggle. In `type-hd` the paired images showed range 4.51, velocity 94 and thrust 0 in both versions. Neither margin changed.
- The implementation has deliberate gaps. In a stable paused `type-hd` sample, 188 of 234 candidate character draws used the new font per frame and 46 retained the game path. Counts are submissions, including shadows and repeated draws. They are not a percentage of completed language support.
- F1 toggled the physical cockpit independently of the readouts. F6, F7 and F8 removed both the instrument stack and the four foreground cockpit layers for the left, right and rear views. The forward view restored them. The first flight used the same foreground dimensions at rest, after acceleration and after turning. Verify other palettes, warning changes, language variants and resolution settings separately.

## Modeled forward cabin

The [new Blender scene](../docs/art-workflow.md#kite-07-forward-cabin) was lit and rendered in Cycles for the existing fixed forward camera. The active driver holds three opaque foreground layers on its own GPU render target. It presents the two new bands only when the fourth window layer agrees with the camera, order, palette, depth and footprint. An interrupted group restores its buffered layers before any subsequent unsupported draw. Behind the sight the world still comes from the game. This treatment does not introduce head tracking or animated canopy reflections.

Build `801c5f223b74` ran in three disposable sessions.

| Session | Observation |
| --- | --- |
| `dash-a` | 2,640 forward matches and draws, with no restorations at that checkpoint. F1 clear, F6 left, F7 right, F8 rear and F2 exterior omitted the assembly. The first F1 after F2 retained the prior clear setting. Another F1 and the end of a training cutaway restored the modeled cabin. |
| `dash-hd` | 1,200 matches and draws at the logged checkpoint. Two paused study frames matched across all 8,294,400 desktop pixels. A toggle changed 2,152,873 pixels including the cabin, instruments and text. The side margins stayed identical. |
| `dash-bad` | The test flipped one byte of the CAB1 payload in memory before staging it. The driver rejected the checksum, kept the installed cockpit on all 240 measured forward frames and retained the other new HUD elements. |

A desktop created before this revision has no cabin file. Start a separate session to keep its pilot. Use `.\Play-Tachyon.cmd --session cockpit`. This project still needs other palettes, lenses under combat damage, high angular rates, targeting checks and artist review.

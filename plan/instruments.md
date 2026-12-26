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

### Violet and phosphor palettes

The Orion now draws its frames, radar and captions in violet with a magenta sight, and the Mako draws them in phosphor green. Both follow the rounded frames, open radar rings and sight outlines of the original displays. The panes are translucent smoke over the modeled console. The live indicator colors pass through with a smaller hue correction, so a full green reading now stays green where earlier revisions shifted it toward teal. The measurements above predate this palette. It was checked by compositing the drawing code over both cabin renders with sample readings. It still needs a paired flight capture in each ship.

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

## Bank and pitch study

The live game changes the footprint, parallax and topology of several cabin parts during movement. [Motion](../tools/glide/canopy.h) uses the clipped overhead width to estimate pitch. The relative shift between the overhead and the console measures bank independently of horizontal steering. The sill and window give independent consistency checks. A thin strip can appear under one or both ends of the console. All parts still have to arrive in order with the correct material, camera depth, blend mode and triangle count.

| Trial | Driver prefix | Forward matches | Displayed | Original restored | Moving displays |
| --- | --- | ---: | ---: | ---: | ---: |
| `lean-b` | `857ed2d4b96d` | 720 | 702 | 18 | 520 |
| `lean-c` | `83ec1bb7b86b` | 960 | 947 | 13 | 776 |
| `gate-b` after travel and bank test | `3b862d4f37a3` | 23,520 | 23,492 | 28 | 3,376 |
| `lean-e` first roll and turn | `5f45bf65d150` | 720 | 720 | 0 | 557 |
| `lean-e` including steeper dive | `5f45bf65d150` | 2,160 | 2,159 | 1 | 1,996 |

The trials have different mixes of stationary and moving frames. In `gate-b`, six of the restorations occurred within a 720-match interval including the compound turn. A full trim strip in one of the sampled positions extended up 1.7 logical units while the other end of the console moved up just 0.6. Measuring both edges separately resolved this example. The one later interruption in `lean-e` was a three-triangle partial strip. Check that a subpixel sliver can appear at either side after accounting for the console translation.

In `lean-f` driver `15ce0a78ca78b776258fbce451591773277cdf484c9f62a9ba1d2bef1e02725e`, alternate E and W while steering up, down, left and right in a fresh 640 × 480 flight. Repeat three groups of twelve changes in direction with short, medium and long holds. At the 2,400-match checkpoint, 2,400 displayed, 2,040 used the moving treatment and zero restored. Pause during the last bank and switch the art off and on. The two study images matched exactly. At 3,120 matches the counter still showed zero restorations. The moving count of 2,760 includes repeated paused views. Other hulls and combat damage require separate trials.

## Shifting sights under acceleration

The fourth Security Breach flight exposed a second source of fallback. At a paused Crow 5 range of 1.20, 36 observations in `kite-b` showed that the radar, sight and gauges shared a small integer displacement. The overhead and lower cabin shifted independently. One sample had the radar at (258,378) and the sight at (302,222), both offset by (+1,−1). The original stationary rules missed the entire HUD. A boost trial `sway-a` exposed a larger jolt of three logical pixels in either direction.

Use the position of the original black 129 × 87 radar backing as a temporary reference. A [small translation](../tools/glide/instruments.h) is accepted only within three pixels of its normal position. Subsequent groups must still match their complete layout at the same displacement. The renderer restores its model-view stack between draws. The numeric font checks its bounds in local coordinates, keeping the submitted text position. The [cabin](../tools/glide/canopy.h) independently checks pitch against the sill and console to allow the whole assembly to move up or down by one logical unit. Neither estimate persists into the next frame.

For `sway-b` use driver `a0f78503f9fc204bd51ce51223482f18e94d4ea4bc974ea9aca89bbbd299339c` at 640 × 480. From a stop in Instructor Training press Tab, pause after 0.22 seconds, then release Tab. Thirty surveys covered all eight nonzero combinations of 0 and ±3 along the two axes. Alternate E and W through sixteen turns and use four short bursts. At the 2,160-display checkpoint the renderer counted 1,769 shifted displays, 2,160 sights, 2,160 shield displays, 2,160 sets of meters, 342 moving cabin frames and no cabin restorations. Some draws are repeats. The cabin and instrument samples under acceleration are different from actual weapon impacts.

`python -m unittest tests.test_renderer` exercises 49 translations including malformed positions, size and tone, speed glyph positioning, and the two observed whole-cabin shifts. Recheck long combat turns and damaged instruments at 2160p separately.

## First Fringe flight

In `rtx-sable` load the [Hub Escort pilot](mako.md#checkpoint-4-and-sable-18) with the two Glints. The [Sable layout](../tools/glide/courier_dials.h) requires a new cockpit and its own radar anchor in the same frame. The HUD follows an integer displacement of up to seven logical pixels. The first two legend panels must precede 14 separate instrument backgrounds. A single wrong panel keeps the original group visible. Radar echoes and the target miniature are always supplied directly by the game.

- `sable6-panel` held speed 504 and Alpha Starbase range 0.45 with either choice of art. The center of the optical mark measured (321.3, 240.4) in an original frame. Center the new sight at (321.5, 240.5), 1.5 logical pixels above the center of the clip. Both Glints use a seven-pixel source text row. The thirty-two-bit renderer now recognizes a separate small style at those two positions.
- A zero throttle input collapsed the last two triangles sharing a group with the sight. In `sable6` the renderer presented the new sight just 75 times in the first 240 displays. Ignore only the exact pair of zero-area triangles at the edge of that throttle bar. During `sable7-brake` and `sable7-pair`, select Alpha Starbase, change the weapon link state and fire. All 1,680 measured frames used the new sight and shield display. The charge indicators drew in 1,668 frames. The original bars stayed visible in 12. The two weapon-link states retained the visible X or absent connector. More ammunition and equipment combinations need checking.
- Playback build `8b4ad0201590e0aad3cfeaec6a37b2b36c954762a0c61d964445b49355afeb4c` passed a second check in `rtx-second` with `rtx-a` checkpoint 2. Orion appeared in the Europa hangar, the Kite console and HUD appeared on departure and the two engines lit under power in F2. The first 233 recognized characters drew with no fallback. Of 651 reported ship placements through this launch, 646 switched and five restored. The first Fringe crossing exposed an additional light palette in Scrap Yards. Check that route again with the change in `fbe9ca2`.

These observations include repeated presentations of paused frames. They validate the two display layouts at 4:3 inside a 3840 × 2160 desktop. They do not establish full widescreen pointer accuracy.

### Empty power rows and hard turns

The shield allocation reached zero in `s11-hunter-k`. The reticle went back to its original appearance. The same display batch includes the empty triangles of the bar. Keep an empty clip in its original sequence position after verifying both vertical triangles, the exact row and the screen offset. A zero-width clip contributes no pixels. The prior approach only accepted the final throttle clip.

With `3b9186a` in the `s13` desktop, cycle M until shield power is zero. Then cycle N to zero laser power and use 0 to idle. The new sight stayed visible and the game still showed both rows empty in `s13-both-empty`. In the two steering runs that followed, the driver logged 1,440 displays, sights and shield groups and 366 moving cockpit frames, including paused repeats. A third hard slide then revealed two losses of the entire cockpit.

The forward glass and frame extend farthest down on different sides of a sharp bank. `s13-climb-50` and `s13-climb-76` reproduce the interruptions. The previous single straight line for the frame missed by up to 2.835 logical pixels. Across 1,129 observed complete frame and glass pairs the two-corner check in `99d7ab9` reduced the largest frame residual to 0.196 and glass residual to 0.224. It uses a 0.48 pixel bound for each. The tests also reject the wrong corner and mismatched glass. The measurements exclude one partial transition with 28 frame triangles.

## Shared displacement on the Orion

The earlier `eu3` Security Breach flight reported 12,000 matched views, 11,890 completed replacements and 110 restorations through the frigate encounter. Some of the skipped views came during normal forward flight. A change in the shape of the clipped band was being interpreted as steering, even when the whole cabin moved together. The return to the hangar after the loss preserved the active job and allowed another launch.

In `bec7d01` the renderer tests an additional possibility. The top band can indicate a whole-pixel displacement of up to six logical pixels in either direction. This motion also has to match the height of the sill, both sides of the console, its lower edge, the exposed strip when present and the window. These checks keep a bank, a mixed draw or a missed layer from being accepted on the strength of the first band alone. The original pitch and roll path remains active for ordinary steering.

| Replay of rounded screen bounds | Samples | Previous acceptance | Revised acceptance |
| --- | ---: | ---: | ---: |
| Earlier sessions | 1,925 | 1,911 | 1,922 |
| `eu3-lift` | 188 | 188 | 188 |
| `eu3-boost` | 181 | 175 | 181 |
| Total | 2,294 | 2,274 | 2,291 |

The offline check replayed screen extents and triangle counts through the production motion and topology checks. No previously accepted sample regressed. Two gateway views had very narrow projected bands and a third sample had a different triangle count. These remain excluded. Aggregated bounds cannot test submission order or produce a visual comparison.

The `wf7` fresh 2160p session used visual bundle `eac27f2760d8211e0f325da8316e6c2df0d9ce9f5715537f8688ad2e94ccf7b1` and driver `52c4954509d05d18a955356013f6887adf4ecebd86dd4f1bc66a066cccc97d79`. The optical check included afterburner bursts, steering, a roll, firing both lasers, the transition from Europa into Kuiper and a probe encounter. At the last periodic report all 3,840 matched views displayed the new cockpit, including 120 moving views. The counts include paused frames. The report does not identify unmatched views or establish performance under sustained incoming fire.

### Simultaneous jolt and pitch

A longer run (`fc1`, driver `6eef92c85b29e4c616af32db42a2fb9ca5908e17f2d59625e91cfa59495dd7fc`) showed that the earlier 3,840-frame check was too short. By 15,600 matched frames there had been 64 restorations and 720 accepted moving views. At the start of the afterburner burst a common step in the cockpit could coincide with pitch and a small residual bank. The upper edges alone can then suggest the wrong step. The observations in `fc1-r21` and `fc1-r24` each included four failures and `fc1-s1` included two.

`3baf2e4` estimates common motion using the difference in parallax of the sill and overhead. The independent console and window checks still apply. The replay adds 823 samples to the earlier set, including static and paused views. Of 3,117 observations, 3,104 previously passed and 3,114 now pass. The three earlier transition outliers remain excluded. A negative test for ordinary banking caught a false match during development. The test suite also checks mismatched console heights and a one-unit window error. This replay cannot establish continuous live coverage.

### Diagonal turns through incoming fire

The Kuiper flight in `rtx-cloud` produced 13 restorations in the first 11,040 matched frames, including 854 accepted moving views. The console could expose a strip of lower trim while pitch, bank and a boost step were all present. `df9f863` uses both trim ends, projected pitch and the common displacement. The later `rtx-host` run on driver `07de11e468664627c7d1219ca7e68ba30773add03e98917a66652b9fa6a4e707` had one restoration in 13,440 matched frames with 778 accepted moving views. The rest include pauses. These are different flights, so treat the counts as observations.

That single live interruption arrived on the first partial strip during a sideways jolt of four logical pixels. The measured pitch was about −3.43 and the bottom corner just intersected the viewport. `1649c6d` allows the lateral movement only when the predicted seam lies within 0.10 of the clip plane. A vertical jolt still requires the complete strip. The renderer fixture tests this narrow case, a displaced seam, an ordinary bank and a misplaced console. The live interruption was outside the sampled replay.

Across 4,770 private observations, including `fc1`, `cf1` and `hf1`, `3baf2e4` matched 4,756. The revised check matched 4,766 and lost no prior match. The four remaining observations are incomplete transition views. A partial camera transition does not justify forcing the cockpit on screen.

### Vertical jolt at first contact

On driver `beeec4055eb4db4bd5c2f056367a016b6eb263bbe4b6869802e96a42104e32ca` the first `rtx-next` flight logged one restoration by 11,040 matched views, with 546 moving views accepted. The interruption was a six-triangle sill and a thirteen-triangle console with the upper band moving approximately (2.119, −1.924). A two-unit vertical step and very little pitch put the lower trim on the clipping plane. The corresponding fixture now admits that displacement only with an independent pitch residual of at most 0.16, a seam within 0.10 and a console edge within 0.08. The existing sill, trim corner and windshield tests remain in force.

The replay of 5,405 sampled views passed 5,400 both before and after the adjustment. The private surveys round coordinates to tenths. One additional failure at the upward limit had a rounded overhead residual of −0.25 and no corresponding full-precision live interruption. Keep the stricter live limit. The vertical jolt itself was logged between surveys. It is covered by the fixture and still needs a fresh flight.

### A second flight with the same pilot

The second attempt on the same driver reached 25,680 matched views across both flights. Of these 1,399 showed accepted motion. Two interrupted views restored the unaltered bands. The second interruption combined pitch with a four-unit vertical displacement. The top edge alone resembled a three-unit step. It was possible to distinguish these two options by checking parallax against the lower sill and then the independent console band.

`03fe752` permits the adjacent step only when the sill estimate is within 0.065 and the overhead estimate within 0.06. The regression fixture rejects the same displacement with a window edge one unit out. Against 5,635 private observations from all the flights so far, `ae00d9f` accepted 5,629. The new code accepted 5,630 with no previous acceptances lost. The four camera transitions and the one rounded threshold remain unchanged. The next live check uses a freshly built driver with both fixes.

### First uninterrupted Kuiper checkpoint

`rtx-fine` on driver `98b2a1017d4efd06a4efc758440cc9e870f330cc1d8673d307cad1491fb72376` showed 11,520 matched and displayed cockpit views, including 978 accepted views in motion, at the second [two-ship comparison](placement.md#repeatable-switch-at-two-depths). No restorations or unsupported layouts were recorded at that checkpoint. The run includes several long pauses. It covers F1, boost and banking during the hunt for the Libra, Banshee and Griffon groups, and repeated switches to and from external views. The graphics path cannot observe cockpit updates while the bands are absent.

### F1 trim and F10 objectives in Sol

Use the [same pilot and build as the two slides](placement.md#slide-in-both-directions). Return from F2 with F1. Press F1 again to hide the upper band and lower console. The radar, sight, weapons, velocity, allocation rows, warning lights, shields and course sit over space. In `sl1-trimview` the velocity was 540, thrust was 100 and the route pointed to Kuiper. Use `python -m tools.lab --session rtx-slide pair trim-off` for the original and new display at that pose.

F10 removed the objective block in `sl1-objectives`. Open F12, inspect the flight bindings with the arrow keys, close with Escape and press F10 again. The same Kuiper objective reappeared. In `sl1-bareturn` hold Q and steer right with the trim hidden. Restore the trim with F1, slide to the left and roll right in `sl1-revive`. The radar, hull and sight groups registered on 7,920 of 7,920 HUD presentations. The cockpit had 1,440 matches with zero restorations, including many paused frames. A stationary but displaced frame can count as moving. The two counts differ because the HUD stays visible with the cockpit hidden.

The [external camera zoom](placement.md#slide-in-both-directions) was checked separately. The keyboard and relative mouse supplied input in this run. This does not establish joystick response, aiming under magnification or a full-screen 16:9 projection.

### Live F12 key chart

The [overlay](../tools/glide/keychart.h) checks six title rectangles and nine body rectangles in drawing order. It recognizes the actual row positions, including a separate shadow pass, and resets at the end of each presentation. The body has 30 action rows, alternating backgrounds, bright assignment text and a separate navigation strip. The view uses the same Barlow type as the other instruments. No key assignments, command names or controller choices are supplied by the add-on. Glyphs outside the observed layout or an unrecognized material retain their own rendering. The overlay stays fixed during console movement and does not need a visible cockpit.

Restore `kite-b` checkpoint 2 to `rtx-key`. From the cockpit on the way out of Europa, press F12. Scroll with Down while running. Pause to inspect each page. Use `python -m tools.lab --session rtx-key pair controls` with a different unused name for each comparison, then Escape to return to flight. Repeat in F2. Driver `e1acbe8e4d49db4507b8a9459055a58a202d445e7304f889f2394a307f467f7c` from `cac394f` replaced only the driver in the 26-file manifest. Every pilot file and both studio selections matched before and after the update.

* `controls` compared weapon and throttle rows in front of Jupiter. Check the shifted punctuation, paired brackets, binding separators and the multiple fire controls at native scale.
* `steering` covered the slide, roll, zoom and camera rows. Blank assignments remained empty. The two columns were readable over the planet and lower console.
* `comms` covered the last rows, including punctuation, number pad names, voice control text and combined key presses. No network or voice service was used.
* `exterior-controls` showed the same last rows over the Orion's two bright engines. Closing the overlay returned to F2.

At the 840th chart display, 1,158,364 submitted text cells including spaces and shadows had passed the dedicated check, with zero retained. This cumulative count includes paused and repeated displays. Other flight text still had fallback cells. These checks cover one English pilot at 2160p. Test a changed binding, the original 640 × 480 viewport and the Mako before claiming broader support.

## Orion launcher and target readouts

In `rtx-type` the Security pilot entered Europa with eight Sunspots and twelve Tigers. Select the secondary weapon twice in F1. In the 2160p pairs `ty1-sunspots` and `ty1-twelve` the active counter changed from 8 to 12. Both stayed right aligned, clear of the green lamp and charge scale. The single leading blank page is left untouched. Only the three logical cells at x 178, 184, 190 on row 454 accept these digits on Orion. They remain outside the Mako layout.

The first Kuiper target in `ty1-libra` retained the hyphen between its group and number. The same small font table also covers the lowercase y seen in an earlier frigate encounter. The first run of `01bb2a0f8a9d` still retained nine cells out of 220 per paused display over the interval ending at 1,200. Investigate those separately. These checks cover the English Security loadout and initial target only.

### Contact labels at the edge of the viewport

The requested `rtx-turn` survey of `tu1-in` identified six batches totalling nine cells on the small type pages. Their leading rectangles were outside the flight viewport. The earlier `ty1-libra` summary shows the leftmost projected coordinate at -44. The name was legible after turning and centering the target. None of the nine cells came from the launcher readout.

Flight names using small print now admit a margin of 96 logical pixels. They keep their actual positions so the existing viewport does the clipping. Other styles, instruments and menus retain the normal boundary. The checker still requires integer coordinates, matching triangles, a single supported cell and uniform opacity. A requested survey records at most one failure per page for up to 16 pages per frame. No strings or font image data are retained. Synthetic tests cover all four edges, fully off-screen letters, invalid depth and fractional coordinates.

In `rtx-bench` near Europa the 4K `be1-launch` test showed the left-hand navigation label clipped at the game boundary. Across the 720 enabled cockpit displays up to the 960th, 180,720 additional cells used the new face with no further fallback. The earlier counter was 218, mainly during the change to F1. The flight exit confirmation in `be1-escape` still uses original text at an unrecognized punctuation cell.

### Flight exit confirmation

At Europa press Escape from F1. In `rtx-bench`, `be4-ask-hold` showed the message on a dark clipped panel with an amber warning and cyan choices. Pressing N left the pilot in the cockpit under thrust. F12 still showed the binding chart and recognised all 1,480 cells on that page. Switch to F2, press Escape again and toggle artwork on the paused question (`be4-quit-orion` and `be4-quit-kite`). Pressing Y returned to the Europa hangar (`be4-accepted`).

Driver `013a62a30d58` recorded 480 displays of the question with 113,280 lettering submissions including shadows and zero retained. The two panel parts use six and nine triangles. The lettering path only accepts the supported confirmation layout and palette. The game owns the response keys and decides where to send the pilot. This covers the flight question in English, with the Sol loadout, at 3840 × 2160. Other dialogs and localized variants need separate checks.

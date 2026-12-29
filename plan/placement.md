# Sol placement experiments

**Status** — E02 remains open. This is a private, opt-in renderer experiment for the installed edition. It works from screen-space observations. It has no identifier for the player, no game camera matrix and no direct evidence from Direct3D about instance identity. Keep the [feasibility gate](epics.md#e02) open even when a still looks convincing.

## Windows Orion flight palette (#42)

All 26 Windows departure and F2 surveys used P8 palette `52ce5c3b`. The exterior tags and dimensions matched existing bindings under `4d118319`, but the palette check skipped them before the Kite fit. The cockpit shares the Windows palette and has distinct tags. Placement translates only the 30 observed opaque signatures with active bindings and three drive materials. Canopy dispatch, survey records and retail paint retain the uploaded key. Hangar palette `7399935c` remains separate.

With the flight palette translated, the existing pose solver accepted all 26 sets of observed bounds and triangle counts, including a clipped rear zoom. That experiment used frame summaries, so it could not reproduce draw order or occlusion. The renderer checks that the original palettes match before combining hull regions or assigning a shared engine to another fighter.

Replay the projected Orion with both palettes and verify one Kite submission per complete frame. Check the three drive passes against the fitted pose. In a live review, compare departure, F1 to F2, zoom and throttle for duplicate hulls and nozzle alignment. Material counts alone cannot establish the fit or indicate thrust.

### Windows F2 interruptions

In 20 of 24 F2 survey tables, the first relay panel (`980fb6d3514b59be`)
appears before the nose. The other four show a dust streak before the nose
without that panel. Three of these four moving views fall outside the
84-unit foreground limit used to separate nearby ships from distant traffic.
World dispatch can flush there while `Fallback last` still names the preceding
`4d30db84331bea63`. The Windows dust streak can also split the group on its own.
Only two distant relay signatures and the two foreground dust signatures can
pass this new gate. They draw live. The completed hull must fit in this frame
and clear the recorded depths. Clipped or overlapping dust can still force stock.

Before launch create an empty `LabOrion.trace` beside the other lab markers.
In F2 hold the rear view, zoom, rotate, then vary thrust without moving the
camera. Return to F1. Note transition times and inspect `Orion:` in `OpenGLid.log`.
Remove the marker after exit. Up to 512 records per process show changes and
sample steady groups every 120 frames. `trigger` is the actual interrupting tag
(zero outside a textured batch). `gaps` adds 1 for relay, 2 for streak and 4
for grain. `stop` names a failed gap check. Check `nose` point count, hull depth
`q` versus `bg` and `fg`, blend state, pose, clearance and draw outcome at each
swap. Check that relay panels and dust remain visible, the hull appears
only once and the emitters stay attached. Surveys aggregate batches
and cannot establish the exact order, blend factors or ownership.

## Estimating a view

The [lab measurements](../tools/lab/optics.py) use three small, recognizable material regions. Each contributes a center in 640 × 480 coordinates and a positive camera distance estimated from the mean of its two reciprocal depth limits. A material region changes shape under rotation and occlusion. Its projected bounding box is an approximation. Reject clipped, repeated, flat, wrong-palette or blended observations and duplicates.

For a center at `(x, y)` and distance `d` use `((x-320)d, (240-y)d, d)`. For each of the three pairs, let `s` be squared separation along the first two axes and `a` squared separation along the last. For a rigid triangle viewed at fixed focal length `f`, `s + f² a` should stay constant for that pair. Subtract the per-pair means and minimize the remaining squared residuals over all pairs. Report the three independent fits too. A single view or unchanging depth gives insufficient information.

| Sample | Usable / supplied | Joint f, px | Pair estimates, px | Mean lengths in camera units |
| --- | ---: | ---: | --- | --- |
| Mixed hangar, launch and exterior | 15 / 30 | 686.21 | 685.68, 689.03, 687.27 | 11.319, 7.314, 10.168 |
| Fresh orbit and zoom | 7 / 9 | 688.30 | 691.33, 700.01, 683.60 | 11.291, 7.401, 10.148 |

Maximum departure from the mean length of any pair was 2.02% or less within each sample. The live [estimator](../tools/glide/registration.h) uses the first fit. It checks the three separations to within 6.5%, constructs orthogonal axes and positions an independently designed object. The orientation is approximate. The intended physical units, center of rotation and true hardpoint offsets remain unverified. Reports and images stay under ignored `.local/lab`.

## First live marker

The [six-triangle vane](../tools/glide/placement.cpp) uses homogeneous coordinates and the scene's existing depth buffer. It is an additional object above the hull. A 640 × 480 test with the enamel study showed it both in the Sol hangar and in the F2 exterior view. A hangar sample accepted 176 of 179 frames that contained potential surfaces. The denominator includes repeated views. Counts measure a numerical fit and cannot establish visibility or accuracy.

- The first attempt required uninterrupted surface draws. One orbit had a group of distant objects between the forward and aft surfaces. The fit was rejected. Their draws must survive any attempt to replace the hull.
- Three underside views identified one previously unmapped opaque material. The table now has 31 tags and 56 palette pairs. Only the observed palette was added.
- The very close view lost at least one landmark at the edge. Another underside sample also failed the survey filter. Both remain useful rejection cases.
- Turning the study off suppressed both the vane and paint. The exhaust continued to animate with the camera paused, so comparing complete frame bytes is insufficient to prove restoration.
- The first sample preceded the new limits on repeated batches. The guard accepts at most one nose, one side region and two drive submissions. It cannot distinguish co-located instances inside one draw.

Reproduce with [the lab instructions](../docs/glide.md#placement-marker). No original mesh or texture export, engine edits, file replacement in Steam, or player profile changes are involved.

## Temporary opaque layer

The marker experiment led to a separate color and depth target for the selected opaque surfaces. [Instructions and implementation notes](../docs/glide.md#opaque-layer-and-solid-gauge) cover the two controls. The first live test used 640 × 480, Wine, software OpenGL, a 32-bit color display, 24-bit depth and no multisampling. A plain rebuild without `--shape` bypasses this path.

| Paused roundtrip | Stable pixels / 307,200 | Excluded for motion | Changed stable pixels | Maximum channel difference |
| --- | ---: | ---: | ---: | ---: |
| Aft | 302,756 | 4,444 | 33 | 2 / 255 |
| Side with planets and intervening objects | 303,175 | 4,025 | 6 | 2 / 255 |

Each row uses three enabled and three disabled frames. No difference over two levels survived the motion filter in these samples. Exact identity is unproven. The original game still animates parts of the image when paused.

An initial spatial limit of 11 camera units rejected many otherwise complete views. Across the calibration set the largest observed absolute displacement from the provisional center along the viewing direction was about 13.60. The current trial limits each axis conservatively and rejects clipped groups, outlying depth, unexpected quantities, repeated landmarks and incompatible states. [The synthetic C++ test](../tests/renderer/registration.cpp) exercises a rigid triangle in 80 orientations and injects ambiguous, distant and non-finite data.

The solid control replaces a coherent group with eight colored triangles. In the first trial the object appeared over the original hangar floor, then in paused rear, side, underside, dorsal and distant views. It kept the original exhaust. The original shadow still has the old silhouette. Close zoom clipped the observed limits and restored the original. A side view with 45 intervening opaque submissions also showed the new object. This does not establish foreground occlusion or identity with two similar craft.

The first solid trial **failed live motion**. Unpausing introduced two interleaved types of moving particles before the final surface group. A launch sample also had intervening background and structure materials. Unknown ordering must retain the original. These observations motivated the narrowly scoped effect checks in [placement.cpp](../tools/glide/placement.cpp). The effects still draw directly. A foreground additive streak without depth writes might be covered by the later hull draw. Verify overlaps separately.

The next 640 × 480 run displayed the new object on the launch ramp and during unpaused flight. In a steady external interval from frame 2,040 to 2,400, the replacement count rose from 885 to 1,236 and the restoration count from 343 to 352. That is 351 replacements and 9 restorations in 360 frames. A single released frame can visibly flicker. This is a diagnostic result only. The full launch still included rejected intervals. A moving scene, varied depths, full-resolution tests, controls and both modes of restoration remain under investigation.

## Kite 07 in the running game

- **kite-a** used 640 × 480. Both the 4,808-triangle far model and 95,951-triangle near model were submitted, with six shared maps. The original game drew the rest of the scene. The in-flight camera showed the new twin nozzles with the original center exhaust still between them. The equipment and shape toggle returned the original exterior.
- **kite-b** used 2880 × 2160 on the 3840 × 2160 virtual display. The near model first appeared at 425 projected pixels in the hangar. F2 also showed it unpaused. On the paused bow view 639,497 pixels changed when switching off. Neither side pillar changed. Re-enabling still left 25,471 different pixels near the animated exhaust. The hangar camera moves independently, so a whole-image difference there cannot isolate ship changes.
- The test profile accepted F1, F2, F12, Tab, roll, targeting, zero and full throttle, primary fire and autopilot input. The pilot reached Luna, then the Venus training area. A portion of launch had incomplete batches. Travel between sectors used a third palette, and some station and moving views fell back during intervening effects. In particular, 31 known surface tags with matching sizes appeared with a new palette across five samples of the second jump.
- The shader is an independent material study. Its light sources do not yet follow the sector. Neither pilot approval, correct gun origins, shadow alignment, two-craft identity, continuous coverage nor audio parity follows from these observations. The [live checks](../docs/flight-test.md) remain in force.

### Failure and motion controls

- **kite-bad** used the same opt-in setup at 640 × 480, with byte 1,950 changed to `0x58` in the disposable pack before starting Wine. The driver reported `Model: unavailable, retaining original geometry`. The original exterior appeared in the hangar and in F2. Through frame 2,400 the driver reported 1,631 groups, 1,422 numerical fits, 1,631 restorations and no replacements. This covers a damaged model pack independently of the [damaged equipment plate](plate-tests.md).
- **kite-c** added the third palette (`a6e066fb`) for matching tag and dimensions only. A blended background layer may cross a partially observed group if it is behind the entire final depth range and more than 12 units behind the origin. Two known near-camera particle passes also tolerate near-plane clipping. No intervening effect goes into the private hull target.
- At 640 × 480, cumulative replacements rose from 825 to 2,145 between frames 1,800 and 3,120 in a moving external view. The count of restorations stayed at 207 throughout those 1,320 frames. Earlier in launch, groups still arrived incomplete or clipped. Frame counts describe decisions inside the renderer. They do not measure frame rate or validate every displayed pixel.

### Separating background structures

The `kite-c` control exposed a failure on arrival at Luna and Venus. A distant gate submitted untextured, opaque draws with depth writes between hull surfaces. The measured 27 opaque material groups for the visible ship included all three landmarks, yet the driver had already resolved the layer before the last landmark. The former exterior remained visible despite a complete view.

The `kite-d` trial accepts an untextured depth-writing interruption only behind the candidate. It ignores stale texture identifiers in that case. Final checks cover the closest background and the farthest allowed foreground particle against the completed hull. Synthetic tests include exact ties, invalid depth and later expansion into a previously separated particle.

| Scene at 640 × 480 | Frames | Additional replacements | Additional restorations |
| --- | ---: | ---: | ---: |
| Luna, gate in background | 6,120 to 6,600 | 480 | 0 |
| Venus, gate in background | 8,280 to 9,600 | 1,320 | 0 |

The new ship appeared in both views. During travel itself, the first jump still recorded 301 restorations and the second 296. Some views clipped the ship at a screen edge and some omitted multiple landmarks. The experiment does not establish reliable placement through a gate or across any arbitrary intervening object. The saved observations are private. The test setup used `--glide --study enamel --survey --shape kite`.

### Close views and disappearing landmarks

The `assist-a` test used the same 640 × 480 setup as `kite-d`, plus the twin-drive study. The private `reopen` flight was held out while measuring two additional material centers relative to the three primary regions. The added centers use the median from 51 distinct views with small distance errors. They are only used to locate a single candidate within one frame. A clipped region cannot count as a center.

- With the nose visible, the driver can resolve either a missing rear landmark or a missing or clipped side landmark. It needs both additional regions. The fit must satisfy the three inter-region distance tests and maximum spatial errors of 0.40 and 0.50 for the two supports. The stronger checks also apply to an envelope touching a viewport edge or a camera within 16 units of the center.
- A second cluster, an invalid coordinate, two missing primary landmarks, a partial support in the alternate fit, or a conflicting depth range still requires the original draw. `Support` counts can overlap when a frame passes more than one of these tests.
- Synthetic tests exercise 80 orientations. They also cover close views, a clipped side, support disagreement, duplicate draws and a second object well outside the fitted depth.

| Interval | Prior restorations | New restorations | New cumulative candidates |
| --- | ---: | ---: | ---: |
| Hangar and Sol launch | 207 | 176 | 923 |
| First jump | 301 | 176 | 1,337 |
| Second jump | 296 | 189 | 1,846 |

The counts cover two separate runs of the retail mission. The start time and duration of each view vary with input. They describe renderer decisions, not matched pairs of frames. For the first jump, 84 estimates used the extra supports in place of the side region. A saved review image of the close front view in the tunnel showed the new hull. On launch, 171 of the remaining failures occurred when a station material split the group. The later cuts can still hide the nose, and a sudden switch to a different camera is unsafe to extrapolate from a past pose. This experiment does not provide an instance identifier.

### Checking scenery and tunnel particles by screen area

The `assist-b` test used the `assist-a` setup and x86 renderer `fcb79cd46229301b6d1fbc6bfafb5b2a0830ee3d24940d0b07105765de2eee85`. Where the global depth test was too conservative, the driver now measures the nearest depth on 4 × 4 logical pixel tiles. The test covers untextured opaque backgrounds and two known blended materials on the launch gantry and in the tunnel. Only depth values are retained, and only until that group resolves.

Each contributing triangle expands its screen bounds by one pixel and marks all affected tiles with its nearest reciprocal depth. A pass can continue only if the tiles behind the current ship remain clear. Repeat the test against the completed envelope and all eight projected corners of the authored hull's bounding box before drawing. Reject invalid values and depth ties.

| Scene | Candidate frames | Original restored | New hull drawn |
| --- | ---: | ---: | ---: |
| Hangar through launch | 914 | 9 | 905 |
| Europa to Luna | 530 | 101 | 429 |
| Luna to Venus | 476 | 106 | 370 |

Cumulative counts were read after each scene had ended. In this run, station beams and the gate remained visible. Sampled frames showed the new hull over the launch pad, in front of the tunnel and in rear view with both emitters. Another tunnel frame still showed the earlier exterior. In the two jumps 14 and 11 proposed new draws respectively failed the model stage after a fit. At this revision that counter includes an overlapping projected model box as well as an unavailable model. Do not interpret it alone as evidence of a damaged pack. The camera cuts, ambiguous tiles and rapid pass across the near plane still need additional coverage.

### Personnel File preview

The small model on the Personnel File screen consistently failed the full-screen fit. Of 52 private rotating samples, 51 had the full set of three observations and 50 were distinct. Re-centering on logical pixel (445, 341) gave an estimated focal length of 689.64–689.71 near that center. The pair distances were about twice those in flight. Reuse 686.21 and normalize the scale by two. Maximum errors across the three distances with this choice were 2.20%, 3.09% and 5.13%.

The extra camera requires all three screen-specific background panels in the same frame, the opening palette, the expected batch and size limits, a tightly bounded center and depth, and a successful local pose. There is no attempt to infer the menu from a previous frame. The model matrix restores the view's depth units and the vertex shader receives its own center on every draw. A coarse projected model box protects the surrounding layout. This preview does not use the flight plume.

The test used `kite-b` and `relaunch --refresh-driver` with `fd631582c733786f3377968f4f7726ef590409bf07675e61bd06788727f289cc`. The first 1,109 candidates were replaced with no restorations. Switching off returned the original rotating preview. Re-enabling added another 240 successful replacements by frame 1,920. With the pointer fixed and the scan complete, the off and on captures differed in 76,613 pixels. Every change was inside desktop pixels x 2,155–2,878 and y 1,391–1,601. The rotating models faced different directions. The difference establishes screen isolation, not a measure of visual fidelity.

### Closest rear F2 camera

The `beam-c` close view returned the earlier hull for all 120 candidates in a sample. The center estimated from the reference landmarks was about 11.94 camera units away, below the 13 unit safety limit. The authored ship center was farther away at about 13.07. A general reduction in the distance threshold would also admit side and front views that intersect the near plane.

The closer path requires a rear view, a single bounded group, nose and drive observations, both supports, valid depth and size and agreement after projection. The reference used for roll shifts by about nine degrees at this perspective. Correct this for the settled rear view. Scale down the close plume, shorten it if it approaches the camera and keep the live engine response.

- At 640 × 480, `chase-a` used `171b0174ddaf523215661ff1f7e2b256efdf3d1c9eace9d798608bcf95e4a654`. All 105 candidates in the interval ending at frame 2,040 passed. The first view showed excessive roll and exhaust brightness.
- At 3840 × 2160, `chase-b` used `907ea6a60beaa921c576b81dc3975d95c585d0d2839da8ef1d71e1e0e7e6725a`. The revised close view held level in the idle and powered samples. From frame 960 through 1,200 the renderer accepted all 240 groups. Across the session through 1,200 there were 759 candidates, 725 successful draws and 34 restorations.
- The idle off and on captures differed in 6,169,684 pixels across the active art. The two sidebars were identical. Returning to the study exactly reproduced the paused starting image. This comparison includes the world and displays. The closest zoom still cuts off both outer wing tips and the powered core remains bright. Check framing and brightness with the artist, particularly while rolling.

## Crow 5 and two other exterior contacts

In [Security Breach](sol-training.md#security-breach-completed-at-2160p) at 2160p, the opening player craft and friendly AGT ship Crow 5 are both labelled Orion. With Crow 5 targeted at 10.06, the target screen used the same hull palette, even though the distant exterior was barely visible. At 1.90, the `crow5-190` survey found 25 shared material groups and 594 triangles after excluding the flat cockpit. Several counts were doubled. One covered x 50.7–608.8, with reciprocal depth spanning 0.00462–0.03525. The small monitor and external craft were separate draws in the same material group.

In F2, `wing-formation-off` and `wing-formation-on` showed a foreground Orion and two smaller contacts toward the upper right. In the desktop rectangle `[2890,3070) × [455,610)` containing the distant pair, five of 27,900 pixels changed, by no more than 18 levels per channel. The central region `[1200,2460) × [720,1310)` changed at 240,862 pixels. During the interval ending at frame 26,640, all 120 candidates drew the study. A further F3 pair showed the foreground study with the frigate behind. The orbit camera and drives can move through pause.

**Remaining risk.** The study can replace one opaque group per frame. It cannot yet distinguish a nearby pair of equally detailed models drawn together. The small changes above did not establish an identity for each distant contact or independently registered replacement transforms. The next test needs separate well-resolved hulls, crossing in both depth orders, with the target monitor excluded.

## Two Orions in Kuiper

The `eu3` test used Security Breach, a private copy of the active job with 3,600 credits. After clearing the Libra and Banshee groups, fire at Griffon 1 until the two Saber fighters arrive. Immediately turn away from the frigate and use afterburner. The flight of allied Orions appears shortly afterward. Use O for the nearest friendly. This route avoids waiting beside the frigate, where the first test pilot was lost.

### What was visible

- `eu3-k99` had Crow 2 at range 16.89. The target screen showed aircraft materials, even though no well-resolved ship was in front of the pilot.
- `eu3-c4` had two visible exterior contacts plus the monitor. In `eu3-c6` Crow 2 was 1.61 away. Twenty-one materials had two submissions each. The drive had four. These aggregates crossed the target monitor and the exterior. The program cannot get a stable identity by grouping a frame by material.
- F2 initially showed a distant view before moving toward the player. During the change to F3, `eu3-pair-00` through `eu3-pair-23` sampled both ships. `eu3-closest` had 777 opaque triangles across 32 materials with the same palette. The projected camera depths for some shared materials went from about 33 to 182. The foreground group alone spanned about 33 to 52. Two low-detail surfaces were farther still, at roughly 449 to 465. These are renderer units. They do not measure distance on the HUD.
- The first opaque surface in F3 belonged to a lower-detail hull. In `eu3` that unknown surface disabled further attempts for this frame. The placement count stayed at 4,115 while 120 more display frames passed. The paused picture retained the older foreground hull.

### Proposed separation

`e46254f` recognizes three distinct lower-detail surfaces with checked dimensions, palette and format. When present, a complete submission at 110 units or farther can stay on the original depth buffer. The foreground must be within 84 units, remain separated from the nearest excluded surface and pass the existing pose, support, size and clipping checks. The gap between limits is intentional. Intersecting both limits, leaving the verified depth state, an unexpected material or an ambiguous duplicate can force the original drawing back. This test only considers one foreground replacement per frame. It cannot identify an owner or provide two stable transforms when the ships are close together.

### First replay with Crow 1

The `fc1` pilot intercepted Crow 1 at 1.75 with a second Orion in view. After a short F3 approach, `fc1-pair` showed three depth bands. The target filled the center, another ship was below and to the left, and a much more distant contact was near the gate. Their respective camera depths were approximately 34–53, 156–174 and 433–450. The first separation change kept 25 distant opaque submissions per frame. Across 120 consecutive frames ending at frame 17,880 it saw 120 separate foreground groups, no ambiguous group and **zero** replacements.

The first engine halo arrived while the foreground still had 24 opaque submissions, both side supports and the drive. The nose came later. The pilot saw the original ships with both settings of the art switch. Only the sky and other supported layers changed. A small rotation (`fc1-orb`) then showed two fully detailed contacts, 25 materials in duplicate and four drive submissions. Without one of the three lower-detail tags, the first change accumulated 57 submissions and declined the view. This is a failed visual test and a successful preservation check.

### First positive result in Crow 4 and restart failure

`37f3d01`, driver `0b43ae010e641ea4549bedc6f716964fdb9520f1a893750197f6b75a679f7a89`, used a one-frame indication of mixed contacts. It also allowed a verified, wholly distant engine glow to remain on the original target. Restore **checkpoint 2** from `kite-b`. The third checkpoint is already past the mission. This run selected Crow 4 at 1.98 before entering F3. `cf1-pair` had the new hull but the other ship had just exited the picture. Page Down twice and Home produced `cf1-orb3end`, with a well resolved foreground ship and one small Orion in the upper left. Both contacts were on the screen. The other object on the left was not identified.

- In 120 consecutive frames ending at 14,160 there were 3,240 wholly distant batches, 120 candidates, 120 successful draws, zero ambiguous depth groups and no fallback. This view was paused. It establishes separate visibility at one camera angle. It does not prove independent animation or two new models.
- The same paused camera with the study disabled (`cf1-crew-off`) showed the old foreground ship. The 1,077,300-pixel comparison area around it had 279,280 pixels with a maximum channel change over six. The 60,900-pixel area surrounding the distant contact had 112 such changes. It retained 1,870 bright pixels on the stock frame and 1,871 on the new one, with a brightness threshold of 12 in any channel. These numbers measure visibility and difference, not identity.
- Re-enabling the art showed the new sky, but failed to recover the new ship. `cf1-crew-on` and `cf1-orb3after` both kept the original foreground hull. In each of the next 120 frames the low-detail marker arrived after four submissions. The supports already spanned two ships. The first attempt stopped before it had enough evidence to arm another attempt. Other camera angles continued to encounter early exhaust effects.

### Two layers and an early drive flare

The `e6a012e`, `29e6cdf` and `bdf7fb2` tests separated the two depth bands in either draw order. Each can retain its original opaque surfaces independently. A second pose needs the complete silhouette and its own nose, pod, drive and foreground separation checks. The near and far crops can use different Blender detail levels. A third contact, a lower-detail surface or a missing landmark can disqualify the distant group. No index is carried across frames.

In `rtx-host` the driver was `07de11e468664627c7d1219ca7e68ba30773add03e98917a66652b9fa6a4e707`. The first angle (`hf1-orb2end`) included three hulls, 43 distant opaque batches and 24 near batches. The next (`hf1-orb4end`) included two. Both restored the original foreground on 120 out of 120 frames. The glow at frame 15,504 spanned reciprocal depths 0.01952–0.01990. Its sixteen triangles **were on the near ship**. They arrived before the last nose surfaces. A distant glow exception would never help here.

`7632350` holds one verified near halo until the rest of the hull is known. The center of the glow must agree with the measured drive and the fitted ship before both new emitters can light. A rejected fit uses the held light on the original at its observed depth. The first test included synthetic checks for a repeated halo, wrong color, incorrect size, shifted socket and mixed contacts. No marker from the previous camera or settings is needed.

### Kuiper replay and toggle

The `rtx-next` driver was `beeec4055eb4db4bd5c2f056367a016b6eb263bbe4b6869802e96a42104e32ca`. The first flight did not survive to the rendezvous. The second reached Crow 3 at 3.29. Use F3, Page Down and End for the underside. To see the rear, follow Crow 5 and adjust the orbit with Delete and End. The views below use the private 3840 × 2160 output. The 120-frame windows include the paused ship with the menu closed.

| Camera and last frame | Foreground replacement | Distant opaque submissions | Early lights mounted / held |
| --- | ---: | ---: | ---: |
| Underside on again, 28,440 | 120 / 120 | 3,240 | — |
| Moving interval near 31,200 | 21 / 21 paired | — | 21 / 21 |
| Rear on again, 34,920 | 120 / 120 | 840 | 120 / 120 |
| Kuiper turn on again, 35,400 | 120 / 120 | 360 | 61 / 61 |

- `nf2-belly-off` and `nf2-belly-on` differed by more than six levels in at least one channel at 142,490 of 438,900 foreground pixels. The region around the small ship had no differences of that size in 35,100 pixels, with 2,812 and 2,813 pixels above the brightness threshold. That ship used a lower detail level and retained its original shape.
- `nf2-engines-off` and `nf2-engines-on` changed 367,963 of 1,474,375 foreground pixels by the same criterion. The two distant regions changed at 172 of 84,500 and 125 of 76,250 pixels. The driver let 240 distant glows pass and reported no ambiguity in the final window. The contacts are visible but the distant regions are not identical.
- `nf2-burn-off` and `nf2-burn-on` also recovered the replacement after the switch. A moving camera interval at 35,280 still included 18 restorations. The successful moving sample above covers only its 21 paired opportunities.
- A different view (`nf2-orb4end`) held 99 near lights by frame 29,040 but mounted none. The next opaque panel followed an additive effect. The driver still saw the preceding blend setting because the extension ran before OpenGLide applied the current one. `3a1a634` moved the check and added an ordering test. This observation needs a new flight.

These results cover one new foreground plus one or more retained neighbors. The live wing counters have yet to establish two simultaneous independent fits. Do not infer a ship's identity from material matches alone.

## Two independent replacements in Kuiper

`rtx-fine` used `03fe752` on the RTX 3090, with the 32-bit driver `98b2a1017d4efd06a4efc758440cc9e870f330cc1d8673d307cad1491fb72376`, the two [finer UV studies](studies.md#projected-detail-at-2160p) pinned to this session and a centered 2880 × 2160 game view. The loaded Kite and Sable packs matched the prepared bytes. The private pilot came from `kite-b` checkpoint 2. None of the following views required a change to the pilot or game files.

### Depth against a retained neighbor

Approach Crow 1 at range 1.98 and enter F3. Use Page Down and End to rotate the wing across a second ship. The distant contact had a lower-detail surface. Its depth was approximately 284–287 at that surface. A glowing part of the distant ship and its rear fuselage remained above the wing, with its lower silhouette hidden behind the foreground. The overlap changed with the new silhouette in `uf1-overlap-off` and `uf1-overlap-on`. This is a visual depth check in one order. No pixels were erased to produce the comparison.

In the 120 frames through 13,320 after the switch, the driver drew the foreground 120 times and kept 3,120 distant opaque submissions. It mounted all 120 held foreground glows and retained 240 distant effects. There were 120 further rejected attempts to match an early light. The sample near frame 12,880 was more than 230 units from the near drive and belonged to the background. The original effect remained visible. The previous repeated failure on a panel following a glow did not recur here. A different angle at 12,360 had 12 inconsistent fits.

### First moving pair

Find Crow 5 in F1 at 1.27, enter F2, let the camera settle and hold Page Down and End for about 0.4 s. The first new pair in this run passed in frames 15,388–15,397. During that interval the estimated foreground depth rose from 38.62 to 41.28 and fell to 35.96. Independently the second depth went from 147.42 to 152.64 to 139.11. The two groups had 26 and 28 opaque batches. The second had one nose, two drive and one side support submission. The private frame `uf1-duo1` shows the new craft banking at lower left with both jets visible. On the clipped edges of this pass, frames 15,387, 15,398 and 15,399 retained the distant original and drew the new foreground. A switch back to the old hull on the earlier approach had 50 incomplete fits and two clipped fits through frame 15,000. Those remain defects.

### Repeatable switch at two depths

Rotate toward the rear view, return to F1 and find Crow 3. At 1.60 it was crossing from the right. It was 1.26 away when the target reached the center. Turn slightly ahead of it and press F2. The camera passed through two full fits and settled with a lower-detail contact at approximately 184. In the sample through 19,560 only the foreground changed. Briefly advance with Page Down. The other ship's full set of landmarks returned. In `uf1-t3two` and the following paused comparison the distant ship banked just behind the left wing. At frame 19,611 the near and distant fits were at 36.10 and 166.12 with 22 and 28 batches.

| Last frame | Setting | Distant opaque batches | Both fitted and drawn | Ambiguous | Distant originals restored |
| --- | --- | ---: | ---: | ---: | ---: |
| 19,800 | Before switching | 3,360 | 120 / 120 | 0 | 0 |
| 20,160 | On again | 3,360 | 120 / 120 | 0 | 0 |
| 20,280 | On again | 3,360 | 120 / 120 | 0 | 0 |

At frame 20,880 two separate intensities and emitter ranges were measured for each of the three engine passes. Both jets were visible on each study. The command for each switch was `python -m tools.lab --session rtx-fine art off` or `on`. Compare `uf1-twins-off` to `uf1-twins-on`. Within the two-ship area [1165,2580) × [770,1355), 242,318 of 827,775 pixels changed more than six levels in a channel. In a lower region below the near wing [1360,1640) × [1170,1310), 13,598 of 39,200 pixels changed by that amount. An empty reference at [580,1140) × [745,1345) had zero changed pixels out of 336,000. The two enabled views differed by 2,429 pixels above threshold in the whole area. Engine animation continues through pause.

The driver has demonstrated two separate fitted shapes in a frame, two independent sets of lights, and a conditional switch to the original distant shape as detail changes. It still has no persistent instance identifier. A single fit in F1 may be the targeted ship. A game-controlled target monitor may share the same palette. Near and far depth bands can still become ambiguous. Repeat a crossing with the retained hull in front, check the slide and roll controls, and revisit the clipped launch and propulsion cases. This is evidence for E02.3. It does not clear the production milestone.

### rtx-fine departure

The `rtx-fine` departure still restored 20 of 1,008 candidates through frame 1,680. The launch had an incomplete group at 1,049, an inconsistent fit at 1,258 and a clipped silhouette at 1,348. Seventeen more clipped views at the tunnel pass included frames 1,610–1,620. For much of that pass the pilot saw only the rear. The nose and outboard reference were both outside the frame. To retest, load checkpoint 2, launch from the Europa hangar, select autopilot for each leg and inspect `Hull gap` and `Fallback` through arrival in Kuiper. Look for changes in geometry, lighting and the moment the new hull appears. Retaining an original here prevents a missing hull but remains a failed continuous-placement test.

### Slide in both directions

Use `rtx-slide` in the [steep rear view](drive-tests.md#top-edge-during-a-steep-orbit) at 3840 × 2160, driver `781f5265231678ef4d6160e14d565726f7dfa87cf099d93fcdc7e2e6fb591c78` and both fine studies. The game is running with a disposable Security Breach pilot before the first jump. Avoid autopilot. Let the F2 camera settle before measuring this maneuver.

* `sl1-slide` uses full throttle, Q and a right turn for about 1.5 seconds, releases Q and rolls with W. All 69 sampled views had complete nose, drive and outboard bounds. Estimated camera depth ranged from 25.11 to 37.29. The largest change in unit nose direction between adjacent samples was 0.085.
* `sl1-return` rolls with E, holds Q, zooms with Insert, rotates with Page Down and turns left. Release Q and roll with E again. The second set of 76 complete observations covered depths of 25.05 to 42.33. The largest corresponding direction change was 0.042.

The running center captures show the drive fading during the slide, relighting on release and the background rotating during roll. No abrupt reversal or substitute hull appears in the sampled views. From presentation 4,320 to 5,400 the candidate count rose from 2,714 to 3,794 and the number drawn rose from 2,697 to 3,777. The restoration count stayed at 17. The interval includes time paused between maneuvers. These bounds and pictures cannot resolve subframe lag.

Of the 17 earlier failures, five occurred during departure, 11 during the first move to the close F2 view (2,188–2,198) and one while zooming away (2,624). In that first camera change, the edge crossed the drive and rear support, then the side support. None of these are included in the slide pass. Test those transitions separately.

## Europa launch and F2 transition at 2160p

**Reproduction** · `rtx-key`, RTX 3090 via D3D12, 3840 × 2160 with 2880 × 2160 active, disposable Security Breach checkpoint 2. Use both fine studies from `rtx-fine`. Refreshing the renderer changed one of 26 component digests. The saved files, both model digests and both launcher selections were unchanged before entering flight.

The study at `98c7c11` added a second fit for the brief sweep into F2. The full nose, drive and pod are rarely available together here. The spine, keel and nose establish an approximate basis. Other landmarks check that basis. The last verified cockpit or settled exterior can enable this check for a bounded interval. Only that permission crosses frames. A corrected view cannot renew it or supply a pose for the next view. Disabling the artwork, entering the personnel screen, seeing letterbox bars or changing ships clears it.

The opening shot has its own narrow limits. A mask at logical rows 236–244, four clipped supports and the unchanged palette must agree. Roll in the eight-row strip is approximate, based on the first open view. The hardware crop limits the model and any fitted engine pass. Later in the letterboxed sequence a single triangle can remain on the drive. Use the two rear references and verify that the surviving fragment still agrees. Check the actual transformed model against the closest intervening background before drawing it in the head-on shot.

| Local run | Evidence and limits |
| --- | --- |
| `ky3` | A moving switch worked, but halting partway exposed four missed submissions. A second switch exposed two additional edge cases. |
| `ky4` | The moving switch and first pause passed. A different pause lost three views, with five more misses over the next 12 attempts. |
| `ky5` | 419 of 420 candidates through the first launch. One further loss over the moving switch and 16 interrupted camera moves. The top and bottom edges crossed the hull simultaneously. |
| `ky6` | All 421 launch fits passed. The driver had already reduced the viewport to the opening strip. Using that height as the whole screen prevented the first model draw. |
| `ky7` | Driver `baa55a7a41405117c59447c882ae8c857077fe8979b2ec09f01ada977d60deba` drew 427 of 427 candidates through presentation 720. This included the opening at 391, one head-on correction and two port-side corrections. |

Compare `ky6-ramp-shots/shot29` with `ky7-ramp-shots/shot29` using the 2880 × 320 crop beginning at (480,920). Each has exactly 35 active rows. Of 921,600 pixels, 49,187 changed by more than six channel levels. No change extended outside rows 142–176 or columns 838–2445 in that crop. The upper and lower black fields were all zeros. Both old light passes reported zero intensity at this moment. The first powered view is separate.

### Twenty interrupted exterior switches

1. Pause in the Security Breach cockpit before engaging autopilot. Resume and select F2 in motion. Wait for the exterior to settle. Pause again.
2. Resume, select F1 and pause in the cockpit. Resume, hold F2 for a varying 90–280 ms and pause as the external camera sweeps around. Let the camera finish its move. Repeat 20 times. Compare `ky7-cross-shots`, `ky7-cross-view`, `ky7-cycled` and `ky7-20.log`.
3. At presentation 4,560 the cumulative counts were 3,111 candidates, 3,111 fits, 3,111 replacements and no restorations. This includes the 427 before the first camera change and views repeated while paused. The alternate three-landmark fit handled 231 draws, including 36 single-batch engine remnants and two narrow side references. No stale pose persists when either check fails. These are counts of recognized draws. They cannot detect missing objects that never reached the candidate stage.

This result covers the opening and specified F1/F2 movements on one pilot and driver. The gates, combat, other camera paths, device resets, timing and a reliable instance ID remain separate checks. See [the test protocol](../docs/flight-test.md).

## Return from zoom and Kuiper flyby

The new test follows the [failed departure](#rtx-fine-departure) using the same disposable Security Breach pilot, both fine studies and the 2160p setup above. Start at Europa, enter the external view, move out with Insert and back in with Page Up, and repeat from steady chase. Switch to F1, press A for the gate and let the cutaway return control to the cockpit. Compare the full journey with the earlier narrow tests.

| Run | What the private log and captures show |
| --- | --- |
| `ky7-gate` | 15 restored views during the crossing, starting at presentation 4,976. The original single exhaust was visible. |
| `ky8-jump` to `ky10-jump` | As the hull crossed the right edge, the count of rejected views fell from 16 to six to one. The last failure had a visible nose, a clipped pod and a short side support. |
| `ky11-jump` | All 16 close passes drew with 26 light layers and 16 powered pairs. Frames 1,168–1,169 and 1,645–1,647 had already fallen back on return from the two zooms before the jump. Shots 60, 63–65 and 67 show the gate approach, close pass and exit. |
| `ky12-zoom` and `ky12-range` | The first checkpoint recorded 827 placements out of 827. After both movements the count reached 2,856 of 2,856. Fifteen stern corrections included five narrow fits. |
| `ky12-jump` | At presentation 4,080 the driver had drawn all 3,235 recognized groups, including 17 tunnel corrections, 28 light layers and 17 powered pairs. No restored group or rejected tunnel pass was recorded. `ky12-past` shows the cockpit and the live probe objective after the jump. Returning through the menus retained the same pilot checkpoint. |

`bd1bcb3` checks the depth of the actual wing sections before allowing a close pass. `e4e1c60` uses the visible nose or the axis of the current jet inside the identified tunnel, with independent depth and support checks. `e8175f0` lets a complete, centered rear view refresh the short allowance for a partially visible stern. A fitted fallback cannot renew its own time limit. The desktop playback copy now uses the tested driver SHA-256 `9df0c8112850e72ca37983a5bc671ad8e3c0bc3c2f4d5c328d41681328928812`.

These counts include paused frames. They measure the recognized groups on one route and cannot identify a completely unobserved ship. Live controls, other gates, multiple identical craft and continuous frame times still need independent checks.

### Inclined Kuiper turn and short crossings

During a Kuiper F2 turn the bow landmark shrank to one triangle. In the local `rtx-cards` survey the paused camera kept alternating samples of the same incomplete forward reference. For this angle use the rear pair, upper spine and side pod to recover orientation at the normal scale. Verify the remaining forward fragment, both supports, chin and crown against the measured basis. A missing or mixed region, edge, foreground draw, ambiguous background or another ship in this path leaves the original intact. A triangle on its own never supplies a direction.

The compiled [inclined view check](../tools/glide/chaseview.h) was replayed on all 189 complete sets of nine aggregate regions recorded in `oc1-flight`. It accepted frames 17,912 through 18,078 inclusive, 167 sets with 37 distinct measurements, and rejected all 22 other sets. The depth of the fitted center was 37.80 to 38.10, and the largest independent region residual divided by the normal reference length was 0.00787 or less. These are offline checks, with repeated frames and no image comparison. The [synthetic fixtures](../tests/renderer/registration.cpp) move the near tip without steering the fit and displace each support to exercise rejection.

Five ordinary two-ship fits preceded this angle. The first sampled pair had 9,237 visible samples both before and after drawing the nearer original. The later four pairs were too brief for the 12-frame sampling interval. The opt-in foreground experiment now measures its first 96 pairs consecutively, then one per twelve. No queries run for the default profile. This trial alone cannot certify overlap.

#### Live repeat in Europa

Build `3902a4a67d50` reproduced the single-triangle bow near Europa with the full sky and the station behind it, at 2880 × 2160 inside the 4K desktop. In `rtx-turn` settle the F2 rear view, pitch under the ship, pull back with Insert and orbit across the nose. In `tu1-tilt3` the nose had one triangle, the drive pair 34 and the side pod 23. Their extents differed from the Kuiper trial. The fitted error was 0.0078 at frames 3,960, 4,200 and 4,320. No new fallback occurred between frames 2,640 and 4,320. The enabled captures before and after the off/on switch had identical decoded RGB data (digest prefix `2ef92c3ca3887db5ed`), the original was different (`61d108096212c9bc20`). The test also found an earlier gap. Holding End at minimum distance in `tu1-test-end` and then Delete took both rear references out of frame. At 2,640 there had been 492 fallbacks including the earlier exit. This still needs separate close-camera coverage.

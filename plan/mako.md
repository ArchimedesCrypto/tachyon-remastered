# Mako handoff

**Sable 18 r01 is available for design review.** Compare the [exterior](../assets/studies/sable/r01/review.png), [forward cockpit](../assets/studies/sable/r01/cabin/forward.png) and [flight display tests](instruments.md). These are independent studies. Both visual decisions are open, and the flight checks are still in progress.

[Track E07](https://github.com/ArchimedesCrypto/tachyon-remastered/issues/8) from a private [four-job Orion save](sol-training.md#investigate-mine-field). These checkpoints belong to the isolated test pilot. None include a retail game file or a personal pilot in the repository.

## From Europa to Halley

1. In the `rtx-a` GPU desktop, accept Quarantine Compromised from AGT. The board lists 11,200 and recommends EMP missiles. Buy two six-packs of Tesla missiles for 4,250 each and mount one in each launcher. Keep the Glint, Flare and Combat Scanner. Quit normally and keep checkpoint 2.
2. Relaunch with the [moving chase fix](drive-tests.md#moving-particle-retest). Autopilot via Luna to Earth. Track Argoso 914 with the boresight, follow the escort toward the Neptune gate and engage autopilot after the freighter enters the gate.
3. On the Halley approach, the game adds two neutralization orders. Cycle targets from the freighter to Sekanina, then Delsemme. Two Tesla shots were fired at each shuttle. Both were disabled. Their last visible hull readings were 91 and 100. Both objectives cleared.
4. Newburn Darts arrived. Use the two lasers to protect Argoso. The game reported Newburn 1 and Newburn 3 destroyed, then removed the combat objectives. The docking order stayed on screen. After the freighter docked, leave the original story sequence running through its scene changes.
5. The new control room has a different button layout. Personnel File names the Mako. The inventory screen showed no items. The board offered Hub Escort from Alpha Control at 5,460, The Blockade from Bora at 8,750 and GalSpan Escort from GalSpan at 4,060. Exit through the menus before selecting a job and keep checkpoint 3.

## What the game recorded

| Field | Orion before purchase | Mako after exile |
| --- | ---: | ---: |
| Credits | 12,700 | 6,000 |
| Enemy kills | 41 | 43 |
| Jobs completed | 4 | 4 |
| Lasers fired | 3,643 | 3,844 |
| Laser hits | 1,382 | 1,418 |
| Missiles fired | 20 | 24 |
| Missile hits | 15 | 18 |
| Courses completed | 0 | 0 |

The player spent 8,500 credits before departure. There was no ordinary fifth-job reward screen. The post-exile balance was 6,000. Check these outcomes against the unmodified presentation before deciding whether the sequence is equivalent. No listening test has confirmed every line of dialogue.

### Checkpoint 3 reload

A clean quit retained a 24,827-byte local pilot packet. Relaunching with `--refresh-art` transferred 16 components in a 173,056,000-byte archive (`f6fd9b1e609f74723aadcf766a9ac93d44672955d3836bc8c4830a54da7b1ce9`). All 439,900 pixels of the statistics region agreed between `exile-paid` and `exile-after`. The Mako label and three visible offers persisted. Pilot selection, control room, portrait, story and mission outcomes remain the responsibility of the installed game.

The 3D preview used a different material family from the Orion. A matching family also appeared among other craft during Quarantine Compromised, so a match by itself cannot prove ownership. Keep checkpoint 3 before accepting the first Fringe job. For a subsequent test use Hub Escort, which asks the pilot to escort the Venetian freighter to Independence Base.

### Checkpoint 4 and Sable 18

Accept Hub Escort. In the hangar open Configure Ship, buy two Glint Light Lasers and one Lead Target Assistant, then drag the purchases from Unmounted Stores to the two forward weapon slots and first system slot. Keep 2,500 credits. Exit from the control room and retain a separate checkpoint. Relaunch confirmed the new Hangar button, the available lasers and the targeting assistant initialization message.

[Sable 18](studies.md) is a separate, editable [design](../art/sable.json). The flight study follows the original Mako: slatted chin and slung cannon, striped shoulders and spine, open box pods, a ventral keel and a banded tail over three thrusters. It replaces the earlier single-drive study, which the live trials below used; the new hull has not flown yet. The pilot and muzzle anchors still date from that earlier study. The installed game owns weapon origins, targeting, collision, mission logic, audio and pilot state. Review the [4K frame](../assets/studies/sable/r01/review.png), chase and underside before accepting the exterior. Approval is still open.

### Live exterior, berth and cockpit trials

Use a separate copy of checkpoint 4 in the offline GPU desktop. Launch the game, load the pilot, visit the hangar and open Configure Ship. In `rtx-sable` the hangar replaced 403 of 403 placements during the second run, including close views. The new equipment image pointed toward the top of the screen. The third run added the [repair berth](yard-tests.md#first-fringe-hangar) and a shadow derived from the new hull. In F2 the broad utility pods and single central drive appeared in place of the game exterior. The [Hub Escort tests](hub.md) cover the subsequent launch camera work. Other unverified views retain the original craft.

In the forward view the Mako submits a different cockpit from the Orion. The [registration test](../tools/glide/courier.h) checks its drawing order, dimensions, rendering state, depth and projected bounds. The overhead lip can go out of frame. The lower trim draws after the windshield. Only a complete cockpit can enable the new instruments. The independently rendered 376-part cabin fits a 2880 × 2160 viewport with 1,188 clear middle rows.

| Trial | Observation |
| --- | --- |
| `sable3-slew` and `sable3-full` | Replayed all 124 ordinary and 150 large steering observations through the C++ layout check. All 274 matched. |
| `sable4-swing` | Replayed a further 124 samples, all accepted. At the 3,360-frame live checkpoint the renderer had drawn the cockpit 3,360 times, including 85 readings with visible motion. Zero rejected sequences or failed draws. |
| `sable5-look` | Fire both Glints and select Alpha Starbase. Switch the art off and on while paused. The target, range, weapons and radar contacts stayed in place. A missing small type style and the offset of the aiming point required another pass. |

Repeated paused frames count toward these totals. They do not measure the number of independent poses. The observations cover this pilot and setup. The driver has no reliable ownership flag for nearby ships with similar surfaces, and does not apply this hull to arbitrary groups sharing a palette.

### Exterior camera rotation

A free camera move around Sable 18 left a piece of the original cockpit glass suspended above the cabin. The glass can arrive separately from the opaque hull. The correction in `ca355fc` uses the verified local projection of the cabin to handle the separate glass pass. In the subsequent `rtx-orbit` trial the 33 recorded `ob3-seat` frames span an aft three-quarter view through a full side view. Inspection of the sampled stills found no detached glass. The unobstructed side view shows the new tinted canopy.

A separate C++ check replayed the projected bounds and counts of 472 candidate groups from `s13-angled`, `s13-f2yaw`, `freedom-orbit` and `s13-f2tour`. All passed the updated pose check. This uses reconstructed bounds for each visible group and cannot establish depth accuracy for each fragment. The change into F2 and crowded scenes still need independent checks.

### Cockpit to F2

At Alpha, enter the Mako cockpit with Ring Training Course accepted. Switch to F2, back to F1 and then F2 again. The first pass comes over the stern. Subsequent passes can cross the side with a much steeper camera. The earlier orbit check restored the original hull for 23 presentations on the first switch and 127 in total through five switches. The reset had to depend on the preceding cockpit and the live geometry together.

`b1e5efc` lets the verified Mako console open a short window for the extra angle. It expires on entering the settled chase view, changing scene, switching off the study or reaching 120 display frames. The high view requires open sky, the flight palette, a complete drive, a limited set of visible parts, consistent depths and a projected hull centered along the measured sweep. No earlier transform is reused. The C++ tests reject the same view without a recent cockpit, a cropped envelope, a different palette, an absent drive, a letterbox or the station file camera.

- All 326 candidate bounds from the five original switch recordings passed the revised solver with cockpit context. All 472 earlier orbit samples passed their previous path.
- In a fresh copy of the same pilot, `rtx-swing` ran four switches. The log through presentation 1,920 counted 907 candidates drawn and zero restorations. The extra angle handled 22, 28, 28 and 24 presentations respectively. These totals include repeated and paused views.
- The test used the installed game on the isolated 3840 × 2160 desktop, driver SHA-256 `d552f7d6c72d6874c1dd21ce9a1f4ee206d2e31ca7228cfc919947bfbdb4791d`. There is no proof yet for the same camera among multiple similar hulls or in other sectors.

### Two distant levels on the way to F2

The earlier `rtx-swing` count covers the detailed part of the switch. In a second Alpha trial the camera first showed two coarser levels that never entered that counter. Compare captured images and the complete draw survey with the log before accepting a switch.

1. In `rtx-review` restore `rtx-a` checkpoint 3, select Hub Escort and launch. The first run with both [fine revisions](studies.md) on driver `9f50b958bb6d84928f12a42dac050e87de86324e6d4ccc8b264d68bc4356a990` drew 737 of 737 candidates before F2. The first switch restored **37 detailed views** with an inconsistent fit by frame 7,800. The later `rv1-stern` survey also found 14 uncounted distant views.
2. Exit through the game's menus. Keep the same pilot and Kite, return Sable to its bundled revision and launch again. The driver reported 861 of 861 recognized placements by frame 2,160. The `rv2-first` survey found 35 out of 68 observations belonged to the two distant levels. The original ship was still present during that part of the switch.
3. Driver `c0a3c0e` checks the position, angle, depth and separation of five visible regions for four observed combinations of parts. It requires the recent cockpit, open sky and a full envelope. A separate count now reports `Sable sweep`. In the C++ replay, 111 earlier groups matched with those conditions. Removing the preceding cockpit, removing full sky or selecting a station preview each reduced the result to zero.
4. Relaunch the same bundle after replacing just the driver with SHA-256 `781f5265231678ef4d6160e14d565726f7dfa87cf099d93fcdc7e2e6fb591c78`. In `rv3-zoom1` through `rv3-zoom4`, the distant passes drew 67, 24, 24 and 22 of the 137 observations. Each pass drew all its observed groups. All 62 independently sampled distant bounds matched with flight context and none matched the three control conditions. The unedited center captures show the orange utility pods and single blue drive as the camera approaches. Through frame 5,160 the whole trial counted 4,122 placements with zero restorations, including repeated settled views.

The fourth step used bundled Sable. The original 37 close failures were intermittent. Repeat with both fine revisions before concluding the close problem has gone away. The [tunnel edge](letzer.md) is a separate camera problem.

## Fine Mako from the Alpha cockpit

Restore the disposable Hub Escort pilot in `rtx-review`. Keep both fine revisions loaded on the 3840 × 2160 RTX 3090 desktop. Exit the game through the menus after each run. Verify the pilot bytes, both selection files and the 26 individual components before flying again. Only the driver changed between runs 4 and 10.

* **First switch.** Leave the ship moving at 550, switch to F2 and pause during the camera move. In `rv4-first` the original hull appeared 103 times. Comparison with the earlier bundled run revealed a higher approach to the bow, a dip close to the underside and a cropped rear support. The survey in `rv5-first` showed the final side panel arriving after an unrelated lamp on Alpha. That interruption accounted for 48 failures. Checking the lamp's screen area and depth reduced the number to 17 on `rv6-first`. A cut lamp uses three triangles when it crosses the top or left edge. With both forms recognized, `rv9-first` drew 530 of 530 groups by presentation 960, including all 50 distant observations. This total includes the berth, launch and paused frames.
* **Zoom.** From F2, move closer with Page Up, pull out with Insert and return with Page Up. The first close test (`rv4-range2`) showed a large yellow engine and the original hull. Earlier reports had also omitted two distant levels. The new check measures the nozzle, pod, nose and two supports every frame and compares their projected proportions. The live counter separates three levels, lights and jet passes. See `rv5-range1` through `rv5-range5` for the returning jet and the later failure where the camera was almost level with the engine. The six level and partially visible cases in `rv6-range1-view` motivated a check that the far end of the brace stays put as its visible length changes.
* **Repeat with particles.** In `rv10-first` both distant intervals passed (27 and 23 views). The zoom covered all three levels. At presentation 4,286 the renderer restored one group when a dust streak interrupted the rear supports. By presentation 4,800 this was the only restoration in 4,306 recognized groups. The counter includes still images while paused. During the return to F1 six other distant groups were observed outside the zoom fit. Keep these separate from the recognized count.
* **Dust at the near plane.** The diagnostic flight `rv11` recorded a hit extending to reciprocal depth 1.0595 at the right edge and a second hit entirely inside the viewport at 1.0070. Both interrupted a group. `73b34e4` allows a crossing only for the identified additive streak at a measured boundary or with its complete six-point chart. The depth submitted to OpenGL stays unchanged. The other effects retain their prior limits. In `rv12-first` and `rv12-range1` through `rv12-range3` all 1,284 groups drew by frame 1,680, including 361 observed distant views. No group was restored during [travel](letzer.md#alpha-to-star-patrol-farpost). Five other distant observations near the return to F1 remain outside that verified zoom.
* **Limits.** The closest view cuts the outer pods at the edges. In the longest zoom, past the last three-dimensional level near 310 internal depth units, the game draws three tiny panels. Counting only solid hulls cannot verify that view. Keep the test separate from F2 in a crowd, arbitrary orbit angles and a proof of player identity.

See [the Alpha gate](letzer.md#alpha-to-star-patrol-farpost) for the close tunnel pass and arrival.

## Return to the cockpit before Farpost

The first classification of five missed views in `rv12-jump` placed them in the camera move back to F1. A new capture separates the camera move from the beginning of the gate shot. In `rv14-jump` all five views had no cockpit, full sky or established letterbox. The first visible margins in the material survey were 49 and 58 pixels high. The same sky reached 60 the next time it was reported. The renderer saw 345 distant views, drew 340 and never attempted those five. Counting recognized groups alone missed this.

In `rv15-jump` an earlier survey saw symmetrical margins of 7 and 28 pixels before they reached 39. The first attempt accepted 17 early frames but still missed three. One additional view at presentation 4,679 reverted to the original as the approaching ship changed from eight to nine surface calls. The distance from bow to pod on that frame measured 2.4284 units against a lower bound of 2.43. The [replay test](../tests/renderer/registration.cpp) checks the observed bounds and rejects the same group with a changed brace count. The additional case only applies to the nine-call gate view, with its own component counts and projected limits.

With `d8fe934` the two complete [Farpost repeats](letzer.md#alpha-to-star-patrol-farpost) each reported 373 of 373 distant observations and seven of seven opening views. This covers the tested Alpha camera move and the following gate shot. The longer zoom beyond the solid model and other routes remain open.

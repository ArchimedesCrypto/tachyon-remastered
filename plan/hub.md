# Hub Escort

Run the retail single-player campaign in the [isolated lab](../docs/play.md). Begin from [post-exile checkpoint 4](mako.md#checkpoint-4-and-sable-18) on Easy. The fresh pilot has the Mako, two Glint Light Lasers, a Lead Target Assistant and 2,500 credits. There is no wingman. These tests use the centered 2880 × 2160 view on a 3840 × 2160 desktop.

## The route and the camera

Launch at Alpha. Jump to Star Patrol Farpost, select the Venetian and follow the escort. Wait for the destination before engaging autopilot. In Scrap Yards a temporary **Contract Cancelled** message leads to **Protect Venetian**. Keep flying and protect the freighter. Leaving the sortie at that first message loses the opportunity to finish the escort.

The departure test uses the full screen position and depth intervals of visible regions. Missing, mixed, doubled and clipped combinations retain the original. The two distant combinations are specific to the outbound sequence. They require the letterboxed sky, an exact set of eight or ten surfaces and five consistent reference points. No camera matrices, pilot identity or mission variables are available. The renderer cannot reliably distinguish every NPC in an unrelated scene.

* The first test replayed 92 saved sets of summary measurements through the C++ position check. All 92 matched. A further 22 observations from `s7-ramp` also matched. This only tests the math on complete observations.
* In the first live test (`7ec01b5`), 23 close shots and one intermediate shot reached the display. There were 219 recoveries to the original. The masked launch structure interrupted the hull before the last surface. The failed flight near the Venetian later exposed the underside of Sable in the loss camera. The game returned to the Mako berth.
* With the masked screen deferred (`s8-ramp`), the driver counted the distant placement as successful, but saved frames 2 through 12 showed empty floor. The same happened after the two flood panels were queued. Comparing counts alone missed this failure.
* A diagnostic build measured the depth at the center of the proposed ship. At frame 648 the predicted inverse depth was 0.0049844 and the landing deck was already at 0.0057809. The ship and deck both use a camera offset of −10,240 OpenGL units on this driver. Omitting it from the ship left the entire hull behind the deck. The [fix](../tools/glide/scene.h) uses the actual current units from the first surface of the shot on the hull and engine and restores state after each draw. No depth override or always-visible pass is used.
* In `s10-ramp`, the origin changed depth during the model pass, and the exterior and engine became visible at a distance. The diagnostic build counted 407 matches with no fallback up to the cockpit. The first 11 even-numbered screenshots through frame sample 20 all showed the ochre finish. Inspect the saved pictures as well as the logs when repeating this check. The narrow collection of depth measurements was removed before the next build.

### Clean camera retest

On `4eee116`, the `s11-ramp` launch run drew 411 of 411 eligible groups with zero recoveries up to display frame 840. There were 169 berth groups and 242 letterboxed groups (208 distant, 9 intermediate and 25 close). Eleven sampled launch images showed the new finish. Check the small ship against the runway at sample 8, the central bell opposite the lights at 16 and the receding hull at 18. The bright flare in the last view still needs review. These totals count identified groups. They cannot demonstrate correct behavior for off-camera objects or every frame in other sectors.

This Windows host ran Wine 11 with D3D12 on an RTX 3090. The clean driver was selected for local playback after the run. Its x86 library SHA-256 was `8fe34e2c54ab392aa565b5ecd2a65c8de7e7795961940196f1fb3e117f280dce`.

## The Venetian

Compare the paired views at Farpost (`s7-hover`) and the close pass in Scrap Yards (`s7-shipyard`). At range 2.13, Farpost showed the new illuminated cabin windows and orange cargo panels. The distant representation changed to cooler panels at range 6.95 in Scrap Yards. At range 2.69, the renderer recognized 18 of 18 opaque material keys from that angle and at range 1.30 it recognized 23 of 23. The target screen can use the same finishes at a different distance. These are coverage counts for the observed view, including that screen.

At range 0.40 two high-detail panels still had their original finishes. The 62 subsequent snapshots (`ven-sharp`) also revealed a third surface previously recognized only at Farpost. The revised table now covers the 22 distinct keys observed during that sequence. A synthetic test checks consistent assignment for both sector palettes. The new finishes use the existing freighter's geometry. A separate exterior design, distant colour consistency and moving-part checks are open.

## Payment and reload

Keep following the escort through Scrap Yards. The last hostile defeated here was a Piranha. Jump to Independence and stay with the Venetian until the objectives explicitly show **Contract Complete**. Return through Scrap Yards and Star Patrol Farpost, then dock at Alpha. On one arrival at Farpost the Mako stopped facing a mast at close range. Autopilot resumed after a manual turn and a short flight clear of the station.

The offline desktop `rtx-sable` retained the same preflight pilot as `rtx-a` checkpoint 4. Its own checkpoint 2 was saved at the title screen after collecting the reward, before accepting the next contract. The debrief (`hubpaid-end`) and the subsequently reopened personnel file (`s12-return-stats`) agreed.

| Check | Before departure | After debrief | After full restart |
| --- | ---: | ---: | ---: |
| Credits | 2,500 | 7,960 | 7,960 |
| Completed jobs | 4 | 5 | 5 |
| Enemy kills | 43 | 46 | 46 |
| Current ship | Mako | Mako | Mako |

The game paid 5,460 with no wingman deduction. Pixie Kerral appeared in the wingman list at 500 credits plus a 5% fee, both before and after the restart. This check did not hire her. The later screens showed 4,634 laser shots, 1,466 laser hits, 24 missiles fired and 18 hits. These are pilot totals.

The restart replaced all 21 lab components, including the driver built from `2d3cf49`. The two visible job-board captures (`s11-paid-jobs` and `s12-return-jobs`) were byte-identical. The only RGB differences between the two personnel captures were within the rotating ship preview at x 2364–2651 and y 1466–1570 in the 3840 × 2160 frame. The job board showed The Blockade, GalSpan Escort and Hospital Emergency. Scrolling revealed Ring Training Course. In the separate Hospital Emergency preparation, the equipment screen showed the same two mounted lasers and Lead Target Assistant with the same credit balance. No original game files or captured frames are stored in Git.

This route exercises real mission progression, save persistence and a change of graphics build. A paired run with the visual layer entirely disabled, dialogue timing, wingman behavior and later campaign branches remain open.

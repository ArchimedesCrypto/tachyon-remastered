# Kite 07 engine tests

These are private, single-player tests on the same installed edition and disposable [Glide lab](../docs/glide.md#twin-exhaust). The original flight model, HUD and control handling remained in charge. The two new emitters are anchored to our Blender design. No original plume artwork is used in them.

## Controls

- The first 3D trial showed a central yellow glow in empty space between two outboard engines. It needed separate handling from the opaque group.
- **jets-a** measured only aggregate modulation and distance, with the normal effect still visible. The measured drive passes had zero modulation at idle and in the hangar. Sampled cruise values included 0.408 and 0.467. A boost sample reached 0.824. The geometry extent did not reliably distinguish throttle settings.
- **jets-b** rendered two new exhausts at 640 × 480. Rear and oblique F2 views showed both plumes. In the same angled view with power at zero, the blue exhaust disappeared and the physical nozzle rings remained. During the next boost test the camera cut to a tutorial sequence, so that screenshot cannot verify the boost appearance.
- **jets-c** used 2880 × 2160 on a 3840 × 2160 virtual display. All three shader passes were accepted in external flight. A paused three-quarter camera showed the original appearance when disabled and the new nozzles and plumes when enabled. At a second angle the pilot stopped, returned to the original graphics, re-enabled the study, then applied afterburner. The survey later reported 0.851 for all three passes during boost.

## Paused comparison

The driver draws in the central 4:3 viewport. The following whole-frame counts use RGB pixels in unedited 3840 × 2160 captures. Side pillars are the 480 columns on each side. The active effects still animate while paused. The last three rows use the same stopped camera angle after it settled.

| View | Blue plume pixels enabled | Original | Re-enabled | Changed pillar pixels |
| --- | ---: | ---: | ---: | ---: |
| Oblique cruise | 27,797 | 0 | 26,145 | 0 |
| Idle | 0 | 0 | 0 | 0 |
| Cruise from above | 20,262 | 0 | 21,983 | 0 |
| Afterburner | 46,177 | 0 | 39,696 | 0 |

Here a blue pixel has a blue channel above 170 and red below 80. This is a useful check only in these particular views, where the control and idle frames have no such pixels. In the idle trial the first and re-enabled frames were identical in all 8,294,400 pixels. Switching to the original changed 1,002,128 pixels. Blue-pixel counts cannot establish exact geometry, timing, intensity or visual approval. In the strongest boost sample one tail approached the bottom edge. Test near clipping and heavy combat separately.

## Remaining risks

Each pass is checked independently. One effect can revert even if the ship stays visible. The color response is tuned to the isolated Mesa display. The hot centers can clip to white. Foreground occlusion and visibility through transparent objects still need paired tests. These observations grant no campaign, weapon timing, multiplayer or audio result.

## Quarantine Compromised

The `rtx-a` pilot fitted six Tesla EMP missiles in each launcher on the fourth-job save. At the start of the next job the hangar view still worked but the launch reverted. An unknown 16 × 16 surface appeared in 95 of 105 launch and cockpit samples. F2 also showed a central exhaust plume between the two new sockets. Both problems occurred on this route. Changing the missiles alone has yet to establish whether the loadout causes either behavior.

Commit `f6542d8` adds the observed opaque surface in just one palette. It also accepts a second pair of 64 × 64 jet and halo keys under the same spatial and blend checks. Testing after restarting with art bundle `ad662b7bd1c739c7507139973b8229b813e4565ad5cf66905f728fafca4e10fe` gave the following results.

* Through frame 1,200 in the hangar and launch, 630 of 634 candidate frames drew the replacement. One incomplete group, one inconsistent fit and two clipped views reverted. On the last sampled launch pass all three engine layers had intensity 0.376.
* The moving F2 transition showed the two blue jets separately. At frame 1,440 the three layers agreed at 0.412.
* At the closest settled view, a small translucent particle interrupted the hull when flying forward. Pausing removed that draw, at which point both blue plumes and the replacement hull appeared. This isolated an ordering problem that a paused inspection misses. Check F2 while moving before counting this view as covered.

### Moving particle retest

The moving camera placed a depth-writing dust fleck between the 23rd hull group and the remaining five. Here the old grouping stopped before the nose. With the simulation paused, the same camera emitted all 28 groups uninterrupted. A survey on driver `d78ab65f7cf87ec3f34c3a1484dfd43e6f6adf85c0deee6d6b6d95af59504725` reproduced the split with one small triangle at depths between about 7 and 14.

Driver `b97540aa591e369e473a247d31f7d70379baa381f83558134f1b742b114a66bc` draws original dust and [gantry](yard-tests.md) designs in the same bounded queue as jump lights. These two shapes write depth inside their contours with ordinary alpha blending. The other lights still add color and leave depth unchanged. Mixed batches restore the correct blend and depth states between passes.

After four misses in the hangar and launch, two more occurred as the chase camera moved in. The support region was too small at frames 1,235 and 1,236. In the settled view a timed 15-second flight overlapped the reports at frames 1,440 and 1,800. The replacement count increased by 360 and the reversion count stayed at six. These reports include time spent paused. The running and paused images both showed two distinct blue plumes. By the 960th group using the queue, it had resolved 5,651 dust flecks and 221 gantry draws with a peak of 39 pending commands and no overflow. The local comparison is `spark-chase` against `held-chase`.

## Top edge during a steep orbit

At the end of `uf1-turn` in Kuiper the old central plume showed between the two new engine mouths. That plume reached the top edge. Clipping raised its triangle count from 32 to 48. The two matching light layers had already followed the new sockets.

Commit `9d736bb` checks the clipped part separately for a Kite outside the close chase view. It needs both earlier layers on the same hull in this frame. The light has to be at the expected socket with the outer end of its axis at the viewport edge. A displaced light, an edge only at the root, a second jet or missing prior layers keeps the original. The ordinary uncut test is unchanged.

For the retest in `rtx-slide`, restore `kite-b` checkpoint 2, launch, fly away from Europa, press F2 and let the rear camera settle. Use End and Insert, followed by End and Page Up. At an estimated depth of 25.18 and pitch of −33.5°, `sl1-downstill` showed a 64-triangle plume at y = 1. The two blue trails reached the upper edge. Run `python -m tools.lab --session rtx-slide pair jet-tip` while paused. Keep the resulting review and its 26-component manifest private.

Within [1340,2500) × [0,660) of the 3840 × 2160 comparison, the original frame had zero pixels with blue above 170 and red below 89. The enabled frame had 43,163 such pixels split into two groups centered near x = 1,599 and 2,220. Both side pillars stayed black. By presentation 4,320 the log recorded 1,297 clipped jet draws and zero rejections. The [slides](placement.md#slide-in-both-directions) added 718 draws with zero rejections. Repeated paused presentations contribute to these totals. This checks the continuous nozzle effect. Particle trails under boost and nearby traffic still need separate checks.

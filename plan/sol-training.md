# Sol training and pilot controls

This log concerns the unmodified mission in the installed Steam edition, in the private [offline lab](../docs/compatibility-lab.md). All pilot data stays in the running disposable desktop. Results here cannot establish Windows parity, multiplayer support, audio timing or full campaign preservation.

## Menu restart control

**reopen** used a 640 × 480 virtual desktop with `--glide --study enamel --shape kite --survey` and the twin-drive build. The original client reported version 1.00.00.36r.

1. With the first game open, both an accidental second `launch` and an early `relaunch` were refused. The game remained playable.
2. A new test pilot reached the Sol base. Exit Game returned to the title, and Exit closed the client normally. The two temporary save files were 448 and 24,092 bytes. The desktop stayed active.
3. With `art off` requested, `relaunch` started the game again. The renderer reported a fresh frame one. The same pilot appeared in the first slot. Play returned directly to the base.
4. Taking the training job showed the original Orion in the hangar. No replacement had been submitted through frame 2,160. Requesting `art on` restored Kite in the same hangar. The first successful draw registered on frame 2,653.
5. Launch proceeded into the first lesson. The same 207 fallbacks occurred as in the previous 640 × 480 control. [Placement coverage](placement.md) is a separate test.

No save importing, editing or file copying is needed. This checks an initial pilot and a clean client restart only. Test contract credit, post-flight saves, branch choices and restoration on a second machine separately.

## Paid Instructor Training and reload

**kite-b** ran the Steam game at a centered 2880 × 2160 on an offline 3840 × 2160 desktop. The graphics study ran with `--glide --uhd --study enamel --shape kite --survey`. The driver digest was `b6ec00537cde0c8f9266abcc0d0c4cf80c5ef09d57765eb7fee747f6621c5794`. This flight predates the expanded palette and twin-drive fixes. It includes in-flight visual switches. Only the game's own controls, mission choices and saves were used.

1. The first slot began in Sol with the Orion and 6,000 credits. Take Instructor Training on the job board and launch. The game set a route through Luna to Venus.
2. Complete the mine and fighter exercises. The observed targets were 15 Dragon mines, six Ace mines and two Griffon fighters. The next exercise introduced a frigate. Select subsystems with the apostrophe key and use the selected power plants as targets. The HUD moved on to targeting instructions once the rear plants were disabled.
3. **Return to the training buoy.** After the frigate exercise, manually selecting Earth or Luna and flying close to the Luna gate did not permit autopilot. Upon approaching the buoy the Raven exercise appeared. Cycle targets and select one in the boresight. Continue through shield redistribution, power allocation and transfer controls. Target the cargo crate, approach it, stop and accept clearance with Enter. The game displayed contract completion at pickup.
4. The mission provided a two-jump route to Europa through Luna. Autopilot took the pilot through both gates and then to the base. The approach cut between the two hulls during docking. This is a known visual failure. The pilot returned to the control room after debriefing.
5. Inspect Personnel File, return to the control room, choose Exit Game and quit from the title. The first re-entry attempt failed while Wine was closing. After it finished, `art off` and `relaunch` allowed the same pilot to resume. Reopen Personnel File after the scan animation. The original Orion was visible. No hull replacement was recorded in the restarted client before the switch back on.

| Retail result | Debrief | Before exit | After reopening |
| --- | ---: | ---: | ---: |
| Jobs completed | 1 | 1 | 1 |
| Enemy kills | 23 | 23 | 23 |
| Lasers fired | 1,920 | 1,920 | 1,920 |
| Laser hits | 1,200 | 1,200 | 1,200 |
| Missiles fired and hits | 0 | 0 | 0 |
| Courses completed | 0 | 0 | 0 |
| Credits | 6,700 | 6,700 | 6,700 |

The debrief credited 700 with no wingman deduction. The statistics rectangle in the private pre-exit and post-reload Personnel File captures, `[620,1450) × [435,965)` in desktop pixels, had **zero differing RGB pixels** out of 439,900. After switching the study back on, the next board included Ring Training Course, Combat Training and Escort Mining Vessel. The game treats the contract and a course as separate counters.

This checks persistence of one earned result with graphics reverted. It cannot establish the same hit rate on an independent control flight, voice playback, native behavior, continuous visual coverage, or any later campaign outcome.

### Renderer refresh control

The same `kite-b` session refused `relaunch --refresh-driver` while the old client was running. After a normal quit and Wine shutdown, the option loaded the [depth grid revision](placement.md#checking-scenery-and-tunnel-particles-by-screen-area). The display stayed at 2880 × 2160 inside 3840 × 2160. The same statistics region again matched in all 439,900 pixels. The rotating Personnel File preview used the original appearance during the first 222 observed groups. That small view needs its own camera calibration.

### Complete visual refresh

On **kite-b**, `relaunch --refresh-art` refused the running client while it was at the title. After a normal exit the same command installed 14 files, including the renderer used by [vault-b](world-tests.md), and opened the existing 2160p desktop. The original pilot showed the same seven counters and 6,700 credits. The 439,900-pixel statistics area again matched exactly. All changed pixels in the two full desktop captures were confined to the rotating ship preview.

`python -m tests.verify_refresh` separately exercised the update in four empty lab containers with synthetic files. The good transfer completed. A truncated transfer and a destination symlink both stopped before publication. A forced error halfway through the moves restored the prior files and removed newly staged components. The dummy pilot was untouched in all four runs. These checks cover installation errors, not a Docker or host shutdown during the update.

## Escort Mining Vessel

The same `kite-b` pilot accepted the next AGT contract using the refreshed [vault-b renderer](world-tests.md) at 2160p. Travel from Europa to Luna. Fight in the vicinity of the freighter, then stay with Burkhart 4192 on the way to Ganymede. Autopilot was unavailable during part of this pursuit. Steering through the gate with the afterburner worked. In Ganymede the objective list showed the Centaur and Dragon elements and the protection order. After the last Dart was destroyed, the game marked the contract complete, set a return route via Luna to Europa, then requested docking.

The test used ordinary controls in the offline desktop, including repeated pauses for inspection and aiming against the visible indicators. It is unsuitable for measuring human proficiency, time to complete or frame pacing. The driver neither knows nor sets the mission result. The installed profile was untouched.

| Statistic | Before | Debrief | Personnel File |
| --- | ---: | ---: | ---: |
| Completed jobs | 1 | 2 | 2 |
| Enemy kills | 23 | 28 | 28 |
| Lasers fired | 1,920 | 2,871 | 2,871 |
| Laser hits | 1,200 | 1,310 | 1,310 |
| Missiles fired and hits | 0 | 0 | 0 |
| Courses completed | 0 | 0 | 0 |
| Credits | 6,700 | 12,300 | 12,300 |

The debrief awarded 5,600 without a wingman deduction. Personnel File still named the Orion. Several civilian Mako notifications appeared in transit before any change in player ship. The next AGT contract offered was Security Breach at 4,200. A normal exit left two private saves at 448 and 24,092 bytes. The byte lengths are observations, not a test of the contents.

Visual defects in this flight included a visible square around the sun on the new sky, the old giant in Ganymede and intermittent changes of cockpit when turning hard. A docking sample showed Kite aligned with the hangar, which does not establish continuous coverage. Through renderer frame 45,960 the cumulative counts were 3,344 candidates, 3,144 replacements and 200 restorations including menu and transition views.

### Escort reward after a second full refresh

A normal quit and `relaunch --refresh-art` installed 14 components from visual bundle `a58b5bf9f72415275ec8f2b95148d536f28a6796f5ae687162a6ef29c5e33d18` in the same desktop. Select the existing pilot, Play and Personnel File. All statistics and the current ship label agreed with the previous session. The same 439,900-pixel statistics region had **zero differing RGB pixels**. Over the entire desktop only 62,357 pixels changed, confined to the animated ship preview at x 2,221–2,853 and y 1,407–1,591. No save file was imported or manually altered.

## Security Breach retry and loadout

The `kite-b` pilot accepted Security Breach on the AGT job board. In Configure Ship the pilot spent 8,700 for a Flare medium laser, 12 Tigers, 8 Sunspots and a Combat Scanner. The second laser slot still showed a Glint. After the first loss near Griffon 1 the game returned to the hangar. Both launcher counts were back to 12 and 8. The equipment was still fitted.

The pilot exited normally. A full refresh to visual bundle `14cca270dbe27d07d8da288692c3d76f232b58df91997a82476876d97cba85cd` opened the same private profile. Personnel File showed an Orion, two completed jobs, 28 kills, 2,871 laser shots and 1,310 hits, zero missiles fired or hit, zero courses and **3,600 credits**. The job board offered Continue Job at 4,200. Configure Ship showed the same two laser slots and 12 and 8 rounds. This checks a retry from a paid loadout across a renderer change.

The second attempt reached the probes and fighter encounters in Kuiper, then returned to the hangar after another loss near the frigate. Neither loss counts as a completed job. The scanner, new weapons, changing targets and multiple simultaneous enemies provide useful coverage that the first tutorial lacks.

## Security Breach completed at 2160p

The third attempt used the game's Easy setting on this offline pilot. The pilot died near the frigate after expending the missiles. For the fourth attempt, keep Easy and the same equipment. Bundle `2342459952c9a45300f3ba4ff9d63d555eb5983ee3a0763cd5d69d175842a55f` contained 15 components, including driver `c59f9a585b28824db759282d936771769031d960d68ac528d64431d31a2df3ea`.

1. Continue the job in the opening Orion. Select linked Glint and Flare. Clear the Libra probes and Banshee fighters using lasers. Use the Combat Scanner to select Griffon 1's power plant on approach.
2. Launch the Tigers from behind the frigate. At the new Saber objective, fly away, engage the two Darts separately, then return toward the allied Orions. Targeting the friendly ship identified Crow 5 at range 10.06. Switch back to the last enemy, fire the Sunspots and finish with lasers. Some missiles were intercepted.
3. At range 2.27 the HUD reported completion and ordered a return to Europa. A bright destruction flash covered the world in both switch positions, then faded to debris. Autopilot returned the pilot through the tunnel and brought the craft into the station. The study still reverted at some gantry crossings.
4. The debrief credited **4,200** without a wingman deduction. Personnel File still reported an Orion. Quit normally and save private checkpoint 3. Reopen with `relaunch --refresh-art` and bundle `9adc5eb6591d6b7b0b530203dcd566ad320cfaa8ee85a956ac961774d7872e4c`. The subsequent board offered Investigate Mine Field at 4,900.

| Counter | Before | Debrief | Reload |
| --- | ---: | ---: | ---: |
| Kills | 28 | 36 | 36 |
| Jobs | 2 | 3 | 3 |
| Laser shots | 2,871 | 3,467 | 3,467 |
| Laser hits | 1,310 | 1,382 | 1,382 |
| Missiles fired | 0 | 20 | 20 |
| Missile hits | 0 | 15 | 15 |
| Courses | 0 | 0 | 0 |
| Credits | 3,600 | 7,800 | 7,800 |

The `breach-paid` and `breach-after` statistics panels matched across all 439,900 desktop pixels. All 89,914 changed pixels on the desktop were inside the rotating ship preview at x 2,137–2,848 and y 1,401–1,605. This compares the same saved pilot with two art revisions. It is not a controlled replay of the battle.

## Investigate Mine Field

The private `rtx-a` desktop loaded a duplicate of `kite-b` checkpoint 3 on the opt-in [GPU path](../docs/gpu.md). The original pilot stayed in the other desktop. This exercise checked the saved pilot across Wine builds and the flight display during a manual gate crossing.

1. At Europa, accept the 4,900-credit AGT contract. Launch the opening Orion with the two lasers linked and the launchers empty. Engage autopilot to the Kuiper region.
2. Select the mines with `/`. The targets in this flight were Rapier 3, 2, 1, 5 and 4. Destroy each with lasers at roughly 1.2 to 1.8 km. The contract completion message preceded a new threat from Blood Clan Shrikes.
3. With autopilot blocked by hostiles, steer toward the Europa waypoint. Avoid the nearby asteroid and the friendly ship crossing the gate. Fly through the gate and engage autopilot on the Europa side for docking.
4. The debrief awarded all 4,900 credits. Exit through the menus and keep the first `rtx-a` checkpoint. Restart with art bundle `ea796f67b76850de162e11e2ad77dc5286b53f885fe935b55c7a39fed9334315`. The ship still read Orion and the next AGT offer was Quarantine Compromised at 11,200.

| Counter | Before | Debrief | Reload |
| --- | ---: | ---: | ---: |
| Kills | 36 | 41 | 41 |
| Jobs | 3 | 4 | 4 |
| Laser shots | 3,467 | 3,643 | 3,643 |
| Laser hits | 1,382 | 1,382 | 1,382 |
| Missiles fired | 20 | 20 | 20 |
| Missile hits | 15 | 15 | 15 |
| Courses | 0 | 0 | 0 |
| Credits | 7,800 | 12,700 | 12,700 |

The laser hit counter stayed constant even after the five mines. A replay with original graphics would be needed to attribute that behavior. The 439,900-pixel statistics area was identical in `rapier-paid` and `rapier-after`. The 80,009 changed desktop pixels fell inside the rotating ship preview, x 2,130–2,797 and y 1,401–1,605.

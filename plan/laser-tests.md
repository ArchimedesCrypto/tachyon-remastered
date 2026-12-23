# Opening laser study

This is an optional rendering treatment for the starting light laser in the installed Steam build 19321. Flight, aim, shot count, power, sound, collisions, scoring and impact timing remain under the game's control.

## Procedure

Use a new [Kite lab](../docs/glide.md) with `--survey`. Start Instructor Training in the opening Orion, stop and fire once into empty space. Pause while the bolt is visible. Capture off and on views without changing the camera. Check `Pulse:` in the local renderer log and repeat using F2. Let the camera settle before comparing images. The camera can keep moving briefly after the simulation pauses.

The material survey found three additive passes per complete shot, all with depth tests and no depth writes. One observation of seven pulses had seven elongated groups and two sets of seven flares. The [renderer](../tools/glide/bolts.cpp) estimates the long axis and endpoints in camera space using just the current group. A new white-blue core, cyan sheath and low intensity outer rings are shaded analytically. Reciprocal depth varies along the ray. The small cap follows the projectile's tilt while the halo faces the camera. All three passes leave the depth buffer unchanged.

## Evidence

- **beam-b** at 640 × 480 and **beam-hd** at 2160p used driver `27fdf91b2aa2d9db5a8faa87409382b39cf1b9bc968fb32a7fe4aec12de2c752`. In a paused 2160p frame the original and new laser center lines crossed x = 1,550 at y = 1,150.984 and y = 1,150.778. The new bright core occupied more area. In a different 640 × 480 exterior pair, the fitted center lines differed by 0.02 pixels at x = 213. Several close views still showed the original hull. The initial flat-cap check rejected sloped end caps when their depth span reached 0.104 units.
- **beam-c** and **beam-fixed** used `045cd7eae8a8d88b7949ee84bb0e352fd581682ea81f109c9861b3beaf236d94`. The revised shader narrows the core and preserves the cap angle. All three passes drew through 3,000 recorded requests each at 640 × 480 including the affected chase angle, and through 1,000 each in the 2160p cockpit sample. A different pulse at 2160p crossed x = 2,117.5 at y = 1,111.197 in the control and 1,111.013 in the study.
- These are repeat draws including paused frames. The counts exclude batches that do not match a complete pass. The estimates fit a line through bright cyan pixels in a small private capture rectangle. For the 2160p retest the rectangle was `[2060,2175) × [1080,1140)`. The test selected blue above 175, green above 150 and blue at least as strong as red. This is an alignment check, not a hit test.
- `python -m unittest tests.test_renderer` checks 36 synthetic orientations, invalid depths, degenerate caps, an outlier and the separate material identities.

Cropped or ambiguous beams can keep the original appearance. Remaining checks include the muzzle alignment of the new ship, direct impacts, shield feedback, multiple pilots, zoom, varied ship loadouts and busy scenes. The earlier [paid training](sol-training.md) used another renderer. Its hit statistics cannot establish parity for the laser study.

## Mixed laser banks

In `kite-b`, set the primary to linked Glint and the secondary to Flare. During Security Breach, stop in Europa with the engines idle. After 2.7 seconds of settling, hold Space for 0.13 seconds and pause. The resulting survey contained **three cyan pulses and one violet pulse**, each with a long group of 24 triangles, a tilted cap and a camera-facing halo. The earlier test with just the Flare as primary and Sunspot as secondary showed one violet pulse **and a separate missile and trail**. The physical projectile is a different draw from its trail. The HUD's secondary selection matters even when testing the primary trigger.

At 2160p the violet trail occupied a distinct draw with an observed length of 21.421 camera units. Its cap and glow dimensions agree with the smaller amber family. The renderer distinguishes the two by material identity, gives each its own colour and preserves the game's linked fire, aiming and ammunition. The synthetic checks sweep 36 angles for all four families, including cap tilt, halo extent and cases where the dimensions belong to a different weapon. Live verification for each new colour is separate.

### Kuiper crossfire

In the 2160p `kite-b` run of [Security Breach](world-tests.md#kuiper-flight-at-centered-2160p), `third-crossfire` included four amber bolts and two green bolts during a blue hit flash. Switching the study off and on at Banshee 1 range 1.87 showed the new amber light on the original trajectory. At the first 1,000 requests the amber pass totals were 999 long groups, 1,000 caps and 999 halos drawn. One long group and one halo retained their original appearance. The first rejected long group spanned only 4.857 × 2.987 × 6.559 camera units. The same shot cannot establish whether all clipped cases revert correctly.

That build did not draw new violet or green shots. The green observation supplied a distinct group of three keys, a cap measuring 0.904 × 0.911 × 0.454 in one orientation and a halo 2.046 units wide. The new profile has independent dimension checks. Check it alongside the violet bank and the heavier red shots in the next flight.

### All five colours in flight

The third Security Breach run provided a paired view of a heavy red shot when targeting Griffon 1's power plant at range 5.97. At 3,000 requests per pass, the renderer accepted 2,988 long groups, 2,778 caps and 2,999 halos. Some grazing views still keep the earlier caps.

The fourth run used `c59f9a585b28824db759282d936771769031d960d68ac528d64431d31a2df3ea` with the same loadout. The `both-f4` survey again contained the mixed Glint and Flare bank. A paused `f4-lasers` switch showed the violet core, with the closest cropped light shots still on the original path. In `green-f4` the renderer handled incoming green shots during the Banshee encounter. Each of the three violet passes reached 53,000 and each green pass reached 2,000 with zero logged reversions by those milestones. The green long group measured 18.925 camera units along Z in the final sample.

The two Banshees and all Libra probes were destroyed using lasers in the fourth attempt. These outcomes show that combat remained playable during this test. Paused redraws dominate the totals. The test does not establish identical damage or timing.

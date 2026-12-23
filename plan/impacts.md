# Rapier detonation study

Private test of [E12](epics.md#e12) in Investigate Mine Field. Restore the [third paid pilot](sol-training.md#security-breach-completed-at-2160p) into a fresh, isolated lab desktop. Select the job at Europa and use the ordinary approach to Kuiper. Select Rapier 3, cut the throttle at 3.2 and fire the linked Glints and Flare at about 1.5. Pause at the flash and at the shell. Re-enable the art at each stop before advancing. The mine, damage, comms and objective progression belong to the running game.

The [material list](../tools/glide/aperture.h) admits exact tag, palette, format, dimensions, triangle count range and blending. [Light validation](../tools/glide/aperture.cpp) checks positions, depth, coordinates, colour and draw target. Each [optical layer](../tools/glide/aurora.h) interpolates the live tint and opacity at its submitted depth. All effects use the existing draw order. None creates a particle or uses a separate clock. The same materials can be reused by other effects, including distant points and trails.

## Blink and fade at 640 × 480

- `burst-a`, driver `bfe1c0562673dfc1b2c444f0ae4c730e2890bd16b5ff7b0f0b934959d30dd6ed`. Confirm all eight new layers reached the back buffer. Observed the target drop to 20 before detonation and subsequent selection of Rapier 2 at 21.48. Paired `pop0` and `pop1` exposed a remaining coarse halo.
- `burst-b`, driver `38ebef81d9cd3c10343ddb5fac3d336c86ebce24d0316b5c41307f3d3fc21ce1`. A separate additive layer has a short horizontal flare and radial falloff. The later shell and some small embers still used the old art in this test.

At each pause compare the same 425 × 208 region, x 90–514, y 114–321 inclusive. Count pixels with all three 8-bit channels at least 245. The region includes part of the objective text and reticle. These counts describe two frames and do not assess flash safety or exposure across an entire mission.

| Stop | Art off | Art on |
| --- | ---: | ---: |
| First flash | 13,908 | 7,118 |
| Expanding shell | 10,552 | 3,520 |

The second run supplied 33 further samples across the fade. Material lookup uses the individually observed frames. A new key retains its original appearance until identified.

## Shell and central flash at 2160p

`rtx-a` used the [WSL GPU configuration](../docs/gpu.md) and driver `3be3ff03d4187f899ccf50e8ed38049515513b51c61ef04f8c18bfa41ee70df7`. Two new radial effects preserve the actual depth across the outer mesh and the single depth of the inner ring. Only a sufficiently round, complete, correctly sized draw can supply the center and radius. A clipped or combined group can revert. A late ring and one low-resolution ember identified in this run were added afterward.

Count near-white pixels again, this time in x 1,190–2,579, y 442–1,449 inclusive, at two stops after firing at Rapier 3. See `flash` and `shell` in the local test captures.

| Stop | Art off | Art on |
| --- | ---: | ---: |
| Flash | 366,146 | 114,882 |
| Ring | 228,847 | 54,880 |

The first successful outer draw used 120 triangles. The inner pass used eight. The counters at 1,000 outer draws were 994 shown and six original. Repeated pause frames contribute to this total. During the run the HUD selected Rapier 2, 1, 5 and 4 in that order and showed contract completion after all five. The game still supplies the original timing, target switch, physics and audio. Debris, the tilted ring, some flashes and distant effects still need review.

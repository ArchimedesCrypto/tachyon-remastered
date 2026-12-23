# Sol gate and jump experiments

In the offline Steam build 19321 use a new Instructor Training pilot with `--glide --study enamel --shape kite --survey`. Brake at the start, let the gate introduction play, then travel to Luna. Turn toward Ganymede and select its gate with the forward target key. Accelerate through the opening manually. During approach, pause, toggle the study off and on, and check the target, speed, opening and alignment. Keep pilot files and pictures in the private lab.

## Art and timing

The independent [light shader](../tools/glide/aurora.h) covers the annular field, moving beacon, glint, passing particles and two separately moving tunnel layers. Each supported draw supplies its own current phase through a [material table](../tools/glide/aperture.h). There is no new simulation clock. A skipped frame, replay or change of speed cannot accumulate error in an effect timer. Material updates may continue while the pilot is paused. The game retains camera control, travel, the collision boundary and the decision to start or finish a jump.

In the `lean-d` survey, the outer 32-phase layer made 170 consecutive single steps between 171 observed changes. The inner 16-phase layer advanced 186 single steps and 35 double steps between 222 observed changes. Treating these as one timer would give the wrong result. A subsequent trial replaced an overly solid center with a softer radial falloff. Unrecognized material, state, unsupported sampling ranges or shader failure leaves the current game draw intact.

## Two crossings at 640 × 480

In `gate-b` driver `3b862d4f37a3e905f1a5926ec911d3cc1ef67e7b7ba4b21570fc9a1a2025fbfc`, the first jump reached Luna. Before the second passage both switch positions showed Ganymede at range 0.99 and speed 863. The original gate accepted the manual flight. In Ganymede the objective changed to two jumps back toward Venus Training via Luna. No mission or player data was provided to the shader.

| Pass | Latest reported draw milestone | Reverted by that milestone |
| --- | ---: | ---: |
| Field | 11,000 | 0 |
| Beacon | 11,000 | 0 |
| Glint | 10,000 | 0 |
| Particles | 38,000 | 0 |
| Outer tunnel | 1,000 | 0 |
| Inner tunnel | 1,000 | 0 |

These are counts of matched requests, including repeated views and more than one request per frame. They measure neither all visible gate surfaces nor frame rate. Two study-on views bracketing the switch differed at 51,276 pixels within x 23–458, y 92–426, consistent with the ongoing animation. The gate housing still uses the installed geometry and paint here. The original hull can return in the cinematic. Verify replacement hardware, clearance, ship continuity, occlusion and other gate variants before closing E10.1.

## Centered 2160p

In `gate-hd` with the same driver, a fresh pilot watched the introduction and used A for the first travel to Luna. Both the gate camera and tunnel covered a 2880 × 2160 image on the 3840 × 2160 desktop. The field, beacon, glint, particles and both layers reported their first successful draw. The particles reached 4,000 requests with no reversions. The objective advanced to one remaining jump to Venus Training. The sky and station after arrival are only partially covered.

From renderer frames 1,560 through 1,680 the candidate count rose from 286 to 406 and the replacement count from 283 to 390. The remaining 13 groups reverted. Six were incomplete, five clipped and two failed at the model stage. The depth guard flagged seven overlaps. These counters can describe the same frame. In a sample at 6.23 seconds after requesting travel, the earlier exterior appeared close to the camera. Repeat this pass after changes to particle and near-plane handling.

## Lighting order across the hull

In `trail-hd` driver `622c4decc581b243e0db5640fbf7a0526bc4a17afe956f4d668b401745124716`, from frame 1,320 through 1,560, 113 of 132 candidate groups drew the new hull. The renderer kept 19 originals. This pass deferred only the new dust particles. The material survey then showed that the gate field and streaks can arrive before the last forward surface.

In `wake-hd` driver `e6b5dc14f8091c3c0f1a882120453c74a70b2ffa6ba4b76d6d015f412200133c` the renderer held up to 128 recognized additive light requests within one opaque group. These are OpenGL commands for the new procedural effects, without a texture dependency. It submitted them after choosing the hull, with each request's original depth test, viewport, scissor and projection. The gate lights and both tunnel phases kept their own ordering. No work was carried into the next frame.

The pilot reached Luna at centered 2160p. Across frames 1,440–1,800, 148 of 163 candidate groups drew the new hull. Of 15 restorations, seven clipped, six were incomplete, and two failed at the model stage. The last six incomplete groups arrived at frames 1,692–1,697 with 91–108 additional particle batches per group. At the 60th group with deferred light, the renderer had replayed 2,615 particle, two gate and 114 tunnel requests. Sampling frequency and number of frames vary with load. These are observations from two runs, not a controlled timing comparison.

### Wrong-destination control

During Instructor Training two fresh 640 × 480 pilots targeted **Kuiper** while the objective explicitly requested **Luna**. Both pilots waited for the gate cutaway to finish and stopped. The control and study ranges were 2.76 and 2.78. The close approaches measured 0.90 and 0.92. Both pilots struck the structure and returned to the hangar. In the study pressing Pause during the loss camera held that view until Pause was pressed again. This test establishes neither a successful Kuiper transit nor a locked gate. Use Security Breach to check Kuiper arrival.

## Gate casing at 640 × 480

The [surface table](../tools/glide/architecture.h) identifies 12 material roles using the complete material key and a bounded draw size. The [procedural finish](../tools/glide/foundry.h) supplies ceramic panels, warm fittings and recessed illumination using the existing UV coordinates, vertex lighting and triangle depth. The original gate still supplies geometry and movement. The first `crown-a` draft was too bright in direct light. The `crown-b` trial reduced the highlights.

At range 1.47 both `gate-hard` images retained the same target and distance. The second approach and `late-7` and `late-13` shots showed the new structure during movement. Driver `c59f9a585b28824db759282d936771769031d960d68ac528d64431d31a2df3ea` logged **5,000 successful draws per role with zero fallback** at that milestone. Pauses repeat draws. The run cannot establish every gate variant or a continuous transition at every level of detail.

## Opaque depth at 2160p

Run `flat-hd` used driver `d8e46540ed97b77b6dd53469649455b0055482cce94c5b87388b1fccf9abca4a`. The gate introduction showed all twelve casing roles on the UHD path. Use A from the first Instructor Training stop to reach Luna. The pilot arrived with one remaining jump. The second tunnel sample (`jump-uhd-5`) was almost completely white as the game applied its flash. The following four showed the new exterior under the fading flash.

Between renderer frames 1,560 and 1,800 the totals rose from 329 to 490 candidates and from 325 to 480 replacements. **155 of 161 groups drew Kite**. The six restorations occurred at frames 1,762–1,767 with clipped observations. There were zero incomplete or failed asset groups in that interval. The maximum light queue was 223 requests, with zero overflows.

In the report ending at frame 1,800 the renderer kept 5,153 small untextured depth-writing batches on the live target. Only a valid bounded batch with compatible write masks, depth comparison and framebuffer takes this path. The GPU can test each hull fragment against real depths even when the bounding rectangles overlap. Translucent surfaces and incompatible states still require the conservative check. The synthetic tests exercise the batch limits and malformed depths. This run leaves near-plane clipping and same-type identity open.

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

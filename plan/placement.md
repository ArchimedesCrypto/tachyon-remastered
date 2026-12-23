# Sol placement experiments

**Status** — E02 remains open. This is a private, opt-in renderer experiment for the installed edition. It works from screen-space observations. It has no identifier for the player, no game camera matrix and no direct evidence from Direct3D about instance identity. Keep the [feasibility gate](epics.md#e02) open even when a still looks convincing.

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

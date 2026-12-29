# Kite and Sable exterior calibration (issue #42)

The original regions still determine the pose, including roll, camera
eligibility and the anchor used to recognize additive light passes.
`drive::modelFrame` takes a copy for hull submission and engine placement.
Both detail levels use the same transform. The scanner keeps the game's
flyable projection.

## Measurement

The alignment fixture fits five retail material centers per ship in the
640 × 480 camera. It decodes indexed SHP1 triangles from each level and
applies the production draw frame once. The reference is the opaque retail
exterior in that same coordinate system. No independent image registration
is applied before comparing the silhouettes.

| Ship | LOD | Width ratio | Height ratio | Length ratio | Radius ratio | Center offset / retail diagonal | Front / side IoU |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kite | near | 1.000312 | 0.999990 | 0.999990 | 0.998506 | 0.000084 | 0.725 / 0.842 |
| Kite | far | 0.999683 | 1.000003 | 1.000003 | 0.998496 | 0.000082 | 0.723 / 0.842 |
| Sable | near | 0.998855 | 0.999448 | 0.999639 | 0.998080 | 0.000155 | 0.842 / 0.889 |
| Sable | far | 1.001137 | 1.000535 | 1.000351 | 0.998683 | 0.000162 | 0.848 / 0.889 |

The previous near lengths were 0.865095 and 0.801523 of retail. Scaling
about the old drive pivot alone left Kite roughly 0.52 units forward.
The calibration matches length, corrects width and height, then accounts
for the residual box-center displacement along the rigid ship axes.
Constants split the near and far residuals. A simple height compression
on Sable tipped the measured chord by over 0.61° relative to retail.
Scaling height about the authored chord, as in `fleet::study`, keeps the
largest roll, pitch or heading error below 0.213° across these four cases.

## Verification and limits

Run `python -m unittest tests.test_fleet_alignment tests.test_142_model_bounds_and_mfd tests.test_shading_and_orion_pitch tests.test_renderer.RendererTests.test_registration_rejects_ambiguous_and_incomplete_groups`
with the local retail archive and cached x86 build inputs on Windows.
The WGL fixture checks all five mouths against the submitted matrices at
both LODs, reads back plasma uniforms, and exercises Mako rear zoom at
6.1 units and rejection at 5.96. The circular plasma bore uses the smaller
transverse scale to stay inside each transformed lip.

An additional local x86 WGL replay on an RTX 3090 fed the alignment
fixture's retail centers and synthetic envelopes into `placement::flush`.
Each ship replaced once, retained its fitted origin and drew both halo
and jet. This starts after material identification. The separate Orion
continuity test also replays projected triangles through the plate resolver.

These are fixture measurements. They do not establish coverage of every
clipped camera, palette, animation or cockpit transition in live play.
Existing depth, backdrop and projected bounds checks can still retain the
original draw. No installed-game QA was performed.

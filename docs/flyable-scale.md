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

## Mako continuity after calibration (#42, #34)

The Alpha flight at 550 showed two different failures. The first settled
F2 view kept the original Mako until steering changed the visible scenery.
During the repeat F2 move the original appeared briefly between two Sable
views. Both ships lose the lower pods at maximum zoom. This change leaves
the projection, calibrated dimensions, cockpit and three nozzle anchors alone.

**First F2.** The session reported 379 incomplete groups in total. In the
three intervals ending at presentations 960, 1080 and 1200, the largest
group had just one batch and none of 333 candidates fitted. Earlier Alpha
material surveys show the forward brace first, then world geometry, then
the other twelve Mako materials. The first recognized world key flushed
the brace and closed fighter collection for the frame. The logged last
key can still be the brace because world dispatch precedes the update of
that field. Replaying this order in x86 WGL reproduces the loss. The
session totals alone cannot attribute every incomplete group to this order.

The renderer can now set aside that single intact flight brace and its
original pixels while opaque scenery uses the usual targets. A third
color/depth target is allocated on demand if two world groups overlap
the brace. A resumed group needs a fresh fit. Incompatible passes, explicit
flushes and frame boundaries resolve the original instead of carrying
the brace into another view.

**Repeat F2.** The interval ending at 2520 had 18 inconsistent groups.
The 10 of 10 sweep count covers the coarser levels only. The last reported
key was the halo. The log lacks individual landmark bounds. To estimate
the two intervening high rear views, we matched projections of the local
opaque retail mesh to the sampled silhouettes, excluding the plume, then
replayed the projected material bounds. At estimated depths 53.6 and
40.5 the vertical and horizontal departures from the fixed camera model
were respectively about 0.37 and 0.25 units, outside limits of 0.29 and
0.16. Both estimates also fall outside the close dive. Both failed the
old solver and passed the new one. These estimates cannot identify the
exact failed predicate on each presentation.

The additional turn check requires the recent Mako cockpit, full sky,
an intact rear material set, consistent landmarks and a projected extent
and depth range compatible with the measured heading. Run
`python -m unittest tests.test_mako_continuity` with the cached Windows
build inputs. The test uses synthetic bounds and checks stock and scenery
pixels as well as the submitted pose. Live confirmation still needs both
F2 moves at speed, zoom before steering, F1 return and a check of all
three outlets under power.

### Mako57 follow-up and fit replay

The Alpha retest at 550 retained Sable in the settled rear view. Of 1,793
candidate presentations, 47 missed the fit and 13 of those were held.
The interval ending at 1080 had 20 inconsistent fits during zoom and
steering (40 of 43 sweeps drawn). Repeat F2 after Delete had 14 through
1560 despite 20 of 20 sweeps drawn. Both intervals ended their miss reports
on the halo key. The remaining inconsistent fit ended on dust through 1320.
The other 12 misses were incomplete, 11 through 840 and one through 2640.
The dark ramp sample alone cannot be assigned to a particular group.
The isolated patch and long, merged plume need a separate light-pass check.

These totals lack the candidate inputs. Older rounded surveys have some
rear groups with mask `0x1dff` ending on dust. Those lack material bit 9
and cannot establish the cause of the two longer episodes. Keep the
existing camera gates, scale and history deadlines until a failing group
can be replayed.

**Capture.** With a lab driver built from this revision, add `--mako-trace`
to a fresh isolated desktop. It stages `LabMako.trace` in the working
directory before launch. The switch is independent of `--survey`.

```powershell
python -m tools.lab --session makoreplay start --gpu --glide --uhd --widescreen --study enamel --shape kite --mako-trace
```

Restore the desired pilot before launch. Include the ramp, settled F2,
Insert and Page Up before steering, Delete, F1 and repeat F2 at 550.
After normal game exit, save the log before stopping the desktop. Keep
it private. From an x86 Visual Studio developer PowerShell at the repo
root, use a fresh temporary directory and the lab's working directory.

```powershell
$work = New-Item -ItemType Directory -Path (Join-Path $env:TEMP "mako-$(New-Guid)")
$labDir = docker inspect --format '{{.Config.WorkingDir}}' ttf-lab-makoreplay
docker cp "ttf-lab-makoreplay:$labDir/OpenGLid.log" "$work/flight.log"
cl /nologo /EHsc /std:c++17 /O2 /Itools/glide tools/lab/mako_replay.cpp "/Fo$work/replay.obj" "/Fe$work/replay.exe"
Get-Content "$work/flight.log" | & "$work/replay.exe" > "$work/replay.txt"
$LASTEXITCODE
Select-String -Path "$work/replay.txt" -Pattern 'outcome=(stock|held|draw-failed)|Mako extras'
```

**Interpretation.** Use the same solver revision for the first replay.
Exit 0 means every recorded fit decision matched, 1 reports a difference
and 2 indicates missing or malformed records. A matched rejection is a
successful replay. Frame indices start at zero, before the presentation
counter increments. Each `Mako1` line covers one candidate, including
successes and holds, up to 4,096 per process. Separate `Mako extras`
lines (also capped at 4,096) summarize gated detail bits and late material
bits after collection closed. These bits never enter the fit.

The replay prints `primary/rear/orbit/reason/fallback/support`. A dash
marks an unused field. The first three fields identify the successful
path or first failing check on each attempted path. The last three give
the combined decision, counter category and support bits before drawing.
`next` is the interrupting texture tag or zero outside a textured batch.
`outcome` records what the renderer did after fitting. A held draw can
coexist with a failed fit.

The shared record layout in `tools/glide/sable_trace.h` includes both
palettes, mask and batch count, sky edges, bars, panel bits, rear and
departure budgets, tunnel state, bias bits, split and rejection state,
foreground and background Q, peak depth under the envelope, flyby
aggregates and all nine regions with counts, flags and bounds. Finite
doubles use 17 significant digits. No vertices, textures or images are
logged. Replay starts at the assembled candidate and verifies the pose
and clearance decisions. It does not reconstruct batching, previous
poses, asset submission, depth-buffer pixels or exhaust rendering.

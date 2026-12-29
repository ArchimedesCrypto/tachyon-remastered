# Station continuity check for #34

## Evidence and limits

The 057f11f Earth trace stops the first station group at 289 faces. A shared
platform gives both Ganymede and Atlantic rigid support on different frames.
Neither has enough surrounding geometry. In ddd44b7 the bridge reaches 1,786
faces at frame 22565. Ganymede now has nine rigid inliers and two live probes
but only 10/14 covered (850e1e/c51ede). At 28078 through 28082 it passes with 11/13
(850e5e/851ede), just one hit above rejection. The seven earlier trace frames
and the eight ddd44b7 dumps do not capture the 48 crossings during earthhold.
No exact attribution to a particular gate is possible from cumulative totals.

A reproducible source of instability is the global every-eighth-face sample.
At 22565 the single staged triangle at ST 130 starts at face offset 1125.
Its logged centre is about 219 units from probe 7, within the 229-unit
radius, yet the old stride skips it. That one hit alone would still fail.
In a controlled comparison, remove staged centroids near two probes absent
from each logged hit mask (6 and 12 at 22565, 7 and 12 at 28078) from a
mixed-detail retail projection.
At the rounded 22565 pose the old eight offsets give 10, 11, 11, 11, 12,
12, 12, 11 hits of 14. Full sampling gives 12. At 28078 the offsets give
11, 10, 11, 11, 11, 11, 11, 11 of 13 versus 11 with full sampling.
This reproduces a change of decision with unchanged geometry. It does not
establish which probes were physically absent in the missing flight frames.

Ganymede and Mira Vista now test all staged centroids up to 32,768, enough
for twice the largest station face count. Atlantic retains its old stride.
The probe radius, six-hit and 80% requirements, three-live-probe veto,
clearance checks and same-frame prior decisions are unchanged. Extra
centroids can also reveal an ambiguous second normal and force fallback.
The extra memory and CPU cost have not been measured in flight.

At Luna the 919-face group at 17417 has zero primary and alternate marks.
The near ICOMARAY families disappear at medium detail. A third set combines
four array and two eight-copy INODE3 families, checked against other levels
in the yard. Only unique material ownership and no existing rigid pose
allow this solve. Require an inlier triangle spanning 8% of the assembly
with altitude at least 2%, then apply the existing two-normal decision.
Clipped views with insufficient separation, visible modules or near-plane
clearance still restore stock. No previous pose enters either recovery.

## Verification

Run `python -m unittest tests.test_station_coverage` on Windows with the retail
archive and MSVC. The CPU fixture tests all eight sampling phases, missing
modules, live geometry, shared Atlantic materials, medium-only reflected
recovery, ambiguous ownership and late trace transitions. Run the existing
WGL continuity suite in `tests.test_flicker_and_orion_variant` after integration
to cover split groups, draw failures, clearance and winding.

Use an isolated Glide desktop without a viewer while flashing is possible.
Include `--station-studies` with `start --gpu --glide --uhd --widescreen
--study enamel --shape kite` to load all three competing station kits.
The standard lab stages flyable ships and sky maps without station hulls.
Run `python -m tools.lab --session NAME launch --station-trace` after
staging the pilot. The flag also works with `relaunch` and sets
`TACHYON_STATION_TRACE=1` only for that launch.
Repeat Luna entry, slow turn, recentre and hold, then Earth hub
crossing, fine approach and a zero-thrust hold of at least ten seconds.
Use static frames and CSV brightness crossings only due to rapid flashing.
Check for a single stable replacement, correct pad alignment, no double
geometry, no Atlantic draws and no sustained stock interval in centred views.

`ST decision` reports the largest group per kit with total groups and actual
draws for that kit across the frame. Action and accepted count describe
the group, which can be shared. Compare draws, not just action, to determine
the winner. Output includes the frame before a change, the change and next
two active frames, a disappearance row and 120-frame samples, capped at
2,048 rows per kit independently of full batch dumps. Marks are primary,
alternate and medium counts. Medium indicates a third-set attempt, with
support in the second rigid field. Mask is staged/expected. Stride8 is
the old staged mask at this pose. Live gives count and bit mask. Clear
reports retail clearance. Other fields describe the opposing normal.
A draw-failed action follows a successful group decision but failed packet
submission. Correlate frame numbers with aggregate draw counts. No trace
field changes the fit.

# Steam renderer playtest

Build locally with `python -m tools.glide build --steam`. Add `--fetch` on a first build if the pinned OpenGLide sources are absent. Use the printed **Steam package** directory as a unit. The build validates one file at a time and writes a checksum manifest under `.local/glide`. It never installs into Steam.

With the game closed, set `$package` to the printed directory in PowerShell. The following commands target Steam build 19321.

```powershell
$game = python -c "from tachyon.inventory import locate; print(locate())"
python -m tools.release.installer install --game-dir $game --source $package
python -m tools.release.installer verify --game-dir $game
```

Use the game's Glide renderer. The package requests the 2880 × 2160 mode and includes the widescreen flag for compatible 3840 × 2160 displays. The installer refuses unmanaged files in its reserved names. Keep any existing custom OpenGLide settings safe. To revert after quitting, run `python -m tools.release.installer uninstall --game-dir $game`. The installer verifies managed files before restoring the previous DLL. It leaves pilot files alone.

## What the driver can identify

The [crosswalk](../tools/glide/world_packs.py) assigns 127 retail sources to 131 world studies. Ganymede Station uses `GANYMEDE.OCF` in EARTH01 and EARTH04. Mira Vista Shipyard uses `MIRVISTA.OCF` in EARTH02. The 11 flyable exteriors have their own existing registration paths. The game submits triangles, texture keys and depth values to Glide. These draws convey no mission object name.

| Default exterior | Optional study | Reason |
| --- | --- | --- |
| GalSpan carrier | `zeus_carrier` | Both definitions use GALCARRI.OCF |
| Pirate Manta | `manta_fighter` | Both studies use MANTA.PAK |
| Light freighter | `tern` | Tern is an optional freighter design without a dedicated retail identifier |
| Poseidon | `claw_fighter` | CLAW.PAK is already the flyable Poseidon |
| `debris_hull_1` | `debris_hull_2`, `debris_hull_3` | DEBRIS1–3 share their opaque mesh and texture. The combat renderer owns the spark and electrical overlays. |

Set `TACHYON_WORLD_VARIANT` to one optional study in the game process environment before launch. This affects every matching exterior. Unset it for the default. The generic goods and medical cargo definitions both reference CRATE5.PAK, so both receive the medical study. CRATE6.PAK gets the generic crate. The asteroid and junk entries select representative packages, not every size or fragment. The Bora frigate and Valiant share a kit. The gun platform, Redship casino, colony and singularity array also reuse materials. Shared keys narrow a set of possible owners. The driver uses face count and measured span to resolve remaining candidates and retains stock when the result is ambiguous.

The [35 Wave 29 studies](model-coverage.md#wave-29-field-specialty-and-derelict-packages-24) include 11 fragments, 17 asteroids and seven junk packages. The v2002 SDEBRIS pair shares the 128 × 128 DB3 index plane. Its encoded length includes a trailing PCX palette marker. Four agreeing landmarks can identify narrow fragments down to one logical pixel on the shorter axis. The DBSHARD cards require all one or two edge triples and the correct centroid separation for a pair. MOVEROID uses only the single opaque MOVROIDH triangle. Its two crossed effect triangles stay outside the matcher.

The package has 222 components plus its checksum manifest. Four world studies can reside on the GPU at once. For the 32-bit process the budget includes the largest simultaneous encoded and decoded model, the streamed image scratch buffer and the scaled presentation attachments. The Wave 29 build leaves 1,275,854,240 bytes at 2880 × 2160 and 1,182,127,556 bytes at 3840 × 2160.

Regenerate the compact measurements using `python -m tools.glide.world_packs` with the local retail installation available. The generator reads the archive without writing retail images or meshes. It emits index hashes, ownership masks, packet units, bounds and sparse rounded distance and centroid fingerprints. The automatic effect table excludes the existing 2D and flyable keys. Set `TACHYON_VFX=0` before launch to disable automatic gate and combat effects and the nine additional flight plumes.

The procedural sky is enabled by default. Set `TACHYON_SKY=0` before launch to retain stock nebula and fog textures. The shader only runs on recognized back-buffer cards with fixed-function fog off. Planet cards and nebulae narrower than 256 logical pixels keep the original draw.

## Widgets, shipyard and combat

The Steam build requires all six streamed indexes. It includes 171 ICN1 plates with the refreshed equipment and HUD art, 290 MED1 plates, 64 ENC1 plates, 125 PRT1 portraits, 16 SYV1 previews and 99 WGT1 widget slots. The 26 static comm keys reuse PRT1 slots. Their separate study PNGs are included in the source and runtime inventories.

`LabWidgets.pack` serves 31 sheet tiles and 68 distinct animation frames from [26 widget sheets](../assets/studies/ui_widgets/r01). The game controls frame timing and the source rectangle. The driver checks the index and each upload by CRC32. Missing or damaged entries leave the stock draw intact. Two cached textures use at most 8 MiB on the GPU, with up to 4 MiB more during replacement.

`LabShipyard.pack` owns the Orion and Mako preview keys in place of the two legacy LabArt entries. The ICN1 wireframe stream also owns the Mako plan key. The 4096-pixel-high shipyard sources are filtered to four samples per logical pixel. The tallest upload is 1024 × 2048. The driver validates the index and each requested payload by CRC32, keeps four textures in LRU order and leaves invalid or absent views to the game. The installer tracks the pack for rollback. The x86 budget includes an 8 MiB upload buffer. GPU texture storage is separate.

The combat shader uses 608 indexed signatures and the original frame phase and layer. Billboards require complete additive cards. The beacon and tractor paths also accept clipped geometry with valid texture coordinates. Failed shader preparation and unrecognized materials retain the original draw. The 35 volumetric sockets span all 11 flyables. Orion and Mako retain their measured power. The other nine use a fixed 55% cruise setting following a successful flight hull fit because their throttle passes have not been measured. Personnel views and world variants are excluded.

## Station placement during a pan or launch

The long brown yard seen during the Luna pan matches the retail Mira Vista
assembly. Its central paired decks, long arms and inverted outer towers also
appear in the blue Mira Vista study, rotated and offset in the failed draw.
Sol has a four-arm hub. The log records the first use and totals for each
study, so the identification in individual frames comes from the silhouette.
The later Atlantic Casino and Ganymede entries alone cannot identify the
object in the pan.

All eight formerly isolated Mira Vista fingerprints belonged to a single
`ILANDBAY` module. Several stations use that bay. A correct pose for the
module could authorize a whole yard, even in a shared-material group.
In the oblique world replay, 7,181 visible triangles yielded only two
matches before the change and 16 with the distributed measurements.
When too few landmarks survived, fitting the visible box lost the roll,
and the ten-frame history could keep drawing an earlier pose as the camera
moved. A successful draw replaces only its staged batches, leaving other
retail parts visible through the misplaced yard.

The yard now uses 32 rounded measurements across the communication towers,
arrays and hubs. Copies of a module share edge lengths. Distances to other
modules disambiguate the copies before the rigid pose check. Without current
agreement the renderer restores the retail layer. Neither the visible box
nor the previous pose can authorize the yard. The scanner retains its own
framing.

The Sol launch has a separate failure path. The logged extreme projected
height corresponds to the renderer's near-plane shortcut for the Sol span.
A hub fit could substitute the exterior over the staged corridor and then
persist for ten more draws. Placement now restores the staged pass in the
close bay depth range or when the Sol bounding sphere reaches the camera
plane. This conservative boundary can also retain retail art on close
exterior flybys. The architecture pass owns the runway finish.

The [x86 continuity replay](../tests/test_flicker_and_orion_variant.py)
checks the moving yard, reversed material order, an isolated bay after a
full observation, and a near Sol hub with a staged color witness. These
checks use projected local geometry in memory.

### Split station draws during flight

The follow-up flight on a5129b8 retained the Sol runway but still showed
two structures during part of the Luna pan and near Earth. The logs give
aggregate draw counts and the first projected height for each model. They
cannot identify the batches in any one picture. The 6,483 px yard reading
is a projection of packet bounds used for detail selection. An oblique
view with the nearest corner well in front of the rest can reach that size
even with correct registration.

The replay reproduces two ways to mix the layers. Restoring an incomplete
group commits its stock pixels to the live buffer. A later complete group
could still submit the entire upgraded model. Conversely, repeated complete
groups could submit twice. A rigid fit alone also succeeds with the landmark
faces and very little surrounding structure. Atlantic and Ganymede share a
platform with many matching landmarks. A partial envelope or a previous pose
could keep an exterior visible through a camera turn.

Mira Vista, Atlantic and Ganymede now need a current rigid pose with
camera clearance and at least two materials. The driver tests 24 separated
module centres rounded to one percent of the assembly diagonal. At least
six and 80% of the on-screen centres must have nearby staged geometry in
camera space. This check uses the same logical lens for 4:3 and widescreen,
before presentation expands the viewport. Unknown indexed opaque draws
remain live. Samples near three or more centres veto the exterior. The
driver keeps at most 4,096 staged samples per group and 1,024 unknown
samples per frame. Shared texture ownership alone cannot establish a pose.

Up to 32 station decisions survive scratch flushes until presentation.
Overlapping stock with a compatible owner and depth prevents a later
upgrade. A repeat contained by one submitted instance is discarded.
The scanner and Sol launch use their existing paths. The log reports
station totals alongside the periodic world counters.

In the x86 control run on a5129b8, a fragment followed by a flush and a
full yard produced one restore and one model draw. Two full groups and a
tail fragment produced two draws and a visible stock marker on all three
stations. The updated replay requires stock alone for the first sequence
and one visible upgrade with no stock marker for the second. It also
changes camera roll and position, reverses submission order and tests
unknown uploads, displaced geometry and sparse and complete close views.

Strong clipping or unrecognized materials can still leave the station in
stock art. Unknown draws arriving after an upgrade cannot be retracted.
Verify the Luna pan and Earth approach in a fresh flight before judging
the live result.

### Compatibility after the 471745c Steam run (#34)

The Luna crossing lost the displaced blue flash (0 of 117 sampled frames,
previously 13 of 116), but the flight ended with **zero** upgraded station
submissions, 6,177 rejected groups and 5,393 subsequent stock decisions.
These count groups, not frames. From frame 8640 to 8760 there were 120
more rejections and no additional prior-stock decisions. From 9000 to 9120
both counts rose by 120. Splits alone cannot explain every failure.

* The Luna descriptor points to Mira Vista. Its 2,277-face group at
  frames 8836–8838 reached only six or seven of 15 projected centres.
  A match on the towers alone cannot explain the other visible modules.
* At Earth the same 289-face count alternated between Atlantic and
  Ganymede with two or three hits. Both have related landing platforms,
  bays and nodes. A vote on those parts is ambiguous. Atlantic is absent
  from the sector inventory. Independent Shipyard uses a different assembly
  from the registered orbital yard. No sector information enters placement.
* The old log lacks the other groups' poses, owner masks and flush causes.
  It cannot distinguish a split from a different instance, different LOD,
  unrecognized upload or inaccurate registration in those particular frames.
  The probe denominator already excludes offscreen centres. Occlusion can
  hide an in-frustum part, but a missing sample does not prove occlusion.
  The existing six-hit, 80% test and live-geometry veto still apply.

The reproducible ordering failure occurs when another recognized opaque
object needs the scratch target between station modules. Committing the
first fragment prevents a later group from replacing the complete station.
The driver can now park the unfinished group and its pixels together on
the idle distant layer. The interrupting draw has its own depth-tested
submission or restore. Only compatible materials continue the group.
Explicit flushes drain both layers before a clip, camera or buffer change.
A previously restored fragment still vetoes replacement. Independently
verified instances with different camera-space centres can overlap.

A second set of 32 measurements per kit covers other modules, including
habitation sections and arrays on Mira Vista and paired bays on the other
two. It can supply a missing rigid pose, never override a contradictory
one. Each remaining candidate must pass coverage at its own pose. Two
passing kits are ambiguous. No cross-frame pose authorizes these draws.

The x86 WGL replay also submits parts in OCF order and reversed order.
It projects the three kits at depth 3,222.4 and culls faces crossing the
640 × 480 frustum. Each kit gets eight moving frames with interruptions
at 2,277 faces for Mira Vista or 289 for the other two, alternating with
splits at half the original face count. These are synthetic cuts based
on logged sizes. The live order and camera rotation are unknown. For
example, the clipped Mira Vista replay still has 5,503–5,761 faces across
both groups. It cannot establish that the missing geometry reached Glide
in the original pan. Red stock and green/blue intervening pixels test
which layers survive. Separate controls remove the primary landmarks,
force a flush, repeat the assembly, translate a second instance and
submit 975 Atlantic-compatible faces from Independent Shipyard in both
orders. The last case must retain stock.

For the next flight, correlate `Station:` and `Station group:` by frame
and group. Compare first material, competing fits, observed/expected probe
masks, live hits, interruption count (`bridged`) and the final decision.
The detail budget is six examples per kit for each of missing pose, failed
coverage and accepted coverage, plus eight examples per decision type.
A submit attempt still needs a successful model draw. Check the cumulative
`drawn` count alongside the pan and stationary footage.

### Inspect an interrupted station

Set `TACHYON_STATION_TRACE=1` in the game process environment before launch
to log a bounded sample in `OpenGLid.log`. Leave it unset for normal play
and performance measurements. The driver selects at most five frames per
kit, taking the first example of each outcome from groups of at least 100
faces. The outcomes are missing pose below and above the 1,000-face split,
failed coverage with primary or alternate landmarks, and accepted coverage.

Each `Station trace fit` belongs to the following `Station trace frame`.
The `after` count includes the triggering batch if a new batch caused
the flush. Inspect that row and its neighbors. Up to 1,536 `ST` rows
per frame give the one-based batch index, material tag, palette, format,
dimensions, hexadecimal flags, active and suspended face counts **before**
submission, incoming triangle count, logical bounds, depth range and
mean camera position of the submitted triangle corners with usable depth.
The preceding `ST mark` rows pair local landmark candidates with observed
camera centers. Repeated landmarks still need correspondence resolution.
Flag bits from low to high are eligible, world pass, miniature, texture,
blend, depth write and W-buffer. Untextured draws can carry stale keys.
Zero depth range indicates no usable depth samples. Check `skipped` before
assuming the end of a frame is present. No vertex arrays or image data
are logged.

### Handedness, palette reuse and the parked freighter

The a09b8b6 flight submitted no stations in 6,716 rejected groups. Seven
complete diagnostic frames on 057f11f separated three causes.

* At Luna the roughly 840-face view was a clipped outer section, including
  racks, decks, a tower and umbilicals at several detail levels. The two
  early groups in the new sample provided zero and one landmark. The
  state change came from an unknown opaque relay material after the yard.
  There was no second yard fragment to join. These views still need four
  consistent landmarks. Their stock fallback spans 343 and 416 logical
  pixels, large enough to see at UHD.
* The roughly 2,250-face view was a larger portion of the same assembly.
  Its pass ended on nearby blended geometry. A three-point basis fixes a
  plane but always choosing the positive normal can turn the rest of the
  structure away from the observed modules. The reflected solutions in
  the two larger diagnostic views agreed with five primary or five
  alternate landmarks. The old fits agreed with four and put the yard
  at a different orientation.
* At Earth the first 289 identified faces were 67 platform faces and 222
  low-detail joint faces. The platform alone can fit either Atlantic or
  Ganymede. Its separately drawn eight-face deck even projects within
  one logical pixel of the first fit in the earlier flight. An unknown
  opaque texture inside the light freighter committed both scratch layers.
  Generator caps, landing bays and the hub came afterwards. The freighter
  detail now stays on the live buffer with the normal depth and live-sample
  checks. A compatible station can resume after the freighter. The late
  deck and beacon passes do not authorize the main draw. The 48-face animated 8 × 8
  platform light upload still draws live and counts toward the veto.

The archive reproduces the observed generator-cap uploads with the
Independent Shipyard palette and shared Ganymede modules with the Mira
Vista palette. INODE3 and ARENAANT also need the embedded palette of each
image when translating indices. This recovers all 28 missing batches
(162 faces) in each larger Luna sample. The table retains the original
bindings. Only matching module packages get alternate owners. A palette
or sector never selects a station. Independent Shipyard has no study.

Both orientations must pass the same rigid fit and coverage checks.
When landmark counts tie, exactly one orientation must pass coverage. Reflected submissions reverse the GL
front face for the duration of the model draw. A long yard's bounding
sphere can reach the camera while the actual structure is in front.
Inside that sphere a reflected fit needs clearance for the oriented
retail box, rounded outwards, and all eight transformed packet corners.
The live-geometry veto, six-hit minimum and 80% coverage requirement remain.

A private x86 WGL check replayed the opaque batch order, material keys
and counts with the recorded landmarks. It used each batch's camera mean
as a proxy for the unavailable triangle samples. Both larger Luna views
hit 13 of 13 projected probes and submitted once. All three Earth samples
resumed after the freighter. The one with six Ganymede marks staged 1,766
faces, hit 10 of 11 probes and submitted once. A separate Atlantic fit
failed coverage. The other two Earth samples logged only Atlantic marks
or three Ganymede marks. They lack any landmarks from the resumed group.
This check cannot establish sustained installed draws.

The x86 WGL regression projects mixed-detail modules, culls in the reflected
view and rounds screen coordinates to sixteenths of a pixel. Eight moving
frames per kit check the recovered axes and origin, one submission per
frame and restoration of GL winding. Controls cover ambiguous deck fits,
unrecognized live geometry, near-plane crossings and an opaque unrecognized
draw inside the interrupting object. Installed pans and stationary holds
remain necessary to inspect model alignment, late lights and continuity.

## Verification limits

The WGL test projects local high-detail retail faces at an oblique angle, groups them by material, and sends them through the x86 placement bridge in memory. It verifies selection, GPU submission, depth readback, stock restoration, cache eviction and reloading. The effect checks dispatch all 608 combat keys, read back all ten combat branches and the four legacy branches, and sample each nozzle with controlled poses. They do not replay a saved game.

The driver looks for contiguous opaque draws in the logical 640 × 480 scene. Clipping, different LODs, palette remaps, interleaved transparent draws or an unexpected camera may prevent recognition. Four consistent landmarks recover a rigid pose. Symmetric structures such as the gates and some partially observed models use a uniform fit to the observed envelope, which cannot recover arbitrary roll. Check those orientations and docking clearances during play. No gameplay, collisions or mission scripts are changed.

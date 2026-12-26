# Working on a model

[Sable 18](../assets/studies/sable/r01/review.png) · [Kite 07](../assets/studies/kite/r01/review.png) · [Haven 05](../assets/studies/haven/r01/review.png) · [Ibis 22](../assets/studies/ibis/r01/review.png) · [Tern 31](../assets/studies/tern/r01/review.png) · [Navigation study](../assets/studies/relay/r01/review.png) · [Review record](../plan/studies.md) · [E04](../plan/epics.md#e04)

The studies are new objects for testing the art workflow. The lab uses them as optional visual studies. Each needs separate approval for production. Their names identify the designs only. All of the commands below run outside the game.

| Study | Editable version | Runtime exports | Design constraints |
| --- | --- | --- | --- |
| Kite 07 | [Blender](../assets/studies/kite/r01/source.blend) | [Near](../assets/studies/kite/r01/near.glb) · [Far](../assets/studies/kite/r01/far.glb) | [kite.json](../art/kite.json) |
| Sable 18 | [Blender](../assets/studies/sable/r01/source.blend) | [Near](../assets/studies/sable/r01/near.glb) · [Far](../assets/studies/sable/r01/far.glb) | [sable.json](../art/sable.json) |
| Cutlass 26 | [Blender](../assets/studies/cutlass/r01/source.blend) | [Near](../assets/studies/cutlass/r01/near.glb) · [Far](../assets/studies/cutlass/r01/far.glb) | [cutlass.json](../art/cutlass.json) |
| Mace 44 | [Blender](../assets/studies/mace/r01/source.blend) | [Near](../assets/studies/mace/r01/near.glb) · [Far](../assets/studies/mace/r01/far.glb) | [mace.json](../art/mace.json) |
| Haven 05 | [Blender](../assets/studies/haven/r01/source.blend) | [Near](../assets/studies/haven/r01/near.glb) · [Far](../assets/studies/haven/r01/far.glb) | [haven.json](../art/haven.json) |
| Ibis 22 | [Blender](../assets/studies/ibis/r01/source.blend) | [Near](../assets/studies/ibis/r01/near.glb) · [Far](../assets/studies/ibis/r01/far.glb) | [ibis.json](../art/ibis.json) |
| Tern 31 | [Blender](../assets/studies/tern/r01/source.blend) | [Near](../assets/studies/tern/r01/near.glb) · [Far](../assets/studies/tern/r01/far.glb) | [tern.json](../art/tern.json) |
| Wayfinding relay 12 | [Blender](../assets/studies/relay/r01/source.blend) | [Near](../assets/studies/relay/r01/near.glb) · [Far](../assets/studies/relay/r01/far.glb) | [relay.json](../art/relay.json) |

## E11 scenery studies

The [navigation buoy](../assets/studies/nav_buoy/r01/review.png) and [cargo crate](../assets/studies/cargo_crate/r01/review.png) use the same metre scale as the ships. The buoy's editable source alternates amber and green over 24 frames. Static GLBs retain the frame-one emission levels. The [green ore](../assets/studies/asteroid_green/r01/review.png) and [brown iron](../assets/studies/asteroid_brown/r01/review.png) asteroids use a single non-emissive stone finish with octahedral UVs. Their mineral glints depend on the light direction.

Use `python -m tools.studio build nav_buoy` or substitute `cargo_crate`, `asteroid_green` or `asteroid_brown`. For the 3840 × 2160 reviews use `--view relay` for the buoy and `--view broadside` for the other three, with `--width 3840 --samples 48 --device OPTIX`.

## Render a briefing in Blender

Run `python -m tools.studio briefings hospital rescue --device OPTIX` to build both Hospital Emergency images. Use `all` by itself to rebuild every illustration in the [inventory](../tools/glide/briefings.py). Omit the device option for CPU rendering. The default is 64 Cycles samples. For a quick look pass `--samples 8`.

Each run creates a fresh folder under `.local/studio/briefings` with an editable, packed scene, PNG and log per image. The command checks each PNG with the game's add-on packet encoder. It leaves the committed art and active selections untouched. Rebuilds use the bundled study models, independent of any flight selections. Inspect the new pictures at the list size and the wide briefing size before copying selected PNGs into [the artwork folder](../assets/studies/briefings/r01).

## Edit one study

1. Open `source.blend` in Blender 3.3.1, the version used for these files. Save an editable copy in `.local/`. The `near` and `far` collections contain the two models. Only the first is initially visible. Enable the second in the Outliner when simplifying the geometry. Keep both in the same location.
2. Edit the assemblies, bevels and finishes. Keep their names and single material per assembly. All textures must be packed. Preserve the `Anchors` collection. An intentional mount change needs a corresponding design update and new review.
3. Run `python -m tools.studio build kite --source .local/my-kite.blend`. The command creates an isolated review revision and prints an identifier. Without `--source`, the recipe regenerates the design. A new revision includes an editable snapshot, two GLBs, export log and a record of hashes, dimensions, material assignments and budgets.
4. Inspect it before selecting it. Replace `REVISION` in the commands below with the identifier from the build. The commands also work with `sable` and `relay`. CPU is the default render device. The example uses the tested RTX hardware.

```powershell
python -m tools.studio check kite
python -m tools.studio build kite
python -m tools.studio render kite --token REVISION --view front --width 3840 --device OPTIX --samples 48
python -m tools.studio render kite --token REVISION --view rear --level far --width 1280 --device OPTIX
python -m tools.studio render kite --token bundled --view rear --level far --width 1280 --device OPTIX
python -m tools.studio select kite REVISION
python -m tools.studio current kite
python -m tools.studio select kite bundled
```

A render starts a fresh Blender process, imports a checked GLB and frames that geometry. It writes a PNG and render log to a new local directory. Use `front`, `rear`, `side`, `belly`, `top`, `chase` or `relay`. The orthographic review camera fits the visible extents for each export. Do not use it to measure an in-game field of view.

Selection applies only to the studio. It validates both exports before atomically replacing the review pointer. A broken selection falls back to its predecessor and then to the bundled version. A corrupted bundled version produces an error. Local revision history and candidate files stay in `.local/studio/`. Validation never confers art approval. Follow the [review process](../plan/reviews.md) before promoting a production asset.

## Static profile 1

The [profile checker](../tools/studio/contract.py) implements the project's subset of [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html). Use a new profile for animated or skinned assets. The checker is independent of the Blender exporter.

- **Space.** Metres. Blender uses Z up and negative Y forward in these sources. GLB uses Y up and positive Z forward. A Blender point `(x, y, z)` becomes `(x, z, -y)`. The untransformed root carries the study ID, contract number and revision. Bake mesh transforms. A direct child named `anchor.NAME` is a translation-only locator within 0.1 mm of the position in the design file. No marker is derived from a game attachment.
- **Distances.** Each study has a near and far GLB with decreasing triangle counts and local budgets. The proposed near thresholds are 180 projected pixels high for Kite, 158 for Sable and 140 for the relay. These are starting values for testing. Each axis must straddle the origin and fit its envelope. Each extremum may move by at most 5% of the detailed model's size on that axis.
- **Geometry.** Indexed triangles. One batch per finish. Use 32-bit floating-point positions, unit normals and UV0. Indices may be unsigned 16-bit or 32-bit integers. Every mesh appears once. No world cameras, animations, skeletons, loose files or compressed primitives. UVs repeat on surface finish maps.
- **Surfaces.** Use metal and roughness PBR. Glass uses blended alpha. Drive and Signal need nonzero emissive maps. `KHR_materials_emissive_strength` is optional. Use embedded 8-bit RGB or RGBA PNGs. Material names and image digests must agree at both distances.
- **Budgets.** Every GLB is at most 64 MiB. Each study allows at most 1024 pixels per map dimension. Sable’s worn enamel has 1024 px base color and roughness/metallic maps. The other paint and brushed-metal maps use 512 px repeated 0.37 times per metre, about 189 source texels per metre. The 32 px light patterns repeat on small luminous elements. Validate the actual apparent density in the target camera before committing to production sizes.

## Independent checks

`python -m unittest discover` validates the committed examples and intentionally damaged variants without Blender. The separate [Khronos validator](https://github.com/KhronosGroup/glTF-Validator) was also run locally on all six GLBs with `gltf-validator@2.0.0-dev.3.10`. All six had zero errors and zero warnings. Informational reports flagged retained UVs on solid materials and empty attachment nodes. Both are part of this profile.

The Blender 3.3 exporter warns when combining the roughness and metallic inputs. The two channels use the same packed source and their GLBs contain one shared sampler. Reimport and inspection confirmed the maps were present. The appearance still needs human review. Keep other Blender versions separate until their exports pass this same check.

## Equipment-screen study

`python -m tools.studio render kite --token bundled --view loadout --device OPTIX --samples 128` produces a transparent 780 × 1195 orthographic PNG from the verified near GLB. Use `--device CPU` on a machine without OptiX. The loadout camera places the bow at the top of the frame. It fits the entire model inside the measured 156 × 239 image area at five samples per logical pixel along each axis. The renderer leaves transparent margins where the ship is narrower or shorter. No post-processing or retail art is required. The [Kite 07 plate](../assets/studies/kite/r01/loadout.png) is a test image. Its geometry and attachment positions remain independent of the game's ship.

## Flight transport

The [pack writer](../tools/glide/model.py) takes a studio selection already audited against the static profile. It rechecks each GLB's size and digest before staging it. Near and far share image slots identified by their assigned names. The current prototype accepts repeating UV0 color, metallic/roughness and emission maps, vertex normals and the glass blend mode. Reject extra normal or occlusion maps until the shader supports them.

The local SHP1 transport consists of a 12-byte magic, length and CRC-32 header, then at most 32 MiB of little-endian data. The first two integers specify texture count and near-level threshold in pixels. Each texture has a width, height and tightly packed RGBA8 data in glTF row order. Each level begins with a part count. A part has its vertex and index counts, three one-based texture slots (zero for missing), blend flag, RGBA factor, metal and roughness factors, and three linear emissive values including strength. Each vertex holds three position, three normal and two UV floats. Triangle indices are local unsigned 32-bit values.

The [C++ reader](../tools/glide/shape.h) checks dimensions, counts, byte ranges, unit normals, finite values, triangle indices, material references and level ordering before activating a new model. It discards a failed candidate without overwriting a prior validated model. Run `python -m unittest tests.test_shape` for the independent x86 round trip and malformed-input cases. Kite 07 r01 uses 19,573,608 bytes and relay 12 r01 uses 7,452,652 bytes including their respective six decoded images and both levels. These are transport sizes. Driver allocations and rendering costs are additional. No installed game art goes through this format.

## Kite 07 forward cabin

The [editable scene](../assets/studies/cabin/r01/source.blend) and [transparent render](../assets/studies/cabin/r01/forward.png) are independent Blender work. All geometry is authored in [the cabin recipe](../tools/studio/cabin.py). The projection uses a horizontal 36 mm sensor and a 686.21-unit focal distance on a 640-unit view. Open the eight collections for the canopy lip, center console, radar cradle, toggle bays, rotary controls, two wings and lighting. The recipe traces each part in the 640 × 480 flight view and casts it onto a sloping plane, so an outline keeps its place in the frame. The console, wings and lip follow the proportions of the original Orion cockpit in dark gunmetal with dim red toggles. The finishes are procedural and the scene has no external images. Adjust the modeled hardware with the camera locked. The radar, power levels and warnings arrive separately during play.

Run this from the project root with an unused output folder. For a CPU render replace `OPTIX` with `CPU`. To re-render an edited scene, append the path to the working copy of the Blender file. Use 1280 and 12 samples for a quick preview.

```powershell
$blender = (python -c "from tools.probe import blender_path; print(blender_path())").Trim()
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/studio/cabin.py -- .local/cockpit/review 2880 96 OPTIX
```

The review uses Cycles at 2880 × 2160. The center from row 216 through 1403 inclusive must stay fully transparent. The [packer](../tools/glide/cabin.py) checks this before sending only the upper and lower bands to the offline desktop. The static treatment is specific to this camera. A new field of view or a moving pilot eye needs separate art and camera validation.

The [Sable 18 plate](../assets/studies/sable/r01/loadout.png) uses its own 610 × 1200 frame. Run `python -m tools.studio render sable --token bundled --view loadout --device OPTIX --samples 64`. The 122 × 240 destination is narrower than the Orion display. The camera preserves the proportions of the hull and leaves transparent space above and below it. The game continues to draw slots, lines and weapon names.

### Sable 18 cabin

The [Sable control deck](../assets/studies/sable/r01/cabin/forward.png) has its own [editable source](../assets/studies/sable/r01/cabin/source.blend) and [builder](../tools/studio/sable_cabin.py). It uses the same camera and protected flight aperture. Two hoops swept around the pilot form the riveted bronze coaming and the matching canopy arch of the original Mako. A dark instrument column stands between the radar and the weapon displays, with a dim plotter behind the live shield readout. The art has no lettering and carries no pilot readings.

```powershell
$blender = (python -c "from tools.probe import blender_path; print(blender_path())").Trim()
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/studio/sable_cabin.py -- .local/cockpit/sable-review 2880 96 OPTIX
```

### 16:9 plates

Kite 07 and Sable 18 also have 3840 × 2160 plates for the [widescreen plan](widescreen-plan.md#4-asset-contracts): [Kite render](../assets/studies/cabin/r01/wide/forward.png), [Kite scene](../assets/studies/cabin/r01/wide/source.blend), [Sable render](../assets/studies/sable/r01/cabin/wide/forward.png) and [Sable scene](../assets/studies/sable/r01/cabin/wide/source.blend). Add `--aspect 16:9` to either builder. The default remains 4:3.

```powershell
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/studio/cabin.py -- .local/cockpit/wide 3840 96 OPTIX --aspect 16:9
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/studio/sable_cabin.py -- .local/cockpit/sable-wide 3840 96 OPTIX --aspect 16:9
```

The camera keeps its pose and uses a lens of `36 * FOCAL / (640 * 4 / 3)`, so columns 480 through 3359 show the 4:3 picture. The wings are added after every shared part, which preserves its finish. The [checks](../tests/test_wide_cabins.py) compare the center with the original and require rows 216 through 1403 to stay clear across all 3840 columns. The renderer does not load these plates yet.

### Pillared cockpits

The [reuse inventory](hud-inventory.md) shows that every flyable ship has its own cockpit. The table lists those built so far.

| Cockpit | Original | Render | Source | Builder |
| --- | --- | --- | --- | --- |
| Phoenix 52 | Phoenix | [Render](../assets/studies/phoenix/r01/cabin/forward.png) | [Scene](../assets/studies/phoenix/r01/cabin/source.blend) | [Recipe](../tools/studio/phoenix_cabin.py) |
| Poseidon | Poseidon | [Render](../assets/studies/poseidon/r01/cabin/forward.png) | [Scene](../assets/studies/poseidon/r01/cabin/source.blend) | [Recipe](../tools/studio/poseidon_cabin.py) |
| Pegasus | Pegasus | [Render](../assets/studies/pegasus/r01/cabin/forward.png) | [Scene](../assets/studies/pegasus/r01/cabin/source.blend) | [Recipe](../tools/studio/pegasus_cabin.py) |
| Archangel | Archangel | [Render](../assets/studies/archangel/r01/cabin/forward.png) | [Scene](../assets/studies/archangel/r01/cabin/source.blend) | [Recipe](../tools/studio/archangel_cabin.py) |
| Mace 44 | Mace | [Render](../assets/studies/mace/r01/cabin/forward.png) | [Scene](../assets/studies/mace/r01/cabin/source.blend) | [Recipe](../tools/studio/mace_cabin.py) |
| Warhammer 71 | Warhammer | [Render](../assets/studies/warhammer/r01/cabin/forward.png) | [Scene](../assets/studies/warhammer/r01/cabin/source.blend) | [Recipe](../tools/studio/warhammer_cabin.py) |

They use the Kite 07 camera and procedural finishes, plus a [shared parts module](../tools/studio/bulkhead.py) for folded frames, screens and switchgear. Screens show a dim fixed pattern with no lettering or readings. The frames continue past the 4:3 edges for the later 16:9 view.

```powershell
$blender = (python -c "from tools.probe import blender_path; print(blender_path())").Trim()
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/studio/mace_cabin.py -- .local/cockpit/mace-review 2880 96 OPTIX
```

As in the original game, these pillars and hoops cross the middle of the view. The clear band used for Kite 07 and Sable 18 does not apply. `inspect` in the [cabin tool](../tools/glide/cabin.py) instead checks each render against the traced original openings, within 4 original pixels. Glass must be fully clear and the frame fully solid.

The Poseidon, Pegasus and Archangel share [scopes, lamp wells and keystone plating](../tools/studio/galspan_cabin.py).

The lab sends Phoenix, Mace and Warhammer renders as full-frame CAB2 packs during Kite study setup and visual refresh. `pack_full` writes a 24-byte little-endian header (magic, width, height, 0, height, pixel CRC-32) followed by top-down 2880 by 2160 RGBA8 pixels. Kite, Sable and Poseidon fit the two-band CAB1 format.

The driver checks the projected frame and glass vertices in [pillars.h](../tools/glide/pillars.h) before replacing a forward view. Missing or invalid packs leave the original geometry in place. The registration points come from the cockpit models. Verify the live submission order, motion, and F1 transitions in flight before promoting a build. The original glass reflections are not modeled.

## Projected texture detail

Run the optional NumPy check from the project root after building a candidate. It reads only the verified GLBs. Other studio commands still work without NumPy.

```powershell
python -m tools.studio coverage sable
python -m tools.studio coverage kite --display 1080
python -m tools.studio coverage sable --token REVISION --json
```

Each line reports the viewing direction with the lowest fifth percentile for that texture, level and framing. For example, a value of 1.2 means that at least 95% of the projected area has 1.2 or more source texels per screen pixel in its least detailed direction. The last column is the percentage below one in that view. The JSON report includes all five views, projected dimensions, medians, collapsed UV area, level hashes and the selected revision. A light grid that intentionally shows individual cells needs a separate visual decision.

The camera looks from the front, rear, side, above and a three-quarter angle with the same lens as the live study. Each level uses the same combined bounding box. The switch framing fits the nominal threshold on approach. The live renderer has a smaller return threshold while receding. Close framing fits the box within 90% of the 4:3 viewport width and 80% of its height. The check differentiates perspective projection at triangle centroids, measures the smaller singular value of the screen-to-texel transform, and weights results by projected triangle area. It counts front faces even when another part hides them. Back faces, filtering, the content of the material and lighting are outside the estimate. Use it to identify surfaces to inspect, then review a render in motion.

### Testing smaller surface features

Change the number of texture repeats per metre on both exports of one material. The default is 0.37. A higher number gives finer grain. It also repeats scratches more often, so review the whole ship before selecting a revision.

```powershell
python -m tools.studio build sable --repeat Titanium=0.58 --repeat Brass=0.54
python -m tools.studio coverage sable --token REVISION
python -m tools.studio render sable --token REVISION --view rear --width 3840
```

`REVISION` is the token printed by the build. The material must be a named, textured finish in that design. Each override is stored in `record.json`. Both detail levels receive the same rate. These options apply to the procedural builder. Manual sources keep their existing UVs and can be edited in Blender. A build alone leaves the active art unchanged.

### Fly one revision without changing the launcher

Use a new lab name and replace `TOKEN` with the build identifier. The first command stages both levels in an isolated desktop. The second starts the game. Omit `--gpu` on the software OpenGL image.

```powershell
python -m tools.lab --session finish-test start --glide --gpu --uhd --study enamel --shape kite --kite-revision TOKEN --sable-revision bundled
python -m tools.lab --session finish-test launch
```

After quitting normally you can update that same lab with `python -m tools.lab --session finish-test relaunch --refresh-art --kite-revision bundled --sable-revision TOKEN`. These are local study identifiers. A missing or broken explicit revision stops the update. Omitting an option resolves the corresponding current selection. A plain relaunch without an art refresh preserves the previously staged packs. Haven 05, Ibis 22, Tern 31 and the relay are available as models for illustrations. They have no assigned flight replacement. To build Tern with its fitted UV rates, use `python -m tools.studio build tern`. Its [recipe](../tools/studio/tern.py) contains the four default rates. Neither option updates the studio selection.

## Compare a paused game view

After testing a study with the installed game, use the same lab name in a second shell. Pause the simulation and let the camera settle first. The orbit and some lighting can continue to move during pause. The renderer must include the frame acknowledgment in `70e7a90` or later. The tool sends no key presses and never assumes that a pilot can safely pause.

```powershell
python -m tools.lab --session finish-test pair left-bank
```

Open the printed `index.html` in a local browser. Keep the four files together. **Side by side** shows both pictures at the same scale. **Wipe** puts them under one slider. Zoom in and drag one picture to compare the same region in both. **Fit** returns to the full 4:3 image. **1:1** matches the capture pixels to the display pixels. The two PNGs include the original black side bars where applicable.

The tool waits for the driver to complete a frame in the other setting, captures the isolated display, switches back and waits for the original setting before the second capture. It restores the incoming request if a capture fails. Use one session at a time for the comparison and leave Ctrl+R alone while it runs. A missing acknowledgment, invalid frame, conflicting display setting, changed display size or a changed set of loaded files stops the comparison. A prior result with the same name is never overwritten.

The record gives the UTC start time, display size, initial setting and SHA-256 digests for both unmodified captures and the installed study components. Compare the pack digest with the revision under review. Retain the review ID and decision in the [study log](../plan/studies.md). The page, pilot and pictures are private, under `.local/lab/`. Equal pictures do not establish that the replacement drew. A changed picture can include moving effects. Inspect the frame and the driver counters together.

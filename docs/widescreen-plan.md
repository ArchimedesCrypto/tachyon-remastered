# E05.2 · True 16:9 at 3840 × 2160

Refs #6. This is a proposed implementation, following [art direction](art-direction.md). **Keep the centered 2880 × 2160 drawable as the UHD default.** The ordinary 640 × 480 path also stays available. A wide frame must reveal additional scene content on both sides at the same vertical field of view and pixel density. The game retains ownership of input, simulation, collision, visibility decisions used by gameplay and targeting.

### Phase 2 lab trial

Run `python -m tools.glide build` and rebuild the [viewer image](play.md) and, if used, its [GPU derivative](gpu.md). Start a fresh desktop with `python -m tools.play --session wide --uhd --widescreen`. Reconnect with `python -m tools.play --session wide`. For a lab-only run use `python -m tools.lab --session wide start --glide --uhd --widescreen` followed by `python -m tools.lab --session wide launch`.

Wide sessions use the current verified build. The flag leaves the ordinary viewer's promoted build selection alone. The physical child can expand to 3840 while Glide retains its 2880-wide safe raster and LFB stride. Only the eight rooms, the chart and the cockpits below can draw in the side strips. Missing or invalid wide plates fall back independently to the corresponding centered plates. Start a new desktop without the flag to return to the default.

### Phase 3 cockpits

The same flag stages a 3840 × 2160 packet for each ship with a `wide/forward.png`. [cabin.py](../tools/glide/cabin.py) and [pillars.h](../tools/glide/pillars.h) already list all eleven, so a new render needs no registration.

| Packet | Ships | Rows |
| --- | --- | --- |
| CAB3 | Orion, Mako (`LabCabinWide.pack`, `LabSableCabinWide.pack`) | 0–216 and 1404–2160, like CAB1 |
| CAB4 | The nine CAB2 ships (`Lab<Ship>CabinWide.pack`) | The full frame, like CAB2 |

[canopy.cpp](../tools/glide/canopy.cpp) opens a wide packet only in the wide child under a full clip. A missing, damaged or rejected one leaves that ship on CAB1 or CAB2. A launch mask also keeps the centered image. The wide draw restores the viewport, scissor and projection before the instruments.

- **The world still ends at x=480 and 3360.** Side windows are black until the world gate in section 1 passes. The driver clears both strips before each wide cabin.
- **Closing brightness pass.** The game ends a flight frame with one untextured, blended quad over logical 0–639 by 0–479. Cabins are drawn at half intensity to allow for it. The driver widens that quad after a wide cabin or in a verified full-sky Sable exterior, keeping the sky and exhaust at the same brightness across the old edges. Its bounds come from one survey (`kite-b`). Check it in a live wide session.
- **Memory.** Once a cabin appears in wide mode the driver frees every other cabin image. [budget.py](../tools/glide/budget.py) charges the two largest.

Run `python -m tests.test_wide_cockpit_runtime --preview` on Windows for private composites with synthetic instruments in `.local/wide-cockpit-preview`. They do not replace a flight check.

## 1. Prove the scene can be widened

[OpenGLide receives projected screen coordinates](glide.md#single-frame-material-survey). A wider viewport cannot recover a triangle, star, light, target or planet that the game culled, or reconstruct a polygon clipped at the old screen edge.

Before enabling wide flight, instrument the pinned source through [extension.py](../tools/glide/extension.py). In a diagnostic build count extents and boundary intersections **before** wrapper clipping at `grguDraw.cpp` entry and `RenderAddTriangle`, then compare with the prepared batches, points and lines. Record aggregate counts per camera, material class, clip window and depth mode. Pan through both edges in F1, F2, orbit, chase, zoom and launch. Check near and far geometry, star layers, planet limbs, particle trails and occlusion. A single oversize sky quad is insufficient evidence.

- If complete primitives reach Glide, retain their signed x coordinates and widen only the world clip domain. Trace earlier wrapper rejects and fixed-point conversions for negative x and values above 640.
- If the game clips or culls first, wide flight depends on an authorized render-side camera/geometry source upstream of that cut. Expand its **render-only** left/right frustum planes and screen clipping, leaving simulation, selection and mouse rays unchanged. Require complete geometry and camera/depth data for all visible classes. A separate renderer can use that same contract. Until available, keep affected views centered. Never synthesize missing targets from material IDs or duplicate edge pixels.
- Treat off-axis views, briefing insets, corridor masks and unclassified cameras as centered until each has a tested projection. Choose a supported mode before the first world draw. If classification needs late evidence, retain a centered presentation or mask both side strips before swap on an unproven frame. Always preserve a valid center. Unknown individual batches must never cause a mid-frame resize.

## 2. One mapping for projection, clipping and input

Add a small shared layout type to the [extension inputs](../tools/glide/extension.py). Separate logical dimensions, physical drawable, centered safe rectangle and current pass domain. Use floating point for logical boundaries and integer pixels for the final raster. Coordinates below refer to pixel edges with an upper-left origin.

```text
s = 2160 / 480 = 4.5
r = (16/9) / (4/3) = 4/3
W = 640 r = 2560/3                 logical wide span
L = 320 - W/2 = -320/3
R = 320 + W/2 = 2240/3
X = 1920 + s (x - 320) = 480 + s x
Y = 1080 + s (y - 240) = s y
x_ndc = (x - 320) / (1280/3)       0.75 times centered NDC x
y_ndc = (240 - y) / 240
```

For a symmetric perspective camera with positive forward distance d, use `x = 320 + f Xcamera/d` and `y = 240 - f Ycamera/d`. Preserve f in logical pixels. The horizontal tangent expands by 4/3, so `hWide = 2 atan((4/3) tan(hOld/2))` and `vWide = vOld`. Equivalently multiply a symmetric projection's horizontal scale by 3/4. With [registration.h](../tools/glide/registration.h)'s calibrated f = 686.21, horizontal FOV goes from 50.002° to 63.744° and vertical stays 38.554°. This calibration is specific to that profile. Preserve the actual optical center, zoom and units of each verified camera. If a producer emits coordinates normalized to a new 0..640 wide screen, convert once with `x = 320 + (xProducer - 320) * 4/3` before entering this layout. Never expand coordinates already in the original logical units.

| Pass in the wide child | GL viewport (x, y, width, height) | Ortho left, right, bottom, top |
| --- | --- | --- |
| Proven world, full-width background, wide cabin | 0, 0, 3840, 2160 | L, R, 480, 0 |
| HUD, menus, centered fallback | 480, 0, 2880, 2160 | 0, 640, 480, 0 |
| Current separate 4:3 child | 0, 0, 2880, 2160 | 0, 640, 480, 0 |

Keep near/far, reciprocal W, depth range, blend and polygon offset intact. With a lower-left origin reverse the vertical ortho limits. For partial clips retain the original logical bounds and paired ortho. Map both x edges with `480 + floor(4.5 x)`, both y edges with `floor(4.5 y)`, subtract endpoints for width/height, and use `2160 - Ymax` for upper-left GL scissor/viewport y. Use exact 0 and 3840 for the expanded outer endpoints. Preserve upstream integer rounding for shared edges. Restrict expansion to a verified full-world clip. Keep subwindows, monitors, the launch opening and letterbox masks explicit. Set scissor as well as viewport for restricted clears since viewport alone cannot constrain a clear.

### Integration points

1. [build.settings](../tools/glide/build.py) currently emits `Resolution=2880.0` for UHD. Retain it as the compatibility request. Upstream `grguSstGlide.cpp` derives height as width × 3/4, so setting 3840 alone would select **3840 × 2880**. Apply the opt-in physical size override after dimension derivation and before clip initialization, buffer allocation and window creation. Keep `Glide.WindowWidth/Height` at 640/480. Audit all `OpenGL.WindowWidth/Height` users for physical versus safe-area meaning.
2. Update the Windows hook and [presentation.h](../tools/glide/presentation.h) to accept the two exact UHD layouts on a 3840 × 2160 desktop. Keep the focused game owner at (0,0), size 640 × 480, and the nonactivating, input-transparent backing and child windows. Verify the actual child rectangle and log its offset. On initialization failure tear down partial resources and retry the entire centered setup, including allocations and GL state.
3. Patch upstream `Glide.cpp` initialization, `grguSstGlide.cpp` origin changes, `grguMisc.cpp` clip changes and `grguDepth.cpp` projection resets together. Drain batches and flush placement before changing domains. Scope replacement matrices/viewport/scissor and restore the stock clip on every exit. Apply the same world mapping to points, lines, fixed-function triangles and replacement shaders using the model-view-projection matrix. Preserve [registration](../tools/glide/registration.h) and [placement](../tools/glide/placement.cpp) inputs. Audit edge recognition, depth grid bounds, [drive](../tools/glide/drive.cpp) and [bolt](../tools/glide/bolts.cpp) clamps, [world fitting](../tools/glide/worlds.cpp) and sky UV coverage in signed logical units. Keep the original 320/240 shader ray origin for centered cameras.
4. Update [scene.cpp](../tools/glide/scene.cpp)'s 2880 cap only for the verified mode. Allocate full-size matching color/depth layers, validate maximum texture size, depth, samples and FBO completeness. Preserve full-target clears and one-to-one restore UVs. Convert `clipOpening` from the safe rectangle. Budget about 63.28 MiB per RGBA8 plus 32-bit depth layer, 126.56 MiB for two, before other allocations. Audit x86 address space. For upstream `grguLfb.cpp` read only the safe rectangle at x=480, using its width for source stride and resampling. Write the logical LFB under the safe projection, preserving origin, stride and dirty regions. Clear side strips on centered frames to prevent stale content.

## 3. HUD, cursor and viewer

- [Dials](../tools/glide/dials.cpp) and [lettering](../tools/glide/lettering.cpp) keep logical rectangles, glyph advances, menu cells, offsets and the original draw order. Apply console motion once. Anchor the reticle, lock boxes and weapon cues to the actual game-supplied positions. The neutral center maps to (1920,1080). Keep the Orion radar at (321.5,422.5) and Mako radar at (214.5,404.5) before motion, including their original radii and blip coordinates. Side content confers no new targeting range or clicks.
- [Rooms](../tools/glide/rooms.cpp), [station pictures](../tools/glide/station.h), [chart](../tools/glide/map_ui.cpp) and [job board](../tools/glide/job_board.cpp) separate decorative wide plates from safe interactive overlays. Preserve the measured pane corners, routes, cursor, hover, help, dialogue and hit regions. Split the chart's full-viewport override so its console and inset return to safe coordinates. Extend menu and briefing backdrops independently. Keep legacy movies centered with preserved timing.
- [bridge.cpp](../tools/play/bridge.cpp) crops the desktop at x=480 by default. The verified wide mode selects x=0, width 3840 before opening XShm. Both UHD sizes are accepted by [transport.py](../tools/play/transport.py). In [viewer.py](../tools/play/viewer.py) fit a 16:9 outer image and derive the centered 4:3 input rectangle inside it. Pass the inner rectangle to [controls.py](../tools/play/controls.py) for both absolute targets and relative look. Preserve fractional accumulation, focus resets, held-button releases and the existing relative clamps.
- For outer rectangle (a,b,w,h), use `u = (mouseX-a) * 3840/w`, `v = (mouseY-b) * 2160/h`. Reject new clicks outside `[480,3360) × [0,2160)`. Otherwise send `floor((u-480)/4.5), floor(v/4.5)`. Relative deltas scale by `640/(0.75 w)` and `480/h`. Do not remap events already delivered to the logical owner. Keep direct lab input in 640 × 480 units.

## 4. Asset contracts

Make aspect an explicit argument independent of preview width. Keep existing defaults, filenames, packers and tests. Generate separate wide revisions and stage them alongside centered assets for fallback.

- **Rooms.** [The studio CLI](../tools/studio/__main__.py) and [atlas.py](../tools/studio/atlas.py) default to 4:3 at 2880 × 2160. Setting `--width 3840` alone still produces 3840 × 2880. Use `--aspect 16:9` for 3840 × 2160. The [room camera](../tools/studio/framing.py) uses horizontal fit on a 36 mm sensor with lens `36 * concourse.FOCAL / W` and shift_y `(concourse.HORIZON - 240) / W`. Preserve eye, vertical horizon, exposure and sign locations. Inspect both wings for gaps, stray lights and cut geometry. The wide chart samples logical coordinates at scale 4.5 with x origin L and preserves the chart inset. [rooms.py](../tools/glide/rooms.py) packs the [wide plates](../assets/studies/rooms/r01/wide) with `pack(index, wide=True)` for all nine slots, including GalSpan and Bora headquarters in slots 4 and 5.

  To regenerate a room, substitute `alpha`, `europa`, `galspan` or `bora` in the first command. It prints the path of the fresh local render. The chart command requires a new destination.

  ```console
  python -m tools.studio room alpha --aspect 16:9 --samples 128 --device OPTIX
  python -m tools.studio.atlas chart.png --aspect 16:9
  ```

- **Cockpits.** Update [cabin.py](../tools/studio/cabin.py) and both aircraft builders, including reopening a saved scene. Use `36 * FOCAL / W` for the same horizontal sensor, preserve camera pose, extend roof and console geometry, set resolution before saving and render static RGBA. Keep rows [216,1404) transparent across the full width. Preserve opaque and transparent coverage in each occupied band. Extend [canopy.cpp](../tools/glide/canopy.cpp) quads to L and R, with `u = (x - L - motionX)/W` and edge displacement `motionY + tilt * (x - 320)/320` so old positions and roll slope agree at x=0 and 640. Keep seam 216/972, logical y=48 and 312, clamped edges and independent aircraft motion. Retain original sequence recognition and partial-layer recovery.
- **Transport.** Keep BAY1 RGB and CAB1 RGBA byte contracts intact. Wide files are BAY2, CAB3 and CAB4, with the same respective header fields and fixed 3840 × 2160 dimensions. [RGB loader](../tools/glide/rgb.h) must require the expected slot, magic, dimensions, exact EOF and CRC before use. [Cabin packer](../tools/glide/cabin.py) and loader must agree on a 24-byte header, then 216 roof rows plus 756 deck rows and 14,929,920 payload bytes for CAB3, or 33,177,600 for CAB4. Validate dimensions before allocation. Reject wrong aspect, corrupt, truncated or trailing data and failed uploads. Keep independent texture lifetimes and release on reset.

## 5. Rollout and exit criteria

1. **Opt-in plumbing.** Add `--widescreen` to fresh UHD Glide sessions only. [session.py](../tools/lab/session.py) stages `LabWidescreen.enabled` and valid packs, verifies the last active presentation log and exposes the effective mode to the viewer. Read the flag at context creation. No hot resizing. Missing flag, unsupported desktop or failed preflight selects the existing layout. Test layout math and centered fallback first.
2. **Static views.** Ship wide room and chart backgrounds behind the flag, with all other views centered. Check crop [480,3360) against the reference landmarks and masks. Test safe-edge pixels 479/480/3359/3360, center, scaled windows, hover, click, drag, focus loss and reconnect. Run [room](../tests/test_rooms.py) and [cabin](../tests/test_cabin.py) tests unchanged and add separate wide success and rejection cases.
3. **World gate.** Require the coverage evidence in section 1. Verify circles, silhouettes, stars, planet limbs, depth, weapon impacts and unchanged center rays across both edges, both origins, LFB operations and art toggles. Confirm the same inputs select the same targets. Keep unverified modes centered.
4. **Cockpit and transitions.** Enable each aircraft only with a verified world and matching overlay. Exercise pitch, roll, radar, clipped launches, F1/F2 transitions, fades, menus and context recreation. Missing assets or incomplete sequences restore the centered view for the affected frame. Verify native Windows and the [RTX lab](gpu.md), repeat [frame timing](../plan/performance.md) and run the x86 build, focused suites and full discovery before considering a default change.

Rollback by starting a fresh session without the flag. Existing centered packs and INI must suffice without regeneration.

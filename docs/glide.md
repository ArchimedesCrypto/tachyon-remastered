# A local Glide 2 renderer for the flight lab

The Steam game has a 3dfx mode. That mode expects a Glide 2 graphics library. The lab can compile [OpenGLide](https://github.com/voyageur/openglide/tree/ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92) for the original 32-bit program and translate Glide operations to OpenGL. Use this for controlled comparisons on your own installed game. No game data goes into the build.

The [Steam package](steam-world-runtime.md) includes 26 animated UI sheets in `LabWidgets.pack`. The procedural sky shader runs by default on eligible nebula and fog draws. Set `TACHYON_SKY=0` before launch to disable it.

## Build on Windows

Use Python 3.10+, Pillow for the font mask, Visual Studio Build Tools with x86 C++ and the Windows SDK. The commands run from the project root. The first two commands can fetch missing dependencies over HTTPS. The remaining commands work offline once the cache exists. The [viewer environment](play.md#first-time-setup-on-a-fresh-checkout) already includes Pillow.

```powershell
python -m pip install "Pillow>=11.3,<14"
python -m tools.glide build --fetch
python -m tools.glide check
python -m tools.glide build
```

The [input list](../tools/glide/sources.py) pins all three revisions, byte counts and SHA-256 digests. A mismatch stops the build. The local cache lives under `.local/glide/sources`. No SDK header is installed globally. Builds run in a temporary directory. The compiler assembles the Windows target with the upstream stdcall exports. A successful build keeps the driver, template configuration, license and build record together under `.local/glide/<record digest>`. A failed build leaves the selected version intact. The check verifies these local files against that record and the current source pins. It cannot establish trust in an untrusted working directory.

## Attribution and scope

- [OpenGLide, revision ad9a3dd](https://github.com/voyageur/openglide/tree/ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92) includes its [GNU Lesser General Public License 2.1](https://github.com/voyageur/openglide/blob/ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92/LICENSE). Keep the original notices and corresponding source available for any planned distribution. Revisit distribution terms before packaging.
- The Khronos Group publishes [GL/glext.h](https://github.com/KhronosGroup/OpenGL-Registry/blob/6af574a14089ccfee87efe230ebcdd8742859813/api/GL/glext.h) and [KHR/khrplatform.h](https://github.com/KhronosGroup/EGL-Registry/blob/aa39a34729e6d20b0b982e279c351976a5c91075/api/KHR/khrplatform.h) with permissive notices in each file. The verified downloads retain both.
- [Barlow Semi Condensed SemiBold](https://github.com/google/fonts/tree/a04e6ec99c9aed70c07bcefd8ef4de8b17673cdc/ofl/barlowsemicondensed) is copyright 2017 The Barlow Project Authors and available under the [SIL Open Font License 1.1](https://raw.githubusercontent.com/google/fonts/a04e6ec99c9aed70c07bcefd8ef4de8b17673cdc/ofl/barlowsemicondensed/OFL.txt). [The font builder](../tools/glide/typeface.py) checks both the TTF and the license with separate size and digest pins. It generates a single-channel mask at build time, appends the attribution and terms to the local license file and leaves system fonts alone.
- Local testing uses the original game in a [disposable environment](compatibility-lab.md). The repository contains the build recipe. Keep all dependency sources, binaries and game inputs outside Git. The build never looks up a Steam directory, changes a Windows display or starts the game.

## Separate input and display

For UHD tests, [the local extension](../tools/glide/extension.py) integrates an [owned presentation window](../tools/glide/presentation.h) into an ephemeral copy of OpenGLide's Windows backend at compile time. It only selects that mode for the 2880 × 2160 request on a 3840 × 2160 desktop. The original game window remains 640 × 480 at (0, 0) with focus. The black backdrop spans the desktop. Its OpenGL child occupies (480, 0) through (3359, 2159). Creation checks the actual screen rectangle. The regular 640 × 480 path uses OpenGLide's normal drawable. The build record includes the extension revision.

Windows documents [owned windows](https://learn.microsoft.com/en-us/windows/win32/winmsg/window-features#owned-windows), [WS_EX_NOACTIVATE](https://learn.microsoft.com/en-us/windows/win32/winmsg/extended-window-styles) and [same-thread input hit testing](https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-nchittest). The drawable accepts no focus. No input remapping, game patch, host display override or private game interface is used. This experiment has only run in the private Wine environment.

```powershell
python -m tools.lab --session sol4k start --glide --uhd
python -m tools.lab --session sol4k launch
python -m tools.lab --session sol4k info
python -m tools.lab --session sol4k snap menu
```

Follow [the opening sequence](compatibility-lab.md#repeat-the-opening) with `sol4k` as the session. To discard the pilot and renderer, run `python -m tools.lab --session sol4k stop`. To start with the original Direct3D control, omit both graphics flags on the next fresh session.

### Flight frame edges

The widened projection puts the legacy 640 × 480 frame inside the scene. Its vertical lines at logical x = 0 and 639 project to x = 480 and 3355.5 on the 3840 × 2160 raster. The right line therefore falls **inside** the safe viewport, which ends at 3360. Clearing stale depth outside the Glide clip protects the sky but cannot prevent a later line from darkening the composited cockpit and world.

In an x86 WGL replay, a one-pixel black line survives at native UHD. The linear 2:1 resolve halves intensity at x = 239 and 1677 on a white field. Some 1080p captures spread the same loss over two adjacent columns. The [line hook](../tools/glide/extension.py) skips only untextured black lines joining adjacent legacy corners in an expanded view. It leaves the projection, depth clears, cockpit tint, 4:3 path and resolve unchanged.

Run `python -m unittest tests.test_widescreen_seams` with the cached driver sources on Windows. It compares RGB across both edges with a border-free reference at 1080p, 1440p and UHD. For live verification, check bright station surfaces as well as sky and cockpit details crossing the boundaries.

## Single-frame material survey

To check which materials are used together, add `--survey` to `start --glide`. Use a new session and launch as above. At a stable view, run `python -m tools.lab --session sol4k survey view-name`. One additional complete frame is collected, then observation stops. The validated table is saved under the ignored session directory. Keep it private. Each label is single-use. The tool refuses partial reports, malformed ranges and more than 768 groups.

The [renderer extension](../tools/glide/materials.cpp) calculates a non-cryptographic 64-bit FNV-1a tag when the main texture level enters the cache. It combines that tag with dimensions, format, the renderer's palette tag, depth mode, depth writes and blend flag. The report aggregates all triangle batches for that key into counts, a screen rectangle and a range of projected depth values. A zero key can mean an untextured or unavailable material. The report contains no pixel samples, vertex lists, UV layouts, program addresses or game files. An identifier can collide, and many objects can use the same material. Do not use this key as an object ID.

The [Glide 2.4 reference](https://www.bitsavers.org/components/3dfx/Glide_Reference_Manual_2.4_199707.pdf) and OpenGLide's [draw entry points](https://github.com/voyageur/openglide/blob/ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92/grguDraw.cpp) describe a triangle path with screen coordinates. The survey reads OpenGLide's own [prepared drawing batches](https://github.com/voyageur/openglide/blob/ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92/GLRender.cpp). The interface provides no explicit game object, part identifier, camera transform or instance list. Texture and depth information alone cannot prove full geometry replacement.

## Try the equipment image

Use a fresh [lab](compatibility-lab.md) with Pillow available to the host Python. The offline controls still work without Pillow. This example uses the original Kite study, independently designed for the project. Rebuild after changing the renderer source.

```powershell
python -m tools.glide build
python -m tools.lab --session art4k start --glide --uhd --study kite
python -m tools.lab --session art4k launch
```

Follow [the opening sequence](compatibility-lab.md#repeat-the-opening) with `art4k` as the session. Stop at Configure Ship before the final Launch click. Wait for the image and check the log. The display updates on a frame boundary. `art status` distinguishes the request from the last acknowledged state.

```powershell
python -m tools.lab --session art4k art status
python -m tools.lab --session art4k snap enabled
python -m tools.lab --session art4k art off
python -m tools.lab --session art4k snap original
python -m tools.lab --session art4k art on
python -m tools.lab --session art4k stop
```

The optional `python -m tools.lab --session art4k compare kite original enabled` uses Pillow and NumPy to count changed pixels inside and outside the registered rectangle. It works after stopping the session. It returns success only for a nonempty change inside and no change outside. Compare several captures when the equipment screen is animated. The [recorded results](../plan/plate-tests.md#live-equipment-image) include both controls and limitations.

[PLT2](../tools/glide/plates.py) holds up to 32 small project images. Each record declares its material key, format, rectangle, depth and blending conditions, size and CRC-32, followed by top-down RGBA pixels. The [renderer](../tools/glide/plates.cpp) checks the file and dimensions before allocation. An invalid file falls back to the stock path. A bad pixel checksum skips that entry. Only the verified flat pair of triangles can use the new equipment texture. Renderer coordinates and texture binding are restored immediately after that batch. Removing the study flag on a fresh launch returns to the original images. No frame survey is required.

## Three exterior surfaces

Use `--glide --study panels` instead of `--glide --study kite`. The first option stages the same equipment image plus three independent opaque finishes. Continue through Launch, wait for the objectives and press F2. Use Home and Delete to orbit, Page Up to approach and Insert to back out. Pause freezes the view for an off/on comparison in this environment. The profile recognizes three measured material tags and one palette. It retains the original projected geometry, UVs, depth test, color modulation and distance selection. It never selects an instance by name. See [the limitations](../plan/surface-trials.md).

## Seven exterior finishes

Run `python -m tools.studio finishes r02` to generate the second study under the private studio directory. The [recipe](../tools/studio/enamel.py) uses lower highlight levels, three painted maps and four new surface types. `r01` still builds the original three. The checked-in maps under `assets/studies/surfaces` are the inputs for the flight lab.

Use `start --glide --uhd --study enamel` to test the second version. Omit `--uhd` for the 640 × 480 control. The [binding table](../art/surface-bindings.csv) gives each measured texture identifier, source dimensions and the palettes on which it has been seen. Each row binds an entire surface. A palette match alone does nothing. PLT3 adds a bounded list of alternate material keys for a checked map so multiple panels can share the same upload. The seven finishes cover only the mapped opaque surfaces. The equipment image is the same optional Kite 07 used in the single-plate trial.

Inspect the log with `art status`. A ready image may have no matching draw in the current scene. The first use of each texture is logged once per context. Toggle `art off` before comparing with the original. No changes to flight controls, weapons, collision, AI or sound are part of this profile.

## Placement marker

Rebuild the 32-bit driver with `python -m tools.glide build` after any renderer source change. With the [offline lab](compatibility-lab.md) prepared, run the following in PowerShell and follow the normal route to the hangar. The marker requires the enamel study. Omit `--shape` for paint alone.

```powershell
python -m tools.lab --session pose start --glide --study enamel --shape marker --survey
python -m tools.lab --session pose launch
python -m tools.lab --session pose info
python -m tools.lab --session pose survey hangar
```

Continue to flight. Press F2 twice for orbit. Move the camera between several `survey` commands with unique labels. Include different angles, front and back and different distances. Inspect the most recent placement counters using `info`. Toggle both paint and marker with `art off` and `art on`. Finish with `python -m tools.lab --session pose stop`.

The following offline command needs three or more suitable, distinct surveys. Keep the same logical resolution. The 2160p display also uses 640 × 480 projection coordinates. See [the measured sample and failure cases](../plan/placement.md).

```powershell
python -m tools.lab calibrate (Get-ChildItem -Path .local/lab/ttf-lab-pose/*.tsv).FullName
```

## Opaque layer and solid gauge

Use `--shape roundtrip` instead of `--shape marker` to submit candidate surfaces to a temporary color and depth target and restore them on top of the scene using their original depth. Use `--shape solid` to test a simple eight-triangle gauge in place of a sufficiently complete group. Both use the enamel register for identification, leave the opaque paint at stock settings and retain the existing optional equipment study. The renderer switches to ordinary drawing whenever `art off` is acknowledged. Omit `--study` and `--shape` for a session with the entire art system off.

At each opaque group the [driver](../tools/glide/scene.cpp) checks for a compatible context, back buffer, depth and color writes, supported depth comparison and a complete single-sample target. It stages only matching surfaces on the GPU, draws the rest directly and resolves the group before effects or a buffer change. Missing support leaves the normal draw active. With 24-bit depth in a 32-bit allocation and RGBA8 color, the layer needs about 2.34 MiB at 640 × 480 or 47.46 MiB at 2880 × 2160, excluding driver overhead.

Implementation references include Microsoft's [OpenGL context entry points](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-wglgetprocaddress), [draw framebuffer selection](https://docs.gl/gl4/glBindFramebuffer), [attachment completeness](https://docs.gl/gl4/glCheckFramebufferStatus) and [fragment depth](https://docs.gl/sl4/gl_FragDepth). Only the open-source graphics driver is built with this code. The game executable and both of its graphics modules are unchanged.

### Comparing a paused view

During a roundtrip flight, hold a stable exterior view using Pause. Record six `snap` images using one prefix and the suffixes `-a` through `-f`. Use `art off` for A, B and E, and `art on` for C, D and F. Allow the status to acknowledge every transition. Run `python -m tools.lab --session pose consistency aft` for a prefix of `aft`. This also works on the private captures after stopping. It reports differences at pixels that stayed constant across all three captures **within each state**, along with the number that moved and the half-open rectangle containing differences. The moving region still needs a separate review. There is no automatic pass threshold.

## Kite 07 flight study

After preparing the lab and building the driver, run the following commands. Use an unused session name. For the smaller control leave out `--uhd`. The installed game and personal saves stay separate from this temporary session.

```powershell
python -m tools.lab --session firstkite start --glide --uhd --study enamel --shape kite
python -m tools.lab --session firstkite launch
python -m tools.lab --session firstkite info
```

Follow [the opening flight](compatibility-lab.md#repeat-the-opening). Use F2 after launch to see the exterior. Check `info` after reaching the hangar or exterior for the selected geometry, near/far draws, accepted groups and fallback counts. The stage uses [the selected Blender revision](art-workflow.md#flight-transport) at session creation. The two modes below also control the equipment plate. Keep a still camera for comparison. Stop discards this lab's test saves.

```powershell
python -m tools.lab --session firstkite art off
python -m tools.lab --session firstkite art on
python -m tools.lab --session firstkite stop
```

The GLB transport and shader run only inside the private test driver. [The draw code](../tools/glide/airframe.cpp) uses separate vertex arrays, vertex and index buffers, two resolutions of the authored shape, a nominal scale of 0.94 and a shared anchor midway between the twin nozzles. A projected bounding box selects the 180-pixel detail threshold. The near model remains until the height drops under 162 pixels. Solids write depth, followed by an alpha-blended glass pass with depth writes disabled. The [study shader](../tools/glide/shading.h) uses glTF map channels, three analytic lights, an approximate environment reflection and a brightness correction for this lab configuration. Light directions are camera-relative. Matching actual sector lighting is still open.

The model may return to its original appearance during the flight. The [placement notes](../plan/placement.md) track those cases. Neither the projection estimate nor the visual cover changes the original simulation's targeting, weapon mounts, shield or collision data. A visual target can still be misleading if its position or size differs.

### Twin exhaust

The Kite study also draws two independent engine effects at the primary exits defined in [the drive model](../tools/studio/wings.py). Sable draws three at the [thrusters](../tools/studio/sable.py) under its tail. Both burn white-gold at the core, then amber and orange-red, as the original ships do. Rebuild the driver and start the same study as above. In a steady F2 view press `0`, wait for the ship to stop, then try `Backspace` and hold `Tab`. During the first tutorial, engaging boost can start a scripted camera move. The study can only draw when the game shows a complete, identifiable ship.

Each pass requires a successful Kite draw in the same frame, the same palette, a specific blend and depth state, a recognized material and size, a matching count and a small spatial envelope at the drive location. The [checks](../tools/glide/drive.h) reject an incompatible intensity, projection or distance. The glow, rear ring and jet may each draw once. Zero intensity leaves the dormant game effect in place. Unsupported cases take the original drawing path and can still show a central plume.

The [effect](../tools/glide/drive.cpp) uses the mean neutral modulation of the accepted pass to control brightness and length. No control input, simulation field or external clock is used. The [shader](../tools/glide/plasma.h) integrates light along a camera ray through each finite engine volume in twelve steps. It uses an approximate depth for each ray, additive blending and no depth writes. Partial occlusion of the volume is an approximation. This trial does not cover other ship types, weapon effects, damage, shadow changes, or atmospheric lighting. See [the measured trials](../plan/drive-tests.md).

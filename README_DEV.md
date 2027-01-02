# Tachyon: The Fringe — contributor handbook

[Player guide](README.md) · [Development Discord](https://discord.gg/ZZjtRbU9t) · [AI agent workflow](#ai-agent-workflow) · [Project map](#project-map) · [Release acceptance](docs/acceptance-guide.md)

A pilot must be able to load the same save, fly the same mission and go back to stock. The project supplies original artwork and a removable renderer for Windows Steam build 19321. The game owns simulation, input, mission logic, pilot data and audio. A study render demonstrates an asset. A GPU test demonstrates a draw path. Only a live flight establishes that the right asset appears at the right moment.

## Set up a checkout

Use PowerShell at the repository root. Python 3.10+ works for the planning CLI. Use **Python 3.12** for tests and installation, including code that calls `hashlib.file_digest`. Install Git and keep generated files under ignored `.local/`.

```powershell
py -3.12 -m venv .local/venv
.\.local\venv\Scripts\Activate.ps1
python -m pip install Pillow numpy zstandard
python -m tachyon status
python -m tachyon find E06
```

| Work | Additional setup |
| --- | --- |
| Offline acceptance and privacy | Blender 3.3.1 to audit editable sources in the background. Set `BLENDER_EXE` if discovery fails. No game or GPU required. |
| Renderer and native fixtures | Visual Studio Build Tools with MSVC x86 C++ targets and Windows SDK. Use an interactive Windows desktop with hardware OpenGL for WGL. |
| Art | Blender 3.3.1, Cycles and an OptiX-capable NVIDIA GPU for final reviews. CPU rendering works for drafts. |
| Intro | FFmpeg and FFprobe on PATH, Windows Media Foundation, Vulkan and the [local restoration tools](#restore-the-opening). |
| Optional flight lab | Docker Desktop with Linux containers for [tools/lab](tools/lab). Follow the [Wine setup](docs/compatibility-lab.md) and [GPU checks](docs/gpu.md). |
| Retail comparisons | Your own Steam build 19321. Use a disposable installation and pilot for write tests. |

## Build the Steam package

```powershell
python -m tools.glide build --fetch --steam
python -m tools.glide check
python -m tools.glide.budget
$package = Read-Host "Paste the printed Steam package directory"
```

The first build fetches missing [pinned dependencies](tools/glide/sources.py), verifies their digests and builds x86 OpenGLide. Repeat with `python -m tools.glide build --steam` to use the cache. For driver-only iteration use `python -m tools.glide build`. The [142 SHP1 studies](docs/model-coverage.md) include 11 flyables and 131 world models. Run `python -m tools.glide.registry audit` to check each packet with the C++ reader. The [builder](tools/glide/build.py) stages a flat directory under `.local/glide/`, validates its components, prints both memory budgets and writes package checksums. No build command installs into Steam.

Use that directory as `$package` for the [player install](README.md#install-and-play-in-three-steps) or make a private variant below. The [project manifest](tools/release/manifest.py) inventories tracked repository files for release review. Its JSON cannot serve as the installer's package manifest.

### Restore the opening

Verify the exact Real-ESRGAN and RIFE NCNN Vulkan archives against the SHA-256 values at the top of [restore_intro.py](tools/intro/restore_intro.py). In the **main checkout**, place each executable beside its models under `.local/tools/realesrgan/` and `.local/tools/rife/` respectively. Keep `rife-v4.6` intact.

```powershell
python -m pip install opencv-python
python -m tools.intro.restore_intro --pilot
# Review the ten-frame comparison before the full run.
python -m tools.intro.restore_intro
```

The restorer reads the installed `tachyon.bik`, upscales 936 frames with Real-ESRGAN and interpolates within shots with RIFE. It verifies a 62.4-second, 2880×2160, 60 fps movie in `.local/cinematics-v2/`. Stage it with the next recipe. [build.py](tools/intro/build.py) compiles an x86 player, prepares stereo AAC audio and probes playback.

The [MFPlay shim](tools/intro/binkplay_shim.cpp) supports Esc, Space and mouse skip. Other BIKs, a missing replacement or `TACHYON_INTRO=0` route to the original player. With the player/movie pair installed, the [installer](tools/release/installer.py) saves originals, sets aside `skipanim.txt` (even an empty marker skips playback) and provides a two-byte dot plus NUL for a missing or single-dot `TACHYON.CD`. Disable and uninstall restore prior contents and prior absences.

### Optional multiplayer

The [companion](tools/multiplayer/app.py) runs a loopback UDP bridge for the x86 Netsock proxy. Room codes use [signaling and relay](tools/multiplayer/signaling_server.py) with direct peer discovery. The Ibrowse proxy redirects NovaWorld to a [local HTML room list](tools/multiplayer/novaworld_html.py). Selecting a room starts the client bridge. See the [multiplayer guide](docs/multiplayer-guide.md) for server and client setup.

Use the MSVC x86 tools and Windows SDK for the staging step below. It checks 30 Netsock and 29 Ibrowse exports by name and ordinal. Each proxy forwards to its retail DLL in `tachyon-remastered.original/`. Close both the companion and game before changing the install.

### Customize a private package

The full build ships with `LabWidescreen.enabled`. For centered 4:3, multiplayer or a local intro, copy the verified build to a fresh directory. **Keep only the optional lines you want.** Leave the original package and installed files intact.

```powershell
$variant = Join-Path (Resolve-Path .local) ("package-" + [guid]::NewGuid())
python -c "from tools.release.installer import package; from pathlib import Path; import sys; package(Path(sys.argv[1]))" "$package"
if ($LASTEXITCODE) { throw "Source package failed validation" }
New-Item -ItemType Directory -Path $variant | Out-Null
Get-ChildItem -LiteralPath $package -File |
    Where-Object Name -ne 'tachyon-remastered.manifest.json' |
    Copy-Item -Destination $variant -ErrorAction Stop
# Optional for 4:3 only
Remove-Item -LiteralPath (Join-Path $variant 'LabWidescreen.enabled')
# Optional for multiplayer
python -m tools.multiplayer.stage "$variant"
# Optional for the restored intro only
$movie = python -c "from tools.intro.build import main_root; print(main_root() / '.local/cinematics-v2/tachyon_intro_restored_60fps.mp4')"
python -m tools.intro.build "$variant" --movie "$movie"
```

Stop on errors. Confirm the desired flags, proxies and intro pair, then create a fresh manifest.

```powershell
@"
import json, sys
from pathlib import Path
from tools.release.installer import MANIFEST, package
root = Path(sys.argv[1])
files = package(root)
with (root / MANIFEST).open("x", encoding="utf-8") as out:
    json.dump({"files": files}, out, sort_keys=True, indent=2)
assert package(root) == files
"@ | python - "$variant"
if ($LASTEXITCODE) { throw "Private package failed validation" }
$package = $variant
```

### Exercise install and rollback

Close the game, isolate sync and back up a **disposable** installation. Use the printed or customized `$package`. Stop on the first failure. Preserve backups and investigate any drift in managed hashes.

```powershell
$game = Read-Host "Disposable Steam copy directory"
python -m tachyon scan --game "$game" --check
python -m tools.release.installer --game-dir "$game" status
python -m tools.release.installer --game-dir "$game" --source "$package" install
python -m tools.release.installer --game-dir "$game" verify
python -m tools.release.installer --game-dir "$game" disable
python -m tools.release.installer --game-dir "$game" verify
python -m tools.release.installer --game-dir "$game" enable
python -m tools.release.installer --game-dir "$game" verify
python -m tools.release.installer --game-dir "$game" uninstall
python -m tools.release.installer --game-dir "$game" status
python -m tachyon scan --game "$game" --check
```

Expect `absent` at both ends. For updates, repeat install with a second trusted package and verify before disabling. Compare files with the backup and cold-load the pilot. Follow the [release checklist](docs/release-checklist.md) before distribution.

## Renderer architecture

### From Glide to the display

1. Steam's 3dfx path loads a 32-bit x86 `Glide2x.dll` beside the game. [Build patches](tools/glide/extension.py) extend OpenGLide revision `ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92` without modifying `space.exe`. The [lab configuration](tools/lab/session.py) uses `USE_HARDWARE=1`, `HW_TYPE=1` and `RES=0` in `Tachyon.cfg`.
2. Texture downloads through `grTexDownloadMipMap` reach the patched texture cache. [materials.cpp](tools/glide/materials.cpp) hashes the largest mip's raw bytes with 64-bit FNV-1a. `GR_TEXFMT_*` determines one or two bytes per texel. The key retains palette, width, height and format alongside the tag. Addresses can be reused, so stale identifiers must be cleared before a new upload.
3. Glide supplies screen-space batches. [Placement](tools/glide/placement.cpp) uses material signatures, depth, spans and landmarks to identify a hull and fit its pose. Ambiguous or clipped draws can retain stock art. Check shared owners and limitations in the [Steam crosswalk](docs/steam-world-runtime.md).
4. [Layout](tools/glide/layout.h) preserves logical 640×480 input inside a 2880×2160 safe area. Eligible wide passes expand to 3840×2160. [Presentation](tools/glide/presentation.h) uses direct output at native size. Scaled output renders into a 4K internal framebuffer object (FBO), then supersamples down with a linear color blit into the fitted drawable. Restore read/draw bindings and scissor state across swaps. Center the result on ultrawide displays.

### Memory and pack contracts

The x86 user address space is **2 GiB**. [budget.py](tools/glide/budget.py) charges the mapped DLL, staging, peak hull parsing, cockpit transitions, stream scratch and color/depth attachments. Scaling adds one 8-byte-per-pixel attachment pair. Target **over 1,100 MiB free** in both Steam builds. Divide the printed free bytes by 1,048,576 to check. The enforced reserve is 1,024 MiB. GPU residency and measured game memory are separate. The standalone budget command reports direct presentation, while Steam staging charges scaled presentation too.

[Installer validation](tools/release/installer.py) rejects malformed packages before install. At runtime, validate sizes, identifiers and CRC32 before accepting a replacement. Keep the stock draw available on failure. Cache capacities below count resident entries, with separate policies for fixed tables and least-recently-used (LRU) caches.

| Magic | Contents and producer | Cache and validation |
| --- | --- | --- |
| `SHP1` | [Near/far geometry, materials and maps](tools/glide/model.py) | [Airframe](tools/glide/airframe.cpp) allows three flight hulls including pinned Kite/Sable and four world hulls in a separate LRU. Check payload length, CRC and [geometry](tools/glide/shape.h) before eviction. |
| `PLT2`, `PLT3` | [RGBA surface plates](tools/glide/plates.py), plus aliases in PLT3 | Up to 32 plates and 256 aliases. Skip bad pixel CRCs per slot. |
| `CAB1`, `CAB2`, `CAB3`, `CAB4` | [Cockpit RGBA](tools/glide/cabin.py), 4:3 strips/full then 16:9 strips/full | Check dimensions, strip boundaries and payload CRC. Budget current and incoming cabins when wide assets are staged. |
| `BAY1`, `BAY2` | [Room RGB](tools/glide/rooms.py), 4:3 and 16:9 | Per-room slots. Check layout, size and CRC before use. |
| `SKY1` | [World RGB maps](tools/glide/worlds.py) | Fixed map slots with dimension and CRC checks. Separate from procedural skies. |
| `ART1` | [Job Board RGB stills](tools/glide/briefings.py) | Persistent picture IDs with dimension and CRC checks. |
| `PRT1` | [125 comm portraits](tools/glide/portraits.py) | 6-entry LRU, 512×512 RGBA. |
| `ICN1` | [171 icon slots](tools/glide/ui_icons.py) | 15-entry LRU plus incoming upload. |
| `ENC1` | [64 encyclopedia pages](tools/glide/encyclopedia_pack.py) | 8-entry LRU. |
| `MED1` | [290 media slots](tools/glide/media_pack.py) including briefings and news | 8-entry LRU. Aliases share slots. |
| `SYV1` | [16 shipyard views](tools/glide/shipyard_views.py) | 4-entry LRU. Steam omits duplicate Kite/Sable plates so fallback reaches stock. |
| `WGT1` | [26 animated sheets](tools/glide/ui_widgets.py) in 99 frame/tile slots | 2-entry LRU. Keep original timing and tile boundaries. |

The last six use [streamed_plates.h](tools/glide/streamed_plates.h). A little-endian header carries magic, count and index CRC32. Require increasing one-based slots, compiled dimensions and exact file length. A bad index invalidates the stream. A bad RGBA payload CRC disables only that slot. Upload synchronously, free CPU pixels and release textures when the context closes.

### Shader dispatch

[driver_effects.cpp](tools/glide/driver_effects.cpp) checks draw state and keys before binding shader programs. [sky_shader.h](tools/glide/sky_shader.h) handles eligible nebula and fog cards. [combat_vfx.h](tools/glide/combat_vfx.h) selects eight combat branches. [gate_effects.h](tools/glide/gate_effects.h) uses gate layers and phase. [fleet_drives.h](tools/glide/fleet_drives.h) defines exhaust sockets for fitted hulls. Orion and Mako use measured power, the other nine use 55% cruise. Test stock paths with `TACHYON_SKY=0` and `TACHYON_VFX=0` in the game process before launch.

## AI agent workflow

Use this sequence in Codex, Claude Code, Gemini, Cursor, T3 Code or another checkout-based agent. Pick the workstream that matches the change. Keep a record of the starting revision, affected slots or studies, commands run, skipped tests and outstanding live checks.

### 1. Bootstrap and discover inputs

```powershell
git status --short --branch
git rev-parse HEAD
python -m tachyon status
python -m tools.lab.acceptance --offline
```

Start offline. Read the relevant epic, owner table and tests before editing. Preserve unrelated changes. For tasks requiring local retail evidence, use [inventory.locate()](tachyon/inventory.py). It accepts an explicit path, then checks `TACHYON_DIR` and Steam libraries. Never hardcode a Steam directory or user profile. Keep the resolved path private.

```powershell
$game = python -c "from tachyon.inventory import locate; print(locate())"
python -m tachyon scan --game "$game" --check
@"
from tachyon.inventory import locate
from tachyon.archive import Region, directory
path = locate() / "Tachyon.pff"
with path.open("rb") as stream:
    _, entries = directory(Region(stream, path.name, 0, path.stat().st_size))
    print(len(entries), "directory entries")
"@ | python -
```

Use [archive.py](tachyon/archive.py) for bounded read-only metadata queries. If discovery fails, continue offline and report the missing retail evidence. Never write back into the archive or use the live installation as a scratch directory.

### 2. Protect the clean room

- Author new meshes, pixels, materials and effects independently. Keep retail bytes, vertices, textures, audio, reference masks, captures, logs, saves and personal paths private. Commit only reviewed original work and permitted measurements.
- Never commit `.local/`, `.dll`, `.exe`, `.pack`, `.mp4`, `.bik` or neural weights. Inspect staged paths explicitly. Avoid blanket adds and never force-add ignored output.
- Always run `python -m unittest tests.test_privacy`. This tests the scanner. The tracked-file audit and acceptance privacy gate must report **0 findings**. Stage intended new files before the final audit so Git can see them.

### 3. Author and verify a 3D study

Start with the [Blender workflow](docs/art-workflow.md) and the appropriate procedural CAD recipe in [tools/studio](tools/studio). Check scale, origin, hardpoints, material assignments and near/far level of detail (LOD). Work in an isolated revision. Here is a Kite example.

```powershell
python -m tools.studio check kite
python -m tools.studio build kite
$revision = Read-Host "Revision token printed by the build"
foreach ($lod in 'near','far') {
    foreach ($view in 'quarter','front','side','top') {
        python -m tools.studio render kite --token "$revision" --view $view --level $lod --width 3840 --device OPTIX --samples 48
    }
}
```

Use the study's hero camera (quarter view in this example), front, side and top. Align reference and candidate masks in the same projection and framing. For **each** view at **both** LODs require silhouette intersection over union (IoU) ≥ 0.90. Divide the intersecting foreground area by the union. Record all eight scores and inspect negative spaces and small features. A passing average can hide a failed view. Keep reference masks private.

Produce a 3840×2160 Cycles OptiX review. Run `python -m tools.studio.scrub clean` with the new PNG path to remove all PNG text chunks without changing pixels. Check the editable scene for linked dependencies and private paths. After integrating approved sources, GLBs, review and registry entries, run the bundled checks below. Keep each SHP1 packet **below 32 MiB**. The registry audit uses the C++ reader and compares near/far counts with the exports. It does not measure IoU.

```powershell
python -m unittest tests.test_shape tests.test_registry
python -m tools.glide.registry audit
```

### 4. Register 2D art and keys

1. Check [image ownership](docs/image-ownership.md) and the family packer. Preserve the exact retail rectangle, crop, scale, transparent margins, palette behavior and animation frame order. Match the visible aperture before filtering. For example, [MED1](tools/glide/media_pack.py) crops the news matte and handles the SOLG inset separately.
2. Calculate the tag from the retail upload's largest mip, including padding and the correct texel width. Search **all** `tools/glide/*_keys.h`, generated stream tables and [surface bindings](art/surface-bindings.csv) for that value. Check normalized numeric values even if leading zeroes differ. Compare against [widget key tests](tests/test_ui_widgets.py) for a cross-family scan. Require zero unintended collisions. Reuse a documented alias only with matching ownership and an explicit regression test.
3. Preserve one-based slot order across Python and C++. Update the packer, owner table, dimensions, CRC and fallback tests together. Sync [manifest.py](tools/release/manifest.py) and [test_release_manifest.py](tests/test_release_manifest.py) for new tracked inputs. Verify both inventories. Keep generated packs private.

```powershell
python -m unittest tests.test_ui_widgets tests.test_shipyard_views_and_stills tests.test_media_runtime
python -m unittest tests.test_comm_portraits_runtime tests.test_ui_icons_runtime tests.test_encyclopedia_runtime
```

### 5. Verify the driver and shaders on hardware

Build first so the pinned cache exists. Preserve bounded LRUs, test eviction and reload, and inject missing, truncated and bad-CRC packs in temporary fixtures. Confirm stock pixels survive failed matches and GL bindings, scissor, depth and blend state survive replacement. Recheck both Steam budgets after changes.

```powershell
python -m tools.glide build --steam
python -m tools.glide check
python -m unittest -v tests.test_presentation tests.test_sky_shader tests.test_combat_vfx tests.test_world_hulls_runtime
python -m unittest -v tests.test_intro_shim
```

Require real x86 WGL readbacks on the GPU. [Presentation cases](tests/renderer/presentation.cpp) cover direct 3840×2160, scaled 2560×1440 and 1920×1080 in both aspect modes, plus 3440×1440. Require `glGetError() == GL_NO_ERROR`. Check the verbose results for skips, especially missing Windows, retail fixtures or cached sources. A skipped test supplies no GPU evidence. Follow the [live plan](docs/acceptance-guide.md) for input, timing, docking, campaign and rollback checks.

### 6. Pre-commit and pre-PR checklist

Stage only reviewed files, then run from the root. Use a prepared development machine for full discovery. Run the relevant workstream checks above as well.

```powershell
git status --short
git diff --cached --stat
git diff --cached --check
python -m tachyon status
python -m unittest tests.test_tracker tests.test_privacy tests.test_release_manifest
python -m unittest discover
python -m tools.studio.scrub audit
python -m tools.lab.acceptance --offline
python -m tools.lab.acceptance --live-plan
```

Require **10/10 offline gates**, **0 privacy findings**, both manifests and a byte-for-byte synthetic installer round trip. The last command prints instructions only. Report failures, skips and untested hardware explicitly. Keep offline results separate from live evidence and release approval.

## Project map

| Start here | What it covers |
| --- | --- |
| [18 epics and 75 tasks](plan/epics.md) | Dependencies, budgets, acceptance tests, both campaigns and release requirements |
| [Workbook allocations](plan/allocations.csv) and [issue map](plan/issues.md) | Maps every work item to GitHub and reconciles all three estimates |
| [Research and prior work](docs/research.md) | Pinned format notes, community projects, graphics compatibility and gaps in campaign coverage |
| [Orion review sheet](plan/orion.md) and [revision process](plan/reviews.md) | The first exterior, cockpit, surfaces and in-flight decisions |
| [Fleet](plan/fleet.csv) · [Objects](plan/objects.csv) · [Resources](plan/resources.csv) | 11 flyable designs, 239 sector labels and 4,825 candidate resource names |
| [Comparison tests](plan/coverage.csv), [flight protocol](docs/flight-test.md) and [timing](plan/performance.md) | Original behavior, 4K framing, control response, audio, timing and rollback |
| [Disposable flight lab](docs/compatibility-lab.md) | Repeat the Sol opening with a fresh profile and read-only game files |
| [Local Glide renderer](docs/glide.md) | Compile a pinned 32-bit OpenGLide driver and verify it in the lab |
| [Blender workflow](docs/art-workflow.md) · [Study reviews](plan/studies.md) | Edit, validate, render and roll back three independent 3D designs |
| [Editable estimate](Tachyon-4K-estimate.xlsx) and [pace calculator](work/tachyon-effort.html) | 13,536 person-hours in the working case. The first playable demonstration accounts for 540 of those hours. |
| [Acceptance guide](docs/acceptance-guide.md) · [Release checklist](docs/release-checklist.md) | Offline gates, live evidence, permissions and rollback |
| [Image ownership](docs/image-ownership.md) · [UI screens](docs/ui-screens.md) · [HUD inventory](docs/hud-inventory.md) | Draw owners, framing, cockpit overlays and fallback |
| [Model coverage](docs/model-coverage.md) · [Starbase workflow](docs/starbase-workflow.md) · [Fleet variants](docs/fleet-variants.md) | Exterior assignments, station geometry and variants |
| [Steam runtime](docs/steam-world-runtime.md) · [Widescreen plan](docs/widescreen-plan.md) · [Performance audit](docs/performance-audit.md) | Render paths, recognition limits, display modes and budgets |
| [Baseline](docs/baseline.md) · [Register reconciliation](docs/register-reconciliation.md) · [Campaign checkpoints](docs/campaign-checkpoints.md) | Retail fingerprints, coverage accounting and save comparisons |
| [Play in the lab](docs/play.md) · [GPU setup](docs/gpu.md) · [Device coverage](docs/device-coverage.md) | Viewer controls, acceleration and hardware validation |

Created in [T3 Code](https://t3.codes).

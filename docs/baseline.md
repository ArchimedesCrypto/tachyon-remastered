# E01 · Measured starting point

Measured on 2026-12-23 UTC against one local Windows Steam installation. [Machine-readable reference](../data/baseline.json) · [References and prior work](research.md) · [Next live experiment](flight-test.md)

**Result.** The archive can be inventoried consistently. The existing Blender and C++ toolchain can export an original object and draw two instances at 3840 × 2160 in an independent 32-bit Windows program. The game was never started or modified. In-game replacement, active renderer, frame rate and campaign behavior are still untested.

## Reproduce the measurements

Run these commands from the repository root. The first three need only Python 3.10 or newer and the checked-in files. No pip packages are required.

```powershell
python -m unittest discover
python -m tachyon status
python -m tachyon find E06
python -m tachyon scan --check
python -m tachyon scan --json
python tools/probe.py --export-only
python tools/probe.py
python tools/probe.py --warp
```

The scanner uses `--game "D:\Games\Tachyon The Fringe"` first if supplied, then `TACHYON_DIR`, then Steam app 32760 on Windows. Point it at the folder containing `Tachyon.pff`. Use `python -m tachyon scan --catalog` for a local JSON listing of names, sizes, selected header fields and sector references.

`--check` compares the exact recorded summary and the resource names, locations, label counts, sample links and multiplayer filename counts in the registers. It returns a failure on a difference. Compare `--json` first. A new edition may be perfectly valid. Keep it separate until differences have been reviewed. A copied folder without its Steam manifest will report a different build field.

The archive, four named Windows modules and known loose resources are read for SHA-256 fingerprints. The loose fingerprint combines each sorted uppercase name, a zero byte and the binary digest of the corresponding file. This covers the 144 matching loose entries and five external media files. It can flag changes of the same size. It does not cover every file in the game directory. The parser reads directories, selected headers and sector names, skipping texture pixels and model geometry. No save data or user settings enter the report.

## Build and archive

| Observation | Measured value | Consequence |
| --- | --- | --- |
| Steam manifest | App 32760, build 19321 | Identifies this test reference. The manifest alone cannot establish a pristine installation. |
| Windows modules | `space.exe`, `Tachyon.exe`, `Hw_d3d.dll` and `Hw_3dfx.dll` are x86 | Test 32-bit compatibility. Both installed render modules remain candidates until observed in use. |
| Address space | `space.exe` lacks the large-address-aware flag | Plan around a 2 GiB user address space on 64-bit Windows. A single RGBA8 4K surface takes 31.64 MiB before depth, other buffers and textures. GPU resources have different residency rules. [Microsoft limits](https://learn.microsoft.com/en-us/windows/win32/memory/memory-limits-for-windows-releases) |
| `Tachyon.pff` | 382,410,709 bytes, 8,134 active entries, 36-byte directory records | Use the stored record size. Full hashes and counts by extension are in the JSON. |
| Loose files | 144 tracked names also appear outside the archive, including 95 SPX, 11 DES and 6 PAK | Treat each duplicate as a possible override. The base inventory does not establish load order. |
| Media | Four external SBF containers and one BIK | Account for embedded sound and simultaneous playback when replacing pictures. |

**Register scope.** The [resource register](../plan/resources.csv) tracks 4,820 archive names plus five external containers. The selected archive extensions are ANM, BDF, BMP, DES, HUD, ITM, JOB, MNU, MPC, NWS, OCF, PAK, PAL, PCX, PIX, PSD, SEN and SPX. These include references needed for gameplay comparisons. Original scripts and sound files stay with the installed game. Embedded textures, animated parts, scenes, transient effects and individual screens still need mapping to what appears during play.

| Category | What was counted | What it means for the project |
| --- | --- | --- |
| Models | 1,160 PAK entries, including 1,150 of version `0x2003` and 10 of `0x2002` | Older packages receive header checks only. A package can contain several parts or levels. |
| Parts and animation | 737 newer packages declare collision and 165 declare animation | Keep the game's physical objects and animation timing. Associate visible pieces only after confirming their roles. |
| Textures | 11,187 embedded records in newer packages. 8,427 have a longest side at most 64 pixels, 11 exceed 256, maximum 512 | Redesign important surface detail. Counts include repetition and do not imply one unique map per record. |
| Images | 1,595 PCX, 1,593 with recognized headers including 86 at 640 × 480. Two require investigation. 942 PAL entries | Prioritize legible text, palettes, transparency and UI scale. |
| Interfaces and environments | 13 HUD, 6 MNU, 91 OCF, 88 BDF | One file can describe several states or a composite object. |
| Campaign and sectors | 93 JOB, 112 SEN, 302 SPX. Sector headers report 13,849 entity records | Confirm playable contracts, scenes and timing through the game. These totals do not give mission or movie counts. |
| Audio to preserve | 2,726 WAV and 265 MP3 entries in the archive | Leave originals local. Test sync at transitions and after skipping. |

**Sector coverage.** [239 distinct labels](../plan/objects.csv) form 1,186 file and label pairs. The provisional groups contain 13 pilot hull or variant labels, 50 small craft and drones, 28 larger hulls and transports, 67 structures and gates, 29 scenery or debris labels and 52 prop or pickup labels. This differs from the 11 playable designs on the [roster](../plan/fleet.csv). `HYPER_GATE` occurs in 82 base files, 17 with BW or DM prefixes, making it a useful early structure test. Frequency here measures file coverage rather than on-screen time.

## Orion first

The project owner identified the opening Orion and the Mako after exile. The base file `EARTH01.SPX` contains `AGT_MAKO`. `AGT_ORION` appears in only `EARTH06A.SPX` and `GALSPAN_ORION` in 16 base files. Sector type lists describe referenced objects. They cannot identify the active player ship. Use [the Orion review sheet](../plan/orion.md) for candidate assignments.

| Candidate | Parts | Vertex records | Triangles | Hardpoint records |
| --- | ---: | ---: | ---: | ---: |
| `ORION.PAK` level 0 | 14 | 2,597 | 882 | 14 |
| Level 1 | 13 | 1,766 | 523 | 14 |
| Level 2 | 9 | 1,011 | 289 | 14 |
| Level 3 | 5 | 48 | 14 | 14 |
| `ORN_VC.PAK` | 2 | 101 | 49 | 1 |
| `ORIONGLS.PAK` | 1 | 11 | 9 | 0 |
| `ORISHDW.PAK` | 1 | 4 | 2 | 0 |

These totals sum the embedded part headers at each level. Hardpoint records can serve several roles. Fourteen records do not imply fourteen weapons. The hull candidate has 40 embedded texture records, largest side 256, and a collision reference. The cockpit candidate has five texture records. Treat the original measurements as compatibility clues, never as target art budgets.

The two `ORION.DES` entries differ in size, 6,886 bytes in the archive and 4,250 on disk. `ORIONAGT.DES`, `ORION.HUD`, `MAKOAGT.DES` and `MAKO.HUD` exist. There is no literal `MAKO.PAK` key in this inventory. Confirm its real association during E07.

## Media timing

The loose `tachyon.bik` has a BIKf header with 936 frames at 15 fps, 640 × 480, 62.4 seconds and one audio track. Initial SBF directory counts are 20 for Gameanim, 77 for Menubgs, 3 for Solanims and 451 for Ttfmusic. These are container records. They do not establish codec, duration, number of unique shots or whether any item is actually played. E15 owns that determination.

## Tools and offline result

| Component | Verified on the reference machine |
| --- | --- |
| Python | 3.12.9. Scanner and tests use the standard library. |
| Blender | 3.3.1 with the bundled glTF exporter. Automatically located in Program Files. Override with `--blender` or `BLENDER_EXE`. |
| C++ | Visual Studio Build Tools, MSVC 14.52, Win32 cross compiler and Windows SDK 10.0.26100.0. The probe uses a temporary build directory. |
| Video | FFmpeg and ffprobe available. Optional for later media investigation. |
| Hardware | NVIDIA GeForce RTX 3090, 32-bit Direct3D 11, feature level 11.0. All 48 pixel checks passed. |
| Software comparison | Microsoft WARP, feature level 11.0. All 48 pixel checks passed. |

[Blender](../tools/blender_fixture.py) builds an original clipped plate with 16 triangles and two unequal attachment markers. The [runner](../tools/probe.py) verifies the GLB, geometry bounds, indices, normals, coordinate conversion, material factors and marker translations. The [renderer](../tools/device_probe.cpp) uses only the exported positions and solid diagnostic colors. It changes side, depth and draw order over eight arrangements. It samples six pixels in each to check orientation, each instance, the nearer object and the background.

The test covers a small export contract and depth ordering in our own render targets. It does not render a production material, exercise the game's camera or depth buffer, measure frame rate, or load a game module. Blender emitted a local allocator warning during startup but completed the export and all checks. No new software, driver, wrapper or Blender add-on was needed.

## Evidence for the epic

- **E01.1** The [workbook](../Tachyon-4K-estimate.xlsx) and roster put Orion first. Native Excel recalculated 13,536 hours total and 540 for the pilot. Adding ten Orion hours in memory raised both results by ten. Adding twenty Mako hours then changed only the full estimate. The trial edits were discarded.
- **E01.2–E01.5** The measurements above, the [research ledger](research.md), the two CSV registers and the repeatable scan identify the build and its known exceptions.
- **E01.6** Both hardware and software runs passed. The temporary geometry and program are generated from repository code.
- **E01.7** The [test suite](../tests) covers synthetic archives, malformed data, game discovery, register consistency, workbook formulas and broken exports. A repeat scan against the installed build passed. All live checks remain in [E02](../plan/epics.md#e02).

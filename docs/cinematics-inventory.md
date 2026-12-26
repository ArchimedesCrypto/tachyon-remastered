# Cinematics and original audio

[E15.1–E15.4](../plan/epics.md#e15) · Steam build 19321 · [baseline](baseline.md) · [standalone art](portraits-news-inventory.md)

**One loose intro, 112 scene records, four banks containing 551 directory entries.** Only the intro has a measured film clock. E15.1 stays open. No game session was timed here. Runtime branch selection, scene duration, cuts, audio routing and unique shot count remain unobserved.

## Movie and timing evidence

Recursively checked installed file extensions and Bink/Smacker signatures. Compared the PFF SHA-256 to [the baseline](../data/baseline.json), inspected active [directory](../tachyon/archive.py) entries and checked the banks. No additional loose SMK, AVI, MPEG, MP4 or other movie file surfaced. No active PFF entry starts with BIK, KB2 or SMK. The second `_FILES.PFF` is SZDD-wrapped. This survey does not unpack installers or exclude arbitrary nested media.

| Field | Offline result for `tachyon.bik` |
| --- | --- |
| Format | 22,713,120 bytes, Bink 1, signature `BIKf`, Bink video |
| Picture | 640×480 (4:3), 936 frames at 15/1 fps, 1/15 time base, 62.400 s |
| Embedded sound | One Bink RDFT track, stereo (2 channels), 22,050 Hz, 1/22050 time base |
| Decoded extent | 1,434 audio frames × 960 samples per channel = 1,376,640 samples per channel, 62.432653 s |
| Role | Sampled opening frames show the NovaLogic ident, spacecraft and interior action, an attack and the Tachyon title. The logo and title occur within this same movie. |

Recheck with `ffprobe -v error -count_frames -show_streams tachyon.bik` and sum `nb_samples` from `ffprobe -v error -select_streams a -show_frames tachyon.bik` in the installation directory. The track duration field is unavailable. Frame samples and metadata were inspected in memory only.

**Clock boundary.** Picture frame *n* starts at *n*/15 seconds or 1,470 × *n* audio samples from a common zero. The last frame starts at 62⅓ s. Picture ends at sample 1,375,920. Decoding produces **720 more samples per channel** (32.653 ms). Neither padding nor audible continuation is established. Measure the retail stop, fade and next-screen onset before choosing any trim. Preserve the full decoded extent in the comparison. Avoid automatic shortest-stream truncation.

## Scene register

All 112 `.SEN` entries have CBIN headers. The two little-endian lengths at offsets 4 and 8 sum to the entry size in every case. Sizes range from 170 bytes (`EARTH01B`) to 21,891 (`BDI_INT1`). They do not supply a measured playback clock. The table uses full stems once each. Roles are test hypotheses from route names, mission codes, station pairs and sound labels. “Shared” means test on both routes where accessible. It does not guarantee both branches call the scene.

| Candidate runtime role | Records | SEN stems |
| --- | ---: | --- |
| Shared route · gate approaches, jumps or flybys | 19 | `BOR2FRON BOR2RIP BORA2HUB FRON2BOR FRON2GAL FRON2HUB FRON2MYS GAL2FRON GAL2HUB GAL2RIP HUB2BORA HUB2FRON HUB2GAL MYS2FRON MYS2RIP RIP2BOR RIP2GAL RIP2MYS HYPER1` |
| Shared station · arrival | 9 | `SB01DOCK SBBO01DO SBDB01DO SBDG01DO SBEA01DO SBFR01DO SBGA01DO SBMY01DO SBNE01DO` |
| Shared station · departure | 10 | `SB01LEAV SBBO01LE SBDB01LE SBDG01LE SBEA01LE SBFR01LE SBGA01LE SBGA02LE SBMY01LE SBNE01LE` |
| Docking · local or scripted | 4 | `D1DOC01 D1DOC02 D3DOC01 G4DOC02` |
| Landing · local and generic | 10 | `D4LAN01 F5LAN01 F5LAN02 F6LAN01 F9LAN01 F9LAN02 GENLAN01 GENLAN02 GENLAN03 M5LAN01` |
| Regional introductions or flybys · route dependent | 9 | `BDI_INT1 BOR_INT1 FRO_INT1 GAL_INT1 GDI_INT1 MYS_INT1 NEU_INT1 SOL_INT1 SOL_INT2` |
| Opening Sol story · shared candidates | 5 | `EARTH01 EARTH01B EARTH02A EARTH05 EARTH06A` |
| Independent encounter candidates · branch unknown | 3 | `F11I210A F11I34 F9I1500A` |
| Bora story · BC | 23 | `B3BC040A B4BC060A B6BC011B B7BC010B B7BC011A D01BC10 D07BC10E D07BC10F D2BC090A D4BC080A F12BC02A F1BC050A F6BC030A F7BC020A F8BC050A H1BC010A H1BC012A H4BC012A M6BC041A M6BC070A M8BC041A M8BC041B MIBC0100` |
| GalSpan story · GC | 16 | `D07GC10E D3GC050A D6GC070A D6GCO70A F10GC03A F11GC051 F2GC030A F5GC040A F7GC051A F9GC030A G3GC041A H3GC020A H3GC020B H5GC010A M4GC060A M7GC080A` |
| GalSpan · mission outcome | 2 | `GC02FAIL GC02WIN1` |
| Ending candidate · branch unresolved | 1 | `M52END01` |
| Authoring or fallback candidate · reachability unknown | 1 | `TEMPLATE` |

The nine paired station locations have one extra GalSpan departure (`SBGA02LE`). Four Earth stems also occur as SPX names (`EARTH01 EARTH02A EARTH05 EARTH06A`). Neither a matching stem nor a common destination proves a shared camera. The [Alpha gate test](../plan/letzer.md#alpha-to-star-patrol-farpost) is a starting point for observing the travel sequence.

**93 byte-distinct records.** Five duplicate groups account for the other 19 names. Keep each trigger and audio association separate even when the scene data matches.

- `B7BC010B B7BC011A`
- `BOR2FRON BORA2HUB GAL2FRON GAL2HUB MYS2FRON MYS2RIP RIP2BOR RIP2GAL RIP2MYS`
- `D07GC10E D1DOC02 D6GCO70A F5LAN02 F9LAN01 F9LAN02 H1BC010A H3GC020B H5GC010A`
- `FRON2BOR FRON2HUB`
- `GENLAN02 GENLAN03`

Keep the letter O in `D6GCO70A` (220 bytes). The zero spelling `D6GC070A` (7,787 bytes) has its own bank match. Do not normalize either name.

## Separate media

Read each SBF0 directory at byte 24 as 32-byte records (16-byte name, offset, length and two additional little-endian words). Validated all ranges. The last two words are 4096 and 0 throughout. The header word at offset 8 is 17. Every length is a multiple of 1,024 and each physical 1,024-byte block begins with two plausible audio predictor headers (index ≤88 and reserved byte zero at offsets 2–3 and 6–7). This is consistent with stereo IMA ADPCM. No BIKf, Smacker or RIFF wrapper was found in these banks. Confirm the decoder, channel layout, output rate, partial blocks and loop points in play. **Block counts are storage measurements.** Do not transfer the intro’s rate to the banks or assign them video dimensions or fps.

| Bank | Entries | Physical 1,024-byte blocks after directory | Candidate use |
| --- | ---: | ---: | --- |
| `Gameanim.sbf` | 20 | 33,816 | Story, faction introductions, station and travel cues |
| `Solanims.sbf` | 3 | 4,556 | Opening, exile and jump cues |
| `Menubgs.sbf` | 77 | 22,269 | 28 initial regional bg entries, then stingers, transitions, drama, victory, opener and FM1 cues. Check E13 handoff. |
| `Ttfmusic.sbf` | 451 | 43,905 | Music segments. Five labels repeat the same ranges (`FM1Cda01`–`04` and `FM1ELend`), leaving 446 distinct payloads. |

The archive also holds 2,726 WAV and 265 MP3 entries. Keep the game mixer responsible for their selection. A bank name alone cannot identify every concurrent voice or effect.

### Scene and sound joins

Numbers in parentheses are 1,024-byte blocks per entry. The 13 uppercase stems in the last three rows match SEN names case-insensitively. Other joins require a live trace.

| Test | Bank and entries |
| --- | --- |
| In-game opening | Solanims `igintro` (1200). Check the handoff from the loose movie to Sol. |
| Exile and return | Both banks contain byte-identical copies of `exile` (3129). Gameanim adds `postexil` (1356). Follow the Orion to Mako checkpoint. |
| Gate | Both contain identical `hyperseq` (227). Compare `HYPER1` and directional routes. |
| Regional and faction introductions | Gameanim `borint` (960), `gsintro` (766), `mystint` (919), `vegasint` (881). Test BOR, GAL, MYS and Vegas transitions independently. |
| Docking | Gameanim `D3DOC01` (3705) |
| Bora story | Gameanim `M6BC041A` (3093), `D4BC080A` (1086), `M6BC070A` (980), `M8BC041A` (537), `D07BC10F` (2003), `D2BC090A` (1210), `D07BC10E` (1262) |
| GalSpan story | Gameanim `M7GC080A` (505), `F2GC030A` (1847), `H3GC020A` (2172), `F9GC030A` (2396), `D6GC070A` (4782) |

No separate exile, branch, ending or credits movie was found. For both endings, trace the final BC/GC missions through the result, any `M52END01` call, music change and `CREDITS.PCX` presentation. Keep `GC02WIN1/FAIL` as mission outcomes pending observation. Do not assign an ending based on a victory cue.

## E15.2 · Live timing and acceptance

1. From the same checkpoint, run retail and replacement passes. Log route, mission, trigger, scene or bank and entry, playback rate, monotonic start, audio sample position, first visible frame, each cut, last frame, audio stop, next trigger and first accepted input. Retain timing deltas and shot identifiers only after observation.
2. Keep original dialogue, music and effects on the game’s clock exactly once. Preserve initial offsets, overlaps, silence and fades. Compare each cue onset and cut against the reference at the original sample rate and frame cadence. Investigate drift at the beginning, middle and end and any change in trigger order or control return.
3. Repeat with pause/resume, focus loss, skip early, skip at a cut and skip during the tail. Check for doubled audio, stale buffers, lost cues and repeated mission events. Test opening, exile, both faction choices, gate, docking, special encounters, win/loss, both endings and credits. Record unobserved or inaccessible routes explicitly.

## E15.3 · Two pilot shots

The [offline intro study](intro-pilot.md) records the edit list, packed Blender scene and both frame 533 renders.

- **In engine.** Start with a repeatable Alpha departure or gate flyby. Identify the actual SEN call and confirm geometry reaches the [Glide wrapper](glide.md). Substitute approved meshes and materials through the isolated `Glide2x.dll` path. Retain engine camera transforms, interpolation, visibility, ship motion, event dispatch and mixer. Fall back on unknown draws. Check a slow GPU and a skipped transition.
- **Offline picture.** Rebuild one intro shot in Blender Cycles with matching camera, exposure, motion blur, frame indices and cuts. Render 2880×2160 centered in 3840×2160 per [art direction](art-direction.md). Extend scenery for a separate 16:9 review. Keep the original 15 fps timeline. For a private comparison only, mux the new picture with local original sound at unchanged rate and timestamps in a compatible container, preserving the tail. For playback prefer a picture-only replacement following the original player’s audio position. Never run both sound paths or distribute the track. Verify whether movie playback bypasses Glide before selecting a presentation hook.

Gate batch production on matching framing, transport controls, sound timing, fallback and return to gameplay in both pilots.

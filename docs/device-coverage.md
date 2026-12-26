# Device coverage and x86 budget

Refs #18, [E17.2 and E17.4](../plan/epics.md#e17). The [RTX lab](gpu.md) verified a centered 2880 × 2160 drawable on a 3840 × 2160 desktop under Wine 11 and Mesa D3D12. See [flight measurements](performance-audit.md) for timing. The other modes and injected failures below have offline coverage only.

## Reproduce the budget

Run `python -m tools.glide.budget` with a selected [x86 build](../tools/glide/build.py). The [auditor](../tools/glide/budget.py) validates the build through the [refresh generator](../tools/lab/revisions.py), prints every file length and reads the PE32 SizeOfImage field. The snapshot uses revision `17bc6b6` and build `5144759a2fa92713d8dc50d08064c155e0a539079777e68886e34b35756297f3`. The offline [tests](../tests/test_resilience.py) regenerate the packets and use the recorded DLL sizes so a private build is optional.

All figures are bytes. The wide projection keeps every centered fallback and adds nine [BAY2 rooms](../tools/glide/rooms.py). The current refresh ships BAY1 only. CAB2 here means all nine full 2880 × 2160 overlays, as defined by the [cabin packer](../tools/glide/cabin.py).

| Component | 4:3 UHD | 16:9 UHD projection |
| --- | ---: | ---: |
| Glide2x.dll on disk | 1,496,064 | 1,496,064 |
| LabArt.pack | 24,432,852 | 24,432,852 |
| SHP1 Kite | 19,573,608 | 19,573,608 |
| SHP1 Sable | 26,915,732 | 26,915,732 |
| CAB1 × 2 | 22,394,928 | 22,394,928 |
| CAB2 × 9 | 223,949,016 | 223,949,016 |
| BAY1 × 9 | 167,961,780 | 167,961,780 |
| BAY2 × 9 | 0 | 223,949,040 |
| ART1 briefings × 11 | 18,126,556 | 18,126,556 |
| SKY1 worlds × 17 | 200,147,284 | 200,147,284 |
| **Staged files** | **704,997,820** | **928,946,860** |
| DLL mapped in place of disk bytes | 2,162,688 | 2,162,688 |
| Two RGBA8 color attachments | 49,766,400 | 66,355,200 |
| Two depth attachments at four bytes per sample | 49,766,400 | 66,355,200 |
| **Budget charge** | **805,197,244** | **1,062,323,824** |
| **Remaining from 2,147,483,648** | **1,342,286,404** | **1,085,159,824** |

The test requires at least 1 GiB free under the 2 GiB x86 WoW64 assumption. It charges every packet once including headers plus both [scene layers](../tools/glide/scene.cpp) at eight bytes per pixel each, allowing padded D24 or D32. File lengths and image size are exact. Actual process address use depends on lazy loading, driver mappings, mipmaps, alignment and temporary copies. The reserve covers Space.exe, stock resources, OpenGL, upload scratch and fragmentation as a planning allowance. Measure peak virtual use and largest free block during live streaming before accepting this margin. GPU residency is a separate measurement.

## Resolution and capability matrix

The [fixture](../tests/renderer/resilience.cpp) supplies centered scissors and checks the [launch intersection](../tools/glide/launchmask.h) in bottom-origin pixels. The horizontal margins are test inputs. Only the UHD desktop has the special [presentation window](../tools/glide/presentation.h).

| Surface | Centered width | Margin per side | Launch rows, end excluded | Scene setup in fixture |
| --- | ---: | ---: | --- | --- |
| 640 × 480 | 640 | 0 | 236–244 | Accepted |
| 1920 × 1080 | 1440 | 240 | 531–549 | Accepted |
| 2560 × 1440 | 1920 | 320 | 708–732 | Accepted |
| 2880 × 2160 | 2880 | 0 | 1063–1098 | Accepted |
| 3840 × 2160 | 2880 | 480 | 1063–1098 | Full width rejected by 2880 cap, centered retry succeeds |

| Device or condition | Evidence and expected behavior |
| --- | --- |
| RTX 3090 | Live centered baseline only. Native wide flight remains subject to the [widescreen gates](widescreen-plan.md). |
| Missing shader entry, compile or link failure | Mock context declines scene staging and leaves the default back buffer available. |
| Small texture limit, zero texture name or incomplete FBO | Mock scene setup fails once per layer until release. Partial objects are freed on reset. |
| Low VRAM | Simulated missing texture storage causes RGB, cabin and plate uploads to fall back. Real memory pressure and driver recovery remain unverified. |
| Missing, malformed, CRC-damaged or truncated packet | Each disposable pack goes through its production reader. Invalid art records can be skipped individually. Restored files load on a fresh attempt. The DLL is required and invalid builds fail staging. |

Run `python -m unittest tests.test_resilience tests.test_tracker`. The harness substitutes GL calls, mesh submission and Windows flag lookup. It checks tracked object lifetimes through repeated release, resize rejection, two-layer restoration and simulated focus loss while bound. It cannot verify driver leaks, OS event delivery or frame rate.

## Remaining live gates

- Repeat on native Windows and a second GPU and driver, including a constrained or unsupported configuration. Record GPU, driver, VRAM, mode, quality and actual GL limits. Verify original geometry, menus and cockpit remain usable after individual failures.
- Exercise Alt-Tab, minimize, window changes, context loss and recreation at each mode. Check input release, clip edges, centered recovery, HUD alignment and both origins. Verify native wide coverage separately.
- Stream through docking, reload, gate travel and prolonged dense flight. Compare address-space peaks, VRAM, stalls, cadence and slow frames with the [baseline](../plan/performance.md). Repeat after final content changes before closing E17.4.

# E02 · visual slot checks · 2026-12-23 UTC

The [Sol control](sol-control.md) established the opening craft. These tests followed the same first pilot and AGT contract using the 640 × 480 Wine Direct3D setup. Each session presented a single newly generated diagnostic marker to the original program. The marker has a cyan broken frame, a magenta corner and a white diagonal. The [encoder](../tools/lab/markers.py) creates all bytes from scratch. Both image sizes passed an independent decode with Pillow 11.3.0.

| Run | Lab slot | Candidate | Observation |
| --- | --- | --- | --- |
| menu-a | loadout-a | A_ORION.PCX | Stock loadout and shipyard views |
| menu-b | loadout-b | B_ORION.PCX | Stock loadout and shipyard views |
| menu-main | loadout | ORION.PCX | Stock loadout and shipyard views |
| menu-wire | wire | WIRE_ORN.PCX | Stock shipyard wireframe and equipment image |
| menu-shield | shield | ORIOSHLD.PCX | Stock shield graphic and equipment image |

These new files were present before launch in the same directory as `space.exe` and the read-only archive. On the marker files, last access did not advance during the checks. In the wireframe run, Wine's file log showed the original program opening `tachyon.pff` and scanning the directory with a wildcard. There was no open of the staged PCX in the observed menu sequence. The appearance and file observations agree. Simply placing these images next to the executable did not work.

Two additional experiments put one synthetic [PFF3 entry](https://github.com/Novahq-net/NovaResearch/blob/6413caa5def19c0885e38f77d28454348ab54e69/Shared/PFF%20File%20Format.md) in a separate `ARTTEST.MIX` in the lab. Runs `addon-mix` and `wire-mix` retained the original loadout and shipyard respectively. The scan found the file, followed by a search for `*.asi`. An open associated with enumeration provides no evidence of asset loading. No supported art pack interface was established. Do not ship a MIX or assume that any loose file overrides a packed entry.

**Decision remains investigate.** This evidence concerns direct launch of this edition under Wine. It cannot determine universal precedence, all possible screens or native Windows launcher behavior. These runs used only original marker bytes, left the installation untouched and were discarded. Private captures remain under the session names in `.local/lab/`. No 3D hull or simulation data was changed.

## Read-only layout check

The [layout planner](../tools/lab/layout.py) describes which bytes a virtual read would need for each of the five slots. It inserts one generated image before the directory and supplies 16 bytes of corrected metadata for the table location, entry location, length and CRC. Every other range refers to its original file offset. There is no archive writer. On the installed reference, planning adds 4,841 bytes for a 256 × 256 plate or 2,481 bytes for the smaller shield plate.

[Synthetic tests](../tests/test_layout.py) check variable read lengths, partial headers, table entries, end of file, unchanged neighbors, footer preservation and malformed input. Planning reads directory data and the image dimension header only. This check does not establish that the game can display the projected plate.

## Live equipment image

**Passed for the image only.** On 2026-12-23 UTC, the local OpenGLide build drew a [newly rendered Kite 07 plate](../assets/studies/kite/r01/loadout.png) on the equipment screen of the original game. The selected item, text, marker positions, credits and controls still came from the game. The slot retained the Orion name. Several original weapon indicators did not align with the independent study. The visible design has no production approval.

| Session | Test and result |
| --- | --- |
| `plate-a` | 640 × 480. The new image appeared, reverted on request, then reappeared without restarting. |
| `plate-b` | 3840 × 2160 desktop, 2880 × 2160 viewport. Fresh pilot, same training contract, 6,000 credits. The driver reported a 780 × 1195 plate. Captured four frames each off, on and off again. Launched training with the image disabled, then enabled it in exterior view. No equipment plate appeared on the hull. |
| `plate-bad` | One pixel byte in the staged study pack changed after checksum generation. The renderer logged a failed checksum and zero ready plates. The original menu image remained usable. |

The animated markers and weapon thumbnails can vary between frames. Among the 32 opposite-state pairs, `cmp-0-off-1` and `cmp-1-on-2` matched outside the selected region. `python -m tools.lab --session plate-b compare kite cmp-0-off-1 cmp-1-on-2` counted 390,131 changed pixels inside and **zero outside**. An independent comparison excluded the 16,635 pixels that changed between same-state frames across the series. It returned the same 390,131 inside and zero outside. The control pair comparing a capture with itself returned zero inside and failed as expected. The evidence was gathered in disposable Wine sessions, never by modifying the host installation. The raw captures and reports stay local.

The [repeat procedure](../docs/glide.md#try-the-equipment-image) describes the exact opt-in path. This demonstrates a single 2D plate, with no 3D replacement or hit-region remapping.

## Mako shipyard

After [the escort](hub.md#payment-and-reload), accept Hospital Emergency, enter the hangar and select Shipyard. This route uses the first owned ship slot. `s12-yard-still` revealed two more independent interface rectangles. Both use a transparent flat draw at zero depth. A different tag, format, pixel extent or screen position keeps the original.

- The [portrait](../assets/studies/sable/r01/catalog.png) is a 490 × 375 Cycles rendering of the same high-detail Sable used for the hangar. It covers the 98 × 75 first slot, starting at (30, 60).
- The [overhead plan](../assets/studies/sable/r01/plan.png) is a 1280 × 1280 plot of the highest visible surfaces of the same GLB. It covers the 256 × 256 inset starting at (24, 165). The generating code projects the pilot and muzzle anchors and draws edges between materials or changes of surface slope. The two visible muzzle markers indicate the study's forward guns. Mount capacity comes from the original text. Other weapon variants and the third mount need review.

The isolated `rtx-sable` desktop loaded all 22 components in a full restart. In `s13-plan-off` and `s13-plan-on`, 54,817 pixels changed in the thumbnail, 366,573 in the plot and **zero elsewhere**. The mount labels, all six performance bars, right pane and credit balance matched. Go back, open Configure Ship and confirm two occupied laser slots and 7,960 credits. The corresponding `s13-weapons-pair` frames include independent animation of equipment icons. The results cover the first slot only and do not check purchasing a second ship.

Rebuild the new art from the project's bundled geometry in a fresh directory. The portrait command prints its output path. Either device can render the portrait. The recorded run used OptiX. The plotter needs NumPy and Pillow.

```powershell
python -m tools.studio render sable --token bundled --view catalog --samples 128 --device OPTIX
python -m tools.studio.plotter sable .local/sable-shipyard.png
python -m unittest tests.test_plates tests.test_plotter
```

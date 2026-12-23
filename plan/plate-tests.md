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

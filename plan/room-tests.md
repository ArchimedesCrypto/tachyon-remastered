# Alpha observation deck

[Station model](../tools/studio/concourse.py) · [Cycles setup](../tools/studio/stage.py) · [Plate](../assets/studies/rooms/r01/alpha.png) · [Interactive drawing](../tools/glide/rooms.cpp)

The set follows the composition, materials and mood of the original room at a higher resolution. Olive and gunmetal plating carries modeled seams, rivets, oil and edge wear. A star-shaped pillar with two triangular windows separates the red exit alcove from the hazy hangar passage. A dark console projects the green chart. The contract and pilot terminals share a desk with bottle racks on the right, and the menu lies over an unlit part of the deck. All geometry, finishes and drawings are project artwork. No retail textures, menus or scenes are included.

The model is laid out from image positions. [Sightline](../tools/studio/sightline.py) casts outlines in the original 640 × 480 frame onto planes in the room, so each part stays registered with the game's fixed controls. The visible corners of all nine monitors are listed in `concourse.SCREENS`. The driver repeats them in `rooms.cpp` to lean each drawing with its glass. `tests.test_rooms` compares the two lists.

## Rebuild

Prepare Barlow Semi Condensed with the [local renderer build](../docs/glide.md). The first command makes a quick review copy. The second produces the 2880 × 2160 plate. Substitute `CPU` on machines without OptiX.

```powershell
python -m tools.studio room alpha --device OPTIX --width 960 --samples 8
python -m tools.studio room alpha --device OPTIX
```

Every run gets its own directory under `.local/studio/station/alpha` with a render log, editable Blender project and PNG. The empty monitor faces in the still are intentional. The renderer draws nine live displays in the running window. The camera uses the same 4:3 frame as the centered desktop view.

Keep the last good plate in version control. Validate changes with `python -m unittest tests.test_rooms tests.test_renderer` before the [visual refresh](../docs/play.md). A `BAY1` packet contains the room number, dimensions, CRC and exactly 18,662,400 RGB bytes. The driver checks the expected slot, size, checksum and upload before covering the original. The lab transfers the packet privately as `LabRoom1.pack`. A clean start tolerates missing or unusable art. A refresh requires all components and rolls back a failed transfer.

## Live checks

Use the local Alpha pilot from [Hospital Emergency](hospital.md). In `rtx-orbit` checkpoint 2 is between jobs. Checkpoint 3 has accepted Ring Training Course. Preserve both to test contract availability. On a 3840 × 2160 display, one logical pixel spans 4.5 display pixels. Add 480 to the scaled horizontal coordinate for the left margin. The viewer already performs this conversion.

| Action | Station | Logical x, y | Shortcut | Between jobs |
| --- | --- | --- | --- | --- |
| Job Board | Contracts terminal | 509, 356 | J | Available |
| TNS News | Information kiosk | 93, 228 | N | Available |
| Galactic Map | Chart | 292, 211 | M | Available |
| Personnel File | Pilot terminal | 595, 369 | P | Available |
| Hangar | Right door | 493, 233 | H | Absent |
| Options | Information kiosk | 32, 224 | O | Available |
| Exit Game | Left door | 159, 239 | X | Available |

The driver leaves the first five background tiles in place. It covers them only on the sixth expected draw with a valid room packet. The exact match includes material, region, blend state, flat color and opacity. The five animated displays and seven controls each have eight game-supplied phases. The separate light above the flight lock is translucent. Its measured opacity is 200/255. Fades and other layouts pass through.

The game supplies the pointer location, menu text, shortcut underlines and availability. The font renderer resolves individual cells on five identified sheets. It retains unknown or mixed batches. The room never sends input or changes a pilot. To compare, leave the pointer over the chart and use **Ctrl+R** twice. Confirm that the same entry is active before and after each switch.

### Observations

These runs used the earlier version of the set and its overlay. Control regions, phases and menu cells are unchanged. The current set has passed the offline checks and a scripted replay of its draw calls, but not a session in the game.

- An active contract restored the Hangar row. The door opened the Mako berth in `aid1-bay`. The H shortcut also led to a launch in `key1-launch`. Between jobs the same door had no active pointer and the menu omitted Hangar. The J shortcut opened the board (`od6-j`). Selecting the Ring Training Course image and accepting opened the hangar and preserved the credit balance.
- The between-jobs comparison (`od6-room`) used a stationary pointer over the chart. Both presentations highlighted Galactic Map. Moving to all seven locations gave six active targets plus the inactive hangar. In stationary views, the game supplied 65 menu cells between contracts and 72 after acceptance.
- Initially 59 of 3,360 frames missed a control while the pointer moved. Repeated passes revealed six intermediate frames per control. After ordering these by the game's own transitions and drawing the focus amount in both directions, `od8` registered 4,560 complete frames, 22,800 instrument draws, 328,320 accepted menu cells, zero rejected cells and 4,560 pointers. The sample included four sweeps across the deck.
- This covers the Alpha room, its terminal illumination and menu. Target pages, other bases, localized strings, clipped cursor states and unrelated UI are separate tests. Keep the original graphics available while reviewing placement and usability.

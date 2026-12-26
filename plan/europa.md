# Europa departures

[Blender set](../tools/studio/europa.py) · [Lighting](../tools/studio/stage.py) · [Finished background](../assets/studies/rooms/r01/europa.png) · [Control detection](../tools/glide/deck.h) · [Display artwork](../tools/glide/rooms.cpp)

This Sol hangar deck follows the original room's composition and lighting at a higher resolution. Weathered white steel surrounds a slate floor with striped, lit pits. The trapezoidal door on the far wall leads to a flight. The red hatch at the foot of the left buttress returns to the title screen. A brushed podium wrapped in gold foil carries the chart, pilot and contract terminals below a suspended pod of three monitors. The strip windows show only stars. The fixed set, hardware, markings and lighting use project artwork. The game supplies state, available commands, focus, hotkeys and pointer position.

## Rebuild the station

Use the [studio setup](../docs/art-workflow.md) and the [local Barlow build](../docs/glide.md). Use CPU in place of OPTIX on machines without a compatible graphics card.

```powershell
python -m tools.studio room europa --device OPTIX --width 960 --samples 8
python -m tools.studio room europa --device OPTIX
python -m unittest tests.test_rooms tests.test_renderer
```

The first run is for composition. The second produces a 2880 × 2160 RGB still with 192 samples and a separate editable Blender project in `.local/studio/station/europa`. Each run has its own directory. The eight glass faces stay empty in the still. The keypad and dial post have modeled keys. The renderer only adds small lights over them. The visible, canted corners are listed in `europa.LENSES` and repeated in `rooms.cpp`. The live renderer fills them after recognizing the wall. To try a reviewed background, keep the last good plate in Git, place the full-size image at `assets/studies/rooms/r01/europa.png`, run the tests and use the [art refresh](../docs/play.md). The file travels as `LabRoom3.pack` with an independent checksum. The older Alpha room and star chart retain slots 1 and 2.

## Live controls

Positions below are in the original 640 × 480 coordinate space. Each logical pixel spans 4.5 pixels of the 2880 × 2160 frame. Add 480 physical pixels to X on the 3840-wide centered display. The pilot uses the game’s normal clicking and keyboard behavior.

| Destination | Physical control | Test position | Menu row center |
| --- | --- | --- | --- |
| Job Board | Right console | 398, 326 | 18 |
| TNS News | Left overhead display | 292, 51 | 38 |
| Galactic Map | Navigation terminal | 269, 245 | 58 |
| Personnel File | Lower console | 218, 384 | 78 |
| Hangar | Trapezoidal blast door | 217, 175 | 98 |
| Options | Right overhead display | 412, 58 | 138 |
| Exit Game | Red hatch | 84, 200 | 158 |

The background needs six distinct tiles in sequence. A mixed Alpha and Europa sequence cannot select either room. Each of the seven controls has eight ordered phases from idle to focused. Five ambient displays run independently with 7, 7, 7, 3 and 4 phases. The guidance instrument on the far right sits below the menu and accepts no input. A focused door brightens its own lamp and shows a small label.

The game puts the Sol menu in the upper right. The type uses the same Barlow pages as [Alpha](room-tests.md). The renderer normalizes validation bounds by 461 horizontal and −300 vertical logical pixels. All glyphs, underlines and pointer coordinates remain at their game positions. Unknown pages and unknown letter batches retain their original draws.

## Station checks

The recorded runs below used the earlier circular-lock set and its overlay. Control regions, phases and menu cells are unchanged. The current set has passed the offline checks and a scripted replay of its draw calls, but not a session in the game.

- In `eu1` the game sent 72 menu cells per frame. All 17,280 cells in an initial 240-frame sample failed a position test for the lower-left Alpha directory. The original letters remained visible.
- In `eu2` all 51,840 cells passed across 720 frames. Hovering the physical controls and the directory gave six complete transitions per door and 22 per interactive display. The transitions resolved a unique ordering of the eight states on each control. Temporary per-step diagnostics were removed.
- The `eu3` playback build used SHA-256 `8ef5d2db3039f5aa031e53c9d487dd815b0d2aa85592a4e17dd8667c0bbef088`. It covered two passes over the seven physical controls and two over the corresponding menu entries. Switching art off and back on in place preserved the highlighted map (`eu3-suite`) and flight lock (`eu3-lock`). At the 2,160-frame report the deck had drawn 10,800 ambient instruments, 2,160 menus, 155,520 converted cells, zero rejected cells and 2,160 pointers. After page transitions the 2,400-frame report had 2,391 menus and pointers. Nine room frames lacked the directory and pointer. No claim of full transition coverage is made.
- `eu3-map` showed Europa as the current location and Luna as the destination. The map registered 240 complete frames with ten systems and two rings per frame. All 30,178 observed text cells passed. No destination was changed.
- `eu3-file` preserved the [preflight checkpoint](sol-training.md#security-breach-retry-and-loadout) with the Orion, 28 kills, two jobs, 2,871 laser shots, 1,310 hits, no missile activity, no courses and 3,600 credits. Selecting Trade Goods in Inventory displayed the cargo description. TNS News opened with the scrolling headline and story list.
- The run opened the six option pages for game settings, details, renderer performance, audio, controls and input remapping without editing a setting. The job board offered the current Security Breach contract at 4,200. The circular lock opened the Orion berth. The lift returned to the title screen during the earlier driver changes.
- Configure Ship still showed the two laser slots and 12 and 8 rounds. Both the Weapons and Systems tabs opened. The Shipyard permitted inspection of the owned Pegasus and Orion, followed by a return to the Orion berth. No equipment or ship was purchased or sold.

These checks cover one Sol checkpoint with a current job, English text and menu links enabled. The station does not replace the graphics of every downstream page. Other locations, languages, link preferences, partial transitions and the states between jobs need their own checks. Private captures remain outside Git.

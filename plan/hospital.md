# Hospital Emergency

The local campaign test starts at Alpha, after [Hub Escort](hub.md). The pilot has 7,960 credits, two mounted Glint Light Lasers and a Lead Target Assistant. Take Hospital Emergency from the job board without hiring a wingman. Save separately before launch. The test used `rtx-orbit` checkpoint 1, a copy of `rtx-sable` checkpoint 3. The exterior and cockpit study ran at 2880 × 2160 on a 3840 × 2160 desktop.

## Flight and subsystem targeting

Fly via Star Patrol Farpost to Scrap Yards. Select Blackwell, a neutral ship, and approach from astern. Leave room for braking. The initial instruction to clear the asteroid path changed to disabling the powerplant as the test pilot approached the rocks. Wait for this change. The semicolon and apostrophe were hard to read at a reduced size. Both are visible in the full-resolution frame but remain dimmer than the new letters. The replay in `rtx-aid` confirmed that both 2 × 12 source cells were still drawn by the original renderer with the art on and off (`aid1-prompt`).

The first change brightened the semicolon but missed the apostrophe. Its draw also included spaces. After the change in `762b67e`, a third pilot from the same checkpoint reached Blackwell in `rtx-hint`. Switch the artwork off and back on while paused. The paired 3840 × 2160 views (`hint-compare`) show both key symbols using the same bright type as the instruction. The renderer keeps the two-pixel cells, their horizontal positions and the common baseline. The game's bindings are unchanged.

With Blackwell selected, cycle through the subsystems. The first selection showed the shield generator, the second the powerplant. The name was visible in the target panel and over the selected part near the upper rear of the vessel (`ob4-engine`). Match speed, line up the sight and fire both banks. In this run the range was 3.20 at the final hit. Cease fire as soon as the powerplant fails. The display changed to an open channel (`ob4-direct`), then a completed contract with two jumps remaining (`ob4-save`). No additional kill was recorded.

Return via Farpost. The game stopped the Mako facing a station mast and rejected autopilot twice. A short check immediately after pressing A recorded **Path to gate blocked** (`ob4-route`). Turning upward and flying clear for about nine seconds made autopilot available. At Alpha the objective changed to docking. Dock and let the debrief play.

## Payment and recovery

| Pilot field | Departure | Debrief | After restart |
| --- | ---: | ---: | ---: |
| Credits | 7,960 | 18,985 | 18,985 |
| Completed jobs | 5 | 6 | 6 |
| Enemy kills | 46 | 46 | 46 |
| Laser shots | 4,634 | 4,764 | 4,764 |
| Laser hits | 1,466 | 1,552 | 1,552 |
| Missile shots | 24 | 24 | 24 |
| Missile hits | 18 | 18 | 18 |
| Courses completed | 0 | 0 | 0 |

The debrief (`ob4-report`) awarded 11,025 credits and announced Lock-On Warning hardware. Exit through the title screen before retaining checkpoint 2, which has no new job accepted. Reopen after a full art refresh. The test replaced 23 lab components including the driver and room packet. All 536,410 pixels of the statistics panel agreed between `ob4-ledger` and `od1-reload`. The ship preview rotated and the pointer moved. Both screens identified the Mako. After selecting Ring Training Course in the reopened game, Configure Ship listed Lock On Warning for 3,650 credits (`od6-config`). No purchase was needed to verify the unlock.

The job board showed The Blockade, GalSpan Escort and Ring Training Course. Hospital Emergency had disappeared. The before and after screenshots (`ob4-board` and `od1-board`) were byte-identical. This test covers completion, payout and persistence with an updated renderer. Dialogue timing, the corresponding run without new graphics and other branches still need comparison. Keep pilot data and captures private.

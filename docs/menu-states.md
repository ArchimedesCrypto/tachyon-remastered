# Menu states and input at 4K

[E13.1, E13.3 and E13.4](../plan/epics.md#e13) · [Screen inventory](ui-screens.md) · [Static audit](../tools/glide/ui_audit.py) · [Tests](../tests/test_menu_states.py)

## Evidence and limits

This is an offline route and geometry audit for Steam build 19321. The game owns input, focus, availability, scroll offsets, strings, transactions and progression. **A drawn rectangle is a target for testing. Only a live probe can establish its clickable subset.** The [coordinate appendix](#coordinate-appendix) gives the visible bounds at all three sizes. Native means that no dedicated geometry was identified in these overlays. For native controls the hit edges, text limit and scroll range remain unknown unless a measurement is given below.

Read-only [directory](../tachyon/archive.py) inspection found these six MNU resources. The five compiled files have CBIN headers. Their lengths and companion text identify candidate workflows, without resolving callback order or the exact split between the two common files. No archive is needed for the automated checks.

| File | Bytes | Evidence and route to test |
|---|---:|---|
| TACHYON.MNU | 68,809 | Common UI candidate. Trace title, pilots, station entry, settings and dialogs alongside SPACE. |
| SPACE.MNU | 77,759 | Common UI candidate. SPACEMNU.BIN covers player slots, game options and multiplayer. Check flight dialogs separately. |
| NEUTRAL.MNU | 19,674 | Green Sol / Hub station family. Check both room layouts and Vegas. |
| BORA.MNU | 19,782 | Amber station family. Check HQ and dispatch. |
| GALSPAN.MNU | 19,733 | Violet station family. Check HQ and dispatch. |
| MAP.MNU | 4,632 | Text definition for a violet map, reset and exit callbacks, hover in/out, cursor variants and status fields. |

Keys in the tables are **mnemonics** derived from the marked letter in BASE0, SPACEMNU and MAP text resources. They are local to the visible action. They provide test inputs, not proof of dispatch. Repeated letters can serve different dialogs. Recorded actions link to lab evidence. The maximum observed resource line lengths before substitution and layout were 237 bytes in BASE0, 322 in SPACEMNU and 21 in MAP, including markup and internal line breaks. These are stress cases, not edit limits.

### Starbase margins at 16:9

In 0154530 the side glass depended on the center artwork being replaced. The [driver](../tools/glide/extension.py) gates those replacements on texture, W-buffer and blend state. The panel checks also require zero vertex depth and exact geometry. Most sheets need six ordered tiles at full intensity, and the map waits for seven clouds. A native page can therefore draw successfully without ever calling `terminal::wings`. Before swap, `rooms::present` clears both unclaimed margins to black. The moving hangar has a second failure path. A 3D pass can claim `widePlate` before the return button arrives, suppressing both the old hangar check and the stale-margin clear even if the scene stops at the safe edge.

[Material submission](../tools/glide/materials.cpp) observes textured batches before the optional survey and replacement checks. On a5129b8 this covered hangar, news, board, map and options. The installed DLL matched all 133 renderer inputs in the build record. Widescreen, art and the Europa wide pack were present. Both margins were still black on Europa's control room, shipyard and loadout. The log showed a 3840×2160 scene and a 1920×1080 presentation with no completed deck replacement. A separate native 4K Alpha run did log a completed deck. These runs differ in room and pilot as well as output size.

Two gaps in that fallback are reproducible. Earlier Europa material surveys put the 140×29 NAV3 buttons at x498–638, y392 and 428, with an extra row at y356 on loadout. The old x500 or x514 check with ±1 tolerance missed both screens if the first tile was unavailable. Europa's wall and mirrored directory had no independent recognition at all. A separate failure occurs if a preview clears early glass while `widePlate` remains set. The merged run had no per-batch survey, so the exact sequence of misses, clears and bindings in those frames remains unknown.

[Room presentation](../tools/glide/rooms.cpp) recognizes the second top tile, the flat NAV3 rows, and Europa's wall or mirrored directory. Without material keys the directory needs both a top-left tile and a 256×180 quad at (384,0). Matching only authorizes side glass. The original controls, overlays, mouse transform and successful room artwork stay intact. After placement and Glide clears, the pass writes only the two 480-pixel margins to the same attachment the resolve reads, or to the native back buffer. The scaled blit reduces each margin to 240 pixels. Observations expire at swap and context release.

The first 32 changes of menu evidence can emit `Menu margins` in the driver log. Check the signature, paint decision, incoming draw framebuffer, presentation target (zero for native), earlier wide pass, flight flag and fade. The [x86 WGL fixture](../tests/test_widescreen_subscreens.py) reads both display sizes before swap, including cache misses, an unrelated draw framebuffer, late clears, full fades, negative cases and center-edge sentinels. It does not establish live game input or a Steam visual pass.

### Coordinate and interaction conventions

Use logical edges `left,top,right,bottom` with the upper left at zero. Treat right and bottom as exclusive. [Layout](../tools/glide/layout.h) scales both axes by 4.5. At 2880×2160 the viewport spans x 0–2880. At 3840×2160 add 480 to both x edges, giving x 480–3360. Y always spans 0–2160. Keep fractional edges until rasterization. For a physical mouse position inside the viewport subtract the horizontal inset, divide both axes by 4.5 and floor. Reject both side margins. For the center of logical pixel x use inset + 4.5 × (x + 0.5).

The [opening route](compatibility-lab.md#repeat-the-opening) supplies individual working points. These are projected coordinates of the indicated logical positions. Return confirms the typed pilot name and Escape skips the opening sequence.

| Action | Logical | 2880 | 3840 |
|---|---|---|---|
| Enter single player | 325,209 | 1462.5,940.5 | 1942.5,940.5 |
| First empty pilot | 300,65 | 1350,292.5 | 1830,292.5 |
| Proceed after naming | 238,365 | 1071,1642.5 | 1551,1642.5 |
| Europa Job Board | 581,19 | 2614.5,85.5 | 3094.5,85.5 |
| First offer portrait | 396,105 | 1782,472.5 | 2262,472.5 |
| Accept | 160,400 | 720,1800 | 1200,1800 |
| Configure Ship | 65,439 | 292.5,1975.5 | 772.5,1975.5 |
| Launch from configuration | 564,371 | 2538,1669.5 | 3018,1669.5 |
| Back to Hangar | 562,409 | 2529,1840.5 | 3009,1840.5 |
| Hangar to Shipyard | 322,439 | 1449,1975.5 | 1929,1975.5 |

For every state compare idle, pointer entry, held press, release inside, drag outside and release, keyboard activation, disabled and restored. A selected item must survive hovering another. Compare cursor, underline, tooltip delay, click sound and destination. Check absent actions separately from dim ones. MAP describes four strip cells in normal, lit, activated and disabled order. [Navigation faces](../tools/glide/map_keys.h) only recognize the first three per control per theme. [Terminal drawing](../tools/glide/terminal.h) lights the edge and shifts a pressed key down 0.7 logical pixels. Unknown or disabled art stays native. Nothing here enables a disabled command.

## Title, pilots and options

[Front-end renderer](../tools/glide/frontend_screens.cpp) and [sheet order](../tools/glide/frontend_keys.h) cover Wait, Splash, Credits, two casino compositions and ten network compositions. These are offline signatures. Check actual driver activation independently. The wait plate and logo do not establish the title's buttons.

| State | Route and candidate keys | Geometry, limits and outstanding probes |
|---|---|---|
| Wait / splash → title | Finish or skip intro → S single player, M multiplayer, O options, C credits or X exit | Full frame. Splash has a left panel through x371. Native title buttons. Verify skip, timeout, back and exit confirmation. |
| New Pilot | Empty slot → type → Return → A accept or P play → intro → room | Opening points above. Check blank, duplicate, maximum name, cancel, focus and first/last slots. |
| Load Pilot / save | Occupied slot → P play → current checkpoint or new game. E edit, C copy, A paste, D delete where offered → Y/N confirmation | Native slot sheets. Verify full list, overwrite, cancel, delete, save timing and reload after restart on disposable profiles. Manual in-flight save remains unconfirmed. |
| Options / Settings | O → S game settings, D details, P performance, G gamma → B back | Native front end. Compare with station tabs below. Verify defaults, difficulty, text links, persistence and return to caller. |
| Controls | C controllers → I input remap → capture or cancel → settings | Native devices and binding list. Check missing joystick, axis limits, duplicate keys, scrolling through last binding and restored defaults. |
| Audio / Video | A audio, V voice, D details, P performance, G gamma | Native sliders. Check each endpoint, mute, unavailable devices and rollback. FRONT setup also lists device and resolution choices. Verify launcher versus in-game ownership. |
| Credits | C → roll → end or skip → title | Two framed 254×160 areas starting at y78 and 257. Native timing and clipping. Check longest name, final line and skip. |

## Station control rooms and Star Chart

[Rooms](../tools/glide/rooms.cpp) use [deck region keys](../tools/glide/deck.h). The Star Chart artwork occupies slot 2 between Alpha (1) and Europa (3). Slots 4–9 are GalSpan HQ, Bora HQ, Vegas, Bora Dispatch, GalSpan Dispatch and Quarantine (Quarry). Test the two alternate district/crane plates independently. They have no additional registered layouts.

All eight rooms share seven physical routes. Board J, News N, Chart M, File P, Hangar H, Options O and Transit X (exit) map to directory centers y318, 338, 358, 378, 398, 438 and 458 respectively. Subtract 300 for upper directories. Text spans x10–169, plus 461 on the right, in 16-high cells with 20 pitch. Leave the y418 gap free. The 256×180 directory may appear at either edge for slots 4–9. Verify the extra S slot-machine command at Vegas separately. Eight animation phases describe idle through focus. They do not encode eligibility.

- [Alpha](../plan/room-tests.md) uses the lower left. J opened the board. Between contracts the H row disappeared and the door lost its active pointer. With a contract the door led to the berth.
- [Europa](../plan/europa.md) uses the upper right. Both the physical controls and rows have focus evidence. Confirm exit to title and the same room, pilot and job after returning.
- Both HQs, both dispatch rooms, Vegas and Quarantine require all seven physical and text routes, keyboard equivalence and return checks. Match the actual faction sheet after entering a terminal. The room lighting alone cannot select a theme.
- Hangar → C configure, Y shipyard, I inventory, W wingmen where available, R control room or L launch → loading → flight → dock, abort or complete → debrief or berth. Confirm each gate with and without an assignment. Loading plates are native, with no known scroll or click target.

## Ten station pages in each theme

Each row applies to **Green Sol/Hub, Bora Amber and GalSpan Violet**. The [inventory](ui-screens.md#station-terminals-by-theme) maps all 30 plates. [Job Board](../tools/glide/job_board.cpp) and [map](../tools/glide/map_ui.cpp) handle the first two rows. [Terminal screens](../tools/glide/terminal_screens.cpp) handle the other eight in [three blocks of eight](../tools/glide/terminal_keys.h). Each waits for six ordered tiles. The latter eight paint surrounds and known navigation faces. Dynamic actions, scroll widgets, text and disabled variants remain game-controlled. NAV4 primary measures 208×29. NAV3 return measures 140×29 and can reach x654. No fixed origin is enforced for those eight pages.

| State | Selection → action and return | Visible limits and E13.4 cases |
|---|---|---|
| Job Board | Portrait → A accept / C continue / D decline where shown → hangar or B back | Three rows. Plain, selected and hover borders differ. The opening text beside the portrait did not enable acceptance. Test selected offer offscreen, no job and locked actions. |
| Galactic Map / Star Chart | Hover sector → choose destination → D default or B back | Chart x19–620, y32–413. Dynamic sectors, links and zoom. Check all seven regions, invalid routes, reset and persistence. |
| Shipyard | Five ship previews → S select, P purchase → confirm or B back | Previews 96×73. Model 335×260. Detail rail y163–333. Check unaffordable, owned and unavailable ships, balance and equipment after purchase. |
| Inventory | Category → item → P purchase, S sell or buy back → B back | Left rail y61–264, item rail y44–264. Six 88-square cells and five lower cells. Check empty/full cargo, quantity limits and long descriptions. |
| Loadout / Configure Ship | W weapons, S systems, H hardware or C CPU → fit/remove, P purchase, E sell where shown → H hangar or L launch | Mirrored side rails y65–322 and detail rail y376–457. Check incompatible mounts, power, empty slots and long item names. |
| Personnel File | P → view stats / journal → B back | Portrait 256 square, lower display 346×140. No fixed scroll rail. Test high totals, current employer, long names and journal controls if present. |
| TNS News | N → headline or story → full text → B back | Image 290×184. Left rail y305–465, story y127–396. Verify ticker wrap, last story and independent scroll. |
| Wingmen | W → candidate → H hire or release → B back | Candidate rail y82–223, list between x332 and 621. Verify unavailable jobs, fee split, release, persistence and no eligible pilot. |
| Options | O → settings tabs above → apply/default/back | Six 191×33 tabs at x25, y89 + 53i for i=0…5. Right area x216–632, y21–423. Do not assume eight labels fit six simultaneous tabs. |
| Debriefing | Result → review pay / wingman cut → continue, replay or back | Rail y42–235. Image 256×161. Two lower readouts y345–464. Verify failure, success, retry and single credit award after reload. |

[Board controls](../tools/glide/job_board.h) have separate list and detail arrows and nine-column thumbs. The list track spans y70–394 and briefing y257–363. [Text bounds](../tools/glide/glyphs.h) allow briefing x34–299 at 12 pitch from y240 through y360, card copy x474–604, card titles x339–468 and action text x66–274 or x500–640. Check selection after holding each arrow to the end and returning to the first row. [Recorded trials](../plan/contracts.md) distinguish a hover from a selection by checking the title after a 240 ms hold.

[Map trials](../plan/chart-tests.md) cover the green station route. Seven distinct clouds must follow the sheet before activation. Marker sprites are 16×16 within x11–628 and y24–421. The highlighted point moves. The footer has four lines at y420, 432, 444 and 456. Region headings may reach 28 high and 28 wide per cell, with a 34-wide W exception. The fixed title fits x102–195. Test zoom, long sector contents, edge cursors and the clipped return key. The separate MAP_BKGD signature also selects violet.

## Vegas slot machine

Vegas → S slot machine → B bet, M max, S spin → animation → payout or loss → repeat or C cash out. P alternates between payouts and play where shown. Both Cabinet and Face use [casino drawing](../tools/glide/frontend_screens.cpp). Cabinet reels begin at x140, 268, 396 and y137. Face reels begin at x94, 222, 350 and y146. Both use 105×243 frames. The smaller right counters have 102×23 each. These are display bounds. Button masks and odds scrolling are native. Verify insufficient credit, double press while spinning, final payline, counter overflow, cash out and balance on return. Confirm which route uses each composition.

## Flight, pause, map and F12

| State | Input → result | Region and limits |
|---|---|---|
| Flight / pause | [Pause](play.md) → frozen simulation, resume → flight | No dedicated pause layout here. Verify pause versus exit, focus loss, remapped keys and return from subviews. |
| Exit prompt | Escape → [N resumes or Y returns to hangar](../plan/instruments.md#live-f12-key-chart) | Tab 200,70,308,88. Body 200,88,440,170. Message x210–430 on three 12-high lines. Decision ink x304–336 at y146. Mouse activation unknown. |
| Flight map | Check active binding in F12 → route → R revert or X exit → flight | MAP anchors (404,437) and (584,437) match the centers of the map keys within half a row pixel. The exit strip extends 14 past x640. Verify destination changes and actual opening key. Station M cannot be assumed in flight. |
| F12 key chart | F12 in cockpit or exterior → Up/Down → Escape returns to previous camera | [Chart](../tools/glide/keychart.h) tab 120,20,240,43 and body 120,43,530,447. Text x128–522, binding column from x346. Thirty 12-high rows y66–414. Guide y427. Verify first/last page, maximum binding text and changed bindings. |

[Recorded F12 tests](../plan/instruments.md#live-f12-key-chart) include scrolling and pausing. The chart and exit prompt match six title and nine body pieces before the [lettering pass](../tools/glide/lettering.cpp) accepts their text. These windows are independent of the station map.

## Multiplayer

All routes below need runtime evidence. The [network layouts](../tools/glide/frontend_screens.cpp) supply frames and insets. Names refer to the [screen enum](../tools/glide/frontend_keys.h). Confirm actual order, each enabled state and where B back, C cancel and X exit land. Check empty and full lists, held scroll, stale selections, keyboard focus, long addresses, callsigns, passwords, chat and error wrapping. Keep tests on a controlled local session.

| State | Expected branch to exercise | Bounds or limit to probe |
|---|---|---|
| Connect | M → L LAN/IPX or N service → search/login or cancel | Main 489×369 and status 251×24. Check timeout and retry. |
| Watermark / Lobby | Connect → waiting room → list, host or leave | Ten visible edge tabs y48–327, pitch 31. Lobby frame x3–636, y48–431, divider x621. |
| List | S search → choose session → J join or H host | Left area x13–350, y59–369. Two 294×24 fields. Check no sessions, full, disappearing and password-protected sessions. |
| Login | Enter credentials or callsign → continue, reject or cancel | Right panel x312–640, y44–212, inset 129 square. Ten edge tabs y43–322. Test edit focus and rejected login. |
| IPX | LAN → refresh → select → J join or H host | x7–633, y48–431. Verify return from failed discovery and distinguish the Lobby frame. |
| Host / HostAlt | H → protocol, server mode, name, password, player limit → O options → mode | Left area ends y421, right list y199–363. Alternate inset 613×362. Test serve-only, invalid settings and launch cancellation. |
| Base Wars | W → side preference, ship and rules → P play / L launch | Tab x324–466 and two 291×103 panels. Test team capacity, tech restrictions, purchase and readiness. |
| Deathmatch / Arena | A → arena rules, ship and limits → P play / L launch | Tab x477–619, list x465–625, y87–399. Check map cycle, score/time limits, start, disconnect and return. Verify the Arena label against the Deathmatch sheet. |

## Audit and remaining live checks

Run `python -m tools.glide.ui_audit --rects` and `python -m unittest tests.test_menu_states tests.test_tracker`. The parser reads the current initializer, loop and draw-call forms. Review its coverage when those forms change. It checks 54 six-tile signatures (8 rooms, 3 boards, 4 maps, 24 terminals, 15 front-end/MP). **Zero conflicting tiles** across 324 positions and 322 distinct values. Lobby and IPX deliberately share top and bottom center art. Their first tiles and full sequences differ. New duplicates fail. This counts backdrop tiles only.

Of 292 rectangle instances, 36 extend past a logical edge before clipping. These include decorative frames, glass, edge tabs and the map return. Only the enumerated raw bounds receive clipping. All visible rectangles have positive area inside both safe areas. This says nothing about invisible parts receiving clicks. The appendix omits repeated layers, decorative glass and individual chart-window slices. The command lists all of them.

[Station palettes](../tools/glide/station.h) compare ink and hot against bed. [Terminal palettes](../tools/glide/terminal.h) compare normal board text and hot against the worst of edge, field and the blended center. WCAG relative luminance uses linearized sRGB and (lighter + 0.05)/(darker + 0.05), with a 4.5 minimum for each foreground. Values below are normal / hot. The GalSpan room uses cyan while the terminal uses violet.

| Family | Room | Terminal |
|---|---|---|
| Green | 12.23 / 17.48 | 9.19 / 9.91 |
| Bora Amber | 9.26 / 15.35 | 12.62 / 9.61 |
| GalSpan Violet | 9.11 / 17.35 | 12.43 / 7.34 |

Vegas, GalSpan Dispatch and Quarantine also pass the room check. Verify actual compositing over bright backdrops, hover fills, disabled text, shadows and thin strokes in captures. Palette ratios alone do not establish rendered contrast or distinguish focus from selection.

[Barlow generator](../tools/glide/typeface.py) uses 16×8 cells of 64 square on a 1024×512 mask. ASCII 32 advances without ink. Codes 33–126 cover all printable station punctuation including apostrophe, brackets, angled arrows, underscore and percent. The sampler expands by one texel. Minimum measured clearance was **5 px** with the pinned font, above the two-pixel guard. Supply `--font-dir` pointing to the verified font directory to repeat rasterization with Pillow. Without a cache the tool checks code and mappings only. The front-end copyright symbol is outside ASCII. Preserve native handling for unsupported cells. Retail page recognition is narrower than atlas coverage.

Caption width compresses horizontally to the supplied span. Door captions have 60 logical pixels. Live text batches stop at 192 quads (384 triangles), with invalid batches kept native. This is a renderer limit, not a maximum pilot or mission name. For each scrollable panel test zero, one, exactly full and one extra row, first and last offsets, held arrows at both stops, and selection after scrolling away. For each editable field probe the last accepted character, one more, cancel, save and reload. Record the measured engine limits separately from visible widths.

**E13.4 remains open.** Repeat every route above in stock and replacement modes at 640, 2880 and 3840 widths with the same disposable checkpoint. Probe the center, each edge and one pixel outside, including side margins. Compare text links on/off, mouse versus mnemonic, focus after modal cancellation and restoration after Ctrl+R. Record actual source and destination, first and last active pixel, key, eligibility, scroll position, credits, ship, inventory, wingman, job and save delta. Prioritize all untraced CBIN dialogs, the six offline rooms, faction variants, casino and network branches. Existing green-room, board, map and F12 samples cover particular paths only.

## Coordinate appendix

Visible logical and physical edge tuples from the audit. Room regions are control-strip bounds. The remaining rows cover fixed navigation draws, board cards and panes. Match the shared lobby and settings rows to the state descriptions above. Position denotes the image inside a board row. Dynamic markers, native text buttons and invisible click masks require the live probes.

| Region | 640×480 | 2880×2160 | 3840×2160 |
|---|---|---|---|
| alpha/Hangar | 411,188,574,285 | 1849.5,846,2583,1282.5 | 2329.5,846,3063,1282.5 |
| alpha/Transit | 61,174,206,294 | 274.5,783,927,1323 | 754.5,783,1407,1323 |
| alpha/File | 555,327,640,413 | 2497.5,1471.5,2880,1858.5 | 2977.5,1471.5,3360,1858.5 |
| alpha/Options | 0,199,65,256 | 0,895.5,292.5,1152 | 480,895.5,772.5,1152 |
| alpha/News | 70,202,114,250 | 315,909,513,1125 | 795,909,993,1125 |
| alpha/Chart | 223,153,365,281 | 1003.5,688.5,1642.5,1264.5 | 1483.5,688.5,2122.5,1264.5 |
| alpha/Board | 466,320,551,398 | 2097,1440,2479.5,1791 | 2577,1440,2959.5,1791 |
| europa/Hangar | 118,121,318,224 | 531,544.5,1431,1008 | 1011,544.5,1911,1008 |
| europa/Transit | 39,156,158,303 | 175.5,702,711,1363.5 | 655.5,702,1191,1363.5 |
| europa/File | 164,326,270,442 | 738,1467,1215,1989 | 1218,1467,1695,1989 |
| europa/Options | 385,31,435,85 | 1732.5,139.5,1957.5,382.5 | 2212.5,139.5,2437.5,382.5 |
| europa/News | 262,19,322,82 | 1179,85.5,1449,369 | 1659,85.5,1929,369 |
| europa/Chart | 222,209,318,281 | 999,940.5,1431,1264.5 | 1479,940.5,1911,1264.5 |
| europa/Board | 353,285,444,370 | 1588.5,1282.5,1998,1665 | 2068.5,1282.5,2478,1665 |
| galspan/Hangar | 162,212,296,402 | 729,954,1332,1809 | 1209,954,1812,1809 |
| galspan/Transit | 324,223,442,317 | 1458,1003.5,1989,1426.5 | 1938,1003.5,2469,1426.5 |
| galspan/File | 44,287,120,357 | 198,1291.5,540,1606.5 | 678,1291.5,1020,1606.5 |
| galspan/Options | 140,250,170,360 | 630,1125,765,1620 | 1110,1125,1245,1620 |
| galspan/News | 404,17,457,90 | 1818,76.5,2056.5,405 | 2298,76.5,2536.5,405 |
| galspan/Chart | 438,285,520,351 | 1971,1282.5,2340,1579.5 | 2451,1282.5,2820,1579.5 |
| galspan/Board | 419,355,504,418 | 1885.5,1597.5,2268,1881 | 2365.5,1597.5,2748,1881 |
| bora/Hangar | 544,193,640,282 | 2448,868.5,2880,1269 | 2928,868.5,3360,1269 |
| bora/Transit | 0,196,77,288 | 0,882,346.5,1296 | 480,882,826.5,1296 |
| bora/File | 197,223,258,278 | 886.5,1003.5,1161,1251 | 1366.5,1003.5,1641,1251 |
| bora/Options | 203,3,258,49 | 913.5,13.5,1161,220.5 | 1393.5,13.5,1641,220.5 |
| bora/News | 383,224,442,279 | 1723.5,1008,1989,1255.5 | 2203.5,1008,2469,1255.5 |
| bora/Chart | 258,112,395,269 | 1161,504,1777.5,1210.5 | 1641,504,2257.5,1210.5 |
| bora/Board | 320,270,398,339 | 1440,1215,1791,1525.5 | 1920,1215,2271,1525.5 |
| vegas/Hangar | 516,143,615,209 | 2322,643.5,2767.5,940.5 | 2802,643.5,3247.5,940.5 |
| vegas/Transit | 0,314,210,480 | 0,1413,945,2160 | 480,1413,1425,2160 |
| vegas/File | 285,306,349,374 | 1282.5,1377,1570.5,1683 | 1762.5,1377,2050.5,1683 |
| vegas/Options | 559,27,636,78 | 2515.5,121.5,2862,351 | 2995.5,121.5,3342,351 |
| vegas/News | 209,289,265,349 | 940.5,1300.5,1192.5,1570.5 | 1420.5,1300.5,1672.5,1570.5 |
| vegas/Chart | 497,217,581,302 | 2236.5,976.5,2614.5,1359 | 2716.5,976.5,3094.5,1359 |
| vegas/Board | 358,321,427,395 | 1611,1444.5,1921.5,1777.5 | 2091,1444.5,2401.5,1777.5 |
| bora_dispatch/Hangar | 121,137,266,255 | 544.5,616.5,1197,1147.5 | 1024.5,616.5,1677,1147.5 |
| bora_dispatch/Transit | 429,117,541,264 | 1930.5,526.5,2434.5,1188 | 2410.5,526.5,2914.5,1188 |
| bora_dispatch/File | 8,154,56,199 | 36,693,252,895.5 | 516,693,732,895.5 |
| bora_dispatch/Options | 292,168,337,208 | 1314,756,1516.5,936 | 1794,756,1996.5,936 |
| bora_dispatch/News | 374,228,429,313 | 1683,1026,1930.5,1408.5 | 2163,1026,2410.5,1408.5 |
| bora_dispatch/Chart | 287,229,372,327 | 1291.5,1030.5,1674,1471.5 | 1771.5,1030.5,2154,1471.5 |
| bora_dispatch/Board | 570,176,640,237 | 2565,792,2880,1066.5 | 3045,792,3360,1066.5 |
| galspan_dispatch/Hangar | 358,281,604,469 | 1611,1264.5,2718,2110.5 | 2091,1264.5,3198,2110.5 |
| galspan_dispatch/Transit | 0,268,89,480 | 0,1206,400.5,2160 | 480,1206,880.5,2160 |
| galspan_dispatch/File | 234,298,304,384 | 1053,1341,1368,1728 | 1533,1341,1848,1728 |
| galspan_dispatch/Options | 551,305,589,339 | 2479.5,1372.5,2650.5,1525.5 | 2959.5,1372.5,3130.5,1525.5 |
| galspan_dispatch/News | 261,39,317,99 | 1174.5,175.5,1426.5,445.5 | 1654.5,175.5,1906.5,445.5 |
| galspan_dispatch/Chart | 158,120,300,282 | 711,540,1350,1269 | 1191,540,1830,1269 |
| galspan_dispatch/Board | 128,267,202,361 | 576,1201.5,909,1624.5 | 1056,1201.5,1389,1624.5 |
| quarantine/Hangar | 40,190,229,411 | 180,855,1030.5,1849.5 | 660,855,1510.5,1849.5 |
| quarantine/Transit | 556,227,640,370 | 2502,1021.5,2880,1665 | 2982,1021.5,3360,1665 |
| quarantine/File | 279,199,323,256 | 1255.5,895.5,1453.5,1152 | 1735.5,895.5,1933.5,1152 |
| quarantine/Options | 393,80,449,127 | 1768.5,360,2020.5,571.5 | 2248.5,360,2500.5,571.5 |
| quarantine/News | 0,346,89,422 | 0,1557,400.5,1899 | 480,1557,880.5,1899 |
| quarantine/Chart | 146,283,216,331 | 657,1273.5,972,1489.5 | 1137,1273.5,1452,1489.5 |
| quarantine/Board | 390,191,466,258 | 1755,859.5,2097,1161 | 2235,859.5,2577,1161 |
| directory | 0,0,256,180 | 0,0,1152,810 | 480,0,1632,810 |
| directory | 0,300,256,480 | 0,1350,1152,2160 | 480,1350,1632,2160 |
| directory | 384,0,640,180 | 1728,0,2880,810 | 2208,0,3360,810 |
| directory | 384,300,640,480 | 1728,1350,2880,2160 | 2208,1350,3360,2160 |
| map | 300,423,508,452 | 1350,1903.5,2286,2034 | 1830,1903.5,2766,2034 |
| map | 514,423,640,452 | 2313,1903.5,2880,2034 | 2793,1903.5,3360,2034 |
| board | 38,15,294,176 | 171,67.5,1323,792 | 651,67.5,1803,792 |
| board | 299,240,312,256 | 1345.5,1080,1404,1152 | 1825.5,1080,1884,1152 |
| board | 604,53,617,69 | 2718,238.5,2776.5,310.5 | 3198,238.5,3256.5,310.5 |
| board | 299,363,312,379 | 1345.5,1633.5,1404,1705.5 | 1825.5,1633.5,1884,1705.5 |
| board | 604,394,617,410 | 2718,1773,2776.5,1845 | 3198,1773,3256.5,1845 |
| board | 66,386,274,415 | 297,1737,1233,1867.5 | 777,1737,1713,1867.5 |
| board | 500,441,640,470 | 2250,1984.5,2880,2115 | 2730,1984.5,3360,2115 |
| board | 23,0,279,204 | 103.5,0,1255.5,918 | 583.5,0,1735.5,918 |
| board | 279,0,311,204 | 1255.5,0,1399.5,918 | 1735.5,0,1879.5,918 |
| row | 339,61,467,157 | 1525.5,274.5,2101.5,706.5 | 2005.5,274.5,2581.5,706.5 |
| row | 339,186,467,282 | 1525.5,837,2101.5,1269 | 2005.5,837,2581.5,1269 |
| row | 339,310,467,406 | 1525.5,1395,2101.5,1827 | 2005.5,1395,2581.5,1827 |
| position | 340,62,466,156 | 1530,279,2097,702 | 2010,279,2577,702 |
| position | 340,187,466,281 | 1530,841.5,2097,1264.5 | 2010,841.5,2577,1264.5 |
| position | 340,311,466,405 | 1530,1399.5,2097,1822.5 | 2010,1399.5,2577,1822.5 |
| thumb | 606,70,615,394 | 2727,315,2767.5,1773 | 3207,315,3247.5,1773 |
| thumb | 301,257,310,363 | 1354.5,1156.5,1395,1633.5 | 1834.5,1156.5,1875,1633.5 |
| frontend fill | 164,322,310,341 | 738,1449,1395,1534.5 | 1218,1449,1875,1534.5 |
| frontend fill | 352,50,634,197 | 1584,225,2853,886.5 | 2064,225,3333,886.5 |
| frontend fill | 352,365,634,429 | 1584,1642.5,2853,1930.5 | 2064,1642.5,3333,1930.5 |
| map/slab | 47,9,254.5,32.5 | 211.5,40.5,1145.25,146.25 | 691.5,40.5,1625.25,146.25 |
| map/glowFrame | 47,9,254.5,32.5 | 211.5,40.5,1145.25,146.25 | 691.5,40.5,1625.25,146.25 |
| map/glowFrame | 19.5,32.5,619.5,412.5 | 87.75,146.25,2787.75,1856.25 | 567.75,146.25,3267.75,1856.25 |
| board/slab | 24,213,313.5,236 | 108,958.5,1410.75,1062 | 588,958.5,1890.75,1062 |
| board/slab | 24,382,313.5,420 | 108,1719,1410.75,1890 | 588,1719,1890.75,1890 |
| board/slab | 369,27,618,50 | 1660.5,121.5,2781,225 | 2140.5,121.5,3261,225 |
| board/slab | 603.5,50,618,420 | 2715.75,225,2781,1890 | 3195.75,225,3261,1890 |
| board/glowFrame | 24,0,310.5,200.5 | 108,0,1397.25,902.25 | 588,0,1877.25,902.25 |
| board/glowFrame | 369,27,618,50 | 1660.5,121.5,2781,225 | 2140.5,121.5,3261,225 |
| board/glowFrame | 329,50,618,420 | 1480.5,225,2781,1890 | 1960.5,225,3261,1890 |
| board/glowFrame | 24,213,313.5,420 | 108,958.5,1410.75,1890 | 588,958.5,1890.75,1890 |
| shipyard/tab | 392,12,611,35 | 1764,54,2749.5,157.5 | 2244,54,3229.5,157.5 |
| shipyard/recess | 32,61,128,134 | 144,274.5,576,603 | 624,274.5,1056,603 |
| shipyard/recess | 152,61,248,134 | 684,274.5,1116,603 | 1164,274.5,1596,603 |
| shipyard/recess | 271,61,367,134 | 1219.5,274.5,1651.5,603 | 1699.5,274.5,2131.5,603 |
| shipyard/recess | 391,61,487,134 | 1759.5,274.5,2191.5,603 | 2239.5,274.5,2671.5,603 |
| shipyard/recess | 511,61,607,134 | 2299.5,274.5,2731.5,603 | 2779.5,274.5,3211.5,603 |
| shipyard/recess | 17,162,352,422 | 76.5,729,1584,1899 | 556.5,729,2064,1899 |
| shipyard/glowFrame | 17,162,352,422 | 76.5,729,1584,1899 | 556.5,729,2064,1899 |
| shipyard/rail | 609.5,163,623,333 | 2742.75,733.5,2803.5,1498.5 | 3222.75,733.5,3283.5,1498.5 |
| shipyard/panel | 362,162,624,334 | 1629,729,2808,1503 | 2109,729,3288,1503 |
| inventory/panel | 21,60,262,265 | 94.5,270,1179,1192.5 | 574.5,270,1659,1192.5 |
| inventory/rail | 247.5,61,261,264 | 1113.75,274.5,1174.5,1188 | 1593.75,274.5,1654.5,1188 |
| inventory/tab | 272,16,503,43 | 1224,72,2263.5,193.5 | 1704,72,2743.5,193.5 |
| inventory/rail | 604.5,44,618,264 | 2720.25,198,2781,1188 | 3200.25,198,3261,1188 |
| inventory/panel | 272,43,619,265 | 1224,193.5,2785.5,1192.5 | 1704,193.5,3265.5,1192.5 |
| inventory/recess | 290,60,378,148 | 1305,270,1701,666 | 1785,270,2181,666 |
| inventory/recess | 390,60,478,148 | 1755,270,2151,666 | 2235,270,2631,666 |
| inventory/recess | 490,60,578,148 | 2205,270,2601,666 | 2685,270,3081,666 |
| inventory/recess | 290,160,378,248 | 1305,720,1701,1116 | 1785,720,2181,1116 |
| inventory/recess | 390,160,478,248 | 1755,720,2151,1116 | 2235,720,2631,1116 |
| inventory/recess | 490,160,578,248 | 2205,720,2601,1116 | 2685,720,3081,1116 |
| inventory/tab | 21,278,360,308 | 94.5,1251,1620,1386 | 574.5,1251,2100,1386 |
| inventory/panel | 21,308,619,418 | 94.5,1386,2785.5,1881 | 574.5,1386,3265.5,1881 |
| inventory/recess | 28,314,116,402 | 126,1413,522,1809 | 606,1413,1002,1809 |
| inventory/recess | 147,314,235,402 | 661.5,1413,1057.5,1809 | 1141.5,1413,1537.5,1809 |
| inventory/recess | 265,314,353,402 | 1192.5,1413,1588.5,1809 | 1672.5,1413,2068.5,1809 |
| inventory/recess | 383,314,471,402 | 1723.5,1413,2119.5,1809 | 2203.5,1413,2599.5,1809 |
| inventory/recess | 502,314,590,402 | 2259,1413,2655,1809 | 2739,1413,3135,1809 |
| loadout/panel | 0,39,160,323 | 0,175.5,720,1453.5 | 480,175.5,1200,1453.5 |
| loadout/panel | 480,39,640,323 | 2160,175.5,2880,1453.5 | 2640,175.5,3360,1453.5 |
| loadout/rail | 145.5,65,159,322 | 654.75,292.5,715.5,1449 | 1134.75,292.5,1195.5,1449 |
| loadout/rail | 481,65,494.5,322 | 2164.5,292.5,2225.25,1449 | 2644.5,292.5,2705.25,1449 |
| loadout/slab | 186,19,316,38 | 837,85.5,1422,171 | 1317,85.5,1902,171 |
| loadout/slab | 324,19,454,38 | 1458,85.5,2043,171 | 1938,85.5,2523,171 |
| loadout/slab | 168,36,472,325 | 756,162,2124,1462.5 | 1236,162,2604,1462.5 |
| loadout/recess | 185,294,330,313 | 832.5,1323,1485,1408.5 | 1312.5,1323,1965,1408.5 |
| loadout/rail | 445.5,376,459,457 | 2004.75,1692,2065.5,2056.5 | 2484.75,1692,2545.5,2056.5 |
| loadout/panel | 0,334,460,458 | 0,1503,2070,2061 | 480,1503,2550,2061 |
| loadout/recess | 0,335,142,457 | 0,1507.5,639,2056.5 | 480,1507.5,1119,2056.5 |
| personnel/tab | 40,66,271,93 | 180,297,1219.5,418.5 | 660,297,1699.5,418.5 |
| personnel/slab | 362,21,618,277 | 1629,94.5,2781,1246.5 | 2109,94.5,3261,1246.5 |
| personnel/glowFrame | 362,21,618,277 | 1629,94.5,2781,1246.5 | 2109,94.5,3261,1246.5 |
| personnel/recess | 272,277,618,417 | 1224,1246.5,2781,1876.5 | 1704,1246.5,3261,1876.5 |
| personnel/glowFrame | 272,277,618,417 | 1224,1246.5,2781,1876.5 | 1704,1246.5,3261,1876.5 |
| news/recess | 20,101,310,285 | 90,454.5,1395,1282.5 | 570,454.5,1875,1282.5 |
| news/rail | 287.5,305,301,465 | 1293.75,1372.5,1354.5,2092.5 | 1773.75,1372.5,1834.5,2092.5 |
| news/tab | 355,103,640,126 | 1597.5,463.5,2880,567 | 2077.5,463.5,3360,567 |
| news/panel | 328,126,623,397 | 1476,567,2803.5,1786.5 | 1956,567,3283.5,1786.5 |
| news/rail | 608.5,127,622,396 | 2738.25,571.5,2799,1782 | 3218.25,571.5,3279,1782 |
| wingmen/rail | 606.5,82,620,223 | 2729.25,369,2790,1003.5 | 3209.25,369,3270,1003.5 |
| options/slab | 25,89,216,122 | 112.5,400.5,972,549 | 592.5,400.5,1452,549 |
| options/slab | 25,142,216,175 | 112.5,639,972,787.5 | 592.5,639,1452,787.5 |
| options/slab | 25,195,216,228 | 112.5,877.5,972,1026 | 592.5,877.5,1452,1026 |
| options/slab | 25,248,216,281 | 112.5,1116,972,1264.5 | 592.5,1116,1452,1264.5 |
| options/slab | 25,301,216,334 | 112.5,1354.5,972,1503 | 592.5,1354.5,1452,1503 |
| options/slab | 25,354,216,387 | 112.5,1593,972,1741.5 | 592.5,1593,1452,1741.5 |
| debriefing/tab | 19,17,339,41 | 85.5,76.5,1525.5,184.5 | 565.5,76.5,2005.5,184.5 |
| debriefing/panel | 19,41,618,330 | 85.5,184.5,2781,1485 | 565.5,184.5,3261,1485 |
| debriefing/rail | 324.5,42,338,235 | 1460.25,189,1521,1057.5 | 1940.25,189,2001,1057.5 |
| debriefing/recess | 350,100,606,261 | 1575,450,2727,1174.5 | 2055,450,3207,1174.5 |
| debriefing/panel | 19,345,339,464 | 85.5,1552.5,1525.5,2088 | 565.5,1552.5,2005.5,2088 |
| debriefing/panel | 352,345,640,464 | 1584,1552.5,2880,2088 | 2064,1552.5,3360,2088 |
| settings/glowFrame | 477,18,619,49 | 2146.5,81,2785.5,220.5 | 2626.5,81,3265.5,220.5 |
| settings/glowFrame | 324,18,466,49 | 1458,81,2097,220.5 | 1938,81,2577,220.5 |
| settings/panel | 3,48,636,431 | 13.5,216,2862,1939.5 | 493.5,216,3342,1939.5 |
| settings/panel | 465,87,625,399 | 2092.5,391.5,2812.5,1795.5 | 2572.5,391.5,3292.5,1795.5 |
| settings/panel | 0,214,145,354 | 0,963,652.5,1593 | 480,963,1132.5,1593 |
| settings/panel | 0,354,363,431 | 0,1593,1633.5,1939.5 | 480,1593,2113.5,1939.5 |
| settings/panel | 178,81,469,184 | 801,364.5,2110.5,828 | 1281,364.5,2590.5,828 |
| settings/panel | 178,273,469,376 | 801,1228.5,2110.5,1692 | 1281,1228.5,2590.5,1692 |
| lobby/panel | 76,30,565,399 | 342,135,2542.5,1795.5 | 822,135,3022.5,1795.5 |
| lobby/panel | 196,411,447,435 | 882,1849.5,2011.5,1957.5 | 1362,1849.5,2491.5,1957.5 |
| lobby/panel | 0,48,41,73 | 0,216,184.5,328.5 | 480,216,664.5,328.5 |
| lobby/panel | 0,79,41,104 | 0,355.5,184.5,468 | 480,355.5,664.5,468 |
| lobby/panel | 0,110,41,135 | 0,495,184.5,607.5 | 480,495,664.5,607.5 |
| lobby/panel | 0,141,41,166 | 0,634.5,184.5,747 | 480,634.5,664.5,747 |
| lobby/panel | 0,172,41,197 | 0,774,184.5,886.5 | 480,774,664.5,886.5 |
| lobby/panel | 0,203,41,228 | 0,913.5,184.5,1026 | 480,913.5,664.5,1026 |
| lobby/panel | 0,234,41,259 | 0,1053,184.5,1165.5 | 480,1053,664.5,1165.5 |
| lobby/panel | 0,265,41,290 | 0,1192.5,184.5,1305 | 480,1192.5,664.5,1305 |
| lobby/panel | 0,296,41,321 | 0,1332,184.5,1444.5 | 480,1332,664.5,1444.5 |
| lobby/panel | 0,327,41,352 | 0,1471.5,184.5,1584 | 480,1471.5,664.5,1584 |
| lobby/panel | 3,48,636,431 | 13.5,216,2862,1939.5 | 493.5,216,3342,1939.5 |
| lobby/panel | 7,48,633,431 | 31.5,216,2848.5,1939.5 | 511.5,216,3328.5,1939.5 |
| lobby/glowFrame | 13,59,350,421 | 58.5,265.5,1575,1894.5 | 538.5,265.5,2055,1894.5 |
| lobby/glowFrame | 13,59,350,369 | 58.5,265.5,1575,1660.5 | 538.5,265.5,2055,1660.5 |
| lobby/panel | 27,67,331,113 | 121.5,301.5,1489.5,508.5 | 601.5,301.5,1969.5,508.5 |
| lobby/panel | 27,121,331,167 | 121.5,544.5,1489.5,751.5 | 601.5,544.5,1969.5,751.5 |
| lobby/panel | 32,87,326,111 | 144,391.5,1467,499.5 | 624,391.5,1947,499.5 |
| lobby/panel | 32,141,326,165 | 144,634.5,1467,742.5 | 624,634.5,1947,742.5 |
| lobby/panel | 417,63,579,176 | 1876.5,283.5,2605.5,792 | 2356.5,283.5,3085.5,792 |
| lobby/panel | 372,199,640,363 | 1674,895.5,2880,1633.5 | 2154,895.5,3360,1633.5 |
| lobby/panel | 312,44,640,212 | 1404,198,2880,954 | 1884,198,3360,954 |
| lobby/panel | 419,59,548,188 | 1885.5,265.5,2466,846 | 2365.5,265.5,2946,846 |
| lobby/panel | 0,43,9,68 | 0,193.5,40.5,306 | 480,193.5,520.5,306 |
| lobby/panel | 0,74,9,99 | 0,333,40.5,445.5 | 480,333,520.5,445.5 |
| lobby/panel | 0,105,9,130 | 0,472.5,40.5,585 | 480,472.5,520.5,585 |
| lobby/panel | 0,136,9,161 | 0,612,40.5,724.5 | 480,612,520.5,724.5 |
| lobby/panel | 0,167,9,192 | 0,751.5,40.5,864 | 480,751.5,520.5,864 |
| lobby/panel | 0,198,9,223 | 0,891,40.5,1003.5 | 480,891,520.5,1003.5 |
| lobby/panel | 0,229,9,254 | 0,1030.5,40.5,1143 | 480,1030.5,520.5,1143 |
| lobby/panel | 0,260,9,285 | 0,1170,40.5,1282.5 | 480,1170,520.5,1282.5 |
| lobby/panel | 0,291,9,316 | 0,1309.5,40.5,1422 | 480,1309.5,520.5,1422 |
| lobby/panel | 0,322,9,347 | 0,1449,40.5,1561.5 | 480,1449,520.5,1561.5 |
| lobby/glowFrame | 13,59,626,421 | 58.5,265.5,2817,1894.5 | 538.5,265.5,3297,1894.5 |
| casino/glowFrame | 94,105,199,130 | 423,472.5,895.5,585 | 903,472.5,1375.5,585 |
| casino/glowFrame | 262,105,367,130 | 1179,472.5,1651.5,585 | 1659,472.5,2131.5,585 |
| casino/glowFrame | 466,175,568,198 | 2097,787.5,2556,891 | 2577,787.5,3036,891 |
| casino/glowFrame | 466,256,568,279 | 2097,1152,2556,1255.5 | 2577,1152,3036,1255.5 |
| casino/glowFrame | 466,337,568,360 | 2097,1516.5,2556,1620 | 2577,1516.5,3036,1620 |
| casino/glowFrame | 45,53,598,459 | 202.5,238.5,2691,2065.5 | 682.5,238.5,3171,2065.5 |
| casino/glowFrame | 49,57,594,455 | 220.5,256.5,2673,2047.5 | 700.5,256.5,3153,2047.5 |
| casino/glowFrame | 94,146,199,389 | 423,657,895.5,1750.5 | 903,657,1375.5,1750.5 |
| casino/glowFrame | 140,137,245,380 | 630,616.5,1102.5,1710 | 1110,616.5,1582.5,1710 |
| casino/glowFrame | 222,146,327,389 | 999,657,1471.5,1750.5 | 1479,657,1951.5,1750.5 |
| casino/glowFrame | 268,137,373,380 | 1206,616.5,1678.5,1710 | 1686,616.5,2158.5,1710 |
| casino/glowFrame | 350,146,455,389 | 1575,657,2047.5,1750.5 | 2055,657,2527.5,1750.5 |
| casino/glowFrame | 396,137,501,380 | 1782,616.5,2254.5,1710 | 2262,616.5,2734.5,1710 |
| render/glowFrame | 11,11,629,469 | 49.5,49.5,2830.5,2110.5 | 529.5,49.5,3310.5,2110.5 |
| render/panel | 0,134,371,418 | 0,603,1669.5,1881 | 480,603,2149.5,1881 |
| render/panel | 13,78,267,238 | 58.5,351,1201.5,1071 | 538.5,351,1681.5,1071 |
| render/panel | 13,257,267,417 | 58.5,1156.5,1201.5,1876.5 | 538.5,1156.5,1681.5,1876.5 |

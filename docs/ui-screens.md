# Front-end and station screen inventory

[E13.1](../plan/epics.md#e13) · [Art direction](art-direction.md) · [Archive reader](../tachyon/archive.py)

Steam build 19321 has **86 images at 640×480** among 1,595 active PCX names in the 8,134-entry TACHYON.PFF. This read-only census includes alternate layouts, masks and ten type sheets. Counting each file as a separate menu state would overstate coverage. The tables contain each matching name once.

For a repeat scan, open the PFF in binary read mode, iterate the active directory, select the PCX suffix and use the inclusive header bounds in `image_size`. Two suffix matches have other headers (SKIN is BMP and SPACE begins with PACK). Decode the 86 selected images in memory. **Colors** counts distinct RGB triples actually drawn, including keys. **Palette** is the eight-digit CRC32 of the exact final 768 bytes, in stored RGB order after the 0C marker. This identifies the full 256-entry table for local comparison without distributing retail palettes. All but the three-plane debrief example are single-plane, 8-bit indexed images. Swatches show the two most frequent colors, with ties broken by descending RGB.

**Hook status** describes the replacement renderer. Live means the layout has recorded runtime coverage. Offline means the renderer has a signature and an offline preview, with live verification pending. Study means a plate exists without a room hook. Native means no dedicated replacement was verified. Sheet means a component or example requiring separate identification. Names are visual associations with recorded layouts. The renderer checks draw keys and geometry, so a palette match alone never enables replacement.

## Station control rooms

Eight compositions occupy ten entries. The Bora district and GalSpan crane room each have a second view with different panel states. Treat each view independently when tracing controls.

| Screen or component | Archive entry | Pixels | Color family | Colors | Swatches | Palette | Hook |
|---|---|---|---|---:|---|---|---|
| [Alpha](../plan/room-tests.md) · star pillar | `FRNT_BK.PCX` | 640×480 | Olive, emerald | 255 | `#FF00FF` `#292921` | `B05708A4` | Live · 1 |
| [Europa](../plan/europa.md) · hangar | `AGT_BK.PCX` | 640×480 | Silver, blue, gold | 251 | `#000008` `#080808` | `668ECECB` | Live · 3 |
| [GalSpan HQ](../assets/studies/rooms/r01/galspan.png) · crane | `GALBK.PCX` | 640×480 | Violet steel, cyan | 255 | `#FF00FF` `#101010` | `F21ABE8D` | Offline · 4 |
| GalSpan crane alternate | `GSB_BKGD.PCX` | 640×480 | Violet steel, cyan | 255 | `#FF00FF` `#101010` | `95A53F41` | Native |
| [Bora HQ](../assets/studies/rooms/r01/bora.png) · projector | `BOR_BK.PCX` | 640×480 | Bronze, amber | 256 | `#000008` `#080800` | `8CABBBBE` | Offline · 5 |
| Bora district · duplicate door bays | `BDIS_BK.PCX` | 640×480 | Oxide, amber | 254 | `#000800` `#181008` | `669332A7` | Offline · 7 |
| Bora district alternate | `BSB_BKGD.PCX` | 640×480 | Brown, lime | 255 | `#000800` `#181008` | `FCAD9AF6` | Native |
| GalSpan district · globe | `GDIS_BK.PCX` | 640×480 | Steel, ice blue | 253 | `#000008` `#101010` | `B8A3DEE7` | Offline · 8 |
| [Vegas / casino](../assets/studies/rooms/r01/vegas.png) · slot hall | `HUB_BK.PCX` | 640×480 | Chrome, yellow, green | 252 | `#101010` `#080808` | `5DA33C0A` | Offline · 6 |
| Quarry · industrial tower | `QUAR_BK.PCX` | 640×480 | Coal, green | 231 | `#000008` `#101010` | `1674F32C` | Offline · 9 |

The full casino plate uses magenta window keys. `A_VEGAS.PCX` and `B_VEGAS.PCX` are 256×256 previews of the same composition in blue wireframe and full color. No PCX name starts with VEG or CAS. The six bar images `L_BAR.PCX`, `L_BAR2.PCX`, `GL_BAR.PCX`, `GL_BAR2.PCX`, `AL_BAR.PCX` and `AL_BAR2.PCX` are all 512×512. The [Vegas set](../tools/studio/vegas_room.py) uses the full plate for projection and the lit preview for marquee colors and space outside. The driver draws the four monitor emblems over the plate and lights the modeled globe on focus. Rebuild with `python -m tools.studio room vegas --width 2880 --samples 128 --device OPTIX` after [font setup](glide.md).

## Station terminals by theme

Green uses emerald linework, amber uses orange on umber and the base set uses violet on indigo. The loadout and wingman cutouts illustrate why a prefix alone is unreliable. The common bright frame colors include `#1ED62D`, `#F18E03` and `#6603F1`, respectively.

### Green · G

| Screen or component | Archive entry | Pixels | Color family | Colors | Swatches | Palette | Hook |
|---|---|---|---|---:|---|---|---|
| Job Board | `GJOBBKGD.PCX` | 640×480 | Emerald | 254 | `#000000` `#094A00` | `EFD0BC0D` | Live · station |
| Galactic Map | `GGAL_MAP.PCX` | 640×480 | Emerald | 255 | `#000000` `#094A00` | `1CF9A777` | Live · station |
| Shipyard / purchase | `GSHIPBUY.PCX` | 640×480 | Emerald | 254 | `#000000` `#094A00` | `34DC90C9` | Native |
| Inventory | `GIVNTBKG.PCX` | 640×480 | Emerald | 242 | `#000000` `#1ED62D` | `1D946394` | Native |
| Loadout | `GBKGLOD2.PCX` | 640×480 | Emerald | 254 | `#000000` `#042E00` | `CA6ECA55` | Native |
| Personnel File | `GSTATBKG.PCX` | 640×480 | Emerald | 254 | `#000000` `#050C02` | `BA02230A` | Native |
| TNS News | `GNEWSBKG.PCX` | 640×480 | Emerald | 254 | `#000000` `#1ED62D` | `5201C2AA` | Native |
| Wingmen | `GWNGBKGD.PCX` | 640×480 | Emerald | 254 | `#095D01` `#0A5F01` | `5591FADA` | Native |
| Wingman window | `GWNGWDW2.PCX` | 640×480 | Emerald / blue key | 162 | `#0018FF` `#000000` | `E8BF5B55` | Sheet |
| Options | `GOPTNBKG.PCX` | 640×480 | Emerald | 253 | `#095D01` `#0A5F01` | `D0FF0505` | Native |
| Debriefing | `GDBFBKGD.PCX` | 640×480 | Emerald | 254 | `#000000` `#074301` | `E2FE992D` | Native |
| Loading | `GLOADING.PCX` | 640×480 | Emerald | 243 | `#0A5F00` `#095D01` | `9BE4998B` | Native |

### Amber · A

| Screen or component | Archive entry | Pixels | Color family | Colors | Swatches | Palette | Hook |
|---|---|---|---|---:|---|---|---|
| Job Board | `AJOBBKGD.PCX` | 640×480 | Amber | 254 | `#000000` `#804900` | `0B6BD4E2` | Offline |
| Galactic Map | `AGAL_MAP.PCX` | 640×480 | Amber | 255 | `#000000` `#F18E03` | `9C7F51AC` | Offline |
| Shipyard / purchase | `ASHIPBUY.PCX` | 640×480 | Amber | 254 | `#000000` `#F18E03` | `C622BDD8` | Native |
| Inventory | `AIVNTBKG.PCX` | 640×480 | Amber | 254 | `#000000` `#F18E03` | `ECDA62BC` | Native |
| Loadout | `ABKGLOD2.PCX` | 640×480 | Amber | 254 | `#000000` `#3F2400` | `5C7EE8CD` | Native |
| Personnel File | `ASTATBKG.PCX` | 640×480 | Amber | 254 | `#000000` `#804900` | `1B571120` | Native |
| TNS News | `ANEWSBKG.PCX` | 640×480 | Amber | 254 | `#000000` `#F18E03` | `E79D32A9` | Native |
| Wingmen | `AWNGBKGD.PCX` | 640×480 | Amber | 254 | `#7F4900` `#804900` | `42A124FB` | Native |
| Wingman window | `AWNGWDW2.PCX` | 640×480 | Amber / red key | 161 | `#FF0000` `#000000` | `E7075DF2` | Sheet |
| Options | `AOPTNBKG.PCX` | 640×480 | Amber | 253 | `#7F4900` `#804900` | `94268975` | Native |
| Debriefing | `ADBFBKGD.PCX` | 640×480 | Amber | 254 | `#000000` `#663A00` | `C43D2F7F` | Native |
| Loading | `ALOADING.PCX` | 640×480 | Amber | 251 | `#7F4900` `#804900` | `CB8D05C8` | Native |

### Violet · base

| Screen or component | Archive entry | Pixels | Color family | Colors | Swatches | Palette | Hook |
|---|---|---|---|---:|---|---|---|
| Job Board | `JOB_BKGD.PCX` | 640×480 | Violet | 252 | `#000000` `#1D1745` | `4AAE1925` | Offline |
| Galactic Map | `GAL_MAP.PCX` | 640×480 | Violet | 255 | `#000000` `#6603F1` | `79ED2A3C` | Offline |
| Shipyard / purchase | `SHIP_BUY.PCX` | 640×480 | Violet | 254 | `#000000` `#6603F1` | `E4857C33` | Native |
| Inventory | `IVNT_BKG.PCX` | 640×480 | Violet | 251 | `#000000` `#6603F1` | `9ED3DEE6` | Native |
| Loadout | `BKG_LOD2.PCX` | 640×480 | Violet | 254 | `#000000` `#0E0220` | `5D2EFBF5` | Native |
| Personnel File | `STAT_BKG.PCX` | 640×480 | Violet | 254 | `#000000` `#0E0320` | `FA2780D2` | Native |
| TNS News | `NEWS_BKG.PCX` | 640×480 | Violet | 254 | `#000000` `#6603F1` | `4AE252A7` | Native |
| Wingmen | `WNG_BKGD.PCX` | 640×480 | Violet | 251 | `#1D1745` `#2F076D` | `ADE130D8` | Native |
| Wingman window | `WNG_WDW2.PCX` | 640×480 | Violet / green key | 243 | `#0CFF00` `#000000` | `97BC78EA` | Sheet |
| Options | `OPTN_BKG.PCX` | 640×480 | Violet | 245 | `#1D1745` `#2F076D` | `29D964F3` | Native |
| Debriefing | `DBF_BKGD.PCX` | 640×480 | Violet | 250 | `#000000` `#6603F1` | `51D3C3FD` | Native |
| Loading | `LOADING.PCX` | 640×480 | Violet | 246 | `#310B6D` `#1D0541` | `08D3CE5A` | Native |

## Other terminal layouts, layers and examples

| Screen or component | Archive entry | Pixels | Color family | Colors | Swatches | Palette | Hook |
|---|---|---|---|---:|---|---|---|
| Alternate map field | `AGALMAP.PCX` | 640×480 | Black, amber | 81 | `#000000` `#1A0A05` | `40D517B5` | Native |
| Map watermark | `GAL_BKGD.PCX` | 640×480 | Indigo | 125 | `#181039` `#101031` | `0F7DFA7B` | Native |
| Seven-cloud map art | `MAP_BKGD.PCX` | 640×480 | Purple, multicolor | 253 | `#0C0421` `#040C04` | `4CE75510` | Sheet |
| Loadout alternate | `BKGLOD2G.PCX` | 640×480 | Teal | 255 | `#002515` `#002412` | `DBD77E81` | Native |
| Personnel portrait | `BKG_STAT.PCX` | 640×480 | Violet, skin tones | 254 | `#29085A` `#21004A` | `A4B1C9C6` | Native |
| Job list alternate | `GJB_BKGD.PCX` | 640×480 | Violet | 178 | `#000000` `#29085A` | `E334E616` | Native |
| News alternate | `GNW_BKGD.PCX` | 640×480 | Violet | 155 | `#080818` `#181039` | `D3F918D3` | Native |
| Portrait frame | `GPR_BKGD.PCX` | 640×480 | Violet | 246 | `#29085A` `#080818` | `2F701533` | Native |
| Hardware grid | `GHW_BKGD.PCX` | 640×480 | Indigo | 252 | `#000800` `#080029` | `847A3D46` | Native |
| Hardware grid alternate | `HWR_BKGD.PCX` | 640×480 | Indigo | 252 | `#000800` `#080029` | `847A3D46` | Native |
| Options alternate | `OPTNBKGG.PCX` | 640×480 | Teal | 255 | `#004520` `#004921` | `83894617` | Native |
| News outline test | `NEWSTEST.PCX` | 640×480 | Grayscale | 16 | `#000000` `#0F0F0F` | `A83EE109` | Sheet |
| Populated debrief example | `DEBRIEF2.PCX` | 640×480 | Amber, green | 20,139 | `#522F07` `#CB7E00` | RGB24 | Sheet |
| Framed inset | `MOVE.PCX` | 640×480 | Dark green, bronze | 239 | `#001000` `#000800` | `595826AE` | Sheet |
| Casino reel cabinet | `SLOT_BKG.PCX` | 640×480 | Purple steel | 254 | `#010103` `#231733` | `68AE8E79` | Native |
| Casino reel face | `SLT_BKGD.PCX` | 640×480 | Violet, gold | 255 | `#080818` `#393152` | `D8648E72` | Native |

## Front end, title, splash and credits

| Screen or component | Archive entry | Pixels | Color family | Colors | Swatches | Palette | Hook |
|---|---|---|---|---:|---|---|---|
| Title / please wait | `PLWAIT.PCX` | 640×480 | Black, white, cyan | 255 | `#000000` `#030303` | `956702EF` | Native |
| Promotional splash | `SPLASH.PCX` | 640×480 | Orange, white | 253 | `#000008` `#5A3110` | `C08D9846` | Native |
| Emblem | `FACE.PCX` | 640×480 | Crimson, black | 250 | `#000000` `#080000` | `0214EB8D` | Sheet |
| Credits panel and stars | `CREDITS.PCX` | 640×480 | Black, violet | 254 | `#000000` `#010101` | `A545BFE9` | Native |

**Pilot Select and profiles** need a live trace. There is no uniquely labeled full-size Pilot Select plate. `TITLE.PCX` is a 1024×128 logo strip. The five blue button sheets from `PLR_BTN1.PCX` through `PLR_BTN5.PCX` are 256×128 each. Check those separately from the portrait and wait screens. The two reel layouts belong with the casino and its SLT icons and odds, so assigning them to profile slots would be speculative.

## Multiplayer lobbies and connection states

| Screen or component | Archive entry | Pixels | Color family | Colors | Swatches | Palette | Hook |
|---|---|---|---|---:|---|---|---|
| Connect | `M_CNNCT.PCX` | 640×480 | Teal | 253 | `#002D19` `#002C16` | `F3AA0094` | Native |
| Lobby watermark | `MULTI1.PCX` | 640×480 | Teal | 255 | `#004B2A` `#004E2B` | `1B0E4706` | Native |
| Lobby frame | `MULTI2.PCX` | 640×480 | Emerald | 215 | `#000000` `#094A00` | `956A0929` | Native |
| Lobby list | `MULTI3A.PCX` | 640×480 | Emerald | 254 | `#000200` `#094800` | `7797161C` | Native |
| Login / log panel | `MP_LOG.PCX` | 640×480 | Emerald | 246 | `#000000` `#095D01` | `5109FB8D` | Native |
| IPX browser | `MP_IPX.PCX` | 640×480 | Emerald | 170 | `#000000` `#094A00` | `956A0929` | Native |
| Host setup | `MP_HOST.PCX` | 640×480 | Emerald | 254 | `#000000` `#000200` | `5B84CE01` | Native |
| Host setup alternate | `MP_HOST2.PCX` | 640×480 | Emerald | 254 | `#000000` `#095D01` | `74A4EB3C` | Native |
| Base War | `MP_BW.PCX` | 640×480 | Emerald | 254 | `#000000` `#081403` | `4EC8DB74` | Native |
| Deathmatch | `MP_DM.PCX` | 640×480 | Emerald | 254 | `#000000` `#092905` | `BF0C9E38` | Native |

## Type sheets included by the size filter

| Screen or component | Archive entry | Pixels | Color family | Colors | Swatches | Palette | Hook |
|---|---|---|---|---:|---|---|---|
| Glyph atlas | `ARIAL_12.PCX` | 640×480 | Blue key | 5 | `#0000FF` `#00FF00` | `B5156D5B` | Sheet |
| Glyph atlas | `ARIAL_16.PCX` | 640×480 | Blue key | 5 | `#0000FF` `#00FF00` | `B5156D5B` | Sheet |
| Glyph atlas | `AVA_10B.PCX` | 640×480 | Blue key | 18 | `#0000FF` `#00FF00` | `B5156D5B` | Sheet |
| Glyph atlas | `AVA_12B.PCX` | 640×480 | Blue key | 18 | `#0000FF` `#00FF00` | `B5156D5B` | Sheet |
| Glyph atlas | `AVA_14B.PCX` | 640×480 | Blue key | 18 | `#0000FF` `#00FF00` | `B5156D5B` | Sheet |
| Glyph atlas | `KEY13BNA.PCX` | 640×480 | Lavender | 10 | `#7B7BFF` `#FF00FF` | `2CC5D6FF` | Sheet |
| Glyph atlas | `LCD_07.PCX` | 640×480 | Blue key | 5 | `#0000FF` `#00FF00` | `0A64609E` | Sheet |
| Glyph atlas | `LCD_10.PCX` | 640×480 | Blue key | 5 | `#0000FF` `#00FF00` | `B5156D5B` | Sheet |
| Glyph atlas | `SERP_12B.PCX` | 640×480 | Blue key | 20 | `#0000FF` `#00FF00` | `5254227B` | Sheet |
| Glyph atlas | `TERM_16.PCX` | 640×480 | Green, red | 131 | `#000F00` `#FF0000` | `D3F2DFFD` | Sheet |

## Runtime verification boundary

- [Room packets](../tools/glide/rooms.py) assign Alpha to slot 1, chart art to slot 2 and Europa to slot 3. GalSpan HQ, Bora HQ, Vegas, Bora Dispatch, GalSpan Dispatch and Quarantine occupy slots 4 through 9 in that order. [Room matching](../tools/glide/deck.h) checks six backdrop pieces plus separate controls and animation phases. A Blender registration alone supplies no runtime slot.
- The [Job Board](../plan/contracts.md) and [Galactic Map](../plan/chart-tests.md) each recognize a station sheet via [six ordered tiles](../tools/glide/map_keys.h). The surround follows the matched green, amber or violet sheet. The in-flight Revert and EXIT controls in `MAP.MNU` use `GAL_MAP.PCX`. The separate `MAP_BKGD.PCX` chart also has violet keys. All map replacements require seven matching cloud draws before activation. Preserve native labels, hover states, scrolling, selection and transitions when collecting new variants.
- The directory contains MAP, BORA, NEUTRAL, GALSPAN, TACHYON and SPACE menu files. Archive dimensions cannot determine their state transitions. Still to trace in the running game are pilot creation, selection and deletion, pause, save/load, controls and rebinding, settings tabs, loading transitions, multiplayer join/host/error paths and the credits roll. Inspect 512×256 menu dialogs and 64×64 keyboard resources separately. This inventory covers the archive portion of E13.1.

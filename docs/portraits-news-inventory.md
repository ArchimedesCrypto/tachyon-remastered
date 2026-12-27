# Portraits, news, briefings and standalone art

[E14.1 and E14.4](../plan/epics.md#e14) · Steam build 19321 · [baseline](baseline.md) · [art direction](art-direction.md) · [cinematics](cinematics-inventory.md)

**699 of 1,595 PCX names are proposed for E14.** The ledger below assigns every base name once. These are production assignments for review, independent of which screen draws the picture. The [register](../plan/resources.csv) still routes 1,578 PCX candidates to E14 and 17 to E06–E08. Keep those discovery links until E14.4 verifies use in play. No image has been approved by this inventory.

| Owner | PCX | Responsibility and shared use |
| --- | ---: | --- |
| E14 | 699 | Authored pictures, portraits and static objects, including the pictures drawn inside E05 comms and E13 panels. Ship teams supply geometry. |
| E13 | 797 | Windows, room layers, type sheets, menus, map symbols, controls and two exceptional records. Owns interaction, text placement and loading progress. |
| E05 | 48 | Cockpit mask, targeting, HUD weapons, wireframes and shield indicators. Test reuse in ship purchase and loadout. |
| E11 | 50 | Nine fog fields, 32 numbered fog frames, seven nebulae and two planet views. Check scenery versus menu reuse. |
| E12 | 1 | White flash candidate. E12 also owns live weapon, hit and gate effects independently of pictures of weapons. Verify the flash pass against E05. |

## Evidence and palette rules

Read the installed PFF3 directory with [tachyon.archive](../tachyon/archive.py) and verified the archive SHA-256 against [baseline.json](../data/baseline.json). Grouped by inclusive PCX bounds, plane count, visual subject and filename, comparing palettes, image variants and render keys in memory. No retail payload was saved. Dimensions below are storage dimensions. Confirm crop, transparency, animation order and actual use at draw time.

- **1,593 standard headers**, including 86 at 640×480. The 1,591 indexed files have a marker byte of 12 followed by 768 palette bytes, with 1,141 distinct tables. `DEBRIEF2` and `JOBG16` have three 8-bit planes. Preserve their full color.
- **Two exceptions.** `SKIN.PCX` is a 128×128 8-bit BMP identical to `SKIN.BMP`. Track one E13 image. `SPACE.PCX` is a 163-byte PACK resource-management notice with no PCX raster. E13 also holds `PREVIEW.PIX` pending format identification. E14 holds `NWS_BRIX.PSD` (256×256, three 8-bit channels) alongside the PCX, without assuming identical pixels.
- **942 PAL files** are indexed PCX-formatted swatches (864 at 16×16, 73 at 8×8, five at 32×32) with 845 distinct trailing tables. Only 37 indexed PCX entries match any PAL table exactly. Of 102 common stems only `HUDFLASH` matches its namesake. `WHTFLASH` shares that table. Compare bytes before sharing a palette. Keep palette loading and conversion in E04.
- Loose candidates `REVAX1/2`, `A_REVAX1/2`, `G_REVAX1/2` and `BLUGRN3/4/6.PAL`, `GOLD6.PAL` have SZDD wrappers. No precedence or decoded equivalence assumed.

## Talking heads and animation

**124 comm frames** form 31 quartets at 128×128, numbered 1–4 except `WING2SP` A–D. Thirty first frames match the corresponding family PAL, with `SOLCOM` the exception. Only `OBUSPK` keeps one table across all four frames. Keep noise and expression changes separate from dialogue timing. Do not infer four phonemes or a fixed frame rate.

The 26 F-prefixed stills and `JAKEFACE` use 11 tables. `FJAKEFAC` and `JAKEFACE` are byte-identical. `FBORAMSP` and `FIXU3SPK` match `WINGPAL`. Count `CL1B` separately as another helmet portrait. The 22 roster pictures `WING00`–`WING20` plus `WING01A` are 92×92 with 22 tables. Keep both 01 variants. Cross-check the 16 WNG definitions and recruitment, selection and radio states before assigning identities.

`JAKE`, `JAKEA` and `JAKEG` show a green scan/reveal over purple, amber and green surroundings. Each has its own palette and space for 40 square 256-pixel cells. Rows 8960–10239 contain only index zero in each strip. Treat 35 occupied slots as a layout hypothesis. Record the actual UV steps, holds and speech onset. `FACE` is a separate red full-screen face. `TNS_FINA` is an unavailable-photo graphic.

All 1,160 PAK entries are 3DPK packages. None has a SPK, SPEK, JAKE, FACE, COMM, PILOT or PORT token. All 13 HEAD matches have three detail levels, collision and no package animation flag. Keep these with model review unless a live portrait draw identifies one. The seven ANM records are CBIN definitions (`GATE_FLR GATE_WAY MEGAGATE MGATEFLR MGATEWAY SOLPATRL STARGATE`). Retain the register’s E10 gate assembly and E12 effect routing.

### Streamed replacements

PRT1 serves the 151 comm names with 150 distinct upload keys and 125 images. ICN1 slot 123 handles the separate 128×128 `CL1B` upload. MED1 slot 61 accepts both `TNS_FINA` upload variants.

Keep `FACE`, `JAKE`, `JAKEA` and `JAKEG` staged. The streamed renderer maps the entire image onto each rectangle. The 640×480 `FACE` page uses six uploads with a narrow right column and padded bottom row. Its replacement needs tile-specific UVs and clipping. Each scan key identifies only cell zero, and the replacement arranges 35 cells in seven columns. Confirm frame selection and clipped UVs before routing those draws.

## TNS image index

Of 120 `NWS_*.PCX` entries, **117 are 256×256 illustrations with 117 distinct palettes**. The other three are E13 windows `WND1/3` (512×512) and `WND2` (512×128). The 91 NWS records remain separate editorial inputs. The table groups visible subjects by primary theme. Add `NWS_` and `.PCX` to each suffix. Lettered alternates sometimes switch from a scene to a diagram, as in 013A/B.

| Primary theme | Count | Suffixes |
| --- | ---: | --- |
| Characters and interviews | 17 | `ANNA ATKN BRIX CASS EXIL HAJD JAKE JWIN LAB LORN MALK OBLU OLD ONRL RORY RRY1 SUSN` |
| Factions, regions and sky views | 16 | `BOR FRON GAL1 GALS HUB IMG1 IMG2 IMG3 IMG4 IMG5 IMG6 NEP RIP SOL TWI VTER` |
| Ships, fleets and flight hardware | 21 | `004 005 006 008 010 011B 013A 015B 016 023 024 025 040A 075B BURK LUX LUXA PR SHUT TRAD TYCO` |
| Stations, gates and installations | 27 | `001 003 007 014 017 019B 020 021 022 022B 075A 075C 076 076B 077 077B APTI BOR2 BORA CHMP HAL JUMP LUXB OPEN SIS SIS2 VEG2` |
| Disasters, explosions and alerts | 5 | `000 002 040B SUIT VIRS` |
| Logos, advertising and official bulletins | 20 | `009 BIH CLAS CMI CULT GAT GSBN LIT LSL MWB1 MWB2 NAVI NEB OBER PPS SG1 SG2 SOLG TKBK VICT` |
| Charts, routes and schematics | 11 | `011A 012 013B 015A 018A 018B 019A 080 MACH TECH VGRA` |

Keep TNS normal, breaking, exclusive and special banners in the E13 skin set (plain, A and G). Preserve the original text and broadcast order. Reuse character rigs across `NWS_HAJD`, `JOBGC51` and `JPIC_HAJ`, or `NWS_RORY` and `JPC_RORY`, after checking expression and framing.

## Job Board coverage

**172 pictures, 11 matched study slots, 161 remaining names.** Of 148 JOB-prefixed PCX entries, remove `JOBBTN` and `JOB_BKGD` for E13. The remaining 146 comprise 82 small pictures (81 ending in T plus `JOBGC51B`) and 64 large pictures. Add ten JPC and sixteen JPIC entries (20 small and six large together). These counts include travel, arena, character and shared art. The 93 JOB scripts require separate route checks.

| Slot | [Study](../assets/studies/briefings/r01) | Presentation | Base PCX stem |
| ---: | --- | --- | --- |
| 1 | hub | Hub Escort | `JOBI01T` |
| 2 | blockade | The Blockade | `JPC_I02T` |
| 3 | span | GalSpan Escort | `JOBI03T` |
| 4 | hospital | Hospital Emergency | `JOBI04T` |
| 5 | letzer | Ring Training at Alpha | `JOBI46T` |
| 6 | security | Security Breach | `JPICSAT` |
| 7 | europa | Ring Training in Sol | `JOBI44T` |
| 8 | combat | Combat Training | `JOBI45T` |
| 9 | mines | Investigate Mine Field | `JPICMINE` |
| 10 | convoy | Hub Escort wide | `JOBI01` |
| 11 | rescue | Hospital Emergency wide | `JOBI04` |

To reproduce, decode each indexed candidate at full size in memory. Map index zero to word zero, set bit 15 for other indices and pack the high five bits of R, G and B at shifts 10, 5 and 0. Hash little-endian words in row order with [64-bit FNV-1a](../tools/glide/materials.cpp). All eleven [draw keys](../tools/glide/job_board.h) matched. The [slot manifest](../tools/glide/briefings.py) uses 768×576 for slots 1–9 (128×128 source, 126×94 inset draw) and 1280×805 for 10–11 (256×256 source, 256×161 aperture). Retain [moving previews](../plan/contracts.md). All eleven studies need faithful remakes.

The ledger separates the **93 small and 68 large** unmatched names. Four byte-identical pairs reduce the full set to 168 distinct files. Preserve each lookup for `JOBBOR9T/JOBGAL9T`, `JOBDI09T/JOBFR26T`, `JOBGAL8T/JOBMYS9T` and `JOBI06/JPC_I06`. Check BC/GC story variants, I34–41 arena rounds and regional gate cards on both branches.

## Reference art, icons and sprite sheets

- **32 A/B pairs** use 64 different palettes. A is blue technical linework and B is a lit view. Eight additional A names are controls, stripes and the Bink/Miles marks. Keep attribution graphics separate from ship art.
- **Reuse 23 ship subjects.** Start with [Orion](../assets/studies/kite/r01) and [Mako](../assets/studies/sable/r01). Reuse ARCH, AXE, CLAY, CUTLAS, MACE, PEG, PHOEN, POS and WAR for the other nine pilots. Match BCRS, BDST, BFRG, BORCVN, BRMINE and GCRUIS, GSCVN, GSDEST, GSFRIG, GSMINE to the two fleets, plus CRGOFG and MEDFRG. SCIEN is another candidate. Use the [study library](../assets/studies) to render silhouette, line and lit passes from each original camera. Test the cargo and medical assets for slots 1/10 and 4/11 and fleet geometry against 013A, 023 and 075B. Verify hull identity before reuse.
- The eight other pairs (AGT, BORA, BRDISP, GSDISP, GSPAN, HUB, MYST, VEGAS) need location matching. Reuse [Alpha, Europa, Bora and GalSpan rooms](../assets/studies/rooms/r01) for matching interiors, lighting and terminal surrounds. Exterior views still need station models. Preserve the safe 4:3 composition within 4K.
- **47 of 49 ITM stems** have PCX twins (28 at 64×32 and 19 at 32×32). Trace `HELSRKTB` and `TRG` by draw. The 50 additional equipment pictures include identical `CORONA/CORONAM` and `EMPBURST/EMPMENU`. Separate the 35 cargo/inventory views from the seven E05 `ICN_` glyphs. Of 15 `*SHLD` files, `SMRTSHLD` is equipment. The 14 ship masks span 128×64, 128×128 and 256×256. Preserve alternate CUT and WAR spellings and all eleven WIRE views.
- **Loading and credits.** Purple `LOADING`, green `GLOADING`, amber `ALOADING` and `CREDITS` are 640×480 with four different palettes. E13 owns the secondary BKGLOD variants and progress pieces. E15 verifies credits timing. Keep the title, splash, wait and logo draws separate from the Bink intro.
- **Sheets.** E13 owns 186 station layers including AN, EN, EX, monitor and door variants, 26 additional sprite sheets and two four-cell map gate strips. Preserve odd bounds such as `BDIS_AN6` (128×1025) and `GDIS_M1B` (128×521). Sample UV rectangles and state transitions before splitting or pairing B variants. E11 checks `FOG1_01`–`32` against E12 effects in motion.
- **Sprite sheet uploads.** The [26 widget studies](../assets/studies/ui_widgets/r01) have [draw keys](../tools/glide/ui_widgets_keys.h) for whole sheets and single frames. Recorded draws of 22 other multi-frame menu sheets always match one frame, cropped and zero-padded to powers of two, never the whole sheet. The MNU records give four frames for the `SPR7` option frames (139×240) and `SLT_SPR4`/`5` (178×304). `SLT_SPR1`–`3` are single images. No menu record or executable string names the `GLD_SPR1`–`4`, `SCR`, `BSC` or `LGT` sheets, so their frame heights come from the artwork and no draw of them has been seen. Palette index zero is clear in every recorded upload whatever its color, which includes the two dark texels of `LGT6_SPR`.

## Base PCX ledger

One row per size and production group, split for readability. Append `.PCX` to each stem. Counts include aliases. Dimensions use width × height.

| Owner and group | Pixels | Count | Stems |
| --- | --- | ---: | --- |
| E05 cockpit mask | 256×256 | 1 | `BORAWIPE` |
| E05 status and target | 128×128 | 5 | `ARCHSHLD ORIOSHLD PEGSHLD PHNXSHLD PSDNSHLD` |
| E05 status and target | 128×64 | 3 | `CLAWSHLD CUTSHLD WARSHLD` |
| E05 status and target | 16×16 | 1 | `HUDFLASH` |
| E05 status and target | 256×256 | 14 | `BORAHUD1 BORAHUD2 BTL_SHLD CLY_SHLD CUT_SHLD GSPNHUDA GSPNHUDB GSPNHUDC GSPNHUDD LRG_TRGT MAKOHUDA MAKOHUDB MAKOSHLD MAP_TRGT` |
| E05 status and target | 256×256 | 13 | `MCE_SHLD WAR_SHLD WIRE_ARC WIRE_CLY WIRE_CUT WIRE_MAK WIRE_MHK WIRE_MSE WIRE_ORN WIRE_PEG WIRE_PHX WIRE_PSD WIRE_WHM` |
| E05 status and target | 32×32 | 3 | `HUDPAL RING2 RING2B` |
| E05 status and target | 64×32 | 7 | `ICN_BLAST ICN_HLASR ICN_LLASR ICN_RAIL ICN_SECO ICN_STNGR ICN_TCANN` |
| E05 status and target | 64×64 | 1 | `TESTRING` |
| E11 space | 256×256 | 14 | `FOGBLUE FOGCYAN FOGDBLU FOGGREEN FOGLORNG FOGLTGRN FOGRED FOGTEST FOGVIO MARSRENA NEB_1 NEB_2 NEB_3 NEB_4` |
| E11 space | 256×256 | 4 | `NEB_5 NEB_6 NEB_7 VENUSTER` |
| E11 space | 64×64 | 14 | `FOG1_01 FOG1_02 FOG1_03 FOG1_04 FOG1_05 FOG1_06 FOG1_07 FOG1_08 FOG1_09 FOG1_10 FOG1_11 FOG1_12 FOG1_13 FOG1_14` |
| E11 space | 64×64 | 14 | `FOG1_15 FOG1_16 FOG1_17 FOG1_18 FOG1_19 FOG1_20 FOG1_21 FOG1_22 FOG1_23 FOG1_24 FOG1_25 FOG1_26 FOG1_27 FOG1_28` |
| E11 space | 64×64 | 4 | `FOG1_29 FOG1_30 FOG1_31 FOG1_32` |
| E12 flash | 16×16 | 1 | `WHTFLASH` |
| E13 UI and panels | 100×154 | 1 | `SMALL320` |
| E13 UI and panels | 1024×64 | 1 | `GNW_WDW1` |
| E13 UI and panels | 128×128 | 2 | `HST_PNL3 PNL_100` |
| E13 UI and panels | 128×256 | 3 | `APLYBACK GPLYBACK PLAYBACK` |
| E13 UI and panels | 128×32 | 3 | `SLT_PNL1 SLT_PNL2 SLT_PNL3` |
| E13 UI and panels | 128×512 | 14 | `AHVYMNT AIVNTBTN AJOBBTN ALITEMNT AMEDMNT AOPTICON ASHP_BTN ASPCMNT ATORPMNT GHVYMNT GIVNTBTN GJOBBTN GLITEMNT GMEDMNT` |
| E13 UI and panels | 128×512 | 14 | `GSHP_BTN GSPCMNT GTORPMNT HVY_MNT IVNT_BTN JOBBTN LITE_MNT MED_MNT SHP_BTN SHP_HALO SLT_ICN1 SLT_ICN2 SLT_ICN3 SLT_ICN4` |
| E13 UI and panels | 128×512 | 5 | `SLT_ICN5 SLT_ICN6 SLT_ICN7 SPC_MNT TORP_MNT` |
| E13 UI and panels | 128×64 | 8 | `BORDERS2 COINS DOLLARS PLANET SATURN STARS SUN TACHY` |
| E13 UI and panels | 16×128 | 5 | `AAUDICON AUDICON GAUDICON HST_BTN1 HST_BTN2` |
| E13 UI and panels | 16×16 | 14 | `ABL_CNR ABR_CNR ATL_CNR ATR_CNR BL_CNR BR_CNR GBL_CNR GBR_CNR GBR_CNRPCX GTL_CNR GTR_CNR PAY1 PAY1B PAY2` |
| E13 UI and panels | 16×16 | 5 | `PAY2B PAY3 PAY3B TL_CNR TR_CNR` |
| E13 UI and panels | 16×64 | 4 | `LCD_LEFT LCD_OVAL LCD_RITE TMP_ICON` |
| E13 UI and panels | 198×84 | 2 | `HST_PNL1 PNL_198` |
| E13 UI and panels | 200×154 | 1 | `SM_BLOCK` |
| E13 UI and panels | 255×128 | 14 | `ASLTBTN1 ASLTBTN2 ASLTBTN3 GSLTBTN1 GSLTBTN2 GSLTBTN3 MNAVBTNR MNAV_BTN PSBTN_01 PSBTN_02 PSBTN_03 PSBTN_04 PSBTN_05 PSBTN_06` |
| E13 UI and panels | 255×128 | 11 | `PSBTN_07 PSBTN_08 PSBTN_09 PSBTN_10 PSBTN_LB PSBTN_LT PSBTN_RB PSBTN_RT SLT_BTN1 SLT_BTN2 SLT_BTN3` |
| E13 UI and panels | 256×128 | 14 | `ABTNWNDW ACFG_TAB ACPT_BTN AKRMPBTN ANAVBTN1 ANAVBTN2 ANAVBTN3 ANAVBTN4 ANAVBTN5 ANAVBTN6 ANAVBTN7 ANAVBTN8 ANAVBTN9 ANVBTN10` |
| E13 UI and panels | 256×128 | 14 | `ANVBTN11 AOPTTAB AOPT_TAB ARENDER1 BTN_WNDW CFG_TAB CNFG_BTN GBTNWNDW GCFG_TAB GKRMPBTN GNAVBTN1 GNAVBTN2 GNAVBTN3 GNAVBTN4` |
| E13 UI and panels | 256×128 | 14 | `GNAVBTN5 GNAVBTN6 GNAVBTN7 GNAVBTN8 GNAVBTN9 GNVBTN10 GNVBTN11 GOPT_TAB GPR_WDW1 GRENDER1 IPX_BTN KRMP_BTN LINE_PEG MPBW_BTN` |
| E13 UI and panels | 256×128 | 14 | `MPH_BTN1 MPH_BTN2 MPLYRBTN MP_TAB2 MP_TAB_B MP_TAB_T NAVBTN10 NAVBTN11 NAVBTNG3 NAV_BTN1 NAV_BTN2 NAV_BTN3 NAV_BTN4 NAV_BTN5` |
| E13 UI and panels | 256×128 | 14 | `NAV_BTN6 NAV_BTN7 NAV_BTN8 NAV_BTN9 NVBTNG10 OPT_TAB OPT_TABG PLR_BTN1 PLR_BTN2 PLR_BTN3 PLR_BTN4 PLR_BTN5 RENDER1 SLOTTMP1` |
| E13 UI and panels | 256×128 | 3 | `SLOTTMP2 SLT_BT04 SLT_BT05` |
| E13 UI and panels | 256×256 | 14 | `AGNWBTN1 ATNSBKNS ATNSEXCL ATNSNORM ATNSSPCL ATXTWNDW A_BINK A_MILES BGD01 BGD02 BRLOGOBK GGNWBTN1 GLD_WDW2 GNW_BTN1` |
| E13 UI and panels | 256×256 | 14 | `GSLOGOB2 GSLOGOBK GTNSBKNS GTNSEXCL GTNSNORM GTNSSPCL GTXTWNDW MP_TABG SPLOGOBK TACHNEWS TECHBK TNS_BKNS TNS_EXCL TNS_FINA` |
| E13 UI and panels | 256×256 | 3 | `TNS_NORM TNS_SPCL TXT_WNDW` |
| E13 UI and panels | 256×32 | 3 | `GLASS200 GRAD_L2R GRAD_R2L` |
| E13 UI and panels | 256×512 | 6 | `GPR_WDW2 GPR_WDW3 L_WINDOW PUR_LWND PUR_RWND R_WINDOW` |
| E13 UI and panels | 256×64 | 14 | `APLYBCK1 APLYBCK2 AVBACK1 AVBACK2 A_STRIP2 A_STRIPE GPLYBCK1 GPLYBCK2 GVBACK1 GVBACK2 G_STRIP2 G_STRIPE MPTXTBX1 MPTXTBX3` |
| E13 UI and panels | 256×64 | 7 | `PLAYBCK1 PLAYBCK2 PNL_206 STRIPE STRIPE2 VOLBACK1 VOLBACK2` |
| E13 UI and panels | 32×128 | 14 | `ACTV_BTN AGHWBTN1 AREC2 AREC3 ARENDER2 ASM_BTN GHW_BTN1 GPR_BTN1 GREC2 GREC3 GRENDER2 GSM_BTN MPBL_ARW MPBR_ARW` |
| E13 UI and panels | 32×128 | 10 | `MPH_TTYP MPSL_ARW MPSR_ARW PIP_BTNS REC2 REC3 RENDER2 SLT_BT01 SLT_BT02 SM_BTN` |
| E13 UI and panels | 32×256 | 9 | `AKRMPSL1 AKRMPSL2 GKRMPSL1 GKRMPSL2 KRMPSLD1 KRMPSLD2 SLT_HVY SLT_LGT SLT_MED` |
| E13 UI and panels | 32×32 | 14 | `AARRWDN AARRWLFT AARRWRT AARRWUP AARRW_DN AARRW_LT AARRW_RT AARRW_UP ANAROW1 ANAROW2 ANAROW3 ANAROWX ANAROWY ANEWARW1` |
| E13 UI and panels | 32×32 | 14 | `ANEWARW2 ANEWARW3 ANEWARWX ANEWARWY AREC1 ARRW_DN ARRW_LFT ARRW_RT ARRW_UP GARRWDN GARRWLFT GARRWRT GARRWUP GNAROW1` |
| E13 UI and panels | 32×32 | 14 | `GNAROW2 GNAROW3 GNAROWX GNAROWY GREC1 HND_GRAB NEWAROW1 NEWAROW2 NEWAROW3 NEWAROWX NEWAROWY REC1 TEMPCRS1 TEMPCRS2` |
| E13 UI and panels | 32×512 | 2 | `PEG_SLT1 PEG_TORP` |
| E13 UI and panels | 32×64 | 14 | `ABCKBTNS ADNARRW AFWDBTNS ALFARRW ARTARRW AUPARRW AVOLSLDR BCK_BTNS DN_ARRW FWD_BTNS GBCKBTNS GDNARRW GFWDBTNS GLFARRW` |
| E13 UI and panels | 32×64 | 7 | `GRTARRW GUPARRW GVOLSLDR LF_ARRW RT_ARRW UP_ARRW VOL_SLDR` |
| E13 UI and panels | 36×128 | 3 | `SB_MINUS SB_PLUS SB_RFSH` |
| E13 UI and panels | 512×128 | 11 | `AITMWNDW GHW_WDW2 GITMWNDW GJB_WDW3 GLD_WDW1 ITM_WNDW NWS_WND2 POPUP PUR_BWND SLOTTEMP STORES` |
| E13 UI and panels | 512×256 | 9 | `AMNUDLG AVIDSCRN GMNUDLG GVIDSCRN MNUDLG MNUDLGG MPPLYR_S MPSHIP_S VID_SCRN` |
| E13 UI and panels | 512×512 | 14 | `AL_BAR AL_BAR2 AWNGWDW1 GJB_WDW1 GJB_WDW2 GJB_WDW4 GL_BAR GL_BAR2 GNW_WDW2 GWNGWDW1 IPX_BCK L_BAR L_BAR2 NWS_WND1` |
| E13 UI and panels | 512×512 | 3 | `NWS_WND3 SLT_ODDS WNG_WDW1` |
| E13 UI and panels | 512×64 | 1 | `X_BUTN` |
| E13 UI and panels | 640×480 | 14 | `ABKGLOD2 ADBFBKGD AGALMAP AGAL_MAP AIVNTBKG AJOBBKGD ANEWSBKG AOPTNBKG ASHIPBUY ASTATBKG AWNGBKGD AWNGWDW2 BKGLOD2G BKG_LOD2` |
| E13 UI and panels | 640×480 | 14 | `BKG_STAT BSB_BKGD DBF_BKGD DEBRIEF2 GAL_BKGD GAL_MAP GBKGLOD2 GDBFBKGD GGAL_MAP GHW_BKGD GIVNTBKG GJB_BKGD GJOBBKGD GNEWSBKG` |
| E13 UI and panels | 640×480 | 14 | `GNW_BKGD GOPTNBKG GPR_BKGD GSB_BKGD GSHIPBUY GSTATBKG GWNGBKGD GWNGWDW2 HWR_BKGD IVNT_BKG JOB_BKGD KEY13BNA MAP_BKGD MOVE` |
| E13 UI and panels | 640×480 | 14 | `MP_BW MP_DM MP_HOST MP_HOST2 MP_IPX MP_LOG MULTI1 MULTI2 MULTI3A M_CNNCT NEWSTEST NEWS_BKG OPTNBKGG OPTN_BKG` |
| E13 UI and panels | 640×480 | 6 | `SHIP_BUY SLOT_BKG SLT_BKGD STAT_BKG WNG_BKGD WNG_WDW2` |
| E13 UI and panels | 64×128 | 7 | `ADEACBTN AGHWBTN2 ARENDER3 DEAC_BTN GHW_BTN2 GRENDER3 RENDER3` |
| E13 UI and panels | 64×256 | 9 | `AICONBTN GHW_WDW1 GICONBTN HWR_SLOT HWR_SLT2 ICON_BTN OPT_ICON SLT_BT03 SLT_BT06` |
| E13 UI and panels | 64×32 | 6 | `ALEFT_B ARIGHT_B GLEFT_B GRIGHT_B LEFT_B RIGHT_B` |
| E13 UI and panels | 64×512 | 2 | `MES_BUTN SLT_TRP` |
| E13 UI and panels | 64×64 | 14 | `AAUDIO1 ADIFF_1 ADIFF_2 ADIFF_3 ADUPFULL ADUPHALF AJOYSTCK AKEYBRD AMIKE1 AMOUSE1 ARUDDER1 ASHWOBJ1 ATEXTOFF ATEXT_ON` |
| E13 UI and panels | 64×64 | 14 | `ATHRTLE1 AUDIO1 AUDIO2 AUD_OFF AUD_ON AVOICE1 AVON1 A_AUD_ON A_FF_JOY A_REVAX1 A_REVAX2 BINKLOGO BORDERS DIFF_1` |
| E13 UI and panels | 64×64 | 14 | `DIFF_2 DIFF_3 DUP_FULL DUP_HALF FF_JOY GAUDIO1 GDIFF_1 GDIFF_2 GDIFF_3 GDUPFULL GDUPHALF GJOYSTCK GKEYBRD1 GLAREOFF` |
| E13 UI and panels | 64×64 | 14 | `GLARE_ON GMIKE1 GMOUSE1 GRUDDER1 GSHWOBJ1 GTEXTOFF GTEXT_ON GTHRTLE1 GVOICE1 GVON1 G_AUD_ON G_FF_JOY G_REVAX1 G_REVAX2` |
| E13 UI and panels | 64×64 | 14 | `JOYSTCK1 JOYSTCK2 KEYBRD1 KEYBRD2 MIKE1 MIKE2 MOUSE1 MOUSE2 MPTXTBX2 OFF_STAR ON_BLUR ON_DBRS ON_NEB ON_PLNT` |
| E13 UI and panels | 64×64 | 14 | `REVAX1 REVAX2 RUDDER1 RUDDER2 SHOWOBJ1 SHOWOBJ2 TEXT_OFF TEXT_ON THRTTLE1 THRTTLE2 VOICE1 VOICE2 VON1 VON2` |
| E13 UI and panels | 64×64 | 1 | `VONBOX` |
| E13 UI and panels | 64×8 | 3 | `PBAR PBARMAT PBARMAT2` |
| E13 UI and panels | 8×8 | 1 | `GALGEN` |
| E13 UI and panels | 96×512 | 3 | `AWINGBTN GWINGBTN WINGBTN` |
| E13 exceptions | 128×128 BMP | 1 | `SKIN` |
| E13 exceptions | No raster | 1 | `SPACE` |
| E13 font sheets | 290×240 | 1 | `TAHB_10` |
| E13 font sheets | 340×320 | 1 | `VER_11` |
| E13 font sheets | 351×225 | 3 | `SHDW_08 SHDW_08B SHDW_10` |
| E13 font sheets | 408×257 | 1 | `CRYST_12` |
| E13 font sheets | 410×304 | 1 | `TERM_12` |
| E13 font sheets | 444×352 | 1 | `ERA_16` |
| E13 font sheets | 477×257 | 2 | `SHDW_12 SHDW_14` |
| E13 font sheets | 640×321 | 2 | `COMP_16 SHDW_16` |
| E13 font sheets | 640×480 | 9 | `ARIAL_12 ARIAL_16 AVA_10B AVA_12B AVA_14B LCD_07 LCD_10 SERP_12B TERM_16` |
| E13 map sprites | 32×128 | 2 | `GATE1 GATE2` |
| E13 map sprites | 32×64 | 1 | `MAP_ICNS` |
| E13 sprite sheets | 128×256 | 1 | `GLD_SPR3` |
| E13 sprite sheets | 16×128 | 1 | `SCR4_SPR` |
| E13 sprite sheets | 16×16 | 3 | `SLT_SPR1 SLT_SPR2 SLT_SPR3` |
| E13 sprite sheets | 16×256 | 1 | `SCR3_SPR` |
| E13 sprite sheets | 256×256 | 3 | `AGLDSPR7 GGLDSPR7 GLD_SPR7` |
| E13 sprite sheets | 256×512 | 2 | `SLT_SPR4 SLT_SPR5` |
| E13 sprite sheets | 32×128 | 3 | `GLD_SPR2 SCR2_SPR SCR5_SPR` |
| E13 sprite sheets | 32×256 | 2 | `GLD_SPR1 SCR1_SPR` |
| E13 sprite sheets | 32×512 | 2 | `BSC1_SPR BSC2_SPR` |
| E13 sprite sheets | 32×64 | 1 | `SCR6_SPR` |
| E13 sprite sheets | 4×16 | 1 | `LGT5_SPR` |
| E13 sprite sheets | 4×8 | 4 | `LGT2_SPR LGT3_SPR LGT4_SPR LGT6_SPR` |
| E13 sprite sheets | 64×512 | 1 | `GLD_SPR4` |
| E13 sprite sheets | 8×18 | 1 | `LGT1_SPR` |
| E13 station background | 640×480 | 1 | `GALBK` |
| E13 station layers | 128×1024 | 14 | `AGT_MN1 AGT_MN2 AGT_MN4 BDIS_M2 BOR_EN BOR_EX BOR_MN4 FRNT_AN5 FRNT_M1 FRNT_M4 GALEXT GALMON1 GALMON2 GDIS_M4` |
| E13 station layers | 128×1024 | 7 | `HUB_EN HUB_M1 HUB_M2 HUB_M4 QUAR_AN2 QUAR_M3 QUAR_M4` |
| E13 station layers | 128×1025 | 1 | `BDIS_AN6` |
| E13 station layers | 128×2048 | 7 | `AGT_EX BDIS_EX BDOR1_SPR BDOR2_SPR GDIS_EX QUAR_AN3 QUAR_EX` |
| E13 station layers | 128×256 | 8 | `BDIS_M4B FRNT_M4B GALMON4B HUB_M5B HUB_SL4B QUAR_AN4 QUAR_M2B QUAR_M4B` |
| E13 station layers | 128×512 | 14 | `AGT_MN1B AGT_MN2B AGT_MN4B BDIS_EXB BDIS_M2B BDIS_M4 BDOR1_BTN BDOR2_BTN BOR_AN1 BOR_ENB BOR_EXB BOR_MN4B FRNT_AN1 FRNT_AN4` |
| E13 station layers | 128×512 | 14 | `FRNT_ENB FRNT_EXB FRNT_M1B FRNT_M5 GALMON1B GALMON2B GALMON4 GDIS_AN4 GDIS_M4B HUB_AN2 HUB_AN3 HUB_ENB HUB_M1B HUB_M2B` |
| E13 station layers | 128×512 | 5 | `HUB_M4B HUB_M5 HUB_SL4 QUAR_M2 QUAR_M3B` |
| E13 station layers | 128×521 | 1 | `GDIS_M1B` |
| E13 station layers | 128×896 | 1 | `GDIS_M1` |
| E13 station layers | 16×128 | 1 | `GDIS_AN2` |
| E13 station layers | 16×32 | 2 | `BOR_AN7 GDIS_AN1` |
| E13 station layers | 254×2048 | 1 | `HUB_EX` |
| E13 station layers | 256×1024 | 12 | `AGT_EN BDIS_AN4 BDIS_EN BOR_MN2B FRNT_AN3 FRNT_EN FRNT_EX FRNT_M2 GDIS_AN3 GDIS_M2B HUB_EXB QUAR_ENB` |
| E13 station layers | 256×2048 | 6 | `BOR_MN2 GALENT GDIS_EN GDIS_M2 QUAR_AN5 QUAR_EN` |
| E13 station layers | 256×3072 | 1 | `BOR_PRT` |
| E13 station layers | 256×512 | 7 | `AGT_ENB BDIS_AN5 BDIS_ENB FRNT_M2B GALENTB GDIS_ENB HUB_AN1` |
| E13 station layers | 32×1024 | 1 | `GALMON5` |
| E13 station layers | 32×128 | 7 | `BDIS_AN2 GALAN3 GALAN4 HUB_AN4 HUB_AN5 HUB_AN6 HUB_AN7` |
| E13 station layers | 32×256 | 2 | `GALAN6 HUB_SL2B` |
| E13 station layers | 32×32 | 2 | `BOR_AN6 GALAN2` |
| E13 station layers | 32×512 | 5 | `AGT_AN2 AGT_AN3 GALMON5B GDIS_AN5 HUB_SL2` |
| E13 station layers | 640×480 | 7 | `AGT_BK BDIS_BK BOR_BK FRNT_BK GDIS_BK HUB_BK QUAR_BK` |
| E13 station layers | 64×1024 | 3 | `BDIS_M3 GALMON3 QUAR_AN1` |
| E13 station layers | 64×128 | 1 | `BOR_AN10` |
| E13 station layers | 64×16 | 1 | `BDIS_LC3` |
| E13 station layers | 64×256 | 14 | `AGT_AN4 AGT_AN5 AGT_MN3B AGT_MN5B BDIS_M1B BDIS_M5B BOR_AN3 BOR_AN5 BOR_MN1B BOR_MN3B BOR_MN5B FRNT_M3B FRNT_M5B GALAN5` |
| E13 station layers | 64×256 | 7 | `GDIS_M3B GDIS_M5B HUB_M3B HUB_SL1B HUB_SL3B QUAR_M1B QUAR_M5B` |
| E13 station layers | 64×32 | 5 | `BDIS_LC1 BDIS_LC2 BDIS_LC4 BOR_AN9 GALAN1` |
| E13 station layers | 64×512 | 14 | `AGT_AN1 AGT_EXB AGT_MN3 AGT_MN5 BDIS_AN1 BDIS_AN3 BDIS_M1 BDIS_M3B BDIS_M5 BOR_AN2 BOR_AN4 BOR_MN1 BOR_MN3 BOR_MN5` |
| E13 station layers | 64×512 | 12 | `FRNT_AN2 FRNT_M3 GALEXTB GDIS_EXB GDIS_M3 GDIS_M5 HUB_M3 HUB_SL1 HUB_SL3 QUAR_EXB QUAR_M1 QUAR_M5` |
| E13 station layers | 64×64 | 1 | `BOR_AN8` |
| E13 station layers | 68×32 | 1 | `FRNT_PC1` |
| E13 station layers | 88×512 | 1 | `GALMON3B` |
| E14 Jake strips | 256×10240 | 3 | `JAKE JAKEA JAKEG` |
| E14 cargo | 128×128 | 14 | `BORA_CD CMP_CORE DATAPACK DROID ENG_CORE IVNT_ITM IVNT_TMP I_ART I_B_CRYS I_CARGO1 I_CARGO2 I_CARGO3 I_CARGO4 I_CONTRA` |
| E14 cargo | 128×128 | 14 | `I_FOOD I_G_CRYS I_KC2 I_LASER I_MED I_MINING I_O_CRYS I_R_CRYS I_SENSOR I_SPARE I_SPCJNK I_TCOIL I_TRADE I_V_CRYS` |
| E14 cargo | 128×128 | 7 | `I_W_CRYS KC2_CASE LASER PROCESS RIPSTAR STEALTH VACUUM` |
| E14 character and splash art | 640×480 | 3 | `FACE PLWAIT SPLASH` |
| E14 comm frames | 128×128 | 14 | `AGTSPK1 AGTSPK2 AGTSPK3 AGTSPK4 BERNSPK1 BERNSPK2 BERNSPK3 BERNSPK4 BORAFSP1 BORAFSP2 BORAFSP3 BORAFSP4 BORAMSP1 BORAMSP2` |
| E14 comm frames | 128×128 | 14 | `BORAMSP3 BORAMSP4 BOSDSPK1 BOSDSPK2 BOSDSPK3 BOSDSPK4 CATHSPK1 CATHSPK2 CATHSPK3 CATHSPK4 CELSPEK1 CELSPEK2 CELSPEK3 CELSPEK4` |
| E14 comm frames | 128×128 | 14 | `DEMNSPK1 DEMNSPK2 DEMNSPK3 DEMNSPK4 DORSPK1 DORSPK2 DORSPK3 DORSPK4 GALGEN1 GALGEN2 GALGEN3 GALGEN4 IXU3SPK1 IXU3SPK2` |
| E14 comm frames | 128×128 | 14 | `IXU3SPK3 IXU3SPK4 IXU4SPK1 IXU4SPK2 IXU4SPK3 IXU4SPK4 IXUSPEK1 IXUSPEK2 IXUSPEK3 IXUSPEK4 KCSPEK1 KCSPEK2 KCSPEK3 KCSPEK4` |
| E14 comm frames | 128×128 | 14 | `MADSPK1 MADSPK2 MADSPK3 MADSPK4 MERCSPK1 MERCSPK2 MERCSPK3 MERCSPK4 MISHSPK1 MISHSPK2 MISHSPK3 MISHSPK4 NOLTSPK1 NOLTSPK2` |
| E14 comm frames | 128×128 | 14 | `NOLTSPK3 NOLTSPK4 OBUSPK1 OBUSPK2 OBUSPK3 OBUSPK4 PIRASPK1 PIRASPK2 PIRASPK3 PIRASPK4 PIXISPK1 PIXISPK2 PIXISPK3 PIXISPK4` |
| E14 comm frames | 128×128 | 14 | `RANDSPK1 RANDSPK2 RANDSPK3 RANDSPK4 RYANSPK1 RYANSPK2 RYANSPK3 RYANSPK4 SAMSPK1 SAMSPK2 SAMSPK3 SAMSPK4 SOLCOM1 SOLCOM2` |
| E14 comm frames | 128×128 | 14 | `SOLCOM3 SOLCOM4 SOLMAN1 SOLMAN2 SOLMAN3 SOLMAN4 SUSPK1 SUSPK2 SUSPK3 SUSPK4 TARASPK1 TARASPK2 TARASPK3 TARASPK4` |
| E14 comm frames | 128×128 | 12 | `TORASPK1 TORASPK2 TORASPK3 TORASPK4 WING1SP1 WING1SP2 WING1SP3 WING1SP4 WING2SPA WING2SPB WING2SPC WING2SPD` |
| E14 comm stills | 128×128 | 14 | `FAGTSPK FBERNSPK FBORAFSP FBORAMSP FBOSDSPK FCATHSPK FCELSPEK FDEMNSPK FDORSPK FGALGEN FIXU3SPK FIXU4SPK FIXUSPEK FJAKEFAC` |
| E14 comm stills | 128×128 | 13 | `FKCSPEK FMADSPK FMERCSPK FMISHSPK FNOLTSPK FPIRASPK FPIXISPK FRANDSPK FRYANSPK FSUSPK FTARASPK FTORASPK JAKEFACE` |
| E14 item twins | 32×32 | 14 | `AMMOHOLD BURNCARD BURNDEVC ENCMBSCN ENFOGRDR EWJAMING EXAFBURN KYSIGSCN LATTHRST LOCKDEFN LOCKWARN PIPCARD RADSCREN SHLDMNGT` |
| E14 item twins | 32×32 | 5 | `SMRTSHLD SPEDINCR TARGCARD TRCKENHN WEPNMGMT` |
| E14 item twins | 64×32 | 14 | `CRNADEVC CUTLASER DEIMSLSR EMPBURST FISTMISL GLINTLSR HELOSRKT INDUSLSR INRTMINE MNINGLSR MSLHEAVY MSLSWARM PLASBOLT PLASBOMB` |
| E14 item twins | 64×32 | 14 | `PLASCHRG PLASRCKT POWRMINE PULSRLSR RAIL_GUN RMOTMINE SECOTORP SHLDDIRP SHLDMINE SLAGMISL TESLADRT TITBLAST TRACWAVE XCMBTLSR` |
| E14 remaining job art | 128×128 | 14 | `JOBB05T JOBB09T JOBB10T JOBB13T JOBB18T JOBB24T JOBB31T JOBBC01T JOBBC03T JOBBC04T JOBBC05T JOBBC06T JOBBC07T JOBBC08T` |
| E14 remaining job art | 128×128 | 14 | `JOBBC09T JOBBC10T JOBBC11T JOBBC12T JOBBC41T JOBBOR7T JOBBOR8T JOBBOR9T JOBDI08T JOBDI09T JOBDI10T JOBFR24T JOBFR25T JOBFR26T` |
| E14 remaining job art | 128×128 | 14 | `JOBFR27T JOBG07T JOBG16T JOBG22T JOBG23T JOBG26T JOBG32T JOBGAL7T JOBGAL8T JOBGAL9T JOBGC01T JOBGC02T JOBGC03T JOBGC04T` |
| E14 remaining job art | 128×128 | 14 | `JOBGC05T JOBGC06T JOBGC07T JOBGC08T JOBGC10T JOBGC41T JOBGC51B JOBGC51T JOBI12T JOBI14T JOBI19T JOBI20T JOBI21T JOBI25T` |
| E14 remaining job art | 128×128 | 14 | `JOBI27T JOBI28T JOBI29T JOBI30T JOBI33T JOBI34T JOBI35T JOBI36T JOBI37T JOBI38T JOBI39T JOBI40T JOBI41T JOBI47T` |
| E14 remaining job art | 128×128 | 14 | `JOBI48T JOBMYS8T JOBMYS9T JOBNE24T JOBNE25T JOBNE26T JPC_G17 JPC_I06T JPC_I11 JPC_MALT JPC_RORY JPICBASE JPICBORA JPICFRIG` |
| E14 remaining job art | 128×128 | 9 | `JPICHALY JPICKUIP JPICTRING JPICTRNG JPIC_HAJ JPIC_LAK JPIC_LOR JPIC_MAL JPIC_ONR` |
| E14 remaining job art | 256×256 | 14 | `JOBB09 JOBBC01 JOBBC03B JOBBC03C JOBBC03D JOBBC05 JOBBC07 JOBBOR07 JOBBOR08 JOBBOR09 JOBCASS JOBCASSB JOBCNGRT JOBDIS08` |
| E14 remaining job art | 256×256 | 14 | `JOBDIS09 JOBDIS10 JOBFOG JOBFRN24 JOBFRN25 JOBFRN26 JOBFRN27 JOBG16 JOBGAL07 JOBGAL08 JOBGAL09 JOBGC01 JOBGC01B JOBGC04` |
| E14 remaining job art | 256×256 | 14 | `JOBGC06 JOBGC51 JOBI01B JOBI03 JOBI06 JOBI11 JOBI19 JOBI25 JOBI34A JOBI34B JOBI35A JOBI35B JOBI36 JOBI37` |
| E14 remaining job art | 256×256 | 14 | `JOBI38 JOBI39 JOBI40A JOBI40B JOBI41 JOBMYS08 JOBMYS09 JOBNEU24 JOBNEU25 JOBNEU26 JOBSING JOBSING2 JOBSING3 JOBWING` |
| E14 remaining job art | 256×256 | 12 | `JOB_BDST JOB_GAIA JOB_GDST JOB_GFRG JOB_GSCV JOB_VOID JPC_I02 JPC_I06 JPC_I21 JPC_LAK1 JPICBURK JPICHAL2` |
| E14 study match | 128×128 | 9 | `JOBI01T JOBI03T JOBI04T JOBI44T JOBI45T JOBI46T JPC_I02T JPICMINE JPICSAT` |
| E14 study match | 256×256 | 2 | `JOBI01 JOBI04` |
| E14 loading and credits | 1024×128 | 1 | `TITLE` |
| E14 loading and credits | 640×480 | 4 | `ALOADING CREDITS GLOADING LOADING` |
| E14 news | 256×256 | 14 | `NWS_000 NWS_001 NWS_002 NWS_003 NWS_004 NWS_005 NWS_006 NWS_007 NWS_008 NWS_009 NWS_010 NWS_011A NWS_011B NWS_012` |
| E14 news | 256×256 | 14 | `NWS_013A NWS_013B NWS_014 NWS_015A NWS_015B NWS_016 NWS_017 NWS_018A NWS_018B NWS_019A NWS_019B NWS_020 NWS_021 NWS_022` |
| E14 news | 256×256 | 14 | `NWS_022B NWS_023 NWS_024 NWS_025 NWS_040A NWS_040B NWS_075A NWS_075B NWS_075C NWS_076 NWS_076B NWS_077 NWS_077B NWS_080` |
| E14 news | 256×256 | 14 | `NWS_ANNA NWS_APTI NWS_ATKN NWS_BIH NWS_BOR NWS_BOR2 NWS_BORA NWS_BRIX NWS_BURK NWS_CASS NWS_CHMP NWS_CLAS NWS_CMI NWS_CULT` |
| E14 news | 256×256 | 14 | `NWS_EXIL NWS_FRON NWS_GAL1 NWS_GALS NWS_GAT NWS_GSBN NWS_HAJD NWS_HAL NWS_HUB NWS_IMG1 NWS_IMG2 NWS_IMG3 NWS_IMG4 NWS_IMG5` |
| E14 news | 256×256 | 14 | `NWS_IMG6 NWS_JAKE NWS_JUMP NWS_JWIN NWS_LAB NWS_LIT NWS_LORN NWS_LSL NWS_LUX NWS_LUXA NWS_LUXB NWS_MACH NWS_MALK NWS_MWB1` |
| E14 news | 256×256 | 14 | `NWS_MWB2 NWS_NAVI NWS_NEB NWS_NEP NWS_OBER NWS_OBLU NWS_OLD NWS_ONRL NWS_OPEN NWS_PPS NWS_PR NWS_RIP NWS_RORY NWS_RRY1` |
| E14 news | 256×256 | 14 | `NWS_SG1 NWS_SG2 NWS_SHUT NWS_SIS NWS_SIS2 NWS_SOL NWS_SOLG NWS_SUIT NWS_SUSN NWS_TECH NWS_TKBK NWS_TRAD NWS_TWI NWS_TYCO` |
| E14 news | 256×256 | 5 | `NWS_VEG2 NWS_VGRA NWS_VICT NWS_VIRS NWS_VTER` |
| E14 other equipment | 32×32 | 6 | `AFTRBRN CLOAKB LPIPB SCRAMB SMRTSLDB TARGB` |
| E14 other equipment | 64×32 | 14 | `BLAST BLOSSM BURSTL CLOAK CLUSTERR CORONA CORONAM EMP EMPMENU EMPPOD EXAFTERB GABLAST GAT GBLAST` |
| E14 other equipment | 64×32 | 14 | `GFORTIS GHEAVYL GHELIOS GLIGHTL GMEDL GSECO GSHIELD HEAVYL HELIOS HELOSMSL KEYSIG KYSIGSC LIGHTL LIMPM` |
| E14 other equipment | 64×32 | 14 | `LPIP MEDL PLASMA RADDEC RAIL REMMINE SARGGEN SCRAM SECO SGPOD SMARTG SMRTDF SMRTSLD STING` |
| E14 other equipment | 64×32 | 2 | `TARG TRACWV` |
| E14 other portrait | 128×128 | 1 | `CL1B` |
| E14 previews | 159×112 | 10 | `MP_PRV1A MP_PRV1B MP_PRV2A MP_PRV2B MP_PRV3A MP_PRV3B MP_PRV4A MP_PRV4B MP_PRV5A MP_PRV6A` |
| E14 reference pairs | 256×256 | 14 | `A_AGT A_ARCH A_AXE A_BCRS A_BDST A_BFRG A_BORA A_BORCVN A_BRDISP A_BRMINE A_CLAY A_CRGOFG A_CUTLAS A_GCRUIS` |
| E14 reference pairs | 256×256 | 14 | `A_GSCVN A_GSDEST A_GSDISP A_GSFRIG A_GSMINE A_GSPAN A_HUB A_MACE A_MAKO A_MEDFRG A_MYST A_ORION A_PEG A_PHOEN` |
| E14 reference pairs | 256×256 | 14 | `A_POS A_SCIEN A_VEGAS A_WAR B_AGT B_ARCH B_AXE B_BCRS B_BDST B_BFRG B_BORA B_BORCVN B_BRDISP B_BRMINE` |
| E14 reference pairs | 256×256 | 14 | `B_CLAY B_CRGOFG B_CUTLAS B_GCRUIS B_GSCVN B_GSDEST B_GSDISP B_GSFRIG B_GSMINE B_GSPAN B_HUB B_MACE B_MAKO B_MEDFRG` |
| E14 reference pairs | 256×256 | 8 | `B_MYST B_ORION B_PEG B_PHOEN B_POS B_SCIEN B_VEGAS B_WAR` |
| E14 regional plates | 128×128 | 1 | `MEGAGATE` |
| E14 regional plates | 256×256 | 2 | `DISPSTN DISPUTE` |
| E14 roster | 92×92 | 14 | `WING00 WING01 WING01A WING02 WING03 WING04 WING05 WING06 WING07 WING08 WING09 WING10 WING11 WING12` |
| E14 roster | 92×92 | 8 | `WING13 WING14 WING15 WING16 WING17 WING18 WING19 WING20` |
| E14 ship views | 256×256 | 11 | `ARCHANGL BTLAX CLAYMR CUTLAS MACE MAKO ORION PEGASUS PHOENX POSEID WARHMR` |
| E14 ship views | 256×512 | 5 | `BLADE CLAW CUTLASS MOHAWK WARHAMMR` |

# HUD and cockpit reuse inventory

This is the E05.1 record. It lists all 13 HUD definitions in the Steam edition, the 11 player cockpits and how much of either is shared. It was made by reading `TACHYON.PFF` and the loose game files without changing them. Only names, sizes, hashes and layout measurements are recorded here.

**Result.** Every flyable ship has its own cockpit model. None of the nine ships after the Orion and Mako reuses either of those cockpits. The HUDs do share work: eleven are live, in three layout families, and two are leftovers that no ship uses.

## Ship by ship

Each ship definition names its cockpit model, its glass and its HUD. Several file names do not match the ship shown to the player. `PEGASUS.DES` is the Archangel, `BLADE.DES` is the Pegasus and `SCARAB.DES` is the Claymore.

| Ship | Definition | Cockpit model | Glass model | HUD | Shield silhouette | HUD family | Remastered cockpit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Orion | `ORION.DES`, `ORIONAGT.DES` | `ORN_VC.PAK` | `ORIONGLS` | `ORION.HUD` | `ORIOSHLD` | Violet | [Kite 07](../assets/studies/cabin/r01/forward.png) |
| Poseidon | `CLAWF.DES` | `CLAW_VC.PAK` | `CLAWGLAS` | `CLAW.HUD` | `PSDNSHLD` | Violet | [Poseidon](../assets/studies/poseidon/r01/cabin/forward.png) |
| Pegasus | `BLADE.DES` | `BL_CPIT.PAK` | `BLADEGLS` | `BLADE.HUD` | `PEGSHLD` | Violet | [Pegasus](../assets/studies/pegasus/r01/cabin/forward.png) |
| Phoenix | `PHOENIX.DES` | `PHOXCPIT.PAK` | `PHOXGLAS` | `PHOENIX.HUD` | `PHNXSHLD` | Violet | [Phoenix 52](../assets/studies/phoenix/r01/cabin/forward.png) |
| Archangel | `PEGASUS.DES` | `PEGAS_VC.PAK` | `PEGASGLS` | `ARCHANGL.HUD` | `ARCHSHLD` | Violet | [Archangel](../assets/studies/archangel/r01/cabin/forward.png) |
| Mako | `MAKOAGT.DES`, `WASPF.DES` | `WASPCPIT.PAK` | None | `MAKO.HUD` | `MAKOSHLD` | Green | [Sable 18](../assets/studies/sable/r01/cabin/forward.png) |
| Cutlass | `CUTLASS.DES` | `CUT_CAN.PAK` | `CUTLSGLS` | `CUTLASS.HUD` | `CUT_SHLD` | Orange | [Cutlass](../assets/studies/cutlass/r01/cabin/forward.png) |
| Battleaxe | `MOHAWK.DES` | `MHCPIT.PAK` | `MOHWKGLS` | `BATTLAXE.HUD` | `BTL_SHLD` | Orange | [Battleaxe](../assets/studies/battleaxe/r01/cabin/forward.png) |
| Mace | `MACE.DES` | `MACECPIT.PAK` | `MACEGLAS` | `MACE.HUD` | `MCE_SHLD` | Orange | [Mace 44](../assets/studies/mace/r01/cabin/forward.png) |
| Claymore | `SCARAB.DES` | `SCB_C.PAK` | `SCARBGLS` | `CLAYMORE.HUD` | `CLY_SHLD` | Orange | [Claymore](../assets/studies/claymore/r01/cabin/forward.png) |
| Warhammer | `WARHAMMR.DES` | `WHCPIT.PAK` | `WRHMRGLS` | `WARHAMMR.HUD` | `WAR_SHLD` | Orange | [Warhammer 71](../assets/studies/warhammer/r01/cabin/forward.png) |

Where a ship definition exists both loose and in the archive, both copies name the same cockpit and HUD. `ORIONAGT.DES`, the Orion flown in the Sol opening, has the same cockpit but no HUD entry. The data does not say where the game gets its default HUD.

The six `*CPIT.PAK` files are 3D models, not flat pictures. All six belong to flyable ships, so none is cut or multiplayer-only. Five more player cockpits do not follow that name: `ORN_VC`, `CLAW_VC`, `PEGAS_VC`, `CUT_CAN` and `SCB_C`.

## What is shared

- **Finishes.** The GalSpan cockpits share the `GALSPAL` palette and some trim textures. The Bora cockpits share `BORA_CP` with common metal, floor and grille textures. The meshes and openings differ.
- **Computer-flown ships.** These borrow the player cockpits. `BL_CPIT` serves the Demon and Hajod fighters among others, `CUT_CAN` serves the Darts and `MHCPIT` serves the Onrald Flare. Most named wingmen use the cockpit of the ship they fly. These uses need no extra art.
- **HUD layouts.** One layout can serve each family, with a per-ship shield silhouette.

## The 13 HUD definitions

The size and hash identify the packed file.

| File | Bytes | SHA-256 starts | Family | Difference within the family |
| --- | ---: | --- | --- | --- |
| `ORION.HUD` | 11,174 | `c4dff1987ec5` | Violet | Reference layout |
| `PHOENIX.HUD` | 11,174 | `ae9484a954b5` | Violet | Shield silhouette only |
| `ARCHANGL.HUD` | 11,174 | `696c131dfd62` | Violet | Shield silhouette only |
| `BLADE.HUD` | 11,173 | `1ecb5761787c` | Violet | Shield silhouette only |
| `CLAW.HUD` | 11,174 | `401038dfc71e` | Violet | Shield silhouette, and a message area 400 wide instead of 600 |
| `MAKO.HUD` | 10,238 | `117ea7c10721` | Green | Only member |
| `CUTLASS.HUD` | 9,977 | `3ec462542d79` | Orange | Reference layout |
| `MACE.HUD` | 9,977 | `6b6707d3da5b` | Orange | Shield silhouette and hull position |
| `BATTLAXE.HUD` | 9,977 | `cfe9a65c7024` | Orange | Shield silhouette and hull position |
| `CLAYMORE.HUD` | 9,977 | `2fce3f116fe2` | Orange | Shield silhouette and hull position |
| `WARHAMMR.HUD` | 9,977 | `bc9acb19f94c` | Orange | Shield silhouette and hull position |
| `GALSPAN.HUD` | 5,230 | `535287ff4720` | Older format | No ship definition refers to it |
| `BORA.HUD` | 4,635 | `4c1f1d9e8771` | Older format | No ship definition refers to it |

The two older files use different fonts and whole-panel images. Treat them as leftovers unless a running game is seen to load one.

| Family | Panel tint (RGB) | Panel art | Radar center and size | Target display |
| --- | --- | --- | --- | --- |
| Violet, GalSpan | 117, 5, 255 | `GSPNHUDA` to `GSPNHUDD` | (322, 423), 129 × 87 | Left |
| Green, Mako | 0, 255, 18 | `MAKOHUDA`, `MAKOHUDB`, `GSPNHUDB`, `GSPNHUDC` | (212, 402), 128 × 87 | Right |
| Orange, Bora | 170, 95, 0 | `BORAHUD1`, `BORAHUD2`, `BORAWIPE` | (319, 418), 119 × 81 | Left |

Positions use the 640 × 480 frame. The hull drawing sits at a slightly different place on each Bora ship:

| Ship | Hull position | Hull size |
| --- | --- | --- |
| Cutlass | (540, 383) | 62 × 39 |
| Mace | (542, 381) | 67 × 39 |
| Battleaxe | (547, 381) | 62 × 39 |
| Claymore | (544, 383) | 65 × 43 |
| Warhammer | (546, 383) | 66 × 43 |

The eleven silhouettes in the ship table are the live ones. `CUTSHLD` and `WARSHLD` are unused older copies. `CLAWSHLD` appears only in the unused `BORA.HUD`.

## Three kinds of element

| Kind | Where it is defined | Remaster rule |
| --- | --- | --- |
| Attached to the pilot's camera | The cockpit and glass models named by the ship definition. The eye is camera point 0 of the exterior model. | Replace with a rendered cockpit for each ship. It moves with the view and F1 hides it. |
| Follows something in the world | `TARGET_*` and `2ND_TARGET_*` corners, `NAV_GATE_*`, `TARGET_LOCK`, `TARGET_LEAD_PIP`, `MOUSE_PIP` and the radar dots. Their position is stored as 0, 0 and set while playing. | Keep the game's position. Change only the drawing. Check alignment under E05.2. |
| Fixed on the screen | Panels, energy bars, labels, live readings, warnings, shield drawing, target display, crosshair and message area. Each has a fixed position. | One layout per family. Text and values stay live. |

## Evidence and limits

- Every ship definition in the archive and the loose files was decoded and searched for cockpit and HUD entries. The HUD families come from comparing the decoded files line by line.
- All eleven cockpit models were decoded and drawn from the pilot's eye. The Orion and Mako drawings match the layout of Kite 07 and Sable 18, which were fitted in the running game. That confirms the method.
- The Orion and Mako have been seen in the running game. The other nine links come from the game's data and have not been flown in this project.
- The decoders and reference pictures stay in the ignored `.local` folder.

The [art workflow](art-workflow.md#pillared-cockpits) covers how the new cockpits are built and what the driver still needs. [E05 and E08](../plan/epics.md#e05) hold the remaining work.

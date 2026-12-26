# Art & Technical Direction (Locked)

This document records the approved visual and technical direction for *Tachyon: The Fringe* 4K Remastered (`E04.1`). All future ships, cockpits, station interiors, menus, structures, effects, portraits, and cinematics must follow this standard.

## 1. Core Aesthetic: Faithful Like-for-Like Modern 4K Remake
- **Exact copy, upgraded to modern 4K** (the *Super Mario Party Superstars* / *Diablo II Resurrected* philosophy): preserve the original 2000 silhouettes, asymmetry, proportions, structural layout, surface markings, lighting mood, and faction color identities as closely as possible.
- **Default tie-breaker — always match the original:** Whenever a design detail, frame color, layout choice, or lighting tone is ambiguous, match the original 2000 game 1:1.
- **No bright reimaginings:** avoid clean white/cyan sci-fi lounge lighting or redesigned silhouettes. Keep the dark, moody, gritty industrial atmosphere of the original game.
- **Faction visual language:**
  - **Sol / GalSpan:** Cool weathered gunmetal & brushed steel plating, rich deep Orion teal-blue markings (`Lagoon`), dark recessed grilles, fiery amber-orange thrusters. Reference benchmark: [Orion](../assets/studies/kite/r01/review.png) (`4828912`).
  - **Bora / Fringe:** Rugged weathered steel with oxide/rust bloom and oil soot, bold weathered yellow-ochre and black hazard stripes, industrial ducted frames, fiery amber-orange thrusters. Reference benchmark: [Mako](../assets/studies/sable/r01/review.png) (`5c1ab5f`).
- **Station rooms & menus:** Dark, low-key industrial architecture with practical fixture lighting, dark shadows behind menu text, phosphor-green CRT iconography and lettering (`#28e838` brightening to warm yellow-green on hover), hollow neon-green cursor, and faction-accurate terminal/map color schemes (emerald scanline Job Board, deep purple Galactic Map). Reference benchmarks: [Alpha](../assets/studies/rooms/r01/alpha.png) and [Europa](../assets/studies/rooms/r01/europa.png) (`3efa60e`).
- **Provenance rule:** Retail files, extracted textures, and private screenshots remain strictly local under `.local/` for visual/dimensional reference only and are never committed to Git. All committed Blender geometry and procedural/PBR textures are authored from scratch for this repository.

## 2. Aspect Ratio Roadmap (`E05.2`)
- **Target:** True **16:9 widescreen** (3840 × 2160 full-frame) across gameplay views, cockpits, HUDs, station rooms, menus, briefings, and textures.
- **Current default:** **4:3 centered inside 4K (2880 × 2160)** remains the active default while assets are authored and verified against the game's original 640 × 480 projection and hitboxes. When authoring new 3D rooms, cockpits, and scenes in Blender, extend surrounding geometry beyond the 4:3 frustum edges so 16:9 widescreen crops/extensions require minimal rework later.

## 3. Replacing Earlier Placeholder Studies
- Earlier non-faithful exploratory studies (`Relay 12` and the initial 11 briefing stills in [briefings.py](../tools/glide/briefings.py)) are superseded by this direction and will be replaced with 1:1 faithful remakes of the corresponding original *Tachyon* craft, props, and briefing scenes as their epics progress. `Haven 05`, `Ibis 22` and `Tern 31` have been rebuilt as the original medical frigate, GalSpan frigate and cargo freighter.

## 4. Portraits & Cinematics (`E14`, `E15`)
- Character portraits and pre-rendered cutscenes will be rebuilt as **faithful 4K 3D/Blender renders** in the same dark industrial art style, preserving 100% of the original voice acting, sound effects, music, and audio timing.

## 5. Verification & Native Windows Playability (`E16`–`E18`)
- Every asset passes offline contract/geometry/unit checks and live 4K verification in the isolated RTX GPU lab (`tools/lab`) before approval.
- After each major vertical slice (starting with Phase 1: Orion, Mako, cockpits, Alpha/Europa rooms, Job Board, and Galactic Map), verify a clean native Windows bundle via [Play-Tachyon.cmd](../Play-Tachyon.cmd) with zero modifications to the Steam installation.

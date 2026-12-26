# Fleet variants and multiplayer liveries

E08.3 archive review for the [eleven flyable hulls](../plan/fleet.csv). The
[loadout plates](../assets/studies/wireframes/r01/) use green phosphor across
both factions. Keep that treatment independent of exterior paint and the
[three cockpit HUD families](hud-inventory.md).

## Multiplayer selection and color references

Read the Steam TACHYON.PFF in memory with the [directory reader](../tachyon/archive.py).
SHIP.DEF supplies the variable ID, definition, eligibility bits (AGT 1,
GalSpan 2, Bora 4), vector drawing and maximum lobby scale. The table gives
scale in raw units. Each candidate exterior PAK has a same-stem PAL. For a
repeatable color comparison, the sample is the first RGB entry with the
largest channel spread (maximum minus minimum) in the PAL's final 256
triplets. These swatches can include lights or trim. They do **not** establish
a team tint, dominant paint color or a player-selectable skin.

| ID | Hull | DES stem | Eligible | Scale | PAK / PAL stem | Sample | Wire |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| 0 | Pegasus | BLADE | AGT + GalSpan | 131072 | BLADE | #E80808 | PEG |
| 1 | Battleaxe | MOHAWK | Bora | 131072 | MOHAWK | #DCA858 | MHK |
| 2 | Orion | ORION | AGT + GalSpan | 131072 | ORION | #E4D444 | ORN |
| 3 | Archangel | PEGASUS | AGT + GalSpan | 98304 | PEGASUS | #BC7400 | ARC |
| 4 | Phoenix | PHOENIX | AGT + GalSpan | 131072 | PHOENIX | #BC7000 | PHX |
| 5 | Poseidon | CLAWF | AGT + GalSpan | 131072 | CLAW | #E4D450 | PSD |
| 6 | Cutlass | CUTLASS | Bora | 131072 | CUTLESS | #A08024 | CUT |
| 7 | Mace | MACE | Bora | 131072 | MACE | #A0801C | MSE |
| 8 | Warhammer | WARHAMMR | Bora | 196608 | WARHAMMR | #80E010 | WHM |
| 9 | Claymore | SCARAB | Bora | 131072 | SCARAB | #DCBC04 | CLY |
| 10 | Mako | WASPF | AGT | 131072 | WASP | #B86C00 | MAK |

ID 11 (DEMO_AGT_WASP) repeats ID 10's WASPF definition, MAKO_LINE drawing,
offsets and scale. This accounts for twelve rows with eleven hulls.
SHIP.DEF has no paint selector. Of fourteen MPC entries, BASEWAR1,
DEATHM01 and QUADBALL1 are readable mode configurations with a sector and
player limit. None specifies RGB values. BW_01–04, DM_01–06 and DEMODM_04
have CBIN headers. No QB-prefixed SPX appears in this archive. A configuration
name alone cannot establish a playable mode.

## Wingmen and campaign reuse

- Orion and ORIONAGT share ORN_VC and the Orion HUD. WASPF and MAKOAGT
  share WASPCPIT and the Mako HUD. Check the opening and purchased versions
  separately. The [sector index](../plan/objects.csv) distinguishes AGT_ORION
  from GALSPAN_ORION and AGT_MAKO from INDEPENDENT_MERC_MAKO.
- The sixteen GLOBAL wingman records (00–03, 10–13, 18–25) and WNGFILES.CFG
  are CBIN. WINGMEN.BIN contains nineteen named profiles, including a removed
  Crawley entry and a Tays placeholder. Profile order cannot assign a hull.
- Start with Lakita Ramos in GALS01F, GALS05C and GALS06B (WINGMAN_RAMOS)
  and Mishka Shaw in NEUT01F and NEUT04E (WINGMAN_MISHKA). LAKITA and MISKA
  have DES entries but no same-stem PAK. Compare their exterior material
  keys to the pilot hulls before sharing a replacement.
- Keep JASPER, JASP500 and JASP1000 as separate definition candidates.
  Likewise, distinguish DEMONWNG from DEMON and the sector label
  DEMON_PIRATE_FIGHTER. DEMON.PAK exists, but that alone does not bind it
  to the hired pilot. Retain original draws for unresolved variants.

## Live checks still open

For each row compare lobby, hangar, loadout and flight at both detail levels.
Record mode, side, hull ID, material tag and palette for the same hull from
friendly and opposing views in Base Wars and Deathmatch where available.
Compare markings and engine lights separately. For wingmen, record pilot and
sector alongside the same observations. Only reuse paint after confirming
the draw and palette match. The [wire keys](../tools/glide/wire_keys.h)
identify level-zero UI textures only. This inventory leaves
[E08.3 sign-off](../plan/epics.md) open.

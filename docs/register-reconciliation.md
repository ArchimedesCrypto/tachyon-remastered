# Register reconciliation for Steam build 19321

[E16.3 and E16.4](../plan/epics.md#e16) · Asset revision `626e91c` · [Release gates](release-checklist.md)

**72 of 105 checks passed.** The other 33 remain open, including both multiplayer checks. Counts below describe the registers at this revision. A study can serve several labels, and a label can need several assets. Only the ledger records a passed observation. No blanket reuse or release exception is granted here.

| Register and scope | Rows | Evidence and replacement coverage | Remaining work |
| --- | ---: | --- | --- |
| [Fleet](../plan/fleet.csv) | 11 | 11/11 have near and far exterior GLBs with an offline SHP1 pass, 4:3 forward cockpit, catalog, plan and loadout plates, wireframe, shield profile and HUD family. See the [per-ship profiles](hud-inventory.md), [wire codes](fleet-variants.md) and [cabin paths](../tools/glide/cabin.py). | All exteriors in review. Orion (Kite) and Mako (Sable) have cockpits in review and flight in progress. The other nine still need cockpit and flight signoff. E08 has no dedicated ledger rows. |
| [Objects](../plan/objects.csv) | 239 | [All 142 SHP1 studies](model-coverage.md) passed offline. 149 labels have proposed comparisons, 90 are [unmatched](model-coverage.md#remaining-retail-work). All 239 asset and evidence fields remain blank. | Confirm runtime identity, placement, variants and fallback per label. 62 labels occur in BW/DM files. These occurrences establish no multiplayer results. |
| Pilot hulls | 13 | 13 comparisons against 11 flyables. Violet covers Orion, Poseidon, Pegasus, Phoenix and Archangel. Mako uses green. Orange covers Cutlass, Battleaxe, Mace, Claymore and Warhammer. | Check AGT and later variants separately, especially the opening Orion HUD selection. |
| Other craft | 78 | 13 of 28 large and 17 of 50 small labels have comparisons against 32 studies. Tern and both miners lack clear rows. | 15 large and 33 small unmatched. Keep miners separate from minelayers. |
| Structures and gates | 67 | 23 comparisons against 11 studies. Relay is a hypergate candidate. Station designs span multiple bases. | 44 unmatched. Test approach, passage and docking before accepting shared designs. |
| Scenery and props | 81 | 19 of 29 scenery and 30 of 52 other labels have comparisons. Six scenery, seven prop and four ordnance or pickup studies. Mines and pickups reuse E11 candidates. | 10 scenery and 22 other unmatched. The torpedo has [effects evidence](effects-inventory.md) only. Verify hooks and tints separately. |
| [Resources](../plan/resources.csv) | 4,825 | 4,676 base only, 144 both, 5 loose only. All are candidates with zero assigned replacements or evidence links. Family rows below use filename extensions across epics. | Preserve original resources wherever a runtime binding or review is missing. |
| Models and palettes | 2,102 | 1,160 PAK and 942 PAL. [Model studies](model-coverage.md) and ten surface images support comparisons. | Verify geometry and palette reuse per variant. |
| Definitions | 345 | 254 DES and 91 OCF supply discovery names. | Retain retail definitions and resolve aliases. |
| Backgrounds | 88 | 88 BDF. [Sky inventory](skybox-inventory.md), six skies and 19 orbit images. | Check dense scenes and fog. |
| HUD | 13 | 11 live definitions in three families and two unused definitions. | Check projection, input and shield alignment. |
| Effects | 7 | Seven ANM. Six E12 checks passed across effects. | Verify impacts and repeated effects. |
| Interface | 55 | 49 ITM and six MNU. [Screen inventory](ui-screens.md), nine rooms in two widths and three front-end plates. | Verify interactions and navigation. |
| Pictures | 1,598 | 1,595 PCX plus one each BMP, PIX and PSD. [Picture inventory](portraits-news-inventory.md) proposes 699 PCX for E14, 797 for E13, 48 for E05, 50 for E11 and one for E12. The [Wave 12–14 studies](image-ownership.md#wave-1214-coverage) cover 125/125 comm portraits, 22/22 wingmen, 35/35 cargo icons, eight Jake and related images and 88 faithful Job Board briefings (11 core and 77 extended). Other sets include 64 encyclopedia images, 54 HUD and equipment icons and 11 wires. | Verify the proposed split in play, including shared portraits and panels. |
| News | 91 | 91 NWS story records use a separate image index. The 117/117 TNS News illustrations exclude the nine additional news scenes and 16 campaign studies. | Check story state and fallback. |
| Scenes and audio | 117 | 112 SEN, four SBF and one BIK. Two [intro study](intro-pilot.md) frames. | Preserve original [audio and timing](cinematics-inventory.md). Check skip and return. |
| Routes and rules | 409 | 302 SPX, 93 JOB and 14 MPC. [Campaign checkpoints](campaign-checkpoints.md) cover assignments and passes. | Retain scripts, mission logic and networking. |
| [Coverage](../plan/coverage.csv) | 105 | 72 passed, 33 pending. The following groups partition the ledger by epic. Numbers in the last column are pending data rows, starting at one after the header. | Reproduce each paired check on the same build and profile. |
| E02, E03, E05–E07 | 46 | 40 passed. [Renderer](../tests/test_renderer.py), [cabin](../tests/test_cabin.py) and [fleet packet](../tests/test_fleet_packs.py) tests cover drawing and transport. | 16, 22, 45, 54, 98, 99. Input, depth ordering, exile handoff, extreme zoom and projection. |
| E09–E12 | 24 | 16 passed. [Registry](../tests/test_registry.py), [world](../tests/test_worlds.py) and [gate](../tests/test_gate_effects.py) tests cover offline assets and effects. | 10, 30, 34, 43, 44, 84, 91, 92. Clearance, impacts, travel, modules, scenery, pickups and combat. |
| E13–E15 | 13 | Six passed. [Rooms](../tests/test_rooms.py), [stills](../tests/test_stills.py) and [cinematics](../tests/test_cinematics.py) test presentation. | 74, 75, 82–83, 93–95. Hangar, front end, story screens, cameras, playback and sound. |
| E16 solo | 14 | Eight passed at [Letzer](../plan/letzer.md), [Hub](../plan/hub.md), [Hospital](../plan/hospital.md), [Sol](../plan/sol-training.md) and [offline reload](../plan/viewer-tests.md). [Campaign tests](../tests/test_campaign.py) check route data. | 62–66, 73. Optional jobs, both endings, wingmen and credit, save restoration, branch replay and timed training. |
| E16 multiplayer | 2 | Zero passed. Arena and Base Wars are independent of solo Arena jobs and offline pilot slots. | 96–97. Service availability unverified. Test each with consenting participants or record the unavailable service, build and date. Leave networking and rules unchanged. |
| E17–E18 | 6 | Two passed. [Resilience](../tests/test_resilience.py), [privacy](../tests/test_privacy.py) and [installer](../tests/test_installer.py) cover synthetic failures. | 101, 103–105. Stress, secondary hardware, unsupported edition and clean uninstall with provenance. |

## Evidence and retest procedure

The [manifest tests](../tests/test_release_manifest.py) compare the exact study allowlist with Git. Several tests can support one ledger observation. Run `python -m unittest discover` for current results and record skips separately.

For row 54, repeat [Mako at Alpha](../plan/mako.md) in F2. Use Insert past the last solid level and Page Up to return. Compare the three tiny panels against original graphics. The solid-hull repeat at `d8fe934` leaves this range open. For every regression, retain the ledger scope, Steam and add-on versions, route, controls, expected and observed behavior, paired evidence IDs and retest revision. Keep captures private. Record any accepted exception with reviewer and scope before changing status.

## E18.2 package check

Run the [builder](../tools/release/manifest.py) from a clean checkout with Python 3.12 and Git. Choose a new output file outside the input directories. Add `--include-blend` to both commands for editable sources with zstandard installed.

~~~powershell
python -m tools.release.manifest --output release.json
python -m tools.release.manifest --verify release.json
~~~

Both modes hash exact working copies. Model totals include design specs from [art](../art), review frames, skies, worlds and surfaces. Stills include ship plates, front-end art, portraits, briefings and news. Cargo and extra equipment use the icons category. The allowlist covers 1,076 study PNGs, 284 GLBs, 156 Blender sources and 142 JSON specs. Both inventories passed their privacy checks. The separate [repository audit](release-checklist.md) covers all 2,323 tracked files, including tests outside the package. Repeat it after each merge.

Optional `--game-dir` invokes [installer status](../tools/release/installer.py) read-only to check the Steam archive and managed rollback files. Keep this project inventory separate from the installer's flat driver and pack checksum file. Installer verification, disposable rollback, provenance and authorization remain separate gates.

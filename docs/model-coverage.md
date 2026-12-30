# Bundled model coverage

The [registry](../tools/glide/registry.py) covers all **146 r01 studies** in the [art inventory](../art). Each has two GLBs and a 4K review frame. The tables cover 11 flyables, 50 other craft, 25 structures and gates, 40 scenery and prop studies, 11 debris studies, and nine ordnance and pickup studies.

Run `python -m tools.glide.registry audit` from the repository root with Pillow and a C++17 compiler. On Windows the [fixture builder](../tests/test_renderer.py) uses MSVC x86 and the Windows SDK. The audit uses bundled exports only. The [fixture](../tests/renderer/shape.cpp) loads each packet through [shape.h](../tools/glide/shape.h), reports map count, threshold and both triangle counts, then tests rejection of a damaged copy. A pass establishes offline transport compatibility. Live placement, material appearance and gameplay still need their own evidence.

All 146 packets passed. They total **3,080,498,668 bytes**, ranging from 7,918,696 to 33,212,116 bytes including the 12-byte header. Each packet is smaller than 32 MiB.

## Reading the tables

- Near and far are triangle counts. Batches are material draws **per level**, equal across the pair. Study links open the corresponding design spec.
- The m/unit column restores the source scale. Multiply packet positions by this value to obtain metres. SHP1 stores no scale field. For larger models the registry divides both levels by the same power of two to fit the reader’s ±32 limit. Source anchors stay in metres.
- Half counts the 1024 px maps reduced to 512 px in memory. The [fleet rules](../tools/glide/fleet_packs.py) stay intact, including unchanged Kite and Sable packets. Other studies reduce only enough maps to fit, starting with wear and metallic/roughness data. Each reduction saves 3 MiB. The CLI names the affected maps. Review these finishes close up. All maps stay full size on 136 studies. Cutlass and Mace each halve Freight enamel MR, Rolled alloy MR and Rescue enamel MR. Claymore and Warhammer halve Vermilion base. Tern halves Brass base. Tunnel asteroid halves Basalt mineral wear and Brass base.
- The [object register](../plan/objects.csv) has 239 candidates, all without asset or evidence assignments. The crosswalk proposes comparisons by role and [study recipe](../tools/studio). An asterisk groups related identifiers. A dash means there is no unambiguous object row. The [triage tables](npc-structure-triage.md) also include broader kit and variant comparisons. Shared designs leave individual variants open.
- Passed and pending counts below refer to [coverage checks](../plan/coverage.csv), independently of packet counts. No tracker status changes follow from this audit.

## E06/E07/E08 · Flyable exteriors (11)

The [fleet roster](../plan/fleet.csv) has **11/11** exterior studies in review for 13 candidate types. E06 Orion (Kite) and E07 Mako (Sable) have cockpits in review and flight work in progress. Check faction variants separately. E06 has one passed cabin check. E07 has 14 passed checks and two pending checks covering the exile handoff and extreme Mako zoom. E08 has no coverage rows. All nine E08 ships have cockpit plates. Cockpit and flight signoff remain pending.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [E06 Orion (kite)](../art/kite.json) | `AGT_ORION`, `GALSPAN_ORION` | 110,390 | 8,932 | 9 | 19,964,028 | 1 | 0 |
| [E08 Poseidon (poseidon)](../art/poseidon.json) | `GALSPAN_POSEIDON` | 95,476 | 8,866 | 8 | 31,084,612 | 1 | 0 |
| [E08 Pegasus (pegasus)](../art/pegasus.json) | `GALSPAN_PEGASUS` | 82,234 | 8,938 | 8 | 30,225,260 | 1 | 0 |
| [E08 Phoenix (phoenix)](../art/phoenix.json) | `GALSPAN_PHOENIX` | 113,522 | 8,976 | 8 | 31,790,324 | 1 | 0 |
| [E08 Archangel (archangel)](../art/archangel.json) | `GALSPAN_ARCHANGEL` | 110,354 | 8,974 | 8 | 31,672,380 | 1 | 0 |
| [E07 Mako (sable)](../art/sable.json) | `AGT_MAKO`, `INDEPENDENT_MERC_MAKO` | 83,512 | 6,882 | 8 | 20,551,916 | 1 | 0 |
| [E08 Cutlass (cutlass)](../art/cutlass.json) | `BORA_CUTLASS` | 93,733 | 8,912 | 11 | 30,911,504 | 1 | 3 |
| [E08 Battleaxe (battleaxe)](../art/battleaxe.json) | `BORA_BATTLEAXE` | 113,528 | 8,194 | 9 | 29,526,140 | 1 | 0 |
| [E08 Mace (mace)](../art/mace.json) | `BORA_MACE` | 89,324 | 8,964 | 10 | 30,370,684 | 1 | 3 |
| [E08 Claymore (claymore)](../art/claymore.json) | `BORA_CLAYMORE` | 118,228 | 8,310 | 10 | 31,923,524 | 1 | 1 |
| [E08 Warhammer (warhammer)](../art/warhammer.json) | `BORA_WARHAMMER` | 103,050 | 8,032 | 10 | 30,398,980 | 1 | 1 |

## E09 · Other craft (50)

The 78 candidates comprise 28 large hulls and transports and 50 small ships and drones. Tern is a cargo freighter without an established retail class. The two ore harvesters have no explicit miner row. Keep them separate from minelayers. Both coverage checks remain pending, covering freighter distance and clearance through two jumps, plus turbines, turrets and destructible modules.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [armon_patroli](../art/armon_patroli.json) | `ARMON_PATROLI_BLACK_MARKET_SHIP` | 77,440 | 4,332 | 8 | 17,855,020 | 8 | 0 |
| [baronial_shuttle](../art/baronial_shuttle.json) | `BARONIAL_SHUTTLE` | 96,372 | 2,856 | 9 | 24,114,484 | 1 | 0 |
| [bora_carrier](../art/bora_carrier.json) | `BORA_CARRIER` | 100,796 | 7,380 | 9 | 26,846,340 | 32 | 0 |
| [bora_cruiser](../art/bora_cruiser.json) | `BORA_CRUISER` | 50,924 | 4,096 | 9 | 24,348,212 | 32 | 0 |
| [bora_dagger](../art/bora_dagger.json) | `BORA_DAGGER` | 68,702 | 5,556 | 10 | 24,722,300 | 1 | 0 |
| [bora_destroyer](../art/bora_destroyer.json) | `BORA_DESTROYER` | 62,680 | 3,172 | 9 | 25,026,868 | 16 | 0 |
| [bora_frigate](../art/bora_frigate.json) | `BORA_FRIGATE` | 53,372 | 2,692 | 9 | 24,421,188 | 16 | 0 |
| [bora_leviathan](../art/bora_leviathan.json) | `BORA_LEVIATHAN` | 59,640 | 3,704 | 9 | 21,610,052 | 1 | 0 |
| [bora_minelayer](../art/bora_minelayer.json) | `BORA_MINELAYER` | 46,540 | 2,288 | 9 | 24,024,660 | 16 | 0 |
| [bora_miner](../art/bora_miner.json) | — | 6,744 | 1,956 | 9 | 21,479,604 | 1 | 0 |
| [cassitor_drone](../art/cassitor_drone.json) | `CASSITOR_ASSAULT_DRONE` | 4,380 | 1,332 | 9 | 21,340,644 | 1 | 0 |
| [claw_fighter](../art/claw_fighter.json) | `CLAW` | 66,378 | 5,794 | 8 | 19,314,156 | 1 | 0 |
| [deliverance](../art/deliverance.json) | `DELIVERANCE_BC10_ONLY` | 50,512 | 4,980 | 9 | 22,669,316 | 16 | 0 |
| [galspan_carrier](../art/galspan_carrier.json) | `GALSPAN_CARRIER` | 60,780 | 5,656 | 8 | 29,347,724 | 32 | 0 |
| [galspan_cruiser](../art/galspan_cruiser.json) | `GALSPAN_CRUISER` | 56,244 | 5,264 | 8 | 28,907,980 | 32 | 0 |
| [galspan_destroyer](../art/galspan_destroyer.json) | `GALSPAN_DESTROYER` | 58,032 | 4,576 | 8 | 28,865,596 | 16 | 0 |
| [galspan_miner](../art/galspan_miner.json) | — | 43,420 | 2,404 | 8 | 28,135,292 | 8 | 0 |
| [hajod_barracuda](../art/hajod_barracuda.json) | `HAJOD_FIGHTER_2` | 49,264 | 8,032 | 8 | 17,501,268 | 1 | 0 |
| [hajod_fighter](../art/hajod_fighter.json) | `HAJOD_FIGHTER_1`, `HAJOD_FIGHTER_2` | 49,060 | 3,996 | 9 | 18,574,620 | 1 | 0 |
| [haven](../art/haven.json) | `MEDICAL_FRIGATE` | 35,892 | 3,684 | 11 | 20,552,116 | 16 | 0 |
| [heavy_freighter](../art/heavy_freighter.json) | `GENERIC_HEAVY_FREIGHTER` | 34,284 | 3,284 | 9 | 21,445,588 | 4 | 0 |
| [ibis](../art/ibis.json) | `GALSPAN_FRIGATE` | 56,220 | 3,428 | 10 | 29,877,108 | 16 | 0 |
| [independent_piranha](../art/independent_piranha.json) | — | 44,850 | 3,378 | 10 | 18,364,924 | 1 | 0 |
| [light_freighter](../art/light_freighter.json) | `GENERIC_LIGHT_FREIGHTER` | 25,240 | 2,984 | 9 | 20,852,628 | 2 | 0 |
| [luxury_liner](../art/luxury_liner.json) | `LUXURY_LINER` | 52,356 | 3,540 | 9 | 22,953,012 | 16 | 0 |
| [manta_fighter](../art/manta_fighter.json) | `MANTA` | 37,524 | 2,672 | 8 | 17,820,428 | 1 | 0 |
| [merc_corvus](../art/merc_corvus.json) | `GALSPAN_MERC_CORVUS` | 77,156 | 5,388 | 8 | 19,967,580 | 1 | 0 |
| [merc_dart](../art/merc_dart.json) | `INDEPENDENT_MERC_DART` | 21,334 | 2,456 | 8 | 16,984,964 | 1 | 0 |
| [merc_piranha](../art/merc_piranha.json) | `INDEPENDENT_MERC_PIRANHA`, `TRAINING_FIGHTER` | 35,592 | 2,996 | 9 | 22,968,692 | 1 | 0 |
| [minelayer_vessel](../art/minelayer_vessel.json) | `GENERIC_MINELAYER` | 3,624 | 1,072 | 9 | 28,645,580 | 1 | 0 |
| [mineral_mining_vessel](../art/mineral_mining_vessel.json) | `GENERIC_MINETENDER` | 99,712 | 8,152 | 8 | 20,203,444 | 4 | 0 |
| [pirate_demon](../art/pirate_demon.json) | `DEMON_PIRATE_FIGHTER` | 63,114 | 5,458 | 8 | 19,148,076 | 1 | 0 |
| [pirate_manta](../art/pirate_manta.json) | `SKAV_PIRATE_MANTA` | 60,534 | 5,242 | 8 | 19,058,684 | 1 | 0 |
| [pirate_shrike](../art/pirate_shrike.json) | `RED_PIRATE_SHRIKE` | 59,542 | 5,294 | 8 | 18,980,396 | 1 | 0 |
| [ripper_fighter](../art/ripper_fighter.json) | `RIPPER` | 66,863 | 6,334 | 8 | 19,435,960 | 1 | 0 |
| [science_vessel](../art/science_vessel.json) | `SCIENCE_VESSEL` | 29,424 | 2,804 | 9 | 21,137,540 | 8 | 0 |
| [shuttle_medium](../art/shuttle_medium.json) | `SHUTTLE_MEDIUM` | 89,140 | 3,112 | 9 | 23,572,148 | 1 | 0 |
| [shuttle_small](../art/shuttle_small.json) | `SHUTTLE_SMALL` | 30,440 | 2,556 | 10 | 20,571,804 | 1 | 0 |
| [sistine_barge](../art/sistine_barge.json) | — | 59,314 | 5,796 | 21 | 32,277,660 | 4 | 0 |
| [sol_shuttle_exile](../art/sol_shuttle_exile.json) | `SOL_SHUTTLE_EXILE_CINEMATIC` | 62,562 | 7,512 | 11 | 19,355,004 | 1 | 0 |
| [spy_probe](../art/spy_probe.json) | `SPY_PROBE` | 6,724 | 836 | 9 | 28,778,764 | 1 | 0 |
| [star_patrol_capital](../art/star_patrol_capital.json) | `STAR_PATROL_CAPITAL_SHIP` | 117,772 | 7,770 | 10 | 27,118,132 | 32 | 0 |
| [star_patrol_enforcer](../art/star_patrol_enforcer.json) | `STAR_PATROL_ENFORCER` | 59,908 | 7,016 | 8 | 19,158,732 | 1 | 0 |
| [tern](../art/tern.json) | — | 116,404 | 6,834 | 10 | 33,212,116 | 1 | 1 |
| [tns_inquirer](../art/tns_inquirer.json) | `TNS_INQUIRER` | 5,240 | 1,104 | 9 | 28,709,324 | 1 | 0 |
| [tycho_brahe](../art/tycho_brahe.json) | `TYCHO_BRAHE` | 51,840 | 3,360 | 9 | 22,464,212 | 8 | 0 |
| [valiant_fighter](../art/valiant_fighter.json) | `VALIANT` | 82,516 | 6,096 | 9 | 23,318,836 | 16 | 0 |
| [void_pirate](../art/void_pirate.json) | `VOID_PIRATE_FIGHTER` | 70,802 | 5,674 | 8 | 19,545,100 | 1 | 0 |
| [worker_drone](../art/worker_drone.json) | `DRONE_WORKER` | 6,116 | 1,624 | 9 | 21,423,988 | 1 | 0 |
| [zeus_carrier](../art/zeus_carrier.json) | `ZEUS_GALSPAN_CARRIER` | 76,504 | 2,632 | 9 | 27,097,028 | 1 | 0 |

## E10 · Structures and gates (25)

There are 67 structure and gate candidates. Relay and Mega Gate have folding arms. The [gate tests](../tests/test_tcg_gates_faithful.py) check the closed and open assemblies. The starbase tower has no standalone register label. Five checks passed for gate visuals, guidance, hangar and station finishes. End-to-end hypergate passage and docking or launch clearance remain pending.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [accelerator_ring](../art/accelerator_ring.json) | `ACCELERATOR_RING` | 85,888 | 5,128 | 9 | 26,172,388 | 1 | 0 |
| [alpha_starbase](../art/alpha_starbase.json) | `HUB_STARBASE` | 118,820 | 8,938 | 9 | 31,987,340 | 1 | 0 |
| [atlantic_casino](../art/atlantic_casino.json) | `ATLANTIC_CASINO_STATION` | 76,188 | 7,096 | 8 | 25,920,084 | 1 | 0 |
| [baron_hajod_station](../art/baron_hajod_station.json) | `BARON_HAJOD_STATION` | 75,348 | 7,648 | 9 | 29,866,388 | 1 | 0 |
| [bora_station](../art/bora_station.json) | `BORA_STARBASE`, `MP_BORA_BASE`, `BORA_INDEP_MINING_FACILITY` | 113,372 | 4,868 | 10 | 18,627,820 | 128 | 0 |
| [cassitor_station](../art/cassitor_station.json) | `CASSITOR_MAIN_STATION` | 30,100 | 8,936 | 9 | 31,198,332 | 1 | 0 |
| [colony_station](../art/colony_station.json) | `GENERIC_COLONY_STATION` | 39,964 | 5,588 | 9 | 27,328,804 | 1 | 0 |
| [frontier_starbase](../art/frontier_starbase.json) | `FRONTIER_STARBASE` | 74,712 | 8,978 | 9 | 26,894,108 | 1 | 0 |
| [galspan_station](../art/galspan_station.json) | `GALSPAN_STARBASE`, `MP_GALSPAN_BASE`, `GALSPAN_SPACE_STATION`, `GALSPAN_OUTPOST` | 56,768 | 2,728 | 9 | 13,130,732 | 32 | 0 |
| [ganymede_station](../art/ganymede_station.json) | `GANYMEDE_STATION` | 46,684 | 5,548 | 8 | 23,635,908 | 1 | 0 |
| [gun_platform](../art/gun_platform.json) | `MAD_PIRATE_PLATFORM`, `MP_GUN_PLATFORM` | 72,656 | 4,924 | 9 | 25,217,332 | 1 | 0 |
| [halley_research](../art/halley_research.json) | `HALLEY_RESEARCH_BASE` | 29,872 | 4,992 | 9 | 26,547,364 | 1 | 0 |
| [mad_pirate_station](../art/mad_pirate_station.json) | `MAD_PIRATE_STATION` | 8,540 | 3,376 | 8 | 20,755,124 | 1 | 0 |
| [malkar_sistine_chapel](../art/malkar_sistine_chapel.json) | `MALKAR_SISTINE_CHAPEL` | 22,898 | 1,424 | 12 | 32,592,724 | 4 | 0 |
| [medical_facility](../art/medical_facility.json) | `MEDICAL_FACILITY` | 48,472 | 3,684 | 9 | 31,944,060 | 1 | 0 |
| [mega_gate](../art/mega_gate.json) | `MEGA_GATE` | 79,188 | 4,224 | 8 | 19,913,196 | 4 | 0 |
| [mira_vista_shipyard](../art/mira_vista_shipyard.json) | `MIRA_VISTA_SHIPYARD` | 33,684 | 6,952 | 8 | 22,831,924 | 1 | 0 |
| [mystery_starbase](../art/mystery_starbase.json) | `OUTWORLDS_STARBASE` | 98,424 | 8,998 | 10 | 28,435,532 | 1 | 0 |
| [orbital_shipyard](../art/orbital_shipyard.json) | `INDEPENDENT_SHIPYARD`, `GALSPAN_CONSTRUCTION_FACILITY`, `BORA_INDEP_CONSTRUC_FACILITY` | 20,588 | 3,500 | 9 | 30,022,220 | 1 | 0 |
| [redship_casino](../art/redship_casino.json) | `REDSHIP_CASINO_STATION` | 53,148 | 3,712 | 8 | 23,896,692 | 1 | 0 |
| [relay](../art/relay.json) | `HYPER_GATE` | 67,606 | 3,672 | 9 | 20,426,668 | 2 | 0 |
| [repair_platform](../art/repair_platform.json) | `PLAYER_REPAIR_PLATFORM` | 99,256 | 5,992 | 9 | 26,497,444 | 1 | 0 |
| [singularity_array](../art/singularity_array.json) | `RIPSTAR`, `GALSPAN_SINGULARITY_PLATFORM`, `CASSITOR_CONTROL_ARRAY` | 11,520 | 4,176 | 8 | 21,052,068 | 1 | 0 |
| [sol_starbase](../art/sol_starbase.json) | `EARTH_STARBASE` | 50,244 | 4,920 | 9 | 13,982,084 | 32 | 0 |
| [starbase_tower](../art/starbase_tower.json) | — | 23,764 | 3,540 | 9 | 30,299,404 | 1 | 0 |

## E11 · Scenery and props (40)

There are 29 scenery and debris candidates and 52 prop, pickup and other candidates. Some pickups and mines appear under E12 below. Five checks passed for skies, worlds, the solar disk and asteroid views. Nebulae, dust, dense sectors, navigation props, pickups and training objects still need coverage.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [asteroid_brown](../art/asteroid_brown.json) | `ROID_SM_BROWN`, `ROID_SM_BROWN2` | 32,768 | 8,192 | 1 | 10,159,108 | 1 | 0 |
| [asteroid_green](../art/asteroid_green.json) | `ROID_XL_GREEN`, `ROID_MED_GREEN`, `ROID_MED_GREEN2` | 32,768 | 8,192 | 1 | 10,244,388 | 1 | 0 |
| [asteroid_grey](../art/asteroid_grey.json) | `ROID_LRG_GREY`, `ROID_SM_GREY` | 49,808 | 8,064 | 3 | 15,346,068 | 1 | 0 |
| [asteroid_ice](../art/asteroid_ice.json) | `ICE_ROID_1` | 36,172 | 8,432 | 5 | 17,041,732 | 1 | 0 |
| [space_junk](../art/space_junk.json) | `JUNK_06` | 32,564 | 5,988 | 5 | 18,825,220 | 1 | 0 |
| [tunnel_asteroid](../art/tunnel_asteroid.json) | `MP_TUNNEL_ROID` | 115,584 | 8,448 | 10 | 31,196,428 | 4 | 2 |
| [boo_special_object](../art/boo_special_object.json) | `BOO_SPECIAL_OBJECT` | 39,457 | 1,636 | 7 | 7,918,696 | 1 | 0 |
| [cargo_crate](../art/cargo_crate.json) | `CRATE_6`, `SPCARGO_CREDITS` | 26,996 | 2,516 | 5 | 26,747,308 | 1 | 0 |
| [cargo_medical](../art/cargo_medical.json) | `SPCARGO_MEDICAL` | 29,956 | 3,356 | 9 | 22,867,684 | 1 | 0 |
| [comms_satellite](../art/comms_satellite.json) | `SATELLITE` | 4,064 | 928 | 9 | 28,642,476 | 1 | 0 |
| [credit_crystal](../art/credit_crystal.json) | `MP_CREDIT_CRYSTAL_*` | 33,360 | 4,376 | 5 | 16,709,372 | 1 | 0 |
| [credit_dropoff](../art/credit_dropoff.json) | `MP_CREDIT_DROPOFF_GOAL_*` | 38,456 | 4,360 | 9 | 23,520,484 | 1 | 0 |
| [mars_billboard](../art/mars_billboard.json) | `MARS_BILLBOARD_GC10_CINEMATIC` | 8,800 | 1,088 | 5 | 17,201,244 | 16 | 0 |
| [mission_core_crystal](../art/mission_core_crystal.json) | `COMPUTER_CORE` | 48,688 | 3,136 | 9 | 24,774,500 | 1 | 0 |
| [nav_buoy](../art/nav_buoy.json) | `NAVIGATIONAL_BOUY` | 33,132 | 2,868 | 5 | 18,727,268 | 1 | 0 |
| [training_beacon](../art/training_beacon.json) | `TRAINING_COMBAT_BEACON`, `ARENA_BOUY1` | 39,164 | 4,860 | 5 | 8,702,356 | 1 | 0 |

### Wave 29 field, specialty and derelict packages (24)

The [matcher](steam-world-runtime.md) separates shared rock textures by their measured triangles. ROIDK also matches the ROCK01 package. The two CROID packages are comparison candidates for the same mission label.

| Study | Retail source | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [asteroid_field_a](../art/asteroid_field_a.json) | `ROIDA.PAK` | — | 107,639 | 8,863 | 3 | 17,294,844 | 1 | 0 |
| [asteroid_field_b](../art/asteroid_field_b.json) | `ROIDB.PAK` | — | 107,640 | 8,862 | 3 | 17,260,412 | 1 | 0 |
| [asteroid_field_e](../art/asteroid_field_e.json) | `ROIDE.PAK` | — | 95,303 | 8,861 | 3 | 16,790,308 | 1 | 0 |
| [asteroid_field_f](../art/asteroid_field_f.json) | `ROIDF.PAK` | — | 107,638 | 8,863 | 3 | 17,296,432 | 1 | 0 |
| [asteroid_field_h](../art/asteroid_field_h.json) | `ROIDH.PAK` | — | 107,639 | 8,864 | 3 | 17,290,568 | 1 | 0 |
| [asteroid_field_i](../art/asteroid_field_i.json) | `ROIDI.PAK` | — | 107,608 | 8,861 | 3 | 17,258,640 | 1 | 0 |
| [asteroid_field_k](../art/asteroid_field_k.json) | `ROIDK.PAK` | `ASTEROID_1` | 107,640 | 8,864 | 3 | 17,249,332 | 1 | 0 |
| [asteroid_field_n](../art/asteroid_field_n.json) | `ROIDN.PAK` | — | 92,645 | 8,863 | 3 | 16,735,748 | 1 | 0 |
| [asteroid_ice_2](../art/asteroid_ice_2.json) | `ICEROID2.PAK` | `ICE_ROID_2` | 116,599 | 8,864 | 3 | 17,603,560 | 1 | 0 |
| [asteroid_mover](../art/asteroid_mover.json) | `MOVEROID.PAK` | — | 86,539 | 8,864 | 3 | 16,331,384 | 1 | 0 |
| [asteroid_belt_cluster](../art/asteroid_belt_cluster.json) | `ROIDBELT.PAK` | — | 25,872 | 4,752 | 1 | 10,706,660 | 1 | 0 |
| [asteroid_crystal_7](../art/asteroid_crystal_7.json) | `CROID7.PAK` | `KC2_ASTEROID` | 27,760 | 7,652 | 3 | 13,988,548 | 1 | 0 |
| [asteroid_crystal_8](../art/asteroid_crystal_8.json) | `CROID8.PAK` | `KC2_ASTEROID` | 32,559 | 8,612 | 3 | 14,324,984 | 1 | 0 |
| [asteroid_gravity_1](../art/asteroid_gravity_1.json) | `MPGROID1.PAK` | `MP_GRAVITY_ROID_1` | 22,000 | 6,500 | 1 | 9,384,788 | 1 | 0 |
| [asteroid_gravity_2](../art/asteroid_gravity_2.json) | `MPGROID2.PAK` | `MP_GRAVITY_ROID_2` | 22,000 | 6,500 | 1 | 9,368,596 | 1 | 0 |
| [asteroid_gravity_3](../art/asteroid_gravity_3.json) | `MPGROID3.PAK` | `MP_GRAVITY_ROID_3` | 22,000 | 6,500 | 1 | 9,354,644 | 1 | 0 |
| [asteroid_city_tunnel](../art/asteroid_city_tunnel.json) | `BGROID.OCF` | `MP_TUNNEL_CITY_ROID` | 38,987 | 7,616 | 6 | 16,641,728 | 1 | 0 |
| [space_junk_03](../art/space_junk_03.json) | `JNK03.PAK` | `JUNK_03` | 12,312 | 1,944 | 5 | 17,576,452 | 1 | 0 |
| [space_junk_04](../art/space_junk_04.json) | `JNK04.PAK` | `JUNK_04` | 8,772 | 1,624 | 5 | 17,535,188 | 1 | 0 |
| [space_junk_05](../art/space_junk_05.json) | `JNK05.PAK` | `JUNK_05` | 24,752 | 4,388 | 5 | 18,925,492 | 1 | 0 |
| [space_junk_07](../art/space_junk_07.json) | `JNK07.PAK` | `JUNK_07` | 17,588 | 3,136 | 5 | 18,304,180 | 1 | 0 |
| [space_junk_08](../art/space_junk_08.json) | `JNK08.PAK` | `JUNK_08` | 22,612 | 3,476 | 5 | 18,489,060 | 1 | 0 |
| [space_junk_09](../art/space_junk_09.json) | `JNK09.PAK` | `JUNK_09` | 24,896 | 8,409 | 5 | 18,747,248 | 1 | 0 |
| [space_junk_10](../art/space_junk_10.json) | `JNK10.PAK` | `JUNK_10` | 23,392 | 4,368 | 5 | 18,758,660 | 1 | 0 |

## E12 · Explosion debris (11)

The three hull packages have identical opaque geometry. The default is `debris_hull_1`. Use the [variant selector](steam-world-runtime.md) for the other two. The four shards share a texture but have different triangle edges.

| Study | Retail source | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [debris_hull_1](../art/debris_hull_1.json) | `DEBRIS1.PAK` | — | 50,528 | 5,056 | 4 | 20,098,084 | 1 | 0 |
| [debris_hull_2](../art/debris_hull_2.json) | `DEBRIS2.PAK` | — | 50,836 | 5,124 | 4 | 20,113,348 | 1 | 0 |
| [debris_hull_3](../art/debris_hull_3.json) | `DEBRIS3.PAK` | — | 50,036 | 5,004 | 4 | 20,067,236 | 1 | 0 |
| [debris_shard_1](../art/debris_shard_1.json) | `DBSHARD1.PAK` | — | 3,940 | 428 | 4 | 17,035,236 | 1 | 0 |
| [debris_shard_2](../art/debris_shard_2.json) | `DBSHARD2.PAK` | — | 4,288 | 432 | 4 | 17,052,260 | 1 | 0 |
| [debris_shard_3](../art/debris_shard_3.json) | `DBSHARD3.PAK` | — | 3,808 | 416 | 4 | 17,024,164 | 1 | 0 |
| [debris_shard_4](../art/debris_shard_4.json) | `DBSHARD4.PAK` | — | 4,592 | 484 | 4 | 17,078,036 | 1 | 0 |
| [debris_small_1](../art/debris_small_1.json) | `SDEBRIS1.PAK` | — | 48,064 | 4,276 | 4 | 19,896,980 | 1 | 0 |
| [debris_small_2](../art/debris_small_2.json) | `SDEBRIS2.PAK` | — | 19,746 | 2,067 | 4 | 18,059,840 | 1 | 0 |
| [debris_rock_1](../art/debris_rock_1.json) | `RDEBRIS1.PAK` | — | 35,326 | 2,208 | 2 | 18,567,380 | 1 | 0 |
| [debris_rock_2](../art/debris_rock_2.json) | `RDEBRIS2.PAK` | — | 33,789 | 2,112 | 2 | 18,470,376 | 1 | 0 |

## E12 · Ordnance and pickups (9)

The four deployed mine studies use MINEINRT, MINEPWER, MINEREMT and MINESHLD. They have no separate object labels. The training mine uses SGPOD. The object register has no E12 rows. Mine and pickup comparisons use E11 candidates. The [effects inventory](effects-inventory.md) associates the heavy torpedo with TORPSECO. Six checks passed for drives, exhaust and laser fire. Weapon origins, impact timing and consecutive effects under heavy combat remain pending. Projectile mounts, mine behaviour and pickup tints need separate review.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [laser_mine](../art/laser_mine.json) | `PIRATE_MINE_HVYLASER` | 52,460 | 6,052 | 10 | 29,526,092 | 1 | 0 |
| [space_mine](../art/space_mine.json) | `PIRATE_MINE_TRG` | 24,228 | 3,012 | 8 | 18,203,836 | 1 | 0 |
| [space_torpedo](../art/space_torpedo.json) | — | 22,088 | 3,112 | 8 | 18,100,764 | 1 | 0 |
| [inertial_mine](../art/inertial_mine.json) | — | 20,604 | 1,884 | 8 | 18,139,196 | 1 | 0 |
| [power_mine](../art/power_mine.json) | — | 14,838 | 1,564 | 8 | 17,646,100 | 1 | 0 |
| [remote_mine](../art/remote_mine.json) | — | 8,668 | 1,520 | 8 | 17,351,372 | 1 | 0 |
| [shield_mine](../art/shield_mine.json) | — | 9,976 | 1,304 | 8 | 17,390,652 | 1 | 0 |
| [training_mine](../art/training_mine.json) | `TRAINING_MINE` | 7,664 | 652 | 8 | 17,230,636 | 1 | 0 |
| [powerup_core](../art/powerup_core.json) | `MP_POWERUP_*`, `POWERUP_*` | 31,940 | 4,132 | 8 | 18,552,956 | 1 | 0 |

## Remaining retail work

The comparison list includes 149 candidate identifiers. The remaining 90 have no study mapped here. All 239 still need individual assignment or an explicit decision to reuse or defer a variant. The following groups list every unmatched identifier.

### Structures and gates (33)

`AI_LANDING_PLATFORM`, `ARENA_STATION`, `BARON_HAJOD_SLAVE`, `BARON_ONRALD_STATION`, `BFLAT01_BC06_ONLY`, `BFLAT02_BC06_ONLY`, `BFLAT03_GC10_ONLY`, `BFLAT04_GC10_ONLY`, `BORA_BASE_MINE`, `BORA_FRONTIER_STATION`, `BORA_FRONTIER_STATION_PLTFORM`, `BORA_INDEP_RESEARCH_FACILITY`, `BORA_MINE`, `BORA_SPACE_STATION`, `CASSITOR_PRODUCTION_FACILITY`, `CASSITOR_SHIPYARD`, `CHAMPION_SHIPYARD`, `DISPUTB_STARBASE`, `DISPUTED_BORA_BASE_MINE`, `DISPUTG_STARBASE`, `GALSPAN_RESEARCH_FACILITY`, `GALSPAN_RESEARCH_FACILITY_2`, `GALSPAN_SING_PLATFORM_PIECE`, `GALSPAN_SING_PLTFRM_PIECE_HUSK`, `GEN_PIRATE_MERCENARY_STATION`, `GUN_PLATFORM1`, `GUN_PLATFORM2`, `INDEPENDENCE_BASE`, `MALKAR_STATION`, `RETRIBUTION_SHIPYARD`, `SOL_TRAINING_COURSE`, `STAR_PATROL_STATION`, `TRAINING_COURSE`

### Large hulls and transports (7)

`BORA_HVY_FREIGHTER`, `BORA_LIGHT_FREIGHTER`, `EXILE_STAR_PATROL_CAPSHIP`, `GALSPAN_HEAVY_FREIGHTER`, `GALSPAN_LT_FREIGHTER`, `GALSPAN_MINELAYER`, `GENERIC_MINETENDER`

### Props, pickups and other (19)

`ARENA_BOUY2`, `CRATE_5`, `CRATE_5_SPECIAL_PLACEHOLD`, `CRATE_7`, `CRYSTAL_BLUE`, `CRYSTAL_GREEN`, `CRYSTAL_ORANGE`, `CRYSTAL_RED`, `CRYSTAL_VIOLET`, `CRYSTAL_WHITE_UNIQUE`, `KC2_CRYSTAL`, `LASER_CORE`, `SPCARGO_ART`, `SPCARGO_CONTRABAND`, `SPCARGO_FOOD`, `SPCARGO_GOODS`, `SPCARGO_MINING`, `SPCARGO_PARTS`, `VACUUM_TRANSLUCENCY_MODULE`

### Small ships and drones (26)

`BARONESS_ONRALD_CHAMPION`, `BARON_MALKAR_CHAMPION`, `BIOLITH_DART`, `BORA_PIRATE_FIGHTER`, `BORA_SHUTTLE_MEDIUM`, `CASSITOR_ADVANCED_DRONE`, `CASSITOR_ADVANCED_DRONE_CARGO`, `CMI_DART`, `DART`, `DRONE_ATTACK`, `DRONE_CONTEST`, `DRONE_MULTIPURPOSE`, `EXILE_CLAW_MACE`, `EXILE_STAR_PATROL_ENFORCER`, `GALSPAN_SHUTTLE_MEDIUM`, `INDEPENDENT_MERC_GAR`, `LEOFF_COWARD_DESTRUCTABLE`, `LEOFF_COWARD_INDESTRUCTABLE`, `MALKAR_TREG`, `ONRALD_FLARE`, `REDSHIP_RORY`, `RED_PIRATE_FIGHTER_2`, `SOL_PATROL`, `SUSAN_BRADLEY_WARAXE`, `WINGMAN_MISHKA`, `WINGMAN_RAMOS`

### Space scenery and debris (5)

`ASTEROID_2`, `RIPSTAR_GRAVITY`, `ROID_MED_BROWN`, `ROID_SM_GREY_POINTS`, `TUNNEL_ROID`

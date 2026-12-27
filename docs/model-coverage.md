# Bundled model coverage

The [registry](../tools/glide/registry.py) covers **71 r01 studies** with paired near and far GLBs and 4K review frames. The 61-model estimate understates the [art inventory](../art) by ten. The difference is in the craft count. There are 11 flyables, 32 other craft, 11 structures and 17 scenery, prop, pickup and ordnance studies. Four of those last 17 are listed under E12 for effects review.

Run `python -m tools.glide.registry audit` from the repository root with Pillow and a C++17 compiler. On Windows the [fixture builder](../tests/test_renderer.py) uses MSVC x86 and the Windows SDK. The audit uses bundled exports only. The [fixture](../tests/renderer/shape.cpp) loads each packet through [shape.h](../tools/glide/shape.h), reports map count, threshold and both triangle counts, then tests rejection of a damaged copy. A pass establishes offline transport compatibility. Live placement, material appearance and gameplay still need their own evidence.

All 71 packets passed. They total **1,847,458,628 bytes**, ranging from 8,106,060 to 33,367,364 bytes including the 12-byte header. Each packet is smaller than 32 MiB.

## Reading the tables

- Near and far are triangle counts. Batches are material draws **per level**, equal across the pair. Study links open the corresponding design spec.
- The m/unit column restores the source scale. Multiply packet positions by this value to obtain metres. SHP1 stores no scale field. For larger models the registry divides both levels by the same power of two to fit the reader’s ±32 limit. Source anchors stay in metres.
- Half counts the 1024 px maps reduced to 512 px in memory. The [fleet rules](../tools/glide/fleet_packs.py) stay intact, including unchanged Kite and Sable packets. Other studies reduce only enough maps to fit, starting with wear and metallic/roughness data. Each reduction saves 3 MiB. The CLI names the affected maps. Review these finishes close up.
- The [object register](../plan/objects.csv) has 239 candidates, all without asset or evidence assignments. The crosswalk proposes comparisons by role and [study recipe](../tools/studio). An asterisk groups related identifiers. A dash means there is no unambiguous object row. Shared designs leave individual variants open.
- Passed and pending counts below refer to [coverage checks](../plan/coverage.csv), independently of packet counts. No tracker status changes follow from this audit.

## E06/E07/E08 · Flyable exteriors (11)

The [fleet roster](../plan/fleet.csv) has **11/11** exterior studies in review for 13 candidate types. E06 Orion (Kite) and E07 Mako (Sable) have cockpits in review and flight work in progress. Check faction variants separately. E06 has one passed cabin check. E07 has 14 passed checks and two pending checks covering the exile handoff and extreme Mako zoom. E08 has no coverage rows. Cockpits and flight remain pending for its nine ships.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [E06 Orion (kite)](../art/kite.json) | `AGT_ORION`, `GALSPAN_ORION` | 99,807 | 8,788 | 9 | 19,573,608 | 1 | 0 |
| [E07 Mako (sable)](../art/sable.json) | `AGT_MAKO`, `INDEPENDENT_MERC_MAKO` | 83,870 | 6,882 | 8 | 26,915,732 | 1 | 0 |
| [E08 Poseidon (poseidon)](../art/poseidon.json) | `GALSPAN_POSEIDON` | 94,160 | 8,674 | 8 | 31,071,668 | 1 | 0 |
| [E08 Pegasus (pegasus)](../art/pegasus.json) | `GALSPAN_PEGASUS` | 84,746 | 8,474 | 8 | 30,390,284 | 1 | 0 |
| [E08 Phoenix (phoenix)](../art/phoenix.json) | `GALSPAN_PHOENIX` | 116,604 | 8,938 | 8 | 31,935,972 | 1 | 0 |
| [E08 Archangel (archangel)](../art/archangel.json) | `GALSPAN_ARCHANGEL` | 111,250 | 8,682 | 8 | 31,742,380 | 1 | 0 |
| [E08 Cutlass (cutlass)](../art/cutlass.json) | `BORA_CUTLASS` | 93,448 | 8,888 | 11 | 30,959,444 | 1 | 3 |
| [E08 Battleaxe (battleaxe)](../art/battleaxe.json) | `BORA_BATTLEAXE` | 114,050 | 7,786 | 9 | 30,504,308 | 1 | 0 |
| [E08 Mace (mace)](../art/mace.json) | `BORA_MACE` | 88,796 | 8,968 | 10 | 30,413,004 | 1 | 3 |
| [E08 Claymore (claymore)](../art/claymore.json) | `BORA_CLAYMORE` | 119,490 | 8,390 | 10 | 33,014,604 | 1 | 1 |
| [E08 Warhammer (warhammer)](../art/warhammer.json) | `BORA_WARHAMMER` | 103,096 | 7,524 | 10 | 31,476,764 | 1 | 1 |

## E09 · Other craft (32)

The 78 candidates comprise 28 large hulls and transports and 50 small ships and drones. Tern is a cargo freighter without an established retail class. The two ore harvesters have no explicit miner row. Keep them separate from minelayers. Both coverage checks remain pending, covering freighter distance and clearance through two jumps, plus turbines, turrets and destructible modules.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [baronial_shuttle](../art/baronial_shuttle.json) | `BARONIAL_SHUTTLE` | 71,604 | 3,192 | 9 | 30,709,044 | 1 | 3 |
| [bora_carrier](../art/bora_carrier.json) | `BORA_CARRIER` | 93,868 | 4,496 | 9 | 27,909,204 | 4 | 0 |
| [bora_cruiser](../art/bora_cruiser.json) | `BORA_CRUISER` | 94,836 | 5,648 | 9 | 28,800,788 | 4 | 0 |
| [bora_dagger](../art/bora_dagger.json) | `BORA_DAGGER` | 33,128 | 2,572 | 7 | 27,350,932 | 1 | 0 |
| [bora_destroyer](../art/bora_destroyer.json) | `BORA_DESTROYER` | 97,076 | 4,484 | 9 | 28,679,972 | 4 | 0 |
| [bora_frigate](../art/bora_frigate.json) | `BORA_FRIGATE` | 104,976 | 3,524 | 9 | 28,486,164 | 2 | 0 |
| [bora_miner](../art/bora_miner.json) | — | 68,388 | 4,164 | 9 | 26,188,260 | 2 | 0 |
| [cassitor_drone](../art/cassitor_drone.json) | `CASSITOR_ASSAULT_DRONE` | 36,556 | 3,250 | 8 | 28,575,780 | 1 | 0 |
| [galspan_carrier](../art/galspan_carrier.json) | `GALSPAN_CARRIER` | 108,464 | 6,112 | 8 | 30,915,196 | 4 | 1 |
| [galspan_cruiser](../art/galspan_cruiser.json) | `GALSPAN_CRUISER` | 97,104 | 7,236 | 8 | 32,361,900 | 4 | 0 |
| [galspan_destroyer](../art/galspan_destroyer.json) | `GALSPAN_DESTROYER` | 78,620 | 3,912 | 8 | 31,683,404 | 4 | 0 |
| [galspan_miner](../art/galspan_miner.json) | — | 74,230 | 4,280 | 8 | 30,605,092 | 2 | 0 |
| [hajod_fighter](../art/hajod_fighter.json) | `HAJOD_FIGHTER_1`, `HAJOD_FIGHTER_2` | 60,544 | 3,552 | 7 | 29,110,116 | 1 | 0 |
| [haven](../art/haven.json) | `MEDICAL_FRIGATE` | 117,587 | 6,814 | 11 | 32,016,608 | 1 | 3 |
| [ibis](../art/ibis.json) | `GALSPAN_FRIGATE` | 76,344 | 4,378 | 10 | 33,163,620 | 1 | 0 |
| [light_freighter](../art/light_freighter.json) | `GENERIC_LIGHT_FREIGHTER` | 58,456 | 4,892 | 9 | 32,911,604 | 1 | 2 |
| [luxury_liner](../art/luxury_liner.json) | `LUXURY_LINER` | 88,696 | 3,904 | 9 | 30,526,820 | 4 | 3 |
| [merc_corvus](../art/merc_corvus.json) | `GALSPAN_MERC_CORVUS` | 69,292 | 3,596 | 9 | 30,464,068 | 1 | 3 |
| [merc_dart](../art/merc_dart.json) | `INDEPENDENT_MERC_DART` | 47,840 | 2,068 | 9 | 31,229,044 | 1 | 2 |
| [merc_piranha](../art/merc_piranha.json) | `INDEPENDENT_MERC_PIRANHA` | 91,184 | 3,704 | 10 | 30,846,028 | 1 | 1 |
| [pirate_demon](../art/pirate_demon.json) | `DEMON_PIRATE_FIGHTER` | 74,572 | 2,772 | 10 | 32,962,700 | 1 | 0 |
| [pirate_manta](../art/pirate_manta.json) | `SKAV_PIRATE_MANTA` | 82,072 | 2,936 | 10 | 30,419,180 | 1 | 1 |
| [pirate_shrike](../art/pirate_shrike.json) | `RED_PIRATE_SHRIKE` | 79,788 | 2,558 | 10 | 33,367,364 | 1 | 0 |
| [science_vessel](../art/science_vessel.json) | `SCIENCE_VESSEL` | 82,228 | 3,524 | 9 | 33,013,028 | 2 | 2 |
| [shuttle_medium](../art/shuttle_medium.json) | `SHUTTLE_MEDIUM` | 73,444 | 3,468 | 9 | 32,826,692 | 1 | 2 |
| [spy_probe](../art/spy_probe.json) | `SPY_PROBE` | 33,820 | 2,540 | 6 | 8,106,060 | 1 | 0 |
| [star_patrol_capital](../art/star_patrol_capital.json) | `STAR_PATROL_CAPITAL_SHIP` | 67,544 | 4,052 | 10 | 32,648,172 | 2 | 2 |
| [star_patrol_enforcer](../art/star_patrol_enforcer.json) | `STAR_PATROL_ENFORCER` | 65,948 | 2,640 | 11 | 31,203,188 | 1 | 5 |
| [tern](../art/tern.json) | — | 116,404 | 6,834 | 10 | 33,212,116 | 1 | 1 |
| [tns_inquirer](../art/tns_inquirer.json) | `TNS_INQUIRER` | 41,500 | 4,180 | 8 | 10,694,124 | 1 | 0 |
| [void_pirate](../art/void_pirate.json) | `VOID_PIRATE_FIGHTER` | 73,356 | 3,468 | 9 | 30,871,812 | 1 | 3 |
| [worker_drone](../art/worker_drone.json) | `DRONE_WORKER` | 27,508 | 3,244 | 9 | 23,588,644 | 1 | 0 |

## E10 · Structures and gates (11)

There are 67 structure and gate candidates. Relay is an offline jump-gate study. Compare it with the hypergate before assigning it. Five checks passed for gate visuals, guidance, hangar and station finishes. End-to-end hypergate passage and docking or launch clearance remain pending.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [accelerator_ring](../art/accelerator_ring.json) | `ACCELERATOR_RING` | 85,888 | 5,128 | 9 | 26,172,388 | 1 | 0 |
| [bora_station](../art/bora_station.json) | `BORA_STARBASE`, `MP_BORA_BASE`, `BORA_INDEP_MINING_FACILITY` | 111,580 | 4,876 | 9 | 16,347,076 | 128 | 0 |
| [colony_station](../art/colony_station.json) | `GENERIC_COLONY_STATION`, `GANYMEDE_STATION`, `FRONTIER_STARBASE` | 81,464 | 8,292 | 8 | 31,682,156 | 8 | 0 |
| [galspan_station](../art/galspan_station.json) | `GALSPAN_STARBASE`, `MP_GALSPAN_BASE`, `GALSPAN_SPACE_STATION`, `GALSPAN_OUTPOST` | 52,288 | 2,704 | 8 | 10,730,692 | 32 | 0 |
| [gun_platform](../art/gun_platform.json) | `MAD_PIRATE_PLATFORM`, `MP_GUN_PLATFORM` | 72,656 | 4,924 | 9 | 25,217,332 | 1 | 0 |
| [medical_facility](../art/medical_facility.json) | `MEDICAL_FACILITY` | 60,380 | 4,320 | 9 | 24,871,220 | 4 | 0 |
| [mega_gate](../art/mega_gate.json) | `MEGA_GATE` | 79,188 | 4,224 | 8 | 19,913,196 | 4 | 0 |
| [orbital_shipyard](../art/orbital_shipyard.json) | `INDEPENDENT_SHIPYARD`, `GALSPAN_CONSTRUCTION_FACILITY`, `BORA_INDEP_CONSTRUC_FACILITY` | 78,352 | 4,944 | 9 | 25,833,124 | 8 | 0 |
| [relay](../art/relay.json) | `HYPER_GATE` | 67,606 | 3,672 | 9 | 20,426,668 | 2 | 0 |
| [repair_platform](../art/repair_platform.json) | `PLAYER_REPAIR_PLATFORM` | 99,256 | 5,992 | 9 | 26,497,444 | 1 | 0 |
| [singularity_array](../art/singularity_array.json) | `RIPSTAR`, `GALSPAN_SINGULARITY_PLATFORM`, `CASSITOR_CONTROL_ARRAY` | 99,364 | 5,492 | 8 | 31,077,692 | 4 | 0 |

## E11 · Scenery and props (13)

There are 29 scenery and debris candidates and 52 prop, pickup and other candidates. Some pickups and mines appear under E12 below. Five checks passed for skies, worlds, the solar disk and asteroid views. Nebulae, dust, dense sectors, navigation props, pickups and training objects still need coverage.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [asteroid_brown](../art/asteroid_brown.json) | `ROID_SM_BROWN`, `ROID_SM_BROWN2` | 32,768 | 8,192 | 1 | 10,159,108 | 1 | 0 |
| [asteroid_green](../art/asteroid_green.json) | `ROID_XL_GREEN`, `ROID_MED_GREEN`, `ROID_MED_GREEN2` | 32,768 | 8,192 | 1 | 10,244,388 | 1 | 0 |
| [asteroid_grey](../art/asteroid_grey.json) | `ROID_LRG_GREY`, `ROID_SM_GREY` | 49,808 | 8,064 | 3 | 15,346,068 | 1 | 0 |
| [asteroid_ice](../art/asteroid_ice.json) | `ICE_ROID_1`, `ICE_ROID_2` | 36,172 | 8,432 | 5 | 17,041,732 | 1 | 0 |
| [space_junk](../art/space_junk.json) | `JUNK_*` | 32,564 | 5,988 | 5 | 18,825,220 | 1 | 0 |
| [tunnel_asteroid](../art/tunnel_asteroid.json) | `MP_TUNNEL_ROID`, `MP_TUNNEL_CITY_ROID` | 115,584 | 8,448 | 10 | 31,196,428 | 4 | 2 |
| [cargo_crate](../art/cargo_crate.json) | `CRATE_6`, `SPCARGO_CREDITS` | 26,996 | 2,516 | 5 | 26,747,308 | 1 | 0 |
| [cargo_medical](../art/cargo_medical.json) | `SPCARGO_MEDICAL` | 29,956 | 3,356 | 9 | 22,867,684 | 1 | 0 |
| [comms_satellite](../art/comms_satellite.json) | `SATELLITE` | 64,608 | 3,536 | 8 | 19,336,316 | 1 | 0 |
| [credit_crystal](../art/credit_crystal.json) | `MP_CREDIT_CRYSTAL_*` | 33,360 | 4,376 | 5 | 16,709,372 | 1 | 0 |
| [credit_dropoff](../art/credit_dropoff.json) | `MP_CREDIT_DROPOFF_GOAL_*` | 38,456 | 4,360 | 9 | 23,520,484 | 1 | 0 |
| [nav_buoy](../art/nav_buoy.json) | `NAVIGATIONAL_BOUY` | 33,132 | 2,868 | 5 | 18,727,268 | 1 | 0 |
| [training_beacon](../art/training_beacon.json) | `TRAINING_COMBAT_BEACON`, `ARENA_BOUY1` | 39,164 | 4,860 | 5 | 8,702,356 | 1 | 0 |

## E12 · Ordnance and pickups (4)

The object register has no E12 rows. Mine and pickup comparisons use E11 candidates. The [effects inventory](effects-inventory.md) associates the heavy torpedo with TORPSECO. Six checks passed for drives, exhaust and laser fire. Weapon origins, impact timing and consecutive effects under heavy combat remain pending. Projectile mounts, mine behaviour and pickup tints need separate review.

| Study | Candidate types | Near | Far | Batches | SHP1 bytes | m/unit | Half |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [laser_mine](../art/laser_mine.json) | `PIRATE_MINE_HVYLASER` | 52,460 | 6,052 | 10 | 29,526,092 | 1 | 0 |
| [space_mine](../art/space_mine.json) | `PIRATE_MINE_TRG`, `TRAINING_MINE` | 24,228 | 3,012 | 8 | 18,203,836 | 1 | 0 |
| [space_torpedo](../art/space_torpedo.json) | — | 22,088 | 3,112 | 8 | 18,100,764 | 1 | 0 |
| [powerup_core](../art/powerup_core.json) | `MP_POWERUP_*`, `POWERUP_*` | 31,940 | 4,132 | 8 | 18,552,956 | 1 | 0 |

## Remaining retail work

The comparison list includes 115 candidate identifiers. The remaining 124 have no study mapped here. All 239 still need individual assignment or an explicit decision to reuse or defer a variant. The following groups list every unmatched identifier.

### Structures and gates (44)

`AI_LANDING_PLATFORM`, `ARENA_STATION`, `ATLANTIC_CASINO_STATION`, `BARON_HAJOD_SLAVE`, `BARON_HAJOD_STATION`, `BARON_ONRALD_STATION`, `BFLAT01_BC06_ONLY`, `BFLAT02_BC06_ONLY`, `BFLAT03_GC10_ONLY`, `BFLAT04_GC10_ONLY`, `BORA_BASE_MINE`, `BORA_FRONTIER_STATION`, `BORA_FRONTIER_STATION_PLTFORM`, `BORA_INDEP_RESEARCH_FACILITY`, `BORA_MINE`, `BORA_SPACE_STATION`, `CASSITOR_MAIN_STATION`, `CASSITOR_PRODUCTION_FACILITY`, `CASSITOR_SHIPYARD`, `CHAMPION_SHIPYARD`, `DISPUTB_STARBASE`, `DISPUTED_BORA_BASE_MINE`, `DISPUTG_STARBASE`, `EARTH_STARBASE`, `GALSPAN_RESEARCH_FACILITY`, `GALSPAN_RESEARCH_FACILITY_2`, `GALSPAN_SING_PLATFORM_PIECE`, `GALSPAN_SING_PLTFRM_PIECE_HUSK`, `GEN_PIRATE_MERCENARY_STATION`, `GUN_PLATFORM1`, `GUN_PLATFORM2`, `HALLEY_RESEARCH_BASE`, `HUB_STARBASE`, `INDEPENDENCE_BASE`, `MAD_PIRATE_STATION`, `MALKAR_SISTINE_CHAPEL`, `MALKAR_STATION`, `MIRA_VISTA_SHIPYARD`, `OUTWORLDS_STARBASE`, `REDSHIP_CASINO_STATION`, `RETRIBUTION_SHIPYARD`, `SOL_TRAINING_COURSE`, `STAR_PATROL_STATION`, `TRAINING_COURSE`

### Large hulls and transports (15)

`ARMON_PATROLI_BLACK_MARKET_SHIP`, `BORA_HVY_FREIGHTER`, `BORA_LEVIATHAN`, `BORA_LIGHT_FREIGHTER`, `BORA_MINELAYER`, `DELIVERANCE_BC10_ONLY`, `EXILE_STAR_PATROL_CAPSHIP`, `GALSPAN_HEAVY_FREIGHTER`, `GALSPAN_LT_FREIGHTER`, `GALSPAN_MINELAYER`, `GENERIC_HEAVY_FREIGHTER`, `GENERIC_MINELAYER`, `GENERIC_MINETENDER`, `TYCHO_BRAHE`, `ZEUS_GALSPAN_CARRIER`

### Props, pickups and other (22)

`ARENA_BOUY2`, `BOO_SPECIAL_OBJECT`, `COMPUTER_CORE`, `CRATE_5`, `CRATE_5_SPECIAL_PLACEHOLD`, `CRATE_7`, `CRYSTAL_BLUE`, `CRYSTAL_GREEN`, `CRYSTAL_ORANGE`, `CRYSTAL_RED`, `CRYSTAL_VIOLET`, `CRYSTAL_WHITE_UNIQUE`, `KC2_CRYSTAL`, `LASER_CORE`, `MARS_BILLBOARD_GC10_CINEMATIC`, `SPCARGO_ART`, `SPCARGO_CONTRABAND`, `SPCARGO_FOOD`, `SPCARGO_GOODS`, `SPCARGO_MINING`, `SPCARGO_PARTS`, `VACUUM_TRANSLUCENCY_MODULE`

### Small ships and drones (33)

`BARONESS_ONRALD_CHAMPION`, `BARON_MALKAR_CHAMPION`, `BIOLITH_DART`, `BORA_PIRATE_FIGHTER`, `BORA_SHUTTLE_MEDIUM`, `CASSITOR_ADVANCED_DRONE`, `CASSITOR_ADVANCED_DRONE_CARGO`, `CLAW`, `CMI_DART`, `DART`, `DRONE_ATTACK`, `DRONE_CONTEST`, `DRONE_MULTIPURPOSE`, `EXILE_CLAW_MACE`, `EXILE_STAR_PATROL_ENFORCER`, `GALSPAN_SHUTTLE_MEDIUM`, `INDEPENDENT_MERC_GAR`, `LEOFF_COWARD_DESTRUCTABLE`, `LEOFF_COWARD_INDESTRUCTABLE`, `MALKAR_TREG`, `MANTA`, `ONRALD_FLARE`, `REDSHIP_RORY`, `RED_PIRATE_FIGHTER_2`, `RIPPER`, `SHUTTLE_SMALL`, `SOL_PATROL`, `SOL_SHUTTLE_EXILE_CINEMATIC`, `SUSAN_BRADLEY_WARAXE`, `TRAINING_FIGHTER`, `VALIANT`, `WINGMAN_MISHKA`, `WINGMAN_RAMOS`

### Space scenery and debris (10)

`ASTEROID_1`, `ASTEROID_2`, `KC2_ASTEROID`, `MP_GRAVITY_ROID_1`, `MP_GRAVITY_ROID_2`, `MP_GRAVITY_ROID_3`, `RIPSTAR_GRAVITY`, `ROID_MED_BROWN`, `ROID_SM_GREY_POINTS`, `TUNNEL_ROID`

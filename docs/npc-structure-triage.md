# Object register and composite review · Steam build 19321

[Objects](../plan/objects.csv) · [Epic scope](../plan/epics.md) · [Study inventory](model-coverage.md) · [Validator](../tools/studio/triage.py)

All 239 labels have at least one indexed entity in the base archive. Of 1,186 file and label pairs, all 1,186 have an entity. There are **13,841 typed records** and eight untyped records. Zero labels can be retired as unused on this evidence. **30** occur exclusively in BW/DM files, **32** in both sets and **177** only outside BW/DM. This measures sector placement, without proving a spawn, player control, availability of a particular mode or a visible draw.

| Scope | Labels | Entities | Design | Compare | Retain | BW/DM only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E09.1 small | 50 | 1,029 | 15 | 20 | 15 | 0 |
| E09.1 large | 28 | 225 | 13 | 13 | 2 | 0 |
| E10.2 | 67 | 836 | 7 | 56 | 4 | 4 |
| E11.3 scenery | 29 | 10,007 | 0 | 26 | 3 | 6 |
| E11.3 props | 52 | 1,106 | 7 | 43 | 2 | 20 |
| E06–08 | 13 | 638 | 13 | 0 | 0 | 0 |
| Total | 239 | 13,841 | 55 | 158 | 26 | 30 |

## How to read the tables

- **Design** identifies a built r01 study for the named design or role. **Compare** selects a kit or variant for side-by-side review only. **Retain** means keep the original with no confident study match. Every row still uses original behavior. No label merges or runtime approvals follow from this audit.
- **SPX** gives a sample sector. **Reach** is BW/DM only (MP), both (mixed) or outside those prefixes (other). **Entities** counts indexed records across all sectors. An MP-only row can still require a distinct mesh. The register has 13 pilot labels for 11 flyables, accounting for the two extra labels beyond 237.
- **DES, OCF and PAK are search leads** in separate namespaces. Each listed stem exists. Commas can indicate alternatives or components. A dash means no specific lead. PAK parentheses count level-zero part records, with ? for the legacy layout. Roid pool denotes ROIDA–F and ROIDH–J. Cargo pool denotes SPCARGO1–8. Numbering alone cannot assign colors, sizes or contents.
- The only DEF entries are FACE and SHIP. SHIP supplies multiplayer hull definitions. All 254 DES and 91 OCF entries have CBIN headers. The two sizes sum to the entry length. The six station rows discussed below have additional DES and OCF checks. Other rows retain their candidate status. A matching name, shared role or common study cannot establish a shared retail model. The [baseline](baseline.md) also records possible loose overrides.
- The [registry](../tools/glide/registry.py) contains 142 studies. The tables use 112. Eleven debris studies and eleven asteroid packages lack individual comparisons here. The [runtime crosswalk](steam-world-runtime.md) tracks these separately. The deployed inertial, power, remote and shield mine packages have no separate sector labels. The standalone starbase tower has no separate register label. The two ore harvesters `bora_miner` and `galspan_miner` have no explicit faction miner labels. Keep `space_torpedo` with [E12 projectiles](effects-inventory.md). Tern is a cargo comparison without a proven retail class.

Run `python -m tools.studio.triage` for register, fleet, resource, study and review-frame checks. Add `--archive "<installed TACHYON.PFF>"` to check the [reference digest](../data/baseline.json), counts and package evidence in memory. The [reader](../tachyon/archive.py) supplies the type table. From SPX offset 20 read count and start, then walk records by their second 16-bit field (byte size). The next 32-bit field indexes the zero-based type table. Skip the eight kind-zero records with index 0xffffffff. The referenced label set equals the type set in every file.

## E09.1 · Craft

Start in EARTH01 with the light freighter and Enforcer. Test the LTEFRGHT assembly hypothesis against separate head, middle, fin, jet, pole and engine packages. SOL_PATROL resolves to Enforcer in SHIPTEXT.BIN, while SOLPATRL.PAK has 16 parts. Preserve separate exile and patrol cases. The same text table calls RIPPER a Shrike and identifies BOTA, BOTB and BOTC as multipurpose, assault and advanced drones. Display names alone cannot bind an exterior.

HAJOD1 and HAJOD2 have 510 and 922 level-zero triangles. SHUTTLE, BORASHUT and GALSHUTT have 726, 780 and 774 respectively. Keep all five candidates distinct. Check [named wingmen](fleet-variants.md) by pilot and mission. A carrier kit needs independent engine, tank, turret and launch geometry checks. FRGTRT has base, dome and barrel records. GCBAY1 has a bay and ten arrow records. Do not bake these into the hull. SHIPTEXT calls GENERIC_MINETENDER a mineral mining vessel and GENERIC_MINELAYER a spy drone frigate. Verify payloads before assigning either a mining or a mine deployment role.

### Small ships and drones

| Label | SPX | Reach | Entities | Review | Study | DES | OCF | PAK | Check |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| `STAR_PATROL_ENFORCER` | EARTH01 | mixed | 105 | Design | star_patrol_enforcer | SOLPTRLF | - | SOLPATRL(16) | exterior |
| `SHUTTLE_MEDIUM` | EARTH01 | other | 25 | Design | shuttle_medium | GENSHUTF | - | SHUTTLE(5) | exterior |
| `SKAV_PIRATE_MANTA` | BORA03A | other | 75 | Design | pirate_manta | MANTAF | - | MANTA(3), SKAV3(1) | exterior |
| `RED_PIRATE_SHRIKE` | EARTH06B | other | 48 | Design | pirate_shrike | PRT_RF | - | RIPPER(5) | exterior |
| `BORA_SHUTTLE_MEDIUM` | BORA01A | other | 35 | Compare | shuttle_medium | BORASHUT | - | BORASHUT(5) | separate faction mesh |
| `DEMON_PIRATE_FIGHTER` | FRON11O | other | 74 | Design | pirate_demon | DEMON | - | DEMON(4) | exterior |
| `HAJOD_FIGHTER_2` | FRON01G | other | 36 | Compare | hajod_barracuda | HAJOD2 | - | HAJOD2(1) | heavier geometry |
| `INDEPENDENT_MERC_PIRANHA` | DISP02D | other | 41 | Design | merc_piranha | GENFTRF, PIRAHCMI | - | PIRANHA(3) | exterior |
| `VOID_PIRATE_FIGHTER` | BORA02C | other | 54 | Design | void_pirate | PRTGSF | - | PIRATE(4) | exterior |
| `GALSPAN_SHUTTLE_MEDIUM` | BORA02D | other | 18 | Compare | shuttle_medium | GALSHUTT | - | GALSHUTT(5) | separate faction mesh |
| `HAJOD_FIGHTER_1` | FRON01G | other | 42 | Compare | hajod_fighter | HAJOD1 | - | HAJOD1(1) | lighter geometry |
| `INDEPENDENT_MERC_DART` | EARTH03G | other | 27 | Design | merc_dart | DARTF | - | DART(4) | exterior |
| `CASSITOR_ASSAULT_DRONE` | MYST03A | other | 69 | Design | cassitor_drone | BOTB | - | BOTB(5) | exterior |
| `RED_PIRATE_FIGHTER_2` | FRON11L | other | 52 | Compare | pirate_shrike | PIRATE2 | - | PIRATE2(4), PIR2(4) | second pirate design |
| `SHUTTLE_SMALL` | FRON01B | other | 16 | Compare | shuttle_small | GENSHUTF | - | SHUTTLE(5) | check dimensions |
| `SUSAN_BRADLEY_WARAXE` | DISP01A | other | 6 | Retain | - | SUSAN | - | SUSANB(9) | named hull |
| `BORA_DAGGER` | DISP03D | other | 36 | Design | bora_dagger | - | - | - | confirm Dagger exterior |
| `BARONIAL_SHUTTLE` | FRON07B | other | 5 | Design | baronial_shuttle | BARSHUT | - | BARSHUT(5) | exterior |
| `DRONE_WORKER` | DISP03B | other | 46 | Design | worker_drone | MINERF | - | DRONE(7) | exterior |
| `INDEPENDENT_MERC_GAR` | DISP06A | other | 12 | Retain | - | PRTFTRF | - | PIRATE(4) | Gar silhouette |
| `TNS_INQUIRER` | DISP01B | other | 5 | Design | tns_inquirer | INQUIRER | - | INQUIRER(1) | exterior |
| `CASSITOR_ADVANCED_DRONE` | DISP07A | other | 21 | Compare | cassitor_drone | BOTC | - | BOTC(2) | advanced body |
| `GALSPAN_MERC_CORVUS` | DISP02A | other | 27 | Design | merc_corvus | CORVUS | - | CORVUS(7) | exterior |
| `LEOFF_COWARD_DESTRUCTABLE` | DISP02D | other | 4 | Retain | - | LEOFF1, LEOFF2 | - | - | destructible story state |
| `WINGMAN_RAMOS` | GALS01F | other | 3 | Retain | - | LAKITA | - | - | confirm hired hull |
| `CMI_DART` | EARTH02A | other | 12 | Compare | merc_dart | DARTCMI | - | DART(4) | contract markings |
| `DRONE_ATTACK` | FRON07A | other | 6 | Retain | - | BOTD, ATK | - | ATK(4) | weapon mounts |
| `SOL_SHUTTLE_EXILE_CINEMATIC` | EARTH05A | other | 2 | Compare | sol_shuttle_exile | SOLSHUT | - | SOLSHUT(5) | prisoner transport |
| `SPY_PROBE` | DISP04C | other | 5 | Design | spy_probe | GENSPYF | - | PROBE(1) | exterior |
| `WINGMAN_MISHKA` | NEUT01F | other | 2 | Retain | - | MISKA | - | - | confirm hired hull |
| `BARONESS_ONRALD_CHAMPION` | FRON11E | other | 2 | Retain | - | CHAMP_BO | - | - | champion identity |
| `BARON_MALKAR_CHAMPION` | FRON11F | other | 2 | Retain | - | CHAMP_BM | - | - | champion identity |
| `BIOLITH_DART` | EARTH05A | other | 3 | Compare | merc_dart | DARTBIO | - | DART(4) | Biolith markings |
| `BORA_PIRATE_FIGHTER` | FRON09A | other | 1 | Retain | - | PRTBSF | - | PIRATE(4) | faction silhouette |
| `CASSITOR_ADVANCED_DRONE_CARGO` | MYST04A | other | 15 | Compare | cassitor_drone | DRONCARG | - | BOTC(2) | cargo attachment |
| `CLAW` | EARTH07A | other | 9 | Compare | claw_fighter | CLAWF, CLAWX | - | CLAW(14) | check Poseidon association |
| `DART` | EARTH07A | other | 12 | Compare | merc_dart | DARTF | - | DART(4) | Earth encounter |
| `DRONE_CONTEST` | GALS06B | other | 14 | Retain | - | CONTEST | - | DRONE(7) | contest equipment |
| `DRONE_MULTIPURPOSE` | NEUT04C | other | 8 | Compare | worker_drone | BOTA | - | BOTA(3) | multipurpose body |
| `EXILE_CLAW_MACE` | EARTH05A | other | 1 | Retain | - | CLAWX | - | CLAW(14), MACE(4) | disambiguate scripted hull |
| `EXILE_STAR_PATROL_ENFORCER` | EARTH05A | other | 7 | Compare | star_patrol_enforcer | SOLPATRL, SOLPTRLF | - | SOLPATRL(16) | exile escort |
| `LEOFF_COWARD_INDESTRUCTABLE` | NEUT04B | other | 1 | Retain | - | LEOFF1, LEOFF2 | - | - | protected story state |
| `MALKAR_TREG` | FRON10A | other | 8 | Retain | - | TREG | - | TREG(5) | baronial hull |
| `MANTA` | EARTH07A | other | 8 | Compare | manta_fighter | MANTAF | - | MANTA(3) | Earth encounter |
| `ONRALD_FLARE` | FRON07B | other | 11 | Retain | - | NPCFLARE | - | NPCFLARE(4) | baronial hull |
| `REDSHIP_RORY` | NEUT06E | other | 1 | Retain | - | RORY | - | - | named pilot |
| `RIPPER` | EARTH07A | other | 6 | Compare | ripper_fighter | RIPPERF | - | RIPPER(5) | check Shrike identity |
| `SOL_PATROL` | EARTH07A | other | 8 | Compare | star_patrol_enforcer | SOLPATRL | - | SOLPATRL(16) | patrol encounter |
| `TRAINING_FIGHTER` | EARTH08A | other | 2 | Compare | merc_piranha | TRNGFITR | - | PIRANHA(3) | training target |
| `VALIANT` | FRON06A | other | 1 | Compare | valiant_fighter | VALIANT | VALIANT | - | inspect composite |

### Large hulls and transports

| Label | SPX | Reach | Entities | Review | Study | DES | OCF | PAK | Check |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| `GENERIC_LIGHT_FREIGHTER` | EARTH01 | other | 53 | Design | light_freighter | LTEFRGTF | LTEFRGHT | LTFRTHED(1), LTFRTMDA(1), LTFRTENG(1) | cargo clearance |
| `GALSPAN_CRUISER` | BORA04A | other | 15 | Design | galspan_cruiser | GALCRUSF | GALCRUIS | GCRSHED(1), GCRSMIDA(1), GCRSENG(1) | exterior |
| `LUXURY_LINER` | DISP01D | other | 15 | Design | luxury_liner | LUXLINEF | LUXLINER | LUXHED(1), LUXMIDA(1), LUXENG(1) | exterior |
| `BORA_HVY_FREIGHTER` | BORA01B | other | 25 | Compare | tern | BORAHFRT | HVYFRTR | HVYFRGHD(1), HVYFRGMD(1) | faction cargo fit |
| `BORA_CARRIER` | BORA05B | other | 8 | Design | bora_carrier | BORCARRF | BORCARRI | BCARHED(1), BCARMIDA(1), BCARTNKA(1) | exterior |
| `GALSPAN_DESTROYER` | BORA02D | other | 14 | Design | galspan_destroyer | GALDESTF | GALDEST | GDMAIN(1), GDRNWY(1), GDTWR(1) | exterior |
| `GALSPAN_LT_FREIGHTER` | GALS05A | other | 7 | Compare | light_freighter | GALFRT | LTEFRGHT | LTFRTHED(1), LTFRTFIN(1) | faction silhouette |
| `GENERIC_MINELAYER` | DISP01D | other | 7 | Compare | minelayer_vessel | GENMINLF | GENMINEL | MNLAYHD(1), MNLAYMDA(1), MNLAYENG(1) | check load and deployment |
| `BORA_CRUISER` | BORA02B | other | 7 | Design | bora_cruiser | BORCRUSF | BORCRUIS | BCBDYFT(1), BCBDYRE(1), BCTHRST(1) | exterior |
| `BORA_LIGHT_FREIGHTER` | MYST01A | other | 8 | Compare | light_freighter | BORAFRT | LTEFRGHT | LTFRTHED(1), LTFRTFIN(1) | faction silhouette |
| `GALSPAN_CARRIER` | BORA04A | other | 6 | Design | galspan_carrier | GALCARRI | GALCARRI | GCARHED(1), GCARMIDA(1), GCARENG(1) | exterior |
| `GALSPAN_FRIGATE` | BORA02D | other | 7 | Design | ibis | GALFRIG | GALFRIG | GFRGHED(1), GFRGMIDA(1), GFRGTWR(1) | exterior |
| `GALSPAN_HEAVY_FREIGHTER` | EARTH02A | other | 6 | Compare | tern | GALHFRTF | HVYFRTR | HVYFRGHD(1), HVYFRGMD(1) | faction cargo fit |
| `MEDICAL_FRIGATE` | GALS03A | other | 6 | Design | haven | MEDFRIG | MEDFRIG | MFMID01(1), MFANTNA(1), MFTHRST(1) | exterior |
| `STAR_PATROL_CAPITAL_SHIP` | EARTH02C | other | 7 | Design | star_patrol_capital | GENCAP | - | GENCAP(1) | exterior |
| `BORA_DESTROYER` | BORA01B | other | 5 | Design | bora_destroyer | BORADEST | BORADEST | BDESHED(1), BDESMIDA(1), BDESTWR(1) | exterior |
| `SCIENCE_VESSEL` | DISP03B | other | 7 | Design | science_vessel | SCIVESS | SCIVESS | SCIHED(1), SCIMID(1), SCIDOM(1) | exterior |
| `DELIVERANCE_BC10_ONLY` | DISP01A | other | 4 | Compare | deliverance | DELIVER | DELIVER | - | unique mission assembly |
| `GENERIC_MINETENDER` | EARTH02A | other | 3 | Compare | mineral_mining_vessel | GENMINTF | GENMINET | MNT2HD(1), MNT2MDA(1) | check mining role |
| `ARMON_PATROLI_BLACK_MARKET_SHIP` | FRON02 | other | 2 | Compare | armon_patroli | - | - | - | identify trader hull |
| `BORA_MINELAYER` | DISP02B | other | 4 | Compare | bora_minelayer | BORMINEL | BORMINEL | BMNLAYHD(1), BMNLAYMDA(1) | verify payload |
| `ZEUS_GALSPAN_CARRIER` | DISP03F | other | 2 | Compare | zeus_carrier | ZEUS | GALCARRI | GCARHED(1), GCARTRS(1) | flagship layout |
| `BORA_FRIGATE` | DISP07A | other | 1 | Design | bora_frigate | BORAFRIG | BORAFRIG | BORAFRIG(1), FRGTRT(3) | exterior |
| `BORA_LEVIATHAN` | BORA05B | other | 2 | Compare | bora_leviathan | - | - | - | identify heavy hull |
| `EXILE_STAR_PATROL_CAPSHIP` | EARTH05A | other | 1 | Compare | star_patrol_capital | GENCAP | - | GENCAP(1) | scripted capital |
| `GALSPAN_MINELAYER` | GALS01E | other | 1 | Retain | - | GALMINE | GALMINE | GMNLAYHD(1), GMNLAYMDA(1) | verify payload |
| `GENERIC_HEAVY_FREIGHTER` | NEUT04A | other | 1 | Compare | heavy_freighter | HVYFRTR | HVYFRTR | HVYFRGHD(1), HVYFRGMD(1), HVYFRGENG(1) | cargo scale |
| `TYCHO_BRAHE` | NEUT06B | other | 1 | Compare | tycho_brahe | TYCHO | TYCHO | TYHED(1), TYMID(1), TYENG(1) | unique assembly |

## E10.2 · Composite review

The tables cite 82 of 91 OCF stems across all scopes. Nine have no specific parent assigned here. Look for PWRGEN, WEAPGEN and MPBASE_M during base checks. Keep EDDIE, GMINE1, GMINE2, GMINE3, SCBARGE and THREGATON open without inferring that they are unused.

Separate these verified package facts from the parent candidates in the table.

- **Gate motion.** STARGATE has a center, three pylon bases, six hinges, six pylons and six tips. MEGAGATE has 34 records including a center, three bases, six hinges and six large arms. Each has a separate candidate way and flare pair with matching ANM stems. Preserve aperture, effects and trigger independently.
- **Station parts.** Check hub, joint, deck, habitat, generator, panel, arm and attachment transforms separately. BJOINT45 and PJOINT45 are byte-identical, as are IUMBIL and XUMBIL. Each pair can share package review. Construction and damaged states still need distinct placements.
- **Turrets.** BTURRET and PTURRET are byte-identical. ITURRET and XTURRET form a second identical pair. Each package has three parts and two hardpoints at level zero. Preserve aiming axes, muzzle origin and independent destruction. Check PWRGEN and WEAPGEN as separate OCF candidates for base systems.
- **Docking.** BLANDBAY, ILANDBAY, GALSTBAY, IBDBAY and IBDOCK are separate single-part packages. HANGER has six parts. Check BAYOPEN and BAYCLSD against approach and launch state. Keep doors, guidance and landing pads independent of station skins.
- **Exceptions.** BFLAT01, 02 and 04 each have two triangles. BFLAT03 has 69. Keep these mission surfaces separate. SHIPTEXT calls MAD_PIRATE_PLATFORM a landing pad. Verify its function before adding weapons. The two faction station pairs and hub region alternatives need positive identification. Do not infer a layout from sequence.

#### Sol station identity checks

The archive validator matches the six rows for the three numbered yards, Mira Vista, Ganymede and Atlantic to `MAIN.OBJECT_NAME`, follows `MAIN.OCF_FILE`, then checks the listed packages against the assembly's `PAKS` section. The numbered yards have different layouts. Using `NAME_ID` instead would confuse Champion with Retribution.

- `EARTH02` contains four gates and Mira Vista. Its yard uses `MIRVISTA.OCF`.
- `EARTH01` contains Ganymede Station and the Independent Shipyard. The latter uses `SHIPYRD3.OCF`. The current `orbital_shipyard` reference uses Champion's `SHIPYRD1.OCF`, so a visual comparison alone cannot identify the Independent yard.
- Atlantic Casino occurs in `FRON01`. Its assembly and Ganymede share `ROIDMINE`, three node packages and several habitat parts. A partial match on these modules can explain an Atlantic candidate over Earth. Confirm with spatially separated modules before submitting a replacement.

These checks identify base sector records. Mission changes, draw visibility and scanner availability require separate evidence. During the Windows flight on `471745c`, target cycling at Luna showed gates and at Earth showed gates and ships. No named station appeared.


### Structures and gates

| Label | SPX | Reach | Entities | Review | Study | DES | OCF | PAK | Check |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| `HYPER_GATE` | BORA01 | mixed | 155 | Compare | relay | GATE | - | STARGATE(22), GATE_WAY(1), GATE_FLR(1) | aperture and effects |
| `MEGA_GATE` | BORA03 | other | 20 | Design | mega_gate | MEGAGATE | - | MEGAGATE(34), MGATEWAY(1), MGATEFLR(1) | exterior |
| `MAD_PIRATE_PLATFORM` | BORA04 | other | 15 | Compare | gun_platform | PLTFRM1 | PLTFRM1 | ILPLTFRM(1) | verify landing pad |
| `MP_GUN_PLATFORM` | BW1A3_01 | MP | 54 | Compare | gun_platform | BWGNPLAT | BWGNPLAT | BTURRET(3), ITURRET(3) | faction guns |
| `PLAYER_REPAIR_PLATFORM` | BW1A3_01 | MP | 64 | Design | repair_platform | IPLTFR3, ILPLTFRM | ILPLTFR3, ILPLTFRM | IPLTFR3(1), ILPLTFRM(1) | service pad |
| `MALKAR_SISTINE_CHAPEL` | FRON01G | other | 4 | Compare | malkar_sistine_chapel | - | MALKAR | SISTINE(1), SISCHPL(1), SISBRG(3) | chapel and bridge |
| `MP_BORA_BASE` | BW3A3_01 | MP | 4 | Compare | bora_station | BBASE01 | BBASE01 | BLANDBAY(1), BTURRET(3) | base defenses |
| `MP_GALSPAN_BASE` | BW1A3_01 | MP | 4 | Compare | galspan_station | GBASE01 | GBASE01 | GALSTBAY(1), GTLAZH(2) | base defenses |
| `BORA_INDEP_MINING_FACILITY` | BORA08 | mixed | 4 | Compare | bora_station | MINING1 | MINING1 | BREFINE(1), BREFANT(1) | refinery |
| `BORA_MINE` | BORA05B | other | 223 | Compare | bora_station | BORAMINE | BORAMINE | BREFINE(1), ROIDMINE(1) | mine body |
| `CASSITOR_PRODUCTION_FACILITY` | DM1A1_01 | mixed | 3 | Compare | orbital_shipyard | CASPROD | CASPROD | XNODE1(1), XDECK(1) | production modules |
| `GALSPAN_CONSTRUCTION_FACILITY` | BW01_01 | mixed | 4 | Compare | orbital_shipyard | GCONSTR1 | GCONSTR1 | GIRDER(1), CRANE1(1) | build stages |
| `GALSPAN_RESEARCH_FACILITY` | DISP03 | other | 3 | Compare | galspan_station | GRSRCH1 | GRSRCH1 | GRESCORE(1), GRESSPIN(1) | research spinner |
| `GENERIC_COLONY_STATION` | BORA08 | other | 4 | Design | colony_station | COLONY1 | COLONY1 | IHABMAIN(1), ILANDBAY(1) | exterior |
| `GUN_PLATFORM1` | FRON09 | other | 12 | Compare | gun_platform | GUNPLAT1 | GUNPLAT1 | ITURRET(3) | first layout |
| `MEDICAL_FACILITY` | BORA04 | mixed | 4 | Design | medical_facility | MEDICAL1 | MEDICAL1 | BMEDICAL(1), GMEDICAL(1) | exterior |
| `RIPSTAR` | DISP02 | other | 151 | Compare | singularity_array | RIPSTAR | - | RIPSTAR(5), RIPSTAR2(7) | check gravity companion |
| `ACCELERATOR_RING` | BW01_01 | mixed | 26 | Design | accelerator_ring | ACLRNG | - | ACLRNG(1) | exterior |
| `ARENA_STATION` | DM1B1_03 | mixed | 14 | Compare | colony_station | ARENA | ARENA | ARENA(1), ARENAANT(1), ARENAPNL(1) | arena appendages |
| `BARON_HAJOD_STATION` | DM1A2_01 | mixed | 3 | Compare | baron_hajod_station | HAJOD | HAJOD | HABMAIN(1) | baronial silhouette |
| `BORA_INDEP_CONSTRUC_FACILITY` | DM1B1_03 | mixed | 3 | Compare | orbital_shipyard | CONSTRC1 | CONSTRC1 | GIRDER(1), CRANE1(1) | independent yard |
| `BORA_INDEP_RESEARCH_FACILITY` | BORA05 | mixed | 3 | Compare | bora_station | BRSRCH1 | BRSRCH1 | IRESRCH(1), IRSRECH(1) | research modules |
| `CASSITOR_CONTROL_ARRAY` | DM1A1_01 | mixed | 3 | Compare | singularity_array | CASARRAY | CASARRAY | XCOMARAY(1) | control modules |
| `FRONTIER_STARBASE` | FRON01 | other | 2 | Compare | frontier_starbase | SBASE_F | SBASE_F | FRNTHANG(1) | hangar |
| `GALSPAN_OUTPOST` | GALS02 | other | 2 | Compare | galspan_station | GSTATN1, GSTATN2 | GSTATN1, GSTATN2 | GALSTA00(1) | distinguish station layouts |
| `GALSPAN_SINGULARITY_PLATFORM` | DISP07A | other | 2 | Compare | singularity_array | - | - | SINHED(1), SINMID(1), SINENG(1) | intact array |
| `GALSPAN_SPACE_STATION` | FRON06 | other | 2 | Compare | galspan_station | GSTATN1, GSTATN2 | GSTATN1, GSTATN2 | GALSTA01(1), GALSTBAY(1) | bay layout |
| `GANYMEDE_STATION` | EARTH01 | other | 2 | Design | ganymede_station | GANYMEDF | GANYMEDE | ROIDMINE(1), IHABMAIN(1) | separate moon and habitat |
| `INDEPENDENT_SHIPYARD` | EARTH01 | other | 2 | Compare | orbital_shipyard | SHIPYRD3 | SHIPYRD3 | IDECK(1), IHABMAIN(1) | independent deck |
| `AI_LANDING_PLATFORM` | MYST05 | other | 1 | Compare | repair_platform | ILPLTFRM, IPLTFR3 | ILPLTFRM, ILPLTFR3 | ILPLTFRM(1), IPLTFR3(1) | AI approach |
| `ATLANTIC_CASINO_STATION` | FRON01 | other | 1 | Compare | atlantic_casino | ATLCITY | ATLCITY | ASTRIP(1), ROIDMINE(1) | casino signage |
| `BARON_HAJOD_SLAVE` | FRON08 | other | 1 | Compare | colony_station | HSLAVE | HSLAVE | HSMAIN(1), HSROID(1), HSBLD1(1) | rock and buildings |
| `BARON_ONRALD_STATION` | FRON07 | other | 1 | Compare | colony_station | ONRALD | ONRALD | HABMAIN(1) | baronial silhouette |
| `BFLAT01_BC06_ONLY` | BORA04A | other | 1 | Retain | - | BFLAT01 | BFLAT01 | BFLAT01(1) | mission surface |
| `BFLAT02_BC06_ONLY` | BORA04A | other | 1 | Retain | - | BFLAT02 | BFLAT02 | BFLAT02(1) | mission surface |
| `BFLAT03_GC10_ONLY` | DISP03F | other | 1 | Retain | - | BFLAT03 | BFLAT03 | BFLAT03(1) | mission surface |
| `BFLAT04_GC10_ONLY` | DISP03F | other | 1 | Retain | - | BFLAT04 | BFLAT04 | BFLAT04(1) | mission surface |
| `BORA_BASE_MINE` | BORA01 | other | 1 | Compare | bora_station | BORBMINE | BORAMINE, DBMINE | ROIDMINE(1) | check base layout |
| `BORA_FRONTIER_STATION` | FRON05 | other | 1 | Compare | bora_station | BSTATN1, BSTATN2 | BSTATN1, BSTATN2 | BORAMAIN(1), BORATWR(1) | platform interface |
| `BORA_FRONTIER_STATION_PLTFORM` | FRON05 | other | 1 | Compare | repair_platform | BPLAT1 | BPLAT1, BPLTFRM | BPLAT(1), BPLTFRM1(1) | detached platform |
| `BORA_SPACE_STATION` | BORA03 | other | 1 | Compare | bora_station | BSTATN1, BSTATN2 | BSTATN1, BSTATN2 | BHABMAIN(1), BLANDBAY(1) | bay layout |
| `BORA_STARBASE` | BORA01 | other | 1 | Compare | bora_station | SBASE_B | SBASE_B | SBASECB(1), BHANGA(1) | base approach |
| `CASSITOR_MAIN_STATION` | MYST05 | other | 1 | Compare | cassitor_station | CASSTAT | CASSTAT | XHABMAIN(1), XTURRET(3) | habitat and defenses |
| `CASSITOR_SHIPYARD` | MYST04A | other | 1 | Compare | orbital_shipyard | CASSHPYD | CASSHPYD | XUMBIL(1), XUMBILCH(1) | arm and coupler |
| `CHAMPION_SHIPYARD` | BORA02 | other | 1 | Compare | orbital_shipyard | SHIPYRD1 | SHIPYRD1 | BDECK(1), BHABMAIN(1) | Champion deck |
| `DISPUTB_STARBASE` | DISP01 | other | 1 | Compare | bora_station | SBASE_DB | SBASE_DB | SBASECDB(1) | contested base |
| `DISPUTED_BORA_BASE_MINE` | DISP01 | other | 1 | Compare | bora_station | DBMINE | DBMINE | BDISB(1), BDISM(1) | contested mine |
| `DISPUTG_STARBASE` | DISP08 | other | 1 | Compare | galspan_station | SBASE_DG | SBASE_DG | SBASECDG(1) | contested base |
| `EARTH_STARBASE` | EARTH03 | other | 1 | Compare | sol_starbase | SBASE_E | SBASE_E | SBASECE(1), AGTHANG(1) | Earth approach |
| `GALSPAN_RESEARCH_FACILITY_2` | DISP04 | other | 1 | Compare | galspan_station | GRSRCH2 | GRSRCH2 | GRESCORE(1), GRESPIN2(1) | second spinner |
| `GALSPAN_SING_PLATFORM_PIECE` | GALS03A | other | 2 | Compare | singularity_array | - | - | SINMID(1), SINTRS(1) | detached section |
| `GALSPAN_SING_PLTFRM_PIECE_HUSK` | DISP09A | other | 1 | Compare | singularity_array | - | - | SINHED2(1), SINENG2(1) | wreck state |
| `GALSPAN_STARBASE` | GALS01 | other | 1 | Compare | galspan_station | SBASE_G | SBASE_G | SBASECG(1), GALHNGA(1) | base approach |
| `GEN_PIRATE_MERCENARY_STATION` | DISP06 | other | 1 | Compare | colony_station | PIRATE1 | PIRATE1 | PNODE1(1), PTURRET(3) | mercenary defenses |
| `GUN_PLATFORM2` | FRON06 | other | 6 | Compare | gun_platform | GUNPLAT2 | GUNPLAT2 | ITURRET(3) | second layout |
| `HALLEY_RESEARCH_BASE` | EARTH05 | other | 1 | Compare | halley_research | HALIRESF | HALIRES | HROIDA(1), HROIDB(1) | research rock |
| `HUB_STARBASE` | NEUT01 | other | 1 | Compare | alpha_starbase | SBASE_M, SBASE_N | SBASE_M, SBASE_N | HUBHANG(6), IHUBBAY(11) | hub approaches |
| `INDEPENDENCE_BASE` | NEUT07 | other | 1 | Compare | colony_station | INDPNDCE | INDPNDCE | IBDMAIN(1), IBDBAY(1), IBDOCK(1) | docks |
| `MAD_PIRATE_STATION` | MYST07 | other | 1 | Compare | mad_pirate_station | MPIRATES | MPIRATES | PNODE1(1), PTURRET(3) | pirate defenses |
| `MALKAR_STATION` | FRON10 | other | 1 | Compare | colony_station | MALKAR | MALKAR | MALKAR5(1), SISBRG(3) | bridge interface |
| `MIRA_VISTA_SHIPYARD` | EARTH02 | other | 1 | Design | mira_vista_shipyard | MIRVISTF | MIRVISTA | IUMBIL(1), ILANDBAY(1) | yard silhouette |
| `OUTWORLDS_STARBASE` | MYST01 | other | 1 | Compare | mystery_starbase | SBASE_N, SBASE_M | SBASE_N, SBASE_M | MYSTHANG(1) | check region |
| `REDSHIP_CASINO_STATION` | FRON12 | other | 1 | Compare | redship_casino | RCASINO | RCASINO | RCFRNT(1), RCTHRS(1) | casino front |
| `RETRIBUTION_SHIPYARD` | BORA06 | other | 1 | Compare | orbital_shipyard | SHIPYRD2 | SHIPYRD2 | BDECK(1), ILPLTFRM(1) | Retribution platform |
| `SOL_TRAINING_COURSE` | EARTH10G | other | 1 | Compare | accelerator_ring | SOLCORSE | - | TRING(1), TRAROWS(11) | Sol markers |
| `STAR_PATROL_STATION` | NEUT05 | other | 1 | Compare | colony_station | SPSTATN | SPSTATN | SPLOGO(1), SPLOGO2S(1) | insignia |
| `TRAINING_COURSE` | NEUT09A | other | 1 | Compare | accelerator_ring | COURSE | - | TRING(1), TRAROWS(11) | course markers |

## E11.3 · Scenery and interactables

Keep tunnel passages and gravity volumes separate from rock skins. ROCK01 and ROIDK are byte-identical. CRATE5, CRATE6 and CRATE7 have 84, 68 and 20 triangles. Check pod contents and placeholder visibility independently. POWRMINE and REMMINE are byte-identical, which permits a common exterior review while preserving independent triggers. PWRUPHUL and PWRUPBRN have 80 and 44 triangles. A color change alone cannot represent every pickup. All 18 labels with kind-four records are BW/DM-only powerups or credit crystals. Drop-off goals use kind three. Keep story crystals, arena markers, training hazards and navigation cues separate.

### Space scenery and debris

| Label | SPX | Reach | Entities | Review | Study | DES | OCF | PAK | Check |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| `ROID_XL_GREEN` | BORA06 | mixed | 1008 | Compare | asteroid_green | Roid pool | - | Roid pool | check shape and radius |
| `ROID_SM_BROWN` | BORA01 | mixed | 1276 | Compare | asteroid_brown | Roid pool | - | Roid pool | check shape and radius |
| `ROID_MED_GREEN2` | BORA06 | mixed | 1142 | Compare | asteroid_green | Roid pool | - | Roid pool | check shape and radius |
| `ROID_SM_BROWN2` | BORA01 | mixed | 768 | Compare | asteroid_brown | Roid pool | - | Roid pool | check shape and radius |
| `ROID_MED_GREEN` | BORA06 | mixed | 972 | Compare | asteroid_green | Roid pool | - | Roid pool | check shape and radius |
| `ASTEROID_2` | BORA03 | other | 860 | Retain | - | ASTROID2 | - | ROCK02(1) | untyped rock |
| `JUNK_10` | BW2A3_02 | mixed | 251 | Compare | space_junk_10 | JNK10 | - | JNK10(1) | debris |
| `JUNK_04` | BW2B3_03 | mixed | 92 | Compare | space_junk_04 | JNK04 | - | JNK04(1) | debris |
| `ROID_LRG_GREY` | BORA05B | mixed | 776 | Compare | asteroid_grey | Roid pool | - | Roid pool | check shape and radius |
| `JUNK_03` | BW2A3_02 | mixed | 111 | Compare | space_junk_03 | JNK03 | - | JNK03(1) | debris |
| `JUNK_05` | BW2B3_03 | mixed | 106 | Compare | space_junk_05 | JNK05 | - | JNK05(1) | debris |
| `JUNK_07` | BW2A3_02 | mixed | 138 | Compare | space_junk_07 | JNK07 | - | JNK07(1) | debris |
| `ICE_ROID_1` | DM1A1_04 | mixed | 443 | Compare | asteroid_ice | ICEROID1 | - | ICEROID1(1) | ice shape |
| `ICE_ROID_2` | DM1A1_02 | mixed | 458 | Compare | asteroid_ice_2 | ICEROID2 | - | ICEROID2(1) | ice shape |
| `JUNK_06` | BW2B3_03 | mixed | 70 | Compare | space_junk | JNK06 | - | JNK06(1) | debris |
| `MP_TUNNEL_ROID` | BW2A3_04 | MP | 21 | Compare | tunnel_asteroid | TUNROID | ROIDHO1 | ROIDHO1(1) | tunnel clearance |
| `ROID_SM_GREY` | BORA05B | mixed | 493 | Compare | asteroid_grey | Roid pool | - | Roid pool | check shape and radius |
| `ASTEROID_1` | BORA06 | other | 95 | Compare | asteroid_field_k | ASTROID1 | - | ROCK01(1), ROIDK(1) | untyped rock |
| `JUNK_08` | DM1B1_02 | mixed | 98 | Compare | space_junk_08 | JNK08 | - | JNK08(1) | debris |
| `JUNK_09` | BW2A3_04 | mixed | 130 | Compare | space_junk_09 | JNK09 | - | JNK09(1) | debris |
| `MP_TUNNEL_CITY_ROID` | BW2A3_02 | MP | 9 | Compare | asteroid_city_tunnel | BGROID | BGROID | BGROIDA(1), BGROIDB(1) | city clearance |
| `ROID_SM_GREY_POINTS` | BORA05B | other | 275 | Compare | asteroid_grey | Roid pool | - | Roid pool | check shape and radius |
| `ROID_MED_BROWN` | BW2A3_04 | mixed | 37 | Compare | asteroid_brown | Roid pool | - | Roid pool | check shape and radius |
| `KC2_ASTEROID` | DISP03 | other | 300 | Retain | - | CROID7, CROID8 | - | CROID7(1), CROID8(2) | mission rock |
| `MP_GRAVITY_ROID_1` | DM1A1_02 | MP | 2 | Compare | asteroid_gravity_1 | MPGROID1 | - | MPGROID1(1) | gravity rock |
| `MP_GRAVITY_ROID_2` | DM1A1_02 | MP | 3 | Compare | asteroid_gravity_2 | MPGROID2 | - | MPGROID2(1) | gravity rock |
| `MP_GRAVITY_ROID_3` | DM1A1_02 | MP | 14 | Compare | asteroid_gravity_3 | MPGROID3 | - | MPGROID3(1) | gravity rock |
| `RIPSTAR_GRAVITY` | DISP03A | other | 58 | Retain | - | RIPSTARG | - | RIPSTAR2(7) | gravity field |
| `TUNNEL_ROID` | BW01_01 | MP | 1 | Compare | tunnel_asteroid | TUNROID | ROIDHO1 | ROIDHO1(1) | tunnel clearance |

### Props, pickups and other

| Label | SPX | Reach | Entities | Review | Study | DES | OCF | PAK | Check |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| `NAVIGATIONAL_BOUY` | BORA01 | mixed | 41 | Design | nav_buoy | BOUY | - | BOUY(2) | navigation |
| `MP_POWERUP_LASERS` | BW1A3_01 | MP | 43 | Compare | powerup_core | PUP_LSR | - | PWRUPLSR(1) | pickup |
| `MP_POWERUP_SHIELDS` | BW1A3_01 | MP | 55 | Compare | powerup_core | PUP_SHLD | - | PWRUPSHL(1) | pickup |
| `MP_POWERUP_HULL` | BW2A3_02 | MP | 44 | Compare | powerup_core | PUP_HUL | - | PWRUPHUL(1) | pickup |
| `MP_POWERUP_BURNER` | BW1A3_01 | MP | 40 | Compare | powerup_core | PUP_BRN | - | PWRUPBRN(1) | pickup |
| `MP_POWERUP_MISSILE_AMMO` | BW1A3_02 | MP | 27 | Compare | powerup_core | PUP_MSL | - | PWRUPMIS(1) | pickup |
| `MP_POWERUP_PARTIAL_ENERGY` | BW1A3_01 | MP | 36 | Compare | powerup_core | PUP_PRT | - | PWRUPENE(1) | pickup |
| `MP_POWERUP_ROCKET_AMMO` | BW1A3_01 | MP | 23 | Compare | powerup_core | PUP_RKT | - | PWRUPROC(1) | pickup |
| `MP_POWERUP_SAPPER_AMMO` | BW1A3_01 | MP | 26 | Compare | powerup_core | - | - | - | confirm ammo icon |
| `MP_POWERUP_SUPER` | BW1A3_01 | MP | 35 | Compare | powerup_core | PUP_SUP | - | PWRUPSPR(1) | pickup |
| `PIRATE_MINE_HVYLASER` | BORA06 | mixed | 87 | Design | laser_mine | PRTMINE2, PRTMINE3 | - | POWRMINE(1), REMMINE(1) | armed mine |
| `SPCARGO_CREDITS` | BORA07 | other | 14 | Compare | cargo_crate | Cargo pool | - | CRATE6(1) | credit pod |
| `SATELLITE` | BORA06 | other | 20 | Design | comms_satellite | SATELLTE | - | SAT1(3), SAT2(4) | communications |
| `CRATE_6` | DISP06A | other | 8 | Design | cargo_crate | CRATE6 | - | CRATE6(1) | cargo |
| `SPCARGO_CONTRABAND` | DISP06 | other | 5 | Compare | cargo_crate | Cargo pool | - | - | cargo pod |
| `CRATE_5_SPECIAL_PLACEHOLD` | FRON06A | other | 7 | Compare | cargo_crate | CRATE5N | - | CRATE5(1) | placeholder visibility |
| `CRATE_7` | DISP06A | other | 6 | Compare | cargo_crate | CRATE7 | - | CRATE7(1) | cargo shape |
| `MP_CREDIT_CRYSTAL_100` | BW2A3_02 | MP | 222 | Compare | credit_crystal | CC_100 | - | - | credit pickup |
| `MP_CREDIT_CRYSTAL_500` | BW1A3_02 | MP | 10 | Compare | credit_crystal | CC_500 | - | - | credit pickup |
| `MP_CREDIT_DROPOFF_GOAL_BORA` | BW3A3_01 | MP | 11 | Compare | credit_dropoff | GOALB | GOAL | GOAL(1), GOALGWAY(1) | Bora deposit |
| `MP_CREDIT_DROPOFF_GOAL_GALSPAN` | BW1A3_01 | MP | 11 | Compare | credit_dropoff | GOALG | GOAL | GOAL(1), GOALGWAY(1) | GalSpan deposit |
| `SPCARGO_ART` | DISP06 | other | 4 | Compare | cargo_crate | Cargo pool | - | - | cargo pod |
| `SPCARGO_FOOD` | BORA08 | other | 5 | Compare | cargo_crate | Cargo pool | - | - | cargo pod |
| `SPCARGO_MEDICAL` | BORA05 | other | 4 | Design | cargo_medical | Cargo pool | - | - | medical pod |
| `SPCARGO_MINING` | DISP02 | other | 4 | Compare | cargo_crate | Cargo pool | - | - | cargo pod |
| `SPCARGO_PARTS` | BORA06 | other | 5 | Compare | cargo_crate | Cargo pool | - | - | cargo pod |
| `CRATE_5` | DISP06A | other | 9 | Compare | cargo_crate | CRATE5 | - | CRATE5(1) | cargo shape |
| `MP_CREDIT_CRYSTAL_1000` | BW2A3_04 | MP | 5 | Compare | credit_crystal | CC_1000 | - | - | credit pickup |
| `MP_CREDIT_CRYSTAL_250` | BW2A3_02 | MP | 29 | Compare | credit_crystal | CC_250 | - | - | credit pickup |
| `MP_CREDIT_CRYSTAL_750` | BW2A3_04 | MP | 5 | Compare | credit_crystal | CC_750 | - | - | credit pickup |
| `TRAINING_COMBAT_BEACON` | EARTH08B | other | 12 | Design | training_beacon | EBEACON | - | EBEACON(1) | training |
| `LASER_CORE` | FRON06A | other | 2 | Retain | - | LAZCORE | - | LAZCORE(3), LZCRBX(1) | mission core |
| `PIRATE_MINE_TRG` | FRON11E | other | 8 | Compare | space_mine | PRTMINEF | - | INRTMINE(1), MINEINRT(1) | trigger mine |
| `SPCARGO_GOODS` | EARTH04 | other | 2 | Compare | cargo_crate | Cargo pool | - | - | cargo pod |
| `ARENA_BOUY1` | DISP03 | other | 25 | Compare | training_beacon | ARNBOUY1 | - | BOUY(2) | arena marker |
| `ARENA_BOUY2` | FRON11 | other | 72 | Compare | training_beacon | ARNBOUY2 | - | BOUY(2) | arena marker |
| `BOO_SPECIAL_OBJECT` | MYST08 | other | 1 | Compare | boo_special_object | BOO | - | SBOO(1) | special scenery |
| `COMPUTER_CORE` | DISP03B | other | 1 | Compare | mission_core_crystal | CPCORE | - | CPCORE(1) | mission core |
| `CRYSTAL_BLUE` | MYST08 | other | 20 | Compare | credit_crystal | BCRYSTAL | - | BCRYSTAL(2) | story crystal |
| `CRYSTAL_GREEN` | MYST08 | other | 20 | Compare | credit_crystal | GCRYSTAL | - | GCRYSTAL(2) | story crystal |
| `CRYSTAL_ORANGE` | MYST08 | other | 16 | Compare | credit_crystal | OCRYSTAL | - | OCRYSTAL(2) | story crystal |
| `CRYSTAL_RED` | MYST08 | other | 15 | Compare | credit_crystal | RCRYSTAL | - | RCRYSTAL(2) | story crystal |
| `CRYSTAL_VIOLET` | MYST08 | other | 17 | Compare | credit_crystal | VCRYSTAL | - | VCRYSTAL(2) | story crystal |
| `CRYSTAL_WHITE_UNIQUE` | MYST08 | other | 1 | Compare | credit_crystal | WCRYSTAL | - | WCRYSTAL(3) | story crystal |
| `KC2_CRYSTAL` | DISP03A | other | 6 | Compare | credit_crystal | CROID7, CROID8 | - | CROID7(1), CROID8(2) | mission crystal |
| `MARS_BILLBOARD_GC10_CINEMATIC` | DISP03F | other | 1 | Compare | mars_billboard | MARSBB | MARSBB | MARSBB(1), MARSBK(1) | cinematic sign |
| `POWERUP_BURNER` | BW01_01 | MP | 5 | Compare | powerup_core | PUP_BRN | - | PWRUPBRN(1) | pickup |
| `POWERUP_HULL` | BW01_01 | MP | 3 | Compare | powerup_core | PUP_HUL | - | PWRUPHUL(1) | pickup |
| `POWERUP_LASERS` | BW01_01 | MP | 3 | Compare | powerup_core | PUP_LSR | - | PWRUPLSR(1) | pickup |
| `POWERUP_SHIELDS` | BW01_01 | MP | 3 | Compare | powerup_core | PUP_SHLD | - | PWRUPSHL(1) | pickup |
| `TRAINING_MINE` | EARTH08A | other | 31 | Design | training_mine | TRNGMINE | - | SGPOD(7) | training hazard |
| `VACUUM_TRANSLUCENCY_MODULE` | MYST07 | other | 1 | Retain | - | VACUUM | VACUUM | - | transparency test |

## E06–E08 · Fleet reconciliation

[Eleven roster revisions](../plan/fleet.csv) cover thirteen labels through the Orion and Mako pairs. SHIP.DEF directly pairs the nine E08 labels and GALSPAN_ORION with DES stems. Its MAKO and DEMO_AGT_WASP entries share WASPF. Confirm both sector Mako variants separately. See [fleet variants](fleet-variants.md) for eligibility.

### Pilot hull or variant

| Label | SPX | Reach | Entities | Review | Study | DES | OCF | PAK | Check |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| `BORA_BATTLEAXE` | BORA01A | other | 88 | Design | battleaxe | MOHAWK | - | MOHAWK(5) | exterior |
| `BORA_MACE` | BORA01A | other | 65 | Design | mace | MACE | - | MACE(4) | exterior |
| `GALSPAN_ORION` | BORA03A | other | 83 | Design | kite | ORION | - | ORION(14) | exterior |
| `GALSPAN_PEGASUS` | BORA02D | other | 75 | Design | pegasus | BLADE | - | BLADE(18) | exterior |
| `BORA_WARHAMMER` | BORA01B | other | 36 | Design | warhammer | WARHAMMR | - | WARHAMMR(3) | exterior |
| `GALSPAN_POSEIDON` | BORA02D | other | 62 | Design | poseidon | CLAWF | - | CLAW(14) | exterior |
| `BORA_CUTLASS` | BORA01A | other | 40 | Design | cutlass | CUTLASS | - | CUTLESS(3) | exterior |
| `BORA_CLAYMORE` | BORA04A | other | 63 | Design | claymore | SCARAB | - | SCARAB(4) | exterior |
| `GALSPAN_ARCHANGEL` | DISP02E | other | 43 | Design | archangel | PEGASUS | - | PEGASUS(8) | exterior |
| `AGT_MAKO` | EARTH01 | other | 45 | Design | sable | MAKOAGT | - | WASP(4) | exterior |
| `GALSPAN_PHOENIX` | BORA02D | other | 18 | Design | phoenix | PHOENIX | - | PHOENIX(7) | exterior |
| `INDEPENDENT_MERC_MAKO` | EARTH02C | other | 15 | Design | sable | WASPF | - | WASP(4) | exterior |
| `AGT_ORION` | EARTH06A | other | 5 | Design | kite | ORIONAGT | - | ORION(14) | exterior |

## Flight evidence still required

- **E09.3 and E09.4.** Follow freighter clearance over two jumps. Capture carrier apertures, moving turrets, shields, launch paths, scripted flybys and module damage. Compare escort, scan, rescue, boarding, identification in poor light and destruction outcomes. Check both Leoff states.
- **E10.3 and E10.4.** Record sector, parent, visible part, material and transform before and after targeting or damage. Fly small openings and both gate types, verify warp handoff, follow a launch and dock at the stock angle. Repeat for construction, husks, story sites, training courses, multiplayer objectives and bases.
- **E11.4.** Compare parallax, aliasing and hazard readability in dense fields during fast passes, low contrast, gravity changes and transitions. Test cargo scans, pickup radius and value, mine activation, beacon visibility and credit deposits. Preserve original collision and interaction distances.

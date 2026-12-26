# Campaign preservation checkpoints

[E16.1 and E16.2](../plan/epics.md#e16) · Refs #17 · Steam build 19321 · [Baseline](baseline.md)

**93 records, 75 assignments including ten Arena records, 18 travel passes.** This is a route test plan. No campaign was played for this survey. Keep E16.1 open until actual offers, lockouts, transitions and both endings have been observed. A missing offer is an open question until its preconditions are known.

## Evidence and route graph

Matched the installed PFF SHA-256 to the [baseline](../data/baseline.json). Read all 93 distinct CBINs (458,860 bytes total) in memory with the [directory reader](../tachyon/archive.py). Both length fields sum to each entry size. Joined stems to JOBS.BIN RTXT keys for titles, objectives and debriefs. EARTH03 has text only. MYSTER04 and NEUTRA04–12 have no live JOB either. Keep gaps. Inspected REGIONS.BIN, eight BAS headers, the seven regional RTXT quadrant and objective tables and 302 SPX type tables. REGIONS.BIN includes music cues. The CBIN bodies remain opaque, so prerequisites, script calls and optionality cannot be certified offline.

Follow this graph in retail first. Numbers in parentheses refer to JOB suffixes in the ledger. Within a group record the actual offer order, including concurrent jobs. Try declining on a separate copy before committing.

- **Sol → exile → Hub.** Start with AGT Orion. Check training (05–07), Kuiper security and mines (00, 04), Burkhart escort (01), then quarantine (02) and the Neptune transition. Verify the Mako at Alpha. EARTH05.SPX refers to HUB01.SPX, absent from this directory. NEUT01 points back to EARTH05. Do not assume a return trip.
- **Hub loop → fork.** Visit NEUTRA13–17 and 20–23 before commitment where offered. Preserve a common save before touching Independence. Compare evacuation (00) with assault (02) and check the opposing offer after acceptance, failure and completion. Probe 18–19 as Bora-side diversions. The early escorts alone do not establish allegiance.
- **Bora Mining Guild.** NEUTRA00 → BORA00 → NEUTRA01 → FRONTI00–01 → BORA01 → MYSTER00 → FRONTI02 → BORA02 → MYSTER01 → DISPUT00 → 01 → 02 → Bora outcome and credits. Sample BORA03–06, FRONTI08 and FRONTI13 before and after regional changes.
- **GalSpan Corporation.** NEUTRA02 → 03 → FRONTI03–04 → GALSPA00 → DISPUT03 → FRONTI05 → MYSTER02 → DISPUT04 → MYSTER03 → DISPUT05 → GalSpan outcome and credits. Probe GALSPA01–06, FRONTI12 and DISPUT07 between story offers. Record any intervening objective, including any GC09 event. No separate GC09 match established.
- **Detours from accessible boards.** Return to the last common board after each Frontier independent, either champion wager, Fenris ladder, Twilight rescue or Cassitor encounter and Spike rescue. Retry from both faction saves. Never require Arena or MYSTER07 to unlock either finale without live evidence.

Ten success texts announce passes. These are stronger ordering clues than filenames. Verify each pass appears and works after the indicated success.

| Success JOB | Advertised direction | Pass JOB |
| --- | --- | --- |
| NEUTRA00 | Hub → Bora | NEUTRA24 |
| NEUTRA02 | Hub → GalSpan | NEUTRA26 |
| NEUTRA01 or NEUTRA03 | Hub → Frontier | NEUTRA25 |
| FRONTI00 | Frontier → Bora | FRONTI27 |
| FRONTI04 | Frontier → GalSpan | FRONTI25 |
| BORA01 or FRONTI05 | Frontier → Twilight | FRONTI26 |
| GALSPA00 | GalSpan → Ripstar | GALSPA08 |
| MYSTER02 | Twilight → Ripstar | MYSTER09 |

Eight reciprocal cross-region SPX name pairs give gate probes. Check NEUT03 ↔ BORA03, NEUT06 ↔ FRON01, NEUT08 ↔ GALS01, FRON01 ↔ BORA03, FRON01 ↔ GALS02, FRON02 ↔ MYST06, BORA08 ↔ DISP01 and GALS06 ↔ DISP08. MYSTER09 and DISPUT09 have SEN candidates but no reciprocal base-sector reference. Their locations below are search starts only. Record the real gate, sky, fare, return permissions and transition clock for each direction.

The BC05 objective names Malkar’s art. MYSTER00 sends Jake back to New Vegas and FRONTI02 confirms the chapel’s return. Test this chain separately from FRONTI13, which also involves Malkar and Slaver Space. Compare BORA02 before BORA06 for changes to Champion Shipyards.

## Shared scene probes

The ledger lists 75 distinct scene candidates. Check the other 37 [scene stems](cinematics-inventory.md) across these checkpoints. Log the trigger even for byte-identical files.

| Checkpoint | Introduction or transfer | Station or local camera |
| --- | --- | --- |
| S and X | SOL_INT1 SOL_INT2 | SBEA01DO SBEA01LE |
| H and F | NEU_INT1 | SBNE01DO SBNE01LE |
| B | BOR_INT1 | SBBO01DO SBBO01LE |
| G | GAL_INT1 | SBGA01DO SBGA01LE SBGA02LE |
| Frontier and Arena | FRO_INT1 | SBFR01DO SBFR01LE F6LAN01 |
| Twilight | MYS_INT1 | SBMY01DO SBMY01LE |
| Ripstar on each side | BDI_INT1 GDI_INT1 | SBDB01DO SBDB01LE SBDG01DO SBDG01LE D1DOC01 D1DOC02 D4LAN01 |
| Shared or unknown | HYPER1 TEMPLATE | SB01DOCK SB01LEAV GENLAN01 GENLAN02 GENLAN03 |

## Disposable-profile matrix

Exit fully before taking a copy. Keep a private, untouched parent at each decision and separate children for retail, updated, toggled off and clean removal. Label each result with build, renderer revision, checkpoint, parent digest, difficulty, bindings, loadout, input sequence, observed JOB, prior outcome, next offers, capture times and discrepancy or blocked reason. Use the [fleet](../plan/fleet.csv) for ship coverage. Sector object lists cannot identify the player.

| ID | Freeze and replay | Compare before advancing |
| --- | --- | --- |
| S | Fresh AGT Orion, training, first Kuiper run and escort | Initial gear, training prompts, gates, mine damage, escort survival and failure retry |
| X | Before EARTH02 and after quarantine | Argoso, Neptune, exile cue, loss or retention of money and equipment, Mako at Alpha after reload |
| H | Uncommitted Alpha, Hub Escort active | [Board controls and prices](../plan/contracts.md), Letzer, Farpost round trip, hospital rescue, optional payout |
| F | Two copies before Independence | Both offer lists, decline, fail, retry, opposing lockout, faction station access and each pass above |
| B | Evacuation through coil delivery, laser core, attack and Cassitor | Preserve each unlock and loss. Check Cutlass, Battleaxe, Mace, Claymore and Warhammer availability, fittings and wingmen |
| G | Assault, scan success and failure, sabotage, crystal, drone, spy and destroyer escort | GC02 outcome clips, unlocks, Poseidon, Pegasus, Phoenix, Archangel and later GalSpan Orion |
| I | Before each independent or special offer, after return | Baron choices, pirates, Rory, fog, Demon encounter, Spike, rewards and subsequent board state |
| A | Fork before FRONTI11 and 15. Save around 16 → 17 → 18–22 → 23 | Champion opponent and prize, both qualifiers, five tiers, bonus, defeat and re-entry. Compare title against bullet and description, which disagree on the champion targets |
| BE | DISPUT00 infiltration, 01 ambush, then 02 before the final attack | Deliverance, platform destruction, last control input, Bora resolution, credits start/end, skip and return or postgame reload |
| GE | DISPUT04 and 05 before platform defense | Spy extraction, platform survival, last control input, GalSpan resolution, credits start/end, skip and return or postgame reload |

Run finales once uninterrupted and once with skip. Log final dialogue, camera, music, first credit, last credit and next interactive frame separately. CREDITS.BIN contains text. M52END01 is an unresolved ending candidate, including a possible local encounter. Check all three contexts. Solo Fenris gives no multiplayer evidence. Track consenting Arena and Base Wars sessions or unavailable services separately under E16.3.

## E16.2 paired checklist

Repeat each input from the same parent under matching frame cap, display, controller and audio settings. Record repeated retail variability before judging differences.

- [ ] Time acceleration, braking, roll, reverse, afterburner and slide press/release. Compare heading, drift, speed and energy at fixed times.
- [ ] Fire single, chained and linked weapons. Check cadence, ammo, heat or recharge, hit timing, shield faces, hull and subsystem damage, death and retry.
- [ ] Cycle friendly, hostile, nearest and boresight targets. Compare lock range, reticle, AI aggro, pursuit, retreat, escort paths and objective triggers.
- [ ] Dock, undock, land, transfer cargo and use gates. Compare control handoff, scene order, dialogue overlap, subtitles, music, skip behavior and return point against the [scene register](cinematics-inventory.md).
- [ ] Hire, command and lose a wingman. Test restricted missions, fees, repairs, purchases, rewards, failed contracts, unlocks and balances before and after reload.
- [ ] Save and exit at matched points. Reload without progressing. Check job, flags, inventory, wingmen, location and balance, then complete the same next objective. Investigate every byte change against a second retail run.
- [ ] Toggle Ctrl+R during flight and at the board. Verify original graphics, controls and clocks through reload. Cleanly uninstall the update from the disposable installation, recheck baseline files and launch without the wrapper. Repeat the same save and route comparisons.

Use [checkpoints.py](../tools/lab/checkpoints.py) from the repository root. Supply existing private directories containing closed profiles, never the installation or a personal pilot. The tool reads only the [lab filenames](../tools/lab/pilots.py) for profile commands. Keep hashes and captures private.

~~~text
python -m tools.lab.checkpoints audit
python -m tools.lab.checkpoints audit --archive "PATH_TO_TACHYON.PFF"
python -m tools.lab.checkpoints snapshot BEFORE
python -m tools.lab.checkpoints compare BEFORE TOGGLE_OFF
python -m tools.lab.checkpoints compare BEFORE RELOADED
python -m tools.lab.checkpoints compare RETAIL_RELOADED CLEAN_RELOADED
~~~

Audit checks registers offline. The archive option also checks the fingerprint, JOB headers, titles and listed backdrop fields. Snapshot prints sizes and SHA-256. Compare reads both sets byte for byte and reports added or removed names, lengths and zero-based first differences. Exit 0 means equal or successful audit, 1 means different and 2 means invalid input. Equality alone cannot establish gameplay parity.

## JOB ledger

Exact title keys with whitespace trimmed. BC and GC codes are working matches from regional objectives and [SEN names](cinematics-inventory.md). Other routes group tests by likely access. Board means independent Alpha samples. Pass means transit. Each SPX/BDF pair comes from the [sky register](skybox-inventory.md) and the sector header. Locations are objective, scene or regional search leads, not exhaustive flight plans. PCX and SEN stems are **candidates** by objective, code, subject or location. A dash means no specific match. Test shared station, introduction, landing and travel scenes separately. Keep D6GCO70A distinct from D6GC070A.

Open means runtime unverified. Slot marks [reviewed draw keys](portraits-news-inventory.md) for the first thumbnail, plus JOBI01 and JOBI04 where listed. Additional pictures, including the inferred I34–41 sequence, remain provisional. No direct JOB-to-PCX or JOB-to-SEN call is claimed.

| ID | Title or role | Route | Briefing PCX | Sector/backdrop | Scripted SEN | Status |
| --- | --- | --- | --- | --- | --- | --- |
| EARTH00 | Security Breach | Sol | JPICSAT JPICKUIP | EARTH06/EARTH06 | EARTH06A | open |
| EARTH01 | Escort Mining Vessel | Sol | JPICBURK | EARTH02/EARTH02 EARTH04/EARTH04 | EARTH02A | open |
| EARTH02 | Quarantine Compromised | Sol | JPICHALY JPICHAL2 | EARTH01/EARTH01 EARTH05/EARTH05 | EARTH01 EARTH01B EARTH05 | open |
| EARTH04 | Investigate Mine Field | Sol | JPICMINE | EARTH06/EARTH06 | EARTH06A | open |
| EARTH05 | Instructor Training | Sol | JPICTRNG | EARTH03/EARTH03 | - | open |
| EARTH06 | Combat Training | Sol | JOBI45T | EARTH08/EARTH08 | - | open |
| EARTH07 | Ring Training Course | Sol | JOBI44T | EARTH10/EARTH10 | - | open |
| NEUTRA13 | Hub Escort | Board | JOBI01T JOBI01 JOBI01B | NEUT01/NEUTRA1 NEUT07/NEUTRA7 | - | slot |
| NEUTRA14 | The Blockade | Board | JPC_I02T JPC_I02 | NEUT07/NEUTRA7 | - | slot |
| NEUTRA15 | GalSpan Escort | Board | JOBI03T JOBI03 | NEUT08/NEUTRA8 | - | slot |
| NEUTRA16 | Hospital Emergency | Board | JOBI04T JOBI04 | NEUT06/NEUTRA6 | - | slot |
| NEUTRA17 | Magellan Shipment | Independent | JPC_I06T JPC_I06 JOBI06 | NEUT08/NEUTRA8 | - | open |
| NEUTRA18 | Advance with Courage | Bora | JOBB09T JOBB09 | NEUT04/NEUTRA4 NEUT01/NEUTRA1 | - | open |
| NEUTRA19 | Deja Vu | Bora | JOBB10T | NEUT04/NEUTRA4 NEUT06/NEUTRA6 | - | open |
| NEUTRA20 | The Rory Sting | Independent | JOBI30T JPC_RORY | NEUT07/NEUTRA7 | - | open |
| NEUTRA21 | Ring Training Course | Board | JOBI46T | NEUT09/NEUTRA9 | - | slot |
| NEUTRA22 | Combat Training (Bora) | Training | JOBI47T | NEUT10/NEUTRA10 | - | open |
| NEUTRA23 | Combat Training (GalSpan) | Training | JOBI48T | NEUT10/NEUTRA10 | - | open |
| NEUTRA00 | Withdraw from Independence | BC01 | JOBBC01T JOBBC01 | NEUT07/NEUTRA7 NEUT05/NEUTRA5 | H1BC010A MIBC0100 | open |
| NEUTRA01 | Recoil | BC012 | JOBBC12T | NEUT04/NEUTRA4 NEUT06/NEUTRA6 | H1BC012A H4BC012A | open |
| NEUTRA02 | Taking away Independence | GC01 | JOBGC01T JOBGC01 JOBGC01B | NEUT06/NEUTRA6 NEUT07/NEUTRA7 | H5GC010A | open |
| NEUTRA03 | Picking the Stone | GC02 | JOBGC02T | NEUT02/NEUTRA2 NEUT03/NEUTRA3 | H3GC020A H3GC020B GC02FAIL GC02WIN1 | open |
| NEUTRA24 | Regional Pass To Bora | Pass | JOBNE24T JOBNEU24 | NEUT03/NEUTRA3 | HUB2BORA | open |
| NEUTRA25 | Regional Pass To Frontier | Pass | JOBNE25T JOBNEU25 | NEUT06/NEUTRA6 | HUB2FRON | open |
| NEUTRA26 | Regional Pass To GalSpan | Pass | JOBNE26T JOBNEU26 | NEUT08/NEUTRA8 | HUB2GAL | open |
| BORA00 | Gate Blueprints | BC011 | JOBBC11T | BORA06/BORA6 BORA07/BORA7 | B6BC011B B7BC011A B7BC010B | open |
| BORA01 | Bait and Switch | BC04 | JOBBC04T | BORA03/BORA3 | B3BC040A | open |
| BORA02 | The Attack | BC06 | JOBBC06T | BORA04/BORA4 BORA05/BORA5 BORA02/BORA2 | B4BC060A | open |
| BORA03 | Offline Mines | Bora | JOBB05T | BORA05/BORA5 | - | open |
| BORA04 | Regional Scouting | Bora | JOBB18T | BORA02/BORA2 BORA03/BORA3 | - | open |
| BORA05 | Sour Colony | Bora | JOBB24T | BORA08/BORA8 | - | open |
| BORA06 | Aftermath of Destruction | Bora | JOBB31T | BORA02/BORA2 | - | open |
| BORA07 | Regional Pass To Hub | Pass | JOBBOR7T JOBBOR07 | BORA03/BORA3 | BORA2HUB | open |
| BORA08 | Regional Pass To Ripstar | Pass | JOBBOR8T JOBBOR08 | BORA08/BORA8 | BOR2RIP | open |
| BORA09 | Regional Pass To Frontier | Pass | JOBBOR9T JOBBOR09 | BORA03/BORA3 | BOR2FRON | open |
| GALSPA00 | Prometheus Patrol | GC041 | JOBGC41T | GALS03/GALSPA3 | G3GC041A | open |
| GALSPA01 | Missing Squadron | GalSpan | JOBG07T | GALS06/GALSPA6 | - | open |
| GALSPA02 | Bonus Incentive Program | GalSpan | - | GALS06/GALSPA6 GALS01/GALSPA1 | - | open |
| GALSPA03 | Color of the Nose. | GalSpan | JOBG16T JOBG16 | GALS04/GALSPA4 | G4DOC02 | open |
| GALSPA04 | Pirate Attack | GalSpan | JPC_G17 | GALS05/GALSPA5 | - | open |
| GALSPA05 | The Review | GalSpan | JOBG22T | GALS02/GALSPA2 | - | open |
| GALSPA06 | Final Payment | GalSpan | JOBG32T JOB_VOID | GALS01/GALSPA1 | - | open |
| GALSPA07 | Regional Pass To Hub | Pass | JOBGAL7T JOBGAL07 | GALS01/GALSPA1 | GAL2HUB | open |
| GALSPA08 | Regional Pass To Ripstar | Pass | JOBGAL8T JOBGAL08 | GALS06/GALSPA6 | GAL2RIP | open |
| GALSPA09 | Regional Pass To Frontier | Pass | JOBGAL9T JOBGAL09 | GALS02/GALSPA2 | GAL2FRON | open |
| FRONTI00 | Core Weapon | BC02 | - | FRON07/FRONTI7 FRON12/FRONTI12 | F7BC020A F12BC02A | open |
| FRONTI01 | Risky Venture | BC03 | JOBBC03T JOBBC03B JOBBC03C JOBBC03D | FRON06/FRONTI6 | F6BC030A | open |
| FRONTI02 | Recovery in good faith | BC05 | JOBBC05T JOBBC05 JPIC_MAL | FRON09/FRONTI9 FRON08/FRONTI8 FRON01/FRONTI1 | F8BC050A F1BC050A | open |
| FRONTI03 | Hunting the Hunter | GC03 | JOBGC03T | FRON02/FRONTI2 FRON09/FRONTI9 FRON10/FRONTI10 | F2GC030A F9GC030A F10GC03A | open |
| FRONTI04 | Cracking Virtue | GC04 | JOBGC04T JOBGC04 | FRON05/FRONTI5 | F5GC040A | open |
| FRONTI05 | Hajod’s Bargain | GC051 | JOBGC51T JOBGC51 JOBGC51B | FRON09/FRONTI9 FRON07/FRONTI7 FRON11/FRONTI11 | F7GC051A F11GC051 | open |
| FRONTI06 | The Posse | Independent | JOBI11 JPC_I11 | FRON01/FRONTI1 FRON04/FRONTI4 | - | open |
| FRONTI07 | Strafing Run | Independent | JOBI12T | FRON09/FRONTI9 | - | open |
| FRONTI08 | A Matter of Virtue | Bora | JOBB13T | FRON05/FRONTI5 | F5LAN01 F5LAN02 | open |
| FRONTI09 | Illicit Pick Up | Independent | JOBI14T | FRON05/FRONTI5 FRON01/FRONTI1 | - | open |
| FRONTI10 | The Messenger | Independent | JPIC_HAJ | FRON09/FRONTI9 | F9I1500A F9LAN01 F9LAN02 | open |
| FRONTI11 | Arena Gambit - Malkar's Champion | Arena | JPC_MALT JPIC_MAL | FRON11/FRONTI11 | F11I210A | open |
| FRONTI12 | Rescue Persephone. | GalSpan | JOBG26T | FRON12/FRONTI12 | - | open |
| FRONTI13 | Freedom and Humiliation | Independent | JPIC_MAL | FRON08/FRONTI8 FRON01/FRONTI1 | - | open |
| FRONTI14 | The Bounty. | Independent | JPC_RORY JOBI27T | FRON01/FRONTI1 | - | open |
| FRONTI15 | Arena Gambit - Onrald's Champion | Arena | JPIC_ONR JPC_I21 JOBI21T | FRON11/FRONTI11 | F11I210A | open |
| FRONTI16 | Arena Qualifier Round 1 | Arena | JOBI34T JOBI34A JOBI34B | FRON11/FRONTI11 | F11I34 | open |
| FRONTI17 | Arena Qualifier Round 2 | Arena | JOBI35T JOBI35A JOBI35B | FRON11/FRONTI11 | - | open |
| FRONTI18 | Arena Tier I | Arena | JOBI36T JOBI36 | FRON11/FRONTI11 | - | open |
| FRONTI19 | Arena Tier II | Arena | JOBI37T JOBI37 | FRON11/FRONTI11 | - | open |
| FRONTI20 | Arena Tier III | Arena | JOBI38T JOBI38 | FRON11/FRONTI11 | - | open |
| FRONTI21 | Arena Tier IV | Arena | JOBI39T JOBI39 | FRON11/FRONTI11 | - | open |
| FRONTI22 | Arena Tier V | Arena | JOBI40T JOBI40A JOBI40B | FRON11/FRONTI11 | - | open |
| FRONTI23 | Arena Bonus Round | Arena | JOBI41T JOBI41 | FRON11/FRONTI11 | - | open |
| FRONTI24 | Regional Pass To Hub | Pass | JOBFR24T JOBFRN24 | FRON01/FRONTI1 | FRON2HUB | open |
| FRONTI25 | Regional Pass To GalSpan | Pass | JOBFR25T JOBFRN25 | FRON01/FRONTI1 | FRON2GAL | open |
| FRONTI26 | Regional Pass To Twilight | Pass | JOBFR26T JOBFRN26 | FRON02/FRONTI2 | FRON2MYS | open |
| FRONTI27 | Regional Pass To Bora | Pass | JOBFR27T JOBFRN27 | FRON01/FRONTI1 | FRON2BOR | open |
| MYSTER00 | Extraordinary Hunt | BC041 | JOBBC41T | MYST06/MYSTER6 MYST08/MYSTER8 | M6BC041A M8BC041A M8BC041B | open |
| MYSTER01 | Descent into Madness | BC07 | JOBBC07T JOBBC07 JOBCASS | MYST05/MYSTER5 MYST06/MYSTER6 | M6BC070A M5LAN01 | open |
| MYSTER02 | Drone Abduction | GC06 | JOBGC06T JOBGC06 | MYST04/MYSTER4 | M4GC060A | open |
| MYSTER03 | A Bank Without Money | GC08 | JOBGC08T | MYST07/MYSTER7 | M7GC080A | open |
| MYSTER05 | The Sightseer | Independent | JOBFOG | MYST01/MYSTER1 | - | open |
| MYSTER06 | Lost To The Fog | Independent | JOBI25T JOBI25 | MYST03/MYSTER3 | - | open |
| MYSTER07 | Final Retribution | Special | JOBCASSB | MYST05/MYSTER5 | M52END01 | open |
| MYSTER08 | Regional Pass To Frontier | Pass | JOBMYS8T JOBMYS08 | MYST06/MYSTER6 | MYS2FRON | open |
| MYSTER09 | Regional Pass To Ripstar | Pass | JOBMYS9T JOBMYS09 | MYST06/MYSTER6 | MYS2RIP | open |
| DISPUT00 | Weasel in the Coop | BC08 | JOBBC08T | DISP03/DISPUT3 | D4BC080A D3DOC01 | open |
| DISPUT01 | The Grand Plan | BC09 | JOBBC09T | DISP03/DISPUT3 DISP02/DISPUT2 | D2BC090A | open |
| DISPUT02 | The Final Assault on GalSpan | BC10 | JOBBC10T | DISP01/DISPUT1 DISP07/DISPUT7 DISP09/DISPUT9 | D01BC10 D07BC10E D07BC10F | open |
| DISPUT03 | Crystal Hunt | GC05 | JOBGC05T | DISP02/DISPUT2 DISP03/DISPUT3 | D3GC050A | open |
| DISPUT04 | The Identity Game | GC07 | JOBGC07T | DISP06/DISPUT6 DISP08/DISPUT8 | D6GC070A D6GCO70A | open |
| DISPUT05 | The Final Plan Unveiled | GC10 | JOBGC10T | DISP07/DISPUT7 DISP09/DISPUT9 | D07GC10E | open |
| DISPUT06 | Saving Spike | Independent | - | DISP02/DISPUT2 | - | open |
| DISPUT07 | Fleet Battle | GalSpan | JOBG23T | DISP02/DISPUT2 | - | open |
| DISPUT08 | Regional Pass To GalSpan | Pass | JOBDI08T JOBDIS08 | DISP08/DISPUT8 | RIP2GAL | open |
| DISPUT09 | Regional Pass To Twilight | Pass | JOBDI09T JOBDIS09 | DISP01/DISPUT1 DISP08/DISPUT8 | RIP2MYS | open |
| DISPUT10 | Regional Pass To Bora | Pass | JOBDI10T JOBDIS10 | DISP01/DISPUT1 | RIP2BOR | open |

# Production backlog

A visual add-on for an installed copy of *Tachyon: The Fringe*. The original game owns flight, AI, damage, quests, branching decisions, economy, saves, multiplayer state, music, effects and voices. Every change must be removable. An unfinished asset falls back to its original appearance.

Start with **the Orion in Sol**. Test the **Mako after exile** as the second craft. Verify the opening AGT presentation separately from the GalSpan Orion. Use a fresh test profile for both checkpoints. A ship's presence in a sector file cannot identify the player.

## Tracking rules

- Follow the [GitHub roadmap](https://github.com/ArchimedesCrypto/tachyon-remastered/issues/1) for live progress. The [issue map](issues.md) links each epic and review. This checklist is the offline record. `python -m tachyon status` derives local readiness from the checkboxes and prerequisites. The dependencies gate completion, so design and investigation can overlap.
- Work against one stable task ID at a time. Check a box after the listed evidence exists. Link results, record the tested build, and reopen dependents if a prerequisite regresses. A green technical test never grants visual approval.
- Use the [flight roster](fleet.csv), [object register](objects.csv), [resource register](resources.csv), [coverage ledger](coverage.csv) and the [review process](reviews.md) for individual items. Retail files, captured footage, private measurements and working copies stay outside Git.
- The [budget split](allocations.csv) assigns the **13,536 productive hours** in the [working estimate](../Tachyon-4K-estimate.xlsx) to epics. These figures are planning allowances. Amend the allocation and workbook together after timing the first two craft.

| Epic | Deliverable | Plan h | Needs |
| --- | --- | ---: | --- |
| [E01](#e01) | Orion baseline and local tools | 30 | — |
| [E02](#e02) | Live graphics feasibility decision | 90 | E01 |
| [E03](#e03) | Modern drawing and original visual fallback | 650 | E02 |
| [E04](#e04) | Art pipeline, materials and reusable parts | 760 | E01 |
| [E05](#e05) | Cockpit displays, HUD and widescreen interaction | 640 | E02 |
| [E06](#e06) | Opening Orion and first playable demonstration | 150 | E03, E04, E05 |
| [E07](#e07) | Mako and the exile transition | 150 | E06 |
| [E08](#e08) | Remaining nine flyable ships | 1,350 | E07 |
| [E09](#e09) | Other craft, transports, drones and capital ships | 3,280 | E07 |
| [E10](#e10) | Gates, stations, structures and docking | 2,680 | E03, E04 |
| [E11](#e11) | Space, skies, asteroids and props | 886 | E03, E04 |
| [E12](#e12) | Weapons, engines, damage and other effects | 400 | E03, E04 |
| [E13](#e13) | Station interiors, menus and navigation | 540 | E05 |
| [E14](#e14) | Portraits, briefings, news and stills | 400 | E04 |
| [E15](#e15) | Cinematics, video and original audio timing | 660 | E03, E04 |
| [E16](#e16) | Gameplay and campaign preservation | 440 | E08, E09, E10, E11, E12, E13, E14, E15 |
| [E17](#e17) | Performance, reliability and device coverage | 310 | E06 |
| [E18](#e18) | Permissions, packaging, rollback and release | 120 | E16, E17 |

## Milestones

1. **Feasibility, 80–160 hours.** E01 and E02 share this allowance. First establish the baseline. Then prove a removable replacement can follow the live Orion. Reassess before committing production art if the second test fails.
2. **First playable, 320–860 hours cumulative.** Aim for 540 hours in the working case. At that point only a small part of each production system needs to work. The budget includes 120 hours for feasibility, 150 for the Orion, 40 for one gate, 120 for integration, 70 for HUD, effects and a scene, and 40 for regression tests. Draw those hours from the owning epics once. E06 tracks the demonstration. Do not wait for every gate, display or weapon to be finished.
3. **Repeatability.** The artist can add the Mako without a code change. Record actual hours by discipline and update the estimate. Scale the art workload only after that review.
4. **Full visual coverage.** Both branches, optional content, front end and multiplayer visuals have passing evidence or explicit scoped exceptions. A new online service or a gameplay rewrite would require a separate project.

<a id="e01"></a>
## E01. Orion baseline and local tools

**Deliverable.** A reproducible, read-only starting point for this Steam build. See [research](../docs/research.md), [baseline](../docs/baseline.md) and [measured values](../data/baseline.json).

- [x] E01.1 Correct the roster, first-flight plan and workbook formulas. Keep separate records for the Sol start and the post-exile handoff.
- [x] E01.2 Identify the installed build and tools. Record what is available, what has been run, and what still needs live verification.
- [x] E01.3 Compare format research, prior mod projects, compatibility options and reuse permissions. Pin references where possible.
- [x] E01.4 Inventory the base archive and flag loose filenames that might supersede entries. Measure the Orion family without exporting game assets.
- [x] E01.5 Reconcile sector labels, model and image counts, interface records and movie metadata against a versioned baseline. Reject malformed inputs.
- [x] E01.6 Exercise an original Blender test object through GLB into a standalone 32-bit, 3840 × 2160 depth test. Save only reproducible code and aggregate results.
- [x] E01.7 Test the tracker and scanner on independent synthetic data and on this installation. Record exact commands and remaining unknowns.

**Exit.** A repeat run matches the measured counts. A changed input is distinguishable. The offline graphics test verifies independent transforms and occlusion. Nothing in this milestone claims a game frame has been replaced.

<a id="e02"></a>
## E02. Live graphics feasibility decision

**Deliverable.** A documented go, investigate or stop decision for the installed version. Use the [live test protocol](../docs/flight-test.md). Keep the existing installation and personal saves untouched.

- [x] E02.1 Establish a disposable profile and clean rollback. Record the actual edition, loose file behavior, active graphics path, display settings and input method. Capture the original Sol launch in cockpit and external views. [Control flights](sol-control.md) · [Loose image trials](plate-tests.md) · [2160p control](glide-control.md)
- [x] E02.2 Determine whether a permitted rendering interface provides stable instance and part identity, camera, projection, transform and visibility before screen-space drawing. Compare native Direct3D and Glide evidence separately. [Neither tested path provided them](graphics-paths.md)
- [ ] E02.3 Draw a plain test object in place of one visible hull. Hide only the matching original draw. Verify occlusion by original geometry, two similar craft, repeated frames, camera switches, slide, zoom and level-of-detail changes.
- [ ] E02.4 Toggle to the original visuals, restart and compare aim, hits, timing, dialogue, docking, mission credit and save reload. Record failures and time spent.
- [ ] E02.5 Record the decision and its supporting evidence. Check this box only for a go decision. If the only available data is screen-space geometry, investigate a permitted higher-level interface or publisher support before expanding the art scope.

**Exit.** One unambiguous live replacement survives the full test sequence with correct depth and no changes to simulation. A documented failure ends the experiment and keeps production blocked.

<a id="e03"></a>
## E03. Modern drawing and original visual fallback

- [ ] E03.1 Document the selected interface, resource lifetime, coordinate mapping, time source, visibility rules and camera conventions. Measure the memory limits before choosing in-process or separate rendering.
- [ ] E03.2 Implement one replacement at a time, keyed by verified model and variant. Preserve original draws for missing, disabled, unrecognized or failed assets.
- [ ] E03.3 Render solid surfaces, transparent canopies, emissive lighting, shadows, bloom, fog and depth in the correct order. Match the original occlusion and camera near plane.
- [ ] E03.4 Handle resolution changes, focus loss, device reset, pause, reload and teardown. Log the selected asset and fallback reason locally.

**Exit.** A mixed scene passes the E02 comparison at 4K. Removing one replacement restores only that object. A missing pack still permits unmodified play.

<a id="e04"></a>
## E04. Art pipeline, materials and reusable parts

- [x] E04.1 Agree on pilot views, silhouette constraints, scale, origin, axes, texture budgets, material response and faction differences. Keep source files editable in Blender or another compatible tool. [Locked art & technical direction](../docs/art-direction.md) · Approved Orion (`4828912`), Mako (`5c1ab5f`) and Alpha/Europa (`3efa60e`) benchmarks.
- [x] E04.2 Define a versioned GLB export contract for geometry, UVs, normals, glass, emissive maps, named anchors and distance variants. Reject broken inputs with asset-specific diagnostics. [Profile 1](../docs/art-workflow.md#static-profile-1)
- [x] E04.3 Create reusable plating, windows, trim, machinery, markings and lights. Record each component's provenance and its approved uses. Size maps for screen coverage. [Component record and 4K sizing tests](studies.md#component-record) · Internal studies only. Production approvals remain under E04.1.
- [x] E04.4 Provide rebuild, preview, reload and original-view comparison. Log artist hours, review notes, approved version and dependencies per asset. [Workflow and comparison](../docs/art-workflow.md#compare-a-paused-game-view) · [Six study records and clean swap](studies.md#revision-and-dependency-log)

**Exit.** A second original test asset imports with no custom code and keeps its orientation, material slots and anchors. A failed revision leaves the last accepted asset usable.

<a id="e05"></a>
## E05. Cockpit displays, HUD and widescreen interaction

- [x] E05.1 Inventory the 13 HUD definitions and verify actual reuse. Separate camera-attached cockpit parts, world-space markers and screen-space text. [Reuse inventory](../docs/hud-inventory.md)
- [ ] E05.2 Establish projection and safe areas for 4:3 and 16:9. Align the lead indicator, targeting brackets, mouse aim and hit regions at center and edges.
- [ ] E05.3 Rebuild radar, warnings, objectives, messages, shields, weapons, speed, power, damage, font atlases and faction variations. Preserve visibility and warning timing.
- [ ] E05.4 Compare cockpit-on, cockpit-off, rear/external views and zoom with keyboard, mouse and joystick. Check for stretched icons and spin on focus changes.

**Exit.** Hits and indicators agree in the same run. All information remains legible and reachable at 3840 × 2160 without changing targeting, mouse sensitivity or game state.

<a id="e06"></a>
## E06. Opening Orion and first playable demonstration

Use the [Orion review sheet](orion.md) to record artist decisions and live results. Early demonstration work can use partial implementations of E03–E05. Their full exit criteria apply before closing E06.

- [ ] E06.1 Confirm the opening ship, cockpit, glass, shield art, weapons and shadows against a new Sol game. Record which details are shared with the GalSpan variant.
- [ ] E06.2 Review an original exterior design from combat, hangar and chase distances. Match gameplay boundaries, nozzle locations and firing points. Record artist sign-off.
- [ ] E06.3 Complete cockpit, canopy reflections, instrument surfaces, materials, damage presentation and distance transitions. Record revisions and in-game sign-off.
- [ ] E06.4 Assemble the first demonstration with one gate, aim and shield HUD, a weapon effect, a short scene and docking. Reuse E10, E12, E15 and E16 evidence. Leave the rest of the world playable.

**Exit.** The Orion is approved in motion and in the cockpit. The opening test route can be repeated, completed and reloaded with original sound and mission outcomes. This epic's hours cover Orion art only.

<a id="e07"></a>
## E07. Mako and the exile transition

- [ ] E07.1 Establish a second checkpoint after exile. Compare player and NPC references. Verify actual hull and cockpit associations independently of names.
- [ ] E07.2 Approve the Mako exterior and cockpit through the same process as the Orion. Track shared work, new art and iteration time separately.
- [ ] E07.3 Test the transition, equipment state, original dialogue, next job board and save reload. Verify that the Mako and Orion never substitute for each other.
- [ ] E07.4 Reforecast using measured hours for the two craft and one modular assembly. Document what can be shared and any required exceptions.

**Exit.** The second ship works through data changes alone and the story switches ships at the original moment.

<a id="e08"></a>
## E08. Remaining nine flyable ships

- [ ] E08.1 Confirm the GalSpan Orion reuse decision. Finish the Poseidon, Pegasus, Phoenix and Archangel, each with a separate record.
- [ ] E08.2 Finish the Bora Cutlass, Battleaxe, Mace, Claymore and Warhammer, each with a separate record.
- [ ] E08.3 Test every loadout family, cockpit, purchased variant, selection image, hangar view, wingman use and multiplayer color scheme. Link approvals on all 11 roster rows.

**Exit.** No roster gaps remain. Each craft has a named approved revision, verified anchors, a combat test and working fallback.

<a id="e09"></a>
## E09. Other craft, transports, drones and capital ships

- [ ] E09.1 Triage 50 small-craft and drone labels and 28 larger hull and transport labels. Merge variants only with evidence. Start with the frequently referenced light freighter and Star Patrol Enforcer.
- [ ] E09.2 Review civilian, faction, pirate, training and named-story designs. Distinguish reuse, cosmetic variants, damaged versions and unique craft.
- [ ] E09.3 Validate multipart carriers, docking apertures, turret tracking, destructible elements, shields, launch paths and scripted flybys.
- [ ] E09.4 Reconcile escort, scan, rescue, boarding and destruction cases. Preserve friendly and hostile recognition under low visibility.

**Exit.** Each candidate has either an approved runtime mapping, a documented reuse target, or verified evidence it is unused. A model change cannot alter hits or navigation.

<a id="e10"></a>
## E10. Gates, stations, structures and docking

- [ ] E10.1 Prioritize a hypergate for the pilot. Verify its silhouette, scale, clearance, activation, warp handoff and unchanged gate trigger.
- [ ] E10.2 Map the 67 proposed structure labels against composite definitions. Plan station, ring, mine, base, platform, gate and shipyard kits.
- [ ] E10.3 Validate moving parts, part destruction and targeting. Fly through small openings, follow launches and dock at the original approach angle.
- [ ] E10.4 Check special story structures, construction stages, wreckage, training courses, multiplayer bases and objective markers.

**Exit.** Approaching a gate or bay looks aligned from all supported camera modes. Original collision, launch behavior and objective progression remain intact.

<a id="e11"></a>
## E11. Space, skies, asteroids and props

- [ ] E11.1 Match the [88 backdrop definitions](../docs/skybox-inventory.md) to visible regions and variants. Establish [approval views](../docs/skybox-inventory.md#approval-views) for Sol, the Hub, faction space and hazard sectors.
- [ ] E11.2 Redesign stars, suns, planets, atmospheres, nebulae and fog without changing gameplay visibility or sensor behavior.
- [ ] E11.3 Review 29 scenery and debris labels and 52 props or pickups. Distinguish scenery, navigational aids, crates, mines, training objects and multiplayer pickups.
- [ ] E11.4 Check parallax, long-distance aliasing, rapid movement, dense asteroid fields, low contrast, gravity effects and sector transitions.

**Exit.** Environmental coverage reconciles with the register. Readability, hazard cues and original object interaction distances pass a flight comparison.

<a id="e12"></a>
## E12. Weapons, engines, damage and other effects

- [ ] E12.1 Prove one Orion muzzle flash, projectile and shield hit align with original timing. Use the original event and audio cues.
- [x] E12.2 [Catalogue all weapon families, targeting effects, missiles, trails, countermeasures, scanner feedback, engines and afterburners](../docs/effects-inventory.md).
- [ ] E12.3 Rebuild explosions, destruction stages, debris, shield state, repair feedback, gate effects and fog interaction. Preserve original hit events.
- [ ] E12.4 Check overlapping transparent effects, motion, flash intensity, brightness and visibility against a busy battle. Include lower-cost settings.

**Exit.** No doubled effects, delayed feedback, displaced impacts or simulation-side particles. Each effect family has a recorded comparison.

<a id="e13"></a>
## E13. Station interiors, menus and navigation

- [ ] E13.1 Trace all states in front end, settings, profiles, loading, pause, controls, save/load, multiplayer and credits. Six menu files can drive many states.
- [ ] E13.2 Refresh station backgrounds and animation loops, hangar, ship purchases, inventory, loadout, wingmen, mission selection, map, news and debrief screens.
- [ ] E13.3 Rebuild buttons, cursors, fonts, tooltips, dialogs and hover/disabled states. Check region and faction variations, long strings and keyboard access.
- [ ] E13.4 Compare hotkeys, click areas, purchase outcomes, credits, wingman selection and mission acceptance with original operation.

**Exit.** Every original action remains reachable at 4K. No clipped information, unavailable actions becoming selectable, or changes to progression.

<a id="e14"></a>
## E14. Portraits, briefings, news and stills

- [x] E14.1 Classify portraits, bulletin illustrations, interface icons, loading art, sprite strips and animation sheets. Record variant and palette relationships. [Build 19321 inventory](../docs/portraits-news-inventory.md)
- [x] E14.2 Approve a consistent illustration direction and character treatment. Confirm rights and provenance for source references and any likenesses. [6-character Cycles OptiX portrait pilot](../tools/studio/portraits.py) approved with CRT scanlines and subtle static grain (`642b0ed`).
- [ ] E14.3 Produce new images and loops, check expressions and dialogue cues, reuse approved ship renders and match the source framing and timing.
- [x] E14.4 Reconcile the standalone image list with E05, E11, E12 and E13. Assign one owner per item and document intentional shared uses. [Image ownership and coverage](../docs/image-ownership.md)

**Exit.** All displayed stills and animated panels have coverage, original text and audio remain intact, and no original art is accidentally bundled.

<a id="e15"></a>
## E15. Cinematics, video and original audio timing

- [ ] E15.1 Classify the 112 scene records, loose movie and separate media containers by runtime role. Time each observed sequence. Count unique shots only after observation. [Offline inventory and pending live checks](../docs/cinematics-inventory.md)
- [ ] E15.2 Keep original dialogue, effects and music on their original clock. Check embedded audio, transitions, pause, skip, return to control and mission triggers.
- [ ] E15.3 Test one in-engine shot with replacement ships and one offline-rendered picture sequence synchronized to local audio. Resolve framing and aspect ratio before batch production.
- [ ] E15.4 Review arrivals, departures, exile, gate sequences, special encounters, both endings and credits. Maintain a shot list with branching context and timing differences.

**Exit.** Original audio is used once, camera changes remain synchronized, skip and return behavior match, and every sequence has a review result. Re-estimate if entirely new directing or character animation is needed.

<a id="e16"></a>
## E16. Gameplay and campaign preservation

- [ ] E16.1 Define comparison checkpoints before the first demo. Track opening, exile, optional contracts, both faction decisions and endings. Resolve job records to playable routes.
- [ ] E16.2 Compare flight response and slide, weapons, AI, targeting, docking, damage, scripted events, wingmen, economy, saved games and restoration of original graphics.
- [ ] E16.3 Check Arena and Base Wars visuals where available with consenting test participants. Record unavailable services explicitly. Leave networking and multiplayer rules alone.
- [ ] E16.4 Reconcile all registers, missing visuals, reviewed exceptions and paired test results. Record regressions with reproduction steps, affected builds and retest evidence.

**Exit.** No unexplained gameplay, save, audio or timeline differences. Missing evidence and unreachable areas remain open. No multiplayer parity claim based on solo play.

<a id="e17"></a>
## E17. Performance, reliability and device coverage

- [ ] E17.1 Establish comparable original and updated captures. Record GPU, driver, quality settings, display mode, median and slow-frame times, memory and original simulation cadence. [Frame measurements](performance.md)
- [ ] E17.2 Set the target after measurement. Test native 3840 × 2160, lower resolutions, focus changes, window transitions, device resets and resource streaming within the measured address-space limit.
- [ ] E17.3 Stress a dense fight, repeated docking, reloads, gate travel, prolonged flight, fog and station menus. Track stalls, leaks, audio drift and frame-dependent behavior.
- [ ] E17.4 Verify fallback on unsupported hardware. Repeat on a second configuration before making cross-device claims. Repeat final acceptance after the last content updates.

**Exit.** A documented performance profile passes the agreed budget on named hardware without changing flight speed or timing. Offline smoke tests alone never count as frame-rate evidence.

<a id="e18"></a>
## E18. Permissions, packaging, rollback and release

- [ ] E18.1 Start a provenance and permissions review early. Confirm current terms for the intended distribution, credits, trademarks, tools, redistributable dependencies and new art before public release.
- [ ] E18.2 Build from an explicit allowlist of approved originals and project code. Detect supported local editions. Do not package the original executable, game data, audio, private captures, profiles or saves.
- [ ] E18.3 Test clean install, update, disable, uninstall and failure recovery against a disposable profile. Compare original files and save readability afterward.
- [ ] E18.4 Publish only with authorization. Prepare supported build IDs, setup, troubleshooting, known limitations, credits, rollback and a regression checklist for future revisions.

**Exit.** The candidate passes E16 and E17, each shipped file has provenance, and the player can return to the original game without data loss.

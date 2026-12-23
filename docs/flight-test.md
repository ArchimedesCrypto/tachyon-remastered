# First live flight test

**Investigate.** The [Direct3D and Glide comparison](../plan/graphics-paths.md) found only projected draws on both paths. The [control runs](../plan/sol-control.md) reached the opening cockpit and exterior through the [disposable flight lab](compatibility-lab.md). The [3D trials](../plan/placement.md) show a switchable model in selected views and [four paid flights](../plan/sol-training.md) retained rewards. [E02 on GitHub](https://github.com/ArchimedesCrypto/tachyon-remastered/issues/3) still needs continuous coverage, reliable identity, depth, gameplay and restoration evidence.

## The question that decides the project

Can a removable visual add-on identify **one visible Orion**, follow it through camera changes and draw an original test shape in its place, while every other object, the HUD, sound and simulation continue working? Displaying a sharper version of the original picture answers a different question.

## Establish the control run

1. Use an authorized local installation. Record the game build, [measured baseline](baseline.md), edition, active display mode, driver, input device and date. Run `python -m tachyon scan --check` on this reference copy. A mismatch calls for a separate comparison record. Leave this reference unchanged.
2. Use a disposable test environment with its own profile and save location. Establish where configuration and saves go, check sync behavior and confirm a rollback path before starting a campaign. Keep personal saves, graphics settings, Steam account details and unrelated applications out of the test. Never assume that copying a folder isolates writes.
3. Launch through the normal supported path. Record which renderer actually runs and which files take precedence if that can be observed. List unknowns as unknowns. The presence of a DLL or a setting in a file is insufficient evidence.
4. Start a **fresh** campaign. Record the opening hangar or equipment screen, first contract and first controllable flight in Sol. Identify the player craft on screen. Keep any later GalSpan Orion encounter separate. Document the save point, equipment and conditions needed to repeat the run.
5. Gather the original 4:3 reference before testing widescreen output. Record both the internal rendering dimensions, where exposed, and the display dimensions. For 16:9 record field of view, letterboxing or cropping, aspect of circular graphics, target coordinates and cursor alignment. Preserve the reference audio for comparison on the local machine.

## Repeat the same maneuvers

Defaults below come from the installed manual, printed pages 42–45. Check the active bindings with F12. Select a safe route for firing and docking. When a required encounter is unavailable in the opening mission, record a second checkpoint within the same test profile.

| Checkpoint | Procedure | Evidence needed on each run |
| --- | --- | --- |
| A. Inside | F1, then toggle cockpit trim with F1 again. Toggle objectives with F10. | HUD, forward visibility, center of aim, readable text, separate cockpit and world motion |
| B. Outside | F2. Use Delete and Page Down to orbit, Home and End to pitch, Insert and Page Up for zoom. | Top, side, front and rear views. Note every visible part, canopy, shadow, attachment and level change |
| C. Slide | Establish forward motion, hold Q while turning, release, then use W and E to roll. | Nose direction can diverge from velocity. Replacement follows the body with no visible lag or flipping |
| D. Depth | Cross the silhouette of a station or other ship in both depth orders. Observe two instances of the same type. | Front and back occlusion, individual identity, no duplicate hull or disappearing neighbor. Repeat at several distances |
| E. Aim | Use a valid target at center and near screen edges. Fire a primary weapon with Space and check impacts. | Reticle, lead cue, projectile origin, hits, damage response and audio cues match the control |
| F. Handoff | Approach a permitted pad, accept clearance with Enter, check mission credit and reload. Repeat a camera transition and a gate when available. | Matching dialogue, credits, state, docking clearance, control handover and save readability |
| G. Restore | Disable the add-on, then cold-start again. Repeat A, B and one action from E or F. | Original appearance and play return. Compare the reference scan and confirm the original settings and personal files are intact |

The next story checkpoint is **after Jake's exile**. Record the Mako in the new hangar and in flight there for E07. Seeing another Mako around Earth does not qualify.

## Select a rendering path

- Start with a supported interface or documented tooling available for this edition. Treat native Direct3D, Glide and any compatibility layer as separate configurations. Change one variable per run. Check applicable terms before adding an external tool to the test setup.
- Establish whether the interface exposes a stable model and part identity, distinct instances, camera and projection, object transform, visibility and a compatible depth surface. Check across motion, pause, reload and changes of detail. A texture shared by multiple objects cannot identify an instance on its own.
- Record the earliest available coordinate space. If all vertices have already been projected to screen coordinates, camera and body orientation may be unavailable. Seek a supported upstream interface or publisher assistance before committing to full geometry work. A working wrapper alone is weak evidence.
- Use an **original, asymmetric placeholder** first. Suppress the matching visual only when the replacement is available. Test missing asset, disabled mode and a return to the original scene. No edits to collision, weapons, AI, scripts, progression or sound are part of this test.

## Decision record

Copy this table to a dated Markdown record in `plan/` for each run. Store raw captures outside Git. Use the same short run ID in the [coverage ledger](../plan/coverage.csv) and the record. Keep blocked and failed cases visible.

| Field | Initial value |
| --- | --- |
| Run ID, date, tester, hours | Unrun |
| Build, local changes, input, graphics path and evidence | Unknown |
| Test profile isolation, restore check and sync behavior | Unverified |
| Original and updated resolution, aspect, camera, settings | Unmeasured |
| Opening ship, cockpit and hull mapping | Expected Orion. Awaiting run |
| Identity, part, transform, depth and visibility | Unverified |
| A through G outcome and private evidence IDs | Pending |
| Differences in timing, state, audio, controls or performance | Unmeasured |
| Decision, limitation, next action and owner | Pending |

**Go** requires stable identity and depth, independent movement, no unaccounted simulation or sound changes, and a verified return to the original. Clear the remaining E02 comparisons in the coverage ledger before checking E02.5.

**Investigate** means a missing observation may be obtainable from another supported path. Name the experiment and set a time budget. **Stop** means the live geometry approach remains unproven, causes regressions, or requires unsupported access. Record the reason, leave E02.5 open and revisit the scope before further production spending.

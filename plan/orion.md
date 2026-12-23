# Orion · opening ship

**Kite 07 r01 is available for design review.** The [exterior](../assets/studies/kite/r01/review.png) and [cabin trial](instruments.md) are independent studies. See the [camera trials](placement.md) and [four completed Sol jobs](sol-training.md). The first approval is for the Orion Jake flies in Sol. A later GalSpan Orion may share the design. Verify markings, equipment, cockpit and damage presentation independently. The Mako gets a second review after exile. Neither ship has an approved model yet.

[GitHub review #20](https://github.com/ArchimedesCrypto/tachyon-remastered/issues/20) · [First live test](../docs/flight-test.md) · [E06](epics.md#e06) · [Fleet](fleet.csv) · [Review process](reviews.md)

## Open identification and design questions

| Question | Candidate evidence on this installation | Required observation |
| --- | --- | --- |
| Which ship is the player flying? | Two [fresh campaigns](sol-control.md) confirmed the opening Orion from the Instructor Training contract through launch. | Compare with a purchased or encountered GalSpan example. Determine which of the candidate resources supplies each version. |
| What is the visible exterior? | `ORION.PAK` has four detail levels. The first has 14 parts and 14 hardpoint records. | Confirm the visible hierarchy and transitions through a camera orbit. Identify firing, engine and effect positions using observation. |
| Which parts move with the pilot? | `ORN_VC.PAK` and `ORIONGLS.PAK` are candidates for cockpit and glass. `ORISHDW.PAK` may be a shadow. | Compare F1 with and without the cockpit, then F2. Check whether transparency and shadow are separate draws. |
| Which art follows the display? | `ORION.HUD`, `ORIOSHLD.PCX`, `ORION.PCX`, `A_ORION.PCX`, `B_ORION.PCX`, `ORION.PAL` and `ORN_VC.PAL` | Identify the actual screens, state changes and lighting where each resource appears. |
| What can the add-on safely control? | A [removable 3D experiment](placement.md) drew a new, independent design in the opening hangar and in flight. | Verify all views, foreground and duplicate instances. Require the E02 decision before committing to a production asset. |

Use `python -m tachyon find E06` for the current assignments. A name is a lead until verified. Exact reference counts are in the [measured baseline](../docs/baseline.md).

## Review sequence

| Review | Artist checks | Technical checks | Decision |
| --- | --- | --- | --- |
| Proportions | Recognizable in a small chase view, readable from all sides, coherent relationship between pilot and hull | Origin, scale, weapon locations, approach clearance, camera limits | Pending |
| Surfaces | Hull materials, panel scale, markings and wear under bright and dark lighting | UVs, texture memory, mip transitions, distance variants | Pending |
| Cockpit | Sight lines, instruments, contrast and canopy reflections | No reticle drift, occluded messages or clipped surfaces across tested aspects | Pending |
| Motion | Engines, hits, damage and weapon light feel attached while sliding and rolling | Occlusion, pitch and roll, muzzle origin, reload, original sound timing and visual fallback | Pending |
| Release candidate | Approve the revision or record specific changes for another pass | Opening route, docking, saved game, GalSpan variant and exile handoff | Pending |

## Revision history

| Revision | Scope | Evidence or decision | Active artist hours |
| --- | --- | --- | ---: |
| Research | Candidate list | [E01 measurements](../docs/baseline.md) and [live flight evidence](sol-control.md) for the opening ship. | — |
| Concept 01 | 2D visual study | [Concept image](../docs/concepts/orion-concept-01.png) and [generation notes](../docs/concepts/orion-concept-01-prompt.md). No production model, artist sign-off or flight test yet. | — |
| Kite 07 r01 | Independent 3D test shape | [Editable study](../assets/studies/kite/r01/source.blend) for a 2160p renderer trial. The owner has not approved a replacement design. Verify the width, nose length, nozzle and muzzle locations. | — |

The exterior, cockpit and flight results have separate fields in the fleet register. A passing export or a nice still image cannot close a flight test.

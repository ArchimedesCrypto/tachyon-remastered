# Original studies · 2026-12-23 UTC

These designs exercise the [art workflow](../docs/art-workflow.md) for [E04](epics.md#e04). All were authored in code for this repository by Codex in Blender 3.3.1. Each has a packed, editable source, a matched pair of GLBs and a 3840 × 2160 Cycles review frame from the exported geometry. None of the designs use the game's models, textures or audio.

| Study and revision | Review observations | Artist decision | Flight result | Human artist hours |
| --- | --- | --- | --- | ---: |
| [Kite 07 r01](../assets/studies/kite/r01/review.png) · [source](../assets/studies/kite/r01/source.blend) | Front, orbit, side, aft and underside checks. Revised the underside with a battery bay, service hatches and two sensors. Reduced key exposure and removed a doubled seam. The near and far exports have 95,951 and 4,808 triangles. | Pending | Unassigned | 0 |
| [Sable 18 r01](../assets/studies/sable/r01/review.png) · [source](../assets/studies/sable/r01/source.blend) | Front, overhead, chase, rear and belly checks. Adjusted serial placement, wore the enamel, added access panels and two pairs of landing pads. Near and far have 100,624 and 5,592 triangles. | Pending | [Mako trial](mako.md) | 0 |
| [Relay 12 r01](../assets/studies/relay/r01/review.png) · [source](../assets/studies/relay/r01/source.blend) | Front, rear and distant checks. Adjusted the upper braces and retained more segments around the hoop in the far version. The near and far exports have 60,920 and 3,006 triangles. | Pending | Unassigned | 0 |

The original Kite and relay development pass ran from about 07:51 to 08:02 UTC. Machine elapsed time includes code generation, GPU rendering and inspection. No human review has been recorded and production hours have not been re-estimated. All studies remain available to revise. No production design or faction has been selected.

## Component record

| Part | Project source | Current use and dependency |
| --- | --- | --- |
| Plate, tapered hull, brace, vent, ring, lathe and numeral | [Procedural geometry](../tools/studio/parts.py) | Metre-scale studies. Near bevels and inspection marks simplify at distance. |
| Sable outriggers, pressure vessel and single drive | [Sable](../tools/studio/sable.py) · [Ochre and Brass](../tools/studio/finishes.py) | Replaceable pods, taxi pads, side emitters and a central luminous bell. Procedural coating with local chips, rubbed surfaces and exposed metal. |
| Window and paint | [Glass, Ceramic, Pearl, Lagoon, Ink](../tools/studio/finishes.py) | Canopy, sensor lenses, structural trim, panel finishes. Color balance and opacity still need an artist decision. |
| Metal and orange trim | [Titanium and Copper](../tools/studio/finishes.py) | Nozzles, collars and exposed machinery. Titanium combines a color map with roughness in green and metallic in blue. |
| Luminous materials | [Drive and Signal](../tools/studio/finishes.py) | Optics, drive exit, stripes and marker lights. Intensity and bloom are provisional. |
| Flight assemblies | [Keel and cabin](../tools/studio/kite.py), [wings and thrusters](../tools/studio/wings.py), [service parts](../tools/studio/maintenance.py) | Kite study only. Its seven new locator positions do not establish the geometry of any production ship. |
| Navigation assemblies | [Three-arm relay](../tools/studio/relay.py) | Relay study only. Sensor, beacon and coupler expose three independent attachment references. |

Use these components for internal original design trials and workflow testing. Production use remains under review. The [map sizes and projected budgets](../docs/art-workflow.md#static-profile-1) apply to these two studies only. No third-party materials, fonts, models, textures, photo plates or renderer code were included in the source files.

## Validation and next review

The original files reopened with 204 objects for Kite and 103 for the relay. Each had six packed images, no linked libraries and no text blocks. An independent recipe rebuild of Kite and a re-export of the saved relay produced matching GLB hashes in both levels. Both studies retained nine material batches. All four passed the Khronos glTF validator without errors or warnings.

Changing an Ink roughness setting in a disposable Blender edit produced a usable candidate. Moving the port muzzle by 25 mm failed with a named anchor error, leaving the current selection unchanged. A damaged candidate fell back to its working predecessor in [the automated test](../tests/test_library.py).

Next, compare the near and far silhouettes at combat distances and review the lighting on glass, tail and bright beacons. The next artist decision is whether to keep this finish kit, revise it or replace it. A positive answer would still leave actual flight and gameplay clearance to test.

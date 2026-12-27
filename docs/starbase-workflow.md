# Starbase workflow

[Decoder](../tools/studio/ocf_probe.py) · [Alpha design](../art/alpha_starbase.json) · [Recipe](../tools/studio/alpha_starbase.py) · [Review plate](../assets/studies/alpha_starbase/r01/review.png) · [Tests](../tests/test_alpha_starbase.py)

A retail starbase is a kit. Its `DES` record names an `OCF` assembly, and the `OCF` places numbered parts that each draw one `PAK` model. Rebuild the kit once per `PAK`, then place it with the decoded layout. The probe reads the installed archive in memory. Keep decoded geometry, textures and side-by-side sheets out of the repository.

## Which starbase is which

The `DES` record's `OCF_FILE` field settles these bindings. Similar names do not: the file calls Alpha `HUBBASE`, and Sol keeps a placeholder name.

| Station | Object | Sector | Assembly | Internal name | PAK used | Parts |
| --- | --- | --- | --- | --- | ---: | ---: |
| **Alpha** | `HUB_STARBASE` | NEUT01 | `SBASE_N` | HUBBASE | 31 | 409 |
| Sol | `EARTH_STARBASE` | EARTH03 | `SBASE_E` | TTTTT | 7 | 28 |
| Bora | `BORA_STARBASE` | BORA01 | `SBASE_B` | BORAMAINBASE | 17 | 154 |
| GalSpan | `GALSPAN_STARBASE` | GALS01 | `SBASE_G` | GALBASE | 13 | 62 |
| Frontier | `FRONTIER_STARBASE` | FRON01 | `SBASE_F` | NEWVEGAS | 34 | 416 |
| Outworlds | `OUTWORLDS_STARBASE` | MYST01 | `SBASE_M` | OUTWOLRDBASE | 52 | 316 |
| Disputed, Bora | `DISPUTB_STARBASE` | DISP01 | `SBASE_DB` | BORADISPUTED | 14 | 39 |
| Disputed, GalSpan | `DISPUTG_STARBASE` | DISP08 | `SBASE_DG` | SBASE_DG | 12 | 40 |

Sol and Alpha are different stations. `SBASE_E` is a compact white cross with solar panels, 1,900 units across. `SBASE_N` is the tan tower with long landing arms, 9,750 units across. Sectors come from the [object register](npc-structure-triage.md). `BORADISPUTED` declares 41 parts and holds 39.

## Steps

1. **Decode.** `python -m tools.studio.ocf_probe` lists every station. Add `SBASE_N.OCF` for part, triangle and bounds totals.
2. **Record.** Put the scale, bounds, dock outline, anchors and module placements in `art/NAME.json`. Alpha uses 0.006 m per unit and keeps the assembly origin, so placement needs no recentering.
3. **Model.** Write one function per `PAK` in retail units with near and far variants. Alpha splits these into a [kit](../tools/studio/alpha_starbase_kit.py), the [core](../tools/studio/alpha_starbase_core.py) and the [repeated modules](../tools/studio/alpha_starbase_modules.py). Surfaces and [maps](../tools/studio/alpha_starbase_maps.py) are original.
4. **Build.** `python -m tools.studio.alpha_starbase build --replace`
5. **Score.** `python -m tools.studio.alpha_starbase score` compares both exports with the installed game.
6. **Review.** `python -m tools.studio.alpha_starbase review --samples 256 --replace`, then inspect the plate by eye.
7. **Test.** `python -m unittest tests.test_alpha_starbase`

## Alpha results

Silhouette overlap (intersection over union) with the decoded assembly, using the probe's 2048-pixel cameras:

| Level | Triangles | Hero | Front | Side | Top |
| --- | ---: | ---: | ---: | ---: | ---: |
| Near | 118,680 | 0.9946 | 0.9682 | 0.9647 | 0.9680 |
| Far | 8,930 | 0.9900 | 0.9855 | 0.9895 | 0.9868 |

Near scores lower than far because raised plating and window strips stand a few units off the retail surface. On a station this thin, that is a visible share of the outline.

## Rules worth keeping

- **Dock 01 stays open.** `docking.throat` is the clear outline from the mouth into the bay. Walls stand 1.5 units outside it and lamps stop short of it. The test samples every nearby triangle in both levels.
- **Only the +Z dock is real.** The other three faces have blind doors. `SBASECBB` is an invisible dock volume and has no mesh here.
- **The barrels are reactors.** The emplacements that look like triple cannons are `IGENTOP` and `IGENMID` generator modules with booms attached. Their silhouette is kept.
- **Budget by repetition.** One triangle on a habitat costs twelve and one on a pad costs eighteen. `DETAIL` thins small fittings on the busiest modules.
- **Check winding separately.** Cycles draws back faces, but the game may cull them. Far booms omit the faces inside their narrow gap on purpose.
- **Bake shading into color.** `SHP1` has no normal or occlusion maps. Alpha packs nine batches into 30.5 MiB of the 32 MiB limit, so another 1024-pixel map will not fit.

The study is not in the [registry](../tools/glide/registry.py) yet and does not appear in game. Flight through Dock 01 is untested there.

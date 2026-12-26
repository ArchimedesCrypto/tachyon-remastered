<img src="assets/icon.svg" width="64" height="64" alt="">

# tachyon-remastered

A 4K visual add-on project for an installed copy of *Tachyon: The Fringe*. The original game remains responsible for flight, combat, quests, saves, music, sound effects and voices. We plan to review every new design individually, starting with the **Orion in Sol** and moving to the **Mako after Jake's exile**.

[GitHub roadmap](https://github.com/ArchimedesCrypto/tachyon-remastered/issues/1) · [All issue links](plan/issues.md) · [Live flight test](https://github.com/ArchimedesCrypto/tachyon-remastered/issues/3) · [Orion design review](https://github.com/ArchimedesCrypto/tachyon-remastered/issues/20)

**Current milestone** · A [removable 3D experiment](plan/placement.md) draws the independently designed Kite 07 in the opening hangar and in exterior flight. Its [twin exhausts](plan/drive-tests.md) respond to the game's engine power. It runs in the installed game's original simulation on an isolated Wine desktop, at 640 × 480 or centered 4:3 inside 3840 × 2160. [Try the lab](docs/glide.md#kite-07-flight-study) or compare the earlier [equipment image](plan/plate-tests.md#live-equipment-image) and [exterior paint](plan/surface-trials.md). Several views fall back to the original. Hardware performance, camera and gameplay parity, visual approval and the [E02 decision](docs/flight-test.md) remain open.

## Fly the local study

The [Sol sky study](plan/world-tests.md) adds procedural cloud belts, a coastal world, rocky surfaces, a sun and the Kuiper sky. The [first gate crossings](plan/gate-tests.md) add ceramic casing and use the game's timing to light the opening and two tunnel layers. The [Europa to Kuiper flight](plan/placement.md#return-from-zoom-and-kuiper-flyby) now carries the new Orion study through two zooms and the close gate flyby. Some camera angles still expose the original background.

The [laser study](plan/laser-tests.md) covers cyan, violet, amber, red and green pulses. Paired shots test visual alignment. Muzzle and impact timing checks are still open.

The [Sol flight display](plan/instruments.md) adds an independently drawn sight, radar grid, hull and shield indicators, charge ladders, power rows and high-resolution lettering. The [F12 key chart](plan/instruments.md#live-f12-key-chart) shows live assignments on a dark panel in cockpit and exterior views. The game continues to supply all readings. Some glyphs, target details and views retain their original presentation.

On the prepared Windows machine, open **[Play-Tachyon.cmd](Play-Tachyon.cmd)** with Docker Desktop running. Read the [controls and setup](docs/play.md) before launching. Use **Ctrl+M** for mouse steering, **Ctrl+R** to switch the art and **Ctrl+Enter** for a borderless window. Exit from the title screen to [retain the local pilot](docs/play.md#inspect-or-recover-a-checkpoint). The viewer carries the game's own sound. [Playback checks](plan/viewer-tests.md) used virtual devices.

The [Mako study after exile](plan/mako.md#live-exterior-berth-and-cockpit-trials) adds Sable 18, with the original Mako silhouette, hazard stripes and triple thrusters, a dedicated cockpit and an equipment image. The [Fringe repair berth](plan/yard-tests.md#first-fringe-hangar) has its own finishes. The [Orion](plan/orion.md) and Mako designs still need individual review.

The [Alpha observation deck](plan/room-tests.md) rebuilds the original control room in Blender at 2880 × 2160, with its grimy star-shaped pillar, projected green chart, responsive consoles, five animated displays and phosphor menu. The Hangar shortcut appears with an active contract. Its [Galactic Map](plan/chart-tests.md) shows seven new star fields with live routes, rotating destination markers and a high-resolution typeface.

The [station Job Board](plan/contracts.md) keeps the game's job selection, live text, payments and scrolling inside a new briefing panel. The [nine sampled offers](plan/contracts.md#all-nine-sampled-cards-and-two-wide-stills) now use Blender illustrations with separate wide scenes for Hub Escort and Hospital Emergency. [Tern 31, Ibis 22 and Haven 05](plan/studies.md) have near and far models ready to review. Their in-flight assignments remain open.

[Ring Training Course](plan/letzer.md) adds a copper and cyan sky, new finishes and synchronized lights on the Letzer course. The Mako now changes detail on its way to the gate and appears in the jump tunnel. The [Star Patrol Farpost test](plan/letzer.md#alpha-to-star-patrol-farpost) follows the stern and exhaust as they pass the camera. The [highest magnification](plan/mako.md#fine-mako-from-the-alpha-cockpit) clips the outer pods.

The [Europa control room](plan/europa.md) rebuilds the original steel hangar deck, with its gold-foil podium, suspended monitors, hazard-striped pits and ten live displays. The original pilot, jobs, items and destinations remain available through the new consoles.

The [Europa hangar and approach](plan/yard-tests.md) now have new surface finishes and a soft shadow projected from the new model. [Four paid jobs through Investigate Mine Field](plan/sol-training.md) verified rewards and pilot reloads. [The exile test](plan/mako.md) reached the Mako, preserved its new balance on restart and reopened the first Fringe job board. The [first paid Fringe escort](plan/hub.md#payment-and-reload) returned to Alpha with 7,960 credits, a new wingman option and both faction offers intact on reload. [Hospital Emergency](plan/hospital.md) brought the pilot to six jobs and 18,985 credits after a full restart. The [graphics interface test](plan/graphics-paths.md) explains why placement remains approximate and where the study falls back to the installed visuals.

## Project map

| Start here | What it covers |
| --- | --- |
| [18 epics and 75 tasks](plan/epics.md) | Dependencies, budgets, acceptance tests, both campaigns and release requirements |
| [Workbook allocations](plan/allocations.csv) and [issue map](plan/issues.md) | Maps every work item to GitHub and reconciles all three estimates |
| [Research and prior work](docs/research.md) | Pinned format notes, community projects, graphics compatibility and gaps in campaign coverage |
| [Orion review sheet](plan/orion.md) and [revision process](plan/reviews.md) | The first exterior, cockpit, surfaces and in-flight decisions |
| [Fleet](plan/fleet.csv) · [Objects](plan/objects.csv) · [Resources](plan/resources.csv) | 11 flyable designs, 239 sector labels and 4,825 candidate resource names |
| [Comparison tests](plan/coverage.csv), [flight protocol](docs/flight-test.md) and [timing](plan/performance.md) | Original behavior, 4K framing, control response, audio, timing and rollback |
| [Disposable flight lab](docs/compatibility-lab.md) | Repeat the Sol opening with a fresh profile and read-only game files |
| [Local Glide renderer](docs/glide.md) | Compile a pinned 32-bit OpenGLide driver and verify it in the lab |
| [Blender workflow](docs/art-workflow.md) · [Study reviews](plan/studies.md) | Edit, validate, render and roll back three independent 3D designs |
| [Editable estimate](Tachyon-4K-estimate.xlsx) and [pace calculator](work/tachyon-effort.html) | 13,536 person-hours in the working case. The first playable demonstration accounts for 540 of those hours. |

## Check the plan

Run from the repository root with Python 3.10 or newer. These commands need neither the game nor external packages.

```powershell
python -m tachyon status
python -m tachyon find E06
python -m unittest discover
```

## Reproduce the first milestone

The read-only scan detects the Windows Steam installation or accepts `--game PATH`. It compares metadata and selected file fingerprints against the [measured reference](data/baseline.json). The independent graphics test uses Blender, x86 MSVC and the Windows SDK. All were already available on the development machine. See [setup and results](docs/baseline.md) for alternatives.

```powershell
python -m tachyon scan --check
python tools/probe.py
python tools/probe.py --warp
```

Keep game files, captures, personal settings and saves outside version control. Use `.local/` for private working data. The repository contains planning metadata and original test code. It does not include the retail game or its artwork.

Created in [T3 Code](https://t3.codes).

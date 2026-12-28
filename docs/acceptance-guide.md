# Release acceptance for Steam Build 19321

Run from a clean checkout in PowerShell with Python 3.12, Git, Python zstandard and Blender 3.3.1 (set `BLENDER_EXE` if needed). The [runner](../tools/lab/acceptance.py) reads working copies, runs Blender in the background and writes synthetic installer data only in a temporary directory. No game or GPU is needed for the default run.

~~~powershell
python -m tools.lab.acceptance
python -m tools.lab.acceptance --offline --json
python -m tools.lab.acceptance --live-plan
~~~

The first two commands run the same checks. Exit 0 means every offline gate passed, 1 means at least one blocked or could not finish, and 2 indicates invalid arguments. JSON includes `mode`, `blocked`, `live_required` and named `gates` with status, summary and metrics. The plan only prints instructions, optionally as JSON. Offline success still requires live evidence and publication approval.

## Reading the gates

| Gate | Required evidence |
| --- | --- |
| plan | [Tracker](../tachyon/tracker.py) validates 18 epics, 13,536 hours, 11 ships, 239 objects, 4,825 resources and 105 coverage rows. See [actual outcomes](../plan/coverage.csv). |
| studies | 142 bundled specs with near and far GLB headers and 3840 × 2160 reviews. For full packet round trips run `python -m tools.glide.registry audit` with a C++ compiler. |
| plates | PNG headers for 11 cockpits and nine rooms, each at 2880 × 2160 and 3840 × 2160. Check rendering separately. |
| ui | 54 signatures, zero unexpected tile collisions and at least 7:1 normal and highlighted CRT contrast. Two shared center tiles are intentional. |
| register, campaign | [Reconcile](register-reconciliation.md) 239 labels and validate 93 JOB records against the [checkpoint ledger](campaign-checkpoints.md). Offers and endings need playthroughs. |
| privacy | Zero tracked-file findings. A missing count means incomplete inspection. Run `python -m tools.studio.scrub audit` privately for details. |
| runtime_manifest, source_manifest | Both E18.2 inventories must build. Only source includes editable Blender files. Counts overlap with privacy and each other. Inspect allowlist failures and untracked files using the [manifest procedure](register-reconciliation.md#e182-package-check). |
| roundtrip | Synthetic install, update, disable, re-enable, verify and uninstall must restore all five files byte for byte, including the original driver, configuration and save. |

## Live RTX 3090 run

Complete [viewer setup](play.md) and [GPU setup](gpu.md). Use an authorized reference installation, a disposable pilot and unused session names. Confirm the centered viewer and wide trial use the intended renderer digest. A promoted viewer build may differ from the current build. Execute the printed plan one section at a time. Stop on errors.

1. Confirm the baseline and D3D12 device. Capture a retail control first. In `verify-sol`, follow the [flight protocol](flight-test.md) in the Orion. Close only the viewer at a stable berth for the E17 on/off/off/on timing block. Reconnect for F1 and F2, pause before disconnecting and use new labels for each series. Log median, P95, P99, worst interval, memory and active-flight cadence under the [timing protocol](../plan/performance.md). Repeat dense combat, focus, docking, reset and [second-device tests](device-coverage.md).
2. Fly through quarantine and Neptune into exile. Confirm Alpha, quit through the title and check the latest pilot checkpoint before restoring it in `verify-alpha`. Compare Mako trim, exterior, tiny zoom levels, balance and reload. Quit cleanly before the next trial.
3. Restore that same parent in `verify-wide`. Inspect room edges, cockpit, HUD, aim, cursor and both flight edges. The [wide trial](widescreen-plan.md) can fall back to centered flight. Record actual drawable width and additional world content before claiming native wide flight.
4. Set `PFF` to the private archive filename and `BEFORE`, `TOGGLE_OFF`, `RELOADED`, `RETAIL_RELOADED` and `CLEAN_RELOADED` to closed profile directories. Follow [E16](campaign-checkpoints.md) through both factions and endings. Investigate every difference against repeated retail runs. Record multiplayer separately, including unavailable services. Keep raw evidence private.

## Disposable Steam rollback

Close the game and isolate sync. Back up a clean disposable installation and profile, record file hashes and test save readability. Set `GAME_DIR` to this copy and `ADDON_DIR` to a trusted flat driver and pack folder outside it. Keep the project inventories separate.

~~~powershell
python -m tachyon scan --game "$env:GAME_DIR" --check
python -m tools.release.installer status --game-dir "$env:GAME_DIR"
~~~

Require a matching baseline and absent status. Follow the [E18.3 command sequence](release-checklist.md#e183--disposable-install-and-rollback), including an update with a second trusted build and verification after each change. Stop on mismatches and preserve recovery files. After uninstall require absent status, repeat the scan, compare every file with the backup and cold-start the same save without the add-on. Record revision, hashes, exceptions and retest results privately. Complete [permissions and authorization](release-checklist.md) before distribution.

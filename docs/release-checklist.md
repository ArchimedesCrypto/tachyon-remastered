# Release checklist

Track the [E18 gates](../plan/epics.md#e18) against a specific commit. Release is blocked pending cleanup, permissions and live rollback evidence.

## E18.1 — Provenance and privacy

- [ ] Record the author, source, license, approval and credits for every component. Review trademarks, distribution terms and redistributable dependencies. Keep retail media, saves, profiles and captures private.
- [ ] Run the [scanner](../tools/studio/scrub.py) from the repository root with Python 3.12, Git, the Python zstandard package and Blender 3.3.1. Set BLENDER_EXE if needed. Audit reads the working copies of all tracked files. A finding exits nonzero. A failed scan also blocks release.

~~~powershell
python -m tools.studio.scrub audit
~~~

### Audit of master at 979c52005f4b2e281a8430aa5342a8fd4d26cbc5

The committed snapshot had **95 user-path findings in 820 tracked files**. There were zero retail paths, tracked retail binaries, private directory entries, unpacked textures or linked libraries. The fixed pilot home in the lab container and its session definition is a runtime constant excluded from personal path checks.

| Location under assets/studies | Affected files |
| --- | --- |
| Editable sources | 73 of 76 Blender files. Every source.blend except the three under mace/r01/cabin, phoenix/r01/cabin and warhammer/r01/cabin |
| briefings/r01 | 11 PNGs named blockade, combat, convoy, europa, hospital, hub, letzer, mines, rescue, security and span |
| rooms/r01 | 7 PNGs named alpha, bora, bora_dispatch, europa, galspan, galspan_dispatch and quarantine |
| rooms/r01/wide | 4 PNGs named alpha, bora, europa and galspan |

- [ ] After the art branches merge, rerun the audit and clean only reviewed, trusted sources. Follow the [art workflow](art-workflow.md). First try a disposable copy. Each clean replaces one file after compression, a byte scan and a second Blender inspection. Check packed textures and renders before accepting changes. Review external image provenance before packing. Resolve linked libraries manually.
- [ ] Re-export the affected PNGs without private metadata and compare decoded pixels. The Blender cleaner only handles editable sources. Repeat the audit until clean. Review earlier history separately before publication.

~~~powershell
Copy-Item assets/studies/kite/r01/source.blend ./review-copy.blend
python -m tools.studio.scrub clean ./review-copy.blend
~~~

## E18.2 — Package and edition

- [ ] Start with an empty staging folder outside the game. Supply a trusted build of Glide2x.dll and only approved Lab packs from the [component list](../tools/lab/revisions.py). Exclude original game files, configuration, logs and build intermediates. The optional tachyon-remastered.manifest.json contains a single files object mapping each exact component filename to its lowercase SHA-256. Check the release hashes independently. A local checksum file cannot authenticate a publisher.
- [ ] Confirm Steam build 19321 using the TACHYON.PFF hash in the [baseline](../data/baseline.json). The [installer](../tools/release/installer.py) refuses unmanaged pack collisions and unexpected package entries. The install manifest records component hashes, the original driver hash if present, and a snapshot of retail modules, banks, archives and loose resource types. Verify compares these against installation time. Save and configuration checks remain separate.

## E18.3 — Disposable install and rollback

- [ ] Close the game, back up the disposable profile and record original file hashes and save readability. Set GAME_DIR to the disposable installation and ADDON_DIR to the flat build folder. Run from the project root. Repeat install with a new source for an update. Verify after each change.

~~~powershell
python -m tools.release.installer status --game-dir "$env:GAME_DIR"
python -m tools.release.installer install --game-dir "$env:GAME_DIR" --source "$env:ADDON_DIR"
python -m tools.release.installer verify --game-dir "$env:GAME_DIR"
python -m tools.release.installer disable --game-dir "$env:GAME_DIR"
python -m tools.release.installer verify --game-dir "$env:GAME_DIR"
python -m tools.release.installer install --game-dir "$env:GAME_DIR"
python -m tools.release.installer uninstall --game-dir "$env:GAME_DIR"
python -m tools.release.installer status --game-dir "$env:GAME_DIR"
~~~

- [ ] Disable retains packs and restores the original driver or removes the active DLL if originally absent. Install without a source re-enables it. Uninstall should return status absent. Compare the original directory and load the same save afterward.
- [ ] Exercise corrupt input and interrupted writes using the [synthetic tests](../tests/test_installer.py). Ordinary replacement failures trigger rollback. After a crash or failed recovery, preserve the manifest, original driver backup, lock and staging files. Compare hashes with the independent backup before manual recovery. Stop on any checksum mismatch.

## E18.4 — Authorization

- [ ] Obtain publication approval and passing [E16](../plan/epics.md#e16) and [E17](../plan/epics.md#e17) evidence. Include supported build IDs, credits, permissions, setup, troubleshooting, known limitations, rollback instructions and regression results. Repeat the gates for every release.

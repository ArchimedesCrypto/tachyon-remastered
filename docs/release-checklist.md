# Release checklist

Track the [E18 gates](../plan/epics.md#e18) against a specific commit. Release is blocked pending permissions and live rollback evidence.

## E18.1 — Provenance and privacy

- [ ] Record the author, source, license, approval and credits for every component. Review trademarks, distribution terms and redistributable dependencies. Keep retail media, saves, profiles and captures private.
- [x] Run the [scanner](../tools/studio/scrub.py) from the repository root with Python 3.12, Git, the Python zstandard package and Blender 3.3.1. Set BLENDER_EXE if needed. Audit reads the working copies of all tracked files. A finding exits nonzero. A failed scan also blocks release.

~~~powershell
python -m tools.studio.scrub audit
~~~

### E18.1 privacy audit completed

Starting from `4f5354c1`, the scan found 104 matches. We cleaned **73 Blender sources** and **28 PNGs** (11 briefings, 2 cinematic stills, 7 standard rooms and 8 wide rooms). Three tests now construct their path examples from components. The scanner rules are unchanged.

- [x] Blender 3.3.1 reopened all 85 sources without linked libraries or unpacked textures. The 73 cleaned files retained their object transforms, mesh geometry, UVs, material assignments, material node inventories and all 653 packed texture hashes.
- [x] The PNG cleaner removed only `tEXt`, `zTXt` and `iTXt` chunks. Pillow confirmed identical modes, sizes and decoded pixel bytes for every cleaned image.
- [ ] Repeat the audit after integration. The standalone Wave 12–14 inventory branch scanned 1,575 tracked files, including 85 Blender files, and flagged one retail path in the [media runtime test](../tests/test_media_runtime.py). Require zero findings before release.
- [ ] Review earlier history separately before publication. Recheck each release after merging new art.

Follow the [art workflow](art-workflow.md) and try a disposable copy first. Only clean trusted sources. Review external image provenance before packing and resolve linked libraries manually. PNG cleaning requires Pillow. Each file is replaced only after validation.

~~~powershell
Copy-Item assets/studies/kite/r01/source.blend ./review-copy.blend
python -m tools.studio.scrub clean ./review-copy.blend
~~~

## E18.2 — Package and edition

- [x] Both [manifest](../tools/release/manifest.py) modes passed with zero findings in `python -m tools.lab.acceptance --offline`. The separate privacy gate blocked one of ten checks before integration. Totals cover working-tree bytes including this checklist.
- [x] Reconcile all 749 study PNGs. [Wave 12–14 coverage](image-ownership.md#wave-1214-coverage) includes 125/125 comm portraits, 22/22 wingmen, 35/35 cargo icons, 117/117 TNS News illustrations, eight Jake and related images and 88 faithful Job Board briefings (11 core and 77 extended). Live verification remains open.

| Command | Files | Bytes |
| --- | ---: | ---: |
| `python -m tools.release.manifest` | 1,383 | 2,946,847,118 |
| `python -m tools.release.manifest --include-sources` | 1,468 | 3,765,904,822 |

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

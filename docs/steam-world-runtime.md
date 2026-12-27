# Steam renderer playtest

Build locally with `python -m tools.glide build --steam`. Add `--fetch` on a first build if the pinned OpenGLide sources are absent. Use the printed **Steam package** directory as a unit. The build validates one file at a time and writes a checksum manifest under `.local/glide`. It never installs into Steam.

With the game closed, set `$package` to the printed directory in PowerShell. The following commands target Steam build 19321.

```powershell
$game = python -c "from tachyon.inventory import locate; print(locate())"
python -m tools.release.installer install --game-dir $game --source $package
python -m tools.release.installer verify --game-dir $game
```

Use the game's Glide renderer. The package requests the 2880 × 2160 mode and includes the widescreen flag for compatible 3840 × 2160 displays. The installer refuses unmanaged files in its reserved names. Keep any existing custom OpenGLide settings safe. To revert after quitting, run `python -m tools.release.installer uninstall --game-dir $game`. The installer verifies managed files before restoring the previous DLL. It leaves pilot files alone.

## What the driver can identify

The [crosswalk](../tools/glide/world_packs.py) assigns 85 retail sources to 89 world studies. The 11 flyable exteriors have their own existing registration paths. The game submits triangles, texture keys and depth values to Glide. These draws convey no mission object name.

| Default exterior | Optional study | Reason |
| --- | --- | --- |
| GalSpan carrier | `zeus_carrier` | Both definitions use GALCARRI.OCF |
| Pirate Manta | `manta_fighter` | Both studies use MANTA.PAK |
| Light freighter | `tern` | Tern is an optional freighter design without a dedicated retail identifier |
| Poseidon | `claw_fighter` | CLAW.PAK is already the flyable Poseidon |

Set `TACHYON_WORLD_VARIANT` to one optional study in the game process environment before launch. This affects every matching exterior. Unset it for the default. The generic goods and medical cargo definitions both reference CRATE5.PAK, so both receive the medical study. CRATE6.PAK gets the generic crate. The asteroid and junk entries select representative packages, not every size or fragment. The Bora frigate and Valiant share a kit. The gun platform, Redship casino, colony and singularity array also reuse materials. Shared keys narrow a set of possible owners. The driver uses face count and measured span to resolve remaining candidates and retains stock when the result is ambiguous.

Regenerate the compact measurements using `python -m tools.glide.world_packs` with the local retail installation available. The generator reads the archive without writing retail images or meshes. It emits index hashes, ownership masks, packet units, bounds and sparse rounded distance and centroid fingerprints. The automatic effect table excludes the existing 2D and flyable keys. Set `TACHYON_VFX=0` to disable the four new effect passes.

## Verification limits

The WGL test projects local high-detail retail faces at an oblique angle, groups them by material, and sends them through the x86 placement bridge in memory. It verifies selection, GPU submission, depth readback, stock restoration, cache eviction and reloading. The effect checks exercise the four shader branches with controlled additive draws. They do not replay a saved game.

The driver looks for contiguous opaque draws in the logical 640 × 480 scene. Clipping, different LODs, palette remaps, interleaved transparent draws or an unexpected camera may prevent recognition. Four consistent landmarks recover a rigid pose. Symmetric structures such as the gates and some partially observed models use a uniform fit to the observed envelope, which cannot recover arbitrary roll. Check those orientations and docking clearances during play. No gameplay, collisions or mission scripts are changed.

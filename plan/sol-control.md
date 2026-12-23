# Sol opening flight · 2026-12-23 UTC

**Control passed for the opening ship.** Both fresh pilots reached controllable flight. The hangar and equipment view identified the Orion. The automated operator used the original single-player controls in a [disposable lab](../docs/compatibility-lab.md). No replacement was active. These checks cover the first row of [the test ledger](coverage.csv). Further work on [E02](epics.md#e02) is required.

## Conditions

- Steam 19321, title version `1.00.00.36r`. The reference installation passed `python -m tachyon scan --check` before and after testing. There were 212 selected file mounts, each read-only. Xvfb, Wine 10.0, Debian 13.8 on x86-64, virtual mouse and keyboard. No Steam client or network in either container.
- Each run created a fresh slot 1 pilot named `pilot`. The test used Job Board → Instructor Training (AGT, payment 700) → Hangar → Configure Ship → Launch. There were 6,000 credits, a Glint light laser and no secondary weapon selected in flight. No loadout changes. The opening launch animation finished before the flight checks.
- The two 640 × 480 displays were 4:3. Both runs used `RES=0`. The null audio device precludes listening or certifying audio timing. Neither test measured native GPU performance, internal render targets or widescreen behavior.
- The runs, setup and initial failed configurations took about ten minutes of elapsed test time. This is a machine check, with no human art review.

| Run ID | Graphics evidence | Results and private capture labels |
| --- | --- | --- |
| SOL-SW16 | `USE_HARDWARE=0`, X depth 16, DirectDraw loaded, no game acceleration module loaded during flight | `instructor-accepted`, `loadout`, `sol-flight`, `sol-f2`, `sol-orbit`, `sol-f1`, `sol-f1-alt`. Some station regions and the menu background were black. |
| SOL-D3D24 | `USE_HARDWARE=1`, `HW_TYPE=2`, X depth 24. Wine recorded a 640 × 480 32-bit DirectDraw mode request. `hw_d3d.dll` stayed loaded through flight with WineD3D and Mesa llvmpipe | `hangar`, `loadout`, `sol-cockpit`, `sol-f2`, `sol-f2-zoom`, `f1-hud`. The station background drew in full. Use this path as the first comparison. |
| Initial failures | 1280 × 960 depth 24 in both paths, and Direct3D at 640 × 480 depth 16 | Black frames and display change errors. The module unloaded in the first Direct3D run. These attempts provide no flight evidence. |

## Flight protocol

A and B showed functional camera switching on both paths. F1 removed cockpit trim while retaining target, speed, radar and shield information. F2 displayed the ship externally and responded to orbit controls. Neither an exact zoom range nor a detail threshold was measured. C through F remain open. G was limited to destroying the sessions, checking that the containers were removed and repeating the baseline scan. A return from an enabled add-on is a separate test.

The in-flight view reported the training objective and 100 thrust. The two virtual desktops each generated their own saves including a 24,092-byte pilot file. The host's user files were never mounted. No test profile was imported or retained. Captures are in ignored local folders `ttf-lab-sw16` and `ttf-lab-d3d24`.

**Decision remains investigate.** The observed player nameplate, HUD and outline do not establish which packaged resources were loaded. Test one original marker at a time. Establish lookup behavior and cold-start restoration before attempting any visible 3D substitution. No native Windows, Glide, audio, collision or campaign parity conclusion follows from these runs.

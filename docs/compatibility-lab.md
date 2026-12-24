# Disposable flight lab

Use an installed, licensed Steam copy of Tachyon on the same machine as Docker Desktop. The lab starts the game's own `space.exe` under 32-bit Wine in an offline Linux container. It is a way to repeat visual checks without sending input to the Windows desktop. Keep the resulting captures private. [First control runs](../plan/sol-control.md) record what this setup can verify.

## Create a fresh desktop

From the repository root, with Docker using a local Linux engine, run the following. The build installs Debian packages and needs an internet connection. Only the Dockerfile is in its build context.

```powershell
python -m tachyon scan --check
docker build -t tachyon-lab:wine32 tools/lab
python -m tools.lab --session sol start
python -m tools.lab --session sol launch
python -m tools.lab --session sol info
python -m tools.lab --session sol snap menu
```

The startup scan must match the measured reference. `start --game PATH` selects a non-default location. `start --software` selects the original software renderer. Both use a 640 × 480 display. Presets 1 and 2 are experimental and can give a black screen. Use preset 0. The game may still be loading when `launch` returns. Use a fresh capture label if you take another look.

To run the 3dfx control, [build OpenGLide](glide.md) and use `start --glide`. The optional `start --glide --uhd` experiment centers a 2880 × 2160 view on a 3840 × 2160 desktop. The [flight observations](../plan/glide-control.md) cover why the input window must stay at 640 × 480. The lab checks the library load, renderer log and window geometry at startup. Rebuild the renderer if the project sources change.

Docker sees only individual [read-only bind mounts](https://docs.docker.com/engine/storage/bind-mounts/#use-a-read-only-bind-mount) from the installation. The selection includes runtime components and the registered loose resources. The lab checks the image name, user, isolation flags and complete mount list on startup. The test desktop has no network adapter to the outside, host display, host input device, Steam profile, personal settings, cloud sync or personal saves. A new configuration, Wine prefix and all test saves live in this container. The ALSA null device discards sound. Audio quality, native Windows support and multiplayer remain untested. See [frame measurements](../plan/performance.md) for the optional GPU desktop and its limitations.

## Reopen a temporary pilot

Use the game menus to return to the title screen and select Exit. Wait for Wine to finish. Keep the same session name throughout. In a study session, use `art off` before restarting to check the original appearance with the same pilot. Omit both art commands for a plain control.

```powershell
python -m tools.lab --session sol art off
python -m tools.lab --session sol relaunch
python -m tools.lab --session sol info
python -m tools.lab --session sol snap reopened
python -m tools.lab --session sol art on
```

After the title loads, use Single Player, the existing slot and Play. Check `info` and the resulting appearance before re-enabling the study. The temporary profile, game configuration and art switch survive a client restart. The lab requires the first launch marker, the previous log, a released launch lock and an idle Wine server. It checks for a fresh renderer log on every Glide start. It never terminates a client for a restart. If the previous game is still exiting, wait for it and retry. Only use `stop` when you are finished with the profile. It discards the entire test desktop.

### Recheck the same pilot on a newer renderer

Quit from the title and leave the Glide desktop running. Rebuild on the host, then explicitly select the new driver for the next run.

```powershell
python -m tools.glide build
python -m tools.lab --session sol relaunch --refresh-driver
python -m tools.lab --session sol info
```

The lab validates the build before requesting its launch lock. After Wine exits, it writes a temporary file inside the existing Glide desktop, verifies the byte digest and replaces the lab's graphics driver in one rename. The driver digest is printed before launch. An active game, missing driver, stale build or failed transfer stops the update. The pilot, configuration, art switch and staged model and image packs stay in place.

For an existing Kite pilot, `python -m tools.lab --session sol relaunch --refresh-art` updates the renderer and all artwork together. Supply the actual desktop name. All inputs must pass their local checks. The lab verifies the transfer before unpacking, rejects symlinks at destination names and rolls back file moves if installation fails. The final game launch is a separate step. An application crash after the upgrade will not roll back a successful transfer. Run `python -m tests.verify_refresh` to check the installer against synthetic files in throwaway offline containers without a game mount.

## Repeat the opening

Run one action at a time after checking the previous screen. All coordinates refer to the 640 × 480 input area, including in the UHD test. A fresh first slot allows a new test pilot.

```powershell
function Invoke-TachyonLab { python -m tools.lab --session sol @args }
Invoke-TachyonLab click 325 209
Invoke-TachyonLab click 300 65
foreach ($keyName in 'p','i','l','o','t','Return') { Invoke-TachyonLab key $keyName }
Invoke-TachyonLab click 238 365
```

Wait for the opening sequence, press Escape once and let the control room finish drawing. Choose Job Board, click the instructor's portrait and accept the job. Selecting the text next to the portrait did not enable the button in the software run.

```powershell
Invoke-TachyonLab key Escape
Invoke-TachyonLab snap control-room
Invoke-TachyonLab click 581 19
Invoke-TachyonLab click 396 105
Invoke-TachyonLab click 160 400
Invoke-TachyonLab snap hangar
Invoke-TachyonLab click 65 439
Invoke-TachyonLab snap loadout
Invoke-TachyonLab click 564 371
```

Wait for the reticle and objective text. The launch movie already shows the ship from outside. A successful F2 test requires camera control **after** the movie.

```powershell
Invoke-TachyonLab snap cockpit
Invoke-TachyonLab key F2
Invoke-TachyonLab snap exterior
Invoke-TachyonLab key Delete --hold 680
Invoke-TachyonLab key Home --hold 200
Invoke-TachyonLab snap orbit
Invoke-TachyonLab key F1
Invoke-TachyonLab key F1
Invoke-TachyonLab snap hud-only
```

## Maneuver inside the virtual display

In flight, the mouse recenters after each input. Use relative travel for small adjustments. For example, `python -m tools.lab --session sol look -5 0` turns slightly left. `python -m tools.lab --session sol look 40 0 --steps 4` makes a wider turn to the right. The step size uses the game's logical input coordinates even at 2160p. Step count is limited to 60 and each step allows 120 ms for the next input poll. Use `snap` after movement settles. These commands run only in the selected local test desktop.

For the opening training flight use `key F12` to check the bindings, Up and Down to change pages and Escape to return. In this profile A engaged autopilot with a plotted route. BackSpace requested maximum throttle and 0 requested a stop. Allow for deceleration. Period cycled training targets, Return selected the object in the crosshairs and `key space --hold 1200` fired a burst. The simulation continues while a capture or survey runs. Pause before inspecting a changing situation where necessary.

## Check a loose image

Choose a new session and insert one `plate` operation between `start` and `launch`. This stages an original [indexed PCX test pattern](https://www.fileformat.info/format/pcx/egff.htm) inside the container. The command accepts a fixed slot, refuses to overwrite files and refuses a second plate or staging after launch. The slot names are hypotheses. See the [comparison results](../plan/plate-tests.md) for what actually appeared.

```powershell
python -m tools.lab --session pilot-a start
python -m tools.lab --session pilot-a plate loadout-a
python -m tools.lab --session pilot-a launch
```

Use the same route with `pilot-a` in place of `sol`. To visit the shipyard from Configure Ship, select Hangar at (562, 409), then Shipyard at (322, 439). To compare the live shield indicator, launch directly from Configure Ship and wait for the cockpit.

## Discard the run

```powershell
python -m tools.lab --session sol stop
python -m tachyon scan --check
```

Stop removes the named container and its private profile. A repeat starts with an empty pilot list. PNGs in `.local/lab/ttf-lab-sol/` remain available locally. The lab refuses to overwrite an existing capture. Use another session name or new labels to repeat. The installed files are never copied into a Docker image. The local tools image is reusable.

A black screen is a failed run. Check `info` for a display error and try a fresh session with preset 0. Read both load and unload events. Enumeration alone can load a renderer briefly, and even a working Wine Direct3D session on this machine uses the CPU through Mesa llvmpipe.

# Fly the local study

On a Windows machine with the optional [GPU image](gpu.md), use `.\Play-Tachyon.cmd --gpu --session pilot-gpu` for a separate accelerated session.

Double-click **[Play-Tachyon.cmd](../Play-Tachyon.cmd)** on the prepared Windows machine with Docker Desktop running. This opens the installed Steam game in a window with a separate pilot history named `play`. Start Single Player, select a slot and accept Instructor Training. The [flight notes](../plan/sol-training.md) cover the return to the buoy and docking.

The game renders a 2880 × 2160 view at 4:3. The viewer fits it into the current window with no stretch. On a 3840 × 2160 display the full-height image leaves 480 pixels on each side. The lab uses a software GPU and JPEG presentation. Some views can be slow. The viewer does not expose a network service.

| Action | Control |
| --- | --- |
| Menus | Move and click inside the picture |
| Steer in flight | **Ctrl+M** captures the mouse. Press again before using the menus. Leaving the window releases steering and held controls. |
| Switch the art | **Ctrl+R** requests the original or the study for the next frame |
| Borderless desktop size | **Ctrl+Enter** switches back and forth and releases steering |
| Game controls | F1 cockpit, F2 exterior, F12 bindings, A autopilot, 0 stop, Pause to pause |
| Close the viewer | The window's close button disconnects. The game keeps running. Pause first if in flight. |
| Quit and retain the pilot | Exit Game at base, then Exit on the title screen. Wait for the launcher to finish writing the local checkpoint. |

The same command reconnects to the desktop or starts the client again if it exited cleanly. After a normal game exit the launcher keeps the game's own saves and slot profiles together in `.local/pilots/ttf-lab-play`. If Docker removes the desktop, the next launch restores the most recent checkpoint into its empty replacement. Steam saves are never imported or changed. A crash, a forced stop or closing the viewer alone can leave the latest progress in the running desktop. **Always exit from the title screen before shutting down Docker.** This does not add a mid-mission save.

For a smaller, faster control, use the second command below with its own history.

```powershell
.\Play-Tachyon.cmd --volume 25
.\.local\play\Scripts\python.exe -m tools.play --session small
```

Use `--original` or `--kite` to select the initial look explicitly. `--volume 0` leaves the game running without viewer audio. For a transfer test with no visible window or speaker output, use `--probe 10`. A test still starts or resumes a live pilot. Do not leave a pilot in combat while checking playback. Probes skip automatic checkpoints. Use `--temporary --session trial` with an unused name for a disposable pilot.

### Inspect or recover a checkpoint

List the private history with `python -m tools.lab --session play history`. If the game has exited and its desktop still exists, `python -m tools.lab --session play checkpoint` records the current slots again. Identical files reuse the latest checkpoint. Keep the project’s private `.local/pilots` folder when moving a checkout. It is ignored by Git.

To try an older checkpoint without touching the current pilot, choose an unused desktop name and a number from the history. This example opens checkpoint 1 in a separate viewer.

```powershell
python -m tools.lab --session recovery start --viewer --glide --uhd --shape kite --study enamel
python -m tools.lab --session recovery restore --from-session play --number 1
.\Play-Tachyon.cmd --session recovery
```

A restore checks the entire package before placing files. It requires a new desktop with empty slots and refuses to replace existing pilots. If verification fails, keep the original desktop and select a different checkpoint for recovery. Profiles contain local pilot names and progress. Keep them private.

### Update the art for an existing pilot

At base, choose Exit Game, then Exit from the title. Leave Docker running. Wait for the game to finish closing. From the project root, run the following command for the default desktop. Add `--session NAME` if you originally chose another name.

```powershell
.\Play-Tachyon.cmd --refresh-art
```

This updates the renderer, ship, art, cabin and world maps together. It preserves the pilot, resolution and art switch on the current desktop. For only the renderer, use `--refresh-driver` instead. A normal launch retains the staged art. A busy desktop refuses either update. See the [restart and rollback checks](../plan/sol-training.md#complete-visual-refresh).

After confirming a checkpoint, the following explicit stop discards **only** the named desktop. It leaves local checkpoints in place. Any uncheckpointed changes in the desktop will be lost. There is no uninstall operation in the game directory.

```powershell
python -m tools.lab --session play stop
```

## First-time setup on a fresh checkout

Use a licensed, locally installed copy matching the [reference build](baseline.md), Python 3.11 or 3.12, the x86 Visual Studio C++ tools and a local Docker Desktop Linux engine. The build needs internet access for open-source dependencies. It sends no game files to the Docker builds. Run these commands from the project root.

```powershell
python -m tachyon scan --check
python -m venv .local/play
.\.local\play\Scripts\python.exe -m pip install --only-binary=:all: -r tools/play/requirements.txt
.\.local\play\Scripts\python.exe -m tools.glide build --fetch
.\.local\play\Scripts\python.exe -m tools.glide promote
docker build -t tachyon-lab:wine32 tools/lab
docker build -t tachyon-lab:viewer tools/play
.\Play-Tachyon.cmd
```

Developers can run `python -m tools.glide promote` after testing a renderer to pin it for new viewer sessions and explicit driver refreshes. This keeps the playable version available during edits. The viewer checks the pinned files against the original build record and an archived copy of the project's renderer sources. With no pin, the viewer checks the current build against the working tree. Non-interactive lab sessions always require the current sources.

The [modeled cabin](../plan/instruments.md#modeled-forward-cabin) and [new worlds](../plan/world-tests.md) are staged with a fresh pilot or a complete art refresh. F1 toggles the physical frame. The flight instruments can remain visible when the frame is hidden.

The standard [lab](compatibility-lab.md) remains silent. Its optional viewer image adds a private PulseAudio sink and a display adapter for Xvfb inside the same unprivileged desktop. The viewer reads that sink's playback monitor through the local Docker connection. No microphone, system audio recording, host display capture, host input device mapping or writable Steam mount is requested. Input events originate in the SDL window. The viewer keeps recent frames and stereo samples in memory. It does not write recordings.

See the [test log](../plan/viewer-tests.md) for current measurements. Human checks of voice synchronization, speaker quality, window focus and control feel are still needed. Keep the original game installed. The project supplies only the experimental display path and independently authored visuals.

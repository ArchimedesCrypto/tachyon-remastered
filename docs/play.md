# Fly the local study

Double-click **[Play-Tachyon.cmd](../Play-Tachyon.cmd)** on the prepared Windows machine with Docker Desktop running. This opens the installed Steam game in a window. It uses the named `play` desktop and a temporary pilot. Start Single Player, select a slot and accept Instructor Training. The [flight notes](../plan/sol-training.md) cover the return to the buoy and docking.

The game renders a 2880 × 2160 view at 4:3. The viewer fits it into the current window with no stretch. On a 3840 × 2160 display the full-height image leaves 480 pixels on each side. The lab uses a software GPU and JPEG presentation. Some views can be slow. The viewer does not expose a network service.

| Action | Control |
| --- | --- |
| Menus | Move and click inside the picture |
| Steer in flight | **Ctrl+M** captures the mouse. Press again before using the menus. Leaving the window releases steering and held controls. |
| Switch the art | **Ctrl+R** requests the original or the study for the next frame |
| Borderless desktop size | **Ctrl+Enter** switches back and forth and releases steering |
| Game controls | F1 cockpit, F2 exterior, F12 bindings, A autopilot, 0 stop, Pause to pause |
| Close the viewer | The window's close button disconnects. The game keeps running. Pause first if in flight. |
| Quit the game | Exit Game at base, then Exit on the title screen. The viewer closes after the game. |

The same command reconnects to the temporary desktop or starts the client again if it exited cleanly. Closing the game does not copy your test pilot into Steam. **Stopping the disposable container discards the pilot.** This is a visual trial. Keep personal saves out of it. For a smaller, faster control, use the second command below with its own pilot.

```powershell
.\Play-Tachyon.cmd --volume 25
.\.local\play\Scripts\python.exe -m tools.play --session small
```

Use `--original` or `--kite` to select the initial look explicitly. `--volume 0` leaves the game running without viewer audio. For a transfer test with no visible window or speaker output, use `--probe 10`. A test still starts or resumes a live pilot. Do not leave a pilot in combat while checking playback.

### Update the art for an existing pilot

At base, choose Exit Game, then Exit from the title. Leave Docker running. Wait for the game to finish closing. From the project root, run the following command for the default desktop. Add `--session NAME` if you originally chose another name.

```powershell
.\Play-Tachyon.cmd --refresh-art
```

This updates the renderer, ship, art, cabin and world maps together. It preserves the temporary pilot, resolution and art switch. For only the renderer, use `--refresh-driver` instead. A normal launch retains the staged art. A busy desktop refuses either update. See the [restart and rollback checks](../plan/sol-training.md#complete-visual-refresh).

When finished with a pilot, the following explicit stop discards **only** the named desktop. Repeat with `small` if used. There is no uninstall operation in the game directory.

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

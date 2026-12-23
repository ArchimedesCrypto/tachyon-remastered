# Optional 32-bit OpenGL through WSL

On the test machine, the 4K hangar ran at about 26 rendered frames per second on the RTX 3090. The [software test](#measurement) measured about 11 in the same view. Use the GPU option with its own session on a supported Windows machine. The existing software desktop remains available.

## Start a separate pilot

1. Complete the [local player setup](play.md#first-time-setup-on-a-fresh-checkout). Docker Desktop must use the local Linux engine on WSL 2. Keep the project folder and the licensed installation available locally. Build the optional image and validate it from the project root.

   ```powershell
   docker build -f tools/lab/Dockerfile.gpu -t tachyon-lab:gpu11 tools/lab
   python -m tools.lab.gpu
   ```

2. The [x86 probe](../tools/lab_gpu_probe.cpp) draws a triangle and reads the center and background in hidden contexts. The first result uses Windows. The second must report `D3D12 (` and a device name. The test needs x86 Visual Studio Build Tools, uses a temporary container and reads no game inputs. A missing device, missing libraries or failed check leaves the software setup available.
3. Use the GPU image for a new player desktop.

   ```powershell
   .\Play-Tachyon.cmd --gpu --session pilot-gpu
   ```

4. Use this same name to reconnect. `Ctrl+M` toggles steering, `Ctrl+R` switches the visual study, and `Ctrl+Enter` changes the window. Exit through the game title screen to retain a local pilot checkpoint. An active desktop keeps its original device, resolution and game files across a reconnect.

### What the GPU option changes

The [optional Dockerfile](../tools/lab/Dockerfile.gpu) builds on the local viewer, installs WineHQ stable 11.0 inside the image, and selects its new WoW64 mode for 32-bit clients. It uses the 64-bit Linux OpenGL stack. The old Wine 10 setup could reach D3D12 from a 64-bit system utility, while its 32-bit test failed to create a GL context. A successful 64-bit test alone is insufficient.

The [WSL graphics path](https://devblogs.microsoft.com/commandline/wslg-architecture/) runs the Mesa D3D12 driver through the virtual graphics device. Only the opt-in image requests `/dev/dxg` with read and write access, and read-only mounts of `/usr/lib/wsl/lib` and `/usr/lib/wsl/drivers`. It prefers NVIDIA. Windows display and input remain separate. The private desktop retains Xvfb, the offline network setting and individual read-only game mounts. No system Wine install or change to the retail folder is needed. The GPU has access to host video memory and compute resources. A device reset or competing GPU work could affect playback.

## Measurement

At Europa after three paid jobs, leave the camera moving in Hangar. Both runs used the same Kite mesh and a centered 2880 × 2160 viewport on a 3840 × 2160 Xvfb desktop with the viewer disconnected. Observe the placement counter in the driver's local log from the container's uptime clock. Ignore the first partial sample. This is an average across groups of 120 presentation calls. The times are approximate because of polling and logging intervals.

| Run | Renderer | Intervals | Elapsed | Mean rate |
| --- | --- | ---: | ---: | ---: |
| `yard-b` | Wine 10, Mesa llvmpipe, four threads | 960–1,320 | 31.63 s | 11.38 fps |
| `rtx-a` | Wine 11, Mesa D3D12, RTX 3090 | 1,560–2,520 | 37.21 s | 25.80 fps |

The x86 probe reported OpenGL 4.6 on NVIDIA 621.24 and 4.3 compatibility through Mesa 25.0.7. The second game run also confirmed D3D12 in the 32-bit driver's own renderer log. Between the trials, the contact shadow accepted smaller projected sizes and two new impact passes were added. The rates compare entire configurations. They cannot isolate the effect of the GPU alone. They do not measure viewer delivery, input lag, simulation timing, high-percentile frame times or worst-case combat.

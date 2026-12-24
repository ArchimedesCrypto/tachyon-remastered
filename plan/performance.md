# Live frame timing

The optional [driver measurement](../tools/glide/cadence.cpp) times consecutive draw completions immediately before presentation. It uses the Windows performance counter. Between two readings there is one buffer swap, the game's next frame, driver submissions and any scheduling delay. This measures frame delivery in this particular desktop. It does not isolate GPU time, display latency, or simulation ticks. No frame cap, sleep, graphics fence or change in the game's clock is introduced.

## Record a run

Use a freshly built offline lab with `--glide --survey` and a private test pilot. For a study comparison also enable the appropriate visual packs. Close other active test flights first. Wait for startup, shader compilation and camera movement to settle. Example commands for a desktop named `bench` follow.

```powershell
python -m tools.lab --session bench art on
python -m tools.lab --session bench timing berth-1-on --frames 360
python -m tools.lab --session bench art off
python -m tools.lab --session bench timing berth-2-off --frames 360
python -m tools.lab --session bench timing berth-3-off --frames 360
python -m tools.lab --session bench art on
python -m tools.lab --session bench timing berth-4-on --frames 360
```

- Keep the game in an identical scene. For a cockpit comparison pause in game, leaving the renderer active. For a moving camera or battle record the starting checkpoint, route and controls. Do not count paused repetitions as flight coverage.
- The command accepts 30–3,600 intervals and writes the validated ticks and summary to a new private `.cadence.json` file. A fresh token distinguishes each response. A renderer reset invalidates a partial run. The ordinary viewer does not request these measurements.
- The `art` state tracks the active study switch at each draw. A mixed result includes a switch, so measure it separately. An off run in the same process retains loaded study resources and the graphics wrapper. A separate process with no visual packs is needed to compare startup and resident memory.
- The rate is the count divided by total elapsed seconds. The median is the midpoint of the ordered observations. P95 and P99 are nearest-rank interval lengths. Include the longest frame, counts above 50 and 100 milliseconds and repeated passes. Pool the recorded intervals when combining passes.
- The process working set and available virtual address space are sampled before and after the measured window. They are reported by the test operating system and can include cached resources. Zero or unavailable working set and private usage values are shown as unknown. Address space is distinct from physical and graphics memory.

## First 4K desktop comparison

The `rtx-bench` run used the i9-11900K host, Windows build 26200, NVIDIA RTX 3090 with driver 621.24 and Wine 11 through the [Mesa D3D12 path](../docs/gpu.md). Xvfb ran at 3840 × 2160 with the 4:3 view at 2880 × 2160. The interactive viewer was disconnected. No other flight client was running. Driver `bb1cbd9886ec` had 37 visual components in the lab. The disposable test pilot loaded Security Breach from `kite-b` checkpoint 2.

Each view used four 360-interval windows in on, off, off, on order. At the berth leave the hangar moving. Launch and pause in the forward cockpit at the Kuiper objective with Jupiter ahead (`be1-launch`). Switch to F2 and let the powered stern view settle (`be1-rear`). Lighting in the jets can still change. The following rows each pool 720 intervals in milliseconds. The rate uses elapsed time in both windows together.

| View | Study | fps | Median | P95 | P99 | Longest | Above 50 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hangar | off | 27.93 | 35.72 | 38.09 | 39.62 | 40.93 | 0 |
| Hangar | on | 24.44 | 40.88 | 42.69 | 43.86 | 46.90 | 0 |
| F1 | off | 14.64 | 68.05 | 70.92 | 73.01 | 82.31 | 720 |
| F1 | on | 14.32 | 69.57 | 72.59 | 75.84 | 99.45 | 720 |
| F2 | off | 14.02 | 71.17 | 73.81 | 77.68 | 87.37 | 720 |
| F2 | on | 13.09 | 76.12 | 79.76 | 85.75 | 98.86 | 720 |

All 4,320 intervals took less than 100 ms. Every F1 and F2 interval exceeded 50 ms in this scene. The two F1 and two F2 trials with the study disabled also took more than 50 ms per frame. A faster model alone cannot deliver 60 fps in this configuration. Measure presentation separately and minimize the cost of transferring the main view before setting a target.

With the packs resident, the hangar working set was 335.58 MiB, and both flight views read 348.68 MiB. The available virtual address space was approximately 1,699 MiB in flight. Wine returned zero for private usage. No memory limit, budget or leak conclusion follows from these short runs. The test omits sound, active controls, a live observer, other graphics devices and actual simulation cadence. It also leaves both side bands black.

## Where does the time go?

Report version 2 measures the duration of the existing `SwapBuffers` call using the same performance clock. The end of that call is paired with its enclosing draw interval. Retain version 1 for the earlier captures without inventing a swap measurement. The remaining time includes the simulation, rendering and any earlier driver synchronization. It cannot be assigned to a single subsystem.

Driver `be3796ef3758` replaced only the DLL after a normal exit. The pilot checkpoint matched the starting one (`db85492ac4626634`), and all other components matched. The follow-up `be2` pass sampled 180 intervals per view.

| View | Study | Median interval | Median swap | Median remainder | Share spent swapping |
| --- | --- | ---: | ---: | ---: | ---: |
| Hangar | on | 41.12 ms | 17.34 ms | 23.76 ms | 42.20% |
| F1 | on | 69.71 ms | 13.37 ms | 56.28 ms | 19.22% |
| F1 | off | 68.43 ms | 12.52 ms | 55.95 ms | 18.30% |

The percentages divide total time spent in the call by total elapsed time. Independent medians need not add up. Even removing the entire swap duration would leave more than 55 ms per typical F1 draw under these conditions. Explore the common draw path before reducing the detail of the new ship.

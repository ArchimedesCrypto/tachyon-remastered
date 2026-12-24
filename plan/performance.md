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

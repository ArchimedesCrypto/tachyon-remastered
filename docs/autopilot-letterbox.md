# Autopilot letterbox in build 19321

These are results of static inspection and synthetic x86 WGL tests. The
game was never launched. A simulation update can repeat or be skipped
between presents, so the table gives **camera ticks**. Actual per-frame
batch counts, texture order and swap timing require a live trace.

## Camera and clip

* Autopilot at `455090` selects camera 6 at `455217` and installs the
  player update `454F30`. The active camera pointer at `5B95E0` selects
  the record at `533C50`. Its initializer `4100C0` requests 60 at
  `410185`. The scripted camera path at `45B83D` can request the same
  inset. The 241-line close is a separate effect.
* `4107C0` and `410780` seed the current position from `5A67B4` in
  units of 1/128 line. `4103E0` updates position `5B9674` toward the
  integer target `5B9678`, limited by `5B967C` to six lines per tick.
  Positive remaining distances above eight fixed-point units are divided
  by eight before limiting. Negative steps use the full remaining distance
  up to the limit. From zero the first 60 occurs at tick 57.
* The player update dispatches an arrival event through the destination
  callback at `454F8E`. The destination determines what follows. Return
  paths at `45475F`, `4558E4` and scripted cleanup at `45B53A` request zero
  and restore the default camera. Camera selection alone cannot identify
  the end of the bars.

| Tick | Entry top | Entry bottom | Exit top | Exit bottom |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 479 | 60 | 419 |
| 1 | 6 | 473 | 54 | 425 |
| 2 | 12 | 467 | 48 | 431 |
| 3 | 18 | 461 | 42 | 437 |
| 4 | 23 | 456 | 36 | 443 |
| 5 | 27 | 452 | 30 | 449 |
| 6 | 31 | 448 | 24 | 455 |
| 7 | 35 | 444 | 18 | 461 |
| 8 | 38 | 441 | 12 | 467 |
| 9 | 41 | 438 | 6 | 473 |
| 10 | 43 | 436 | 0 | 479 |
| 11 | 45 | 434 | 0 | 479 |
| 12 | 47 | 432 | 0 | 479 |
| 13 | 48 | 431 | 0 | 479 |
| 14 | 50 | 429 | 0 | 479 |
| 15 | 51 | 428 | 0 | 479 |

## Rendering

`4524A0` sets inclusive bounds `(0, y, 639, 479-y)` via `4520C0`.
`451F20` stores the integer edges at `5A67C0..5A67CC` and passes the
same center and angle parameter 50 to `4B2DB0` throughout. `4BBE50`
derives the focal length from width and recomputes vertical clipping
angles. The visible angle narrows while the projected pixel scale stays
fixed. The hardware path through `452460 → 4523F0 → 452260` temporarily
opens the clip, submits top and bottom fills through `4ACFC0` and
restores the world clip before the sky draw in `468440`. `4521C0`
also outlines the window after the world.

`4AD470` dispatches through `60452C`. The 3dfx adapter at RVA `2360`
forwards those limits to `grClipWindow` without adding one. For height
`H`, let `R(v) = floor(v H / 480)`. The upper-left OpenGLide viewport
and scissor box are `(safeX, H-R(bottom), R(639), R(bottom)-R(top))`.
Scissoring can be disabled after a clear. At 1215p, tick 1 gives
`(270,18,1617,1182)`. At 2160p it gives `(480,32,2875,2101)`.

The former presentation kept a restricted scissor until the final
inset, except for one sky signature. The renderer now uses the exact
clip on a world pass or symmetric full-width CPU-clipped world geometry.
The fixed crop from 61 to 419 fits inside every step, including the
one-line guard. The margin fills stay outside the picture. A full-height
sky edge or wall releases the fallback hold on return to flight.

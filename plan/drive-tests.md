# Kite 07 engine tests

These are private, single-player tests on the same installed edition and disposable [Glide lab](../docs/glide.md#twin-exhaust). The original flight model, HUD and control handling remained in charge. The two new emitters are anchored to our Blender design. No original plume artwork is used in them.

## Controls

- The first 3D trial showed a central yellow glow in empty space between two outboard engines. It needed separate handling from the opaque group.
- **jets-a** measured only aggregate modulation and distance, with the normal effect still visible. The measured drive passes had zero modulation at idle and in the hangar. Sampled cruise values included 0.408 and 0.467. A boost sample reached 0.824. The geometry extent did not reliably distinguish throttle settings.
- **jets-b** rendered two new exhausts at 640 × 480. Rear and oblique F2 views showed both plumes. In the same angled view with power at zero, the blue exhaust disappeared and the physical nozzle rings remained. During the next boost test the camera cut to a tutorial sequence, so that screenshot cannot verify the boost appearance.
- **jets-c** used 2880 × 2160 on a 3840 × 2160 virtual display. All three shader passes were accepted in external flight. A paused three-quarter camera showed the original appearance when disabled and the new nozzles and plumes when enabled. At a second angle the pilot stopped, returned to the original graphics, re-enabled the study, then applied afterburner. The survey later reported 0.851 for all three passes during boost.

## Paused comparison

The driver draws in the central 4:3 viewport. The following whole-frame counts use RGB pixels in unedited 3840 × 2160 captures. Side pillars are the 480 columns on each side. The active effects still animate while paused. The last three rows use the same stopped camera angle after it settled.

| View | Blue plume pixels enabled | Original | Re-enabled | Changed pillar pixels |
| --- | ---: | ---: | ---: | ---: |
| Oblique cruise | 27,797 | 0 | 26,145 | 0 |
| Idle | 0 | 0 | 0 | 0 |
| Cruise from above | 20,262 | 0 | 21,983 | 0 |
| Afterburner | 46,177 | 0 | 39,696 | 0 |

Here a blue pixel has a blue channel above 170 and red below 80. This is a useful check only in these particular views, where the control and idle frames have no such pixels. In the idle trial the first and re-enabled frames were identical in all 8,294,400 pixels. Switching to the original changed 1,002,128 pixels. Blue-pixel counts cannot establish exact geometry, timing, intensity or visual approval. In the strongest boost sample one tail approached the bottom edge. Test near clipping and heavy combat separately.

## Remaining risks

Each pass is checked independently. One effect can revert even if the ship stays visible. The color response is tuned to the isolated Mesa display. The hot centers can clip to white. Foreground occlusion and visibility through transparent objects still need paired tests. These observations grant no campaign, weapon timing, multiplayer or audio result.

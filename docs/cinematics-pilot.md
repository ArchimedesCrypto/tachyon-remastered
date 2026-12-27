# E15 · Three-cinematic production pilot

[Inventory and audio evidence](cinematics-inventory.md) · [Intro edit list](intro-pilot.md) · [Art direction](art-direction.md) · [Blender script](../tools/studio/cinematics_pilot.py) · [Checks](../tests/test_cinematics_pilot.py)

Thirteen Cycles keyframes for look approval before any fan-out. They are stills. No motion, sound, wrapper hook or game session was produced or tested here.

Values marked **decoded** were read offline from the scripts and meshes of Steam build 19321. They are what the data requests, not what a running game was observed to do. Geometry and textures in the frames are new or come from this repository.

## Frames

4:3 is 2880×2160 and the hero is 3840×2160. All are 64-sample OptiX renders with denoising, RGB, with no metadata.

| Cinematic | Frame | Source moment | Staging |
| --- | --- | --- | --- |
| Intro | [1](../assets/studies/cinematics_pilot/r01/intro_shot1.png) | Picture 486, 32.400 s | Station, dry dock and live gate over night-side Earth |
| Intro | [2](../assets/studies/cinematics_pilot/r01/intro_shot2.png) | Picture 184, 12.267 s | Star Patrol escort and gate through the bridge port |
| Intro | [3](../assets/studies/cinematics_pilot/r01/intro_shot3.png) | Picture 533, 35.533 s | Pegasus pair and red limb |
| Intro | [4](../assets/studies/cinematics_pilot/r01/intro_shot4.png) | Picture 834, 55.600 s | Strike on the frontier fortress |
| Intro | [Hero 16:9](../assets/studies/cinematics_pilot/r01/intro_hero_16x9.png) | Picture 486 | Frame 1 with the sensor opened from 36 to 48 mm |
| TCG gate | [1](../assets/studies/cinematics_pilot/r01/tcg_gate_1.png) | T+2 s | Closed claws, first motes, Orion on approach |
| TCG gate | [2](../assets/studies/cinematics_pilot/r01/tcg_gate_2.png) | T+6 s | Eighteen lenses feed the center, `GATE_FLR` ignites |
| TCG gate | [3](../assets/studies/cinematics_pilot/r01/tcg_gate_3.png) | T+13.75 s | `GATE_WAY` full size between three free pylons |
| TCG gate | [4](../assets/studies/cinematics_pilot/r01/tcg_gate_4.png) | `HYPER1`, after 6 s | Orion in the tunnel |
| Departure | [1](../assets/studies/cinematics_pilot/r01/departure_1.png) | Storyboard | Launch doors part on Jupiter |
| Departure | [2](../assets/studies/cinematics_pilot/r01/departure_2.png) | Storyboard | Orion clears the keel bay |
| Departure | [3](../assets/studies/cinematics_pilot/r01/departure_3.png) | Storyboard | Pan past the Sol starbase, Jupiter and Europa |
| Departure | [4](../assets/studies/cinematics_pilot/r01/departure_4.png) | Storyboard | Full burn toward the distant gate |

T is seconds after the open request.

## 1 · Intro

The film is 936 pictures at 15 fps. The [edit list](intro-pilot.md) fixes every cut. The four stills cover the station reveal, the bridge, the ambush and the siege. The closing title at pictures 872–931 is not remade. It needs its own lettering pass.

Known differences from the reference pictures:

- **1.** The habitat walls, berthed cruiser and dry dock are new designs in the same screen positions. They carry less fine wall relief than the original. City light follows simplified coastlines. The gate is drawn slightly larger than in the source, with a brighter rim.
- **2.** The escort is a new hull after the original layout: two wide pods and four rear booms. Its arms bow outward less. The bridge walls are lighter and plainer. Console text is deliberately unreadable.
- **3.** Pegasus uses its approved near model. The original wings read mauve and its canopy red. Ours are pale grey and dark. Its tail fins are larger than ours.
- **4.** The fortress, refinery and rock are new. The original rock has a deep notch and a more broken outline.

## 2 · TCG Hypergate

### Decoded behavior

One gate is 22 rigid parts: a center, three pylons at 120°, and two back-to-back sets of three claws. Each claw is a hinge, a boom and a blade with three emitters, so 18 emitters in all. The transit axis is model Y.

| Seconds | `GATE_OPEN` |
| --- | --- |
| 0.0 | Claws closed on the center. Blue particles start at all 18 emitters. |
| 1.0 | Violet particles join. Both densify and shorten toward 6 s. |
| 6.0 | `GATE_FLR` flashes at scale 3 for 0.05 s, then holds at 1. `GATE_WAY` appears at scale 0.1. Center burst for 0.6 s. |
| 6.0–9.5 | Hinges swing 60° away from the gate plane. `GATE_WAY` grows to scale 1.0 in step. |
| 9.75–11.75 | Booms and blades turn 15°. |
| 11.75–13.75 | Blades reach 38.5° and come to rest over the pylons. |
| 13.75–16.25 | Hold. |

- **Close.** Blades return first, then booms, then two 4 s hinge moves. From 4.6 s the vortex shrinks to 0.1 over 3.4 s. The flare flashes at 8 s and stops.
- **Vortex.** Sixteen alternating cloud images make a ragged cyan rim around a dark indigo middle, plus blue-white center glows. Radius is 26.6 and funnel depth 18.8. The bore is 25.4, so the rim just laps the pylons.
- **Camera, distance / yaw / pitch.** 260 / −102 / 29 for 1 s, 597 / −124 / 29 for 5 s, 1285 / −180 / −2 for 5 s.
- **Tunnel.** `HYPER1` holds the ship for 6 s, then moves it 4,000 units in 6 s. The camera script ends near 7.5 s. The interior is dark indigo with zig-zag blue waves and sparse streaks.

**There is no physical ring.** Open, the structure is three separate pylons. The circle a player remembers is the vortex rim. Intro pictures 78–186 and 456–492 show the same open three-pylon form.

`MEGA_GATE` is a different 34-part mechanism about 206 units across. Folded, its arms close into a segmented ring. Open, they retract into three houses and leave the bore clear. Its vortex rim is violet and grows from 0.1 to 2 between 6 and 12 s. Use it for the exile to Neutral space, not for ordinary jumps.

### Silhouette audit

Front view, scaled to the same outer radius and rotated for best overlap. The score is shared area divided by combined area. 1.00 is identical.

| Model | Closed | Open | Diameter | Finding |
| --- | ---: | ---: | --- | --- |
| [`relay`](../assets/studies/relay/r01/near.glb) | 0.23 | 0.24 | 8.8, original about 82 | **Reject as a Hypergate.** Fixed ring, four piers at 90°, no claws. Smaller than the Orion. |
| [`mega_gate`](../assets/studies/mega_gate/r01/near.glb) | 0.47 | 0.45 | 211, original about 206 | **Right size and three houses.** Its fixed outer and inner rings are wrong when open, and it cannot fold. |
| Pilot rig | 0.81 | 0.84 | 82 | New geometry posed from the table above. The closed blades leave a wider center gap than the original. |

The gate frames therefore use the pilot rig, not `relay`. Before gate fan-out, promote it to a study asset, close that center gap and rebuild `mega_gate` with folding arms.

Particle counts, flare size and the violet inside the vortex are art choices. The original middle is darker than frame 3. Frame 3 keeps some violet, as briefed. The tunnel in frame 4 is brighter and busier than the original, with violet streaks and a white exit that we added.

## 3 · Station departure

`SB01LEAV` holds 2.5 s, lifts for 3 s, then runs out for 4.75 s. No decoded sector, job or scene names `SB01LEAV` or `SB01DOCK`, and neither name occurs in the executable. Treat both as unused until a live trace says otherwise.

The Sol starbase definition names `SBEA01LE`: 15 s of ship motion, camera moves of 4, 4, 4, 2 and 1 s, and a 15.27 s launch effect, `EurpLnch.wav`. Use that scene for the production version.

The four frames follow the requested storyboard, **not** decoded camera positions. The bay interior and opening doors are new. No matching original interior was found.

The original Sol starbase is an octagonal core inside four tapered towers on paired arms, with three blue arrays per tower. Neither [`colony_station`](../assets/studies/colony_station/r01/near.glb), a wheel, nor [`galspan_station`](../assets/studies/galspan_station/r01/near.glb) matches it. The frames use a new station in those proportions.

## Clock lock

1. **One master.** Original audio is never stretched, resampled or trimmed. Picture follows it.
2. **Film.** 15 fps and 22,050 Hz give 1,470 samples per channel per picture. Picture *n* starts at sample 1,470 × *n*. Picture ends at 1,375,920. Keep all 1,376,640 samples, including the last 720.
3. **Higher frame rates.** Render at 30 or 60 fps so every original picture boundary stays on a whole frame. Never use 24 fps. Cuts stay on the original boundary.
4. **Scene scripts have no film clock.** They use seconds. Compute every pose from elapsed scene time, as `gate_pose()` does. Never accumulate per-frame steps.
5. **Gate cues.** `GATE_OPEN_1` belongs to `GATE_FLR` at 0 s. `STARGATE` names `GATE_OPEN_2` in the 6 s hold with the value 9.1, then `GATE_OPEN_3` in both the hinge and boom steps with 1.9. Those values could be an offset or a length. Measure the onsets in a live capture before locking. `GATE_RUMBLE` loops by distance and belongs to the game mixer.
6. **Unverified sound.** `SPHERE_FLASH` and `SPHERE_CONTRACT` are named but have no sound label or matching bank entry found. They may be silent. Do not invent replacements.
7. **Transit.** `HYPERSEQ.WAV` is 9.792 s stereo at 22,050 Hz. The `hyperseq` bank entry is about 10.47 s if it decodes as stereo IMA at that rate. The camera ends sooner, so let the tail continue under the arrival until a capture shows the real cut.
8. **Accept** a shot when first, middle and last cues are each within one original picture (66.7 ms) with no drift between them.

## Template for fan-out

1. Read the scene script. Record time, pause, anchor, camera and sound per frame. Confirm the live trigger.
2. Pick one reference picture per cut. Note screen position and span of every major shape as fractions of the 4:3 frame.
3. Audit each model against the original silhouette before lighting. Below about 0.75, rebuild it or list it as a stand-in.
4. Add one function to the script. Stage with `craft()` or `briefing.place()`, set the sky with `sky()`, use one hard key and one weak colored rim, and keep the background near black.
5. Draft, compare beside the reference in `.local/`, correct, then render at 64 samples.
6. Protect the centered 4:3 frame. Make 16:9 by opening the sensor to 48 mm at the same height, then check the new side areas.
7. Animate on the source clock, attach the untouched audio in a private comparison and check rule 8.
8. Inspect every full-size plate, run the checks, then ask for approval.

```text
python tools/studio/cinematics_pilot.py tcg_gate_2 --draft
python tools/studio/cinematics_pilot.py all
python -m unittest tests.test_cinematics_pilot tests.test_privacy tests.test_tracker
```

The first command writes a one-third proof under `.local/`. The second renders all thirteen, removes metadata and replaces the pack. Both need Blender 3.3.1, an OptiX device and Pillow.

## Approve before fan-out

- [ ] Overall look: darkness, hull wear, star density and exhaust color
- [ ] Gate rig as the Hypergate replacement
- [ ] Amount of violet inside the vortex
- [ ] New Sol starbase and the invented launch bay
- [ ] `SBEA01LE` as the departure to animate

# Sol sky and world studies

The two skies and eight planet and moon maps are [new procedural art](../tools/studio/atmosphere.py). They use noise fields, advected cloud bands, seeded storms, terrain, crater depressions, mineral palettes and scattered points of light. No game surface is a painting input. The early palettes are proposals. Slot names describe appearances and make no claims about the identity of a planet or satellite.

## How a world is drawn

Only a known combination of material identifier, palette, format, dimensions, camera and render state can select a world. Surface placement uses the current view's depth, projection and a least-squares fit to a sphere. A second fit estimates the axes of the apparent disk. Front-facing, orientation, extent and residual checks reject incomplete or contradictory data. The add-on draws its own latitude and longitude mesh and lights it against a fixed art direction relative to those axes. The two larger worlds also get a translucent outer atmosphere, with depth writes disabled on the shell. This test does not establish a physical illumination direction for the whole sector.

The sky follows a camera-relative textured patch. Dark, untextured regions remain part of the game's sky. Cockpit, star sprites, combat and navigational overlays still come later in rendering order. The lab carries an independent `SKY1` packet per map with a slot, dimensions, RGB payload and CRC. The renderer checks each packet when first needed. A missing or damaged packet only disables that surface. Art off, the original renderer or a fresh session without the study restores all original skies.

| Slots | Maps | Resolution |
| --- | --- | --- |
| 1 and 6 | Giant and ocean | 4096 × 2048 |
| 2 | Ember | 512 × 256 |
| 3–5 and 7–8 | Ash, rust, ochre, slate and pearl | 1024 × 512 |
| 9 and 10 | Night and violet | 2048 × 2048 |

For a new proposal, install NumPy and Pillow and supply a fresh destination. The generator refuses to overwrite an existing output. Keep trial revisions under `.local/` until review.

```powershell
python -m tools.studio.atmosphere giant .local/worlds/giant-review.png --width 4096
python -m unittest tests.test_worlds tests.test_renderer
```

## Observations

The trials used private offline Wine desktops and the installed Steam build 19321. The game ran with `--glide --study enamel --shape kite --survey`. The high-resolution trial also used `--uhd`. All counts refer to accepted or rejected drawing requests. A single frame can contain multiple requests.

- **first-gas** exercised just the largest sphere in the initial 2160p flight. Of the first 720 draws, 713 used the study. The next 480 all used the study. Launch and clipped arcs need separate checks.
- **vault-a** and **vault-hd** used driver `dfdb4ce76f8b9ac2862c463bb25a33800780e6b2344bfb6e6264b082d05e9c45` with the full set. At 640 × 480 the camera showed slots 1–4 and 9 in the starting view and slot 5 during the sequence. Through 1,680 draws per slot the giant fell back 18 times, ember once, ash and rust zero times and night 58 times. The ship then traveled through Luna to Venus Training. A partially visible ocean world drew successfully 1,200 times in succession. The violet sky reverted 31 times in its first 1,200 requests. Turning toward the whole ocean disk showed a bright limb. The game's own separate transparent rim is still enabled.
- **vault-hd** rendered a 2880 × 2160 view centered on 3840 × 2160. The off and on images differed in 6,167,659 pixels across all active studies. Neither sidebar changed. Two original-view captures matched exactly. Two study captures differed at six pixels in a single row near the dashboard. These measurements come from a paused flight and do not measure frame rate.
- **vault-b** ran driver `36001d346f478a3ed4f6ce3947a8b41e13bd36e2cf520aac54c48cf3a5b8cbaf`. Narrow sky patches now taper at their borders. The game sometimes clips against the cinematic bars at 61 and 419 in addition to the sides of the viewport. Leaving those boundary samples out of the sphere estimate reduced avoidable edge errors. The previous hard edge in the gate introduction was absent. Through 3,120 night requests and the first 720 violet requests across the two jumps, the new skies had zero fallbacks. All ten map slots reported ready on that route. At 1,920 requests for the gas giant, four had reverted. By 2,400, including the cutaway, the count was 15. Small arcs and transient changes remain open.

## Remaining checks

Investigate the extra atmospheric layer, tiny bodies, clipped views, public rendering support for untextured directions, repeated sector changes, shader cost and visual consistency across different settings. Confirm the second camera angle and sector art with the artist before extending the mapping. A successful packet upload alone gives no evidence of lighting accuracy, asset approval or coverage of the remaining sectors.

## Giant at the Ganymede edge and solar flare

An Escort Mining Vessel pass showed the original planet where a clipped disk submitted 158 triangles. The previous guard allowed at most 128. The updated [sphere tests](../tools/glide/orbit.h) accept the larger bounded sample while retaining the depth, fit and orientation tests. In `gate-b` on the [gate build](gate-tests.md), the centered and off-axis disk drew with 152 triangles. A second view reproduced 158 triangles with bounds (57.9, 1.0)–(243.3, 181.9) in the 640 × 480 viewport. Fit and basis residuals were 0.00070 and 0.00144. From 13,440 to 14,400 giant requests the cumulative fallback count stayed at 16. Toggling off and back on at that position returned the identical RGB frame. Earlier small slivers can still revert.

The new solar disk and corona have separate support for sky depth and extended sampling. In `gate-a` a normalized coordinate reached 1.00269 beyond the original 1.002 limit. This left a visible square. The `gate-b` trial used a dedicated solar range and an additive fade to zero at the disk edge. Both layers reached 6,000 matching draws without reverting. Two study images across a toggle differed at 2,064 pixels in the area x 398–473, y 206–324 containing animated lights. Verify more angles and sector palettes separately.

## Kuiper flight at centered 2160p

Using the original AGT Security Breach contract in `kite-b`, continue the purchased loadout after the [second loss](sol-training.md#security-breach-retry-and-loadout), set the disposable pilot to Easy and take the assigned jump. Bundle `88560688798435f0548e4e53886ace4aefb336d309a1322921134de8eeecfb2c` used 15 components, including driver `47605a05a0b252d5ae9ee7d5140ced14a41b6ce2c7c223a1547947d39edebd2b`.

The new blue cloud field appeared behind the arriving Kuiper asteroid belt in a letterboxed cutaway and in the cockpit when turning to Libra 1. At range 14.15 a paired comparison with the art off and on retained the same target and information. Through 2,400 matching requests slot 11 showed 2,400 replacements and zero fallbacks, including repeated paused views. The darker side of the panorama still looks almost empty. The belt silhouettes, debris, probes and frigate remain original. The tunnel's highest reported queue length was 225, with zero overflows. The crossing still showed 15 original hull groups, including eight clipped, four rejected at the model stage and three incomplete.

## Earth, the Moon and Neptune

At Earth, `terra-off` and `terra-on` in `rtx-a` showed the same Argoso 914 escort at range 6.31. The large body in the original view had blue ocean and white clouds. The new view showed a cratered moon in its place. The smaller companion had a pale grey sunlit surface in the original. The original identifications of both study slots were provisional. Use the Earth sector scene to check these associations after a reload.

| Slot | File | Live observation | Intended appearance |
| --- | --- | --- | --- |
| 7 | `luna.png`, 2048 × 1024 | The smaller companion in the Earth sector | Grey highlands over dark basalt plains |
| 8 | `earth.png`, 4096 × 2048 | The large body near the Neptune gate | Real coastlines, ocean shallows, procedural land, cloud shadows and a thin atmosphere |
| 12 | `cobalt.png`, 2048 × 2048 | Sky over Halley Station in the Neptune sector | Blue and violet dust and a scattered star field |

The former `slate` and `pearl` studies remain available as unused art. Geography for Earth uses [Natural Earth land polygons](../art/geography/README.md), kept in the project for offline rebuilds. The clouds, relief and Moon are artistic interpretations. The [Earth generator](../tools/studio/terra.py) has a separate land test on both hemispheres and the Atlantic and Pacific. Build any of the three maps with `python -m tools.studio.atmosphere earth .local/worlds/earth-review.png --width 4096`, substituting the name, output and width in the table. Choose a new output file each time.

### Quarantine replay

The `rtx-earth` desktop loaded a copy of `rtx-a` checkpoint 2 with driver `f4f1d8aac1c29b846c3d1d0ef9eef9620ea88b5acdd6207722f0c3f4443cb1fd`. Launch, use autopilot to Luna and then Earth. Slow down and turn toward the Neptune gate. In `earth-pair-off` and `earth-pair-on` the camera and escort objective remained fixed. Africa appeared upright with the Mediterranean and Red Sea in view and a separate grey Moon to the upper right. The foreground station and gate stayed visible. The new cobalt sky appeared over Halley Station on arrival in Neptune. The replay ended paused there.

At 4,800 Earth requests the renderer had switched 4,495 and reverted 305. This includes cutaways, narrow arcs and repeated views. After 960 requests all 305 misses had already occurred. The 3,840 following requests added none. The first 720 Moon requests all succeeded. At frame 8,640 the ship renderer had accepted 1,696 of 1,754 groups. The hangar and launch missed four. The three jumps added 18, 19 and 17 clipped groups. No material rejection appeared in the gap report. The [additional transit palette](../art/surface-bindings.csv) addresses the launch surface that interrupted the earlier flight.

There are still untextured sky spans in Luna and independently keyed planets in later sectors. The dark area at the Luna approach has no sky coordinates in the reported draw, so reusing a texture from a neighboring section would need a separate camera alignment check.

## First Fringe route at 2160p

Use [checkpoint 4](mako.md#checkpoint-4-and-sable-18) on a separate pilot. Local build `9e2aa4838b86c3d2b68dde89cf63838f8b1a9335ba0ab60c8b4760ed0998c55b` used 21 visual components. [Fringe fields](../tools/studio/fringe.py) creates three single images with separate seeds, fine dust, filaments, shadowed gas and point sources. The [sky shader](../tools/glide/atmosphere.h) fades the edges toward open space and uses one sampling period for each. Each source is a 2048 × 2048 RGB map with a separate integrity check.

| Slot | Rebuild name | In-game check |
| --- | --- | --- |
| 13 | [spire](../assets/studies/orbit/r01/spire.png) | Alpha launch, sky beyond the outer door. The forward view sees the dark edge of a violet ribbon. |
| 14 | [coronet](../assets/studies/orbit/r01/coronet.png) | Star Patrol Farpost, turn toward the Venetian to see the broken shell behind the freighter. The first 720 sky presentations all drew. |
| 15 | [furnace](../assets/studies/orbit/r01/furnace.png) | On entering Scrap Yards, turn to the right and follow the freighter past the drifting machinery. The first 3,600 presentations all drew. |
| 16 | [shoal](../assets/studies/orbit/r01/shoal.png) | Independence, two overlapping shells with a narrow front across them. See the [Hub Escort run](hub.md). |
| 17 | [cinder](../assets/studies/orbit/r01/cinder.png) | Letzer Training Sector, seen behind the [training rings](letzer.md) on the approach to Course 1. |

Compare the two art positions with the same camera paused at `hub2-alpha`, `hub2-farpost`, `hub2-coronet` and `hub2-scrap`. The station, sky, cockpit and target readings coexist at 4:3 in the UHD desktop. The placement counts include repeated views. Review rapid pans and the full game sky catalog separately.

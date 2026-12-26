# Galactic Map

[Background](../assets/studies/rooms/r01/chart.png) · [Illustration code](../tools/studio/atlas.py) · [Display](../tools/glide/map_ui.cpp) · [Geometry checks](../tools/glide/map_keys.h)

The new chart paints seven landmark clouds at the sector positions of the original: a blue-violet spiral, a rust-brown hook, a blue burst with a crimson heart, an orange crest over teal, a red furnace, golden plumes and a green-gold nebula. The frame, coordinate grid, keys and markers are drawn live in violet, green, yellow and white.

The violet comes from the original in-flight map (Revert and EXIT). The sheet that the renderer recognizes belongs to the station map, whose original frame is green. To follow the station color instead, set `frameTube` in the display to `greenTube` from [terminal.h](../tools/glide/terminal.h). The in-flight sheet has its own identifiers and still uses the original draw. All names, connections, visible sectors, highlights, rotation, travel decisions and click regions come from the running game. Opening the map never causes the display code to select a destination or change the pilot.

## Rebuild and fallback

From the project root, run the following with NumPy and Pillow. Choose a new filename for each study. The illustrator refuses to overwrite an existing file.

```powershell
python -m tools.studio.atlas .local/chart-review.png --width 960
python -m tools.studio.atlas .local/chart-production.png
python -m unittest tests.test_rooms tests.test_renderer
```

The production frame is 2880 × 2160. The [room packer](../tools/glide/rooms.py) sends this still in slot 2, independently of the Blender set in slot 1. It has no travel routes or lettering. During a transition the display waits for the six original sheet locations and the seven region draws at resting intensity. A missing or invalid image leaves the original map available.

The chart draws routes at the supplied endpoints. The thicker gold stroke distinguishes the selected route from the red and green connections. All three colors are tested separately, including malformed and off-chart lines. Location and destination rings use the two triangles of each live rotating marker. The tests cover both triangle orders, duplicate triangles, malformed depths, a clipped control, 360 angular steps and endpoints rounded to sixteenths of a pixel.

The [type renderer](../tools/glide/lettering.cpp) uses Barlow Semi Condensed with the game's layout and original shortcut marks. It treats animated region names separately from fixed buttons and sector information. Unknown cell combinations keep the original draw.

## Repeat the Alpha check

1. Start with [Alpha](room-tests.md) and an accepted Ring Training Course job. The private reference is `rtx-orbit` checkpoint 3. Use **M**. Confirm that the current location is Alpha and the desired destination is Letzer Training Sector.
2. Move over Luna, Alpha, Star Patrol Farpost and Hera. Check the highlighted sector and sector contents. Move between Sol and the Hub while watching the region name appear, hold its size and fade. Move into empty space and back. The pointer tip should stay on the active location throughout.
3. Choose Star Patrol Farpost at logical position 244, 106. Confirm the new text and destination ring. Leave the current location at Alpha.
4. Select **Set to Default** at 408, 437. Confirm that the original destination returns. Use **Ctrl+R** twice. Check the route with each graphic set.
5. Select **Control Room** at 577, 436. Verify that the pilot can still open the hangar. Component coordinates use the 640 × 480 logical window. The [viewer](../docs/play.md) handles scaling and margins.

## 4K observations

- In `og2`, the game sometimes used the original marker when a rotating square was just outside the first geometry tolerance. Switching to a length check with a 0.09 logical pixel tolerance covered both diagonal and axial cases. The application supplies the angle every frame.
- The held map controls have a third appearance. The two press samples (`og9-click` and `og9-home`) each caught three distinct held frames. The Set to Default button measures 208 × 29. The other control extends 14 logical pixels beyond the right window edge. Only the recognized button may use the larger bound.
- The noninteractive checklist in `og7` counted all 1,200 full layouts during the 15-sector sweep. The original green borders still appeared in the captured picture. The viewport and projection now cover the full drawing area just for the new background and console. Returning to the chart's inset projection preserves the route positions. The paired full-window views in `og9-chart` confirmed the correction.
- The W in Twilight spans 34 logical pixels. Its former width bound caused three letters to revert together. The corrected build in `3f136c9` reported 960 complete map frames, 14,400 sector marks, 1,920 rotating rings, 960 pointers and 152,639 text cells with zero rejected cells through the last periodic reading of `og11`. The settled route had 14 connections including one selected link. This run visited all seven regions. Farpost, Set to Default, the paired art switch and the return to Alpha worked. The build's driver SHA-256 is `24aa8b493e6e6268a43bc3ecd50659cee7ae37b3b6157193e0b3e224d30b9e30`.
- These observations cover an English-language pilot before faction choice. Newly discovered sectors, other languages, multi-hop choices, the map during flight and the low-resolution display need separate checks. The counters include repeated frames.

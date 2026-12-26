# E15.3 · Intro pilot

[Inventory and audio evidence](cinematics-inventory.md) · [Art direction](art-direction.md) · [Blender builder](../tools/studio/intro_pilot.py)

## Edit list

Steam build 19321, loose `tachyon.bik`. FFprobe counted 936 Bink pictures and 1,434 stereo audio blocks. I decoded the picture stream in order with FFmpeg, compared consecutive RGB thumbnails across all 935 boundaries and checked the transitions and motion on numbered contact sheets. Frame numbers are zero-based and inclusive. Times are exact seconds, from the first frame to the **exclusive** end. Black holds have their own rows. I counted the near-black residuals at 501 and 864 with the holds after checking the native 640×480 fades. The ident dissolves into shot 2, so its overlap is counted once, from the first incoming image. Motion describes the apparent view. A rendered plate cannot uniquely determine camera and object transforms.

| Shot | First | Last | In (s) | Out (s) | Camera movement | Ships and structures | Lighting |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| Black A | 0 | 36 | 0/15 | 37/15 | Hold | Empty leader | Black |
| 1 | 37 | 62 | 37/15 | 63/15 | Locked, horizontal streak resolves | NovaLogic presents | Silver on black |
| 2 | 63 | 500 | 63/15 | 501/15 | Pull back through the viewport, arc around the seated operator, retreat through the opposite window and widen to orbit | Blue-drive formation, triangular object, green consoles, windowed hull, planet and moon, boxy superstructure, circular jump effect | Ident fades over cold stars, green instrument light, then hard white rim and blue vortex |
| Black B | 501 | 502 | 501/15 | 503/15 | Hold | Between exterior sequences | Near black |
| 3 | 503 | 658 | 503/15 | 659/15 | Fade up, track broadside, swing behind the passing fighters and close on the fleet | Twin-bladed pair, nearer wingman, escorts, flat deck and swept capital hulls | Red glow at upper right, silver edges, teal panels and amber exhaust |
| 4 | 659 | 703 | 659/15 | 704/15 | Wide frontal view holds as attackers cross near camera | Industrial complex, guns and incoming craft | Orange source upper left, cyan fire and yellow bursts |
| 5 | 704 | 754 | 704/15 | 755/15 | Low lateral sweep past the installation, turn to follow the receding flight | Dock arms, cylindrical machinery, fighters and passing rocks | Red backlight gives way to black, green and blue bolts |
| 6 | 755 | 863 | 755/15 | 864/15 | Return wide, push toward the tumbling foreground mass and fade | Block-topped station, crossing attack runs, rock and fragments | Red sky, hot impact flash and falling sparks |
| Black C | 864 | 871 | 864/15 | 872/15 | Hold | Before title | Near black |
| 7 | 872 | 931 | 872/15 | 932/15 | Fixed title, fragments converge and subtitle rushes into place | Tachyon and The Fringe lettering | Cold luminous type fading down |
| Black D | 932 | 935 | 932/15 | 936/15 | Hold | End of picture | Near black |

The first flyby first touches the left edge at 94. The chair occlusion and window crossing in shot 2 retain continuous movement. The large changes at 361, 723 and 768 are passing geometry or flashes. The hard changes of viewpoint are at 659, 704 and 755.

## Shot 3 · Frame 533

[Centered 4:3](../assets/studies/cinematics/r01/intro_shot_4x3.png) · [Extended 16:9](../assets/studies/cinematics/r01/intro_shot_16x9.png) · [Packed scene](../assets/studies/cinematics/r01/intro_shot.blend)

The opening battle establishes the attacking formation. The earlier blue-engine pass belongs to the bridge reveal. At 533/15 s the two fighters are clear of each other. Their finned pods and long blades suggested the [Pegasus](../assets/studies/pegasus/r01/near.glb). The later fleet uses the [carrier](../assets/studies/galspan_carrier/r01/near.glb) and [cruiser](../assets/studies/galspan_cruiser/r01/near.glb). These are visual matches, not confirmed retail IDs.

The broadside hull centers are approximately (330, 224) and (394, 322) in 640×480 top-left coordinates, with spans of 210 and 324 pixels. The fit uses a 72 mm lens on a 36 mm horizontal sensor and a 0.045-frame shutter. Both are estimates. The wide review expands the sensor to 48 mm at fixed height, adding 480 pixels on each side. The procedural star field follows the pan. Compared with the reference, the hulls have stronger teal and the plumes have brighter cores. The subsequent fleet approach is animated blocking with fewer escorts. Only frame 533 has final stills.

Run from the repository root with Blender 3.3.1 and an OptiX device. The default writes both 64-sample RGB views and the editable 4:3 scene. Append `--draft` for one-third dimensions and four samples.

```text
blender -b --factory-startup --python-exit-code 1 -P tools/studio/intro_pilot.py -- .local/intro
```

## Sound boundary

At 15 fps and 22,050 Hz each frame advances 1,470 samples per channel. Picture ends at 936/15 = 62.400 s, sample 1,375,920. Keep all 1,376,640 decoded samples per channel, including the final 720 samples (32.653 ms rounded). A private comparison must preserve both timestamps and the full audio extent. Omit `-shortest`. The scene contains no sound. Live audio routing, skip behavior and the transition to gameplay remain untested.

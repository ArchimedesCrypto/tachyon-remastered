# Can the renderer see a ship before projection?

**E02.2 finding, 23 December 2026.** Neither of the two installed hardware paths tested in the offline Steam 19321 lab exposed reliable object identity or the camera and body matrices at the measured boundary. Both paths already received projected geometry. The next decision remains **investigate**. The opening visual study can use estimated placement with conservative fallback. An unconditional per-instance replacement would exceed the evidence.

## Direct3D control

Run `fvf-a` used a new pilot on the private 640 × 480 X desktop, 24-bit X depth, the game's `HW_TYPE=2` module, Wine 10.0 (Debian 10.0~repack-6) and Mesa software rendering. The game selected its Direct3D path. Wine implemented that interface here. Native Windows behavior remains unmeasured.

Use [the disposable desktop procedure](../docs/compatibility-lab.md) with these commands, choosing a fresh name. Run `info` again at the end of each scene. The tracing cost invalidates performance and timing comparisons.

```powershell
python -m tools.lab --session d3d-check start
python -m tools.lab --session d3d-check launch --formats
python -m tools.lab --session d3d-check info
```

The [optional aggregator](../tools/lab/draw_formats.py) reads the Wine DirectDraw channel through a pipe. Only cumulative format frequencies, scene counts, transform and alternate method totals, and the two relevant module labels survive. It collects no raw trace, matrix values or vertex content. [Wine 10's device implementation](https://github.com/wine-mirror/wine/blob/wine-10.0/dlls/ddraw/device.c#L3232-L3444) can forward calls between interface versions. Count only the final Device 7 DrawPrimitive and DrawIndexedPrimitive calls. Other counters guard against strided, vertex buffer or execute-buffer activity and transform calls. Run `python -m tests.verify_formats` for synthetic input, including a different vertex format, malformed data and duplicate forwarded calls.

| Last observed view | Cumulative EndScene count | Cumulative draw calls | Format |
| --- | ---: | ---: | --- |
| Initial Orion hangar | 720 | 178,433 | 0x2c4 |
| After waiting in the hangar | 1,380 | 284,903 | 0x2c4 |
| Instructor Training cockpit | 2,220 | 404,474 | 0x2c4 |
| F2 exterior | 2,580 | 587,722 | 0x2c4 |
| Delete orbit and Insert zoom | 3,060 | 714,644 | 0x2c4 |
| Backspace, Q with a turn and W roll | 3,300 | 760,828 | 0x2c4 |
| Settled exterior | 4,200 | 872,152 | 0x2c4 |

No alternate path or transform calls were counted. These cumulative measurements include loading, menus, repeated and paused views. They are not unique frames or a measure of the number of ship surfaces.

Using [the legacy D3D declarations](https://github.com/wine-mirror/wine/blob/wine-10.0/include/d3dtypes.h#L1159-L1188), the single observed format combines XYZRHW, diffuse and specular colours, and two texture coordinate sets. [Microsoft's format reference](https://learn.microsoft.com/en-us/windows/win32/direct3d9/d3dfvf) describes XYZRHW as a transformed position. This format does not provide a model, instance identifier, part name or world transform.

## Glide and the decision

The [independent Glide survey](glide-control.md#material-identity-observations) found a shared palette across exterior and cockpit, different visible sets at different distances and no stable identifier for the pilot. This path retains projected X and Y and reciprocal depth. The add-on can [estimate a camera-relative pose](placement.md#estimating-a-view) from a few visible materials and test fragments against live depth. It cannot learn which ship is controlled by the player, which geometry was culled or whether two overlapping groups belong together just from the palette. The separate Personnel File camera makes a single projection unsafe across screens.

The Direct3D observation removes one reason to change renderers. Keep the tested Glide path for reversible studies. E02.3 still needs original occlusion and two similar craft, including clipping and distance changes. Seek documented scene access or publisher support before promising reliable production coverage of all ships. This test did not access the game process, change its executables, or identify a higher-level API.

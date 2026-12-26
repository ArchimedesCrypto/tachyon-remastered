"""GalSpan plate output. Append --wide to the usual Blender arguments.

For example, after Blender's -- separator use .local/phoenix 3840 96 OPTIX --wide.
The centered path retains cabin.render's original scene and preview workflow.
"""

from pathlib import Path
import sys

import bpy

from tools.studio import cabin, framing


def frame_camera(aspect):
    """Keep the pilot's eye and vertical span fixed as the sensor view widens."""
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = framing.dimensions(None, aspect)
    camera = scene.camera.data
    camera.lens = camera.sensor_width * cabin.FOCAL / framing.SPANS[aspect]


def render(builder):
    args = sys.argv[sys.argv.index("--") + 1 :]
    if "--wide" not in args:
        return cabin.render(*args, builder=builder)
    args.remove("--wide")
    render_wide(builder, *args)


def render_wide(builder, folder, width=3840, samples=96, device="OPTIX"):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use background factory-startup Blender")
    width, samples = int(width), int(samples)
    if width not in (640, 1280, 1920, 3840) or not 1 <= samples <= 512:
        raise ValueError("Choose a standard preview size and 1 to 512 samples")
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builder(aspect="16:9")
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = framing.dimensions(width, "16:9")
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    if device != "CPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = device
        prefs.get_devices()
        if not any(card.type == device for card in prefs.devices):
            raise RuntimeError("Missing selected render device")
        for card in prefs.devices:
            card.use = card.type == device
        scene.cycles.device = "GPU"
        if device == "OPTIX":
            scene.cycles.denoiser = "OPTIX"
    scene.render.use_stamp_filename = False
    plate = folder / "forward.png"
    scene.render.filepath = str(plate)
    bpy.ops.render.render(write_still=True)
    # Cycles writes timing and scene metadata even with stamping disabled.
    # Copy complete PNG chunks to preserve the compressed pixels and their CRCs.
    data = plate.read_bytes()
    clean = bytearray(data[:8])
    offset = 8
    while offset < len(data):
        end = offset + 12 + int.from_bytes(data[offset : offset + 4], "big")
        if data[offset + 4 : offset + 8] not in (b"tEXt", b"iTXt", b"zTXt"):
            clean.extend(data[offset:end])
        offset = end
    plate.write_bytes(clean)

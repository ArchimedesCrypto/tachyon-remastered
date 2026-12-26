"""E14 sector and TNS clean plates. Blender 3.3.1, plus host Python with Pillow.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/sector_stills.py -- all
Use individual scene names instead of all, or append --draft for local proofs.
"""

import argparse
from pathlib import Path
import subprocess
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import briefing, celestial, stage, stills
from tools.studio.campaign_stills import craft, fire, sky, ICE, RUST, VIOLET


def loading_vegas(s):
    sky(s, 81, VIOLET, (1.12, 0.13, 1.04), True)
    craft(s, "colony_station", 0.331, 0.669, 0.55, (-16, -25, 13), -12, 40)
    craft(s, "luxury_liner", 0.619, 0.304, 0.616, (18, 17, 8), -7, 2)
    craft(s, "merc_piranha", 0.765, 0.747, 0.286, (16, 14, 10), 17, -12, 4)


def loading_quarantine(s):
    celestial.space(s, 334, (0.105, 0.31, 0.077), (0.84, 0.51, 0.067))
    briefing.light(s, (0.98, 0.84, 0.48), (0.21, 1, 0.52))
    craft(s, "medical_facility", 0.666, 0.705, 0.534, (16, -20, 11), 9, 37)
    craft(s, "haven", 0.349, 0.33, 0.535, (-22, 14, 9), -10, 0, 6)
    for x, y, width, depth in ((0.864, 0.222, 0.122, -16), (0.726, 0.31, 0.07, 6),
                              (0.651, 0.366, 0.043, 24)):
        craft(s, "nav_buoy", x, y, width, (14, -18, 6), 8, depth)


def loading_arena(s):
    sky(s, 145, ICE)
    craft(s, "tunnel_asteroid", 0.715, 0.678, 0.453, (-2, 22, 1), -22, 44)
    craft(s, "accelerator_ring", 0.263, 0.557, 0.402, (12, 21, 5), 19, 9)
    craft(s, "phoenix", 0.263, 0.557, 0.24, (-10, 15, 6), -26, -1, 4)
    craft(s, "battleaxe", 0.618, 0.255, 0.377, (15, 16, 10), 14, -14, 2.8)


def news_pirate_raid(s):
    sky(s, 341, RUST)
    stills.belt(s, 72, [(0.115, 0.842, 0.141, 36), (0.883, 0.491, 0.125, 39),
                         (0.54, 0.153, 0.081, 22)])
    tern = craft(s, "tern", 0.566, 0.684, 0.646, (-19, -13, 8), -12, 26)
    fire(craft(s, "pirate_manta", 0.256, 0.292, 0.386, (-13, 18, 12), -19, -12, 4), tern)
    fire(craft(s, "pirate_shrike", 0.766, 0.209, 0.275, (11, 17, 7), 18, 7, 4), tern)


def news_hypergate(s):
    celestial.space(s, 418, (0.036, 0.024, 0.15), (0.27, 0.33, 0.68))
    stills.transit(s, (-11, -19, 4), -17, (0.329, 0.585), 0.504)
    craft(s, "galspan_cruiser", 0.644, 0.255, 0.57, (20, -14, 8), 7, -6)
    craft(s, "galspan_cruiser", 0.778, 0.777, 0.288, (21, -14, 8), 7, 18)
    craft(s, "galspan_cruiser", 0.67, 0.594, 0.19, (22, -14, 8), 7, 24)
    briefing.light(s, (0.91, 0.83, 1), (0.28, 0.57, 1))


def news_carrier_fleet(s):
    sky(s, 92, RUST)
    s.view_settings.exposure = -0.67
    craft(s, "bora_station", 0.7, 0.72, 0.49, (15, -22, 12), 8, 43)
    craft(s, "bora_destroyer", 0.235, 0.767, 0.34, (-19, 13, 8), -9, 19)
    craft(s, "bora_carrier", 0.406, 0.332, 0.666, (-20, 14, 9), -9, -4)
    craft(s, "bora_destroyer", 0.83, 0.212, 0.232, (-21, 13, 8), -9, 12)


SCENES = {f.__name__: f for f in (
    loading_vegas, loading_quarantine, loading_arena,
    news_pirate_raid, news_hypergate, news_carrier_fleet,
)}


def render(name, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, 640 if draft else 2880, 4 if draft else 64, "OPTIX")
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_auto_tile = False
    scene.view_settings.exposure = -1.16
    scene.camera.location = (0, -74, 0)
    scene.camera.data.lens = 67
    scene.camera.data.shift_y = 0
    scene.camera.data.clip_end = 1024
    SCENES[name](scene)
    path = ROOT / ".local/sector-stills" / (name + (".draft.png" if draft else ".png"))
    scene.render.filepath = str(path)
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(name)
    if not draft:
        # Discard Blender's file and scene metadata without resampling.
        subprocess.run([
            "python", "-c",
            "from PIL import Image; import sys; im = Image.open(sys.argv[1]); "
            "im.load(); im.info.clear(); im.save(sys.argv[2])",
            str(path), str(briefing.STUDIES / "stills/r01" / path.name),
        ], check=True)


if __name__ == "__main__":
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use background Blender with --factory-startup")
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+", choices=["all", *SCENES])
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for name in SCENES if "all" in args.names else args.names:
        render(name, args.draft)

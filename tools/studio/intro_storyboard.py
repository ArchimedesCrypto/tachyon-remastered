"""E15.3 storyboard interpretations of the seven sequences in docs/intro-pilot.md.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/intro_storyboard.py -- all
Replace all with one shot stem or append --draft for local proofs. Host Python
with Pillow on PATH exports the centered pair. To rebuild just the contact sheet:
python tools/studio/intro_storyboard.py --sheet
"""

import argparse
from pathlib import Path
from random import Random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / ".local/intro-storyboard"
PACK = ROOT / "assets/studies/cinematics/r01"


# Shot 1 is the ident. The pilot covers the first half of shot 3.
def gate(s):
    """2, orbital reveal and jump."""
    celestial.space(s, 418, (0.028, 0.06, 0.15), (0.18, 0.4, 0.8))
    celestial.globe(s, 77, 0.03, 0.07, 0.43, 155, *briefing.PELAGIC)
    stills.transit(s, (-13, -22, 5), -15, (0.64, 0.52), 0.39)
    craft(s, "kite", (-13, 19, 8), -9, (0.325, 0.31), 0.274, 0, 6)
    craft(s, "phoenix", (-10, 20, 6), -12, (0.357, 0.57), 0.102, 14, 5)
    briefing.light(s, (0.76, 0.86, 1), (0.22, 0.49, 1))


def patrol(s):
    """3, closing on the flat deck and swept capital hulls."""
    celestial.space(s, 99, (0.15, 0.019, 0.009), (0.65, 0.13, 0.04))
    craft(s, "galspan_carrier", (-24, -12, 9), 6, (0.416, 0.652), 0.528, 42)
    craft(s, "galspan_cruiser", (-21, -13, 8), 6, (0.703, 0.35), 0.308, 20)
    craft(s, "poseidon", (-16, -9, 9), 10, (0.33, 0.24), 0.245, 0, 6)
    for x, y, size in [(0.54, 0.17, 0.099), (0.685, 0.73, 0.08), (0.78, 0.66, 0.06)]:
        craft(s, "kite", (-19, -9, 8), 8, (x, y), size, 9, 5)
    briefing.light(s, (1, 0.88, 0.8), (1, 0.35, 0.13))


def raiders(s):
    """4–5, incoming attack and low sweep past machinery and rocks."""
    celestial.space(s, 47, (0.18, 0.04, 0.009), (0.72, 0.25, 0.06))
    stills.belt(
        s,
        47,
        [
            (0.03, 0.19, 0.32, -16),
            (0.98, 0.86, 0.33, -9),
            (0.14, 0.67, 0.14, 26),
            (0.84, 0.19, 0.15, 31),
            (0.37, 0.91, 0.06, 46),
            (0.65, 0.26, 0.08, 38),
        ],
    )
    craft(s, "orbital_shipyard", (18, -21, 7), 14, (0.26, 0.76), 0.18, 110)
    craft(s, "sable", (14, -15, 9), 9, (0.492, 0.48), 0.354, 0, 5)
    craft(s, "cutlass", (17, -14, 9), -9, (0.735, 0.827), 0.18, 17, 5)
    craft(s, "mace", (13, -18, 7), -23, (0.261, 0.18), 0.162, 12, 4)
    briefing.light(s, (1, 0.69, 0.38), (1, 0.23, 0.053))


def dogfight(s):
    """6, crossing attack runs and hot impact."""
    celestial.space(s, 334, (0.19, 0.012, 0.003), (0.85, 0.12, 0.023))
    craft(s, "galspan_station", (14, -22, 8), 12, (0.44, 0.72), 0.175, 95)
    craft(s, "kite", (-15, 16, 10), -21, (0.345, 0.314), 0.325, 0, 8)
    craft(s, "phoenix", (-19, 12, 7), -13, (0.24, 0.81), 0.16, 18, 6)
    craft(s, "battleaxe", (18, -10, 8), -24, (0.705, 0.674), 0.27, 24, 6)
    craft(s, "warhammer", (17, 13, 10), 19, (0.755, 0.225), 0.198, 9, 6)
    briefing.light(s, (1, 0.75, 0.58), (1, 0.21, 0.045))
    hit = celestial.plane(s, 0.604, 0.616, 17)[0]
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.32, location=hit)
    mat = bpy.data.materials.new("Impact")
    bpy.context.object.data.materials.append(mat)
    g = celestial.Shader(mat)
    g.wire(g.node("OutputMaterial").inputs[0], g.glow((1, 0.44, 0.09, 1), 280))
    rng = Random(755)
    for _ in range(46):
        tip = hit + Vector((rng.gauss(0, 3), rng.uniform(-2, 2), rng.gauss(0, 2)))
        t = rng.random()
        briefing.pulse(
            hit, tip, rng.uniform(0.006, 0.024), t, t + rng.uniform(0.02, 0.2)
        )
    for x, y, u, v in [
        (0.42, 0.38, 0.604, 0.616),
        (0.68, 0.24, 0.26, 0.82),
        (0.29, 0.73, 0.92, 0.99),
        (0.65, 0.66, 0.04, 0.12),
    ]:
        a = celestial.plane(s, x, y, 5)[0]
        b = celestial.plane(s, u, v, 17)[0]
        for start in (0.21, 0.68):
            briefing.pulse(a, b, 0.032, start, start + 0.16)


def finale(s):
    """7, cold title palette interpreted as a text-free horizon."""
    celestial.space(s, 6, (0.023, 0.058, 0.121), (0.22, 0.42, 0.8))
    celestial.globe(
        s,
        317,
        0.39,
        -1.53,
        2.45,
        190,
        (0.002, 0.006, 0.02),
        (0.012, 0.028, 0.056),
        (0.08, 0.14, 0.21),
        (0.15, 0.79, 2.8),
    )
    craft(s, "kite", (-18, 15, 6), -8, (0.526, 0.57), 0.466, 0, 5)
    briefing.picture.light(s, "Dawn", 105000, (12, 24, 9), 8, (0.31, 0.61, 1))


SHOTS = {
    "shot01_gate_approach": gate,
    "shot02_galspan_patrol": patrol,
    "shot03_bora_raiders": raiders,
    "shot04_dogfight_flash": dogfight,
    "shot05_finale_horizon": finale,
}


def render(name, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, 960 if draft else 3840, 4 if draft else 48, "OPTIX", "16:9")
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_auto_tile = False
    scene.view_settings.exposure = -0.88
    scene.camera.location = (0, -74, 0)
    camera = scene.camera.data
    camera.sensor_width, camera.lens, camera.shift_y = 48, 72, 0
    camera.clip_end = 1024
    SHOTS[name](scene)
    scene.render.filepath = str(LOCAL / (name + (".draft.png" if draft else ".png")))
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(name)
    if not draft:
        subprocess.run(["python", __file__, "--export", name], check=True)


def export(name):
    from PIL import Image

    with Image.open(LOCAL / f"{name}.png") as raw:
        wide = raw.convert("RGB")
    wide.info.clear()
    wide.save(PACK / f"{name}_16x9.png")
    wide.crop((480, 0, 3360, 2160)).save(PACK / f"{name}_4x3.png")


def sheet():
    from PIL import Image

    names = list(SHOTS)
    names.insert(1, "intro_shot")
    board = Image.new("RGB", (1920, 1080), (10, 13, 18))
    for i, name in enumerate(names):
        with Image.open(PACK / f"{name}_16x9.png") as image:
            board.paste(
                image.resize((624, 351), Image.Resampling.LANCZOS),
                (12 + 636 * (i % 3), 183 + 363 * (i // 3)),
            )
    board.save(LOCAL / "sheet.png")


if __name__ == "__main__":
    LOCAL.mkdir(parents=True, exist_ok=True)
    if "--" in sys.argv:
        import bpy
        from mathutils import Vector

        sys.path.insert(0, str(ROOT))
        from tools.studio import briefing, celestial, stage, stills
        from tools.studio.briefing import ship as craft

        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("shot", choices=["all", *SHOTS])
        parser.add_argument("--draft", action="store_true")
        args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
        if not bpy.app.background or "--factory-startup" not in sys.argv:
            parser.error("Use Blender -b --factory-startup")
        for name in SHOTS if args.shot == "all" else [args.shot]:
            render(name, args.draft)
        if args.shot == "all" and not args.draft:
            subprocess.run(["python", __file__, "--sheet"], check=True)
    elif sys.argv[1:] == ["--sheet"]:
        sheet()
    elif len(sys.argv) == 3 and sys.argv[1] == "--export" and sys.argv[2] in SHOTS:
        export(sys.argv[2])
    else:
        sys.exit(__doc__)

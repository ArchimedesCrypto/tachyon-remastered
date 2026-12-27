"""E14.2 comm portraits: Jake and five speakers with four-frame talk loops.

python -m tools.studio.portraits render all          512 pixel plates
python -m tools.studio.portraits render jakeface --draft
python -m tools.studio.portraits compare --archive PATH

Blender 3.3.1 draws the plates at twice their final size. The host adds bloom, the
comm raster and the rounded window. Comparison sheets hold retail pixels, so they are
written under .local and never belong in Git.

Retail comm frames carry 30 fixed scanlines and white static. The plates keep both at
about half strength. JAKEFACE is a clean cockpit view and stays clean.
"""

import argparse
from pathlib import Path
import subprocess
import sys
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

STUDIES = ROOT / "assets/studies/portraits/r01"
LOCAL = ROOT / ".local/portrait-study"
SIZE = 512
RADIUS = 14.5 / 128
# Scanline depth and static level of each speaker, after the retail quartets
SPEAKERS = {
    "agtspk": (0.075, 1.0),
    "galgen": (0.04, 0.6),
    "solcom": (0.085, 1.0),
    "piraspk": (0.08, 1.0),
    "cathspk": (0.065, 1.0),
}
TALK = {speaker: tuple(f"{speaker}{k}" for k in range(1, 5)) for speaker in SPEAKERS}
NAMES = ("jakeface", *sum(TALK.values(), ()))
LINES = 30


def studio(name, draft):
    import bpy
    from tools.studio import comm_pilots
    from tools.studio.relief import Rig

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    r, c = scene.render, scene.cycles
    r.engine = "CYCLES"
    r.resolution_x = r.resolution_y = SIZE if draft else SIZE * 2
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.use_stamp = False
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    c.device = "GPU"
    c.samples = 24 if draft else 96
    c.use_adaptive_sampling = False
    c.use_denoising = True
    c.denoiser = "OPTIX"
    c.max_bounces = 6
    c.sample_clamp_indirect = 4
    c.seed = 14
    rig = Rig(scene)
    comm_pilots.PEOPLE[name](rig)
    return rig


def draw(names, draft):
    """Blender side: one raw plate per requested name."""
    import bpy

    for name in names:
        rig = studio(name, draft)
        rig.scene.render.filepath = str(LOCAL / "raw" / f"{name}.png")
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(name)


def window(size=SIZE):
    """Antialiased coverage of the rounded comm window."""
    from PIL import Image

    n = size * 8
    v = np.maximum(np.abs(np.arange(n) + 0.5 - n / 2) - n * (0.5 - RADIUS), 0)
    solid = np.hypot(v[:, None], v) <= n * RADIUS
    return Image.fromarray((solid * 255).astype(np.uint8)).resize((size, size), Image.BOX)


def bezel_glow():
    far = np.abs(np.arange(SIZE) + 0.5 - SIZE / 2)
    edge = np.maximum(far[:, None], far) - SIZE / 2 + 26
    return 0.03 * np.exp(-((edge / 7) ** 2))


def raster(a, seed, depth=0.07, static=1.0):
    """Retail scanlines over a fine raster, white static and the inner bezel glow."""
    y = np.arange(SIZE)[:, None] + 0.5
    rng = np.random.default_rng(seed)
    lines = 1 + depth * np.cos(2 * np.pi * LINES * (y - 2) / SIZE) + 0.025 * np.cos(np.pi * y / 2)
    coarse = rng.normal(0, 0.017, (SIZE // 2, SIZE // 2)).repeat(2, 0).repeat(2, 1)
    grain = coarse + rng.normal(0, 0.014, (SIZE, SIZE)) + rng.normal(0, 0.006, (SIZE, 1))
    bezel = bezel_glow()
    return a * lines[..., None] + (static * grain + bezel)[..., None] * (0.92, 1.0, 1.04)


def loop_raster(a, phase):
    """Later pilot sets advance the fine raster by a row per talk frame."""
    y = np.arange(SIZE)[:, None] + 0.5
    rng = np.random.default_rng(20 + phase)
    fine = 1 + 0.05 * np.cos(np.pi * (y + phase) / 2)
    band = 1 + 0.05 * np.exp(-(((y - (97 + 173 * phase) % SIZE) / 26) ** 2))
    grain = rng.normal(0, 0.011, (SIZE, SIZE)) + rng.normal(0, 0.008, (SIZE, 1))
    bezel = bezel_glow()
    return a * (fine * band)[..., None] + (grain + bezel)[..., None] * (0.92, 1.0, 1.04)


def scanlines(a):
    y = np.arange(SIZE) + 0.5
    return a * (1 + .065 * np.cos(2 * np.pi * LINES * (y - 2) / SIZE))[:, None, None]


def finish(name, target):
    """Host side: bloom, comm raster, vignette and window. No metadata is kept."""
    from PIL import Image, ImageFilter

    with Image.open(LOCAL / "raw" / f"{name}.png") as image:
        image = image.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    if name.startswith("obuspk"):
        # The clean Sol feed bypasses bloom as well as the transmission effects.
        image.info.clear()
        image.putalpha(window())
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target, optimize=True)
        return
    a = np.asarray(image, float) / 255
    hot = a * np.clip(a.max(2, keepdims=True) * 2.2 - 1.2, 0, 1) * (np.ptp(a, 2)[..., None] + 0.15)
    bloom = 0
    for radius, gain in ((4, 0.4), (14, 0.35)):
        soft = Image.fromarray((np.clip(hot, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
        bloom = bloom + gain * np.asarray(soft, float) / 255
    a = 1 - (1 - a) * (1 - np.clip(bloom, 0, 1))
    if name[:-1] in SPEAKERS:
        a = raster(a, zlib.crc32(name.encode()), *SPEAKERS[name[:-1]])
    elif name != "jakeface":
        phase = ("abcd" if name.startswith("wing2sp") else "1234").index(name[-1])
        a = scanlines(loop_raster(a, phase))
    result = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    result.putalpha(window())
    target.parent.mkdir(parents=True, exist_ok=True)
    result.save(target, optimize=True)


def render(names, draft):
    from tools.probe import blender_path

    (LOCAL / "raw").mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(blender_path()), "-b", "--factory-startup", "--python-exit-code", "1",
         "-P", str(Path(__file__)), "--", *names, *(["--draft"] if draft else [])],
        check=True, stdout=subprocess.DEVNULL,
    )
    for name in names:
        finish(name, (LOCAL / "draft" if draft else STUDIES) / f"{name}.png")


def compare(archive):
    """Private sheet: retail frames beside their replacements."""
    import io

    from PIL import Image, ImageDraw, ImageFont

    from tachyon.archive import Region, directory

    def retail(name):
        # Index zero is the key outside the rounded window.
        with Image.open(io.BytesIO(entries[f"{name.upper()}.PCX"])) as image:
            result = image.convert("RGB")
            result.putalpha(image.point([0] + [255] * 255, "L"))
        return result.resize((SIZE, SIZE), Image.NEAREST)

    with archive.open("rb") as stream:
        _, found = directory(Region(stream, "archive", 0, archive.stat().st_size))
        entries = {f"{n.upper()}.PCX": found[f"{n.upper()}.PCX"] for n in NAMES}
        entries = {name: entry.read(0, entry.size) for name, entry in entries.items()}

    gap, head = 24, 56
    large, small = ImageFont.load_default(28), ImageFont.load_default(20)

    def sheet(path, title, rows):
        """Rows hold (name, caption, enhanced) cells of one size."""
        cell = SIZE + gap
        size = gap + cell * len(rows[0]), 70 + (cell + head) * len(rows)
        page = Image.new("RGB", size, (24, 26, 30))
        pen = ImageDraw.Draw(page)
        pen.text((gap, 20), title, (238, 238, 238), large)
        for j, row in enumerate(rows):
            for i, (name, caption, enhanced) in enumerate(row):
                x, y = gap + i * cell, 70 + j * (cell + head)
                tint = (120, 235, 140) if enhanced else (240, 180, 90)
                pen.text((x + 6, y + 18), caption, tint, small)
                if enhanced:
                    with Image.open(STUDIES / f"{name}.png") as image:
                        plate = image.convert("RGBA")
                else:
                    plate = retail(name)
                page.paste(plate, (x, y + head), plate)
        path.parent.mkdir(parents=True, exist_ok=True)
        page.save(path)
        print(path)

    old, new = "PREVIOUS  2000 retail, 128 x 128", "ENHANCED  512 x 512 Cycles"
    rows = [[(n, f"{n.upper()}  {label}", bright) for bright, label in ((False, old), (True, new)) for n in loop]
            for loop in (*TALK.values(), NAMES[:1])]
    sheet(LOCAL / "wave12a_compare.png", "E14.2 comm portraits. Retail frames left, their enhanced frames right", rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("render")
    make.add_argument("names", nargs="+", choices=("all", *NAMES))
    make.add_argument("--draft", action="store_true")
    check = commands.add_parser("compare")
    check.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "compare":
        return compare(args.archive)
    names = NAMES if "all" in args.names else args.names
    render(names, args.draft)


if __name__ == "__main__":
    if "bpy" in sys.modules or "--factory-startup" in sys.argv:
        given = sys.argv[sys.argv.index("--") + 1 :]
        draw([n for n in given if n != "--draft"], "--draft" in given)
    else:
        main()

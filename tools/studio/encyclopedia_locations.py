"""Build the eight interior pairs with python -m tools.studio.encyclopedia_locations."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


ROOT = Path(__file__).resolve().parents[2]
ROOMS = ROOT / "assets/studies/rooms/r01/wide"
OUTPUT = ROOT / "assets/studies/encyclopedia_locations/r01"
PREVIEW = ROOT / ".local/encyclopedia-locations"
# Room and camera bounds in the 3840 x 2160 wide studies.
LOCATIONS = {
    "agt": ("europa", (360, 0, 3432, 1920)),
    "bora": ("bora", (320, 0, 3520, 2000)),
    "brdisp": ("bora_dispatch", (384, 0, 3456, 1920)),
    "gsdisp": ("galspan_dispatch", (0, 0, 3200, 2000)),
    "gspan": ("galspan", (240, 0, 3440, 2000)),
    "hub": ("alpha", (320, 0, 3520, 2000)),
    "myst": ("quarantine", (320, 160, 3520, 2160)),
    "vegas": ("vegas", (320, 0, 3520, 2000)),
}
# Retail location plates have a 256 x 160 scene above unused palette fill.
SCENE = (512, 320)


def schematic(room):
    """Trace architectural edges at double resolution, lifting detail in shadow."""
    gray = room.convert("L").point([round(255 * (i / 255) ** 0.55) for i in range(256)])
    light = np.asarray(gray.filter(ImageFilter.GaussianBlur(1.25)), dtype=float)
    dy, dx = np.gradient(light)
    strength = np.hypot(dx, dy)

    # Keep only local peaks across each edge so broad shadows don't become strokes.
    horizontal = abs(dx) > abs(dy)
    peaks = np.ones_like(horizontal)
    for step in (-1, 1):
        neighbor = np.where(horizontal, np.roll(strength, step, 1), np.roll(strength, step, 0))
        peaks &= strength >= neighbor
    ink = np.clip((strength - 3) / 9, 0, 1) * peaks
    core = Image.fromarray((ink * 255).astype("uint8"))
    strokes = Image.blend(core, core.filter(ImageFilter.MaxFilter(3)), 0.58)
    lines = strokes.resize(SCENE, Image.Resampling.LANCZOS)
    glow = np.asarray(lines.filter(ImageFilter.GaussianBlur(2))) / 255

    # Match the ship plates' phosphor, scan lines and drafting grid.
    row, col = np.indices(SCENE[::-1])
    grid = ((row % 32 == 0) | (col % 32 == 0)) * 0.08 + (row % 3 == 0) * 0.035
    rgb = (1 + grid[..., None]) * (8, 34, 83)
    rgb += np.asarray(gray.resize(SCENE))[..., None] / 255 * (0, 18, 41)
    rgb += glow[..., None] * (30, 94, 132)
    rgb += np.asarray(lines)[..., None] / 255 * (170, 194, 186)
    return Image.fromarray(rgb.clip(0, 255).astype("uint8"))


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    sheets = {key: Image.new("RGB", (1024, 560), "#040812") for key in "ab"}
    for index, (name, (source, bounds)) in enumerate(LOCATIONS.items()):
        with Image.open(ROOMS / f"{source}.png") as original:
            room = original.convert("RGB").resize((1024, 640), Image.Resampling.LANCZOS, box=bounds)
        beauty = room.resize(SCENE, Image.Resampling.LANCZOS).filter(ImageFilter.UnsharpMask(1, 85, 3))
        for key, scene in (("a", schematic(room)), ("b", beauty)):
            plate = Image.new("RGB", (512, 512), "#040812")
            plate.paste(scene, (0, 96))
            plate.save(OUTPUT / f"{key}_{name}.png")
            x, y = index % 4 * 256, index // 4 * 280
            sheet = sheets[key]
            sheet.paste(plate.resize((256, 256), Image.Resampling.LANCZOS), (x, y))
            ImageDraw.Draw(sheet).text((x + 8, y + 260), f"{name.upper()} / {source}", fill="#a4cbef")
    for key, sheet in sheets.items():
        sheet.save(PREVIEW / f"{key}_sheet.png")


if __name__ == "__main__":
    main()

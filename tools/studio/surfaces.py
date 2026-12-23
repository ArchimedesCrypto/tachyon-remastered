"""Generate original opaque flight-study materials from clean Blender images."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.finishes import FINISHES, rgb, texture

# All dimensions below are authored on an original 1024 x 512 plate.
PAINT = {name: np.array(rgb(values[0]), dtype=np.float32) for name, values in FINISHES.items()}


def build_finish(variant):
    rng = np.random.default_rng(2507 + variant)
    y, x = np.mgrid[0:512, 0:1024].astype(np.float32) + 0.5
    image = np.zeros((512, 1024, 3), dtype=np.float32)
    image[:] = PAINT[("Lagoon", "Pearl", "Copper")[variant]]

    def fill(mask, name, gain=1.0):
        image[mask] = PAINT[name] * gain

    def bevel(px, py, w, h, cut):
        u = np.abs(x - px) - 0.5 * w
        v = np.abs(y - py) - 0.5 * h
        return np.maximum(np.maximum(u, v), (u + v + cut) * 0.707107)

    def hatch(cx, cy, w, h, base, cut=9):
        r = bevel(cx, cy, w, h, cut)
        fill(r < 3.0, "Ink", 0.55)
        fill(r < 1.2, "Titanium")
        fill(r < 0, base)
        fill((r < -1) & (r > -3) & (y >= cy), "Pearl", 0.85)
        fill((r < -4) & (r > -5.8), "Ink", 0.80)
        for sx in (-1, 1):
            for sy in (-1, 1):
                radius = (x - cx - sx * (w * 0.5 - 13)) ** 2 + (y - cy - sy * (h * 0.5 - 12)) ** 2
                fill(radius < 7, "Ink", 0.4)
                fill(radius < 2.75, "Titanium")

    # A continuous topcoat runs over fitted panels and stops at the service bays.
    diagonal = x - y * 0.37
    if variant == 0:
        fill((diagonal > 342) & (diagonal < 532), "Pearl")
        fill((diagonal > 550) & (diagonal < 615), "Copper")
        fill((diagonal > 303) & (diagonal < 316), "Titanium")
    elif variant == 1:
        fill((y > 76) & (y < 174), "Lagoon")
        fill((y > 183) & (y < 203), "Copper")
        fill((y > 338) & (y < 345), "Lagoon")
    else:
        fill((diagonal > 85) & (diagonal < 324), "Ink")
        fill((diagonal > 334) & (diagonal < 353), "Pearl")
        fill((diagonal > 680) & (diagonal < 786), "Ceramic")

    for cx, cy, w, h, cut in [
        (128, 160, 248, 312, 19),
        (128, 416, 248, 184, 12),
        (509, 88, 498, 169, 20),
        (372, 296, 222, 230, 16),
        (625, 296, 268, 230, 16),
        (510, 464, 498, 88, 11),
        (892, 228, 248, 448, 14),
        (892, 484, 248, 48, 7),
    ]:
        r = bevel(cx, cy, w, h, cut)
        image[r < 0] *= rng.uniform(0.91, 1.045)
        image[(r < 1.8) & (r > -0.3)] *= 0.35
        image[(r <= -0.3) & (r > -2.0) & (y < cy)] *= 1.28
        image[(r <= -0.3) & (r > -2.0) & (y >= cy)] *= 0.72
        for sx in (-1, 1):
            for sy in (-1, 1):
                d = (x - cx - sx * (w / 2 - 14)) ** 2 + (y - cy - sy * (h / 2 - 14)) ** 2
                fill(d < 6, "Ink", 0.54)
                fill(d < 2, "Titanium", 1.1)

    hatch(128, 146, 177, 176, "Ink", 15)
    for step in range(12):
        yy = 79 + step * 12
        fill(bevel(128, yy, 132, 8, 2) < 0, "Titanium", 0.68)
        fill(bevel(128, yy + 2, 132, 3, 1) < 0, "Ceramic", 0.9)
        fill(bevel(128, yy - 2, 132, 3, 1) < 0, "Ink", 0.37)
    hatch(888, 305, 192, 145, "Titanium", 15)
    fill(bevel(888, 305, 128, 70, 10) < 0, "Ink")
    for n in range(5):
        fill(bevel(840 + n * 24, 305, 10, 42, 3) < 0, "Copper" if n == 4 else "Ceramic")

    # Inspection ticks, fasteners and a paired chevron, all drawn at authored scale.
    for n in range(17):
        u = 350 + n * 9
        fill((abs(x - u) < 2) & (y > 432) & (y < 432 + (30 if n % 4 == 0 else 15)), "Ink")
    for offset in (0, 41):
        d = x - 660 + np.abs(y - 294) * 0.60 - offset
        fill((d >= 0) & (d < 18) & (np.abs(y - 294) < 44), "Ink" if variant == 1 else "Pearl")
    for n in range(5):
        mask = (x > 802 + n * 20) & (x < 815 + n * 20) & (y > 64) & (y < 80)
        fill(mask, "Ink")
    lines = rng.normal(0, 0.007, (512, 1, 1)).astype(np.float32)
    grain = rng.normal(0, 0.009, (512, 1024, 1)).astype(np.float32)
    image *= 1 + lines + grain
    return np.ascontiguousarray(np.rot90(image) if variant == 0 else image)


def main(directory):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Generate finishes in a fresh background Blender instance")
    for index, name in enumerate(("lagoon", "ceramic", "copper")):
        path = directory / (name + ".png")
        if path.exists():
            raise FileExistsError(path)
        image = texture(name, build_finish(index))
        image.filepath_raw = str(path)
        image.save()


if __name__ == "__main__":
    main(Path(sys.argv[-1]).resolve())

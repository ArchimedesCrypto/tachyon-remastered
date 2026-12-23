"""Independent Blender surface studies with headroom for legacy vertex lighting."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.finishes import texture
from tools.studio.surfaces import build_finish


def detail(name):
    y, x = np.mgrid[0:512, 0:512].astype(np.float32) + 0.5
    image = np.zeros((512, 512, 3), dtype=np.float32)
    rng = np.random.default_rng(4706)
    grain = rng.normal(0, 0.007, x.shape).astype(np.float32)
    brushed = rng.normal(0, 0.016, (512, 1)).astype(np.float32)
    border = np.minimum(np.minimum(x, 512 - x), np.minimum(y, 512 - y))
    if name == "glass":
        # Smoked glazing and narrow reflection bands on an independent instrument panel.
        arch = np.power(np.abs(x - 245) / 290, 2.5)
        v = y + 48 * arch + 0.18 * x
        image[:] = [0.058, 0.159, 0.214]
        image *= (1 - 0.66 * arch)[..., None]
        image += (np.exp(-((v - 385) ** 2) / 3800) * 0.73 + np.exp(-((v - 320) ** 2) / 144) * 0.33)[
            ..., None
        ] * [0.10, 0.24, 0.31]
        image += (np.exp(-((x - 114) ** 2) / 780) * 0.27)[..., None] * [0.26, 0.46, 0.48]
        image[(x < 19) | (x > 493)] = [0.11, 0.16, 0.19]
        image[(x > 19) & (x < 23)] = [0.73, 0.38, 0.17]
        image[(x > 484) & (x < 490)] = [0.44, 0.51, 0.55]
        image[border < 4] = [0.04, 0.054, 0.06]
    elif name in ("ink", "rail"):
        image[:] = [0.17, 0.194, 0.226] if name == "ink" else [0.38, 0.403, 0.42]
        image *= (1.0 + 0.19 * np.cos(x * np.pi / 128) + 0.10 * np.cos(x * np.pi / 32) + brushed)[
            ..., None
        ]
        for sx in [2, 84, 192, 320, 428, 510]:
            image[np.abs(x - sx) < 5] *= 0.45
            image[np.abs(x - sx - 3) < 1.2] *= 2.2
            for sy in [24, 182, 330, 488]:
                dot = (x - sx - 12) ** 2 + (y - sy) ** 2
                image[dot < 22] = [0.048, 0.06, 0.065]
                image[dot < 10] = [0.35, 0.38, 0.38]
        if name == "ink":
            for sy in range(98, 413, 17):
                image[(np.abs(y - sy) < 5) & (np.abs(x - 256) < 48)] = [0.042, 0.058, 0.071]
                image[(np.abs(y - sy + 3) < 1.6) & (np.abs(x - 256) < 42)] = [0.23, 0.30, 0.33]
        else:
            image[(y > 401) & (y < 436)] = [0.063, 0.268, 0.349]
            image[(y > 442) & (y < 450)] = [0.69, 0.27, 0.12]
    elif name == "ivory":
        image[:] = [0.623, 0.615, 0.59]
        image *= (0.974 + 0.04 * np.cos(x * 0.013) + brushed * 0.42)[..., None]
        for u, v, w, h in [(132, 151, 248, 286), (384, 151, 240, 286), (256, 400, 496, 192)]:
            dx, dy = np.abs(x - u) - w * 0.5, np.abs(y - v) - h * 0.5
            edge = np.maximum(np.maximum(dx, dy), (dx + dy + 15) * 0.707)
            image[np.abs(edge) < 1.4] *= 0.42
            image[(edge < -2) & (edge > -3.5) & (y > v)] *= 1.15
            for sx in (-1, 1):
                for sy in (-1, 1):
                    dot = (x - u - sx * (w * 0.5 - 16)) ** 2 + (y - v - sy * (h * 0.5 - 16)) ** 2
                    image[dot < 6] = [0.12, 0.16, 0.18]
        image[(x > 31) & (x < 47)] = [0.07, 0.265, 0.32]
        image[(x > 51) & (x < 56)] = [0.61, 0.26, 0.10]
        for i in range(7):
            image[(x > 386 + i * 12) & (x < 394 + i * 12) & (y > 396) & (y < 425)] = [0.15, 0.22, 0.24]
    else:
        raise ValueError(name)
    return np.clip(image + grain[..., None], 0.01, 0.78)


def main(directory):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use a new Blender process")
    names = ("lagoon", "ceramic", "copper", "ivory", "ink", "rail", "glass")
    for index, name in enumerate(names):
        path = directory / (name + ".png")
        if path.exists():
            raise FileExistsError(path)
        if index < 3:
            base = build_finish(index)
            # Compress luminous areas instead of lowering the dark mechanical paint.
            values = base / (1 + 0.57 * np.maximum(base - 0.13, 0))
        else:
            values = detail(name)
        image = texture(name, values)
        image.filepath_raw = str(path)
        image.save()


if __name__ == "__main__":
    main(Path(sys.argv[-1]).resolve())

"""Procedural astronomical illustration for the interactive navigation screen.

Positions are screen regions served by the game. The catalogue points, paths,
selection rings and type are separate, interactive draws. The illustration
contains no baked routes and never reads any installed art.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from .atmosphere import ease, fBm, rgb

# Center, two scale lengths, inclination, arm count, winding, gas and starlight.
# A zero arm count describes the irregular shell of an expanding remnant.
CLOUDS = (
    (101, 112, 85, 53, -32, 3, 4.5, (41, 91, 195), (148, 213, 255)),
    (257, 113, 94, 80, 24, 2, -4.1, (125, 54, 147), (253, 136, 95)),
    (464, 138, 99, 65, 51, 0, 0.9, (38, 47, 164), (23, 193, 236)),
    (224, 258, 88, 32, -18, 2, 2.8, (14, 102, 144), (246, 156, 81)),
    (321, 335, 107, 57, 43, 4, 4.9, (152, 74, 39), (255, 215, 129)),
    (95, 341, 79, 81, 13, 0, 1.9, (140, 24, 78), (255, 110, 45)),
    (539, 313, 84, 97, -27, 0, 1.4, (19, 100, 106), (212, 223, 134)),
)


def cloud(canvas, scale, design, seed):
    cx, cy, rx, ry, angle, count, twist, gas, stars = design
    span = max(rx, ry) * 1.1
    lo = max(int((cx - span) * scale), 0)
    hi = min(int((cx + span) * scale), canvas.shape[1])
    top = max(int((cy - span) * scale), 0)
    end = min(int((cy + span) * scale), canvas.shape[0])
    x = (np.arange(lo, hi, dtype="f") + 0.5) / scale - cx
    y = (np.arange(top, end, dtype="f")[:, None] + 0.5) / scale - cy
    ca, sa = np.float32(np.cos(np.deg2rad(angle))), np.float32(np.sin(np.deg2rad(angle)))
    u, v = (ca * x - sa * y) / rx, (sa * x + ca * y) / ry
    radius = np.hypot(u, v)
    limit = 1 - ease(0.61, 1.064, radius)
    px, py = u * 0.373 + 0.41, v * 0.373 + 0.52
    # Domain advection controls both the dark dust and the ionized envelope.
    r = fBm(px, py, 5, 5, seed, 5)
    s = fBm(px, py, 4, 6, seed + 11, 5)
    px += 0.041 * s
    py -= 0.049 * r
    gas_mask = fBm(px, py, 10, 9, seed + 13, 6, 0.594)
    fines = fBm(px + 0.023 * gas_mask, py, 24, 18, seed + 59, 5, 0.61)
    f = np.hypot(u + 0.091 * r, v + 0.097 * s)
    if count:
        theta = np.arctan2(v, u) + twist * np.log1p(1.74 * radius)
        wave = np.cos(count * theta + 0.96 * r + 0.47 * gas_mask)
        spread = np.exp(-2.46 * f)
        arms = (0.37 + 0.63 * ease(-0.7, 1, wave)) * spread
        plume = ease(-1.01, 0.54, gas_mask) * (0.34 * spread + 1.58 * arms)
        edge = np.exp(-((wave - 0.88) ** 2) * 9.4) * spread
        knots = (0.62 * arms + 0.45 * edge) * ease(-0.61, 0.89, fines + 0.61 * gas_mask)
        core = 0.54 * np.exp(-136 * radius**2) + 0.13 * np.exp(-15 * radius**2)
        dust = ease(0.2, 1.15, -gas_mask - fines * 0.49) * ease(0.03, 0.29, radius)
        glare = plume[..., None] * rgb(gas) + knots[..., None] * rgb(stars)
        glare += core[..., None] * rgb((227, 220, 203))
    else:
        seam = f - 0.55 + 0.083 * gas_mask + 0.033 * fines
        shell = np.exp(-14 * seam * seam)
        emission = np.exp(-97 * seam * seam)
        bubbles = np.exp(-102 * (seam - 0.16 * np.sin(twist * 5 * u) + 0.121 * r) ** 2)
        plume = (0.47 * shell + 0.39 * np.exp(-3 * radius**2)) * ease(-0.94, 0.82, r + 0.45 * gas_mask)
        knots = (0.39 * emission + 0.27 * bubbles) * ease(-0.74, 1.19, gas_mask + 0.75 * fines)
        dust = ease(0.03, 1.41, 0.61 * s + 0.54 * fines - 0.28 * gas_mask)
        glare = plume[..., None] * rgb(gas) + knots[..., None] * rgb(stars)
    haze = (0.07 + 0.16 * ease(-0.35, 0.78, gas_mask)) * np.exp(-1.86 * radius**2)
    glow = glare * (1 - 0.76 * dust[..., None]) + haze[..., None] * rgb(gas)
    grain = np.random.default_rng(seed + 91).normal(1, 0.087, radius.shape).astype("f")
    canvas[top:end, lo:hi] += glow * (grain * limit)[..., None]


def points(canvas, scale, seed):
    rng = np.random.default_rng(seed)
    # Keep individual field stars smaller than even the least important waypoint.
    count = round(8600 * (scale / 4.5) ** 0.8)
    palette = ((0.62, 0.79, 1.0), (0.61, 0.67, 0.94), (1.0, 0.807, 0.638), (0.813, 0.985, 1.0))
    for i in range(count):
        x, y = rng.uniform(18 * scale, 622 * scale), rng.uniform(32 * scale, 413 * scale)
        size = 0.378 + scale * (0.064 + 0.158 * rng.random() ** 8)
        strength = 9 + 97 * rng.random() ** 6
        bright = i < 43
        if bright:
            strength = rng.uniform(147, 236)
            size += 0.078 * scale
        n = int(size * (11 if bright else 4)) + 1
        u = np.arange(int(x) - n, int(x) + n + 1, dtype="f") - x
        v = np.arange(int(y) - n, int(y) + n + 1, dtype="f")[:, None] - y
        q = (u * u + v * v) / (size * size)
        glow = np.exp(-q)
        if bright:
            ray = np.minimum(u * u, v * v) / (size * size)
            glow += 0.149 * np.exp(-0.027 * q) + 0.24 * np.exp(-ray * 2.9 - q * 0.045)
        color = rgb(palette[rng.integers(len(palette))]) * strength
        canvas[int(y) - n : int(y) + n + 1, int(x) - n : int(x) + n + 1] += glow[..., None] * color


def build(width):
    if width not in (640, 960, 1280, 1920, 2880, 3840):
        raise ValueError("Expected a 4:3 chart width")
    h = width * 3 // 4
    scale = width / 640
    image = np.zeros((h, width, 3), dtype="f")
    x = (np.arange(width, dtype="f") + 0.5) / scale
    y = (np.arange(h, dtype="f")[:, None] + 0.5) / scale
    for i, model in enumerate(CLOUDS):
        cloud(image, scale, model, 17701 + i * 519)
    points(image, scale, 924)
    atmosphere = 1 - ease(0.41, 1.17, np.hypot((x - 318) / 301, (y - 217) / 186))
    image *= 0.86
    image += rgb((2, 5, 11)) + atmosphere[..., None] * rgb((3, 5, 9))
    box = (x > 19) & (x < 620) & (y > 32) & (y < 413)
    image[~box] = rgb((5, 13, 23))
    return Image.fromarray(np.clip(np.rint(image), 0, 255).astype(np.uint8))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--width", type=int, default=2880)
    args = parser.parse_args()
    chart = build(args.width)
    with args.destination.open("xb") as output:
        chart.save(output, "PNG", compress_level=8)

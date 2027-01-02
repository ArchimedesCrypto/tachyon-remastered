"""Procedural materials for independent planet and deep-space studies.

The generators use normalized longitude and latitude or a repeating sky tile.
No screenshot, game texture or hand-painted source is used.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

TAU = np.float32(2 * np.pi)


def ease(lo, hi, x):
    v = np.clip((x - lo) / (hi - lo), 0, 1)
    return v * v * (3 - 2 * v)


def mix(a, b, t):
    return a + (b - a) * t


def rgb(values):
    return np.asarray(values, dtype=np.float32)


def paint(a, b, t):
    return mix(rgb(a), rgb(b), np.asarray(t, dtype=np.float32)[..., None])


def field(u, v, nx, ny, seed):
    """Interpolated lattice with period one on both axes, even after advection."""
    table = np.random.default_rng(seed).uniform(-1, 1, (ny, nx)).astype(np.float32)
    x, y = u * nx, v * ny
    i, j = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    fx, fy = x - i.astype(np.float32), y - j.astype(np.float32)
    fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    fy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    i %= nx
    j %= ny
    r, s = (i + 1) % nx, (j + 1) % ny
    return mix(mix(table[j, i], table[j, r], fx), mix(table[s, i], table[s, r], fx), fy)


def fBm(u, v, nx, ny, seed, octaves=5, decay=0.54):
    value = field(u, v, nx, ny, seed)
    scale = decay
    for i in range(1, octaves):
        value += scale * field(u + 0.2347 * i, v + 0.5369 * i, nx << i, ny << i, seed + 37 * i)
        scale *= decay
    return value


def vortex(u, v, x, y, rx, ry, turns):
    """A stylized rolling oval in the upper cloud layers, continuous across the seam."""
    q = ((u - x + 0.5) % 1 - 0.5) / rx
    p = (v - y) / ry
    d2 = q * q + p * p
    spin = turns * np.exp(-d2 * 1.55)
    c, s = np.cos(spin), np.sin(spin)
    return u + rx * (q * c - p * s - q), v + ry * (q * s + p * c - p), d2


def bands(v, palette):
    stops = np.array([r[0] for r in palette])
    return np.stack(
        [np.interp(v, stops, [row[1][i] for row in palette]) for i in range(3)], axis=-1
    ).astype(np.float32)


# Warm oxygen-poor cloud belts, pearl high decks and cool shadows.
GIANT = (
    (0.0, (72, 86, 109)),
    (0.14, (122, 138, 147)),
    (0.20, (201, 185, 157)),
    (0.245, (159, 121, 95)),
    (0.275, (219, 209, 184)),
    (0.30, (226, 211, 173)),
    (0.34, (129, 87, 67)),
    (0.365, (191, 121, 77)),
    (0.39, (128, 68, 46)),
    (0.4, (229, 203, 153)),
    (0.446, (242, 230, 204)),
    (0.475, (152, 171, 174)),
    (0.50, (228, 210, 171)),
    (0.52, (217, 153, 97)),
    (0.55, (138, 70, 43)),
    (0.575, (164, 87, 51)),
    (0.592, (107, 56, 42)),
    (0.613, (206, 161, 114)),
    (0.65, (230, 208, 163)),
    (0.675, (141, 124, 104)),
    (0.69, (99, 83, 78)),
    (0.715, (189, 173, 147)),
    (0.78, (182, 163, 139)),
    (0.84, (123, 135, 146)),
    (0.945, (84, 102, 116)),
    (1.0, (76, 91, 107)),
)


def giant(u, v):
    """Domain-warped zonal winds with asymmetric, independently seeded vortices."""
    a = u + 0.021 * fBm(u, v, 5, 8, 321, 4)
    b = v + 0.0065 * fBm(u, v, 5, 16, 553, 5)
    for k in range(13):
        x = (0.081 + 0.217 * k) % 1
        y = 0.18 + (k * 1.709 % 1) * 0.64
        r = 0.010 + (k * 0.0031 % 0.02)
        a, b, _ = vortex(a, b, x, y, r, r * 1.16, (-1 if k % 2 else 1) * (1.65 + k * 0.25))
    a, b, r2 = vortex(a, b, 0.554, 0.585, 0.044, 0.054, -4.7)
    a, b, _ = vortex(a, b, 0.438, 0.357, 0.025, 0.031, 4)
    a, b, _ = vortex(a, b, 0.425, 0.661, 0.018, 0.026, -4.25)
    for j, (nx, amp) in enumerate([(19, 0.0093), (50, 0.0038), (107, 0.0016), (218, 0.00078)]):
        da = field(a, b, nx, nx // 2, 818 + j * 2)
        db = field(a, b, nx, nx // 2, 819 + j * 2)
        a = a + da * amp
        b = b + db * amp
    region = fBm(a, b, 5, 62, 117, 5)
    wisp = fBm(a, b, 38, 140, 1112, 5, 0.66)
    ripple = fBm(a, b, 7, 215, 854, 4)
    layer = b + 0.0019 * region + 0.00069 * wisp
    sky = bands(layer, GIANT)
    large = ease(-1, 0.99, region + 0.2 * wisp)
    breeze = 1 + 0.121 * region + 0.078 * ripple + 0.07 * wisp
    sky = sky * breeze[..., None]
    sky = paint(
        sky, (253, 240, 212), ease(0.52, 1.32, ripple * 0.56 + wisp * 0.26 + 0.51 * large) * 0.72
    )
    stain = ease(0.76, 0.07, r2 + region * 0.055)
    eye = paint((176, 61, 25), (238, 151, 63), ease(0.05, 0.75, r2 + 0.13 * wisp))
    eye = eye * (0.97 + 0.125 * ripple + 0.083 * region)[..., None]
    sky = paint(sky, eye, stain * 0.87)
    fringe = np.exp(-(((r2 + 0.052 * wisp - 0.62) * 7) ** 2))
    sky = paint(sky, (255, 236, 207), fringe * 0.34)
    streaks = field(a, b, 13, 1253, 502) + 0.36 * field(a, b, 437, 1536, 112)
    sky = sky * (1 + 0.038 * streaks)[..., None]
    poles = ease(0.34, 0.503, np.abs(v - 0.5))
    return paint(sky, (82, 102, 117), poles * 0.87)


ROCKS = {
    "ember": (42, (55, 23, 17), (160, 68, 37), (255, 171, 70)),
    "ash": (507, (34, 38, 49), (108, 100, 96), (230, 203, 177)),
    "rust": (91, (57, 31, 42), (172, 78, 42), (250, 180, 124)),
    "ochre": (204, (67, 46, 34), (173, 137, 96), (237, 224, 190)),
    "slate": (704, (23, 31, 54), (78, 103, 132), (223, 231, 246)),
    "pearl": (812, (23, 72, 92), (128, 178, 183), (239, 239, 226)),
    "luna": (704, (32, 33, 38), (132, 131, 132), (230, 226, 215)),
    "moon11": (1551, (30, 29, 37), (113, 108, 111), (213, 198, 177)),
    "moon08": (808, (28, 32, 46), (97, 110, 130), (202, 213, 217)),
}


def cratered(u, v, name):
    seed, base, shade, peak = ROCKS[name]
    data = np.random.default_rng(seed)
    a = u + 0.036 * fBm(u, v, 10, 5, seed + 1)
    b = v + 0.056 * fBm(u, v, 9, 5, seed + 2)
    basin = fBm(a, b, 8, 4, seed, 8, 0.62)
    crags = fBm(a, b, 18, 9, seed + 6, 6, 0.55)
    folds = 0.91 - np.abs(fBm(u + 0.003 * basin, v + 0.005 * basin, 37, 19, seed + 3, 5))
    elevation = 0.185 * basin + 0.13 * crags + 0.10 * folds
    bed = paint(base, shade, ease(-0.92, 0.18, basin))
    bed = paint(bed, peak, ease(0.03, 1.45, basin + crags * 0.47))
    regolith = np.zeros_like(v)
    height, width = v.shape
    # Work in local tangent discs to keep small crater rims round at high latitude.
    detailed = name in ("moon11", "moon08")
    for i in range(4200 if detailed else 620):
        x, y = data.uniform(0, 1), data.uniform(0.08, 0.92)
        r = height * (0.004 + 0.074 * data.random() ** 9)
        if detailed:
            r = height * (.0012 + .052 * data.random() ** 15)
        elif i == 0:
            x, y, r = 0.54, 0.425, height * 0.095
        scale = max(0.18, np.sin(np.pi * y))
        radius = int(np.ceil(r * 1.55 / scale))
        ys = np.arange(max(0, int(y * height) - radius), min(height, int(y * height) + radius + 1))
        xs = np.arange(int(x * width) - radius, int(x * width) + radius + 1)
        px = (xs + 0.5 - x * width) * scale / r
        py = (ys + 0.5 - y * height) / r
        patch = np.ix_(ys, xs % width)
        d = np.sqrt(px[None, :] ** 2 + py[:, None] ** 2) + 0.035 * folds[patch]
        inner = ease(0.89, 0.45, d)
        ridge = np.exp(-(((d - 0.85) / 0.108) ** 2))
        apron = np.exp(-(((d - 0.93) / 0.245) ** 2))
        drop = 0.21 * data.uniform(0.6, 1.35) * min(3.1, r / 8)
        regolith[patch] += ridge * 0.21 - inner * 0.158 + apron * 0.063
        elevation[patch] += drop * (
            ridge * 0.65 + apron * 0.46 - 1.55 * inner + 0.31 * ease(0.32, 0.02, d)
        )
    # Local slopes and mineral discontinuities are baked into this independent map.
    up = np.roll(elevation, 1, axis=0) - np.roll(elevation, -1, axis=0)
    right = np.roll(elevation, -1, axis=1) - np.roll(elevation, 1, axis=1)
    light = np.clip(0.93 + (up + right) * (-0.83) + 0.25 * folds + regolith, 0.37, 1.53)
    rock = bed * light[..., None]
    if name == "luna":
        # Dark basalt plains set into the rougher feldspathic uplands.
        maria = np.zeros_like(u)
        for x, y, width, span in (
            (0.421, 0.329, 0.059, 0.113),
            (0.476, 0.364, 0.041, 0.083),
            (0.539, 0.392, 0.052, 0.077),
            (0.585, 0.433, 0.032, 0.061),
            (0.56, 0.493, 0.036, 0.038),
            (0.438, 0.554, 0.031, 0.064),
            (0.371, 0.474, 0.067, 0.128),
            (0.465, 0.493, 0.038, 0.054),
        ):
            radius = ((u - x) / width) ** 2 + ((v - y) / span) ** 2
            maria = np.maximum(maria, ease(1.21, 0.53, radius + 0.17 * basin + 0.26 * crags))
        rock = paint(
            rock, rgb((79, 81, 86)) * (0.9 + 0.21 * crags + 0.32 * regolith)[..., None], maria * 0.83
        )
    if name == "ember":
        cracks = ease(0.075, 0.0, np.abs(crags)) * ease(0.18, 0.62, basin)
        rock = paint(rock, (255, 190, 59), cracks)
    pole = ease(0.395, 0.5, np.abs(v - 0.5))
    return paint(rock, peak, pole * 0.7)


def ocean(u, v):
    a = u + 0.041 * fBm(u, v, 7, 4, 65, 6)
    b = v + 0.077 * fBm(u, v, 6, 4, 817, 6)
    altitude = fBm(a, b, 7, 5, 695, 8, 0.58) + 0.37 * fBm(u, v, 13, 8, 202, 6)
    shelf = ease(-0.56, 0.16, altitude)
    sea = paint((7, 20, 51), (19, 96, 124), shelf)
    sea = paint(sea, (89, 208, 190), ease(0.13, 0.29, altitude))
    ridges = 1 - np.abs(fBm(a, b, 59, 35, 12, 5, 0.61))
    land = paint((40, 69, 50), (177, 141, 81), ease(0.33, 1.13, altitude + 0.27 * ridges))
    land = paint(land, (219, 214, 184), ease(1.04, 1.84, altitude + 0.37 * ridges))
    land = paint(land, (214, 188, 128), ease(0.43, 0.29, altitude))
    base = paint(sea, land, ease(0.28, 0.32, altitude))
    ice = ease(0.33, 0.45, np.abs(v - 0.5) + 0.037 * ridges + 0.038 * altitude)
    base = paint(base, (221, 235, 239), ice)
    x = u + 0.016 * fBm(u, v, 12, 6, 341, 5) + 0.035 * np.sin(v * TAU * 2)
    y = v + 0.032 * fBm(u, v, 14, 8, 461, 6)
    for j in range(7):
        x, y, _ = vortex(
            x,
            y,
            (0.22 + j * 0.716) % 1,
            0.14 + ((j * 0.317) % 0.72),
            0.023 + 0.005 * (j % 3),
            0.052,
            (-1 if j % 2 else 1) * (1.2 + 0.31 * j),
        )
    x, y, eye = vortex(x, y, 0.491, 0.641, 0.037, 0.067, -3.5)
    vapour = fBm(x, y, 16, 23, 33, 6, 0.56)
    threads = fBm(x + vapour * 0.011, y + vapour * 0.016, 59, 67, 651, 5, 0.62)
    haze = fBm(u, v, 13, 11, 578, 6, 0.67)
    storm = ease(-0.13, 1.21, vapour + 0.54 * threads + 0.25 * haze)
    storm = np.maximum(storm, 0.85 * np.exp(-(((eye - 0.27 + 0.04 * threads) / 0.2) ** 2)))
    shade = 1 - 0.36 * np.roll(storm, (5, -5), axis=(0, 1))
    return paint(base * shade[..., None], (252, 251, 244), storm * 0.98)


def belt_light(u, v):
    """Backlight the debris belt with a cool, asymmetric shell of gas."""
    # A broken bubble with two denser cusps and light escaping through a
    # sheet of dust. The driver fits this entire sky to one backdrop.
    x = u + 0.048 * fBm(u, v, 5, 4, 6231, 6, 0.57)
    y = v + 0.052 * fBm(u, v, 4, 6, 3371, 6, 0.57)
    curls = fBm(x, y, 11, 13, 865, 7, 0.59)
    fibrils = fBm(x + 0.013 * curls, y - 0.018 * curls, 23, 16, 1381, 6, 0.68)
    detail = fBm(u + 0.003 * curls, v + 0.003 * fibrils, 90, 77, 437, 4, 0.67)
    a = (x - 0.47) * 2.6 + 0.72 * (y - 0.5)
    b = (y - 0.54) * 2.1 - 0.33 * (x - 0.5)
    radius = np.sqrt(a * a + b * b) + 0.054 * curls + 0.018 * fibrils
    rim = np.exp(-(((radius - 0.64) / 0.145) ** 2))
    inside = np.exp(-(((radius - 0.59) / 0.41) ** 2))
    density = np.clip(0.83 + 0.27 * fibrils + 0.10 * detail, 0.12, 1.9)
    rose = ease(0.32, 0.86, v - 0.30 * (u - 0.36) + 0.09 * curls)
    scattering = paint((25, 47, 123), (126, 58, 91), rose)
    cavity = fBm(x - 0.018 * fibrils, y, 9, 7, 647, 6, 0.53)
    cloud = 0.32 + 0.68 * ease(-0.6, 0.38, cavity + 0.20 * detail)
    shell = (0.5 * inside + 0.48 * rim) * density * cloud
    light = rgb((2, 4, 12)) + shell[..., None] * scattering
    line = np.exp(-(((radius - 0.57) / 0.024) ** 2))
    cusp = np.exp(-(((a + 0.30) / 0.34) ** 2 + ((b - 0.42) / 0.23) ** 2))
    light += ((0.18 * rim + 0.19 * line + 0.40 * cusp) * shell)[..., None] * rgb((116, 156, 197))
    light += ((0.28 + 0.44 * cusp) * inside * ease(-0.35, 0.89, curls))[..., None] * rgb((30, 21, 49))
    return light


def vault(u, v, variant):
    """Seamless deep space. Keep the star cores below the brightest navigation lights."""
    seed = {"night": 1772, "violet": 1903, "veil": 4790, "cobalt": 6134}[variant]
    rng = np.random.default_rng(seed)
    stars = belt_light(u, v) if variant == "veil" else star_clouds(u, v, seed, variant)
    return starlight(stars, rng)


def star_clouds(u, v, seed, variant):
    x = u + 0.073 * fBm(u, v, 4, 4, seed, 5)
    y = v + 0.064 * fBm(u, v, 4, 4, seed + 1, 5)
    arms = 0.31 * fBm(x, y, 6, 6, seed + 7, 6, 0.61)
    width = (v + 0.155 * np.sin((u - 0.5) * TAU) + 0.092 * arms + 0.04) - (
        0.3 if variant == "violet" else 0.0
    )
    angle = np.abs(np.sin(width * np.pi))
    veil = np.exp(-((angle / 0.43) ** 2))
    wisps = fBm(x + 0.044 * arms, y - 0.035 * arms, 13, 14, seed + 19, 6, 0.65)
    granules = fBm(u + 0.005 * wisps, v + 0.005 * arms, 52, 58, seed + 37, 5, 0.7)
    furrows = np.abs(fBm(x + 0.008 * wisps, y + 0.01 * arms, 14, 16, seed + 3, 5, 0.55))
    silhouettes = ease(0.19, 0.91, furrows + 0.24 * wisps)
    dust = veil * (0.28 + 0.82 * ease(-0.97, 1.0, wisps + 0.41 * arms + 0.22 * granules))
    density = dust * (1 - 0.86 * silhouettes) * (0.84 + 0.33 * granules)
    gradient = ease(-0.61, 0.64, fBm(x, y, 4, 3, seed + 50, 4))
    low, high = ((13, 56, 76), (87, 48, 34)) if variant == "night" else ((31, 59, 91), (87, 45, 83))
    if variant == "cobalt":
        low, high = (9, 84, 127), (72, 42, 142)
        density += 0.14 * ease(-0.25, 0.96, arms + 0.31 * granules)
    color = paint(low, high, gradient)
    stars = rgb((1.4, 2.6, 7.2)) + density[..., None] * color
    stars += ((0.98 + arms) * (0.43 + 0.57 * veil))[..., None] * rgb((4.3, 5.8, 12))
    core = ease(0.02, 0.001, furrows + 0.11 * granules)
    stars += ((0.15 + 0.85 * core) * dust)[..., None] * rgb((4.5, 8.5, 12))
    return stars


def starlight(stars, rng):
    n = stars.shape[1]
    tint = rgb([(163, 204, 255), (234, 237, 245), (222, 231, 255), (255, 204, 154), (255, 222, 183)])
    # A dim, unresolved field plus sparse individual luminous points. The sky
    # remains deterministic when the camera leaves the sector and returns.
    px, py = rng.integers(0, n, size=(2, 13000))
    mag = rng.uniform(0.025, 0.34, len(px)) ** 1.4
    stars[py, px] += mag[:, None] * tint[rng.integers(len(tint), size=len(px))]
    for _ in range(1410):
        col, row = rng.uniform(0, n, 2)
        flux = rng.uniform(0.17, 0.93)
        size = max(0.43, n / 2048 * (0.42 + 0.73 * flux**3))
        k = int(4 + size * 8)
        i = np.arange(int(col) - k, int(col) + k + 1)
        j = np.arange(int(row) - k, int(row) + k + 1)
        r2 = ((i[None, :] + 0.5 - col) ** 2 + (j[:, None] + 0.5 - row) ** 2) / (size * size)
        spread = np.exp(-r2 * 1.1) + 0.076 * np.exp(-r2 * 0.095) + 0.017 * np.exp(-r2 * 0.033)
        stars[np.ix_(j % n, i % n)] += (flux * spread)[..., None] * tint[rng.integers(len(tint))]
    return stars


def coordinates(n, square=False):
    h = n if square else n // 2
    u = (np.arange(n, dtype=np.float32) + 0.5) / n
    v = (np.arange(h, dtype=np.float32) + 0.5) / h
    return np.meshgrid(u, v)


FRINGE = ("spire", "coronet", "furnace", "cinder")
SECTORS = ("shoal", "industrial", "hera", "olympus", "nereus")
SKIES = ("night", "violet", "veil", "cobalt", *FRINGE, *SECTORS)


def build(name, n):
    makers = {"giant": giant, "ocean": ocean}
    if name == "earth":
        from tools.studio.terra import earth

        makers["earth"] = earth
    if n not in (256, 512, 1024, 2048, 4096):
        raise ValueError("Select a power-of-two map size between 256 and 4096")
    if name in SECTORS:
        from tools.studio.wave55_skies import build as sector_map

        return sector_map(name, n)
    sky = name in SKIES
    u, v = coordinates(n, sky)
    if name in FRINGE:
        from tools.studio.fringe import sky as fringe_sky

        out = fringe_sky(u, v, name)
    elif sky:
        out = vault(u, v, name)
    else:
        out = cratered(u, v, name) if name in ROCKS else makers[name](u, v)
    if not np.all(np.isfinite(out)):
        raise ValueError("Invalid atmospheric samples")
    return Image.fromarray(np.rint(np.clip(out, 0, 255)).astype(np.uint8))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=["giant", "ocean", "earth", *SKIES, *ROCKS])
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=int, default=2048)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as stream:
        build(args.name, args.width).save(stream, "PNG")


if __name__ == "__main__":
    main()

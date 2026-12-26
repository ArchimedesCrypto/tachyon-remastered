"""Procedural astronomical illustration for the interactive navigation screen.

Seven landmark clouds sit where the game places its sectors. Each is painted
from curves, noise and a color ramp of its own: no photograph, screenshot or
installed art is read. Catalogue points, paths, selection rings, the violet
frame and all type are separate, interactive draws.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from . import framing
from .atmosphere import ease, fBm, mix, rgb

# The chart window in the 640 x 480 view, with the frame's rounded corners.
LEFT, TOP, RIGHT, BOTTOM, CORNER = 19, 32, 620, 413, 8
MARGIN = (9, 4, 22)


def noise(x, y, size, seed, octaves=6, decay=0.55):
    """Fractal noise with its largest features about `size` screen units wide."""
    cells = max(round(320 / size), 1)
    # A fixed rotation keeps the lattice from lining up with the screen.
    u, v = 0.8192 * x + 0.5736 * y, 0.8192 * y - 0.5736 * x
    return fBm(u / 320 + 0.31, v / 320 + 0.47, cells, cells, seed, octaves, decay)


def veins(x, y, size, seed, octaves=5, sharp=9.0):
    """Bright strands where the noise crosses zero, broken into finer ones."""
    broad = np.exp(-sharp * np.abs(noise(x, y, size, seed, octaves)))
    fine = np.exp(-sharp * 0.8 * np.abs(noise(x, y, size * 0.45, seed + 401, octaves)))
    return broad + 0.6 * fine


def warp(x, y, size, amount, seed):
    return (
        x + amount * noise(x, y, size, seed, 5),
        y + amount * noise(x, y, size, seed + 211, 5),
    )


def puff(x, y, cx, cy, rx, ry, angle=0.0):
    """Squared distance from an inclined ellipse; one lies on its edge."""
    c, s = np.float32(np.cos(np.deg2rad(angle))), np.float32(np.sin(np.deg2rad(angle)))
    dx, dy = x - cx, y - cy
    return ((c * dx + s * dy) / rx) ** 2 + ((c * dy - s * dx) / ry) ** 2


def spline(knots, steps=14):
    """Catmull-Rom samples. The last columns interpolate along with the points."""
    p = np.asarray(knots, dtype="f")
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.arange(steps, dtype="f")[:, None] / steps
    rows = [
        0.5
        * (
            2 * b
            + (c - a) * t
            + (2 * a - 5 * b + 4 * c - d) * t**2
            + (3 * b - a - 3 * c + d) * t**3
        )
        for a, b, c, d in zip(p, p[1:], p[2:], p[3:])
    ]
    return np.vstack([*rows, p[-2:-1]]).astype("f")


def stroke(x, y, knots):
    """Distance, signed side and position along a curve; positive is to its right."""
    path = spline(knots)
    best = np.full(x.shape, np.inf, "f")
    side, along = np.zeros_like(best), np.zeros_like(best)
    for i, (a, b) in enumerate(zip(path, path[1:])):
        ux, uy = b[0] - a[0], b[1] - a[1]
        length = ux * ux + uy * uy
        if length < 1e-9:
            continue
        dx, dy = x - a[0], y - a[1]
        t = np.clip((dx * ux + dy * uy) / length, 0, 1)
        d = (dx - t * ux) ** 2 + (dy - t * uy) ** 2
        near = d < best
        best = np.where(near, d, best)
        side = np.where(near, np.sign(ux * dy - uy * dx), side)
        along = np.where(near, (i + t) / (len(path) - 1), along)
    distance = np.sqrt(best)
    return distance, side * distance, along


def sparkle(x, y, knots, count, spread, seed):
    """Young blue star groups scattered in clumps along a curve."""
    rng = np.random.default_rng(seed)
    path = spline(knots)
    step = float(x[0, 1] - x[0, 0])
    glow = np.zeros_like(x)
    clumps = path[rng.integers(len(path), size=max(count // 14, 1))]
    clumps = clumps + rng.normal(0, spread, clumps.shape)
    for _ in range(count):
        cx, cy = clumps[rng.integers(len(clumps))] + rng.normal(0, 0.32 * spread, 2)
        size, power = 0.24 + 0.62 * rng.random() ** 5, 0.12 + 0.9 * rng.random() ** 2.4
        i, j = int((cx - x[0, 0]) / step), int((cy - y[0, 0]) / step)
        n = int(5 * size / step) + 1
        part = (slice(max(j - n, 0), max(j + n, 0)), slice(max(i - n, 0), max(i + n, 0)))
        q = ((x[part] - cx) ** 2 + (y[part] - cy) ** 2) / (size * size)
        glow[part] += np.float32(power) * (np.exp(-q) + 0.13 * np.exp(-0.17 * q))
    return glow


def tint(glow, *layers):
    """Sum of emission layers: (intensity, color)."""
    for strength, color in layers:
        glow = glow + strength[..., None] * rgb(color)
    return glow


def sol(x, y, seed):
    """A blue-violet spiral with a rose core and ragged outer arms."""
    x, y = warp(x, y, 26, 2.4, seed)
    c, s = np.float32(np.cos(0.6)), np.float32(np.sin(0.6))
    dx, dy = x - 104, y - 109
    u, v = (c * dx + s * dy) / 53, (c * dy - s * dx) / 34
    r = np.hypot(u, v) + 1e-4
    # Unwind the disc, so ordinary noise shears into trailing arms.
    theta = np.arctan2(v, u) + 2.5 * np.log(r + 0.12)
    px, py = 55 * r * np.cos(theta), 55 * r * np.sin(theta)
    flow = noise(px, py, 17, seed + 7, 7, 0.62)
    fine = noise(px, py, 5, seed + 13, 5, 0.7)
    lanes = noise(px + 5, py, 10, seed + 23, 6, 0.6)
    arms = 0.5 + 0.5 * np.cos(2 * theta + 1.5 * flow + 0.4)
    disc = 1 - ease(0.63, 1.06, r + 0.16 * flow)
    grit = noise(x, y, 4, seed + 41, 5, 0.75)
    body = disc * (0.42 + 0.58 * arms) * (0.62 + 0.38 * ease(-0.8, 0.7, flow + 0.5 * grit))
    dust = ease(-0.05, 0.85, lanes + 0.35 * fine) * ease(0.1, 0.36, r)
    knots = disc * ease(0.3, 1.3, 0.5 * fine + 0.8 * grit + 0.4 * flow) * ease(0.2, 0.55, r)
    ring = (
        (62, 104),
        (62, 86),
        (78, 72),
        (104, 78),
        (130, 96),
        (150, 112),
        (142, 130),
        (120, 140),
        (92, 134),
    )
    stars = sparkle(x, y, ring, 420, 5.5, seed + 51) * disc
    haze = np.exp(-2.6 * r * r)
    core = np.exp(-30 * r * r)
    glow = tint(
        np.zeros((*x.shape, 3), "f"),
        (1.25 * body, (74, 78, 196)),
        (1.0 * knots, (140, 162, 255)),
        (0.75 * stars, (160, 180, 255)),
        (0.62 * haze, (142, 90, 112)),
        (0.7 * core, (255, 186, 160)),
    )
    return glow * (1 - 0.8 * dust[..., None])


def hub(x, y, seed):
    """Two colliding cores: a rust-brown hook inside a mauve, blue-flecked shell."""
    wx, wy = warp(x, y, 30, 5, seed)
    flow = noise(wx, wy, 26, seed + 5, 7, 0.6)
    fine = noise(wx, wy, 6, seed + 9, 5, 0.68)
    knots = ((216, 197), (219, 168), (223, 141), (235, 115), (252, 103), (274, 101), (291, 112))
    d, _, along = stroke(wx, wy, knots)
    width = 8 + 8 * along + 5 * ease(0, 0.4, along) * (1 - ease(0.4, 0.75, along))
    hook = np.exp(-((d / width) ** 2)) * ease(-0.02, 0.3, along + 0.05 * flow)
    lobe = 1 - ease(0.45, 1.12, puff(wx, wy, 294, 107, 39, 47, -24) + 0.3 * flow)
    crown = 1 - ease(0.35, 1.1, puff(wx, wy, 274, 78, 37, 21, 14) + 0.3 * flow)
    # The hook wraps an unlit gulf that stays open toward the bottom.
    gulf = 1 - ease(0.55, 1.35, puff(wx, wy, 254, 137, 17, 29, 8) + 0.2 * flow)
    shell = np.maximum(lobe, crown) * (1 - gulf)
    swirl = np.arctan2(wy - 112, wx - 291) + 2.1 * np.log(np.hypot(wx - 291, wy - 112) + 3)
    ribs = 0.5 + 0.5 * np.cos(2 * swirl + 1.6 * flow)
    dust = ease(-0.25, 0.6, noise(wx, wy, 13, seed + 31, 7, 0.66) + 0.3 * fine)
    d2, _, _ = stroke(
        wx, wy, ((229, 104), (247, 82), (263, 68), (285, 64), (308, 76), (322, 94), (324, 118))
    )
    rim = np.exp(-((d2 / 8) ** 2))
    d3, _, _ = stroke(wx, wy, ((271, 118), (272, 134), (281, 149), (296, 154), (309, 146)))
    foot = np.exp(-((d3 / 4.6) ** 2))
    crest = (
        (226, 112),
        (237, 96),
        (252, 84),
        (263, 74),
        (279, 72),
        (300, 82),
        (316, 98),
        (322, 120),
    )
    stars = sparkle(x, y, crest, 430, 6.5, seed + 77)
    stars += sparkle(x, y, ((272, 134), (275, 146), (288, 154), (300, 152)), 190, 3.6, seed + 79)
    stars += 0.6 * sparkle(x, y, ((220, 172), (212, 156), (216, 132), (224, 118)), 90, 5, seed + 83)
    east = np.exp(-puff(x, y, 288, 111, 6, 5)) + 0.42 * np.exp(-puff(x, y, 287, 111, 17, 14))
    west = np.exp(-puff(x, y, 224, 140, 4, 3.6)) + 0.34 * np.exp(-puff(x, y, 224, 141, 12, 15))
    sparks = 0.45 + 0.75 * ease(-0.5, 0.9, fine)
    glow = tint(
        np.zeros((*x.shape, 3), "f"),
        (shell * (0.2 + 0.36 * ribs) * (1 - 0.72 * dust), (88, 66, 100)),
        (hook * (1.0 - 0.86 * dust), (148, 42, 14)),
        (0.6 * lobe * (0.25 + 0.75 * ribs) * (1 - gulf) * (1 - 0.85 * dust), (116, 36, 14)),
        (0.6 * rim * shell * (0.4 + ease(-0.6, 0.6, flow + fine)), (92, 104, 178)),
        (1.15 * stars, (150, 172, 255)),
        (0.42 * foot * (0.5 + fine), (62, 70, 150)),
        (1.5 * east * sparks, (255, 128, 40)),
        (1.4 * west * sparks, (255, 122, 48)),
        (0.8 * np.exp(-puff(x, y, 288, 111, 3, 2.6)), (255, 226, 160)),
        (0.7 * np.exp(-puff(x, y, 224, 139, 2.2, 2)), (255, 226, 180)),
    )
    return glow


def frontier(x, y, seed):
    """A blue-white burst around a crimson heart in an indigo veil."""
    wx, wy = warp(x, y, 34, 7, seed)
    flow = noise(wx, wy, 30, seed + 3, 7, 0.6)
    fine = noise(wx, wy, 9, seed + 17, 6, 0.62)
    strands = veins(wx, wy, 26, seed + 29, 5, 6)
    body = np.exp(-1.15 * puff(wx, wy, 460, 148, 40, 34) - 0.9 * flow)
    west = np.exp(-puff(wx, wy, 440, 149, 17, 13, -22))
    east = np.exp(-puff(wx, wy, 481, 154, 16, 14, -28))
    base = np.exp(-puff(wx, wy, 461, 166, 27, 9, 4))
    north = np.exp(-puff(wx, wy, 463, 94, 15, 11))
    tail = np.exp(-puff(wx, wy, 452, 207, 24, 15, -22))
    veil = np.exp(-1.5 * puff(wx, wy, 464, 146, 50, 66) - 0.45 * flow)
    # Two lobes and a point: a small unlit window onto a crimson interior.
    heart = np.maximum(
        1 - ease(0.15, 1.5, puff(wx, wy, 468, 138, 8.5, 18, 22) + 0.35 * fine),
        1 - ease(0.15, 1.5, puff(wx, wy, 456, 147, 7.5, 13, -40) + 0.35 * fine),
    )
    gap = 1 - ease(0.2, 1.4, puff(wx, wy, 463, 111, 15, 9))
    light = (west + east + 0.6 * base) * ease(-0.75, 0.95, fine + 0.55 * flow)
    dust = ease(0.0, 1.1, noise(wx, wy, 15, seed + 43, 6, 0.6)) * 0.62
    mask = (1 - 0.93 * heart) * (1 - 0.8 * gap)
    glow = tint(
        np.zeros((*x.shape, 3), "f"),
        (0.62 * veil * (0.6 + 0.4 * strands), (16, 20, 96)),
        (0.85 * body * mask * (0.5 + 0.6 * ease(-0.7, 0.7, fine)), (26, 104, 146)),
        (1.05 * light * mask, (74, 116, 226)),
        (0.72 * light * mask * strands, (168, 188, 255)),
        (0.85 * np.exp(-puff(wx, wy, 438, 148, 5, 5)) * mask, (180, 226, 255)),
        (
            0.6 * (east + 0.4 * west + 0.4 * base) * mask * ease(-0.4, 0.8, flow - fine),
            (176, 72, 206),
        ),
        (
            0.5 * sparkle(x, y, ((434, 150), (450, 160), (470, 164), (494, 146)), 90, 7, seed + 71),
            (190, 206, 255),
        ),
        (0.8 * north * (0.4 + strands * 0.7), (22, 86, 104)),
        (0.95 * tail * (0.35 + strands * 0.7), (28, 92, 158)),
        (0.7 * np.exp(-puff(wx, wy, 480, 200, 8, 7)), (74, 22, 122)),
    )
    glow *= 1 - dust[..., None] * (0.35 + 0.65 * (1 - np.clip(light, 0, 1)))[..., None]
    inside = heart * (0.55 + 0.45 * ease(-0.7, 0.7, fine))
    return tint(
        glow, (inside, (128, 18, 44)), (0.5 * inside * ease(-0.2, 0.8, fine), (150, 62, 48))
    )


def disputed(x, y, seed):
    """A flame-orange crest over a teal fan, drawn out into a long pale tail."""
    wx, wy = warp(x, y, 40, 1.6, seed)
    ridge = (
        (160.5, 279),
        (159, 264),
        (165, 249),
        (178, 241.5),
        (197, 241.5),
        (217, 247),
        (237, 256),
        (256, 262.5),
        (272, 267),
        (284, 271.5),
        (296, 271.5),
        (306, 268.5),
    )
    d, side, along = stroke(wx, wy, ridge)
    # Fibers run with the crest, so the detail is sampled along the curve.
    fiber = noise(along * 150, side * 2.6, 24, seed + 3, 6, 0.55)
    streak = noise(along * 90, side * 11, 16, seed + 19, 6, 0.65)
    above, below = np.clip(-side, 0, None), np.clip(side, 0, None)
    body = ease(0.0, 0.16, along) * (1 - ease(0.42, 0.72, along))
    ragged = noise(along * 60 - above * 0.5, above, 7, seed + 67, 6, 0.65)
    rise = 1.0 + 9.4 * body * (0.94 + 0.1 * streak + 0.24 * ragged)
    crest = np.exp(-((above / rise) ** 2.6)) * np.where(side < 0, 1, np.exp(-((below / 1.5) ** 2)))
    crest *= (0.18 + body) * (0.85 + 0.34 * fiber) * (1 - ease(0.62, 0.78, along))
    hot = np.exp(-(((above - 0.38 * rise) / (0.36 * rise + 0.3)) ** 2)) * body * (side < 0)
    thread = np.exp(-(((side - 1.1 * body) / (0.7 + 0.95 * body)) ** 2)) * (0.6 + 0.2 * body)
    thread *= 1 - 0.75 * ease(0.86, 1, along)
    fan_end = 47 - 0.42 * np.abs(wx - 196) + 9 * noise(wx, wy * 0.35, 13, seed + 41, 5)
    drop = wy - 243
    fan = (side > 0) * ease(0, 3, below) * (1 - ease(0.25, 1.0, drop / np.maximum(fan_end, 1)))
    fan *= ease(158, 167, wx) * (1 - ease(222, 262, wx))
    rays = 0.72 + 0.4 * noise(wx, wy * 0.3, 14, seed + 53, 6, 0.6)
    bank = np.exp(-below / 5.5) * (side > 0) * ease(0.04, 0.2, along) * (1 - ease(0.5, 0.86, along))
    return tint(
        np.zeros((*x.shape, 3), "f"),
        (1.25 * crest, (222, 56, 18)),
        (0.62 * hot * (0.75 + 0.4 * fiber), (255, 150, 84)),
        (0.8 * thread, (146, 150, 190)),
        (0.95 * bank * (0.8 + 0.4 * fiber), (84, 104, 138)),
        (0.8 * fan * rays, (4, 60, 62)),
    )


def bora(x, y, seed):
    """A furnace: yellow at the star, orange lobes, and a deep red envelope."""
    wx, wy = warp(x, y, 30, 7, seed)
    flow = noise(wx, wy, 30, seed + 3, 7, 0.57)
    fine = noise(wx, wy, 10, seed + 7, 6, 0.6)
    lobe = np.minimum(puff(wx, wy, 107, 346, 24, 22, -28), puff(wx, wy, 93, 345, 19, 14, 12))
    edge = 1 - ease(0.45, 1.5, lobe + 0.28 * flow)
    fire = edge * (0.72 + 0.34 * fine + 0.2 * flow)
    heat = np.exp(-puff(x, y, 105, 347, 19, 16) - 0.35 * fine)
    halo = np.exp(-1.45 * puff(wx, wy, 99, 351, 40, 43) - 0.4 * flow)
    shroud = np.exp(-1.9 * puff(wx, wy, 98, 349, 54, 60) - 0.35 * flow)
    d, side, along = stroke(wx, wy, ((101, 352), (92, 359), (77, 362), (61, 358), (54, 349)))
    streamer = np.exp(-((d / 2.4) ** 2)) * (1 - 0.7 * along)
    sheets = veins(wx, wy, 34, seed + 31, 4, 5) * halo
    star = np.exp(-puff(x, y, 102.3, 350.2, 1.7, 1.7)) + 0.35 * np.exp(
        -puff(x, y, 102.3, 350.2, 4, 4)
    )
    glow = tint(
        np.zeros((*x.shape, 3), "f"),
        (0.6 * shroud, (84, 6, 5)),
        (0.8 * halo, (160, 16, 5)),
        (0.36 * sheets, (214, 52, 14)),
        (1.3 * fire, (255, 62, 3)),
        (0.8 * heat * edge, (250, 158, 26)),
        (0.62 * streamer, (238, 84, 18)),
        (1.3 * star, (255, 236, 214)),
    )
    shade = ease(0.15, 1.2, noise(wx, wy, 20, seed + 47, 6, 0.6)) * (1 - 0.72 * heat)
    return glow * (1 - (0.55 - 0.3 * edge)[..., None] * shade[..., None])


def galspan(x, y, seed):
    """Golden sheets combed into feathers around two bright knots."""
    wx, wy = warp(x, y, 32, 3, seed)
    # Hatching falls across both plumes at the same steep slant.
    a, b = 0.53 * wx + 0.85 * wy, 0.85 * wx - 0.53 * wy
    comb = 0.8 * noise(a * 0.22, b, 16, seed + 3, 6, 0.6)
    flow = noise(wx, wy, 24, seed + 11, 6, 0.6)
    shade = 0.62 + 0.5 * comb + 0.28 * flow
    glow = np.zeros((*x.shape, 3), "f")
    amber, gold, pale = (168, 72, 7), (240, 134, 26), (255, 222, 158)
    long = (
        (277, 409),
        (279, 388),
        (285, 369),
        (294, 345),
        (308, 319),
        (326, 302),
        (343, 284),
        (362, 270),
        (381, 269),
    )
    d, side, t = stroke(wx, wy, long)
    width = 5.5 + 6 * np.exp(-(((t - 0.17) / 0.14) ** 2)) + 5 * np.exp(-(((t - 0.5) / 0.09) ** 2))
    width -= 1.8 * np.exp(-(((t - 0.7) / 0.1) ** 2))
    width *= 1.2 + 0.36 * comb
    main = np.exp(-((d / width) ** 2)) * ease(-0.03, 0.2, t) * shade
    spine = (
        np.exp(-((d / (0.26 * width + 0.4)) ** 2)) * ease(0.2, 0.5, t) * (1 - ease(0.62, 0.95, t))
    )
    # Feathers spill off the outer edge near the first knot.
    vane = np.exp(-((np.clip(-side, 0, None) / 13) ** 2)) * (side < 0)
    vane *= np.exp(-(((t - 0.44) / 0.13) ** 2)) * ease(-0.35, 0.6, comb)
    head = puff(wx, wy, 370, 287, 32, 14, -40)
    hood = np.exp(-2.3 * np.abs(head - 0.8)) * ease(-0.4, 0.6, (wx - 330) / 60 - (wy - 285) / 60)
    pocket = 1 - ease(0.6, 1.3, head)
    lobe = np.exp(-puff(wx, wy, 362, 302, 21, 6.5, -37))
    knot = np.exp(-puff(x, y, 364, 301, 6.5, 3.4, -37)) + np.exp(
        -puff(x, y, 309, 319, 4.4, 2.6, -40)
    )
    d, _, t = stroke(wx, wy, ((345, 317), (362, 317), (381, 319), (396, 309), (410, 298)))
    wing = np.exp(-((d / (9 * (1 + 0.4 * comb) * (1 - 0.35 * t))) ** 2)) * (1 - ease(0.7, 1.05, t))
    d, _, t = stroke(
        wx, wy, ((332, 325), (345, 338), (346, 356), (339, 376), (331, 394), (324, 404))
    )
    leg = np.exp(-((d / ((11.5 - 6 * t) * (1 + 0.45 * comb))) ** 2)) * (1 - 0.45 * t)
    d, _, t = stroke(wx, wy, ((352, 322), (364, 338), (369, 355), (357, 372), (349, 386)))
    fringe = np.exp(-((d / (14 * (1 + 0.55 * comb))) ** 2)) * (1 - ease(0.35, 1, t)) * 0.75
    knots = 0.8 * np.exp(-puff(x, y, 287, 372, 5, 7, 18)) * ease(-0.3, 0.7, flow + comb)
    return tint(
        glow,
        (1.05 * main, amber),
        (0.75 * spine * (0.7 + 0.4 * comb), gold),
        (0.62 * vane, amber),
        ((1.0 * hood + 0.62 * pocket) * shade, amber),
        (0.8 * lobe * (0.85 + 0.3 * comb), gold),
        (0.9 * wing * shade, (150, 60, 7)),
        (1.2 * leg * shade, (160, 66, 7)),
        (1.05 * fringe * shade, (132, 53, 6)),
        (0.85 * knot + 0.32 * knots, pale),
    )


def outworlds(x, y, seed):
    """Green-gold bubbles and claws around a white, rose-centered nursery."""
    wx, wy = warp(x, y, 26, 6, seed)
    flow = noise(wx, wy, 30, seed + 5, 7, 0.58)
    fine = noise(wx, wy, 8, seed + 9, 6, 0.64)
    web = veins(wx, wy, 27, seed + 15, 5, 8)
    lace = veins(wx, wy, 13, seed + 27, 5, 7)
    reach = puff(wx, wy, 545, 304, 55, 66, 18) + 0.55 * flow
    cloud = 1 - ease(0.25, 1.25, reach)
    crown = np.exp(-puff(wx, wy, 568, 244, 33, 19, 28))
    keel = np.exp(-puff(wx, wy, 515, 356, 27, 27, 18))
    claw = np.exp(-puff(0.6 * x + 0.4 * wx, 0.6 * y + 0.4 * wy, 482, 300, 11, 11))
    body = np.clip(0.75 * cloud + 0.7 * crown + 0.75 * keel + 0.7 * claw, 0, 1.2)
    nx, ny = 0.6 * x + 0.4 * wx, 0.6 * y + 0.4 * wy
    ring = np.sqrt(puff(nx, ny, 550, 306, 13, 12.5, -8))
    nursery = np.exp(-3.0 * (ring - 1.2) ** 2) * (
        0.2 + 0.85 * ease(-0.6, 0.9, fine + 0.3 * lace - 0.2)
    )
    nursery *= 0.62 + 0.38 * ease(-14, 14, wy - 304 + 0.4 * (550 - wx))
    apron = np.exp(-puff(wx, wy, 541, 316, 30, 15, -14))
    shelf = np.exp(-puff(wx, wy, 582, 298, 15, 10, 14))
    teal = np.exp(-puff(wx, wy, 553, 287, 27, 24)) + 0.55 * np.exp(-puff(wx, wy, 556, 336, 24, 15))
    d, _, t = stroke(
        0.7 * x + 0.3 * wx,
        0.7 * y + 0.3 * wy,
        ((500, 296), (499, 281), (504, 269), (512, 265), (520, 269), (523, 279), (519, 291)),
    )
    arch = np.exp(-((d / 2.3) ** 2)) * (1 - 0.6 * t)
    hole = 1 - ease(0.4, 1.1, puff(wx, wy, 511, 281, 9, 13))
    dust = ease(0.05, 1.0, noise(wx, wy, 14, seed + 61, 6, 0.6) + 0.2 * fine)
    veil = body * (1 - 0.85 * hole)
    glow = tint(
        np.zeros((*x.shape, 3), "f"),
        (0.42 * veil * (0.7 + 0.5 * flow), (40, 64, 34)),
        (0.9 * veil * web, (138, 108, 38)),
        (0.34 * veil * lace, (104, 138, 84)),
        (0.95 * teal * (0.4 + 0.65 * web), (34, 104, 90)),
        (0.62 * claw * (0.5 + 0.6 * lace), (38, 92, 42)),
        (1.05 * apron * (0.3 + 0.6 * lace), (168, 172, 128)),
        (0.62 * shelf * (0.6 + 0.4 * lace), (132, 182, 168)),
        (1.02 * arch, (178, 142, 40)),
    )
    glow *= 1 - 0.68 * dust[..., None] * (1 - np.clip(nursery, 0, 0.85))[..., None]
    center = np.exp(-2.2 * ring**2) * (0.55 + 0.5 * ease(-0.6, 0.6, fine))
    return tint(glow, (1.45 * nursery, (236, 226, 192)), (1.0 * center, (164, 74, 62)))


# Sector center, half width and half height of the area to paint, and a painter.
CLOUDS = (
    (100, 110, 72, 68, sol),
    (264, 131, 92, 94, hub),
    (460, 151, 82, 98, frontier),
    (230, 261, 84, 46, disputed),
    (335, 335, 90, 84, galspan),
    (95, 345, 74, 72, bora),
    (535, 306, 86, 96, outworlds),
)


def cloud(canvas, scale, design, seed):
    cx, cy, rx, ry, painter = design
    lo, hi = max(int((cx - rx) * scale), 0), min(int((cx + rx) * scale), canvas.shape[1])
    top, end = max(int((cy - ry) * scale), 0), min(int((cy + ry) * scale), canvas.shape[0])
    x, y = np.meshgrid(
        (np.arange(lo, hi, dtype="f") + 0.5) / scale, (np.arange(top, end, dtype="f") + 0.5) / scale
    )
    glow = np.clip(painter(x, y, seed), 0, None)
    # A soft limit keeps every cloud clear of its neighbors.
    glow *= (1 - ease(0.8, 1, np.abs(x - cx) / rx))[..., None]
    glow *= (1 - ease(0.8, 1, np.abs(y - cy) / ry))[..., None]
    canvas[top:end, lo:hi] += glow


def points(canvas, scale, seed):
    rng = np.random.default_rng(seed)
    # Keep individual field stars smaller than even the least important waypoint.
    count = round(3400 * (scale / 4.5) ** 0.8)
    palette = ((1.0, 1.0, 1.0), (1.0, 0.95, 0.72), (0.97, 0.88, 0.58), (0.8, 0.87, 1.0))
    for i in range(count):
        x = rng.uniform((LEFT + 3) * scale, (RIGHT - 3) * scale)
        y = rng.uniform((TOP + 3) * scale, (BOTTOM - 3) * scale)
        size = 0.36 + scale * (0.07 + 0.12 * rng.random() ** 8)
        strength = 7 + 52 * rng.random() ** 6
        bright = i < 250
        if bright:
            strength = rng.uniform(95, 250)
            size += scale * (0.07 + 0.3 * rng.random() ** 3)
        n = int(size * (9 if bright else 4)) + 1
        u = np.arange(int(x) - n, int(x) + n + 1, dtype="f") - x
        v = np.arange(int(y) - n, int(y) + n + 1, dtype="f")[:, None] - y
        q = (u * u + v * v) / (size * size)
        glow = np.exp(-q)
        if bright:
            glow += 0.06 * np.exp(-0.09 * q)
        color = rgb(palette[rng.integers(len(palette))]) * strength
        rows = slice(max(int(y) - n, 0), int(y) + n + 1)
        columns = slice(max(int(x) - n, 0), int(x) + n + 1)
        target = canvas[rows, columns]
        target += glow[-target.shape[0] :, -target.shape[1] :, None] * color


def window(x, y):
    """Coverage of the chart inside its rounded frame, for a one-unit edge."""
    cx, cy = (LEFT + RIGHT) / 2, (TOP + BOTTOM) / 2
    u = np.abs(x - cx) - (RIGHT - LEFT) / 2 + CORNER
    v = np.abs(y - cy) - (BOTTOM - TOP) / 2 + CORNER
    outside = np.hypot(np.clip(u, 0, None), np.clip(v, 0, None)) - CORNER
    return 1 - ease(-0.5, 0.5, outside)


def surround(x, y):
    """Recessed cooling fins, violet strip lights and bolted steel end plates."""
    u = np.abs(x - 320) - 320
    v = np.abs(y - 240)
    grain = noise(x, y, 12, 717, 5, 0.7)
    light = 0.5 + 0.45 * np.cos((u - 28) / 29) + 0.16 * grain
    # Distance from the bevel of a chamfered grille.
    dx = np.abs(u - 63)
    d = np.maximum(np.maximum(dx - 25, v - 164), dx + v - 181)
    light += 0.7 * np.exp(-((d - 2) ** 2)) - 0.45 * np.exp(-((d - 4) ** 2))
    fins = np.maximum(0, 1 - (y % 6) / 4)
    light *= np.where(d < 0, 0.14 + 0.62 * fins, 1)
    bolt = np.hypot(dx - 20, v - 178)
    light += np.exp(-((bolt - 2.3) ** 2) * 6) - 0.7 * (bolt < 2)
    light *= np.where(np.abs(v - 189) < 1, 0.18, 1)
    metal = rgb((5, 3, 12)) + light[..., None] * rgb((25, 25, 36))
    strip = np.hypot(u - 18, np.maximum(v - 152, 0))
    glow = np.exp(-strip / 5) * 0.32 + np.exp(-strip**2) * (v % 32 < 29)
    return mix(rgb(MARGIN), metal + glow[..., None] * rgb((80, 47, 162)), ease(0, 14, u)[..., None])


def build(width=None, aspect="4:3"):
    width, h = framing.dimensions(width, aspect)
    if width not in (640, 960, 1280, 1920, 2880, 3840):
        raise ValueError(f"Expected a {aspect} chart width")
    scale = h / 480
    offset = (width - round(640 * scale)) // 2
    # Keep star positions and the dither sequence local to the interactive inset.
    inset = width - 2 * offset
    image = np.zeros((h, inset, 3), dtype="f")
    for i, design in enumerate(CLOUDS):
        cloud(image, scale, design, 17701 + i * 519)
    # Roll off like film, so bright cores stay colored instead of clipping.
    image = 255 * (1 - np.exp(-1.32 * image / 255))
    points(image, scale, 924)
    x = (np.arange(inset, dtype="f") + 0.5) / scale
    y = (np.arange(h, dtype="f")[:, None] + 0.5) / scale
    image = mix(rgb(MARGIN), image, window(x, y)[..., None])
    # Sub-level dither keeps the long, dark gradients from banding.
    image += np.random.default_rng(31).uniform(-0.5, 0.5, (h, inset, 1)).astype("f") * (image > 1)
    if offset:
        # Pixel centers in the signed logical domain, starting at L = -offset / scale.
        u = (np.arange(width, dtype="f") + 0.5 - offset) / scale
        image = np.concatenate((surround(u[:offset], y), image, surround(u[-offset:], y)), axis=1)
    return Image.fromarray(np.clip(np.rint(image), 0, 255).astype(np.uint8))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--width", type=int)
    parser.add_argument("--aspect", choices=framing.SPANS, default="4:3")
    args = parser.parse_args()
    chart = build(args.width, args.aspect)
    with args.destination.open("xb") as output:
        chart.save(output, "PNG", compress_level=8)

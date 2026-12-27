"""Sixteen TNS corporate marks, advertisements and official bulletins (E14.3).

    python -m tools.studio.tns_news_bulletins render all
    python -m tools.studio.tns_news_bulletins keys --archive TACHYON.PFF
    python -m tools.studio.tns_news_bulletins compare --archive TACHYON.PFF

Each plate redraws the card it replaces: wording, letterforms, emblem geometry,
colour and framing. Outlines are authored in retail texels, X right and Y down, and
drawn at sixteen samples per texel. No retail pixels reach a plate.

The news window shows 256 x 161 texels of a 256 x 256 card. The picture therefore
fills the upper 644 rows and the hidden band below stays black, after a short gutter
that keeps filtered sampling clean along the lower edge of the window.

Flat marks are drawn with Pillow. The GalSpan drive station, Bora raider and memorial
audience are modelled in Blender 3.3.1 and rendered with Cycles OptiX. Lettering uses
the fonts that ship with Windows and Office. Marks set in faces that do not ship with
either are drawn from strokes and outlines below.
"""

import argparse
from functools import lru_cache
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/studies/tns_news_bulletins/r01"
LOCAL = ROOT / ".local/portrait-study"
WORK = LOCAL / "bulletins"
HEADER = ROOT / "tools/glide/tns_news_bulletins_keys.h"
SHEET = LOCAL / "wave13i_tns_bulletins_compare.png"
STEMS = (
    "nws_009", "nws_bih", "nws_clas", "nws_cmi", "nws_cult", "nws_gat", "nws_gsbn", "nws_lit",
    "nws_lsl", "nws_mwb1", "nws_mwb2", "nws_navi", "nws_neb", "nws_ober", "nws_pps", "nws_vict",
)
SIZE, ROWS, GUTTER = 1024, 644, 8
TEXEL = 4  # Plate pixels in one retail texel.
FINE = 4  # Coverage samples along each side of a plate pixel.
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"


# Outlines, in retail texels


def curve(*points, steps=14):
    """Centripetal Catmull-Rom through hand-placed points, ends included."""
    p = np.asarray(points, float)
    p = np.vstack((2 * p[0] - p[1], p, 2 * p[-1] - p[-2]))
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t0 = 0.0
        t1 = t0 + np.hypot(*(b - a)) ** 0.5 + 1e-6
        t2 = t1 + np.hypot(*(c - b)) ** 0.5 + 1e-6
        t3 = t2 + np.hypot(*(d - c)) ** 0.5 + 1e-6
        t = np.linspace(t1, t2, steps, endpoint=False)[:, None]
        q = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
        r = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
        s = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        u = (t2 - t) / (t2 - t0) * q + (t - t0) / (t2 - t0) * r
        v = (t3 - t) / (t3 - t1) * r + (t - t1) / (t3 - t1) * s
        out.append((t2 - t) / (t2 - t1) * u + (t - t1) / (t2 - t1) * v)
    return fair(np.vstack((*out, p[-2:-1])), steps * 0.6)


def fair(path, reach):
    """Even out hand-placed points without shrinking the curve or moving its ends."""
    n = min(int(3 * reach), len(path) - 1)
    kernel = np.exp(-0.5 * (np.arange(-n, n + 1) / reach) ** 2)
    kernel /= kernel.sum()

    def soften(p):
        wide = np.vstack((2 * p[0] - p[n:0:-1], p, 2 * p[-1] - p[-2 : -n - 2 : -1]))
        return np.stack([np.convolve(wide[:, i], kernel, "valid") for i in range(2)], 1)

    once = soften(path)
    return 2 * once - soften(once)


def arc(cx, cy, rx, ry=None, start=0, stop=360, steps=160):
    a = np.radians(np.linspace(start, stop, steps))
    return np.stack((cx + rx * np.cos(a), cy + (ry or rx) * np.sin(a)), 1)


def join(*parts):
    return np.vstack([np.atleast_2d(np.asarray(p, float)) for p in parts])


def rect(x0, y0, x1, y1):
    return np.array(((x0, y0), (x1, y0), (x1, y1), (x0, y1)), float)


def pane(x0, y0, x1, y1, r):
    """A rectangle with round corners."""
    corners = ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270))
    return join(*(arc(x, y, r, r, a, a + 90, 16) for x, y, a in corners))


def mirror(points, axis):
    p = np.array(points, float)
    p[:, 0] = 2 * axis - p[:, 0]
    return p


def move(points, dx=0.0, dy=0.0, sx=1.0, sy=1.0):
    return np.asarray(points, float) * (sx, sy) + (dx, dy)


# Coverage masks at plate resolution, 0 to 1


def fine():
    from PIL import Image

    return Image.new("L", (SIZE * FINE, ROWS * FINE), 0)


def settle(image):
    """Average the fine samples into plate pixels."""
    return np.asarray(image.reduce(FINE), np.float32) / 255


def shape(*outlines, holes=()):
    from PIL import ImageDraw

    image = fine()
    pen = ImageDraw.Draw(image)
    k = TEXEL * FINE
    for ink, group in ((255, outlines), (0, holes)):
        for p in group:
            pen.polygon([tuple(q) for q in np.asarray(p, float) * k - 0.5], fill=ink)
    return settle(image)


def nib(points, wide, tall=None, cap=False):
    """Quads and joints of a polyline drawn with an elliptical nib."""
    tall = tall or wide
    scale = np.array((wide / 2, tall / 2))
    p = np.asarray(points, float) / scale
    out = []
    for a, b in zip(p, p[1:]):
        d = b - a
        length = np.hypot(*d)
        if length < 1e-6:
            continue
        n = np.array((-d[1], d[0])) / length
        out.append(np.array((a + n, b + n, b - n, a - n)) * scale)
    out.extend(arc(x, y, 1, steps=28) * scale for x, y in (p if cap else p[1:-1]))
    return out


def stroke(points, wide, tall=None, cap=False):
    return shape(*nib(points, wide, tall, cap))


def taper(points, widths, steps=8):
    """Outline of a brush line whose width follows its points."""
    p = np.asarray(points, float)
    c = curve(*p, steps=steps)
    w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths)
    d = np.gradient(c, axis=0)
    n = np.stack((-d[:, 1], d[:, 0]), 1) / (np.hypot(*d.T)[:, None] + 1e-9)
    return join(c + n * w[:, None] / 2, (c - n * w[:, None] / 2)[::-1])


def blur(a, sigma):
    """Gaussian blur in plate pixels with clamped edges."""
    a = np.asarray(a, np.float32)
    if sigma <= 0:
        return a
    n = max(int(3 * sigma + 1), 1)
    kernel = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2)
    kernel = (kernel / kernel.sum()).astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[axis] = (n, n)
        wide = np.pad(a, pad, mode="edge")
        total = np.zeros_like(a)
        for i, weight in enumerate(kernel):
            part = wide[i : i + a.shape[0]] if axis == 0 else wide[:, i : i + a.shape[1]]
            total += weight * part
        a = total
    return a


def shift(a, dx, dy):
    """Move a mask by whole plate pixels."""
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[max(dy, 0) : h + min(dy, 0), max(dx, 0) : w + min(dx, 0)] = a[
        max(-dy, 0) : h + min(-dy, 0), max(-dx, 0) : w + min(-dx, 0)
    ]
    return out


@lru_cache(None)
def grid():
    """Texel coordinates at the centre of each plate pixel."""
    y, x = np.mgrid[0:ROWS, 0:SIZE].astype(np.float32)
    return (x + 0.5) / TEXEL, (y + 0.5) / TEXEL


def depth(*outlines, limit=12.0):
    """Distance in texels to the nearest outline, for chiselled edges."""
    x, y = grid()
    best = np.full(x.shape, limit * limit, np.float32)
    for p in outlines:
        p = np.asarray(p, float)
        for a, b in zip(p, np.roll(p, -1, 0)):
            d = b - a
            if np.hypot(*d) < 1e-6:
                continue
            x0, y0 = np.maximum(((np.minimum(a, b) - limit) * TEXEL).astype(int), 0)
            x1, y1 = ((np.maximum(a, b) + limit) * TEXEL).astype(int) + 1
            if x1 <= 0 or y1 <= 0:
                continue
            box = slice(y0, y1), slice(x0, x1)
            u, v = x[box] - a[0], y[box] - a[1]
            t = np.clip((u * d[0] + v * d[1]) / (d @ d), 0, 1)
            best[box] = np.minimum(best[box], (u - t * d[0]) ** 2 + (v - t * d[1]) ** 2)
    return np.sqrt(best)


def facing(height):
    """Downhill direction of a height field, pointing out of a raised form."""
    gy, gx = np.gradient(height)
    size = np.hypot(gx, gy) + 1e-6
    return -gx / size, -gy / size


def noise(seed, scale, octaves=5, stretch=(1, 1), falloff=0.5, at=None):
    """Smooth value noise, 0 to 1. Scale is the coarsest cell in texels."""
    rng = np.random.default_rng(seed)
    x, y = at or grid()
    x, y = x - x.min(), y - y.min()
    total, weight, level = 0, 0, 1.0
    for _ in range(octaves):
        u, v = x / (scale * stretch[0]) + 7.31, y / (scale * stretch[1]) + 3.17
        table = rng.random((int(v.max()) + 3, int(u.max()) + 3), np.float32)
        i, j = u.astype(int), v.astype(int)
        s, t = u - i, v - j
        s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
        total = total + level * (
            (table[j, i] * (1 - s) + table[j, i + 1] * s) * (1 - t)
            + (table[j + 1, i] * (1 - s) + table[j + 1, i + 1] * s) * t
        )
        weight += level
        level *= falloff
        scale /= 2
    return total / weight


# Colour


def field(color):
    return np.ones((ROWS, SIZE, 3), np.float32) * np.asarray(color, np.float32)


def over(image, color, alpha):
    alpha = np.clip(alpha, 0, 1)[..., None]
    return image * (1 - alpha) + np.asarray(color, np.float32) * alpha


def light(image, color, amount):
    """Screen a glow over the image."""
    glow = np.clip(np.asarray(color, np.float32) / 255 * np.asarray(amount)[..., None], 0, 1)
    return 255 - (255 - image) * (1 - glow)


def ramp(t, *stops):
    """Piecewise colour ramp through (position, colour) stops."""
    where = [s[0] for s in stops]
    return np.stack([np.interp(t, where, [s[1][i] for s in stops]) for i in range(3)], -1)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


# Lettering


@lru_cache(None)
def face(name, size=400):
    from PIL import ImageFont

    return ImageFont.truetype(str(FONTS / name), size)


def line(runs, track=0.0):
    """Ink of one line set from (text, font, scale) runs, cropped to its bounds."""
    from PIL import Image, ImageDraw

    count = sum(len(r[0]) for r in runs)
    image = Image.new("L", (560 * count + 400, 1000), 0)
    pen = ImageDraw.Draw(image)
    x = 200.0
    for text, name, scale in runs:
        font = face(name, round(400 * scale))
        for i, letter in enumerate(text):
            pen.text((x, 600), letter, 255, font, anchor="ls")
            pair = text[i : i + 2]
            x += font.getlength(pair) - (font.getlength(pair[1:]) if len(pair) == 2 else 0) + track * 400
    return image.crop(image.getbbox())


def put(ink, box):
    """Stretch cropped ink onto a box measured in texels."""
    from PIL import Image

    k = TEXEL * FINE
    x0, y0, x1, y1 = (round(v * k) for v in box)
    image = fine()
    image.paste(ink.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    return settle(image)


def word(text, name, box, track=0.0):
    return put(line([(text, name, 1.0)], track), box)


def small_caps(text, name, box, ratio=0.8, track=0.0):
    """Leading capitals at full size, the rest as reduced capitals."""
    return put(line([(c.upper(), name, 1.0 if c.isupper() else ratio) for c in text], track), box)


def letters(name, *cells):
    """Place each (letter, x0, y0, x1, y1) on its own measured box."""
    return np.max([word(c, name, box) for c, *box in cells], 0)


# Squared faces drawn from strokes. X and Y span 0 to 1 at the centre of the
# stroke, from the left edge and the upper guide to the right edge and base line.


def bowl(x0, y0, x1, y1, r, start, stop, steps=48):
    """Part of a squared oval, angles in degrees with Y down."""
    a = np.radians(np.linspace(start, stop, steps))
    c, s = np.cos(a), np.sin(a)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return np.stack((cx + (x1 - x0) / 2 * np.sign(c) * abs(c) ** r, cy + (y1 - y0) / 2 * np.sign(s) * abs(s) ** r), 1)


def ess(r, end=20):
    return np.vstack((bowl(0, 0, 1, 0.49, r, -end, -270, 64), bowl(0, 0.49, 1, 1, r, -90, 180 - end, 64)))


EXTENDED = {
    "A": [[(0, 1.09), (0.44, 0), (0.56, 0), (1, 1.09)], [(0.16, 0.72), (0.84, 0.72)]],
    "B": [[(0, 0), (0.6, 0)], [(0, 0.49), (0.65, 0.49)], [(0, 1), (0.65, 1)], [(0, -0.12), (0, 1.12)],
          bowl(0.3, 0, 0.94, 0.49, 0.55, -90, 90), bowl(0.3, 0.49, 1, 1, 0.55, -90, 90)],
    "C": [bowl(0, 0, 1, 1, 0.52, 20, 340, 96)],
    "D": [[(0, 0), (0.5, 0)], [(0, 1), (0.5, 1)], [(0, -0.12), (0, 1.12)], bowl(0, 0, 1, 1, 0.52, -90, 90)],
    "E": [[(0, 0), (1.12, 0)], [(0, 0.49), (1, 0.49)], [(0, 1), (1.12, 1)], [(0, -0.12), (0, 1.12)]],
    "G": [np.vstack((bowl(0, 0, 1, 1, 0.52, 340, 30, 96), [(1, 0.55)])), [(0.52, 0.55), (1.12, 0.55)]],
    "I": [[(0, -0.12), (0, 1.12)]],
    "L": [[(0, -0.12), (0, 1.12)], [(0, 1), (1.12, 1)]],
    "M": [[(0, 1.12), (0, -0.12)], [(0.05, -0.04), (0.5, 0.96), (0.95, -0.04)], [(1, -0.12), (1, 1.12)]],
    "N": [[(0, 1.12), (0, -0.12)], [(0.03, 0), (0.97, 1)], [(1, -0.12), (1, 1.12)]],
    "O": [bowl(0, 0, 1, 1, 0.52, 0, 364, 120)],
    "P": [[(0, -0.12), (0, 1.12)], [(0, 0), (0.6, 0)], [(0, 0.6), (0.6, 0.6)], bowl(0.2, 0, 1, 0.6, 0.55, -90, 90)],
    "R": [[(0, -0.12), (0, 1.12)], [(0, 0), (0.6, 0)], [(0, 0.58), (0.6, 0.58)],
          bowl(0.2, 0, 0.98, 0.58, 0.55, -90, 90), [(0.56, 0.58), (1, 1.12)]],
    "S": [ess(0.55)],
    "T": [[(-0.12, 0), (1.12, 0)], [(0.5, 0), (0.5, 1.12)]],
    "U": [np.vstack(([(0, -0.12)], bowl(0, 0, 1, 1, 0.5, 180, 0), [(1, -0.12)]))],
    "W": [[(-0.05, -0.12), (0.24, 1), (0.5, 0.05), (0.76, 1), (1.05, -0.12)]],
}

OBLIQUE = {
    "P": [[(0, -0.14), (0, 1.14)], bowl(0, 0, 1, 0.6, 0.4, -90, 90), [(0, 0), (0.5, 0)], [(0, 0.6), (0.5, 0.6)]],
    "S": [ess(0.38, 12)],
    "r": [[(0, -0.14), (0, 1.14)], np.vstack(([(0, 0.05)], bowl(0, 0, 1, 1, 0.4, -100, -14, 20)))],
    "o": [bowl(0, 0, 1, 1, 0.42, 0, 364, 120)],
    "p": [[(0, -0.14), (0, 1.6)], bowl(0, 0, 1, 1, 0.42, 0, 364, 120)],
    "i": [[(0, -0.14), (0, 1.14)], [(0, -0.56), (0, -0.3)]],
    "e": [np.vstack(([(0, 0.56), (1, 0.56)], bowl(0, 0, 1, 1, 0.42, 0, -330, 110)))],
    "t": [np.vstack(([(0, -0.42)], bowl(0, 0, 1.3, 1, 0.42, 180, 90, 30), [(1, 1)])), [(-0.9, 0), (1.7, 0)]],
    "a": [np.vstack(([(0.02, 0)], bowl(0, 0, 1, 1, 0.42, -80, 0, 30), [(1, 1.14)])), bowl(0, 0.44, 1, 1, 0.42, 0, 364, 90)],
    "y": [np.vstack(([(0, -0.14)], bowl(0, 0, 1, 1, 0.42, 180, 80, 30))), np.vstack(([(1, -0.14)], bowl(0, 0, 1, 1.42, 0.42, 0, 90, 30), [(-0.35, 1.42)]))],
    "s": [ess(0.38, 12)],
    "m": [[(0, -0.14), (0, 1.14)], [(0, 0), (0.9, 0)], [(0.5, 0), (0.5, 1.14)], np.vstack((bowl(0.5, 0, 1, 1, 0.42, -90, 0, 24), [(1, 1.14)]))],
}


def drawn(table, cells, top, base, wide, tall=None, slant=0.0, caps="", cap_top=None):
    """Set (letter, left, right) cells between two guides with a single nib."""
    tall = tall or wide
    out = []
    y1 = base - tall / 2
    for letter, x0, x1 in cells:
        y0 = (cap_top if letter in caps else top) + tall / 2
        a, b = x0 + wide / 2, x1 - wide / 2
        for path in table[letter]:
            p = np.array(path, float)
            p = np.stack((a + p[:, 0] * (b - a), y0 + p[:, 1] * (y1 - y0)), 1)
            for q in nib(p, wide, tall):
                if not slant:
                    q[:, 1] = np.clip(q[:, 1], top, base)
                q[:, 0] += slant * ((top + base) / 2 - q[:, 1])
                out.append(q)
    return shape(*out)


def spread(text, edges):
    """Pair letters with their measured left and right edges."""
    return [(c, a, b) for c, (a, b) in zip(text.replace(" ", ""), edges, strict=True)]


# Flat marks


def draw_bih():
    """Biolith Chemical Products."""
    outer = join(
        (88, 19), (138, 19), curve((141, 19.1), (145.6, 21.6), (148.5, 25.8), (149.2, 29.6), (147.6, 34.4), (143.9, 38.6)),
        curve((146, 39), (152.5, 41.2), (160, 46), (166.3, 53.2), (169.8, 61.5), (169.9, 69.5), (166.8, 77.5), (160.4, 84.8), (152, 89.6), (142, 91.7), (134, 91.9)),
        (88, 91.9), (88, 35), (130.5, 35), curve((131, 35), (135, 33.7), (138.3, 31), (139, 28.6), (137.4, 25.8), (133.6, 23.4), (130, 22.9)), (88, 22.9),
    )
    hole = join((128, 41.9), curve((128.4, 41.9), (138, 44), (147.6, 49.4), (153.2, 56.2), (154.9, 62.5), (153.5, 69.5), (148.6, 77), (140.6, 83), (128.4, 86.9)), (128, 87))
    mark = shape(outer, holes=(hole,))
    image = field((252, 252, 252))
    image = over(image, (118, 104, 90), 0.95 * blur(shift(mark, 16, 16), 5))
    image = over(image, (245, 235, 217), mark)
    name = letters(
        "FRADMCN.TTF", ("B", 79.3, 107, 94.9, 131), ("I", 97.6, 107, 103.2, 131), ("O", 105.2, 106, 120.9, 132), ("L", 123.2, 107, 136.1, 131),
        ("I", 138, 107, 143.8, 131), ("T", 145.2, 107, 160, 131), ("H", 161.2, 107, 176.9, 131))
    image = over(image, (90, 48, 11), name)
    return over(image, (112, 74, 38), small_caps("Chemical Products", "GOTHICB.TTF", (75, 136.6, 180.6, 146), 0.84, -0.012))


def draw_cmi():
    """Core Mining Industries."""
    dark, leaf_green = (29, 71, 4), (157, 218, 84)
    image = field((252, 253, 248))
    image = over(image, dark, shape(rect(60, 15, 196, 106)))
    image = over(image, (16, 50, 0), shape(rect(60, 15, 196, 106), holes=(rect(60.7, 15.7, 195.3, 105.3),)) * 0.5)
    image = over(image, leaf_green, shape(rect(64.2, 19, 155, 102)))
    image = over(image, dark, shape(rect(93, 30, 156, 61)))
    image = over(image, (253, 207, 52), shape([(96.6, 33.2), (125.5, 46.1), (154, 33.4), (154, 57.6), (96.6, 57.6)]))
    strand = taper(
        [(159.1, 14.6), (160.7, 10.2), (164.6, 5.2), (169.6, 2.1), (175, 0), (180.4, -2.2), (185.2, -5.4), (188.6, -9.7), (190.9, -14.3), (191.8, -19.8)],
        (0, 2.6, 4.6, 5, 4.8, 5, 4.8, 3.6, 2, 0))
    rope = shape(*(move(strand, 0, 14.9 + 11.12 * i) for i in range(9)))
    image = over(image, (152, 133, 83), rope * shape(rect(158.6, 19, 192.2, 102)))
    text = np.max([word("CMI", "COPRGTL.TTF", (104.2, 111.6, 151.2, 130.2))] + [small_caps(t, "COPRGTL.TTF", box, 0.6, -0.015) for t, box in (
        ("Core", (32.8, 132.7, 79.8, 148.6)), ("Mining", (83.8, 132.9, 136.8, 148.6)), ("Industries", (142.2, 132.9, 223.4, 148.6)))], 0)
    text = smooth(0.06, 0.55, blur(text, 1.0))
    image = over(image, (24, 58, 2), 0.95 * blur(shift(text, 4, 3), 0.8))
    return over(image, (146, 214, 76), text)


def draw_cult():
    """Lanteen."""
    ink, gold = (0, 0, 0), (251, 215, 28)
    image = over(field((0, 0, 0)), (252, 253, 248), shape(rect(0, 0, 78, 161)))
    image = over(image, ink, shape(
        join(curve((53.8, 11.4), (45, 21.8), (36.4, 33.6), (28.8, 46), (24, 55.6), (22, 62)), curve((23.6, 63), (30.5, 63.1), (38, 62), (46, 60.2), (52.8, 57.8), (57.2, 55.3)),
             curve((56.5, 54.9), (49, 55.1), (42, 54.4), (37.6, 53.1), (36.1, 51.4), (36.6, 47), (38.8, 40), (43, 30.4), (48, 20.4), (53.8, 11.4))),
        arc(39.5, 81.1, 16.3, 16.5),
        join(curve((22.4, 106.6), (28.5, 103.2), (36.5, 100.4), (45.5, 98.9), (52.5, 98.7), (57, 99.4)), curve((57.9, 100.8), (56.8, 104.8), (53.6, 112.6), (48.2, 121.6), (41.6, 131), (33.6, 141.8), (25.8, 150.7)),
             curve((29.6, 144.2), (35.7, 133.6), (40, 124.6), (42.6, 116), (43.7, 110.4), (42.4, 108.2), (38, 107.3), (30, 107), (22.4, 106.6)))))
    image = over(image, gold, shape(
        join(curve((47.8, 20.6), (40.2, 31), (33, 42), (27.4, 52.6), (25, 60.2)), curve((26.2, 62), (34, 62.1), (42.4, 60.6), (50, 58.4), (55, 56.4)),
             curve((47.6, 56.9), (40.4, 56.2), (36.4, 55), (35.2, 53), (35.4, 49), (37.3, 41.6), (41.2, 32.8), (47.8, 20.6))),
        arc(40.8, 81.7, 14.7, 15.2),
        join(curve((26.4, 105.9), (33.6, 103), (42, 101.4), (50, 100.9), (56.4, 101.2)), curve((57.2, 102.4), (56, 106), (52.8, 113.4), (47, 122.6), (40.4, 132.2), (33, 141.6)),
             curve((36.9, 134.4), (41.2, 125.4), (44.6, 115.8), (46.4, 109.4), (45.6, 107.3), (42, 106.2), (35, 105.8), (26.4, 105.9)))))
    return over(image, (250, 252, 222), word("Lanteen", "tahomabd.ttf", (87, 68.9, 212, 91.3), 0.03))


def draw_gat():
    """Gate Industries."""
    sky, deep, shade = (24, 124, 255), (0, 0, 140), (8, 19, 40)
    violet, navy, edge = (50, 48, 255), (0, 27, 58), (32, 82, 118)
    image = field((0, 0, 0))
    axis = 127.85
    left = [(81, 88), (112.4, 119.4), (109.4, 120), (81.4, 105), (79, 104)]
    core = [(82.3, 93.4), (109.4, 120), (97.6, 121.8), (81.3, 105)]
    image = over(image, violet, shape([(115, 13.6), (140.6, 13.6), (150.2, 26), (106, 26)], left, mirror(left, axis)))
    cores = ([(118.1, 16), (137.9, 16), (146, 27.1), (110, 27.1)], core, mirror(core, axis))
    image = over(image, edge, shape(*cores))
    image = over(image, navy, shape(*cores) * smooth(0.35, 0.75, depth(*cores, limit=2)))
    image = over(image, shade, shape(
        join(curve((90.4, 78), (92.4, 87), (98.4, 96.2), (107, 103.6), (117, 108), (127, 109.4), (137, 108.2), (147, 103.8), (154.4, 97.4), (159.4, 89.4), (161.7, 80)), (158, 74), (120, 92), (92, 72)),
        curve((131, 35.8), (122, 38.4), (114, 44), (109.6, 51), (115, 46.4), (123, 42), (132, 40.2), (141, 40.3), (149, 43.4), (156, 48.4), (149.6, 41.4), (141, 37.2), (131, 35.8))))
    image = over(image, deep, shape(
        join(curve((133, 35), (123, 38.2), (114, 44.8), (108, 53.6), (104.8, 63.6), (105, 71.6), (108, 78.6), (113.6, 84.8), (120.6, 88.6), (128, 89), (134.6, 87), (138.7, 82)),
             curve((139.2, 79), (140.2, 75), (138.6, 72.4), (135, 71.8), (131.4, 73.4), (130, 77.6)), (127.6, 78.4), (125.4, 78),
             curve((125.6, 74), (129, 68.6), (135.4, 64), (143, 62.8), (151, 64.8), (157, 69.6), (160.6, 76), (161.2, 82), (158.8, 89.4), (153, 96.6), (145, 101.8), (135, 104.1), (125, 103.8),
                   (113, 99.8), (103, 92.6), (96, 83.4), (92.2, 74), (91, 64), (95, 52), (103, 42), (116, 35.4), (133, 35)))))
    image = over(image, shade, shape(
        curve((125.2, 80.4), (126, 75.6), (128.2, 77.6), (127.6, 84), (125.2, 80.4)),
        curve((129.8, 78), (131.4, 73.4), (135.2, 71.8), (138.8, 72.6), (140.2, 75.6), (139, 80), (136.6, 77.4), (133.6, 76.5), (129.8, 78))))
    image = over(image, sky, shape(
        join(curve((91.4, 82), (89.4, 75), (89.1, 67), (90.8, 58), (95, 49), (102, 40.6), (111.4, 34.6), (121.6, 31.4), (131.4, 30.9), (141.4, 33), (150.4, 37.8), (158, 45.4), (163.2, 53.8), (166.2, 62), (167, 69.4)),
             curve((167, 69.4), (165, 61), (161.4, 54), (155.6, 46.6), (148.6, 40.8), (140.4, 37), (131, 35.4), (121.6, 36), (112.6, 39.2), (104.4, 44.6), (97.6, 52.6), (92.8, 62), (90.9, 72), (91.4, 82))),
        join(curve((124.6, 80.2), (123, 76.2), (124, 71.2), (127.8, 66), (134, 61.9), (141.4, 60.4), (149.2, 62), (155.8, 66.8), (160, 73), (161, 78.4)),
             curve((161, 78.4), (157, 71), (151, 66.8), (143, 65), (135.8, 66), (130, 69.8), (126.4, 75), (124.6, 80.2))),
        join(curve((105, 70), (107, 78), (111.2, 84.4), (117.4, 89.2), (125, 91.9), (132, 91.7), (137.2, 89.2), (139.7, 85.2), (139, 81.6)),
             curve((139, 81.6), (135.6, 85.8), (130, 88), (123, 88), (116, 85.4), (110, 79.8), (105, 70)))))
    return over(image, (176, 181, 191), word("GATE INDUSTRIES", "verdanab.ttf", (28.9, 134.2, 226, 148.9), -0.02))


def star(cx, cy, r, inner=0.42):
    a = np.radians(np.arange(10) * 36 - 90)
    k = np.where(np.arange(10) % 2, r * inner, r)
    return np.stack((cx + k * np.cos(a), cy + k * np.sin(a)), 1)


def draw_gsbn():
    """GalSpan contract pilot bonus programme."""
    image = field((0, 5, 0))
    axis = 126.2
    horn = join(
        curve((96.4, 41.4), (86, 45.4), (75.6, 52.6), (68.4, 62), (66, 72), (68.2, 82.4), (75.4, 92), (86, 100.4), (96, 105.4), (104, 107.2)),
        curve((104, 107.2), (109.6, 103.2), (114, 97), (117, 89.6)), curve((117, 89.6), (109.6, 89.4), (100.6, 86.8), (92, 81), (86.2, 73), (84, 64.6), (86, 56), (91, 48), (96.4, 41.4)))
    horns = (horn, mirror(horn, axis))
    globe = arc(axis, 64.5, 36.4, 36.2)
    wing, ball = shape(*horns), shape(globe)
    whole = np.maximum(wing, ball)
    image = over(image, (74, 76, 70), np.clip(1.25 * blur(whole, 10), 0, 1))
    image = over(image, (6, 0, 38), ball)
    image = over(image, (92, 94, 88), wing * 0.9)
    image = over(image, (1, 1, 1), smooth(0.25, 0.8, depth(*horns, limit=2)) * wing)
    ink = shape(*(star(x, y, 7.2) for x, y in ((axis, 26.1), (92.2, 37), (159.2, 37.9), (79.2, 66), (172.3, 66))))
    image = over(image, (122, 126, 138), shift(ink, 2, 2))
    image = over(image, (255, 200, 80), ink)
    white = (245, 246, 244)
    image = over(image, white, drawn(EXTENDED, spread("GALSPAN CORPORATION", (
        (42.2, 50.4), (51.8, 60.8), (62.4, 69), (69.8, 77.6), (79.8, 87.2), (88.4, 97.4), (99, 106.8), (114.4, 122.4), (124.2, 132.4), (134.2, 142),
        (144, 151.6), (153, 161.2), (163.2, 171), (172.2, 181.2), (181.4, 188.8), (190.2, 191.9), (194, 202.4), (204.8, 213.2))), 7, 16.1, 1.75))
    image = over(image, white, drawn(EXTENDED, spread("CONTRACT PILOT", (
        (55, 64), (66.8, 76), (79.2, 88.4), (91.4, 99.4), (102.4, 111), (113.6, 123.4), (125.8, 134.6), (136.8, 145.2), (155.6, 164), (167.4, 169.3), (173, 180),
        (182.4, 191.6), (194, 202.2))), 126.1, 136.1, 1.9))
    return over(image, white, drawn(EXTENDED, spread("BONUS REWARDS PROGRAM", (
        (6.9, 15.2), (18, 27.2), (30.6, 39.8), (43.6, 52.2), (55.4, 64), (74.8, 83.4), (86.4, 94), (96.4, 110.8), (113, 122.8), (125.8, 134.2), (137.2, 146.6), (149.4, 158.2),
        (168.8, 177.2), (180.2, 188.8), (191.2, 200.4), (203.2, 212.8), (216, 224.6), (226.8, 237), (240, 251.8))), 140.1, 150.1, 1.9))


def draw_lit():
    """Lorian Industrial Technologies."""
    sand, sun, umber = (221, 212, 188), (255, 224, 146), (75, 47, 38)
    image = field((253, 253, 253))
    image = over(image, sand, shape(
        [(99.8, 15.4), (99.8, 81), (157.2, 81), (142.2, 102), (84.5, 102), (84.5, 35.8)],
        [(110, 26), (144.6, 26), (144.6, 71), (139.4, 71), (139.4, 31), (110, 31)], [(157, 26), (171.4, 26), (165.4, 31), (157, 31)]))
    image = over(image, sun, shape(
        [(120, 47.8), (120, 66), (131.4, 66), (127.6, 70), (116.4, 70), (116.4, 51.4)],
        join(curve((119.9, 34.8), (117.1, 37.6), (115.9, 40.8), (117, 43.8), (120, 45.8), (123.4, 46), (126.6, 44.6), (129.6, 41.8)),
             curve((129.6, 41.8), (126.6, 42.8), (123.4, 42.3), (121, 40.4), (119.7, 37.6), (119.9, 34.8)))))
    text = np.maximum(word("LORIAN", "palab.ttf", (69.2, 114.6, 182.8, 136), -0.03), word("Industrial Technologies", "palab.ttf", (57.8, 139.4, 198.2, 154.6), -0.03))
    return over(image, umber, text)


def draw_lsl():
    """League of Scientists."""
    rust, flame = (147, 32, 4), (255, 140, 79)
    image = field((0, 0, 0))
    claw = join(
        curve((40.2, 58.4), (42, 49.4), (46.2, 39.2), (53, 29.6), (62.4, 21.8), (74, 16.6), (87.6, 14.8), (100.8, 16.4), (112, 20.4), (121, 26.2), (128.1, 33)),
        curve((128.1, 33), (123.8, 38.4), (120.4, 46.4), (117.8, 58.2)),
        curve((117.8, 58.2), (116.4, 50), (112.6, 42.4), (106, 35.2), (97, 29.4), (87, 26.2), (77, 25.6), (66.4, 27.8), (56.6, 32.8), (48.2, 40.8), (42.8, 50.2), (40.2, 58.4)))
    image = over(image, rust, shape(claw, 2 * np.array((128, 57.9)) - claw, [(137, 62), (142, 74), (134, 84), (128.5, 82.4), (127, 80), (133, 72)]))
    ribbon = join(
        curve((50, 84.2), (58, 91.8), (67, 97), (78, 100.2), (89, 101.1), (100.4, 99.8), (112, 95.2), (122, 88.2), (130.4, 79), (135.6, 69), (138.2, 58), (140.2, 48), (145.2, 38.6), (153.2, 31.2), (163.4, 27),
              (175, 25.8), (187, 27.6), (196, 31.6), (204.2, 37.2)),
        curve((204.2, 37.2), (198, 31), (189, 26), (178, 23), (168, 22.8), (158, 25), (148, 30.4), (140, 38.4), (135.4, 47), (133, 56), (131.2, 65), (127.6, 73.4), (121.6, 81.4), (112, 89.8), (100, 95.8),
              (88, 97.9), (76, 96.9), (65, 93.4), (56, 88.4), (50, 84.2)))
    image = over(image, flame, shape(ribbon))
    return over(image, (242, 242, 222), word("League of Scientists", "trebucbd.ttf", (26.6, 117.7, 234.2, 139.2)))


def draw_ober():
    """Oberon."""
    image = field((0, 0, 0))
    near = join(
        curve((90, 25), (96, 19.6), (104.6, 15), (114.6, 12.6), (125.6, 11.8), (138, 13.4), (151, 18), (162, 25.4), (171, 35), (177, 46), (179.8, 57.4), (179.6, 70), (176, 82.8), (169, 94.8), (159, 104.8), (149, 110.8), (136.6, 115)),
        curve((136.6, 115), (144.4, 109.4), (151, 102.4), (156.6, 92), (160.2, 80), (161.2, 68), (160, 57), (156.2, 47), (150, 38.4), (141, 30.4), (131, 25), (120, 21.6), (109, 20.6), (99, 21.8), (90, 25)))
    far = join(
        curve((111.8, 25), (101, 27), (90.6, 32.4), (81.4, 40.6), (75, 51), (72, 63), (72.4, 76), (77, 88.4), (85, 98.8), (95, 106), (106, 110), (117, 111), (129, 109.4), (139, 105), (148, 98.6)),
        curve((148, 98.6), (138, 101), (127, 100.8), (117, 98), (106, 91.6), (99, 82.4), (94.6, 71), (93, 59), (94.4, 48), (99, 37), (105, 29.6), (111.8, 25)))
    image = over(image, (0, 92, 12), blur(shape(far), 1.6))
    image = over(image, (0, 241, 38), shape(near))
    ring = arc(0, 0, 1), arc(0, 0, 1)

    def oval(cx):
        a = np.radians(-12)
        inner = ring[1] * (8.1, 9.9)
        inner = np.stack((inner[:, 0] * np.cos(a) - inner[:, 1] * np.sin(a), inner[:, 0] * np.sin(a) + inner[:, 1] * np.cos(a)), 1)
        return move(ring[0] * (11.6, 11.9), cx, 134.2), move(inner, cx, 134.2)

    pairs = [oval(76.4), oval(155.6)]
    text = shape(
        *(p[0] for p in pairs),
        join((89.8, 122.7), curve((97, 122.7), (101.2, 124.2), (102.9, 127.8), (102, 131.2), (99.4, 133.4)), curve((99.4, 133.4), (102.6, 135.8), (103.9, 139.6), (102.6, 143.2), (98.8, 145.6), (93, 146)), (89.6, 146), curve((90.4, 142), (90.4, 127))),
        join((106.7, 122.7), (119.2, 122.7), (118.2, 126.6), curve((116.4, 125.4), (113.8, 125.1), (110.8, 125.1)), (110.8, 132.7), (118.2, 132.7), (117.2, 136.4), curve((115.4, 135.3), (113, 135), (110.8, 135)), (110.8, 143.4),
             curve((114.8, 143.5), (118, 142.8), (120.4, 141.5)), (119.2, 146), (106.5, 146), curve((107.3, 142), (107.3, 127))),
        join((123.5, 122.7), curve((131, 122.7), (135.4, 124.4), (137.4, 128.2), (136, 132.4), (132, 135)), curve((132, 135), (135.8, 139.6), (141.8, 146)), (138.2, 146), curve((135.6, 144.2), (131, 138.8), (128.1, 135.4)), curve((128, 142), (128.7, 146)),
             (123.5, 146), curve((124.2, 142), (124.2, 127))),
        join((169.8, 122.7), (175.3, 122.7), (187.2, 139), curve((187.2, 127), (186.4, 122.7)), curve((191.8, 122.7), (191, 127)), (191, 146), (187.4, 146), (176, 130.2), curve((176, 142), (176.9, 146)), curve((171.7, 146), (172.6, 142)), (172.6, 126.6)),
    )
    counters = shape(
        *(p[1] for p in pairs),
        join((94, 125.1), curve((95.6, 125), (98.4, 126.2), (99.1, 128.8), (97.6, 131.6), (94, 132.8))), join((94, 134.6), curve((96, 134.7), (98.8, 137), (99.8, 140), (98.4, 142.8), (95.4, 143.8)), (94, 143.8)),
        join((128, 125.2), curve((130, 125.2), (133, 126.3), (133.8, 129), (132.4, 132.3), (128, 134))))
    return over(image, (252, 252, 252), text * (1 - counters))


def draw_pps():
    """Phobos Proprietary Systems."""
    violet, amber, red = (75, 53, 176), (226, 104, 8), (214, 24, 24)
    image = field((0, 0, 0))
    frame = join(
        (40, 23), (69.8, 23), curve((69.8, 23), (62, 29.2), (56, 36.4), (52, 45), (50.8, 55), (53.8, 66), (60, 75), (68.6, 81.8), (77, 84.7), (84, 85)), (84, 112), (40, 112))
    hollow = join((44, 27), curve((62.4, 27), (55.2, 34), (49.6, 43.4), (47, 54), (48.4, 65), (53, 74.6), (60, 82.6), (69, 87.6), (80, 89.1)), (80, 108), (44, 108))
    image = over(image, violet, shape(frame, holes=(hollow,)))
    image = over(image, violet, shape(join(
        curve((54.4, 47.4), (57, 39), (62.4, 31), (70.4, 25.4), (80, 23), (91, 24), (101, 29), (109, 38), (113, 49), (112.6, 59), (108.4, 69), (101.4, 76), (93.4, 80.4), (84.6, 81.8)),
        curve((84.6, 81.8), (92, 79.2), (99.2, 74), (104.6, 66), (107, 56), (106, 46), (101.6, 37.6), (94, 31.2), (85, 28.2), (76, 28.4), (67.4, 31.6), (60.4, 37.4), (54.4, 47.4)))))
    image = over(image, amber, shape(join(
        curve((63, 49.8), (65.4, 44), (70, 39.4), (76.4, 37), (83.4, 37.6), (90, 41.8), (94, 48), (95, 54), (93, 61), (88, 66.4), (82, 68.9), (74, 68.5)),
        curve((74, 68.5), (81, 67.2), (87, 63.4), (90.6, 57.4), (90.8, 51), (88, 45), (82.4, 41), (76, 39.8), (70, 41.8), (63, 49.8)))))

    def post(x0, x1):
        return join((x0 - 0.7, 97), (x1 + 0.7, 97), curve((x1, 99.6), (x1, 111.4)), (x1 + 0.7, 114), (x0 - 0.7, 114), curve((x0, 111.4), (x0, 99.6)))

    ess_line = join(
        (192.6, 97), (205.2, 97), (205.2, 102.2), (203.8, 102.2), curve((203.6, 101.2), (203, 100.2), (201.6, 99.9)), (195.6, 99.9), (195.6, 102.4), (202.4, 102.4), arc(202.4, 105.8, 3.4, 3.4, -90, 0, 12),
        arc(202.4, 110.6, 3.4, 3.4, 0, 90, 12), (190.2, 114), (190.2, 108.6), (191.8, 108.6), curve((192, 109.8), (192.8, 110.9), (194.2, 111.2)), (199.6, 111.2), (199.6, 107.8), (192.8, 107.8), arc(192.8, 104.6, 3.2, 3.2, 90, 180, 12), arc(192.8, 100.2, 3.2, 3.2, 180, 270, 12))
    image = over(image, red, shape(
        post(91, 96.8), pane(91, 97, 108, 107.4, 3), post(110.3, 115.8), post(121.3, 126.8), rect(114, 103.8, 123, 105.8), pane(130, 97, 148, 114, 4),
        post(151, 155.8), pane(150.6, 97, 167, 105.8, 2.6), pane(150.6, 104.2, 167.4, 114, 3), pane(169.6, 97, 187.6, 114, 4), ess_line,
        holes=(pane(96.8, 99.6, 101.8, 105, 1), pane(136, 99.6, 142, 111.3, 1.8), pane(156, 99.6, 161, 103.8, 0.9), pane(156, 106.6, 161, 111.2, 0.9), pane(175.6, 99.6, 181.6, 111.3, 1.8))))
    edges = ((90.8, 99.4), (100, 106.2), (106.4, 114.6), (115.6, 123.4), (124.2, 131), (131.6, 134.8), (136.2, 143.4), (145, 150.4), (151.4, 159), (160.4, 167), (166.6, 174.4),
             (178.8, 187.2), (187.8, 195.4), (196.6, 204.6), (205.8, 211.2), (212, 219.6), (220.6, 233.8), (234.6, 242.6))
    return over(image, red, drawn(OBLIQUE, spread("Proprietary Systems", edges), 122.9, 129.2, 3.1, 1.65, 0.27, "PS", 120.8))


# Chiselled marks


def draw_clas():
    """Clashsphere."""
    image = field((0, 0, 0))
    x, y = grid()
    blades = (
        join((127.2, 22.8), (139.8, 31.2), curve((139.8, 31.2), (133, 29.8), (127.2, 29.4), (121, 29.8), (114.2, 31.2))),
        join(curve((95.2, 44.2), (103.6, 38.6), (110.4, 34.6), (118, 32.4), (127, 31.7), (136, 32.4), (143.6, 34.6), (150.6, 38.8), (159, 44.4)),
             curve((159, 44.4), (149, 39.8), (139, 36.6), (127, 35.4), (115, 36.6), (105, 39.8), (95.2, 44.2))),
        join((36.8, 84.8), (68.6, 84.8), curve((68.6, 84.8), (70, 90), (73, 95.4), (78, 100), (85, 104.2)), curve((85, 104.2), (74, 100.4), (60, 95.2), (48, 90.2), (36.8, 84.8))),
        join(curve((93, 84), (103, 90.2), (115, 94.6), (127, 96), (139, 94.6), (151, 90.2), (161, 84.4)), curve((161, 84.4), (146, 95.8), (127.2, 110)), curve((127.2, 110), (108, 96), (93, 84))),
        join(curve((46, 90), (61, 97.6), (78, 104.6), (95, 109.6), (112, 112.6), (127, 113.3), (143, 112.6), (160, 109.6), (177, 104.6), (193, 98), (208.4, 90.2)), curve((208.4, 90.2), (168, 115.4), (127.2, 141.2)),
             curve((127.2, 141.2), (88, 116.4), (46, 90))),
        join((186, 84.8), (217, 84.8), curve((217, 84.8), (205, 90.4), (192, 95.8), (180, 100.4), (168.8, 104.2)), curve((168.8, 104.2), (177, 99.4), (182, 94), (184.6, 89), (186, 84.8))),
    )
    metal = ramp(x / 256 + (y - 100) / 420, (0.25, (146, 104, 58)), (0.5, (152, 116, 50)), (0.85, (170, 144, 48)))
    upper = smooth(60, 34, y)[..., None]
    metal = metal * (1 - upper) + np.array((190, 158, 52)) * upper
    d = depth(*blades, limit=3)
    nx, ny = facing(blur(d, 1.2))
    slope = smooth(1.7, 0.6, d)
    lit = nx * 0.25 - ny * 0.97
    metal = over(metal, ramp(x / 256, (0.2, (206, 136, 128)), (0.8, (202, 154, 110))), slope * smooth(0.1, 0.9, lit) * smooth(20, 60, y))
    metal = over(metal, (246, 196, 104), slope * smooth(0.1, 0.9, lit) * smooth(46, 40, y))
    metal = over(metal, (104, 84, 4), slope * smooth(0.1, 0.8, -lit) * 0.85)
    brushed = noise(31, 3, 4, (9, 0.35)) - 0.5
    ink = shape(*blades)
    image = over(image, (44, 36, 0), blur(ink, 3) * 0.7)
    image = over(image, metal * (1 + 0.09 * brushed[..., None]), ink)

    ess_mark = np.array([(90, 50), (95.1, 50), (95.1, 51.9), (85.2, 61.6), (95.1, 72), (95.1, 78), (80.8, 78), (80.8, 74), (89.6, 74), (80.8, 64.6), (80.8, 59.2)])
    aitch = np.array([(97.4, 52.6), (100, 50), (103.8, 50), (101.6, 52.4), (101.6, 60), (109, 60), (109, 50), (113.4, 50), (113.4, 75.2), (110.8, 78), (107.4, 78), (109, 76.2), (109, 64), (101.6, 64), (101.6, 78), (97.4, 78)])
    ell = np.array([(169, 56), (175, 50), (185, 50), (185, 54), (177, 54), (173, 58), (173, 60), (181, 60), (181, 64), (173, 64), (173, 70), (177, 74), (185, 74), (185, 78), (175.2, 78), (169, 71.9)])
    name = (
        [(38.8, 50), (45, 50), (45, 58), (41, 58), (41, 54.8), (33, 62.4), (33, 70), (37.2, 74), (41, 74), (41, 72), (45, 72), (45, 78), (35.4, 78), (29, 71.8), (29, 60)],
        [(48.6, 53.6), (52.2, 50), (56.2, 50), (52.8, 53.8), (52.8, 74), (58.8, 74), (77, 50), (77, 78), (73, 78), (73, 68), (67, 68), (60, 78), (48.6, 78)],
        ess_mark, aitch, ess_mark + (36, 0),
        [(133, 50), (139, 50), (147.2, 58.9), (137.6, 68), (137.6, 78), (133, 78)], aitch + (52.3, 0), ell,
        [(188, 50), (206, 50), (205, 54), (193.9, 65.2), (206.4, 78), (200.8, 78), (192, 69), (192, 78), (188, 78)], ell + (40, 0))
    holes = ([(137.6, 53.9), (142.6, 59), (137.6, 63.8)], [(192, 54), (199, 54), (192, 61.6)], [(70.4, 64), (73, 60.6), (73, 64)])
    ink = shape(*name, holes=holes)
    d = blur(np.minimum(depth(*name, *holes, limit=3), 2.1), 1.6)
    nx, ny = facing(d)
    gy, gx = np.gradient(d)
    firm = smooth(0.02, 0.2, np.hypot(gx, gy))
    side = np.clip((-nx * 0.74 + ny * 0.68) * firm, -1, 1)
    tone = ramp(side, (-1, (108, 100, 236)), (-0.6, (128, 122, 220)), (0, (176, 168, 158)), (0.55, (228, 224, 112)), (0.85, (240, 234, 116)), (1, (246, 218, 112)))
    rim = smooth(0.75, 0.1, depth(*name, *holes, limit=3)) * smooth(0.2, 0.8, side)
    tone = over(tone, (250, 176, 104), rim * 0.75)
    image = over(image, (70, 74, 0), blur(shift(ink, -2, 2), 2.6) * 0.62)
    image = over(image, (28, 18, 92), blur(shift(ink, 3, -2), 2.4) * 0.5)
    return over(image, tone, ink)


def slate(seed):
    """Dark cracked stone."""
    x, y = grid()
    grit, wide = noise(seed, 6, 6, falloff=0.75), noise(seed + 1, 60, 4)
    pool = np.exp(-(((x - 118) / 62) ** 2 + ((y - 92) / 60) ** 2))
    level = 17 + 17 * pool + 20 * (wide - 0.5) + 15 * (grit - 0.5) * (0.5 + pool)
    rng = np.random.default_rng(seed + 2)
    dark, pale = [], []
    for _ in range(34):
        p = np.array((rng.uniform(0, 256), rng.uniform(0, 161)))
        turn = rng.uniform(0, 2 * np.pi)
        path = [p]
        for _ in range(rng.integers(6, 18)):
            turn += rng.normal(0, 0.55)
            p = p + rng.uniform(1.4, 4.4) * np.array((np.cos(turn), 0.6 * np.sin(turn)))
            path.append(p)
        dark.append(taper(path, (0, 0.55, 0.3, 0.5, 0), 3))
        pale.append(dark[-1] + (0.3, 0.45))
    level = level + 9 * shape(*pale) * (0.3 + pool) - 14 * shape(*dark)
    veins = smooth(0.62, 0.8, noise(seed + 3, 9, 5, (0.28, 1.6), 0.7)) * np.exp(-(((x - 108) / 22) ** 2 + ((y - 92) / 26) ** 2))
    level = level + 13 * veins
    return np.repeat(np.clip(level, 5, 90)[..., None], 3, 2) * (1, 1, 1.01)


def draw_navi():
    """NaviTec."""
    x, y = grid()
    image = slate(41)
    marks = (
        join(curve((55.2, 19), (70, 20.8), (85, 25), (100, 31.6), (115, 40.8), (130, 53.4), (143, 67), (154, 82), (162.4, 98), (167.4, 113), (169.8, 128), (169.6, 148.6)),
             curve((169.6, 148.6), (167.4, 132), (163, 115), (157, 101), (148, 86), (137, 72.4), (124, 60), (110, 50), (97, 42.6), (85.8, 38.2)), (85.8, 129.6), (55.2, 129.6)),
        join(curve((115.4, 34.6), (118.6, 34), (121.6, 33)), (138.4, 6), (123.4, 39.6)),
        join(curve((137.8, 50), (143, 52), (147.4, 52.4)), (187.4, 16.4), (148.4, 62)),
        join((158.2, 75), (172, 88), (246, 55), (169.8, 100.2)),
    )
    ink = shape(*marks)
    image = over(image, (0, 0, 0), blur(shift(ink, 5, 10), 5) * 0.55)
    backs = [p + (-1.2, 2.2) for p in marks]
    image = over(image, (2, 92, 38), np.maximum(shape(*backs), shape(*(p + (-0.6, 1.1) for p in marks))))
    cloud = noise(47, 13, 4, (0.8, 1.4), 0.5)
    bright = smooth(20, 100, y) * 0.1 + smooth(150, 60, x) * 0.04
    gold = ramp(cloud + bright, (0.36, (180, 116, 6)), (0.52, (198, 144, 14)), (0.68, (216, 164, 6)), (0.84, (246, 198, 0)))
    gold = gold * (0.94 + 0.12 * noise(48, 2, 3, falloff=0.7)[..., None])
    far = np.maximum(smooth(124, 136, x) * smooth(34, 14, y), smooth(152, 184, x) * smooth(52, 20, y))
    gold = over(gold, (128, 108, 32), np.maximum(far * 0.85, 0.7 * smooth(196, 238, x)))
    d = depth(*marks, limit=4)
    nx, ny = facing(blur(d, 1.2))
    up = smooth(0.15, 0.55, nx * 0.72 - ny * 0.7)
    gold = over(gold, (120, 92, 18), smooth(1.7, 0.3, d) * (1 - up) * 0.6)
    gold = over(gold, (150, 104, 12), smooth(2.9, 1.7, d) * up * 0.45)
    gold = over(gold, (255, 211, 92), smooth(1.95, 1.6, d) * up)
    gold = over(gold, (255, 232, 146), smooth(0.7, 0.2, d) * up * 0.6)
    under = smooth(0.2, 0.7, -nx * 0.6 + ny * 0.8) * smooth(86, 92, x)
    gold = over(gold, (244, 206, 92), smooth(0.75, 0.55, d) * smooth(0.12, 0.3, d) * under * 0.85)
    image = over(image, gold, ink)
    text = word("NaviTec", "lucon.ttf", (55, 133.6, 144.2, 153.1))
    image = over(image, (0, 0, 0), blur(shift(text, 5, 5), 3) * 0.85)
    return over(image, (240, 250, 251), text)


def draw_neb():
    """Nebula Tours."""
    x, y = grid()
    image = field((248, 248, 248))
    wave = join(
        curve((32.8, 101), (38.4, 87.6), (45, 73), (53, 57.6), (63, 42.8), (74, 30.4), (86, 20.4), (98, 13.6), (106.4, 11), (111.4, 11.8), (114, 15.2), (113.9, 19.4), (112.4, 28), (110, 42), (108, 57), (107.8, 69),
              (109.8, 78.6), (114.6, 85.4), (122.4, 89.2), (133, 90.8), (148, 90.4), (163, 88), (178, 83.6), (193, 77), (206, 69), (217, 59.4), (227.4, 48.2)),
        curve((227.4, 48.2), (219, 59.4), (208, 70.4), (195, 81), (180, 91), (163, 99.4), (146, 104.8), (128, 107.4), (110, 107.4), (95, 104.4), (83, 98.8), (76, 90.4), (73.1, 78), (74, 66), (76.6, 54), (79.4, 43.6), (80, 38.2)),
        curve((80, 38.2), (78.4, 36.8), (72, 39.4), (62, 48), (53, 61), (43.6, 79), (32.8, 101)))
    ink = shape(wave)
    d = depth(wave, limit=16)
    nx, ny = facing(blur(d, 3))
    up = nx * 0.5 - ny * 0.87
    swirl = noise(61, 16, 6, (1, 1), 0.66)
    veins = np.abs(noise(62, 13, 5, (1, 0.8), 0.6) - 0.5)
    glass = ramp(swirl, (0.3, (0, 16, 62)), (0.5, (0, 32, 78)), (0.7, (0, 56, 98)), (0.85, (2, 86, 128)))
    glass = light(glass, (0, 84, 140), smooth(0.07, 0.0, veins) * smooth(24, 60, y) * 0.3)
    bounce = smooth(0.05, 0.4, -up) * smooth(8, 3.2, d) * smooth(28, 44, y)
    glass = over(glass, ramp(noise(63, 8, 5, falloff=0.7), (0.3, (0, 48, 158)), (0.5, (0, 84, 184)), (0.68, (4, 116, 244))), bounce * 0.95)
    band = smooth(0.06, 0.34, up) * smooth(0.8, 1.9, d) * smooth(8.4, 5.4, d + 1.2 * (noise(64, 7, 3) - 0.5)) * smooth(74, 92, x)
    sheen = ramp((y + 0.25 * x) / 130, (0.1, (176, 196, 255)), (0.45, (170, 210, 255)), (0.62, (146, 238, 255)), (0.85, (150, 246, 255)), (1.0, (160, 208, 255)), (1.2, (110, 150, 240)))
    glass = over(glass, sheen, band)
    slim = smooth(56, 40, x) * smooth(30, 60, y)
    glass = over(glass, (108, 124, 204), slim * 0.75 * smooth(0.0, 0.5, d))
    tail = smooth(178, 205, x)
    glass = over(glass, (92, 104, 190), tail * smooth(0.4, 1.0, d) * 0.55)
    glass = over(glass, (0, 20, 54), smooth(1.4, 0.5, d) * (1 - 0.7 * slim) * (0.45 + 0.55 * smooth(-0.6, 0.2, up)))
    image = over(image, glass, ink)
    return over(image, (6, 6, 6), word("Nebula Tours", "LSANS.TTF", (30.8, 119.4, 223.4, 135.2), 0.42))


# Ministry of Peace and Well Being


def leaf(base, tip, one, two):
    """A laurel leaf between two bows, given as sideways reach in texels."""
    a, b = np.array(base, float), np.array(tip, float)
    d = (b - a) / np.hypot(*(b - a))
    n = np.array((-d[1], d[0]))
    one, two = one * 1.16, two * 1.16
    t = np.linspace(0, 1, 30)[:, None]
    bow = 4 * t * (1 - t)
    return join(a + (b - a) * t + n * one * bow, (a + (b - a) * t + n * two * bow)[::-1])


# Base, tip and the reach of both edges for the left half of the wreath.
LAUREL = (
    ((39, 24.6), (47.6, 13), -2.3, 0.3), ((34.8, 34), (49, 18.6), -0.3, 1.3), ((34.8, 31.2), (39.4, 18), -2.0, 0.3),
    ((33, 45), (32.6, 25.6), -2.7, -0.3), ((33.6, 45), (42.8, 27), -0.6, 1.3), ((33.4, 57), (27.8, 38.2), -1.6, 0.4),
    ((34.2, 56), (39.4, 37), -0.5, 1.4), ((40.4, 69), (26.2, 52.4), -3.3, -0.9), ((39, 67), (37.8, 51), -2.3, 0.5),
    ((49.6, 77.4), (31, 64.6), -2.8, -0.4), ((49, 76), (41, 57), -1.2, 1.0), ((61.6, 80.2), (39.6, 76.6), -3.5, -0.9),
    ((60.4, 79.6), (45.8, 64.4), -1.2, 1.0), ((47, 84.4), (71.6, 80), 0.8, 3.6),
)


def seal(image, silver, warp):
    """The Sol ministry seal. The silver keyline appears on black skies only."""
    axis, black, blue, gold = 75, (0, 0, 0), (0, 0, 156), (226, 172, 22)

    def fit(*outlines):
        return [move(p, *warp) for p in outlines]

    wing = [(12, 16.8), (52, 16.5), (43, 28), (37, 44), (28, 42)]
    banner = [(15.5, 68.3), (33, 69.8), (50, 72.2), (75, 75), (100, 72.2), (117, 69.8), (134.5, 68.3), (119, 82.6), (101, 85.6), (75, 90.6), (49, 85.6), (31, 82.6)]
    plate = [(7.4, 15.4), (142.6, 15.4), (126.2, 48), (121, 50), (29, 50), (23.8, 48)]
    tray = [(14, 69), (136, 69), (120.4, 86.2), (75, 97.4), (29.6, 86.2)]
    globe = arc(axis, 43.2, 35.4, 35.2)
    leaves = [leaf(*row) for row in LAUREL]
    leaves += [mirror(p, axis) for p in leaves]
    wreath = shape(*fit(*leaves))
    gap = [(31, 46), (36, 60), (46, 75), (104, 75), (114, 60), (119, 46)]
    halo = np.maximum(shape(*fit(plate, tray, globe, gap)), smooth(0.1, 0.25, blur(wreath, 3)))
    if silver:
        image = over(image, (200, 200, 230), smooth(0.05, 0.2, blur(halo, 2.7)))
    image = over(image, black, halo)
    image = over(image, blue, shape(*fit(wing, mirror(wing, axis))))
    image = over(image, gold, shape(*fit(globe)))
    image = over(image, black, shape(*fit(arc(axis, 44.9, 35.5, 35.6))))
    image = over(image, black, shape(*fit(arc(axis, 45, 35.4, 35))) * shape(*fit(rect(30, 30, 120, 77))))
    image = over(image, blue, shape(*fit(banner)))
    world = join(
        curve((50, 35.8), (56, 32.8), (62.4, 31.8), (69, 33.4), (75, 37.8), (79, 44.4), (80.4, 51), (79.9, 55.4)), curve((79.9, 55.4), (84.6, 59.2), (89.4, 65.6), (93.2, 72)), (81, 73.2),
        curve((81, 73.2), (77.6, 66.6), (72, 60.4), (65, 56.4), (57, 54.7), (50, 55.2), (45, 57.6)), curve((45, 57.6), (50.4, 53.6), (57, 51.6), (64.4, 51), (72.6, 52.2)),
        curve((72.6, 52.2), (72, 47), (69.6, 42), (64.6, 37.4), (58, 35.2), (50, 35.8)))
    moon = join(curve((86.4, 27), (89.8, 24.9), (93.2, 25.6), (95.8, 28.6), (95.6, 32.4), (92.6, 35)), curve((92.6, 35), (93.4, 32.2), (92.6, 29.2), (90, 27.2), (86.4, 27)))
    image = over(image, gold, shape(*fit(world)))
    image = over(image, (250, 245, 226), shape(*fit(moon)))
    image = over(image, black, smooth(0.12, 0.35, blur(wreath, 2.2)))
    for p in leaves:
        one = shape(*fit(p))
        image = over(image, black, smooth(0.08, 0.25, blur(one, 2.2)))
        image = over(image, (128, 128, 255), one)
    return image


def ministry(image, silver, warp, boxes, ink):
    image = seal(image, silver, warp)
    sol, peace, being = boxes
    text = np.max((letters("BRITANIC.TTF", *sol), small_caps("Ministry of Peace", "LSANS.TTF", peace, 0.8, 0.045), small_caps("and Well Being", "LSANS.TTF", being, 0.8, 0.045)), 0)
    if silver:
        image = over(image, (10, 10, 24), 0.8 * blur(shift(text, 3, 3), 1))
    return over(image, ink, text)


def spots(seed, count, box, reach, bright=(0.3, 1.0), weight=None):
    """Scattered points of light inside a texel box."""
    rng = np.random.default_rng(seed)
    x, y = grid()
    out = np.zeros(x.shape, np.float32)
    for _ in range(count):
        cx, cy = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])
        level, chance, r = rng.uniform(*bright), rng.random(), rng.uniform(*reach)
        i, j = int(np.clip(cx * TEXEL, 0, SIZE - 1)), int(np.clip(cy * TEXEL, 0, ROWS - 1))
        if weight is not None and chance > weight[j, i]:
            continue
        n = int(r * TEXEL * 4) + 2
        area = slice(max(j - n, 0), j + n), slice(max(i - n, 0), i + n)
        out[area] = np.maximum(out[area], level * np.exp(-0.5 * ((x[area] - cx) ** 2 + (y[area] - cy) ** 2) / r**2))
    return out


def galaxy():
    """An inclined blue spiral with a warm core behind the first ministry seal."""
    x, y = grid()
    cx, cy = 130, 85
    turn = np.radians(32)

    def along(wide, tall):
        """Noise stretched along the disc's long axis, bent around the core."""
        bend = turn + 0.9 * np.exp(-(((x - cx) / 46) ** 2 + ((y - cy) / 40) ** 2)) * np.sign(cy - y + 0.4 * (x - cx))
        u, v = x - cx, y - cy
        return (u * np.cos(turn) + v * np.sin(turn)) * wide + 40 + 3 * bend, (-u * np.sin(turn) + v * np.cos(turn)) * tall + 90

    warp = 15 * (noise(5, 22, 6, falloff=0.62) - 0.5), 15 * (noise(6, 22, 6, falloff=0.62) - 0.5)
    outline = curve((70, -6), (112, -6), (130, 6), (137, 26), (152, 35), (178, 46), (200, 60), (219, 82), (214, 95), (206, 114), (203, 136), (180, 155), (150, 156), (124, 152), (88, 141), (62, 104), (66, 40), (70, -6))
    j, i = (np.clip(p * TEXEL, 0, n - 1).astype(int) for p, n in ((y + warp[1], ROWS), (x + warp[0], SIZE)))
    body = blur(shape(outline), 34)[j, i]
    edge = smooth(0.24, 0.72, body + 0.5 * (noise(13, 9, 6, falloff=0.65) - 0.5))
    r = np.hypot((x - cx) * np.cos(turn) + (y - cy) * np.sin(turn), (-(x - cx) * np.sin(turn) + (y - cy) * np.cos(turn)) / 0.72)

    cloud = noise(15, 24, 6, falloff=0.6, at=along(0.8, 1.5))
    clump = noise(16, 9, 6, falloff=0.68, at=along(0.8, 1.35))
    grain = noise(12, 2.2, 4, falloff=0.8)
    rift = noise(14, 15, 7, falloff=0.64, at=along(0.62, 1.7))
    # Dust: one lane above the disc, one sweeping under the core, and loose rifts.
    lane = blur(shape(taper([(112, 27), (132, 26), (152, 32)], (6, 12, 5)), taper([(138, 100), (156, 93), (168, 102), (174, 116), (166, 130)], (2, 8, 11, 9, 3))), 14)[j, i]
    dust = np.clip(smooth(0.52, 0.7, rift) * smooth(8, 34, r) + lane * (0.5 + 0.9 * clump), 0, 1)
    rim = np.exp(-(((-(x - cx) * np.sin(turn) + (y - cy) * np.cos(turn) + 44) / 9) ** 2)) * smooth(136, 158, x)

    haze = edge * (0.55 + 0.45 * smooth(8, 40, y)) * (0.24 + 0.5 * smooth(0.28, 0.72, cloud) + 0.55 * smooth(0.36, 0.76, clump) + 0.4 * rim) * (0.72 + 0.56 * grain) * (1 - 0.74 * dust)
    warm = np.exp(-((r / 38) ** 1.8)) * (0.45 + 0.6 * clump + 0.3 * cloud) * (0.78 + 0.44 * grain) * (1 - 0.6 * dust)
    image = field((0, 0, 0))
    image = light(image, (50, 74, 176), np.clip(haze, 0, 1))
    image = light(image, (128, 138, 190), np.clip(haze - 0.42, 0, 1) * 0.95)
    image = light(image, (184, 112, 112), warm * 0.9)
    image = over(image, (34, 16, 16), dust * edge * smooth(70, 30, r) * 0.45)
    image = light(image, (255, 204, 200), np.exp(-((r / 13) ** 1.2)) * (0.7 + 0.5 * grain) * 0.75)
    young = np.clip(haze * 1.2 * smooth(0.4, 0.66, clump) + 0.75 * rim * edge, 0, 1) * smooth(30, 60, r)
    knots = spots(21, 2600, (56, 0, 226, 161), (0.16, 0.5), (0.12, 0.55), young)
    knots = np.maximum(knots, spots(22, 420, (60, 2, 226, 158), (0.4, 1.0), (0.4, 0.95), young * smooth(34, 62, r)))
    image = light(image, (206, 220, 255), knots)
    image = light(image, (90, 116, 244), blur(knots, 6) * 0.9)
    image = light(image, (255, 244, 246), np.exp(-0.5 * ((x - 129.8) ** 2 + (y - 85.6) ** 2) / 1.9**2))
    return light(image, (120, 130, 200), spots(23, 40, (0, 0, 256, 161), (0.1, 0.18), (0.1, 0.35)))


def draw_mwb1():
    """Sol Ministry of Peace and Well Being."""
    boxes = (
        (("S", 47.2, 99.2, 57.6, 115.2), ("O", 68.4, 99.2, 83.4, 115.2), ("L", 94.4, 99.6, 105, 114.8)),
        (9.7, 116.2, 144.6, 127.2), (19, 129, 134.4, 139.6))
    return ministry(galaxy(), True, (0, 0, 1, 1), boxes, (206, 206, 244))


def nebula():
    """Cyan and violet gas that falls away to black on the right."""
    x, y = grid()
    samples = (
        (0, 3, 26, (44, 56, 140)), (30, 4, 22, (46, 38, 124)), (64, 2, 20, (62, 30, 96)), (6, 34, 18, (92, 118, 190)), (4, 56, 16, (176, 156, 200)), (2, 83, 18, (146, 192, 238)),
        (12, 100, 18, (104, 168, 210)), (0, 120, 18, (84, 160, 204)), (10, 141, 16, (40, 132, 178)), (4, 154, 8, (120, 200, 222)), (30, 145, 14, (46, 88, 142)), (26, 122, 14, (70, 140, 186)),
        (50, 128, 14, (62, 48, 124)), (76, 125, 14, (72, 44, 112)), (95, 158, 12, (28, 20, 24)), (86, 145, 12, (56, 32, 78)), (60, 156, 14, (42, 66, 122)), (56, 88, 20, (56, 120, 176)),
        (84, 92, 16, (44, 78, 136)), (150, 160, 14, (78, 142, 176)), (140, 148, 14, (62, 104, 150)), (166, 130, 14, (48, 86, 118)), (205, 150, 18, (58, 46, 116)), (232, 156, 18, (34, 28, 92)),
        (252, 130, 20, (26, 20, 66)), (130, 60, 18, (42, 28, 84)), (118, 84, 10, (70, 34, 108)), (150, 104, 24, (32, 26, 102)), (200, 92, 24, (30, 24, 66)), (246, 98, 16, (27, 24, 36)), (214, 34, 20, (28, 24, 38)), (240, 62, 22, (28, 25, 30)), (230, 20, 28, (28, 26, 27)),
        (160, 14, 24, (38, 27, 60)), (180, 42, 20, (32, 25, 76)), (110, 104, 18, (36, 30, 112)), (120, 20, 18, (40, 26, 74)), (90, 60, 20, (60, 44, 110)),
    )
    u, v = x + 26 * (noise(71, 40, 5) - 0.5), y + 26 * (noise(72, 40, 5) - 0.5)
    total, weight = 0, 1e-9
    for cx, cy, reach, color in samples:
        w = np.exp(-0.5 * ((u - cx) ** 2 + (v - cy) ** 2) / (reach * 0.72) ** 2) + 1e-9
        total, weight = total + w[..., None] * np.array(color, np.float32), weight + w
    image = total / weight[..., None]
    curl = noise(73, 30, 6, (1.2, 0.9), 0.55)
    image = image * (0.74 + 0.56 * curl[..., None])
    image = light(image, (130, 190, 240), smooth(0.56, 0.78, noise(74, 24, 6, falloff=0.55)) * smooth(110, 20, x) * 0.38)
    image = light(image, (196, 214, 240), spots(75, 90, (0, 0, 256, 161), (0.14, 0.26), (0.08, 0.4)))
    return light(image, (210, 226, 255), spots(76, 9, (0, 0, 256, 161), (0.3, 0.45), (0.35, 0.6)))


def plank(image, outline, color, seed, alpha=1.0, seam=7.0, turn=0.3, bevel=1.6):
    """One hull panel with a lit chamfer, plating seams and grime."""
    x, y = grid()
    ink = shape(outline)
    d = depth(outline, limit=4)
    nx, ny = facing(blur(d, 1.5))
    lit = (-0.45 * nx - 0.89 * ny) * smooth(bevel, 0.3, d)
    a, b = x * np.cos(turn) + y * np.sin(turn), -x * np.sin(turn) + y * np.cos(turn)
    rows = np.floor(b / (seam * 0.62))
    lines = np.minimum(abs((a / seam + 0.37 * rows) % 1 - 0.5), abs((b / (seam * 0.62)) % 1 - 0.5) * 0.62)
    cut = smooth(0.035, 0.012, lines)
    cell = np.sin(np.floor(a / seam + 0.37 * rows) * 12.9898 + rows * 78.233 + seed) * 43758.5453
    cell = cell - np.floor(cell)
    soot = noise(seed, 7, 5, falloff=0.68)
    tone = 0.82 + 0.7 * (soot - 0.5) + 0.24 * (cell - 0.5) + 0.5 * lit - 0.16 * cut
    x0, y0 = np.asarray(outline).min(0)
    x1, y1 = np.asarray(outline).max(0)
    tone = tone * (1.16 - 0.34 * (y - y0) / (y1 - y0 + 1e-6))
    return over(image, np.array(color, np.float32) * tone[..., None], ink * alpha)


def raider(image):
    """The Bora raider drifting through the piracy notice as a tinted ghost."""
    x, y = grid()
    craft = rendered("raider")
    tone = craft[..., :3] @ np.array((0.3, 0.5, 0.2), np.float32)
    tint = ramp(x / 256, (0.36, (58, 84, 226)), (0.62, (60, 82, 214)), (0.74, (72, 100, 176)), (0.86, (72, 108, 150)), (0.95, (40, 124, 112)))
    hull = 0.12 * craft[..., :3] * 255 * 0.8 + 0.84 * tint * (0.16 + 1.25 * tone[..., None])
    fade = craft[..., 3] * (0.66 - 0.3 * smooth(136, 96, x) - 0.12 * smooth(84, 112, y))
    image = over(image, hull, fade)
    plume = shape(join(curve((174.6, 47.4), (179, 43.6), (184, 41.4)), (186.4, 37.4), (188, 40), (190.4, 38.2), (191.4, 47.6), (186, 46.8), (180, 47)))
    image = light(image, (72, 56, 236), blur(plume, 6) * 0.45)
    image = over(image, (72, 54, 214), blur(plume, 1.4) * 0.92)
    return light(image, (110, 90, 250), blur(shape([(182, 45.4), (187, 41), (190, 46)]), 3) * 0.5)


BRUSH = (
    join(curve((105.8, 123.4), (112, 123.3), (119, 125), (125, 128.4), (128, 133), (129, 137.6), (127.2, 141.4), (122, 144.2), (114, 145.6)), curve((112.4, 146.8), (112.6, 150), (111.9, 152.6)), (107.9, 153.1),
         curve((108.6, 148), (108.3, 144), (107.2, 141), (105.8, 139.6)), curve((109.4, 138.8), (110, 135), (111.8, 131.8), (114.9, 130)), (113.2, 137.8), curve((119.6, 136.4), (122.6, 134.4), (120.6, 132), (115, 129.6), (107.4, 128.4)), (106.4, 126.4)),
    join(curve((134.6, 125), (136.6, 123.2), (139.6, 122.9)), curve((140.6, 125.4), (142.6, 128)), curve((142, 134), (140.4, 142), (138.4, 148), (137, 152.3)), curve((134, 151), (132, 147.6), (131.9, 142), (133.2, 137.4)), (132, 132.2), (133.4, 128)),
    join((145.9, 124.6), curve((152.6, 122.9), (160, 124), (166, 126.6), (168.4, 131), (169.1, 136)), curve((166, 137.4), (160, 138), (153.6, 138.1)), curve((156, 141), (161.6, 144.6), (168.6, 148.2)), (164.8, 149.6), (162.2, 152.2),
         curve((156.4, 150.2), (151.2, 146)), (149.6, 151.4), (145.8, 150), curve((145.6, 144), (146.8, 135.4), (148.3, 128.6)), (146.1, 127.6)),
    join((180.8, 124.6), curve((184, 122.4), (189, 122.3)), (190, 125), curve((189.4, 131), (188.6, 137)), (192.2, 137.2), (191, 141.2), (188, 146), (184.2, 152), (181.8, 151.8), (183.2, 144.6), (175.2, 144.6), curve((172.6, 151), (171, 153.6)), (169.6, 152.6),
         (171.6, 144.2), (169.7, 140.4), curve((173.4, 136), (176, 128.6)), (178.4, 126.8), (181.2, 126.2)),
    join(curve((199, 128.4), (206, 124.6), (216.4, 121.9)), (218, 123.4), (217.2, 129), curve((213, 130.4), (205.4, 133.4), (200.6, 137), (197.8, 140.6)), curve((205, 141.1), (213, 140.8)), (218.1, 139.6), (217.2, 143.6), (213.4, 145), (213.4, 148.6),
         curve((206, 150.1), (198.4, 150.1), (195.4, 146), (194.2, 139.4), (195.4, 134.4)), curve((198, 131.6), (202.2, 128.8))),
    join((222.3, 128.4), (222.6, 123.8), (223.7, 122.9), (227.4, 126.6), curve((227.6, 131), (229.7, 138.8)), curve((233.6, 133.6), (237.4, 126.4), (238.9, 123.6)), (241, 125.8), (241.8, 130), curve((240, 137.4), (235, 146), (228, 155)), (226.4, 156.2), (223.5, 154.6),
         curve((228.8, 148), (231.6, 143.4)), (229.9, 142.4), (226.6, 145.4), curve((223.2, 142), (222.3, 136))),
)
BRUSH_HOLES = (
    join(curve((154.2, 130.2), (160, 130.8), (164.4, 133.8)), (163.4, 134.4), curve((158, 135), (152.6, 136.2))),
    join((182, 128.6), (182.4, 138.4), (177, 138.8), curve((178.8, 133.4), (182, 128.6))),
)


def draw_mwb2():
    """Sol Ministry of Peace and Well Being: Piracy."""
    warp = (-0.26, -3.9, 0.922, 0.946)
    image = raider(nebula())
    boxes = (
        (("S", 45.9, 84.6, 54.8, 97.8), ("O", 63.6, 84.6, 76.6, 97.8), ("L", 86, 85, 95, 97.4)),
        (13.4, 98.8, 128.6, 107.4), (21.8, 111.4, 119.6, 120.4))
    image = ministry(image, False, warp, boxes, (160, 206, 230))
    # Dry-brush lettering with a hard offset shadow.
    rough = 0.45 * (noise(91, 3, 4, falloff=0.7) - 0.5), 0.45 * (noise(92, 3, 4, falloff=0.7) - 0.5)
    ink = shape(*BRUSH, holes=BRUSH_HOLES)
    y, x = np.mgrid[0:ROWS, 0:SIZE]
    ink = blur(ink, 0.8)[np.clip(y + rough[1] * 8, 0, ROWS - 1).astype(int), np.clip(x + rough[0] * 8, 0, SIZE - 1).astype(int)]
    ink = smooth(0.25, 0.75, blur(ink, 0.7))
    image = over(image, (0, 0, 0), shift(ink, 13, 12))
    red = np.array((192, 30, 4)) * (0.93 + 0.14 * noise(93, 9, 4, (2.6, 0.5))[..., None])
    return over(image, red, ink)


# Blender plates


def renderer(width, transparent=False, samples=128):
    """An orthographic Cycles OptiX stage. One unit spans one retail texel."""
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    c = scene.cycles
    c.device = "GPU"
    c.samples = samples
    c.use_adaptive_sampling = False
    c.use_denoising = False
    c.transparent_max_bounces = 96
    c.seed = 14
    scene.render.resolution_x, scene.render.resolution_y = SIZE, ROWS
    scene.render.film_transparent = transparent
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "16"
    scene.render.use_stamp = False
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("Space")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = width
    camera.data.clip_end = 2000
    scene.collection.objects.link(camera)
    scene.camera = camera
    return scene


def solid(name, vertices, faces, material):
    import bpy

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(map(float, v)) for v in vertices], [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def loft(name, rings, material):
    """Skin a stack of equal rings of points, ends closed."""
    n = len(rings[0])
    vertices = [v for ring in rings for v in ring]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]
    faces += [tuple(range(n))[::-1], tuple((len(rings) - 1) * n + i for i in range(n))]
    return solid(name, vertices, faces, material)


def turned(name, profile, material, at=(0, 0), n=8, stretch=(1, 1)):
    """A faceted spindle from (radius, height) stations."""
    a = (np.arange(n) + 0.5) * 2 * np.pi / n
    rings = [[(at[0] + r * np.cos(t) * stretch[0], at[1] + r * np.sin(t) * stretch[1], z) for t in a] for r, z in profile]
    return loft(name, rings, material)


def girder(name, a, b, wide, tall, material, end=1.0):
    """A box section between two points."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    side = np.cross(d, (0, 0, 1))
    side = side / np.hypot(*side[:2]) if np.hypot(*side[:2]) > 1e-6 else np.array((1.0, 0, 0))
    up = np.cross(side, d)
    up = up / np.linalg.norm(up)
    rings = [[p + s * side * wide * k / 2 + t * up * tall * k / 2 for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, k in ((a, 1), (b, end))]
    return loft(name, rings, material)


def station(m, drawn_flat=False):
    """The GalSpan drive station: spire, pyramid, decks, keel and four engine pods."""

    def square(w, d, z, cut):
        return [(w, -d + cut, z), (w, d - cut, z), (w - cut, d, z), (-w + cut, d, z), (-w, d - cut, z), (-w, -d + cut, z), (-w + cut, -d, z), (w - cut, -d, z)]

    turned("Spire", [(0.12, 32), (0.7, 27), (1.1, 23.6), (1.7, 23.2), (2.1, 18), (2.5, 16.8), (1.7, 16.4), (1.5, 11.6)], m, n=8)
    turned("Spire core", [(0.6, 23), (0.9, 17), (0.7, 12)], m, n=4)
    turned("Collar", [(2.6, 12.4), (3.2, 11.4), (2.9, 10.6)], m)
    if not drawn_flat:
        loft("Pyramid", [square(3.2, 2.2, 11.6, 0.5), square(7, 4.6, 6.4, 0.9), square(11.6, 7.4, 2, 1.4)], m)
        for t in np.linspace(0.12, 0.92, 7):
            w, d, z = 3.2 + 8.4 * t, 2.2 + 5.2 * t, 11.6 - 9.6 * t
            girder("Course", (-w, -d, z), (w, -d, z), 0.24, 0.24, m)
        for u in (-0.55, -0.2, 0.2, 0.55):
            girder("Rib", (3.2 * u, -2.2, 11.6), (11.6 * u, -7.4, 2), 0.22, 0.22, m)
    loft("Deck", [square(16.4, 9, 2.2, 3), square(17.6, 10, 1.4, 3), square(17.6, 10, -1.2, 3), square(16.4, 9, -2, 3)], m)
    loft("Neck", [square(5.6, 4, -2, 1.4), square(5.6, 4, -5, 1.4)], m)
    loft("Skirt", [square(18.6, 11, -9.6, 2.4), square(21.2, 13.4, -12.2, 2.4), square(19, 13, -13.8, 2.4), square(13, 10, -14.8, 3)], m)
    for z, w, d in ((-10.6, 19.6, 12.1), (-11.5, 20.6, 12.9), (-13, 20, 13.3)):
        girder("Skirt course", (-w + 2.4, -d, z), (w - 2.4, -d, z), 0.3, 0.3, m)
    for u in np.linspace(-15, 15, 9):
        girder("Skirt brace", (u, -11.1, -9.6), (u * 1.13, -13.5, -12.2), 0.5, 0.4, m)
    turned("Column", [(1.6, -5), (1.6, -15)], m)
    turned("Keel", [(3.2, -15), (4.4, -17.4), (4.2, -19.4), (2.6, -21), (2, -25), (1.5, -26), (1.6, -30.4), (0.4, -33.4)], m)
    turned("Keel core", [(1, -15), (1.4, -22), (0.6, -31)], m, n=4)
    for sx in (-1, 1):
        for y in np.linspace(-7, 7, 5):
            girder("Truss", (sx * 8.6, y * 0.6, -2), (sx * 18, y * 1.3, -10), 0.4, 0.4, m)
            girder("Truss", (sx * 6.4, y * 0.6, -2), (sx * 10.6, y * 1.3, -13), 0.4, 0.4, m)
        for w in (9.4, 12.6, 15.8):
            girder("Buttress", (sx * w * 0.86, -8.6, -1.6), (sx * w * 1.14, -12.6, -12.6), 0.7, 0.9, m)
            girder("Buttress", (sx * w * 0.86, 8.6, -1.6), (sx * w * 1.14, 12.6, -12.6), 0.5, 0.5, m)
        for sy in (-1, 1):
            girder("Hip", (sx * 3, sy * 2.2, 11.4), (sx * 12.4, sy * 8, 2), 0.5, 0.5, m)
            root, knee = np.array((sx * 4.4, sy * 2.4, 10.6)), np.array((sx * 11.4, sy * 7.4, 10.4))
            pod = np.array((sx * 29.4, sy * 20.4, 7.4))
            girder("Shoulder", root, knee, 3, 4.2, m, 0.9)
            girder("Shoulder block", (sx * 5, sy * 3, 9), (sx * 9.6, sy * 5.4, 9), 4.4, 4.4, m, 0.7)
            girder("Boom", knee + (0, 0, 0.6), pod + (0, 0, 0.8), 3.2, 2.2, m, 0.75)
            girder("Boom rail", knee + (0, 0, 2), pod + (0, 0, 2.2), 1.2, 0.5, m)
            girder("Boom tie", knee + (0, 0, -0.8), pod + (0, 0, -0.4), 0.5, 0.5, m)
            girder("Stay", (sx * 11, sy * 6.6, 2.4), knee + (0, 0, -1.2), 0.5, 0.5, m)
            turned("Pod", [(3.4, 9.2), (6.4, 8.2), (7.8, 7.4), (7.8, 5.6), (5.4, 4.8), (3.8, 3.2)], m, at=pod[:2], n=10, stretch=(1, 0.86))
            turned("Pod cap", [(1.4, 10.4), (2.4, 9.2)], m, at=pod[:2])
            for i in range(9):
                a = i * 2 * np.pi / 9 + 0.3
                foot = (-2.6, -5.8, -4, -7.4, -3.2, -5, -6.6, -1.8, -4.6)[i]
                turned("Nozzle", [(1, 4.4), (0.9, 0.8), (0.42, foot * 0.55), (0.3, foot)], m, at=(pod[0] + 2.8 * np.cos(a), pod[1] + 2.6 * np.sin(a)), n=5)


def draw_station(view, target):
    """Additive survey render: translucent skins under bright edges."""
    import bpy
    from mathutils import Euler, Vector

    scale = 2.1 if view == "main" else 1.0
    scene = renderer(256 / scale)
    material = bpy.data.materials.new("Survey")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    out, add = tree.nodes.new("ShaderNodeOutputMaterial"), tree.nodes.new("ShaderNodeAddShader")
    clear, glow = tree.nodes.new("ShaderNodeBsdfTransparent"), tree.nodes.new("ShaderNodeEmission")
    facet, mix = tree.nodes.new("ShaderNodeLayerWeight"), tree.nodes.new("ShaderNodeMapRange")
    facet.inputs["Blend"].default_value = 0.35
    mix.inputs["To Min"].default_value = 0.018
    mix.inputs["To Max"].default_value = 0.085
    tree.links.new(facet.outputs["Facing"], mix.inputs["Value"])
    tree.links.new(mix.outputs["Result"], glow.inputs["Strength"])
    for i, node in enumerate((clear, glow)):
        tree.links.new(node.outputs[0], add.inputs[i])
    tree.links.new(add.outputs[0], out.inputs["Surface"])
    station(material, view == "side")
    edges = bpy.data.materials.new("Edges")
    edges.use_nodes = True
    tree = edges.node_tree
    tree.nodes.clear()
    out, add = tree.nodes.new("ShaderNodeOutputMaterial"), tree.nodes.new("ShaderNodeAddShader")
    clear, glow = tree.nodes.new("ShaderNodeBsdfTransparent"), tree.nodes.new("ShaderNodeEmission")
    glow.inputs["Strength"].default_value = 0.17
    for i, node in enumerate((clear, glow)):
        tree.links.new(node.outputs[0], add.inputs[i])
    tree.links.new(add.outputs[0], out.inputs["Surface"])
    for obj in list(scene.collection.objects):
        if obj.type != "MESH":
            continue
        wire = obj.copy()
        wire.data = obj.data.copy()
        wire.data.materials.clear()
        wire.data.materials.append(edges)
        cage = wire.modifiers.new("Cage", "WIREFRAME")
        cage.thickness = 0.13 if view == "main" else 0.3
        cage.use_replace = True
        cage.use_even_offset = False
        scene.collection.objects.link(wire)
    pitch = np.radians(26 if view == "main" else 0)
    camera = scene.camera
    camera.rotation_euler = Euler((np.pi / 2 - pitch, 0, 0))
    middle = np.array((90.6, 74.4)) if view == "main" else np.array((212.5, 46))
    dx, dy = (128 - middle[0]) / scale, (middle[1] - 80.5) / scale
    camera.location = camera.rotation_euler.to_matrix() @ Vector((dx, dy, 400))
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)


def draw_crowd(target):
    """Rows of dark heads seen from behind, facing a lit stage."""
    import bpy
    from mathutils import Euler, Vector

    scene = renderer(256, True, 160)
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPTIX"

    def paint(name, color, rough):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        tree = material.node_tree
        node = tree.nodes["Principled BSDF"]
        node.inputs["Roughness"].default_value = rough
        grit, level = tree.nodes.new("ShaderNodeTexNoise"), tree.nodes.new("ShaderNodeValToRGB")
        grit.inputs["Scale"].default_value = 0.9
        grit.inputs["Detail"].default_value = 8
        level.color_ramp.elements[0].color = (*(v * 0.5 for v in color), 1)
        level.color_ramp.elements[1].color = (*(v * 1.5 for v in color), 1)
        place = tree.nodes.new("ShaderNodeNewGeometry")
        tree.links.new(place.outputs["Position"], grit.inputs["Vector"])
        tree.links.new(grit.outputs["Fac"], level.inputs["Fac"])
        tree.links.new(level.outputs["Color"], node.inputs["Base Color"])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.35
        tree.links.new(grit.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], node.inputs["Normal"])
        return material

    hair = [paint(f"Hair {i}", c, 0.62) for i, c in enumerate(((0.05, 0.036, 0.026), (0.07, 0.05, 0.036), (0.035, 0.028, 0.025), (0.12, 0.105, 0.05), (0.075, 0.072, 0.07)))]
    skin = paint("Skin", (0.24, 0.17, 0.13), 0.55)
    cloth = [paint(f"Cloth {i}", c, 0.8) for i, c in enumerate(((0.035, 0.032, 0.034), (0.03, 0.034, 0.05), (0.05, 0.042, 0.038), (0.022, 0.022, 0.024)))]
    rng = np.random.default_rng(14)

    def ball(material, at, size, turn=0.0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=at, rotation=(0, 0, turn))
        obj = bpy.context.object
        obj.scale = size
        obj.data.materials.append(material)
        bpy.ops.object.shade_smooth()
        bump = obj.modifiers.new("Lumps", "DISPLACE")
        texture = bpy.data.textures.new("Lumps", "CLOUDS")
        texture.noise_scale = 0.6
        bump.texture = texture
        bump.strength = 0.16
        bump.texture_coords = "GLOBAL"

    # Screen row, spacing and size grow toward the viewer.
    for k, (row, gap, size) in enumerate(((130.6, 13, 4.3), (137, 13.4, 4.7), (144, 14, 5.0), (151.6, 14.6, 5.4), (160, 15.4, 5.8))):
        x = -4 + rng.uniform(0, 9) + (gap / 2 if k % 2 else 0)
        while x < 262:
            cx, cy = x + rng.normal(0, 1.6), row + rng.normal(0, 1.5)
            s = size * rng.uniform(0.9, 1.08)
            y = -60 * k + rng.uniform(-10, 10)
            pick = rng.choice(5, p=(0.4, 0.27, 0.23, 0.04, 0.06))
            ball(hair[pick], (cx - 128, y, 80.5 - cy), (s * rng.uniform(0.8, 0.92), s * 0.94, s * rng.uniform(1.0, 1.14)), rng.uniform(-0.4, 0.4))
            ball(skin, (cx - 128, y - 0.1 * s, 80.5 - cy - 0.86 * s), (s * 0.55, s * 0.6, s * 0.62))
            for side in (-1, 1):
                ball(hair[pick], (cx - 128 + side * s * 0.8, y + 0.1 * s, 80.5 - cy - 0.2 * s), (s * 0.14, s * 0.2, s * 0.26))
            coat = cloth[rng.integers(4)]
            ball(coat, (cx - 128, y, 80.5 - cy - 2.55 * s), (s * 1.9, s * 1.1, s * 1.35))
            ball(coat, (cx - 128, y - 0.2 * s, 80.5 - cy - 1.36 * s), (s * 0.78, s * 0.8, s * 0.3))
            x += gap * rng.uniform(0.86, 1.14)

    def area(at, aim, size, energy, color):
        lamp = bpy.data.lights.new("Lamp", "AREA")
        lamp.size, lamp.energy, lamp.color = size, energy, color
        obj = bpy.data.objects.new("Lamp", lamp)
        obj.location = at
        obj.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)

    area((0, -520, 260), (0, 0, -60), 240, 2.6e5, (1, 0.9, 0.8))
    area((-70, 260, 120), (0, -60, -60), 160, 1.0e6, (0.8, 0.86, 1))
    area((150, 240, 90), (60, -60, -60), 100, 0.6e6, (0.9, 0.82, 1))
    camera = scene.camera
    camera.rotation_euler = Euler((np.pi / 2, 0, 0))
    camera.location = (0, -900, 0)
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)


def pillow(name, outline, ridge, depth_at, height, material):
    """Raise a silhouette, in texels, toward the viewer along a ridge line."""
    p, spine = np.asarray(outline, float), np.asarray(ridge, float)
    near, best = np.repeat(spine[:1], len(p), 0), np.full(len(p), np.inf)
    for a, b in zip(spine, spine[1:]):
        d = b - a
        t = np.clip(((p - a) @ d) / (d @ d), 0, 1)[:, None]
        q = a + t * d
        gap = np.hypot(*(p - q).T)
        near = np.where((gap < best)[:, None], q, near)
        best = np.minimum(best, gap)
    rings = []
    for t, h in ((0, 0), (0.1, 0.42), (0.5, 0.86), (0.96, 1)):
        q = p + (near - p) * t
        rings.append([(a - 128, -depth_at - height * h, 80.5 - b) for a, b in q])
    return loft(name, rings, material)


def draw_raider(target):
    """A scarred pirate gunship with raised engines and hanging gun pods."""
    import bpy
    from mathutils import Euler, Vector

    scene = renderer(256, True, 128)
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPTIX"

    def plating(name, color, tile=0.16):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        tree = material.node_tree
        node = tree.nodes["Principled BSDF"]
        node.inputs["Metallic"].default_value = 0.35
        node.inputs["Roughness"].default_value = 0.52
        place = tree.nodes.new("ShaderNodeNewGeometry")
        turn = tree.nodes.new("ShaderNodeMapping")
        turn.inputs["Rotation"].default_value = (np.pi / 2, 0.5, 0)
        seams, soot, blend = tree.nodes.new("ShaderNodeTexBrick"), tree.nodes.new("ShaderNodeTexNoise"), tree.nodes.new("ShaderNodeMixRGB")
        seams.inputs["Scale"].default_value = tile
        seams.inputs["Mortar Size"].default_value = 0.006
        seams.inputs["Color1"].default_value = (*color, 1)
        seams.inputs["Color2"].default_value = (*(v * 0.84 for v in color), 1)
        seams.inputs["Mortar"].default_value = (*(v * 0.5 for v in color), 1)
        soot.inputs["Scale"].default_value = 0.22
        soot.inputs["Detail"].default_value = 10
        soot.inputs["Roughness"].default_value = 0.72
        blend.blend_type = "MULTIPLY"
        blend.inputs["Fac"].default_value = 0.85
        level = tree.nodes.new("ShaderNodeValToRGB")
        level.color_ramp.elements[0].position, level.color_ramp.elements[1].position = 0.32, 0.62
        level.color_ramp.elements[0].color = (0.25, 0.24, 0.25, 1)
        tree.links.new(place.outputs["Position"], turn.inputs["Vector"])
        tree.links.new(turn.outputs["Vector"], seams.inputs["Vector"])
        tree.links.new(place.outputs["Position"], soot.inputs["Vector"])
        tree.links.new(soot.outputs["Fac"], level.inputs["Fac"])
        tree.links.new(seams.outputs["Color"], blend.inputs[1])
        tree.links.new(level.outputs["Color"], blend.inputs[2])
        tree.links.new(blend.outputs["Color"], node.inputs["Base Color"])
        return material

    hull, dark, sea, brass = plating("Hull", (0.42, 0.45, 0.5)), plating("Dark", (0.13, 0.2, 0.32)), plating("Sea", (0.08, 0.3, 0.27)), plating("Brass", (0.5, 0.34, 0.1), 0.4)
    black = plating("Slot", (0.012, 0.01, 0.02))
    pillow("Outer arm", [(92, 95), (103, 83.6), (114, 73), (126, 63.4), (131, 66), (122, 77), (112, 85.4), (101, 94)], [(98, 91), (128, 66)], -6, 3, dark)
    pillow("Wing root", [(140, 47), (160, 49), (194, 48), (206, 56), (190, 66), (172, 72), (152, 66), (140, 60)], [(156, 56), (192, 56)], -5, 6, dark)
    left = curve((149, 47.4), (151.4, 39), (156.6, 33.6), (160.6, 31.4), (164.2, 33), (163, 39.6), (159.6, 45), (156, 49), (149, 47.4))
    pillow("Left engine", left, [(153.4, 45), (161, 33.6)], 0, 5, hull)
    pillow("Left engine band", [(150.6, 42), (152.4, 38.4), (162.6, 42), (160.2, 45)], [(151.6, 41), (161, 43)], 1.4, 4.4, dark)
    pillow("Left engine tip", [(165.8, 33.2), (163.6, 34.6), (162, 42.8), (163.8, 41.6)], [(164.4, 35), (163, 41)], 1, 1, sea)
    pillow("Right engine", curve((207.6, 45), (210, 37), (213.4, 31.8), (215.6, 29.6), (217.8, 32.6), (220, 38), (220, 45), (216.6, 48.6), (211, 48.4), (207.6, 45)), [(214, 45), (215.6, 32)], 0, 5, hull)
    pillow("Right engine band", [(209.6, 38.4), (212.4, 34), (218.6, 34.4), (220, 38.6), (214.8, 37.2)], [(211, 36.6), (219, 36.6)], 2, 4, sea)
    pillow("Shroud", curve((170.6, 49), (172.6, 44.4), (178, 41.2), (184, 39.4), (189.6, 41), (193, 44.4), (194.4, 49), (182, 50), (170.6, 49)), [(175, 46.6), (190, 46.6)], -3, 3, dark)
    pillow("Left wing", join(curve((120, 59), (131.6, 50.4), (140.6, 45.4), (147, 43.4), (154.6, 46.4), (166, 53)), (164, 66), (157.4, 70), (148.4, 74), (145.6, 67.6), (138, 65), (131, 61.6)), [(127, 57.4), (146, 50), (160, 60)], 0, 7, hull)
    pillow("Left fillet", [(145, 60), (158, 60), (160, 72), (152, 78), (147, 74)], [(152, 64), (153, 73)], 2, 6, hull)
    pillow("Right wing", join(curve((182, 58), (196, 50.6), (210, 45.4), (224.4, 42.4)), (231.6, 46), (233.6, 57.6), (222, 62.8), (210, 68), (200, 74), (190, 79.6), (182, 72), (175, 67), (176, 63.6)), [(186, 65), (206, 56), (228, 50)], 0, 7, hull)
    pillow("Wing strake", [(181, 72), (187, 66), (196, 72), (191, 80), (186, 81)], [(185, 73), (190, 76)], 3, 5, dark)
    pillow("Wing tip", join(curve((222.6, 42.4), (232, 45.6), (241, 50.6), (250, 60.4)), (240, 58.8), (231.6, 57.4), (226, 50)), [(227, 47), (244, 56)], 2, 5, sea)
    pillow("Pylon", [(233.6, 56), (242.6, 57), (241, 70), (234.6, 70)], [(238, 58), (238, 68)], 0, 4, brass)
    pillow("Gun", [(232.4, 80), (244, 80), (242.2, 92), (240.6, 102), (238.8, 112.8), (236.8, 102), (234.8, 91)], [(238.2, 82), (238.6, 108)], 1, 4, hull)
    pillow("Pod", join(curve((229.6, 73), (233.4, 68.4), (240, 67.2), (247, 69.8), (250.8, 75.6)), (250.6, 82), (246, 84.8), (235, 85.6), (230.6, 82)), [(236, 76), (245, 76)], 2, 7, sea)
    pillow("Spine", [(158, 52), (171, 49.6), (194, 48.4), (190.4, 56), (182, 63), (177, 70), (172, 84), (160, 82), (155, 72), (158, 62)], [(182, 52), (168, 66), (165, 78)], 5, 6, dark)
    pillow("Side gun", [(175, 74), (180, 72.4), (183.6, 79), (181.6, 88), (177.4, 95), (174.2, 99), (172, 97), (173, 86)], [(179.6, 76), (174.6, 96)], 4, 4, hull)
    nose = join(curve((149.4, 98), (149.4, 88), (151.4, 80), (156, 73), (163, 69), (170.6, 74), (177, 80.6)), (172.6, 91), (168.4, 100), (163, 110.4), (154, 112.4), (151, 104))
    pillow("Nose", nose, [(164, 76), (161, 88), (157.6, 106)], 9, 8, hull)
    pillow("Jaw", join(curve((152.4, 97), (154.4, 90.6), (159, 88.2), (165, 89.8), (169.6, 94)), (165.4, 104), (161, 110.8), (154.2, 112.2), (151.8, 104)), [(162, 94), (157.8, 107)], 15, 3.4, dark)
    pillow("Slot", curve((156, 98), (158.4, 90.6), (160.6, 93), (159.2, 103), (156.2, 107.4), (156, 98)), [(159, 93), (157, 104)], 18.4, 0.6, black)
    rng = np.random.default_rng(9)
    for x0, y0, x1, y1, z, count in ((134, 52, 156, 62, 7, 9), (188, 54, 226, 62, 7.4, 18), (160, 56, 176, 74, 11, 8), (156, 76, 170, 88, 16.6, 6)):
        for _ in range(count):
            cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
            w, h = rng.uniform(0.6, 2), rng.uniform(0.4, 1.1)
            girder("Fitting", (cx - 128 - w, -z, 80.5 - cy), (cx - 128 + w, -z - 0.3, 80.8 - cy), h, h, (hull, dark)[rng.integers(2)])

    def sun(turn, energy, color, soft=0.1):
        lamp = bpy.data.lights.new("Sun", "SUN")
        lamp.energy, lamp.color, lamp.angle = energy, color, soft
        obj = bpy.data.objects.new("Sun", lamp)
        obj.rotation_euler = Vector(turn).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)

    sun((0.5, 0.55, -0.8), 3.4, (0.9, 0.95, 1))
    sun((-0.7, 0.5, 0.35), 0.7, (0.4, 0.5, 1), 0.6)
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.12, 1)
    camera = scene.camera
    camera.rotation_euler = Euler((np.pi / 2, 0, 0))
    camera.location = (0, -300, 0)
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)


SCENES = {
    "station": lambda path: draw_station("main", path),
    "elevation": lambda path: draw_station("side", path),
    "crowd": draw_crowd,
    "raider": draw_raider,
}


def rendered(name):
    """A working render as RGBA, 0 to 1. Only this process waits on its own Blender."""
    from PIL import Image
    from tools.probe import blender_path

    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / f"{name}.png"
    if not path.is_file() or path.stat().st_mtime < Path(__file__).stat().st_mtime and "--reuse" not in sys.argv:
        subprocess.run(
            [str(blender_path()), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(Path(__file__)), "--", name],
            check=True, stdout=subprocess.DEVNULL)
    with Image.open(path) as image:
        return np.asarray(image.convert("RGBA"), np.float32) / 255


def draw_009():
    """GalSpan Propulsion Systems."""
    x, y = grid()
    # Survey linework from an unrelated drawing, enlarged behind the subject.
    wires = []
    for r in (6, 9, 13, 19, 25):
        wires += nib(arc(55, 13, r * 1.35, r, 22.5, 382.5, 9), 1.1)
    for a in np.radians(np.arange(8) * 45 + 22.5):
        wires += nib([(55 + 8 * np.cos(a), 13 + 6 * np.sin(a)), (55 + 34 * np.cos(a), 13 + 25 * np.sin(a))], 1.0)
    for h in (4, 6, 10, 18, 20.4, 27):
        wires += nib([(-2, h), (46 if h > 8 else 150, h)], 1.0) + nib([(70, h + 1), (160, h + 1)], 1.0)
    for v in (8, 11, 100, 104, 108, 112, 128, 132, 142):
        wires += nib([(v, -2), (v, 62 if v > 90 else 40)], 1.2)
    for k in range(7):
        wires += nib([(-4, 60 + 7 * k), (66, 14 + 7 * k)], 1.0) + nib([(118 + 7 * k, 86), (196 + 7 * k, 160)], 1.0)
    for r in (7, 11, 16, 24):
        wires += nib(arc(190, 158, r * 1.3, r, 0, 360, 9), 1.2)
    for a in np.radians(np.arange(12) * 30 + 8):
        wires += nib([(190 + 8 * np.cos(a), 158 + 7 * np.sin(a)), (190 + 42 * np.cos(a), 158 + 34 * np.sin(a))], 1.0)
    lines = shape(*wires)
    moss = noise(101, 34, 5)
    image = ramp(moss, (0.3, (18, 46, 34)), (0.55, (20, 58, 28)), (0.8, (36, 74, 20)))
    glow = np.exp(-(((x - 50) / 74) ** 2 + ((y - 34) / 50) ** 2)) + 0.6 * np.exp(-(((x - 190) / 40) ** 2 + ((y - 150) / 26) ** 2))
    image = light(image, (22, 74, 10), glow * (0.25 + 0.4 * noise(102, 20, 4)))
    image = light(image, (24, 112, 24), (blur(lines, 2.4) * 0.36 + blur(lines, 6) * 0.24) * (0.3 + 0.8 * glow))
    # CRT raster: a navy trough every 2.6 texels.
    beam = 0.5 + 0.5 * np.cos(2 * np.pi * y / 2.6)
    image = over(image, (15, 38, 54), 0.55 * beam**1.6)
    image = light(image, (24, 44, 8), 0.5 * (1 - beam) ** 2)

    side = rendered("elevation")[..., :3].max(-1)
    ink = smooth(0.05, 0.24, side)
    image = over(image, (28, 150, 36), 0.94 * ink)
    image = light(image, (40, 190, 60), smooth(0.4, 0.95, side) * 0.3)
    image = light(image, (20, 110, 30), blur(ink, 6) * 0.3)

    hull = rendered("station")[..., :3].max(-1)
    cover = smooth(0.012, 0.07, hull)
    image = over(image, (2, 8, 2), 0.82 * smooth(0.1, 0.6, blur(shift(cover, 11, 6), 1.5)))
    sheet = noise(104, 9, 5, (1.7, 0.6), 0.7)
    level = hull * (0.42 + 1.15 * sheet) * (1 - 0.13 * beam)
    skin = ramp(level, (0.0, (52, 92, 58)), (0.16, (88, 136, 88)), (0.34, (118, 176, 92)), (0.52, (152, 220, 96)), (0.75, (186, 246, 128)), (1.0, (232, 255, 196)))
    haze = smooth(0.55, 0.75, noise(105, 22, 5, falloff=0.6))
    skin = over(skin, (140, 166, 142), haze * 0.3)
    # The pyramid face and skirt interior stay dark between bright braces.
    well = blur(shape([(80, 54), (98, 54), (108, 75), (74, 75)], [(76, 93), (104, 93), (108, 110), (72, 110)], [(56, 66), (70, 62), (66, 78), (54, 80)], [(122, 66), (110, 62), (114, 78), (126, 80)]), 12)
    skin = over(skin, (62, 88, 66), well * (0.35 + 0.9 * sheet) * smooth(0.75, 0.3, hull))
    band = np.exp(-(((y - 82) / 4.5) ** 2)) * smooth(50, 60, x) * smooth(130, 120, x)
    skin = light(skin, (120, 190, 90), band * (0.2 + 0.7 * sheet))
    gleam = np.exp(-(((x - 60) / 14) ** 2)) + np.exp(-(((x - 120) / 13) ** 2))
    skin = over(skin, (240, 255, 222), np.clip(smooth(0.3, 0.75, level) * gleam, 0, 1) * 0.6)
    image = over(image, skin, cover * 0.94)
    image = light(image, (120, 220, 90), blur(np.clip(hull - 0.35, 0, 1), 5) * 0.5)

    text = np.max([word(t, "ARIALNB.TTF", box) for t, box in (
        ("Galspan", (12.6, 130.4, 77, 149.8)), ("Propulsion", (83.6, 130.8, 169.8, 149.8)), ("Systems", (176, 130.4, 244.4, 149.8)))], 0)
    text = smooth(0.22, 0.62, blur(text, 0.9))
    image = over(image, (4, 12, 2), np.maximum(0.9 * blur(shift(text, 4, 4), 1.6), 0.55 * blur(text, 3)))
    return over(image, ramp(y, (131, (252, 212, 66)), (149, (242, 194, 48))), text)


def glare(image, points, r, core, halo):
    """Stage lamps: clipped discs inside a coloured bloom."""
    x, y = grid()
    disc = np.zeros(x.shape, np.float32)
    for cx, cy in points:
        disc = np.maximum(disc, smooth(r + 0.7, r - 0.9, np.hypot(x - cx, y - cy)))
    image = light(image, halo, np.clip(blur(disc, 24) * 1.5 + blur(disc, 9) * 0.9, 0, 1))
    image = light(image, core, blur(disc, 7) * 0.95)
    return over(image, core, blur(disc, 2.6))


def stage(image):
    """The memorial stage: canopy arches, gate, lit station and orchestra pit."""
    x, y = grid()
    wash = np.exp(-(((x - 128) / 32) ** 2 + ((y - 26) / 44) ** 2))
    image = light(image, (0, 100, 196), wash)
    image = light(image, (0, 34, 132), np.exp(-(((x - 104) / 30) ** 2 + ((y - 106) / 36) ** 2)) * 1.0)
    image = light(image, (4, 6, 110), smooth(0.35, 0.8, noise(111, 24, 5)) * smooth(40, 90, x) * smooth(120, 60, abs(y - 60) + 30) * 0.8)
    image = light(image, (150, 170, 220), spots(112, 14, (12, 30, 122, 112), (0.12, 0.3), (0.2, 0.7)))
    # Canopy arches.
    for path, wide, color in (
        ([(8, 42.6), (28, 41.2), (46, 38.8), (64, 34), (82, 25.4), (96, 14.6), (103, 6)], 1.0, (50, 44, 40)),
        ([(8, 36.6), (28, 35.6), (46, 32.6), (62, 27.2), (76, 20.4), (87, 12.6), (94, 5)], 5.8, (84, 74, 66)),
        ([(12, 20), (28, 18.6), (42, 15.4), (54, 10.8), (64, 5)], 5.6, (76, 68, 66)),
    ):
        band = taper(path, (wide,) * 7)
        ink = blur(shape(band), 1.6) * smooth(9, 17, x) * smooth(5, 15, y)
        grain = 0.7 + 0.5 * noise(113, 5, 4, (6, 0.6))
        rib = depth(band, limit=6)
        tone = grain * (0.72 + 0.5 * smooth(0.2, 2.6, rib))
        image = over(image, np.array(color, np.float32) * tone[..., None], ink * 0.95)
    image = light(image, (96, 20, 128), np.exp(-(((x - 58) / 60) ** 2 + ((y - 4) / 9) ** 2)) * 0.75)

    # Gate: a violet throat held by three clamps.
    cx, cy = 107.6, 31.6
    for a in np.radians((178, 57, -58)):
        out, side = np.array((np.cos(a), np.sin(a))), np.array((-np.sin(a), np.cos(a)))

        def at(r, s):
            return tuple(np.array((cx, cy)) + out * r + side * s)

        image = over(image, (10, 10, 18), shape([at(7, -4.4), at(12.6, -4.6), at(13, 4.6), at(7, 4.4)]))
        image = over(image, (92, 64, 160), shape([at(8.6, -3.4), at(10, -3.4), at(10, 3.4), at(8.6, 3.4)], [at(11, -2.6), at(12, -2.6), at(12, -0.4), at(11, -0.4)]))
        image = plank(image, np.array([at(12.6, -3.6), at(14.6, -4.8), at(16.4, -3.4), at(16.4, 3.4), at(14.6, 4.8), at(12.6, 3.6)]), (176, 204, 214), 115, 1, 2.2, a)
    r = np.hypot(x - cx, y - cy)
    image = light(image, (150, 70, 255), smooth(14, 6, r) * 0.55)
    image = over(image, (250, 246, 255), smooth(9, 8.3, r))
    image = over(image, (190, 90, 255), smooth(7.1, 6.6, r))
    teeth = 0.5 + 0.5 * np.sin(np.arctan2(y - cy, x - cx) * 18)
    image = over(image, ramp(teeth, (0, (24, 18, 140)), (1, (70, 60, 230))), smooth(6.3, 5.8, r))
    image = over(image, (255, 255, 255), smooth(4.4, 3.6, r))
    image = light(image, (220, 180, 255), np.exp(-((r / 6.5) ** 2)) * 0.5)

    # The station hanging over the stage.
    steel, moss, dusk = (108, 124, 156), (40, 240, 60), (8, 9, 26)
    drum = join((45, 62), curve((60, 63.6), (72, 66.4), (79.6, 69.4)), curve((82.4, 75), (84.4, 82), (83.6, 91), (80, 101), (74, 115)), (44, 115))
    image = plank(image, drum, (20, 22, 44), 121, 1, 6, 0.1)
    image = plank(image, np.array([(10.8, 80.6), (13.4, 78.6), (14.4, 88), (20, 98), (19, 103.4), (14, 99), (11, 95)]), (236, 236, 228), 122, 1, 3, 0.4)
    image = plank(image, np.array([(19, 103), (24, 105), (32, 115), (30.6, 115), (22, 108)]), (228, 220, 190), 123, 1, 3, 0.8)
    image = plank(image, np.array([(12.8, 69.8), (20, 64), (30.4, 57), (26.6, 64.4), (21.4, 72), (21.4, 82.2), (27.4, 92), (39, 112), (40.4, 115), (31, 115), (22, 103), (14, 88)]), steel, 124, 1, 4.6, 1.1)
    image = over(image, dusk, shape([(30.4, 57.6), (33.4, 66), (36.4, 90), (40, 107), (41, 114), (38, 112), (28, 93.6), (21.8, 82.2), (21.8, 72), (26.6, 64.4)]))
    image = plank(image, np.array([(24.6, 82), (24.8, 72), (30.6, 66.4), (33, 84), (36.4, 101)]), (24, 26, 40), 125, 1, 5, 0.6)
    image = plank(image, np.array([(30.8, 57.2), (45, 63), (46.4, 72), (48.8, 98), (49.6, 111), (46, 115), (40.4, 115), (36.6, 92), (33, 68)]), (128, 136, 176), 126, 1, 4.4, 0.15)
    glint = shape([(33, 62), (37, 62.6), (44, 113), (41.6, 113)], [(43.6, 63), (45.4, 63.6), (48.6, 98), (46.8, 98)], [(13.6, 70), (16.4, 68), (17, 88), (15, 88)], [(21, 92), (24, 92), (36, 113), (32.6, 113)])
    image = light(image, (196, 220, 226), blur(glint, 3) * smooth(0.35, 0.7, noise(128, 5, 5, (0.7, 1.4), 0.65)) * 0.75)

    def cell(cx, cy, w, h, lean=0.0):
        return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2 + lean), (cx + w / 2, cy + h / 2 + lean), (cx - w / 2, cy + h / 2)]

    lit = [cell(39.6 + 0.1 * (v - 63), v, 7.4, 2.4, 0.2) for v in (63.6, 68.6, 73.2, 79.6, 84.6, 89.4, 95.6, 100.8, 105.6)] + [cell(46.4, 111, 4.6, 2.4, -0.6)]
    lit += [cell(u, v, 4.8, 3, k) for u, v, k in ((15.8, 68.6, 0), (16.2, 77.2, 0), (17, 85, 0.6), (21, 91.6, 1), (26.4, 101.2, 1), (31.4, 109, 1.2))]
    lit += [cell(64 - 0.05 * (v - 71), v, 7.8, 2.8, 0.8 - 0.03 * (v - 71)) for v in (71.4, 77.6, 84.4, 92.4, 98.4, 105.6)]
    lit += [[(u, 60.4 + 0.22 * (u - 41)), (u + 1.7, 60.4 + 0.22 * (u - 41)), (u + 4, 63 + 0.2 * (u - 41)), (u + 2.3, 63 + 0.2 * (u - 41))] for u in np.arange(41, 77, 4.6)]
    lit += [[(u + 2, 109.4), (u + 3.9, 109.4), (u + 1.9, 112.8), (u, 112.8)] for u in np.arange(50, 74, 4.5)]
    lit += [cell(78.2, 73.6, 2.4, 2)]
    ink = blur(shape(*lit), 1.5)
    image = over(image, np.array(moss) * (0.62 + 0.62 * noise(127, 2.6, 4, falloff=0.7))[..., None], ink)
    dim = shape(*(cell(47.6 + 0.02 * (v - 69), v, 2.2, 2.4) for v in (69.4, 76, 83, 88, 95)), *(cell(77.4 - 0.05 * (v - 78), v, 1.6, 3) for v in (79, 87, 97, 103)), *(cell(86.4, v, 1.2, 2.4) for v in (92, 98)))
    image = over(image, (22, 150, 34), dim)
    image = light(image, (30, 220, 50), blur(ink, 4) * 0.5)
    pearl = shape(
        *(cell(53.6 - 0.045 * (v - 66), v, 1.7, 2.4) for v in np.arange(67.6, 107, 3.1)), *(cell(71.6 - 0.05 * (v - 69), v, 1.7, 2.4) for v in np.arange(70.4, 108, 3.1)),
        cell(53, 78, 2.8, 2.6), cell(52, 100, 3, 2.6), cell(71.2, 80.4, 2.8, 2.6), cell(69.8, 101, 3, 2.6))
    pearl = blur(pearl, 1.2)
    image = over(image, (238, 240, 248), pearl)
    image = light(image, (150, 160, 200), blur(pearl, 4) * 0.4)

    def chain(path, count):
        c = curve(*path)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        t = np.linspace(0, s[-1], count)
        return np.stack((np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])), 1)

    chains = (([(30.8, 64.4), (25, 70.6)], 6), ([(24.8, 72.4), (24.6, 81)], 6), ([(25, 82.6), (29.4, 91.4), (34.6, 100.4)], 13), ([(79.8, 74.4), (83.4, 80)], 5), ([(83.8, 81.6), (82.8, 90), (77.8, 102.6)], 14))
    beads = np.vstack([chain(p, n) for p, n in chains])
    image = over(image, (40, 56, 226), shape(*(nib(chain(p, 24), 1.5, cap=True)[i] for p, _ in chains for i in range(23))))
    image = over(image, (206, 216, 255), shape(*(arc(a, b, 0.62) for a, b in beads)))
    image = light(image, (60, 80, 255), blur(shape(*(arc(a, b, 0.9) for a, b in beads)), 4) * 0.7)
    # Gantries at the right of the drum.
    for i, (outline, color) in enumerate((
        ([(75.4, 115), (81.6, 99.6), (84.4, 100.4), (79, 115)], (150, 150, 164)), ([(84.4, 108), (86, 105.6), (88.4, 106.4), (89.6, 111), (87.4, 112), (87, 115), (85.8, 115), (85.6, 110)], (220, 222, 226)),
        ([(91.8, 115), (92.2, 109), (97.2, 100), (99.6, 115)], (150, 172, 202)), ([(98.4, 115), (98.6, 104), (101, 99), (103.6, 101), (104.2, 115)], (22, 40, 34)),
        ([(102, 77.4), (105.4, 76.4), (102.6, 98.4), (100, 98.6)], (66, 74, 84)))):
        image = plank(image, np.array(outline), color, 130 + i, 1, 2.6, 0.3)
    rng = np.random.default_rng(140)
    bits = [cell(rng.uniform(99.2, 103.4), rng.uniform(102, 114.4), rng.uniform(0.5, 1.3), rng.uniform(0.5, 1.1)) for _ in range(46)]
    bits += [cell(93.6, 110.4, 2.4, 1.6), cell(93.6, 113.6, 3, 1.6), cell(81.4, 111, 1.6, 3), cell(84, 103.6, 1.6, 1.6)]
    image = over(image, (36, 214, 54), shape(*bits))
    mast = [cell(105.6 - 0.1 * (v - 77), v, 1.1, 1.3) for v in np.arange(77, 97, 1.9)] + [cell(86.6, 85.8, 1.6, 1.4), cell(86.4, 103.6, 1.4, 0.9), cell(22.6, 105.8, 3.2, 1.3)]
    image = over(image, (250, 218, 120), shape(*mast))
    image = light(image, (255, 190, 90), blur(shape(*mast), 4) * 0.5)

    # Wings, stage lip and screens.
    image = over(image, (9, 9, 11), shape(rect(-1, 28, 11, 161)))
    for u, k in ((1.6, 13), (4.4, 24), (6.6, 16), (8.8, 32), (10.4, 20)):
        image = over(image, (k, k, k + 2), shape(rect(u, 30, u + 0.8, 115)) * (0.6 + 0.6 * noise(142, 6, 4, (0.6, 3))))
    image = over(image, (120, 120, 126), shape(cell(4.8, 54, 1.2, 0.9), cell(5, 60.6, 2, 0.6), cell(4.6, 66, 2.4, 0.5)) * 0.6)
    image = over(image, (4, 4, 5), shape(rect(0, 114.8, 256, 161)))
    lip = np.array((25, 25, 27)) * (0.7 + 0.6 * noise(143, 9, 5, (7, 0.5)))[..., None]
    image = over(image, lip, shape(rect(11, 115.2, 256, 127.4)))
    for v, k in ((115.6, 54), (118.6, 38), (121.4, 13), (123, 40), (126.8, 14)):
        image = over(image, (k, k, k + 1), shape(rect(10, v, 256, v + 0.5)) * (0.55 + 0.7 * noise(144, 14, 3)))
    image = over(image, (3, 3, 4), shape(*nib([(62, 115), (62.6, 128)], 0.6), *nib([(120, 115), (124.4, 128)], 0.6), *nib([(190, 122), (197, 128)], 0.6)))
    return image


def orator(image):
    """The posterised singer that breaks out of the memorial frame."""
    x, y = grid()
    ink, night = (15, 9, 18), (13, 7, 14)
    hair, skin, shade = (52, 43, 178), (131, 132, 236), (70, 58, 176)
    inside = shape(rect(126, 20, 251, 120))
    image = over(image, (250, 250, 252), shape(rect(124, 18, 253, 122)))
    image = over(image, night, inside)
    disc = np.zeros(x.shape, np.float32)
    for cx, cy in ((122.6, 27.8), (137, 33), (152, 37.2)):
        disc = np.maximum(disc, smooth(7.1, 6.5, np.hypot(x - cx, y - cy)))
    image = light(image, (112, 118, 112), blur(disc, 13) * inside * 0.85)
    image = over(image, (172, 162, 188), disc * inside)

    def fill(color, *outlines, clip=True, soft=0.0):
        nonlocal image
        image = over(image, color, blur(shape(*outlines), soft) * (inside if clip else 1))

    # Jacket.
    fill((85, 52, 170), join((224, 86.6), (231, 78), (234.4, 76.6), curve((236.4, 79), (240, 85), (246, 88.6), (251, 90.8)), (252, 121), (211, 121), curve((218, 116.6), (228, 108), (236, 102), (238, 96), (234, 91), (229, 87.4))))
    fill((94, 60, 152), [(195, 106.4), (202, 108), (202.4, 121), (195, 121)], [(209, 94), (211.6, 93.6), (211.8, 100), (209.6, 102.8)])
    folds = [taper(p, (0, w, w * 0.8, 0)) for p, w in (
        ([(251, 95), (243, 100), (236, 107)], 1.6), ([(252, 99), (244, 105), (238, 114)], 1.9), ([(252, 105), (244, 110), (236, 113)], 1.6), ([(250, 109), (240, 115.6), (228, 119)], 2.6), ([(251, 114), (242, 117.6), (232, 120)], 1.8),
        ([(236, 103), (229, 109), (219, 117)], 1.4), ([(222, 112), (218, 117), (216, 121)], 1.5), ([(248, 92), (243, 97), (240, 104)], 1.0))]
    fill(ink, *folds)
    fill((44, 40, 208), taper([(165, 121), (172, 114), (178, 107), (183.6, 101)], (4.4, 2.6, 1.6, 1.2)), taper([(172, 121), (175.4, 114), (177, 109)], (2, 3, 0.6)))
    # Neck, jaw and lit skin.
    fill(shade, join(curve((174.6, 45), (175, 56), (178, 66), (182, 74), (188, 77)), curve((198, 75.4), (206, 73.4), (213, 70)), (213, 44)))
    fill((72, 66, 190), curve((203.6, 88.8), (208, 84.4), (213.6, 82.4), (219, 84.4), (217, 90), (210, 91), (203.6, 88.8)), curve((195, 87.8), (200, 92), (200, 99.6), (197, 97), (195, 87.8)), [(205, 78.6), (209.6, 73.6), (213.4, 70.4), (216, 78), (220.6, 85.6), (213, 80)])
    fill(skin, join(
        curve((174.6, 44), (175.4, 37.4), (179, 31), (184.6, 26.4), (190.6, 24), (196.4, 23.2), (202, 23)), curve((203, 28), (206, 34.6), (212, 39.2)), curve((221, 38.6), (227, 38.8), (231, 44.4), (231.6, 51), (229, 57), (228.6, 64), (229.4, 71), (231.8, 78.6)),
        curve((229, 82), (225, 86)), curve((221.6, 88), (220, 92), (219.4, 97), (217.4, 97.4), (217, 86)), curve((214.6, 80), (212.6, 71), (212.8, 58), (212, 48)), curve((210, 54.6), (205.6, 59.8), (200, 62), (195.6, 62)), curve((190, 56), (184, 50), (178, 47))))
    # Forehead light.
    fill((214, 210, 247), curve((175.2, 42), (176, 37), (179.6, 31.6), (184.6, 28), (188, 26.6), (183, 31.4), (179, 36), (175.2, 42)), taper([(176, 42.6), (181, 37), (188, 32.8), (196, 30.4)], (1.8, 2.6, 1.4, 0)),
         taper([(197.4, 24.6), (199.4, 27.4), (201, 30)], (2.4, 3, 0.4)), taper([(180, 34.8), (187, 30.4), (194, 27.4)], (1.2, 1.4, 0)), soft=1.2)
    fill((160, 162, 246), taper([(182, 38.4), (188, 35.4), (195, 33.6)], (0.4, 1.4, 0.2)), taper([(191, 25.6), (194, 26), (197.6, 29)], (1.4, 1.8, 0.4)), soft=1.0)
    fill((206, 200, 246), join(curve((178.6, 47), (182, 49.4), (185.6, 52), (187, 54.6)), curve((184, 55.6), (179, 55.2), (175.2, 55.8)), (176.4, 52)), soft=0.8)
    # Brow, nostril, mouth and jaw shadow.
    fill(ink, join(curve((174.4, 45), (178, 41.6), (182.6, 40), (186.6, 41.6), (190.6, 38.8), (195, 38.6), (199, 41), (199.6, 42.6)), curve((195, 42.8), (192, 43.6)), curve((197, 43.6), (200, 44.8), (194.4, 46.2)), curve((191, 50), (186, 51), (181.4, 48.6), (179.4, 46.4)),
                   curve((177, 48.6), (175.2, 51.6), (174.2, 50), (174.4, 45))),
         join(curve((175.4, 56), (180, 55.6), (184.6, 56)), curve((184, 58.6), (180.4, 59.6), (177, 59.4), (175.4, 56))), taper([(186.6, 53.6), (190.4, 57), (195.2, 62.4)], (0.7, 1.5, 1.3)),
         join(curve((177.6, 64), (184, 62.6), (190, 64), (196.6, 66.6)), curve((190, 67.2), (185.6, 69.2), (181, 74)), curve((178.6, 74), (177.6, 69))), join(curve((187.6, 74), (190.4, 70.6), (195.4, 70.2)), curve((194, 73), (190.4, 75.4), (187, 77), (184, 76))))
    fill((44, 34, 104), taper([(181, 43.2), (186, 43.8), (191, 42.6)], (0.3, 0.8, 0.2)), taper([(187, 47.6), (191, 47), (194.6, 45.6)], (0.2, 0.7, 0.2)), soft=1.2)
    fill((100, 100, 206), taper([(191.6, 43.2), (195.4, 42.8), (199, 42.8)], (0.2, 0.9, 0.2)))
    fill((60, 66, 150), taper([(177.6, 60.6), (181, 61.4), (185, 60.4)], (0.4, 1.4, 0.3)))
    fill((78, 72, 192), join(curve((181, 74.2), (184.6, 70.2), (189.6, 67.8), (195.4, 67.6)), curve((192, 69.2), (188, 72.4), (181, 74.2))))
    fill((150, 150, 226), taper([(175.2, 57.4), (175.6, 62), (177.2, 69.6)], (0.4, 1.0, 0.2)))
    fill(ink, join(curve((186, 78), (196, 76.6), (206, 74), (212.4, 71)), curve((209, 75), (205.4, 78.4)), curve((213, 79.4), (217, 82.4), (220.8, 86)), curve((213, 83), (206, 84.6), (203, 89), (196, 86)), (187, 86)))
    fill(night, arc(227.8, 97.2, 9.4, 10))
    fill((226, 224, 244), join((235.2, 91.8), curve((236.6, 94), (238.4, 95.6)), curve((240.4, 95), (243, 92.8)), curve((241.6, 95.6), (240, 97.6)), curve((239.6, 100), (237.4, 103.6)), curve((237.6, 99), (237, 95.6))))
    # Ear and sideburn.
    fill((36, 24, 96), taper([(220.4, 43.4), (223.6, 41), (227, 41.6), (229.4, 45.6)], (2, 3.2, 2.6, 0.6)), curve((219.8, 46.6), (223, 45.8), (225.6, 48.8), (222.4, 49.4), (219.8, 46.6)))
    fill((32, 22, 86), taper([(219.8, 52.4), (217.6, 56), (218.4, 60.4), (221, 61.6), (224, 58.4), (226, 54.4)], (1.4, 2.4, 3.2, 3.2, 2, 0.5)))
    # Pompadour.
    mane = join(curve((159, -2), (161, 8), (164, 18), (168, 27), (175.6, 35.8)), curve((177, 33.6), (180, 29.4), (185, 25.8), (191, 23.8), (202.4, 22.8)), curve((203.4, 28), (206.4, 34.4), (212, 39)), curve((217, 37.4), (223, 37), (229, 39.4), (231.8, 46), (231.4, 58), (231.6, 74)),
                curve((233.6, 63), (236, 48), (237.2, 32), (235.4, 17), (231, 4), (226, -2)))
    crown = shape(mane)
    image = over(image, hair, np.maximum(crown, smooth(0.05, 0.4, blur(crown, 2.4))))
    rear = shape(join(curve((213, -2), (220, 6), (226, 14), (225, 21), (219, 27)), curve((222, 33), (229, 38), (232.4, 46), (231.6, 74)), curve((235.4, 56), (238.4, 34), (236, 14), (228, -2))))
    image = over(image, (28, 14, 44), blur(rear, 3) * crown * 0.96)
    rng = np.random.default_rng(151)

    def strands(low, high, count, wide, colors, sweep=(0, 1)):
        """Tapered locks between two guide curves."""
        nonlocal image
        low, high = curve(*low, steps=8), curve(*high, steps=8)
        n = min(len(low), len(high))
        groups = {c: [] for c in colors}
        for _ in range(count):
            t = rng.random()
            path = low[:n] * (1 - t) + high[:n] * t
            a = rng.uniform(sweep[0], 0.45)
            b = min(a + rng.uniform(0.3, 0.75), sweep[1])
            part = path[int(a * (n - 1)) : max(int(b * (n - 1)), int(a * (n - 1)) + 4)] + rng.normal(0, 0.25, 2)
            groups[colors[rng.integers(len(colors))]].append(taper(part[:: max(len(part) // 5, 1)], (0, rng.uniform(*wide), rng.uniform(*wide) * 0.8, 0), 4))
        for color, group in groups.items():
            if group:
                image = over(image, color, shape(*group) * crown)

    strands([(162, 9), (165, 18), (170, 27), (175.4, 35)], [(172, 8), (178, 17), (183, 24), (186, 26)], 46, (0.6, 1.9), (ink, (22, 14, 50), ink))
    strands([(161, 8), (163, 15), (166, 23), (170, 29)], [(169, 8), (173, 15), (176, 21), (178, 27)], 30, (0.35, 1.0), ((196, 192, 240), (150, 150, 226), (226, 224, 250)))
    strands([(174, 34), (177, 29), (183, 24), (190, 22.6)], [(176, 14), (181, 19), (186, 22), (190, 22.8)], 22, (0.5, 1.5), (ink, (24, 16, 60)))
    strands([(203, 24), (211, 21), (219, 20), (227, 21)], [(206, 34), (214, 36), (222, 37), (229, 39)], 34, (0.5, 1.6), (ink, (24, 14, 48)))
    strands([(205, 25), (212, 24), (220, 25), (226, 27)], [(208, 33), (214, 33), (220, 33), (226, 34)], 16, (0.5, 1.3), (hair, (66, 58, 200)))
    strands([(160, 0), (170, 2), (184, 1), (198, 0)], [(164, 5), (174, 8), (188, 5), (202, 3)], 16, (0.3, 0.8), ((78, 72, 204), (40, 32, 150)))
    strands([(205, -1), (214, 4), (221, 12), (226, 22)], [(222, -1), (229, 6), (234, 18), (236.6, 34)], 40, (0.5, 1.6), ((22, 10, 36), (48, 26, 88), (34, 22, 110)))
    strands([(229, 40), (231.4, 48), (231, 58), (231.4, 70)], [(236, 30), (236.4, 42), (235, 54), (232.6, 68)], 22, (0.5, 1.3), ((62, 48, 190), (30, 18, 70), ink))
    # Microphone.
    fill((48, 42, 120), taper([(167, 77), (170.6, 73), (177, 67.6)], (1.8, 2.2, 1.4)), taper([(184.8, 76), (185.6, 79), (187.2, 82)], (1.2, 1.6, 0.4)))
    fill(night, taper([(168, 76.6), (171.4, 73.6), (176, 70)], (0.2, 1.1, 0.4)))
    fill((156, 160, 178), taper([(165.8, 77), (168, 78), (171.4, 76.8), (174.8, 74.6)], (1.8, 1.5, 1.1, 0.5)), taper([(187.4, 98), (187.2, 103), (187.6, 108.4)], (0.3, 1.5, 0.3)))
    text = word("2464 - 2509", "ariblk.ttf", (141.2, 103, 241.8, 115.4))
    image = over(image, night, blur(shift(text, 2, 2), 1.5) * 0.7)
    return over(image, (252, 252, 254), text)


def draw_vict():
    """The memorial concert for the singer, 2464 - 2509."""
    x, y = grid()
    image = stage(field((1, 1, 6)))
    glow = np.exp(-(((x - 180) / 40) ** 2 + ((y - 12) / 16) ** 2)) + np.exp(-(((x - 246) / 16) ** 2 + ((y - 24) / 26) ** 2))
    image = light(image, (58, 74, 214), glow * 0.9)
    image = light(image, (74, 22, 150), np.exp(-(((x - 240) / 14) ** 2 + ((y - 6) / 13) ** 2)) * (0.5 + 0.8 * noise(145, 9, 5)))
    image = light(image, (90, 24, 140), np.exp(-(((x - 132) / 16) ** 2 + ((y - 4) / 9) ** 2)) * 0.7)
    white = (253, 251, 254)
    image = glare(image, [(6, 6.8), (13.4, 6.2), (21, 5.7), (28.4, 5.1), (35.8, 5.3), (52.4, 5.8), (60, 5.7), (68, 5.6), (76, 5.6), (83.6, 5.4), (99, 4), (107, 4.8), (114.2, 5), (121.8, 5), (129.4, 5.4), (143.4, 4.6), (151, 4.6)], 3.7, white, (120, 34, 158))
    image = glare(image, [(2.6, 25), (10.2, 25)], 3.9, white, (120, 34, 158))
    crowd = rendered("crowd")
    pit = shape(rect(0, 126, 256, 161))
    lamps = [(19.6, 129.2, 1.9), (49.4, 129.2, 1.6), (110.6, 129.8, 1.3), (155, 130, 1.7), (170, 130, 1.5), (184, 130, 1.6), (215, 130.2, 1.3), (231, 130.2, 1.4), (247.6, 128.8, 1.9)]
    foot = shape(*(pane(a - w, b - 1.05, a + w, b + 1.05, 0.9) for a, b, w in lamps), [(5, 115.6), (8.8, 115.6), (7.8, 125.4), (4, 125.4)], arc(6, 129, 2.1), pane(238.6, 120, 242.4, 125, 1))
    image = light(image, (150, 156, 176), blur(foot, 7) * 0.9)
    image = over(image, white, foot)
    alpha = crowd[..., 3] * pit
    image = over(image, crowd[..., :3] * 255, alpha)
    image = light(image, (120, 140, 160), blur(shape([(3.4, 149.6), (8.6, 149.4), (10, 153.8), (4.6, 154.6)]), 2) * 0.95)
    # House lights flare past the right of the frame.
    edge = smooth(251.6, 253.4, x)
    flare = ramp(y, (0, (52, 68, 206)), (22, (70, 96, 244)), (36, (150, 130, 252)), (42, (246, 214, 246)), (60, (254, 246, 254)), (90, (248, 226, 246)), (120, (255, 252, 255)), (125, (250, 250, 252)))
    image = over(image, flare, edge * smooth(125.6, 124.6, y) * smooth(12, 24, y))
    return orator(image)


# Plates


def bake(name):
    """Draw a plate, pad the hidden band and save it without metadata."""
    from PIL import Image

    from tools.studio import scrub

    e = globals()["draw_" + name[4:]]()
    if name in ("nws_mwb1", "nws_mwb2", "nws_navi", "nws_vict", "nws_009"):
        e = e + np.random.default_rng(7).normal(0, 1.1, (ROWS, SIZE, 1))
    full = np.zeros((SIZE, SIZE, 3))
    full[:ROWS] = e
    full[ROWS : ROWS + GUTTER] = full[ROWS - 1]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"
    Image.fromarray((np.clip(full, 0, 255) + 0.5).astype(np.uint8)).save(path, optimize=True)
    scrub.clean(path)


# Retail identity and the private review sheet


def retail(archive):
    from PIL import Image

    from tachyon.archive import Region, directory

    with archive.open("rb") as stream:
        entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))[1]
        for name in STEMS:
            entry = entries[name.upper() + ".PCX"]
            with Image.open(BytesIO(entry.read(0, entry.size))) as image:
                if image.mode != "P" or image.size != (256, 256):
                    raise ValueError(entry.name)
                yield name, image


def draw_key(image):
    """FNV-1a of the level-zero upload as little-endian ARGB1555, index zero clear."""
    palette = np.array(image.getpalette(), np.uint16).reshape(-1, 3)
    r, g, b = (palette >> 3).T
    words = 0x8000 | (r << 10) | (g << 5) | b
    words[0] = 0
    tag = 14695981039346656037
    for byte in words[np.asarray(image)].astype("<u2").tobytes():
        tag = ((tag ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return tag


def key_header(archive):
    tags = {name: draw_key(image) for name, image in retail(archive)}
    if len(set(tags.values())) != len(STEMS):
        raise ValueError("News key collision")
    lines = [
        "// Generated by tools.studio.tns_news_bulletins keys --archive PATH.",
        "// FNV-1a of 256x256 little-endian ARGB1555, index zero clear.",
        "// The window samples 256x161 texels, rows 0 to 643 of each 1024x1024 plate.",
        "#pragma once",
        "#include <cstdint>",
        "",
        "namespace tns_news_bulletins_keys {",
        "struct Bulletin { const char* stem; std::uint64_t tag; };",
        "constexpr Bulletin bulletins[] = {",
    ]
    lines.extend(f'    {{"{name.upper()}", 0x{tag:016x}ULL}},' for name, tag in tags.items())
    lines.extend(["};", "} // namespace tns_news_bulletins_keys", ""])
    return "\n".join(lines)


def compare(archive):
    from PIL import Image, ImageDraw, ImageFont

    page = Image.new("RGB", (4 * 1024 + 5 * 24, 8 * 1076 + 24), (24, 26, 30))
    pen = ImageDraw.Draw(page)
    font = ImageFont.load_default(26)
    for j, (name, old) in enumerate(retail(archive)):
        x, y = 24 + 2096 * (j % 2), 16 + 1076 * (j // 2)
        # Index zero is transparent in game, whatever colour its palette entry holds.
        old = np.where(np.asarray(old)[..., None] == 0, 0, np.asarray(old.convert("RGB"))).astype(np.uint8)
        pen.text((x, y), f"{name.upper()}    Original    256 x 256", (240, 180, 90), font)
        pen.text((x + 1036, y), f"{name.upper()}    Faithful    1024 x 1024", (120, 235, 140), font)
        page.paste(Image.fromarray(old).resize((1024, 1024), Image.NEAREST), (x, y + 38))
        with Image.open(OUT / f"{name}.png") as new:
            page.paste(new, (x + 1036, y + 38))
    LOCAL.mkdir(parents=True, exist_ok=True)
    page.save(SHEET)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("render")
    make.add_argument("names", nargs="+", choices=("all", *STEMS))
    make.add_argument("--reuse", action="store_true", help="keep earlier Blender renders")
    for command in ("keys", "compare"):
        commands.add_parser(command).add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "render":
        for name in STEMS if "all" in args.names else args.names:
            bake(name)
            print(name, flush=True)
    elif args.command == "keys":
        HEADER.write_text(key_header(args.archive), encoding="ascii", newline="\n")
    else:
        compare(args.archive)


if __name__ == "__main__":
    if "--factory-startup" in sys.argv:
        scene_name = sys.argv[sys.argv.index("--") + 1]
        SCENES[scene_name](WORK / f"{scene_name}.png")
    else:
        main()

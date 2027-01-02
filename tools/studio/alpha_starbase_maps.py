"""Original maps for the Alpha Starbase study, painted with NumPy.

A sheet is built as relief with paint on top. Occlusion, edge wear, streaks and dirt are
then derived from the relief and baked into the color, because the renderer has no normal
or occlusion maps. Every tiling sheet wraps in both directions.
"""

import numpy as np

from tools.studio.alpha_starbase_kit import BANDS, SHEET
from tools.studio.alpha_starbase_pads import SPAN, paint as paint_pad

HULL = (150, 143, 125)
IRON = (92, 91, 95)
STEEL = (158, 152, 148)
DARK = (44, 45, 50)


def noise(size, seed, power=1.6, stretch=(1, 1)):
    """Wrapping cloud noise with unit variance."""
    rng = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(size)[:, None] * stretch[0], np.fft.fftfreq(size)[None] * stretch[1]
    f = np.hypot(fy, fx)
    f[0, 0] = 1
    spectrum = np.fft.fft2(rng.standard_normal((size, size))) / f**power
    spectrum[0, 0] = 0
    field = np.fft.ifft2(spectrum).real
    return field / field.std()


def soften(image, radius):
    """Wrapping Gaussian blur."""
    fy, fx = np.fft.fftfreq(image.shape[0])[:, None], np.fft.fftfreq(image.shape[1])[None]
    return np.fft.ifft2(np.fft.fft2(image) * np.exp(-2 * (np.pi * radius) ** 2 * (fy**2 + fx**2))).real


class Relief:
    """Height, color, roughness and metalness of one sheet. Row zero is the top."""

    def __init__(self, size, color, rough=0.6, metal=0.4):
        self.size = size
        self.h = np.zeros((size, size))
        self.color = np.ones((size, size, 3)) * np.array(color, float)
        self.rough = np.full((size, size), float(rough))
        self.metal = np.full((size, size), float(metal))

    def cells(self, x, y, w, h):
        n = self.size
        return np.ix_(np.arange(int(y), int(y + h)) % n, np.arange(int(x), int(x + w)) % n)

    def box(self, x, y, w, h, lift=0.0, color=None, tint=1.0, rough=None, metal=None, level=None):
        if w < 1 or h < 1:
            return
        at = self.cells(x, y, w, h)
        self.h[at] = self.h[at] + lift if level is None else level
        if color is not None:
            self.color[at] = color
        self.color[at] *= tint
        if rough is not None:
            self.rough[at] = rough
        if metal is not None:
            self.metal[at] = metal

    def frame(self, x, y, w, h, t, **paint):
        for part in ((x, y, w, t), (x, y + h - t, w, t), (x, y + t, t, h - 2 * t), (x + w - t, y + t, t, h - 2 * t)):
            self.box(*part, **paint)

    def tube(self, x, y, w, h, lift, color, along="x"):
        """Round conduit."""
        at = self.cells(x, y, w, h)
        t = np.linspace(-0.9, 0.9, int(h if along == "x" else w))
        arc = np.sqrt(1 - t * t)
        arc = arc[:, None] if along == "x" else arc[None]
        self.h[at] = lift * arc + self.h[at].min()
        self.color[at] = np.array(color, float) * (0.62 + 0.5 * arc[..., None])
        self.rough[at], self.metal[at] = 0.42, 0.75

    def rivets(self, x, y, count, step, along="x", lift=1.2, size=2):
        for i in range(count):
            dx, dy = (i * step, 0) if along == "x" else (0, i * step)
            self.box(x + dx, y + dy, size, size, lift, tint=1.12)

    def bake(self, seed, wear=1.0, dirt=1.0):
        n, h = self.size, self.h
        cavity = np.clip((soften(h, 2.5) - h) / 3.2, 0, 1) + np.clip((soften(h, 9) - h) / 7, 0, 1)
        edge = np.clip((h - soften(h, 1.6)) / 1.6, 0, 1)
        slope = np.clip((np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 6, -1, 1)
        shade = np.exp(-0.95 * cavity) * (1 - 0.14 * slope)
        cloud, fine = noise(n, seed, 1.7), noise(n, seed + 1, 0.7)
        drips = noise(n, seed + 2, 1.15, (1.6, 0.10))
        chips = edge * np.clip(0.55 + 0.5 * noise(n, seed + 3, 1.0), 0, 1) * wear
        stain = np.clip(0.32 * cloud + 0.36 * drips - 0.18 + 0.35 * cavity, 0, 1) * dirt
        color = self.color * (shade * (1 + 0.028 * fine + 0.05 * cloud))[..., None]
        color = color * (1 - 0.55 * chips[..., None]) + np.array((198, 192, 180)) * 0.55 * chips[..., None]
        color = color * (1 - 0.48 * stain[..., None]) + np.array((58, 46, 34)) * 0.36 * stain[..., None]
        rough = self.rough + 0.20 * stain - 0.18 * chips + 0.03 * fine + 0.04 * cloud
        metal = np.clip(self.metal + 0.45 * chips - 0.3 * stain, 0, 1)
        orm = np.stack((np.ones((n, n)), np.clip(rough, 0.16, 0.98), metal), 2) * 255
        return np.clip(color, 0, 255), orm


def half(image):
    n = image.shape[0] // 2
    return image.reshape(n, 2, n, 2, -1).mean((1, 3))


def split(rng, x, y, w, h, small, out):
    """Panel plan: rectangles cut at random but never thinner than `small`."""
    if max(w, h) < 2 * small or max(w, h) < 5 * small and rng.random() < 0.16:
        out.append((x, y, w, h))
    elif w > h:
        c = 8 * int(rng.integers(small, w - small + 1) // 8)
        split(rng, x, y, c, h, small, out)
        split(rng, x + c, y, w - c, h, small, out)
    else:
        c = 8 * int(rng.integers(small, h - small + 1) // 8)
        split(rng, x, y, w, c, small, out)
        split(rng, x, y + c, w, h - c, small, out)


# Sheets --------------------------------------------------------------------------
def hull():
    """Weathered tan armour. Large plates carry smaller doublers, hatches and slots."""
    rng = np.random.default_rng(11)
    s = Relief(1024, HULL, 0.62, 0.22)
    plan = []
    split(rng, 0, 0, 1024, 1024, 72, plan)
    for x, y, w, h in plan:
        tone = np.array((1, 1, 1)) * rng.uniform(0.80, 1.08) + rng.uniform(-0.03, 0.03) * np.array((1, 0.2, -1))
        s.box(x, y, w, h, tint=tone)
        # Each plate is itself assembled from smaller sheets with hairline joints.
        sheets = []
        split(rng, x, y, w, h, 28, sheets)
        for a, b, c, d in sheets:
            s.box(a, b, c, d, tint=rng.uniform(0.93, 1.05))
            s.frame(a, b, c, d, 1, lift=-0.8, tint=0.86)
        s.frame(x, y, w, h, 1, lift=-3, tint=0.55)
        s.h[s.cells(x + 1, y + 1, w - 2, h - 2)] += rng.choice((0, 0, 0.8, 1.6))
        if rng.random() < 0.8:
            s.rivets(x + 7, y + 7, (w - 14) // 14, 14, size=2)
            s.rivets(x + 7, y + h - 10, (w - 14) // 14, 14, size=2)
        pick = rng.random()
        if pick < 0.30 and w > 60 and h > 60:
            a, b = int(w * rng.uniform(0.3, 0.6)), int(h * rng.uniform(0.3, 0.6))
            u, v = x + int(rng.integers(12, w - a - 10)), y + int(rng.integers(12, h - b - 10))
            s.box(u, v, a, b, 3, tint=rng.uniform(0.92, 1.1))
            s.frame(u + 5, v + 5, a - 10, b - 10, 1, lift=-3, tint=0.6)
        elif pick < 0.50 and w > 56 and h > 44:
            u, v = x + w // 2 - 20, y + h // 2 - 14
            s.box(u, v, 40, 28, -4, color=DARK, rough=0.7)
            for i in range(4):
                s.box(u + 3, v + 3 + i * 6, 34, 3, 3, color=IRON, metal=0.7)
        elif pick < 0.66 and w > 40:
            for i in range(int(rng.integers(2, 6))):
                s.box(x + 14 + i * 9, y + h // 2 - 9, 4, 18, -4, tint=0.35)
        elif pick < 0.74 and w > 50 and h > 50:
            s.box(x + w - 34, y + 12, 22, 12, 2, color=(150, 118, 48), rough=0.55)
        elif pick < 0.80:
            s.box(x + 4, y + h // 2, w - 8, 6, 2.5, color=STEEL, metal=0.7, rough=0.45)
    return s.bake(100)


def works():
    """Dark service machinery: layered boxes, ducts, vents and conduit."""
    rng = np.random.default_rng(23)
    s = Relief(1024, IRON, 0.58, 0.55)
    s.color *= 0.72
    for layer, (count, low, high) in enumerate(((150, 40, 190), (330, 18, 96), (620, 8, 44))):
        for _ in range(count):
            w, h = (4 * int(v) for v in rng.integers(low // 4, high // 4 + 1, 2))
            x, y = (4 * int(v) for v in rng.integers(0, 256, 2))
            tone = rng.uniform(0.6, 1.22) * np.array((1, 1, 1 + rng.uniform(-0.05, 0.05)))
            base = np.array(IRON) * 0.85 if rng.random() < 0.86 else np.array(HULL) * 0.72
            s.box(x, y, w, h, color=base * tone, level=rng.uniform(0, 5) + layer * 1.8, rough=rng.uniform(0.4, 0.75), metal=rng.uniform(0.35, 0.8))
            if w > 30 and h > 24 and rng.random() < 0.4:
                for i in range(3, h - 5, 6):
                    s.box(x + 4, y + i, w - 8, 3, -4, tint=0.5)
            elif w > 40 and rng.random() < 0.3:
                s.frame(x + 3, y + 3, w - 6, h - 6, 2, lift=1.6, tint=1.2)
    for _ in range(46):
        along = rng.choice(("x", "y"))
        x, y = (4 * int(v) for v in rng.integers(0, 256, 2))
        run, r = int(rng.integers(70, 330)), int(rng.integers(5, 12))
        for k in range(int(rng.integers(1, 4))):
            place = (x, y + k * (r + 3), run, r) if along == "x" else (x + k * (r + 3), y, r, run)
            s.tube(*place, 6, np.array(STEEL) * rng.uniform(0.6, 0.9), along)
    for _ in range(26):
        x, y = rng.integers(0, 1024, 2)
        s.box(x, y, 12, 4, 1, color=rng.choice(((178, 134, 42), (150, 60, 40), (170, 172, 176))), rough=0.5)
    return s.bake(200, 0.8, 0.8)


def truss():
    """Bands for booms, trunks, rails and hazard paint. See BANDS in the kit."""
    s = Relief(SHEET, IRON, 0.55, 0.6)
    rng = np.random.default_rng(37)
    n = SHEET
    row = {name: (top, low - top) for name, (top, low, _) in BANDS.items()}

    y, h = row["side"]
    s.box(0, y, n, h, color=(76, 72, 68), level=0)
    for i in range(4):
        x = i * 256
        s.box(x + 20, y + 16, 216, h - 32, color=(38, 38, 42), level=-9)
        for dx in range(216):
            for up in (0, 1):
                dy = int((h - 46) * (dx / 216 if up else 1 - dx / 216))
                s.box(x + 20 + dx, y + 16 + dy, 1, 14, color=np.array(STEEL) * 0.78, level=-2, metal=0.7)
        s.box(x + 100, y + 32, 56, h - 64, color=np.array(HULL) * 0.86, level=2)
        s.box(x + 108, y + 42, 40, 6, -3, tint=0.5)
        s.box(x - 14, y, 34, h, color=np.array(HULL) * 0.8, level=4)
        s.rivets(x - 8, y + 8, 5, 20, "y", size=3)
        s.rivets(x + 10, y + 8, 5, 20, "y", size=3)
    y, h = row["top"]
    s.box(0, y, n, h, color=(98, 94, 86), level=0)
    for k in (18, 34, h - 44, h - 28):
        s.tube(0, y + k, n, 11, 6, np.array(STEEL) * 0.85)
    for i in range(4):
        s.box(i * 256 + 74, y + 8, 108, h - 16, color=np.array(HULL) * 0.92, level=7)
        s.box(i * 256 + 96, y + 24, 64, h - 48, color=DARK, level=3)
        for j in range(5):
            s.box(i * 256 + 101 + j * 12, y + 28, 6, h - 56, 4, color=STEEL)
        s.box(i * 256 - 9, y, 18, h, color=np.array(STEEL) * 0.8, level=9)
    y, h = row["under"]
    s.box(0, y, n, h, color=(52, 52, 56), level=-4)
    for i in range(16):
        s.box(i * 64, y, 10, h, color=(84, 82, 80), level=2)
        if rng.random() < 0.7:
            s.box(i * 64 + 18, y + int(rng.integers(8, 50)), 36, int(rng.integers(24, 66)), color=(70, 70, 74), level=0)
    s.tube(0, y + 54, n, 18, 9, (112, 108, 104))

    for name, seed in (("duct", 41), ("flank", 43)):
        y, h = row[name]
        s.box(0, y, n, h, color=np.array(HULL) * 0.78, level=0)
        for i in range(8):
            x, w = i * 128, 128
            s.box(x, y, w, h, tint=rng.uniform(0.86, 1.1))
            s.frame(x, y, w, h, 2, lift=-5, tint=0.4)
            s.rivets(x + 8, y + 9, 8, 14)
            s.rivets(x + 8, y + h - 11, 8, 14)
        s.box(0, y + h // 2 - 38, n, 76, color=(58, 58, 63), level=-6)
        for _ in range(110):
            w, b = 4 * int(rng.integers(2, 13)), 4 * int(rng.integers(2, 8))
            s.box(4 * int(rng.integers(0, 256)), y + h // 2 - 36 + int(rng.integers(0, 72 - b)), w, b, color=np.array(IRON) * rng.uniform(0.6, 1.3), level=rng.uniform(-6, 1))
        s.tube(0, y + h // 2 - 7, n, 14, 7, np.array(STEEL) * 0.8)
        for i in range(4):
            s.box(i * 256 + 96, y + 26, 64, 24, color=DARK, level=-3)
            for j in range(3):
                s.box(i * 256 + 100, y + 30 + j * 7, 56, 3, 3, color=STEEL)
            s.box(i * 256 + 200, y + h - 48, 40, 26, 3, color=np.array(HULL) * 0.9)
    y, h = row["steel"]
    s.box(0, y, n, h, color=np.array(STEEL) * 0.9, level=0, rough=0.4, metal=0.85)
    for i in range(8):
        s.box(i * 128, y, 2, h, -4, tint=0.4)
        s.rivets(i * 128 + 8, y + 8, 2, h - 18, "y", size=4)
        # Staggered grip perforations in the existing riveted steel band.
        for j in range(5):
            for k in range(8):
                s.box(i * 128 + 16 + k * 13 + j % 2 * 5, y + 12 + j * 12,
                      8, 5, -3, color=DARK, rough=0.76)
    y, h = row["hazard"]
    yy, xx = np.mgrid[0:h, 0:n]
    stripe = ((xx + yy * 3) // 64) % 2 == 0
    s.color[y : y + h] = np.where(stripe[..., None], (206, 164, 28), (30, 30, 32))
    s.rough[y : y + h], s.metal[y : y + h] = 0.55, 0.1
    y, h = row["ribs"]
    s.box(0, y, n, h, color=(66, 65, 68), level=-6)
    for i in range(32):
        s.box(i * 32 + 4, y + 8, 18, h - 16, color=np.array(STEEL) * 0.72, level=3)
    s.box(0, y, n, 8, color=np.array(HULL) * 0.85, level=5)
    s.box(0, y + h - 8, n, 8, color=np.array(HULL) * 0.85, level=5)
    color, orm = s.bake(300, 0.9, 0.75)
    # Bleed the outer rows of each band into the gutters so mips stay clean.
    for image in (color, orm):
        for top, low, _ in BANDS.values():
            image[max(top - 4, 0) : top] = image[top]
            image[low : low + 4] = image[low - 1]
    return color, orm


def steel():
    """Bare structural metal with rolled grain, joints and bolts."""
    s = Relief(512, (150, 145, 141), 0.42, 0.85)
    rng = np.random.default_rng(47)
    for i in range(4):
        for j in range(8):
            x, y = i * 128 + (j % 2) * 64, j * 64
            s.box(x, y, 128, 64, tint=rng.uniform(0.72, 1.06))
            s.frame(x, y, 128, 64, 1, lift=-3, tint=0.5)
            s.rivets(x + 6, y + 6, 5, 26, lift=1.6)
            s.rivets(x + 6, y + 55, 5, 26, lift=1.6)
            if rng.random() < 0.3:
                s.box(x + 40, y + 18, 48, 28, 2, tint=0.85)
                s.box(x + 48, y + 28, 32, 3, -3, tint=0.4)
    s.color *= (1 + 0.05 * noise(512, 48, 0.8, (0.12, 1.4)))[..., None]
    return s.bake(350, 0.8, 1.1)


def pad():
    """Landing deck, painted for all four approaches at once."""
    n = 1024
    s = Relief(n, (112, 111, 112), 0.6, 0.35)
    rng = np.random.default_rng(53)
    unit = n / SPAN
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5 - n / 2) / unit
    for i in range(16):
        for j in range(16):
            s.box(i * 64, j * 64, 64, 64, tint=rng.uniform(0.86, 1.08))
            s.frame(i * 64, j * 64, 64, 64, 1, lift=-3, tint=0.55)
            s.rivets(i * 64 + 6, j * 64 + 6, 4, 16)
    reach = np.maximum(abs(xx), abs(yy))
    well = reach < 104
    s.h[well], s.color[well] = -6, (54, 55, 60)
    for q in range(4):
        # Cable runs around the well, a lane from each side and dark corner machinery.
        view = {"h": np.rot90(s.h, q), "color": np.rot90(s.color, q), "metal": np.rot90(s.metal, q)}

        def paint(x, y, w, h, level, color):
            a, b = int(n / 2 + x * unit), int(n / 2 + y * unit)
            at = slice(b, b + max(1, round(h * unit))), slice(a, a + max(1, round(w * unit)))
            view["h"][at], view["color"][at] = level, color

        paint(-100, 91, 200, 3, 0, STEEL)
        paint(-100, 97, 200, 3, 0, np.array(STEEL) * 0.75)
        for k in range(12):
            paint(-96 + k * 16.4, 89, 5, 13, 2, HULL)
        paint(-17, 108, 34, 66, 1, (128, 126, 122))
        for k in range(9):
            for x in (-14, 12):
                paint(x, 110 + k * 7, 2.4, 3.6, 1.5, (170, 52, 40))
        paint(-3, 112, 6, 56, -2, DARK)
        for x in (-76, 40):
            paint(x, 122, 36, 26, 4, np.array(HULL) * 0.9)
            paint(x + 5, 127, 26, 16, -1, DARK)
            for k in range(5):
                paint(x + 7 + k * 5, 128, 2.6, 14, 3, STEEL)
        paint(-60, 158, 120, 5, 2, STEEL)
    deck = reach < 86
    s.h[deck], s.color[deck] = 2, (186, 192, 192)
    s.rough[deck], s.metal[deck] = 0.42, 0.55
    for i in range(9):
        for j in range(9):
            x, y = n / 2 + (i * 19.1 - 86) * unit, n / 2 + (j * 19.1 - 86) * unit
            s.box(x, y, 19 * unit, 19 * unit, tint=rng.uniform(0.84, 1.05))
            s.frame(x, y, 19 * unit, 19 * unit, 2, lift=-4, tint=0.55)
            for k in range(3):
                s.box(x + 9, y + 12 + k * 14, 19 * unit - 20, 5, 1.6, tint=0.9)
    ring = abs(np.hypot(xx, yy) - 66) < 1.5
    s.color[ring] = (70, 150, 96)
    edge = (reach > 170) | (abs(xx) + abs(yy) > 239)
    stripe = (np.floor((xx - yy) / 9) % 2).astype(bool)
    s.color[edge] = np.where(stripe[..., None], (196, 156, 34), (34, 34, 36))[edge]
    return s.bake(400, 0.7, 0.9)[0]


def signal():
    """Four repeating rows of windows, then single lamps. Black means unlit."""
    cell, rng = 64, np.random.default_rng(71)
    out = np.ones((512, 512, 3)) * (7, 8, 10)
    warm = np.array(((255, 224, 160), (255, 206, 124), (255, 236, 196), (250, 190, 104), (232, 236, 240)), float)
    for r in range(4):
        for c in range(8):
            y, x, w, h = r * cell + 5, c * cell + 9, 46, 54
            out[y - 2 : y + h + 2, x - 3 : x + w + 3] = (34, 33, 32)
            if rng.random() > (0.94, 0.88, 0.6, 0.5)[r]:
                out[y : y + h, x : x + w] = (15, 18, 24)
                continue
            glow = warm[rng.integers(0, 5)] * rng.uniform(0.62, 1.0)
            fall = np.linspace(1.0, 0.5, h)[:, None, None]
            room = np.ones((h, w, 1)) * fall
            for _ in range(3):
                a, b = int(rng.integers(0, w - 10)), int(rng.integers(8, 28))
                room[h - b :, a : a + int(rng.integers(5, 14))] *= rng.uniform(0.35, 0.7)
            out[y : y + h, x : x + w] = glow * room
            out[y : y + h, x + w // 2 - 1 : x + w // 2 + 1] *= 0.25
    yy, xx = np.mgrid[0:cell, 0:cell] / (cell - 1) * 2 - 1
    lens = np.clip(1.25 - 0.55 * np.hypot(xx, yy), 0, 1)[..., None]
    slab = np.clip(1.2 - 0.35 * np.maximum(abs(xx), abs(yy)), 0, 1)[..., None]
    lamps = ((236, 246, 255), (255, 214, 66), (64, 255, 96), (255, 176, 58), (255, 46, 28), (214, 196, 255))
    for c, color in enumerate(lamps):
        out[256:320, c * cell : (c + 1) * cell] = np.array(color) * (slab if c in (1, 2, 5) else lens)
    return out


def drive():
    """Violet arc plasma that wraps along the coupling."""
    a, b = noise(256, 81, 1.5), noise(256, 82, 1.3)
    thread = np.exp(-(a / 0.16) ** 2) + 0.6 * np.exp(-(b / 0.12) ** 2)
    thread = np.clip(thread, 0, 1)[..., None]
    return np.array((92, 58, 214)) * (0.55 + 0.12 * a[..., None]) * (1 - thread) + np.array((238, 228, 255)) * thread


def paint():
    out = {}
    for name, painter in (("Hull", hull), ("Works", works), ("Truss", truss)):
        out[name], orm = painter()
        out[name + " MR"] = half(orm)
    out["Steel"] = steel()[0]
    out["Pad"], out["Signal"], out["Drive"] = paint_pad(pad()), signal(), drive()
    return {name: np.clip(image, 0, 255).round().astype(np.uint8) for name, image in out.items()}

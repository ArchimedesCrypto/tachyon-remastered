"""Shared cockpit, suit, skin and eye parts for the comm pilots."""

import numpy as np

from tools.studio.relief import Sheet, bump, curve, dome, inside, plane, ramp

# Linear albedo
BLACK = (0.012, 0.013, 0.016)
RUBBER = (0.022, 0.024, 0.028)
GUNMETAL = (0.075, 0.085, 0.1)
STEEL = (0.33, 0.34, 0.35)
AMBER = (1.0, 0.045, 0.004)
RED = (1.0, 0.035, 0.02)


def stripe(a, b, wide, narrow=None):
    """Four corners of a beam between two canvas points."""
    a, b = np.array(a, float), np.array(b, float)
    n = np.array((a[1] - b[1], b[0] - a[0])) / np.hypot(*(b - a))
    narrow = narrow or wide
    return [a + n * wide / 2, b + n * narrow / 2, b - n * narrow / 2, a - n * wide / 2]


def beam(rig, points, color, height=-240, tilt=(0, 0), seed=1, metal=0.5, rough=0.5,
         bevel=5, wear=0.55, lines=(), panels=(), bare=(0.42, 0.41, 0.4)):
    s = Sheet(points, plane(height, *tilt), bevel)
    s.coat(color, metal, rough)
    for p in panels:
        s.lift(p, -5, 4)
    for p in lines:
        s.groove(p, 3, 4)
    s.age(seed, wear=wear, bare=bare, scratches=8)
    return rig.add(s, "Strut", 60, head=False)


def void(rig):
    """Unlit cabin depth."""
    s = Sheet([(-60, -60), (956, -60), (956, 956), (-60, 956)], plane(-700), 0)
    s.coat((0.0015, 0.0015, 0.002), 0, 1)
    rig.add(s, "Void", 0, head=False, matte=True)


def wall(rig, color, seed, height=-420, metal=0.3, rough=0.6, lines=()):
    s = Sheet([(-60, -60), (956, -60), (956, 956), (-60, 956)], plane(height), 0)
    s.coat(color, metal, rough)
    for p, width in lines:
        s.groove(p, width, 9)
    s.age(seed, wear=0.2)
    return rig.add(s, "Bulkhead", 0, head=False)


def pilot_lights(rig, spots, color, height=-200, r=5, glow=7):
    for x, y in spots:
        s = Sheet([(x - r, y - r * 1.5), (x + r, y - r * 1.5), (x + r, y + r * 1.5), (x - r, y + r * 1.5)], plane(height), 3)
        s.coat(color, 0, 0.3, glow=1)
        rig.add(s, "Pilot light", 6, head=False, glow=glow)


def louvres(s, points, count, depth=8, slats=(0.2, 0.2, 0.19), metal=0.7, back=BLACK, rib=9):
    """Sunken grille with pressed horizontal slats."""
    d = s.lift(points, -depth, 3)
    p = np.asarray(points)
    top, low = p[:, 1].min(), p[:, 1].max()
    pitch = (low - top) / count
    wave = np.abs(((s.y - top) / pitch) % 1 - 0.5) * 2
    slat = ramp(wave, 0.75, 0.45) * ramp(d, 3, 6)
    s.h += slat * rib * 0.7
    s.coat(back, 0.2, 0.6, d / 1.4 + 0.5)
    s.coat(slats, metal, 0.38, slat)
    return d


SKIN = (0.5, 0.245, 0.15)


def flesh(s, seed, tone, stubble=0.0, blush=()):
    """Skin with pores, mottling and optional beard shadow."""
    fine, mid, broad = s.noise(seed, 5, 2), s.noise(seed + 1, 26, 4), s.noise(seed + 2, 110, 4)
    s.coat(tone, 0, 0.46)
    s.color *= (0.86 + 0.16 * mid + 0.14 * broad)[..., None]
    for x, y, sx, sy, amount in blush:
        w = amount * bump(s.x, s.y, x, y, sx, sy)
        s.color *= 1 - w[..., None] * np.array((0.02, 0.34, 0.36))
    if stubble:
        grit = ramp(s.noise(seed + 3, 3, 1), 0.4, 0.8)
        w = stubble * ramp(s.y, 480, 600) * (0.6 + 0.25 * grit)
        s.color *= 1 - w[..., None] * np.array((0.62, 0.52, 0.44))
    s.rough = np.clip(0.4 + 0.2 * mid + 0.12 * (fine - 0.5), 0.2, 0.8)
    s.h += 0.8 * (fine - 0.5) + 1.3 * (mid - 0.5)


def nod(rig, x=0.0, y=0.0, roll=0.0, jaw=(0, 0), body=(0, 0)):
    """Pose one talk frame from its measured drift in canvas units and its roll.

    Half of each drift comes from turning the head, so highlights slide over the
    helmet instead of travelling with it.
    """
    front = 250
    rig.pose(x / 2, y / 2, x / 2 / front, y / 2 / front, roll, jaw, body)


class Eye:
    """An eye given by its corners, lid heights, iris and gaze.

    A blink drops the upper lid onto the lower one and leaves its crease in place.
    """

    def __init__(self, inner, outer, top, low, ball, iris, gaze=(0, 0), size=0.2, lashes=0.5, blink=False):
        self.inner, self.outer = np.array(inner, float), np.array(outer, float)
        self.width = np.hypot(*(self.outer - self.inner))
        self.center = (self.inner + self.outer) / 2
        self.r = self.width * 0.46 if ball is None else ball
        self.iris, self.gaze, self.size, self.lashes = iris, gaze, size * self.width, lashes

        def at(t, lift):
            p = self.inner + (self.outer - self.inner) * t
            return p[0], p[1] + lift

        self.blink = blink
        self.crease = [at(0, 0), at(0.2, -top * 0.66), at(0.45, -top), at(0.74, -top * 0.82), at(1, 0)]
        self.upper = self.crease
        if blink:
            self.upper = [at(0, 0), at(0.2, low * 0.3), at(0.5, low * 0.78), at(0.75, low * 0.55), at(1, 0)]
        self.lower = [at(1, 0), at(0.75, low * 0.8), at(0.5, low), at(0.2, low * 0.52), at(0, 0)]
        self.lid = np.vstack((curve(self.upper), curve(self.lower)[1:-1]))

    def ball_height(self, x, y):
        q = (x - self.center[0]) ** 2 + (y - self.center[1]) ** 2
        r = self.r * 1.25
        return self.z + np.sqrt(np.maximum(r * r - q, 0)) - r

    def sink(self, s):
        """Wrap the skin sheet around the ball and open the lids."""
        x, y = s.x, s.y
        cx, cy = self.center
        w = self.width
        s.h -= w * 0.19 * bump(x, y, cx, cy - w * 0.08, w * 0.6, w * 0.38)
        j, i = s.at(cx, cy)
        self.z = s.h[j, i] + w * 0.045
        d = -inside(x, y, self.lid)
        above = y < np.interp(x, *np.array(sorted(((p[0], p[1]) for p in (self.inner, self.outer)))).T)
        lid = self.ball_height(x, y) + np.where(above, w * 0.055, w * 0.035)
        near = 1 - ramp(d, w * 0.03, np.where(above, w * 0.3, w * 0.24))
        s.h += (lid - s.h) * near
        if self.blink:
            s.h = np.where(np.hypot(x - cx, y - cy) < self.r * 1.2, np.maximum(s.h, lid), s.h)
        up = curve([(p[0], p[1] - w * (0.115 + 0.03 * k)) for k, p in enumerate(self.crease)])
        fold = np.sqrt(np.min([(x - a) ** 2 + (y - b) ** 2 for a, b in up[::4]], 0))
        s.h -= w * 0.035 * np.exp(-((fold / (w * 0.032)) ** 2))
        s.h -= w * 0.03 * (1 - dome(d / (w * 0.035)))
        s.color *= (1 - 0.5 * np.exp(-((fold / (w * 0.05)) ** 2)))[..., None]
        line = np.where(above, 0.85 * self.lashes + 0.1, 0.35 * self.lashes) * ramp(-d, -w * 0.045, 0)
        s.color *= 1 - line[..., None] * np.array((0.86, 0.9, 0.92))
        s.rough = np.where((~above) & (d < w * 0.04), 0.22, s.rough)
        shade = bump(x, y, cx, cy, w * 0.62, w * 0.34)
        s.color *= 1 - 0.26 * shade[..., None] * np.array((0.6, 0.9, 0.85))
        s.edge = np.minimum(s.edge, d)
        return s

    def build(self, rig):
        cx, cy = self.center
        w, k = self.width, self.r * 1.1
        s = Sheet([(cx - k, cy - k), (cx + k, cy - k), (cx + k, cy + k), (cx - k, cy + k)], self.ball_height, 0)
        if self.blink:
            # Only the shadowed lash line shows between closed lids.
            s.coat((0.02, 0.01, 0.007), 0, 0.6)
            rig.add(s, "Eye", 2)
            return self.fringe(rig)
        ix, iy = cx + self.gaze[0], cy + self.gaze[1]
        r = np.hypot(s.x - ix, s.y - iy)
        turn = np.arctan2(s.y - iy, s.x - ix)
        fiber = 0.5 + 0.5 * np.sin(turn * 23 + 3 * np.sin(turn * 7)) * np.sin(turn * 41 + 1)
        s.coat((0.33, 0.29, 0.265), 0, 0.12)
        corner = ramp(np.abs(s.x - cx), w * 0.2, w * 0.52)
        s.color *= 1 - corner[..., None] * np.array((0.3, 0.52, 0.55))
        t = r / self.size
        disc = ramp(-t, -1.06, -0.93)
        tint = np.asarray(self.iris) * (0.55 + 0.75 * fiber)[..., None]
        tint *= (1.25 - 0.95 * ramp(t, 0.55, 1.0))[..., None]
        s.color += (tint - s.color) * disc[..., None]
        s.coat((0.002, 0.002, 0.003), 0, 0.06, ramp(-t, -0.46, -0.38))
        s.h += self.size * 0.2 * np.sqrt(np.maximum(1 - (t / 1.15) ** 2, 0))
        # Upper lid contact shade
        lid = inside(s.x, s.y, self.lid)
        top = ramp(cy - s.y, -w * 0.05, w * 0.18)
        s.color *= (1 - 0.6 * top * ramp(-lid, -w * 0.1, 0))[..., None]
        rig.add(s, "Eye", 2, gloss=1.0)
        self.fringe(rig)

    def fringe(self, rig):
        cx, w = self.center[0], self.width
        if self.lashes:
            rng = np.random.default_rng(int(cx))
            strands = []
            upper = curve(self.upper)
            for t in np.linspace(0.1, 1, 34):
                x, y = upper[int(t * (len(upper) - 1))]
                z = self.ball_height(x, y) + w * 0.05
                out = np.sign(self.outer[0] - self.inner[0]) * (t - 0.35) * w * 0.1
                size = w * (0.05 + 0.05 * t) * self.lashes * rng.uniform(0.8, 1.2)
                rise = -0.8 * size if self.blink else size
                strands.append([(x, y + 1, z), (x + out * 0.4, y - rise * 0.35, z + size), (x + out, y - rise, z + size * 1.5)])
            rig.hair(strands, 0.62, rig.finish((0.012, 0.008, 0.006), 0, 0.5))


def eyebrow(rig, s, spine, thick, color, seed, count=420):
    """Layered strands following the brow over a darker painted root."""
    p = curve(spine, count=24)
    t = np.linspace(0, 1, len(p))
    girth = thick * np.interp(t, (0, 0.18, 0.6, 1), (0.62, 1, 0.8, 0.22))
    d = np.min([np.hypot(s.x - x, s.y - y) / g for (x, y), g in zip(p[::3], girth[::3])], 0)
    s.color *= 1 - 0.72 * ramp(-d, -0.72, -0.2)[..., None]
    rng = np.random.default_rng(seed)
    strands = []
    for _ in range(count):
        k = int(rng.uniform(0, len(p) * 0.94))
        along = p[min(k + 2, len(p) - 1)] - p[max(k - 2, 0)]
        along /= np.hypot(*along)
        across = np.array((-along[1], along[0]))
        v = rng.normal(0, 0.24)
        x, y = p[k] + across * girth[k] * v
        lean = across * 0.55 * np.clip(-v * 3, -1, 1) - (0, 0.35 * (1 - t[k]))
        way = (along + lean) * thick * rng.uniform(0.55, 1.0)
        points = []
        for f in (0, 0.5, 1):
            a, b = x + way[0] * f, y + way[1] * f + 1.2 * f * f
            j, i = s.at(a, b)
            points.append((a, b, s.h[j, i] + 0.6 + 1.6 * np.sin(np.pi * f) + rng.uniform(0, 0.8)))
        strands.append(points)
    rig.hair(strands, 0.62, rig.finish(color, 0, 0.55))


def suit(rig, points, base, color, seed, folds=9, metal=0.05, rough=0.62, smooth=True, bevel=26, wear=0.2, head=False, lines=(), insignia=None):
    """Heavy fabric or padded plate with broad creases."""
    s = Sheet(points, base, bevel, smooth=smooth)
    for size, gain in ((130, 1.5), (58, 0.7)):
        ridge = 1 - np.abs(2 * s.noise(seed + size, size, 2, 1.5) - 1)
        s.h += folds * gain * ridge**4
    s.coat(color, metal, rough)
    for p in lines:
        s.groove(p, 4, 6, True)
    if insignia:
        insignia(s)
    weave = np.sin(s.x * 1.9) * np.sin(s.y * 1.9)
    s.h += 0.13 * weave
    s.age(seed + 9, wear=wear, scratches=6)
    return rig.add(s, "Flight suit", 60, head=head)

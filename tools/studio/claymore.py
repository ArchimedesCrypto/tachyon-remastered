"""Claymore. A like-for-like modern rebuild of the heavy Bora fighter, authored from scratch.

The planform and heights follow proportions measured by eye from reference pictures: a blunt
yellow-tipped nose with slatted side windows, twin gun pods slung ahead of drooping stub wings,
square weapon pods with red lips, a tall mustard-striped spine over a slatted radiator, rusted
shoulder armour, long engine decks above two ribbed thrusters and a masted center drive. All
meshes, panel layouts and finishes are original. Nothing is read from an installed game.

Stations are in layout units of 1.104 cm. Y starts just ahead of the nose.
"""

from math import cos, sin, tau

from .bora_heavy import RUST, STEEL, TILING, lerp, oval, weather
from .sable import Face, both, flip, mix
from .warhammer import ProfileForge

ORIGIN = (691.0, -10.0)  # Layout station and height placed at the studio origin.
SIDE = (184.0, -99.0)
CENTER = (0.0, 58.0)
PALE = (("Ceramic", 0.50), ("Titanium", 0.44), ("Brass", 0.06))
SMOKE = (("Titanium", 0.84), ("Brass", 0.16))

__all__ = ["TILING", "build", "dress"]


def dress(paints):
    weather(paints, 33809, palette=("3f3023", "363332", "5c554e"))


def side_box(flat):
    """Facet boxes are written for port. The mirrored facet runs the other way round."""

    def box(a, b, c, d):
        return (1 - c, b, 1 - a, d) if flat else (a, b, c, d)

    return box


def nose(k):
    k.group = "01 nose"

    def section(y, *points):
        return both([(x, y, z) for x, z in points])

    rows = [
        section(9, (25, -6), (33, -10), (38, -20), (40, -40), (34, -58), (16, -62)),
        section(58, (28, 8), (40, 0), (50, -18), (55, -50), (46, -80), (22, -88)),
        section(130, (30, 28), (54, 15), (78, -14), (84, -56), (68, -98), (30, -110)),
        section(200, (30, 41), (64, 21), (106, -12), (112, -58), (92, -110), (36, -124)),
        section(236, (30, 46), (69, 17), (127, -12), (131, -58), (106, -116), (40, -130)),
        section(352, (30, 62), (64, 37), (128, -2), (132, -55), (112, -124), (44, -140)),
        section(410, (30, 72), (62, 46), (122, 6), (128, -50), (112, -126), (44, -142)),
        section(560, (40, 72), (80, 40), (112, 4), (124, -50), (108, -126), (44, -140)),
    ]

    def paint(j, i):
        if i == 11:
            return "Ochre" if j == 0 else PALE
        if i in (0, 10):
            return "Ochre" if j == 0 else PALE if j < 3 else SMOKE
        if i in (1, 9):
            return RUST if j in (4, 5) else PALE
        return SMOKE if i in (3, 4, 6, 7) else STEEL

    f = k.hull(rows, "nose", paint, size=52, busy=0.35, trim=(0, 1, 2, 9, 10, 11), ends=("Ochre", False))
    for flat, (top, deck, flank, low) in ((0, (0, 1, 2, 3)), (1, (10, 9, 8, 7))):
        box = side_box(flat)
        # A mustard cheek line widens aft along the shoulder.
        k.band("Ochre", f[1, deck], box(0.58, 0, 1.0, 1), 3.5)
        k.band("Ochre", f[2, deck], box(0.60, 0, 1.0, 1), 3.5)
        k.band("Ochre", f[3, deck], box(0.50, 0, 1.0, 0.94), 3.5)
        # Raked slatted window beside the center strip.
        window = f[4, top]
        k.tile("Ink", window, box(0.03, 0.02, 0.97, 0.98), 0.6, 2.9, 0.006)
        k.tile("Glass", window, box(0.07, 0.05, 0.93, 0.95), 0.6, 3.6, 0.006)
        for i in range(9 if k.fine else 0):
            v = 0.09 + 0.093 * i
            k.tile("Ink", window, box(0.08, v, 0.92, v + 0.034), 0.6, 4.6, 0)
        k.frame("Titanium", window, box(0.0, 0.0, 1.0, 1.0), 3.6, 5.0)
        # Rusted side door in a dark bevelled frame.
        door = f[4, deck]
        k.band("Ink", door, box(0.10, 0.10, 0.92, 0.94), 3.1)
        k.tile("Brass", door, box(0.18, 0.18, 0.84, 0.86), 0.6, 4.0, 0.012)
        k.frame("Titanium", door, box(0.08, 0.08, 0.94, 0.96), 2.6, 4.4)
        k.louvre(door, box(0.32, 0.30, 0.70, 0.60), 6, upright=False, high=5.4)
        # The recessed gun bay runs forward from a square port.
        k.tile("Ink", f[3, flank], box(0.10, 0.06, 0.92, 0.96), 0.6, 4.6, 0.01)
        k.louvre(f[3, flank], box(0.18, 0.16, 0.84, 0.86), 5, "Ink", high=5.6)
        k.band("Ink", f[2, flank], box(0.55, 0.10, 0.90, 0.99), 8.5, 6)
        k.pipe("Titanium", [(88, 134, -48), (112, 204, -46)], 5, -1 if flat else 1)
        k.louvre(f[5, flank], box(0.2, 0.2, 0.7, 0.8), 5, high=3.8)
        k.lamp(f[1, flank], 0.5, 0.6, "Drive" if flat else "Signal")
        k.hatch(f[4, low], (0.25, 0.3, 0.75, 0.6), "Titanium", 4.0)
        k.louvre(f[2, low], (0.3, 0.3, 0.7, 0.6), 5, high=3.8)
    # Dark roof hatch, pale center strip and its rivets.
    k.tile("Ink", f[2, 11], (0.10, 0.28, 0.90, 0.98), 0.6, 3.4, 0.006)
    k.frame("Titanium", f[2, 11], (0.05, 0.22, 0.95, 1.0), 3.0, 4.2)
    k.louvre(f[2, 11], (0.2, 0.42, 0.8, 0.88), 5, "Ink", False, high=4.4)
    k.hatch(f[4, 11], (0.18, 0.12, 0.82, 0.36), "Ceramic", 4.2)
    k.slots(f[4, 11], (0.25, 0.55, 0.75, 0.85), 3)
    k.band("Titanium", f[3, 11], (0.42, 0.05, 0.58, 0.95), 3.6)
    # Teeth under the yellow tip.
    for s in (-1, 1):
        k.box("Ochre", (s * 27, 10, -66), (16, 14, 18), 0.02)
        k.box("Titanium", (s * 27, 26, -78), (13, 34, 14), 0.02)
        k.box("Ink", (s * 27, 7.5, -66), (8, 11, 9), 0.01)
    k.box("Ink", (0, 7.4, -36), (44, 5, 14))
    for i in range(6 if k.fine else 0):
        k.box("Titanium", ((i - 2.5) * 7.4, 5.6, -36), (2.4, 4, 13))

    k.group = "02 cockpit"
    low = [(-17, 46, 6), (17, 46, 6), (32, 118, 25), (-32, 118, 25)]
    top = [(-13, 74, 31), (13, 74, 31), (24, 116, 44), (-24, 116, 44)]
    k.plate("Ink", [(-19, 48), (19, 48), (31, 118), (-31, 118)], -4, 11)
    k.glazing(low, top, (0, 1, 3), "Ceramic", 3.8)
    k.crew(0, 88, 25, 0.72)
    if k.fine:
        for s in (-1, 1):
            k.beam("Ceramic", (s * 5, 46, 7), (s * 4, 74, 31.5), 2.6, 3)
            k.beam("Ceramic", *flip(s, (mix(low[1], low[2], 0.5), mix(top[1], top[2], 0.5))), 2.8, 3)
    rows = [
        [(-13, 72, 33), (13, 72, 33), (16, 74, 28), (-16, 74, 28)],
        [(-24, 118, 46), (24, 118, 46), (31, 120, 34), (-31, 120, 34)],
        [(-26, 146, 40), (26, 146, 40), (30, 150, 26), (-30, 150, 26)],
    ]
    k.hull(rows, "brow", PALE, size=44, busy=0.2, ends=("Ceramic", False), trim=(0, 1))

    k.group = "03 nose guns"
    for s in (-1, 1):
        rows = [
            [(s * x, y, z) for x, z in ((54, -46), (78 + w, -46), (90 + w, -58), (90 + w, -84), (54, -90))]
            for y, w in ((97, 0), (140, 14), (212, 22))
        ]
        k.hull(rows, "gun box", SMOKE, size=40, ends=("Titanium", False), trim=(1, 2))
        for z in (-60, -76):
            k.barrel(s * 66, 12, z, 90, 4.0)
        k.drum("Ink", (s * 66, 97, -68), 13, 6, "y", 0, 20)


SPINE = (
    (402, 28, 76, 48, 62, 74),
    (488, 42, 138, 62, 118, 102),
    (576, 46, 147, 94, 108, 122),
    (706, 46, 141, 93, 104, 120),
    (842, 47, 126, 80, 98, 114),
    (872, 48, 123, 78, 97, 112),
    (1036, 49, 112, 74, 94, 112),
    (1062, 44, 108, 68, 88, 108),
)


def spine(k):
    k.group = "04 dorsal spine"
    rows = [
        both([(a, y, za), (b, y, zb), (c, y, 22), (c, y, -20)]) for y, a, za, b, zb, c in SPINE
    ]

    def paint(j, i):
        if i == 7:
            return PALE
        if j == 0:
            return SMOKE
        return (("Titanium", 0.60), ("Ceramic", 0.32), ("Brass", 0.08))

    if not k.fine:
        rows = [[(x, y, z + (5 if y == 842 else 0)) for x, y, z in row] for row in rows]
    f = k.hull(rows, "spine", paint, size=58, busy=0.35, skip=((5, 7),), trim=(0, 7))
    k.band("Ochre", f[0, 7], (0.16, 0.0, 0.84, 1), 3.5, 2)
    k.band("Ink", f[0, 7], (0.0, 0.97, 1.0, 1.0), 3.8)
    for j, v0, v1 in ((1, 0.08, 1), (2, 0, 1), (3, 0, 0.93)):
        for a, b in ((0.05, 0.46), (0.54, 0.95)):
            k.band("Ochre", f[j, 7], (a, v0, b, v1), 3.5, 2)
        k.band("Titanium", f[j, 7], (0.485, v0, 0.515, v1), 3.9)
    for i, flat in ((0, 0), (6, 1)):
        box = side_box(flat)
        k.hatch(f[1, i], box(0.5, 0.35, 0.85, 0.85), "Titanium", 4.0)
        k.louvre(f[2, i], box(0.55, 0.2, 0.85, 0.42), 5, high=4.0)
        k.port_ring(f[0, 1 if not flat else 5], 0.5, 0.62, 13, 4.0)
        k.louvre(f[2, 1 if not flat else 5], box(0.2, 0.3, 0.7, 0.6), 6, high=3.8)
    # The slatted radiator, pointed at both ends, in a pale machined surround.
    vent = [(0, 846, 128.5), (56, 874, 123), (52, 1034, 112), (0, 1052, 110.5)]
    ring = vent + [(-x, y, z) for x, y, z in vent[2:0:-1]]
    k.loft("Ink", [[(x, y, z - 26) for x, y, z in ring], [(x, y, z - 1) for x, y, z in ring]])
    for a, b in zip(ring, ring[1:] + ring[:1]):
        k.beam("Ceramic", a, b, 7, 8, 0.014)
    count = 9
    for i in range(count):
        t = (i + 0.5) / count
        w = 54 - 4 * t
        k.box("Brass", (0, 872 + 164 * t, 124.5 - 11.5 * t), (2 * w - 6, 11, 5), 0.012)
    if k.fine:
        for s in (-1, 1):
            k.beam("Titanium", (s * 26, 868, 125), (s * 25, 1038, 113), 4, 9)


def shoulder(k, s):
    side = "port" if s > 0 else "starboard"
    k.group = "05 shoulder armour " + side

    def slab(a, b, za, zb, la, lb):
        return [(118, a, za - 4), (130, a, za), (b[0], b[1], zb), (b[0] + 2, b[1], (zb + lb) / 2), (b[0] - 4, b[1], lb), (118, a, la)]

    rows = [
        slab(396, (286, 489), 14, -50, -96, -92),
        slab(414, (291, 500), 36, -28, -98, -98),
        slab(478, (291, 542), 52, -14, -98, -100),
        slab(690, (249, 710), 78, 14, -84, -80),
        slab(714, (238, 730), 56, -6, -76, -74),
    ]
    f = k.hull(rows, "shoulder", RUST, s, 64, 0.2, trim=(1, 2, 4), ends=(False, "Brass"))
    front = Face((131, 396, 12), (285, 489, -50), (282, 489, -91), (131, 396, -95), (0.4, -1, 0), s)
    k.skin(front, "shoulder front", 60, finish=RUST, busy=0.3)
    k.louvre(front, (0.62, 0.25, 0.9, 0.75), 5, high=4.0)
    band, main_ = f[1, 1], f[2, 1]
    # Five cast ribs along the front band, one big inset cover behind them.
    for i in range(5):
        u = 0.06 + 0.188 * i
        k.tile("Ink", band, (u, 0.12, u + 0.15, 0.96), 0.6, 3.0, 0)
        k.tile("Brass", band, (u + 0.02, 0.17, u + 0.13, 0.91), 0.6, 6.0, 0.02)
    k.tile("Ink", main_, (0.10, 0.08, 0.92, 0.94), 0.6, 3.0, 0.006)
    k.tile("Brass", main_, (0.16, 0.11, 0.86, 0.90), 0.6, 6.4, 0.03)
    k.frame("Brass", main_, (0.05, 0.03, 0.97, 0.98), 5.0, 6.8)
    if k.fine:
        k.tile("Ink", main_, (0.60, 0.15, 0.615, 0.86), 1, 6.8, 0)
        k.tile("Ink", main_, (0.20, 0.30, 0.80, 0.308), 1, 6.8, 0)
        for u in (0.2, 0.55, 0.68, 0.82):
            for v in (0.15, 0.5, 0.86):
                k.stud("Titanium", main_, u, v, 1.3, 7.0)
        k.louvre(main_, (0.66, 0.40, 0.80, 0.62), 5, upright=False, high=7.6)
    for i in range(6):
        u = 0.08 + 0.155 * i
        k.tile("Ink", f[3, 1], (u, 0.12, u + 0.11, 0.9), 0.6, 4.0, 0)
    k.louvre(f[2, 2], (0.2, 0.2, 0.8, 0.7), 6, high=4.0)
    k.hatch(f[2, 3], (0.2, 0.2, 0.8, 0.7), "Brass", 4.4)

    k.group = "06 stub wing " + side

    def rib(x, lead, trail, top, low):
        if not k.fine:
            low -= 2
        return [
            (x, lead, top - 3),
            (x, lead + 26, top + 4),
            (x, trail, top),
            (x, trail, low + 10),
            (x, lead + 36, low),
            (x, lead + 3, low + 4),
        ]

    rows = [rib(112, 336, 650, -58, -128), rib(210, 376, 640, -62, -126), rib(304, 414, 628, -72, -124)]
    f = k.hull(rows, "stub", lambda j, i: "Ochre" if i in (0, 5) else STEEL, s, 58, 0.2, trim=(0, 1, 5))
    k.band("Ceramic", f[1, 5], (0.55, 0.62, 0.98, 1.0), 3.4)
    k.slots(f[0, 5], (0.2, 0.3, 0.7, 0.55), 4)
    k.louvre(f[0, 3], (0.2, 0.3, 0.7, 0.7), 6, high=4.0)


def pod(k, s):
    k.group = "07 weapon pod port" if s > 0 else "08 weapon pod starboard"

    def section(y0, y1, a, b, za, zb, thick, lift=6):
        # Fold the upper and lower armour into the distant pod section.
        if not k.fine:
            za += 1
            zb += 1
            thick += 3
        m = (a + b) / 2
        return [
            (a, y0, za),
            (m, (y0 + y1) / 2, (za + zb) / 2 + lift),
            (b, y1, zb),
            (b + 2, y1, zb - 0.55 * thick),
            (b - 8, y1, zb - thick),
            (m, (y0 + y1) / 2, (za + zb) / 2 - thick - 2),
            (a + 6, y0, za - thick - 6),
            (a - 2, y0, za - 0.55 * thick),
        ]

    rows = [
        section(345, 366, 294, 427, -116, -160, 22, 3),
        section(372, 391, 293, 429, -100, -146, 44),
        section(434, 444, 292, 433, -80, -124, 66),
        section(602, 592, 292, 434, -78, -118, 66),
        section(694, 674, 311, 416, -130, -146, 26, 2),
    ]

    def paint(j, i):
        if j == 0:
            return "Vermilion" if i < 2 else "Titanium"
        return RUST if j == 2 and i in (0, 1) else SMOKE

    f = k.hull(rows, "pod", paint, s, 56, 0.25, trim=(0, 1, 2), ends=("Ink", "Titanium"))
    for i in (0, 1):
        k.band("Ink", f[1, i], (0.05, 0.08, 0.95, 0.86), 3.1)
        k.louvre(f[1, i], (0.12, 0.2, 0.88, 0.76), 4, upright=False, high=4.4)
        k.band("Ceramic", f[1, i], (0, 0.90, 1, 1), 4.0)
        k.slots(f[2, i], (0.28, 0.12, 0.86, 0.76), 2)
        k.band("Ink", f[3, i], (0.06 if i == 0 else 0, 0.12, 1.0 if i == 0 else 0.94, 0.9), 3.1)
        k.tile("Titanium", f[3, i], (0.12 if i == 0 else 0.04, 0.2, 0.96 if i == 0 else 0.88, 0.82), 0.6, 4.2, 0.01)
    k.louvre(f[2, 2], (0.2, 0.2, 0.85, 0.45), 6, high=3.8)
    k.hatch(f[2, 2], (0.2, 0.55, 0.85, 0.85), "Titanium", 4.0)
    k.lamp(f[1, 2], 0.5, 0.5)
    # Missile tubes behind the red lip.
    for x, y, z in ((330, 350, -140), (360, 355, -151), (391, 360, -162)):
        k.ring("Titanium", (s * x, y - 1, z), 9, 6, 7, "y", 0, 16 if k.fine else 10)
        k.drum("Ink", (s * x, y, z), 7, 4, "y", 0, 16 if k.fine else 8)


def gun(k, s):
    k.group = "09 gun pod port" if s > 0 else "10 gun pod starboard"

    def section(y0, y1, a, b, top, low):
        if not k.fine:
            a -= 2
            b += 2
            low -= 2.5
        return [(a, y0, top), (b - 8, y1, top + 2), (b, y1, top - 14), (b, y1, low + 14), (b - 10, y1, low), (a, y0, low)]

    rows = [
        section(140, 106, 104, 203, -140, -198),
        section(200, 186, 103, 204, -133, -200),
        section(290, 290, 106, 203, -128, -192),
        section(358, 362, 120, 199, -112, -168),
        section(452, 456, 138, 192, -92, -134),
    ]

    def paint(j, i):
        return RUST if i == 0 and j < 2 else PALE if i in (0, 1) else STEEL

    f = k.hull(rows, "gun pod", paint, s, 50, 0.35, trim=(0, 1, 3), ends=("Titanium", False))
    k.slots(f[1, 0], (0.18, 0.02, 0.40, 0.92), 1)
    k.slots(f[1, 0], (0.58, 0.02, 0.80, 0.92), 1)
    k.louvre(f[0, 0], (0.25, 0.42, 0.75, 0.72), 6, high=4.2)
    k.louvre(f[0, 2], (0.2, 0.35, 0.8, 0.7), 4, high=4.0)
    k.hatch(f[1, 2], (0.15, 0.2, 0.85, 0.75), "Titanium", 4.0)
    k.hatch(f[2, 0], (0.2, 0.2, 0.8, 0.8), "Titanium", 4.0)
    for i in range(4 if k.fine else 0):
        k.beam("Brass", (s * (112 + 4 * i), 372 + 20 * i, -106 + 5 * i), (s * (190 - i), 372 + 20 * i, -106 + 5 * i), 5, 6)
    # Four barrels leave the slanted front, two over two.
    for x, tip, root in ((165, 33, 122), (122, 45, 138)):
        k.group = "17 outer cannon" if x == 165 else "18 inner cannon"
        for z in (-164, -176):
            k.barrel(s * x, tip, z, root - tip + 6, 4)
            if k.fine:
                k.ring("Ink", (s * x, root - 2, z), 5.9, 4.5, 12, "y", 0, 16)
                k.ring("Titanium", (s * x, root - 7, z), 6, 5, 6, "y", 0, 16)


def engines(k, s):
    side = "port" if s > 0 else "starboard"
    k.group = "11 engine deck " + side

    def section(y, a, za, b, zb, c, zc, d, zd):
        if not k.fine:
            zb += 2
            zc += 2
            c += 1
            d += 2
        return [(a, y, za - 12), (a + 8, y, za), (b, y, zb), (c, y, zc), (d, y, zd), (d - 8, y, zd - 34), (a, y, -92)]

    rows = [
        section(694, 100, 48, 176, 34, 214, 4, 222, -30),
        section(806, 100, 58, 182, 42, 220, 14, 228, -22),
        section(1012, 102, 70, 184, 52, 220, 26, 230, -12),
        section(1108, 104, 76, 186, 62, 218, 44, 232, 0),
        section(1186, 106, 78, 190, 66, 214, 52, 230, 4),
        section(1342, 108, 62, 158, 50, 192, 28, 212, -10),
    ]

    def paint(j, i):
        if i in (1, 2):
            return RUST if j < 2 else PALE
        return STEEL

    f = k.hull(rows, "deck", paint, s, 58, 0.4, trim=(2, 3, 4), ends=("Brass", "Titanium"))
    # Three mustard chevrons point inboard across the deck.
    deck = f[1, 1]
    for v in (0.12, 0.42, 0.72):
        k.paint("Ochre", deck, [(0.12, v - 0.06), (0.96, v + 0.02), (0.96, v + 0.15), (0.12, v + 0.2)], 3.6)
        k.paint("Brass", deck, [(0.70, v + 0.055), (0.97, v + 0.055), (0.97, v + 0.105), (0.74, v + 0.105)], 4.0)
    for i in range(5 if k.fine else 0):
        k.tile("Brass", f[0, 1], (0.1 + 0.18 * i, 0.12, 0.2 + 0.18 * i, 0.88), 0.6, 5.0, 0.014)
    k.louvre(f[1, 3], (0.12, 0.03, 0.88, 0.66), 14, "Ink", False, high=4.4)
    k.frame("Titanium", f[1, 3], (0.04, 0.0, 0.96, 0.69), 3.0, 4.8)
    k.band("Ink", f[3, 2], (0.05, 0.1, 0.95, 0.9), 3.1)
    k.hatch(f[2, 1], (0.2, 0.2, 0.8, 0.8), "Titanium", 4.0)
    k.louvre(f[4, 1], (0.2, 0.55, 0.8, 0.85), 6, high=4.0)
    k.band("Ink", f[4, 2], (0.1, 0.25, 0.9, 0.7), 3.1)
    stern_wall = Face((112, 1343, 48), (160, 1343, 40), (196, 1343, -28), (112, 1343, -84), (0, 1, 0), s)
    k.louvre(stern_wall, (0.14, 0.16, 0.86, 0.5), 8, upright=False, high=5.0)
    k.frame("Brass", stern_wall, (0.05, 0.06, 0.95, 0.94), 4.0, 4.6)
    k.pipe("Brass", [(226, 820, -40), (236, 860, -44), (240, 1010, -36), (236, 1180, -18), (222, 1300, -26)], 6, s)
    k.pipe("Titanium", [(222, 820, -52), (240, 870, -54), (244, 1010, -46), (240, 1190, -28), (226, 1310, -34)], 5, s)
    if k.fine:
        # A bright conduit bridges the shoulder and the thruster, as on the original.
        for y in (886, 1010, 1130, 1250):
            k.box("Titanium", (s * 236, y, -48), (18, 14, 30), 0.02)

    k.group = "12 thruster " + side
    table = (
        (862, 34, "Ceramic"),
        (884, 54, "Titanium"),
        (906, 60, "Titanium"),
        (1010, 61, "Ink"),
        (1026, 61, "Titanium"),
        (1118, 61, "Ink"),
        (1134, 61, "Titanium"),
        (1238, 61, "Ink"),
        (1252, 61, "Titanium"),
        (1326, 60, None),
    )
    dark = (("Titanium", 0.78), ("Ink", 0.22))

    def shade(j, i):
        name = table[j][2]
        return dark if name == "Titanium" else name

    rows = [oval(SIDE[0], y, SIDE[1], r if k.fine else r + 1.5, count=12) for y, r, _ in table]
    f = k.hull(rows, "thruster", shade, s, 50, 0.35, bolts=False, ends=("Titanium", "Titanium"))
    c = (s * SIDE[0], 0, SIDE[1])
    for y in (908, 960, 1008, 1072, 1136, 1186, 1254, 1290) if k.fine else ():
        k.lathe("Titanium", c, "y", [(y - 3, 64), (y + 3, 64), (y + 3, 57), (y - 3, 57)], 30)
    for i in (0, 3, 6, 9):
        k.louvre(f[4, i], (0.2, 0.2, 0.8, 0.8), 7, upright=False, high=4.4)
    # Finned collar around the burning nozzle.
    collar = 58 if k.fine else 62
    k.lathe("Ink", c, "y", [(1324, collar), (1356, collar), (1356, 48), (1324, 48)], 36 if k.fine else 20)
    k.lathe("Titanium", c, "y", [(1352, 61), (1361, 60), (1361, 50), (1352, 50)], 36, 0.008)
    for i in range(22 if k.fine else 0):
        q = tau * (i + 0.5) / 22
        a, b = 59.5 * cos(q), 59.5 * sin(q)
        k.beam("Ceramic" if i % 2 else "Brass", (c[0] + a, 1324, c[2] + b), (c[0] + a, 1356, c[2] + b), 7, 5)
    k.exhaust(c[0], 1374, SIDE[1], 52, 60)


def stern(k):
    k.group = "13 stern housing"

    def section(y, a, za, b, zb, c, zc, low=-30):
        return both([(a, y, za), (b, y, zb), (c, y, zc), (c * 0.92, y, low)])

    rows = [
        section(1052, 40, 126, 72, 112, 92, 60),
        section(1078, 44, 142, 86, 122, 108, 62),
        section(1170, 46, 146, 92, 122, 112, 60),
        section(1236, 42, 138, 84, 116, 104, 56),
        section(1290, 34, 116, 56, 104, 70, 50, 0),
    ]
    if not k.fine:
        rows = [[(x, y, z + (2 if z > 100 else 0)) for x, y, z in row] for row in rows]
    f = k.hull(rows, "stern", RUST, size=46, busy=0.45, trim=(0, 1, 5, 6), ends=("Brass", "Titanium"))
    for i, flat in ((0, 0), (6, 1)):
        box = side_box(flat)
        k.frame("Brass", f[1, i], box(0.06, 0.05, 0.94, 0.95), 4, 5.2)
        for n in range(3):
            v = 0.16 + 0.25 * n
            k.tile("Brass", f[1, i], box(0.16, v, 0.84, v + 0.17), 0.6, 5.4, 0.018)
        k.louvre(f[2, i], box(0.2, 0.2, 0.8, 0.8), 6, upright=False, high=4.4)
        k.louvre(f[1, 1 if not flat else 5], box(0.2, 0.15, 0.8, 0.85), 8, high=4.2)
        k.hatch(f[2, 1 if not flat else 5], box(0.2, 0.2, 0.8, 0.8), "Brass", 4.4)
    # The swept mast ends in a blade that points forward.
    rows = [
        [(-7, 1092, 138), (-4, 1120, 178), (4, 1120, 178), (7, 1092, 138)],
        [(-10, 1160, 138), (-5, 1156, 182), (5, 1156, 182), (10, 1160, 138)],
        [(-4, 1232, 132), (-2, 1200, 170), (2, 1200, 170), (4, 1232, 132)],
    ]
    if not k.fine:
        rows = [[(x + (3 if x > 0 else -3), y, z + 2) for x, y, z in row] for row in rows]
    k.hull(rows, "mast", RUST, size=40, busy=0.3, trim=(1, 2), ends=("Brass", "Brass"))
    rows = [
        [(-2, 1064, 206), (-1.5, 1066, 210), (1.5, 1066, 210), (2, 1064, 206)],
        [(-6, 1118, 176), (-4, 1112, 212), (4, 1112, 212), (6, 1118, 176)],
        [(-6, 1164, 178), (-3, 1168, 206), (3, 1168, 206), (6, 1164, 178)],
        [(-3, 1206, 164), (-2, 1226, 176), (2, 1226, 176), (3, 1206, 164)],
    ]
    if not k.fine:
        rows = [[(x + (3 if x > 0 else -3), y, z + 2) for x, y, z in row] for row in rows]
    k.hull(rows, "mast head", RUST, size=40, busy=0.2, trim=(1, 2), ends=("Brass", "Brass"))
    # Center drive.
    rows = [oval(0, y, CENTER[1], r, count=12) for y, r in ((1272, 50), (1300, 50), (1326, 47))]
    k.hull(rows, "drive", SMOKE, size=44, busy=0.3, ends=(False, "Titanium"), bolts=False)
    k.exhaust(0, 1378, CENTER[1], 44, 66)
    for s in (-1, 1):
        k.pipe("Titanium", [(58, 1282, 80), (50, 1310, 92), (40, 1336, 92)], 6, s)
        k.pipe("Brass", [(70, 1262, 40), (60, 1300, 28), (44, 1338, 26)], 6, s)


def fin(k, s):
    k.group = "14 tail fin port" if s > 0 else "15 tail fin starboard"

    def rib(lead, trail, z0, z1, thick):
        if not k.fine:
            thick += 2

        def at(t, h):
            return (*(p + (q - p) * t for p, q in zip(lead, trail)), z0 + (z1 - z0) * t + h)

        return [at(0, 0), at(0.2, thick), at(0.7, thick), at(1, 0), at(0.7, -thick), at(0.2, -thick)]

    rows = [
        rib((196, 1172), (166, 1232), 58, 54, 9),
        rib((246, 1222), (232, 1276), 70, 66, 8),
        rib((300, 1276), (298, 1328), 84, 82, 5),
    ]
    f = k.hull(rows, "fin", lambda j, i: "Ochre" if i in (0, 5) else RUST if i in (2, 3) else PALE, s, 46, 0.3, trim=(1, 2), ends=(False, "Ochre"))
    k.band("Ochre", f[1, 1], (0, 0.80, 1, 1), 3.5)
    k.slots(f[0, 1], (0.2, 0.4, 0.8, 0.6), 3)
    # Pivot fairing on the engine deck, painted to match.
    rows = [
        [(166, 1160, 58), (180, 1158, 72), (196, 1160, 70), (210, 1164, 40), (166, 1164, 40)],
        [(160, 1210, 60), (176, 1206, 78), (200, 1206, 74), (216, 1210, 40), (160, 1210, 40)],
        [(160, 1244, 56), (176, 1246, 62), (194, 1246, 58), (206, 1246, 38), (160, 1246, 38)],
    ]
    k.hull(rows, "pivot", "Ochre", s, 50, 0, ends=("Ochre", "Ochre"))


def keel(k):
    k.group = "16 keel"

    def section(y, a, b, zb, c, zc):
        if not k.fine:
            zc -= 2
        return both([(a, y, 40), (b, y, 30), (b + 4, y, zb), (c, y, zc)])

    rows = [
        section(540, 60, 112, -100, 60, -140),
        section(760, 60, 110, -104, 64, -138),
        section(1040, 60, 108, -84, 60, -118),
        section(1290, 46, 72, -40, 40, -62),
    ]
    if not k.fine:
        # Carry the break in slope under the forward engine saddles.
        rows.insert(2, section(858, 60, 110, -98, 63, -131))
    f = k.hull(rows, "keel", STEEL, size=66, busy=0.5, skip=tuple((j, i) for j in range(len(rows) - 1) for i in (0, 6, 7)), ends=(False, "Titanium"))
    for j in range(2):
        k.louvre(f[j, 3], (0.25, 0.2, 0.75, 0.7), 10, upright=False, high=5)
    if k.fine:
        k.drum("Titanium", (0, 500, -142), 14, 10, "z", 0.012, 24)
        k.drum("Glass", (0, 500, -147), 10, 8, "z", 0, 24)
        for s in (-1, 1):
            k.pipe("Brass", [(74, 440, -138), (78, 620, -142), (76, 900, -132), (60, 1200, -88)], 6, s)
    for s in (-1, 1):
        # Cradles carry the thrusters under the decks.
        for y in (930, 1090, 1230):
            k.box("Brass", (s * 132, y, -72), (52, 36, 40), 0.03)


# Far shells include the thickness of omitted trim. Values are span scale,
# height scale and vertical offset in metres, keyed by assembly number.
FAR_TRIM = {
    1: (.98, 1.015, -.01),    # nose
    2: (1, 1.05, .003),
    4: (1.01, 1, .008),
    5: (1.01, .95, .03),      # shoulder armour
    7: (1, 1, -.008),
    8: (1, 1, -.008),
    12: (1, 1, -.008),
    14: (1, 1, -.015),
    15: (1, 1, -.015),
}


def section(group, point):
    """Loft the assembled plating and fittings together in studio metres."""
    x, y, z = point
    r = abs(x)
    side = 1 if x >= 0 else -1
    if group in (1, 2):
        low, high = lerp(((-7.6, .19, -.14), (-6.2, .38, -.16), (-5.6, .43, .06),
                          (-4.75, .45, .04), (-3.55, -.14, -.05)), y)
        z += lerp(((-1.1, low), (.5, high)), z)[0]
    elif group == 4:
        z -= lerp(((-3, .12), (-1.27, .20), (0, .18), (.9, .12), (2, .33), (4, .26)), y)[0] * max(0, z / 1.6)
    elif group == 5:
        z *= .94
    elif group in (7, 8):
        lip = lerp(((-3.55, .39), (-3.35, .43), (-2.85, 0)), y)[0]
        z += lip - lerp(((3.2, .22), (3.95, .29), (4.6, .13)), r)[0] * min(1, max(0, -z - .8))
    elif group in (9, 10):
        # Ease the gun fairing up behind the fixed muzzle plane.
        z += lerp(((-7.2, 0), (-6.45, .35), (-5.6, .36), (-4.8, .44), (-2.6, .31)), y)[0]
    elif group in (11, 12):
        x -= side * lerp(((1, .13), (2.1, .20), (2.8, .04), (3.5, 0)), y)[0]
        if group == 12:
            z = -.98 + (z + .98) * .87
    elif group == 13:
        z -= lerp(((5.3, 0), (6.15, -.08), (7, 0)), y)[0] * min(1, max(0, z - .6))
        z -= lerp(((.35, 0), (.45, .17)), r)[0] * max(0, min(1, z - .55))
        z -= lerp(((.75, 0), (1.58, .12), (2.45, .01)), z)[0]
    elif group in (14, 15):
        y += lerp(((5.2, 0), (6.2, .22), (7, -.08)), y)[0]
        z -= lerp(((3.04, .19), (3.3, 0)), r)[0]
    elif group == 16:
        rise, = lerp(((-2.8, -.12), (0, -.17), (.75, -.045), (2, .65),
                      (3.5, .49), (4.85, .34), (6.2, .09)), y)
        z += rise * min(1, max(0, -z / .8))
    elif group in (17, 18):
        # The full barrel and bore share one straight rake into the raised fairing.
        tip = -7.26 if group == 17 else -7.13
        z += .35 * (y - tip)
    return x, y, z


def build(fine):
    k = ProfileForge(fine, ORIGIN, idle=True)
    k.sharp_caps.add("13 stern housing")
    nose(k)
    spine(k)
    stern(k)
    keel(k)
    for sign in (-1, 1):
        shoulder(k, sign)
        pod(k, sign)
        gun(k, sign)
        engines(k, sign)
        fin(k, sign)
    return k.fit(section, FAR_TRIM)

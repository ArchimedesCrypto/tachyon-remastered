"""Warhammer. A like-for-like modern rebuild of the heavy Bora assault fighter, from scratch.

The planform and heights follow proportions measured by eye from reference pictures: a broad
wedge head with a forked chin, rust-brown engine hips under a long mustard-striped spine, a
stepped radiator waist, a hammer tail with two swept fins, and two detached weapon wings whose
fluted cannons reach past the nose. All meshes, panel layouts and finishes are original. Nothing
is read from an installed game.

Stations are in layout units of 1.104 cm. Y starts near the cannon tips.
"""

from math import cos, sin, tau

from .bora_heavy import RUST, STEEL, TILING, Forge, lerp, oval, weather
from .sable import Face, both, cross, flip, minus

ORIGIN = (724.0, 4.0)  # Layout station and height placed at the studio origin.
CANNON = (327.0, -92.0)
DRIVE = (45.0, 38.0)
HIP = (196.0, 4.0)
PALE = (("Ceramic", 0.52), ("Titanium", 0.38), ("Brass", 0.10))
SMOKE = (("Titanium", 0.76), ("Brass", 0.24))

__all__ = ["TILING", "build", "dress"]


def dress(paints):
    weather(paints, 41907, palette=("463627", "3e3938", "635a50"))


class ProfileForge(Forge):
    """Keep opposite faces of thin, twisted armour panels on matching diagonals."""

    def __init__(self, fine, origin, *, idle):
        super().__init__(fine, origin, idle=idle)
        self.panels = []
        self.sharp_caps = set()

    def fit(self, section, trim):
        for (label, _, _), body in self.bodies.items():
            group = int(label[:2])
            body.points[:] = [section(group, point) for point in body.points]
            if not self.fine and group in trim:
                width, height, lift = trim[group]
                body.points[:] = [(x * width, y, z * height + lift) for x, y, z in body.points]

        # Keep the chamfer between parallel faces, even across a change of slope.
        for points, start in self.panels:
            a, b, c, d = points[start:start + 4]
            normal = cross(minus(c, a), minus(d, b))
            norm = sum(x * x for x in normal)
            if norm < 1e-16:
                continue
            for i in range(start, start + 12, 4):
                ring = points[i:i + 4]
                depths = [sum(x * y for x, y in zip(p, normal)) for p in ring]
                mean = sum(depths) / 4
                for j, (p, depth) in enumerate(zip(ring, depths)):
                    points[i + j] = tuple(x + (mean - depth) * y / norm for x, y in zip(p, normal))
        return self

    def loft(self, finish, rings, bevel=0, loop=False):
        # Short blade caps can taper to less than two bevel radii.
        if bevel and len(rings) == 2 and len(rings[0]) <= 6 and self.group in self.sharp_caps:
            bevel = 0
        super().loft(finish, rings, bevel, loop)
        n = len(rings[0])
        if loop or len(rings) > 3 or n != 4 or bevel:
            return
        # Only plate layers separated by at most ten layout units need this treatment.
        if any(sum((a - b) ** 2 for a, b in zip(p, q)) > 100 for p, q in zip(rings[0], rings[1])):
            return
        body = self.bodies[self.group, finish, 0]
        if len(rings) == 3:
            self.panels.append((body.points, len(body.points) - 12))
            return
        first = len(body.faces) - (len(rings) - 1) * n - 2
        base, lid = body.faces[first:first + 2]
        # The base winding runs in the opposite direction from the lid.
        a, b, c, d = reversed(base)
        e, f, g, h = lid
        body.faces[first:first + 2] = [(a, c, b), (e, f, g), (a, d, c), (e, g, h)]


def nose(k):
    k.group = "01 wedge head"

    def section(y, *points):
        if not k.fine:
            points = [(x, z - 2 if z < -70 else z) for x, z in points]
        return both([(x, y, z) for x, z in points])

    rows = [
        section(148, (24, -5), (40, -11), (47, -42), (45, -108), (31, -112), (17, -74)),
        section(200, (42, 1), (70, -14), (80, -46), (68, -112), (44, -118), (18, -86)),
        section(265, (58, 8), (106, -20), (116, -52), (94, -112), (60, -122), (20, -104)),
        section(370, (88, 18), (118, 4), (187, -57), (169, -80), (118, -124), (22, -118)),
        section(462, (64, 40), (108, 16), (150, -42), (140, -78), (100, -126), (22, -122)),
        section(560, (62, 44), (92, 26), (100, -30), (96, -80), (80, -120), (22, -122)),
    ]

    def paint(j, i):
        if i in (0, 10):
            return PALE
        return SMOKE if i in (2, 3, 7, 8) else STEEL

    f = k.hull(rows, "head", paint, size=54, busy=0.4, trim=(1, 2, 9, 10))
    # Dark cheek panels, side grilles and small thrusters.
    for i, flat in ((1, 0), (9, 1)):

        def box(a, b, c, d, flat=flat):
            return (a, b, c, d) if not flat else (1 - c, b, 1 - a, d)

        cheek, rear = f[2, i], f[3, i]
        k.band("Ink", cheek, box(0.30, 0.52, 0.88, 0.92), 3.1)
        k.frame("Titanium", cheek, box(0.28, 0.50, 0.90, 0.94), 3.2, 4.2)
        k.louvre(cheek, box(0.36, 0.60, 0.80, 0.86), 6, high=4.2)
        k.hatch(rear, box(0.2, 0.2, 0.7, 0.66), "Brass", 4.2)
        k.louvre(f[1, i], box(0.3, 0.35, 0.75, 0.75), 4, high=4.0)
        k.lamp(f[0, i], 0.5, 0.55, "Drive" if flat else "Signal")
    for i, j in ((3, 1), (7, 1)):
        k.louvre(f[j, i], (0.25, 0.3, 0.75, 0.6), 5, high=3.8)
        k.hatch(f[2, i], (0.25, 0.3, 0.75, 0.6), "Titanium", 4.0)
    # The forked chin: two armoured tusks either side of a barred inlet.
    for s in (-1, 1):
        k.box("Titanium", (s * 38, 146, -62), (16, 5, 86), 0.02)
        k.box("Brass", (s * 38, 145, -98), (18, 7, 12), 0.02)
        k.box("Ochre", (s * 38, 143.6, -30), (12, 3, 10))
        k.drum("Titanium", (s * 38, 142, -62), 5, 8, "y", 0.008, 18)
    k.box("Ink", (0, 152, -42), (60, 8, 60))
    for i in range(6 if k.fine else 0):
        k.box("Titanium", ((i - 2.5) * 10.4, 147.4, -42), (2.6, 3, 58))
    for i in range(3 if k.fine else 0):
        k.box("Brass", (0, 146.6, -22 - 19 * i), (60, 3, 2.6))

    k.group = "02 cockpit"
    # The greenhouse stands on the deck inside a painted mustard horseshoe.
    low = [(-27, 189, 1), (27, 189, 1), (86, 364, 19), (-86, 364, 19)]
    top = [(-22, 262, 31), (22, 262, 31), (52, 368, 52), (-52, 368, 52)]
    k.plate("Ink", [(-29, 192), (29, 192), (84, 362), (-84, 362)], -8, 6)
    k.glazing(low, top, (0, 1, 3), "Titanium", 4.2)
    k.crew(0, 250, 13, 0.8)
    for s in (-1, 1):
        # A brace splits each side pane, as on the original.
        for t in (0.34, 0.68) if k.fine else ():
            a, b = ((s * (p[0] + (q[0] - p[0]) * t), p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t) for p, q in ((low[1], low[2]), (top[1], top[2])))
            k.beam("Titanium", a, b, 3.4, 3.4)
        for a, b in (
            ((34, 174, 1), (100, 372, 18)),
            ((100, 372, 19), (66, 384, 38)),
        ):
            k.beam("Ochre", *flip(s, (a, b)), 11, 4.4)
        k.beam("Titanium", *flip(s, ((78, 330, 12), (118, 372, 6))), 5, 4)
    k.box("Ochre", (0, 176, 0), (74, 11, 4.4))
    if k.fine:
        k.beam("Titanium", (0, 189, 2), (0, 262, 32), 3, 3.4)
    rows = [
        [(-22, 260, 33), (22, 260, 33), (27, 262, 26), (-27, 262, 26)],
        [(-52, 368, 54), (52, 368, 54), (60, 372, 40), (-60, 372, 40)],
        [(-52, 428, 58), (52, 428, 58), (66, 430, 32), (-66, 430, 32)],
    ]
    f = k.hull(rows, "roof", PALE, size=56, busy=0.2, ends=("Titanium", False), trim=(0, 1))
    k.louvre(f[0, 0], (0.3, 0.30, 0.7, 0.62), 5, upright=False, high=4.2)
    k.hatch(f[1, 0], (0.2, 0.2, 0.8, 0.8), "Titanium", 4.0)


# Half-breadth and deck height of the brown fuselage by station.
HIPS = (
    (456, 128, 30),
    (480, 166, 40),
    (548, 204, 50),
    (640, 205, 58),
    (800, 205, 60),
    (852, 190, 54),
    (892, 150, 50),
)
WAIST = ((885, 152, 48), (930, 128, 53), (1000, 111, 60), (1128, 90, 74))
CREST = ((425, 58), (640, 82), (1122, 100))


def hips(k):
    k.group = "03 engine hips"

    def section(y, w, z):
        return both(
            [
                (54, y, z - 30),
                (74, y, z - 26),
                (90, y, z),
                (0.80 * w + 6, y, z - 4),
                (w, y, z - 46),
                (0.98 * w, y, -58),
                (0.72 * w, y, -108),
            ]
        )

    def paint(j, i):
        # The gutter beside the spine stays dark; the belly is bare steel.
        if i in (0, 1, 11, 12, 13):
            return SMOKE
        return STEEL if i in (5, 6, 7) else RUST

    rows = [section(*row) for row in HIPS]
    f = k.hull(rows, "hips", paint, size=56, busy=0.35, trim=(2, 3, 4, 9, 10, 11), ends=("Brass", "Brass"))
    for s in (-1, 1):
        # Two cushioned engine covers, and a pair of slanted breathers ahead of them.
        for name, y0, y1, lift in (("fore", 628, 712, 13), ("aft", 722, 806, 10)):

            def cover(y, d, w0=99, w1=196):
                za, zb = lerp(HIPS, y)[1] + d, lerp(HIPS, y)[1] - 40 + d
                return [
                    (w0, y, za - 24),
                    (w0, y, za - 3),
                    (w0 + 10, y, za),
                    (w1 - 30, y, za - 2),
                    (w1, y, zb + 14),
                    (w1 + 6, y, zb - 6),
                ]

            table = [cover(y0, lift - 8), cover(y0 + 10, lift), cover(y1 - 10, lift), cover(y1, lift - 8)]
            g = k.hull(table, "cover " + name, RUST, s, 46, 0, trim=(2, 3), ends=("Brass", "Brass"))
            k.hatch(g[1, 2], (0.12, 0.12, 0.48, 0.88), "Brass", 4.6)
            k.hatch(g[1, 2], (0.54, 0.12, 0.90, 0.88), "Brass", 4.6)
            k.louvre(g[1, 3], (0.2, 0.2, 0.8, 0.8), 6, high=3.8)
        deck = f[1, 2 if s > 0 else 10]
        for u in (0.34, 0.60):
            u = u if s > 0 else 1 - u
            k.paint("Ink", deck, [(u - 0.075, 0.12), (u + 0.045, 0.12), (u + 0.075, 0.92), (u - 0.045, 0.92)], 3.4)
            if k.fine:
                k.paint("Ceramic", deck, [(u - 0.095, 0.10), (u - 0.075, 0.10), (u - 0.045, 0.94), (u - 0.065, 0.94)], 4.4)
        for y in (476, 556, 612, 818, 846):
            w, z = lerp(HIPS, y)
            pts = [(90, y, z + 1), (0.8 * w + 6, y, z - 3), (w, y, z - 45), (0.98 * w, y, -58)]
            for a, b in zip(pts, pts[1:]) if k.fine else ():
                k.beam("Brass", *flip(s, (a, b)), 7, 6, 0.014)
        # Plumbing in the gutter.
        for x, finish in ((60, "Titanium"), (67, "Brass")):
            k.pipe(finish, [(x, y, lerp(HIPS, y)[1] - 23) for y in (462, 548, 640, 800, 880)], 5, s)
        for y in (500, 590, 680, 770, 850) if k.fine else ():
            k.box("Ink", (s * 64, y, lerp(HIPS, y)[1] - 20), (18, 9, 9), 0.01)

        # A turbine wheel closes each side, with the hip thruster tucked behind it.
        hub = (0, 757, -2)
        k.lathe(
            "Brass",
            hub,
            "x",
            [(s * d, r) for d, r in ((176, 102), (206, 99), (213, 94), (240, 66), (250, 60), (252, 40), (176, 40))],
            48,
            0.012,
        )
        k.lathe("Titanium", hub, "x", [(s * d, r) for d, r in ((236, 44), (256, 40), (262, 34))], 32, 0.01, False)
        for i in range(20 if k.fine else 0):
            q = tau * (i + 0.5) / 20
            c, d = cos(q), sin(q)
            k.beam("Brass", (s * 216, 757 + 91 * c, -2 + 91 * d), (s * 241, 757 + 64 * c, -2 + 64 * d), 6, 5)
        if k.fine:
            k.ring("Ink", (s * 209, 757, -2), 98.6, 90, 3, "x", 0, 48)
            k.ring("Ink", (s * 249, 757, -2), 58, 45, 5, "x", 0, 40)
            k.ring("Ceramic", (s * 262, 757, -2), 30, 24, 4, "x", 0.004, 32)
        k.exhaust(s * HIP[0], 888, HIP[1], 32, 70)

    k.group = "04 radiator waist"

    def rib(y, w, z):
        return both([(50, y, z), (0.78 * w, y, z - 6), (w, y, z - 36), (0.92 * w, y, -14), (0.6 * w, y, -44 + 0.05 * (y - 885))])

    rows = [rib(*row) for row in WAIST]
    k.hull(rows, "waist", lambda j, i: "Ink" if i in (0, 1, 7, 8) else SMOKE if i in (2, 6) else STEEL, size=60)
    count = 13
    for s in (-1, 1):
        for i in range(count):
            y = 893 + 229 * (i + 0.5) / count
            w, z = lerp(WAIST, y)
            deep = 229 / count * 0.62
            # Stepped slats overlap down the sides like roof tiles.
            step = [(50, z + 4), (0.78 * w + 2, z - 2), (w + 5, z - 35), (w + 1, -8), (w - 6, -12), (w - 8, z - 38), (0.78 * w - 3, z - 12), (50, z - 8)]
            rings = [flip(s, [(x, y - deep / 2, h) for x, h in step]), flip(s, [(x + 0.8, y + deep / 2, h + 3) for x, h in step])]
            k.loft("Brass", rings, 0.012)


def spine(k):
    k.group = "05 striped spine"
    stations = (422, 520, 604, 640, 760, 880, 1000, 1124)

    def rib(y):
        z = lerp(CREST, y)[0]
        return [(-47, y, z), (47, y, z), (52, y, z - 7), (52, y, z - 42), (-52, y, z - 42), (-52, y, z - 7)]

    rows = [rib(y) for y in stations]
    f = k.hull(rows, "spine", lambda j, i: PALE if i == 0 else STEEL, size=58, busy=0, trim=(0, 1), ends=("Titanium", False))
    for j, (y0, y1) in enumerate(zip(stations, stations[1:])):
        lid = f[j, 0]
        # Broad mustard bars over the cockpit break up into twin lines and return at the tail.
        inner, outer = (0.065, 0.40) if j < 2 or j == 6 else (0.10, 0.27)
        for s in (-1, 1):
            a, b = sorted((0.5 + s * inner, 0.5 + s * outer))
            k.band("Ochre", lid, (a, 0.03 if j < 2 else 0, b, 0.97 if j < 2 else 1), 3.5, 2)
        k.band("Brass", lid, (0.47, 0.06, 0.53, 0.94), 3.4)
        if k.fine:
            for v in (0.02, 0.5):
                k.band("Ink", lid, (0.02, v, 0.98, v + 1.8 / (y1 - y0)), 4.0)
            if j in (3, 5):
                k.hatch(lid, (0.36, 0.58, 0.64, 0.90), "Titanium", 4.4)
        for i in (2, 4):
            if j % 2:
                k.louvre(f[j, i], (0.2, 0.25, 0.8, 0.75), 9, high=3.6)


def tail(k):
    k.group = "06 hammer tail"
    rows = [
        both([(49, 1126, 98), (229, 1130, 45), (222, 1132, 30), (112, 1136, -2), (44, 1138, -14)]),
        both([(49, 1200, 98), (197, 1202, 53), (190, 1204, 38), (108, 1204, -4), (44, 1204, -16)]),
        both([(49, 1268, 97), (151, 1268, 60), (146, 1268, 44), (104, 1268, 0), (44, 1268, -10)]),
        both([(49, 1376, 94), (129, 1378, 64), (124, 1378, 46), (96, 1378, 10), (42, 1378, 0)]),
        both([(47, 1400, 92), (92, 1402, 74), (90, 1402, 48), (74, 1402, 13), (38, 1402, 4)]),
    ]

    def paint(j, i):
        if i == 9:
            return RUST
        return (("Titanium", 0.42), ("Ceramic", 0.26), ("Brass", 0.32)) if i in (0, 8) else SMOKE

    if not k.fine:
        rows = [[(x * 1.014, y, z + (0 if z > 40 else -1)) for x, y, z in row] for row in rows]
    f = k.hull(rows, "tail", paint, size=52, busy=0.45, trim=(0, 1, 8, 9), ends=("Titanium", "Titanium"))
    for i, flat in ((0, 0), (8, 1)):

        def box(a, b, c, d, flat=flat):
            return (a, b, c, d) if not flat else (1 - c, b, 1 - a, d)

        # A mustard leading edge turns aft along the center section.
        k.band("Ochre", f[0, i], box(0.0, 0.02, 1.0, 0.30), 3.5, 2)
        k.band("Ochre", f[0, i], box(0.02, 0.30, 0.22, 1.0), 3.5)
        k.band("Ochre", f[1, i], box(0.02, 0, 0.27, 1), 3.5)
        k.band("Ochre", f[2, i], box(0.02, 0, 0.36, 1), 3.5, 2)
        k.band("Ochre", f[3, i], box(0.02, 0, 0.62, 0.96), 3.5)
        k.louvre(f[1, i], box(0.45, 0.2, 0.78, 0.8), 6, high=4.0)
        k.hatch(f[2, i], box(0.48, 0.15, 0.88, 0.5), "Titanium", 4.2)
        k.lamp(f[3, i], 0.9 if not flat else 0.1, 0.45)
    for j in range(3):
        k.louvre(f[j, 9], (0.16, 0.2, 0.40, 0.8), 6, upright=False, high=4.0)
        k.louvre(f[j, 9], (0.60, 0.2, 0.84, 0.8), 6, upright=False, high=4.0)
    # A blunt dorsal fin on the center section.
    rows = [
        [(-3, 1142, 96), (-2, 1176, 154), (2, 1176, 154), (3, 1142, 96)],
        [(-9, 1184, 96), (-4, 1206, 188), (4, 1206, 188), (9, 1184, 96)],
        [(-8, 1240, 96), (-4, 1240, 190), (4, 1240, 190), (8, 1240, 96)],
        [(-3, 1270, 96), (-2, 1254, 176), (2, 1254, 176), (3, 1270, 96)],
    ]
    # Carry the edge trim in the distant blade and wing sections.
    if not k.fine:
        rows = [[(x + (1.3 if x > 0 else -1.3), y, z + (3 if z > 100 else 0)) for x, y, z in row] for row in rows]
    f = k.hull(rows, "dorsal", STEEL, size=44, busy=0.2, trim=(1, 2), ends=("Brass", "Titanium"))
    k.band("Ochre", f[1, 0], (0.72, 0.05, 0.92, 0.95))
    k.band("Ochre", f[1, 2], (0.08, 0.05, 0.28, 0.95))
    for s in (-1, 1):
        k.group = "06 hammer tail"
        k.exhaust(s * DRIVE[0], 1440, DRIVE[1], 38, 56)

        k.group = "07 tail fin port" if s > 0 else "08 tail fin starboard"

        def rib(lead, trail, z, thick):
            if not k.fine:
                thick += 3.5
            a = tuple(p + (q - p) * 0.17 for p, q in zip(lead, trail))
            return [
                (*lead, z),
                (*a, z + 0.6 * thick),
                (*tuple(p + (q - p) * 0.7 for p, q in zip(lead, trail)), z + 0.6 * thick),
                (*trail, z),
                (*tuple(p + (q - p) * 0.7 for p, q in zip(lead, trail)), z - 0.6 * thick),
                (*a, z - 0.6 * thick),
            ]

        table = [
            rib((236, 1131), (169, 1279), 42, 19),
            rib((340, 1125), (268, 1262), 38, 17),
            rib((455, 1117), (373, 1242), 35, 10),
        ]
        g = k.hull(table, "fin", lambda j, i: "Ochre" if i in (0, 5) else RUST if i == 3 else (("Titanium", 0.4), ("Ceramic", 0.3), ("Brass", 0.3)), s, 52, 0.3, trim=(1, 2), ends=("Brass", "Titanium"))
        k.hatch(g[0, 1], (0.3, 0.2, 0.75, 0.6), "Titanium", 4.0)
        k.slots(g[1, 1], (0.2, 0.3, 0.6, 0.44), 3)
        # The pivot shows through the gap at the fin root.
        k.drum("Ink", (s * 191, 1196, 49), 11, 82, "x", 0.01, 18)
        k.lamp(g[1, 2], 0.9, 0.5)


def weapon(k, s):
    side = "port" if s > 0 else "starboard"
    k.group = "09 weapon wing " + side
    k.loft(
        "Ink",
        [
            flip(s, [(x, 690, -44), (x, 690, 4), (x, 820, 4), (x, 820, -44)])
            for x in (236, 292)
        ],
    )

    def section(y, xi, xo, zi, zo, low, y1=None):
        if not k.fine:
            xi -= 2
            low -= 2
            xo += 1
        return [
            (xi, y, zi),
            (xi + 0.52 * (xo - xi), y, zi - 0.1 * (zi - zo) + 2),
            (xo, y1 or y, zo),
            (xo, y1 or y, low + 12),
            (xo - 18, y, low),
            (xi + 8, y, low - 6),
            (xi, y, low + 14),
        ]

    rows = [
        section(462, 282, 380, -26, -46, -112),
        section(506, 281, 412, -4, -34, -116),
        section(648, 266, 475, 4, -28, -110),
        section(790, 266, 475, 2, -30, -104),
    ]
    f = k.hull(rows, "plate", lambda j, i: PALE if i < 2 else STEEL if i in (2, 6) else SMOKE, s, 58, 0.35, trim=(0, 2, 3), ends=("Titanium", "Titanium"))
    # Two mustard bars widen aft along the outer edge.
    outer = f[1, 1], f[2, 1]
    for a, b, c, d in (((0.32, 0.30), (0.62, 0.30), (0.52, 1.0), (0.26, 1.0)), ((0.68, 0.30), (1.0, 0.30), (1.0, 1.0), (0.60, 1.0))):
        k.paint("Ochre", outer[0], (a, b, c, d), 3.5, 3)
    k.band("Ochre", outer[1], (0.25, 0, 0.52, 0.9), 3.5, 2)
    k.band("Ochre", outer[1], (0.60, 0, 1.0, 0.9), 3.5, 2)
    k.band("Titanium", outer[1], (0.0, 0.9, 1.0, 1.0), 3.7)
    k.louvre(f[1, 0], (0.40, 0.42, 0.88, 0.80), 5, high=4.2)
    k.hatch(f[1, 0], (0.2, 0.08, 0.86, 0.3), "Titanium", 4.0)
    k.band("Brass", f[0, 0], (0.1, 0.1, 0.9, 0.9), 3.2)
    k.louvre(f[1, 2], (0.2, 0.3, 0.8, 0.55), 7, high=3.8)
    k.hatch(f[2, 2], (0.15, 0.2, 0.85, 0.6), "Brass", 4.0)
    k.lamp(f[2, 2], 0.5, 0.82)
    k.slots(f[0, 2], (0.2, 0.2, 0.8, 0.7), 3)
    for i in (4, 5):
        k.hatch(f[2, i], (0.25, 0.3, 0.75, 0.6), "Titanium", 4.0)
    # The aft edge carries two small vernier jets.
    if not k.fine:
        for x in (400, 440):
            k.drum("Titanium", (s * x, 795, -66), 13, 12, "y", 0, 10)
    else:
        for x in (400, 440):
            k.ring("Titanium", (s * x, 795, -66), 13, 9, 12, "y", 0.006, 24)
            k.drum("Ink", (s * x, 793, -66), 10, 8, "y", 0, 20)

    k.group = "10 turret " + side

    def block(y, x0, x1, z, low=-20):
        return [(x0, y, z - 16), (x0 + 8, y, z), (x1 - 12, y, z), (x1, y, z - 18), (x1, y, low), (x0, y, low)]

    rows = [
        block(598, 292, 346, 8),
        block(642, 261, 354, 29),
        block(796, 257, 352, 30),
        block(806, 257, 344, 24),
        block(857, 258, 320, 14, -30),
    ]
    f = k.hull(rows, "turret", lambda j, i: PALE if i in (0, 1, 2) else STEEL, s, 60, 0.15, trim=(1, 2), ends=("Titanium", "Brass"))
    k.port_ring(f[1, 1], 0.55, 0.50, 27, 5.0)
    k.louvre(f[0, 1], (0.2, 0.25, 0.8, 0.8), 6, upright=False, high=4.2)
    k.louvre(f[3, 1], (0.18, 0.15, 0.82, 0.85), 5, high=4.2)
    k.louvre(f[1, 3], (0.2, 0.2, 0.8, 0.45), 6, high=3.8)
    k.pipe("Brass", [(354, 650, 2), (362, 670, -2), (362, 770, -2), (350, 800, 0)], 5, s)
    k.pipe("Titanium", [(256, 650, 8), (250, 680, 6), (250, 790, 6), (258, 840, 0)], 5, s)

    k.group = "11 cannon " + side
    x, z = s * CANNON[0], CANNON[1]
    c = (x, 0, z)
    k.barrel(x, -4, z, 162, 3.7)
    k.lathe("Titanium", c, "y", [(146, 13), (150, 20), (158, 24), (158, 8), (146, 8)], 28, 0.006)
    shroud = ((156, 24), (185, 35), (225, 45), (262, 50), (298, 52))
    if not k.fine:
        shroud = tuple((y, radius + 1.6) for y, radius in shroud)
    k.lathe("Titanium", c, "y", [*shroud, (298, 30), (156, 14)], 36, 0.008)
    # Dark flutes sink between bright ribs along the ogive.
    for i in range(14 if k.fine else 0):
        q = tau * (i + 0.5) / 14
        a, b = cos(q), sin(q)
        for (y0, r0), (y1, r1) in zip(shroud, shroud[1:-1]):
            k.beam("Ink", (x + a * (r0 + 0.4), y0 + 3, z + b * (r0 + 0.4)), (x + a * (r1 + 0.4), y1, z + b * (r1 + 0.4)), 4.6 if y0 < 170 else 6.4, 3.2)
        q = tau * i / 14
        a, b = cos(q), sin(q)
        for (y0, r0), (y1, r1) in zip(shroud, shroud[1:]):
            k.beam("Ceramic", (x + a * r0, y0, z + b * r0), (x + a * r1, y1, z + b * r1), 3.6, 4.4)
    k.lathe("Ink", c, "y", [(294, 54), (300, 54), (300, 30), (294, 30)], 36)
    k.lathe("Vermilion", c, "y", [(300, 53.5), (312, 53.5), (312, 30), (300, 30)], 36, 0.006)
    k.lathe("Ink", c, "y", [(312, 54), (316, 54), (316, 30), (312, 30)], 36)
    rows = [oval(CANNON[0], y, z, r if k.fine else r + 2, count=12) for y, r in ((316, 52), (360, 51), (400, 47), (446, 34))]
    f = k.hull(rows, "breech", RUST, s, 44, 0.3, ends=(False, "Titanium"), trim=range(0, 12, 2) if k.fine else ())
    for i in (1, 4, 7, 10):
        k.slots(f[1, i], (0.25, 0.2, 0.75, 0.8), 2)
    k.lathe("Titanium", c, "y", [(444, 31), (452, 33), (460, 33), (464, 29)], 28, 0.008, False)
    k.drum("Ink", (x, 470, z), 25, 24, "y", 0, 24)
    if k.fine:
        for i in range(3):
            q = tau * (i + 0.25) / 3
            a, b = 28 * cos(q), 28 * sin(q)
            k.beam("Brass", (x + a, 448, z + b), (x + a, 482, z + b), 5, 5)


def belly(k):
    k.group = "12 ventral fittings"
    rows = [both([(20, y, -116), (w, y, -128), (0.6 * w, y, -136)]) for y, w in ((316, 14), (344, 24), (500, 24), (532, 14))]
    k.hull(rows, "sensor", SMOKE, size=50, busy=0.2, skip=tuple((j, 5) for j in range(3)), ends=("Titanium", "Titanium"))
    if not k.fine:
        k.drum("Titanium", (0, 350, -140), 15, 10, "z", 0, 12)
    else:
        k.drum("Titanium", (0, 350, -136), 15, 10, "z", 0.012, 24)
        k.drum("Glass", (0, 350, -141), 11, 8, "z", 0, 24)
    for s in (-1, 1):
        k.pipe("Brass", [(36, 330, -126), (40, 460, -128), (60, 640, -114), (60, 860, -110)], 6, s)
        k.pipe("Titanium", [(46, 330, -124), (50, 460, -127), (70, 640, -113), (70, 860, -109)], 6, s)
        for y in (420, 560, 720):
            k.box("Titanium", (s * 52, y, -116), (34, 8, 16), 0.01)
    if not k.fine:
        return
    floor = Face((-40, 640, -106), (40, 640, -106), (40, 860, -106), (-40, 860, -106), (0, 0, -1))
    k.louvre(floor, (0.1, 0.05, 0.9, 0.9), 12, upright=False, high=6)


# Far shells include the thickness of omitted trim. Values are span scale,
# height scale and vertical offset in metres, keyed by assembly number.
FAR_TRIM = {
    1: (1.01, 1, -.005),      # wedge
    2: (1, 1.05, 0),          # canopy
    3: (1, 1.015, .009),      # engine hips
    4: (1, 1.015, -.017),     # radiator
    6: (1.005, 1.015, -.014),
    7: (1, 1.015, -.028),
    8: (1, 1.015, -.028),
    9: (1, 1.015, 0),
    10: (1.01, 1, .015),
}


def section(group, point):
    """Loft the assembled plating and fittings together in studio metres."""
    x, y, z = point
    r = abs(x)
    side = 1 if x >= 0 else -1
    if group in (1, 2, 3, 12):
        # Keel rise, shoulder rise and crown drop along the wedge and drive hips.
        keel, flank, crown = lerp((
            (-6.5, .34, .21, .05), (-5.1, .45, .30, .09),
            (-4.4, .68, .39, .24), (-3.6, .68, .40, .25),
            (-2.2, .72, .31, .17), (-1.6, .69, .28, .20),
            (-.8, .54, .32, .22), (1.8, .62, .26, .22),
        ), y)
        rise, = lerp(((.35, keel), (1.2, flank), (1.45, .24)), r)
        drop, = lerp(((2, crown), (2.4, .38)), r)
        if group == 3:
            z += lerp(((-1.24, keel), (-.68, .28), (0, 0), (.53, -drop)), z)[0]
        else:
            z += lerp(((-1.3, rise), (0, 0), (.53, -drop)), z)[0]
        y += lerp(((-6.4, .08), (-5, 0)), y)[0]
    elif group in (4, 5):
        bottom, top = lerp(((-3, .14, -.17), (1, .17, -.22), (3.5, .22, -.30)), y)
        z += lerp(((-.5, bottom), (1, top)), z)[0]
        if group == 4:
            x *= 1.075
    elif group == 6:
        # Advance the leading edge of the dorsal blade. Keep the nozzle axis fixed.
        y -= lerp(((1.1, 0), (1.9, .42)), z)[0]
        y -= lerp(((1.1, 0), (1.5, .22 + .1 * side), (2.4, 0)), r)[0]
        z += lerp(((-.2, .16), (.38, 0), (1.05, -.29), (2.08, -.09)), z)[0]
    elif group in (7, 8):
        z -= .21
        y -= lerp(((3.2, 0), (4.5, .135)), r)[0]
    elif group == 9:
        dz, dx = lerp(((-3, .37, .20), (-2.2, .22, .19), (-.84, .045, .12), (.73, -.18, 0)), y)
        x -= side * dx
        z += dz + lerp(((3.5, 0), (4.97, .45)), r)[0]
    elif group == 11:
        lift, inset = lerp(((-8.04, 0, 0), (-6.55, .17, 0),
                            (-5.1, .44, .10), (-4.4, .45, .05), (-2.7, .48, .03)), y)
        x -= (x - side * 3.61) * inset / .6
        y += lerp(((-7, 0), (-6.3, .07 * side), (-5.5, 0)), y)[0]
        z += lift
    return x, y, z


def build(fine):
    k = ProfileForge(fine, ORIGIN, idle=True)
    nose(k)
    hips(k)
    spine(k)
    tail(k)
    belly(k)
    for sign in (-1, 1):
        weapon(k, sign)
    return k.fit(section, FAR_TRIM)

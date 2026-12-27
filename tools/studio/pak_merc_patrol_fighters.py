"""Run python -m tools.studio.pak_merc_patrol_fighters stock|build|compare|sheet [study ...].

Every hull below is a hand drafted set of CAD stations in centimetres, read off
orthographic survey drawings. No retail surface data enters the CAD builder.
The local PAK only sets the review cameras and the private comparison plates.
"""

from math import cos, sin, tau
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools.studio import library, ocf_probe as probe, ocf_starbases_b as base  # noqa: E402
from tools.studio import pak_pirate_fighters as fighters  # noqa: E402
from tools.studio.ocf_starbases_b import STEEL, DARK, FACIA, TRIM, PAINT, PRIVATE  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402

FIGHTERS = {
    "manta_fighter": "MANTA",
    "merc_piranha": "PIRANHA",
    "merc_dart": "DART",
    "merc_corvus": "CORVUS",
    "star_patrol_enforcer": "SOLPATRL",
    "hajod_fighter": "HAJOD1",
    "bora_dagger": "TERMITE",
}
GLASS, RED, WAKE = "Glass", "Vermilion", "Copper"
SHEET = "wave21f2_merc_patrol_compare.png"


def reference(entries, stem, textured=False):
    """Survey target. Camera-facing glow cards are engine effects, not hull."""
    parts = fighters.reference(entries, stem, textured)
    parts[stem]["meshes"] = [
        m
        for m in parts[stem]["meshes"]
        if not all(name.startswith(b"FGLOW") for name, *_ in m[4])
    ]
    return parts


def oval(x, y, w, h, n=16, slant=0):
    """Elliptic section, raked forward by slant centimetres from crown to sill."""
    return [
        (x + w * sin(a), y + h * cos(a), slant * (1 - cos(a)) / 2)
        for a in np.arange(n) * tau / n
    ]


def block(x, y, w, h, c=0.3):
    """Chamfered rectangle, clockwise from the upper left."""
    d = c * min(w, h)
    a, b = w - d, h - d
    return [
        (x + u, y + v)
        for u, v in [(-a, h), (a, h), (w, b), (w, -b), (a, -h), (-a, -h), (-w, -b), (-w, b)]
    ]


class Craft(Kit):
    """Centimetres, X starboard, Y up and Z ahead."""

    def __init__(self, fine):
        super().__init__(fine)
        self.rng = np.random.default_rng(2162)

    def raw(self, finish, vertices, faces, bevel=0):
        points = np.asarray(vertices, float)[:, [0, 2, 1]] * [0.01, -0.01, 0.01]
        super().raw(finish, list(map(tuple, points.tolist())), faces, bevel * 0.01)

    def hull(self, finish, rows, patches=(), sym=False, bevel=0.8, plates=0.5, sides=(-1, 1)):
        """Loft (z, outline) stations. Outline points may add a local z offset.

        sym mirrors a half outline drawn from crown to keel into one solid.
        Otherwise the outline is a complete starboard part, repeated to port.
        """
        rings = [
            np.array([(p[0], p[1], z + (p[2] if len(p) > 2 else 0)) for p in outline], float)
            for z, outline in rows
        ]
        # Rule twisted bays into strips, so raised panels sit on the same surface.
        steps = [self.strips(a, b) for a, b in zip(rings, rings[1:])]
        ruled = [
            a + (b - a) * i / n for a, b, n in zip(rings, rings[1:], steps) for i in range(n)
        ] + rings[-1:]
        if sym:
            flip = np.array([-1, 1, 1])
            whole = [
                [tuple(p) for p in r] + [tuple(p * flip) for p in r[::-1] if p[0]]
                for r in ruled
            ]
            self.loft(finish, whole, bevel)
        else:
            for s in sides:
                self.loft(finish, [[tuple(p * [s, 1, 1]) for p in r] for r in ruled], bevel)
        for patch in patches:
            self.patch(rings, *patch, sides=sides, sym=sym)
        if self.fine and plates:
            self.plating(rings, finish, plates, sides, sym, patches)

    def strips(self, a, b):
        """Enough subdivisions to hold a warped bay near its ruled surface."""
        u, v = np.roll(a, -1, 0) - a, np.roll(b, -1, 0) - b
        normal = np.cross(u + v, b - a)
        normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]
        warp = abs(((v - u) * normal).sum(1)).max() / 4
        return int(np.clip(np.ceil(warp / (1.2 if self.fine else 4)), 1, 10 if self.fine else 3))

    def patch(self, rings, finish, k, u, t, end=None, lift=1.2, sides=(-1, 1), sym=False):
        """Raised skin panel following edge k from station t[0] to t[1]."""
        end = end or u
        marks = [
            j + i / m
            for j, (a, b) in enumerate(zip(rings, rings[1:]))
            for m in [self.strips(a, b)]
            for i in range(m)
        ]
        cuts = [t[0], *(m for m in marks if t[0] + 0.005 < m < t[1] - 0.005), t[1]]
        n = len(rings[0])

        def at(j, f):
            i = min(max(int(j), 0), len(rings) - 2)
            a, b = (r[k] * (1 - f) + r[(k + 1) % n] * f for r in rings[i : i + 2])
            return a + (b - a) * (j - i)

        sections = []
        for j in cuts:
            m = (j - t[0]) / (t[1] - t[0])
            p, q = (at(j, a + (b - a) * m) for a, b in zip(u, end))
            i = min(max(j, 0.02), len(rings) - 1.02)
            normal = np.cross(at(i, 0.98) - at(i, 0.02), at(i + 0.02, 0.5) - at(i - 0.02, 0.5))
            normal /= max(np.linalg.norm(normal), 1e-9)
            centre = np.mean(rings[min(int(j), len(rings) - 2)], 0)
            if sym:
                centre[0] = 0
            if normal @ (at(i, 0.5) - centre) < 0:
                normal = -normal
            sections.append([p - normal, p + normal * lift, q + normal * lift, q - normal])
        for s in sides:
            self.loft(
                finish,
                [[tuple(p * [s, 1, 1]) for p in ring] for ring in sections],
                0.25,
            )

    def plating(self, rings, finish, density, sides, sym, patches):
        """Scatter access covers and louvres over broad skin."""
        n = len(rings[0])
        for k in range(n - bool(sym)):
            for j, (r, q) in enumerate(zip(rings, rings[1:])):
                a, b, c, d = r[k], r[(k + 1) % n], q[(k + 1) % n], q[k]
                wide = min(np.linalg.norm(b - a), np.linalg.norm(c - d))
                long = min(np.linalg.norm(d - a), np.linalg.norm(c - b))
                if wide < 26 or long < 34:
                    continue
                for _ in range(max(1, int(wide * long / 8000))):
                    if self.rng.random() > density:
                        continue
                    w = min(0.42, self.rng.uniform(10, 26) / wide)
                    h = min(0.42, self.rng.uniform(14, 48) / long)
                    u = self.rng.uniform(0.08, 0.92 - w)
                    t = j + self.rng.uniform(0.08, 0.92 - h)
                    vent = self.rng.random() < 0.3
                    # Keep liveries, glazing and trim clear.
                    if any(
                        q == k
                        and u < max(*span, *(rest[0] if rest and rest[0] else span)) + 0.03
                        and u + w > min(*span, *(rest[0] if rest and rest[0] else span)) - 0.03
                        and t < stop + 0.03
                        and t + h > start - 0.03
                        for _, q, span, (start, stop), *rest in patches
                    ):
                        continue
                    for i in range(5 if vent else 1):
                        f = t + h * i / 5
                        self.patch(
                            rings,
                            DARK if vent else finish,
                            k,
                            (u, u + w),
                            (f, f + h * (0.1 if vent else 1)),
                            None,
                            0.8,
                            sides,
                            sym,
                        )

    def pair(self, x):
        return [-1, 1] if x else [1]

    def turn(self, finish, x, y, z, r, profile, count=32):
        self.lathe(finish, (x, y, z), "z", [(a * r, b * r) for a, b in profile], count, 0, False)

    def tube(self, finish, x, y, stations, count=20):
        for s in self.pair(x):
            self.lathe(finish, (s * x, y, 0), "z", stations, count, 0, False)

    def engine(self, x, y, z, r, length=1.6, neck=0.75):
        """Open bell with a recessed burner. z marks the exhaust plane."""
        bell = [(length, neck), (0.12, 1), (0, 0.97), (0, 0.84), (0.5, 0.7), (length, neck * 0.6)]
        for s in self.pair(x):
            c = s * x
            self.lathe(STEEL, (c, y, z), "z", [(a * r, b * r) for a, b in bell], 32)
            self.turn(DARK, c, y, z, r, [(0.42, 0.74), (0.6, 0.72)])
            self.turn("Drive", c, y, z, r, [(0.36, 0.56), (0.43, 0.6)])
            if self.fine:
                self.ring(DARK, (c, y, z + 0.1 * r), r * 0.62, r * 0.52, r * 0.1, "z")
                far = r * (0.45 * neck + 0.56)
                for a in np.arange(18) * tau / 18:
                    u, v = cos(a), sin(a)
                    self.beam(
                        DARK,
                        (c + r * 0.985 * u, y + r * 0.985 * v, z + 0.18 * r),
                        (c + far * u, y + far * v, z + length * 0.55 * r),
                        r * 0.09,
                        r * 0.05,
                    )

    def gun(self, x, y, z, end, r, sleeve=2.2):
        """Stepped barrel with cooling collars and a lit bore."""
        n = end - z
        barrel = [
            (-r, r * sleeve),
            (n * 0.22, r * sleeve),
            (n * 0.27, r * 1.15),
            (n * 0.86, r),
            (n * 0.88, r * 1.5),
            (n, r * 1.35),
        ]
        for s in self.pair(x):
            self.lathe(DARK, (s * x, y, z), "z", barrel, 20, 0, False)
            self.turn("Signal", s * x, y, end, r, [(-0.1, 0.7), (0.05, 0.7)], 16)
            for i in range(4 if self.fine else 0):
                spot = (s * x, y, z + n * (0.04 + 0.045 * i))
                self.ring(STEEL, spot, r * sleeve * 1.09, r, n * 0.018, "z", count=20)

    def duct(self, corners, push, lip=6, slats=6, finish=STEEL, sides=(-1, 1)):
        """Framed intake mouth. push runs from the lip to the blanking plate."""
        c = np.array(corners, float)
        push = np.array(push, float)
        mid = c.mean(0)
        inner = c + (mid - c) * (lip / np.linalg.norm(c - mid, axis=1))[:, None]
        for s in sides:

            def ring(points):
                return [tuple(p * [s, 1, 1]) for p in points]

            self.loft(finish, [ring(v) for v in (c + push, c, inner, inner + push)], 0, True)
            self.loft(DARK, [ring(inner + push * f) for f in (0.72, 0.98)])
            for i in range(1, slats + 1 if self.fine else 0):
                f = i / (slats + 1)
                a = inner[0] * (1 - f) + inner[1] * f + push * 0.35
                b = inner[3] * (1 - f) + inner[2] * f + push * 0.35
                self.beam(TRIM, *ring([a, b]), 1.6, 5)

    def blade(self, finish, stations, patches=(), bevel=0.5, plates=0.5):
        """Span stations: x, crown, keel, leading z, trailing z, edge height."""
        rows = []
        for x, top, low, lead, trail, y in stations:
            d = (lead - trail) * 0.16
            rows.append(
                (
                    0,
                    [
                        (x, y, lead),
                        (x, top, lead - d),
                        (x, top, trail + d),
                        (x, y, trail),
                        (x, low, trail + d),
                        (x, low, lead - d),
                    ],
                )
            )
        self.hull(finish, rows, patches, bevel=bevel, plates=plates)

    def wake(self, x, y, z, end, w, h, tip, drop=0, square=False):
        """Static tapered plume. The build grades its burner texture along Z."""

        def section(s, f):
            g = 1 + (tip - 1) * f
            spot = s * x, y + drop * f, w * g, h * g
            shape = block(*spot, 0.35) if square else oval(*spot)
            return [(p[0], p[1], z + (end - z) * f) for p in shape]

        group, self.group = self.group, "Wash"
        for s in self.pair(x):
            self.loft(WAKE, [section(s, f) for f in (0, 0.25, 0.5, 0.75, 1)])
        self.group = group

    def build(self, name):
        getattr(self, name)()
        return self

    def manta_fighter(self):
        self.group = "Fuselage"
        rows = [
            (-458, [(0, -23), (2, -23), (3, -24), (3, -26), (2, -27), (0, -27)]),
            (-410, [(0, 42), (25, 40), (50, 0), (50, -28), (25, -58), (0, -58)]),
            (-300, [(0, 52), (28, 50), (76, 2), (80, -35), (45, -72), (0, -72)]),
            (-200, [(0, 65), (36, 63), (88, 15), (85, -50), (58, -83), (0, -83)]),
            (-25, [(0, 114), (40, 112), (98, 32), (88, -56), (62, -83), (0, -83)]),
            (-20, [(0, 80), (60, 79), (98, 32), (88, -56), (62, -83), (0, -83)]),
            (75, [(0, 57), (50, 56), (98, 31), (82, -56), (56, -78), (0, -78)]),
            (145, [(0, 36), (37, 35), (90, 24), (72, -55), (34, -64), (0, -64)]),
            (200, [(0, 13), (30, 12), (80, 8), (62, -53), (30, -54), (0, -54)]),
            (250, [(0, -14), (30, -15), (54, -16), (52, -50), (30, -51), (0, -51)]),
        ]
        skin = [
            (TRIM, 1, (0.12, 0.2), (1.1, 4)),
            (DARK, 1, (0.45, 0.85), (2.2, 2.9)),
            (PAINT, 0, (0.1, 0.8), (2.1, 3.9)),
            (FACIA, 1, (0.25, 0.9), (5.2, 6.8)),
            (DARK, 0, (0.2, 0.9), (7.5, 7.7)),
        ]
        self.hull(STEEL, rows, skin, sym=True)
        self.group = "Flight deck"
        rows = [
            (-24, [(0, 94), (24, 91), (46, 76), (0, 75)]),
            (30, [(0, 92), (24, 88), (44, 66), (0, 65)]),
            (76, [(0, 80), (22, 74), (40, 54), (0, 53)]),
            (124, [(0, 46), (14, 44), (24, 40), (0, 39)]),
        ]
        skin = [(DARK, 0, (0, 0.07), (0, 3)), (DARK, 1, (-0.04, 0.06), (0, 3))]
        skin += [(DARK, k, (0, 1), (j - 0.05, j + 0.05)) for j in (1, 2) for k in (0, 1)]
        self.hull(GLASS, rows, skin, sym=True, plates=0)
        self.group = "Forked wing"
        rows = [
            (-286, [(60, 15), (90, 14), (126, 8), (126, -35), (60, -38)]),
            (-216, [(60, 20), (180, 8), (288, -18), (288, -38), (60, -50)]),
            (-170, [(60, 24), (200, 8), (325, -20), (325, -50), (60, -55)]),
            (60, [(60, 28), (200, 12), (322, -22), (322, -55), (60, -55)]),
            (140, [(60, 25), (200, 6), (318, -24), (312, -55), (60, -55)]),
            (225, [(62, 8), (200, 3), (302, -24), (298, -53), (60, -53)]),
            (262, [(54, -6), (170, 2), (292, -24), (288, -50), (54, -52)]),
            (360, [(88, -4), (150, -2), (262, -26), (258, -45), (90, -47)]),
            (500, [(94, -12), (150, -11), (224, -28), (221, -38), (95, -41)]),
            (675, [(98, -24), (140, -24), (179, -32), (177, -35), (97, -35)]),
            (718, [(97, -26), (100, -26), (103, -28), (103, -31), (97, -31)]),
        ]
        skin = [
            (PAINT, 1, (0.08, 0.72), (3.1, 6.9), (0.15, 0.62)),
            (PAINT, 0, (0.3, 0.95), (3.4, 5.9)),
            (DARK, 0, (0.45, 1), (7.5, 8.6)),
            (DARK, 1, (0, 0.35), (7.5, 8.6)),
            (TRIM, 1, (0.8, 0.88), (3.1, 8.9)),
            (DARK, 0, (0.3, 1), (8.75, 8.85)),
            (DARK, 1, (0, 0.3), (8.75, 8.85)),
        ]
        self.hull(FACIA, rows, skin)
        for s in [-1, 1]:
            for i in range(9 if self.fine else 0):
                x, y = s * (140 + i * 13), 20 - i * 1.6
                self.beam(STEEL, (x, y, 88 - abs(i - 4) * 2), (x, y + 1, 25 - i * 9), 4, 3)
        self.group = "Nacelles"
        rows = [
            (
                0,
                [
                    (122, 52, -380),
                    (278, 22, -345),
                    (286, -28, -300),
                    (278, -75, -345),
                    (120, -77, -380),
                    (106, -28, -300),
                ],
            ),
            (-200, [(118, 66), (292, 30), (292, -28), (285, -88), (105, -88), (100, -28)]),
            (
                0,
                [
                    (118, 73, -70),
                    (296, 33, -112),
                    (290, -28, -90),
                    (283, -97, -130),
                    (102, -95, -130),
                    (100, -28, -60),
                ],
            ),
            (
                0,
                [
                    (119, 56, -20),
                    (290, 23, -108),
                    (287, -28, -80),
                    (281, -90, -100),
                    (106, -88, -60),
                    (108, -28, -10),
                ],
            ),
        ]
        skin = [
            (STEEL, 0, (0.3, 0.66), (0.1, 1.9), (0.06, 0.94)),
            (TRIM, 0, (0.88, 0.94), (0.05, 1)),
            (STEEL, 3, (0.3, 0.66), (0.1, 1.9), (0.06, 0.94)),
        ]
        self.hull(PAINT, rows, skin)
        for corners in [
            [(118, 55, 22), (290, 22, -87), (289, -10, -45), (118, 18, 68)],
            [(105, -92, 15), (282, -94, -62), (285, -54, -20), (105, -54, 70)],
        ]:
            self.duct(corners, (0, 0, -55), 9)
        self.engine(202, -14, -437, 43, 2.2, 1)
        self.group = "Outrigger pods"
        rows = [
            (-213, [(290, -20), (296, -20), (300, -24), (300, -35), (290, -38)]),
            (-172, [(300, -20), (362, 8), (378, 0), (378, -54), (290, -55)]),
            (-100, [(300, -21), (362, 7), (428, -10), (430, -65), (290, -55)]),
            (-20, [(300, -22), (360, 6), (472, -22), (484, -82), (290, -56)]),
            (
                0,
                [
                    (325, -24, 85),
                    (358, 5, 62),
                    (472, -22, 112),
                    (486, -82, 136),
                    (322, -56, 86),
                ],
            ),
        ]
        skin = [
            (PAINT, 1, (0.1, 0.55), (1.2, 3.8)),
            (TRIM, 1, (0.66, 0.74), (1.2, 3.9)),
            (DARK, 2, (0.2, 0.7), (3.2, 3.8)),
        ]
        self.hull(STEEL, rows, skin)
        for x, y in [(383, -31), (445, -44)]:
            self.gun(x, y, 100, 277, 5, 2.8)

    def merc_piranha(self):
        self.group = "Lance"
        rows = [
            (-60, [(0, 64), (35, 62), (66, 22), (66, -10), (36, -45), (0, -70)]),
            (205, [(0, 64), (33, 62), (66, 22), (66, -8), (34, -42), (0, -46)]),
            (350, [(0, 48), (24, 46), (52, 5), (52, -10), (26, -46), (0, -47)]),
            (490, [(0, 18), (12, 17), (33, -20), (30, -30), (16, -47), (0, -48)]),
            (612, [(0, -25), (8, -26), (14, -36), (13, -42), (8, -47), (0, -48)]),
            (636, [(0, -40), (2, -40), (3, -41), (3, -43), (2, -44), (0, -44)]),
        ]
        skin = [
            (PAINT, 1, (0.08, 0.92), (0.1, 2.9)),
            (FACIA, 0, (0.2, 0.7), (1.2, 3.8)),
            (DARK, 1, (0.3, 0.6), (3.2, 3.8)),
            (RED, 1, (0.1, 0.9), (2.94, 3.02)),
        ]
        self.hull(STEEL, rows, skin, sym=True)
        rows = [
            (212, [(45, 25), (60, 25), (98, 8), (98, -30), (45, -42)]),
            (380, [(36, -2), (42, -6), (50, -14), (48, -38), (24, -43)]),
            (462, [(24, -37), (27, -38), (29, -40), (28, -42), (24, -43)]),
        ]
        skin = [(STEEL, 2, (0.15, 0.85), (0.06, 0.9)), (RED, 1, (0.3, 0.5), (0.05, 1))]
        self.hull(FACIA, rows, skin, plates=0)
        self.group = "Flight deck"
        rows = [
            (0, [(0, 99), (9, 98), (22, 62), (0, 60)]),
            (45, [(0, 104), (8, 103), (23, 64), (0, 60)]),
            (90, [(0, 92), (7, 91), (20, 62), (0, 58)]),
            (142, [(0, 64), (3, 63), (5, 60), (0, 58)]),
        ]
        skin = [(DARK, 1, (-0.05, 0.08), (0, 3))]
        skin += [(DARK, k, (0, 1), (j - 0.06, j + 0.06)) for j in (1, 2) for k in (0, 1)]
        self.hull(GLASS, rows, skin, sym=True, plates=0)
        self.group = "Dorsal mantle"
        rows = [
            (-208, [(0, 91), (10, 90), (40, 80), (60, 55), (60, 0), (0, 0)]),
            (-128, [(0, 114), (14, 112), (34, 96), (60, 50), (60, 0), (0, 0)]),
            (6, [(0, 121), (10, 120), (24, 96), (48, 42), (48, 0), (0, 0)]),
        ]
        skin = [
            (TRIM, 0, (0.75, 1), (0.1, 1.94)),
            (STEEL, 1, (0.15, 0.85), (1.1, 1.9)),
            (DARK, 2, (0.1, 0.5), (1.5, 1.56)),
            (DARK, 2, (0.1, 0.5), (1.65, 1.71)),
        ]
        self.hull(PAINT, rows, skin, sym=True)
        rows = [
            (-346, [(0, 36), (68, 34), (74, 12), (74, -10), (68, -22), (0, -34)]),
            (-275, [(0, 78), (42, 76), (64, 50), (80, 10), (80, -30), (0, -55)]),
            (-207, [(0, 111), (12, 110), (58, 92), (86, 55), (86, -45), (0, -70)]),
            (-130, [(0, 90), (12, 88), (50, 80), (90, 54), (90, -50), (0, -76)]),
        ]
        skin = [
            (PAINT, 1, (0.1, 0.9), (0.1, 0.9)),
            (FACIA, 1, (0.1, 0.8), (1.1, 1.9)),
            (FACIA, 2, (0.1, 0.9), (1.15, 2.9)),
        ]
        self.hull(STEEL, rows, skin, sym=True)
        for i in range(8 if self.fine else 0):
            y, z = 40 + i * 5.2, -343 + i * 9
            self.beam(DARK, (-48, y - 2, z), (48, y - 2, z), 5, 4)
        rows = [
            (-372, [(0, 0), (12, 0), (20, -2), (18, -12), (0, -14)]),
            (-346, [(0, 10), (66, 8), (74, 0), (70, -22), (0, -35)]),
            (-130, [(0, 58), (88, 56), (100, 25), (92, -50), (0, -73)]),
            (0, [(0, 56), (92, 55), (100, 30), (92, -50), (0, -77)]),
            (36, [(0, 12), (90, 8), (100, 2), (92, -26), (0, -60)]),
            (88, [(0, -36), (4, -36), (6, -40), (4, -46), (0, -48)]),
        ]
        skin = [(STEEL, 1, (0.1, 0.9), (2.1, 2.9)), (DARK, 3, (0.45, 0.9), (1.1, 1.7))]
        self.hull(PAINT, rows, skin, sym=True)
        self.group = "Engine pods"
        rows = [
            (-337, [(88, 38), (110, 42), (150, 10), (152, -8), (140, -22), (90, -22)]),
            (-128, [(94, 52), (108, 71), (198, 12), (198, -26), (188, -50), (108, -58)]),
            (-32, [(96, 48), (113, 52), (214, 6), (208, -26), (188, -48), (106, -52)]),
            (-8, [(98, 30), (113, 40), (200, 4), (200, -22), (186, -44), (100, -48)]),
        ]
        skin = [
            (RED, 1, (0.22, 0.68), (0.04, 2)),
            (TRIM, 1, (0.43, 0.47), (0.35, 0.8), None, 2),
            (TRIM, 1, (0.43, 0.47), (1.1, 1.5), None, 2),
            (RED, 4, (0.15, 0.85), (0.1, 2.6)),
        ]
        self.hull(PAINT, rows, skin)
        corners = [(112, 47, -14), (213, 5, -14), (184, -24, 33), (99, -24, 33)]
        self.duct(corners, (0, 0, -42), 10, 5, PAINT)
        rows = [
            (-10, [(100, -22), (185, -22), (205, -26), (188, -48), (104, -52)]),
            (34, [(99, -23), (150, -23), (184, -23), (180, -44), (100, -48)]),
        ]
        self.hull(STEEL, rows)
        self.engine(110, -7, -395, 37, 1.9, 0.92)
        self.group = "Gull wings"
        rows = [
            (150, 14, 0, -225, -345, 7),
            (208, 8, -30, -18, -384, -16),
            (240, -9, -42, 362, -380, -22),
            (280, -34, -64, 325, -373, -54),
            (340, -73, -99, 90, -361, -90),
            (378, -98, -113, -38, -312, -108),
        ]
        skin = [
            (STEEL, 1, (0.02, 0.98), (2.05, 2.24)),
            (STEEL, 1, (0.02, 0.98), (4.5, 4.95)),
            (STEEL, 1, (0.86, 0.98), (1.2, 4.5)),
            (DARK, 1, (0.3, 0.8), (2.5, 2.56)),
            (DARK, 1, (0.3, 0.8), (2.7, 2.76)),
            (DARK, 1, (0.4, 0.8), (3.3, 3.37)),
            (RED, 1, (0.02, 0.14), (3, 4.5)),
            (FACIA, 1, (0.4, 0.72), (3.5, 4.2)),
        ]
        self.blade(PAINT, rows, skin)
        rows = [
            (374, -96, -112, -34, -322, -106),
            (384, -120, -132, -44, -318, -128),
            (398, -175, -177, -88, -285, -176),
        ]
        self.blade(FACIA, rows, [(RED, 1, (0.1, 0.9), (1.35, 1.5))])
        self.group = "Lance guns"
        rows = [
            (-45, block(265, -58, 20, 6)),
            (40, block(265, -64, 24, 17)),
            (170, block(265, -70, 12, 13)),
        ]
        self.hull(DARK, rows, plates=0)
        for i in range(3):
            rows = [
                (75 + i * 32, block(265, -66, 23 - 3 * i, 18.5 - i)),
                (86 + i * 32, block(265, -66, 22 - 3 * i, 18 - i)),
            ]
            self.hull(TRIM, rows, plates=0)
        self.tube(STEEL, 265, -72, [(160, 5), (385, 5), (396, 11), (424, 7)])
        self.tube("Signal", 265, -72, [(422, 5), (425, 4)], 12)

    def merc_dart(self):
        self.group = "Gondola"
        rows = [
            (-196, [(0, 72), (20, 71), (30, 58), (37, 50), (34, 48), (18, 47), (0, 47)]),
            (-56, [(0, 72), (20, 71), (40, 56), (50, 40), (46, 27), (25, 25), (0, 25)]),
            (0, [(0, 72), (20, 71), (46, 48), (58, 25), (55, 18), (30, 16), (0, 16)]),
            (44, [(0, 73), (20, 71), (50, 42), (80, 10), (78, 0), (50, -3), (0, -3)]),
            (60, [(0, 69), (22, 65), (50, 40), (118, -18), (126, -40), (95, -55), (0, -55)]),
            (82, [(0, 62), (24, 57), (46, 35), (124, -38), (140, -68), (112, -90), (0, -92)]),
            (150, [(0, 43), (26, 38), (50, 14), (108, -45), (122, -82), (38, -103), (0, -104)]),
            (255, [(0, 21), (24, 15), (49, -20), (86, -62), (91, -92), (32, -114), (0, -115)]),
            (322, [(0, 0), (20, -4), (42, -32), (64, -72), (62, -99), (28, -107), (0, -107)]),
            (362, [(0, -33), (18, -34), (30, -46), (50, -74), (46, -98), (22, -101), (0, -101)]),
            (394, [(0, -66), (18, -67), (24, -69), (27, -74), (24, -80), (12, -83), (0, -83)]),
        ]
        skin = [
            (GLASS, 0, (0.0, 0.86), (6.1, 6.95)),
            (GLASS, 0, (0.0, 0.86), (7.06, 8.92)),
            (GLASS, 1, (0.12, 0.88), (6.08, 6.95)),
            (GLASS, 1, (0.12, 0.88), (7.06, 8.7), (0.2, 0.8)),
            (PAINT, 2, (0.55, 0.98), (4.1, 5.9)),
            (PAINT, 3, (0.04, 0.96), (4.1, 5.9)),
            (PAINT, 2, (0.18, 0.96), (7.1, 9.9)),
            (PAINT, 3, (0.04, 0.96), (7.1, 9.9)),
            (DARK, 2, (0.12, 0.16), (4.6, 7)),
            (FACIA, 2, (0.2, 0.9), (6.1, 6.9)),
            (PAINT, 0, (0, 0.95), (9.1, 9.9)),
            (DARK, 4, (0.05, 0.95), (6.4, 8.9)),
            (FACIA, 0, (0, 0.95), (5.2, 5.95)),
        ]
        self.hull(STEEL, rows, skin, sym=True)
        self.group = "Backbone"
        rows = [
            (-346, [(0, 22), (2, 21), (3, 18), (3, 14), (0, 12)]),
            (-290, [(0, 76), (10, 74), (14, 60), (20, 18), (0, 8)]),
            (-226, [(0, 82), (10, 81), (20, 68), (30, 22), (0, 4)]),
            (-212, [(0, 84), (10, 83), (20, 70), (36, 47), (0, 20)]),
            (-190, [(0, 87), (10, 86), (20, 71), (36, 50), (0, 49)]),
            (8, [(0, 100), (10, 100), (19, 74), (18, 68), (0, 68)]),
            (56, [(0, 73), (12, 73), (19, 71), (18, 66), (0, 66)]),
        ]
        skin = [(DARK, 0, (0.3, 0.9), (4.1, 4.9)), (STEEL, 1, (0.2, 0.5), (4.05, 4.95))]
        self.hull(PAINT, rows, skin, sym=True)
        rows = [
            (-196, [(34, 54), (52, 46), (95, 28), (102, 22), (60, 20), (34, 32)]),
            (-172, [(34, 58), (55, 45), (103, 28), (117, 13), (95, 13), (34, 28)]),
            (-102, [(36, 60), (60, 44), (100, 28), (102, 14), (92, 14), (36, 25)]),
            (-57, [(43, 52), (46, 50), (50, 44), (50, 34), (47, 28), (43, 27)]),
        ]
        skin = [
            (DARK, 1, (0.1, 0.2), (0.2, 1.9)),
            (PAINT, 1, (0.55, 0.9), (1, 1.9)),
            (DARK, 2, (0.2, 0.8), (1.1, 1.8)),
        ]
        self.hull(FACIA, rows, skin)
        self.group = "Ruddervators"
        rows = []
        for lead, trail, w in [
            ((7, 84, -190), (12, 72, -287), 8),
            ((69, 131, -249), (81, 123, -323), 6),
            ((125, 173, -311), (140, 169, -360), 2.5),
        ]:
            a, b = np.array(lead, float), np.array(trail, float)
            n = np.array([-0.6, 0.8, 0]) * w
            p, q = a * 0.7 + b * 0.3, a * 0.2 + b * 0.8
            rows.append((0, [a, p + n, q + n, b, q - n, p - n]))
        skin = [
            (PAINT, 1, (0.05, 0.95), (1.45, 1.9)),
            (DARK, 1, (0.05, 0.95), (0.05, 0.5)),
            (STEEL, 1, (0.72, 0.78), (0.5, 1.4)),
            (TRIM, 1, (0.05, 0.95), (1.4, 1.45)),
        ]
        self.hull(FACIA, rows, skin, bevel=0.4)
        self.group = "Thruster raft"
        rows = [
            (-386, [(0, 0), (40, 0), (138, -14), (140, -30), (132, -46), (40, -58), (0, -58)]),
            (-372, [(0, 13), (40, 11), (140, -8), (142, -30), (136, -49), (40, -66), (0, -66)]),
            (-346, [(0, 21), (40, 14), (142, -3), (144, -30), (138, -50), (40, -66), (0, -66)]),
            (-264, [(0, 13), (50, 8), (142, -3), (144, -30), (138, -48), (45, -66), (0, -66)]),
            (-218, [(0, 8), (60, 4), (136, -8), (142, -28), (130, -45), (45, -66), (0, -66)]),
            (-196, [(0, 5), (50, 0), (90, -12), (104, -32), (92, -48), (42, -66), (0, -66)]),
            (-140, [(0, -20), (30, -24), (45, -32), (55, -40), (52, -52), (40, -66), (0, -66)]),
            (-78, [(0, -44), (20, -45), (32, -47), (36, -50), (34, -54), (20, -65), (0, -65)]),
        ]
        skin = [
            (PAINT, 1, (0.04, 0.3), (2.05, 3.9)),
            (PAINT, 0, (0.1, 0.95), (6.05, 6.9)),
            (PAINT, 5, (0.1, 0.9), (4.2, 6.9)),
            (DARK, 0, (0.1, 0.9), (2.1, 2.85)),
            (PAINT, 1, (0.1, 0.9), (4.1, 4.9)),
            (DARK, 1, (0.35, 0.38), (2.1, 3.9)),
        ]
        self.hull(STEEL, rows, skin, sym=True)
        rows = [
            (-386, [(136, -10), (142, -11), (164, -38), (162, -42), (136, -46)]),
            (-372, [(138, -4), (148, -5), (172, -38), (170, -42), (138, -49)]),
            (-265, [(138, -2), (150, -3), (173, -39), (170, -42), (138, -49)]),
        ]
        skin = [(STEEL, 1, (0.35, 0.65), (0.1, 1.9)), (DARK, 1, (0.1, 0.9), (1.5, 1.54))]
        self.hull(PAINT, rows, skin)
        rows = [
            (-413, [(0, -5), (39, -6), (96, -27), (41, -52), (0, -52)]),
            (-376, [(0, 2), (42, 1), (106, -27), (42, -54), (0, -54)]),
        ]
        self.hull(DARK, rows, sym=True, plates=0)
        for x in [21, 62]:
            y = 23 - x * 0.17
            corners = [
                (x + u, -27.5 + v, -417) for u, v in [(-19, y), (19, y), (19, -y), (-19, -y)]
            ]
            self.duct(corners, (0, 0, 36), 5, 0)
            for s in [-1, 1]:
                self.box("Drive", (s * x, -27.5, -398), (26, 22, 5))
        self.group = "Cannon"
        rows = [
            (155, [(0, -98), (15, -98), (20, -100), (18, -104), (0, -104)]),
            (177, [(0, -98), (22, -98), (24, -110), (15, -142), (0, -143)]),
            (262, [(0, -108), (17, -108), (17, -115), (10, -145), (0, -146)]),
            (276, [(0, -108), (15, -108), (15, -112), (11, -118), (0, -118)]),
        ]
        self.hull(PAINT, rows, [(DARK, 2, (0.2, 0.8), (1.2, 1.8))], sym=True, plates=0)
        self.tube(STEEL, 0, -128, [(255, 4), (372, 3.6), (388, 7), (416, 3)])
        self.tube(STEEL, 155, -34, [(-268, 4), (-198, 3.6), (-184, 7), (-155, 3)])
        self.tube(DARK, 155, -34, [(-268, 8), (-258, 7)])
        self.tube("Signal", 155, -34, [(-157, 2.4), (-154, 2)], 12)
        self.tube("Signal", 0, -128, [(414, 2.4), (417, 2)], 12)

    def merc_corvus(self):
        self.group = "Prow"
        rows = [
            (-100, [(0, 78), (90, 76), (140, 68), (150, 0), (130, -76), (70, -92), (0, -94)]),
            (200, [(0, 70), (50, 70), (108, 52), (128, 0), (118, -72), (60, -80), (0, -83)]),
            (380, [(0, 64), (45, 62), (90, 42), (114, 0), (98, -74), (52, -92), (0, -97)]),
            (478, [(0, 80), (30, 72), (74, 28), (102, -30), (86, -84), (45, -106), (0, -111)]),
            (590, [(0, 64), (24, 58), (58, 12), (90, -45), (78, -94), (42, -116), (0, -122)]),
            (680, [(0, 28), (18, 23), (48, -18), (78, -66), (68, -106), (36, -126), (0, -131)]),
            (770, [(0, -10), (14, -14), (38, -50), (67, -88), (58, -112), (28, -129), (0, -131)]),
            (880, [(0, -62), (8, -64), (20, -84), (36, -100), (30, -118), (14, -127), (0, -129)]),
            (985, [(0, -111), (2, -111), (3, -112), (4, -113), (3, -115), (2, -116), (0, -116)]),
        ]
        skin = [
            (GLASS, 0, (0.12, 0.92), (4.15, 5.9)),
            (GLASS, 0, (0.12, 0.9), (6.02, 7.1)),
            (GLASS, 1, (0.08, 0.5), (4.5, 6.9), (0.1, 0.62)),
            (TRIM, 0, (0, 0.06), (4.1, 7.1)),
            (FACIA, 2, (0.08, 0.55), (1.1, 5.95), (0.1, 0.7)),
            (STEEL, 3, (0.1, 0.9), (3.2, 5.6)),
            (DARK, 1, (0.55, 0.6), (3.2, 5.9)),
        ]
        self.hull(PAINT, rows, skin, sym=True)
        self.group = "Lifting body"
        rows = [
            (
                0,
                [
                    (62, 42, -482),
                    (142, 27, -536),
                    (252, 26, -536),
                    (266, 0, -536),
                    (258, -38, -536),
                    (70, -50, -490),
                ],
            ),
            (-460, [(60, 66), (142, 52), (262, 30), (340, 8), (262, -42), (60, -62)]),
            (-352, [(60, 86), (145, 66), (268, 36), (340, 8), (260, -50), (60, -74)]),
            (-300, [(60, 94), (145, 70), (252, 38), (302, 10), (252, -54), (60, -82)]),
            (-60, [(60, 112), (145, 77), (268, 38), (316, -8), (290, -54), (60, -92)]),
            (-5, [(60, 98), (145, 75), (276, 36), (336, -8), (290, -54), (60, -92)]),
            (245, [(100, 54), (180, 42), (272, 18), (302, -20), (240, -64), (100, -80)]),
            (380, [(112, 34), (172, 16), (238, -4), (264, -30), (222, -65), (112, -77)]),
            (540, [(118, -26), (152, -13), (204, -20), (217, -42), (205, -65), (118, -73)]),
            (662, [(136, -66), (138, -66), (141, -67), (142, -69), (140, -72), (136, -72)]),
        ]
        skin = [
            (FACIA, 1, (0.03, 0.97), (6.25, 8.85), (0.05, 0.95)),
            (FACIA, 2, (0.05, 0.95), (6.02, 8.8)),
            (FACIA, 0, (0.1, 0.95), (7.02, 8.8)),
            (DARK, 1, (0.2, 0.95), (7.52, 8.12), (0.15, 0.9), 2),
            (TRIM, 0, (0.25, 0.42), (4.1, 6.9)),
            (STEEL, 1, (0.36, 0.72), (2.2, 3.4)),
            (STEEL, 1, (0.18, 0.95), (1.2, 1.7), (0.3, 0.95)),
            (TRIM, 1, (0.5, 0.52), (3.5, 5.9)),
            (TRIM, 1, (0.86, 0.88), (4.1, 5.9)),
            (DARK, 4, (0.1, 0.6), (5.4, 5.9)),
        ]
        self.hull(PAINT, rows, skin)
        for x in [172, 228]:
            corners = [(x + u, v, -537) for u, v in [(-27, 22), (27, 22), (27, -34), (-27, -34)]]
            self.duct(corners, (0, 0, 30), 6, 0)
            for s in [-1, 1]:
                self.box("Drive", (s * x, -6, -520), (38, 34, 6))
        self.group = "Cowl"
        rows = [
            (-478, [(0, 58), (50, 56), (118, 44), (110, 38), (0, 38)]),
            (-300, [(0, 93), (62, 90), (132, 71), (110, 60), (0, 60)]),
            (-120, [(0, 118), (72, 109), (146, 76), (110, 62), (0, 62)]),
            (0, [(0, 118), (66, 111), (94, 80), (60, 76), (0, 78)]),
            (100, [(0, 118), (44, 114), (62, 98), (40, 92), (0, 92)]),
            (190, [(0, 116), (14, 115), (22, 112), (14, 108), (0, 107)]),
        ]
        skin = [
            (DARK, 0, (0, 0.72), (0.04, 1.95), (0, 0.5)),
            (TRIM, 1, (0.78, 0.92), (1.9, 3.1)),
        ]
        self.hull(PAINT, rows, skin, sym=True)
        for i in range(12):
            z = -462 + i * 28
            y, w = np.interp(z, [-478, -300, -120], [58, 93, 118]), 36 - i * 0.7
            self.beam(FACIA, (-w, y - 1, z), (w, y - 1, z), 15, 6, 1)
        self.group = "Main battery"
        self.tube(TRIM, 0, 72, [(90, 24), (285, 23), (292, 17), (452, 15), (462, 9)], 24)
        self.tube(DARK, 0, 72, [(280, 25), (287, 25)])
        rows = [
            (60, block(52, 70, 25, 5)),
            (400, block(48, 65, 18, 4)),
            (445, block(33, 69, 8, 4)),
        ]
        self.hull(DARK, rows, plates=0)
        for s in [-1, 1]:
            for i in range(11 if self.fine else 0):
                z = 110 + i * 26
                self.beam(STEEL, (s * 28, 77, z), (s * 72, 74, z), 5, 4)
        self.group = "Keel pack"
        rows = [
            (-455, [(0, -40), (62, -42), (70, -55), (50, -78), (0, -80)]),
            (-360, [(0, -50), (70, -60), (74, -76), (56, -101), (0, -103)]),
            (-150, [(0, -60), (115, -72), (112, -84), (72, -115), (0, -117)]),
            (62, [(0, -70), (115, -74), (112, -84), (72, -116), (0, -118)]),
            (88, [(0, -72), (60, -74), (62, -76), (48, -80), (0, -82)]),
        ]
        skin = [(DARK, 2, (0.1, 0.8), (1.2, 1.6)), (PAINT, 3, (0.2, 0.7), (1.1, 2.9))]
        self.hull(STEEL, rows, skin, sym=True)
        self.group = "Bridges"
        rows = [
            (296, 20, -40, -8, -476, 6),
            (338, 20, -44, -16, -478, 6),
            (425, 17, -86, -122, -472, 0),
            (478, 17, -87, -124, -456, 0),
            (535, 6, -46, -140, -430, 0),
        ]
        skin = [
            (STEEL, 1, (0.02, 0.98), (1.9, 2)),
            (PAINT, 1, (0.02, 0.98), (2.4, 3)),
            (DARK, 1, (0.3, 0.5), (1.3, 1.6)),
            (STEEL, 4, (0.05, 0.9), (1.2, 2.9)),
        ]
        self.blade(FACIA, rows, skin)
        self.gun(196, -52, 500, 575, 5, 1.6)
        self.group = "Outer blades"
        rows = [
            (481, 17, -9, 357, -366, 4),
            (570, 17, -8, 268, -366, 4),
            (662, 16, -6, 178, -364, 4),
            (700, 15, -5, 95, -358, 4),
            (767, 11, -1, -55, -302, 4),
            (791, 6, 3, -150, -285, 4.5),
        ]
        skin = [
            (TRIM, 1, (0.03, 0.97), (3.9, 4)),
            (DARK, 1, (0.4, 0.42), (0.2, 3.8)),
            (FACIA, 1, (0.02, 0.1), (0.2, 3.8)),
            (STEEL, 1, (0.55, 0.8), (2.6, 3.6)),
        ]
        self.blade(PAINT, rows, skin)
        self.group = "Turbines"
        n = 24 if self.fine else 16
        rows = [
            (-492, oval(587, 18, 92, 66, n)),
            (-478, oval(587, 18, 100, 73, n)),
            (-430, oval(587, 18, 101, 73, n)),
            (-220, oval(587, 18, 90, 73, n)),
            (-80, oval(587, 18, 70, 72, n)),
        ]
        skin = [
            (PAINT, k, (0, 1), t)
            for k in range(n)
            for t in [(1.02, 2.7), (2.85, 3.05)]
            if k % (n // 2) not in (0, n // 4) or t[0] > 2
        ]
        self.hull(FACIA, rows, skin, plates=0.12)
        # Hollow raked inlet with its fan face set well back.
        inlet = [
            (-81, 18, 69, 71, 0),
            (-60, 20, 52, 58, 70),
            (-46, 20, 32, 52, 76),
            (-46, 20, 26, 45, 76),
            (-76, 20, 34, 48, 4),
        ]
        for s in [-1, 1]:
            mouth = [
                [(s * a, b, z + c) for a, b, c in oval(587, y, w, h, n, rake)]
                for z, y, w, h, rake in inlet
            ]
            self.loft(FACIA, mouth, 0, True)
            self.turn(DARK, s * 587, 20, -79, 50, [(0, 1), (0.04, 1)])
        for s in [-1, 1]:
            x = s * 587
            lip = [(6, 74), (-2, 74), (-2, 62), (6, 60)]
            self.lathe(TRIM, (x, 18, -492), "z", lip, 32, 0, True, 0.77)
            self.turn(DARK, x, 18, -492, 47, [(-0.12, 1), (0.1, 1)])
            self.turn("Drive", x, 18, -492, 47, [(-0.2, 0.72), (-0.1, 0.78)])
            for i in range(12 if self.fine else 0):
                u, v = cos(i * tau / 12), sin(i * tau / 12)
                self.beam(
                    STEEL, (x + 12 * u, 18 + 12 * v, -500), (x + 50 * u, 18 + 46 * v, -497), 5, 3
                )

    def star_patrol_enforcer(self):
        self.group = "Command sphere"
        rows = [
            (40, [(0, 111), (64, 96), (132, 46), (132, -52), (92, -74), (34, -108), (0, -110)]),
            (80, [(0, 107), (60, 93), (131, 46), (131, -52), (92, -74), (30, -110), (0, -113)]),
            (120, [(0, 90), (54, 78), (127, 38), (128, -50), (88, -74), (22, -114), (0, -118)]),
            (140, [(0, 77), (42, 62), (100, 20), (106, -46), (70, -82), (14, -117), (0, -121)]),
            (162, [(0, 6), (40, 2), (64, -14), (66, -56), (42, -92), (10, -118), (0, -122)]),
            (174, [(0, -40), (8, -42), (18, -58), (18, -78), (12, -102), (5, -118), (0, -120)]),
        ]
        skin = [
            (GLASS, 0, (0, 0.86), (3.08, 3.92)),
            (TRIM, 0, (0, 1), (2.9, 3.04)),
            (TRIM, 0, (0, 1), (3.94, 4.06)),
            (TRIM, 0, (0.88, 1.02), (3, 4)),
            (TRIM, 0, (0, 0.1), (0.1, 2.9)),
            (DARK, 1, (0.02, 0.06), (0, 3)),
            (DARK, 2, (0.48, 0.52), (0, 4)),
            (GLASS, 1, (0.12, 0.9), (2.08, 2.92)),
            (GLASS, 1, (0.12, 0.9), (1.08, 1.92)),
        ]
        skin += [(DARK, k, (0.02, 0.98), (1.97, 2.03)) for k in range(1, 5)]
        self.hull(STEEL, rows, skin, sym=True, plates=0)
        rows = [
            (-131, [(0, 38), (30, 38), (57, 37), (57, -20), (56, -74), (30, -74), (0, -74)]),
            (-72, [(0, 98), (58, 97), (122, 45), (122, -48), (62, -84), (30, -90), (0, -90)]),
            (-25, [(0, 113), (85, 97), (132, 45), (132, -70), (102, -112), (56, -138), (0, -138)]),
            (0, [(0, 119), (84, 98), (140, 46), (141, -70), (108, -123), (57, -145), (0, -145)]),
            (62, [(0, 112), (78, 97), (140, 45), (142, -70), (107, -123), (57, -145), (0, -145)]),
            (108, [(0, 40), (50, 40), (115, 30), (124, -62), (106, -120), (57, -130), (0, -130)]),
        ]
        skin = [
            (PAINT, 0, (0.3, 0.98), (1.1, 3.9)),
            (PAINT, 2, (0.4, 0.55), (1.1, 4)),
            (DARK, 0, (0, 0.55), (0.15, 0.4)),
            (PAINT, 5, (0.2, 0.95), (2.1, 3.9)),
            (STEEL, 1, (0.2, 0.8), (1.1, 1.9)),
        ]
        self.hull(FACIA, rows, skin, sym=True)
        plate = [(0, 34), (30, 34), (42, 18), (12, -40), (0, -46)]
        self.hull(DARK, [(-137, plate), (-128, plate)], sym=True, plates=0)
        for x, y in [(24, 18), (-24, 18), (0, -26)]:
            self.ring(STEEL, (x, y, -137), 14, 9, 5, "z", count=20)
        self.group = "Roll bar"
        for s in [-1, 1]:
            self.beam(STEEL, (s * 48, 66, -92), (s * 39, 116, -138), 9, 11, 1)
            self.beam(DARK, (s * 52, 74, -99), (s * 44, 108, -130), 5, 7)
            self.box("Signal", (s * 20, 115, -145), (26, 5, 3))
        self.beam(STEEL, (-42, 115, -138), (42, 115, -138), 10, 9, 1)
        self.gun(90, -107, 80, 163, 8, 1.4)
        self.group = "Shoulders"
        rows = [
            (122, 45, -74, 100, -62, -15),
            (150, 36, -66, 82, -58, -15),
            (182, 24, -54, 56, -54, -15),
        ]
        self.blade(FACIA, rows, [(PAINT, k, (0.1, 0.9), (0.4, 0.8)) for k in (1, 4)])
        self.group = "Drive blocks"
        rows = [
            (-86, block(256, -21, 43, 42)),
            (-60, block(256, -21, 72, 62)),
            (-20, block(256, -22, 82, 68)),
            (-19, block(256, -22, 93, 150, 0.2)),
            (-5, block(256, -23, 91, 169, 0.22)),
            (33, block(256, -23, 84, 151, 0.3)),
            (88, block(256, -23, 67, 105, 0.12)),
        ]
        skin = [
            (PAINT, k, u, (3.2, 5.9)) for k in (2, 6) for u in [(0.08, 0.32), (0.68, 0.92)]
        ] + [(STEEL, k, (0.1, 0.9), (5.1, 5.9)) for k in (0, 4)]
        self.hull(FACIA, rows, skin)
        for s in [-1, 1]:
            x, y = s * 256, -22
            for outer, inner, finish, z in [
                (63, 49, STEEL, 88),
                (44, 30, PAINT, 89),
                (30, 18, STEEL, 90),
            ]:
                self.ring(finish, (x, y, z), outer, inner, 5, "z", count=48)
            self.turn(DARK, x, y, 86, 18, [(0, 1), (0.2, 1)])
            self.turn(STEEL, x, y, 88, 6, [(0, 1), (1, 0.4)], 16)
            for a in np.arange(9 if self.fine else 3) * tau / (9 if self.fine else 3):
                self.beam(TRIM, (x, y, 90), (x + 18 * cos(a), y + 18 * sin(a), 90), 3, 2)
            self.beam(DARK, (x, 40, -45), (x, 165, -42), 86, 28, 2)
            self.beam(DARK, (x, -84, -45), (x, -209, -42), 86, 28, 2)
        self.engine(256, -21, -90, 34, 0.8, 1)
        # z, ridge, then half-span and height of the eave, shoulder and skirt.
        profile = [
            (-440, 207, 43, 204.5, 44, 203, 43, 202),
            (-400, 209, 54, 202, 60, 190, 59, 178),
            (-335, 212, 69, 197, 78, 172, 76, 148),
            (-272, 215, 82, 192, 98, 156, 97, 115),
            (-238, 218, 88, 193, 99, 161, 99, 156),
            (-115, 196, 88, 171, 100, 152, 101, 137),
            (-72, 188, 88, 164, 101, 132, 102, 97),
            (-22, 180, 88, 156, 100, 110, 104, 48),
            (-1, 177, 88, 153, 90, 150, 91, 146),
        ]
        skin = [
            (TRIM, 0, (0.2, 0.36), (0.03, 4.19)),
            (TRIM, 0, (0.2, 0.36), (4.2, 5.19), (0.2, 0.78)),
            (TRIM, 0, (0.2, 0.78), (5.2, 7.95)),
            (TRIM, 13, (0.64, 0.8), (0.03, 4.19)),
            (TRIM, 13, (0.64, 0.8), (4.2, 5.19), (0.22, 0.8)),
            (TRIM, 13, (0.22, 0.8), (5.2, 7.95)),
        ]
        for up in [1, -1]:
            self.group = "Vane shields"
            rows = []
            for z, r, a, ya, b, yb, d, yd in profile:
                thin = 0.3 if z == -440 else 1
                half = [
                    (0, r),
                    (a, ya),
                    (b, yb),
                    (d, yd),
                    (d - 6 * thin, yd + thin),
                    (b - 8 * thin, yb),
                    (a - 7 * thin, ya - 5 * thin),
                    (0, r - 7 * thin),
                ]
                full = half + [(-x, y) for x, y in half[::-1] if x]
                rows.append((z, [(256 + x, y if up > 0 else -44 - y) for x, y in full]))
            self.hull(PAINT, rows, skin, plates=0.3)
            y = 132 if up > 0 else -175
            self.group = "Boosters"
            self.tube(STEEL, 256, y, [(-248, 22), (-262, 32), (-335, 49), (-360, 52)], 24)
            self.engine(256, y, -400, 58, 0.9, 0.88)
            for s in [-1, 1]:
                self.beam(DARK, (s * 170, y, -300), (s * 342, y, -300), 9, 12)
                self.beam(DARK, (s * 256, y, -290), (s * 256, y + up * 72, -270), 44, 40)
        self.group = "Missile racks"
        rows = [
            (-20, [(330, 0), (350, 0), (372, -2), (372, -44), (350, -46), (330, -46)]),
            (
                0,
                [
                    (322, 26, 130),
                    (346, 18, 144),
                    (374, 8, 160),
                    (374, -50, 160),
                    (346, -60, 144),
                    (322, -68, 130),
                ],
            ),
        ]
        skin = [
            (FACIA, 2, (0.2, 0.8), (0.15, 0.75)),
            (PAINT, 2, (0.36, 0.64), (0.2, 0.7), None, 2),
        ]
        self.hull(STEEL, rows, skin)
        rows = [
            (-37, [(340, 42), (352, 42), (360, 30), (360, -74), (352, -86), (340, -86)]),
            (-8, [(340, 42), (362, 40), (371, 5), (371, -46), (362, -83), (340, -86)]),
            (15, [(340, 38), (358, 38), (370, 6), (370, -48), (358, -80), (340, -80)]),
            (47, [(340, 6), (350, 6), (366, 2), (366, -46), (350, -50), (340, -50)]),
        ]
        self.hull(STEEL, rows, plates=0.2)
        for s in [-1, 1]:
            for y in [0, -21, -43]:
                self.ring(DARK, (s * 349, y, 147), 9.5, 6.5, 8, "z", count=20)
                self.lathe(
                    "Signal", (s * 349, y, 146), "z", [(-2, 6.4), (3, 5)], 16, 0, False
                )

    def hajod_fighter(self):
        self.group = "Command prow"
        rows = [
            (-250, [(0, 200), (50, 196), (84, 150), (84, 70), (50, 40), (0, 40)]),
            (-180, [(0, 222), (50, 214), (88, 155), (88, 30), (50, 10), (0, 10)]),
            (10, [(0, 203), (46, 197), (76, 152), (76, 20), (40, 4), (0, 4)]),
            (310, [(0, 187), (38, 180), (75, 112), (75, 58), (40, 30), (0, 30)]),
            (380, [(0, 183), (36, 175), (61, 128), (62, 82), (44, 42), (0, 40)]),
            (445, [(0, 128), (32, 125), (46, 104), (46, 72), (34, 34), (0, 32)]),
            (500, [(0, 85), (28, 84), (33, 80), (33, 74), (28, 70), (0, 69)]),
        ]
        skin = [
            (GLASS, 2, (0.05, 0.9), (4.2, 5.9), (0, 1)),
            (GLASS, 0, (0.1, 0.92), (5.1, 5.9)),
            (GLASS, 1, (0.2, 0.9), (5.05, 5.9)),
            (PAINT, 1, (0.1, 0.9), (4.05, 4.95)),
            (FACIA, 0, (0, 0.4), (2.2, 3)),
            (DARK, 2, (0.2, 0.7), (3.1, 3.9)),
            (PAINT, 1, (0.2, 0.3), (1.05, 3.9)),
            (DARK, 3, (0.1, 0.9), (4.1, 5.9)),
            (FACIA, 1, (0.4, 0.9), (2.1, 2.9)),
        ]
        self.hull(STEEL, rows, skin, sym=True)
        self.group = "Dorsal guns"
        self.beam(DARK, (0, 186, 240), (0, 188, 378), 9, 9, 1)
        self.beam(STEEL, (0, 188, 378), (0, 134, 452), 8, 8, 1)
        rows = [
            (195, block(0, 190, 10, 12)),
            (210, block(0, 194, 12, 11)),
            (240, block(0, 194, 12, 11)),
            (256, block(0, 190, 6, 6)),
        ]
        self.hull(FACIA, rows, sides=(1,), plates=0)
        for s in [-1, 1]:
            self.beam(FACIA, (s * 42, 206, 20), (s * 42, 224, -180), 9, 13, 1)
        self.group = "Mantle"
        rows = [
            (
                -226,
                [
                    (78, 150),
                    (205, 142),
                    (236, 138, -10),
                    (362, 92, -20),
                    (410, -5, -24),
                    (230, 4, -14),
                    (78, 60),
                ],
            ),
            (-205, [(75, 164), (208, 151), (236, 145), (360, 99), (408, -8), (230, 0), (75, 20)]),
            (-90, [(75, 150), (196, 137), (232, 119), (354, 82), (399, -14), (200, -8), (75, 0)]),
            (150, [(75, 122), (170, 113), (226, 62), (336, 46), (345, 3), (180, 1), (75, 1)]),
            (195, [(75, 117), (165, 109), (221, 53), (308, 26), (340, 5), (180, 2), (75, 2)]),
            (300, [(75, 104), (152, 101), (180, 60), (192, 28), (200, 4), (130, 3), (75, 3)]),
            (458, [(73, 20), (110, 17), (130, 14), (138, 10), (142, 4), (110, 3), (73, 3)]),
            (482, [(72, 7), (74, 7), (76, 6), (78, 5), (78, 3), (76, 2), (72, 2)]),
        ]
        skin = [
            (PAINT, 1, (0.1, 0.85), (1.1, 5.9)),
            (PAINT, 2, (0.82, 0.98), (1.1, 3)),
            (PAINT, 2, (0.05, 0.95), (3.1, 3.9)),
            (FACIA, 0, (0.15, 0.85), (1.15, 1.85)),
            (DARK, 3, (0.1, 0.9), (3.1, 3.95)),
            (DARK, 2, (0.2, 0.6), (1.1, 1.5)),
            (FACIA, 2, (0.12, 0.7), (1.6, 2.7)),
            (FACIA, 0, (0.1, 0.9), (2.4, 4.6)),
            (DARK, 0, (0.48, 0.52), (2.1, 5.9), None, 2),
            (DARK, 1, (0.05, 0.95), (5.1, 5.16), None, 2),
            (DARK, 5, (0.1, 0.9), (2.2, 2.9)),
        ]
        self.hull(STEEL, rows, skin)
        self.group = "Claw pods"
        rows = [
            (-313, [(405, -7), (424, -8), (424, -34), (410, -22)]),
            (-250, [(385, 0), (424, -8), (424, -34), (385, -18)]),
            (-85, [(390, 0), (424, -10), (424, -28), (390, -16)]),
        ]
        self.hull(STEEL, rows)
        section = [(423, -7), (506, -7), (563, -92), (506, -177), (423, -177)]
        cuts = [
            (-313, -313, -313, -95, -95),
            (-200, -200, -120, 40, 40),
            (-95, -95, 57, 217, 217),
        ]
        rows = [(0, [(x, y, z) for (x, y), z in zip(section, cut)]) for cut in cuts]
        skin = [
            (PAINT, 0, (0.03, 0.97), (0.95, 1.75)),
            (PAINT, 1, (0.55, 0.97), (0.05, 1.1)),
            (PAINT, 1, (0.05, 0.97), (1.12, 1.4)),
            (DARK, 2, (0.2, 0.9), (0.1, 0.8)),
            (FACIA, 1, (0.1, 0.9), (1.45, 1.9)),
            (FACIA, 2, (0.1, 0.9), (1.1, 1.8)),
        ]
        self.hull(STEEL, rows, skin)
        n = np.array([0, 312, 170]) / np.hypot(312, 170)
        frame = [(427, 0.03), (504, 0.03), (556, 0.5), (504, 0.97), (427, 0.97)]
        for s in [-1, 1]:

            def face(x, f, lift):
                return tuple(np.array([s * x, -7 - 170 * f, -95 + 312 * f]) + n * lift)

            self.loft(DARK, [[face(x, f, h) for x, f in frame] for h in [-2, 2]])
            for i in range(6):
                f = 0.15 + i * 0.145
                w = 540 - abs(f - 0.5) * 95
                self.beam("Signal", face(436, f - 0.035, 2.5), face(w, f + 0.035, 2.5), 7, 3)
            for a, b in zip(frame, frame[1:] + frame[:1]):
                self.beam(FACIA, face(*a, 2), face(*b, 2), 6, 6, 0.6)
        self.group = "Engine tower"
        rows = [
            (-425, [(0, 239), (77, 239), (82, 232), (82, 222), (60, 208), (0, 208)]),
            (-405, [(0, 240), (80, 240), (107, 206), (107, 197), (62, 190), (0, 190)]),
            (-240, [(0, 240), (80, 240), (111, 200), (114, 165), (98, 78), (0, 74)]),
            (
                -176,
                [
                    (0, 240),
                    (80, 240),
                    (109, 198, -14),
                    (113, 165, -24),
                    (88, 138, -29),
                    (0, 138, -29),
                ],
            ),
        ]
        skin = [
            (finish, k, (0.006, 0.95), t)
            for k in (0, 1)
            for finish, t in [
                (PAINT, (0.98, 1.22)),
                (PAINT, (1.3, 1.52)),
                (PAINT, (1.6, 1.82)),
                (DARK, (1.24, 1.28)),
                (DARK, (1.54, 1.58)),
            ]
        ] + [(FACIA, 0, (0.006, 0.7), (2.1, 2.9))]
        self.hull(STEEL, rows, skin, sym=True)
        for s in [-1, 1]:
            self.beam("Signal", (s * 74, 224, -174), (s * 96, 170, -198), 7, 12)
        self.beam("Signal", (-74, 229, -174), (74, 229, -174), 7, 8)
        rows = [
            (-232, [(0, 190), (60, 190), (85, 120), (60, 62), (0, 58)]),
            (
                0,
                [
                    (0, 208, -400),
                    (60, 204, -400),
                    (70, 116, -345),
                    (60, 28, -295),
                    (0, 26, -290),
                ],
            ),
            (
                0,
                [
                    (0, 212, -476),
                    (43, 212, -476),
                    (43, 118, -428),
                    (43, 25, -380),
                    (0, 25, -380),
                ],
            ),
        ]
        skin = [
            (finish, k, (0.02, 0.98), t)
            for k in (1, 2)
            for finish, t in [
                (STEEL, (1.55, 1.68)),
                (PAINT, (1.75, 1.82)),
                (STEEL, (0.2, 0.26)),
                (STEEL, (0.4, 0.46)),
                (STEEL, (0.6, 0.66)),
            ]
        ]
        self.hull(DARK, rows, skin, sym=True, plates=0)
        self.group = "Thrusters"
        for y, z, end in [(176, -468, -740), (119, -440, -710), (61, -412, -680)]:
            rows = [(z - 20, block(0, y, 35, 26)), (z + 16, block(0, y, 36, 27))]
            self.hull(STEEL, rows, sides=(1,), plates=0)
            rows = [(z - 25, block(0, y, 34.5, 25.5)), (z - 19, block(0, y, 34.5, 25.5))]
            self.hull("Drive", rows, sides=(1,), plates=0)
            self.wake(0, y, z - 18, end, 33, 25, 0.55, square=True)
        self.group = "Ventral ram"

        def slab(y, ahead, aft, w):
            return (
                0,
                [
                    (0, y, ahead),
                    (w * 0.35, y, ahead - 14),
                    (w, y, aft + (ahead - aft) * 0.42),
                    (w * 0.72, y, aft + 6),
                    (0, y, aft),
                ],
            )

        rows = [
            slab(-238, 342, 205, 13),
            slab(-205, 333, 170, 22),
            slab(-202, 330, 92, 26),
            slab(-100, 245, -60, 60),
            slab(12, 150, -240, 100),
        ]
        skin = [
            (STEEL, 1, (0.15, 0.85), (2.1, 3.9)),
            (PAINT, 1, (0.02, 0.1), (2.1, 3.9)),
            (DARK, 2, (0.2, 0.8), (3.2, 3.8)),
        ]
        self.hull(FACIA, rows, skin, sym=True)
        rows = [slab(-71, 482, 315, 9), slab(-30, 436, 262, 32), slab(10, 385, 190, 60)]
        skin = [
            (PAINT, 0, (0.1, 1), (0.05, 1.9)),
            (PAINT, 1, (0, 0.3), (0.05, 1.9)),
            (DARK, 1, (0.4, 0.9), (1.2, 1.8)),
        ]
        self.hull(STEEL, rows, skin, sym=True)
        self.group = "Boarding claw"
        self.tube(DARK, 0, -225, [(0, 8), (120, 10), (350, 10), (372, 8)])
        rows = [
            (-12, block(0, -221, 11, 8)),
            (60, block(0, -228, 15, 17)),
            (90, block(0, -227, 15, 15)),
            (96, block(0, -227, 9, 9)),
        ]
        self.hull(FACIA, rows, sides=(1,), plates=0)
        rows = [
            (350, [(4, -214), (12, -215), (14, -226), (4, -230)]),
            (420, [(6, -224), (22, -232), (31, -248), (6, -238)]),
            (502, [(9, -239), (11, -240), (12, -242), (9, -243)]),
        ]
        self.hull(TRIM, rows, plates=0)

    def bora_dagger(self):
        self.group = "Gunboat hull"
        rows = [
            (-270, [(0, 112), (70, 110), (160, 72), (186, 12), (178, -50), (110, -130), (0, -206)]),
            (-60, [(0, 112), (70, 110), (165, 80), (206, 15), (198, -50), (120, -128), (0, -206)]),
            (90, [(0, 116), (60, 113), (150, 72), (205, 16), (196, -46), (108, -118), (0, -152)]),
            (280, [(0, 130), (45, 122), (120, 66), (186, 18), (180, -40), (92, -106), (0, -148)]),
            (400, [(0, 132), (32, 122), (92, 58), (142, 22), (138, -36), (74, -98), (0, -134)]),
            (520, [(0, 76), (20, 70), (54, 38), (76, 22), (76, -34), (44, -78), (0, -104)]),
            (606, [(0, 27), (12, 26), (18, 22), (22, 14), (22, -22), (12, -34), (0, -37)]),
        ]
        skin = [
            (GLASS, 0, (0.12, 0.95), (4.06, 4.95)),
            (GLASS, 1, (0.05, 0.6), (4.06, 4.7), (0.1, 0.6)),
            (RED, 2, (0.05, 0.95), (4.2, 5.95)),
            (RED, 1, (0.66, 0.95), (3.9, 5)),
            (RED, 3, (0.05, 0.95), (4.35, 4.5)),
            (RED, 0, (0, 0.9), (5.1, 5.9)),
            (FACIA, 1, (0.15, 0.85), (0.1, 2.4)),
            (FACIA, 2, (0.2, 0.9), (2.1, 3.9)),
            (STEEL, 4, (0.05, 0.95), (0.1, 5.9)),
            (STEEL, 0, (0, 0.6), (1.1, 2.7)),
            (DARK, 3, (0.2, 0.7), (3.1, 3.3)),
            (DARK, 5, (0.1, 0.4), (0.2, 1.8)),
        ]
        self.hull(PAINT, rows, skin, sym=True, plates=0.8)
        self.box(DARK, (0, -6, 604), (24, 32, 12))
        for i in range(4 if self.fine else 0):
            self.box(STEEL, (0, -16 + 7 * i, 611), (20, 2, 2))
        self.group = "Sensor blister"
        rows = [
            (85, [(12, 96), (45, 100), (85, 96), (108, 85), (60, 80), (12, 80)]),
            (190, [(12, 122), (48, 143), (86, 126), (110, 90), (60, 80), (12, 80)]),
            (280, [(10, 134), (52, 162), (92, 137), (106, 92), (60, 80), (10, 80)]),
            (362, [(12, 128), (46, 151), (80, 126), (92, 86), (55, 80), (12, 80)]),
            (405, [(20, 118), (32, 124), (48, 110), (58, 92), (45, 85), (20, 85)]),
        ]
        skin = [
            (GLASS, 0, (0.15, 0.95), (2.1, 2.92)),
            (GLASS, 1, (0.08, 0.92), (2.1, 2.92)),
            (GLASS, 2, (0.1, 0.8), (1.1, 1.9)),
            (DARK, 1, (0, 1), (1.96, 2.04)),
            (DARK, 0, (0, 1), (1.96, 2.04)),
            (STEEL, 1, (0.2, 0.8), (0.2, 0.7)),
        ]
        self.hull(TRIM, rows, skin, plates=0, sides=(1,))
        self.group = "Conduits"
        for a, b, y, w, h in [(-262, -58, 80, 31, 28), (-58, 285, 68, 28, 23)]:
            rows = [
                (a, block(152, y, w - 6, h - 5)),
                (a + 14, block(152, y, w, h)),
                (b - 14, block(152, y, w, h)),
                (b, block(152, y, w - 8, h - 7)),
            ]
            skin = [
                (PAINT, 0, (0.05, 0.95), (1.1, 1.5)),
                (DARK, 1, (0.1, 0.9), (1.55, 1.6)),
                (DARK, 2, (0.2, 0.8), (1.2, 1.4)),
            ]
            self.hull(FACIA, rows, skin)
        rows = [
            (-275, [(0, 170), (18, 168), (24, 150), (24, 110), (0, 110)]),
            (-140, [(0, 177), (26, 174), (38, 150), (34, 110), (0, 110)]),
            (10, [(0, 177), (24, 174), (36, 150), (32, 110), (0, 110)]),
            (92, [(0, 122), (16, 121), (20, 118), (20, 105), (0, 105)]),
        ]
        skin = [
            (DARK, 1, (0.1, 0.9), (1.2, 1.25)),
            (DARK, 1, (0.1, 0.9), (1.5, 1.55)),
            (FACIA, 0, (0, 0.9), (2.2, 2.8)),
            (FACIA, 1, (0.1, 0.9), (1.65, 1.95)),
        ]
        self.hull(STEEL, rows, skin, sym=True)
        self.group = "Flank armour"
        rows = [
            (-275, [(160, 48), (196, 44), (218, 18), (218, -28), (205, -58), (160, -72)]),
            (-55, [(190, 28), (234, 28), (263, -3), (263, -52), (246, -84), (190, -90)]),
            (195, [(190, 28), (234, 28), (263, -3), (263, -52), (246, -84), (190, -90)]),
            (250, [(170, 14), (222, 14), (240, -6), (240, -44), (226, -66), (170, -72)]),
        ]
        skin = [
            (STEEL, 1, (0.05, 0.95), (0.06, 0.92)),
            (STEEL, 2, (0.05, 0.95), (0.06, 0.92)),
            (FACIA, 0, (0.3, 0.95), (1.2, 1.8)),
            (DARK, 2, (0.3, 0.7), (1.35, 1.62)),
            (FACIA, 1, (0.1, 0.9), (1.7, 1.95)),
            (DARK, 1, (0.05, 0.95), (1.03, 1.06)),
        ]
        self.hull(PAINT, rows, skin)
        self.group = "Rotor drum"
        rows = [
            (-610, [(0, 60), (40, 58), (70, 40), (90, 10), (80, -40), (45, -80), (0, -84)]),
            (-562, [(0, 196), (72, 190), (140, 150), (176, 82), (172, -42), (112, -130), (0, -180)]),
            (-478, [(0, 208), (80, 200), (156, 176), (222, 88), (222, -48), (150, -132), (0, -192)]),
            (-342, [(0, 208), (80, 200), (156, 176), (222, 88), (222, -48), (150, -134), (0, -206)]),
            (-300, [(0, 175), (62, 170), (145, 138), (200, 64), (196, -50), (128, -132), (0, -206)]),
            (-250, [(0, 114), (60, 112), (110, 100), (165, 60), (165, -50), (105, -130), (0, -205)]),
        ]
        skin = [
            (FACIA, 3, (0.1, 0.35), (2.1, 2.9)),
            (FACIA, 3, (0.65, 0.9), (2.1, 2.9)),
            (PAINT, 4, (0.05, 0.95), (2.15, 2.85)),
            (PAINT, 5, (0.05, 0.95), (2.15, 2.85)),
            (DARK, 3, (0.2, 0.8), (1.3, 1.6)),
            (DARK, 2, (0.2, 0.8), (1.3, 1.5)),
        ]
        self.hull(STEEL, rows, skin, sym=True, plates=0.8)
        crown = [(36, 212), (156, 178), (222, 82), (233, 97), (160, 190), (38, 228)]
        rows = [
            (-482, [(36, 212), (156, 178), (222, 84), (230, 90), (158, 186), (38, 220)]),
            (-470, crown),
            (-350, crown),
            (-338, [(36, 212), (156, 178), (222, 84), (230, 90), (158, 186), (38, 220)]),
        ]
        skin = [
            (PAINT, 3, (0.1, 0.9), (1.15, 1.85)),
            (PAINT, 4, (0.08, 0.92), (1.15, 1.85)),
            (DARK, 4, (0.3, 0.6), (1.4, 1.6), None, 2),
        ]
        self.hull(FACIA, rows, skin, plates=0)
        self.group = "Dorsal rails"
        rows = [
            (z, [(21, y), (40, y - 9), (40, 100), (21, 100)])
            for z, y in [(-612, 238), (-210, 238), (-140, 180), (-62, 116)]
        ]
        skin = [
            (PAINT, 1, (0.08, 0.5), (0.05, 0.95)),
            (DARK, 1, (0.2, 0.4), (0.3, 0.42), None, 2),
            (RED, 1, (0.06, 0.6), (0.96, 1.05)),
        ]
        self.hull(FACIA, rows, skin)
        rows = [
            (-600, [(0, 212), (22, 212), (22, 60), (0, 60)]),
            (-262, [(0, 212), (22, 212), (22, 100), (0, 100)]),
            (-245, [(0, 176), (22, 176), (22, 100), (0, 100)]),
        ]
        self.hull(STEEL, rows, sym=True)
        self.group = "Stub wings"
        for s in [-1, 1]:
            hub = [(-10 * s, 48), (4 * s, 46), (46 * s, 29), (52 * s, 27)]
            self.lathe(STEEL, (s * 222, 16, -405), "x", hub, 6 if self.fine else 18, 0, False)
            pin = [(0, 18), (24 * s, 17)]
            self.lathe(DARK, (s * 270, 16, -405), "x", pin, 18, 0, False)
        rows = [
            (289, 36, -4, -377, -712, 16),
            (340, 29, 2, -377, -660, 16),
            (390, 23, 9, -377, -598, 16),
            (425, 18.5, 13.5, -377, -532, 16),
            (445, 16.6, 15.4, -377, -470, 16),
        ]
        skin = [
            (PAINT, 1, (0.06, 0.4), (0.1, 3.4)),
            (PAINT, 1, (0.55, 0.9), (0.1, 2.6)),
            (DARK, 1, (0.44, 0.48), (0.1, 3)),
            (DARK, 4, (0.2, 0.8), (0.2, 1.8)),
            (RED, 1, (0.02, 0.98), (3.1, 3.2)),
        ]
        self.blade(FACIA, rows, skin, plates=0.3)
        self.group = "Chase guns"
        sleeve = [(195, 26), (222, 26), (226, 21), (330, 21), (334, 24), (350, 24)]
        self.tube(STEEL, 224, -12, sleeve + [(354, 19), (505, 19)], 20)
        shape = [(204, 13), (230, 16), (250, -4), (240, -34), (199, -121), (178, -113), (196, -30)]
        rows = [
            (0, [(x, y, 492 + max(0, -y) * 0.33) for x, y in shape]),
            (560, shape),
            (713, shape),
        ]
        skin = [
            (PAINT, 2, (0.1, 0.9), (1.2, 1.9)),
            (PAINT, 3, (0.05, 0.9), (1.2, 1.9)),
            (DARK, 3, (0.02, 0.98), (1.02, 1.07)),
            (DARK, 2, (0.02, 0.98), (1.02, 1.07)),
            (DARK, 3, (0.1, 0.8), (0.3, 0.7)),
        ]
        self.hull(FACIA, rows, skin, plates=0)
        for s in [-1, 1]:
            self.ring(STEEL, (s * 224, -12, 712), 19, 11, 8, "z", count=24)
            self.lathe("Signal", (s * 224, -12, 709), "z", [(0, 11.2), (4, 9)], 16, 0, False)
            for i in range(4):
                self.box(DARK, (s * (214 - i * 7), -42 - i * 15, 713), (11, 9, 4))
        self.group = "Ventral mortar"
        rows = [
            (-60, [(0, -150), (20, -150), (30, -165), (22, -205), (0, -206)]),
            (45, [(0, -140), (28, -145), (42, -188), (24, -228), (0, -230)]),
            (85, [(0, -140), (30, -148), (47, -189), (27, -239), (0, -239)]),
            (266, [(0, -148), (30, -150), (47, -189), (27, -239), (0, -239)]),
        ]
        skin = [
            (FACIA, 1, (0.1, 0.9), (2.1, 2.5)),
            (DARK, 1, (0.05, 0.95), (2.55, 2.6)),
            (FACIA, 2, (0.1, 0.9), (2.1, 2.5)),
            (FACIA, 2, (0.1, 0.9), (2.7, 2.95)),
        ]
        self.hull(STEEL, rows, skin, sym=True)
        self.ring(FACIA, (0, -192, 267), 33, 26, 8, "z")
        self.lathe(DARK, (0, -192, 264), "z", [(0, 26.4), (5, 26.4)], 28, 0, False)
        self.group = "Main engines"
        for x, y, z, r in [(85, 116, -657, 65), (89, -20, -714, 75)]:
            neck = [(z + a, r * b) for a, b in [(125, 0.62), (80, 0.72), (70, 0.78), (60, 0.76)]]
            self.tube(STEEL, x, y, neck, 24)
            self.engine(x, y, z, r, 1.0, 0.8)
        self.wake(85, 116, -650, -1292, 63, 63, 0.63, -2)
        self.wake(89, -20, -707, -1353, 73, 73, 0.64, 1)


# Tint pairs: base coat and mottle, mottle coverage, metallic, wear.
LIVERIES = {
    "manta_fighter": {
        STEEL: ("4d5a66", "414c57", 0.35, 0.8, 0.3),
        FACIA: ("a9b4bc", "97a3ad", 0.3, 0.72, 0.3),
        PAINT: ("405a70", "364d61", 0.3, 0.7, 0.3),
    },
    "merc_piranha": {
        STEEL: ("747b78", "5b625e", 0.45, 0.72, 0.7),
        FACIA: ("8f9379", "6f7560", 0.45, 0.5, 0.8),
        PAINT: ("55694a", "37482f", 0.5, 0.42, 0.9),
        RED: ("a92f27", "7e241f", 0.35, 0.4, 0.9),
    },
    "merc_dart": {
        STEEL: ("7d8084", "55595e", 0.5, 0.7, 0.8),
        FACIA: ("a9a69e", "85837d", 0.45, 0.62, 0.7),
        PAINT: ("5f7434", "43561f", 0.5, 0.4, 0.8),
    },
    "merc_corvus": {
        STEEL: ("6f7c82", "566267", 0.4, 0.78, 0.6),
        FACIA: ("c9c4b2", "a8a08c", 0.4, 0.4, 0.8),
        PAINT: ("3f7050", "2f5840", 0.5, 0.42, 0.6),
    },
    "star_patrol_enforcer": {
        STEEL: ("7d7a72", "6b6861", 0.35, 0.76, 0.4),
        FACIA: ("e4e8ec", "d5dbe2", 0.3, 0.25, 0.2),
        PAINT: ("1f3fa6", "1a3590", 0.3, 0.42, 0.25),
    },
    "hajod_fighter": {
        STEEL: ("a19f98", "827f78", 0.45, 0.7, 0.7),
        FACIA: ("6a6c6c", "505353", 0.45, 0.74, 0.7),
        PAINT: ("7e9fcb", "6788b4", 0.35, 0.5, 0.5),
    },
    "bora_dagger": {
        STEEL: ("80583c", "61422e", 0.5, 0.6, 1.1),
        FACIA: ("bda878", "95804f", 0.45, 0.45, 1.1),
        PAINT: ("c58f2e", "9c6b22", 0.45, 0.4, 1.1),
        RED: ("b3281f", "84211a", 0.4, 0.38, 1.1),
    },
}
# Glass tint, burner core and the cooler end of any visible plume.
LIGHTS = {
    "manta_fighter": ("14303f", "8fe4ff", None),
    "merc_piranha": ("12201f", "ffb45e", None),
    "merc_dart": ("15191a", "ffb45e", None),
    "merc_corvus": ("4a3d20", "ffb45e", None),
    "star_patrol_enforcer": ("1c2124", "f4ffb0", None),
    "hajod_fighter": ("d8b75a", "a9e6ff", "1c4bb0"),
    "bora_dagger": ("20262a", "c4ff8a", "1f7a2a"),
}


def panels(rng, size=1024):
    """Tileable riveted plate layout: per-panel tone and distance to the seam."""
    tone, seam = np.ones((size, size)), np.zeros((size, size))
    stack = [(0, 0, size, size)]
    while stack:
        x, y, w, h = stack.pop()
        if max(w, h) > 340 or (max(w, h) > 170 and rng.random() < 0.6):
            f = rng.choice([0.35, 0.5, 0.65])
            if w > h:
                a = int(w * f) // 8 * 8
                stack += [(x, y, a, h), (x + a, y, w - a, h)]
            else:
                a = int(h * f) // 8 * 8
                stack += [(x, y, w, a), (x, y + a, w, h - a)]
            continue
        v, u = np.mgrid[:h, :w]
        area = np.s_[y : y + h, x : x + w]
        tone[area] = rng.uniform(0.9, 1.06)
        seam[area] = np.minimum.reduce([u, v, w - 1 - u, h - 1 - v])
        kind = rng.random()
        if kind < 0.16 and w > 90 and h > 90:
            slot = (u > w * 0.25) & (u < w * 0.75) & (v > h * 0.3) & (v < h * 0.7)
            tone[area][slot & (v % 11 < 5)] *= 0.4
        elif kind < 0.4 and w > 90 and h > 90:
            rim = np.maximum(abs(u - w / 2) / (w * 0.3), abs(v - h / 2) / (h * 0.3))
            tone[area][(rim > 0.96) & (rim < 1)] *= 0.6
    return tone, seam


def cloud(rng, size=1024, power=1.5):
    """Periodic soft noise normalised to unit deviation."""
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(size), np.fft.fftfreq(size))) * size
    f[0, 0] = 1e9
    field = np.fft.ifft2(np.fft.fft2(rng.normal(size=(size, size))) / f**power).real
    return field / field.std()


def dress(materials, name):
    """Factory plate, mottled squadron paint and chipped seams."""
    import bpy
    from tools.studio.finishes import brushed, linear, rgb, texture

    size = 1024
    v, u = np.mgrid[:size, :size]
    grain = brushed(size)[:, :, 0]
    for index, (key, (base_tint, second, cover, metal, wear)) in enumerate(LIVERIES[name].items()):
        rng = np.random.default_rng([2162, index])
        tone, seam = panels(rng)
        soft, fine = cloud(rng), cloud(rng, power=0.9)
        mix = np.clip((soft + 0.35 * fine + (cover - 0.5) * 3) * 2.4 + 0.5, 0, 1)[:, :, None]
        coat = np.array(rgb(base_tint)) * (1 - mix) + np.array(rgb(second)) * mix
        tone = tone * (1 + 0.035 * grain + 0.04 * fine * wear)
        tone -= 0.05 * wear * np.clip(1 - seam / 22, 0, 1) * (1 + fine)
        rivet = (abs(seam - 9) < 2) & ((u % 28 < 3) | (v % 28 < 3))
        tone[rivet] *= 0.66
        tone[seam < 2] *= 0.42
        tone[(seam >= 2) & (seam < 4)] *= 1.1
        # Bare metal along seams and in scattered abrasions.
        chips = np.clip((fine * 1.5 + 2.2 * np.exp(-seam / 5) - 4.6 + wear) * 1.4, 0, 0.8)
        chips = chips[:, :, None]
        coat = coat * tone[:, :, None] * (1 - chips) + np.array([0.56, 0.55, 0.52]) * chips
        nodes = materials[key].node_tree.nodes
        links = materials[key].node_tree.links
        shader = nodes["Principled BSDF"]
        shader.inputs["Base Color"].links[0].from_node.image = texture(key + " panels", coat)
        bare = chips[:, :, 0]
        rough = 0.5 + 0.03 * grain + 0.05 * wear * fine - 0.12 * bare + 0.2 * (seam < 2)
        surface = np.stack([np.ones_like(tone), rough, metal * 0.8 + 0.4 * bare], 2)
        mr = nodes.new("ShaderNodeTexImage")
        mr.image = texture(key + " surface", surface[::2, ::2], color=False)
        split = nodes.new("ShaderNodeSeparateColor")
        links.new(mr.outputs[0], split.inputs[0])
        links.new(split.outputs[1], shader.inputs["Roughness"])
        links.new(split.outputs[2], shader.inputs["Metallic"])
    glass, core, tail = LIGHTS[name]
    shader = materials[GLASS].node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*linear(rgb(glass)), 1)
    y, x = np.mgrid[:32, :32]
    cell = (0.88 + 0.12 * np.cos(tau * x / 4) * np.cos(tau * y / 4))[:, :, None]
    shader = materials["Drive"].node_tree.nodes["Principled BSDF"]
    image = texture("Drive burner", cell * np.array(rgb(core)))
    shader.inputs["Emission"].links[0].from_node.image = image
    shader.inputs["Base Color"].default_value = (*linear(rgb(core)), 1)
    shader.inputs["Emission Strength"].default_value = 4
    if tail:
        # White-hot root through the exhaust colour to a dark, thin end.
        f = np.linspace(0, 1, 256)[:, None, None] * np.ones((1, 16, 1))
        hot, cool = np.array(rgb(core)), np.array(rgb(tail))
        fade = np.clip((f - 0.22) / 0.33, 0, 1)
        plume = (hot * (1 - fade) + cool * fade) * np.clip(1.12 - 1.05 * f, 0.05, 1)
        material = materials[WAKE]
        shader = material.node_tree.nodes["Principled BSDF"]
        lamp = material.node_tree.nodes.new("ShaderNodeTexImage")
        lamp.image = texture("Exhaust wash", plume)
        material.node_tree.links.new(lamp.outputs[0], shader.inputs["Emission"])
        shader.inputs["Base Color"].default_value = (0.004, 0.006, 0.006, 1)
        shader.inputs["Metallic"].default_value = 0
        shader.inputs["Roughness"].default_value = 0.95
        shader.inputs["Emission Strength"].default_value = 2.6
    for image in list(bpy.data.images):
        if not image.users:
            bpy.data.images.remove(image)


def grade_wash():
    """Run the plume texture once from nozzle to tip."""
    import bpy

    for obj in bpy.data.objects:
        if not obj.name.startswith("Wash |"):
            continue
        mesh = obj.data
        y = [v.co.y for v in mesh.vertices]
        low, high = min(y), max(y)
        for loop, uv in zip(mesh.loops, mesh.uv_layers.active.data):
            co = mesh.vertices[loop.vertex_index].co
            uv.uv = (0.25 + 0.1 * co.x, 0.01 + 0.98 * (co.y - low) / (high - low))


def worker(name, action):
    import bpy
    from tools.studio import author

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    with probe.retail() as entries:
        parts = reference(entries, FIGHTERS[name], textured=action == "stock")
    ref = probe.triangles(parts)
    if action in ("stock", "compare"):
        if action == "stock":
            probe.preview(parts)
        else:
            bpy.ops.wm.open_mainfile(filepath=str(out / "source.blend"), use_scripts=False)
        for key, direction in probe.VIEWS.items():
            if action == "compare" and key == "hero":
                # The published 128-sample plate already uses this camera.
                continue
            scene = base.stage(ref, direction, 1280, 12)
            base.render(scene, PRIVATE / f"{name}_{action}_{key}.png")
        return
    author.make_source(
        spec,
        lambda fine: Craft(fine).build(name),
        {m: 0.34 for m in spec["required_materials"]},
        lambda mats: dress(mats, name),
    )
    grade_wash()
    scene = base.stage(ref, probe.VIEWS["hero"], 3840, 128)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))
    base.render(scene, out / "review.png")


def sheet():
    """Two rows per craft, retail and remaster paired under matched cameras."""
    from PIL import Image, ImageDraw, ImageFont

    board = Image.new("RGB", (4 * 960, len(FIGHTERS) * 1220), "#0a1420")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=28)
    for row, name in enumerate(FIGHTERS):
        for column, key in enumerate(probe.VIEWS):
            x, y = column % 2 * 1920, row * 1220 + column // 2 * 610
            title = f"{name.replace('_', ' ').title()}  /  {key.upper()}"
            draw.text((x + 22, y + 21), title, font=font, fill="#a5d8e6")
            for index, (mode, label) in enumerate(
                [("stock", "Decoded retail"), ("compare", "4K remaster")]
            ):
                left = x + index * 960
                path = PRIVATE / f"{name}_{mode}_{key}.png"
                if mode == "compare" and key == "hero":
                    spec = library.specification(name)
                    path = library.location(spec, library.BUNDLED) / "review.png"
                with Image.open(path) as frame:
                    board.paste(frame.resize((960, 540), Image.Resampling.LANCZOS), (left, y + 70))
                draw.text((left + 700, y + 21), label, font=font, fill="#ffffff")
    board.save(PRIVATE / SHEET)


def main(action, *names):
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    if action == "sheet":
        return sheet()
    for name in names or FIGHTERS:
        if name not in FIGHTERS or action not in ("stock", "compare", "build"):
            raise ValueError((name, action))
        with (PRIVATE / f"{name}_{action}.log").open("w") as log:
            subprocess.run(
                [
                    blender_path(),
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python",
                    __file__,
                    "--",
                    name,
                    action,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        if action == "build":
            out, _ = library.audited(library.specification(name), library.BUNDLED)
            scrub.clean(out / "source.blend")
            base.clean_review(out / "review.png")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main(*sys.argv[1:])

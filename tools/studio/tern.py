"""Tern 31. A like-for-like modern rebuild of the original cargo freighter, from scratch.

Two briefing pictures of the original give the proportions, measured by eye. The hull has a
threefold plan about its keel line: one lobe stands upright and two hang outboard, each a flared
beam whose sides carry a row of containers. A narrow blue rail runs down every notch between
them. Ahead of the bulkhead sits a low duck-billed crew module under a sloping bridge spine, and
three separate drive blocks repeat the plan at the stern. All meshes, panel layouts and finishes
are new. Nothing is read from an installed game.

Stations are in layout units of 2.38 cm. Y runs aft from the bill and Z is up from the hub.
"""

from math import cos, sin, tau

from .dock import OCHRE, UMBER, Dock, raised, spin, twin, weather
from .sable import Face, both, flip

SCALE = 0.0238
ORIGIN = (622.0, 24.0)
PERIOD = 9.0
LOBES = (0, 1, 2)
DRIVE = 92.0  # Distance of each thruster from the hub line.
TILING = {
    "Ceramic": 0.24,
    "Titanium": 0.24,
    "Lagoon": 0.24,
    "Brass": 0.30,
    "Signal": 1 / PERIOD,
}

DECK = (("Ceramic", 0.72), ("Titanium", 0.28))
DUSK = (("Titanium", 0.86), (UMBER, 0.14))
FREIGHT = (("Ceramic", 0.74), ("Titanium", 0.20), (UMBER, 0.06))
NAVY = (("Lagoon", 0.88), ("Titanium", 0.12))


def dress(paints):
    coats = {
        # Color, soot, rust, chips, metallic, roughness.
        "Ceramic": ("b0ada5", 0.60, 0.30, 0.30, 0.52, 0.48),
        "Titanium": ("5f5e5c", 0.55, 0.30, 0.25, 0.70, 0.48),
        "Lagoon": ("33445f", 0.55, 0.20, 0.50, 0.40, 0.46),
        "Copper": ("4c4038", 0.45, 0.45, 0.20, 0.60, 0.55),
        "Brass": ("c98d12", 0.42, 0.22, 0.65, 0.30, 0.48),
    }
    spots = []
    for n in LOBES:
        (x, _, z), = spin([(0, 0, DRIVE)], n)
        spots.append((x * SCALE, (z - ORIGIN[1]) * SCALE, 33 * SCALE))
    weather(paints, 31031, coats, spots, PERIOD, "fff0d2")


def head(k):
    k.group = "01 crew module"

    def upper(y, w, ridge, deck, band, foot):
        return both([(10 + 0.10 * w, y, ridge), (0.80 * w, y, deck), (w, y, band), (w * 1.01, y, foot), (0.86 * w, y, foot - 6)])

    rows = [
        upper(14, 40, -40, -44, -48, -60),
        upper(62, 62, -26, -33, -40, -64),
        upper(150, 84, -8, -20, -34, -66),
        upper(270, 104, 6, -10, -32, -68),
        upper(356, 114, 12, -8, -32, -70),
        upper(408, 84, 12, -8, -32, -70),
    ]

    def paint(j, i):
        side = i if i < 5 else 8 - i
        if i == 9:
            return DUSK
        return {0: DECK if j else DUSK, 1: "Lagoon" if j else "Titanium", 2: NAVY if j else DUSK}.get(side, DUSK)

    f = k.hull(rows, "bill", paint, size=36, busy=0.35, ends=("Titanium", "Titanium"))
    k.edging("Titanium", rows, (1, 8, 2, 7), 3.6)
    for s, at in ((1, lambda j, i: f[j, i]), (-1, lambda j, i: twin(f[j, i]))):
        # Yellow flashes and the round service well on the deck edge.
        k.paint(OCHRE, at(1, 0), [(0.62, 0.62), (1.0, 0.55), (1.0, 0.86), (0.62, 0.92)], 3.8)
        k.paint(OCHRE, at(2, 0), [(0.60, 0.34), (0.98, 0.28), (0.98, 0.52), (0.60, 0.56)], 3.8)
        k.paint(OCHRE, at(2, 2), [(0.0, 0.34), (0.98, 0.52), (0.98, 0.72), (0.0, 0.50)], 3.8)
        k.paint(OCHRE, at(2, 1), [(0.0, 0.30), (0.98, 0.34), (0.98, 0.50), (0.0, 0.50)], 3.8)
        k.paint(OCHRE, at(3, 0), [(0.30, 0.42), (0.55, 0.42), (0.95, 0.94), (0.42, 0.94)], 3.8)
        k.paint(OCHRE, at(4, 2), [(0.12, 0.05), (0.40, 0.05), (0.40, 0.96), (0.12, 0.96)], 3.8)
        k.paint(OCHRE, at(3, 2), [(0.12, 0.62), (0.40, 0.62), (0.40, 0.99), (0.12, 0.99)], 3.8)
        k.paint("Lagoon", at(3, 0), [(0.62, 0.02), (0.97, 0.02), (0.97, 0.42), (0.62, 0.38)], 3.6)
        k.port_ring(at(2, 0), 0.80, 0.80, 11)
        k.port_ring(at(3, 0), 0.22, 0.24, 7)
        k.windows(at(1, 2), (0.24, 0.10, 0.52, 0.92), 9, f"bow lights {s}", lit=0.75)
        k.windows(at(3, 2), (0.24, 0.08, 0.50, 0.55), 9, f"crew lights {s}", lit=0.75)
        k.windows(at(2, 0), (0.18, 0.06, 0.30, 0.26), 4, f"deck lights {s}", lit=0.8, far=0)
        k.louvre(at(3, 2), (0.58, 0.10, 0.90, 0.34), 7, high=4.4)
        k.clutter(at(0, 1), (0.05, 0.1, 0.95, 0.9), f"bow {s}", 15, 2.8, 6)
        k.hatch(at(2, 0), (0.40, 0.60, 0.60, 0.88), "Ceramic", 4.4)
    nose = f[0, 9]
    k.hatch(nose, (0.15, 0.2, 0.85, 0.8), UMBER, 4.4)

    # A second, lower jaw behind an open slit.
    k.loft("Ink", [both([(44, 26, -58), (44, 26, -72)]), both([(100, 260, -58), (100, 260, -74)]), both([(96, 396, -58), (96, 396, -76)])])
    rows = [
        both([(36, 0, -70), (44, 2, -78), (40, 6, -88), (22, 12, -94)]),
        both([(60, 60, -70), (68, 60, -80), (60, 64, -98), (34, 68, -106)]),
        both([(80, 160, -72), (90, 160, -84), (80, 160, -106), (46, 160, -116)]),
        both([(92, 280, -74), (102, 280, -86), (90, 280, -106), (52, 280, -118)]),
        both([(74, 380, -76), (82, 380, -86), (72, 372, -98), (44, 360, -106)]),
    ]
    f = k.hull(rows, "jaw", lambda j, i: DUSK if i not in (0, 6) else "Titanium", size=38, busy=0.4, ends=("Titanium", "Titanium"))
    for s in (-1, 1):
        face = f[1, 1] if s > 0 else twin(f[1, 1])
        k.tile("Ink", face, (0.10, 0.36, 0.95, 0.94), 0.6, 4.0, 0)
        k.louvre(face, (0.22, 0.46, 0.84, 0.86), 7, high=5.2)
        k.frame("Titanium", face, (0.08, 0.34, 0.97, 0.96), 2.6, 5)
        face = f[2, 1] if s > 0 else twin(f[2, 1])
        k.windows(face, (0.18, 0.12, 0.40, 0.90), 10, f"jaw {s}", lit=0.45, far=0)
        k.box("Signal", (s * 45, 30, -80), (3, 7, 4))
    for i in range(7 if k.fine else 0):
        k.box("Titanium", ((i - 3) * 11, 22, -65), (3, 8, 9))
    k.box("Drive", (0, 25, -65), (72, 3, 4))
    if k.fine:
        for y in (100, 190, 270):
            k.lathe("Titanium", (0, y, -112), "z", [(6, 17), (-6, 17), (-11, 12)], 20, 0, False)
            k.ring(UMBER, (0, y, -117), 20, 16, 5, "z", 0, 20)


def spine(k):
    """The sloping bridge between the crew module and the upright lobe."""
    k.group = "02 bridge spine"
    rows = [
        both([(5, 84, -16), (11, 88, -22), (16, 92, -42)]),
        both([(13, 180, 28), (24, 184, 12), (32, 190, -30)]),
        both([(18, 276, 62), (36, 280, 40), (46, 286, -30)]),
        both([(24, 392, 124), (48, 396, 98), (58, 402, -28)]),
        both([(34, 484, 180), (60, 488, 152), (70, 492, 0)]),
        both([(56, 548, 206), (68, 548, 188), (74, 548, 40)]),
    ]

    def paint(j, i):
        side = i if i < 3 else 4 - i
        if i == 5:
            return (DUSK, DUSK, "Titanium", "Lagoon", "Lagoon")[j]
        return {0: ("Titanium", "Titanium", "Titanium", NAVY, NAVY), 1: (DECK, DECK, DECK, DUSK, DUSK)}.get(side, (DUSK,) * 5)[j]

    f = k.hull(rows, "spine", paint, size=36, busy=0.35, ends=("Ceramic", False))
    # Yellow collars wrap the spine where it changes slope.
    for j, v0, v1 in ((1, 0.70, 0.99), (3, 0.0, 0.16), (4, 0.42, 0.56)):
        for i in (5, 0, 4):
            k.band(OCHRE, f[j, i], (0.0, v0, 1.0, v1), 4.0)
    for face in (f[2, 1], twin(f[2, 1])):
        # Bridge windows in the pale side plate ahead of the bulkhead.
        k.windows(face, (0.10, 0.42, 0.24, 0.94), 5, "bridge", lit=1, high=4.2)
        k.windows(face, (0.32, 0.42, 0.46, 0.94), 5, "bridge low", lit=0.8, high=4.2)
        k.frame("Titanium", face, (0.06, 0.36, 0.52, 0.98), 2.4, 5)
        k.louvre(face, (0.60, 0.50, 0.82, 0.90), 6, high=4.4)
    glass = f[2, 5]
    k.tile("Ink", glass, (0.08, 0.10, 0.92, 0.94), 0.6, 4.2, 0)
    k.windows(glass, (0.12, 0.14, 0.88, 0.90), 6, "skylight", lit=0.35, high=4.4, fill=0.8)
    k.tile("Glass", glass, (0.10, 0.12, 0.90, 0.92), 5.6, 7.0, 0)
    for u in (0.08, 0.36, 0.64, 0.92) if k.fine else ():
        k.tile("Titanium", glass, (u - 0.02, 0.10, u + 0.02, 0.94), 0.6, 8.4, 0)
    glass = f[1, 5]
    k.clutter(glass, (0.12, 0.05, 0.88, 0.66), "spine", 15, 3, 8, (("Titanium", 0.7), (UMBER, 0.3)))


def nose_wedges(k):
    """The two hanging lobes run forward under the crew module as long blue wedges."""
    k.group = "03 bulkhead and cowls"
    for n in (1, 2):
        rows = [
            [(-26, 408, 92), (26, 408, 92), (38, 412, 74), (40, 418, 20), (-40, 418, 20), (-38, 412, 74)],
            [(-42, 474, 156), (42, 474, 156), (54, 476, 138), (56, 480, 30), (-56, 480, 30), (-54, 476, 138)],
            [(-60, 548, 206), (60, 548, 206), (68, 548, 190), (72, 548, 40), (-72, 548, 40), (-68, 548, 190)],
        ]
        rows = [spin(r, n) for r in rows]
        f = k.hull(rows, f"wedge {n}", lambda j, i: (NAVY, "Lagoon", DUSK, DUSK, DUSK, "Lagoon")[i], size=36, busy=0.4)
        k.band(OCHRE, f[1, 0], (0.0, 0.52, 1.0, 0.68), 4.0)
        k.band(OCHRE, f[1, 1], (0.0, 0.52, 1.0, 0.68), 4.0)
        k.band(OCHRE, f[1, 5], (0.0, 0.52, 1.0, 0.68), 4.0)
        for a, b in ((0.12, 0.40), (0.60, 0.88)):
            k.louvre(f[0, 0], (a, 0.25, b, 0.75), 6, high=4.8)
        k.slots(f[1, 0], (0.2, 0.12, 0.8, 0.40), 5, high=4.6)
        # The outer lip reaches forward as a flat prong.
        lip = [[(-66, 504, 197), (66, 504, 197), (66, 504, 204), (-66, 504, 204)], [(-68, 556, 198), (68, 556, 198), (68, 556, 212), (-68, 556, 212)]]
        lip[0] = [(x * 0.45, y - 14, z) for x, y, z in lip[0]]
        k.loft("Titanium", [spin(r, n) for r in lip], 0.02)
    # Dark core behind the crew module.
    ring = [[(r * cos(tau * (i + 0.5) / 12), y, r * sin(tau * (i + 0.5) / 12)) for i in range(12)] for y, r in ((400, 62), (470, 92), (552, 104))]
    k.hull(ring, "throat", DUSK, size=40, busy=0.5, ends=("Titanium", False))
    for n, s in ((0, 1), (0, -1), (1.5, 1)):
        # A broad cowl fills the mouth of each notch, bored by a rounded triangular tunnel.
        def shroud(y, grow, middle=(92, 50)):
            if n:
                outline = [(-22, 150), (22, 150), (70, 84), (76, 62), (62, 40), (0, 36), (-62, 40), (-76, 62), (-70, 84)]
                middle = (0, 82)
            else:
                outline = [(44, 116), (68, 128), (92, 120), (152, 52), (160, 24), (146, 4), (62, 0), (42, 14), (38, 62)]
            cx, cz = middle
            return flip(s, spin([(cx + (x - cx) * grow, y, cz + (z - cz) * grow) for x, z in outline], n))

        outer = [shroud(y, g) for y, g in ((436, 0.80), (446, 0.90), (486, 0.99), (552, 1.04))]
        if k.fine:
            f = k.hull(outer, f"cowl {n} {s}", DUSK, size=34, busy=0.3, bolts=False)
        k.loft("Titanium", [*outer[:1], *([shroud(552, 0.98)] if k.fine else outer[1:]), shroud(552, 0.56), shroud(500, 0.58), shroud(436, 0.70)], 0.03, True)
        k.loft("Ink", [shroud(500, 0.62), shroud(506, 0.62)])
        rim = [shroud(434, 0.80), shroud(441, 0.83), shroud(441, 0.68), shroud(434, 0.70)]
        k.loft("Titanium", rim, 0, True)
        if not k.fine:
            quad = [outer[2][2], outer[2][3], outer[3][3], outer[3][2]]
            f = {(2, 2): Face(*quad, tuple(quad[0][i] - shroud(486, 0)[0][i] for i in range(3)))}
        if n:
            for i in (2, 6) if k.fine else ():
                k.band(OCHRE, f[2, i], (0.15, 0.2, 0.85, 0.75), 4.2)
            continue
        # The outboard flank of the cowl is painted, as on the original.
        k.paint(OCHRE, f[2, 2], [(0.18, 0.10), (0.94, 0.02), (0.94, 0.80), (0.30, 0.62)], 4.4)
        if k.fine:
            for u in (0.0, 0.5):
                k.clutter(f[2, 0 if u else 1], (0.1, 0.1, 0.9, 0.9), f"cowl {s} {u}", 13, 2.6, 5, DUSK, 0.7)
            for i in range(5):
                x = s * (62 + 14 * i)
                k.beam("Titanium", (x, 466, 16), (x, 466, 92 - 13 * i), 3.4, 9)


# Length of the freight bay: three containers per row.
BAY = (556, 1016)


def lobe(k, n):
    k.group = "04 cargo lobes"
    y0, y1 = BAY

    def section(y, k0=1.0):
        return [(-62, y, 206 * k0), (62, y, 206 * k0), (71, y, 190 * k0), (68, y, 180 * k0), (32, y, 66), (-32, y, 66), (-68, y, 180 * k0), (-71, y, 190 * k0)]

    rows = [spin(section(y), n) for y in (y0, 712, 866, y1)]

    def paint(j, i):
        return {0: NAVY, 1: "Lagoon", 7: "Lagoon"}.get(i, DUSK)

    f = k.hull(rows, f"lobe {n}", paint, size=40, busy=0.3, skip={(j, i) for j in range(3) for i in (3, 5)}, base="Titanium", ends=("Titanium", "Titanium"))
    k.edging("Titanium", rows, (0, 1), 4)
    for j in range(3):
        back = f[j, 0]
        # A long broken yellow line follows the outer face of every lobe.
        k.band(OCHRE, back, (0.60, 0.02, 0.69, (0.985, 0.62, 0.90)[j]), 4.0)
        if j == 0:
            k.band(OCHRE, back, (0.0, 0.30, 0.60, 0.345), 4.0)
        k.clutter(back, (0.06, 0.10, 0.36, 0.86), f"back {n} {j}", 30, 3, 7, (("Lagoon", 0.5), ("Titanium", 0.5)), 0.5)
        k.louvre(back, (0.76, 0.18, 0.94, 0.42), 7, high=4.6)
        for i in (1, 7):
            if j == 1:
                k.band(OCHRE, f[j, i], (0.12, 0.10, 0.88, 0.40), 4.0)
            k.windows(f[j, i], (0.25, 0.56, 0.75, 0.94), 8, f"edge {n} {i} {j}", lit=0.5, high=3.6)
    # Containers stand on both flared walls, corrugated and strapped down.
    for w in (-1, 1):
        for j in range(3):
            a, b = y0 + 10 + j * 151, y0 + 10 + (j + 1) * 151 - 12
            quad = spin([(w * 68, a, 179), (w * 34, a, 72), (w * 34, b, 72), (w * 68, b, 179)], n)
            out = spin([(w, 0, -0.3)], n)[0]
            wall = Face(*quad, out)
            k.patch("Ceramic" if not k.fine else "Ink", wall, [(0, 0), (1, 0), (1, 1), (0, 1)], -1, 15, 0)
            top = raised(wall, 14.4)
            k.skin(top, f"box {n} {w} {j}", 27, (0.0, 0.0, 1.0, 1.0), FREIGHT, 3, 0.45, False)
            if not k.fine:
                continue
            for u, v, m, t in ((0.0, 0.0, 1.0, 0.035), (0.0, 0.965, 1.0, 1.0), (0.0, 0.035, 0.05, 0.965), (0.95, 0.035, 1.0, 0.965)):
                k.tile("Titanium", top, (u, v, m, t), 0.6, 5.4, 0.01)
            for v in (0.32, 0.66):
                k.tile(UMBER, top, (0.05, v, 0.95, v + 0.025), 0.6, 5.0, 0)
            for i in range(9):
                v = 0.10 + 0.095 * i
                k.tile("Ceramic", top, (0.10, v, 0.40, v + 0.03), 0.6, 4.6, 0)
            for v in (0.0, 0.93):
                k.tile(OCHRE, top, (0.0, v, 0.13, v + 0.07), 0.6, 6.2, 0)
            # Clamps hold the outer edge to the lobe.
            for v in (0.25, 0.75):
                y = a + (b - a) * v
                k.beam("Titanium", *spin([(w * 70, y, 186), (w * 80, y, 174)], n), 6, 5)


def rail(k, n):
    """The blue service beam at the bottom of a notch."""
    k.group = "05 notch rails"
    y0, y1 = 540, 1030

    def section(y):
        return [(-17, y, 126), (17, y, 126), (25, y, 118), (36, y, 62), (-36, y, 62), (-25, y, 118)]

    rows = [spin(section(y), n + 0.5) for y in (y0, 712, 866, y1)]
    f = k.hull(rows, f"rail {n}", lambda j, i: ("Lagoon", "Lagoon", DUSK, DUSK, DUSK, "Lagoon")[i], size=40, busy=0.3)
    for j in range(3):
        k.band(OCHRE, f[j, 0], (0.30, 0.0, 0.70, 0.87), 4.0)
        for i in (2, 4):
            for a, b in ((0.18, 0.30), (0.44, 0.56), (0.70, 0.82)):
                k.band("Titanium", f[j, i], (a, 0.0, b, 1.0), 8, 1, False)
        k.clutter(f[j, 0], (0.05, 0.88, 0.95, 0.98), f"rail {n} {j}", 12, 5, 10, "Lagoon", 1)
        k.windows(f[j, 1], (0.2, 0.1, 0.8, 0.5), 8, f"rail {n} {j}", lit=0.6)


def stern(k):
    k.group = "06 after bulkhead"

    def plate(y, g, notch):
        corners = []
        for n in LOBES:
            corners += spin([(-62 * g, y, 206 * g), (62 * g, y, 206 * g), (70 * g, y, 190 * g)], n)
            corners += spin([(0, y, notch)], n + 0.5)
            corners += spin([(-70 * g, y, 190 * g)], n + 1)
        return corners

    rows = [plate(1018, 0.985, 156), plate(1046, 0.985, 156), plate(1082, 0.70, 104)]
    f = k.hull(rows, "after", lambda j, i: ("Lagoon" if i % 5 == 0 else "Titanium") if j == 0 else DUSK, size=40, busy=0.5, ends=("Titanium", "Titanium"))
    for n in LOBES:
        k.band(OCHRE, f[0, 5 * n], (0.10, 0.25, 0.90, 0.75), 4.2)
        for i, key in ((1, "a"), (2, "b"), (3, "c")):
            k.louvre(f[1, 5 * n + i], (0.30, 0.25, 0.70, 0.70), 6, high=4.6)
        k.clutter(f[1, 5 * n], (0.12, 0.12, 0.88, 0.9), f"after {n}", 20, 3, 8, DUSK, 0.8)
        # Stiffening ribs fill the triangular ends of the freight bay.
        for t in range(5 if k.fine else 0):
            q = 72 + 15 * t
            wide = 8 + 11 * t
            k.beam("Titanium", *spin([(-wide, 1015, q), (wide, 1015, q)], n + 0.5), 4, 7)
    k.ring("Titanium", (0, 1090, 0), 62, 30, 26, "y", 0.02, 32)
    k.drum(UMBER, (0, 1108, 0), 44, 60, "y", 0, 28)
    for i in range(3 if k.fine else 0):
        k.ring("Titanium", (0, 1106 + 11 * i, 0), 50, 40, 5, "y", 0, 28)

    k.group = "07 drive blocks"
    for n in LOBES:
        def section(y, low, high, inner, outer):
            return [(-outer * 0.8, y, high), (outer * 0.8, y, high), (outer, y, high - 12), (inner, y, low), (-inner, y, low), (-outer, y, high - 12)]

        rows = [spin(section(*r), n) for r in ((1094, 30, 74, 20, 30), (1132, 26, 142, 26, 50), (1204, 40, 146, 34, 54), (1222, 48, 138, 34, 48))]
        f = k.hull(rows, f"drive {n}", lambda j, i: (DECK, NAVY, DECK, DUSK, DECK, NAVY)[i], size=36, busy=0.4, ends=("Titanium", "Titanium"))
        for face, box in ((f[1, 0], (0.36, 0.10, 0.64, 0.90)),):
            u0, v0, u1, v1 = box
            k.paint(OCHRE, face, [(0.46, v0), (0.54, v0), (u1, v1), (u0, v1)], 4.0)
        for i in (2, 5):
            face = f[1, i]
            k.paint(OCHRE, face, [(0.30, 0.10), (0.42, 0.10), (0.62, 0.90), (0.20, 0.90)] if i == 2 else [(0.05, 0.2), (0.95, 0.2), (0.95, 0.5), (0.05, 0.5)], 4.0)
            if i == 2:
                k.louvre(face, (0.70, 0.2, 0.92, 0.8), 6, high=4.6)
        k.louvre(f[1, 4], (0.12, 0.2, 0.34, 0.8), 6, high=4.6)
        k.paint(OCHRE, f[1, 4], [(0.62, 0.10), (0.74, 0.10), (0.82, 0.90), (0.42, 0.90)], 4.0)
        (x, y, z), = spin([(0, 1246, DRIVE)], n)
        k.exhaust(x, y, z, 33, 40, "Titanium", 18)
        k.beam("Titanium", *spin([(0, 1070, 60), (0, 1150, 60)], n), 26, 20, 0.02)
        for w in (-1, 1):
            k.pipe(UMBER, spin([(w * 16, 1070, 52), (w * 24, 1100, 66), (w * 30, 1140, 76)], n), 6)
            if k.fine:
                k.beam("Titanium", *spin([(w * 40, 1218, 118), (w * 34, 1246, 108)], n), 8, 6)


def rigging(k):
    k.group = "08 aerials"
    k.mast(9, 236, 46, 34, 1.0)
    k.box("Titanium", (30, 990, 207), (26, 40, 8), 0.02)
    k.box("Signal", (0, 566, 208), (10, 6, 5))
    for s in (-1, 1):
        (x, y, z), = spin([(0, 566, 208)], s)
        k.box("Signal", (x, y, z), (6, 6, 6))
        k.beam("Titanium", *flip(s, [(20, 330, -96), (52, 440, -84)]), 16, 18, 0.03)
        k.beam("Titanium", *flip(s, [(46, 380, -20), (62, 440, 10)]), 16, 18, 0.03)
        k.box("Pearl", (s * 52, 960, 207), (3, 70, 4))
    k.drum("Glass", (0, 70, -27), 9, 5, "z", 0, 16)


def build(fine=True):
    k = Dock(fine, ORIGIN, SCALE)
    head(k)
    spine(k)
    nose_wedges(k)
    for n in LOBES:
        lobe(k, n)
        rail(k, n)
    stern(k)
    rigging(k)
    return k

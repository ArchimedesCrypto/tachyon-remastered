"""Battleaxe. A like-for-like modern rebuild of the Bora fighter, authored from scratch.

The planform and heights follow proportions measured by eye from reference pictures: an offset
armoured head beside a narrow cockpit, two booster nacelles, a tall swept axe-blade fin, a long
tapering tail boom, drooping wings with a gun pod at each tip and a ventral thruster whose struts
brace the pods from below. All meshes, panel layouts and finishes are original. Nothing is read
from an installed game.

Stations are in layout units of 1.104 cm. Y starts at the tip of the cockpit.
"""

from math import cos, sin, tau

from .bora_heavy import RUST, STEEL, TILING, lerp, oval, weather
from .sable import Face, both, flip
from .warhammer import ProfileForge

ORIGIN = (572.0, -8.0)  # Layout station and height placed at the studio origin.
GUN = (447.0, -200.0)
KEEL = -205.0
TAIL = -6.0
PALE = (("Ceramic", 0.62), ("Titanium", 0.3), ("Brass", 0.08))

__all__ = ["TILING", "build", "dress"]


def dress(paints):
    weather(paints, 27101, palette=("453524", "3e3938", "555038"))


def head(k):
    """The wide armoured block to starboard, with a raked window and one mustard hatch."""
    k.group = "01 armoured head"
    rows = [
        [(14, 33, -100), (13, 31, -64), (-83, 73, -64), (-86, 74, -80), (-81, 76, -100)],
        [(14, 92, -116), (13, 88, -8), (-91, 92, -20), (-99, 93, -62), (-94, 96, -114)],
        [(14, 185, -128), (13, 190, 46), (-98, 186, 17), (-111, 182, -50), (-104, 180, -122)],
        [(14, 272, -128), (13, 272, 60), (-103, 264, 22), (-113, 260, -50), (-106, 256, -122)],
    ]
    if not k.fine:
        rows = [[(x, y, z - (3 if z < -90 else 0)) for x, y, z in row] for row in rows]
    f = k.hull(
        rows, "head", skip=((0, 1), (1, 1)), ends=("Brass", False), trim=(1, 2, 4), size=48, busy=0.5
    )
    # The rust brow under the glass keeps one yellow tow mark.
    window, roof = f[0, 1], f[1, 1]
    k.skin(window, "head brow", 60, (0, 0, 1, 0.16), RUST, busy=0)
    k.tile("Ink", window, (0, 0.16, 1, 1), -0.6, 1.4, 0)
    k.tile("Glass", window, (0.09, 0.25, 0.91, 0.90), 1.0, 3.2, 0.008)
    k.frame("Brass", window, (0.03, 0.17, 0.97, 0.97), 5.0, 5.2)
    if k.fine:
        for u in (0.36, 0.64):
            k.tile("Titanium", window, (u - 0.014, 0.2, u + 0.014, 0.95), 0.6, 4.6, 0.006)
        for i in range(4):
            u = 0.15 + 0.06 * i
            k.tile("Drive" if i % 2 else "Signal", window, (u, 0.36, u + 0.03, 0.41), 0.8, 3.6, 0)
    # The roof carries a dark margin, the mustard hatch and a coupling.
    k.skin(roof, "head roof", 44, (0, 0, 1, 1), STEEL, busy=0.1)
    k.tile("Ink", roof, (0.3, 0.17, 0.86, 0.60), 0.6, 3.0, 0.006)
    k.hatch(roof, (0.34, 0.21, 0.82, 0.56), "Ochre", 5.0)
    if k.fine:
        for i in range(3):
            k.tile("Ink", roof, (0.44 + 0.1 * i, 0.30, 0.49 + 0.1 * i, 0.47), 1, 5.3, 0)
    k.tile("Ink", roof, (0.36, 0.66, 0.92, 0.985), 0.6, 3.2, 0.01)
    k.port_ring(roof, 0.64, 0.83, 13.5, 5.0)
    k.frame("Brass", roof, (0.0, 0.0, 1, 1), 4.0, 3.9)
    side = f[1, 2]
    k.louvre(side, (0.42, 0.28, 0.7, 0.78), 5, high=4.0)
    k.band("Ochre", f[1, 3], (0.74, 0.1, 0.95, 0.55))
    k.lamp(f[0, 2], 0.6, 0.5)


def cockpit(k):
    """The narrow pilot's gondola, which runs ahead of the head on the port side."""
    k.group = "02 cockpit"
    rows = [
        [(23, 3, -84), (24, 0, -48), (69, 0, -50), (74, 3, -62), (69, 5, -86)],
        [(21, 36, -104), (22, 33, -8), (72, 33, -11), (80, 35, -58), (76, 37, -104)],
        [(21, 88, -116), (22, 88, 8), (74, 88, 5), (86, 90, -52), (83, 90, -114)],
        [(21, 152, -124), (22, 150, 30), (74, 172, 22), (97, 170, -50), (94, 172, -120)],
        [(9, 272, -128), (10, 272, 60), (100, 264, 24), (113, 260, -50), (106, 256, -122)],
    ]
    dark = (("Titanium", 0.7), ("Brass", 0.3))

    def paint(j, i):
        return PALE if (j, i) in ((2, 1), (0, 1)) else dark if i == 0 else STEEL

    f = k.hull(rows, "cockpit", paint, skip=((1, 1),), ends=("Titanium", False), trim=(1, 2), size=44)
    roof, side = f[1, 1], f[1, 2]
    # Glass over a real recess: two framed panes above and one in the flank.
    k.tile("Ink", roof, (0, 0, 1, 1), -0.6, 0.8, 0)
    k.crew(48, 66, 1, 0.72)
    low = [(25, 35, -5), (70, 35, -8), (72, 86, 7), (25, 86, 10)]
    top = [(33, 45, 8), (62, 45, 6), (64, 84, 17), (33, 84, 19)]
    k.glazing(low, top, (0, 1, 2, 3), "Titanium", 3.6)
    lid = Face(top[0], top[1], top[2], top[3], (0, 0, 1))
    k.tile("Glass", lid, (0.02, 0.02, 0.98, 0.98), -0.6, 0.5, 0)
    if k.fine:
        k.beam("Titanium", (48, 45, 7.5), (48, 84, 18.5), 2.4, 2.8, 0.006)
        k.beam("Titanium", (32, 65, 13), (63, 65, 11.5), 2.2, 2.6, 0.006)
        for i in range(5):
            k.stud("Ink", f[0, 1], 0.12 + 0.19 * i, 0.12, 1.1, 3.4)
    k.tile("Ink", side, (0.12, 0.14, 0.88, 0.80), 0.6, 2.9, 0.006)
    k.tile("Glass", side, (0.18, 0.22, 0.82, 0.72), 0.6, 3.4, 0.008)
    k.frame("Titanium", side, (0.09, 0.09, 0.91, 0.85), 3.4, 4.4)
    back = f[3, 1]
    k.tile("Ink", back, (0.34, 0.32, 0.72, 0.62), 0.6, 3.3, 0.006)
    k.louvre(back, (0.37, 0.35, 0.69, 0.59), 5, high=4.4)
    k.louvre(f[2, 2], (0.3, 0.3, 0.62, 0.76), 4, high=4.0)
    k.lamp(f[0, 2], 0.45, 0.5, "Drive", 6, 4)
    k.band("Brass", f[2, 1], (0, 0.9, 1, 1.0), 3.6)


def spine(k):
    """Rusted fuselage deck, engine blocks and the dark radiators of the tail boom."""
    k.group = "03 fuselage"

    def section(y, a, za, b, zb, c, zc, d, zd):
        if not k.fine:
            za += 3 if y < 894 else .5
            zb += 2
            zd -= 6 if y >= 894 else 2
        return both([(a, y, za), (b, y, zb), (c, y, zc), (d, y, zd)])

    rows = [
        section(262, 34, 63, 98, 24, 110, -52, 70, -126),
        section(332, 38, 80, 112, 36, 118, -50, 80, -134),
        section(526, 46, 78, 94, 44, 104, -45, 66, -120),
        section(640, 58, 70, 91, 34, 88, -40, 50, -96),
        section(894, 47, 49, 64, 20, 60, -30, 38, -64),
        section(1095, 32, 28, 48, 9, 45, -23, 27, -38),
    ]

    def paint(j, i):
        # Sides: 0 and 6 shoulders, 1 and 5 flanks, 2 and 4 bilges, 3 belly, 7 deck.
        if i == 7:
            return RUST if j < 4 else PALE
        if j < 2:
            return RUST if i in (0, 6) else STEEL
        return PALE if i in (0, 6) else STEEL

    f = k.hull(rows, "boom", paint, size=54, ends=(False, "Titanium"), trim=(0, 7), busy=0.45)
    for j, stations in ((2, (532, 640)), (3, (640, 694)), (3, (730, 889))):
        deck, y0, y1 = f[j, 7], rows[j][0][1], rows[j + 1][0][1]
        v0, v1 = ((y - y0) / (y1 - y0) for y in stations)
        for s in (-1, 1):
            w0, w1 = (rows[j][0][0] + (rows[j + 1][0][0] - rows[j][0][0]) * v for v in (v0, v1))
            # The radiators stay at a constant width while the deck around them narrows.
            half = (w0 + w1) / 2
            a, b = sorted((0.5 + s * 26 / half / 2, 0.5 + s * min(54, half - 1) / half / 2))
            box = (a, v0, b, v1)
            k.louvre(deck, box, max(3, round((stations[1] - stations[0]) / 9)), "Ink", False, 0.5, 4.6)
            k.frame("Brass", deck, box, 2.6, 5.2)
    aft = f[4, 7]
    k.band("Ochre", aft, (0.36, 0.0, 0.64, 1.0), 3.7, 4)
    k.band("Brass", f[3, 7], (0.02, 0.0, 0.98, 0.022), 3.8)
    k.band("Brass", f[3, 7], (0.02, 0.215, 0.98, 0.34), 3.6)
    k.band("Brass", f[3, 7], (0.02, 0.965, 0.98, 1.0), 4.2)
    for i in (0, 6):
        k.louvre(f[3, i], (0.2, 0.2, 0.8, 0.3), 5, high=4.0)
        k.hatch(f[4, i], (0.2, 0.25, 0.8, 0.42), "Titanium")
        k.band("Ochre", f[4, 1 if i == 0 else 5], (0.05, 0.72, 0.95, 0.77), 3.5)
        k.band("Ochre", f[4, 1 if i == 0 else 5], (0.05, 0.93, 0.95, 0.97), 3.5)
    # The mustard stinger is the main thruster.
    k.exhaust(0, 1146, TAIL, 30, 62, "Ochre")

    k.group = "04 engine blocks"
    for s in (-1, 1):

        def block(y, w, z, foot=2.0):
            if not k.fine:
                z += 2
                w += 1
            return [
                (42, y, z - 14),
                (62, y, z),
                (62 + 0.42 * w, y, z - 3),
                (62 + 0.86 * w, y, z - 30),
                (62 + w, y, z - 62),
                (62 + 0.9 * w, y, -foot - 14),
                (42, y, -foot),
            ]

        for name, table in (
            ("fore", ((276, 44, 74), (296, 72, 98), (356, 76, 104), (370, 66, 92))),
            ("aft", ((380, 66, 92), (392, 76, 104), (440, 70, 98), (492, 34, 80))),
        ):
            g = k.hull([block(*row) for row in table], "block " + name, RUST, s, 40, 0.5, ends=("Brass", "Brass"))
            k.frame("Brass", g[1, 1], (0.04, 0.04, 0.96, 0.96), 4, 4.6)
            k.hatch(g[1, 2], (0.16, 0.16, 0.84, 0.84), "Brass", 4.6)
        k.loft(
            "Ink",
            [flip(s, [(44, y, 92), (116, y, 70), (128, y, 34), (128, y, -10), (44, y, -10)]) for y in (364, 386)],
        )
        # Pressed ribs fold down from the blocks to the boom.
        for i in range(3 if k.fine else 0):
            y = 500 + 12 * i
            k.beam("Brass", *flip(s, ((52, y, 80), (98 - 3 * i, y + 26, 44))), 5, 6, 0.012)
        k.pipe("Titanium", [(120, 268, 24), (134, 300, 24), (136, 440, 20), (104, 520, 22)], 4.6, s)
        k.pipe("Brass", [(120, 268, 14), (140, 300, 14), (142, 446, 10), (108, 530, 10)], 4.6, s)


def fin(k):
    """The axe blade: steel leading panel, mustard center and a dark tip over a rusted pylon."""
    k.group = "05 fin pylon"
    rows = [
        both([(5, 152, 82), (13, 156, 56), (16, 160, 46)]),
        both([(14, 210, 106), (26, 206, 60), (30, 206, 50)]),
        both([(17, 336, 158), (34, 310, 86), (38, 306, 66)]),
        both([(17, 470, 138), (34, 460, 92), (38, 460, 70)]),
        both([(12, 566, 124), (28, 568, 88), (32, 568, 66)]),
        both([(5, 662, 82), (14, 662, 72), (18, 662, 62)]),
    ]
    if not k.fine:
        rows = [[(x * 1.07, y, z) for x, y, z in row] for row in rows]
    k.hull(rows, "pylon", RUST, size=46, busy=0.4, trim=(0, 5), ends=("Brass", "Brass"))
    if k.fine:
        # Raised chevron ribs under the blade.
        for s in (-1, 1):
            for lift in (0, 1):
                a, b, c = (22, 215, 88 - 17 * lift), (27, 336, 132 - 20 * lift), (22, 556, 112 - 16 * lift)
                k.beam("Brass", *flip(s, (a, b)), 5, 6, 0.014)
                k.beam("Brass", *flip(s, (b, c)), 5, 6, 0.014)

    k.group = "06 axe fin"

    def rib(y0, z0, w0, y1, z1, w1):
        # Include the raised blade skins in the single distant rib.
        if not k.fine:
            w0 += 1.35
            w1 += 1.85
            z1 += 2
        return [(-w0, y0, z0), (-w1, y1, z1), (w1, y1, z1), (w0, y0, z0)]

    # Foot station, height and half-width, then the same for the crest.
    rows = [
        rib(150, 64, 3, 153, 105, 2),
        rib(206, 92, 15, 240, 191, 6),
        rib(364, 160, 23, 361, 262, 9),
        rib(544, 126, 23, 531, 301, 9),
        rib(566, 122, 12, 612, 303, 6),
        rib(582, 142, 4, 719, 306, 2),
    ]

    def paint(j, i):
        if i == 1:
            return "Brass"
        return "Ochre" if j == 2 and i in (0, 2) else (("Titanium", 0.86), ("Brass", 0.14))

    f = k.hull(rows, "blade", paint, size=60, busy=0.25, trim=(1, 2), ends=("Titanium", "Brass"))
    for i in (0, 2):
        u = (lambda t: t) if i == 0 else (lambda t: 1 - t)

        def mark(finish, face, spots, high, u=u):
            k.paint(finish, face, [(u(a), b) for a, b in spots], high)

        # Three grey tapers cut the aft half of the mustard panel.
        gold = f[2, i]
        for v, tip, w in ((0.50, 0.44, 0.062), (0.655, 0.26, 0.055), (0.80, 0.16, 0.05)):
            mark("Titanium", gold, [(tip, v + 0.02), (tip, v + 0.032), (1, v + w), (1, v)], 3.7)
        k.tile("Brass", gold, (0, 0, 0.05, 1) if i == 0 else (0.95, 0, 1, 1), 0.6, 4.4, 0.01)
        nose = f[1, i]
        a, b = sorted((u(0.12), u(0.86)))
        k.frame("Brass", nose, (a, 0.08, b, 0.92), 3.0, 4.0)
        # Three round fittings climb the dark tip.
        for face, spots in ((f[3, i], ((0.60, 0.56),)), (f[4, i], ((0.86, 0.40), (0.66, 0.24)))):
            for p, v in spots:
                k.port_ring(face, u(p), v, 8.5, 4.6)


# Center line, height, half-width and paint of the booster behind its yellow lip.
BOOST = (
    (143, 156, -66, 32, "Ink"),
    (186, 156, -66, 53, "Brass"),
    (226, 154, -66, 58, "Brass"),
    (232, 153, -66, 46, "Ceramic"),
    (330, 147, -64, 40, "Brass"),
    (386, 142, -62, 37, "Ink"),
    (392, 141, -61, 34, "Brass"),
    (444, 131, -59, 33, "Ceramic"),
    (546, 118, -54, 30, "Brass"),
    (602, 111, -50, 20, None),
)


def nacelle(k, s):
    k.group = "07 nacelle port" if s > 0 else "08 nacelle starboard"
    rows = [oval(x, y, z, w if k.fine else w + 2) for y, x, z, w, _ in BOOST]

    def paint(j, i):
        name = BOOST[j][4]
        return PALE if name == "Ceramic" else name

    f = k.hull(rows, "nacelle", paint, s, 44, 0.35, trim=range(8) if k.fine else (), ends=("Brass", "Brass"))
    k.muzzle("Ochre", s * 156, 96, -66, 23, 33, 50)
    for i in range(8):
        # Mesh behind the open ribs of the forward cone.
        k.tile("Ink", f[0, i], (0.12, 0.08, 0.88, 0.92), 0.4, 2.8, 0.004)
        if k.fine:
            for n in range(4):
                v = 0.2 + 0.18 * n
                k.tile("Titanium", f[0, i], (0.14, v, 0.86, v + 0.035), 0.6, 3.5, 0)
            for u in (0.36, 0.62):
                k.tile("Titanium", f[0, i], (u, 0.1, u + 0.04, 0.9), 0.6, 3.3, 0)
            if i % 2 == 0:
                k.louvre(f[3, i], (0.24, 0.24, 0.76, 0.46), 4, high=3.6)
                k.hatch(f[7, i], (0.2, 0.2, 0.8, 0.5), "Titanium", 3.8)
            k.slots(f[8, i], (0.3, 0.2, 0.7, 0.7), 2)
    for y, x, z, w in ((330, 147, -64, 42), (386, 142, -62, 39), (446, 131, -59, 35), (546, 118, -54, 32)):
        k.lathe(
            "Brass",
            (s * x, 0, z),
            "y",
            [(y - 4, w * 1.1), (y + 4, w * 1.1), (y + 4, w * 0.9), (y - 4, w * 0.9)],
            24,
            0.01,
        )
    # Shoulder clamps hold the booster to the fuselage.
    for y in (262, 420):
        k.box("Titanium", (s * 112, y, -34), (44, 26, 34), 0.02)
        k.box("Brass", (s * 112, y, -22), (30, 34, 26), 0.02)


def wing(k, s):
    side = "port" if s > 0 else "starboard"
    k.group = "09 wing root " + side
    rows = [
        [(88, y, -86), (x - 14, y, -96), (x, y, -104), (x - 6, y, -118), (88, y, -132)]
        for y, x in ((222, 208), (300, 259), (466, 224), (588, 168), (650, 106))
    ]
    if not k.fine:
        rows = [[(x, y, z + (2 if i < 2 else -2)) for i, (x, y, z) in enumerate(row)] for row in rows]
    f = k.hull(rows, "root", PALE, s, 58, 0.4, ends=("Titanium", "Titanium"), trim=(1, 2))
    k.louvre(f[1, 0], (0.60, 0.3, 0.86, 0.62), 6, upright=False, high=4.0)
    k.hatch(f[2, 0], (0.42, 0.2, 0.8, 0.6), "Titanium")

    k.group = "10 wing " + side

    def rib(x, lead, trail, z, thick):
        if not k.fine:
            thick += 3
        chord = trail - lead
        return [
            (x, lead, z - 0.35 * thick),
            (x, lead + 0.10 * chord, z + 0.5 * thick),
            (x, lead + 0.52 * chord, z + 0.56 * thick),
            (x, trail, z + 0.15 * thick),
            (x, trail - 2, z - 0.35 * thick),
            (x, lead + 0.12 * chord, z - 0.75 * thick),
        ]

    # Slightly swept ribs follow the plan of the leading and trailing edges.
    rows = [rib(196, 212, 398, -104, 26), rib(262, 262, 402, -124, 25), rib(414, 381, 466, -174, 22)]

    def paint(j, i):
        if i in (0, 1):
            return "Ochre"
        return RUST if i == 2 else STEEL

    if not k.fine:
        rows = [[(x, y + (2 if i in (3, 4) else 0), z) for i, (x, y, z) in enumerate(row)] for row in rows]
    f = k.hull(rows, "wing", paint, s, 60, 0.2, trim=(3,), ends=(False, "Titanium"))
    if k.fine:
        for j in (0, 1):
            k.tile("Titanium", f[j, 2], (0.03, 0.10, 0.36, 0.95), 0.6, 3.4, 0.01)
            k.band("Brass", f[j, 1], (0.93, 0, 1, 1), 3.6, 3)
            k.band("Titanium", f[j, 1], (0.84, 0, 0.87, 1), 3.5, 3)
        k.slots(f[1, 2], (0.55, 0.22, 0.85, 0.36), 3)
        k.port_ring(f[0, 2], 0.72, 0.62, 9, 4.2)
    # The actuator stands above the wing even at a distance.
    actuator = flip(s, [(230, 392, -100), (320, 420, -128), (404, 452, -156)])
    for a, b in zip(actuator, actuator[1:]):
        k.beam("Titanium", a, b, 6, 6, 0.012)
    for x, y, z in ((250, 400, -108), (322, 422, -130), (392, 448, -153)):
        k.box("Brass", (s * x, y, z), (12, 16, 14), 0.02)
    k.lamp(f[1, 1], 0.45, 0.93)


def gun(k, s):
    """A pod at the wingtip: accelerator needle, ribbed sleeve, armour and a caged thruster."""
    k.group = "11 gun port" if s > 0 else "12 gun starboard"
    x, z = GUN
    c = (s * x, 0, z)
    k.lathe("Ochre", c, "y", [(196, 4.2), (258, 11), (292, 12)], 20, 0.004, False)
    k.lathe("Titanium", c, "y", [(155, 0.9), (180, 2.4), (200, 4.6), (204, 4.6)], 16, 0, False)
    k.lathe(
        "Titanium", c, "y", [(268, 25), (274, 27), (366, 27), (366, 16), (300, 17), (268, 21.5)], 32, 0.008
    )
    k.drum("Ink", (s * x, 306, z), 18, 14, "y", 0, 24)
    k.ring("Brass", (s * x, 271, z), 28, 21, 6, "y", 0.008, 32)
    if k.fine:
        for i in range(5):
            k.ring("Ink", (s * x, 286 + 11 * i, z), 28.4, 24, 5.2, "y", 0.006, 32)
        for i in range(3):
            k.beam("Ink", (s * x - 20 + 20 * i, 276, z + 27 - 6 * (i != 1)), (s * x - 20 + 20 * i, 338, z + 27 - 6 * (i != 1)), 4, 4, 0.006)
    k.ring("Ceramic", (s * x, 351, z), 29.5, 20, 15, "y", 0.012, 32)

    table = (
        (360, 30, "Ink"),
        (368, 47, "Ceramic"),
        (554, 48, "Brass"),
        (602, 48, "Titanium"),
        (606, 44, "Titanium"),
        (646, 43, None),
    )

    def paint(j, i):
        name = table[j][2]
        return PALE if name == "Ceramic" else (("Titanium", 0.8), ("Brass", 0.2)) if name == "Titanium" else name

    rows = [oval(x, y, z, w if k.fine else w + 1.6) for y, w, _ in table]
    f = k.hull(rows, "gun", paint, s, 50, 0.6, trim=range(8) if k.fine else (), ends=("Ink", "Titanium"))
    top = f[1, 1]
    k.slots(top, (0.2, 0.16, 0.8, 0.42), 3)
    k.hatch(top, (0.18, 0.56, 0.82, 0.86), "Titanium", 4.0)
    for i in (0, 2, 3, 7):
        k.louvre(f[1, i], (0.25, 0.3, 0.75, 0.5), 5, upright=False, high=3.8)
    if k.fine:
        for i in range(8):
            k.slots(f[2, i], (0.18, 0.16, 0.82, 0.84), 3)
        for i in (0, 2):
            k.lamp(f[1, i], 0.5, 0.75)
    for y in (556, 602):
        k.lathe("Ink", c, "y", [(y - 3, 53), (y + 3, 53), (y + 3, 44), (y - 3, 44)], 8 * 4, 0.006)
    # Open fingers cage the burning nozzle.
    k.exhaust(s * x, 676, z, 35, 34)
    k.ring("Titanium", (s * x, 688, z), 40, 34.5, 8, "y", 0.01, 36)
    k.ring("Brass", (s * x, 648, z), 43, 34, 6, "y", 0.008, 36)
    for i in range(12):
        q = tau * (i + 0.5) / 12
        a, b = 38.6 * cos(q), 38.6 * sin(q)
        k.beam("Ceramic", (s * x + a, 646, z + b), (s * x + a * 0.985, 688, z + b * 0.985), 7, 5, 0.012)


def keel(k):
    """The ventral thruster hangs below the hull and braces both gun pods."""
    k.group = "13 ventral pylon"
    rows = [
        [(-26, 214, z), (0, 186, z), (26, 214, z), (30, 372, z), (0, 432, z), (-30, 372, z)]
        for z in (-100, -140, -178)
    ]
    if not k.fine:
        rows = [[(x * 1.07, y, z) for x, y, z in row] for row in rows]
    k.hull(rows, "neck", STEEL, size=50, busy=0.4, trim=(1,))

    k.group = "14 ventral thruster"
    table = ((172, 36, "Ochre"), (216, 42, "Titanium"), (232, 42, "Titanium"), (372, 41, "Brass"), (396, 38, "Titanium"), (420, 34, None))

    def paint(j, i):
        name = table[j][2]
        return STEEL if name == "Titanium" else name

    rows = [oval(0, y, KEEL, w if k.fine else w + 1.8) for y, w, _ in table]
    f = k.hull(rows, "ventral", paint, 1, 48, 0.5, trim=range(8) if k.fine else (), ends=("Ochre", "Titanium"))
    k.muzzle("Ochre", 0, 142, KEEL, 27, 37, 34)
    for i in (0, 2, 4, 6):
        k.louvre(f[2, i], (0.22, 0.15, 0.78, 0.4), 6, upright=False, high=3.8)
    k.exhaust(0, 458, KEEL, 31, 44)
    # A square keel plate closes the bottom.
    rows = [
        [(-16, 196, z), (0, 180, z), (16, 196, z), (18, 372, z), (0, 396, z), (-18, 372, z)]
        for z in (-236, -270)
    ]
    rows.append([(-9, 192, -306), (0, 182, -306), (9, 192, -306), (10, 380, -302), (0, 392, -302), (-10, 380, -302)])
    if not k.fine:
        rows = [[(x * 1.18, y, z) for x, y, z in row] for row in rows]
    f = k.hull(rows, "keel", STEEL, size=50, busy=0.3, ends=(False, "Titanium"), trim=(1,))
    if k.fine:
        for i in (2, 5):
            k.band("Ochre", f[0, i], (0.06, 0.1, 0.2, 0.9))
            k.louvre(f[0, i], (0.5, 0.2, 0.75, 0.8), 6, high=3.8)

    for s in (-1, 1):
        k.group = "15 strut port" if s > 0 else "16 strut starboard"

        def rib(x, lead, trail, z, thick, tilt=0.0):
            if not k.fine:
                thick += 3
            return [
                (x, lead, z - 0.1 * thick),
                (x + tilt, lead + 10, z + 0.6 * thick),
                (x + tilt, trail - 6, z + 0.5 * thick),
                (x, trail, z - 0.1 * thick),
                (x, trail - 8, z - 0.5 * thick),
                (x, lead + 14, z - 0.55 * thick),
            ]

        rows = [rib(28, 262, 398, -240, 26), rib(180, 344, 484, -264, 26), rib(352, 434, 594, -296, 28)]

        def shade(j, i):
            return "Brass" if i in (0, 5) else STEEL

        f = k.hull(rows, "strut", shade, s, 60, 0.25, trim=(1, 2), ends=(False, "Titanium"))
        k.slots(f[1, 1], (0.3, 0.3, 0.7, 0.42), 4)
        k.hatch(f[0, 1], (0.25, 0.45, 0.75, 0.75), "Titanium")
        # The elbow turns up to meet the gun.
        rows = [
            [(346, 432, -306), (352, 444, -282), (352, 588, -282), (346, 598, -306)],
            [(384, 440, -296), (380, 452, -270), (380, 584, -270), (384, 592, -296)],
            [(430, 456, -248), (414, 464, -232), (414, 574, -232), (430, 582, -248)],
        ]
        if not k.fine:
            # Include both trim rails on the upward turn.
            rows = [[(x, y, z + (-2 if i in (0, 3) else 2)) for i, (x, y, z) in enumerate(row)] for row in rows]
        f = k.hull(rows, "elbow", lambda j, i: PALE if i == 3 else "Brass" if i == 0 else STEEL, s, 60, 0.2, ends=("Titanium", False), trim=(0, 3))
        k.louvre(f[1, 1], (0.3, 0.3, 0.7, 0.6), 5, high=3.6)
        k.pipe("Titanium", [(40, 408, -228), (180, 490, -252), (346, 600, -284)], 5, s)


# Far shells include the thickness of omitted trim. Values are span scale,
# height scale and vertical offset in metres, keyed by assembly number.
FAR_TRIM = {
    4: (1.005, 1.015, -.013),  # engine blocks
    5: (1, 1.08, -.07),        # pylon
    6: (.98, 1, -.008),        # blade
    7: (1, 1, .008),
    8: (1, 1, .008),
    9: (1.01, 1.03, .033),     # root
    10: (.995, 1, .008),
}


def section(group, point):
    """Loft the assembled plating and fittings together in studio metres."""
    x, y, z = point
    r = abs(x)
    side = 1 if x >= 0 else -1
    if group <= 2:
        if group == 1:
            y -= lerp(((-5.6, .1), (-5, 0)), y)[0]
        z -= lerp(((-6, .09), (-5, .05), (-4, 0)), y)[0] * max(0, min(1, z + 1))
    elif group == 3:
        # Boom underside and dorsal rail converge at the exhaust.
        low, high = lerp(((-2, 0, 0), (-.55, .13, 0), (.6, -.06, 0),
                          (1.75, -.04, -.14), (2.9, -.09, -.26),
                          (4, -.18, -.26), (5.2, -.13, -.19), (6.34, 0, 0)), y)
        z += lerp(((-.45, low), (.45, high)), z)[0]
        x *= lerp(((.75, 1), (3.55, .95)), y)[0]
    elif group == 4:
        z *= 1 + lerp(((.7, .23), (1.55, .045)), r)[0]
    elif group in (5, 6):
        y -= lerp(((-4.7, .32), (-3.8, .42), (-2.85, 0)), y)[0]
        z += lerp(((-4, 0), (-2, -.06), (-.5, -.14), (.5, -.04)), y)[0]
    elif group in (7, 8):
        x -= side * lerp(((-5.3, .06), (-4.5, 0)), y)[0]
    elif group in (9, 10):
        y -= lerp(((1, .27), (4.5, -.065)), r)[0]
        z += lerp(((1.1, 0), (2.89, .095), (4.57, -.08)), r)[0]
    elif group in (11, 12):
        z = -2.12 + (z + 2.12) * .88
        y += lerp(((1.15, 0), (1.32, .1)), y)[0]
    elif group == 14:
        z -= lerp(((-4.3, .13), (-3.8, .08), (-2.85, 0), (-2.5, .02), (-1.7, .14), (-1.26, 0)), y)[0]
    elif group >= 15:
        z += lerp(((.3, -.09), (1.99, -.135), (3.89, -.04), (4.23, -.03), (4.7, .13)), r)[0]
        y -= lerp(((1.99, .04), (3.89, .29), (4.75, 0)), r)[0]
    return x, y, z


def build(fine):
    k = ProfileForge(fine, ORIGIN, idle=True)
    k.sharp_caps.update(("05 fin pylon", "06 axe fin"))
    head(k)
    cockpit(k)
    spine(k)
    fin(k)
    keel(k)
    for sign in (-1, 1):
        nacelle(k, sign)
        wing(k, sign)
        gun(k, sign)
    return k.fit(section, FAR_TRIM)

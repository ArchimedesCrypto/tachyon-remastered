"""Phoenix. A like-for-like modern rebuild of the GalSpan heavy bomber, authored from scratch.

The silhouette follows proportions measured from reference screenshots: a long raised greenhouse
on a manta body that runs out into a ribbed tail, drooping canards with four lances below them,
and an engine boom each side carrying a wing swept hard aft. All meshes, panel layouts and
finishes are original. Nothing is read from an installed game.

Plans use the GalSpan layout units of 7.5 cm, with Y running aft. The nose is at 25. Heights are
in metres.
"""

from math import pi, sin

from .galspan import Hull, Spar, Surface, Vane, Yard, across, along, plan, strip, weather
from .wings import clamp, ease, trace

PITCH = 0.912
AXIS = -0.21
BOOM = 3.5 * PITCH
TILING = {"Ceramic": 0.24, "Titanium": 0.27, "Lagoon": 0.22, "Signal": 1 / PITCH}


def dress(paints):
    """Worn silver alloy, cool gunmetal and patchy teal for this hull. Runs inside Blender."""
    weather(paints, 58313, palette=("777778", "434345", "304a54"))


FUSELAGE = Hull(
    [
        (25, 0.35, -0.14, -0.16, -0.18, 0.2, -0.2),
        (28, 1.7, -0.04, -0.1, -0.17, 1.0, -0.22),
        (33, 3.3, 0.13, -0.04, -0.15, 1.9, -0.24),
        (38, 4.6, 0.3, 0.01, -0.14, 2.7, -0.25),
        (44, 5.7, 0.46, 0.06, -0.12, 3.6, -0.26),
        (52, 7.1, 0.61, 0.14, -0.08, 4.6, -0.26),
        (62, 8.6, 0.79, 0.27, -0.04, 5.6, -0.27),
        (72, 9.4, 1.04, 0.39, -0.04, 6.2, -0.29),
        (84, 9.7, 1.26, 0.51, 0.02, 6.4, -0.52),
        (93, 10.0, 1.31, 0.68, 0.09, 6.4, -0.75),
        (106, 9.5, 1.35, 0.70, 0.13, 6.0, -0.87),
        (118, 7.0, 1.48, 0.68, 0.18, 4.5, -0.84),
        (127, 4.0, 1.2, 0.75, 0.25, 2.5, -0.54),
        (131, 1.5, 1.0, 0.78, 0.36, 1.0, -0.2),
    ]
)
# Half-breadths of the pale spine, the dark nose window and the long greenhouse on top of it.
PALE = [
    (25, 0.34),
    (33, 3.25),
    (44, 5.45),
    (59, 7.2),
    (74, 8.2),
    (86.5, 8.3),
    (99, 7.7),
    (111.5, 6.1),
    (119, 4.4),
    (124, 2.4),
    (127.6, 0.3),
]
WINDOW = [(34.4, 0.3), (37, 1.35), (41, 2.5), (43.6, 2.8), (45.6, 1.7)]
GREENHOUSE = [
    (62, 3.3),
    (64.5, 4.5),
    (71, 5.2),
    (81, 5.5),
    (92, 5.6),
    (100, 5.5),
    (107, 5.0),
    (113, 4.0),
    (117, 2.6),
    (119.6, 0.8),
]

# Broad body: x, then the leading and trailing edges.
RIM = [
    (0, 77, 153),
    (14.3, 77, 153),
    (16.5, 77, 150),
    (18.5, 77.4, 147.6),
    (20, 79.2, 145.8),
    (25, 81.2, 140.4),
    (30, 84, 134.6),
    (32.5, 85.3, 132),
    (35.5, 87, 130.2),
    (37, 88, 130),
    (46.4, 88, 130),
]
# Outer limit of the teal, as (y, x).
TEAL = [
    (79.5, 18.4),
    (82, 23.6),
    (85, 29.4),
    (88, 34),
    (90, 36),
    (95, 38.6),
    (100, 40.4),
    (107, 41.2),
    (113.4, 33.5),
    (119, 27.2),
    (126, 21),
    (134, 15.4),
    (144, 11.6),
    (152.7, 10.6),
    (165, 8.5),
    (176, 6.0),
    (190, 3.9),
    (203, 2.2),
    (211, 0.35),
]
# The crease where the centre body stands above the wings.
CREASE = [(77, 17.4), (84, 17), (105, 15), (126, 11.8), (144, 8.2), (153, 6.9)]
SADDLE = [(88, 37), (90, 37), (95, 39), (100, 40.8), (107, 41.6), (110.6, 37.2), (130, 37)]
TAIL = [
    (148, 14.6),
    (156, 14.2),
    (168, 11.8),
    (180, 9.1),
    (184, 8.45),
    (192, 7.4),
    (204, 5.8),
    (207, 5.1),
    (210, 3.3),
    (212.8, 0.4),
]
KEEL = [(148, -0.54), (156, -0.12), (162, 0.11), (178, 0.16), (195, 0.28), (205, 0.33), (212.8, 0.40)]
# Ribbed ridge: y, half-breadth.
RIDGE = [(110, 6.4), (128, 6.3), (152, 6.0), (165, 4.9), (190, 3.5), (205, 1.7), (212.8, 0.3)]
# y, height of the centre line, fall outboard, extra fall beyond the paint, height of the ridge.
SKIN = [
    (77, 0.90, 0.0265, 0.0, 0.16),
    (130, 0.90, 0.0265, 0.0, 0.20),
    (152, 0.86, 0.020, 0.053, 0.16),
    (165, 0.82, 0.018, 0.046, 0.18),
    (190, 0.72, 0.018, 0.036, 0.15),
    (207, 0.76, 0.015, 0.036, 0.08),
    (212.8, 0.55, 0.015, 0.030, 0.03),
]
LIP = -0.24  # Height of the leading edge.
FLAT = [(0, 0, 1, 1)]  # A plating pattern of one plate.


def mantle(x, y, crease=True):
    """The upper skin of the body, from the rolled leading edge to the end of the tail."""
    x = abs(x)
    center, fall, extra, ridge = trace(SKIN, y)
    z = center - fall * x - 0.026 * max(0.0, x - 38)
    if y > 130:
        z -= extra * max(0.0, x - trace(TEAL, y)[0])
    wide = trace(RIDGE, y)[0]
    if x < wide:
        z += ridge * (1 - (x / wide) ** 2) ** 0.6
    if crease and x < trace(CREASE, y)[0]:
        z += 0.055 * (1 - ease((y - 122) / 24))
    d = clamp((y - trace(RIM, x)[0]) / 9)
    base = min(LIP, z - 0.08)
    return base + (z - base) * (1 - (1 - d) ** 2.2) ** 0.62


def belly(x, y):
    """The underside closes to a thin lip at both edges, and stays deep beside the tail."""
    x = abs(x)
    lead, tail = trace(RIM, x)
    deep = trace([(0, -0.84), (10, -0.60), (18, -0.50), (36, -0.44), (40, -0.80), (46.4, -0.86)], x)[0]
    top = mantle(x, y) - 0.09
    root, seat = 1 - ease((x - 13) / 11), ease((x - 36) / 2)
    full = max(seat, min(ease((y - lead) / 13), max(root, ease((tail - y) / 11))))
    deep += 0.22 * (1 - ease((y - 88) / 12)) * (1 - ease(x / 13))
    deep += 0.24 * ease((y - 139) / 14) * (1 - ease(x / 10))
    return min(top, top * (1 - full) + deep * full)


SHELL = plan(mantle)
FLOOR = Surface(lambda x, y: (across(x), along(y), belly(x, y)), (0, 0, -1))


def fuselage(k):
    k.group = "01 Fuselage"
    stations = [25.4, 28, 33, 38, 44, 52, 62, 72, 84, 93, 106, 118, 127, 130.6]
    if k.fine:
        stations = sorted({*stations, 26.5, 30.5, 35.5, 41, 48, 57, *range(63, 84, 2), 78, 99, 112})
    k.body(FUSELAGE, stations, [(61.6, 3.2), *GREENHOUSE[1:4]], 0.84, far_segments=12)
    deck = FUSELAGE.deck

    def side(y):
        return FUSELAGE.row(y)[0] * 0.9995

    k.drape(
        "Ceramic",
        deck,
        lambda s, t: (sin((s - 0.5) * pi) * side(25 + 5 * t), 25 + 5 * t),
        0.018,
        0.08,
        coarse=(2, 1),
    )
    # The dark window ahead of the canopy.
    frame = [(y, w + 0.5) for y, w in WINDOW]
    k.drape(
        "Ink", deck, strip(33.6, 46.6, [(y, -w) for y, w in frame], frame), 0.016, 0.08, coarse=(2, 2)
    )
    for a, b in ((34.6, 40.4), (40.9, 45.4)):
        pane = strip(a, b, [(y, -w) for y, w in WINDOW], WINDOW)
        k.drape("Glass", deck, pane, 0.034, 0.08, coarse=(2, 1), depth=0.014)
    house = [(y, w + 0.6) for y, w in GREENHOUSE] + [(120.4, 0.05), (128, 0.05)]
    port = [(30, 0.02), (33.4, 0.02), *((y, w + 0.55) for y, w in WINDOW), (46.7, 0.05), (61.3, 0.05)]
    for s in (-1, 1):

        def shoulder(a, b, inner, outer=PALE):
            def region(u, t):
                y = a + (b - a) * t
                near, far = trace(inner, y)[0], trace(outer, y)[0]
                return s * (near + (far - near) * sin(u * pi / 2) ** 0.9), y

            return region

        hem = [(y, side(y)) for y in range(30, 47)] + PALE[3:]
        for a, b in ((30.1, 38), (38, 46.6), (46.8, 53.6), (53.6, 61.2)):
            k.plating(
                "Ceramic",
                deck,
                shoulder(a, b, port, hem),
                "nose",
                9,
                0.022,
                0.12,
                coarse=(2, 1),
                bolts=a > 46,
                busy=0,
                cuts=FLAT,
            )
        spans = (61.4, 71, 81, 92, 107, 119.6, 127.4) if k.fine else (61.4, 81, 107, 119.6, 127.4)
        for a, b in zip(spans, spans[1:]):
            k.plating(
                "Ceramic",
                deck,
                shoulder(a, b, house),
                "sill",
                9,
                0.030,
                0.12,
                coarse=(2, 1),
                bolts=False,
                busy=0,
                cuts=FLAT,
            )
        # A narrow run of teal divides the pale spine from the body.
        rim = [(y, FUSELAGE.row(y)[0]) for y in range(46, 128, 2)]
        gutter = [(y, w + 0.15) for y, w in PALE]
        for a, b in ((46.8, 61.2), (61.4, 78), (78, 100), (100, 126.4)) if k.fine else ((46.8, 78), (78, 126.4)):
            k.drape("Lagoon", deck, shoulder(a, b, gutter, rim), 0.016, 0.14, coarse=(1, 2))
        band = FUSELAGE.band.flip(s)
        for a, b, paint in (
            (25.6, 33, "Ceramic"),
            (33, 46, "Ceramic"),
            (46, 62, "Lagoon"),
            (62, 80, "Lagoon"),
        ):
            k.plating(
                paint,
                band,
                strip(a, b, 0.02, 0.98),
                "band",
                9,
                0.022,
                0.3,
                coarse=(1, 1),
                bolts=False,
                busy=0,
                cuts=FLAT,
            )
        cheek = FUSELAGE.cheek.flip(s)
        for a, b in ((25.6, 40), (40, 58), (58, 80), (80, 104)) if k.fine else ((25.6, 44), (44, 80)):
            k.plating("Ceramic", cheek, strip(a, b, 0.0, 1.0), f"cheek {a}", 1.2, 0.022, 0.3, coarse=(1, 1))
        # Ring seams round the neck.
        for y in (48.6, 50.0, 51.4) if k.fine else ():
            k.drape("Ink", deck, strip(y, y + 0.32, s * 0.6, s * 5.0), 0.027, 0.12, depth=0.03)
    keel = FUSELAGE.keel
    for a, b in ((26, 40), (40, 60), (60, 104)):
        k.plating("Titanium", keel, strip(a, b, 0.03, 0.97), f"keel {a}", 1.2, 0.022, 0.4, coarse=(2, 4 if a == 60 else 1))
    k.box("Ink", (0, along(38), -0.26), (0.17, 0.34, 0.08), 0.012)
    k.box("Drive", (0, along(38) - 0.172, -0.27), (0.10, 0.012, 0.035))


def greenhouse(k):
    k.group = "02 Greenhouse"
    deck = FUSELAGE.deck

    def pane(a, b, low, high, foot=0.0, head=0.0):
        """Between two fractions of the breadth. Either end may follow a chevron."""

        def region(u, t):
            q = low + (high - low) * u
            start, stop = a + foot * (1 - abs(q)), b + head * (1 - abs(q))
            y = start + (stop - start) * t
            return q * trace(GREENHOUSE, y)[0], y

        return region

    # A dark bed under the solid part of the greenhouse, and a sill round the glass.
    bed = [(y, w + 0.4) for y, w in GREENHOUSE]
    k.drape("Ink", deck, strip(71.2, 120, [(y, -w) for y, w in bed], bed), 0.018, 0.12, coarse=(2, 4))
    for s in (-1, 1):
        inner, outer = [(y, s * (w - 0.12)) for y, w in GREENHOUSE], [(y, s * w) for y, w in bed]
        k.drape("Ink", deck, strip(61.2, 71.6, inner, outer), 0.040, 0.12, coarse=(1, 2), edge=0.006)
        k.drape("Glass", deck, pane(62.2, 70.5, s * 0.09, s), 0.030, 0.12, coarse=(3, 2), depth=0.016)
        k.drape("Ceramic", deck, pane(71.9, 80.6, s * 0.07, s * 0.98), 0.050, 0.12, coarse=(3, 2), edge=0.012)
        k.drape(
            "Ceramic",
            deck,
            pane(91.4, 106.6, s * 0.07, s * 0.98, 3.6),
            0.050,
            0.12,
            coarse=(3, 2),
            edge=0.012,
        )
        k.drape("Glass", deck, pane(107.6, 118.8, s * 0.09, s * 0.95), 0.042, 0.12, coarse=(1, 2), depth=0.016)
        if k.fine:
            k.drape("Ink", deck, pane(95.6, 104.6, s * 0.42, s * 0.46), 0.054, 0.2, depth=0.03)
            k.drape("Titanium", deck, pane(97.4, 98.6, s * 0.56, s * 0.86), 0.060, 0.2, edge=0.004)
            k.drape("Ink", deck, pane(73.4, 79.2, s * 0.42, s * 0.46), 0.054, 0.2, depth=0.03)
            for y in (83.2, 89.2):
                k.bolt(deck, s * 4.6, y, 0.052)
    k.drape("Ceramic", deck, pane(62.2, 71, -0.075, 0.075), 0.046, 0.12, coarse=(1, 1), edge=0.008)
    for a, b in ((61.4, 62.3), (70.5, 71.6), (106.6, 107.6)):
        k.drape("Ceramic", deck, pane(a, b, -0.99, 0.99), 0.044, 0.10, coarse=(6, 1), edge=0.008)
    k.drape("Ceramic", deck, pane(81, 90.8, -0.98, 0.98, 0, 3.5), 0.050, 0.12, coarse=(6, 1), edge=0.014)
    k.drape("Titanium", deck, pane(107.6, 118.8, -0.075, 0.075), 0.050, 0.12, coarse=(1, 1), edge=0.006)
    for i in range(4 if k.fine else 0):
        k.drape("Ink", deck, strip(84 + i * 1.3, 84.6 + i * 1.3, -1.6, 1.6), 0.054, 0.1, depth=0.03)
    k.crew(0, along(67.8), 0.65, 0.74)


def intakes(k):
    """Slanted mouths behind the nose. A lattice covers each ramp."""
    k.group = "03 Intakes"
    beam = Spar(
        [
            (62.6, 6.5, 14.0, -0.36, -0.28, 0.02),
            (66, 6.5, 16.4, -0.43, -0.07, 0.05),
            (72, 6.5, 18.3, -0.48, 0.24, 0.10),
            (77, 6.5, 19.4, -0.50, 0.40, 0.12),
            (82, 6.5, 19.8, -0.46, 0.44, 0.12),
        ]
    )
    for s in (-1, 1):
        k.spar("Ceramic", beam, s, plating=0.018)
        k.clad("Ceramic", beam, s, 62.8, 81, f"intake {s}", (1, 2, 3, 4), 9, 0)
        ramp = beam.facet(0).flip(s)
        plates = [(a, b, 0.70, 1.0) for a, b in ((62.8, 66), (66, 72), (72, 77), (77, 80.4))]
        plates += [(a, b, 0.0, 0.69) for a, b in ((62.8, 63.7), (72.6, 77), (77, 80.4))]
        for a, b, c, d in plates:
            k.drape("Ceramic", ramp, strip(a, b, c, d), 0.022, 0.3, coarse=(1, 1), depth=0.04)
        for a, b in ((63.8, 66), (66, 72.5)):
            k.drape("Ink", ramp, strip(a, b, 0.0, 0.69), 0.006, 0.3, coarse=(1, 1), depth=0.03)
            for i in range(10 if k.fine else 0):
                t = 0.14 + 0.057 * i
                k.drape("Titanium", ramp, strip(a, b, t - 0.007, t + 0.007), 0.017, 9, depth=0.03)
        for i in range(11 if k.fine else 0):
            y = 64.2 + i * 0.78
            k.drape("Titanium", ramp, strip(y, y + 0.22, 0.02, 0.68), 0.020, 9, depth=0.03)


CANARD = Vane(
    [
        (4, 45.4, 57.5, 0.00, 0.11),
        (6.6, 46.8, 57.7, -0.06, 0.11),
        (13.5, 49.6, 59.1, -0.16, 0.105),
        (20, 53.5, 60.8, -0.30, 0.10),
        (28.5, 58.6, 63.5, -0.42, 0.09),
        (36, 62.8, 66.4, -0.65, 0.08),
        (41.5, 63.8, 68.6, -0.87, 0.07),
        (44.5, 65.4, 69.4, -0.93, 0.06),
    ]
)
FLASH = [(6.6, 51.2), (17, 56.6), (28.5, 61.0), (41.5, 67.0), (44.5, 68.4)]


def droop(x):
    return -1.09 - 0.30 * clamp((x - 49) / 34) ** 1.6


class SweptWing(Vane):
    def ring(self, x, count, shrink):
        # Keep the core inside the skin without crossing at the thin tip edges.
        thickness = trace(self.table, x)[3]
        return super().ring(x, count, min(shrink, 0.10 * thickness))


WING = SweptWing(
    [
        (x, lead, tail, droop(x), thick)
        for x, lead, tail, thick in (
            (46.5, 93.0, 112.0, 0.12),
            (49.3, 95.0, 114.6, 0.12),
            (52.4, 97.4, 119.0, 0.12),
            (55, 100.0, 124.0, 0.115),
            (59, 104.0, 128.5, 0.11),
            (62, 107.0, 131.5, 0.10),
            (65, 110.2, 134.4, 0.095),
            (68, 111.5, 135.3, 0.09),
            (71, 126.6, 147.0, 0.075),
            (77, 143.7, 160.0, 0.06),
            (78, 158.0, 163.0, 0.052),
            (81, 161.6, 166.4, 0.045),
            (82.9, 164.0, 168.4, 0.03),
        )
    ]
)
STRIPE = [
    (49.3, 113.0),
    (52.4, 116.4),
    (56.5, 121.4),
    (61, 125.6),
    (66, 130),
    (68, 132.4),
    (71, 140.4),
    (77, 154),
    (78, 161),
    (81, 164.5),
]


def panel(a, b, fore, aft):
    """A region of a lifting surface between two edges given as functions of breadth."""

    def region(s, t):
        x = a + (b - a) * t
        low, high = fore(x), aft(x)
        return low + (high - low) * s, x

    return region


def chord(value):
    return lambda x: value


def at(vane, table, shift=0.0):
    return lambda x: vane.at(x, trace(table, x)[0] + shift)


def border(vane, s, column, low, high):
    """Points along the leading (0) or trailing (1) edge of a lifting surface."""
    spots = [low, *(row[0] for row in vane.table if low < row[0] < high), high]
    rows = [(x, trace(vane.table, x)) for x in spots]
    return [(s * across(x), along(row[column]), row[2]) for x, row in rows]


def canards(k):
    cuts = (6.8, 13.5, 20, 28.5, 36, 44.2) if k.fine else (6.8, 28.5, 44.2)
    for s in (-1, 1):
        k.group = "04 Canards"
        k.vane("Ceramic", CANARD, s, plating=0.014)
        top, under = CANARD.top.flip(s), CANARD.under.flip(s)
        for a, b in zip(cuts, cuts[1:]):
            fore = panel(a, b, chord(0.03), at(CANARD, FLASH, -0.12))
            aft = panel(a, b, at(CANARD, FLASH, 0.12), chord(0.97))
            whole = panel(a, b, chord(0.05), chord(0.95))
            k.drape("Ceramic", top, fore, 0.016, 0.16, coarse=(2, 1), edge=0.008, gap=0.018)
            k.drape("Lagoon", top, aft, 0.014, 0.16, coarse=(1, 1), edge=0.006, gap=0.012)
            k.drape("Ceramic", under, whole, 0.014, 0.2, coarse=(1, 1), edge=0.006, gap=0.014)
        k.edging("Ceramic", border(CANARD, s, 0, 5.5, 44.2), (0, -1), 0.045, 0.040)
        k.edging("Lagoon", border(CANARD, s, 1, 6.6, 44.2), (0, 1), 0.035, 0.030)

        # Two lances hang below each canard on short pylons.
        k.group = "05 Lances"
        for x, z, back, muzzle in ((16.7, -0.40, 0.0, 28.8), (27.0, -0.48, 4.4, 33.4)):
            rows = (
                (39.6, 0.7, 0.05),
                (43.5, 1.25, 0.095),
                (45.0, 1.7, 0.13),
                (53.5, 2.55, 0.185),
                (57.5, 2.3, 0.165),
                (62.4, 0.95, 0.07),
            )
            body = Spar([(y + back, x - w, x + w, z - h, z + h, 0.5 * h) for y, w, h in rows])
            k.spar("Ceramic", body, s, plating=0.011)
            if not k.fine:
                k.drape("Lagoon", body.facet(2).flip(s), strip(45 + back, 57 + back, 0, 1), 0.012, 9, coarse=(1, 1))
            for i, paint in enumerate(["Ceramic"] * 2 + ["Lagoon"] * 5 + ["Ceramic"]):
                face = body.facet(i).flip(s)
                for a, b in ((45.0, 53.5), (53.5, 57.5), (57.5, 62.2)) if k.fine else ():
                    part = strip(a + back, b + back, 0.0, 1.0)
                    k.drape(paint, face, part, 0.012, 9, coarse=(1, 1), depth=0.03, gap=0.012)
            for y, r in ((41.2, 0.078), (43.2, 0.112)) if k.fine else ():
                spot = (s * across(x), along(y + back), z)
                k.ring("Titanium", spot, r, r * 0.6, 0.05, "y", 0, 18)
            k.cannon(s * across(x), z, 40.4 + back, muzzle, 0.028)
            lead, _, roof, _ = trace(CANARD.table, x)
            spot = (s * across(x), along(lead + 3.4), (roof + z) / 2 + 0.03)
            k.box("Titanium", spot, (0.10, 0.34, roof - z), 0.012)


def body(k):
    k.group = "06 Body frame"
    columns = sorted({*(-x for x, *_ in RIM if x), *(-x for x in range(4, 46, 2))})
    if not k.fine:
        columns = [-46.4, -40, -38, -36, -35.5, -30, -25, -18, -14.3, -10, -8]
    columns = [*columns, 0, *(-x for x in reversed(columns))]
    n = 26 if k.fine else 5
    top, bottom = [], []
    for j in range(n + 1):
        row, under = [], []
        for x in columns:
            fore, aft = trace(RIM, abs(x))
            t = j / n
            y = fore + (aft - fore) * (t - 0.13 * sin(2 * pi * t))
            row.append((across(x), along(y), mantle(x, y, False) - (0.010 if k.fine else 0.03)))
            under.append((across(x), along(y), belly(x, y)))
        top.append(row)
        bottom.append(under)
    k.slab("Ink", top, bottom)

    # The ribbed ridge starts behind the greenhouse and tapers to the tip of the tail.
    k.group = "07 Ridge"
    ribs = [128.6, 146, 165, 190, 205, 212.4]
    if k.fine:
        ribs = [*(128.6 + 4.75 * i for i in range(18)), 212.4]
    for a, b in zip(ribs, ribs[1:]):

        def rib(u, t, a=a, b=b):
            y = a + (b - a) * t
            return sin((u - 0.5) * pi) * (trace(RIDGE, y)[0] - 0.12), y

        k.drape("Lagoon", SHELL, rib, 0.046, 0.09, coarse=(2, 1), edge=0.014, gap=0.03, depth=0.09)

    ridge = [(y, w + 0.12) for y, w in RIDGE]
    near = [(78, 8.9), (95, 8.9), (106, 8.2), (118, 6.2), (124, 4.8), (128, 3.6)]
    inner, outer = ([(y, x + d) for y, x in CREASE] for d in (-0.14, 0.14))
    for s in (-1, 1):
        shell = SHELL.flip(s)
        k.group = "08 Painted armour"
        for a, b, left, right, coarse in (
            (78.4, 88, near, inner, (1, 2)),
            (88, 104, near, inner, (1, 1)),
            (104, 128.3, near, inner, (1, 2)),
            (128.6, 144, ridge, inner, (1, 1)),
            (80, 90, outer, TEAL, (3, 2)),
            (90, 107, outer, TEAL, (2, 1)),
            (107, 126, outer, TEAL, (2, 1)),
            (126, 144, outer, TEAL, (1, 1)),
            (144, 153, ridge, TEAL, (1, 1)),
            (153, 166, ridge, TEAL, (1, 1)),
            (166, 180, ridge, TEAL, (1, 1)),
            (180, 194, ridge, TEAL, (1, 1)),
            (194, 205, ridge, TEAL, (1, 1)),
        ):
            region = strip(a, b, left, right)
            k.drape("Lagoon", shell, region, 0.030, 0.135, coarse=coarse, edge=0.009, gap=0.014)
            if a in (90, 107, 153, 166):
                k.scuffs(shell, region, 9, a + s, "Ceramic", 0.031)
        # White cabin windows, each a cluster of four, and three fangs on the wing.
        for y in (83.8, 91.9, 100.0):
            if k.fine:
                k.drape("Ink", shell, strip(y - 2.5, y + 2.5, 9.5, 14.4), 0.036, 0.1, depth=0.04)
            r = 1.0 if k.fine else 2.0
            for x in (10.85, 13.05) if k.fine else (11.95,):
                for d in (-1.1, 1.1) if k.fine else (0,):
                    tile = strip(y + d - r, y + d + r, x - r, x + r)
                    k.drape("Pearl", shell, tile, 0.056, 0.2, coarse=(1, 1), edge=0.010, depth=0.04)
        for a, b in (
            ((26.4, 86.2), (24.9, 92.6)),
            ((22.9, 86.4), (21.4, 93.2)),
            ((19.6, 88.0), (18.6, 94.0)),
        ):
            k.slot(shell, a, b, 0.13, "Pearl", "dagger", 0.036, 0.028)
        if k.fine:
            for x in (27.4, 28.6):
                k.seam(shell, [(x, 95), (x - 0.4, 105.6)], 0.016, 0.034)
            k.seam(shell, [(20, 109), (24, 111.4), (30, 111.4)], 0.016, 0.034)
            k.seam(shell, [(16.4, 128), (12.4, 141)], 0.016, 0.034)
            for i in range(3):
                x, y = 21.4 - 1.2 * i, 118.4 + 1.8 * i
                k.seam(shell, [(x, y), (x - 2.6, y - 1.8)], 0.03, 0.034)

        k.group = "09 Pale quarters"
        aft = [(110.6, 37.0), (130, 36.2)] + sorted((y, x - 0.2) for x, _, y in RIM[1:-3])
        border_in = [(y, x + 0.3) for y, x in TEAL]
        for a, b in ((110.8, 121), (121, 130.2), (130.2, 141), (141, 152.8)):
            k.plating(
                "Ceramic",
                shell,
                strip(a, b, border_in, aft),
                "quarter",
                9,
                0.030,
                0.15,
                busy=0,
                coarse=(2, 1),
                cuts=FLAT,
            )
        k.hatch(shell, 23.6, 132.6, 0.036, 0.225)
        spans = (88.6, 95, 107, 119, 129.6) if k.fine else (88.6, 107, 129.6)
        for a, b in zip(spans, spans[1:]):
            k.plating(
                "Titanium",
                shell,
                strip(a, b, SADDLE, 46.2),
                "saddle",
                9,
                0.044,
                0.16,
                busy=0,
                coarse=(2, 1),
                depth=0.08,
                cuts=FLAT,
            )
        if k.fine:
            for i in range(5):
                y = 97 + i * 1.5
                k.drape("Ink", shell, strip(y, y + 0.7, 42.6, 45.2), 0.050, 0.2, depth=0.03)
            k.drape("Titanium", shell, strip(112, 122, 42.4, 42.9), 0.056, 0.4, depth=0.03)
        fore = [(s * across(x), along(a), mantle(x, a) - 0.045) for x, a, _ in RIM if 18 < x < 37.5]
        k.edging("Ceramic", fore, (s * 0.5, -1), 0.05, 0.055)
        rear = [
            (s * across(x), along(b), (mantle(x, b) + belly(x, b)) / 2) for x, _, b in RIM if 24 < x < 36
        ]
        k.edging("Ceramic", rear, (s * 0.5, 1), 0.04, 0.050)

        # Plated walls close the trailing edge beside the tail and both ends of each saddle.
        def close(column):
            def place(x, t):
                y = trace(RIM, x)[column]
                low = belly(x, y)
                return across(x), along(y), low + (mantle(x, y) - low) * t

            return Surface(place, (0.4, 2 * column - 1, 0)).flip(s)

        for a, b, wall in (
            (11.6, 14.2, close(1)),
            (14.4, 18.4, close(1)),
            (18.6, 24.8, close(1)),
            (38.2, 45.8, close(1)),
            (38.2, 45.8, close(0)),
        ):

            def bay(u, t, a=a, b=b):
                return a + (b - a) * u, 0.04 + 0.90 * t

            k.plating("Titanium" if a > 38 else "Ceramic", wall, bay, "wall", 9, 0.016, 0.3, 0, coarse=(1, 1), depth=0.04)

        k.group = "10 Belly"
        for a, b in ((0.3, 9), (9.2, 18), (18.4, 27), (27.4, 36)):

            def tray(u, t, a=a, b=b):
                x = a + (b - a) * u
                lead, trail = trace(RIM, x)
                return x, lead + 1.5 + (trail - lead - 3) * t

            k.plating(
                "Titanium",
                FLOOR.flip(s),
                tray,
                f"tray {a}",
                1.7,
                0.022,
                0.22,
                0.4,
                coarse=(1, 3),
                depth=0.04,
            )


def tail_bias(y):
    """The negative-X strake carries farther aft. Keep the ridge and the engine mounts centred."""
    return trace([(156, 0), (180, 0.85), (192, 0.95), (204, 0)], y)[0]


def tail(k):
    k.group = "11 Tail"
    n = 22 if k.fine else 4
    rows = [row[0] for row in TAIL]
    if k.fine:
        rows = sorted({*rows, *range(152, 206, 6)})
    rings = []
    for y in rows:
        w, low = trace(TAIL, y)[0], trace(KEEL, y)[0]
        fractions = [2 * i / n - 1 for i in range(n + 1)]
        spots = [w * t - tail_bias(y) * t**2 for t in fractions]
        ring = [(across(x), along(y), mantle(x, y) - 0.012) for x in spots]
        rings.append([*ring, (across(0.35 * w), along(y), low), (across(-0.35 * w), along(y), low)])
    k.loft("Ink", rings)

    def flank(t, y):
        w, low = trace(TAIL, y)[0] - s * tail_bias(y), trace(KEEL, y)[0]
        high = mantle(w, y) - 0.012
        return across(w * (1 - t) + 0.35 * trace(TAIL, y)[0] * t), along(y), high + (low - high) * t

    sole = Surface(lambda t, y: (across(0.35 * trace(TAIL, y)[0] * t), along(y), trace(KEEL, y)[0]), (0, 0, -1))
    for a, b in ((157, 176), (176, 196), (196, 212)):
        k.drape("Titanium", sole, strip(a, b, -0.94, 0.94), 0.016, 0.6, coarse=(1, 1), edge=0.008, gap=0.018)
    joints = (153.2, 163, 174, 186, 198, 206.8, 212) if k.fine else (153.2, 174, 206.8, 212)
    near = [(y, x + 0.25) for y, x in TEAL]
    for s in (-1, 1):
        edge = [(y, w - s * tail_bias(y) - 0.05) for y, w in TAIL]
        shell = SHELL.flip(s)
        for a, b in zip(joints, joints[1:]):
            k.plating(
                "Ceramic",
                shell,
                strip(a, b, near, edge),
                "strake",
                9,
                0.026,
                0.16,
                coarse=(1, 1),
                bolts=b < 200,
                busy=0,
                cuts=FLAT,
            )
            k.plating(
                "Ceramic",
                Surface(flank, (1, 0, -0.5)).flip(s),
                strip(a, b, 0.02, 0.97),
                f"flank {a}",
                9,
                0.018,
                0.4,
                busy=0.6 if b < 190 else 0,
                bolts=b < 200,
                coarse=(1, 1),
                depth=0.04,
                cuts=[(0, 0, 1, 0.5), (0, 0.5, 1, 1)] if b < 200 else FLAT,
            )

    # The inner engines sit under the root of the tail.
    k.group = "12 Inner engines"
    cowl = Spar(
        [
            (124, 1.0, 10.0, -0.66, -0.20, 0.10),
            (134, 0.6, 11.4, -0.70, 0.10, 0.18),
            (150, 0.6, 11.6, -0.68, 0.16, 0.20),
            (157, 0.9, 11.2, -0.62, 0.12, 0.18),
        ]
    )
    for s in (-1, 1):
        k.spar("Ceramic", cowl, s)
        k.clad("Ceramic", cowl, s, 134, 156.6, f"cowl {s}", (1, 2, 3, 4, 5), 1.0, 0.7)
        k.clad("Titanium", cowl, s, 124.5, 134, f"fairing {s}", (2, 3, 4), 1.0, 0.0)
        k.bell(s * PITCH / 2, AXIS, 0.36, 163.6, 0.92, 40, idle=True)


def booms(k):
    z0 = AXIS - PITCH
    beam = Spar(
        [
            (62, 39.4, 45.2, z0 - 0.49, z0 - 0.34, 0.03),
            (69, 37.8, 46.4, z0 - 0.56, z0 + 0.19, 0.09),
            (81, 37.0, 47.6, z0 - 0.55, z0 + 0.32, 0.13),
            (88, 36.4, 48.9, z0 - 0.54, z0 + 0.35, 0.15),
            (104, 36.2, 49.0, z0 - 0.51, z0 + 0.36, 0.15),
            (118, 36.2, 49.0, z0 - 0.37, z0 + 0.36, 0.15),
            (130, 36.2, 49.0, z0 - 0.28, z0 + 0.36, 0.15),
            (142, 37.0, 48.8, z0 - 0.26, z0 + 0.36, 0.15),
            (148.5, 37.75, 47.6, z0 - 0.29, z0 + 0.34, 0.14),
            (154.6, 38.6, 46.6, z0 - 0.31, z0 + 0.31, 0.13),
        ]
    )
    for s in (-1, 1):
        k.group = "13 Booms"
        k.spar("Ceramic", beam, s, plating=0.018)
        for a, b, key in ((62.1, 88, "fore"), (88, 154.4, "aft")):
            k.clad("Ceramic", beam, s, a, b, f"{key} {s}", (0, 1, 3, 4, 5, 6, 7), 1.5, 0.35)
        k.clad("Ceramic", beam, s, 62.1, 69, f"chin {s}", (2,), 9, 0)
        k.clad("Ceramic", beam, s, 150, 154.4, f"collar {s}", (2,), 9, 0)
        # Teal runs down the outboard side, broken by the root of the wing.
        out, roof = beam.facet(2).flip(s), beam.facet(0).flip(s)
        spans = (69, 81, 88, 103, 118, 130, 142, 150) if k.fine else (69, 88, 130, 150)
        for a, b in zip(spans, spans[1:]):
            side = strip(a, b, 0.0, 1.0)
            k.drape("Lagoon", out, side, 0.020, 0.5, coarse=(1, 1), edge=0.008, gap=0.016)
        if k.fine:
            for a, b in ((72, 80), (133, 141)):
                k.drape("Ink", roof, strip(a, b, 0.30, 0.70), 0.026, 9, depth=0.04)
                for i in range(6):
                    y = a + 0.4 + i * 1.25
                    k.drape("Titanium", roof, strip(y, y + 0.7, 0.34, 0.66), 0.036, 9, depth=0.04)
            k.drape("Ink", roof, strip(62.0, 67.6, 0.20, 0.80), 0.026, 9, depth=0.03)
            k.drape("Titanium", roof, strip(62.5, 67.1, 0.25, 0.75), 0.034, 9, depth=0.03, edge=0.006)
        k.group = "14 Boom engines"
        k.box("Signal", (s * BOOM, along(145), z0 + 0.37), (0.06, 0.14, 0.04))
        k.bell(s * BOOM, z0, 0.265, 159.6, 0.72, 36, idle=True)


def wings(k):
    cuts = (49.4, 55, 62, 68, 71, 77, 78, 81) if k.fine else (49.4, 62, 68, 77, 78, 81)
    for s in (-1, 1):
        k.group = "15 Swept wings"
        k.vane("Ceramic", WING, s, plating=0.018)
        top, under = WING.top.flip(s), WING.under.flip(s)
        lead = [(row[0], row[1] + 1.15) for row in WING.table]
        for a, b in zip(cuts, cuts[1:]):
            teal = panel(a, b, at(WING, lead), at(WING, STRIPE, -0.1))
            pale = panel(a, b, at(WING, STRIPE, 0.12), chord(0.985))
            whole = panel(a, b, chord(0.06), chord(0.94))
            k.drape("Lagoon", top, teal, 0.016, 0.14, coarse=(1, 2), edge=0.008, gap=0.014)
            k.plating(
                "Ceramic",
                top,
                pale,
                "trail",
                9,
                0.024,
                0.14,
                busy=0,
                bolts=a < 75,
                coarse=(1, 2),
                cuts=FLAT,
            )
            k.plating("Titanium", under, whole, f"under {a}", 1.4, 0.016, 0.25, 0.3, coarse=(1, 1))
            k.scuffs(top, teal, 5, a, "Ceramic", 0.017)
        # The bare tip.
        k.drape("Ceramic", top, panel(81, 82.8, chord(0.04), chord(0.96)), 0.016, 0.14, coarse=(1, 1))
        fore, aft = border(WING, s, 0, 48.6, 82.9), border(WING, s, 1, 49.3, 82.9)
        k.edging("Ceramic", [*fore, aft[-1]], (s, -0.6), 0.055, 0.050)
        k.edging("Ceramic", aft, (-s, 0.8), 0.045, 0.040)
        if not k.fine:
            continue
        for x in (54.6, 57.2, 59.8):
            a, b = WING.at(x, 107.2), WING.at(x, 111.4)
            for finish, grow, lift in (("Ink", 0.012, 0.020), ("Titanium", 0.0, 0.032)):
                rows = [
                    [(a - grow, x - 0.10 - grow * 9), (a - grow, x + 0.10 + grow * 9)],
                    [(b + grow, x + 0.2 - grow * 9), (b + grow, x + 0.9 + grow * 9)],
                ]
                k.sheet(finish, top, rows, lift, 0.03)
        # Bracing where the wing meets the boom.
        for y in (99, 108):
            k.box("Titanium", (s * across(49.2), along(y), -1.0), (0.10, 0.42, 0.20), 0.02)


def build(fine):
    k = Yard(fine)
    fuselage(k)
    greenhouse(k)
    intakes(k)
    canards(k)
    body(k)
    tail(k)
    booms(k)
    wings(k)
    return k

"""Poseidon. A like-for-like modern rebuild of the GalSpan heavy fighter, authored from scratch.

The silhouette follows proportions measured by eye from reference screenshots: a needle-nosed
fuselage under a broad domed carapace, two wedge intakes slung below the leading edge, a long
lance on each wingtip and four engines in an armoured stern. All meshes, panel layouts and
finishes are original. Nothing is read from an installed game.

Plans use the GalSpan layout units of 7.5 cm, with Y running aft from the nose. Heights are in
metres.
"""

from math import exp, pi, sin

from .galspan import Hull, Spar, Surface, Yard, across, along, curve, plan, strip, weather
from .wings import ease, trace

# Exhaust axes sit at odd halves of one tile, so the light map is centered on all four.
PITCH = 1.16
AXIS = -0.10
TILING = {"Ceramic": 0.24, "Titanium": 0.27, "Lagoon": 0.22, "Signal": 1 / PITCH}


def dress(paints):
    """Worn silver alloy, cool gunmetal and patchy teal for this hull. Runs inside Blender."""
    weather(paints, 40721, (PITCH, AXIS))


FUSELAGE = Hull(
    [
        (0, 0.6, -0.36, -0.40, -0.44, 0.35, -0.47),
        (5, 3.1, -0.22, -0.36, -0.45, 1.6, -0.53),
        (10, 5.6, -0.05, -0.31, -0.46, 3.0, -0.59),
        (20, 8.6, 0.28, -0.22, -0.46, 5.0, -0.70),
        (30, 10.6, 0.57, -0.12, -0.44, 6.4, -0.79),
        (41, 12.4, 0.80, -0.02, -0.40, 7.4, -0.86),
        (50, 13.4, 0.90, 0.03, -0.37, 8.0, -0.90),
        (60, 14.5, 0.98, 0.08, -0.34, 8.6, -0.93),
        (80, 16.0, 1.13, 0.15, -0.30, 9.4, -0.96),
        (93, 16.8, 1.22, 0.18, -0.28, 10.0, -0.97),
        (97, 16.9, 1.14, 0.18, -0.28, 10.0, -0.97),
        (112, 17.0, 1.00, 0.18, -0.28, 10.0, -0.97),
    ]
)
CANOPY = [(10.5, 0.45), (14, 2.4), (20, 4.7), (25, 6.0), (30, 6.8), (33, 6.3), (35.5, 4.2), (41, 3.5)]

# Carapace: y, half-breadth of the dome, crown, rim height and fullness.
DOME = [
    (88, 18, 1.15, 0.18, 2.5),
    (93, 20, 1.22, 0.15, 2.5),
    (100, 29, 1.30, 0.08, 2.3),
    (110, 40, 1.40, 0.00, 2.1),
    (120, 50, 1.49, -0.18, 2.0),
    (130, 60, 1.57, -0.40, 1.92),
    (140, 69, 1.625, -0.66, 1.86),
    (152, 74, 1.665, -0.90, 1.82),
    (164, 75.5, 1.68, -1.02, 1.8),
    (178, 76, 1.67, -1.04, 1.8),
    (196, 76, 1.54, -1.04, 1.8),
    (212, 76, 1.34, -1.04, 1.8),
    (224, 76, 1.10, -1.04, 1.8),
    (232, 76, 0.86, -1.04, 1.8),
]
# x, then the leading edge, the lower lip ahead of it and the trailing edge.
RIM = [
    (0, 91, 86, 211),
    (17, 92, 86, 211),
    (18.5, 93, 87, 211),
    (26, 100, 96, 211),
    (34, 110, 104, 210.5),
    (36.5, 113, 107, 209.5),
    (41.5, 120, 110, 202),
    (45.5, 125.5, 113, 196),
    (48, 130, 115, 194),
    (54, 137, 119, 190.8),
    (62, 142, 125, 186),
    (64, 142.4, 128, 184.4),
    (74, 137.5, 131, 178.5),
]
# Painted edges, as (y, x). The arc leaves the carapace and tapers to a point beside the hatch.
SEAM = [(90, 14.2), (105, 13.4), (120, 12.6), (150, 11.2), (175, 10.6), (211, 10.6)]
FLANK = [(94, 17), (117, 23.0), (150, 27.0), (170, 30.5), (190, 34.0), (211, 36.3)]
ARC = [
    (94.5, 16.6),
    (102, 25.0),
    (112.5, 33.8),
    (122.5, 41.4),
    (132.5, 48.0),
    (140, 52.8),
    (148, 55.4),
    (157, 56.4),
    (167, 55.9),
]
INNER = [(118.5, 24.6), (122, 29), (128, 35.6), (134, 41), (140, 45.3), (148, 50.0), (158, 54), (167, 55.6)]
BELLY = [(0, -0.97), (30, -0.86), (45, -0.60), (55, -0.52), (64, -0.76), (74, -1.26)]


def crown(x, y):
    d, top, rim, full = curve(DOME, y)
    return rim + (top - rim) * (1 - (abs(x) / d) ** full)


def belly(x, y):
    return trace(BELLY, abs(x))[0]


SHELL = plan(crown)
FLOOR = Surface(lambda x, y: (across(x), along(y), belly(x, y)), (0, 0, -1))


def swell(x, y):
    """The carapace grows out of the forward glacis and ends in a low step beside the wings."""
    return 0.040 + 0.085 * ease((y - 112) / 26)


def cutaway(low, high):
    """A region addressed by breadth first, between two edges that depend on it."""

    def region(s, t):
        x = low[0] + (high[0] - low[0]) * s
        a, b = low[1](x), high[1](x)
        return x, a + (b - a) * t

    return region


def rim(column, shift=0.0):
    return lambda x: trace(RIM, abs(x))[column] + shift


def fuselage(k):
    k.group = "01 Fuselage"
    stations = [1, 2.5, 5, 7.5, 10, *range(12, 44, 3 if k.fine else 9), 47, 57, 68, 80, 91, 97, 104, 112]
    k.body(FUSELAGE, stations, [(y, w - 0.5) for y, w in CANOPY[1:]], 0.86)
    deck = FUSELAGE.deck

    def side(y):
        return FUSELAGE.row(y)[0]

    k.drape(
        "Ceramic",
        deck,
        lambda s, t: (sin((s - 0.5) * pi) * 0.9995 * side(10 * t), 10 * t),
        0.02,
        0.1,
        coarse=(2, 2),
    )
    for s in (-1, 1):

        def shoulder(a, b, inner):
            def region(u, t):
                y = a + (b - a) * t
                near = trace(inner, y)[0] if isinstance(inner, list) else inner
                return s * (near + (0.9995 * side(y) - near) * sin(u * pi / 2)), y

            return region

        sill = [(y, w + 0.75) for y, w in CANOPY]
        for a, b in ((10.2, 21.5), (21.5, 33), (33, 42.4)):
            k.plating(
                "Ceramic",
                deck,
                shoulder(a, b, sill),
                "sill",
                9,
                0.022,
                0.16,
                coarse=(2, 2),
                cuts=[(0, 0, 1, 1)],
            )
        for a, b in ((42.4, 47.4), (47.4, 57.8), (57.8, 75.5), (75.5, 91.5)):
            k.plating(
                "Ceramic",
                deck,
                shoulder(a, b, [(42.4, 9.4), (47.4, 9.5), (57.6, 6.5), (57.9, 9.9), (92, 9.9)]),
                "deck",
                9,
                0.026,
                0.16,
                coarse=(2, 2),
                cuts=[(0, 0, 1, 1)],
            )
        # Teal runs back along the chine, above the pale lower hull.
        band = FUSELAGE.band.flip(s)
        for a, b, paint in (
            (1, 13, "Ceramic"),
            (13, 40, "Lagoon"),
            (40, 68, "Lagoon"),
            (68, 104, "Lagoon"),
        ):
            k.plating(
                paint,
                band,
                strip(a, b, 0.02, 0.98),
                "band",
                9,
                0.022,
                0.3,
                coarse=(1, 2),
                cuts=[(0, 0, 1, 1)],
                bolts=False,
            )
        cheek = FUSELAGE.cheek.flip(s)
        for a, b in ((1, 16), (16, 34), (34, 52), (67, 104)):
            k.plating("Ceramic", cheek, strip(a, b, 0.0, 1.0), f"cheek {a}", 1.6, 0.022, 0.3, coarse=(1, 2))
        # Four raked gills behind the cockpit.
        k.drape("Ink", cheek, strip(52.3, 66.7, 0.0, 1.0), 0.004)
        for i in range(5):
            y = 52.4 + i * 3.05
            k.sheet(
                "Ceramic",
                cheek,
                [[(0.0, y - 0.1), (1.0, y - 1.4)], [(0.0, y + 1.5), (1.0, y + 0.2)]],
                0.024,
                0.05,
                0.008,
            )
    keel = FUSELAGE.keel
    for a, b in ((1.5, 14), (14, 34), (34, 56), (56, 87)):
        k.plating("Titanium", keel, strip(a, b, 0.03, 0.97), f"keel {a}", 1.4, 0.022, 0.4, coarse=(1, 2))
    # Low dorsal fairing behind the glass.
    k.drape("Ceramic", deck, strip(41.9, 47.2, -9.6, 9.6), 0.024, 0.16, coarse=(2, 1), gap=0.02, edge=0.008)
    k.drape("Ink", deck, strip(42.8, 44.2, -7.6, 7.6), 0.032, 0.16, coarse=(2, 1))
    k.drape("Pearl", deck, strip(44.9, 46.3, -7.8, 7.8), 0.044, 0.16, coarse=(2, 1), edge=0.006)
    k.drape(
        "Ink",
        deck,
        strip(47.6, 57.6, [(47.6, -8.9), (57.6, -5.8)], [(47.6, 8.9), (57.6, 5.8)]),
        0.022,
        0.16,
        coarse=(2, 1),
    )
    k.drape(
        "Ceramic",
        deck,
        strip(48.2, 56.9, [(48.2, -7.9), (56.9, -5.0)], [(48.2, 7.9), (56.9, 5.0)]),
        0.062,
        0.16,
        coarse=(2, 1),
        edge=0.014,
    )
    k.drape("Titanium", deck, strip(58.0, 91.0, -1.5, 1.5), 0.026, 0.3, coarse=(1, 2))
    for s in (-1, 1):
        k.drape("Ceramic", deck, strip(58, 91, s * 5.6, s * 9.7), 0.020, 0.2, coarse=(1, 2))
        for a, b in ((58.2, 74.4), (74.8, 90.6)):
            k.drape("Pearl", deck, strip(a, b, s * 1.9, s * 5.3), 0.040, 0.2, coarse=(1, 1), edge=0.008)
        k.drape(
            "Ink",
            deck,
            strip(60.5, 84, [(60.5, s * 5.9), (84, s * 6.8)], [(60.5, s * 9.4), (84, s * 10.2)]),
            0.034,
            0.2,
            coarse=(1, 1),
        )
        for i in range(17 if k.fine else 0):
            y = 61.7 + i * 1.32
            a, b = 6.3 + 0.9 * (y - 60.5) / 23.5, 9.1 + 0.8 * (y - 60.5) / 23.5
            k.drape(
                "Titanium", deck, strip(y, y + 0.72, s * a, s * b), 0.048, 0.3, coarse=(1, 1), edge=0.004
            )
        if k.fine:
            for y in (15, 24, 38, 50, 66, 88):
                w = side(y)
                k.bolt(deck, s * w * 0.88, y, 0.026)
            k.pad(
                "Ink",
                deck.frame(s * 11.7, 53),
                [(-0.09, -0.2), (0.09, -0.2), (0.09, 0.2), (-0.09, 0.2)],
                0,
                0.034,
            )
            k.pad(
                "Titanium",
                deck.frame(s * 11.7, 53),
                [(-0.06, -0.17), (0.06, -0.17), (0.06, 0.17), (-0.06, 0.17)],
                0,
                0.044,
                0.006,
            )
    # A cold sensor under the nose, and the pitot.
    k.box("Ink", (0, along(12), -0.655), (0.17, 0.34, 0.08), 0.012)
    k.box("Drive", (0, along(12) - 0.172, -0.665), (0.10, 0.012, 0.035))

    k.group = "02 Cockpit"
    for finish, low, high, grow, lift in (
        ("Glass", 11.0, 40.6, 0.0, 0.020),
        ("Titanium", 10.3, 41.6, 0.8, 0.0),
    ):
        table = [(y, w + grow) for y, w in CANOPY]
        if finish == "Glass":
            k.drape(
                "Glass",
                deck,
                strip(low, 32.6, [(y, -w) for y, w in table], table),
                lift,
                0.15,
                coarse=(2, 3),
                depth=0.018,
            )
            k.drape(
                "Glass",
                deck,
                strip(33.4, high, [(y, -w) for y, w in table], table),
                lift,
                0.15,
                coarse=(2, 1),
                depth=0.018,
            )
        else:
            for s in (-1, 1):
                inner, outer = [(y, s * (w - 0.1)) for y, w in CANOPY], [(y, s * w) for y, w in table]
                k.drape("Ink", deck, strip(low, high, inner, outer), 0.036, 0.15, coarse=(1, 6), edge=0.008)
    # Teal bow frame between the main and rear panes.
    for s in (-1, 1):
        k.sheet(
            "Lagoon",
            deck,
            [[(s * 6.3 * t, 30.4 + 3.6 * t**1.5 + d) for t in (0, 0.25, 0.5, 0.75, 1)] for d in (0, 1.1)],
            0.044,
            0.05,
            0.008,
        )
    k.drape("Ink", deck, strip(19.6, 20.2, -4.6, 4.6), 0.034, 0.15, coarse=(2, 1), edge=0.006)
    k.crew(0, along(27.5), 0.30, 0.86)


def nacelles(k):
    """Dark stepped shoulders low on the forward hull. Their tops widen in two steps."""
    k.group = "03 Shoulder nacelles"
    beam = Spar(
        [
            (49.5, 11, 16.6, -0.46, -0.34, 0.05),
            (56, 10, 20.0, -0.72, -0.20, 0.10),
            (64, 9, 22.6, -0.84, -0.12, 0.14),
            (70, 9, 26.6, -0.90, -0.06, 0.16),
            (82, 9, 29.0, -0.94, 0.00, 0.18),
            (95, 9, 31.4, -0.95, 0.04, 0.18),
            (112, 9, 33.5, -0.90, 0.02, 0.18),
        ]
    )
    for s in (-1, 1):
        k.spar("Titanium", beam, s)
        k.clad("Titanium", beam, s, 50, 111, f"nacelle {s}", (0, 1, 2, 3, 4), 1.2, 0)
        out = beam.facet(1).flip(s)
        k.drape(
            "Lagoon", out, strip(84, 104, 0.05, 0.95), 0.032, 0.6, coarse=(1, 1), edge=0.006, depth=0.03
        )
        face = beam.facet(2).flip(s)
        for i in range(6 if k.fine else 0):
            y = 72.4 + i * 1.5
            k.drape("Ink", face, strip(y, y + 0.75, 0.15, 0.85), 0.032, 9, depth=0.03)
        top = beam.facet(0).flip(s)
        k.drape("Ink", top, strip(70.8, 78.4, 0.52, 0.80), 0.026, 9, coarse=(1, 1), depth=0.03)
        for i in range(6 if k.fine else 0):
            y = 71.3 + i * 1.18
            k.drape("Titanium", top, strip(y, y + 0.62, 0.54, 0.78), 0.036, 9, depth=0.03)


def carapace(k):
    k.group = "04 Carapace frame"
    # Close spacing outboard keeps the twisted leading face true to its ribs.
    knots = {x for x, *_ in RIM if x > 18}
    columns = sorted({*(-x for x in knots), *(-x for x in range(20, 74, 2)), -17, -12, -6})
    if not k.fine:
        columns = [-74, -64, -54, -45.5, -36.5, -26, -17, -8]
    columns = [*columns, 0, *(-x for x in reversed(columns))]
    n = 20 if k.fine else 7
    top, bottom = [], []
    for j in range(n + 1):
        row, under = [], []
        for x in columns:
            lead, lip, tail = trace(RIM, abs(x))
            y = lead + (tail - lead) * j / n
            row.append((across(x), along(y), crown(x, y) - (0.004 if k.fine else 0.03)))
            y = lip + (tail - lip) * j / n
            under.append((across(x), along(y), belly(x, y)))
        top.append(row)
        bottom.append(under)
    k.slab("Ink", top, bottom)

    k.group = "05 Dorsal armour"

    def spine(s, t):
        x = (2 * s - 1) * (trace(SEAM, 92 + 119 * t)[0] - 1.35)
        start = 91.4 + 3.0 * (2 * s - 1) ** 2
        return x, start + (210.6 - start) * t

    joints = [0, 0.2, 0.40, 0.63, 0.84, 1]
    k.plating(
        "Lagoon",
        SHELL,
        spine,
        "spine",
        9,
        0.052,
        0.3,
        bolts=False,
        coarse=(4, 8),
        cuts=[(0, a, 1, b) for a, b in zip(joints, joints[1:])],
        busy=0,
    )
    # The pale dart that splits the forward end of the spine.
    k.slot(SHELL, (0, 92.6), (0, 114), 5.4 * 0.075, "Pearl", "dagger", 0.066, 0.05)
    for s in (-1, 1):
        shell = SHELL.flip(s)
        # Silver runners swell amidships and split into two rails toward the stern.
        width = [(90, 0.75), (120, 0.95), (150, 1.65), (165, 1.55), (178, 1.0)]
        k.drape(
            "Pearl",
            shell,
            strip(
                91.5,
                178.4,
                [(y, trace(SEAM, y)[0] - w) for y, w in width],
                [(y, trace(SEAM, y)[0] + w) for y, w in width],
            ),
            0.078,
            0.25,
            coarse=(1, 6),
            edge=0.012,
            depth=0.09,
        )
        k.drape("Ink", shell, strip(178.6, 210.8, 9.3, 12.2), 0.048, 0.4, coarse=(1, 3))
        for a, b in ((9.5, 10.35), (11.1, 11.95)):
            k.drape(
                "Pearl", shell, strip(178.6, 211, a, b), 0.082, 0.4, coarse=(1, 3), edge=0.010, depth=0.09
            )

        def outer(y):
            return trace(ARC, y)[0] if y < 118.4 else trace(FLANK, y)[0]

        def flank(u, t, low=94.4, high=210.4):
            y = low + (high - low) * t
            a = trace(SEAM, y)[0] + (1.5 if y < 135 or y > 172 else 2.2)
            return a + (outer(y) - a) * u, y

        front = strip(94.2, 118.2, [(94.2, 15.6), (118.2, 14.2)], ARC)
        k.plating(
            "Lagoon",
            shell,
            front,
            "glacis",
            9,
            swell(0, 0),
            0.3,
            bolts=False,
            busy=0,
            coarse=(3, 3),
            cuts=[(0, 0, 1, 1)],
        )
        k.drape(
            "Lagoon",
            shell,
            lambda u, t: flank(u, t, 118.5),
            swell,
            0.3,
            coarse=(2, 7),
            edge=0.016,
            depth=0.15,
        )
        arc = strip(118.5, 167.2, INNER, ARC)
        k.drape("Lagoon", shell, arc, 0.048, 0.26, coarse=(1, 6), edge=0.008, gap=0.01)
        # Joints pressed into the flank, and scars down to the alloy.
        if k.fine:
            for y in (138.5, 158, 193):
                a, b = trace(SEAM, y)[0] + 2.4, trace(FLANK, y)[0] - 0.4
                k.seam(shell, [(a, y), (b, y)], 0.018, swell(0, y) + 0.004)
        # Paired pale bars cross the edge of the carapace.
        for y0, y1, x in ((179.6, 183.4, 22.6), (187.0, 188.0, 23.4)):
            k.slot(shell, (x, y1), (34.2, y0), 0.15, "Pearl", "bar", swell(0, 185) + 0.002, 0.035)

        k.group = "06 Wing plates"
        lane = [(y, x + 1.2) for y, x in FLANK]
        limit = [
            (119.5, 38),
            (132, 47.0),
            (142, 53.4),
            (148, 57),
            (189.6, 57),
            (190.6, 54),
            (194, 48),
            (196.4, 45),
        ]
        k.plating(
            "Titanium",
            shell,
            strip(119.6, 196.2, lane, limit),
            "wing",
            1.55,
            0.026,
            0.4,
            0,
            coarse=(3, 6),
        )
        k.plating(
            "Titanium",
            shell,
            cutaway((57.25, rim(0, 2.0)), (73.4, rim(2, -0.8))),
            "tip",
            1.4,
            0.026,
            0.4,
            0.4,
            coarse=(2, 3),
        )
        # A dark teal wedge closes the corner by the stern.
        k.drape(
            "Lagoon",
            shell,
            strip(197.2, 208.8, [(197.2, 36.3), (208.8, 37.2)], [(197.2, 43.8), (208.8, 37.5)]),
            0.040,
            0.3,
            coarse=(1, 2),
            edge=0.008,
        )
        for x, y0, y1 in (
            (44.2, 142.4, 154.4),
            (39.2, 138.2, 151.6),
            (33.4, 131.2, 147.6),
            (27.6, 122.6, 145.6),
        ):
            lean = 0.9 if x > 30 else 1.8
            k.slot(shell, (x - lean, y0), (x, y1), 0.15, "Pearl", "dagger", 0.036, 0.04)
        k.slot(shell, (69.0, 155), (70.2, 177.2), 0.20, "Pearl", "dagger", 0.036, 0.04)
        k.hatch(shell, 53.0, 177, 0.036, 0.37)
        k.seam(shell, [(43, 147), (52.5, 165)], 0.016, 0.034)
        k.seam(shell, [(53, 187), (45, 176), (37.5, 176)], 0.016, 0.034)

        k.group = "07 Leading edge"
        # A black bead edges the armour over a ribbed, forward-raked face.
        lead = [(x, a) for x, a, _, _ in RIM[2:]]
        for (x0, a), (x1, b) in zip(lead, lead[1:]):
            rows = [[(x0, a + 0.1), (x1, b + 0.1)], [(x0, a + 1.3), (x1, b + 1.3)]]
            k.sheet("Ink", shell, rows, 0.046, 0.07)

        def brow(x, t):
            a, lip, _ = trace(RIM, x)
            y = a + (lip - a) * t
            z = crown(x, a) - 0.03 + (belly(x, lip) + 0.02 - crown(x, a)) * t
            return across(x), along(y), z

        face = Surface(brow, (0, -1, 0.2)).flip(s)
        k.plating(
            "Titanium",
            face,
            lambda u, t: (20 + 25.5 * t, 0.05 + 0.9 * u),
            "brow",
            1.0,
            0.045,
            0.2,
            0,
            bolts=False,
            depth=0.08,
            coarse=(1, 4),
        )
        for i in range(21 if k.fine else 0):
            x = 46.2 + i * 1.12
            k.sheet(
                "Titanium", face, [[(x, 0.06), (x + 0.5, 0.06)], [(x, 0.95), (x + 0.5, 0.95)]], 0.060, 0.09
            )

        k.group = "08 Trailing edge"

        def aft(x, t):
            y = trace(RIM, x)[2]
            return across(x), along(y), belly(x, y) + (crown(x, y) - belly(x, y)) * t

        wall = Surface(aft, (0.4, 1, 0)).flip(s)
        for a, b in ((37.2, 45.2), (45.8, 54), (54.3, 61.8), (62.2, 73)):
            k.plating(
                "Titanium",
                wall,
                lambda u, t, a=a, b=b: (a + (b - a) * t, 0.05 + 0.88 * u),
                f"aft {a}",
                1.1,
                0.018,
                0.5,
                0.5,
                depth=0.04,
                coarse=(1, 1),
            )

        k.group = "09 Belly"
        for a, b, key in ((1, 17, 1), (17.4, 36, 2), (36.4, 54, 3), (54.4, 72.5, 4)):
            region = cutaway((a, rim(1, 2.0)), (b, rim(2, -2.0)))
            k.plating(
                "Titanium",
                FLOOR.flip(s),
                region,
                f"belly {key}",
                1.9,
                0.02,
                0.6,
                0.3 if key > 1 else 0,
                coarse=(1, 2),
                depth=0.04,
            )
    if k.fine:
        for a, b, y0, y1 in ((-5, 5, 118, 140), (-5, 5, 160, 188)):
            k.drape("Ink", FLOOR, strip(y0, y1, a, b), 0.034, 0.3)
            for i in range(7):
                y = y0 + 1.2 + i * (y1 - y0 - 2) / 7
                k.drape("Titanium", FLOOR, strip(y, y + 1.4, a + 0.6, b - 0.6), 0.046, 0.3, edge=0.005)


def intakes(k):
    k.group = "10 Wedge intakes"
    for s in (-1, 1):
        k.scoop(s, (80, 37.3, 45.0), (104, 35.0, 49.4), (152, 38, 47), -1.12, -0.02)


def lances(k):
    k.group = "11 Wingtip lances"
    body = Spar(
        [
            (94.5, 64.6, 73.4, -1.52, -1.06, 0.09),
            (110, 64.4, 76.4, -1.66, -0.99, 0.13),
            (134, 64.2, 79.3, -1.84, -0.98, 0.18),
            (170, 65.0, 79.5, -1.86, -1.00, 0.18),
            (184, 65.6, 78.6, -1.62, -1.00, 0.16),
            (196, 67.6, 77.4, -1.24, -1.02, 0.08),
        ]
    )
    jaw = Spar(
        [
            (41, 68.4, 70.0, -1.42, -1.35, 0.03),
            (70, 66.6, 71.7, -1.48, -1.32, 0.05),
            (96, 65.0, 73.0, -1.52, -1.28, 0.06),
        ]
    )
    spear = Spar(
        [
            (39.5, 68.3, 70.1, -1.38, -1.25, 0.04),
            (60, 67.4, 71.0, -1.40, -1.14, 0.08),
            (88, 66.4, 72.0, -1.44, -1.05, 0.12),
            (95, 66.3, 72.1, -1.44, -1.05, 0.12),
        ]
    )
    for s in (-1, 1):
        k.spar("Ceramic", body, s)
        k.clad("Ceramic", body, s, 94.8, 195.6, f"lance {s}", size=1.7, busy=0)
        k.spar("Ceramic", jaw, s, "Ceramic")
        k.spar("Lagoon", spear, s, "Lagoon")
        top = spear.facet(0).flip(s)
        for y in (54, 74):
            k.drape("Ink", top, strip(y, y + 0.35, -0.2, 1.2), 0.004, 9, coarse=(1, 1), depth=0.02)
        # Darkened glass at the root of the spear, behind a slim collar.
        for i in (0, 1, 7):
            k.drape(
                "Ink",
                spear.facet(i).flip(s),
                strip(87.6, 94.6, 0.04, 0.96),
                0.006,
                9,
                coarse=(1, 1),
                depth=0.02,
            )
        for facet in (0, 1, 2, 6, 7):
            k.scuffs(spear.facet(facet).flip(s), strip(44, 86, 0.1, 0.9), 5, facet, "Ceramic", 0.0)
        k.cannon(s * across(69.2), -1.32, 41, 22, 0.032)
        # Outboard teal inlay, a dark service slot inboard and two pale slashes below.
        out = body.facet(1).flip(s)
        k.drape(
            "Lagoon", out, strip(137, 170, 0.04, 0.96), 0.034, 0.8, coarse=(1, 1), edge=0.008, depth=0.05
        )
        low = body.facet(2).flip(s)
        for a, b in ((140, 160), (162.4, 168)):
            k.drape("Ink", low, strip(a - 0.5, b + 0.5, 0.50, 0.86), 0.026, 9, coarse=(1, 1), depth=0.04)
            rows = [[(0.66, a), (0.70, a)], [(0.55, b), (0.81, b)]]
            k.sheet("Pearl", low, rows, 0.040, 0.05, 0.006)
        deck = body.facet(0).flip(s)
        k.drape("Ink", deck, strip(137, 167, 0.72, 0.80), 0.030, 9, coarse=(1, 1), depth=0.05)
        for y in (100, 118):
            k.drape("Ink", deck, strip(y, y + 6, 0.40, 0.60), 0.026, 9, coarse=(1, 1), depth=0.04)
            for i in range(5 if k.fine else 0):
                a = y + 0.5 + i * 1.1
                k.drape("Titanium", deck, strip(a, a + 0.6, 0.43, 0.57), 0.036, 9, depth=0.04)
        k.box("Signal", (s * across(72.5), along(196.1), -1.12), (0.16, 0.05, 0.05), 0.006)


def saddle(x, y):
    """Stern roof: a flat centre plate between two rounded engine lobes."""
    x = abs(x)
    settle = ease((y - 209) / 12)
    valley = 0.42 * exp(-(((x - 15.2) / 3.6) ** 2)) * settle
    edge = 0.42 * settle * ease((x - 26) / 10)
    step = 0.05 * settle if x < 10.2 else 0.0
    return crown(x, y) + 0.03 + step - valley - edge


ROOF = plan(saddle)
SIDE = [(209, 36.4), (214, 35.4), (220, 34.2), (226, 33.0), (230, 30.6), (232, 28.6)]


def stern(k):
    k.group = "12 Stern housing"
    n = 30 if k.fine else 12
    rings = []
    for y in (206, 210, 214, 218, 223, 227, 230, 232) if k.fine else (206, 214, 222, 232):
        w = trace(SIDE, y)[0]
        tuck = 0.10 * ease((y - 224) / 8)
        ring = [
            (across(w * (2 * i / n - 1)), along(y), saddle(w * (2 * i / n - 1), y) - 0.02 - tuck)
            for i in range(n + 1)
        ]
        low = -0.92 + 0.10 * ease((y - 215) / 17) + tuck
        ring += [
            (across(w * a), along(y), low + b)
            for a, b in ((0.99, 0.30), (0.86, 0), (-0.86, 0), (-0.99, 0.30))
        ]
        rings.append(ring)
    k.loft("Ink", rings)

    def outer(y):
        return trace(SIDE, y)[0] - 0.35

    # Bright centre plate with two pairs of teal slots.
    plate = strip(212.4, 231.4, [(212.4, -10.0), (231.4, -8.6)], [(212.4, 10.0), (231.4, 8.6)])
    k.drape("Ceramic", ROOF, plate, 0.034, 0.3, coarse=(2, 2), edge=0.012, gap=0.02)
    for s in (-1, 1):
        roof = ROOF.flip(s)
        for x in (4.3, 6.9):
            k.slot(roof, (x, 222.2), (x + 0.9, 230.4), 0.105, "Lagoon", "bar", 0.040, 0.018)
        k.drape(
            "Ceramic",
            roof,
            strip(211.6, 231.4, [(211.6, 10.6), (231.4, 9.3)], [(211.6, 11.9), (231.4, 10.6)]),
            0.070,
            0.3,
            coarse=(1, 2),
            edge=0.010,
            depth=0.10,
        )
        valley = strip(211.4, 231.2, [(211.4, 12.3), (231.2, 11.0)], [(211.4, 19.0), (231.2, 18.6)])
        k.plating(
            "Titanium",
            roof,
            valley,
            "valley",
            9,
            0.022,
            0.16,
            coarse=(2, 2),
            cuts=[(0, 0, 1, 1)],
            bolts=False,
        )

        def lobe(u, t):
            y = 211.4 + 19.6 * t
            return 19.4 + (outer(y) - 19.4) * u, y

        k.plating(
            "Ceramic",
            roof,
            lobe,
            "lobe",
            9,
            0.026,
            0.2,
            busy=0,
            coarse=(2, 2),
            cuts=[(0, 0, 0.5, 0.56), (0.5, 0, 1, 0.56), (0, 0.56, 1, 1)],
        )
        k.drape("Lagoon", roof, strip(212.6, 215.6, 26.4, 31.8), 0.042, 0.3, coarse=(1, 1), edge=0.008)

        def flank(t, y):
            w = trace(SIDE, y)[0]
            tuck = 0.10 * ease((y - 224) / 8)
            top = saddle(w, y) - 0.02 - tuck
            low = -0.62 + 0.10 * ease((y - 215) / 17) + tuck
            return across(w * (0.99 + 0.01 * t)), along(y), low + (top - low) * t

        side = Surface(flank, (1, 0.2, 0)).flip(s)
        k.plating(
            "Ceramic",
            side,
            strip(209.6, 230.4, 0.03, 0.94),
            "stern",
            1.1,
            0.02,
            0.5,
            0.5,
            coarse=(1, 2),
            depth=0.04,
        )
        for i in range(6 if k.fine else 0):
            y = 213 + i * 1.25
            k.drape("Ink", side, strip(y, y + 0.6, 0.30, 0.66), 0.030, 9, depth=0.03)
    under = Surface(lambda x, y: (across(x), along(y), -0.92 + 0.10 * ease((y - 215) / 17)), (0, 0, -1))
    k.plating(
        "Titanium",
        under,
        strip(211.5, 224, -26, 26),
        "under",
        1.3,
        0.02,
        0.6,
        0.4,
        coarse=(1, 1),
        depth=0.04,
    )

    k.group = "13 Engines"
    for s in (-1, 1):
        k.bell(s * PITCH / 2, AXIS, 0.50, 238, 1.15, 48)
        k.bell(s * PITCH * 1.5, AXIS, 0.43, 237, 1.0, 44)
        # Armoured brow over each pair and heat shields between the bells.
        k.beam("Ceramic", (s * 0.06, along(232.2), 0.50), (s * 2.0, along(231.2), 0.22), 0.16, 0.10, 0.014)
        k.beam("Titanium", (s * 0.10, along(232), -0.70), (s * 2.0, along(231.4), -0.66), 0.16, 0.12, 0.014)
        k.beam(
            "Titanium", (s * 1.16, along(231.8), 0.30), (s * 1.16, along(231.8), -0.62), 0.09, 0.14, 0.01
        )
        k.box("Signal", (s * 2.12, along(231.3), 0.16), (0.05, 0.05, 0.10), 0.004)
    k.beam("Titanium", (0, along(232), 0.44), (0, along(232), -0.66), 0.08, 0.14, 0.01)


def build(fine):
    k = Yard(fine)
    fuselage(k)
    nacelles(k)
    carapace(k)
    intakes(k)
    lances(k)
    stern(k)
    return k

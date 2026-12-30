"""Archangel. A like-for-like modern rebuild of the GalSpan heavy fighter, authored from scratch.

The silhouette follows proportions measured from reference screenshots: a short dart of a fuselage
between two deep intake housings, stub wings with a scoop below each, and a great curved blade
hung off either stub that reaches forward into a long pair of guns. All meshes, panel layouts and
finishes are original. Nothing is read from an installed game.

Plans use the GalSpan layout units of 7.5 cm, with Y running aft from the gun muzzles at 18.5.
Heights are in metres.
"""

from math import cos, pi, sin, sqrt, tau

from .galspan import Hull, Spar, Surface, Yard, across, along, box2, plan, strip, weather
from .sable import mix
from .wings import clamp, ease, trace

PITCH = 0.62
AXIS = 0.19
TILING = {"Ceramic": 0.24, "Titanium": 0.27, "Lagoon": 0.22, "Signal": 1 / PITCH}


def dress(paints):
    """Worn silver alloy, cool gunmetal and patchy teal for this hull. Runs inside Blender."""
    weather(paints, 73019, palette=("757577", "424243", "2a4752"))


FUSELAGE = Hull(
    [
        (42.3, 0.3, 0.16, 0.14, 0.12, 0.2, 0.1),
        (45, 1.4, 0.22, 0.14, 0.07, 0.8, 0.03),
        (49, 2.9, 0.29, 0.15, 0.04, 1.8, -0.01),
        (54.5, 4.4, 0.36, 0.17, 0.03, 2.8, -0.06),
        (61.5, 5.8, 0.57, 0.25, 0.02, 3.8, -0.1),
        (69, 7.0, 0.72, 0.3, 0.01, 4.8, -0.15),
        (78, 7.8, 0.82, 0.34, 0.0, 5.6, -0.21),
        (85, 8.0, 0.81, 0.34, -0.04, 5.8, -0.27),
        (100, 8.2, 0.61, 0.32, -0.07, 6.0, -0.34),
        (113, 8.3, 0.60, 0.36, -0.08, 6.0, -0.36),
        (124, 8.2, 0.77, 0.43, -0.05, 6.0, -0.36),
        (138, 7.8, 1.17, 0.58, 0.01, 6.0, -0.34),
        (150, 6.8, 1.1, 0.62, 0.08, 5.0, -0.34),
        (160, 5.0, 0.75, 0.51, 0.13, 3.5, -0.31),
        (165, 3.0, 0.61, 0.47, 0.17, 2.0, -0.27),
    ],
    0.42,
)
CANOPY = [(47.4, 0.3), (50, 1.6), (54, 2.9), (58, 3.4), (61, 3.2)]
# Pale nose cap and the teal spear that runs up through it into the collar.
CAP = [(43, 0.6), (49, 2.6), (54.5, 3.9), (61.5, 4.7), (69, 5.2), (76, 5.3), (80, 4.6)]
SPEAR = [(63.4, 0.12), (70, 0.8), (74, 1.3), (77.6, 2.5), (79.8, 5.3), (84.8, 5.4)]
DORSAL = [(85, 5.0), (87, 5.4), (117, 5.3), (134.8, 5.6)]
CREST = [(124.6, 0.12), (134, 0.95), (141, 1.35), (147, 2.0), (153.2, 4.1), (163, 4.6)]
PETAL = [(135, 5.8), (138, 6.6), (143, 6.7), (147, 6.0), (150, 5.1), (153, 4.05)]

# Centre body and stubs: x, then the leading and trailing edges.
RIM = [
    (0, 85, 178.5),
    (17.4, 85, 178.5),
    (19, 85, 168),
    (19.5, 99, 163.6),
    (20, 114.5, 161.8),
    (21, 120.5, 161.6),
    (23, 128.5, 161.6),
    (24.3, 132, 161.6),
    (26, 136.6, 161.6),
    (37.3, 137.2, 161.6),
]
HIP = [(85, 19), (99, 19.5), (114.5, 20), (120.5, 21), (128.5, 23), (132, 24.3), (136.6, 26)]
STERN = [(161.8, 20), (168, 19), (178.5, 17.4)]
FLARE = [(111.5, 8.5), (117, 10.6), (122, 13), (131, 19), (137.4, 24.6)]
# y, height beside the fuselage and how fast the shoulders round off.
SKIN = [
    (85, 0.59, 0.0012),
    (100, 0.55, 0.0010),
    (120, 0.62, 0.0008),
    (138, 0.72, 0.0005),
    (150, 0.70, 0.0005),
    (160, 0.60, 0.0006),
    (168, 0.52, 0.0006),
    (174, 0.48, 0.0008),
    (178.5, 0.46, 0.0012),
]
FLAT = [(0, 0, 1, 1)]  # A plating pattern of one plate.


def mantle(x, y):
    """The upper skin of the intake housings, the centre body and the stubs."""
    x = abs(x)
    top, fall = trace(SKIN, y)
    z = top - fall * max(0.0, min(x, 22) - 10) ** 2 - 0.036 * max(0.0, x - 22)
    if x < 15:
        z += 0.04 * (1 - (x / 15) ** 4) * ease((y - 150) / 12)
    return z


def belly(x, y):
    x = abs(x)
    base = trace([(85, -0.26), (100, -0.35), (166, -0.36), (178.5, -0.16)], y)[0]
    return mantle(x, y) - 0.26 if x > 23 else trace([(0, base), (19, base), (23, mantle(23, y) - 0.26)], x)[0]


SHELL = plan(mantle)
FLOOR = Surface(lambda x, y: (across(x), along(y), belly(x, y)), (0, 0, -1))

# Blade outline as (y, x), then the inner and outer limits of its teal field.
NEAR = [
    (71.6, 65.0),
    (82, 63.7),
    (93.5, 63.4),
    (100, 62.6),
    (111.8, 62.4),
    (114.5, 61.6),
    (117.5, 60.4),
    (120.5, 58.9),
    (123.5, 57.1),
    (126.5, 55.2),
    (129.5, 52.6),
    (132.5, 46.3),
    (135.5, 41.5),
    (139, 38.5),
    (151, 38.5),
    (154, 40.5),
    (157, 42.6),
    (180, 43.1),
    (200, 43.5),
    (218.6, 43.7),
]
FAR = [
    (71.6, 71.0),
    (78.5, 71.6),
    (87.5, 72.0),
    (96.5, 73.1),
    (105.5, 74.7),
    (111.5, 76.1),
    (114.5, 77.6),
    (117.5, 78.8),
    (120.5, 80.6),
    (123.5, 81.9),
    (126.5, 82.6),
    (147.5, 82.6),
    (156.5, 81.7),
    (165.5, 80.5),
    (171.5, 78.4),
    (177.5, 76.2),
    (180.5, 72.5),
    (183.5, 70.4),
    (186.5, 68.5),
    (190.5, 67.5),
    (192.5, 66.2),
    (198.5, 64.4),
    (200.5, 62.8),
    (201.5, 60.4),
    (204.5, 58.1),
    (210.5, 53.2),
    (218.6, 44.2),
]
FIELD_IN = [
    (71.6, 67.6),
    (111.6, 65.8),
    (114, 65),
    (121, 61),
    (129, 57.4),
    (134.5, 52.4),
    (138.6, 46.6),
    (141, 46),
    (193, 46.6),
    (204, 47.2),
    (218.6, 43.9),
]
FIELD_OUT = [
    (71.6, 69.2),
    (78.5, 69.9),
    (111.6, 73.0),
    (115, 74),
    (118, 76),
    (122, 78),
    (126, 79.2),
    (145, 79.2),
    (166, 76.9),
    (180, 68.6),
    (193.5, 57.6),
    (204, 48.4),
    (218.6, 44.0),
]
# y, drop across the outer rim, depth of the shell at the outer and at the inner edge.
DEPTH = [
    (71.6, 0.10, 0.22, 0.26),
    (95, 0.17, 0.32, 0.30),
    (112, 0.24, 0.34, 0.28),
    (128, 0.34, 0.30, 0.22),
    (151, 0.22, 0.20, 0.20),
    (164, 0.16, 0.15, 0.19),
    (185, 0.10, 0.12, 0.14),
    (204, 0.04, 0.08, 0.10),
    (218.6, 0.02, 0.07, 0.07),
]


# Chordwise height offsets, shared by the upper skin, rolled rims and underside.
WASH = [
    (71, 0), (106, -0.07), (126, -0.01), (150, 0.02), (172, 0.09),
    (190, -0.04), (200, -0.22), (204, -0.25), (219, -0.40),
]


def slope(x, y):
    """Blend the level gun arm into the falling outboard blade."""
    arm = -0.31 - 0.006 * (x - 68)
    blade = 0.24 - 0.0185 * (x - 40)
    wash = trace(WASH, y)[0]
    return arm + (blade - arm) * ease((y - 98) / 32) + wash


def lune(x, y):
    """Upper skin of a blade, with both rims folded down."""
    x = abs(x)
    low, high = trace(FIELD_IN, y)[0], trace(FIELD_OUT, y)[0]
    z = slope(x, y)
    if x > high:
        t = clamp((x - high) / max(0.05, trace(FAR, y)[0] - high))
        z -= trace(DEPTH, y)[0] * t**1.4
    elif x < low:
        z -= 0.05 * clamp((low - x) / max(0.05, low - trace(NEAR, y)[0])) ** 1.4
    return z


BLADE = plan(lune)


def keel(y):
    """Three points across the underside of a blade, inner edge first, as (x, z)."""
    a, b = trace(NEAR, y)[0], trace(FAR, y)[0]
    _, outer, inner = trace(DEPTH, y)
    w = b - a
    low, high = lune(a, y) - inner, lune(b, y) - outer
    return (a + 0.03 * w, low), (a + 0.5 * w, 0.25 * low + 0.75 * high), (b - 0.10 * w, high)


def fuselage(k):
    k.group = "01 Fuselage"
    stations = [42.6, 45, 49, 54.5, 61.5, 69, 78, 85, 100, 113, 124, 138, 150, 160, 164.6]
    if k.fine:
        stations = sorted({*stations, 43.6, 47, *range(50, 63, 2), 65, 73, 92, 106, 131, 144, 155})
    k.body(FUSELAGE, stations, CANOPY[1:], 0.80, far_segments=10)
    deck = FUSELAGE.deck

    def side(y):
        return FUSELAGE.row(y)[0] * 0.9995

    k.drape(
        "Ceramic",
        deck,
        lambda s, t: (sin((s - 0.5) * pi) * side(42.3 + 4.6 * t), 42.3 + 4.6 * t),
        0.016,
        0.07,
        coarse=(2, 1),
    )
    # Bow, side bars and the pale cross behind the glass.
    house = [(46.9, 0.05), (47.2, 0.5), *((y, w + 0.5) for y, w in CANOPY)]
    for s in (-1, 1):

        def shoulder(a, b, inner, outer):
            def region(u, t):
                y = a + (b - a) * t
                near, far = trace(inner, y)[0], trace(outer, y)[0] if outer else side(y)
                return s * (near + (far - near) * sin(u * pi / 2) ** 0.9), y

            return region

        sheets = (
            # paint, from, to, inner and outer limit, lift
            ("Ceramic", 47, 54.5, house, CAP, 0.022),
            ("Ceramic", 54.5, 61.2, house, CAP, 0.022),
            ("Lagoon", 47, 54.5, [(y, x + 0.1) for y, x in CAP], None, 0.016),
            ("Lagoon", 54.5, 66, [(y, x + 0.1) for y, x in CAP], None, 0.016),
            ("Lagoon", 66, 79.6, [(y, x + 0.1) for y, x in CAP], None, 0.016),
            ("Ceramic", 67.0, 79.4, [(y, x + 0.16) for y, x in SPEAR], CAP, 0.024),
            ("Lagoon", 79.8, 85, [(79, 5.5), (86, 5.5)], None, 0.018),
            ("Lagoon", 85.2, 101, [(y, x + 0.18) for y, x in DORSAL], None, 0.018),
            ("Lagoon", 101, 117, [(y, x + 0.18) for y, x in DORSAL], None, 0.018),
            ("Lagoon", 117, 134.8, [(y, x + 0.18) for y, x in DORSAL], None, 0.018),
            ("Lagoon", 134.9, 153, [(y, x + 0.16) for y, x in PETAL], None, 0.018),
        )
        for paint, a, b, inner, outer, lift in sheets:
            region = shoulder(a, b, inner, outer)
            k.drape(paint, deck, region, lift, 0.12, coarse=(1, 1), edge=0.008, gap=0.014)
        band, cheek = FUSELAGE.band.flip(s), FUSELAGE.cheek.flip(s)
        for a, b in ((42.6, 54.5), (54.5, 69), (69, 86)):
            k.drape(
                "Lagoon" if a > 50 else "Ceramic",
                band,
                strip(a, b, 0.02, 0.98),
                0.018,
                0.3,
                coarse=(1, 1),
                edge=0.008,
                gap=0.014,
            )
            k.plating(
                "Ceramic",
                cheek,
                strip(a, b, 0.0, 1.0),
                f"cheek {a}",
                1.0,
                0.018,
                0.3,
                0,
                coarse=(1, 1),
                bolts=a > 54,
            )
        # Small quarter lights behind the cross.
        k.drape(
            "Ink",
            deck,
            strip(62.7, 66.9, [(62.7, s * 0.5), (66.9, s * 2.6)], [(62.7, s * 4.0), (66.9, s * 3.7)]),
            0.018,
            0.1,
            coarse=(1, 1),
        )
        k.drape(
            "Glass",
            deck,
            strip(63.0, 66.4, [(63.0, s * 0.9), (66.4, s * 2.7)], [(63.0, s * 3.6), (66.4, s * 3.4)]),
            0.032,
            0.1,
            coarse=(1, 1),
            depth=0.014,
        )
        outer = [(62.7, 4.15), (66.9, 3.85)]
        k.drape("Ceramic", deck, shoulder(62.6, 66.9, outer, CAP), 0.024, 0.12, coarse=(1, 1), edge=0.006)
        # Bright petals either side of the spine carry a diamond port each.
        inner = [(y, x + 0.1) for y, x in CREST]
        k.drape(
            "Ceramic",
            deck,
            strip(135, 152.6, [(y, s * x) for y, x in inner], [(y, s * x) for y, x in PETAL]),
            0.056,
            0.12,
            coarse=(1, 2),
            edge=0.016,
            depth=0.08,
        )
        port = deck.frame(s * 4.0, 141.4)
        for finish, r, low, high in (
            ("Titanium", 1.22, 0.0, 0.068),
            ("Ink", 1.0, 0.0, 0.076),
            ("Glass" if s > 0 else "Lagoon", 0.62, 0.05, 0.086),
        ):
            spot = [(0, -0.24 * r), (0.125 * r, -0.03 * r), (0.125 * r, 0.05 * r), (0, 0.24 * r)]
            spot += [(-0.125 * r, 0.05 * r), (-0.125 * r, -0.03 * r)]
            k.pad(finish, port, spot, low, high, 0.004)
        if k.fine:
            for y in (88, 102, 116):
                k.bolt(deck, s * 4.9, y, 0.044)
    sole = FUSELAGE.keel
    for a, b in ((43, 60), (60, 85)):
        k.plating("Titanium", sole, strip(a, b, 0.03, 0.97), f"keel {a}", 1.2, 0.018, 0.4, coarse=(1, 1))
    k.box("Ink", (0, along(56), 0.18), (0.14, 0.30, 0.08), 0.012)
    k.box("Drive", (0, along(56) - 0.152, 0.175), (0.08, 0.012, 0.03))

    k.group = "02 Cockpit"
    for a, b in ((47.6, 53.4), (54.0, 60.7)):
        glass = strip(a, b, [(y, -w) for y, w in CANOPY], CANOPY)
        k.drape("Glass", deck, glass, 0.022, 0.1, coarse=(2, 1), depth=0.016)
    for s in (-1, 1):
        inner, outer = [(y, s * (w - 0.1)) for y, w in CANOPY], [(y, s * w) for y, w in house]
        k.drape("Ink", deck, strip(47.2, 61.2, inner, outer), 0.030, 0.1, coarse=(1, 3), edge=0.006)
    k.drape("Ink", deck, strip(53.4, 54.0, -2.8, 2.8), 0.030, 0.1, coarse=(2, 1), edge=0.005)
    k.drape("Pearl", deck, strip(61.1, 62.5, -4.9, 4.9), 0.040, 0.1, coarse=(2, 1), edge=0.010)
    ribs = strip(62.4, 67, [(62.4, -0.5), (67, -2.5)], [(62.4, 0.5), (67, 2.5)])
    k.drape("Ceramic", deck, ribs, 0.030, 0.1, coarse=(1, 1), edge=0.008)
    k.crew(0, along(57.4), 0.31, 0.58)


def dorsal(k):
    k.group = "03 Dorsal armour"
    deck = FUSELAGE.deck
    spear = strip(63.6, 84.8, [(y, -x) for y, x in SPEAR], SPEAR)
    k.drape("Lagoon", deck, spear, 0.036, 0.11, coarse=(2, 4), edge=0.008)

    # Long grey fairing with ribs pressed along it, then a pale collar crossed by teal stripes.
    def slab(a, b, finish, lift, key):
        table = [(y, w - 0.05) for y, w in DORSAL]
        region = strip(a, b, [(y, -w) for y, w in table], table)
        k.drape(finish, deck, region, lift, 0.12, coarse=(2, 1), edge=0.012, gap=0.02, depth=0.07)
        k.scuffs(deck, region, 14, key, "Pearl", lift)

    slab(85.3, 100, "Titanium", 0.042, 1)
    slab(100, 117, "Titanium", 0.042, 2)
    for i in range(5 if k.fine else 0):
        x = -3.2 + 1.6 * i
        for a, b in ((87.5, 98.8), (101.2, 110.4 if abs(x) < 2 else 115.6)):
            k.drape("Ink", deck, strip(a, b, x - 0.13, x + 0.13), 0.046, 0.2, depth=0.03)
            k.drape("Ceramic", deck, strip(a, b, x + 0.16, x + 0.42), 0.054, 0.2, depth=0.03)
    for a, b in ((117.2, 125.6), (127.2, 130.6), (132.2, 134.7)):
        slab(a, b, "Ceramic", 0.050, a)
    for y in (125.7, 130.7):
        k.drape("Lagoon", deck, strip(y, y + 1.4, -5.5, 5.5), 0.036, 0.12, coarse=(2, 1), edge=0.006)
    k.drape(
        "Lagoon",
        deck,
        strip(124.8, 153, [(y, -x) for y, x in CREST], CREST),
        0.066,
        0.12,
        coarse=(2, 5),
        edge=0.012,
        depth=0.08,
    )

    # The spine sinks into the body ahead of the stern cover.
    def merge(x, y):
        w = FUSELAGE.row(y)[0]
        return max(mantle(x, y), FUSELAGE.over(x, y) if abs(x) < w else 0.0)

    for a, b in ((153.1, 157.6), (157.6, 161.5)):
        k.drape("Lagoon", plan(merge), strip(a, b, -6.6, 6.6), 0.038, 0.12, coarse=(3, 1), edge=0.01, gap=0.014)
    frame = deck.frame(0, 113.6)
    k.turned("Ink", frame, [(0.0, 0.19), (0.05, 0.19)], 28)
    k.turned("Titanium", frame, [(0.0, 0.16), (0.075, 0.15), (0.12, 0.09), (0.13, 0.03)], 28)
    k.box("Drive", (0, along(113.6) - 0.155, 0.67), (0.07, 0.014, 0.03))


def housings(k):
    """Deep intakes beside the nose. The lip rakes forward toward the fuselage."""
    beam = Spar(
        [
            (86, 7.0, 18.8, -0.10, 0.56, 0.05),
            (92, 7.0, 19.0, -0.34, 0.58, 0.08),
            (102, 7.0, 19.4, -0.41, 0.57, 0.10),
            (112, 7.0, 19.7, -0.38, 0.59, 0.10),
            (121, 7.0, 20.9, -0.16, 0.64, 0.10),
            (132, 7.0, 23.3, -0.11, 0.67, 0.10),
            (138, 7.0, 25.8, -0.11, 0.70, 0.10),
        ]
    )
    for s in (-1, 1):
        k.group = "04 Intake housings"
        k.spar("Ceramic", beam, s, plating=0.018)
        for a, b, key in ((86.2, 108.0, "fore"), (109.3, 118.5, "mid"), (119.8, 137.8, "aft")):
            k.clad("Ceramic", beam, s, a, b, f"housing {key} {s}", (1, 2, 3, 4, 5), 1.3, 0.35)
        for a, b in ((108.0, 109.3), (118.5, 119.8)):
            for i in (1, 2, 3):
                part = strip(a, b, 0.0, 1.0)
                k.drape("Pearl", beam.facet(i).flip(s), part, 0.030, 9, coarse=(1, 1), depth=0.04)

        def spot(x, y, z):
            return s * across(x), along(y), z

        low = -0.09
        k.loft(
            "Ceramic",
            [
                [spot(x, y, z) for x, y in ((8.5, 69.4), (18.4, 74.9), (18.9, 86.6), (8.5, 86.6))]
                for z in (low - 0.03, low + 0.03)
            ],
            0.008,
        )
        for x, front, turn, brow in ((8.5, 69.8, 0.75, 0.74), (18.55, 75.1, -0.75, 0.62)):
            wall = ((front, low), (86.6, low), (86.6, brow - 0.03), (83.6, brow), (82.4, brow - 0.06))
            k.loft("Ceramic", [[spot(x + d, y, z) for y, z in wall] for d in (0, turn)], 0.006)
        brow = strip(83.4, 86.6, 8.5, 18.9)
        k.drape("Ceramic", SHELL.flip(s), brow, 0.028, 0.14, coarse=(1, 1), edge=0.01, depth=0.10)
        k.box("Ink", spot(13.6, 85.6, 0.30), (0.70, 0.06, 0.74))
        if k.fine:
            # Vanes stand in the mouth behind a ribbed floor.
            for i in range(6):
                k.box("Titanium", spot(13.6, 84.9, 0.02 + 0.115 * i), (0.68, 0.07, 0.022))
            for i in range(4):
                x = 10.6 + 1.9 * i
                a, b = spot(x, 73.4 + 1.0 * i, low + 0.04), spot(x, 83.4, low + 0.04)
                k.beam("Titanium", a, b, 0.05, 0.05, 0.005)


def body(k):
    k.group = "05 Centre body"
    columns = sorted({*(-x for x, *_ in RIM if x), -4, -8, -12, -15, -22, -29, -33})
    if not k.fine:
        columns = [-37.3, -26, -23, -20, -19, -17.4, -9]
    columns = [*columns, 0, *(-x for x in reversed(columns))]
    n = 26 if k.fine else 6
    top, bottom = [], []
    for j in range(n + 1):
        row, under = [], []
        for x in columns:
            fore, aft = trace(RIM, abs(x))
            y = fore + (aft - fore) * j / n
            row.append((across(x), along(y), mantle(x, y) - (0.010 if k.fine else 0.03)))
            low = belly(x, y)
            # The housings close the front of the body from below.
            low += (mantle(x, y) - 0.10 - low) * (1 - ease((y - 122) / 14)) if abs(x) > 7 else 0
            under.append((across(x), along(y), low))
        top.append(row)
        bottom.append(under)
    k.slab("Ink", top, bottom)

    side = [(y, max(6.7, FUSELAGE.row(y)[0] - 0.1)) for y in range(84, 164, 2)]
    flare = [(y, x + 0.12) for y, x in FLARE]
    hip = [(y, x - 0.05) for y, x in HIP]
    for s in (-1, 1):
        shell = SHELL.flip(s)
        k.group = "06 Shoulder plates"

        def plate(paint, a, b, near, far, lift=0.028, **options):
            options = {"coarse": (1, 1), "edge": 0.009, "gap": 0.016, "grain": 0.14, **options}
            k.drape(paint, shell, strip(a, b, near, far), lift, **options)

        for a, b in ((86.7, 97), (97, 107.9)):
            k.plating(
                "Ceramic",
                shell,
                strip(a, b, side, hip),
                "roof",
                9,
                0.028,
                0.14,
                busy=1,
                coarse=(1, 1),
                cuts=FLAT,
            )
        for a, b in ((108.0, 109.3), (118.5, 119.8)):
            near = [(y, max(x, trace(side, y)[0])) for y, x in flare]
            plate("Pearl", a, b, side if a < 110 else near, hip, 0.044, edge=0.010, gap=0)
        plate("Ceramic", 109.4, 111.4, side, hip)
        plate("Ceramic", 111.4, 118.4, flare, hip)
        for a, b in ((119.9, 128), (128, 136.4)):
            k.plating(
                "Ceramic",
                shell,
                strip(a, b, flare, hip),
                "hip",
                9,
                0.028,
                0.14,
                busy=0,
                coarse=(1, 1),
                cuts=FLAT,
            )
        lane = [(y, x - 0.05) for y, x in FLARE]
        plate("Lagoon", 113, 124, side, lane, 0.034)
        plate("Lagoon", 124, 137.4, side, lane, 0.034, coarse=(1, 2))
        # Behind the flare the teal crosses the stub in two bands round a grey service bay.
        plate("Lagoon", 137.5, 142.9, side, 24.8, 0.034)
        plate("Lagoon", 138.2, 142.9, 25, 37.1, 0.034)
        plate("Lagoon", 143.0, 158.2, side, 19.4, 0.034, coarse=(1, 2))
        plate("Lagoon", 158.4, 161.4, side, 19.6, 0.034)
        plate("Lagoon", 158.4, 161.4, 19.8, 37.1, 0.034)
        curve = [
            (150.6 + d, 19.8 + 4.4 * (1 - sqrt(max(0.0, 1 - (d / 7.7) ** 2)))) for d in range(-7, 8)
        ]
        bay = [(143.1, curve[0][1] + 0.5), *curve[1:-1], (158.1, curve[-1][1] + 0.5)]
        plate("Titanium", 143.2, 158.1, [(y, x + 0.12) for y, x in bay], 36.9, 0.022, coarse=(1, 2))
        k.drape("Ink", shell, strip(144.0, 157.2, 26.6, 28.0), 0.030, 0.3, coarse=(1, 1), depth=0.03)
        if k.fine:
            for i in range(9):
                y = 144.8 + i * 1.38
                k.drape("Ceramic", shell, strip(y, y + 0.7, 26.8, 27.8), 0.042, 9, edge=0.004)
            for y in (145.6, 155.4):
                for x in (30, 35.6):
                    k.bolt(shell, x, y, 0.023)
            k.seam(shell, [(29.6, 150.6), (36.2, 150.6)], 0.016, 0.026)
        # Paired white bars, each broken into lamps.
        for y in (143.9, 154.5):
            plate("Ink", y - 1.25, y + 1.25, 8.4, 18.6, 0.040, coarse=(1, 1), gap=0, edge=0)
            count = 5 if k.fine else 1
            for i in range(count):
                a = 8.7 + 9.6 * i / count
                plate("Pearl", y - 0.9, y + 0.9, a, a + 9.6 / count - 0.25, 0.056, gap=0)
        # Rounded stern under a raised cover.
        cover = [(159.8, 12.4), (174.6, 15.0)]
        hem = [(y, x - 0.05) for y, x in STERN]
        plate("Lagoon", 161.6, 168.4, [(y, x + 0.2) for y, x in cover], hem, 0.028, coarse=(1, 2))
        plate("Lagoon", 168.4, 174.4, [(y, x + 0.2) for y, x in cover], hem, 0.028, coarse=(1, 2))
        plate("Ceramic", 174.7, 178.4, 0.1, hem, 0.040, edge=0.012, coarse=(2, 1))
        for a, b in ((161.6, 168), (168, 174.4)):
            part = strip(a, b, 0.0, [(y, x) for y, x in cover])
            k.drape("Lagoon", shell, part, 0.056, 0.13, coarse=(2, 2), edge=0.014, gap=0.012, depth=0.09)
            k.scuffs(shell, part, 8, a + s, "Ceramic", 0.057)
        if k.fine:
            k.seam(shell, [(9.0, 163), (10.6, 173.6)], 0.018, 0.060)
            for x in (3.2, 6.4):
                k.drape("Ink", shell, strip(170.6, 173.2, x, x + 1.9), 0.062, 0.2, depth=0.03)

        def eave(t, y):
            x = trace(HIP, y)[0]
            return across(x), along(y), mantle(x, y) - 0.24 * (1 - t)

        wall = Surface(eave, (1, 0, 0)).flip(s)
        runs = ((86.7, 97), (97, 107.9), (109.4, 118.4), (119.9, 128), (128, 136.5))
        for a, b in runs if k.fine else ((86.7, 118.4), (119.9, 136.5)):
            k.drape("Ceramic", wall, strip(a, b, 0.0, 0.94), 0.020, 0.3, coarse=(1, 1), edge=0.008, gap=0.016)
        for a, b in ((108.0, 109.3), (118.5, 119.8)):
            k.drape("Pearl", wall, strip(a, b, 0.0, 1.0), 0.036, 9, coarse=(1, 1), depth=0.06)

        k.group = "07 Edges"

        def close(column):
            def place(x, t):
                y = trace(RIM, x)[column]
                return across(x), along(y), belly(x, y) + (mantle(x, y) - belly(x, y)) * t

            return Surface(place, (0, 2 * column - 1, 0)).flip(s)

        def flank(t, y):
            x = trace(STERN, y)[0]
            return across(x), along(y), belly(x, y) + (mantle(x, y) - belly(x, y)) * t

        for a, b, wall in (
            (26.4, 37.1, close(0)),
            (20.4, 23, close(1)),
            (23.2, 37.1, close(1)),
            (0.4, 8.6, close(1)),
            (8.8, 17.2, close(1)),
        ):

            def run(u, t, a=a, b=b):
                return a + (b - a) * u, 0.05 + 0.88 * t

            k.plating(
                "Titanium" if a < 10 else "Ceramic",
                wall,
                run,
                "wall",
                9,
                0.016,
                0.4,
                busy=0,
                coarse=(1, 1),
                depth=0.04,
                cuts=FLAT,
            )
        for a, b in ((162, 170), (170, 178.2)):
            k.plating(
                "Ceramic",
                Surface(flank, (1, 0.1, 0)).flip(s),
                strip(a, b, 0.04, 0.93),
                f"stern {a}",
                9,
                0.016,
                0.4,
                busy=1,
                coarse=(1, 1),
                depth=0.04,
                cuts=FLAT,
            )
        k.box("Titanium", (s * across(37.3), along(149.4), 0.25), (0.05, 1.60, 0.18), 0.012)

        k.group = "08 Belly"
        for a, b, y0, y1 in (
            (0.3, 6.8, 86, 112),
            (0.3, 6.8, 112, 138),
            (0.3, 8.8, 138.4, 177),
            (9, 18.4, 138.4, 162),
            (9, 17, 162.2, 177),
            (18.7, 22.9, 138.4, 161),
        ):
            k.plating(
                "Titanium",
                FLOOR.flip(s),
                strip(y0, y1, a, b),
                f"belly {a} {y0}",
                1.4,
                0.018,
                0.5,
                0.4,
                coarse=(1, 3),
                depth=0.04,
            )
        stub = strip(138.4, 160.8, 23.3, 36.8)
        k.plating(
            "Titanium", FLOOR.flip(s), stub, "stub", 1.2, 0.018, 0.5, 0.2, coarse=(1, 1), depth=0.04
        )

    k.group = "09 Engines"
    for s in (-1, 1):
        k.bell(s * PITCH / 2, AXIS, 0.225, 183.2, 0.62, 36, idle=True)
        k.bell(s * PITCH * 1.5, AXIS, 0.170, 182.4, 0.50, 32, idle=True)


def scoops(k):
    """A hexagonal scoop under each stub, its mouth raked back toward the wing."""
    beam = Spar(
        [
            (137.4, 26.9, 36.2, -0.34, 0.40, 0.24),
            (150, 26.4, 36.7, -0.46, 0.42, 0.25),
            (161.5, 25.4, 36.7, -0.28, 0.40, 0.22),
            (167, 26.6, 35.6, -0.12, 0.34, 0.15),
            (173.4, 28.4, 33.8, 0.03, 0.25, 0.07),
        ]
    )
    for s in (-1, 1):
        k.group = "10 Stub scoops"
        k.spar("Ceramic", beam, s, plating=0.018)
        k.clad("Ceramic", beam, s, 137.6, 173.2, f"scoop {s}", range(1, 8), 1.0, 0.45)
        k.clad("Ceramic", beam, s, 161.8, 173.2, f"cone {s}", (0,), 1.0, 0)
        base = beam.ring(137.4)
        cx = sum(p[0] for p in base) / 8

        def hoop(scale, rake, shift):
            """The section reduced about its centre and leaned forward at the foot."""
            out = []
            for x, y, z in base:
                z = 0.03 + (z - 0.03) * scale
                lean = clamp((0.40 - z) / 0.74)
                out.append((s * (cx + (x - cx) * scale), y - rake * (0.06 + 0.53 * lean) + shift, z))
            return out

        k.loft("Ceramic", [hoop(1.05, 0, 0.0), hoop(1.05, 1, 0), hoop(0.82, 1, 0), hoop(0.82, 0, 0.0)], 0, True)
        if k.fine:
            liner = [hoop(0.83, 0, 0), hoop(0.83, 0.97, 0), hoop(0.79, 0.97, 0), hoop(0.79, 0, 0)]
            k.loft("Ink", liner, 0, True)
        k.loft("Ink", [hoop(0.86, 0.0, -0.02), hoop(0.86, 0.0, 0.03)])
        x = s * cx
        if k.fine:
            k.ring("Titanium", (x, along(136.2), 0.03), 0.25, 0.20, 0.10, "y", 0, 28)
        k.lathe(
            "Titanium",
            (x, along(136.4), 0.03),
            "y",
            [(-0.16, 0.03), (-0.10, 0.09), (0.06, 0.12)],
            24,
            0,
            False,
        )
        k.lathe("Signal", (x, along(136.4) - 0.17, 0.03), "y", [(-0.03, 0.02), (0.03, 0.045)], 12, 0, False)
        if k.fine:
            for i in range(10):
                q = tau * i / 10
                a = (x + 0.10 * cos(q), along(136.5), 0.03 + 0.10 * sin(q))
                b = (x + 0.23 * cos(q), along(136.5), 0.03 + 0.23 * sin(q))
                k.beam("Titanium", a, b, 0.05, 0.016)
        # A blanked outlet at the tail of the cone.
        spot = (x, along(173.4), 0.14)
        k.box("Ink", spot, (0.28, 0.06, 0.12), 0.01)
        for d in (-0.03, 0.03) if k.fine else ():
            k.box("Titanium", (x, along(173.4) + 0.03, 0.14 + d), (0.24, 0.03, 0.02))


def blades(k):
    low, high = NEAR[0][0], NEAR[-1][0]
    spots = sorted({y for table in (NEAR, FAR, FIELD_IN, FIELD_OUT) for y, _ in table})
    if k.fine:
        spots = sorted({*spots, *range(74, 218, 6)})
    else:
        spots = [
            low, 78.5, 91, 95, 104, 111.8, 117.5, 120.5, 126.5, 129.5, 132.5, 135.5,
            139, 151, 157, 164, 171.5, 182, 186.5, 190.5, 195, 200.5, 201.5, 210.5, high,
        ]

    def under(t, y):
        points = keel(y)
        i = 0 if t < 1 else 1
        x, z = mix(points[i], points[i + 1], t - i)
        return across(x), along(y), z

    for s in (-1, 1):
        k.group = "11 Blades"
        rings = []
        sink = 0.012 if k.fine else 0.02
        for y in spots:
            a, b, c, d = (trace(table, y)[0] for table in (NEAR, FIELD_IN, FIELD_OUT, FAR))
            line = [a, b, *(b + (c - b) * i / 4 for i in range(1, 4)), c, c + (d - c) * 0.55, d]
            if not k.fine:
                line = [a, b, c, d]
            ring = [(s * across(x), along(y), lune(x, y) - sink) for x in line]
            rings.append(ring + [(s * across(x), along(y), z - (0 if k.fine else 0.014)) for x, z in reversed(keel(y))])
        k.loft("Ink", rings)
        top = BLADE.flip(s)
        inner, outer = ([(y, x + d) for y, x in t] for t, d in ((FIELD_IN, -0.12), (FIELD_OUT, 0.12)))
        near, far = [(y, x + 0.05) for y, x in NEAR], [(y, x - 0.05) for y, x in FAR]

        joints = (78.6, 95, 111.9, 113.0, 121, 128, 143.6, 159, 174, 189, 204.6)
        if not k.fine:
            joints = (78.6, 111.9, 113, 121, 128, 138.6, 143.6, 166, 180, 193, 200, 204.6)
        for a, b in zip(joints, joints[1:]):
            if b - a < 2:
                continue
            field = strip(a, b, FIELD_IN, FIELD_OUT)
            tight = 0.13 if a < 128 or a > 165 else 0.22
            k.drape("Lagoon", top, field, 0.026 if k.fine else 0.033, tight, coarse=(1, 1), edge=0.009, gap=0.016)
            k.scuffs(top, field, 10, a + s, "Ceramic", 0.027)
        # Pale rims, broken into plates.
        joints = (78.6, 90, 101, 111.9, 113, 121, 126.5, 137, 147.5, 159, 170, 180.5, 191, 201.5, 204.6)
        if not k.fine:
            joints = (78.6, 111.9, 113, 121, 126.5, 147.5, 170, 183.5, 204.6)
        for a, b in zip(joints, joints[1:]):
            if b - a < 2:
                continue
            k.plating(
                "Ceramic",
                top,
                strip(a, b, outer, far),
                "rim",
                9,
                0.026 if k.fine else 0.030,
                0.13,
                busy=0,
                bolts=b - a > 5,
                coarse=(1, 1),
                cuts=FLAT,
            )
        joints = (78.6, 90, 101, 111.9, 113, 120.5, 129.5, 135.5, 139, 151, 157, 170, 182, 193, 204.6)
        if not k.fine:
            joints = (78.6, 111.9, 113, 120.5, 129.5, 135.5, 139, 151, 157, 172, 189, 200, 204.6)
        for a, b in zip(joints, joints[1:]):
            if b - a < 2:
                continue
            k.plating(
                "Ceramic",
                top,
                strip(a, b, near, inner),
                "hem",
                9,
                0.026 if k.fine else 0.030,
                0.13,
                busy=0,
                bolts=b - a > 8,
                coarse=(1, 1),
                cuts=FLAT,
            )
        for a, b in ((204.8, 211), (211, 218.2)):
            k.drape("Ceramic", top, strip(a, b, near, far), 0.026, 0.14, coarse=(1, 1), edge=0.009, gap=0.016)
        k.drape("Ceramic", top, strip(71.8, 78.4, near, far), 0.026, 0.14, coarse=(1, 1), edge=0.009)
        # Raised joint where the arm meets the blade.
        k.drape("Titanium", top, strip(111.95, 112.95, near, far), 0.044, 0.12, coarse=(1, 1), edge=0.008)

        def border(table, a, b):
            rows = [(y, x) for y, x in table if a <= y <= b]
            return [(s * across(x), along(y), lune(x, y) - 0.035) for y, x in rows]

        k.edging("Ceramic", [*border(FAR, 71, 219)], (s, 0), 0.035, 0.055)
        k.edging("Ceramic", [*border(NEAR, 71, 219)], (-s, 0), 0.030, 0.050)

        k.group = "12 Blade fittings"
        fittings(k, top, s)

        k.group = "13 Blade underside"
        shade = Surface(under, (0, 0, -1)).flip(s)

        def skirt(t, y):
            x, z = keel(y)[2]
            w = trace(FAR, y)[0]
            return mix((across(w), along(y), lune(w, y) - 0.05), (across(x), along(y), z), t)

        joints = (72.5, 95, 112, 128, 143, 160, 178, 196, 212) if k.fine else (72.5, 112, 128, 160, 182, 196, 212)
        for a, b in zip(joints, joints[1:]):
            for u, v in ((0.02, 0.98), (1.02, 1.98)):
                k.plating(
                    "Titanium",
                    shade,
                    strip(a, b, u, v),
                    f"under {a} {u}",
                    1.5,
                    0.016,
                    0.3,
                    0.3,
                    coarse=(1, 1),
                    depth=0.04,
                )
            k.drape(
                "Ceramic",
                Surface(skirt, (1, 0, -0.3)).flip(s),
                strip(a, b, 0.06, 0.98),
                0.016,
                0.25,
                coarse=(1, 1),
                edge=0.008,
                gap=0.016,
                depth=0.04,
            )

        def lapel(t, y):
            x, z = keel(y)[0]
            w = trace(NEAR, y)[0]
            return mix((across(w), along(y), lune(w, y) - 0.05), (across(x), along(y), z), t)

        joints = (72.5, 95, 112, 121, 129, 135.5, 139, 151, 157, 175, 195, 212)
        if not k.fine:
            joints = (72.5, 112, 129, 139, 151, 157, 212)
        for a, b in zip(joints, joints[1:]):
            part = strip(a, b, 0.04, 0.96)
            face = Surface(lapel, (-1, -0.6 if a < 150 else 0.6, 0)).flip(s)
            k.drape("Ceramic", face, part, 0.014, 0.25, coarse=(1, 1), edge=0.006, gap=0.014, depth=0.04)

        # Hinge between the stub and the blade.
        k.group = "14 Hinges"
        k.box("Ink", (s * across(38.4), along(145), 0.17), (0.34, 0.92, 0.20), 0.02)
        for y in (140.6, 145, 149.4) if k.fine else (145,):
            k.drum("Titanium", (s * across(37.9), along(y), 0.20), 0.13, 0.20, "y", 0.012, 24)


def fittings(k, top, s):
    """Ducts, hatches and scribed panels on the upper face of a blade."""

    def capsule(x, y0, y1, wide, grow, finish, lift, power=2.0):
        mid, half = (y0 + y1) / 2, (y1 - y0) / 2 + grow

        def region(u, t):
            q = 2 * t - 1
            w = (wide / 2 + grow) * max(0.35, 1 - abs(q) ** (6 * power)) ** 0.5
            return x + (2 * u - 1) * w, mid + half * q

        k.drape(finish, top, region, lift, 0.12, coarse=(1, 2), depth=0.04)

    ducts = ((61.0, 2.5, 129.6), (57.0, 2.3, 131.0), (52.7, 2.1, 135.6), (69.6, 6.0, 126.6))
    for x, wide, front in ducts:
        capsule(x, 145.0, 158.2, wide, 0.32, "Ceramic", 0.036, 1 if wide < 3 else 2)
        if k.fine:
            capsule(x, 145.0, 158.2, wide, 0.0, "Ink", 0.043, 1 if wide < 3 else 2)
        capsule(x, 145.6, 157.6, wide - 1.0, 0.0, "Lagoon", 0.052, 1 if wide < 3 else 2)
        if k.fine and wide > 3:
            for i in range(5):
                y = 148 + i * 1.6
                k.drape("Ink", top, strip(y, y + 0.7, x - 1.8, x + 1.8), 0.058, 0.3, depth=0.03)

        # Each duct swells aft out of the skin and ends in a dark mouth.
        def swell(u, v, front=front):
            return 0.030 + 0.105 * ((v - front) / (143.2 - front)) ** 1.5

        taper = [(front, 0.22 * wide), (143.2, 0.5 * wide)]
        left, right = [(y, x - w) for y, w in taper], [(y, x + w) for y, w in taper]
        k.drape("Lagoon", top, strip(front, 143.2, left, right), swell, 0.16, coarse=(1, 2), depth=0.13)
        k.drape("Ink", top, strip(143.25, 144.4, x - wide * 0.46, x + wide * 0.46), 0.060, 9, coarse=(1, 1))
    k.slot(top, (71.4, 116.4), (70.0, 125.2), 0.13, "Pearl", "dagger", 0.032, 0.025)
    if not k.fine:
        return
    # Pale scribed outlines: a side panel and two raked hatches on the trailing curve.
    for outline in (
        [(74.0, 144.6), (78.6, 144.6), (78.0, 158.2), (74.0, 158.2)],
        [(69.4, 169.2), (73.4, 174.4), (62.8, 190.6), (59.6, 182.6)],
        [(56.0, 187.4), (59.2, 194.0), (49.2, 201.4), (48.4, 193.4)],
    ):
        k.seam(top, [*outline, outline[0]], 0.034, 0.034, "Ceramic")
        cx, cy = (sum(p[i] for p in outline) / 4 for i in (0, 1))
        inner = [(cx + (x - cx) * 0.9, cy + (y - cy) * 0.9) for x, y in outline]
        k.seam(top, [*inner, inner[0]], 0.016, 0.031)
        for x, y in inner:
            k.bolt(top, cx + (x - cx) * 0.84, cy + (y - cy) * 0.84, 0.027)
    k.seam(top, [(70.2, 80), (70.0, 96), (69.8, 110)], 0.014, 0.030)
    k.pad("Ink", top.frame(68.8, 91), box2(0.10, 0.34), 0.0, 0.030)
    k.pad("Titanium", top.frame(68.8, 91), box2(0.06, 0.30), 0.0, 0.040, 0.004)


def guns(k):
    k.group = "15 Long guns"
    z = -0.375
    collar = Spar(
        [
            (56.6, 65.5, 70.7, z - 0.17, z + 0.17, 0.07),
            (62, 65.3, 70.9, z - 0.20, z + 0.18, 0.08),
            (71.7, 65.2, 71.0, z - 0.22, z + 0.17, 0.08),
        ]
    )
    for s in (-1, 1):
        k.spar("Ceramic", collar, s, plating=0.022)
        for a, b in ((56.8, 61.2), (62.4, 66.2), (67.4, 71.6)) if k.fine else ():
            for i in range(8):
                face = collar.facet(i).flip(s)
                k.drape("Ceramic", face, strip(a, b, 0.0, 1.0), 0.024, 9, depth=0.04, edge=0.006)
        roof = collar.facet(0).flip(s)
        for t in (0.25, 0.66) if k.fine else ():
            k.drape("Ink", roof, strip(57.4, 71, t, t + 0.09), 0.030, 9, depth=0.03)
        # Unequal twin barrels, painted and sleeved.
        for x, muzzle in ((69.4, 18.5), (67.1, 23.4)):
            a, b = along(57.6), along(muzzle)
            spot = s * across(x)
            k.drum("Lagoon", (spot, (a + b) / 2, z), 0.038, a - b, "y", 0, 18)
            k.ring("Titanium", (spot, b + 0.10, z), 0.054, 0.024, 0.19, "y", 0, 18)
            k.lathe(
                "Titanium",
                (spot, a, z),
                "y",
                [(-0.50, 0.050), (-0.16, 0.080), (0.10, 0.080)],
                18,
                0,
                False,
            )
            for i in range(6 if k.fine else 0):
                k.ring("Titanium", (spot, a - 0.62 - 0.11 * i, z), 0.052, 0.034, 0.040, "y", 0, 18)
        for y in (44, 33) if k.fine else ():
            k.box("Titanium", (s * across(68.25), along(y), z), (0.24, 0.07, 0.05), 0.008)


def build(fine):
    k = Yard(fine)
    fuselage(k)
    dorsal(k)
    housings(k)
    body(k)
    scoops(k)
    blades(k)
    guns(k)
    return k

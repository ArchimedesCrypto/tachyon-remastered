"""Pegasus. A like-for-like modern rebuild of the GalSpan interceptor, authored from scratch.

The silhouette follows proportions measured by eye from reference screenshots: two long scythe
blades that reach far ahead of the cockpit, each with a gun at its point, a slim fuselage with a
teal needle tail and an outrigger engine pod behind either blade. All meshes, panel layouts and
finishes are original. Nothing is read from an installed game.

Plans use the GalSpan layout units of 7.5 cm, with Y running aft from the gun muzzles. Heights
are in metres.
"""

from math import cos, pi, radians, sin

from .galspan import Hull, Spar, Surface, Yard, across, along, box2, circle, curve, plan, strip, weather
from .wings import clamp, trace

PITCH = 0.96
AXIS = -0.19
TILING = {"Ceramic": 0.24, "Titanium": 0.27, "Lagoon": 0.22, "Signal": 1 / PITCH}


def dress(paints):
    """Worn silver alloy, cool gunmetal and patchy teal for this hull. Runs inside Blender."""
    weather(paints, 21157, palette=("76757a", "444344", "385f6f"), trim="7c6232")


FUSELAGE = Hull(
    [
        (81.5, 0.5, -0.33, -0.36, -0.39, 0.3, -0.41),
        (85, 3.7, -0.24, -0.32, -0.4, 2.0, -0.47),
        (92, 5.9, 0.01, -0.18, -0.36, 3.6, -0.51),
        (99, 7.2, 0.19, -0.09, -0.33, 4.6, -0.54),
        (105, 8.1, 0.31, -0.04, -0.29, 5.2, -0.56),
        (115, 9.1, 0.43, 0.03, -0.23, 5.8, -0.58),
        (126, 10.0, 0.52, 0.08, -0.2, 6.2, -0.6),
        (135, 10.4, 0.56, 0.11, -0.18, 6.4, -0.69),
        (150, 9.6, 0.54, 0.15, -0.15, 6.4, -0.72),
        (172, 7.6, 0.46, 0.19, -0.1, 6.0, -0.66),
    ]
)
TAIL = Hull(
    [
        (164, 7.4, 0.46, 0.2, 0.08, 5.0, -0.1),
        (174, 7.1, 0.44, 0.21, 0.11, 4.8, -0.02),
        (186, 6.5, 0.4, 0.24, 0.14, 4.3, 0.08),
        (200, 5.6, 0.37, 0.27, 0.2, 3.6, 0.17),
        (212, 4.5, 0.35, 0.28, 0.23, 2.7, 0.21),
        (225, 2.5, 0.34, 0.29, 0.27, 1.4, 0.25),
        (237, 0.25, 0.32, 0.31, 0.3, 0.15, 0.29),
    ],
    0.62,
)
CANOPY = [(83.4, 0.5), (85.2, 2.2), (88, 3.6), (91.5, 4.5), (98, 5.7), (104, 6.5), (105.6, 5.7)]
# The pale dorsal fairing, narrowing between the wing roots.
FAIRING = [(105, 7.6), (115, 8.6), (126, 9.7), (135, 9.9), (145, 7.6), (155, 4.9), (163, 3.8), (172, 4.0)]

# Matching rails of the outer and inner blade rims: the knife edge, then the raised panel line.
OUTER = [
    ((55.7, 17), (55.12, 21.5)),
    ((59.5, 25), (56.4, 30)),
    ((62.5, 38), (59.6, 42)),
    ((68.0, 55), (63.7, 57)),
    ((73.0, 74), (69.0, 75)),
    ((78.0, 95), (74.0, 95)),
    ((81.5, 115), (77.2, 115)),
    ((82.0, 130), (77.3, 129)),
    ((80.6, 143), (74.8, 140)),
    ((75.8, 152.5), (69.6, 149.5)),
    ((72.4, 160.5), (63.4, 155.3)),
    ((66.2, 166.5), (57.0, 158.9)),
    ((60.0, 170.6), (52.4, 160.9)),
    ((52.8, 171.9), (50.8, 161.5)),
    ((47.5, 172.1), (49.7, 161.9)),
]
INNER = [
    ((54.5, 17), (54.88, 21.5)),
    ((51.6, 25), (53.6, 30)),
    ((48.4, 35), (51.2, 38)),
    ((46.2, 45), (49.1, 47)),
    ((43.5, 70), (47.0, 70)),
    ((42.0, 100), (45.5, 100)),
    ((40.0, 125), (43.5, 124)),
    ((38.6, 137), (41.6, 136.8)),
    ((41.8, 150), (45.0, 149)),
    ((47.3, 172.1), (49.5, 161.9)),
]


def smooth(table, count=60):
    low, high = table[0][0], table[-1][0]
    spots = [low + (high - low) * i / count for i in range(count + 1)]
    return [(y, *curve(table, y)) for y in spots]


KNIFE = [[(y, x) for (x, y), _ in rail] for rail in (INNER, OUTER)]
PANEL = [[(y, x) for _, (x, y) in rail] for rail in (INNER, OUTER)]
# The painted crescent hugs the outer rim and turns inboard behind the pale panel.
CRESCENT = smooth(
    [
        (43, 59.5),
        (55, 61.2),
        (75, 62.7),
        (92, 63.0),
        (106, 62.2),
        (118, 60.4),
        (125, 57.8),
        (130, 53.6),
        (133.4, 48.6),
        (136.4, 41.9),
        (149, 45.2),
        (161.7, 49.4),
    ],
    90,
)
# Wing root: x, leading edge and trailing edge, up to the inner edge of the blade.
ROOT = [
    (6.5, 127.5, 175),
    (11, 127.5, 176.5),
    (15, 129, 175.5),
    (20, 131.2, 174.5),
    (26, 134, 173.8),
    (30.5, 134.6, 172.8),
    (31.2, 130.2, 172.5),
    (36, 130.2, 170.5),
    (38.4, 132, 170.6),
    (41, 145, 169.6),
    (44, 159, 168.6),
]


# Blade datum along the outer edge. The inboard rise fades out toward the gun.
SWEEP = [(17, -0.88), (55, -0.89), (95, -0.94), (125, -0.95), (143, -1.09), (157, -1.00), (173, -1.02)]


def droop(x, y):
    rise = 0.32 * clamp((59 - abs(x)) / 20) * clamp((y - 45) / 70)
    return curve(SWEEP, y)[0] + rise


def glove(x, y):
    t = clamp((abs(x) - 7) / 24)
    fall = 0.17 * clamp((abs(x) - 31) / 9) ** 1.2 * 1.6
    nose = 0.10 * clamp((y - trace(ROOT, abs(x))[0]) / 9) ** 0.5
    return 0.24 - 0.62 * t**0.66 - 0.55 * fall + nose - 0.05 * clamp((y - 160) / 18)


def pan(x, y):
    """Underside of the root."""
    return -0.46 - 0.46 * clamp((abs(x) - 22) / 19)


BLADE = plan(lambda x, y: droop(x, y) + 0.14)
KEEL = Surface(lambda x, y: (across(x), along(y), droop(x, y) - 0.10), (0, 0, -1))
GLOVE = plan(glove)
PAN = Surface(lambda x, y: (across(x), along(y), pan(x, y)), (0, 0, -1))


def fuselage(k):
    k.group = "01 Fuselage"
    stations = [
        82,
        83.4,
        85,
        87,
        89.5,
        *range(92, 106, 2 if k.fine else 6),
        106,
        115,
        126,
        135,
        143,
        150,
        160,
        172,
    ]
    k.body(FUSELAGE, stations, [(y, w - 0.35) for y, w in CANOPY[1:]], 0.84)
    deck = FUSELAGE.deck

    def side(y):
        return FUSELAGE.row(y)[0]

    k.drape(
        "Ceramic",
        deck,
        lambda s, t: (sin((s - 0.5) * pi) * 0.9995 * side(81.5 + 1.7 * t), 81.5 + 1.7 * t),
        0.016,
        0.09,
        coarse=(2, 1),
    )
    for s in (-1, 1):

        def shoulder(a, b, inner):
            def region(u, t):
                y = a + (b - a) * t
                near = trace(inner, y)[0]
                return s * (near + (0.9995 * side(y) - near) * sin(u * pi / 2)), y

            return region

        sill = [(y, w + 0.55) for y, w in CANOPY]
        for a, b in ((83.4, 91.3), (91.3, 98.2), (98.2, 105.5)):
            k.plating(
                "Ceramic",
                deck,
                shoulder(a, b, sill),
                "sill",
                9,
                0.018,
                0.12,
                coarse=(2, 1),
                bolts=False,
                cuts=[(0, 0, 1, 1)],
            )
        # Teal pinstripe under the pale deck.
        band = FUSELAGE.band.flip(s)
        for a, b, paint in ((82, 88, "Ceramic"), (88, 106, "Lagoon"), (106, 128, "Lagoon")):
            k.plating(
                paint,
                band,
                strip(a, b, 0.02, 0.98),
                "band",
                9,
                0.018,
                0.3,
                coarse=(1, 1),
                cuts=[(0, 0, 1, 1)],
                bolts=False,
            )
        cheek = FUSELAGE.cheek.flip(s)
        for a, b in ((82, 94), (94, 110), (110, 128)):
            k.plating("Ceramic", cheek, strip(a, b, 0.0, 1.0), f"cheek {a}", 1.2, 0.018, 0.3, coarse=(1, 1))

        # Armoured dorsal fairing: pale cheeks either side of a service spine.
        edge = [(y, w * s) for y, w in FAIRING]
        for a, b, x in ((106.2, 118.8, 4.9), (119.2, 131.8, 4.9), (132.2, 146, 3.6)):
            # The forward pair wraps down to the chine. The last pair follows the taper.
            whole = shoulder(a, b, [(a, x), (b, x)]) if b < 132 else strip(a, b, s * x, edge)
            k.drape("Ceramic", deck, whole, 0.040, 0.14, coarse=(3, 1), edge=0.012, gap=0.02)
            if k.fine:
                y = (a + b) / 2
                k.drape("Ink", deck, strip(y - 3.6, y + 3.6, s * (x + 0.7), s * (x + 1.7)), 0.048, 0.2)
                k.bolt(deck, s * (x + 0.8), a + 1.2, 0.042)
                k.bolt(deck, s * (x + 0.8), b - 1.2, 0.042)
        # Teal shoulders fill in as the fairing narrows.
        lane = [(y, w + 0.5) for y, w in FAIRING]
        k.plating(
            "Lagoon",
            deck,
            shoulder(132.2, 172, lane),
            "waist",
            9,
            0.026,
            0.2,
            coarse=(3, 2),
            bolts=False,
            busy=0,
            cuts=[(0, 0, 1, 1)],
        )
        # Collar panels beside the notch behind the glass.
        k.drape(
            "Pearl", deck, strip(106.4, 111.6, s * 1.7, s * 4.5), 0.034, 0.14, coarse=(1, 1), edge=0.008
        )
    keel = FUSELAGE.keel
    for a, b in ((83, 95), (95, 112), (112, 134), (134, 158)):
        k.plating("Titanium", keel, strip(a, b, 0.03, 0.97), f"keel {a}", 1.2, 0.018, 0.4, coarse=(2, 3))

    # Hexagonal service covers run down the spine and end in a bright tail plate.
    for low, mid, high, wide in (
        (112.2, 116.4, 120.6, 4.4),
        (121.0, 126, 131, 4.4),
        (131.4, 136, 140.6, 3.4),
    ):
        half = [(low, wide * 0.55), (mid, wide), (high, wide * 0.55)]
        region = strip(low, high, [(y, -w) for y, w in half], half)
        k.drape(
            "Ceramic" if low > 125 or low < 115 else "Pearl",
            deck,
            region,
            0.046,
            0.14,
            coarse=(2, 2),
            edge=0.014,
            gap=0.01,
        )
        if k.fine:
            for i in range(4):
                y = mid - 1.6 + i * 1.05
                k.drape("Ink", deck, strip(y, y + 0.5, -wide * 0.4, wide * 0.4), 0.050, 0.2)
    spine = [(141, 3.0), (146, 3.2), (155, 3.0), (162, 2.7)]
    k.drape(
        "Pearl",
        deck,
        strip(141.2, 161.6, [(y, -w) for y, w in spine], spine),
        0.050,
        0.2,
        coarse=(2, 1),
        edge=0.014,
    )
    for s in (-1, 1):
        k.drape(
            "Ceramic",
            deck,
            strip(
                146.4,
                162,
                [(y, s * (w + 0.3)) for y, w in spine],
                [(y, s * max(w, 3.45)) for y, w in FAIRING],
            ),
            0.040,
            0.2,
            coarse=(1, 1),
            edge=0.008,
        )
    k.drape("Pearl", deck, strip(163, 172, -3.7, 3.7), 0.062, 0.2, coarse=(2, 1), edge=0.016)
    if k.fine:
        for s in (-1, 1):
            for y in (164.2, 170.6):
                k.bolt(deck, s * 2.9, y, 0.063)
            k.drape("Titanium", deck, strip(149, 158, s * 1.2, s * 1.5), 0.054, 0.3)
    k.box("Drive", (0, along(81.6), -0.37), (0.05, 0.05, 0.03))
    k.box("Ink", (0, along(88), -0.44), (0.16, 0.30, 0.10), 0.012)
    k.box("Drive", (0, along(88) - 0.15, -0.46), (0.09, 0.012, 0.035))

    k.group = "02 Cockpit"
    for a, b in ((83.8, 91.2), (91.8, 97.9), (98.5, 105.2)):
        k.drape(
            "Glass",
            deck,
            strip(a, b, [(y, -w) for y, w in CANOPY], CANOPY),
            0.018,
            0.12,
            coarse=(2, 1),
            depth=0.016,
        )
    for y in (91.1, 97.8):
        w = trace(CANOPY, y)[0] + 0.3
        k.drape("Ceramic", deck, strip(y, y + 0.8, -w, w), 0.034, 0.1, coarse=(2, 1), edge=0.008)
    for s in (-1, 1):
        inner, outer = [(y, s * (w - 0.15)) for y, w in CANOPY], [(y, s * (w + 0.55)) for y, w in CANOPY]
        k.drape("Ink", deck, strip(83.2, 105.6, inner, outer), 0.028, 0.12, coarse=(1, 4), edge=0.006)
    k.drape(
        "Ink",
        deck,
        strip(
            104.9,
            111.8,
            [(104.9, -5.6), (106.2, -1.5), (111.8, -1.2)],
            [(104.9, 5.6), (106.2, 1.5), (111.8, 1.2)],
        ),
        0.030,
        0.1,
        coarse=(2, 2),
    )
    k.crew(0, along(97.0), -0.02, 0.69)


def cheeks(k):
    """Gun and cooling pods beside the nose, each with a black slatted muzzle."""
    k.group = "03 Cheek pods"
    beam = Spar(
        [
            (95.8, 12.7, 16.3, -0.62, -0.42, 0.05),
            (105.4, 11.6, 18.2, -0.59, -0.20, 0.10),
            (115, 10.4, 20.0, -0.60, -0.08, 0.13),
            (126, 9.4, 22.4, -0.60, 0.00, 0.14),
            (142, 8.8, 22.4, -0.59, -0.02, 0.12),
        ]
    )
    for s in (-1, 1):
        k.spar("Ceramic", beam, s, plating=0.016)
        for a, b in ((95.8, 97.9), (99.2, 101.0), (102.4, 103.9)) if k.fine else ():
            for i in range(8):
                face = beam.facet(i).flip(s)
                k.drape("Ceramic", face, strip(a, b, 0.0, 1.0), 0.022, 9, coarse=(1, 1), depth=0.03)
        if not k.fine:
            for a, b in ((97.9, 99.2), (101.0, 102.4), (103.9, 105.4)):
                for i in (0, 1, 2):
                    k.drape("Ink", beam.facet(i).flip(s), strip(a, b, 0.0, 1.0), 0.02, 9, coarse=(1, 1))
        k.clad("Ceramic", beam, s, 105.4, 141, f"pod {s}", (0, 1, 2, 3, 4, 5), 1.1, 0.5)
        out = beam.facet(2).flip(s)
        for i in range(5 if k.fine else 0):
            y = 108 + i * 1.2
            k.drape("Ink", out, strip(y, y + 0.6, 0.2, 0.8), 0.030, 9, depth=0.03)


def root(k):
    k.group = "04 Wing root"
    columns = [x for x, _, _ in ROOT]
    n = 14 if k.fine else 4
    for s in (-1, 1):
        top, bottom = [], []
        for j in range(n + 1):
            row, under = [], []
            for x in columns:
                a, b = trace(ROOT, x)
                y = a + (b - a) * j / n
                row.append((s * across(x), along(y), glove(x, y) - (0.004 if k.fine else 0.02)))
                under.append((s * across(x), along(y), pan(x, y)))
            top.append(row)
            bottom.append(under)
        k.slab("Ink", top, bottom)
        skin = GLOVE.flip(s)
        fence = [(134, 30.4), (168, 32.6), (176, 33.0)]

        def panel(a, b, low, high):
            """Between two breadths, from the leading edge to the pale trim, by fractions."""

            def region(u, t):
                x = a + (b - a) * u
                lead, tail = trace(ROOT, min(x, 30.5))
                q = low + (high - low) * t
                y = lead + 0.9 + (tail - 5.6 - lead) * q
                far = trace(fence, y)[0]
                return min(x, far) if x < b else far, y

            return region

        for a, b, name in ((7.2, 19.6, "inboard"), (19.9, 30.6, "outboard")):
            k.plating(
                "Lagoon",
                skin,
                panel(a, b, 0, 1),
                name,
                9,
                0.034,
                0.26,
                bolts=False,
                busy=0,
                coarse=(2, 2),
                cuts=[(0, 0, 1, 0.44), (0, 0.44, 1, 1)],
            )
        # Pale trim follows the trailing edge into the tail.
        trim = [(6.8, 21), (21.3, 33.2)]
        for a, b in trim:

            def ribbon(u, t, a=a, b=b):
                x = a + (b - a) * u
                tail = trace(ROOT, x)[1]
                return x, tail - 4.3 + 4.1 * t

            k.drape("Ceramic", skin, ribbon, 0.046, 0.3, coarse=(2, 1), edge=0.012, gap=0.02)
        for y, far in ((157.4, 26.8), (163.4, 28.2)):
            k.slot(skin, (8.2, y), (far, y + 0.4), 0.25, "Pearl", "lens", 0.040, 0.03)
        k.scuffs(skin, panel(9, 30, 0.05, 0.95), 26, 5 + s, "Ceramic", 0.035)
        # Dark articulated bay between the root and the blade.
        bay = [(131, 31.4), (168, 33.9)]
        for i in range(7):
            f = i / 7

            def rib(u, t, f=f):
                y = 131.4 + 38.6 * t
                near = trace(bay, y)[0]
                limit = trace([(131, 37.6), (137, 38.6), (168, 44.2), (170, 44.4)], y)[0]
                return near + (limit - near) * (f + 0.095 * u), y

            k.drape("Titanium", skin, rib, 0.022, 0.4, coarse=(1, 2), edge=0.006, depth=0.04)
        for y in (138, 150, 162):
            a = trace(bay, y)[0]
            k.drape("Ink", skin, strip(y, y + 1.6, a, a + 7.0), 0.040, 0.4, coarse=(1, 1), edge=0.01)
            if k.fine:
                k.bolt(skin, a + 1.0, y + 0.8, 0.040)
                k.bolt(skin, a + 6.0, y + 0.8, 0.040)
        # Dark step ahead of the outboard panel.
        k.box("Ink", (s * across(28.4), along(133.4), -0.31), (0.44, 0.16, 0.16), 0.02)

        # Plated trailing face, seen between the engines and the pods.
        def aft(x, t):
            y = trace(ROOT, x)[1]
            return across(x), along(y), pan(x, y) + (glove(x, y) - pan(x, y)) * t

        wall = Surface(aft, (0.3, 1, 0)).flip(s)
        for a, b in ((11.4, 21), (21.4, 31), (31.6, 43.8)):

            def face(u, t, a=a, b=b):
                return a + (b - a) * u, 0.06 + 0.86 * t

            k.plating("Titanium", wall, face, f"aft {a}", 1.0, 0.018, 0.3, 0.8, depth=0.04, coarse=(1, 1))
        under = PAN.flip(s)
        for a, b in ((12, 24.5), (24.8, 37)):

            def tray(u, t, a=a, b=b):
                x = a + (b - a) * u
                lead, tail = trace(ROOT, x)
                return x, lead + 1.5 + (tail - lead - 2.5) * t

            k.plating("Titanium", under, tray, f"tray {a}", 1.5, 0.02, 0.6, 0.4, coarse=(1, 1), depth=0.04)
        k.group = "05 Wedge intakes"
        k.scoop(s, (111, 28.2, 33.4), (129.6, 25.6, 35.4), (152, 27, 34), -0.83, -0.19)
        k.group = "04 Wing root"


def rail(pairs):
    """A rim plate rises from the knife edge to the panel line, along a fractional station."""

    def place(t, i):
        i = clamp(i, 0, len(pairs) - 1)
        n = min(int(i), len(pairs) - 2)
        f = i - n
        (a, b), (c, d) = pairs[n], pairs[n + 1]
        edge = [u + (v - u) * f for u, v in zip(a, c)]
        line = [u + (v - u) * f for u, v in zip(b, d)]
        x, y = (u + (v - u) * t for u, v in zip(edge, line))
        return across(x), along(y), droop(x, y) - 0.012 + 0.152 * t

    return Surface(place, (0, 0, 1))


def blades(k):
    near, far = KNIFE
    spots = {y for table in KNIFE for y, _ in table}
    spots = sorted({*spots, 21, 40, 50, 52, 63, 85, 143})
    if k.fine:
        spots = sorted({*spots, *range(18, 172, 5)})
    for s in (-1, 1):
        k.group = "06 Scythe blades"
        layers = []
        for lift in (-0.004, -0.10):
            grid = []
            for y in spots:
                a, b = trace(near, y)[0], trace(far, y)[0]
                grid.append(
                    [
                        (s * across(x), along(y), droop(x, y) + lift)
                        for x in (a, a + (b - a) * 0.3, a + (b - a) * 0.7, b)
                    ]
                )
            layers.append(grid)
        k.slab("Ink" if k.fine else "Titanium", *layers)
        top = BLADE.flip(s)
        a, b = PANEL
        k.drape("Ink", top, strip(22.4, 161.5, a, b), -0.012, 0.4, coarse=(3, 7), depth=0.14)

        # Bevelled pale rims, broken at each joint.
        for rows, breaks in (
            (OUTER, (0, 1.6, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14)),
            (INNER, (0, 1.6, 3, 3.6, 4.4, 5, 5.6, 6.3, 7, 8, 9)),
        ):
            lip = rail(rows).flip(s)
            stops = breaks if k.fine else [i for i in range(len(rows))]
            for i, j in zip(stops, stops[1:]):
                n = 3 if k.fine else 1
                inside = [i, *(m for m in range(int(i) + 1, len(rows)) if m < j), j]
                full = sorted({*inside, *(i + (j - i) * m / n for m in range(1, n))})
                k.sheet(
                    "Ceramic",
                    lip,
                    [[(0, v), (0.5, v), (1, v)] if k.fine else [(0, v), (1, v)] for v in full],
                    0.012,
                    0.05,
                    0.010,
                    0.012,
                )
                if k.fine and j - i > 0.5:
                    k.bolt(lip, 0.72, i + 0.09, 0.012)
                    k.bolt(lip, 0.72, j - 0.09, 0.012)

        joints = [22.6, 43, 64, 80, 97, 113, 118, 136.2]
        for low, high in zip(joints, joints[1:]):
            edge = CRESCENT if low >= 43 else b
            pale = strip(low, high, a, edge)
            narrow = high - low < 8 or low < 43
            size = 9 if narrow else 1.5
            k.plating(
                "Ceramic",
                top,
                pale,
                f"pale {low}",
                size,
                0.020,
                0.3 if low < 118 else 0.14,
                0.45,
                coarse=(2, 2 if low < 118 else 5),
                depth=0.04,
                bolts=not narrow,
            )
        joints = [43, 64, 80, 97, 113, 118, 134.4, 149, 161.4]
        for low, high in zip(joints, joints[1:]):
            grain = 0.30 if low < 118 or low > 134 else 0.12
            paint = strip(low, high, CRESCENT, b)
            coarse = (2, 2) if grain > 0.2 else (1, 5)
            lift = 0.030 if k.fine else 0.026
            k.drape("Lagoon", top, paint, lift, grain, coarse=coarse, edge=0.008, gap=0.014)
            k.scuffs(top, paint, 7, low + s, "Ceramic", lift)
        if k.fine:
            # A long service line, flush grilles and a pair of access covers on the pale panel.
            k.seam(top, [(50.5, 48), (49.2, 70), (47.8, 100), (46.6, 122)], 0.014, 0.026)
            for x, y in ((54, 72), (53, 105)):
                k.drape("Ink", top, strip(y - 3, y + 3, x - 2.2, x + 2.2), 0.028, 0.4)
                for i in range(6):
                    q = y - 2.6 + i * 0.92
                    k.drape("Titanium", top, strip(q, q + 0.5, x - 1.9, x + 1.9), 0.038, 9)
            k.hatch(top, 53.5, 88.5, 0.022, 0.17, "Titanium")
            for y in (67, 116, 152):
                x = trace(b, y)[0] - 3.2
                for i in range(3):
                    k.drape("Ink", top, strip(y + i * 0.8, y + 0.4 + i * 0.8, x - 1.5, x + 1.5), 0.036, 9)

        k.group = "07 Blade underside"
        belly = KEEL.flip(s)
        a = [(y, x + 1.6) for y, x in near]
        b = [(y, x - 1.6) for y, x in far]
        cuts = [30, 58, 86, 114, 138, 143, 160]
        for low, high in zip(cuts, cuts[1:]):
            k.plating(
                "Titanium",
                belly,
                strip(low, high, a, b),
                f"under {low}",
                1.9,
                0.02 if k.fine else 0.025,
                0.6,
                0.3,
                coarse=(1 if low < 86 else 2, 3),
                depth=0.04,
            )

        k.group = "08 Blade guns"
        z = droop(55.1, 17) + 0.02
        x = across(55.1)
        k.shell(
            "Titanium",
            [
                (along(13.5), 0.075, z - 0.08, z + 0.08, s * x),
                (along(17), 0.10, z - 0.12, z + 0.12, s * x),
                (along(27), 0.13, z - 0.13, z + 0.12, s * x),
                (along(36), 0.05, z - 0.12, z + 0.02, s * x),
            ],
            0.01,
        )
        k.cannon(s * x, z, 14, -1, 0.05)


def tail(k):
    k.group = "09 Needle tail"
    k.body(TAIL, [164, 174, 186, 200, 212, 225, 236.6])
    deck = TAIL.deck

    def wrap(a, b, low, high):
        def region(u, t):
            y = a + (b - a) * t
            q = (low + (high - low) * u) * pi / 2
            return sin(q) * 0.9995 * TAIL.row(y)[0], y

        return region

    joints = (172.4, 187, 203, 219, 237)
    for low, high in zip(joints, joints[1:]):
        for a, b in ((-1, -0.34), (-0.33, 0.33), (0.34, 1)):
            k.plating(
                "Lagoon",
                deck,
                wrap(low, high, a, b),
                "tail",
                9,
                0.022,
                0.14,
                bolts=False,
                coarse=(1, 1),
                cuts=[(0, 0, 1, 1)],
            )
    # The pale crest runs a third of the way down the needle.
    k.slot(deck, (0, 204), (0, 174), 0.10, "Pearl", "dagger", 0.030, 0.03)
    for s in (-1, 1):
        for a, b in ((172, 190), (190, 209), (209, 236.5)):
            k.drape(
                "Ceramic", TAIL.band.flip(s), strip(a, b, 0.03, 0.97), 0.018, 0.4, coarse=(1, 1), depth=0.04
            )
            k.drape(
                "Titanium",
                TAIL.cheek.flip(s),
                strip(a, b, 0.05, 0.95),
                0.016,
                0.4,
                coarse=(1, 1),
                depth=0.04,
            )
        k.scuffs(deck, wrap(176, 230, s * 0.3, s * 0.9), 16, 9 + s, "Ceramic", 0.023)

    k.group = "10 Main engines"
    cowl = Spar(
        [
            (158, 2.0, 10.6, -0.70, 0.18, 0.10),
            (172, 1.2, 11.2, -0.70, 0.24, 0.20),
            (196, 1.2, 11.0, -0.68, 0.22, 0.20),
            (203.5, 1.4, 10.6, -0.62, 0.17, 0.18),
        ]
    )
    for s in (-1, 1):
        k.spar("Ceramic", cowl, s, plating=0.018)
        k.clad("Ceramic", cowl, s, 172, 203, f"cowl {s}", (0, 1, 2, 3, 4), 1.0, 0.7)
        k.clad("Titanium", cowl, s, 158.5, 172, f"bay {s}", (3, 4), 1.0, 0.4)
        k.bell(s * PITCH / 2, AXIS, 0.37, 210.2, 0.95, 40, idle=True)
        k.box("Signal", (s * across(11.0), along(200), 0.02), (0.05, 0.18, 0.05), 0.004)


def fin(k, s, spot, angle, outline, badge=None):
    """A thin swept surface on a pod. The outline gives stations aft and reach in metres."""
    q = radians(angle)
    reach = (s * cos(q), 0.0, sin(q))
    normal = (-s * sin(q), 0.0, cos(q))
    frame = (spot, (0.0, 1.0, 0.0), reach, normal)
    k.pad("Ceramic", frame, outline, -0.045, 0.045)
    cx = sum(u for u, _ in outline) / len(outline)
    cy = sum(v for _, v in outline) / len(outline)
    inner = [(cx + (u - cx) * 0.80, cy + (v - cy) * 0.84) for u, v in outline]
    if not k.fine:
        k.pad("Ceramic", frame, inner, -0.058, 0.058)
        if badge:
            y, h = badge
            shape = [(y + u + 0.25 * v, h + 1.6 * v) for u, v in circle(0.13, 8)]
            k.pad("Lagoon", frame, shape, -0.070, 0.070)
        return
    k.pad("Ink", frame, [(cx + (u - cx) * 0.84, cy + (v - cy) * 0.87) for u, v in outline], -0.049, 0.049)
    k.pad("Ceramic", frame, inner, -0.058, 0.058)
    if badge:
        y, h = badge
        for finish, grow, lift in (("Ink", 1.2, 0.062), ("Lagoon", 1.0, 0.070)):
            shape = [(y + grow * u + 0.25 * grow * v, h + 1.6 * grow * v) for u, v in circle(0.13, 24)]
            k.pad(finish, frame, shape, -lift, lift)
        low = min(v for _, v in outline)
        for i in range(3):
            k.pad("Ink", frame, box2(0.62, 0.028, cx - 0.03, low + 0.20 + i * 0.075), -0.061, 0.061)


def pods(k):
    k.group = "11 Outrigger pods"
    x0 = PITCH * 4.5
    z0 = AXIS - PITCH
    neck = Spar(
        [
            (163, 54.6, 60.6, -1.13, -0.92, 0.05),
            (171, 55.2, 60.0, -1.18, -1.00, 0.06),
            (181, 55.8, 59.4, -1.28, -1.02, 0.06),
        ]
    )
    for s in (-1, 1):
        x = s * x0
        k.spar("Titanium", neck, s)
        k.clad("Titanium", neck, s, 164, 179, f"neck {s}", (0, 1, 2, 6, 7), 0.6, 0)
        k.lathe(
            "Ink", (x, along(180.2), z0), "y", [(-0.10, 0.20), (0.20, 0.31), (0.26, 0.31)], 32, 0, False
        )

        def shell(low, high, a, b, finish="Ceramic", grow=0.0):
            """A panelled sector of the capsule."""
            outline = [
                (179.0, 0.17),
                (180.4, 0.27),
                (182.6, 0.335),
                (186, 0.355),
                (204, 0.355),
                (210.5, 0.315),
            ]

            def place(u, y):
                r = curve(outline, y)[0] + grow
                q = 2 * pi * u
                return x + r * cos(q), along(y), z0 + r * sin(q)

            surface = Surface(place, lambda p: (p[0] - x, 0, p[2] - z0))
            k.drape(
                finish,
                surface,
                strip(low, high, a, b),
                0.018,
                0.13,
                coarse=(2, 2),
                gap=0.016,
                edge=0.008,
                depth=0.04,
            )
            return surface

        core = [(178.9, 0.17), (180.4, 0.26), (182.8, 0.325), (204, 0.335), (209.4, 0.30)]
        profile = [(along(y) - along(196), r if k.fine else r + 0.040) for y, r in core]
        k.lathe("Ink" if k.fine else "Ceramic", (x, along(196), z0), "y", profile, 32, 0, False)
        sectors = 8 if k.fine else 0
        for low, high in ((179.0, 182.4), (184.2, 194.6), (194.8, 210.4)):
            for i in range(sectors):
                wide = 1 / sectors
                skin = shell(low, high, i * wide + 0.0, (i + 1) * wide)
        k.ring("Titanium", (x, along(183.3), z0), 0.365, 0.30, 0.055, "y", 0, 32)
        if k.fine:
            # Long cooling slots with a teal inlay on each flank.
            for u in (0.02, 0.14, 0.36, 0.48, 0.64, 0.86):
                k.drape("Ink", skin, strip(188, 205, u - 0.018, u + 0.018), 0.024, 0.3, depth=0.03)
                k.drape("Lagoon", skin, strip(193.4, 200.6, u - 0.008, u + 0.008), 0.032, 0.3, depth=0.03)
        k.bell(x, z0, 0.285, 213.6, 0.75, 36, idle=True)
        here = (x, along(183), z0)
        k_up = [(-0.36, 0.12), (1.48, 0.29), (1.46, 0.68), (1.02, 1.74), (0.74, 2.02), (0.62, 2.06), (0.03, 0.82)]
        fin(k, s, here, 82, k_up, (0.70, 0.98))
        side = [(-0.24, 0.22), (0.62, 0.30), (0.58, 0.98), (0.31, 0.98)]
        fin(k, s, here, -5, side)
        down = [(-0.18, 0.23), (1.36, 0.30), (1.02, 0.58), (0.69, 0.98), (0.49, 1.00)]
        fin(k, s, here, -78, down)


def build(fine):
    k = Yard(fine)
    fuselage(k)
    cheeks(k)
    root(k)
    blades(k)
    tail(k)
    pods(k)
    return k

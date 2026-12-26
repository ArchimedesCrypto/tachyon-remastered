"""Ibis 22. A like-for-like modern rebuild of the GalSpan frigate, authored from scratch.

The proportions are measured by eye from two briefing pictures of the original: a raked prow
below a lit chin ledge, a dark ribbed ramp up the spine, one broad teal band along each flank,
dark window-lined sponsons with open fronts, a ribbed bridge, a hammerhead sensor vane and
stepped stern prongs. The stern itself is hidden in both pictures and is an original design.
All meshes, panel layouts and finishes are new. Nothing is read from an installed game.

Stations are in layout units of 2.22 cm. Y runs aft from the prow and Z rises from the keel.
"""

from math import cos, sin, tau

from .dock import OCHRE, UMBER, Dock, twin, weather
from .sable import Face, both, flip

SCALE = 0.0222
ORIGIN = (630.0, 118.0)
PERIOD = 9.0
ENGINES = [(0.0, 128.0, 40.0), (74.0, 98.0, 29.0), (-74.0, 98.0, 29.0)]
TILING = {
    "Ceramic": 0.26,
    "Titanium": 0.26,
    "Lagoon": 0.26,
    "Brass": 0.4,
    "Signal": 1 / PERIOD,
}
ALLOY = (("Ceramic", 0.80), ("Titanium", 0.20))
GUN = (("Titanium", 0.80), (UMBER, 0.12), ("Ceramic", 0.08))
DARK = ((UMBER, 0.75), ("Titanium", 0.25))


def dress(paints):
    coats = {
        # Color, soot, rust, chips, metallic, roughness.
        "Ceramic": ("a3a7a8", 0.56, 0.12, 0.25, 0.62, 0.42),
        "Titanium": ("686b70", 0.50, 0.12, 0.20, 0.74, 0.44),
        "Lagoon": ("15607c", 0.58, 0.08, 0.55, 0.42, 0.38),
        "Copper": ("37322f", 0.45, 0.15, 0.20, 0.66, 0.50),
        "Brass": ("a77a2c", 0.50, 0.20, 0.50, 0.50, 0.45),
    }
    spots = [(x * SCALE, (z - ORIGIN[1]) * SCALE, r * SCALE) for x, z, r in ENGINES]
    weather(paints, 22031, coats, spots, PERIOD, "eef2ea")


# Each row lists one side from the spine edge to the keel edge.
HULL = [
    [(54, 78, 107), (56, 75, 103), (56, 71, 97), (22, 6, 8), (16, 0, 0)],
    [(46, 124, 162), (55, 126, 150), (74, 130, 106), (54, 108, 34), (24, 80, -2)],
    [(42, 230, 198), (58, 230, 168), (84, 230, 113), (84, 214, 42), (36, 200, -6)],
    [(39, 330, 215), (60, 330, 176), (88, 330, 121), (104, 318, 44), (46, 306, -9)],
    [(36, 430, 228), (62, 430, 182), (92, 430, 128), (120, 420, 46), (54, 410, -10)],
    [(34, 720, 242), (64, 720, 194), (100, 720, 151), (128, 720, 42), (66, 720, -12)],
    [(34, 1000, 238), (62, 1000, 195), (98, 1000, 153), (116, 1000, 50), (60, 1000, 0)],
    [(28, 1120, 228), (50, 1120, 190), (80, 1120, 152), (88, 1120, 66), (44, 1120, 30)],
]


def hull(k):
    k.group = "01 pressure hull"

    def paint(j, i):
        side = i if i < 5 else 8 - i
        if i == 9:
            return ("Ceramic", "Titanium", GUN, GUN, GUN, "Ceramic", ALLOY)[j]
        if i == 4:
            return GUN
        return {
            0: ALLOY,
            1: "Lagoon",
            2: ALLOY,
            3: GUN if j < 3 else ALLOY,
        }[side]

    rings = [both(row) for row in HULL]
    f = k.hull(rings, "hull", paint, size=42, busy=0.3, ends=("Ceramic", "Titanium"))
    k.edging("Titanium", rings, (0, 9), 4)
    k.edging("Pearl", rings[2:], (1, 8), 2.4)
    # Dark ribbed glazing up the ramp, between two teal rails.
    for j in (1, 2, 3, 4):
        face = f[j, 9]
        k.band("Ink", face, (0.08, 0.03, 0.92, 0.985), 3.0, 2)
        for u in (0.22, 0.72):
            k.band("Lagoon", face, (u, 0.0, u + 0.06, 1.0), 6.6, 2)
        n = (9, 9, 9, 26)[j - 1]
        for i in range(n if k.fine else 0):
            v = 0.05 + 0.92 * i / n
            for a, b in ((0.10, 0.20), (0.30, 0.70), (0.80, 0.90)):
                k.tile("Titanium" if i % 4 else UMBER, face, (a, v, b, v + 0.55 / n), 0.6, 4.6 if i % 3 else 6.2, 0)
        # Service blocks gather at the foot, the middle and the head of the ramp.
        spans = {1: (0.05, 0.45), 2: (0.55, 0.98), 4: (0.60, 0.90)}
        if j in spans:
            a, b = spans[j]
            k.clutter(face, (0.30, a, 0.70, b), f"ramp {j}", 24, 5, 11, (("Titanium", 0.7), (UMBER, 0.3)), 0.7)
            k.clutter(face, (0.09, a, 0.20, b), f"ramp port {j}", 24, 5, 8, "Titanium", 0.7)
    # Stations of the main breaks: prow, chin, bow, forward quarter, waist, quarter, stern.
    slash = {1: (0.80, 0.62), 2: (0.62, 0.48), 3: (0.48, 0.34), 4: (0.34, 0.02)}
    for j in range(7):
        for face in (f[j, 0], twin(f[j, 0])):
            if j in slash:
                # One teal slash climbs from the chin to the bridge under a white line.
                lo, hi = slash[j]
                w = 0.34 if j > 1 else 0.20
                n = 4 if j == 4 else 2
                k.paint("Lagoon", face, [(lo, 0), (min(1, lo + w), 0), (hi + w, 1), (hi, 1)], 3.6, n)
                k.paint("Pearl", face, [(lo + w - 0.05, 0), (lo + w, 0), (hi + w, 1), (hi + w - 0.05, 1)], 4.6, n)
            if j == 5:
                for v in (0.10, 0.40, 0.70):
                    k.paint("Ink", face, [(0.30, v), (0.72, v + 0.03), (0.72, v + 0.20), (0.44, v + 0.17)], 4.0)
                    k.louvre(face, (0.46, v + 0.05, 0.66, v + 0.14), 4, high=5.2)
            if j == 4:
                k.windows(face, (0.80, 0.55, 0.90, 0.96), 12, "slope", lit=0.6)
    for j in (3, 4, 5):
        for s, face in ((1, f[j, 1]), (-1, twin(f[j, 1]))):
            v = 0.3 if j > 3 else 0.1
            k.hatch(face, (0.30, v, 0.70, v + 0.12), "Lagoon", 4.2)
            k.slots(face, (0.25, 0.62, 0.75, 0.70), 4)
            if j == 4:
                k.windows(face, (0.12, 0.76, 0.22, 0.96), 9, f"band {s}", lit=0.7, far=0)

    k.group = "02 prow"
    nose = Face((-56, 75, 103), (56, 75, 103), (16, 0, 0), (-16, 0, 0), (0, -1, 0.5))
    k.windows(nose, (0.03, 0.035, 0.97, 0.115), 15, "chin", along=False, lit=0.95, high=6.0, fill=0.62)
    k.tile("Pearl", nose, (0.0, 0.0, 1.0, 0.03), 0.6, 9, 0)
    for u in (0.30, 0.66) if k.fine else ():
        k.tile("Ink", nose, (u, 0.24, u + 0.04, 0.86), 0.6, 4, 0)
    k.hatch(nose, (0.40, 0.30, 0.60, 0.46), "Titanium", 4.4)
    k.tile("Lagoon", nose, (0.0, 0.90, 1.0, 1.0), 0.6, 4.2, 0)
    for face in (f[0, 2], twin(f[0, 2])):
        # A black wedge slot opens aft, with the docking lights inside and teal underneath.
        k.paint("Ink", face, [(0.05, 0.10), (0.42, 0.12), (0.52, 1.0), (0.05, 1.0)], 4.0)
        k.paint("Lagoon", face, [(0.62, 0.02), (0.98, 0.02), (0.98, 1.0), (0.62, 1.0)], 4.0, 2)
        k.windows(face, (0.12, 0.52, 0.40, 0.97), 4, "slot", lit=1, high=4.6, fill=0.5)
    for face in (f[1, 2], twin(f[1, 2])):
        k.paint("Ink", face, [(0.03, 0.0), (0.42, 0.0), (0.24, 0.62), (0.03, 0.62)], 4.0)
        k.windows(face, (0.08, 0.05, 0.20, 0.55), 3, "slot aft", lit=1, high=4.6, fill=0.6)
        k.paint("Lagoon", face, [(0.50, 0.0), (0.97, 0.0), (0.97, 0.94), (0.72, 0.94)], 3.6, 2)
        for v in (0.28, 0.54):
            k.band("Pearl", face, (0.78, v, 0.96, v + 0.05), 4.4)
    for face in (f[2, 2], twin(f[2, 2])):
        # The teal band runs down into the white cheek in a curve.
        k.paint("Lagoon", face, [(0.0, 0.0), (0.60, 0.0), (0.05, 0.98), (0.0, 0.98)], 4.6, 5)
        k.slots(face, (0.72, 0.30, 0.92, 0.52), 3, high=5)
    for face in (f[3, 2], twin(f[3, 2])):
        k.windows(face, (0.40, 0.10, 0.50, 0.92), 9, "cheek", lit=0.75, high=5)
        k.hatch(face, (0.62, 0.30, 0.88, 0.60), "Ceramic", 5.4)
    for j in (1, 2, 3):
        for face in (f[j, 3], twin(f[j, 3])):
            k.paint("Ink", face, [(0.16, 0.35), (0.24, 0.35), (0.34, 0.95), (0.18, 0.95)], 4.0, far=False)
            k.clutter(face, (0.45, 0.1, 0.9, 0.9), f"bilge {j}", 26, 2.6, 5.5, keep=0.4)


SPONSON = [
    [(80, 432, 130), (172, 436, 112), (181, 436, 56), (150, 440, 28), (92, 440, 22)],
    [(88, 560, 143), (182, 560, 118), (190, 560, 60), (160, 560, 28), (96, 560, 12)],
    [(92, 900, 150), (184, 900, 126), (191, 900, 64), (162, 900, 32), (96, 900, 14)],
    [(80, 1090, 152), (162, 1090, 131), (168, 1090, 76), (142, 1090, 50), (80, 1090, 36)],
    [(66, 1190, 148), (124, 1190, 136), (128, 1190, 100), (108, 1190, 84), (66, 1190, 76)],
]


def sponson(k, s):
    k.group = "03 sponsons"

    def paint(j, i):
        return (ALLOY, DARK, "Ceramic", GUN, "Titanium")[i]

    f = k.hull(SPONSON, f"sponson {s}", paint, s, size=44, busy=0.3, skip={(j, 4) for j in range(4)}, base=UMBER)
    k.edging("Ceramic", [flip(s, r) for r in SPONSON], (1, 2), 5)
    # The open bow of the sponson: a black bay behind a heavy lip and vertical blades.
    front = Face(*SPONSON[0][:2], SPONSON[0][2], (92, 440, 40), (0, -1, 0), s)
    k.tile("Ink", front, (0.0, 0.0, 1.0, 1.0), 0.4, 5, 0)
    k.louvre(front, (0.06, 0.10, 0.94, 0.90), 9, UMBER, high=9)
    for a, b in ((0, 1), (1, 2)):
        k.beam("Titanium", *flip(s, [(x, y - 5, z) for x, y, z in (SPONSON[0][a], SPONSON[0][b])]), 6, 7)
    k.tile("Signal", front, (0.76, 0.42, 0.84, 0.52), 1, 10, 0)
    for j in range(4):
        shelf, wall, chine = f[j, 0], f[j, 1], f[j, 2]
        # Two rows of cabin lights under the shelf edge.
        n = (14, 34, 18, 9)[j]
        k.windows(wall, (0.10, 0.02, 0.21, 0.985), n, f"upper {s} {j}", lit=0.86, high=3.6, far=0.42)
        if j < 3:
            k.windows(wall, (0.32, 0.04, 0.40, 0.96), n, f"lower {s} {j}", lit=0.42, high=3.4, fill=0.5, far=0)
        k.clutter(wall, (0.48, 0.02, 0.94, 0.98), f"wall {s} {j}", 26, 2.8, 6.5, DARK, 0.8)
        if j < 3:
            k.band("Ink", chine, (0.42, 0.05, 0.56, 0.95), 3.6, 1, False)
        if j == 1:
            for v in (0.22, 0.55, 0.80):
                k.hatch(chine, (0.15, v, 0.85, v + 0.09), "Titanium", 4.6)
    # A teal swoosh starts thin on the shoulder, swells over the shelf and hugs its edge aft.
    curve = [(0, 0.10, 0.40, 0.55), (0, 0.98, 0.28, 0.90), (1, 0.33, 0.34, 0.985), (1, 0.66, 0.56, 0.985), (1, 1.0, 0.72, 0.985), (2, 0.5, 0.80, 0.985), (2, 1.0, 0.88, 0.985)]
    for (j, v0, a0, b0), (m, v1, a1, b1) in zip(curve, curve[1:]):
        start = 0.0 if m > j else v0
        k.paint("Lagoon", f[m, 0], [(a0, start), (b0, start), (b1, v1 - 0.004), (a1, v1 - 0.004)], 5.2, 4)
    for j, v in ((1, 0.88), (2, 0.18), (2, 0.42)):
        k.paint("Ink", f[j, 0], [(0.30, v), (0.60, v + 0.02), (0.64, v + 0.09), (0.34, v + 0.07)], 4.2)
        k.louvre(f[j, 0], (0.40, v + 0.025, 0.56, v + 0.065), 3, high=5)
    k.hatch(f[2, 0], (0.25, 0.68, 0.55, 0.84), "Lagoon", 4.4)
    if k.fine:
        for j in range(3):
            k.port_ring(f[j, 0], 0.22, 0.5, 9)


def bridge(k):
    k.group = "04 bridge"
    rows = [
        both([(20, 690, 244), (26, 690, 240), (32, 686, 232)]),
        both([(18, 742, 272), (24, 742, 268), (34, 742, 232)]),
        both([(18, 868, 284), (24, 868, 279), (34, 868, 232)]),
        both([(16, 900, 262), (22, 900, 258), (32, 906, 232)]),
    ]
    f = k.hull(rows, "bridge", lambda j, i: "Titanium" if i == 2 else "Lagoon", size=44, busy=0.1, ends=("Titanium", "Lagoon"))
    for s, face in ((1, f[1, 1]), (-1, twin(f[1, 1]))):
        # Five tall lit ribs, the feature that marks the bridge at any distance.
        for i in range(5):
            v = 0.06 + 0.185 * i
            k.tile("Pearl", face, (0.06, v, 0.90, v + 0.105), 0.6, 4.4, 0.01)
            k.tile("Drive", face, (0.14, v + 0.03, 0.80, v + 0.075), 0.6, 5.2, 0)
        k.clutter(f[2, 1] if s > 0 else twin(f[2, 1]), (0.2, 0.1, 0.9, 0.9), f"after wall {s}", 12, 3, 7)
    front = f[0, 5]
    k.windows(front, (0.08, 0.50, 0.92, 0.80), 7, "wheelhouse", along=False, lit=1, high=4.4)
    k.tile("Glass", front, (0.04, 0.44, 0.96, 0.86), 5.4, 7.0, 0)
    k.clutter(f[1, 5], (0.12, 0.08, 0.88, 0.92), "bridge roof", 14, 3, 11, (("Titanium", 0.6), ("Lagoon", 0.4)))
    k.mast(8, 830, 286, 26, 1.0)
    k.mast(-9, 800, 285, 20, 0.9)

    k.group = "05 dorsal ridge"
    rows = [
        both([(12, 904, 262), (18, 904, 254), (24, 904, 232)]),
        both([(12, 1010, 260), (18, 1010, 252), (24, 1010, 232)]),
        both([(10, 1088, 250), (14, 1088, 244), (20, 1092, 224)]),
    ]
    f = k.hull(rows, "ridge", "Lagoon", size=46, busy=0.4, ends=("Lagoon", "Lagoon"))
    k.band("Pearl", f[0, 5], (0.42, 0.04, 0.58, 0.96), 3.6)
    # A swept hammerhead vane stands on a short pylon over the stern.
    rows = [
        both([(6, 1108, 224), (9, 1118, 224), (7, 1200, 220)]),
        both([(6, 1120, 268), (9, 1130, 268), (7, 1196, 268)]),
    ]
    k.loft("Lagoon", rows, 0.01)
    outline = [(16, 1078), (30, 1082), (62, 1168), (62, 1212), (40, 1226), (12, 1214)]
    outline += [(-x, y) for x, y in reversed(outline)]
    k.plate("Lagoon", outline, 264, 272, 0.02)
    k.plate("Titanium", [(x * 0.86, 1160 + (y - 1160) * 0.88) for x, y in outline], 271, 275, 0.02)
    if k.fine:
        for s in (-1, 1):
            k.box("Ink", (s * 30, 1176, 275.5), (22, 34, 2.4))
            for i in range(4):
                k.box("Ceramic", (s * 30, 1164 + 8 * i, 276), (19, 3, 3.4))
            k.beam("Lagoon", (s * 5, 1150, 236), (s * 44, 1176, 266), 5, 7)
            k.box("Signal", (s * 62.5, 1190, 268), (2.4, 9, 3.6))
    k.box("Signal", (0, 1079, 268), (12, 3, 3))


def stern(k):
    k.group = "06 stern prongs"
    for s in (-1, 1):
        for name, finish, rows in (
            (
                "teal",
                "Lagoon",
                [
                    [(36, 1100, 208), (52, 1100, 194), (84, 1100, 156), (66, 1100, 150)],
                    [(44, 1186, 206), (56, 1186, 194), (78, 1186, 164), (66, 1186, 160)],
                    [(50, 1246, 204), (58, 1238, 194), (72, 1222, 174), (66, 1222, 172)],
                ],
            ),
            (
                "grey",
                "Ceramic",
                [
                    [(78, 1100, 152), (122, 1100, 142), (128, 1100, 108), (80, 1100, 104)],
                    [(82, 1200, 150), (118, 1200, 142), (122, 1200, 114), (84, 1200, 110)],
                    [(88, 1262, 146), (106, 1256, 140), (108, 1238, 120), (90, 1238, 117)],
                ],
            ),
        ):
            f = k.hull(rows, f"prong {name} {s}", finish, s, 44, 0.3, ends=(False, "Titanium"))
            k.band("Pearl" if finish == "Lagoon" else "Lagoon", f[1, 0], (0.02, 0.72, 0.98, 0.95), 3.8)
            k.louvre(f[0, 1], (0.2, 0.3, 0.8, 0.62), 5, high=4.6)
        k.beam("Titanium", (s * 40, 1110, 120), (s * 100, 1180, 118), 10, 14, 0.02)
    k.group = "07 drives"
    rows = [
        both([(44, 1116, 186), (66, 1116, 150), (66, 1116, 76), (40, 1116, 50)]),
        both([(34, 1156, 176), (52, 1156, 150), (52, 1156, 92), (30, 1156, 70)]),
    ]
    k.hull(rows, "motor", GUN, size=40, busy=0.5, ends=(False, "Titanium"))
    for x, z, r in ENGINES:
        k.exhaust(x, 1206 if x == 0 else 1184, z, r, 74, "Titanium", 20)
        for i in range(8 if k.fine else 0):
            a = tau * (i + 0.5) / 8
            y = (1206 if x == 0 else 1184) - 62
            k.beam("Ceramic", (x + 1.0 * r * cos(a), y, z + 1.0 * r * sin(a)), (x + 1.12 * r * cos(a), y + 26, z + 1.12 * r * sin(a)), 7, 6)


def keel(k):
    k.group = "08 keel fittings"
    rows = [
        both([(34, 762, 0), (44, 776, -18), (34, 796, -40)]),
        both([(38, 850, 0), (48, 850, -20), (38, 850, -44)]),
        both([(34, 948, 0), (42, 940, -16), (28, 926, -30)]),
    ]
    f = k.hull(rows, "hangar", DARK, size=44, busy=0.4, base=UMBER, ends=(UMBER, UMBER))
    k.windows(f[0, 1], (0.1, 0.4, 0.3, 0.95), 5, "hangar", lit=0.7)
    # Sensor blisters and a whip aerial below the prow.
    for x, y, z, r in ((0, 124, 0, 17), (0, 226, -4, 26), (0, 470, -8, 20)):
        k.lathe("Titanium", (x, y, z), "z", [(4, r), (-5, r), (-12, r * 0.82), (-18, r * 0.4)], 24, 0, False)
        if k.fine:
            k.ring("Ceramic", (x, y, z - 5), r * 1.1, r * 0.9, 5, "z", 0, 24)
    k.mast(0, 236, -18, 34, 1.5, -1)
    k.mast(26, 480, -10, 26, 1.2, -1, False)
    for s in (-1, 1):
        k.box("Ink", (s * 40, 640, -11), (16, 180, 5))
        if k.fine:
            for i in range(9):
                k.box("Titanium", (s * 40, 560 + 20 * i, -13), (14, 9, 6), 0.01)
        k.box(OCHRE, (s * 63, 640, -8), (5, 210, 6), 0.01)
        k.box("Drive", (s * 26, 640, -11), (4, 150, 4))
    if k.fine:
        for y in (180, 300, 360, 540, 700):
            k.box("Titanium", (0, y, -7), (44, 22, 8), 0.02)


def build(fine=True):
    k = Dock(fine, ORIGIN, SCALE)
    hull(k)
    for s in (-1, 1):
        sponson(k, s)
    bridge(k)
    stern(k)
    keel(k)
    return k

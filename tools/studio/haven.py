"""Haven 05. A like-for-like modern rebuild of the original medical frigate, from scratch.

Two briefing pictures of the original give the proportions, measured by eye: a blunt rounded bow
over a flared red waistline with a black slit, faceted white wards separated by dark necks, a
hooded sensor dome on a tall corrugated engine room, a framed stern block, and a separate ventral
landing craft whose striped beak and two pontoons hang below the bow. The exhausts are hidden in
one picture and only sketched in the other, so their arrangement follows the sketch. All meshes,
panel layouts and finishes are new. Nothing is read from an installed game.

Stations are in layout units of 4.2 cm. Y runs aft from the bow and Z is up from the waistline.
"""

from math import cos, pi, sin, tau

from .dock import OCHRE, UMBER, Dock, twin, weather
from .sable import Face, both, flip

SCALE = 0.042
ORIGIN = (608.0, 8.0)
PERIOD = 12.0
RED = "Vermilion"
ENGINES = [(s * 62.0, z, 25.0) for s in (-1, 1) for z in (62.0, 4.0, -54.0)]
TILING = {
    "Ceramic": 0.15,
    "Titanium": 0.15,
    "Lagoon": 0.15,
    "Vermilion": 0.15,
    "Brass": 0.25,
    "Signal": 1 / PERIOD,
}

WHITE = (("Ceramic", 0.90), ("Titanium", 0.10))
GREY = (("Titanium", 0.72), ("Lagoon", 0.18), ("Ceramic", 0.10))
SHADE = (("Lagoon", 0.80), ("Titanium", 0.20))
WORKS = (("Titanium", 0.55), ("Lagoon", 0.25), (UMBER, 0.20))


def dress(paints):
    coats = {
        # Color, soot, rust, chips, metallic, roughness.
        "Ceramic": ("b3b0a8", 0.56, 0.16, 0.12, 0.30, 0.50),
        "Titanium": ("7c7b78", 0.50, 0.18, 0.15, 0.62, 0.48),
        "Lagoon": ("454a50", 0.45, 0.14, 0.18, 0.66, 0.48),
        "Vermilion": ("7c100d", 0.48, 0.05, 0.38, 0.25, 0.45),
        "Copper": ("3d3631", 0.45, 0.30, 0.15, 0.60, 0.55),
        "Brass": ("cf8a1c", 0.40, 0.10, 0.40, 0.30, 0.48),
    }
    spots = [(x * SCALE, (z - ORIGIN[1]) * SCALE, r * SCALE) for x, z, r in ENGINES]
    weather(paints, 5031, coats, spots, PERIOD, "fff1d8")


def sides(f, j, i):
    return f[j, i], twin(f[j, i])


def waistline(k, face, key, dashes=(), slit=(0.36, 0.64), span=(0.0, 1.0), ports=0):
    """The red belt: a black slit with cabin lights in it and amber dashes along both rims."""
    a, b = span
    k.tile("Ink", face, (slit[0], a, slit[1], b), 0.6, 4.2, 0)
    if ports and k.fine:
        k.windows(face, (0.42, a + 0.01, 0.58, b - 0.01), ports, key, lit=0.42, high=4.4, fill=0.55)
    for v0, v1 in dashes:
        for u in (0.05, 0.83):
            k.band(OCHRE, face, (u, v0, u + 0.12, v1), 4.4)


def bow(k):
    k.group = "01 bow"
    # The lower hull flares from the blunt nose to the full beam of the wards.
    rows = [
        both([(42, 4, 12), (47, 0, 10), (47, 0, -16), (34, 10, -28)]),
        both([(74, 58, 18), (82, 56, 14), (82, 56, -18), (54, 62, -48)]),
        both([(132, 204, 20), (143, 204, 15), (143, 204, -19), (72, 204, -80)]),
    ]
    f = k.hull(rows, "waist", lambda j, i: {0: "Ceramic", 6: "Ceramic", 1: RED, 5: RED, 7: "Titanium"}.get(i, WHITE), size=44, busy=0.25)
    k.edging("Ceramic", rows, (1, 2, 5, 6), 3.4)
    for face in sides(f, 1, 1):
        waistline(k, face, "bow", ((0.72, 0.97),), span=(0.20, 1.0), ports=22)
    for face in sides(f, 0, 2) + sides(f, 1, 2):
        k.windows(face, (0.16, 0.12, 0.24, 0.88), 12, "bilge", lit=0.5, far=0)
        k.slots(face, (0.42, 0.3, 0.62, 0.6), 4)
    chin = Face((-47, 0, 10), (47, 0, 10), (47, 0, -16), (-47, 0, -16), (0, -1, 0))
    for u in (0.04, 0.58):
        k.tile(RED, chin, (u, 0.12, u + 0.38, 0.94), 0.6, 6.0, 0)
    k.tile("Ceramic", chin, (0.0, 0.0, 1.0, 1.0), -1, 4, 0)
    k.tile("Titanium", chin, (0.45, 0.1, 0.55, 0.95), 0.6, 6, 0)
    k.tile("Ink", chin, (0.47, 0.2, 0.53, 0.85), 0.6, 7, 0)
    lip = Face((-47, 0, -16), (47, 0, -16), (34, 10, -28), (-34, 10, -28), (0, -1, -1))
    k.tile("Titanium", lip, (0.0, 0.0, 1.0, 1.0), -1, 3, 0)

    # A rounded pressure hull stands on that shelf.
    def dome(y, a, b, c, top, mid):
        return both([(a, y[0], top), (b, y[1], mid), (c, y[2], 16)])

    rows = [
        dome((16, 6, 2), 24, 36, 40, 62, 44),
        dome((40, 34, 30), 38, 54, 60, 82, 56),
        dome((104, 100, 98), 48, 74, 82, 94, 62),
        dome((214, 214, 214), 54, 88, 98, 101, 64),
    ]
    f = k.hull(rows, "pressure hull", lambda j, i: WHITE if i != 2 else "Titanium", size=42, busy=0.25)
    k.edging("Ceramic", rows, (0, 5), 4)
    # The red chevron on the forehead opens round the dorsal fairing.
    for j, outline in (
        (1, [(0.02, 0.34), (0.98, 0.34), (0.98, 1.0), (0.02, 1.0)]),
        (2, [(0.02, 0.0), (0.98, 0.0), (0.98, 0.30), (0.02, 0.30)]),
    ):
        k.paint(RED, f[j, 5], outline, 4.2, 2)
    k.paint(RED, f[2, 5], [(0.02, 0.30), (0.30, 0.30), (0.14, 0.92), (0.02, 0.92)], 4.2)
    k.paint(RED, f[2, 5], [(0.70, 0.30), (0.98, 0.30), (0.98, 0.92), (0.86, 0.92)], 4.2)
    for face in sides(f, 1, 0):
        k.paint(RED, face, [(0.0, 0.52), (0.34, 0.66), (0.40, 1.0), (0.0, 1.0)], 4.2)
    for face in sides(f, 2, 0):
        k.paint(RED, face, [(0.0, 0.0), (0.40, 0.0), (0.66, 0.92), (0.0, 0.92)], 4.2, 2)
        k.windows(face, (0.74, 0.30, 0.84, 0.92), 9, "clinic", lit=0.8)
    for face in sides(f, 2, 1):
        k.windows(face, (0.30, 0.10, 0.44, 0.92), 13, "ward", lit=0.65, far=0.25)
        k.hatch(face, (0.55, 0.35, 0.9, 0.55), "Titanium", 4.6)
    for face in sides(f, 1, 1):
        k.windows(face, (0.30, 0.12, 0.44, 0.90), 7, "ward fore", lit=0.65, far=0.25)
    # The bridge looks out through three stepped rows of ports in the nose.
    brow = f[0, 5]
    k.windows(brow, (0.10, 0.30, 0.90, 0.62), 9, "bridge", along=False, lit=0.9, high=4.6)
    face = Face((-36, 6, 44), (36, 6, 44), (40, 2, 18), (-40, 2, 18), (0, -1, 0.1))
    k.tile("Ceramic", face, (0.0, 0.0, 1.0, 1.0), -1, 3.4, 0)
    crest = Face((-24, 16, 62), (24, 16, 62), (36, 6, 44), (-36, 6, 44), (0, -1, 0.5))
    k.tile("Ceramic", crest, (0.0, 0.0, 1.0, 1.0), -1, 3.0, 0)
    k.windows(crest, (0.16, 0.34, 0.84, 0.62), 8, "crest", along=False, lit=0.9, high=4.6)
    for v0, v1, n in ((0.12, 0.25, 11), (0.42, 0.52, 9), (0.70, 0.80, 7)):
        k.windows(face, (0.10, v0, 0.90, v1), n, f"bridge {n}", along=False, lit=0.85, high=5.4, far=0.4)
    k.tile("Glass", face, (0.09, 0.10, 0.91, 0.27), 6.2, 7.4, 0)
    k.tile("Titanium", face, (0.05, 0.31, 0.95, 0.36), 0.6, 6.0, 0)
    for s in (-1, 1):
        k.box("Signal", (s * 43, 0, 14), (4, 4, 4))
    k.mast(22, 60, 86, 34, 1.4)


def fairings(k):
    """Dorsal housings along the crown of the wards."""
    k.group = "02 dorsal fairings"
    rows = [
        both([(10, 134, 104), (14, 130, 100), (20, 126, 94)]),
        both([(18, 170, 121), (25, 168, 116), (36, 164, 95)]),
        both([(20, 262, 126), (28, 262, 120), (42, 262, 96)]),
        both([(16, 300, 112), (22, 304, 108), (38, 308, 96)]),
    ]
    f = k.hull(rows, "fore fairing", lambda j, i: "Ceramic" if i not in (2,) else "Titanium", size=36, busy=0.3, ends=("Titanium", "Titanium"))
    for face in sides(f, 1, 1):
        # Six red ticks count along the fairing, repeated on the pontoons below.
        for i in range(6):
            v = 0.06 + 0.155 * i
            k.paint(RED, face, [(0.30, v), (0.86, v + 0.02), (0.86, v + 0.10), (0.30, v + 0.08)], 4.4)
    k.clutter(f[0, 5], (0.1, 0.05, 0.9, 0.95), "fairing nose", 9, 4, 13, WORKS)
    k.clutter(f[1, 5], (0.12, 0.05, 0.88, 0.5), "fairing roof", 12, 3, 8, (("Ceramic", 0.6), ("Titanium", 0.4)), 0.6)
    rows = [
        both([(26, 322, 108), (34, 318, 103), (44, 314, 92)]),
        both([(34, 352, 126), (44, 350, 119), (56, 348, 92)]),
        both([(36, 452, 130), (46, 452, 123), (58, 452, 92)]),
        both([(26, 498, 112), (36, 500, 106), (48, 502, 84)]),
    ]
    f = k.hull(rows, "turret deck", WHITE, size=38, busy=0.35, ends=("Ceramic", "Titanium"))
    k.paint("Ink", f[1, 5], [(0.16, 0.05), (0.84, 0.05), (0.76, 0.48), (0.24, 0.48)], 4.4)
    k.clutter(f[1, 5], (0.26, 0.09, 0.74, 0.44), "turret well", 12, 4.6, 8, SHADE)
    for face in sides(f, 1, 1):
        k.windows(face, (0.32, 0.10, 0.52, 0.92), 10, "turret deck", lit=0.8)
    # A smooth radome with two stub aerials.
    k.lathe("Titanium", (0, 438, 128), "z", [(-6, 40), (4, 40)], 40, 0, False)
    k.dome("Ceramic", (0, 438, 132), 35, 28, count=40)
    if k.fine:
        k.ring("Titanium", (0, 438, 137), 36.4, 32, 4, "z", 0, 40)
        for i in range(8):
            a = tau * (i + 0.5) / 8
            for q0, q1 in ((0.10, 0.62), (0.62, 1.20)):
                p, q = ((35.6 * cos(t) * cos(a), 438 + 35.6 * cos(t) * sin(a), 132 + 28.6 * sin(t)) for t in (q0, q1))
                k.beam("Titanium", p, q, 1.8, 1.6)
    for s in (-1, 1):
        k.drum("Titanium", (s * 12, 430, 163), 2.4, 14, "z", 0, 12)
        k.box("Ceramic", (s * 12, 428, 172), (11, 13, 8), 0.03)
        k.box("Ink", (s * 12, 421, 172), (8, 2, 5))


def ward(k, name, y0, y1, a, w, top, foot, lean, paint=None, dashes=(), ports=0):
    """One faceted white module, cut square at the back and raked at the front."""
    rows = [
        both([(a, y0 + lean, top), (w, y0, 18), (w, y0, -20), (a + 12, y0 + lean * 0.6, foot)]),
        both([(a, y1, top), (w, y1, 18), (w, y1, -20), (a + 12, y1, foot)]),
    ]
    table = {0: WHITE, 6: WHITE, 1: RED, 5: RED, 2: WHITE, 4: WHITE, 3: "Titanium", 7: "Titanium"}
    table.update(paint or {})
    f = k.hull(rows, name, lambda j, i: table[i], size=40, busy=0.25, ends=("Lagoon", "Lagoon"))
    k.edging("Ceramic", rows, (0, 7, 1, 6), 4)
    for face in sides(f, 0, 1):
        waistline(k, face, name, dashes, ports=ports)
    return f


def wards(k):
    k.group = "03 wards"
    f = ward(k, "main ward", 208, 474, 56, 143, 101, -80, 6, dashes=((0.36, 0.60), (0.68, 0.96)), ports=40)
    for s, face in ((1, f[0, 0]), (-1, twin(f[0, 0]))):
        # Two broad raised shields with a dark bay between them.
        for v0, v1 in ((0.02, 0.42), (0.60, 0.985)):
            k.tile("Ceramic", face, (0.04, v0, 0.96, v1), 0.6, 9, 0.05)
            box = (0.07, v0 + 0.02, 0.93, v1 - 0.02)
            if k.fine:
                k.skin(Face(*(face.at(u, v, 8) for u, v in ((box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3]))), face.normal), f"shield {s} {v0}", 34, finish=WHITE, busy=0.45)
        k.tile("Lagoon", face, (0.03, 0.43, 0.97, 0.59), 0.6, 4.0, 0)
        k.louvre(face, (0.14, 0.455, 0.44, 0.565), 6, high=6)
        k.windows(face, (0.52, 0.45, 0.60, 0.575), 4, "bay", lit=1, high=5)
        k.clutter(face, (0.64, 0.45, 0.94, 0.575), f"bay {s}", 13, 4, 9, SHADE)
    for s, face in ((1, f[0, 2]), (-1, twin(f[0, 2]))):
        k.windows(face, (0.12, 0.05, 0.18, 0.95), 30, "lower ward", lit=0.55, far=0.25)
        k.tile("Lagoon", face, (0.30, 0.40, 0.95, 0.52), 0.6, 4, 0)
        k.clutter(face, (0.32, 0.41, 0.93, 0.51), f"lower bay {s}", 14, 4, 8, WORKS)
        k.hatch(face, (0.36, 0.62, 0.74, 0.86), "Ceramic", 5)
        k.hatch(face, (0.36, 0.10, 0.74, 0.32), "Ceramic", 5)
    crown = f[0, 7]
    k.clutter(crown, (0.02, 0.05, 0.14, 0.95), "crown port", 26, 3, 8, SHADE, 0.7)
    k.clutter(crown, (0.86, 0.05, 0.98, 0.95), "crown starboard", 26, 3, 8, SHADE, 0.7)

    f = ward(k, "clinic", 512, 616, 52, 134, 104, -76, 12, dashes=())
    for face in sides(f, 0, 0):
        # The diagonal red sash of the second module.
        k.paint(RED, face, [(0.0, 0.06), (0.0, 0.52), (0.99, 0.94), (0.99, 0.56)], 4.4, 1)
        k.paint("Ceramic", face, [(0.30, 0.06), (0.92, 0.06), (0.92, 0.40), (0.30, 0.16)], 5.2, 1, False)
        k.windows(face, (0.12, 0.70, 0.20, 0.95), 5, "clinic", lit=0.8, high=4.4, far=0)
    for face in sides(f, 0, 1):
        for v in (0.44, 0.60, 0.76):
            k.band("Ceramic", face, (0.04, v, 0.96, v + 0.055), 5.4)
    for u in (0.04, 0.70):
        k.clutter(f[0, 7], (u, 0.10, u + 0.26, 0.90), f"clinic roof {u}", 17, 3, 7, GREY, 0.8)
    f = ward(k, "store", 656, 742, 54, 134, 106, -78, 30, dashes=((0.12, 0.44), (0.56, 0.92)), ports=10)
    for face in sides(f, 0, 0):
        k.tile("Ceramic", face, (0.05, 0.16, 0.95, 0.94), 0.6, 8, 0.05)
        k.hatch(face, (0.12, 0.30, 0.50, 0.70), "Ceramic", 10)
        k.slots(face, (0.62, 0.30, 0.90, 0.60), 4, high=9.4)

    k.group = "04 necks"
    # Dark frames packed with plumbing join the modules.
    rows = [both([(46, y, 88), (108, y, 20), (108, y, -20), (58, y, -66)]) for y in (466, 700)]
    k.loft("Ink", rows)
    for y0, y1, key in ((474, 512, "a"), (616, 656, "b")):
        ring = [both([(48, y, 90), (110, y, 20), (110, y, -20), (60, y, -68)]) for y in (y0, y1)]
        f = k.hull(ring, "neck " + key, SHADE, size=30, busy=0.1, bolts=False)
        for i in (0, 1, 2, 4, 5, 6, 7):
            k.clutter(f[0, i], (0.03, 0.05, 0.97, 0.95), f"neck {key} {i}", 13, 3, 15, WORKS, 0.9)
        for s in (-1, 1):
            for z in (-12, 0, 12):
                k.beam("Titanium", (s * 116, y0 - 3, z), (s * 116, y1 + 3, z), 6, 6)


ROOM = [(62, 134), (126, 74), (126, -58), (68, -106)]
BLOCK = [(66, 112), (112, 72), (112, -62), (66, -94)]


def engine_room(k):
    k.group = "05 engine room"
    rows = [
        both([(48, 736, 104), (112, 728, 58), (112, 728, -46), (56, 736, -84)]),
        both([(ROOM[0][0], 778, ROOM[0][1]), (126, 756, 74), (126, 756, -58), (68, 770, -106)]),
        both([(x, 906, z) for x, z in ROOM]),
        both([(56, 926, 118), (114, 920, 66), (114, 920, -54), (60, 924, -96)]),
    ]
    f = k.hull(rows, "engine room", lambda j, i: WHITE if j != 1 or i in (0, 6, 7) else "Titanium", size=42, busy=0.25, ends=(False, "Lagoon"))
    k.edging("Ceramic", rows, (0, 7, 1, 6, 2, 5), 5)
    for s, (upper, wall, lower) in ((1, (f[1, 0], f[1, 1], f[1, 2])), (-1, (twin(f[1, 0]), twin(f[1, 1]), twin(f[1, 2])))):
        # Heavy corrugated walls with the red line running through them.
        k.ribs(wall, (0.0, 0.03, 0.42, 0.97), 11, high=10)
        k.ribs(wall, (0.58, 0.03, 1.0, 0.97), 11, high=10)
        k.tile(RED, wall, (0.44, 0.0, 0.56, 1.0), 0.6, 8, 0)
        k.tile("Ink", wall, (0.485, 0.0, 0.515, 1.0), 0.6, 9, 0)
        k.ribs(lower, (0.0, 0.03, 0.96, 0.97), 11, high=9)
        k.ribs(upper, (0.30, 0.18, 0.98, 0.97), 9, high=8)
        k.windows(upper, (0.08, 0.10, 0.18, 0.95), 12, "gallery", lit=0.75)
        k.hatch(f[0, 0] if s > 0 else twin(f[0, 0]), (0.2, 0.2, 0.8, 0.8), "Ceramic", 5)
    k.paint(RED, f[0, 7], [(0.28, 0.02), (0.72, 0.02), (0.64, 0.96), (0.36, 0.96)], 5.0)
    k.paint(RED, f[1, 7], [(0.36, 0.0), (0.64, 0.0), (0.60, 0.16), (0.40, 0.16)], 5.0)
    for u in (0.06, 0.80):
        k.clutter(f[1, 7], (u, 0.08, u + 0.14, 0.94), f"room roof {u}", 15, 3, 8, WORKS)

    # A clamshell hood over the main sensor, glazed toward the bow.
    k.group = "06 sensor hood"
    c = (0, 838, 134)
    k.lathe("Titanium", c, "z", [(-4, 56), (5, 56), (9, 51)], 44, 0, False)

    def arch(y, r, h, n=18):
        n = n if k.fine else 10
        ring = [(r * cos(pi * i / n), y, c[2] + 4 + h * sin(pi * i / n)) for i in range(n + 1)]
        return ring

    k.loft("Ceramic", [arch(822, 47, 62), arch(842, 47, 62), arch(862, 42, 54), arch(882, 32, 37), arch(894, 20, 15)], 0)
    k.loft("Lagoon", [arch(790, 22, 16), arch(800, 34, 38), arch(812, 41, 52), arch(824, 44, 57)], 0)
    k.loft("Glass", [arch(787, 24, 18), arch(798, 36, 41), arch(811, 43, 55), arch(822, 45, 59)], 0)
    for r0, r1, y, w in ((47.5, 62.5, 830, 11), (43.5, 56, 861, 5)):
        ring = [(r0 * cos(pi * i / 18), y, c[2] + 4 + r1 * sin(pi * i / 18)) for i in range(19)]
        for p, q in zip(ring, ring[1:]) if k.fine else ():
            k.beam("Titanium" if y > 850 else "Ceramic", p, q, w, 4)
    for t in (-0.45, 0.0, 0.45) if k.fine else ():
        a = pi / 2 + t
        pts = [(r * cos(a), y, c[2] + 5 + h * sin(a)) for y, r, h in ((786, 24, 18), (798, 37, 42), (811, 44, 56), (823, 46, 60))]
        for p, q in zip(pts, pts[1:]):
            k.beam("Titanium", p, q, 3, 3)
    k.box("Drive", (0, 806, 156), (30, 3, 5))


def stern(k):
    k.group = "07 stern block"
    rows = [both([(x, y, z) for x, z in BLOCK]) for y in (916, 1060, 1150)]
    rows.append(both([(x * 0.93, 1176, z * 0.93) for x, z in BLOCK]))
    f = k.hull(rows, "stern", lambda j, i: WHITE if j < 3 else GREY, size=42, busy=0.35, ends=(False, "Lagoon"))
    k.edging("Ceramic", rows[:3], (0, 7, 1, 6, 2, 5), 6)
    for y in (926, 1058, 1146):
        # Square frames ring the block.
        ring = both([(x * 1.025, y, z * 1.025) for x, z in BLOCK])
        for a, b in zip(ring, ring[1:] + ring[:1]):
            k.beam("Ceramic", a, b, 13, 9, 0.04)
    for s, at in ((1, lambda j, i: f[j, i]), (-1, lambda j, i: twin(f[j, i]))):
        wall = at(0, 1)
        k.tile("Ink", wall, (0.10, 0.12, 0.42, 0.92), 0.6, 4.4, 0)
        k.clutter(wall, (0.11, 0.13, 0.41, 0.91), f"stern bay {s}", 14, 5, 13, WORKS, 0.9)
        k.tile("Ink", wall, (0.60, 0.12, 0.90, 0.92), 0.6, 4.4, 0)
        k.clutter(wall, (0.61, 0.13, 0.89, 0.91), f"stern low bay {s}", 14, 5, 13, WORKS, 0.9)
        for j in (0, 1):
            k.tile(RED, at(j, 1), (0.46, 0.0, 0.55, 1.0), 0.6, 6, 0)
        k.louvre(at(1, 1), (0.08, 0.2, 0.42, 0.8), 8, high=5)
        k.windows(at(1, 1), (0.62, 0.15, 0.70, 0.85), 7, "stern", lit=0.8)
        k.hatch(at(1, 1), (0.74, 0.2, 0.94, 0.8), "Titanium", 5)
        k.clutter(at(0, 0), (0.10, 0.12, 0.90, 0.92), f"stern slope {s}", 20, 3, 8, WORKS, 0.8)
        k.clutter(at(0, 2), (0.10, 0.12, 0.90, 0.92), f"stern keel slope {s}", 22, 4, 10, WORKS, 0.75)
        k.windows(at(1, 0), (0.25, 0.15, 0.40, 0.85), 7, "stern slope", lit=0.6, far=0)
        # Two white coolant mains loop round the after edge.
        for x, top in ((118, 66), (124, 58)):
            pts = [(x - 26, 1140, top + 34), (x - 10, 1158, top + 30), (x, 1168, top + 8), (x, 1170, -top + 10), (x - 10, 1160, -top - 12), (x - 26, 1144, -top - 18)]
            for p, q in zip(pts, pts[1:]):
                k.beam("Pearl" if x == 118 else "Ceramic", *flip(s, (p, q)), 8, 8, 0.05)
    k.clutter(f[0, 7], (0.05, 0.10, 0.95, 0.92), "stern roof", 24, 3, 9, WORKS, 0.85)
    k.clutter(f[1, 7], (0.05, 0.10, 0.95, 0.90), "stern roof aft", 24, 3, 9, WORKS, 0.7)
    k.mast(38, 1010, 116, 46, 1.5)

    k.group = "08 drives"
    for x, z, r in ENGINES:
        k.box("Lagoon", (x, 1184, z), (r * 2.15, 22, r * 2.15), 0.05)
        k.exhaust(x, 1230, z, r, 46, "Titanium", 14)
    for z in (33, -25):
        k.beam("Titanium", (-92, 1186, z), (92, 1186, z), 12, 8, 0.03)
    k.box(UMBER, (0, 1186, 4), (30, 22, 150), 0.05)
    if k.fine:
        for i in range(9):
            k.box("Ink", (0, 1198, -56 + 15 * i), (22, 4, 8))


def craft(k):
    """The landing craft under the bow: a striped beak between two flat pontoons."""
    k.group = "09 landing craft"
    rows = [
        both([(5, -18, -150), (9, -18, -153), (7, -14, -158)]),
        both([(14, 34, -137), (22, 34, -146), (16, 34, -158)]),
        both([(22, 96, -121), (36, 96, -140), (24, 96, -160)]),
        both([(24, 150, -106), (42, 150, -132), (28, 150, -160)]),
        both([(26, 250, -100), (42, 250, -128), (28, 250, -158)]),
        both([(24, 380, -102), (38, 380, -128), (26, 380, -150)]),
    ]
    f = k.hull(rows, "beak", lambda j, i: WHITE if i in (0, 4, 5) else GREY, size=32, busy=0.3, ends=("Titanium", "Titanium"))
    for j, spots in ((0, (0.30, 0.68)), (1, (0.04, 0.36, 0.68))):
        for v in spots:
            for face in (*sides(f, j, 0), f[j, 5]):
                k.band(RED, face, (0.0, v, 1.0, v + 0.17), 4.2)
    k.windows(f[2, 5], (0.12, 0.10, 0.88, 0.40), 5, "craft bridge", along=False, lit=1, high=4.6)
    k.tile("Glass", f[2, 5], (0.08, 0.06, 0.92, 0.46), 5.4, 6.8, 0)
    k.clutter(f[3, 5], (0.1, 0.05, 0.9, 0.95), "craft spine", 15, 3, 9, WORKS)
    for s in (-1, 1):
        rows = [
            [(50, 116, -132), (76, 112, -136), (88, 116, -146), (80, 120, -160), (54, 120, -160), (46, 118, -146)],
            [(42, 150, -118), (112, 150, -130), (128, 150, -148), (118, 150, -166), (52, 150, -166), (38, 150, -146)],
            [(42, 210, -112), (122, 210, -128), (138, 210, -148), (126, 210, -168), (54, 210, -168), (38, 210, -146)],
            [(42, 408, -110), (122, 408, -126), (136, 408, -144), (126, 408, -160), (54, 408, -160), (38, 408, -142)],
            [(48, 428, -114), (108, 440, -128), (118, 446, -142), (112, 440, -152), (58, 430, -152), (46, 426, -142)],
        ]
        f = k.hull(rows, f"pontoon {s}", lambda j, i: (WHITE, "Titanium", GREY, GREY, GREY, GREY)[i], s, 38, 0.3, ends=("Titanium", "Titanium"))
        k.edging("Ceramic", [flip(s, r) for r in rows], (0, 1), 3.6)
        for i in range(6):
            v = 0.08 + 0.155 * i
            k.paint(RED, f[2, 0], [(0.08, v), (0.24, v + 0.015), (0.24, v + 0.06), (0.08, v + 0.06)], 4.4)
        k.windows(f[2, 1], (0.3, 0.05, 0.7, 0.95), 22, f"pontoon {s}", lit=0.5, far=0.4)
        k.hatch(f[2, 0], (0.45, 0.35, 0.80, 0.62), "Ceramic", 4.8)
        k.louvre(f[3, 0], (0.2, 0.2, 0.8, 0.8), 5, high=5)
        k.tile("Ink", f[4, 0] if (4, 0) in f else f[3, 1], (0.1, 0.1, 0.9, 0.9), 0.6, 4, 0)
        # Booms tie each pontoon to the beak.
        for y in (180, 270, 360):
            k.beam("Titanium", (s * 30, y, -134), (s * 48, y, -136), 26, 14, 0.04)
        k.box("Signal", (s * 82, 444, -141), (30, 3, 5))

    k.group = "10 docking trunk"
    rows = [both([(34, y, -66), (40, y, -82), (30, y, -108)]) for y in (224, 392)]
    f = k.hull(rows, "trunk", SHADE, size=30, busy=0.2, ends=("Titanium", "Titanium"))
    for face in sides(f, 0, 0) + sides(f, 0, 1):
        k.clutter(face, (0.03, 0.03, 0.97, 0.97), "trunk", 15, 3, 13, WORKS)
    # The transfer collar and the service bay behind it.
    rows = [
        both([(62, 402, -70), (84, 398, -84), (66, 406, -104)]),
        both([(66, 462, -70), (88, 466, -84), (70, 456, -106)]),
    ]
    f = k.hull(rows, "bay", GREY, size=34, busy=0.5, ends=("Titanium", "Titanium"))
    k.lathe("Titanium", (0, 432, -104), "z", [(4, 40), (-8, 40), (-14, 34)], 36, 0, False)
    k.ring(RED, (0, 432, -118), 32, 24, 6, "z", 0, 32)
    k.drum("Ink", (0, 432, -116), 24, 6, "z", 0, 28)
    for x, y, z, n in ((0, 490, -66, 62), (24, 520, -76, 40), (0, 800, -106, 70), (-26, 772, -100, 44)):
        k.mast(x, y, z, n, 1.7, -1)
    rows = [both([(40, y, -100), (46, y, -112), (30, y, -122)]) for y in (780, 890)]
    f = k.hull(rows, "keel box", GREY, size=30, busy=0.5, ends=("Titanium", "Titanium"))
    k.windows(f[0, 0], (0.2, 0.1, 0.8, 0.9), 8, "keel box", lit=0.7, far=0)


def build(fine=True):
    k = Dock(fine, ORIGIN, SCALE)
    bow(k)
    fairings(k)
    wards(k)
    engine_room(k)
    stern(k)
    craft(k)
    return k

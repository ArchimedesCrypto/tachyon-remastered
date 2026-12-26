"""GalSpan Orbital Starbase. Four swept transfer piers over a heat rejection skirt.

E10 candidates in plan/objects.csv: MP_GALSPAN_BASE, GALSPAN_SPACE_STATION, GALSPAN_OUTPOST.
"""

from math import pi

from .capital import BLUE, DARK, IRON, LIGHT
from .outpost import Yard, GUIDE, AMBER, paint

TILING = {IRON: 0.032, LIGHT: 0.04, BLUE: 0.036}


def dress(paints):
    paint(paints, 1092, "28735b")


def tower(k):
    k.group = "Command"
    k.octagon(
        IRON,
        [(-81, 9), (-71, 17), (-38, 23), (-23, 35), (23, 35), (47, 25), (71, 13), (87, 9)],
        pitch=7,
    )
    for z, r in ((-63, 19), (-33, 32), (32, 35), (54, 27), (74, 18)):
        k.octagon(BLUE, [(z - 6, r - 4), (z - 2, r + 2), (z, r + 2)], r - 7)
        k.octagon(DARK, [(z, r), (z + 4, r)], r - 5)
        k.octagon(LIGHT, [(z + 4, r + 2), (z + 6, r + 2), (z + 8, r - 1)], r - 6)
        for i in range(8):
            k.angle = pi * i / 4
            k.gallery(r, z + 2, r * 0.68, spacing=2)
            if k.fine:
                k.box(IRON, (0.37 * r, r, z + 2), (1.4, 2.5, 7))
                k.box(GUIDE, (0.37 * r, r + 1.32, z + 2), (0.62, 0.25, 2))
        k.angle = 0
    for s in (-1, 1):
        k.aerial(0, 0, 80 * s, 28 * s)
        for x in (-7, 7):
            k.aerial(x, 0, 79 * s, 15 * s)


def operations(k):
    k.group = "Operations"
    k.octagon(IRON, [(-15, 78), (-9, 86), (9, 86), (15, 78)], 58, 7)
    for s in (-1, 1):
        k.octagon(BLUE, [(s * 6 - 2, 87), (s * 6 + 2, 87)], 57)
        k.octagon(LIGHT, [(s * 14 - 2, 67), (s * 14 + 2, 67)], 56)
        for i in range(8):
            k.angle = pi * i / 4
            k.gallery(86, s * 2, 66, 3.4)
            k.box("Pearl", (0, 87, s * 7), (48, 0.48, 0.53))
            if k.fine:
                for x in (-22, 0, 22):
                    k.box(DARK, (x, 71, s * 15), (18, 11, 1))
                    for j in range(5):
                        k.box(BLUE if x else IRON, (x + 3.5 * (j - 2), 71, s * 15.6), (3.2, 10, 1))
                for x in (-25, 25):
                    k.box(IRON, (x, 86, s * 5), (4, 4, 9.8))
                    k.box(AMBER, (x, 88, s * 5), (1.4, 0.5, 4))
        k.angle = 0


def pier(k, number):
    k.group = "Flight decks"
    k.berth(158, BLUE, number)
    rows = [
        (26, 13, -13, 12, -12),
        (58, 19, -9, 10, -24),
        (86, 18, -10, 10, -26),
        (118, 21, -12, 13, -9),
        (132, 27, -15, 15, 0),
    ]
    k.shell(IRON, rows, chamfer=0.24)
    for s in (-1, 1):
        k.box("Pearl", (0, 155, s * 16.64), (34, 1.6, 0.23))
        k.beam(LIGHT, (-12, 26, s * 19), (-22, 61, s * 10), 11, 6)
        k.beam(BLUE, (-24, 77, s * 14), (0, 132, s * 12), 19, 5)
        k.beam(LIGHT, (-4, 82, s * 3), (20, 134, s * 6), 6, 10)
        k.beam(BLUE, (-43, 83, s * 4), (-23, 134, s * 6), 7, 9)
        k.beam(GUIDE, (-46.5, 86, s * 4), (-26, 133, s * 6), 1, 1)
        if k.fine:
            k.skin(
                BLUE,
                (-32, 82, s * 16.4),
                (-16, 82, s * 16.4),
                (-9, 130, s * 14.57),
                (7, 130, s * 14.57),
                (0, 0, s),
                4,
            )
            for j in range(3):
                x, y = -17 + 6 * j, 94 + 13 * j
                z = s * (16.13 - j * 0.5)
                k.box(DARK, (x, y, z), (11, 10, 0.62), yaw=-0.43)
                for t in range(6):
                    d = (t - 2.5) * 1.42
                    k.box(IRON, (x + 0.42 * d, y + 0.91 * d, z + s * 0.43), (10, 0.75, 0.66), yaw=-0.43)
                k.box(LIGHT, (x + 6, y - 3, z), (0.84, 9, 0.83), yaw=-0.43)
            for j in range(8):
                k.box(LIGHT, (-42 + 2.5 * j, 91 + 5 * j, s * 8.7), (6, 3.8, 1), yaw=-0.4)
                k.box(AMBER, (-45 + 2.5 * j, 92 + 5 * j, s * 8.8), (1.1, 1.5, 1), yaw=-0.4)
            k.beam(IRON, (-6, 88, s * 9), (16, 133, s * 10), 4, 4)


def radiators(k):
    k.group = "Radiators"
    k.shell(BLUE, [(53, 14, -17, 17), (78, 13, -25, 23), (94, 9, -19, 14)])
    for i in range(-2, 3):
        h = 56 - abs(i) * 9
        x = 4 * i
        k.shell(
            IRON,
            [(68, 1.5, -h + 9, 17, x), (81, 1.5, -h, 27 - abs(i) * 4, x), (93, 1.5, -h + 5, 13, x)],
        )
        if k.fine:
            k.box(DARK, (x, 93, -h / 2), (2.5, 0.72, h - 12))
            for j in range(12):
                k.box(LIGHT, (x, 93.5, -7 - j * (h - 14) / 12), (2.7, 0.61, 0.86))
            k.box(BLUE, (x, 81, -h + 2), (3.5, 7, 5))
    k.aerial(0, 81, 25, 14)
    k.aerial(0, 81, -54, -9)


def build(fine):
    k = Yard(fine, 1092)
    tower(k)
    operations(k)
    for i in range(4):
        k.angle = i * pi / 2
        pier(k, i + 1)
        k.angle += pi / 4
        radiators(k)
    return k

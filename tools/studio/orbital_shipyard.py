"""INDEPENDENT_SHIPYARD / GALSPAN_CONSTRUCTION_FACILITY / BORA_INDEP_CONSTRUC_FACILITY.

Open construction berth. Paired portal ribs support the two travelling bridge cranes.
"""

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE, Dock, dress_armour, lamp

TILING = {IRON: 0.068, LIGHT: 0.074, GOLD: 0.052, OXIDE: 0.06}
STATIONS = (-115, -69, -23, 23, 69, 115)


def dress(paints):
    dress_armour(
        paints,
        1013,
        tint={IRON: (0.74, 0.8, 0.86), LIGHT: 0.8, GOLD: 0.96, OXIDE: 0.84},
    )
    lamp(paints["Drive"], "ff9b34", 5)
    lamp(paints["Signal"], "ffe1ac", 6)


def rib(k, y):
    k.box(IRON, (0, y, -46), (82, 10, 8), 0.38)
    for s in (-1, 1):

        def p(x, z, d=0):
            return (s * x, y + d, z)

        k.beam(OXIDE, p(31, -46), p(55, -22), 11, 12, 0.25)
        k.box(IRON, p(54, 8), (10, 11, 69), 0.38)
        k.beam(GOLD, p(54, 39), p(43, 50), 10, 9, 0.32)
        k.box(GOLD, p(54, 12), (12, 13, 13), 0.32)
        k.box(LIGHT, p(46, 13), (6, 10, 7))
        k.box("Signal", p(42.8, 13), (0.7, 8, 3))
        k.box("Drive", p(52, 43), (2, 6, 1.4))
        k.box(DARK, p(26, -40), (12, 9, 6))
        k.box(GOLD, p(26, -36), (10, 10, 3))
        if not k.fine:
            continue
        for d in (-1, 1):
            # Flanges and gusset webs on each face of the main stanchion.
            for x in (49, 59):
                k.box(LIGHT, p(x, 7, d * 5.5), (1.6, 2, 65))
                k.beam(GOLD, p(x, -23, d * 5.5), p(x - 22, -45, d * 5.5), 2, 2)
            for j in range(8):
                z = -23 + 8 * j
                k.beam(IRON, p(49, z, d * 6), p(59, z + 8, d * 6), 1.3, 1.4)
                k.drum(DARK, p(59, z, d * 6.6), 0.5, 0.48, "y", count=8)
            for z in (-24, -2, 33):
                k.box(OXIDE, p(54, z, d * 6), (13, 2, 5), 0.25)
                for x in (49, 59):
                    k.drum(LIGHT, p(x, z, d * 7), 0.63, 0.45, "y", count=8)
            for x in range(4, 32, 4):
                k.beam(IRON, p(x, -49, d * 5), p(x + 3, -43, d * 5), 1.3, 1.2)
            for z in range(6, 16, 3):
                k.beam(DARK, p(60.1, z, d * 6), p(60.1, z + 3, d * 0.05), 0.45, 1.42)
            k.box("Drive", p(54, 17, d * 6.6), (7, 0.6, 1.1))
        for x in (52, 56):
            k.drum(OXIDE, p(x, 6), 1.3, 60, count=12)
        for j in range(5):
            k.box(IRON, p(42.45, 13, j * 1.75 - 3.5), (0.4, 0.3, 3.5))
        k.box(GOLD, p(60, 26), (2, 9, 10), 0.32)
        k.box(DARK, p(61, 26), (0.4, 7, 8))
        for j in range(6):
            k.box(IRON, p(61.35, 23 + j * 1.2), (0.7, 6, 0.57))


def rails(k, s):
    for x, z, w, h, mat in (
        (42, 50, 8, 6, IRON),
        (42, 54, 4, 3, LIGHT),
        (56, 1, 9, 7, OXIDE),
        (40, -43, 13, 10, IRON),
        (13, -49, 8, 8, OXIDE),
    ):
        k.box(mat, (s * x, 0, z), (w, 258, h), 0 if mat == LIGHT else 0.38)
    for i in range(5):
        y = STATIONS[i]
        for z in (-34, 3):
            k.beam(
                GOLD if z < 0 else IRON, (s * 55, y, z), (s * 55, y + 23, z + 32), 3, 3
            )
            k.beam(
                GOLD if z < 0 else IRON,
                (s * 55, y + 23, z + 32),
                (s * 55, y + 46, z),
                3,
                3,
            )
        k.box(GOLD, (s * 42, y + 23, 49), (8.4, 28, 4))
        k.box("Drive", (s * 41, y + 23, 46.8), (3, 12, 0.8))
        if k.fine:
            for j in range(9):
                t = y + 5 + 4.5 * j
                k.box(IRON, (s * 56, t, 1), (10, 3.9, 8), 0.12)
                k.box(DARK, (s * 61, t, 1), (0.65, 2.8, 5))
                k.box(LIGHT, (s * 61.3, t, 2), (0.53, 2, 0.7))
                k.box(IRON, (s * 13, t, -44), (9, 4, 3))
                k.box("Drive", (s * 17, t, -42.45), (0.7, 1.8, 0.3))
            for x in (39, 45):
                k.box(DARK, (s * x, y + 23, 53), (1, 45, 1))
            for j in range(6):
                k.beam(
                    DARK,
                    (s * 46.2, y + 10 + j * 4, 47),
                    (s * 46.2, y + 13 + j * 4, 51),
                    0.4,
                    1.5,
                )
            k.beam(IRON, (s * 40, y, -44), (s * 13, y + 23, -49), 4, 3)
            k.beam(IRON, (s * 13, y + 23, -49), (s * 40, y + 46, -44), 4, 3)


def power(k, s, y):
    x = s * 55
    k.drum(DARK, (x, y, -29), 12, 37, "y", count=32)
    k.drum(IRON, (x, y, -29), 10, 41, "y", count=32)
    for d in (-1, 1):
        k.drum(GOLD, (x, y + 13 * d, -29), 12.7, 5, "y")
        k.drum(LIGHT, (x, y + 19 * d, -29), 10.7, 2, "y")
        k.box(OXIDE, (x, y + d * 15, -14), (11, 7, 23), 0.32)
        if k.fine:
            for j in range(5):
                k.ring(
                    IRON, (x, y + d * (1 + j * 2.1), -29), 13, 11, 0.92, "y", count=28
                )
            for z in (-33, -29, -25):
                k.box(LIGHT, (s * 67.4, y + d * 10, z), (1, 17, 1))


def crane(k, s):
    y = s * 72
    for d in (-1, 1):
        k.box(OXIDE, (d * 42, y, 57), (12, 24, 6), 0.32)
        k.box(GOLD, (0, y + d * 6, 61), (98, 4, 8), 0.32)
        k.box(LIGHT, (0, y + d * 6, 65), (98, 5, 1))
        k.box("Drive", (d * 47, y, 60), (1, 9, 2))
        if k.fine:
            for i in range(15):
                x = i * 6 - 45
                k.beam(DARK, (x, y + d * 8, 58), (x + 4, y + d * 8, 64), 0.62, 2.3)
                if d > 0:
                    k.beam(IRON, (x, y - 6, 61), (x + 5, y + 6, 61), 1.5, 1.5)
            k.box(IRON, (d * 42, y, 60), (6, 10, 8), 0.38)
    x = 21 * s
    k.box(IRON, (x, y, 62), (16, 20, 11), 0.38)
    k.drum(GOLD, (x, y, 67), 4, 14, "x")
    for d in (-1, 1):
        k.drum(DARK, (x + d * 4, y, 49), 0.68, 21)
    k.box(GOLD, (x, y, 39), (13, 9, 7), 0.32)
    k.box("Signal", (x, y, 35), (7, 5, 1.4))


def approach(k, s, d):
    """End markers stay visible down the dark axis of the berth."""
    x, y = 54 * s, 115 * d
    k.box(IRON, (x, y, 51), (5, 6, 27), 0.38)
    k.beam(GOLD, (x, y, 39), (s * 64, y, 61), 3, 3)
    k.box(GOLD, (s * 59, y, 63), (16, 8, 6), 0.32)
    k.box(DARK, (s * 59, y + 4 * d, 63), (14, 1, 5))
    for i in range(4):
        k.box("Signal", (s * (54 + i * 3.25), y + 4.6 * d, 63), (2.3, 0.6, 3))
    for r, z in ((13, -49), (40, -43), (56, 1), (42, 50)):
        k.box(DARK, (s * r, d * 129, z), (7, 1.6, 5))
        k.box("Drive", (s * r, d * 130, z), (5, 0.8, 2))
    for z in (-23, -2, 33):
        k.box("Drive", (x, d * 122.3, z), (7, 1, 1.2))
    if k.fine:
        for i in range(5):
            k.beam(
                IRON, (x, y, 43 + i * 3), (s * (56 + 1.4 * i), y, 46 + i * 3), 1.6, 1.6
            )
        for t in (-1, 1):
            k.box(IRON, (s * 59, y + 3 * t, 63), (15, 1, 7), 0.38)
            for j in range(5):
                k.box(IRON, (s * (52 + j * 3.25), y + 4.6 * t, 63), (0.6, 1.2, 6))
        for i in range(7):
            k.box(GOLD, (s * 40, d * (102 + i * 4), -37.8), (11, 2, 0.6))


def build(fine=True):
    k = Dock(fine, 1013, heavy=True)
    for y in STATIONS:
        rib(k, y)
    for s in (-1, 1):
        rails(k, s)
        crane(k, s)
        for d in (-1, 1):
            power(k, s, 92 * d)
            approach(k, s, d)
            # Staggered control cabins overlook opposing ends of the berth.
            x, y, z = s * 58, d * 46, 23 * s * d
            k.box(IRON, (x, y, z), (16, 27, 15), 0.38)
            k.box(GOLD, (x, y, z + 7), (17, 29, 3), 0.32)
            k.box(DARK, (x, y, z + 3), (17, 27.5, 4))
            k.box("Glass", (x, y, z + 3), (17.2, 27.7, 3.3))
            k.box("Pearl", (x, y, z + 5), (17.4, 28, 1))
            k.box("Drive", (x + s * 8.6, y, z + 3), (0.32, 20, 0.75))
            k.box(IRON, (x, y, z / 2), (6, 9, abs(z)))
            k.drum(LIGHT, (x, y, z + 14), 1, 13)
            k.drum("Signal", (x, y, z + 21), 0.88, 1.4)
            if fine:
                for j in range(-5, 6):
                    k.box(IRON, (x + s * 8.7, y + 2 * j, z + 3), (0.5, 0.47, 4))
                    k.box(IRON, (x + s * 8, y + 2 * j, z - 3), (2, 1, 6), 0.12)
    return k

"""Industrial utility hauler with two removable pressure containers."""

from math import cos, sin, tau

from .npc import ALLOY, BLACK, GOLD, PAINT, STEEL, Slipway, patina

ENGINE = (9, 1, 2.06, 9, 1)
TILING = {"Signal": 1 / ENGINE[3], STEEL: 0.18, ALLOY: 0.21, PAINT: 0.27, GOLD: 0.23}


def dress(paints):
    patina(paints, 429, ENGINE, (0.86, 0.82, 0.76), (0.72, 0.7, 0.64), "224774", "df932b")


def container(k, s):
    x, z = s * 4.15, -1.62
    # Flatted pressure shell, locking hoops and axial rub rails.
    k.lathe(
        BLACK, (x, 0, z), "y", [(-11.5, 2.64), (-10.8, 3.44), (9.9, 3.44), (10.6, 2.68)], 36, loop=False
    )

    def section(y, r):
        return [
            (x + r * cos(tau * (i + 0.5) / 12), y, z + r * sin(tau * (i + 0.5) / 12)) for i in range(12)
        ]

    for i in range(5):
        y = -10.74 + i * 4.12
        color = PAINT if i == 1 else ALLOY
        k.loft(color, [section(y, 3.61), section(y + 4.05, 3.61)])
        if k.fine:
            a, b = section(y, 3.61), section(y + 4.05, 3.61)
            for j in range(12):
                m = (j + 1) % 12
                angle = tau * (j + 1) / 12
                mat = STEEL if j % 4 == 0 and i != 1 else color
                k.skin_quad(mat, a[j], a[m], b[j], b[m], (cos(angle), 0, sin(angle)), 2.28)
    for i in range(6):
        y = -10.78 + i * 4.12
        k.ring(GOLD if i in (0, 2, 5) else STEEL, (x, y, z), 3.85, 3.31, 0.52, "y", count=12)
        if k.fine:
            for j in (-1, 1):
                k.ring(BLACK, (x, y + 0.31 * j, z), 3.73, 3.33, 0.12, "y", count=12)
            for sign in (-1, 1):
                k.box(STEEL, (x + sign * 3.69, y, z), (0.38, 0.88, 1.03))
                k.drum(BLACK, (x + sign * 3.91, y, z), 0.28, 0.14, "x", count=8)
    for h in (-1.39, 1.39):
        k.box(STEEL, (x + s * 3.36, -0.45, z + h), (0.29, 20.94, 0.24))
    for direction, y in ((-1, -11.55), (1, 10.65)):
        k.drum(STEEL, (x, y, z), 2.57, 0.28, "y")
        k.ring(GOLD, (x, y + direction * 0.16, z), 2.42, 2.13, 0.23, "y")
        k.drum(PAINT, (x, y + direction * 0.22, z), 1.93, 0.26, "y")
        if k.fine:
            for j in range(16):
                a = tau * j / 16
                k.drum(
                    BLACK,
                    (x + 2.26 * cos(a), y + direction * 0.28, z + 2.26 * sin(a)),
                    0.084,
                    0.09,
                    "y",
                    count=8,
                )
            for j in range(-3, 4):
                k.box(
                    STEEL, (x + 0.39 * j, y + direction * 0.38, z), (0.14, 0.13, 3.41 - 0.33 * abs(j))
                )


def build(fine):
    k = Slipway(fine, 429, 2.35)
    cab = k.fuselage(
        [
            (-19, 3.07, -1.95, 2.39),
            (-17.51, 4.29, -2.86, 3.49),
            (-13.37, 4.71, -2.63, 4.09),
            (-12.5, 3.56, -1.71, 3.43),
        ],
        {0: ALLOY, 1: PAINT, 7: PAINT, 3: GOLD, 5: GOLD, 4: BLACK},
        0.24,
    )
    k.grille(cab[1, 0], (0.31, 0.31, 0.69, 0.89), 9)
    k.box(BLACK, (0, -19.13, 1.11), (5.64, 0.49, 1.37))
    k.box("Glass", (0, -19.38, 1.14), (5.24, 0.18, 0.91))
    k.box(GOLD, (0, -19.35, 1.86), (5.73, 0.68, 0.19))
    for i in range(-3, 4):
        k.box(STEEL, (i * 0.79, -19.5, 1.11), (0.11, 0.22, 1.26))
    k.box(STEEL, (0, -19.1, -0.72), (4.62, 0.41, 1.86))
    k.box(BLACK, (0, -19.34, -0.72), (2.73, 0.13, 1.24))
    if fine:
        for i in range(-3, 4):
            k.box(ALLOY, (0, -19.44, -0.72 + i * 0.16), (2.51, 0.16, 0.061))
        for i in range(-3, 3):
            k.box("Drive", ((i + 0.5) * 0.79, -19.41, 1.03), (0.32, 0.052, 0.064))
        for s in (-1, 1):
            k.box(PAINT, (s * 1.87, -19.33, -0.69), (0.72, 0.18, 1.37))
            for i in range(3):
                k.box(GOLD, (s * 1.87, -19.45, -0.98 + 0.29 * i), (0.58, 0.09, 0.12))
    # An open Warren truss carries the hardpoints above the container saddles.
    k.box(BLACK, (0, 0, 2.55), (3.35, 28, 2.22))
    k.box(PAINT, (0, 0, 4.04), (4.59, 28.1, 0.73))
    k.fuselage(
        [
            (10.95, 3.25, -1.44, 3.96),
            (13, 7.6, -1.83, 4.34),
            (15.91, 7.42, -1.69, 3.51),
            (17.65, 4.79, -1.26, 2.7),
        ],
        {0: ALLOY, 1: GOLD, 7: GOLD, 4: PAINT},
    )
    for s in (-1, 1):
        container(k, s)
        for z in (2.16, 4.56):
            k.box(STEEL, (s * 2.05, 0, z), (0.54, 27.4, 0.53))
        for i in range(10):
            y = -13 + i * 2.6
            a, b = (2.24, 4.48) if i % 2 else (4.48, 2.24)
            k.beam(GOLD, (s * 2.06, y, a), (s * 2.06, y + 2.6, b), 0.34, 0.39)
            k.box(ALLOY, (s * 0.89, y + 1.25, 4.47), (1.61, 2.39, 0.21))
            if fine:
                k.drum(BLACK, (s * 2.37, y, a), 0.18, 0.17, "x", count=8)
        for y in (-6.66, 5.7):
            k.box(STEEL, (s * 4.27, y, 2.55), (5.42, 1.68, 1.36))
            k.beam(PAINT, (s * 2, y, 4.3), (s * 6.77, y, 2.67), 0.94, 0.66)
            k.beam(GOLD, (s * 6.54, y, 2.88), (s * 7.52, y, 0.01), 0.65, 0.76)
        x = s * 9
        jet = k.fuselage(
            [
                (3.31, 1.05, 0.17, 2.34, x),
                (6.91, 1.76, -0.58, 3.36, x),
                (12, 2.86, -1.6, 3.96, x),
                (16.65, 2.5, -1.5, 3.51, x),
            ],
            {0: PAINT, 1: GOLD, 7: GOLD, 4: ALLOY, (1, 0): STEEL},
        )
        k.grille(jet[2, 0], (0.19, 0.09, 0.81, 0.86), 10)
        k.drum(BLACK, (x, 3.29, 1.21), 0.88, 0.33, "y")
        k.ring(GOLD, (x, 3.15, 1.21), 0.91, 0.66, 0.3, "y")
        k.beam(STEEL, (s * 4.83, 5.7, 2.77), (x, 7.74, 1.37), 1.22, 1.18)
        if fine:
            for j in range(6):
                u = j * 0.15 + 0.04
                k.flash(
                    jet[1, 0], GOLD, [(u, 0.62), (u + 0.085, 0.62), (u + 0.19, 0.87), (u + 0.11, 0.87)]
                )
            k.digits("42", (s * 0.92, -9.12, 4.582), 0.91, BLACK)
    # Aft service lock, flanked by the two radiator banks.
    k.drum(STEEL, (0, 17.71, 0.71), 1.65, 0.4, "y", count=24)
    k.ring(PAINT, (0, 17.91, 0.71), 1.47, 1.01, 0.25, "y", count=24)
    k.drum(BLACK, (0, 17.94, 0.71), 1.04, 0.19, "y", count=24)
    k.ring(GOLD, (0, 18.06, 0.71), 0.98, 0.82, 0.21, "y", count=24)
    for s in (-1, 1):
        k.box(ALLOY, (s * 2.73, 17.7, 1.06), (1.78, 0.25, 2.21))
        k.box(BLACK, (s * 2.73, 17.85, 1.06), (1.51, 0.16, 1.94))
        if fine:
            k.box(STEEL, (s * 0.32, 18.06, 0.71), (0.59, 0.17, 1.28))
            for i in range(10):
                k.box(STEEL, (s * 2.73, 17.96, 0.23 + 0.184 * i), (1.41, 0.19, 0.08))
            for i in range(6):
                a = tau * i / 12
                k.drum(
                    ALLOY, (s * 1.24 * cos(a), 18.05, 0.71 + s * 1.24 * sin(a)), 0.1, 0.1, "y", count=8
                )
    k.optics(2.01, -19.39, 0.19, 0.21, -1)
    k.optics(3.3, 17.61, -0.46, 0.26, 1)
    k.engines(ENGINE, 19)
    return k

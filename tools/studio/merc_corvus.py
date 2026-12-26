"""Corvus interceptor with split nacelles, bronze squadron bars and paired rotary guns."""

from .npc import ALLOY, BLACK, GOLD, PAINT, STEEL, Slipway, patina

ENGINE = (1.65, 0, 0.89, 3.3, 1)
TILING = {"Signal": 1 / ENGINE[3], STEEL: 0.34, GOLD: 0.46}


def dress(paints):
    patina(paints, 309, ENGINE, (0.69, 0.73, 0.76), (0.63, 0.68, 0.73), "864f24", "db902f")


def build(fine):
    k = Slipway(fine, 309, 1.08)
    deck = k.fuselage(
        [
            (-8.5, 0.32, -0.32, -0.07),
            (-6.6, 0.75, -0.54, 0.54),
            (-3.33, 1.08, -0.72, 0.83),
            (0, 1.52, -0.9, 1.05),
            (3.25, 1.48, -0.97, 1.16),
            (6.72, 0.88, -0.52, 0.69),
        ],
        {1: ALLOY, 7: ALLOY, 2: PAINT, 6: PAINT, 4: BLACK, (0, 0): GOLD, (4, 0): PAINT},
    )
    k.flash(deck[1, 0], GOLD, [(0.25, 0), (0.75, 0), (0.55, 0.35), (0.45, 0.35)])
    k.grille(deck[4, 0], (0.32, 0.18, 0.68, 0.81), 13)
    k.cockpit(
        [
            (-6.47, 0.3, 0.37, 0.58),
            (-3.65, 0.86, 0.64, 1.72),
            (-2.63, 0.81, 0.61, 1.74),
            (-0.45, 0.48, 0.92, 1.11),
        ],
        GOLD,
    )
    for s in (-1, 1):
        k.foil(
            s,
            [(0.72, -5.46, -2.53, -0.12, 0.19), (3.8, -3.92, -3.31, 0.23, 0.065)],
            {0: GOLD, 1: ALLOY, 3: PAINT, 5: GOLD},
        )
        wing = k.foil(
            s,
            [
                (1.09, -2.91, 5.8, 0, 0.53),
                (3.2, -1.15, 5.32, 0, 0.43),
                (6, 1.31, 5.41, -0.28, 0.26),
                (8.47, 4.21, 5.88, -0.51, 0.09),
            ],
            {0: ALLOY, 2: PAINT, 3: BLACK, 5: PAINT, (2, 1): ALLOY},
        )
        for j in (1, 2):
            k.flash(wing[j, 1], PAINT, [(0.02, 0.01), (0.41, 0.01), (0.32, 0.99), (0.01, 0.99)])
            k.flash(wing[j, 1], GOLD, [(0.06, 0.02), (0.13, 0.02), (0.11, 0.98), (0.06, 0.98)], 0.066)
        for v in (0.52, 0.66, 0.8):
            k.flash(
                wing[2, 1], GOLD, [(0.43, v), (0.98, v - 0.11), (0.98, v - 0.05), (0.43, v + 0.071)]
            )
        x = s * 1.65
        jet = k.fuselage(
            [
                (-2.05, 0.57, -0.52, 0.51, x),
                (-0.8, 0.92, -0.82, 0.82, x),
                (2.65, 1.21, -1.08, 1.28, x),
                (6.94, 1.14, -1.06, 1.03, x),
            ],
            {0: ALLOY, 2: PAINT, 6: PAINT, (0, 0): GOLD, (1, 4): GOLD},
        )
        k.grille(jet[1, 0], (0.14, 0.18, 0.86, 0.79), 9)
        k.box(BLACK, (x, -2.08, 0), (0.91, 0.135, 0.58))
        for i in range(-3, 4) if fine else (0,):
            k.box(STEEL, (x + i * 0.119, -2.16, 0), (0.036, 0.077, 0.53))
        tail = k.foil(
            s,
            [(0.5, 1.96, 6.5, 2.26, 0.21), (3.39, 5.44, 6.94, 3.28, 0.063)],
            {0: PAINT, 2: ALLOY, 5: GOLD},
            vertical=True,
        )
        for i in (1, 4):
            k.flash(tail[0, i], GOLD, [(0, 0.59), (1, 0.59), (1, 0.81), (0, 0.81)])
        x = s * 3.64
        k.shell(
            ALLOY,
            [
                (-1.93, 0.31, -1.14, -0.31, x),
                (-0.39, 0.64, -1.56, 0.48, x),
                (2.74, 0.59, -1.35, 0.45, x),
                (4.2, 0.23, -0.6, 0.2, x),
            ],
        )
        k.cannon_pod(x, -5.16, -0.91, 0.56, 6.62, GOLD)
        k.box(BLACK, (x, 1.21, 0.48), (0.58, 1.65, 0.06))
        if fine:
            for i in range(10):
                k.box(STEEL, (x, 0.48 + i * 0.16, 0.51), (0.52, 0.074, 0.05))
        k.drum(STEEL, (s * 8.43, 4.83, -0.5), 0.18, 3.18, "y")
        if fine:
            for station in (3.41, 3.65, 5.86, 6.21):
                k.ring(PAINT, (s * 8.43, station, -0.5), 0.205, 0.17, 0.089, "y", count=16)
            for station in (-4.94, -4.78, -4.08):
                k.ring(STEEL, (x, station, -0.91), 0.405, 0.36, 0.081, "y")
            k.drum(BLACK, (s * 4.21, 0.24, -0.69), 0.34, 0.18, "x")
            k.ring(PAINT, (s * 4.32, 0.24, -0.69), 0.28, 0.18, 0.11, "x")
        k.drum("Drive", (s * 8.43, 3.22, -0.5), 0.12, 0.08, "y")
    k.optics(0.36, -6.88, 0.398, 0.102, -1)
    k.optics(0.38, 6.71, -0.19, 0.13, 1)
    k.engines(ENGINE, 8)
    return k

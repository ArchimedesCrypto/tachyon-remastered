"""Void raider. A sawtooth trailing edge behind a continuous swept cutting edge."""

from .npc import ALLOY, BLACK, PAINT, RED, STEEL, Slipway, patina

ENGINE = (1.55, 0, 0.81, 3.1, 0.78)
TILING = {"Signal": 1 / ENGINE[3], STEEL: 0.28, PAINT: 0.45}


def dress(paints):
    patina(
        paints,
        912,
        ENGINE,
        (0.49, 0.48, 0.54),
        (0.43, 0.41, 0.46),
        "40293f",
        "821926",
        lens="ef4828",
        plume=("fff1bb", "ff9b3c", "df634d", "8d3bca", "401585"),
    )


def build(fine):
    k = Slipway(fine, 912, 1.02)
    deck = k.fuselage(
        [
            (-8, 0.13, -0.12, 0.06),
            (-5.3, 1.04, -0.4, 0.5),
            (-2.3, 1.64, -0.69, 0.79),
            (1.6, 2.14, -0.86, 1.21),
            (4.4, 1.71, -0.7, 0.86),
            (6.8, 0.5, -0.36, 0.38),
        ],
        {1: ALLOY, 7: ALLOY, 2: PAINT, 6: PAINT, 4: ALLOY, (3, 0): PAINT},
        0.36,
    )
    k.grille(deck[3, 0], (0.25, 0.15, 0.75, 0.87), 12)
    k.cockpit(
        [
            (-5.48, 0.22, 0.34, 0.49),
            (-3.1, 0.79, 0.51, 1.24),
            (-2.36, 0.74, 0.6, 1.28),
            (-0.5, 0.24, 0.84, 1.03),
        ],
        RED,
    )
    k.foil(
        1,
        [(-0.62, -1.4, 4.6, 0, 0.24), (-2.55, 3.7, 5.23, 0, 0.06)],
        {0: RED, 1: PAINT, 4: PAINT},
        vertical=True,
    )
    for s in (-1, 1):
        wing = k.foil(
            s,
            [
                (1.12, -4.6, 5.4, 0, 0.53),
                (3.25, -2.8, 6.1, 0.09, 0.49),
                (4.62, -1.54, 3.45, 0.26, 0.39),
                (6.7, 0.78, 6.5, 0, 0.29),
                (7.4, 1.53, 4.53, -0.19, 0.21),
                (10.78, 6.39, 7.32, -0.86, 0.073),
            ],
            {0: ALLOY, 2: BLACK, 3: PAINT, 5: ALLOY, (1, 1): PAINT, (4, 0): RED},
        )
        for j in (1, 2, 3, 4):
            k.flash(wing[j, 1], RED, [(0.02, 0.01), (0.16, 0.01), (0.045, 0.99), (0.02, 0.99)])
        for j in (1, 2):
            k.flash(wing[j, 1], PAINT, [(0.6, 0.01), (0.91, 0.01), (0.61, 0.99), (0.51, 0.99)])
        k.grille(wing[2, 1], (0.22, 0.14, 0.4, 0.76), 8)
        x = s * 1.55
        pod = k.fuselage(
            [
                (-1.6, 0.39, -0.3, 0.41, x),
                (2, 1.18, -0.91, 1.06, x),
                (5.8, 1.15, -0.96, 0.91, x),
                (6.64, 0.91, -0.75, 0.74, x),
            ],
            {1: PAINT, 7: PAINT, 4: ALLOY, (2, 0): RED},
            0.34,
        )
        k.grille(pod[1, 0], (0.28, 0.08, 0.72, 0.7), 11)
        # The gun sits between two forward-projecting armoured lips.
        x = s * 2.93
        k.cannon_pod(x, -3.72, -0.06, 0.39, 3.7, RED)
        for side in (-1, 1):
            q = x + side * 0.35
            k.shell(
                ALLOY,
                [
                    (-4.03, 0.045, -0.15, 0.01, q),
                    (-2.2, 0.19, -0.38, 0.41, q),
                    (0, 0.14, -0.27, 0.35, q),
                ],
            )
        k.box("Drive", (s * 10.28, 6.32, -0.681), (0.1, 0.15, 0.055))
    k.optics(0.56, -5.56, 0.425, 0.076, -1)
    k.optics(0.2, 6.76, -0.12, 0.092, 1)
    k.engines(ENGINE, 7.5)
    return k

"""Fringe Dart. Thin delta, deep underslung laser saddles and a single hot bell."""

from .capital import BLUE, DARK, GOLD, IRON, LIGHT
from .traffic import Slipway, finish

TILING = {IRON: 0.34, LIGHT: 0.36, BLUE: 0.43, GOLD: 0.39, "Signal": 0.25}


def dress(paints):
    # Reuse the chipped enamel for the red flashes, and stain the armour olive.
    finish(
        paints,
        709,
        (0, 0, 1.03, 4),
        {
            IRON: (0.72, 0.73, 0.67),
            LIGHT: (0.61, 0.59, 0.42),
            BLUE: (3.65, 0.25, 0.22),
            GOLD: (1.12, 1.13, 0.95),
        },
        "ff9229",
    )


def build(fine):
    k = Slipway(fine, 7)
    k.fuselage(
        "Longeron",
        [
            (-7.3, 0.092, -0.16, -0.033),
            (-4.83, 0.43, -0.36, 0.22),
            (-2.5, 0.81, -0.51, 0.47),
            (0.46, 1.09, -0.7, 0.72),
            (3.44, 1.48, -1.08, 1.14),
            (5.99, 1.24, -1.04, 1.08),
        ],
        LIGHT,
        IRON,
        DARK,
        0.84,
    )
    k.cockpit(
        [
            (-3.33, 0.28, 0.31, 0.49),
            (-1.02, 0.63, 0.51, 1.33),
            (0.19, 0.64, 0.57, 1.41),
            (1.28, 0.48, 0.72, 0.94),
        ]
    )
    k.motor(0, 7, 0, 1.03)
    k.group = "Knife tail"
    k.loft(
        IRON,
        [
            [(u, y, z) for u, y in ((-w, a), (w, a), (w, b), (-w, b))]
            for z, w, a, b in ((0.83, 0.21, 1.65, 5.58), (2.15, 0.1, 4.43, 6.11))
        ],
        0.032,
    )
    k.beam(BLUE, (0, 4.4, 2.15), (0, 6.12, 2.15), 0.23, 0.18, 0.03)
    k.box("Drive", (0, 6.04, 2.23), (0.14, 0.16, 0.09))
    for s in (-1, 1):
        k.wing(
            s,
            (0.49, -4.23, 5.42, -0.09, 0.27),
            (5.92, 4.13, 5.88, -0.42, 0.055),
            [
                (0.15, IRON),
                (0.49, LIGHT),
                (0.52, GOLD),
                (0.72, BLUE),
                (0.75, DARK),
                (0.94, IRON),
                (1, BLUE),
            ],
        )
        x = 1.72 * s
        k.fuselage(
            "Ventral laser pods",
            [
                (-2.96, 0.31, -1.14, -0.54, x),
                (-1.82, 0.49, -1.29, -0.22, x),
                (0.36, 0.57, -1.36, 0.33, x),
                (3.24, 0.49, -1.11, 0.42, x),
                (4.71, 0.23, -0.64, 0.15, x),
            ],
            IRON,
            BLUE,
            LIGHT,
            0.76,
        )
        k.laser(x, -5.2, -0.84, 0.25)
        k.group = "Recoil rails"
        k.beam(GOLD, (x, -2.05, -0.19), (x, 0.32, 0.38), 0.16, 0.075, 0.016)
        k.beam(IRON, (x, -2.3, -0.4), (s * 0.52, -3.61, -0.2), 0.23, 0.24, 0.04)
        k.box("Pearl", (s * 5.74, 4.97, -0.29), (0.11, 1.36, 0.08), 0.018)
        k.box("Drive", (s * 5.74, 4.27, -0.29), (0.11, 0.13, 0.08))
        if fine:
            for i in range(9):
                k.box(
                    DARK, (x, 1.15 + i * 0.178, 0.393 + 0.0056 * i), (0.58, 0.09, 0.048)
                )
            for i in range(3):
                k.beam(
                    GOLD,
                    (s * (3.54 + i * 0.17), 2.1 + i * 0.24, -0.097 - i * 0.017),
                    (s * (3.54 + i * 0.17), 3.53 + i * 0.24, -0.097 - i * 0.017),
                    0.096,
                    0.036,
                )
            k.group = "Wing registration"
            k.digits("07", (s * 2.65, 3.63, 0), 0.58)
    # Lay the stencil on the anhedral wing, allowing for the raised plates.
    if fine:
        body = k.bodies["Wing registration", "Pearl", 0]
        body.points = [
            (x, y, z + 0.213 - (abs(x) - 0.49) * 0.545 / 5.43)
            for x, y, z in body.points
        ]
    return k

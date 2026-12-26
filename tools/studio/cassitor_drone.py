"""Cassitor drone study. Three folding radiator swords around an optical core."""

from math import cos, sin, tau

from . import capital
from .campaign import Ship, BLUE, DARK, PALE, STEEL, lamp

TILING = {"Signal": 1 / 4}


def dress(paints):
    capital.dress_hull(
        paints,
        318,
        0,
        0,
        0.88,
        4,
        bora=False,
        tint={PALE: (0.66, 0.7, 0.75), STEEL: (0.58, 0.64, 0.7), BLUE: (0.53, 0.28, 0.29)},
        plume=("fff0ae", "ffae38", "fa4911", "de1105", "730101"),
    )
    lamp(paints, "ff0a03", 6)


def build(fine):
    k = Ship(fine, 318)
    k.accent = BLUE
    k.armour(
        [
            (-3, 1.01, -0.92, 0.92),
            (-1.66, 1.68, -1.32, 1.32),
            (0.87, 1.85, -1.44, 1.44),
            (3.5, 1.37, -1.13, 1.13),
            (4.79, 1.04, -0.89, 0.89),
        ],
        BLUE,
        shoulder=STEEL,
        side=DARK,
        pitch=0.76,
    )
    k.burner(0, 6, 0, 0.88)
    # Nested aperture, red annulus and hot focal spot behind a stepped brow.
    k.lathe(
        STEEL,
        (0, -3, 0),
        "y",
        [(0.61, 1.21), (-0.21, 1.09), (-0.55, 0.86), (-0.55, 0.77), (0.16, 0.79)],
        40,
    )
    k.drum(DARK, (0, -3.38, 0), 0.81, 0.13, "y", count=48)
    k.ring("Drive", (0, -3.51, 0), 0.755, 0.644, 0.087, "y", count=48)
    k.drum("Glass", (0, -3.51, 0), 0.608, 0.12, "y", count=48)
    k.lathe("Signal", (0, -3.6, 0), "y", [(0.08, 0.42), (-0.06, 0.34), (-0.15, 0.18)], 48, loop=False)
    if fine:
        for i in range(16):
            a = i * tau / 16
            k.beam(
                DARK,
                (1.12 * cos(a), -3.2, 1.12 * sin(a)),
                (0.88 * cos(a), -3.56, 0.88 * sin(a)),
                0.079,
                0.078,
            )
    for s in (-1, 1):
        x = s * 1.61
        k.armour(
            [
                (-3.82, 0.16, -0.47, -0.03, x),
                (-2.31, 0.47, -0.73, 0.27, x),
                (0.37, 0.69, -0.84, 0.67, x),
                (2.85, 0.45, -0.46, 0.42, x),
            ],
            STEEL,
            deck=BLUE,
            side=PALE,
        )
        k.barrel(x, -0.26, -6.8, -3.11, 0.136)
        k.ring("Drive", (x, -5.83, -0.26), 0.144, 0.1, 0.29, "y")
        k.drum("Glass", (x, 2.89, 0), 0.31, 0.16, "y")
        k.drum("Drive", (x, 2.99, 0), 0.18, 0.06, "y")
        k.beam("Pearl", (x, -4.35, -0.32), (x, -1.37, -0.76), 0.166, 0.11)
    for i in range(3):
        a = tau * i / 3

        def frame(u, r, z):
            return (r * sin(a) + z * cos(a), u, r * cos(a) - z * sin(a))

        # Forward hooks wrap around recessed black radiator cassettes.
        k.armour(
            [
                (1, 2.44, -0.48, 0.48, 1.12),
                (2.44, 2.69, -0.39, 0.39, 0.99),
                (4.39, 1.54, -0.26, 0.26, 0.07),
                (6.42, 0.66, -0.155, 0.155, -1.46),
                (7.19, 0.083, -0.045, 0.045, -2.92),
            ],
            BLUE,
            shoulder=PALE,
            side=STEEL,
            transform=frame,
            pitch=0.84,
        )
        for s in (-1, 1):

            def skin(r, t, h):
                return frame(
                    0.99 - 0.472 * (r - 2.44) + t * (2.69 - 0.59 * (r - 2.44)),
                    r,
                    s * (0.39 - 0.066 * (r - 2.44) + h),
                )

            k.loft(
                DARK,
                [
                    [
                        skin(r, t, h)
                        for t, h in ((-0.55, -0.14), (0.66, -0.14), (0.66, 0.06), (-0.55, 0.06))
                    ]
                    for r in (2.52, 4.24)
                ],
            )
            for j in range(13 if fine else 4):
                f = j / (13 if fine else 4)
                k.beam(
                    STEEL,
                    skin(2.55, -0.5 + f * 1.17, 0.08),
                    skin(4.23, -0.5 + f * 1.17, 0.08),
                    0.086,
                    0.078,
                )
            k.beam("Drive", skin(2.55, -0.55, 0.06), skin(4.23, -0.55, 0.06), 0.06, 0.045)
            k.beam("Pearl", frame(3.36, 1.38, 0.53 * s), frame(3.18, 2.78, 0.31 * s), 0.15, 0.15)
        k.beam(STEEL, frame(3.82, 0.84, 0), frame(4.83, 3.72, 0), 0.32, 0.33)
        k.beam(STEEL, frame(4.83, 3.72, 0), frame(0.14, 5.24, 0), 0.21, 0.19)
        # Pivot blocks bridge both spars at the outboard knuckle.
        k.loft(
            STEEL,
            [
                [
                    frame(y, r, z)
                    for y, r in ((4.32, 3.52), (4.85, 3.36), (5.12, 3.76), (4.82, 4.09), (4.36, 4.05))
                ]
                for z in (-0.25, 0.25)
            ],
        )
        if fine:
            for side in (-1, 1):
                for mat, radius, depth in ((DARK, 0.26, 0.32), (PALE, 0.17, 0.36), (BLUE, 0.092, 0.38)):
                    k.loft(
                        mat,
                        [
                            [
                                frame(
                                    4.71 + radius * cos(t * tau / 12),
                                    3.76 + radius * sin(t * tau / 12),
                                    side * z,
                                )
                                for t in range(12)
                            ]
                            for z in (0.22, depth)
                        ],
                    )
            k.beam(DARK, frame(4.23, 3.47, 0), frame(0.58, 4.67, 0), 0.13, 0.14)
    return k

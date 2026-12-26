"""Bora Dagger study. A narrow armoured dart with dropped, clipped outriggers."""

from . import bora, capital
from .campaign import Ship, DARK, GOLD, RED, STEEL, lamp

TILING = {"Signal": 1 / 4}


def dress(paints):
    bora.weather(paints, seed=531, steel="73716d", oxide="713518", ochre="d78d1c", flame=(0, 0, 0.24))
    capital.export_channels(paints)
    lamp(paints, "ff4814", 3)


def build(fine):
    k = Ship(fine, 531)
    k.accent = RED
    k.armour(
        [
            (-7, 0.14, -0.32, -0.16),
            (-4.2, 0.67, -0.52, 0.18),
            (-1, 1.17, -0.8, 0.72),
            (1, 1.36, -1.04, 0.94),
            (4.4, 1.52, -1.16, 1.18),
            (5.64, 1.22, -1, 1),
        ],
        shoulder=GOLD,
        side=RED,
        pitch=0.76,
    )
    k.cockpit(
        [
            (-3.04, 0.32, 0.29, 0.43),
            (-1.32, 0.64, 0.64, 1.51),
            (-0.35, 0.65, 0.69, 1.58),
            (0.48, 0.51, 0.78, 1.39),
        ],
        STEEL,
    )
    k.burner(0, 7, 0, 0.96)
    for s in (-1, 1):
        k.armour(
            [(1, 2.8, -0.54, 0.44, 1.28), (2.5, 2.1, -0.6, 0.19, 1.93), (5.3, 0.73, -1.19, -0.83, 3.9)],
            shoulder=GOLD,
            side=RED,
            transform=lambda u, v, z: (s * v, u, z),
            pitch=0.72,
        )
        k.armour(
            [
                (-2.08, 0.15, -0.41, -0.08, 1.04),
                (0.21, 0.43, -0.63, 0.43, 1.47),
                (3.79, 0.51, -0.71, 0.53, 1.81),
                (5.21, 0.32, -0.5, 0.22, 1.84),
            ],
            RED,
            deck=STEEL,
            side=GOLD,
            transform=lambda u, v, z: (s * u, v, z),
        )
        k.barrel(0.51 * s, -0.31, -6.44, -3.06, 0.097)
        k.shell(RED, [(-4.62, 0.14, -0.53, -0.12, s * 0.51), (-2.25, 0.32, -0.69, -0.03, s * 0.62)])
        k.drum("Signal", (s * 0.51, -6.41, -0.31), 0.048, 0.021, "y")
        # Yellow bands wrap over the taper of the wing.
        for x, w in ((3, 0.52), (3.79, 0.17), (4.68, 0.36)):
            k.loft(
                GOLD,
                [
                    [
                        (
                            s * u,
                            1.93 + 0.704 * (u - 2.5) + t * (1.43 - 0.35 * (u - 2.5)),
                            0.23 - 0.364 * (u - 2.5) + dz,
                        )
                        for t, dz in ((-1, -0.155), (1, -0.155), (1, 0), (-1, 0))
                    ]
                    for u in (x, x + w)
                ],
            )
        k.drum("Drive", (s * 5.31, 3.78, -0.99), 0.079, 0.15, "x")
        k.drum("Drive", (s * 1.55, 0.015, 0.397), 0.076, 0.08)
        k.shell(
            RED,
            [
                (0.04, 0.29, -0.04, 0.54, s * 1.56),
                (2.47, 0.39, -0.08, 0.62, s * 1.73),
                (3.81, 0.37, -0.1, 0.62, s * 1.79),
                (4.4, 0.22, -0.16, 0.29, s * 1.81),
            ],
        )
        k.grille(s * 1.77, 3.13, 0.633, 0.56, 1.08, 9)
        k.drum(DARK, (s * 1.84, 5.23, -0.14), 0.245, 0.12, "y")
        k.drum("Drive", (s * 1.84, 5.31, -0.14), 0.145, 0.06, "y")
        if fine:
            for i in range(5):
                k.box(DARK, (s * 1.65, 1.35 + i * 0.25, 0.626), (0.47, 0.094, 0.09), yaw=0.32 * s)
            k.beam(STEEL, (s * 1.96, 3.8, 0.05), (s * 1.46, 5.76, 0.28), 0.15, 0.17)
            for i in range(3):
                k.beam(
                    STEEL,
                    (s * (1.24 + i * 0.16), 0.28, 0.4),
                    (s * (1.3 + i * 0.16), 0.83, 0.57),
                    0.085,
                    0.09,
                )
    k.armour([(1.36, 0.32, 0.68, 1.08), (3, 0.35, 0.86, 1.59), (5.86, 0.16, 0.96, 1.37)], RED, deck=GOLD)
    return k

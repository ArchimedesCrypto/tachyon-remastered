"""Baronial Hajod study. Twin armoured booms and double-swept heraldic blades."""

from . import bora, capital
from .campaign import Ship, DARK, GOLD, RED, STEEL, lamp

TILING = {"Signal": 1 / 7}


def dress(paints):
    bora.weather(
        paints,
        seed=227,
        steel="5e6065",
        oxide="581e20",
        ochre="b27839",
        flame=(0.5, 0, 1.07 / 7),
        wear=0.46,
    )
    capital.export_channels(paints)
    lamp(paints, "ffad48", 3.6)


def build(fine):
    k = Ship(fine, 227)
    k.accent = RED
    k.armour(
        [
            (-7, 0.26, -0.38, -0.12),
            (-4.6, 0.84, -0.62, 0.47),
            (-1.7, 1.36, -0.96, 1),
            (0.72, 1.75, -1.07, 1.14),
            (3.4, 1.53, -0.88, 1.12),
            (5.5, 0.45, -0.28, 0.39),
        ],
        RED,
        deck=STEEL,
        side=GOLD,
        pitch=0.85,
    )
    k.cockpit(
        [
            (-4.15, 0.42, 0.46, 0.63),
            (-2.2, 0.79, 0.9, 1.86),
            (-1.06, 0.86, 0.96, 2.06),
            (-0.34, 0.68, 1.03, 1.87),
        ],
        GOLD,
    )
    k.grille(0, 2.3, 1.153, 1.33, 1.8, 11)
    for s in (-1, 1):
        # Roots flare forwards to brace the outboard guns.
        k.armour(
            [
                (0.9, 3.42, -0.54, 0.66, 0.26),
                (3.49, 4.27, -0.71, 0.61, 0.39),
                (5.4, 2.63, -0.48, 0.32, 1.26),
                (9.6, 1.07, 0.18, 0.58, 5.56),
                (10.6, 0.16, 0.37, 0.51, 7.25),
            ],
            RED,
            shoulder=GOLD,
            side=STEEL,
            transform=lambda u, v, z: (s * v, u, z),
            pitch=0.88,
        )
        # A pair of tapered gold charges and a dark border across each blade.
        for x, w, mat in ((5.61, 0.19, DARK), (5.85, 0.57, GOLD), (6.61, 0.15, GOLD)):
            k.loft(
                mat,
                [
                    [
                        (
                            s * u,
                            1.26 + 1.024 * (u - 5.4) + t * (2.52 - 0.37 * (u - 5.4)),
                            0.36 + 0.062 * (u - 5.4) + dz,
                        )
                        for t, dz in ((-1, -0.21), (1, -0.21), (1, 0), (-1, 0))
                    ]
                    for u in (x, x + w)
                ],
            )
        x = s * 3.5
        k.armour(
            [
                (-6.61, 0.23, -0.41, -0.02, x),
                (-3.36, 0.72, -0.79, 0.57, x),
                (0.74, 1.09, -1.14, 1.06, x),
                (4.77, 1.37, -1.26, 1.36, x),
                (7.02, 1.21, -1.14, 1.18, x),
            ],
            STEEL,
            shoulder=RED,
            side=GOLD,
            pitch=0.86,
        )
        k.armour(
            [
                (-5.78, 0.28, -0.58, -0.22, x),
                (-3.33, 0.54, -1.18, -0.4, x),
                (-0.9, 0.47, -1.28, -0.58, x),
            ],
            RED,
            shoulder=GOLD,
        )
        k.barrel(x, -0.82, -8.54, -3.47, 0.166)
        k.drum("Signal", (x, -8.51, -0.82), 0.092, 0.02, "y")
        k.burner(x, 8.5, 0, 1.07)
        k.armour(
            [
                (1.76, 0.45, 0.86, 1.19, x),
                (4.96, 0.43, 1.08, 1.95, x),
                (7.18, 0.24, 0.87, 2.81, x + s * 0.48),
                (7.77, 0.09, 1.84, 2.89, x + s * 0.59),
            ],
            RED,
            deck=GOLD,
            side=STEEL,
            cut=0.16,
        )
        k.shell(DARK, [(0.51, 0.69, 0.73, 1.195, x), (2.02, 0.69, 0.84, 1.195, x)])
        k.grille(x, 1.28, 1.21, 0.97, 1.11, 8)
        k.drum("Drive", (x, -6.64, -0.22), 0.116, 0.08, "y")
        k.drum("Drive", (x + s * 0.56, 7.8, 2.63), 0.069, 0.13, "y")
        # Ribbed intakes in the saddle between cockpit and booms.
        k.shell(DARK, [(-2.61, 0.46, -0.3, 0.56, s * 1.93), (0.75, 0.67, -0.42, 0.83, s * 1.93)])
        for i in range(8 if fine else 3):
            y = -2.5 + i * 0.36
            k.box(STEEL, (s * 1.93, y, 0.58 + 0.08 * (y + 2.5)), (0.98, 0.137, 0.099), yaw=s * 0.13)
        if fine:
            for j in range(3):
                k.beam(
                    GOLD,
                    (x + s * 0.48, -1.27 + j * 0.28, 0.83 + j * 0.034),
                    (x - s * 0.48, -0.92 + j * 0.28, 0.88 + j * 0.034),
                    0.12,
                    0.076,
                )
            for j in range(5):
                k.beam(
                    STEEL,
                    (s * (4.61 + j * 0.14), 0.8 + j * 0.11, 0.48),
                    (s * (4.64 + j * 0.14), 2.3 + j * 0.11, 0.41),
                    0.071,
                    0.084,
                )
    return k

"""Bora ore harvester. Curved rakes fold under the shovel between the two side rails."""

from math import cos, sin

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE, Dock, dress_hull

TILING = {IRON: 0.105, LIGHT: 0.117, GOLD: 0.094, OXIDE: 0.087, "Signal": 1 / 32}


def dress(paints):
    dress_hull(paints, 921, 0, 0, 3.35, 32)


def rake(k, s, y):
    k.group = "Grapple rams"
    k.drum(DARK, (s * 7.9, y, -3.6), 1.32, 3.4, "x")
    k.drum(GOLD, (s * 9.48, y, -3.6), 1.07, 0.61, "x")
    k.drum(IRON, (s * 9.8, y, -3.6), 0.64, 0.4, "x")

    # Sweep a tapered rectangular tooth around the pivot, curling inward at the tip.
    def section(t, extra=0):
        a = 1.29 * t
        w = 1.37 - 0.92 * t * t + extra
        h = 0.74 - 0.58 * t * t + extra
        return [
            (
                s * (1.15 + (7.1 + i * h) * cos(a)),
                y - 3.15 * t + j * w,
                -3.45 - (8.85 + i * h) * sin(a),
            )
            for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))
        ]

    n = 16 if k.fine else 5
    k.loft(LIGHT, [section(i / n) for i in range(n + 1)], 0.065)
    if k.fine:
        for i in range(9):
            t = 0.08 + i * 0.098
            k.loft(
                GOLD if i in (0, 1, 7) else OXIDE,
                [section(t, 0.12), section(t + 0.042, 0.12)],
                0.035,
            )
        k.beam(LIGHT, (s * 9.5, y, -4), (s * 8.1, y - 1.2, -7.5), 0.36, 0.36, 0.06)
        k.beam(DARK, (s * 9.5, y, -4), (s * 8.8, y - 0.6, -5.8), 0.55, 0.55, 0.08)


def intake(k, s):
    k.hull(
        "Outboard feed",
        [
            (1, 8, 16.8, -3.9, 3.45),
            (5, 7, 17.4, -4.5, 4.25),
            (16, 7, 17, -4.2, 3.55),
            (23, 6, 14, -2.8, 2.5),
        ],
        GOLD,
        s=s,
        cut=0.17,
        side=OXIDE,
        pitch=3,
    )
    k.group = "Scoop coaming"

    # Recess the grille behind a hollow, chamfered lip.
    def rim(y, w, h):
        return [
            (s * (12.6 + x * w), y, z * h - 0.2)
            for x, z in (
                (-0.8, 1),
                (0.8, 1),
                (1, 0.78),
                (1, -0.78),
                (0.8, -1),
                (-0.8, -1),
                (-1, -0.78),
                (-1, 0.78),
            )
        ]

    k.loft(
        GOLD,
        [rim(2, 4.45, 3.94), rim(-2.4, 4.26, 3.65), rim(-2.4, 3.61, 3), rim(1.8, 3.5, 2.91)],
        0.12,
        loop=True,
    )
    k.box(DARK, (s * 12.6, 0.52, -0.2), (7.5, 0.55, 6.1), 0.22)
    for j in range(5):
        k.box(IRON, (s * 12.6, -0.9, -2.35 + j * 1.07), (7.15, 2.4, 0.39), 0.11)
    k.box(DARK, (s * 17.22, 10, -0.22), (0.65, 10.1, 4.8), 0.28)
    for j in range(4):
        k.box(IRON, (s * 17.57, 10, -1.79 + j * 1.02), (0.24, 9.85, 0.36), 0.065)
    for y in (5, 10, 15):
        k.box(GOLD, (s * 17.65, y, -0.22), (0.4, 0.56, 5.19), 0.085)
    if k.fine:
        k.box(IRON, (s * 12.6, -0.63, -0.2), (0.21, 1.89, 5.83))
        for j in range(7):
            k.box(DARK, (s * 17.13, 6 + j * 1.31, 2.87), (0.8, 0.59, 0.97), 0.045)
        for z in (-3.51, 3.11):
            for i in range(7):
                k.drum(IRON, (s * (9.65 + i * 0.97), -2.44, z), 0.11, 0.14, "y", count=8)


def build(fine):
    k = Dock(fine, 921, heavy=True)
    k.hull(
        "Ore hold",
        [
            (-38, -8.6, 8.6, -2.65, -1.1),
            (-29, -10.3, 10.3, -3.3, 2.9),
            (-18, -10.5, 10.5, -3.75, 5.2),
            (-7, -10.2, 10.2, -4.9, 6.15),
            (7, -9.8, 9.8, -5.8, 6.25),
            (18, -8.2, 8.2, -5.2, 4.5),
            (30, -6.7, 6.7, -4.4, 4.7),
            (35, -5.1, 5.1, -4.2, 4.2),
        ],
        IRON,
        cut=0.32,
        side=OXIDE,
        pitch=3.25,
    )
    k.hull(
        "Shovel",
        [
            (-39, -9, 9, -2.9, -1.55),
            (-33, -10.6, 10.6, -3.24, 1.31),
            (-29, -10.7, 10.7, -3.49, 2.93),
        ],
        GOLD,
        cut=0.23,
        pitch=3,
    )
    k.shell(
        OXIDE, [(-39.12, 4.35, -2.91, -1.49), (-31, 5.41, -2.7, 2.53), (-23, 5.5, -1, 4.42)], 0.12
    )
    k.hull(
        "Raised spine",
        [
            (-30, -3.8, 3.8, 1.3, 3.02),
            (-21, -5.1, 5.1, 3, 5.98),
            (-10, -5.6, 5.6, 4, 7.1),
            (4, -5, 5, 4, 7.14),
            (16, -4, 4, 3.4, 5.1),
        ],
        OXIDE,
        deck=IRON,
        pitch=2.9,
    )
    k.shell(OXIDE, [(-22.45, 3.55, 4.69, 6.23), (-19, 4.27, 5, 6.53), (-16, 4.14, 5, 6.57)], 0.085)
    k.windows(0, -22.46, 5.69, 6.02, 0.69)
    k.hull(
        "Separator",
        [
            (-9, -6.4, 6.4, -4.8, -2),
            (4, -7.7, 7.7, -7.4, -2.8),
            (16, -6.7, 6.7, -7.2, -3),
            (25, -4.9, 4.9, -5.1, -2),
        ],
        OXIDE,
        side=IRON,
    )
    k.hull(
        "Rudder",
        [
            (22, -1.4, 1.4, 4, 5.2),
            (29, -1, 1, 3.8, 10.8),
            (31, -0.83, 0.83, 4, 11),
            (32, -0.88, 0.88, 4, 5.8),
        ],
        OXIDE,
        deck=GOLD,
        cut=0.13,
    )
    k.motor(0, 39, 0, 3.35)
    for s in (-1, 1):
        k.hull(
            "Shovel rail",
            [
                (-34, 8, 10.71, -3, 0.6),
                (-26, 8.3, 10.91, -3.6, 1.48),
                (-9, 8.1, 10.71, -3.9, 2.3),
                (-2, 8, 10.4, -3.6, 1.9),
            ],
            OXIDE,
            s=s,
            deck=GOLD,
            cut=0.19,
        )
        k.hull(
            "Crest",
            [
                (-6, 2.8, 4.25, 6.6, 7.4),
                (-0.5, 2.65, 4.4, 6.3, 9.75),
                (1.3, 2.7, 4.5, 6.1, 9.78),
                (4.7, 2.8, 4.5, 6, 7.19),
            ],
            IRON,
            s=s,
            deck=GOLD,
            side=OXIDE,
        )
        for y in (-20, -14.75, -9.5):
            rake(k, s, y)
        intake(k, s)
        k.hull(
            "Manifold guard",
            [
                (16, 5, 9, -3.7, 3.51),
                (23, 4, 9, -4.1, 3.94),
                (32, 3.8, 7.5, -3.56, 3.8),
                (35, 3, 6, -2.7, 2.8),
            ],
            OXIDE,
            s=s,
            deck=GOLD,
        )
        k.group = "Return manifold"
        for i in range(3):
            x = s * (3.4 + 1.85 * i)
            y = 13 - i * 1.54
            k.lathe(
                LIGHT if i == 1 else IRON,
                (x, y, 4.77),
                "y",
                [(-2, 0.51), (0, 1.06), (7, 1.06), (8, 0.83), (13, 0.83), (14, 0.44)],
                24,
                loop=False,
            )
            for a in (1, 6.4, 9.2):
                k.drum(OXIDE, (x, y + a, 4.77), 1.21, 0.45, "y")
            if fine:
                for j in range(7):
                    k.drum(DARK, (x, y + 1.73 + j * 0.62, 4.77), 1.09, 0.17, "y", count=16)
                k.beam(IRON, (x, y + 13, 4.89), (x * 0.74, y + 16, 3.89), 1.08, 1.1, 0.25)
        if fine:
            k.group = "Sill plates"
            for y in (-31, -28, -25):
                k.beam(IRON, (s * 5.1, y, -2.9), (s * 4.15, y + 1.2, -6.42), 0.57, 0.62, 0.07)
                k.beam(OXIDE, (s * 5.1, y, -2.88), (s * 4.66, y + 0.55, -4.63), 0.89, 0.93, 0.09)
            for i in range(10):
                y = 18 + i * 1.17
                k.box(IRON, (s * (9.06 - max(0, y - 23) / 6), y, -0.38), (0.47, 0.64, 3.27), 0.075)
            for i in range(6):
                y = -26 + i * 3
                k.box(IRON, (s * 10.84, y, -2.21), (0.58, 2.79, 1.5), 0.1)
                for dy in (-0.97, 0.97):
                    k.drum(DARK, (s * 11.14, y + dy, -2.25), 0.16, 0.11, "x", count=10)
            # Seat the diagonal markings on one continuous rub rail above the pivots.
            k.box(OXIDE, (s * 10.86, -16.6, -0.23), (0.61, 19.9, 2.31), 0.12)
            for i in range(14):
                y = -26.15 + i * 1.38
                k.panel(
                    GOLD if i % 2 else DARK,
                    [
                        (s * 11.15, y + u, z)
                        for u, z in ((0, -1.2), (0.72, -1.2), (1.37, 0.73), (0.65, 0.73))
                    ],
                    (s, 0, 0),
                    0.07,
                    0.015,
                )
            for i in range(7):
                k.box(IRON, (s * 6.8, 1 + i * 2.55, -6.12), (1.3, 0.62, 1.75), 0.12)
            for i in range(9):
                k.box(DARK, (s * 2, -17 + i * 1.07, 6.61 + i * 0.09), (2.98, 0.48, 0.34), 0.045)
    return k

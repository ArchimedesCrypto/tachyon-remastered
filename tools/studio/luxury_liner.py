"""Sol passenger liner with terraced sun decks, a promenade sail and three cruise drives."""

from .capital import BLUE, DARK, GOLD, IRON, LIGHT
from .traffic import Slipway, finish

TILING = {IRON: 0.098, LIGHT: 0.084, BLUE: 0.089, GOLD: 0.11, "Signal": 1 / 12}


def dress(paints):
    finish(
        paints,
        1309,
        (0, 0, 4.35, 12, 0.74),
        {
            LIGHT: (1.23, 1.21, 1.19),
            IRON: 1.02,
            BLUE: (0.64, 0.42, 0.66),
            GOLD: (1.21, 1.37, 1.04),
        },
        "ffbf71",
        ("fff7df", "d6e6ff", "84abff", "4869c3", "f99646"),
    )


def terrace(k, index, z, stations):
    """A continuous dark window ribbon below each cantilevered white roof."""
    k.group = f"Gallery {index}"

    def strip(mat, extra, low, high, bevel=0):
        k.loft(
            mat,
            [
                [
                    (s * (w + extra), y, z + h)
                    for s, h in ((-1, low), (1, low), (1, high), (-1, high))
                ]
                for y, w in stations
            ],
            bevel,
        )

    strip(DARK, 0, 0, 2.32)
    strip(LIGHT, 0.52, 2.21, 3.12, 0.16)
    strip(GOLD, 0.62, 2.18, 2.37)
    strip(BLUE, 0.31, -0.12, 0.41, 0.08)
    y, w = stations[0]
    k.windows(0, y - 0.1, z + 1.26, w * 1.96, 1.59)
    for s in (-1, 1):
        for (a, u), (b, v) in zip(stations, stations[1:]):

            def pane(mat, left, right, bottom, top, depth):
                k.panel(
                    mat,
                    [
                        (s * (u + (v - u) * t), a + (b - a) * t, z + h)
                        for t, h in (
                            (left, bottom),
                            (right, bottom),
                            (right, top),
                            (left, top),
                        )
                    ],
                    (s, 0, 0),
                    depth,
                )

            pane("Glass", 0.006, 0.994, 0.45, 2.14, 0.06)
            n = max(1, round((b - a) / (2.44 if k.fine else 9)))
            for i in range(n):
                h = k.rng.uniform(0.73, 1.14) if k.fine else 0.92
                pane("Drive", (i + 0.1) / n, (i + 0.9) / n, 0.78, 0.78 + h, 0.12)
                if k.fine:
                    pane(LIGHT, (i + 0.94) / n, (i + 0.99) / n, 0.36, 2.25, 0.23)
                    if i % 5 == 2:
                        pane(BLUE, (i + 0.12) / n, (i + 0.88) / n, 0.79, 1.67, 0.16)
            if k.fine:
                k.beam(
                    "Pearl",
                    (s * (u + 0.39), a, z + 3.27),
                    (s * (v + 0.39), b, z + 3.27),
                    0.18,
                    0.46,
                    0.045,
                )


def build(fine):
    k = Slipway(fine, 13)
    k.fuselage(
        "Ocean hull",
        [
            (-74, 2.1, -0.97, 1.47),
            (-67, 6.3, -3.74, 4.3),
            (-42, 13.44, -7.02, 4.3),
            (-8, 17.43, -9.55, 4.3),
            (34, 18.44, -9.71, 4.3),
            (58, 16.53, -7.27, 4.3),
            (68, 14.82, -4.88, 3.68),
        ],
        LIGHT,
        LIGHT,
        BLUE,
        5.45,
        0.23,
    )
    terrace(
        k,
        1,
        4.31,
        [(-65, 4.15), (-43, 10.47), (-7, 14.36), (32, 15.39), (53, 12.32), (59, 7.35)],
    )
    terrace(
        k,
        2,
        7.43,
        [(-53, 4.22), (-38, 8.74), (-9, 11.93), (28, 12.44), (46, 9.64), (50, 6.66)],
    )
    terrace(k, 3, 10.55, [(-35, 3.67), (-20, 7.81), (3, 9.42), (28, 9.51), (39, 6.02)])
    k.group = "Promenade roof"
    for s in (-1, 1):
        k.beam(GOLD, (s * 1.5, -32, 13.69), (s * 3.41, -16, 13.69), 0.29, 0.2, 0.04)
        k.beam(GOLD, (s * 3.41, -16, 13.69), (s * 4.3, -6, 13.69), 0.29, 0.2, 0.04)
        if fine:
            for y, w in ((-47, 4.2), (-30, 4.9), (33, 5.13)):
                z = 10.61 if y == -47 else 13.72
                for j in range(4):
                    k.box(IRON, (s * w, y + j * 1.25, z), (0.96, 0.86, 0.21), 0.07)
                    k.box(
                        "Pearl",
                        (s * w, y + j * 1.25, z + 0.14),
                        (0.71, 0.64, 0.17),
                        0.06,
                    )
    k.drum(BLUE, (0, -26, 13.81), 2.36, 0.45, count=36)
    k.ring(GOLD, (0, -26, 14.07), 2.23, 1.96, 0.17, count=36)
    k.drum("Glass", (0, -26, 14.13), 1.84, 0.31, count=36)
    k.group = "Sky lounge"
    k.shell(
        BLUE,
        [
            (-21, 1.11, 13.42, 13.97),
            (-6, 4.1, 13.42, 15.16),
            (24, 4.48, 13.42, 15.16),
            (34, 1.26, 13.42, 13.91),
        ],
        0.24,
    )
    k.loft(
        LIGHT,
        [
            [(s * w, y, z) for s, y in ((-1, a), (1, a), (1, b), (-1, b))]
            for a, b, z, w in (
                (-4, 31, 14.59, 2.79),
                (17, 33, 19, 1.89),
                (28, 35, 24, 1.06),
            )
        ],
        0.43,
    )
    k.beam(GOLD, (0, 28, 24), (0, 35, 24), 2.14, 0.5, 0.13)
    for s in (-1, 1):
        k.group = "Promenade terraces"
        for j in range(3):
            k.beam(
                BLUE,
                (s * 2.68, 10 + 3 * j, 15.01),
                (s * 1.15, 29 + 2 * j, 23.71),
                0.4,
                1.29,
                0.11,
            )
        k.beam(GOLD, (s * 6.22, -67, 1.99), (s * 13.54, -42, 1.58), 0.54, 0.54, 0.09)
        k.beam(GOLD, (s * 13.54, -42, 1.58), (s * 17.56, -8, 1.06), 0.54, 0.54, 0.09)
        k.beam(GOLD, (s * 17.56, -8, 1.06), (s * 18.53, 34, 1.06), 0.54, 0.54, 0.09)
        k.fuselage(
            "Cruise sponsons",
            [
                (2, 1.31, -5.1, -2, 16 * s),
                (30, 4.39, -6.8, 1.28, 17 * s),
                (53, 4.66, -6.13, 2.6, 16.35 * s),
                (66, 5.69, -4.68, 4.49, 12 * s),
            ],
            LIGHT,
            BLUE,
            IRON,
            4.54,
        )
        if fine:
            for j in range(6):
                k.box(LIGHT, (s * 6.15, -8 + 5.96 * j, 13.79), (3.58, 5.59, 0.38), 0.14)
                k.box(BLUE, (s * 6.15, -8 + 5.96 * j, 14.04), (2.86, 4.21, 0.17), 0.07)
                k.box(
                    "Glass", (s * 6.15, -8 + 5.96 * j, 14.18), (2.4, 3.81, 0.21), 0.09
                )
            for j in range(10):
                k.box(
                    IRON,
                    (s * 16.52, 34 + 1.91 * j, 1.72 + 0.11 * j),
                    (4.85, 0.79, 0.58),
                    0.14,
                )
    k.group = "Bridge visor"
    k.shell(
        BLUE,
        [(-69.2, 3.52, 2.43, 4.64), (-66.5, 5.11, 3.3, 5.62), (-63, 4.46, 3.62, 5.4)],
        0.15,
    )
    k.windows(0, -69.31, 4.21, 6.85, 1.27)
    k.box(LIGHT, (0, -69.24, 4.98), (7.33, 1.13, 0.39), 0.13)
    if fine:
        k.group = "Lower cabin ports"
        for s in (-1, 1):
            for start, end, w0, w1, n in (
                (-65, -42, 6.87, 13.44, 10),
                (-42, -8, 13.44, 17.43, 16),
                (-8, 18, 17.43, 18.06, 12),
            ):
                for i in range(n):
                    t = (i + 0.5) / n
                    x, y = w0 + (w1 - w0) * t, start + (end - start) * t
                    k.drum(DARK, (s * (x + 0.1), y, -0.86), 0.43, 0.38, "x", count=12)
                    k.drum(
                        "Drive" if i % 4 else "Glass",
                        (s * (x + 0.3), y, -0.86),
                        0.276,
                        0.1,
                        "x",
                        count=12,
                    )
    for x in (-12, 0, 12):
        k.shell(
            BLUE,
            [
                (56, 5.88, -5.1, 4.33, x),
                (64, 6.07, -4.65, 4.75, x),
                (69.4, 5.48, -4.26, 4.26, x),
            ],
            0.32,
        )
        k.motor(x, 74, 0, 4.35, 0.74)
        k.vent((x, 63.6, 4.79), 5.89, 4.2, 8)
    return k

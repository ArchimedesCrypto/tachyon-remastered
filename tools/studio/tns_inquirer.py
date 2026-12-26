"""TNS_INQUIRER • twin-engine outside broadcast and survey courier."""

from math import cos, sin, tau
from .capital import export_channels, lamp, mix
from .instruments import AMBER, BLACK, STEEL, cladding, reflector
from .parts import Kit

PALE = "Ceramic"
SLATE = "Lagoon"
TILING = {STEEL: 0.38, PALE: 0.32, SLATE: 0.36, BLACK: 0.42}


def dress(paints):
    cladding(
        paints,
        {
            PALE: ("bec5c7", 0.52),
            SLATE: ("284363", 0.53),
            STEEL: ("737985", 0.79),
            AMBER: ("df8c22", 0.44),
        },
    )
    export_channels(paints)
    lamp(paints["Drive"], "ff891c", 7)
    lamp(paints["Signal"], "ffb02e", 3.2)


def fuselage(k):
    # Individual pressure bays with reveals over a continuous dark spine.
    stations = [
        (-8.64, 0.82, -0.62, 0.52),
        (-7.23, 1.16, -0.85, 0.81),
        (-5.8, 1.47, -1.03, 1.05),
        (-3.3, 1.72, -1.2, 1.27),
        (-1.1, 1.87, -1.34, 1.38),
        (1.8, 1.97, -1.32, 1.38),
        (4.6, 1.83, -1.24, 1.18),
        (6.88, 1.48, -0.91, 0.92),
        (8.25, 1.08, -0.68, 0.64),
    ]
    k.shell(BLACK, stations, 0.032, 0.28)
    for i, (a, b) in enumerate(zip(stations, stations[1:])):
        rows = []
        for f in (0.012, 0.988):
            y, w, low, high = mix(a, b, f)
            rows.append((y, w + 0.059, low - 0.063, high + 0.063))
        k.shell(SLATE if i in (0, 4, 7) else PALE, rows, 0.032, 0.28)
        for s in (-1, 1):

            def belt(mat, h, d, depth):
                k.loft(
                    mat,
                    [
                        [
                            (s * (w + offset), y, z)
                            for offset, z in (
                                (-0.08, h - d),
                                (depth, h - d),
                                (depth, h + d),
                                (-0.08, h + d),
                            )
                        ]
                        for y, w, _, _ in rows
                    ],
                )

            belt(SLATE, -0.055, 0.177, 0.038)
            belt(AMBER, 0.18, 0.046, 0.043)
            if k.fine:
                for f in (0.1, 0.9):
                    y, w, _, _ = mix(*rows, f)
                    k.drum(STEEL, (s * (w + 0.04), y, -0.08), 0.042, 0.05, "x", count=8)
    # Raked pressure glass with side rails, windscreen mullion and rear fairing.
    k.shell(
        BLACK,
        [
            (-7.65, 0.56, 0.43, 0.84),
            (-4.39, 1.24, 0.72, 2.24),
            (-2.66, 1.21, 0.81, 2.18),
            (-1.13, 0.9, 1.02, 1.47),
        ],
        0.032,
    )
    k.shell(
        "Glass",
        [
            (-7.52, 0.58, 0.68, 0.94),
            (-4.4, 1.26, 0.86, 2.34),
            (-2.91, 1.24, 0.98, 2.29),
        ],
        chamfer=0.25,
    )
    k.shell(
        SLATE,
        [(-3.09, 1.28, 0.87, 2.36), (-2.47, 1.26, 1, 2.24), (-1.09, 1, 1.07, 1.53)],
        0.032,
        0.25,
    )
    for s in (-1, 1):
        k.beam(
            STEEL,
            (s * 0.46, -7.54, 0.948),
            (s * 0.959, -4.39, 2.356),
            0.087,
            0.09,
            0.032,
        )
        k.beam(PALE, (s * 0.64, -7.38, 0.79), (s * 1.32, -3, 1.41), 0.17, 0.14, 0.032)
        k.beam(STEEL, (s * 0.947, -4.41, 2.35), (s * 1.29, -4.38, 1.95), 0.086, 0.093)
        k.beam(STEEL, (s * 1.29, -4.38, 1.95), (s * 1.29, -4.33, 1.19), 0.086, 0.093)
    k.beam(STEEL, (0, -7.58, 0.948), (0, -4.38, 2.36), 0.078, 0.086)
    k.box(STEEL, (0, -4.41, 2.353), (1.94, 0.083, 0.089))
    k.box("Glass", (0, 8.29, 0), (1.47, 0.083, 0.43))
    for s in (-1, 1):
        k.box("Signal", (s * 0.45, 8.34, 0), (0.36, 0.044, 0.054))


def camera(k):
    k.drum(BLACK, (0, -9.08, 0), 0.638, 1.31, "x", count=36)
    for s in (-1, 1):
        k.beam(STEEL, (s * 0.71, -8.41, 0.01), (s * 0.71, -9.1, 0), 0.232, 0.48, 0.032)
        k.drum(PALE, (s * 0.734, -9.08, 0), 0.426, 0.23, "x", 0.032, 32)
        k.drum(SLATE, (s * 0.86, -9.08, 0), 0.29, 0.08, "x", count=32)
        k.drum(AMBER, (s * 0.91, -9.08, 0), 0.156, 0.068, "x", 0.032, count=24)
    k.ring(STEEL, (0, -9.66, 0), 0.51, 0.392, 0.52, "y", count=48)
    k.drum(BLACK, (0, -9.76, 0), 0.414, 0.26, "y", count=36)
    k.ring("Drive", (0, -9.903, 0), 0.3, 0.263, 0.036, "y", count=36)
    k.lathe(
        "Glass",
        (0, -9.9, 0),
        "y",
        [(0.016, 0.26), (-0.061, 0.225), (-0.109, 0.091)],
        48,
        loop=False,
    )
    if k.fine:
        for j in range(5):
            k.ring(BLACK, (0, -9.53 - 0.077 * j, 0), 0.548, 0.482, 0.033, "y", count=48)


def wings(k, s):
    def plate(mat, outline, base, top):
        k.plate(mat, [(x * s, y) for x, y in outline], base, top, 0.032)

    plate(STEEL, [(1, -1.56), (8.12, 3.12), (8.12, 5.62), (1.22, 6.92)], -0.37, 0.14)
    plate(SLATE, [(1.3, -1.22), (8, 3.21), (8, 5.42), (1.46, 6.63)], -0.414, 0.199)
    plate(PALE, [(3.5, 0.39), (6.41, 2.31), (6.41, 5.58), (3.5, 6.09)], -0.443, 0.255)
    plate(AMBER, [(6.54, 2.44), (6.92, 2.79), (6.92, 5.49), (6.54, 5.56)], -0.43, 0.264)
    x = 7.97 * s
    k.shell(
        SLATE,
        [
            (0.21, 0.137, -0.134, 0.161, x),
            (2.84, 0.366, -0.396, 0.363, x),
            (5.64, 0.36, -0.37, 0.36, x),
            (6.61, 0.18, -0.16, 0.16, x),
        ],
        0.032,
    )
    k.drum(STEEL, (x, 0.13, 0), 0.102, 3.78, "y", count=24)
    k.drum(AMBER, (x, 1.12, 0), 0.217, 0.81, "y", count=24)
    k.drum("Signal", (x, -1.79, 0), 0.114, 0.27, "y", count=18)
    k.drum("Signal", (x, 6.61, 0), 0.113, 0.194, "y", count=18)
    if k.fine:
        for j in range(3):
            y = 4.46 + 0.405 * j
            plate(
                STEEL,
                [(4.59, y), (6.33, y - 0.29), (6.33, y + 0.068), (4.59, y + 0.35)],
                0.235,
                0.31,
            )
            for r in (4.7, 6.23):
                k.drum(
                    BLACK,
                    (s * r, y + 0.17 - (r - 4.59) * 0.168, 0.313),
                    0.046,
                    0.024,
                    count=8,
                )
        for y in (-1.19, -0.83, 0.65, 1.62, 2.26, 4.9, 5.31):
            k.ring(
                PALE,
                (x, y, 0),
                0.133 if y < 0 else (0.236 if y < 2 else 0.409),
                0.09,
                0.1,
                "y",
                count=24,
            )
        # Block-cut TNS stencil in the pale wing fields.
        for i, strokes in enumerate(
            (
                [(0, 1, 1, 1), (0.5, 1, 0.5, 0)],
                [(0, 0, 0, 1), (0, 1, 1, 0), (1, 0, 1, 1)],
                [
                    (1, 1, 0, 1),
                    (0, 1, 0, 0.5),
                    (0, 0.5, 1, 0.5),
                    (1, 0.5, 1, 0),
                    (1, 0, 0, 0),
                ],
            )
        ):

            def point(u, v):
                return (
                    5.47 * s + (i - 1) * 0.554 + (u - 0.5) * 0.382,
                    2.72 + v * 0.74,
                    0.259,
                )

            for u, v, U, V in strokes:
                k.beam(SLATE, point(u, v), point(U, V), 0.102, 0.022)


def engine(k, s):
    x = 3.02 * s

    def at(y):
        return (x, y, 0)

    k.shell(
        BLACK,
        [
            (-1.47, 0.73, -0.62, 0.62, x),
            (0.94, 1.14, -1.13, 1.12, x),
            (6.84, 1.31, -1.27, 1.29, x),
            (8.45, 1.06, -1.06, 1.06, x),
        ],
        0.032,
    )
    for mat, y, Y, r, R in (
        (SLATE, -1.52, 0.88, 0.82, 1.21),
        (PALE, 0.96, 3.75, 1.21, 1.29),
        (SLATE, 3.82, 6.6, 1.29, 1.38),
        (AMBER, 6.67, 7.03, 1.38, 1.35),
        (PALE, 7.09, 8.42, 1.35, 1.15),
    ):
        k.shell(mat, [(y, r, -r, r, x), (Y, R, -R, R, x)], 0.032, 0.29)
    k.drum(BLACK, at(-1.533), 0.681, 0.1, "y", count=36)
    k.ring(STEEL, at(-1.605), 0.69, 0.567, 0.196, "y", count=36)
    k.drum(STEEL, at(8.73), 1.14, 1.04, "y", count=36)
    k.lathe(
        BLACK,
        at(9),
        "y",
        [(-0.23, 1.26), (0.81, 1.056), (0.81, 0.93), (-0.24, 0.89)],
        48,
    )
    k.drum("Drive", at(9.43), 0.921, 0.114, "y", count=48)
    k.ring("Signal", at(9.52), 0.734, 0.631, 0.083, "y", count=48)
    k.drum("Signal", at(9.53), 0.376, 0.06, "y", count=36)
    if k.fine:
        for i in range(-4, 5):
            k.box(
                STEEL,
                (x, -1.61, 0.12 * i),
                ((0.33 - (0.12 * i) ** 2) ** 0.5 * 2, 0.097, 0.047),
            )
        for i in range(5):
            k.ring(
                STEEL,
                at(8.88 + i * 0.2),
                1.285 - 0.038 * i,
                1 - 0.033 * i,
                0.094,
                "y",
                count=48,
            )
        for i in range(16):
            a = tau * i / 16
            k.beam(
                STEEL,
                (x + 1.251 * cos(a), 8.86, 1.251 * sin(a)),
                (x + 1.067 * cos(a), 9.77, 1.067 * sin(a)),
                0.086,
                0.086,
            )
        for t in (-1, 1):
            k.box(BLACK, (x, 5.23, t * 1.34), (1.42, 2.15, 0.16), 0.032)
            for j in range(11):
                k.box(
                    STEEL, (x, 4.34 + j * 0.179, t * 1.428), (1.24, 0.086, 0.078), 0.032
                )
            for j in range(3):
                k.box(
                    PALE, (x, 1.53 + j * 0.821, t * 1.26), (1.42, 0.742, 0.119), 0.032
                )


def build(fine):
    k = Kit(fine)
    k.group = "Broadcast courier"
    fuselage(k)
    camera(k)
    for s in (-1, 1):
        wings(k, s)
        engine(k, s)
        k.beam(STEEL, (s * 0.93, 1.27, 1.62), (s * 0.3, 1.86, 3.29), 0.29, 0.45, 0.032)
        k.beam(SLATE, (s * 0.91, 2.55, 1.31), (s * 0.3, 1.86, 3.29), 0.26, 0.37, 0.032)
    k.drum(STEEL, (0, 1, 1.54), 1.37, 0.32, count=36)
    k.drum(BLACK, (0, 1, 1.73), 1.07, 0.17, count=36)
    k.drum(AMBER, (0, 1.86, 3.29), 0.46, 1.14, "x", count=32)
    reflector(k, (0, 1, 3.55), 2.74, 0.32, 0.66, PALE, SLATE)
    return k

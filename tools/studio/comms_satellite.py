"""SATELLITE. Triangular communications bus with three folding antenna arrays."""

from math import cos, pi, sin, tau

from .capital import DARK, IRON, LIGHT, OXIDE, dress_armour, lamp
from .parts import Kit

AZIMUTH = pi / 4
TILING = {IRON: 0.66, LIGHT: 0.55, OXIDE: 0.88}


def dress(paints):
    dress_armour(
        paints,
        1112,
        tint={
            LIGHT: (1.08, 1.17, 1.37),
            IRON: (0.76, 0.87, 1.12),
            OXIDE: (0.63, 0.88, 1.61),
        },
    )
    lamp(paints["Drive"], "88a8ff", 1.6)
    lamp(paints["Signal"], "ffbe60", 1.5)


def at(a, r, t, z):
    return (r * cos(a) - t * sin(a), r * sin(a) + t * cos(a), z)


def bus(k):
    k.group = "01 Pressure vessel"

    # Truncate the three corners to carry the hinges.
    def section(radius, z):
        return [
            at(AZIMUTH + i * tau / 3, radius, t, z)
            for i in range(3)
            for t in (-0.41, 0.41)
        ]

    k.loft(
        IRON,
        [
            section(r, z)
            for r, z in ((2.44, -1.82), (2.79, -1.53), (2.79, 1.53), (2.44, 1.82))
        ],
        0.07,
    )
    for d in (-1, 1):
        k.plate(
            DARK, [(x, y) for x, y, _ in section(2.31, 0)], d * 1.78, d * 1.88, 0.022
        )
        for i in range(3):
            a = AZIMUTH + i * tau / 3
            k.plate(
                LIGHT,
                [
                    at(a, r, t, 0)[:2]
                    for r, t in (
                        (2.24, -0.35),
                        (2.24, 0.35),
                        (0.65, 1.24),
                        (0.42, 0.41),
                        (0.42, -0.41),
                        (0.65, -1.24),
                    )
                ],
                d * 1.85,
                d * 1.93,
                0.025,
            )
            if k.fine:
                k.box(DARK, at(a, 1.54, 0, d * 1.94), (0.72, 0.64, 0.038), 0.009, a)
                for row in range(-3, 4):
                    k.box(
                        IRON,
                        at(a, 1.54, row * 0.09, d * 1.965),
                        (0.66, 0.036, 0.045),
                        0.006,
                        a,
                    )
                for t in (-0.34, 0.34):
                    k.drum(IRON, at(a, 2.045, t, d * 1.93), 0.06, 0.075, count=10)
        for mat, r, h, z in (
            (IRON, 0.98, 0.19, 1.975),
            (DARK, 0.825, 0.11, 2.086),
            ("Glass", 0.61, 0.045, 2.154),
        ):
            k.drum(mat, (0, 0, z * d), r, h, count=36)
        k.ring(LIGHT, (0, 0, 2.145 * d), 0.81, 0.657, 0.115, count=48)
        k.ring("Drive", (0, 0, 2.17 * d), 0.612, 0.562, 0.022, count=48)
        if k.fine:
            for i in range(18):
                k.drum(
                    DARK, at(i * tau / 18, 0.73, 0, 2.207 * d), 0.031, 0.024, count=8
                )
            for j in range(-4, 5):
                k.box(
                    IRON,
                    (0, j * 0.104, d * 2.147),
                    (0.99 - abs(j) * 0.088, 0.038, 0.066),
                )


def bay(k, a):
    k.group = "02 Recessed transponders"

    def box(mat, r, t, z, w, h, depth, b=0):
        k.box(mat, at(a, r, t, z), (depth, w, h), b, a)

    box(DARK, 1.77, 0, 0, 4.19, 2.91, 0.22, 0.045)
    for s in (-1, 1):
        box(LIGHT, 1.81, s * 2.037, 0, 0.245, 3.09, 0.5, 0.045)
        box(LIGHT, 1.795, 0, s * 1.439, 3.983, 0.255, 0.41, 0.035)
        box(IRON, 1.88, s * 0.975, 0, 1.76, 2.48, 0.152, 0.034)
        box(DARK, 1.958, s * 0.975, 0.045, 1.418, 2.04, 0.094, 0.025)
        box(OXIDE, 2.013, s * 0.975, 0.04, 1.252, 1.872, 0.056, 0.018)
        box(IRON, 2.044, s * 0.975, -0.56, 1.34, 0.49, 0.084, 0.025)
        box("Signal", 2.102, s * 0.56, -0.55, 0.145, 0.065, 0.034)
        if k.fine:
            for i in range(9):
                box(
                    IRON,
                    2.058,
                    s * 0.975,
                    -0.19 + i * 0.124,
                    1.178,
                    0.047,
                    0.072,
                    0.007,
                )
            for i in range(6):
                box(DARK, 2.092, s * (0.827 + i * 0.122), -0.55, 0.056, 0.251, 0.026)
            for j in range(-4, 5):
                box(IRON, 2.076, s * 2.037, j * 0.33, 0.097, 0.094, 0.059, 0.01)
            for j in range(-5, 6):
                box(IRON, 2, j * 0.328, s * 1.439, 0.194, 0.14, 0.048, 0.009)
    box(LIGHT, 1.95, 0, 0, 0.159, 2.63, 0.234, 0.028)
    box("Pearl", 2.082, 0, 0, 0.04, 2.14, 0.05)


def wing(k, a):
    k.group = "03 Array drives"
    for mat, r, w, h in (
        (IRON, 2.89, 0.45, 0.91),
        (LIGHT, 3.27, 0.31, 0.57),
        (DARK, 3.69, 0.236, 0.48),
    ):
        k.drum(mat, at(a, r, 0, 0), w, h, count=24)
    for d in (-1, 1):
        k.beam(
            LIGHT,
            at(a, 2.66, 0, d * 1.267),
            at(a, 3.74, 0, d * 0.112),
            0.174,
            0.19,
            0.024,
        )
    k.beam(IRON, at(a, 2.7, 0, 0), at(a, 11.18, 0, 0), 0.303, 0.31, 0.034)
    for s in (-1, 1):
        k.beam(
            "Pearl", at(a, 3.56, s * 0.159, 0), at(a, 11.08, s * 0.159, 0), 0.038, 0.081
        )
    k.group = "04 Split collectors"
    for d in (-1, 1):
        # Cant the two leaves about the central spar. Leave a slot for the feed.
        def p(u, v, h=0):
            z = d * (0.307 + v * (1.42 + 0.36 * u))
            return at(a, 3.53 + u * 7.45 + v * 0.32, -0.31 * z + h, z)

        def tile(mat, u, v, U, V, depth, h=0, b=0):
            k.loft(
                mat,
                [
                    [p(x, y, h + dz) for x, y in ((u, v), (U, v), (U, V), (u, V))]
                    for dz in (-depth / 2, depth / 2)
                ],
                b,
            )

        tile(DARK, 0, 0, 1, 1, 0.077)
        for v in (0, 1):
            tile(LIGHT, 0, v - 0.023, 1, v + 0.023, 0.155, b=0.014)
        for i in range(5):
            u = i * 0.25
            tile(IRON, u - 0.007, 0, u + 0.007, 1, 0.17, b=0.014)
            k.beam(IRON, p(u, 0.42), at(a, 3.53 + u * 7.45, 0, 0), 0.084, 0.098, 0.011)
        n = 20 if k.fine else 4
        for i in range(n):
            u = i / n
            for j in range(2):
                tile(
                    OXIDE,
                    u + 0.003,
                    j * 0.5 + 0.022,
                    u + 1 / n - 0.003,
                    j * 0.5 + 0.478,
                    0.095,
                )
        if k.fine:
            for side in (-1, 1):
                for j in range(1, 16):
                    v = j / 16
                    tile(
                        IRON if j != 8 else LIGHT,
                        0.005,
                        v - 0.004,
                        0.995,
                        v + 0.004,
                        0.013,
                        side * 0.052,
                    )
                for i in range(5):
                    for v in (0.07, 0.93):
                        tile(
                            LIGHT,
                            i * 0.25 - 0.014,
                            v - 0.041,
                            i * 0.25 + 0.014,
                            v + 0.041,
                            0.033,
                            side * 0.086,
                            0.006,
                        )
                for i in range(16):
                    u = 0.029 + i / 16
                    k.beam(
                        LIGHT,
                        at(a, 3.53 + u * 7.45, side * 0.106, 0.115 * d),
                        at(a, 3.53 + (u + 0.043) * 7.45, side * 0.106, 0.295 * d),
                        0.039,
                        0.04,
                    )


def build(fine):
    k = Kit(fine)
    bus(k)
    for i in range(3):
        a = AZIMUTH + i * tau / 3
        bay(k, a + pi / 3)
        wing(k, a)
    return k

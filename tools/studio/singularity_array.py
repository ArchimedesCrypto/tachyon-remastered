"""RIPSTAR / GALSPAN_SINGULARITY_PLATFORM / CASSITOR_CONTROL_ARRAY.

Three swept induction towers cantilever from a downward-pointing graphite spindle.
"""

from math import cos, sin, tau
from .capital import BLUE, DARK, IRON, LIGHT, Dock, dress_armour, lamp

TILING = {IRON: 0.062, LIGHT: 0.07, BLUE: 0.05}


def dress(paints):
    dress_armour(
        paints,
        1014,
        bora=False,
        tint={LIGHT: 0.68, IRON: (0.55, 0.58, 0.65), BLUE: (0.57, 0.65, 0.64)},
    )
    lamp(paints["Drive"], "aa5aee", 3.4)
    lamp(paints["Signal"], "ff9a38", 4.8)


def polar(a, r, z, t=0):
    return (r * cos(a) - t * sin(a), r * sin(a) + t * cos(a), z)


def coil(k, r, n):
    center = (0, 0, 16)
    k.ring(DARK, center, r + 4, r - 4, 6, count=96)
    k.ring("Drive", center, r - 3, r - 4.6, 1.3, count=96)
    for j in range(n):
        a = j * tau / n
        width = tau * r / n
        # Each shoe bridges both rails, leaving the winding visible between shoes.
        k.box(
            BLUE if j % 3 == 0 else IRON, polar(a, r, 16), (10, width * 0.78, 8), 0, a
        )
        if not k.fine:
            continue
        for d in (-1, 1):
            k.box(LIGHT, polar(a, r, 16 + d * 4), (8, width * 0.64, 1), 0.16, a)
            k.box(IRON, polar(a, r, 16 + d * 4.55), (6, width * 0.54, 0.7), 0, a)
            for t in (-1, 1):
                k.box(
                    DARK,
                    polar(a, r + 2 * t, 16 + d * 4.95),
                    (0.66, width * 0.36, 0.28),
                    0,
                    a,
                )
            k.box(
                "Drive", polar(a, r - 4.8, 16 + d * 2.7), (0.6, width * 0.4, 0.48), 0, a
            )
        k.box(DARK, polar(a, r + 5, 16), (0.5, width * 0.6, 5), 0, a)
        for z in (14.5, 16, 17.5):
            k.box(LIGHT, polar(a, r + 5.3, z), (0.42, width * 0.5, 0.6), 0, a)
    if k.fine:
        for d in (-1, 1):
            k.ring(IRON, (0, 0, 16 + d * 3), r + 3.4, r - 3.4, 0.64, count=96)
            k.ring("Drive", (0, 0, 16 + d * 3.4), r + 1, r - 0.5, 0.3, count=96)


def pylon(k, a):
    def p(r, z, t=0):
        return polar(a, r, z, t)

    def casing(mat, rows):
        sections = [
            [
                p(r + x, z, t)
                for x, t in (
                    (-w, -v * 0.62),
                    (-w * 0.76, -v),
                    (w * 0.76, -v),
                    (w, -v * 0.62),
                    (w, v * 0.62),
                    (w * 0.76, v),
                    (-w * 0.76, v),
                    (-w, v * 0.62),
                )
            ]
            for z, r, w, v in rows
        ]
        k.loft(mat, sections)
        if k.fine and mat != LIGHT:
            # Clad the inclined faces, leaving the chamfers as exposed structure.
            for i, n in (
                (1, p(0, 0, -1)),
                (3, p(1, 0)),
                (5, p(0, 0, 1)),
                (7, p(-1, 0)),
            ):
                if mat == BLUE and i == 7:
                    continue
                for low, high in zip(sections, sections[1:]):
                    j = (i + 1) % 8
                    k.skin(mat, low[i], low[j], high[i], high[j], n, 6.5)

    # The two compression members meet below the capacitor stack.
    k.beam(IRON, p(8, -38), p(88, -13), 15, 15, 0.42)
    k.beam(BLUE, p(10, -22), p(83, -4), 13, 8)
    k.beam(IRON, p(12, -51), p(76, -19), 7, 6, 0.42)
    casing(
        IRON,
        [
            (-39, 96, 4, 5),
            (-15, 88, 14, 13),
            (17, 86, 14, 13),
            (39, 81, 11, 10),
            (65, 67, 4, 5),
        ],
    )
    casing(
        BLUE,
        [
            (-28, 97, 5, 5),
            (-9, 97, 9, 10),
            (19, 96, 9, 10),
            (38, 89, 6, 8),
            (60, 74, 2, 4),
        ],
    )
    casing(LIGHT, [(49, 75, 9, 7), (54, 72, 8, 7), (65, 67, 5, 5)])
    k.box(DARK, p(82, 16), (25, 29, 14), 0, a)
    k.box(BLUE, p(74, 16), (18, 16, 12), 0, a)
    k.box("Drive", p(65, 16), (1, 8, 3), 0, a)
    k.drum("Signal", p(67, 65), 1.4, 2)
    k.drum("Signal", p(96, -39), 1.2, 2)
    for d in (-1, 1):
        if k.fine:
            k.beam(DARK, p(86, 30, 9 * d), p(74, 51, 6 * d), 3, 1.4)
            for j in range(7):
                k.beam(
                    LIGHT,
                    p(84 - j * 1.6, 31 + 3 * j, d * (9.5 - 0.4 * j)),
                    p(88 - j * 1.6, 31 + 3 * j, d * (9.5 - 0.4 * j)),
                    0.7,
                    0.7,
                )
            for j in range(5):
                k.drum(LIGHT, p(85, 25 + 3 * j, d * 6), 0.56, 1.2, count=8)
        t = d * 13
        k.drum(DARK, p(86, 4, t), 5.5, 50, count=24)
        k.drum(BLUE, p(86, 4, t), 5.8, 31, count=24)
        for z in (-14, 22):
            k.drum(LIGHT, p(86, z, t), 6, 4, count=24)
        k.beam(IRON, p(65, 13, d * 4), p(36, 13, d * 3), 3, 3)
        k.beam(LIGHT, p(36, 13, d * 3), p(46, -15, d * 4), 2, 2)
        k.box("Glass", p(86, 4, d * 18.6), (6, 1, 19), 0, a)
        k.box("Drive", p(86, 4, d * 19), (1, 1, 16), 0, a)
        for j in range(7 if k.fine else 3):
            r = 22 + j * (7 if k.fine else 19)
            z = -31 + 0.31 * (r - 10)
            k.box(IRON, p(r, z, d * 7), (3, 5, 24), 0, a)
            k.box(BLUE, p(r, z - 5, d * 8), (2, 4, 21), 0, a)
        if not k.fine:
            continue
        for z in range(-20, 30, 3):
            k.ring(IRON, p(86, z, t), 6.42, 5.2, 1.1, count=24)
        for j in range(9):
            r = 24 + j * 5
            k.beam(
                LIGHT,
                p(r, -31 + 0.31 * (r - 10), d * 8),
                p(r + 2, -19 + 0.24 * (r - 10), d * 6),
                1.6,
                1.6,
            )
        for j in range(5):
            k.beam(
                IRON, p(90 - j * 2, 30, t * 0.7), p(75 - j * 2, 55, t * 0.45), 1.3, 2
            )
        k.beam(LIGHT, p(79, 33, t * 0.8), p(67, 58, t * 0.46), 1.5, 1.6)
        for j in range(8):
            k.box(IRON, p(101, 2 + j * 2, d * 6), (11, 0.95, 0.85), 0, a)
    if k.fine:
        for j in range(9):
            t = (j - 4) * 2
            k.box(IRON, p(105, 3, t), (6, 1, 43 - abs(t)), 0.42, a)
            k.box(LIGHT, p(108, 7, t), (1, 1, 24 - abs(t)), 0.16, a)
        for z in (-10, 18):
            for t in (-7, 7):
                k.drum(IRON, p(104, z, t), 1.7, 4, count=12)


def spindle(k):
    k.lathe(
        IRON,
        (0, 0, 0),
        "z",
        [(-90, 1), (-67, 9), (-38, 18), (-17, 23), (-8, 19), (0, 12)],
        48,
        loop=False,
    )
    for z, r, h, mat in (
        (-66, 10, 8, BLUE),
        (-52, 15, 5, DARK),
        (-36, 19, 11, BLUE),
        (-17, 24, 6, LIGHT),
        (-10, 22, 5, BLUE),
        (-4, 18, 4, DARK),
        (0, 15, 3, IRON),
    ):
        k.drum(mat, (0, 0, z), r, h, count=48)
    k.drum("Drive", (0, 0, -57), 14, 1.5, count=48)
    k.drum("Drive", (0, 0, 9), 3, 22, count=36)
    k.lathe(
        "Signal",
        (0, 0, 16),
        "z",
        [(-8, 3), (-5, 7), (0, 8), (5, 7), (8, 3)],
        36,
        loop=False,
    )
    k.ring("Drive", (0, 0, 16), 12, 10, 2, count=48)
    for j in range(12):
        a = j * tau / 12
        k.beam(IRON, polar(a, 14, 0), polar(a, 11, 16), 2, 2)
        k.beam(BLUE, polar(a, 11, 16), polar(a, 6, 30), 2, 2)
        k.beam(IRON, polar(a, 18, -36), polar(a, 6, -76), 3, 3)
        k.box("Pearl", polar(a, 16, -44), (1, 2, 6), 0, a)
        k.box("Pearl", polar(a, 11, 16), (3, 3, 3), 0, a)
        if k.fine:
            for i in range(9):
                z = -62 + 5 * i
                k.box(IRON, polar(a, 12 + i * 1.37, z), (4, 3, 3.5), 0.42, a)
                k.drum(LIGHT, polar(a, 13 + i * 1.37, z), 0.5, 4, count=8)
    if k.fine:
        for z in (-6, -3, 1, 4):
            k.ring(LIGHT, (0, 0, z), 16 - z * 0.5, 12 - z * 0.5, 1, count=48)


def build(fine=True):
    k = Dock(fine, 1014, heavy=True)
    spindle(k)
    coil(k, 64, 36)
    coil(k, 36, 21)
    for i in range(3):
        pylon(k, tau * (i / 3 + 0.25))
    return k

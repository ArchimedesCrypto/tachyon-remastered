"""MEGA_GATE. Three double-ended projector houses on a segmented transit ring."""

from math import pi, sin, tau

from .capital import DARK, IRON, LIGHT, OXIDE, Dock, dress_armour, lamp
from .relay import block, panel, point

TILING = {IRON: 0.065, LIGHT: 0.073, OXIDE: 0.052, "Drive": 0.14}


def dress(paints):
    dress_armour(
        paints,
        1011,
        tint={IRON: (0.65, 0.72, 0.86), LIGHT: (0.78, 0.8, 0.88), OXIDE: 0.93},
    )
    lamp(paints["Drive"], "b22aea", 3.6)
    lamp(paints["Signal"], "efbaff", 5.5)


def race(k):
    k.group = "01 Transit coils"
    k.ring(DARK, (0, 0, 0), 48, 45.6, 3.6, "y", count=120)
    for d in (-1, 1):
        k.ring("Drive", (0, 1.75 * d, 0), 47.2, 45.4, 0.54, "y", count=120)
        if k.fine:
            k.ring(IRON, (0, 1.84 * d, 0), 48.3, 47.45, 1, "y", count=120)
            k.ring("Signal", (0, 2 * d, 0), 46.3, 46, 0.14, "y", count=120)
    if k.fine:
        for j in range(60):
            block(k, j * tau / 60, LIGHT, 46.85, 0, 0, 3.15, 0.67, 4.5)

    k.group = "02 Outer race"
    k.ring(DARK, (0, 0, 0), 88, 77, 9, "y", count=96)
    for j in range(36):
        a = tau * j / 36
        if j % 12 in (2, 10):
            block(k, a, OXIDE, 83, 0, 0, 15, 17, 13, 0.6)
            for d in (-1, 1):
                block(k, a, IRON, 83, 0, d * 6, 12, 15, 3, 0.35)
                for i in (-1, 0, 1):
                    block(k, a, LIGHT, 83, i * 4, d * 7, 14, 1.6, 2, 0.25)
        if min(j % 12, 12 - j % 12) < 3:
            continue
        # The narrow joint halfway round each arc carries two inward flying braces.
        joint = j % 12 == 6
        r, w, h = (77, 89, 5.4) if joint else (72, 94, 8)
        panel(
            k,
            a,
            LIGHT if joint else IRON,
            [(r, -r * 0.086), (w, -w * 0.086), (w, w * 0.086), (r, r * 0.086)],
            -h,
            h,
            0.6,
        )
        if joint:
            for t in (-1, 1):
                # Twin pipes splay out from the distributor toward the coil.
                for line in (-1, 1):
                    steps = 10 if k.fine else 4
                    rings = []
                    for i in range(steps + 1):
                        u = i / steps
                        pipe_radius = 81 - 39 * u
                        y = t * (2 + line * 1.25 + 19 * u * u)
                        rings.append(
                            [
                                point(a, pipe_radius, y + v, d)
                                for v, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                            ]
                        )
                    k.loft(LIGHT, rings)
                block(k, a, OXIDE, 72, t * 3, 0, 11, 7, 6, 0.3)
                if k.fine:
                    for i in range(4):
                        block(k, a, IRON, 68 + i * 2.5, t * 3, 0, 1.25, 8, 7, 0.18)
            block(k, a, OXIDE, 83, 0, 0, 16, 5, 13, 0.4)
        if not k.fine:
            continue
        for d in (-1, 1):
            for i in range(3):
                radius = r + (w - r) * (i + 0.5) / 3
                block(
                    k,
                    a,
                    OXIDE if i == 1 else IRON,
                    radius,
                    0,
                    d * h,
                    (w - r) / 3 - 0.3,
                    radius * 0.16,
                    1.3,
                    0.17,
                )
            block(k, a, DARK, 83, 0, d * (h + 0.65), 3.6, 10, 0.5)
            for n in range(-4, 5):
                block(k, a, LIGHT, 83, n * 1.1, d * (h + 0.94), 3, 0.45, 0.44)
            block(k, a, IRON, 83, 6.7, d * h, 13, 1.1, 2.25, 0.18)
        block(k, a, DARK, w, 0, 0, 0.6, 12, 7)
        for n in range(-5, 6):
            block(k, a, OXIDE, w + 0.5, n, 0, 1, 0.58, 7.3)


def arch(k, a, t, d):
    """Raised arched plasma feed, protected by a ladder of cooling saddles."""

    def section(u, shift, half, depth):
        r = 54 + 44 * u
        y = t * (5 + 15 * u + 6 * sin(pi * u) + shift)
        h = d * (14 + 13 * sin(pi * u))
        return [
            point(a, r, y + i * half, h + j * depth)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]

    count = 24 if k.fine else 7
    k.loft("Drive", [section(i / count, 0, 1.25, 1.25) for i in range(count + 1)])
    if k.fine:
        for side in (-1, 1):
            k.loft(
                IRON,
                [section(i / count, side * 1.65, 0.42, 1.4) for i in range(count + 1)],
            )
        for i in range(1, 12):
            u = i / 12
            k.loft(LIGHT, [section(u + v, 0, 2.4, 1.64) for v in (-0.011, 0.011)], 0.13)
            block(
                k,
                a,
                DARK,
                54 + 44 * u,
                t * (5 + 15 * u + 6 * sin(pi * u)),
                d * (13 + 6 * sin(pi * u)),
                1,
                3,
                12 * sin(pi * u) + 2,
            )


def tower(k, a):
    k.group = "03 Monoliths"
    # Radial sections, with the shoulder cut away to expose the central fin.
    stations = [(49, 5, 8), (65, 21, 16), (93, 31, 18), (108, 24, 12)]
    k.loft(
        OXIDE,
        [
            [
                point(a, r, w * t, h * d)
                for t, d in (
                    (-1, -0.55),
                    (-0.68, -1),
                    (0.68, -1),
                    (1, -0.55),
                    (1, 0.55),
                    (0.68, 1),
                    (-0.68, 1),
                    (-1, 0.55),
                )
            ]
            for r, w, h in stations
        ],
        0.78,
    )
    for t in (-1, 1):
        panel(
            k,
            a,
            IRON,
            [
                (r, t * y)
                for r, y in ((59, 9), (73, 28), (96, 33), (110, 21), (102, 14))
            ],
            -12,
            12,
            0.85,
        )
        block(k, a, DARK, 95, t * 22, 0, 12, 16, 28, 1)
        if k.fine:
            for i in range(8):
                block(k, a, OXIDE, 90 + i * 1.43, t * 26, 0, 0.83, 11, 29, 0.16)
    for d in (-1, 1):
        k.group = "04 Keels and shielding"
        k.loft(
            IRON,
            [
                [
                    point(a, r, t * w, d * h)
                    for t, h in ((-1, 6), (-0.27, high), (0.27, high), (1, 6))
                ]
                for r, w, high in (
                    (48, 2, 11),
                    (72, 12, 33),
                    (96, 14, 25),
                    (109, 7, 13),
                )
            ],
            0.45,
        )
        if k.fine:
            for i in range(11):
                r = 74 + i * 2.6
                h = 33 - (r - 72) / 3 if r < 96 else 25 - (r - 96) * 0.92
                block(k, a, LIGHT, r, 0, d * h, 1, 7, 1.45, 0.19)
        for t in (-1, 1):
            arch(k, a, t, d)
            if k.fine:
                for i in range(7):
                    r = 65 + i * 4
                    block(k, a, IRON, r, t * (11 + i * 1.4), d * 14, 3.6, 11, 6, 0.33)
                    block(k, a, DARK, r, t * (11 + i * 1.4), d * 17, 1.2, 7, 1)
        k.group = "05 Projector banks"
        for t in (-1, 1):
            # Angled paired lenses cut into the outboard shoulders.
            def lens(mat, size, low, high):
                outline = [(-6, -5), (2, -7), (6, -4), (6, 5), (3, 7), (-6, 5)]
                k.loft(
                    mat,
                    [
                        [
                            point(
                                a,
                                101 + x * size + v * 0.6,
                                t * (10 + y * size),
                                d * (16 - x * size * 0.6 + v),
                            )
                            for x, y in outline
                        ]
                        for v in (low, high)
                    ],
                    0.23 if mat != "Glass" else 0,
                )

            lens(DARK, 1.19, -5, 1.4)
            lens(LIGHT, 1.05, 1, 2)
            lens("Signal", 0.87, 1.9, 2.55)
            lens("Glass", 0.89, 2.6, 2.89)
            block(k, a, "Drive", 109, t * 9, d * 4, 2.8, 14, 4)
            if k.fine:
                for i in range(4):
                    block(k, a, IRON, 110, t * (4 + i * 3.3), d * 4, 1.6, 0.48, 5)
        block(k, a, "Pearl", 104, 0, d * 15, 10, 1.15, 6, 0.23)
        block(k, a, "Drive", 51, 0, d * 9, 5, 5, 2, 0.25)


def build(fine):
    k = Dock(fine, 1011)
    race(k)
    for j in range(3):
        tower(k, j * tau / 3)
    return k

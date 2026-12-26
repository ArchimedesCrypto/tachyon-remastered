"""MEDICAL_FACILITY. Counter-rotating wards flank a stationary triage pier."""

from math import cos, sin, tau, pi

from .capital import DARK, IRON, LIGHT, OXIDE, Dock, export_channels, lamp
from .dock import weather

RED = "Vermilion"
TILING = {LIGHT: 0.052, IRON: 0.06, RED: 0.064, OXIDE: 0.08}


def dress(paints):
    # Haven ceramic, blood red enamel and yellow safety trim.
    coats = {
        LIGHT: ("b3b0a8", 0.56, 0.16, 0.12, 0.30, 0.50),
        IRON: ("7c7b78", 0.50, 0.18, 0.15, 0.62, 0.48),
        RED: ("7c100d", 0.48, 0.05, 0.38, 0.25, 0.45),
        OXIDE: ("cf8a1c", 0.40, 0.10, 0.40, 0.30, 0.48),
    }
    weather(paints, 5031, coats, [], 12, "fff1d8")
    export_channels(paints)
    lamp(paints["Signal"], "ff9b30", 5)


def cross(k, center, size, axis):
    for u, v in ((1, 0.34), (0.34, 1)):
        dims = [size * u, size * v]
        dims.insert(axis, 0.23 if u == 1 else 0.29)
        k.box(RED, center, dims)


def wards(k):
    k.drum(IRON, (0, 0, 0), 15, 204, "x", count=48)
    for s in (-1, 1):
        # Octagonal ward shells turn on a fixed transfer shaft.
        for x, length, r, mat in (
            (29, 7, 20, DARK),
            (34, 4, 22, LIGHT),
            (66, 61, 26, LIGHT),
            (40, 7, 26.4, RED),
            (90, 8, 26.4, RED),
            (65, 6, 26.1, DARK),
            (96, 3, 24, IRON),
            (99, 3, 21, LIGHT),
            (102, 2, 16, RED),
            (104, 3, 14, LIGHT),
        ):
            k.drum(mat, (s * x, 0, 0), r, length, "x", count=8 if k.fine else 24)
        for x in (44, 85):
            k.drum(OXIDE, (s * x, 0, 0), 26.35, 1, "x", count=8 if k.fine else 24)
        cross(k, (105.54 * s, 0, 0), 19, 0)
        for q in (-1, 1):
            cross(k, (s * 53, q * 24.37, 0), 13, 1)
            cross(k, (s * 76, 0, q * 24.37), 13, 2)
            k.box("Glass", (s * 65, q * 24.2, 0), (4.5, 0.24, 18))
            k.box("Drive", (s * 65, q * 24.38, -5), (1, 0.24, 2))
            k.box("Signal", (s * 100, q * 15, q * 9), (2, 1.3, 1.3))
        if not k.fine:
            continue
        for x in (26, 28, 30, 32, 97, 98):
            k.drum(IRON, (s * x, 0, 0), 21.4, 0.8, "x", count=32)
        for i in range(8):
            a = i * pi / 4

            def p(x, t, h):
                return (x * s, h * cos(a) - t * sin(a), h * sin(a) + t * cos(a))

            n = p(0, 0, 1)
            for x in (53, 76):
                if (i % 4 == 0 and x == 53) or (i % 4 == 2 and x == 76):
                    k.panel(
                        LIGHT,
                        [
                            p(x + u, v, 24)
                            for u, v in ((-8, -9), (8, -9), (8, 9), (-8, 9))
                        ],
                        n,
                        0.28,
                        0.09,
                    )
                else:
                    k.skin(
                        LIGHT,
                        p(x - 8, -9.8, 24),
                        p(x + 8, -9.8, 24),
                        p(x - 8, 9.8, 24),
                        p(x + 8, 9.8, 24),
                        n,
                        5,
                    )
            for t in (-9.6, 9.6):
                k.beam(IRON, p(36, t, 24.24), p(95, t, 24.24), 0.46, 0.46)
                for x in (38, 42, 88, 92):
                    k.drum(IRON, p(x, t, 24.5), 0.27, 0.65, "x", count=6)
            # Continuous dark sill below each ward's two banks of cabin lights.
            for x in (53, 76):
                k.beam(DARK, p(x - 7, -8, 24.36), p(x + 7, -8, 24.36), 1.18, 0.6)
                for j in range(9):
                    if (i + j + x) % 5:
                        t = x - 6 + j * 1.5
                        k.beam(
                            "Drive",
                            p(t - 0.38, -8, 24.83),
                            p(t + 0.38, -8, 24.83),
                            0.42,
                            0.4,
                        )
            for x in (63, 67):
                k.beam(IRON, p(x, -9.9, 24.53), p(x, 9.9, 24.53), 0.65, 0.65)
            for j in range(12):
                t = j * 1.55 - 8.5
                if k.rng.random() < 0.7:
                    k.beam("Drive", p(64.45, t, 24.52), p(65.55, t, 24.52), 0.35, 0.45)
            for j in range(5):
                t = j * 2 - 4
                k.beam(IRON, p(100.6, t, 15.2), p(100.6, t, 18.6), 0.6, 1, 0.09)
            k.beam("Pearl", p(94.8, -6, 24.18), p(94.8, 6, 24.18), 0.6, 0.6)


def rotunda(k):
    for mat, z, r, h in (
        (IRON, -18, 23, 28),
        (DARK, -32, 19, 7),
        (LIGHT, -36, 17, 5),
        (RED, -40, 12, 5),
        (IRON, 12, 27, 21),
        (LIGHT, 23, 29, 7),
        (RED, 27, 27, 3),
        (DARK, 30, 25, 4),
        (LIGHT, 33, 26, 2),
    ):
        k.drum(mat, (0, 0, z), r, h, count=48)
    profile = [(34 + 17 * sin(i * pi / 16), 22 * cos(i * pi / 16)) for i in range(8)]
    k.lathe("Glass", (0, 0, 0), "z", profile, 64, loop=False)
    k.drum(IRON, (0, 0, 50.6), 5, 1.6)
    k.drum("Signal", (0, 0, 51.6), 1.4, 0.65)
    for i in range(16 if k.fine else 8):
        a = tau * i / (16 if k.fine else 8)

        def p(r, z):
            return (r * cos(a), r * sin(a), z)

        for j in range(7):
            k.beam(
                LIGHT,
                p(profile[j][1], profile[j][0]),
                p(profile[j + 1][1], profile[j + 1][0]),
                0.85,
                0.95,
            )
        if k.fine:
            k.box(IRON, p(21, -26), (5, 4, 13), 0.4, a)
            k.box(LIGHT, p(23, -26), (3, 3, 9), 0, a)
            for j in range(6):
                b = a + j * tau / 96
                k.box("Drive", (25 * cos(b), 25 * sin(b), 30), (1, 0.99, 0.73), 0, b)
    if k.fine:
        for z, r in profile[2:7:2]:
            k.ring(IRON, (0, 0, z), r + 0.36, r - 0.35, 0.6, count=64)
        for z in (-34, -32, -30, 19, 21, 24):
            k.ring(IRON, (0, 0, z), 29.4 if z > 0 else 20, 17, 0.65, count=48)


def build(fine=True):
    k = Dock(fine, 1012, heavy=True)
    wards(k)
    rotunda(k)
    k.hull(
        "Frame",
        [
            (-46, -26, 26, -19, 4),
            (-30, -28, 28, -23, 16),
            (25, -26, 26, -22, 18),
            (47, -20, 20, -15, 10),
        ],
        LIGHT,
        cheek=IRON,
        pitch=7,
    )
    for s in (-1, 1):
        k.box(RED, (0, s * 36, 5), (38, 21, 5), 0.4)
        k.box(LIGHT, (0, s * 36, 10), (31, 19, 5), 0.4)
        k.box(DARK, (0, s * 45, 8), (29, 3, 4))
        k.box("Glass", (0, s * 46.5, 8), (27, 0.35, 2.8))
        k.box("Pearl", (0, s * 46.7, 10), (30, 0.55, 0.6))
        if fine:
            for j in range(-10, 11):
                k.box("Drive", (1.24 * j, s * 46.73, 8), (0.68, 0.25, 0.84))
        for q in (-1, 1):
            k.box(IRON, (s * 22, q * 34, 0), (6, 12, 27), 0.4)
            k.drum("Signal", (s * 22, q * 34, 14), 0.8, 1.6)
        k.drum(IRON, (s * 19, 36, 15), 2, 6)
        k.drum(LIGHT, (s * 19, 36, 21), 0.57, 10)
        k.drum("Signal", (s * 19, 36, 26.2), 0.58, 1)
        k.box(IRON, (0, s * 48, 6), (28, 4, 4), 0.4)
        k.box(DARK, (0, s * 50, 6), (25, 0.4, 2))
        if fine:
            for j in range(-9, 10):
                k.box("Drive", (j * 1.3, s * 50.25, 6), (0.7, 0.22, 0.54))
            for q in (-1, 1):
                k.box(DARK, (s * 21, q * 40, 5), (6, 2, 10))
                for j in range(7):
                    k.box(IRON, (s * 21, q * 41, 1 + j * 1.3), (5, 0.8, 0.54))
        k.drum(IRON, (s * 12, 50, -4), 7, 12, "y")
        k.drum(DARK, (s * 12, 56, -4), 5.6, 1, "y")
        if fine:
            for j in range(-4, 5):
                k.box(IRON, (s * 12, 56.7, j - 4), (8, 0.45, 0.54))
        k.box(RED, (0, s * 18, -23), (20, 9, 4), 0.4)
        k.box(LIGHT, (0, s * 17, -26), (17, 8, 4), 0.4)
        k.box("Pearl", (0, s * 21, -26), (12, 0.4, 1))
        k.box("Drive", (s * 11.9, s * 46.74, 8), (1, 0.23, 0.94))
        if fine:
            for q in (-1, 1):
                for j in range(8):
                    k.box(IRON, (s * 22, q * (29 + j * 1.4), 13.5), (5, 0.75, 1), 0.14)
                    k.box(IRON, (s * 25.1, q * 34, 2 * j - 7), (0.65, 10, 1), 0.14)
    k.box(DARK, (0, 48, -4), (9, 3, 17))
    for j in range(-2, 3):
        k.drum(IRON if j else OXIDE, (j * 1.55, 49.5, -4), 0.67, 15, count=12)
    for x in (-16, 0, 16):
        k.drum(IRON, (x, -49, -8), 7.6, 10, "y", count=32)
        k.ring(RED, (x, -53, -8), 7.4, 5, 4, "y")
        k.ring(OXIDE, (x, -54.8, -8), 5.7, 4.9, 0.7, "y")
        k.drum(DARK, (x, -54, -8), 5.1, 0.5, "y")
        if fine:
            for j in range(16):
                a = j * tau / 16
                k.drum(
                    "Signal" if j % 4 == 0 else IRON,
                    (x + 6.45 * cos(a), -55, -8 + 6.45 * sin(a)),
                    0.37,
                    0.6,
                    "y",
                    count=8,
                )
            for s in (-1, 1):
                k.box(IRON, (x + s * 1.58, -54.3, -8), (3, 0.3, 6))
    return k

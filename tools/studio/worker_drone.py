"""DRONE_WORKER. Slung manipulators and a single phosphor-green impulse pod."""

from math import cos, sin, tau

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE, Dock, dress_hull, lamp

TILING = {LIGHT: 1.25, IRON: 1.52, GOLD: 1.8, OXIDE: 1.7, "Signal": 0.5}


def dress(paints):
    dress_hull(
        paints,
        910,
        0,
        0.35,
        0.362,
        2,
        tint={
            IRON: (0.78, 0.86, 0.99),
            LIGHT: (1.02, 1.07, 1.18),
            GOLD: (1.29, 1.23, 0.89),
            OXIDE: 0.82,
        },
    )
    lamp(paints["Drive"], "17ff62", 4)


def chassis(k):
    k.group = "01 Armoured wedge"
    k.shell(
        IRON,
        [
            (-1.15, 0.36, -0.03, 0.2),
            (-0.67, 0.94, -0.08, 0.78),
            (0.33, 0.91, 0.01, 0.94),
            (1.5, 0.43, 0.46, 0.98),
            (1.83, 0.24, 0.68, 0.94),
        ],
        0.045,
    )
    k.shell(
        LIGHT,
        [
            (-1.56, 0.31, -0.035, 0.16),
            (-0.77, 0.45, -0.16, 0.36),
            (0.34, 0.53, -0.11, 0.3),
            (0.93, 0.32, 0.06, 0.28),
        ],
        0.029,
    )

    # Sunken black warning strip between the rolled edges of the deck.
    def deck(y):
        return 0.805 + 0.16 * (y + 0.67) if y < 0.33 else 0.965 + 0.035 * (y - 0.33)

    def stripe(mat, y, length, w, shift, h):
        k.loft(
            mat,
            [
                [
                    (x, y + v, deck(y + v) + z)
                    for x, v in ((-w, 0), (w, shift), (w, shift + length), (-w, length))
                ]
                for z in (-0.025, h)
            ],
        )

    for y, end in ((-0.65, 0.33), (0.33, 1.53)):
        stripe(DARK, y, end - y, 0.24, 0, 0.012)
    for i in range(8):
        stripe(GOLD, -0.64 + i * 0.26, 0.126, 0.218, 0.164, 0.022)
    for s in (-1, 1):
        k.shell(
            LIGHT,
            [
                (-0.74, 0.23, 0.53, 0.835, s * 0.49),
                (0.34, 0.235, 0.63, 1.019, s * 0.48),
                (1.49, 0.10, 0.76, 1.05, s * 0.332),
                (1.79, 0.055, 0.81, 0.99, s * 0.205),
            ],
            0.023,
            0.21,
        )
        k.shell(
            LIGHT,
            [
                (-0.94, 0.31, 0.04, 0.68, s * 0.823),
                (-0.52, 0.335, 0.02, 0.84, s * 0.837),
                (0.22, 0.29, 0.075, 0.93, s * 0.79),
                (0.94, 0.16, 0.42, 0.954, s * 0.54),
            ],
            0.031,
            0.18,
        )
        x = s * 0.825
        k.box(IRON, (x, -0.948, 0.363), (0.52, 0.136, 0.57), 0.039)
        k.box(DARK, (x, -1.02, 0.36), (0.423, 0.07, 0.47), 0.023)
        k.ring(IRON, (x, -1.06, 0.405), 0.168, 0.12, 0.07, "y", count=32)
        k.drum("Glass", (x, -1.07, 0.405), 0.116, 0.03, "y")
        k.box("Pearl", (x, -1.065, 0.17), (0.26, 0.03, 0.031))
        if not k.fine:
            continue
        k.drum("Drive", (x, -1.055, 0.405), 0.023, 0.02, "y")
        for z in (0.17, 0.56):
            for edge in (-0.217, 0.217):
                k.drum(OXIDE, (x + edge, -1.023, z), 0.021, 0.03, "y", count=8)
        for i in range(7):
            y = -0.56 + i * 0.27
            x = s * (0.49 - 0.16 * max(y - 0.32, 0))
            k.box(
                IRON, (x, y, deck(y) + 0.056), (0.26 if i < 4 else 0.147, 0.015, 0.013)
            )
            k.drum(DARK, (x, y + 0.05, deck(y) + 0.057), 0.015, 0.016, count=8)
        for i in range(5):
            y = -0.38 + i * 0.109
            k.box(
                DARK,
                (s * 0.877, y, 0.865 + (y + 0.38) * 0.125),
                (0.245, 0.065, 0.026),
                0.007,
            )
            k.box(
                IRON,
                (s * 0.877, y, 0.88 + (y + 0.38) * 0.125),
                (0.225, 0.023, 0.028),
                0.005,
            )
        k.box(IRON, (s * 1.126, -0.39, 0.44), (0.1, 0.74, 0.403), 0.036)
        k.box(DARK, (s * 1.183, -0.39, 0.44), (0.021, 0.53, 0.29), 0.007)
        for i in range(8):
            k.box(
                LIGHT, (s * 1.2, -0.615 + i * 0.065, 0.44), (0.026, 0.026, 0.26), 0.005
            )
        k.beam(OXIDE, (s * 0.6, 0.14, 0.12), (s * 0.34, 1.5, 0.68), 0.088, 0.075, 0.013)

    k.group = "02 Optical bench"
    # Flush slanted visor above the projecting chin.
    for mat, w, lo, hi, h in (
        (LIGHT, 0.45, 0.14, 0.75, 0.02),
        (DARK, 0.356, 0.21, 0.69, 0.047),
        ("Glass", 0.31, 0.25, 0.65, 0.067),
    ):
        k.loft(
            mat,
            [
                [
                    (x, -1.52 + (z - 0.14) * 1.35 - v, z)
                    for x, z in ((-w * 0.65, lo), (w * 0.65, lo), (w, hi), (-w, hi))
                ]
                for v in (h - 0.06, h)
            ],
            0.012,
        )
    for x in (-0.135, 0.135):
        k.beam("Pearl", (x, -1.345, 0.32), (x, -1.05, 0.54), 0.047, 0.043, 0.006)
    k.box(DARK, (0, -1.56, 0.075), (0.355, 0.058, 0.12), 0.013)
    if k.fine:
        for i in range(-3, 4):
            k.box(IRON, (i * 0.046, -1.593, 0.076), (0.014, 0.016, 0.104))
        k.box(IRON, (0, -0.17, -0.11), (0.65, 1.05, 0.095), 0.028)
        for i in range(9):
            k.box(DARK, (0, -0.55 + i * 0.096, -0.16), (0.51, 0.052, 0.018), 0.006)


def arm(k, s):
    k.group = "03 Shoulder and elbow"
    x = 1.6 * s
    for mat, dx, w in ((IRON, 0, 0.23), (LIGHT, -0.122, 0.052), (OXIDE, 0.123, 0.044)):
        k.beam(
            mat,
            (s * (0.89 + dx), -0.17, 0.29),
            (x + s * dx, -0.06, -0.55),
            w,
            0.225,
            0.02,
        )
    k.beam(DARK, (s * 0.84, 0.075, 0.2), (x, 0.12, -0.64), 0.14, 0.15, 0.018)
    k.beam("Pearl", (s * 1.26, 0.102, -0.27), (x, 0.12, -0.64), 0.065, 0.069, 0.01)
    for u, y, z, r in (
        (1, -0.17, 0.19, 0.24),
        (1.6, -0.06, -0.59, 0.277),
        (1.6, -1.83, -0.98, 0.115),
    ):
        for mat, radius, width, dx in (
            (DARK, 1, 1.94, 0),
            (IRON, 0.89, 2.1, 0),
            (LIGHT, 0.69, 0.19, 1.06),
            (OXIDE, 0.39, 0.25, 1.08),
        ):
            k.drum(mat, (s * (u + dx * r), y, z), r * radius, width * r, "x", count=32)
        if k.fine:
            for i in range(8):
                a = i * tau / 8
                k.drum(
                    DARK,
                    (s * (u + r * 1.155), y + r * 0.55 * cos(a), z + r * 0.55 * sin(a)),
                    0.06 * r,
                    0.041,
                    "x",
                    count=8,
                )
    k.group = "04 Hydraulic gauntlets"
    k.shell(
        IRON,
        [
            (-1.53, 0.114, -1.08, -0.835, x),
            (-1.09, 0.205, -1.025, -0.578, x),
            (-0.26, 0.245, -0.926, -0.318, x),
            (0.09, 0.219, -0.79, -0.36, x),
        ],
        0.027,
        0.23,
    )
    k.shell(
        LIGHT,
        [
            (-1.42, 0.102, -0.89, -0.766, x),
            (-0.89, 0.194, -0.59, -0.46, x),
            (-0.22, 0.188, -0.43, -0.277, x),
        ],
        0.019,
        0.21,
    )
    for t in (-1, 1):
        k.beam(
            OXIDE,
            (x + t * 0.148, -1.23, -0.907),
            (x + t * 0.22, -0.25, -0.674),
            0.064,
            0.084,
            0.008,
        )
        if k.fine:
            k.beam(
                DARK,
                (x + t * 0.177, -1.05, -0.847),
                (x + t * 0.245, -0.246, -0.601),
                0.053,
                0.133,
                0.008,
            )
            k.beam(
                "Pearl",
                (x + t * 0.187, -1.01, -0.85),
                (x + t * 0.265, -0.273, -0.618),
                0.045,
                0.044,
                0.006,
            )
    for mat, y, r, length in (
        (DARK, -1.584, 0.101, 0.32),
        ("Pearl", -1.69, 0.068, 0.29),
        (OXIDE, -1.5, 0.134, 0.097),
    ):
        k.drum(mat, (x, y, -0.98), r, length, "y")
    if k.fine:
        for i in range(5):
            y = -0.79 + i * 0.103
            k.box(IRON, (x, y, -0.411 + i * 0.028), (0.287, 0.037, 0.045), 0.006)
            k.drum(OXIDE, (x + s * 0.128, y, -0.382 + i * 0.028), 0.014, 0.026, count=8)
    k.group = "05 Grippers"
    for t in (-1, 1):
        # Opposing dog-leg jaws, with a gap between the hardened tips.
        def jaw(y, z):
            return (x, y, -0.98 + t * z)

        k.beam(IRON, jaw(-1.82, 0.01), jaw(-2.036, 0.255), 0.115, 0.108, 0.014)
        k.beam(LIGHT, jaw(-2, 0.245), jaw(-2.538, 0.097), 0.085, 0.085, 0.012)
        k.beam(DARK, jaw(-2.47, 0.117), jaw(-2.627, 0.047), 0.081, 0.073, 0.011)
        if k.fine:
            k.drum(OXIDE, jaw(-2.035, 0.25), 0.07, 0.138, "x", count=16)
            k.beam(OXIDE, jaw(-2.057, 0.185), jaw(-2.39, 0.097), 0.049, 0.043, 0.007)
            for i in range(5):
                k.box(
                    IRON, jaw(-2.46 - i * 0.03, 0.076 - i * 0.012), (0.068, 0.02, 0.037)
                )


def build(fine):
    k = Dock(fine, 910)
    chassis(k)
    for s in (-1, 1):
        arm(k, s)
    k.group = "06 Impulse pod"
    k.drum(DARK, (0, 1.09, 0.35), 0.234, 1.35, "y")
    k.drum(IRON, (0, 1.39, 0.35), 0.32, 0.7, "y", 0.024)
    for i in range(4):
        k.ring(LIGHT, (0, 1.17 + i * 0.136, 0.35), 0.349, 0.286, 0.057, "y")
    k.motor(0, 2.35, 0.35, 0.362)
    k.lathe(
        "Drive",
        (0, 2.35, 0.35),
        "y",
        [(-0.025, 0.437), (0.097, 0.39), (0.18, 0.29), (0.16, 0.23), (-0.025, 0.32)],
        48,
    )
    k.drum("Signal", (0, 2.48, 0.35), 0.306, 0.14, "y", count=48)
    return k

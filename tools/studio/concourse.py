"""Independent station sets in metres. Project only the interactive stations.

The visual studies share flight hardware, ceramic cladding and lighting.
Everything else is built here, including the doors, deck and console furniture.
"""

from math import cos, sin, tau
from random import Random

from .parts import Kit

FOCAL = 464.0
HORIZON = 206.0
EYE = 2.55


def point(u, v, depth):
    return (u - 320) * depth / FOCAL, depth, EYE + (HORIZON - v) * depth / FOCAL


def screen(k, finish, u, v, depth, w, h, thickness=0.02, radius=0):
    x, y, z = point(u, v, depth)
    k.box(
        finish,
        (x, y + thickness / 2, z),
        (w * depth / FOCAL, thickness, h * depth / FOCAL),
        radius,
    )


def cabinet(k, u, v, d, w, h, suspended=False):
    """Seat a flat instrument face in a layered metal bezel."""
    k.group = "Instruments"
    screen(k, "Charcoal", u, v, d + 0.075, w + 12, h + 13, 0.23, 0.04)
    screen(k, "Aluminium", u, v, d + 0.042, w + 8, h + 9, 0.09, 0.023)
    screen(k, "Rubber", u, v, d + 0.022, w + 6, h + 7, 0.07, 0.018)
    screen(k, "Screen", u, v, d, w, h, 0.033, 0.009)
    screen(k, "Copper", u - w * 0.24, v + h * 0.5 + 2, d - 0.005, w * 0.26, 1.18)
    for x in (-1, 1):
        for y in (-1, 1):
            k.drum(
                "Nickel",
                point(u + x * (w / 2 + 2), v + y * (h / 2 + 2), d + 0.008),
                0.008,
                0.035,
                "y",
                count=8,
            )
    for i in range(3):
        screen(
            k,
            "Ice" if i == 0 else "Nickel",
            u + w * 0.5 - 4 - 2.6 * i,
            v + h * 0.5 + 2,
            d - 0.005,
            1.45,
            0.76,
        )
    x, y, z = point(u, v - h / 2, d)
    if suspended:
        for s in (-1, 1):
            k.beam(
                "Steel",
                (x + 0.22 * s, y + 0.16, z),
                (x + 0.22 * s, y + 0.45, 6.4),
                0.12,
                0.21,
                0.014,
            )
        k.beam("Copper", (x, y + 0.16, z), (x, y + 0.45, 6.4), 0.051, 0.15, 0.01)


def flooring(k):
    rng = Random(488)
    k.group = "Floor"
    k.box("Rubber", (0, 9, -0.16), (21, 18, 0.23))
    for j in range(13):
        for i in range(-6, 7):
            x, y = i * 1.4, 0.69 + j * 1.38
            k.box(
                rng.choice(("Deck", "Deck", "Deck", "Iron")),
                (x, y, -0.058),
                (1.378, 1.355, 0.112),
                0.019,
            )
            if i % 3 == 0 and j % 2 == 0:
                for dx in (-0.59, 0.59):
                    k.box(
                        "Rubber", (x + dx, y - 0.51, 0.002), (0.07, 0.14, 0.009), 0.003
                    )
    k.group = "Traffic lines"
    for s in (-1, 1):
        for b in (2.06, 5.55):
            for j in range(10):
                x, y = s * b, 1.04 + 1.365 * j
                k.box("Nickel", (x, y, 0.004), (0.162, 1.34, 0.013), 0.004)
                k.box("Rubber", (x, y, 0.015), (0.118, 1.31, 0.016), 0.006)
                k.box("Amber" if b < 3 else "Ice", (x, y, 0.023), (0.044, 0.73, 0.012))
                for t in (-1, 1):
                    k.box("Copper", (x, y + 0.532 * t, 0.023), (0.085, 0.112, 0.012))
            for j in range(4):
                k.box(
                    "Ochre",
                    (s * (b - 0.234), 4.27 + j * 3.13, 0.003),
                    (0.15, 1.24, 0.013),
                )
        for j in range(6):
            k.box("Ivory", (s * 3.7, 11.6 + j * 0.22, 0.01), (2.0, 0.065, 0.01))
    k.drum("Rubber", (-0.32, 5.8, 0.011), 1.987, 0.027, count=96)
    k.ring("Nickel", (-0.32, 5.8, 0.03), 1.94, 1.91, 0.023, count=96)
    k.ring("Ochre", (-0.32, 5.8, 0.026), 1.795, 1.776, 0.027, count=96)
    for i in range(48):
        a = tau * i / 48
        k.box(
            "White" if i % 4 else "Gold",
            (-0.32 + 1.85 * cos(a), 5.8 + 1.85 * sin(a), 0.035),
            (0.056, 0.07 if i % 4 else 0.14, 0.013),
            yaw=a,
        )


def portal(k, x, y, name, light):
    k.group = name
    w, h = 1.376, 3.247

    def frame(w, h, depth):
        return [
            (x + u, y + depth, z)
            for u, z in [
                (-w, 0),
                (-w, h - 0.545),
                (-w + 0.56, h),
                (w - 0.56, h),
                (w, h - 0.545),
                (w, 0),
            ]
        ]

    for width, height, depth, finish, size in (
        (w + 0.35, h + 0.34, 0.32, "Steel", 0.57),
        (w + 0.13, h + 0.14, 0.03, "Aluminium", 0.28),
        (w + 0.04, h + 0.03, -0.025, "Charcoal", 0.16),
        (w, h, 0.058, light, 0.055),
        (w - 0.08, h - 0.067, 0.28, "Nickel", 0.135),
        (w - 0.24, h - 0.22, 0.75, "Steel", 0.17),
    ):
        path = frame(width, height, depth)
        for a, b in zip(path, path[1:]):
            k.beam(finish, a, b, size, size, 0.011 if size < 0.1 else 0.04)
    for s in (-1, 1):
        k.box("Iron", (x + 1.555 * s, y + 0.73, 1.65), (0.63, 1.58, 3.3), 0.055)
        k.box("Charcoal", (x + 0.645 * s, y + 1.128, 1.58), (1.275, 0.32, 3.18), 0.068)
        k.box("Aluminium", (x + 0.636 * s, y + 0.934, 1.64), (1.19, 0.15, 2.93), 0.085)
        k.box("Iron", (x + 0.642 * s, y + 0.824, 1.73), (1.09, 0.116, 2.46), 0.079)
        k.box("Steel", (x + 0.64 * s, y + 0.743, 1.96), (0.894, 0.093, 1.53), 0.038)
        k.box("Glass", (x + 0.638 * s, y + 0.682, 2.16), (0.756, 0.078, 0.79), 0.031)
        k.box("Copper", (x + 0.176 * s, y + 0.667, 1.064), (0.046, 0.05, 1.26), 0.009)
        k.box(light, (x + 0.094 * s, y + 0.655, 1.87), (0.025, 0.03, 1.96))
        k.box("Rubber", (x + 1.618 * s, y - 0.093, 1.57), (0.258, 0.28, 1.46), 0.034)
        for j in range(5):
            k.box(
                "Nickel",
                (x + 1.618 * s, y - 0.26, 1.24 + 0.17 * j),
                (0.184, 0.128, 0.088),
                0.013,
            )
        for j in range(4):
            k.box(
                light,
                (x + 1.636 * s, y - 0.208, 0.43 + 0.105 * j),
                (0.097, 0.064, 0.039),
            )
    k.box("Rubber", (x, y - 0.02, h + 0.29), (1.53, 0.45, 0.26), 0.055)
    k.box(light, (x, y - 0.26, h + 0.29), (1.23, 0.052, 0.061))
    k.box("Charcoal", (x, y + 0.63, 3.59), (4.18, 1.47, 0.71), 0.058)
    k.box("Rubber", (x, y, 0.034), (2.57, 1.12, 0.066))
    k.box("Nickel", (x, y - 0.52, 0.069), (2.51, 0.11, 0.035))
    for i in range(24):
        k.box(
            "Steel",
            (x + (i - 11.5) * 0.103, y + 0.07, 0.075),
            (0.059, 0.83, 0.038),
            0.009,
        )


def ports(k):
    k.group = "Observation well"
    # A deep window beyond two airlocks. The offset runway to the right
    # continues behind the bulkhead into the maintenance bay.
    k.box("Iron", (0, 14.1, 0.81), (7.6, 0.77, 1.62), 0.06)
    for side in (-1, 1):
        k.box("Steel", (side * 4.92, 14.18, 4.69), (3.93, 1.4, 1.86), 0.11)
        k.box("Charcoal", (side * 8.56, 14.16, 3.38), (3.85, 1.13, 6.83), 0.095)
        k.box("Iron", (side * 3.1, 14.18, 3.15), (1.14, 1.25, 6.22), 0.084)
    portal(k, -5.07, 13.43, "Transit lock", "Amber")
    portal(k, 5.12, 13.45, "Flight lock", "Ice")
    k.group = "Observation well"
    for s in (-1, 1):
        x = 2.83 * s
        for offset, mat, w in [
            (0.17, "Iron", 0.54),
            (0.02, "Aluminium", 0.26),
            (-0.093, "White", 0.075),
        ]:
            k.beam(
                mat,
                (x + s * offset, 13.04, 1.31),
                (x * 1.33 + s * offset, 13.4, 6.1),
                w,
                0.29,
                0.016,
            )
        for j in range(7):
            k.box(
                "Steel",
                (s * (3.148 + j * 0.129), 12.96, 2.15 + 0.45 * j),
                (0.24, 0.18, 0.318),
                0.022,
            )
        for i in range(2):
            k.drum(
                "Nickel", (s * (7.23 + i * 0.359), 13.31, 3.24), 0.131, 6.4, bevel=0.013
            )
            for j in range(7):
                k.drum(
                    "Steel",
                    (s * (7.23 + i * 0.359), 13.31, 0.33 + j * 0.92),
                    0.164,
                    0.194,
                    bevel=0.013,
                )
        for j in range(5):
            k.box(
                "Aluminium",
                (s * 8.49, 13.34, 0.65 + 1.19 * j),
                (1.13, 0.35, 1.15),
                0.069,
            )
            k.box("Iron", (s * 8.49, 13.1, 0.65 + 1.19 * j), (0.88, 0.22, 0.83), 0.035)
        k.box("White", (s * 5.12, 13.17, 4.9), (2.41, 0.16, 0.081))
        k.box("Iron", (s * 5.12, 13.246, 4.242), (2.82, 0.219, 0.804), 0.079)
        k.box("Rubber", (s * 5.12, 13.081, 4.24), (2.57, 0.196, 0.61), 0.031)
    for z in [1.19, 1.59, 5.66]:
        k.box("Steel", (0, 13.42, z), (7.18, 0.507, 0.25), 0.03)
        k.box("Copper", (0, 13.104, z + 0.055), (6.994, 0.17, 0.037), 0.012)
    for x in (-1.74, 1.74):
        k.beam(
            "Steel",
            (x * 0.85, 13.839, 1.63),
            (x * 1.05, 13.94, 6.14),
            0.095,
            0.129,
            0.014,
        )
    for i in range(7):
        x = 1.03 * (i - 3)
        k.box("Charcoal", (x, 13.22, 0.74), (0.997, 0.626, 0.95), 0.043)
        for j in range(5):
            k.box(
                "Nickel", (x, 12.879, 0.555 + 0.097 * j), (0.696, 0.093, 0.049), 0.011
            )
        k.box("Ice", (x, 12.84, 1.12), (0.491, 0.035, 0.034))


def ribs(k):
    rng = Random(916)
    k.group = "Pressure ribs"
    k.box("Charcoal", (0, 7.55, 6.5), (18, 16, 0.37))
    for x in range(-5, 6):
        for j in range(5):
            k.box(
                "Iron" if x % 2 else "Steel",
                (x * 1.48, 1.51 + 2.91 * j, 6.283),
                (1.44, 2.83, 0.13),
                0.022,
            )
    for s in (-1, 1):
        k.box("Steel", (s * 8.1, 7.52, 2.92), (0.55, 15, 6.75))
        for z in (1.9, 2.1, 4.32, 4.61):
            k.drum(
                "Copper" if z < 2 else "Aluminium", (s * 7.5, 7.24, z), 0.09, 14, "y"
            )
        for j in range(4):
            x, y = s * (1.31 + j * 0.51), 7.51
            k.drum("Steel" if j else "Copper", (x, y, 6.05), 0.084, 13.12, "y")
            for m in range(7):
                k.drum(
                    "Nickel", (x, 1.56 + m * 1.88, 6.05), 0.105, 0.147, "y", bevel=0.008
                )
    for y in (3.3, 6.15, 9.17, 12.12):
        for s in (-1, 1):
            path = [
                (s * 7.21, y, 0.05),
                (s * 7.21, y, 3.71),
                (s * 5.302, y, 5.97),
                (0, y, 5.97),
            ]
            for a, b in zip(path, path[1:]):
                for dy, finish, w in [
                    (0.18, "Steel", 0.39),
                    (-0.12, "Aluminium", 0.224),
                    (-0.215, "Iron", 0.115),
                ]:
                    k.beam(
                        finish, (a[0], y + dy, a[2]), (b[0], y + dy, b[2]), w, w, 0.023
                    )
            for i in range(8):
                k.box(
                    "Nickel",
                    (s * (0.46 + i * 0.604), y - 0.021, 5.81),
                    (0.29, 0.76, 0.134),
                    0.019,
                )
        k.box("Charcoal", (0, y - 0.12, 5.691), (2.0, 1.125, 0.157), 0.04)
        k.box("White", (0, y - 0.12, 5.604), (1.449, 0.79, 0.053), 0.023)
        for i in range(7):
            k.box(
                "Steel", (-0.63 + i * 0.21, y - 0.12, 5.574), (0.032, 0.83, 0.04), 0.007
            )
    for i in range(40):
        x = rng.uniform(-4.9, 4.9)
        y = rng.uniform(9.37, 11.968)
        k.box("Steel", (x, y, 6.176), (0.134, rng.uniform(0.4, 1.563), 0.36), 0.016)


def chart_table(k):
    k.group = "Navigational pedestal"
    x, y = -0.32, 5.8
    for finish, z, r, h in (
        ("Steel", 0.114, 1.435, 0.167),
        ("Copper", 0.21, 1.347, 0.087),
        ("Iron", 0.325, 1.264, 0.19),
        ("Ice", 0.448, 1.18, 0.049),
        ("Rubber", 0.814, 1.105, 0.712),
        ("Aluminium", 1.143, 1.219, 0.119),
        ("Steel", 1.308, 1.296, 0.25),
        ("Ochre", 1.465, 1.334, 0.137),
        ("Nickel", 1.532, 1.367, 0.047),
        ("Charcoal", 1.581, 1.314, 0.079),
        ("Glass", 1.628, 0.92, 0.023),
    ):
        k.drum(finish, (x, y, z), r, h, count=64, bevel=min(0.024, h * 0.28))
    for mat, r, z, w in [
        ("Ice", 0.9, 1.65, 0.022),
        ("Aluminium", 0.961, 1.64, 0.057),
        ("Copper", 0.765, 1.661, 0.035),
        ("Azure", 0.664, 1.674, 0.013),
        ("Ice", 0.42, 1.68, 0.014),
        ("White", 0.24, 1.689, 0.025),
    ]:
        k.ring(mat, (x, y, z), r, r - w, 0.041, count=96, bevel=0.004)
    k.drum("Azure", (x, y, 1.68), 0.171, 0.071, count=48)
    for i in range(20):
        a = tau * (i + 0.5) / 20

        def block(name, depth, z, radial, w, h, bevel=0.014):
            k.box(
                name,
                (x + cos(a) * depth, y + sin(a) * depth, z),
                (radial, w, h),
                bevel,
                yaw=a,
            )

        block("Iron", 1.137, 0.802, 0.162, 0.316, 0.744, 0.044)
        block("Steel", 1.213, 0.881, 0.138, 0.243, 0.564, 0.024)
        block("Charcoal", 1.287, 0.792, 0.03, 0.136, 0.281, 0.011)
        for j in range(5):
            block("Nickel", 1.318, 0.692 + j * 0.046, 0.047, 0.107, 0.016, 0.004)
        block("Copper", 1.312, 1.057, 0.061, 0.104, 0.069, 0.009)
        block("Steel", 1.177, 1.625, 0.34, 0.33, 0.063, 0.019)
        block("Rubber", 1.194, 1.658, 0.255, 0.252, 0.022, 0.008)
        for j in range(3):
            block(
                "Ice" if i % 3 == 1 else "Nickel",
                1.116 + j * 0.062,
                1.67,
                0.021,
                0.173,
                0.008,
                0.002,
            )
        block("Rubber", 1.315, 1.258, 0.062, 0.306, 0.124, 0.016)
        block(
            "White" if i % 4 == 0 else "Azure", 1.352, 1.277, 0.023, 0.236, 0.028, 0.006
        )
    for s in (-1, 1):
        for j in range(3):
            xx = x + s * (0.83 + j * 0.122)
            k.beam("Nickel", (xx, 5.386, 0.628), (xx, 5.32, 1.375), 0.061, 0.061, 0.008)
        k.beam(
            "Steel",
            (x + s * 0.905, 5.102, 0.724),
            (x + s * 0.91, 4.609, 1.471),
            0.158,
            0.139,
            0.012,
        )
    cabinet(k, 215, 313, 4.42, 51, 40)
    cabinet(k, 304, 314, 4.294, 65, 39)
    cabinet(k, 372, 315, 4.39, 44, 38)
    # A fixed pressure gauge next to the two live navigation readouts.
    for i, r in enumerate((12.5, 10.5, 6.3, 2.7)):
        unit = 4.372 / FOCAL
        k.ring(
            ("Azure", "Ice", "Steel", "Frost")[i],
            point(368, 315, 4.372),
            unit * r,
            unit * (r - (1.4 if i == 1 else 0.58)),
            0.003,
            "y",
            count=48,
        )
    for row in range(10):
        screen(
            k, "Amber" if row < 2 else "Ice", 386.5, 304 + 2.43 * row, 4.372, 5.1, 1.05
        )
    for i in range(4):
        screen(k, "Copper" if i == 3 else "Frost", 356 + 6 * i, 330.4, 4.372, 4.9, 0.94)


def desk(k):
    k.group = "Pilot console"
    x, y, z = point(560, 355, 3.54)
    # Sit the two touch surfaces in a waist-high mechanical housing.
    k.box("Charcoal", (x, 3.83, 0.76), (1.766, 0.642, 1.5), 0.076)
    k.box("Steel", (x, 3.734, 1.30), (1.646, 0.562, 0.884), 0.043)
    k.box("Iron", (x, 3.674, 1.348), (1.61, 0.462, 0.74), 0.059)
    k.box("Copper", (x, 3.523, 1.692), (1.537, 0.199, 0.033), 0.012)
    k.box("Rubber", (x, 3.669, 0.737), (1.576, 0.482, 0.088), 0.011)
    for dx in (-0.748, 0, 0.748):
        k.box("Nickel", (x + dx, 3.591, 0.488), (0.091, 0.408, 0.764), 0.026)
        k.box("Iron", (x + dx, 3.638, 0.951), (0.105, 0.462, 0.713), 0.015)
    for i in range(10):
        k.box(
            "Nickel", (x - 0.638 + i * 0.056, 3.49, 0.765), (0.016, 0.279, 0.347), 0.004
        )
    for i in range(11):
        k.box(
            "Rubber", (x - 0.61 + i * 0.119, 3.281, 0.922), (0.106, 0.194, 0.153), 0.011
        )
        k.box(
            "Gold" if i % 3 == 0 else "Ivory",
            (x - 0.61 + i * 0.119, 3.179, 0.94),
            (0.083, 0.036, 0.054),
            0.007,
        )
    k.box("Charcoal", (x, 3.409, 0.788), (1.376, 0.301, 0.211), 0.021)
    for i in range(3):
        xx = x + 0.233 + i * 0.152
        k.drum("Steel", (xx, 3.243, 0.762), 0.063, 0.087, "y", bevel=0.009)
        k.ring(
            "Ice" if i == 0 else "Copper", (xx, 3.193, 0.762), 0.039, 0.034, 0.018, "y"
        )
        k.drum("Iron", (xx, 3.195, 0.762), 0.026, 0.023, "y")
    for i in range(14):
        screen(k, "Ice" if i < 10 else "Iron", 550 + i * 5.4, 318.5, 3.412, 3.76, 0.93)
    cabinet(k, 508, 358, 3.305, 69, 55)
    cabinet(k, 598, 369, 3.305, 71, 58)
    k.group = "Public information"
    # A solid pedestal with side-mounted conduits below the kiosk.
    x, y, _ = point(54, 246, 5.46)
    for height, w, d, h, finish in (
        (0.077, 1.391, 0.815, 0.146, "Charcoal"),
        (0.175, 1.231, 0.734, 0.078, "Nickel"),
        (0.951, 1.053, 0.536, 1.487, "Steel"),
        (1.468, 1.364, 0.673, 0.16, "Iron"),
        (1.606, 1.438, 0.651, 0.117, "Aluminium"),
    ):
        k.box(finish, (x, y, height), (w, d, h), 0.023)
    for s in (-1, 1):
        k.box("Copper", (x + s * 0.376, y - 0.287, 0.865), (0.039, 0.063, 1.264), 0.009)
        for i in range(3):
            u, v = x + s * 0.566, y + (i - 1) * 0.113
            k.drum("Rubber" if i == 1 else "Nickel", (u, v, 0.8), 0.05, 1.27)
            for z in (0.313, 1.305):
                k.drum("Iron", (u, v, z), 0.065, 0.112, bevel=0.008)
        k.box(
            "Charcoal", (x + 0.184 * s, y - 0.291, 0.772), (0.317, 0.113, 0.982), 0.026
        )
        for i in range(11):
            k.box(
                "Steel",
                (x + 0.184 * s, y - 0.363, 0.382 + 0.079 * i),
                (0.215, 0.047, 0.039),
                0.007,
            )
    k.box("Ice", (x, y - 0.351, 1.462), (0.682, 0.04, 0.018))
    screen(k, "Steel", 57, 244, 5.21, 139, 112, 0.542, 0.072)
    screen(k, "Aluminium", 56, 227, 5.014, 133, 72, 0.229, 0.038)
    cabinet(k, 32, 228, 4.918, 43, 37)
    cabinet(k, 91, 226, 4.918, 36, 37)
    for v in range(8):
        screen(k, "Nickel", 56, 263 + 3 * v, 5.041, 91, 1.43, 0.214)
    screen(k, "Copper", 55, 291, 4.916, 122, 3.4, 0.279)
    for args in [
        (73, 45, 7.04, 124, 62),
        (429, 96, 10.17, 67, 37),
        (597, 67, 8.15, 76, 51),
    ]:
        cabinet(k, *args, True)
    screen(k, "Steel", 515, 55, 9.764, 68, 26, 0.334, 0.047)
    screen(k, "White", 515, 55, 9.686, 49, 6, 0.155, 0.016)


def alpha():
    k = Kit(True)
    flooring(k)
    ports(k)
    ribs(k)
    chart_table(k)
    desk(k)
    return k

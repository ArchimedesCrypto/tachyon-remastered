"""Wayfinding relay 12. A three-arm beacon using the Kite study's original finishes."""

from math import cos, sin, pi, tau

from .parts import Kit


def radial(theta, radius, z):
    return (radius * cos(theta), radius * sin(theta), z)


def collar(k):
    k.group = "01 Array"
    # Three sweep arms come together at a pair of open segmented hoops.
    for z in (-0.16, 0.16):
        k.ring("Titanium", (0, 0, z), 3.77, 3.63, 0.14, bevel=0.023, count=72)
        k.ring("Drive", (0, 0, z), 3.82, 3.773, 0.048, bevel=0.006, count=72)
    for i in range(3):
        a = tau * i / 3 + pi / 2

        def radial_box(finish, radius, z, width, length, height, bevel=0):
            k.box(finish, radial(a, radius, z), (length, width, height), bevel, a)

        radial_box("Ink", 2.5, 0, 0.49, 3.168, 0.429, 0.056)
        radial_box("Pearl", 2.728, 0.145, 0.381, 2.492, 0.225, 0.044)
        radial_box("Copper", 2.06, 0.245, 0.41, 0.384, 0.061, 0.014)
        radial_box("Ink", 3.655, 0, 0.937, 0.819, 1.119, 0.091)
        radial_box("Ceramic", 3.75, 0.31, 1.063, 0.75, 0.643, 0.084)
        radial_box("Lagoon", 3.79, -0.45, 0.978, 0.707, 0.529, 0.054)
        radial_box("Copper", 4.116, 0.174, 0.826, 0.087, 0.381, 0.016)
        radial_box("Signal", 4.17, 0.175, 0.658, 0.034, 0.083, 0.008)
        for side in (-1, 1):
            k.beam("Ink", radial(a, 1.011, side * 1.693), radial(a, 3.826, side * 0.262), 0.152, 0.168, 0.024)
            k.beam(
                "Titanium", radial(a, 1.513, side * 1.471), radial(a, 2.913, side * 0.762), 0.197, 0.214, 0.027
            )
            if k.fine:
                for q in (-1, 1):
                    k.beam(
                        "Titanium",
                        radial(a + q * 0.2, 1.14, side * 0.185),
                        radial(a + q * 0.178, 3.68, side * 0.181),
                        0.044,
                        0.059,
                        0.01,
                    )
                for j in range(4):
                    rr = 1.388 + j * 0.478
                    k.beam(
                        "Copper",
                        radial(a, rr, side * 0.116),
                        radial(a, rr + 0.212, side * (1.409 - 0.233 * j)),
                        0.071,
                        0.066,
                        0.008,
                    )
        if k.fine:
            k.vent(radial(a, 3.741, 0.639), 0.541, 0.779, 6, a)
            for j in range(4):
                radial_box("Titanium", 1.397 + 0.212 * j, -0.211, 0.416, 0.069, 0.061, 0.008)
        center = radial(a, 3.747, 0.728)
        k.drum("Ink", center, 0.176, 0.278, bevel=0.021, count=16)
        k.drum("Signal", radial(a, 3.747, 0.884), 0.113, 0.104, bevel=0.022, count=16)
    if k.fine:
        for i in range(36):
            a = tau * i / 36
            collar_color = "Copper" if i % 3 == 0 else "Ink"
            k.box(collar_color, radial(a, 3.708, 0), (0.182, 0.143, 0.448), 0.017, a)
            if i % 4 != 2:
                k.box("Lagoon", radial(a + 0.0873, 3.724, 0), (0.161, 0.469, 0.161), 0.024, a + 0.0873)
            if i % 6 == 0:
                k.box("Signal", radial(a, 3.816, 0), (0.047, 0.129, 0.22), 0.008, a)


def spindle(k):
    k.group = "02 Pressure vessel"
    k.lathe(
        "Ink",
        (0, 0, 0),
        "z",
        [(-2.526, 0.589), (-1.679, 1.033), (-1.478, 1.128), (0.951, 1.131), (1.439, 0.937), (2.161, 0.701)],
        24,
        0.035,
        False,
    )
    for z, r, length, mat in [
        (-2.394, 0.749, 0.286, "Titanium"),
        (-2.175, 0.934, 0.144, "Copper"),
        (-1.863, 1.17, 0.438, "Ceramic"),
        (-1.545, 1.218, 0.176, "Lagoon"),
        (-1.328, 1.261, 0.169, "Titanium"),
        (-1.177, 1.197, 0.106, "Drive"),
        (1.125, 1.142, 0.179, "Copper"),
        (1.393, 1.094, 0.256, "Pearl"),
        (1.735, 0.945, 0.357, "Lagoon"),
        (2.00, 0.777, 0.169, "Titanium"),
    ]:
        k.drum(mat, (0, 0, z), r, length, bevel=0.025, count=24)
    for i in range(8):
        a = tau * i / 8
        if i != 6:
            k.box("Ceramic", radial(a, 1.139, -0.062), (0.123, 0.764, 1.828), 0.042, a)
            k.box("Lagoon", radial(a, 1.216, 0.015), (0.088, 0.501, 1.331), 0.022, a)
            k.box("Pearl", radial(a, 1.248, -0.358), (0.12, 0.49, 0.263), 0.016, a)
            if k.fine:
                for j in range(6):
                    k.box("Ink", radial(a, 1.266, 0.006 + 0.091 * j), (0.049, 0.431, 0.037), 0.007, a)
                k.box("Copper", radial(a, 1.274, -0.359), (0.089, 0.375, 0.057), 0.009, a)
        if k.fine:
            k.beam(
                "Titanium",
                radial(a + 0.392, 1.152, -1.227),
                radial(a + 0.392, 1.152, 1.151),
                0.079,
                0.085,
                0.014,
            )
            k.beam("Ink", radial(a, 0.853, 1.684), radial(a, 0.753, 2.604), 0.095, 0.104, 0.015)
    k.group = "03 Optical head"
    k.drum("Titanium", (0, -1.053, 0), 0.618, 0.624, "y", 0.06, 32)
    k.ring("Ink", (0, -1.393, 0), 0.644, 0.438, 0.31, "y", 0.038, 32)
    k.ring("Copper", (0, -1.549, 0), 0.542, 0.404, 0.097, "y", 0.013, 32)
    k.drum("Glass", (0, -1.51, 0), 0.412, 0.127, "y", 0.04, 32)
    k.ring("Drive", (0, -1.581, 0), 0.286, 0.243, 0.036, "y", 0.003, 24)
    k.drum("Drive", (0, -1.583, 0), 0.079, 0.023, "y", 0.005, 16)
    if k.fine:
        for i in range(12):
            a = tau * i / 12
            k.drum("Titanium", (0.598 * cos(a), -1.566, 0.598 * sin(a)), 0.026, 0.047, "y", 0.004, 8)
    k.group = "04 Terminal"
    k.drum("Ink", (0, 0, -3.111), 0.358, 1.668, bevel=0.016)
    k.drum("Titanium", (0, 0, -3.213), 0.396, 0.776, bevel=0.026)
    k.drum("Lagoon", (0, 0, -3.768), 0.516, 0.24, bevel=0.051)
    k.lathe(
        "Ceramic",
        (0, 0, -4),
        "z",
        [(-0.164, 0.939), (-0.02, 0.941), (0.283, 0.531), (0.02, 0.327), (-0.125, 0.528)],
        28,
        0.022,
    )
    k.ring("Copper", (0, 0, -4.199), 0.914, 0.824, 0.122, bevel=0.013)
    k.drum("Drive", (0, 0, -4.099), 0.463, 0.105, bevel=0.016)
    for i in range(4):
        a = tau * i / 4
        k.beam("Ink", radial(a, 0.739, -2.449), radial(a, 0.558, -3.978), 0.123, 0.143, 0.014)
        if k.fine:
            k.beam("Copper", radial(a, 0.698, -2.702), radial(a, 0.596, -3.466), 0.138, 0.159, 0.017)


def lamp(k):
    k.group = "05 Lantern"
    k.drum("Ink", (0, 0, 2.312), 0.637, 0.866, bevel=0.04, count=16)
    k.drum("Pearl", (0, 0, 2.468), 0.702, 0.444, bevel=0.046, count=16)
    k.drum("Copper", (0, 0, 2.724), 0.678, 0.116, bevel=0.017, count=16)
    k.drum("Glass", (0, 0, 3.318), 0.518, 1.183, bevel=0.058)
    k.drum("Drive", (0, 0, 3.392), 0.432, 1.108, bevel=0.048)
    for z in (2.91, 3.72):
        k.ring("Drive", (0, 0, z), 0.553, 0.487, 0.072, bevel=0.01, count=24)
    for i in range(6):
        a = tau * i / 6
        k.beam("Titanium", radial(a, 0.566, 2.707), radial(a, 0.566, 3.967), 0.082, 0.073, 0.011)
    k.drum("Lagoon", (0, 0, 3.979), 0.635, 0.268, bevel=0.029, count=16)
    k.drum("Ink", (0, 0, 4.128), 0.486, 0.126, bevel=0.03, count=16)
    k.drum("Titanium", (0, 0, 4.588), 0.137, 0.944, bevel=0.014, count=12)
    k.drum("Copper", (0, 0, 4.873), 0.207, 0.159, bevel=0.019, count=12)
    k.drum("Signal", (0, 0, 5.033), 0.189, 0.234, bevel=0.039, count=12)
    if k.fine:
        for i in range(8):
            k.drum("Titanium", (0, 0, -2.607 - i * 0.094), 0.503, 0.044, bevel=0.006, count=16)
        for i in range(3):
            a = tau * i / 3 + 0.522
            k.beam("Titanium", radial(a, 0.55, 2.069), radial(a, 0.982, 4.146), 0.047, 0.044, 0.007)
            k.drum("Signal", radial(a, 0.981, 4.154), 0.044, 0.11, bevel=0.007, count=10)


def build(fine):
    k = Kit(fine)
    spindle(k)
    collar(k)
    lamp(k)
    return k

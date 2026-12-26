"""Ribbed shock caps and a four-post guard around a plasma cell."""

from math import cos, sin, tau

from .ordnance import Store, TILING as TILING, enamel


def dress(paints):
    enamel(paints, 431, "ffab39", 0.37)


def build(fine):
    k = Store(fine)
    k.group = "Containment"
    k.lathe(
        "Drive",
        (0, 0, 0),
        "z",
        [(-1.12, 0.395), (-0.81, 0.514), (-0.51, 0.544), (0.51, 0.544), (0.81, 0.514), (1.12, 0.395)],
        48,
        loop=False,
    )
    for i in range(16):
        a = tau * i / 16
        k.tile("Ink", "z", a, 0, 0.036, 1.95, 0.5, 0.56)
        if fine:
            k.tile("Pearl", "z", a, 0, 0.014, 1.561, 0.552, 0.568)
    for s in (-1, 1):
        k.group = "Containment"
        for mat, z, radius, h in [
            ("Pearl", 0.777, 0.622, 0.048),
            ("Ink", 0.947, 0.698, 0.286),
            ("Titanium", 0.849, 0.687, 0.061),
            ("Vermilion", 0.944, 0.713, 0.063),
            ("Ink", 1.365, 1.026, 0.57),
            ("Ochre", 1.272, 1.052, 0.206),
            ("Titanium", 1.546, 1.074, 0.188),
            ("Titanium", 1.686, 0.861, 0.101),
            ("Ink", 1.744, 0.664, 0.069),
            ("Glass", 1.779, 0.457, 0.036),
            ("Signal", 1.796, 0.333, 0.042),
        ]:
            k.drum(mat, (0, 0, s * z), radius, h, count=48)
        for z in (0.093, 0.523, 0.714):
            k.ring("Ink", (0, 0, s * z), 0.587, 0.478, 0.041, count=36)
        for z in (1.091, 1.166, 1.398, 1.466):
            k.ring("Titanium", (0, 0, s * z), 1.099, 0.99, 0.041, count=48)
        k.ring("Ochre", (0, 0, s * 1.783), 0.525, 0.408, 0.099, count=48)
        k.studs("z", s * 1.736, 0.756, 0.024, 16)
        if fine:
            for j in range(32):
                a = tau * j / 32
                k.tile("Ink", "z", a, s * 1.546, 0.135, 0.124, 1.038, 1.08, 0.009)
                k.tile("Titanium", "z", a, s * 1.546, 0.072, 0.105, 1.07, 1.101, 0.009)
                if j % 8 < 4:
                    k.panel(
                        "Ink",
                        "z",
                        a,
                        [
                            (-0.085, s * 1.196),
                            (-0.012, s * 1.196),
                            (0.085, s * 1.367),
                            (0.012, s * 1.367),
                        ],
                        1.032,
                        1.059,
                    )
            for j in range(8):
                k.tile("Titanium", "z", tau * j / 8, s * 0.912, 0.167, 0.326, 0.61, 0.775, 0.021)
    k.group = "Guard"
    for i in range(4):
        a = tau * (i + 0.5) / 4
        k.tile("Ink", "z", a, 0, 0.383, 2.58, 0.783, 1.086, 0.042)
        k.tile("Titanium", "z", a, 0, 0.313, 2.81, 1.036, 1.155, 0.026)
        k.tile("Ink", "z", a, 0, 0.193, 1.658, 1.132, 1.17, 0.012)
        k.tile("Ochre", "z", a, 0, 0.126, 1.488, 1.16, 1.187, 0.007)
        for s in (-1, 1):
            k.tile("Titanium", "z", a, s * 1.147, 0.478, 0.572, 0.848, 1.189, 0.044)
            k.tile("Vermilion", "z", a, s * 0.962, 0.467, 0.078, 0.963, 1.201)
            k.tile("Ink", "z", a, s * 1.229, 0.315, 0.231, 1.174, 1.202, 0.011)
            k.tile("Drive", "z", a, s * 1.229, 0.195, 0.042, 1.195, 1.207)
            if fine:
                b = a + s * 0.225
                k.drum("Titanium", (0.96 * cos(b), 0.96 * sin(b), 0), 0.039, 2.345, count=16)
                for j in range(6):
                    k.tile("Ink", "z", a, s * (0.377 + 0.061 * j), 0.104, 0.026, 1.182, 1.192)
    return k

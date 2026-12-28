"""Deployed ordnance. Independent turned parts, armour petals and sensor masts."""

from math import cos, sin, tau
from types import SimpleNamespace

from .parts import Kit, axis_point
from .ordnance import enamel


def dress(paints):
    enamel(paints, 928, "ff5720", 0.07)


class Mine(Kit):
    # Design in flight axes. Blender exports (x, z, -y).
    def raw(self, finish, vertices, faces, bevel=0):
        super().raw(finish, [(x, -z, y) for x, y, z in vertices], faces, bevel)

    def turn(self, mat, axis, profile, sides=32, bevel=0.002):
        self.loft(
            mat,
            [
                [
                    axis_point((0, 0, 0), axis, r * cos(i * tau / sides), r * sin(i * tau / sides), d)
                    for i in range(sides)
                ]
                for d, r in profile
            ],
            bevel,
        )

    def optic(self, axis, sign, station, radius):
        for mat, d, r, length in (
            ("Ink", 0, 1, 0.24),
            ("Ochre", 0.11, 0.9, 0.1),
            ("Pearl", 0.161, 0.78, 0.04),
            ("Glass", 0.18, 0.74, 0.12),
            ("Drive", 0.25, 0.43, 0.1),
            ("Signal", 0.31, 0.18, 0.04),
        ):
            center = axis_point((0, 0, 0), axis, 0, 0, sign * (station + d * radius))
            self.drum(mat, center, radius * r, radius * length, axis, count=24, bevel=0.001)
        if self.fine:
            for i in range(12):
                a = i * tau / 12
                self.drum(
                    "Titanium",
                    axis_point(
                        (0, 0, 0),
                        axis,
                        0.82 * radius * cos(a),
                        0.82 * radius * sin(a),
                        sign * (station + 0.16 * radius),
                    ),
                    radius * 0.044,
                    0.004,
                    axis,
                    count=8,
                )

    def fin(self, mat, angle, rows, bevel=0.002):
        # A tapered spar with a chamfered, lens-shaped cross section.
        self.loft(
            mat,
            [
                [
                    (r * cos(angle) - w * sin(angle), r * sin(angle) + w * cos(angle), z)
                    for r, w in (
                        (lo, 0),
                        (lo + 0.003, b),
                        (hi - 0.003, b),
                        (hi, 0),
                        (hi - 0.003, -b),
                        (lo + 0.003, -b),
                    )
                ]
                for z, lo, hi, b in rows
            ],
            bevel,
        )


def inertial(fine):
    k = Mine(fine)
    k.box("Ink", (0, 0, 0), (0.285, 0.12, 0.285), 0.006)
    for axis in "xyz":
        for s in (-1, 1):
            k.loft(
                "Titanium",
                [
                    [
                        axis_point((0, 0, 0), axis, i * r, j * r, s * d)
                        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]
                    for d, r in ((0.095, 0.101), (0.112, 0.096), (0.205, 0.054))
                ],
                0.004,
            )
            for mat, d, length, r in (
                ("Vermilion", 0.205, 0.026, 0.059),
                ("Ink", 0.244, 0.068, 0.053),
                ("Ochre", 0.246, 0.014, 0.056),
                ("Titanium", 0.28, 0.024, 0.056),
            ):
                k.drum(mat, axis_point((0, 0, 0), axis, 0, 0, s * d), r, length, axis, 0.002)
            k.optic(axis, s, 0.285, 0.051)
            k.loft(
                "Ochre",
                [
                    [
                        axis_point((0, 0, 0), axis, i * 0.055, j * 0.055, s * d)
                        for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))
                    ]
                    for d in (0.293, 0.299)
                ],
                0.002,
            )
    return k


def power(fine):
    k = Mine(fine)
    k.turn(
        "Titanium",
        "z",
        [
            (-0.89, 0.204),
            (-0.73, 0.215),
            (-0.58, 0.202),
            (0.27, 0.221),
            (0.34, 0.261),
            (0.68, 0.261),
            (0.716, 0.23),
        ],
        16,
    )
    for z, r in ((-0.83, 0.21), (-0.61, 0.216), (0.24, 0.225), (0.36, 0.248), (0.64, 0.248)):
        k.drum("Ink", (0, 0, z), r, 0.036, count=36)
        k.drum("Ochre", (0, 0, z), r + 0.003, 0.014, count=36)
    for s, d in ((1, 0.73), (-1, 0.89)):
        k.optic("z", s, d, 0.077)
        k.turn(
            "Vermilion",
            "z",
            [(s * d, 0.069), (s * (d + 0.1), 0.07), (s * (d + 0.13), 0.029), (s * (d + 0.555), 0.003)],
            12,
        )
        for i in range(3):
            a = tau * (0.25 + i / 3)
            z = 0.39 if s > 0 else 0.29
            k.fin(
                "Titanium",
                a,
                [
                    (s * z, 0.19, 0.48, 0.038),
                    (s * (z + 0.34), 0.2, 0.48, 0.038),
                    (s * (z + 0.402), 0.406, 0.475, 0.035),
                    (s * (z + 1.045), 0.44, 0.45, 0.002),
                ],
            )
            k.fin(
                "Vermilion",
                a,
                [(s * (z + 0.04), 0.39, 0.486, 0.041), (s * (z + 0.29), 0.39, 0.486, 0.041)],
            )
            if fine:
                for j in range(6):
                    station = z + 0.066 + j * 0.035
                    k.fin(
                        "Ink",
                        a,
                        [(s * station, 0.405, 0.49, 0.042), (s * (station + 0.012), 0.405, 0.49, 0.042)],
                        0.001,
                    )
    return k


def remote(fine):
    k = Mine(fine)
    k.turn("Ink", "y", [(-0.14, 0.39), (0, 0.432), (0.14, 0.39)], 16)
    k.drum("Drive", (0, 0, 0), 0.433, 0.033, "y", count=48)
    for s in (-1, 1):
        k.turn("Titanium", "y", [(s * 0.114, 0.568), (s * 0.148, 0.56), (s * 0.52, 0.404)], 8, 0.006)
        k.box("Ink", (0, s * 0.115, 0), (1.126, 0.012, 1.126), 0.004)
        k.turn("Ochre", "y", [(s * 0.41, 0.458), (s * 0.45, 0.441)], 8)
        k.box("Ink", (0, s * 0.517, 0), (0.8, 0.01, 0.8), 0.002)
        k.optic("y", s, 0.52, 0.118)
        k.turn("Vermilion", "y", [(s * 0.535, 0.03), (s * 1.03, 0.003)], 10)
        for i in range(8):
            a = i * tau / 8
            r = 0.29 if i == 4 else 0.33
            v = (r * cos(a), s * 0.52, r * sin(a))
            k.drum("Ink", v, 0.042, 0.05, "y")
            k.lathe("Titanium", v, "y", [(0, 0.035), (s * 0.19, 0.003)], 12, loop=False)
    return k


def shield(fine):
    k = Mine(fine)
    k.turn("Ink", "z", [(-0.27, 0.16), (0, 0.16), (0.27, 0.16)], 16)
    k.drum("Drive", (0, 0, 0), 0.17, 0.027)
    for s in (-1, 1):
        k.turn("Titanium", "z", [(s * 0.082, 0.26), (s * 0.267, 0.26), (s * 0.378, 0.16)], 16)
        k.drum("Vermilion", (0, 0, s * 0.24), 0.264, 0.043, count=48)
        k.optic("z", s, 0.345, 0.112)
        for i in range(4):
            a = i * tau / 4 + (tau / 8 if s > 0 else 0)
            k.loft(
                "Ochre",
                [
                    [
                        (r * cos(a) - w * sin(a), r * sin(a) + w * cos(a), s * z)
                        for z, w in ((lo, 0), (0.22, b), (hi, 0), (0.22, -b))
                    ]
                    for r, lo, hi, b in (
                        (0.21, 0.01, 0.242, 0.064),
                        (0.5, 0.07, 0.232, 0.03),
                        (0.535, 0.15, 0.286, 0.017),
                        (0.56, 0.216, 0.224, 0.003),
                    )
                ],
                0.002,
            )
            k.fin("Ink", a, [(s * 0.115, 0.29, 0.472, 0.023), (s * 0.18, 0.29, 0.49, 0.026)])
            k.fin("Signal", a, [(s * 0.132, 0.335, 0.451, 0.026), (s * 0.148, 0.335, 0.451, 0.026)])
    return k


def training(fine):
    k = Mine(fine)
    k.turn("Ink", "y", [(-0.12, 0.125), (0.25, 0.122), (1.02, 0.07)], 16)
    k.optic("y", -1, 0.1, 0.135)
    k.turn("Vermilion", "y", [(0.85, 0.077), (2.51, 0.005)], 12)
    for i in range(3):
        a = i * tau / 3

        def petal(mat, sections, bevel):
            k.loft(
                mat,
                [
                    [
                        (w * cos(a) + r * sin(a), y, r * cos(a) - w * sin(a))
                        for w, y in (
                            (0, top),
                            (b, shoulder),
                            (0.68 * b, bottom + (shoulder - bottom) * 0.7),
                            (0, bottom),
                            (-0.68 * b, bottom + (shoulder - bottom) * 0.7),
                            (-b, shoulder),
                        )
                    ]
                    for r, b, top, shoulder, bottom in sections
                ],
                bevel,
            )

        petal(
            "Titanium",
            [
                (0.01, 0.118, 0.13, 0.08, 0.01),
                (0.92, 0.57, 1.59, 1.06, 0.25),
                (1.31, 0.568, 1.24, 0.54, 0.16),
                (1.64, 0.37, 0.92, 0.32, 0.035),
                (2.24, 0.008, -0.285, -0.3, -0.32),
            ],
            0.018,
        )
        petal("Ochre", [(0.75, 0.475, 1.335, 0.87, 0.22), (0.87, 0.546, 1.537, 1.025, 0.25)], 0.009)
        petal("Vermilion", [(1.38, 0.52, 1.19, 0.52, 0.1), (1.55, 0.435, 1.029, 0.42, 0.02)], 0.01)
        petal("Ink", [(0.05, 0.127, 0.128, 0.06, -0.12), (1.84, 0.006, -1.255, -1.27, -1.3)], 0.004)
        if fine:
            for j in range(7):
                r = 0.24 + 0.062 * j
                petal(
                    "Ink",
                    [
                        (d, 0.12 + 0.45 * d, 0.13 + 1.59 * d, 0.65 + 0.45 * d, 0.24)
                        for d in (r, r + 0.022)
                    ],
                    0.003,
                )
    return k


RECIPES = {
    name + "_mine": SimpleNamespace(build=build, dress=dress)
    for name, build in (
        ("inertial", inertial),
        ("power", power),
        ("remote", remote),
        ("shield", shield),
        ("training", training),
    )
}

"""Medium station tender. A pressurised bus slung between two skid-equipped nacelles."""

from math import cos, sin, tau
from .capital import BLUE, DARK, GOLD, IRON, LIGHT
from .traffic import Slipway, finish

TILING = {IRON: 0.24, LIGHT: 0.22, BLUE: 0.25, GOLD: 0.31, "Signal": 1 / 13.2}


def dress(paints):
    finish(
        paints,
        3109,
        (6.6, 0, 1.37, 13.2),
        {
            LIGHT: (1.09, 1.08, 1.04),
            IRON: 0.94,
            BLUE: (1.21, 0.73, 1.08),
            GOLD: (1.14, 1.24, 0.89),
        },
    )


def lock(k, s):
    k.group = "Transfer collars"
    for x, mat, r, d in (
        (3.62, IRON, 1.98, 0.58),
        (3.95, DARK, 1.77, 0.28),
        (4.08, LIGHT, 1.43, 0.16),
    ):
        k.drum(mat, (s * x, -4.85, 0), r, d, "x", 0.036, 32)
    k.ring(GOLD, (s * 4.13, -4.85, 0), 1.73, 1.48, 0.28, "x", count=36)
    k.box(DARK, (s * 4.17, -4.85, 0), (0.04, 0.08, 2.76))
    for i in (-1, 1):
        k.drum(DARK, (s * 4.18, -4.85 + 0.55 * i, 0.49), 0.32, 0.11, "x")
        k.drum("Glass", (s * 4.25, -4.85 + 0.55 * i, 0.49), 0.24, 0.066, "x")
        k.box("Drive", (s * 4.25, -4.85 + 0.52 * i, -0.74), (0.2, 0.48, 0.09))
    if k.fine:
        for i in range(24):
            a = i * tau / 24
            k.drum(
                IRON,
                (s * 4.28, -4.85 + 1.6 * cos(a), 1.6 * sin(a)),
                0.055,
                0.073,
                "x",
                count=8,
            )
        for i in range(3):
            k.box(
                IRON,
                (s * (3.67 + 0.23 * i), -4.85, -1.91 - 0.24 * i),
                (0.64, 2.25, 0.15),
                0.04,
            )


def build(fine):
    k = Slipway(fine, 31)
    k.fuselage(
        "Passenger module",
        [
            (-12.5, 1.85, -1.32, 0.36),
            (-10, 2.86, -2.15, 1.19),
            (-7.35, 3.66, -2.53, 2.84),
            (6.88, 3.66, -2.53, 2.84),
            (10.3, 2.79, -2.15, 2.28),
        ],
        LIGHT,
        LIGHT,
        BLUE,
        1.54,
        0.21,
    )
    k.group = "Flight deck"
    k.shell(
        DARK,
        [(-11.99, 2.12, 0.03, 0.78), (-9.04, 2.96, 0.45, 2.57), (-7, 2.92, 0.62, 2.93)],
        0.09,
        0.17,
    )
    # Separate panes follow the rake of the bridge face.
    for i in range(-2, 3):
        face = [
            (u * w, y, z)
            for y, z, w in ((-11.64, 1.06, 0.73), (-9.31, 2.48, 0.97))
            for u in (i - 0.465, i + 0.465)
        ]
        k.panel("Glass", [face[n] for n in (0, 1, 3, 2)], (0, -0.52, 0.86), 0.08, 0.025)
    for i in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5):
        k.beam(
            IRON, (i * 0.73, -11.72, 1.1), (i * 0.97, -9.36, 2.57), 0.105, 0.14, 0.023
        )
    for y, z, w in ((-11.72, 1.1, 1.86), (-9.36, 2.57, 2.48)):
        k.beam(IRON, (-w, y, z), (w, y, z), 0.17, 0.15, 0.036)
    k.box(BLUE, (0, -12.49, -0.47), (3.48, 0.24, 0.61), 0.09)
    for s in (-1, 1):
        k.box("Drive", (s * 1.14, -12.63, -0.47), (0.61, 0.14, 0.17), 0.032)
        lock(k, s)
        k.group = "Cabin ports"
        for j in range(8):
            y = -2 + j * 1.09
            k.box(DARK, (s * 3.71, y, 1.17), (0.15, 0.88, 0.75), 0.07)
            k.box("Glass", (s * 3.8, y, 1.17), (0.07, 0.72, 0.59), 0.03)
            k.box("Drive", (s * 3.845, y, 1.32), (0.036, 0.52, 0.098))
        k.wing(
            s,
            (3.22, -2.32, 8.46, -0.49, 0.96),
            (6.7, -0.25, 9.22, -1.1, 0.45),
            [(0.38, IRON), (0.52, GOLD), (1, BLUE)],
        )
        x = s * 6.6
        k.fuselage(
            "Lift pods",
            [
                (-3.72, 1.03, -1.46, 0.38, x),
                (-1.31, 1.75, -2.29, 1.68, x),
                (6.58, 1.75, -2.29, 1.68, x),
                (10.59, 1.52, -1.63, 1.49, x),
            ],
            LIGHT,
            BLUE,
            IRON,
            1.34,
        )
        k.motor(x, 12, 0, 1.37)
        k.group = "Shock shoes"
        for y in (-1, 6):
            k.beam(
                IRON, (x, y, -1.92), (x + s * 0.52, y - 0.58, -3.98), 0.56, 0.66, 0.075
            )
            k.box(GOLD, (x + s * 0.24, y - 0.24, -2.87), (0.83, 0.98, 0.38), 0.064)
        k.shell(
            DARK,
            [
                (-4, 0.39, -3.43, -3.19, x + s * 0.52),
                (-2.84, 0.52, -4.22, -3.81, x + s * 0.52),
                (7.31, 0.52, -4.22, -3.81, x + s * 0.52),
                (8.23, 0.33, -3.88, -3.6, x + s * 0.52),
            ],
            0.066,
        )
        k.vent((x, 4.2, 1.72), 1.62, 2.83, 12)
        for y, w in ((-0.62, 0.74), (0.12, 0.21)):
            k.box(GOLD, (x, y, 1.73), (2.52, w, 0.085), 0.016)
        k.box(BLUE, (x, 1.59, 1.726), (2.26, 1.92, 0.058), 0.022)
        k.digits("31", (x, 1.59, 1.758), 1.34)
        k.group = "Service lines"
        k.box(BLUE, (s * 1.88, -0.34, 2.891), (0.87, 13.64, 0.093), 0.023)
        k.box(GOLD, (s * 1.24, -0.34, 2.891), (0.21, 13.64, 0.093))
        k.box("Pearl", (s * 1.88, -5.21, 2.95), (0.57, 1.63, 0.05))
        if fine:
            for j in range(7):
                k.box(IRON, (x, -3.79, -1.06 + j * 0.164), (1.68, 0.13, 0.079), 0.015)
            for j in range(5):
                k.box(GOLD, (s * 8.4, 1.2 + j * 0.41, -0.26), (0.07, 0.22, 1.28), 0.024)
    k.group = "Roof access"
    for y in (-3, 3):
        k.drum(IRON, (0, y, 2.98), 1.09, 0.25, bevel=0.045)
        k.ring(DARK, (0, y, 3.12), 0.92, 0.76, 0.095)
        k.drum(LIGHT, (0, y, 3.14), 0.7, 0.1)
    k.box(IRON, (0, 10.29, -0.11), (4.12, 0.32, 3.18), 0.13)
    for j in range(10):
        k.box(DARK, (0, 10.48, -1.33 + 0.27 * j), (3.46, 0.13, 0.09))
    return k

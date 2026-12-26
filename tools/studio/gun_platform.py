"""MAD_PIRATE_PLATFORM / MP_GUN_PLATFORM. Octagonal dual-sided gun emplacement."""

from math import cos, pi, sin, tau

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE
from .industrial import Fixture, caution, hardware
from .parts import Kit

TILING = {IRON: 0.294, LIGHT: 0.32, GOLD: 0.38, OXIDE: 0.31}


def dress(paints):
    hardware(paints, 1025, "ffb344", "ff510d")


def bastion(k, radiator):
    # Each wedge has a recessed centre between the projecting cheek plates.
    for s in (-1, 1):
        k.loft(
            IRON,
            [
                [
                    (x * w, -r, s * z)
                    for r, w, z in (
                        (5.1, 2.05, 2),
                        (11.93, 4.86, 2),
                        (11.93, 4.86, 2.35),
                        (8.4, 3.4, 3.68),
                        (5.1, 2.05, 3.68),
                    )
                ]
                for x in (-1, 1)
            ],
            0.065,
        )
        k.box(OXIDE, (s * 3.42, -11.85, 0), (2.44, 1.64, 4.12), 0.2)
        k.box(IRON, (s * 3.42, -12.68, 0), (2.09, 0.4, 3.41), 0.11)
        k.box(DARK, (s * 3.42, -12.91, 0), (1.71, 0.14, 0.7), 0.05)
        k.box("Drive", (s * 3.42, -13, 0), (1.41, 0.09, 0.27))
        k.box(LIGHT, (0, -11.89, s * 1.98), (9.55, 0.59, 0.49), 0.086)
        if k.fine:
            for i in range(-2, 3):
                k.box(IRON, (s * 3.42 + i * 0.29, -13.05, 0), (0.061, 0.095, 0.61))
            for z in (-1.37, 1.37):
                for x in (-0.76, 0.76):
                    k.drum(LIGHT, (s * 3.42 + x, -12.92, z), 0.106, 0.153, "y", count=6)
                k.box(GOLD, (s * 3.42, -12.89, z), (1.06, 0.046, 0.21))
            for j in range(-2, 3):
                # Separate trapezoidal armour strakes follow the glacis slope.
                def edge(r):
                    return [
                        (
                            r * (j * 0.16 + t * 0.076),
                            -r,
                            s * (2.35 + 0.377 * (11.93 - r)),
                        )
                        for t in (-1, 1)
                    ]

                quad = edge(8.52) + edge(11.82)[::-1]
                k.loft(
                    OXIDE if abs(j) == 2 else LIGHT if j == 0 else IRON,
                    [[(x, y, z + s * h) for x, y, z in quad] for h in (-0.08, 0.158)],
                    0.049,
                )
                for r in (8.91, 11.45):
                    for t in (-1, 1):
                        k.drum(
                            DARK,
                            (
                                r * (0.16 * j + t * 0.048),
                                -r,
                                s * (2.53 + 0.377 * (11.93 - r)),
                            ),
                            0.079,
                            0.087,
                            count=8,
                        )
            k.box(DARK, (0, -6.95, s * 3.705), (3.99, 1.89, 0.147), 0.045)
            for i in range(-6, 7):
                k.box(LIGHT, (i * 0.283, -6.95, s * 3.83), (0.14, 1.69, 0.18))
            for t in (-1, 1):
                k.beam(
                    GOLD,
                    (t * 2.14, -8.61, s * 3.85),
                    (t * 2.92, -11.68, s * 2.68),
                    0.26,
                    0.13,
                )
    k.box(DARK, (0, -11.58, 0), (4.89, 1.49, 3.74))
    if radiator:
        for i in range(-5, 6):
            k.box(
                IRON if i % 2 else OXIDE,
                (i * 0.372, -12.91, 0),
                (0.189, 2.55 - 0.22 * abs(i), 3.27),
                0.062,
            )
        if k.fine:
            for s in (-1, 1):
                k.drum(LIGHT, (0, -12.99, s * 1.1), 0.128, 4.94, "x")
    else:
        k.box(IRON, (0, -12.26, 0), (4.21, 0.64, 2.94), 0.16)
        caution(k, 0, -12.6, 0.72, 3.87, 1.04, 6)
        k.box(DARK, (0, -12.6, -0.65), (3.72, 0.18, 1.15))
        if k.fine:
            for i in range(5):
                k.box(OXIDE, (0, -12.74, -0.229 - i * 0.21), (3.52, 0.26, 0.112), 0.025)


def cannon(k, x, z):
    k.drum(DARK, (x, -4.22, z), 1.09, 2.66, "y")
    k.lathe(
        IRON,
        (x, 0, z),
        "y",
        [(-15.39, 0.429), (-9.8, 0.49), (-8.9, 0.69), (-4.3, 0.82)],
        36,
        loop=False,
    )
    k.drum(LIGHT, (x, -6.22, z), 0.876, 2.37, "y", 0.075)
    k.drum(GOLD, (x, -7.26, z), 0.91, 0.39, "y")
    k.drum(OXIDE, (x, -14.57, z), 0.662, 1.67, "y", 0.064)
    k.ring(LIGHT, (x, -15.44, z), 0.69, 0.474, 0.49, "y")
    k.drum(DARK, (x, -15.443, z), 0.48, 0.148, "y")
    k.drum("Signal", (x, -15.53, z), 0.31, 0.08, "y")
    if k.fine:
        for i in range(7):
            k.drum(DARK, (x, -7.68 - i * 0.212, z), 0.79, 0.121, "y")
        for y in (-5.2, -5.56, -10.17, -10.44, -13.48, -14.08, -15.01):
            k.drum(
                IRON if y > -6 else DARK,
                (x, y, z),
                0.955 if y > -6 else 0.72 if y < -13.7 else 0.578,
                0.136,
                "y",
            )
        for t in (-1, 1):
            k.box(OXIDE, (x + t * 0.464, -11.9, z), (0.135, 3.22, 0.21), 0.031)
            k.box(IRON, (x + t * 0.8, -6.42, z), (0.294, 2.4, 0.49), 0.044)


def turret(k, s):
    z = s * 5.4
    k.drum(DARK, (0, 0, 3.7 * s), 5.58, 0.88, count=48)
    k.drum(OXIDE, (0, 0, s * 4.18), 5.11, 0.69, count=48, bevel=0.077)
    k.drum(GOLD, (0, 0, s * 4.097), 5.152, 0.18, count=48)
    k.shell(
        IRON,
        [
            (-4, 3.51, z - 1.13, z + 1.13),
            (-2.68, 4.63, z - 1.59, z + 1.59),
            (2.85, 4.52, z - 1.59, z + 1.59),
            (4.29, 3.44, z - 0.96, z + 0.96),
        ],
        0.12,
    )
    for t in (-1, 1):
        cannon(k, t * 1.99, z)
        k.drum(OXIDE, (4.49 * t, 0, z), 1.47, 0.74, "x", 0.11)
        k.drum(DARK, (4.92 * t, 0, z), 1.19, 0.26, "x")
        k.drum(LIGHT, (5.12 * t, 0, z), 0.812, 0.28, "x", 0.053)
        k.box(OXIDE, (t * 2.21, -0.42, z + s * 1.542), (1.28, 4.93, 0.411), 0.11)
        if k.fine:
            for y in (-2.02, 2.05):
                k.box(OXIDE, (t * 4.48, y, z), (0.35, 1.1, 1.1), 0.07)
                k.box(GOLD, (t * 4.68, y, z), (0.09, 0.39, 0.91))
                for j in (-1, 1):
                    k.drum(
                        LIGHT, (t * 4.694, y + j * 0.367, z), 0.09, 0.152, "x", count=6
                    )
            for j in range(9):
                k.box(
                    DARK,
                    (t * 2.21, 0.01 + j * 0.19, z + s * 1.756),
                    (0.97, 0.105, 0.061),
                )
            k.box(GOLD, (t * 2.21, -1.88, z + s * 1.76), (1.27, 0.472, 0.037))
            for i in range(-2, 3):
                k.box(IRON, (t * 5.288, i * 0.232, z), (0.116, 0.108, 1.17))
            for j in range(6):
                k.box(DARK, (t * (0.68 + j * 0.445), 4.287, z), (0.244, 0.103, 1.04))
    k.box(DARK, (0, -4.12, z), (1.76, 0.61, 1.26), 0.14)
    k.box("Glass", (0, -4.45, z), (1.44, 0.149, 0.784))
    k.box("Signal", (0, -4.522, z), (0.884, 0.081, 0.15))
    if k.fine:
        k.box(OXIDE, (0, -1.72, z + s * 1.58), (2.86, 1.49, 0.255), 0.064)
        k.box(IRON, (0, -1.72, z + s * 1.73), (2.58, 1.28, 0.135), 0.038)
        for j in range(-4, 5):
            k.box(DARK, (j * 0.239, -1.72, z + s * 1.808), (0.11, 0.78, 0.046))
        for j in range(32):
            a = tau * j / 32
            k.box(
                IRON,
                (5.25 * cos(a), 5.25 * sin(a), s * 4.15),
                (0.43, 0.53, 0.27),
                0.036,
                a,
            )
    if s > 0:
        k.group = "Fire control"
        k.drum(DARK, (0, 0.83, 7.13), 1.656, 0.5)
        k.lathe(
            LIGHT,
            (0, 0.83, 7.23),
            "z",
            [(0, 1.46), (0.54, 1.43), (1.04, 1.22), (1.39, 0.82), (1.58, 0.33)],
            36,
            loop=False,
        )
        k.drum(OXIDE, (0, 0.83, 7.62), 1.489, 0.22, count=36)
        if k.fine:
            k.drum(IRON, (0, 0.83, 7.79), 1.445, 0.061, count=48)
            k.drum(DARK, (-2.1, 1.45, 7.86), 0.238, 0.38)
            for j in range(3):
                k.box(
                    LIGHT, (-2.1, 1.45, 8.43 + j * 0.28), (0.9 - 0.18 * j, 0.072, 0.093)
                )
        k.drum("Drive", (0, 0.83, 8.85), 0.195, 0.186)
        k.drum("Pearl", (-2.1, 1.45, 8.278), 0.072, 2.43)
        k.drum("Signal", (-2.1, 1.45, 9.5), 0.126, 0.21)
    else:
        k.drum("Pearl", (0, 0, -7), 0.96, 0.144)
        k.drum(DARK, (0, 0, -7.12), 0.83, 0.186)


def build(fine):
    k = Kit(fine)
    k.drum(DARK, (0, 0, 0), 12.36, 4.33, count=8 if fine else 24)
    for i in range(8):
        bastion(Fixture(k, "Armour belt", i * tau / 8), i % 2 == 0)
    turret(Fixture(k, "Upper carriage", -0.17), 1)
    turret(Fixture(k, "Lower carriage", pi * 0.414), -1)
    return k

"""NAVIGATIONAL_BOUY. Octagonal transponder with four fold-out radiator arrays."""

from math import cos, sin, tau

from .parts import Kit
from .scenery import industrial


def dress(paints):
    industrial(paints)


def build(fine):
    k = Kit(fine)
    k.group = "Pressure vessel"

    def octagon(mat, z, r, h):
        k.drum(mat, (0, 0, z), r, h, bevel=0.028, count=8 if fine else 24)

    octagon("Ink", 0, 1.42, 3.12)
    for s in (-1, 1):
        octagon("Titanium", s * 1.49, 1.63, 0.25)
        octagon("Ochre", s * 1.18, 1.59, 0.36)
        octagon("Ink", s * 1.74, 1.21, 0.28)
        octagon("Signal", s * 1.94, 1.03, 0.18)
        octagon("Titanium", s * 2.1, 1.14, 0.16)
        if fine:
            for j in range(8):
                a = j * tau / 8
                for t in (-0.44, 0.44):
                    k.box(
                        "Ink",
                        (
                            1.476 * cos(a) - t * sin(a),
                            1.476 * sin(a) + t * cos(a),
                            s * 1.18,
                        ),
                        (0.025, 0.14, 0.355),
                        yaw=a,
                    )
                k.box(
                    "Ink",
                    (0.91 * cos(a), 0.91 * sin(a), s * 1.94),
                    (0.18, 0.13, 0.24),
                    0.018,
                    a,
                )
                k.drum(
                    "Ink",
                    (1.31 * cos(a), 1.31 * sin(a), s * 1.623),
                    0.077,
                    0.048,
                    count=6,
                )
    k.group = "Telemetry bays"
    for j in range(8):
        a = j * tau / 8

        def at(r, t, z):
            return (r * cos(a) - t * sin(a), r * sin(a) + t * cos(a), z)

        def panel(mat, r, t, z, w, h, d, bevel=0):
            k.box(mat, at(r, t, z), (d, w, h), bevel, a)

        panel("Titanium", 1.35, 0, 0, 1.01, 1.84, 0.19, 0.045)
        panel("Ink", 1.452, 0, 0, 0.81, 1.23, 0.076, 0.027)
        for s in (-1, 1):
            panel("Ochre", 1.48, 0, s * 0.77, 0.9, 0.22, 0.13, 0.023)
            if fine:
                for t in (-0.37, 0.37):
                    panel("Ink", 1.55, t, s * 0.77, 0.065, 0.07, 0.04)
        if j % 2:
            for n in (-1, 0, 1):
                panel(
                    "Drive" if n == 0 else "Signal",
                    1.51,
                    0,
                    n * 0.22,
                    0.61,
                    0.133,
                    0.08,
                    0.018,
                )
            if fine:
                for s in (-1, 1):
                    for n in range(3):
                        panel(
                            "Titanium",
                            1.51,
                            0,
                            s * (0.385 + n * 0.09),
                            0.68,
                            0.038,
                            0.1,
                        )
            continue

        k.group = "Truss and thermal vanes"
        for s in (-1, 1):
            for t in (-0.21, 0.21):
                k.beam(
                    "Titanium",
                    at(1.42, t, s * 0.51),
                    at(4.72, t, s * 0.21),
                    0.105,
                    0.105,
                    0.014,
                )
            for n in range(6):
                u, v = n / 6, (n + 1) / 6
                sign = (-1) ** n
                k.beam(
                    "Ochre",
                    at(1.51 + 3 * u, s * 0.21, sign * (0.49 - 0.27 * u)),
                    at(1.51 + 3 * v, s * 0.21, -sign * (0.49 - 0.27 * v)),
                    0.07,
                    0.075,
                    0.009,
                )
            panel("Titanium", 3.62, 0, s * 0.93, 0.15, 1.52, 0.17, 0.02)
            panel("Ink", 3.68, 0, s * 1.16, 1.19, 1.43, 0.086, 0.017)
            for edge in (-1, 1):
                panel(
                    "Titanium", 3.69, edge * 0.602, s * 1.16, 0.056, 1.49, 0.14, 0.009
                )
                panel(
                    "Ochre", 3.69, 0, s * (1.16 + edge * 0.72), 1.23, 0.065, 0.14, 0.008
                )
            if fine:
                for face in (-1, 1):
                    for n in range(-4, 5):
                        panel(
                            "Titanium",
                            3.68 + face * 0.046,
                            0,
                            s * 1.16 + n * 0.148,
                            1.15,
                            0.019,
                            0.017,
                        )
                    for t in (-0.29, 0, 0.29):
                        panel(
                            "Titanium",
                            3.68 + face * 0.047,
                            t,
                            s * 1.16,
                            0.016,
                            1.38,
                            0.018,
                        )
        panel("Ochre", 4.6, 0, 0, 0.68, 0.7, 0.41, 0.063)
        panel("Ink", 4.82, 0, 0, 0.52, 0.56, 0.15, 0.032)
        panel("Drive" if j % 4 else "Signal", 4.93, 0, 0, 0.41, 0.4, 0.17, 0.048)
        k.group = "Telemetry bays"

    k.group = "Telescoping dipoles"
    for s in (-1, 1):
        for z, r, h, mat in (
            (2.35, 0.71, 0.4, "Ochre"),
            (2.72, 0.43, 0.49, "Ink"),
            (3.1, 0.32, 0.41, "Titanium"),
            (3.52, 0.21, 0.52, "Signal"),
            (3.81, 0.3, 0.11, "Ink"),
            (4.06, 0.107, 0.5, "Titanium"),
            (4.64, 0.05, 0.78, "Titanium"),
            (5.04, 0.089, 0.12, "Drive"),
        ):
            k.drum(mat, (0, 0, s * z), r, h, bevel=0.014, count=24)
        for j in range(4):
            a = j * tau / 4
            k.beam(
                "Titanium",
                (0.85 * cos(a), 0.85 * sin(a), s * 2.1),
                (0.26 * cos(a), 0.26 * sin(a), s * 3.13),
                0.118,
                0.104,
                0.016,
            )
        if fine:
            for n in range(6):
                k.drum(
                    "Titanium", (0, 0, s * (2.55 + n * 0.077)), 0.52, 0.043, count=24
                )
            for n in range(3):
                k.box(
                    "Ochre",
                    (0, 0, s * (4.04 + n * 0.19)),
                    (1.38 - n * 0.32, 0.066, 0.064),
                    0.009,
                )
    return k

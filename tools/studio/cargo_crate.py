"""SPCARGO_CREDITS / CRATE_6. Sealed freight can with replaceable crash frames."""

from .parts import Kit
from .scenery import industrial


def dress(paints):
    industrial(paints)


def build(fine):
    k = Kit(fine)
    k.group = "Canister"

    def section(y, r):
        d = r - 0.39
        return [
            (x, y, z)
            for x, z in (
                (d, r),
                (r, d),
                (r, -d),
                (d, -r),
                (-d, -r),
                (-r, -d),
                (-r, d),
                (-d, r),
            )
        ]

    k.loft("Ink", [section(y, 1.15) for y in (-2.42, 2.42)], 0.04)
    for s in (-1, 1):
        k.group = "Crash frames"
        for y, r, w, mat in (
            (2.39, 1.36, 0.32, "Titanium"),
            (2.13, 1.26, 0.15, "Ochre"),
            (0.84, 1.28, 0.15, "Titanium"),
        ):
            k.loft(
                mat,
                [
                    section(s * (y + dy), radius)
                    for radius, dy in (
                        (r, -w / 2),
                        (r, w / 2),
                        (1.06, w / 2),
                        (1.06, -w / 2),
                    )
                ],
                0.022,
                loop=True,
            )
        k.group = "End locks"
        k.loft("Vermilion", [section(s * y, 1.025) for y in (2.38, 2.49)], 0.032)
        k.box("Ink", (0, 2.5 * s, 0), (1.51, 0.042, 1.39), 0.019)
        for t in (-1, 1):
            k.box("Vermilion", (t * 0.366, 2.535 * s, 0), (0.69, 0.052, 1.31), 0.018)
            k.box("Titanium", (t * 0.51, 2.596 * s, 0), (0.16, 0.15, 0.39), 0.028)
            k.box("Ochre", (0, 2.5 * s, t * 0.862), (1.12, 0.043, 0.121), 0.009)
            if fine:
                for n in range(6):
                    k.box(
                        "Ink",
                        ((n - 2.5) * 0.177, 2.525 * s, t * 0.862),
                        (0.085, 0.012, 0.12),
                    )
                for z in (-0.54, 0.54):
                    for x in (0.12, 0.59):
                        k.drum(
                            "Titanium",
                            (t * x, s * 2.568, z),
                            0.039,
                            0.033,
                            "y",
                            count=8,
                        )
        k.drum("Titanium", (0, s * 2.62, 0), 0.074, 1.13, "x", 0.012)
        k.drum("Ochre", (0, s * 2.62, 0), 0.085, 0.56, "x", 0.009)
        k.box("Ink", (0, s * 2.565, -s * 0.42), (0.48, 0.069, 0.16), 0.018)
        k.box("Drive", (0, s * 2.61, -s * 0.42), (0.297, 0.042, 0.065), 0.012)

    # Four interchangeable side cassettes around the freight axis.
    for side in range(4):
        u, v = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]

        def at(x, y, z):
            return (x * u + z * v, y, z * u - x * v)

        def box(mat, x, y, z, w, length, h, b=0):
            k.box(mat, at(x, y, z), (w, length, h) if u else (h, length, w), b)

        k.group = "Strakes"
        for t in (-1, 1):
            box("Titanium", t * 0.792, 0, 1.135, 0.145, 4.65, 0.184, 0.024)
            for s in (-1, 1):
                box("Ink", t * 0.78, s * 2.39, 1.363, 0.33, 0.27, 0.068, 0.026)
                if fine:
                    k.drum(
                        "Titanium",
                        at(t * 0.78, s * 2.39, 1.4),
                        0.073,
                        0.033,
                        "z" if u else "x",
                        count=6,
                    )
        for y, length in ((-1.49, 1.09), (0, 1.48), (1.49, 1.09)):
            box("Vermilion", 0, y, 1.164, 1.387, length, 0.099, 0.026)
            if fine:
                for t in (-1, 1):
                    for s in (-1, 1):
                        k.drum(
                            "Titanium",
                            at(t * 0.604, y + s * (length / 2 - 0.091), 1.222),
                            0.031,
                            0.028,
                            "z" if u else "x",
                            count=8,
                        )
                    for n in range(3):
                        box(
                            "Ink",
                            t * (0.395 + n * 0.072),
                            y,
                            1.216,
                            0.038,
                            length * 0.58,
                            0.012,
                            0.004,
                        )
            if y:
                k.group = "Tie down sockets"
                box("Ink", 0, y, 1.22, 0.565, 0.466, 0.026, 0.012)
                for t in (-1, 1):
                    box("Titanium", t * 0.245, y, 1.24, 0.083, 0.44, 0.09, 0.017)
                k.drum(
                    "Titanium",
                    at(0, y, 1.267),
                    0.04,
                    0.477,
                    "x" if u else "z",
                    count=16,
                )
                k.group = "Strakes"
        k.group = "Handling marks"
        for s in (-1, 1):
            box("Ink", 0, s * 2.385, 1.36, 1.123, 0.247, 0.019)
            for n in range(5):
                x = (n - 2) * 0.209
                k.loft(
                    "Ochre",
                    [
                        [
                            at(x + a, s * 2.385 + b, z)
                            for a, b in (
                                (-0.1, -0.12),
                                (0.01, -0.12),
                                (0.1, 0.12),
                                (-0.01, 0.12),
                            )
                        ]
                        for z in (1.366, 1.379)
                    ],
                )
        if side % 2:
            box("Ink", 0, 0, 1.221, 0.63, 1.082, 0.035, 0.011)
            stencil = Kit(fine)
            stencil.digits("06", (0, 0, 1.241), 0.59, "Ochre")
            for body in stencil.bodies.values():
                k.raw("Ochre", [at(-v * y, v * x, z) for x, y, z in body.points], body.faces)
        else:
            k.group = "Grapple"
            box("Ink", 0, 0, 1.224, 0.671, 1.211, 0.043, 0.018)
            for s in (-1, 1):
                box("Titanium", 0, s * 0.47, 1.335, 0.45, 0.213, 0.298, 0.039)
            k.drum("Ochre", at(0, 0, 1.46), 0.092, 1.14, "y", 0.016)
            for s in (-1, 1):
                k.drum("Ink", at(0, s * 0.342, 1.46), 0.112, 0.074, "y", 0.007)
    return k

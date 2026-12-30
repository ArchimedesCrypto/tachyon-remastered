"""Underside panels, sensors and service points on the Orion study."""

from math import cos, pi, sin

from .wings import under, across, blade_depth, edge, port, quad, seam, skin, starboard, steps, trace

# y, half-width and height of the dark belly plate.
BELLY = [
    (-5.42, 0.092, -0.240),
    (-4.6, 0.185, -0.342),
    (-3.45, 0.28, -0.460),
    (-2.5, 0.355, -0.502),
    (-0.55, 0.49, -0.666),
    (0.5, 0.565, -0.630),
    (3.2, 0.74, -0.606),
    (4.3, 0.74, -0.624),
    (5.86, 0.72, -0.566),
]


def belly(x, y):
    width, height = trace(BELLY, y)
    return height + 0.06 * abs(x) / width


def port_floor(x, y):
    return port(x, y) - blade_depth(x, y)


def delta_floor(x, y):
    return starboard(x, y) - 0.17 + 0.03 * (abs(x) - 2.45) / 3.35


def service(k):
    k.group = "18 Belly"
    # Long steel armor sheets, separated by visible dark expansion gaps.
    cuts = (-4.9, -3.2, -1.3, 0.7, 2.7, 4.3, 5.75)
    for a, b in zip(cuts, cuts[1:]):
        rows = []
        for i in range(3):
            y = a + 0.02 + (b - a - 0.04) * i / 2
            w = trace(BELLY, y)[0] * 0.86
            rows.append([(-w, y), (0, y), (w, y)])
        skin(k, "Titanium", rows, belly, 0.02, 0.045, 0.008)
    k.drum("Ink", (0, -2.25, belly(0, -2.25) - 0.02), 0.19, 0.09, bevel=0.012)
    k.ring("Titanium", (0, -2.25, belly(0, -2.25) - 0.062), 0.165, 0.115, 0.035, bevel=0.006)
    k.drum("Ink", (0, -2.25, belly(0, -2.25) - 0.062), 0.105, 0.04, bevel=0.008)
    k.drum("Drive", (0, -2.25, belly(0, -2.25) - 0.078), 0.030, 0.02, count=12)
    k.box("Ink", (0, 1.70, belly(0, 1.70) - 0.022), (0.66, 1.50, 0.05), 0.014)
    k.box("Titanium", (0, 1.70, belly(0, 1.70) - 0.036), (0.54, 1.36, 0.05), 0.016)
    if k.fine:
        for i in range(5):
            k.box("Ink", (0, 1.24 + i * 0.23, belly(0, 1.7) - 0.056), (0.40, 0.12, 0.016), 0.004)
            k.box("Titanium", (0, 1.24 + i * 0.23, belly(0, 1.7) - 0.062), (0.32, 0.055, 0.016), 0.004)
        for y in (-4.2, -3.6, -0.5, 0.1, 3.3, 4.9):
            w = trace(BELLY, y)[0]
            k.box("Ink", (0, y, belly(0, y) - 0.026), (w * 1.1, 0.02, 0.012))
            for s in (-1, 1):
                k.box(
                    "Ink",
                    (s * w * 0.50, y + 0.16, belly(0, y + 0.16) - 0.026),
                    (w * 0.34, 0.12, 0.012),
                    0.003,
                )
                k.box(
                    "Titanium",
                    (s * w * 0.50, y + 0.16, belly(0, y + 0.16) - 0.030),
                    (w * 0.24, 0.06, 0.014),
                    0.003,
                )
        k.box("Copper", (0, 4.62, belly(0, 4.62) - 0.026), (0.42, 0.05, 0.016), 0.004)
        for s in (-1, 1):
            k.box("Signal", (s * 0.40, 5.40, belly(0, 5.4) - 0.026), (0.05, 0.12, 0.016), 0.003)
            # Flush rectangular ports along the canted keel sides.
            for i in range(8):
                y = -3.4 + i * 0.95
                x = trace([(-4.6, 0.31), (-2.5, 0.53), (0.5, 0.79), (3.2, 1.02), (5.96, 0.96)], y)[0]
                z = trace(
                    [(-4.6, -0.075), (-2.5, -0.16), (0.5, -0.254), (3.2, -0.325), (5.96, -0.37)], y
                )[0]
                k.box("Ink", (s * (x - 0.035), y, z - 0.05), (0.07, 0.34, 0.055), 0.006)

    k.group = "19 Lower wings"
    for s in (-1, 1):

        def flip(rows):
            return [[(s * x, y) for x, y in row] for row in rows]

        skin(
            k,
            "Ink",
            flip(quad((0.86, -2.30), (2.40, -2.20), (2.40, 2.32), (0.86, 2.95), 2, 2)),
            under,
            0.03,
            0.044,
        )
        for a, b, y0, y1 in (
            (0.9, 1.63, -2.24, -0.75),
            (1.66, 2.38, -2.18, -0.75),
            (0.9, 2.38, -0.72, 1.15),
            (0.9, 2.38, 1.18, 2.28),
        ):
            skin(k, "Titanium", flip(quad((a, y0), (b, y0), (b, y1), (a, y1))), under, 0.02, 0.052, 0.008)
        # Broad arc under each shoulder, visible in low passes.
        count = 24 if k.fine else 6
        rings = []
        for i in range(count + 1):
            a = pi * (0.08 + 0.84 * i / count)
            rings.append(
                [
                    (s * (1.64 + r * cos(a)), -0.55 + r * sin(a), under(1.64 + r * cos(a), 0) + z)
                    for r, z in ((0.64, -0.035), (0.70, -0.035), (0.70, -0.066), (0.64, -0.066))
                ]
            )
        k.loft("Ink", rings, 0.003)
        k.box("Copper", (s * 1.64, 1.72, under(1.64, 1.72) - 0.036), (0.30, 0.05, 0.016), 0.004)
        if k.fine:
            for i in range(6):
                k.box(
                    "Ink", (s * 1.64, 0.10 + i * 0.09, under(1.64, 0.10) - 0.034), (0.62, 0.045, 0.016), 0.003
                )
            for x in (1.04, 2.24):
                for y in (-2.05, -0.9, -0.55, 1.0, 1.32, 2.12):
                    k.drum("Ink", (s * x, y, under(x, y) - 0.034), 0.022, 0.012, count=12)

    skin(
        k,
        "Ink",
        [[across(t, 0.08 + 0.84 * i / 4) for i in range(5)] for t in steps(0.6, 11.8, k.fine)],
        port_floor,
        0.03,
        0.040,
    )
    divisions = 3 if k.fine else 1
    for t0, t1, cuts in (
        (1.6, 3.2, (0.1, 0.9)),
        (3.2, 4.8, (0.1, 0.5, 0.9)),
        (4.8, 6.5, (0.1, 0.62, 0.9)),
        (6.5, 8.1, (0.1, 0.9)),
        (8.1, 9.9, (0.06, 0.42, 0.78)),
        (9.9, 11.8, (0.06, 0.42, 0.78)),
    ):
        for a, b in zip(cuts, cuts[1:]):
            pad = 0.02 / max(0.5, edge(t0)[1][0] - edge(t0)[0][0])
            rows = [
                [across(t, a + pad + (b - a - 2 * pad) * i / divisions) for i in range(divisions + 1)]
                for t in steps(t0 + 0.02, t1 - 0.02, k.fine)
            ]
            skin(k, "Titanium", rows, port_floor, 0.02, 0.046, 0.008)
    # Keep the midspan sample at both LODs so the panel follows the wing
    # instead of bridging straight down from the root to the drooping tip.
    skin(
        k,
        "Ink",
        quad((-2.52, -2.20), (-5.62, -2.20), (-5.62, -1.74), (-2.52, 0.43), 2, 2),
        delta_floor,
        0.03,
        0.040,
        keep_span=True,
    )
    for a, b, c, d in (
        ((-2.56, -2.16), (-3.92, -2.16), (-3.92, -0.20), (-2.56, 0.40)),
        ((-3.95, -2.16), (-5.56, -2.16), (-5.56, -1.76), (-3.95, -0.24)),
    ):
        skin(k, "Titanium", quad(a, b, c, d, 2, 2), delta_floor, 0.02, 0.046, 0.008, keep_span=True)
    if k.fine:
        for a, b in (((3.05, -0.9), (4.4, -0.9)), ((3.05, -0.6), (4.4, -0.6)), ((3.2, 0.5), (3.2, 1.6))):
            seam(k, port_floor, a, b, 0.03, -0.022, depth=0.012)
        for a, b in (
            ((-2.8, -1.4), (-3.7, -1.4)),
            ((-2.8, -1.25), (-3.7, -1.25)),
            ((-4.2, -1.9), (-5.3, -1.9)),
        ):
            seam(k, delta_floor, a, b, 0.03, -0.022, depth=0.012)

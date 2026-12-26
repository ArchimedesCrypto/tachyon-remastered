"""Heavy anti-capital round, seeker forward along -Y."""

from math import cos, sin, tau

from .ordnance import Store, TILING as TILING, enamel


def dress(paints):
    enamel(paints, 221, "ff9c32", 0.244)


def build(fine):
    k = Store(fine)
    n = 60
    k.group = "Pressure vessel"
    k.lathe(
        "Ink",
        (0, 0, 0),
        "y",
        [(-2.06, 0.092), (-1.51, 0.345), (-1.34, 0.383), (1.48, 0.383), (1.8, 0.301)],
        n,
        loop=False,
    )
    k.lathe(
        "Titanium",
        (0, 0, 0),
        "y",
        [(-1.98, 0.149), (-1.63, 0.325), (-1.48, 0.378), (-1.37, 0.396), (-1.37, 0.352), (-1.98, 0.12)],
        n,
    )
    for y, r, length, mat in [
        (-2.073, 0.09, 0.07, "Glass"),
        (-2.109, 0.043, 0.014, "Drive"),
        (-2.019, 0.128, 0.034, "Ochre"),
        (-1.56, 0.362, 0.035, "Ink"),
        (-1.286, 0.401, 0.146, "Vermilion"),
        (-1.167, 0.404, 0.063, "Ochre"),
        (-0.86, 0.4, 0.52, "Titanium"),
        (-0.548, 0.405, 0.069, "Vermilion"),
        (-0.475, 0.4, 0.028, "Pearl"),
        (0.584, 0.406, 0.082, "Ochre"),
        (1.155, 0.398, 1.018, "Titanium"),
        (1.577, 0.404, 0.053, "Vermilion"),
        (1.706, 0.374, 0.076, "Ink"),
        (1.75, 0.339, 0.06, "Glass"),
        (1.791, 0.33, 0.042, "Drive"),
        (1.815, 0.261, 0.023, "Signal"),
        (-2.11, 0.021, 0.02, "Signal"),
    ]:
        k.drum(mat, (0, y, 0), r, length, "y", count=n)
    k.lathe(
        "Titanium",
        (0, 0, 0),
        "y",
        [
            (1.8, 0.304),
            (1.91, 0.327),
            (2.02, 0.379),
            (2.062, 0.375),
            (2.062, 0.321),
            (1.838, 0.234),
            (1.8, 0.23),
        ],
        n,
    )
    for i in range(12):
        a = tau * i / 12
        k.tile("Titanium", "y", a, 0.04, 0.19, 0.97, 0.355, 0.403, 0.008)
        k.tile("Ink", "y", a, 0.25, 0.137, 0.4, 0.393, 0.407)
        k.tile("Pearl", "y", a, -0.34, 0.077, 0.025, 0.4, 0.407)
        k.tile("Ink", "y", a, -0.226, 0.095, 0.181, 0.4, 0.414, 0.008)
        if fine:
            for d in (-0.415, 0.492):
                k.tile("Ink", "y", a, d, 0.156, 0.019, 0.4, 0.409)
                for side in (-1, 1):
                    k.tile("Pearl", "y", a + side * 0.13, d, 0.017, 0.016, 0.406, 0.417)
            for d in (-0.692, 1.493):
                k.tile("Titanium", "y", a, d, 0.15, 0.084, 0.381, 0.408, 0.008)
                k.tile("Ink", "y", a, d, 0.097, 0.032, 0.401, 0.412, 0.008)
            for j in range(8):
                k.tile("Titanium", "y", a, 0.078 + j * 0.048, 0.12, 0.019, 0.405, 0.417)
            for j in range(3):
                k.tile("Ink", "y", a, -0.99 + j * 0.042, 0.089, 0.017, 0.394, 0.404)
            k.tile("Ochre", "y", a, -0.2, 0.034, 0.134, 0.41, 0.416)
            k.tile("Ink", "y", a, 1.978, 0.063, 0.122, 0.319, 0.371, 0.008)
    if fine:
        k.studs("y", 2.06, 0.346, 0.009, 24)
    else:
        # Read the fasteners as a single narrow line at distance.
        k.ring("Pearl", (0, 2.062, 0), 0.35, 0.342, 0.006, "y", count=n)

    # A swept blade and painted tip on each of four longitudinal hinge barrels.
    for i in range(4):
        a = tau * i / 4
        k.tile("Ink", "y", a, 1.15, 0.156, 0.938, 0.374, 0.449, 0.008)
        k.tile("Titanium", "y", a, -0.746, 0.097, 0.204, 0.39, 0.421, 0.008)
        for y in (0.82, 1.46):
            k.tile("Ochre", "y", a, y, 0.17, 0.103, 0.387, 0.472)
        cx, sz = cos(a), sin(a)
        k.drum("Titanium", (0.45 * cx, 1.14, 0.45 * sz), 0.053, 0.83, "y", count=20)
        for mat, section in [
            ("Titanium", [(0.428, 0.854, 1.562), (0.738, 1.285, 1.687)]),
            ("Vermilion", [(0.738, 1.285, 1.687), (0.814, 1.39, 1.718)]),
        ]:
            k.loft(
                mat,
                [
                    [
                        (r * cx - w * sz, y, r * sz + w * cx)
                        for w, y in ((-0.029, lo), (0.029, lo), (0.029, hi), (-0.029, hi))
                    ]
                    for r, lo, hi in section
                ],
            )
        if fine:
            for side in (-1, 1):

                def blade(w, r, y):
                    return (r * cx - w * sz, y, r * sz + w * cx)

                for mat, outline in [
                    ("Ink", [(0.517, 1.044), (0.706, 1.32), (0.706, 1.62), (0.517, 1.54)]),
                    ("Pearl", [(0.659, 1.304), (0.674, 1.326), (0.674, 1.568), (0.659, 1.561)]),
                ]:
                    k.loft(
                        mat,
                        [
                            [blade(side * w, r, y) for r, y in outline]
                            for w in (0.028, 0.032 if mat == "Ink" else 0.034)
                        ],
                    )
                for j in range(5):
                    p = blade(side * 0.033, 0.543, 1.145 + j * 0.086)
                    k.drum("Titanium", p, 0.016, 0.012, "z" if i % 2 == 0 else "x", count=10)
            k.tile("Ink", "y", a + tau / 8, 1.07, 0.115, 0.826, 0.38, 0.421, 0.008)
            k.tile("Titanium", "y", a + tau / 8, 1.04, 0.067, 0.744, 0.418, 0.439, 0.008)
    return k

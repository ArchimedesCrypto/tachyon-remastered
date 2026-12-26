"""Navigation and hazard props shared by the station illustration scenes."""

from math import cos, sin, tau

from .parts import Kit


def checkpoint(lit, wide=False):
    k = Kit(True)
    k.group = "Loop"
    k.ring("Iron", (0, 0, 0), 3.916, 3.451, 0.681, count=72, bevel=0.064)
    k.ring("Aluminium", (0, 0, 0), 4.03, 3.84, 0.429, count=72, bevel=0.034)
    for z in (-0.32, 0.32):
        k.ring(lit, (0, 0, z), 3.641, 3.568, 0.081, count=84, bevel=0.017)
        k.ring("Nickel", (0, 0, z), 3.985, 3.903, 0.094, count=84, bevel=0.012)
    for i in range(12):
        a = tau * i / 12

        def lug(m, r, z, w, length, d, edge=0.017):
            k.box(m, (r * cos(a), r * sin(a), z), (w, length, d), edge, a)

        lug("Steel", 3.72, 0, 0.767, 0.876, 0.966, 0.087)
        lug("Copper" if wide else "Gold", 3.746, 0, 0.864, 0.597, 1.091, 0.061)
        for s in (-1, 1):
            lug("Charcoal", 3.72, s * 0.553, 0.494, 0.425, 0.063)
            lug(lit, 3.72, s * 0.601, 0.359, 0.19, 0.084)
            for j in range(2):
                b = a + (j + 1) * tau / 36
                k.box(lit, (3.774 * cos(b), 3.774 * sin(b), s * 0.344), (0.139, 0.531, 0.062), 0.024, b)
        if i % 3 == 0:
            lug("Rubber", 4.126, 0, 0.859, 0.774, 0.747, 0.072)
            lug("Ivory", 4.453, 0, 0.485, 0.81, 0.786, 0.06)
            lug(lit, 4.566, 0, 0.481, 0.388, 0.457, 0.042)
    return k


def mine():
    k = Kit(True)
    k.group = "Warning beacon"
    k.lathe(
        "Iron",
        (0, 0, 0),
        "z",
        [(-1.7, 0.83), (-1.3, 1.432), (-0.78, 1.834), (0.75, 1.834), (1.337, 1.446), (1.726, 0.828)],
        16,
        0.081,
        False,
    )
    k.ring("Copper", (0, 0, 0), 1.935, 1.73, 0.844, count=16, bevel=0.073)
    for s in (-1, 1):
        k.ring("Nickel", (0, 0, s * 0.505), 1.923, 1.75, 0.155, count=16, bevel=0.019)
        k.ring("Amber", (0, 0, s * 0.619), 1.85, 1.678, 0.078, count=16)
        k.drum("Rubber", (0, 0, s * 1.73), 1.075, 0.406, bevel=0.059)
        k.ring("Copper", (0, 0, s * 1.954), 0.96, 0.824, 0.187, bevel=0.041)
        k.drum("Amber", (0, 0, s * 1.953), 0.75, 0.176, bevel=0.025)
        k.drum("White", (0, 0, s * 2.043), 0.42, 0.089, bevel=0.021)
        for i in range(8):
            a = tau * i / 8 + (tau / 16 if s > 0 else 0)

            def axis(r, z):
                return r * cos(a), r * sin(a), z * s

            k.beam("Rubber", axis(1.06, 0.83), axis(1.938, 1.649), 0.632, 0.581, 0.062)
            k.beam("Steel", axis(1.76, 1.54), axis(2.788, 2.44), 0.339, 0.369, 0.039)
            k.beam("Copper", axis(2.49, 2.184), axis(2.94, 2.567), 0.282, 0.283, 0.036)
            k.beam("Amber", axis(2.919, 2.552), axis(3.084, 2.695), 0.268, 0.271, 0.018)
            k.box("Rubber", axis(1.956, 0.012), (0.21, 0.61, 0.463), 0.053, a)
            k.box("Amber", axis(2.066, 0.012), (0.059, 0.384, 0.118), 0.018, a)
    return k


def pod():
    """Armoured medical capsule with a rescue beacon and red identification bands."""
    k = Kit(True)
    k.group = "Medical pod"
    k.box("Iron", (0, 0, 0), (2.54, 5.2, 1.84), 0.39)
    for i in range(-2, 3):
        k.box("Red stencil" if abs(i) == 1 else "Ivory", (0, i, 0), (2.76, 0.97, 2.04), 0.16)
    for s in (-1, 1):
        k.box("Steel", (s * 1.36, 0, -0.41), (0.27, 5.28, 0.44), 0.09)
        k.box("Glass", (0, s * 2.6, 0.16), (1.89, 0.23, 0.54), 0.08)
        k.box("Ember", (0, s * 2.73, -0.41), (1.34, 0.09, 0.1), 0.02)
        k.drum("Pip red", (s * 0.94, 2, 1.02), 0.13, 0.21)
    k.box("Ivory", (0, 0, 1.02), (1.87, 1.87, 0.16), 0.05)
    k.box("Red stencil", (0, 0, 1.11), (1.52, 0.5, 0.04))
    k.box("Red stencil", (0, 0, 1.12), (0.5, 1.52, 0.04))
    return k

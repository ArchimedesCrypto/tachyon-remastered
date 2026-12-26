"""MP_CREDIT_DROPOFF_GOAL_BORA / GALSPAN. Armoured ore receiver and charge bank."""

from math import tau

from .arena import bolts, chevron, dress_steel, grille, sleeve
from .capital import DARK, GOLD, IRON, LIGHT, OXIDE
from .parts import Kit
from .relay import block, point

TILING = {IRON: 0.16, LIGHT: 0.19, GOLD: 0.18, OXIDE: 0.24}


def dress(paints):
    dress_steel(paints, 1108, "48ee89")


def hopper(k):
    # The sloped trough runs all the way down to a recessed catch drum.
    sleeve(
        k,
        IRON,
        [(-6, 4.6), (1, 5.4), (9.6, 11.85), (11.72, 11.85), (11.72, 9.7), (2.1, 3.46), (-6, 3.46)],
        bevel=0.09,
    )
    sleeve(
        k,
        DARK,
        [(9.38, 12.09), (12.21, 12.09), (12.21, 9.65), (11.27, 9.24), (10.88, 9.77), (9.38, 11.49)],
    )
    sleeve(k, "Drive", [(11.78, 9.86), (12.27, 9.86), (12.27, 9.32), (11.5, 9.11)])
    for z, r in ((-4.2, 5.04), (8.83, 11.36), (12.18, 12.29)):
        sleeve(k, LIGHT, [(z - 0.6, r), (z + 0.1, r), (z + 0.1, r - 0.36), (z - 0.6, r - 0.36)])
    for z, r in ((-13.8, 3.91), (1.94, 3.5), (5.94, 6.02), (9.05, 8.1)):
        sleeve(
            k,
            "Drive",
            [(z - 0.24, r), (z + 0.18, r + 0.27), (z + 0.18, r - 0.14), (z - 0.24, r - 0.37)],
            sides=8,
        )
    k.drum(DARK, (0, 2.5, 0), 4.65, 1, "y", count=48)
    for j in range(8):
        a = tau * j / 8
        block(k, a, GOLD, 12.08, 0, 10.62, 0.37, 9.86, 1.84, 0.09)
        for t in (-3.38, 0, 3.38):
            chevron(k, a, GOLD, 10.05, t, 12.24, 0.98, 1.62, 0.77)
        block(k, a, DARK, 12.28, 0, 10.62, 0.12, 4.99, 1.49)
        block(k, a, "Glass", 12.37, 0, 10.62, 0.13, 4.46, 1.12)
        block(k, a, "Drive", 12.44, 0, 10.62, 0.1, 3.96, 0.42)
        if k.fine:
            bolts(k, a, 12.1, 9.49, 12.31, 12, 0.087)
            for t in (-1, 1):
                for i in range(4):
                    # Staggered replaceable wear plates on the inside of the chute.
                    rings = []
                    for d in (2.33 + i * 2.22, 4.47 + i * 2.22):
                        r = 3.46 + (d - 2.1) * 0.649
                        rings.append(
                            [
                                point(a, r + u, t * v * r, d)
                                for u, v in (
                                    (-0.18, 0.039),
                                    (-0.18, 0.387),
                                    (0.18, 0.387),
                                    (0.18, 0.039),
                                )
                            ]
                        )
                    k.loft(LIGHT if (i + j) % 3 == 0 else IRON, rings)
                for i in range(4):
                    block(k, a, IRON, 12.51, t * (0.43 + 0.52 * i), 10.62, 0.21, 0.12, 1.41)
            for d in (3.3, 4.26, 5.22, 6.18, 7.14):
                r = 5.4 + (d - 1) * 0.75
                block(k, a, OXIDE, r, 0, d, 1.1, r * 0.69, 0.52, 0.09)


def brace(k, a):
    # Each inclined spar terminates in a beacon head and a lower shock foot.
    for mat, w, offset in ((DARK, 2.94, 0), (IRON, 2.44, 0.39)):
        k.loft(
            mat,
            [
                [
                    point(a, r + offset + x, t, d)
                    for x, t in ((-1.26, -w / 2), (1.26, -w / 2), (1.26, w / 2), (-1.26, w / 2))
                ]
                for r, d in ((5.4, -11), (6.5, -5), (13.36, 7.72), (13.36, 12.74))
            ],
            0.14,
        )
    for s, r, d in ((1, 13.69, 11.1), (-1, 5.58, -10.48)):
        block(k, a, LIGHT, r, 0, d, 3.06, 3.35, 4.74, 0.21)
        block(k, a, GOLD, r + 1.46, 0, d, 0.51, 3.39, 2.36, 0.09)
        block(k, a, DARK, r, 0, d + s * 2.39, 2.78, 2.98, 0.62, 0.14)
        block(k, a, "Signal", r, 0, d + s * 2.69, 1.83, 2.08, 0.31)
        for t in (-1, 1):
            block(k, a, "Pearl", r + 1.74, t * 1.15, d, 0.07, 0.22, 2.2)
            if k.fine:
                block(k, a, IRON, r, t * 0.61, d + s * 2.86, 2.67, 0.12, 0.18)
            if k.fine and s > 0:
                k.beam(
                    OXIDE, point(a, 6.71, t * 1.47, -6.09), point(a, 13.37, t * 1.47, 6.52), 0.31, 0.31
                )
        if k.fine:
            bolts(k, a, r - 1.1, 2.42, d + s * 2.72, 4, 0.12)
            grille(k, a, r, 0, d - s * 2.38, 2.2, 2.61, 9)
    if k.fine:
        for j in range(9):
            block(
                k,
                a,
                GOLD if j in (1, 2, 6, 7) else LIGHT,
                8.48 + 0.72 * j,
                0,
                -4.29 + 1.33 * j,
                1.02,
                2.17,
                1.05,
                0.1,
            )


def bank(k):
    k.drum(DARK, (0, 8.65, 0), 4.03, 10.15, "y", count=48)
    for d in (-13.48, -6.5, -3.18, 0.55):
        sleeve(k, IRON, [(d, 5.51), (d + 0.71, 5.51), (d + 0.71, 3.9), (d, 3.9)], bevel=0.09)
    for i in range(8):
        a = tau * i / 8
        block(k, a, GOLD, 5.51, 0, -13.09, 0.35, 4.34, 0.73, 0.09)
        block(k, a, GOLD, 4.69, 0, -13.5, 0.87, 3.68, 0.12)
        block(k, a, IRON, 3.08, 0, -13.77, 1.05, 1.99, 0.29)
        for d in (-9.67, 0.07):
            k.drum(OXIDE, point(a, 4.62, 0, d), 1.19, 6.31, "y", count=24, bevel=0.09)
            for t in (-1, 1):
                block(k, a, IRON, 5.64, t * 0.71, d, 0.63, 0.38, 5.92, 0.09)
            block(k, a, "Glass", 5.83, 0, d, 0.2, 0.91, 4.67)
            block(k, a, "Drive", 5.93, 0, d, 0.12, 0.34, 4.11)
            if k.fine:
                for j in range(-5, 6):
                    block(k, a, DARK, 5.98, 0, d + 0.45 * j, 0.17, 1.84, 0.099)


def build(fine):
    k = Kit(fine)
    k.group = "Collector"
    hopper(k)
    bank(k)
    k.group = "Load bearing arms"
    for j in range(4):
        brace(k, tau * (j + 0.5) / 4)
    # Radial tools work with a Y bore. Stand the intake upright on Z.
    for body in k.bodies.values():
        body.points = [(x, z, -y) for x, y, z in body.points]
    return k

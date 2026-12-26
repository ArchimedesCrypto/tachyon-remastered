"""ACCELERATOR_RING. Six induction shoes bolted into an octagonal box girder."""

from math import tau

from .arena import bolts, chevron, dress_steel, grille, sleeve
from .capital import DARK, GOLD, IRON, LIGHT, OXIDE
from .parts import Kit
from .relay import block, panel, point

TILING = {IRON: 0.12, LIGHT: 0.16, GOLD: 0.13, OXIDE: 0.15}


def dress(paints):
    dress_steel(paints, 1087)


def girder(k):
    k.group = "Armoured octagon"
    sleeve(k, DARK, [(-2, 24), (2, 24), (2, 19.7), (-2, 19.7)])
    for s in (-1, 1):
        for mat, r, d, w in ((IRON, 24.35, 2.35, 1), (GOLD, 20.65, 2.26, 0.94)):
            sleeve(
                k, mat, [(s * z, x) for z, x in ((1, r), (d, r), (d, r - w), (1, r - w))], bevel=0.07
            )
        sleeve(
            k, OXIDE, [(s * d, r) for d, r in ((0.36, 19.8), (1.4, 19.8), (1.4, 19.16), (0.36, 19.16))]
        )
        for i in range(8):
            a = tau * i / 8
            for j in (-1, 1):
                block(k, a, IRON, 22, j * 4.55, s * 2.1, 2.58, 8.94, 0.67, 0.12)
                block(k, a, GOLD, 22, j * 6.8, s * 2.44, 2.56, 4.27, 0.16, 0.04)
                for t in (5.35, 6.7, 8.05):
                    panel(
                        k,
                        a,
                        DARK,
                        [
                            (r, j * (t + v))
                            for r, v in ((20.76, -0.61), (20.76, 0.02), (23.24, 0.81), (23.24, 0.18))
                        ],
                        s * 2.5,
                        s * 2.54,
                    )
                if k.fine:
                    grille(k, a, 22, j * 3, s * 2.48, 1.7, 2.6, 9)
                    block(k, a, LIGHT, 22, j * 0.85, s * 2.46, 2.48, 1.35, 0.28, 0.05)
            if k.fine:
                bolts(k, a, 23.85, 18.7, s * 2.38, 16, 0.105)
                for j in range(-3, 4):
                    block(
                        k,
                        a,
                        GOLD if abs(j) == 2 else IRON,
                        24.16,
                        j * 2.8,
                        s * 0.54,
                        0.63,
                        2.68,
                        0.98,
                        0.07,
                    )
                    for t in (-0.61, 0, 0.61):
                        block(k, a, DARK, 24.49, j * 2.8 + t, s * 0.55, 0.06, 0.23, 0.76)
            a += tau / 16
            block(k, a, LIGHT, 24.22, 0, s * 1.46, 4.62, 2.58, 2.79, 0.27)
            block(k, a, DARK, 24.38, 0, s * 2.83, 3.4, 1.85, 0.31, 0.1)
            block(k, a, "Signal", 24.38, 0, s * 3, 2.52, 0.41, 0.09)
            if k.fine:
                for t in (-0.54, 0.54):
                    block(k, a, IRON, 24.38, t, s * 3, 2.93, 0.19, 0.19)


def shoe(k, a):
    k.group = "Induction pylons"
    outline = [(14, -2.1), (15.6, -3.05), (20.7, -3.05), (24.8, -1.94)]
    outline += [(r, -t) for r, t in reversed(outline)]
    panel(k, a, DARK, outline, -3.23, 3.23, 0.23)
    for s in (-1, 1):
        block(k, a, OXIDE, 16.7, 0, s * 2.36, 4.78, 5.2, 2.32, 0.23)
        block(k, a, LIGHT, 21.3, 0, s * 3.23, 7.78, 4.93, 1.48, 0.24)
        block(k, a, DARK, 19.62, 0, s * 3.94, 5, 3.85, 0.24, 0.11)
        block(k, a, "Glass", 19.62, 0, s * 4.07, 4.63, 3.56, 0.07)
        for j in range(3):
            chevron(k, a, "Drive", 17.6 + j * 1.29, 0, s * 4.13, 0.88, 1.54, 0.59)
        block(k, a, GOLD, 23.63, 0, s * 3.97, 2.73, 4.54, 0.36, 0.09)
        block(k, a, "Pearl", 22.65, 0, s * 4.15, 0.17, 4.33, 0.04)
        block(k, a, IRON, 14.67, 0, s * 2.7, 1.48, 4.7, 2.41, 0.18)
        block(k, a, "Signal", 13.94, 0, s * 1.01, 0.32, 3.65, 0.74)
        if k.fine:
            grille(k, a, 14.69, 0, s * 3.94, 0.86, 3.6, 10)
            bolts(k, a, 24.59, 3.95, s * 4.17, 5, 0.13)
            for t in (-1, 1):
                block(k, a, IRON, 18.9, t * 2.78, s * 2.8, 6.55, 0.64, 1.62, 0.13)
                for j in range(5):
                    block(k, a, GOLD, 16.49 + j * 0.74, t * 2.82, s * 3.6, 0.43, 0.71, 0.41, 0.045)
                for r in (19.91, 21.25):
                    k.drum(LIGHT, point(a, r, t * 2.8, s * 3.63), 0.22, 0.24, "y", count=8)
    if k.fine:
        for j in range(-4, 5):
            block(k, a, LIGHT, 13.86, j * 0.47, 0, 0.28, 0.12, 3.86, 0.04)


def build(fine):
    k = Kit(fine)
    girder(k)
    for i in range(6):
        shoe(k, tau * i / 6)
    return k

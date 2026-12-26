"""Colony Orbital Station. Eight inhabited sectors and a twin-ended freight hub.

E10 candidates in plan/objects.csv: GENERIC_COLONY_STATION, GANYMEDE_STATION, FRONTIER_STARBASE.
"""

from math import pi

from .capital import BLUE, DARK, LIGHT, IRON
from .outpost import Yard, GUIDE, AMBER, paint

TILING = {IRON: 0.038, LIGHT: 0.033, BLUE: 0.047}


def dress(paints):
    paint(paints, 1134, "91a997")


def hub(k):
    k.group = "Freight hub"
    k.drum(IRON, (0, 0, 0), 35, 78, count=48)
    for s in (-1, 1):
        k.axial = s
        k.berth(65, BLUE, 1 if s > 0 else 2)
        k.axial = 0
        k.ring(BLUE, (0, 0, s * 39), 36, 28, 8, count=48)
        k.ring(LIGHT, (0, 0, s * 29), 38, 30, 5, count=48)
        k.ring(DARK, (0, 0, s * 23), 36, 31, 7, count=48)
        if k.fine:
            k.ring(DARK, (0, 0, s * 7), 36, 33, 5, count=48)
            k.ring(LIGHT, (0, 0, s * 10), 37, 33, 1.8, count=48)
        for i in range(8):
            k.angle = i * pi / 4
            k.gallery(36, s * 23, 22, 4)
            if k.fine:
                k.box(IRON, (13, 34, s * 23), (3.5, 6, 17))
                k.box(AMBER, (13, 37, s * 23), (0.77, 0.4, 6))
                if i % 2:
                    k.gallery(36, s * 7, 24, 3.5, 2)
                    for x in (-10, 10):
                        k.box(IRON, (x, 34, s * 14), (4, 4, 11))
                        k.box(BLUE, (x, 36, s * 14), (2.8, 1, 8))
                k.grille(0, 32, s * 43, 10, 5)
        k.angle = 0
        for t in (-1, 1):
            k.box(IRON, (0, t * 24, s * 43), (25, 11, 18))
            k.aerial(t * 8, t * 24, s * 50, s * 33)
            k.aerial(-t * 6, t * 24, s * 50, s * 19)
            if k.fine:
                for j in range(5):
                    k.box(LIGHT, (0, t * 30, s * (39 + 3 * j)), (23, 2, 1.3))
                k.lathe(
                    LIGHT,
                    (0, t * 27, s * 56),
                    "y",
                    [(t * d, r) for d, r in ((-4, 2), (3, 7), (4, 7), (0, 2))],
                    24,
                    loop=False,
                )
                k.drum(DARK, (0, t * 32, s * 56), 0.53, 11, "y", count=10)


def wheel(k):
    k.group = "Habitats"
    k.octagon(IRON, [(-17, 137), (-11, 145), (11, 145), (17, 137)], 111, 9)
    for s in (-1, 1):
        k.octagon(LIGHT, [(s * 16 - 2, 136), (s * 16 + 2, 136)], 114)
        k.octagon(BLUE, [(s * 10 - 1.5, 146), (s * 10 + 1.5, 146)], 110)
        k.octagon(LIGHT, [(s * 4 - 1, 147), (s * 4 + 1, 147)], 142)
        for i in range(8):
            k.angle = i * pi / 4
            k.gallery(145, s * 6.8, 112, 3.6)
            k.gallery(-111, s * 6, 84, 4, 3.5)
            if k.fine:
                k.skin(
                    LIGHT,
                    (-46, 115, s * 18),
                    (46, 115, s * 18),
                    (-55, 135, s * 18),
                    (55, 135, s * 18),
                    (0, 0, s),
                    7,
                )
                for x in (-41, -15, 15, 41):
                    k.box(IRON, (x, 125, s * 18), (5, 26, 3))
                    k.box(DARK, (x, 125, s * 19.5), (2.6, 21, 0.61))
                    k.box("Pearl", (x, 125, s * 19.9), (1, 15, 0.29))
                    k.box(IRON, (x, 146, s * 6), (3.7, 3.7, 13))
                    k.box(GUIDE, (x, 148, s * 6), (1.6, 0.68, 2.5))
                k.grille(0, 125, s * 18.4, 14, 12)
        k.angle = 0
    for i in range(8):
        k.angle = i * pi / 4
        k.gallery(145, 0, 110, 5)
        # Container clamps project beyond the pressure envelope.
        for t in (-1, 1):
            x = t * 29
            k.box(DARK, (x, 146, 0), (21, 6, 27))
            k.shell(
                BLUE if i % 2 else LIGHT,
                [(148, 9, -13, 13, x), (159, 9, -13, 13, x), (162, 7, -11, 11, x)],
            )
            for s in (-1, 1):
                k.box(IRON, (x, 155, s * 6), (19, 15, 2))
                k.box("Pearl", (x, 162.6, s * 6), (10, 0.55, 0.74))
                if k.fine:
                    for j in range(6):
                        k.box(IRON, (x - 5 + 2 * j, 162, s * 3), (0.74, 0.83, 4))
                    k.box(AMBER, (x, 162.1, s * 9), (5, 0.5, 0.91))
    k.angle = 0


def truss(k):
    k.group = "Transit"
    k.shell(IRON, [(29, 15, -17, 17), (48, 7, -7, 7), (94, 7, -7, 7), (114, 18, -15, 15)])
    for s in (-1, 1):
        for t in (-1, 1):
            k.beam(LIGHT, (s * 9, 32, t * 24), (s * 12, 72, t * 10), 3, 3)
            k.beam(LIGHT, (s * 12, 72, t * 10), (s * 16, 114, t * 17), 3, 3)
            k.box(BLUE, (s * 12, 73, t * 9), (4, 73, 4))
            if k.fine:
                k.drum(IRON, (s * 7, 72, t * 6), 1.4, 74, "y", count=12)
                for j in range(6):
                    k.box(DARK, (s * 12, 41 + j * 12, t * 9), (4.6, 2, 4.6))
                    k.box(AMBER, (s * 14, 41 + j * 12, t * 9), (1, 1.1, 1.5))
        for j in range(6):
            z = 9 * (-1) ** j
            k.beam(IRON, (s * 12, 37 + j * 12, z), (s * 12, 49 + j * 12, -z), 2, 2)
        if k.fine:
            k.skin(IRON, (-5, 48, s * 7), (5, 48, s * 7), (-5, 94, s * 7), (5, 94, s * 7), (0, 0, s), 4)


def build(fine):
    k = Yard(fine, 1134)
    hub(k)
    wheel(k)
    for i in range(4):
        k.angle = i * pi / 2
        truss(k)
    return k

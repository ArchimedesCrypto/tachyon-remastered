"""Bora Starbase. Ore transfer bridgework around a blast-armoured refinery.

E10 candidates in plan/objects.csv: MP_BORA_BASE, BORA_INDEP_MINING_FACILITY.
"""

from math import cos, sin, pi

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE
from .outpost import Yard, GUIDE, AMBER, paint

TILING = {IRON: 0.036, GOLD: 0.044, LIGHT: 0.041, OXIDE: 0.033}


def dress(paints):
    paint(paints, 1071, "49cd78", bora=True)


def bunker(k):
    k.group = "Refinery"
    k.octagon(
        OXIDE,
        [(-68, 19), (-60, 31), (-34, 35), (-22, 49), (23, 49), (36, 39), (49, 33), (57, 20)],
        pitch=7,
    )
    for s in (-1, 1):
        z = s * 24
        k.octagon(IRON, [(z - 6, 49), (z - 4, 53), (z + 4, 53), (z + 6, 49)], 32, 7)
        k.octagon(GOLD, [(z - 1.8, 53.3), (z + 1.8, 53.3)], 51)
        k.octagon(DARK, [(s * 43 - 5, 37), (s * 43 + 5, 37)], 29)
        k.octagon(IRON, [(s * 49 - 2, 38), (s * 49 + 2, 38)], 29)
        for i in range(8):
            k.angle = i * pi / 4
            k.gallery(37, s * 44, 27, 4)
            k.box("Pearl", (0, 37.5, s * 46.5), (21, 0.42, 0.46))
            if k.fine:
                for x in (-14, 14):
                    k.box(IRON, (x, 37, s * 43), (2.4, 4, 13))
                for j in range(7):
                    x = (j - 3) * 5
                    k.beam(DARK, (x - 1, 53.35, z - 1.75), (x + 1, 53.35, z + 1.75), 0.26, 2)
        k.angle = 0
    k.octagon(IRON, [(55, 19), (61, 18), (67, 10)], pitch=4)
    k.aerial(0, 0, 65, 41)
    k.aerial(0, 0, -66, -17)
    for x in (-11, 11):
        k.aerial(x, 0, 60, 22)
        k.aerial(x, 0, -65, -14)


def farm(k):
    k.group = "Tank cradles"
    k.box(DARK, (0, 56, 0), (26, 28, 26))
    for s in (-1, 1):
        z = s * 16
        profile = [
            (16 * sin(a * pi / 12), 16 * cos(a * pi / 12))
            for a in (range(-5, 6) if k.fine else (-5, -3, 0, 3, 5))
        ]
        k.lathe(LIGHT, (0, 70, z), "z", profile, 24, loop=False)
        k.ring(GOLD, (0, 70, z), 16.6, 14.6, 3.3, count=24)
        k.drum(IRON, (0, 70, s * 32), 5, 2, count=16)
        k.drum(GUIDE, (0, 70, s * 33), 0.84, 0.86, count=10)
        for t in (-1, 1):
            k.beam(OXIDE, (t * 13, 45, s * 31), (t * 17, 76, s * 6), 3, 3)
            if k.fine:
                k.ring(DARK, (0, 70, z + t * 2), 16.4, 15, 0.67, count=24)
                k.ring(IRON, (0, 70, z + t * 10), 13.3, 11, 1, count=24)
                k.beam(IRON, (t * 16, 57, s * 22), (t * 16, 79, s * 3), 1.2, 1.2)
                k.drum(OXIDE, (t * 3, 57, s * 32), 1, 26, "y", count=10)


def arm(k, number):
    k.group = "Ore transfer"
    k.berth(147, GOLD, number)
    k.shell(OXIDE, [(45, 21, -19, 19), (65, 15, -12, 12), (105, 15, -12, 12), (122, 26, -16, 16)])
    for s in (-1, 1):
        k.box("Glass", (s * 15, 84, 0), (1, 40, 4))
        k.box(IRON, (0, 84, s * 12), (28, 53, 3))
        k.box(GOLD, (0, 80, s * 13.6), (27, 7, 0.5))
        k.box("Pearl", (0, 85, s * 13.6), (27, 1, 0.46))
        for j in range(6):
            a = 10 * (-1) ** j
            k.beam(
                GOLD if j in (1, 4) else LIGHT,
                (s * 20, 50 + j * 12, a),
                (s * 20, 62 + j * 12, -a),
                2.5,
                2.5,
            )
        for t in (-1, 1):
            k.box(IRON, (s * 19, 85, t * 10), (5, 77, 5))
            k.box(GOLD, (s * 20, 114, t * 11), (7, 8, 7))
            if k.fine:
                k.drum(OXIDE, (s * 16, 85, t * 5), 1.7, 68, "y", count=12)
                k.drum(IRON, (s * 20, 85, t * 13), 1, 68, "y", count=12)
                for j in range(6):
                    k.box(DARK, (s * 19, 56 + 12 * j, t * 10), (6, 1.5, 6))
                    k.box(AMBER, (s * 22, 56 + 12 * j, t * 10), (0.6, 1, 1.3))
        if k.fine:
            k.skin(
                IRON,
                (-13, 55, s * 13.5),
                (13, 55, s * 13.5),
                (-13, 114, s * 13.5),
                (13, 114, s * 13.5),
                (0, 0, s),
                5,
            )
            k.grille(s * 7, 97, 13.8, 8, 14)
            k.aerial(s * 23, 123, s * 15, s * 12)


def build(fine):
    k = Yard(fine, 1071)
    bunker(k)
    for i in range(4):
        k.angle = i * pi / 2
        arm(k, i + 1)
        k.angle += pi / 4
        farm(k)
    return k

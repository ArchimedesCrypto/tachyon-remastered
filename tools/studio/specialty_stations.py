"""Original E10 architecture. Rebuild with python -m tools.studio build <id>.

Dimensions refer to candidate component envelopes in the base inventory.
The assemblies, docking points and lighting are interpretations. Compiled
station definitions do not establish parent transforms in the inventory.
"""

from typing import Callable
from dataclasses import dataclass
from math import cos, sin, pi, tau, tan

from .capital import BLUE, DARK, IRON, LIGHT, lamp
from .outpost import AMBER, GUIDE, Yard, paint

GLASS = "Glass"
TRIM = "Pearl"


# One common review scale keeps all five assemblies inside shape.h's +/-32 envelope.
SCALE = 1 / 24


class StationYard(Yard):
    def raw(self, finish, vertices, faces, bevel=0):
        scaled = [tuple(c * SCALE for c in p) for p in vertices]
        super().raw(finish, scaled, faces, bevel * SCALE)


@dataclass(frozen=True)
class Station:
    layout: Callable[[Yard], None]
    seed: int
    enamel: str
    trim: str
    guides: str
    windows: str
    pitch: float

    @property
    def TILING(self):
        pitch = self.pitch / SCALE
        rates = {IRON: pitch, LIGHT: pitch * 0.8, BLUE: pitch * 1.2}
        if self.layout is halley:
            rates["Copper"] = 0.35
        return rates

    def build(self, fine):
        kit = StationYard(fine, self.seed)
        self.layout(kit)
        return kit

    def dress(self, paints):
        import bpy
        import numpy as np
        from .finishes import linear, rgb, texture

        paint(paints, self.seed, self.guides)
        if "Copper" in paints:
            from .rubble import patina

            patina(paints, {"Copper": ("594a49", 0.86, 0.08)}, self.seed)
        lamp(paints[AMBER], self.windows, 4.5)
        shader = paints[TRIM].node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*linear(rgb(self.trim)), 1)
        shader.inputs["Metallic"].default_value = 0.69
        # Preserve edge wear and the gridded hull seams under each livery.
        node = paints[BLUE].node_tree.nodes["Principled BSDF"].inputs["Base Color"].links[0].from_node
        old = node.image
        values = np.empty(len(old.pixels), np.float32)
        old.pixels.foreach_get(values)
        tint = values.reshape(1024, 1024, 4)[:, :, 1:2] / 0.30
        node.image = texture("District enamel", tint * rgb(self.enamel))
        bpy.data.images.remove(old)


def portal(k, y, z, w):
    """Recessed shutters inside a cantilevered docking hood on the -Y face."""
    k.group = "Arrivals"
    k.shell(
        IRON,
        [
            (y, w * 0.54, z - w * 0.23, z + w * 0.23),
            (y + w * 0.42, w * 0.66, z - w * 0.29, z + w * 0.32),
        ],
        1,
    )
    k.box(DARK, (0, y - 1, z), (w * 0.86, 3, w * 0.34))
    for s in (-1, 1):
        k.box(GUIDE, (0, y - 3, z + s * w * 0.157), (w * 0.8, 2, w * 0.013))
        k.box(TRIM, (s * w * 0.45, y - 2, z), (w * 0.04, 6, w * 0.30))
    if k.fine:
        for j in range(13):
            k.box(GLASS, ((j - 6) * w * 0.059, y - 2.6, z), (w * 0.055, 1, w * 0.26))
            k.box(AMBER, ((j - 6) * w * 0.059, y - 4, z - w * 0.19), (w * 0.025, 1, 1))


def lantern(k, x, y, z, r):
    """Smoked dome with meridian ribs over an illuminated drum."""
    k.drum(TRIM, (x, y, z), r * 1.06, r * 0.15, count=48)
    k.drum(GUIDE, (x, y, z + r * 0.09), r, r * 0.055, count=48)
    n = 9 if k.fine else 4
    arc = [(r * (0.11 + 0.72 * sin(i * 1.51 / n)), r * cos(i * 1.51 / n)) for i in range(n + 1)]
    k.lathe(GLASS, (x, y, z), "z", arc, count=48, loop=False)
    if k.fine:
        for j in range(16):
            a = j * pi / 8
            points = [(x + b * cos(a), y + b * sin(a), z + h) for h, b in arc]
            for p, q in zip(points, points[1:]):
                k.beam(TRIM, p, q, r * 0.026, r * 0.025)
        for h, b in arc[2:-1:2]:
            k.ring(IRON, (x, y, z + h), b + r * 0.012, b - r * 0.04, r * 0.024, count=64)
    k.drum(TRIM, (x, y, z + r * 0.83), r * 0.13, r * 0.05)


def belt(k, radius, z, height, sides=12):
    """Faceted ribbon windows with dark mullions and alternating suites."""
    a = k.angle
    for i in range(sides):
        k.angle = a + tau * i / sides
        width = 1.91 * radius * tan(pi / sides)
        k.gallery(radius, z, width, height, max(2, height * 0.72))
        if k.fine:
            k.box(TRIM, (width * 0.49, radius + 1, z), (width * 0.032, 3, height * 1.36))
    k.angle = a


# Single-stroke marquee letters, in a four by six cell.
STROKES = {
    "A": ("062046", "1333"),
    "C": ("40000646",),
    "D": ("06003041453606",),
    "E": ("40000646", "0333"),
    "H": ("0006", "4046", "0343"),
    "I": ("0040", "2026", "0646"),
    "L": ("000646",),
    "N": ("06004640",),
    "P": ("06003041423303",),
    "R": ("06003041423303", "2346"),
    "S": ("400003434606",),
    "T": ("0040", "2026"),
}


def marquee(k, text, y, z, step):
    width = step * (6 * len(text) + 2)
    k.box(DARK, (0, y, z), (width, 4, 10 * step), 0.8)
    for s in (-1, 1):
        k.box(AMBER, (0, y - 2, z + s * step * 4.5), (width, 1, step * 0.35))
    if k.fine:
        for i, letter in enumerate(text):
            x = (6 * i - len(text) * 3 + 1) * step
            for line in STROKES[letter]:
                pts = [
                    (x + int(u) * step, y - 2.6, z + (3 - int(v)) * step)
                    for u, v in zip(line[::2], line[1::2])
                ]
                for p, q in zip(pts, pts[1:]):
                    k.beam(GUIDE, p, q, step * 0.61, step * 0.61)


def atlantic(k):
    """ASTRIP span, tiered neon crown and corner hotels seen from the Strip."""
    k.group = "Casino podium"
    k.octagon(IRON, [(-340, 125), (-270, 214), (-175, 214), (-94, 123), (-50, 85)])
    k.drum(DARK, (0, 0, 100), 94, 367, count=48)
    for z in (-244, -157):
        belt(k, 214, z, 14, 8)
    for z in (16, 218):
        k.group = "Sky lounges"
        k.octagon(BLUE, [(z - 69, 94), (z - 20, 221), (z + 19, 221), (z + 27, 191)])
        belt(k, 221, z, 23, 8)
        for h, mat in ((-21, GUIDE), (20, TRIM), (26, AMBER)):
            k.octagon(mat, [(z + h - 2, 223), (z + h + 2, 223)], 174)
        for i in range(8):
            k.angle = pi * i / 4
            k.beam(TRIM, (0, 92, z - 76), (0, 225, z - 18), 12, 13)
            k.box(LIGHT, (0, 204, z + 32), (76, 52, 24), 3)
            k.box(GUIDE, (0, 218, z + 44), (57, 16, 5))
            if k.fine:
                for j in range(5):
                    k.box(AMBER, ((j - 2) * 13, 231, z + 32), (6, 3, 11))
                k.grille(0, 154, z + 28, 54, 54)
        k.angle = 0
    lantern(k, 0, 0, 265, 113)
    belt(k, 94, 102, 55)
    for i in range(4):
        k.angle = i * pi / 2
        k.box(TRIM, (0, 92, 105), (15, 13, 150))
        k.box(GUIDE, (0, 100, 105), (5, 6, 144))
        k.aerial(0, 197, 241, 129)
        k.group = "Boulevards"
        k.shell(DARK, [(175, 91, -312, -237), (666, 83, -342, -272)])
        for s in (-1, 1):
            k.beam(TRIM, (s * 72, 184, -237), (s * 72, 666, -272), 16, 18)
            k.beam(AMBER, (s * 72, 184, -227), (s * 72, 666, -262), 4, 4)
            k.beam(IRON, (s * 64, 199, -258), (s * 64, 568, -55), 20, 24)
            if k.fine:
                for j in range(14):
                    k.box(GUIDE, (s * 83, 241 + j * 30, -270 - j * 2.2), (8, 18, 6))
        k.group = "Hotels"
        for x, top in ((-70, 48), (70, 163)):
            k.box(IRON, (x, 578, (top - 290) / 2), (130, 149, top + 290), 8)
            k.box(TRIM, (x, 578, top), (142, 163, 12), 2)
            k.box(BLUE, (x, 578, top + 12), (109, 139, 18), 3)
            for s in (-1, 1):
                k.box(GUIDE, (x + s * 57, 654, (top - 277) / 2), (6, 7, top + 277))
            for j in range(1, (top + 285) // 40 + 1):
                h = top + 13 - j * 40
                if k.fine or j % 3 == 1:
                    k.box(GLASS, (x, 578, h), (135, 154, 20))
                    k.box(AMBER, (x, 578, h + 9), (138, 157, 3))
                if k.fine:
                    for u in range(-5, 6):
                        for side in (-1, 1):
                            if k.rng.random() > 0.23:
                                k.box(AMBER, (x + u * 9, 578 + side * 78, h - 2), (5, 3, 7))
                            if x * side > 0:
                                k.box(TRIM, (x + side * 68, 578 + u * 13, h - 3), (3, 4, 19))
    k.angle = 0
    marquee(k, "ATLANTIC", -224, 0, 3.6)
    portal(k, -221, -189, 138)


def redship(k):
    """RCFRNT's broad, low bow and claws, paired tall RCTHRS outriggers."""
    k.hull(
        "Casino liner",
        [
            (-430, -55, 55, -37, 27),
            (-349, -129, 129, -68, 53),
            (-250, -132, 132, -68, 53),
            (-209, -102, 102, -46, 32),
            (80, -74, 74, -36, 34),
            (298, -47, 47, -29, 22),
        ],
        LIGHT,
        cheek=BLUE,
        side=DARK,
        pitch=23,
    )
    portal(k, -435, -7, 86)
    k.group = "Penthouse"
    k.shell(BLUE, [(-354, 74, 40, 56), (-307, 93, 49, 72), (-236, 85, 36, 72), (-168, 42, 23, 44)], 2)
    k.box(GLASS, (0, -270, 75), (139, 67, 15), 4)
    k.box(TRIM, (0, -270, 83), (141, 70, 4), 1)
    marquee(k, "REDSHIP", -305, 78, 2.6)
    lantern(k, 0, -264, 85, 35)

    # Keep the bevel slope constant so tiled armour lies flush on tapered bays.
    def bay(y, center, width, top):
        return (y, center - width / 2, center + width / 2, top - width * 193 / 121, top)

    for s in (-1, 1):
        k.hull(
            "Pincers",
            [
                (-265, 85, 124, -36, 31),
                (-170, 75, 102, -27, 20),
                (-33, 64, 101, -28, 21),
                (23, 47, 104, -41, 34),
            ],
            BLUE,
            s=s,
            side=IRON,
            pitch=18,
        )
        k.hull(
            "Engine sponsons",
            [
                bay(-83, 145, 66, 26),
                (15, 99, 220, -95, 98),
                (214, 99, 220, -95, 98),
                bay(310, 160, 88, 80),
                bay(417, 160, 66, 52),
            ],
            IRON,
            s=s,
            deck=BLUE,
            cheek=LIGHT,
            pitch=22,
        )
        k.group = "Drive housings"
        x = s * 160
        for z in (-36, 36):
            k.drum(DARK, (x, 361, z), 36, 126, "y", count=32)
            k.ring(TRIM, (x, 419, z), 37, 30, 14, "y")
            k.drum(GUIDE, (x, 425, z), 29, 3, "y")
            if k.fine:
                for j in range(6):
                    k.ring(IRON, (x, 337 + j * 12, z), 38, 32, 5, "y")
        for y, h in ((-24, 22), (183, 18)):
            k.box(DARK, (s * 96, y, 0), (105, 56, 65), 5)
            k.box(TRIM, (s * 94, y, 33), (83, h, 6))
        k.box(BLUE, (x, 108, 97), (54, 208, 12), 4)
        k.box(GUIDE, (x, 108, 104), (5, 201, 3))
        if k.fine:
            for j in range(6):
                y = 26 + j * 34
                k.beam(TRIM, (s * 202, y, 98), (s * 221, y, 48), 4, 4)
                k.box(DARK, (s * 212, y, 73), (10, 20, 10))
            for j in range(8):
                k.grille(x + s * 16, 21 + j * 25, 104, 16, 19)
                k.box(TRIM, (x - s * 16, 21 + j * 25, 104), (17, 9, 3))
            for j in range(13):
                k.box(IRON, (s * 211, 27 + j * 14, 0), (17, 8, 80))
                k.box(AMBER, (s * 220, 27 + j * 14, 0), (2, 5, 52))
        k.angle = -s * pi / 2
        for z in (-19, -6, 7, 20):
            k.box(GLASS, (s * 299, 132, z), (96, 3, 10))
            if k.fine:
                for i in range(14):
                    k.box(AMBER, (s * 299 + 6.4 * (i - 6.5), 134, z), (4.6, 2, 5))
        k.angle = 0
    k.group = "Promenade"
    for j in range(6):
        y = -142 + j * 67
        k.shell(BLUE, [(y - 28, 48, 21, 49), (y + 28, 48, 21, 49)], 2)
        k.box(GLASS, (0, y, 52), (71, 44, 10), 3)
        for s in (-1, 1):
            k.box(AMBER, (s * 36, y, 55), (3, 43, 3))
        if k.fine:
            for i in range(9):
                k.box(TRIM, (0, y + 5 * (i - 4), 57), (73, 1, 2))


def hajod(k):
    """HABMAIN's 566 x 222 x 271 tapered habitat with garden terraces."""
    k.group = "Baronial keep"
    k.loft(
        IRON,
        [
            [
                (s * w, y, z)
                for s, y, w in ((-1, -111, 283), (1, -111, 283), (1, 111, 191), (-1, 111, 191))
            ]
            for z in (-134, 137)
        ],
        6,
    )
    for z in (-118, -39, 55, 122):
        k.plate(TRIM, [(-288, -117), (288, -117), (194, 117), (-194, 117)], z - 4, z + 4, 1)
        k.plate(BLUE, [(-286, -115), (286, -115), (193, 115), (-193, 115)], z - 13, z - 4)
    k.angle = pi
    for z in (-94, -66, -10, 13, 36, 76, 99):
        k.gallery(112, z, 540, 13, 7)
    k.angle = 0
    k.box(DARK, (0, -138, -71), (225, 94, 114), 7)
    portal(k, -201, -72, 174)
    k.group = "Winter gardens"
    for s in (-1, 1):
        k.box(BLUE, (s * 121, 0, 138), (84, 189, 8), 3)
        for i in range(3):
            k.drum(GLASS, (s * 121 + (i - 1) * 25, 0, 143), 13, 177, "y", count=16)
        if k.fine:
            for j in range(13):
                k.box(TRIM, (s * 121, j * 14 - 84, 153), (81, 2, 4))
            k.skin(
                LIGHT,
                (s * 283, -111, -129),
                (s * 191, 111, -129),
                (s * 283, -111, 133),
                (s * 191, 111, 133),
                (s, 0.41, 0),
                14,
            )
        for x in (89, 175):
            k.box(LIGHT, (s * x, -118, 5), (15, 29, 262), 3)
            k.box(TRIM, (s * x, -134, 5), (6, 5, 258))
        for side in (-1, 1):
            x, y = s * (241 if side < 0 else 185), side * 104
            k.group = "Bastions"
            k.lathe(
                LIGHT,
                (x, y, 0),
                "z",
                [(-182, 28), (-139, 62), (-92, 55), (92, 51), (147, 64), (168, 46)],
                24,
                loop=False,
            )
            for z, r in ((-133, 63), (110, 57), (145, 65), (173, 47)):
                k.drum(BLUE, (x, y, z), r, 11)
                k.drum(TRIM, (x, y, z + 6), r + 1, 3)
            k.drum(GLASS, (x, y, 186), 38, 18)
            k.drum(AMBER, (x, y, 185), 39, 4)
            k.drum(IRON, (x, y, 198), 42, 11)
            k.aerial(x, y, 200, 57)
            if k.fine:
                for j in range(12):
                    a = j * pi / 6
                    u, v = x + 54 * cos(a), y + 54 * sin(a)
                    k.box(IRON, (u, v, 4), (13, 15, 191), 1, a)
                    k.box(TRIM, (x + 61 * cos(a), y + 61 * sin(a), 34), (4, 6, 114), 0, a)
                    k.box(GUIDE, (x + 62 * cos(a), y + 62 * sin(a), -44), (4, 5, 18), 0, a)
    k.group = "Crown"
    k.octagon(BLUE, [(130, 79), (164, 76), (181, 59), (218, 59)])
    belt(k, 59, 196, 16, 8)
    lantern(k, 0, 0, 217, 53)
    for i in range(8):
        k.angle = pi * i / 4
        k.beam(TRIM, (0, 79, 146), (0, 51, 241), 8, 9)
        k.box(GUIDE, (0, 78, 160), (5, 4, 22))
    k.angle = 0


def halley(k):
    """HROID survey mass, a blue glazed crescent and triangulated instrument boom."""
    from .rubble import crust

    k.group = "Comet nucleus"

    def surface(p):
        x, y, z = p
        r = 1 + 0.12 * sin(4 * x - 2 * y) * cos(5 * z) + 0.08 * sin(9 * y + 5 * z) * cos(8 * x)
        r += 0.043 * cos(18 * z + 15 * x) * sin(19 * y) + 0.02 * sin(37 * x + 40 * y + 19 * z)
        return x * 227 * r, y * 251 * r, -94 + 131 * z * r

    crust(k, "Copper", 33 if k.fine else 10, surface)
    k.group = "Observatory"
    k.octagon(IRON, [(-108, 92), (-43, 188), (25, 188), (47, 142)])
    k.shell(LIGHT, [(-287, 97, -92, -11), (-160, 107, -100, 19), (-40, 130, -78, 18)], 4)
    portal(k, -300, -45, 131)
    k.group = "Spectroscopy labs"
    for j in range(-3, 4):
        k.angle = pi + j * pi / 5
        k.shell(LIGHT, [(118, 38, -47, 52), (195, 63, -42, 37)], 1)
        k.gallery(195, -12, 111, 12, 6)
        k.gallery(195, 8, 111, 12, 6)
        k.beam(TRIM, (0, 125, 53), (0, 198, 38), 86, 6)
        for m in range(-2, 3):
            k.beam(BLUE, (15 * m, 125, 58), (23 * m, 197, 43), 15, 5)
        if k.fine:
            for i in range(8):
                r = 130 + i * 9
                k.box(DARK, (0, r, 61 - (r - 125) * 0.205), (r * 0.58, 1.2, 2))
            for s in (-1, 1):
                k.box(IRON, (s * 57, 195, -8), (6, 9, 59))
                k.box(GUIDE, (s * 57, 200, 12), (3, 1, 9))
    k.angle = 0
    lantern(k, 0, -63, 50, 82)
    k.group = "Interferometer"
    k.box(IRON, (0, 97, 32), (848, 28, 33), 3)
    for s in (-1, 1):
        k.beam(LIGHT, (s * 280, 97, 39), (s * 53, 97, 174), 20, 21)
        k.beam(DARK, (s * 216, 97, 39), (s * 40, 97, 152), 13, 14)
        k.drum(TRIM, (s * 301, 97, 32), 33, 72, "x")
        k.drum(IRON, (s * 401, 97, 32), 100, 15, "x", count=48)
        k.drum(BLUE, (s * 410, 97, 32), 94, 6, "x", count=48)
        k.ring(LIGHT, (s * 414, 97, 32), 99, 91, 7, "x", count=48)
        if k.fine:
            for i in range(16):
                a = i * pi / 8
                k.beam(TRIM, (s * 414, 97, 32), (s * 414, 97 + 95 * cos(a), 32 + 95 * sin(a)), 3, 3)
                k.box(IRON, (s * (133 + 16 * i), 81, 32), (6, 5, 34))
                k.box(AMBER, (s * (133 + 16 * i), 78, 32), (4, 2, 8))
            for r in (31, 59, 81):
                k.ring(IRON, (s * 414, 97, 32), r, r - 2, 3, "x", count=48)
    k.drum(IRON, (0, 97, 126), 28, 193)
    k.drum(LIGHT, (0, 97, 167), 74, 43)
    k.drum(GLASS, (0, 97, 178), 76, 15)
    k.drum(AMBER, (0, 97, 177), 77, 4)
    k.lathe(IRON, (0, 97, 193), "z", [(0, 16), (25, 66), (28, 66), (10, 13)], 48)
    k.aerial(0, 97, 194, 95)
    if k.fine:
        for i in range(18):
            a = i * pi / 9
            k.beam(
                TRIM, (16 * cos(a), 97 + 16 * sin(a), 191), (66 * cos(a), 97 + 66 * sin(a), 219), 3, 3
            )
        for s in (-1, 1):
            k.aerial(s * 94, 144, 43, 91)
            for j in range(9):
                k.box(GUIDE, (s * 70, -279 + j * 8, -9 + j * 2), (4, 5, 3))


def gun(k, x, y, z, bearing):
    k.group = "Defence batteries"
    k.drum(DARK, (x, y, z), 52, 16)
    k.drum(TRIM, (x, y, z + 9), 48, 4)
    k.drum(IRON, (x, y, z + 19), 37, 19)
    k.box(BLUE, (x, y, z + 35), (65, 54, 36), 5, bearing)
    for s in (-1, 1):

        def point(d, h):
            return (
                x + s * 18 * cos(bearing) + d * sin(bearing),
                y + s * 18 * sin(bearing) - d * cos(bearing),
                z + h,
            )

        k.beam(DARK, point(0, 38), point(95, 54), 10, 10)
        k.beam(LIGHT, point(15, 41), point(48, 46), 16, 16)
        k.beam(IRON, point(79, 51), point(99, 55), 14, 14)
        k.beam(GUIDE, point(99, 55), point(100, 55), 7, 7)
        if k.fine:
            for j in range(6):
                d = 20 + j * 5
                k.beam(TRIM, point(d, 38 + d * 0.17), point(d + 2, 38 + (d + 2) * 0.17), 17, 17)


def pirate(k):
    """PNODE1 octagonal joints and PCHUN-sized salvaged pressure tubes."""
    k.group = "Salvage docks"
    k.shell(
        IRON, [(-196, 102, -33, 55), (-129, 136, -46, 93), (33, 136, -51, 93), (112, 89, -41, 58)], 5
    )
    portal(k, -214, 24, 165)
    k.group = "Control"
    k.drum(DARK, (0, -40, 102), 74, 24)
    k.octagon(BLUE, [(108, 71), (128, 89), (161, 84), (170, 68)])
    belt(k, 87, 142, 15, 8)
    k.aerial(-35, 0, 169, 109)
    k.aerial(30, 0, 169, 68)
    if k.fine:
        for s in (-1, 1):
            for j in range(7):
                k.box(TRIM, (s * 89, -130 + j * 25, 94), (37, 7, 6))
                k.box(DARK, (s * 136, -120 + j * 23, 21), (5, 18, 62))
                k.box(AMBER, (s * 139, -120 + j * 23, 41), (2, 12, 6))
    # Offset booms carry the heavy batteries well clear of traffic.
    for i, (angle, reach, h) in enumerate(
        ((pi / 2, 421, 21), (-pi / 2, 340, -33), (0, 323, 12), (-3 * pi / 4, 337, -61))
    ):
        k.group = "Splices"
        k.angle = angle
        k.shell(IRON, [(55, 29, h - 32, h + 32), (reach, 29, h - 32, h + 32)])
        for s in (-1, 1):
            for t in (-1, 1):
                k.box(TRIM, (s * 28, (reach + 61) / 2, h + t * 29), (6, reach - 61, 6))
        for j in range(6):
            y = 103 + (reach - 164) * j / 6
            k.box(DARK, (0, y, h), (73, 9, 81))
            if k.fine:
                for s in (-1, 1):
                    k.beam(LIGHT, (s * 34, y, h - 37), (s * 34, y + (reach - 164) / 6, h + 37), 5, 5)
                    k.box(GUIDE, (s * 37, y, h), (4, 4, 29))
                k.box(BLUE if j % 3 else LIGHT, (0, y + 13, h + 33), (45, 17, 4))
                k.grille(0, y + 13, h + 36, 34, 11)
        k.group = "Pressure nodes"
        k.lathe(
            IRON,
            (0, reach, h),
            "z",
            [(-69, 31), (-30, 74), (30, 74), (69, 31)],
            8 if k.fine else 24,
            loop=False,
        )
        k.drum(BLUE, (0, reach, h), 76, 39, count=8 if k.fine else 24)
        for z in (-25, 25):
            k.drum(TRIM, (0, reach, h + z), 78, 7, count=8 if k.fine else 24)
        if k.fine:
            for j in range(8):
                a = j * pi / 4
                for t in (-1, 1):
                    k.beam(
                        LIGHT,
                        (72 * cos(a), reach + 72 * sin(a), h + t * 29),
                        (29 * cos(a), reach + 29 * sin(a), h + t * 69),
                        8,
                        8,
                    )
                for u in range(-2, 3):
                    x = 71 * cos(a) - u * 10 * sin(a)
                    y = reach + 71 * sin(a) + u * 10 * cos(a)
                    k.box(AMBER if u != 0 else DARK, (x, y, h), (4, 6, 10), 0, a)
        if i < 3:
            gun(k, 0, reach, h + 63, 2.6 + i * 0.7)
        else:
            k.aerial(0, reach, h + 59, 153)
        k.group = "Tank farms"
        for s in (-1, 1):
            x = s * 43
            z = h - 92 - (i % 2) * 34
            k.beam(DARK, (0, reach, h - 32), (x, reach, z), 38, 43)
            k.lathe(
                LIGHT if i % 2 else IRON,
                (x, reach, z),
                "y",
                [(-88, 17), (-72, 32), (72, 32), (88, 17)],
                24,
                loop=False,
            )
            for j in (-57, 57):
                k.drum(BLUE, (x, reach + j, z), 34, 16, "y")
            if k.fine:
                for j in range(8):
                    k.ring(DARK, (x, reach - 70 + j * 20, z), 33, 31, 4, "y", count=16)
                k.drum(GUIDE, (x, reach + 89, z), 11, 2, "y")
        k.group = "Cargo sheds"
        for j in range(3 if i in (0, 2) else 2):
            y = 151 + 49 * j
            x = 48 if i % 2 else -48
            k.box((BLUE, IRON, LIGHT)[j], (x, y, h + 8), (51, 46, 89), 4)
            if k.fine:
                for u in range(7):
                    k.box(DARK, (x, y + 5 * (u - 3), h + 53), (38, 2, 2))
                for u in (-18, 18):
                    k.box(TRIM, (x, y + u, h + 7), (54, 4, 81))
    k.angle = 0


RECIPES = {
    "atlantic_casino": Station(atlantic, 1701, "99203b", "efb352", "31ffad", "ffbe52", 0.012),
    "redship_casino": Station(redship, 1702, "a22021", "e6cba0", "ff4331", "ffe8ac", 0.021),
    "baron_hajod_station": Station(hajod, 1703, "255d4a", "daa963", "76ffd9", "ffc35a", 0.024),
    "halley_research": Station(halley, 1704, "3559a1", "c4d6e3", "4fe4ff", "fff4d7", 0.022),
    "mad_pirate_station": Station(pirate, 1705, "9c3f22", "bc904f", "ff3718", "ffd58f", 0.029),
}

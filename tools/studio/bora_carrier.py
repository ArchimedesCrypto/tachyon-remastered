"""Bora fleet carrier. Four transverse lifting frames cradle two pressure hulls."""

from math import cos, pi, sin, tau

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE, Dock, dress_hull

TILING = {"Titanium": 0.065, "Ceramic": 0.075, "Brass": 0.048, "Ochre": 0.072, "Signal": 1 / 160}
FRAMES = (-65, -20, 25, 70)


def dress(paints):
    import bpy
    import numpy as np

    from .finishes import texture

    dress_hull(paints, 917, 51, -5, 10.2, 160)
    # The exposed tank jackets carry a darker oxide than the destroyer belt.
    shader = paints[OXIDE].node_tree.nodes["Principled BSDF"]
    node = shader.inputs["Base Color"].links[0].from_node
    old = node.image
    pixels = np.empty(len(old.pixels), np.float32)
    old.pixels.foreach_get(pixels)
    rgb = pixels.reshape(*reversed(old.size), 4)[:, :, :3]
    node.image = texture("Tank oxide", rgb * (0.72, 0.61, 0.54))
    bpy.data.images.remove(old)


def clamp(k, s, y):
    # Open jaws. The knuckles stand clear of the cylinder at the widest point.
    k.group = "Lifting frames"
    for sign in (-1, 1):

        def point(x, h, dy=0):
            return s * x, y + dy, -5 + sign * h

        sections = [
            (16, 6, 18, 10),
            (29, 10, 17, 6),
            (45, 12, 16, 4),
            (54, 11, 16, 3.8),
            (62, 5, 10, 3.2),
            (65, 1.5, 4, 2.1),
        ]
        k.loft(
            IRON,
            [
                [point(x, h, dy) for h, dy in ((a, -w), (a, w), (b, w), (b, -w))]
                for x, a, b, w in sections
            ],
            0.24,
        )
        k.drum(OXIDE, point(29, 13), 4.5, 14, "y")
        if k.fine:
            for side in (-1, 1):
                k.drum(DARK, point(29, 13, side * 7), 3.4, 0.65, "y")
                k.drum(LIGHT, point(29, 13, side * 7.4), 2.1, 0.62, "y")
                k.beam(OXIDE, point(20, 10, side * 9), point(44, 14, side * 4), 1.2, 1.45, 0.12)
                k.beam(IRON, point(24, 15, side * 8), point(37, 13, side * 5.6), 0.68, 0.85)
            k.loft(
                OXIDE,
                [
                    [
                        point(x + dx, h + dh, dy)
                        for dx, dh, dy in (
                            (0, -0.1, -w * 0.66),
                            (0, -0.1, w * 0.66),
                            (0.18, 0.36, w * 0.66),
                            (0.18, 0.36, -w * 0.66),
                        )
                    ]
                    for x, _, h, w in sections
                ],
            )
            for i in range(5):
                x = 33 + i * 2.2
                k.box(DARK, point(x, 17.12 - (x - 29) / 16), (0.8, 5, 0.55))
            for x in (46, 52):
                k.box(GOLD, point(x, 16.35), (0.85, 7.7, 0.48))
        k.beam(IRON, point(25, 2), point(42, 9), 3.5, 2.5, 0.15)
        k.box(OXIDE, point(64, 4), (3.3, 5.3, 4), 0.35)
    k.box(OXIDE, (s * 23, y, -5), (10, 11, 20), 0.55)
    k.box(DARK, (s * 30, y, -5), (14, 6, 7))


def tank(k, s):
    x = s * 51
    k.group = "Pressure hulls"
    k.lathe(
        OXIDE,
        (x, 0, -5),
        "y",
        [(-84, 6), (-81, 9), (-76, 11), (85, 11), (93, 13), (99, 12)],
        48,
        loop=False,
    )
    k.drum(DARK, (x, -84, -5), 5.6, 1.1, "y", count=36)
    k.drum(LIGHT, (x, -84.6, -5), 3.4, 0.54, "y", count=36)
    k.ring(DARK, (x, 95, -5), 13.6, 11, 7, "y")
    if k.fine:
        for y in (-80, -75, -44, -41, 1, 4, 46, 49, 83, 90):
            r = 9.9 if y == -80 else 12.7 if y == 90 else 11.24
            k.ring(DARK, (x, y, -5), r, r - 1.2, 0.52, "y", count=48)
        for y in FRAMES:
            k.ring(IRON, (x, y, -5), 11.73, 10.7, 4.4, "y", count=48)
            for dy in (-3, 3):
                k.ring(OXIDE, (x, y + dy, -5), 11.48, 10.7, 1, "y", count=48)
        for i in range(12):
            a = tau * i / 12

            def p(r, y):
                return x + r * cos(a), y, -5 + r * sin(a)

            k.drum(OXIDE, p(4.55, -84.61), 0.35, 0.45, "y", count=8)
            k.beam(DARK, p(10.96, -74), p(10.96, 84), 0.22, 0.19)
            k.beam(IRON, p(12.3, 89), p(13.6, 99), 1.5, 1.5)
            for y in (-53, -8, 37, 79):
                k.beam(OXIDE, p(11.06, y - 3), p(11.06, y + 3), 1.45, 0.36)
    k.motor(x, 110, -5, 10.2)


def build(fine):
    k = Dock(fine, 917, heavy=True)
    k.hull(
        "Keel",
        [
            (-110, -12, 12, -12, 9),
            (-92, -19, 19, -16, 10),
            (-68, -22, 22, -17, 11),
            (67, -22, 22, -17, 11),
            (91, -16, 16, -12, 10),
            (104, -9, 9, -7, 9),
        ],
        OXIDE,
        cut=0.14,
        pitch=7,
    )
    k.hull(
        "Prow",
        [
            (-109.8, -12, 12, 7, 10),
            (-91, -18, 18, 7, 16),
            (-75, -20, 20, 8, 19),
            (-61, -20, 20, 8, 19),
        ],
        IRON,
        cheek=OXIDE,
        pitch=5,
    )
    for y, h in ((-38, 21), (7, 22), (52, 23)):
        k.hull(
            "Dorsal armour",
            [
                (y - 21, -19, 19, 9, 14),
                (y - 15, -20, 20, 9, h),
                (y + 15, -20, 20, 9, h),
                (y + 21, -18, 18, 9, 13),
            ],
            IRON,
            side=OXIDE,
            cheek=OXIDE,
            cut=0.32,
            pitch=5.5,
        )
        for s in (-1, 1):
            k.box(OXIDE, (s * 12.9, y, h), (1.28, 29, 0.66), 0.16)
            if fine:
                for dy in (-12, 12):
                    k.box(GOLD, (s * 12.9, y + dy, h + 0.34), (1.35, 2, 0.13))
                for i in range(9):
                    k.box(DARK, (s * 20.21, y - 12 + 3 * i, 14.35), (0.25, 1.6, 1.78))
    k.group = "Fleet stencil"
    k.box(OXIDE, (6, -38, 21.19), (8.7, 28, 0.24), 0.08)
    k.digits("2107", (6, -38, 21.31), 8, yaw=pi / 2)
    k.group = "Launch gate"
    k.box(DARK, (0, -110.15, -3.1), (20, 0.44, 17), 0.2)
    for s in (-1, 1):
        k.box(IRON, (s * 10.3, -110.47, -2.7), (1.7, 2.2, 18.4), 0.25)
        k.box(GOLD, (s * 9.3, -110.66, -3), (0.47, 1.25, 15))
        for i in range(4):
            x = s * (1.2 + 2.23 * i)
            k.box(OXIDE, (x, -110.42, -3), (1.95, 0.4, 15.5))
            if fine:
                k.box(IRON, (x + s * 0.94, -110.8, -3), (0.25, 0.79, 15.45))
                for j in range(10):
                    z = -9.65 + j * 1.48
                    # Tilt each louvre to catch light inside the recessed grille.
                    k.panel(
                        LIGHT,
                        [
                            (x + dx, -110.95 + dz * 0.8, z + dz)
                            for dx, dz in (
                                (-0.87, -0.48),
                                (0.87, -0.48),
                                (0.87, 0.48),
                                (-0.87, 0.48),
                            )
                        ],
                        (0, -1, 0),
                        0.13,
                    )
                    if (i + 2 * j) % 5 == 0:
                        k.box("Drive", (x, -111.08, z), (0.55, 0.14, 0.105))
    k.windows(0, -110, 7, 18, 1.5)
    k.hull(
        "Stern wedge",
        [(64, -15, 15, 6, 15), (85, -12, 12, 4, 20), (106, -6, 6, 3, 24)],
        IRON,
        side=OXIDE,
        pitch=5,
    )
    for s in (-1, 1):
        tank(k, s)
        for y in FRAMES:
            clamp(k, s, y)
        k.hull(
            "Drive yoke",
            [(69, 14, 29, -11, 7), (82, 13, 48, -14, 8), (93, 11, 54, -12, 7), (99, 8, 44, -7, 4)],
            OXIDE,
            s=s,
            deck=IRON,
            pitch=6,
        )
        k.hull(
            "Rudder",
            [(76, 26, 32, 2, 10), (91, 30, 40, -2, 24), (104, 36, 43, 1, 26), (107, 39, 44, 6, 19)],
            IRON,
            s=s,
            side=OXIDE,
            pitch=5,
        )
        k.group = "Stern heat exchangers"
        k.box(DARK, (s * 23, 99.14, -1.4), (21, 0.6, 7.45))
        k.box(OXIDE, (s * 23, 99.54, -1.4), (20, 0.44, 6.9))
        if fine:
            for j in range(12):
                x = s * (14.2 + j * 1.6)
                k.box(IRON, (x, 99.95, -1.4), (0.79, 0.81, 6.1))
                k.box(DARK, (x, 100.39, -1.4), (0.35, 0.23, 4.76))
            for j in range(5):
                k.box(OXIDE, (s * 2.48, 106.2, 7.2 + j * 3.15), (4.67, 0.52, 2.7))
                k.box(IRON, (s * 2.48, 106.51, 7.2 + j * 3.15), (3.92, 0.47, 0.92))
            k.group = "Feed lines"
            for y in (-43, 2, 47):
                for z in (-8, -5, -2):
                    k.drum(IRON, (s * 22.8, y, z), 0.86, 34, "y", count=12)
                for dy in (-11, -3, 5, 13):
                    k.box(OXIDE, (s * 23.4, y + dy, -5), (2, 1, 10))
            k.group = "Prow trim"
            for i in range(7):
                k.box(
                    GOLD,
                    (s * 10, -84 + i * 1.25, 17.43 + i * 0.235),
                    (2.6, 0.67, 0.54),
                    yaw=s * 0.4,
                )
    return k

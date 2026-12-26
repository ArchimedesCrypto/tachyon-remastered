"""GalSpan ore train. Two parallel lines of detachable bins behind an open plow."""

from .capital import BLUE, DARK, IRON, LIGHT, Dock, dress_hull, mix

TILING = {IRON: 0.088, LIGHT: 0.104, BLUE: 0.105, "Signal": 1 / 40}


def dress(paints):
    dress_hull(paints, 922, 9, 1, 3.65, 40, 0.78, bora=False)


def plow(k):
    k.group = "Cutting edge"
    k.shell(
        BLUE, [(-53, 7.7, -12.42, -12), (-51, 8.4, -12.37, -11.25), (-30, 7.2, -10.4, -9.34)], 0.12
    )
    k.box(IRON, (0, -52.86, -12.13), (15.8, 0.59, 0.52), 0.08)
    for s in (-1, 1):
        k.group = "Truss"
        # The toe projects well ahead of the bow. Leave daylight through the webs.
        heel = (s * 6.78, -29, -9.81)
        toe = (s * 7.79, -52.45, -11.98)
        rail = (s * 7, -45, -0.67)
        end = (s * 7.3, -28, -0.8)
        k.beam(LIGHT, toe, rail, 1.4, 1.75, 0.11)
        k.beam(BLUE, toe, heel, 1.28, 1.18, 0.09)
        k.beam(LIGHT, heel, end, 1.13, 1, 0.09)
        k.beam(IRON, rail, end, 1.25, 1.17, 0.08)
        for j in range(4):
            foot = mix(toe, heel, 0.14 + j * 0.215)
            head = mix(rail, end, 0.04 + j * 0.239)
            k.beam(IRON, foot, head, 0.72, 0.75, 0.09)
            if k.fine:
                k.beam(DARK, head, mix(toe, heel, 0.35 + j * 0.215), 0.44, 0.46, 0.05)
                k.drum(LIGHT, foot, 0.62, 1.29, "x", count=12)
        if k.fine:
            for i in range(7):
                x = s * (0.54 + i * 1.04)
                k.beam(IRON, (x, -52.85, -11.94), (x * 0.84, -30, -9.28), 0.3, 0.47, 0.05)
                k.box(LIGHT, (x, -53.04, -12.11), (0.74, 0.67, 0.42), 0.08)
    for i in range(3):
        k.box(IRON, (0, -42 + i * 5.8, -11 + i * 0.55), (15, 0.9, 0.74), 0.07)


def hopper(k, s, y):
    x = s * 6.95
    k.group = "Suspension"
    k.box(DARK, (x, y, -2.25), (5.25, 5.6, 3.92), 0.23)
    k.box(BLUE, (x, y, -3.28), (6.05, 6.9, 0.92), 0.12)
    k.group = "Ore hoppers"
    k.shell(
        IRON,
        [
            (y - 3.16, 2.56, -8.84, -3.57, x),
            (y - 2.5, 2.92, -9.87, -3.43, x),
            (y + 2.5, 2.92, -9.87, -3.43, x),
            (y + 3.16, 2.56, -8.84, -3.57, x),
        ],
        0.13,
        0.15,
    )
    k.box(DARK, (x, y, -9.7), (4.48, 4.72, 0.97), 0.2)
    k.box(LIGHT, (x, y, -10.21), (5.41, 5.37, 0.54), 0.1)
    k.box(DARK, (s * 9.86, y, -6.43), (0.21, 4.51, 4.18), 0.09)
    for offset in (-2.17, 2.17):
        k.box(LIGHT, (s * 9.88, y + offset, -6.54), (0.41, 0.58, 5.47), 0.075)
    k.box(BLUE, (s * 10, y, -5.2), (0.36, 4.47, 1.04), 0.06)
    if k.fine:
        for z in (-7.98, -7.38, -6.78, -6.18):
            k.box(IRON, (s * 10, y, z), (0.29, 3.44, 0.29), 0.055)
        for sign in (-1, 1):
            k.box(IRON, (x + sign * 1.25, y, -10.52), (2.35, 4.56, 0.24), 0.045)
            for d in (-1, 1):
                k.drum(
                    IRON, (s * 10.1, y + sign * 2.19, -6.6 + d * 2.23), 0.22, 0.26, "x", count=10
                )
                k.box(LIGHT, (x + sign * 1.82, y + d * 3.16, -6.4), (0.56, 0.42, 4.84), 0.07)


def build(fine):
    k = Dock(fine, 922, heavy=True)
    k.hull(
        "Forecastle",
        [
            (-46, -5.9, 5.9, -1.1, 1.5),
            (-43, -7.8, 7.8, -1.36, 4.1),
            (-36, -8.5, 8.5, -1.54, 5.94),
            (-27, -9, 9, -1.6, 6.82),
            (-19, -9, 9, -1.6, 6.97),
        ],
        BLUE,
        side=LIGHT,
        cut=0.33,
        pitch=3.2,
    )
    k.hull(
        "Cargo spine",
        [
            (-20, -8.85, 8.85, -1.58, 6.79),
            (19, -8.85, 8.85, -1.58, 6.79),
            (31, -7.6, 7.6, -1.05, 5.97),
        ],
        IRON,
        deck=BLUE,
        cut=0.27,
        pitch=3.3,
    )
    k.hull(
        "Navigation house",
        [
            (-10, -4, 4, 6.2, 7),
            (-6, -4.2, 4.2, 6.2, 9.51),
            (-3, -4, 4, 6, 9.83),
            (3, -3.6, 3.6, 6, 8.78),
            (11, -3, 3, 6.2, 6.98),
        ],
        LIGHT,
        side=BLUE,
        cut=0.34,
    )
    k.shell(IRON, [(-8.16, 3.22, 7.28, 9.04), (-5.8, 3.5, 7.3, 9.62)], 0.09)
    k.windows(0, -8.16, 8.3, 5.98, 0.8)
    k.hull(
        "Aft spine",
        [
            (18, -5, 5, 1, 6.73),
            (31, -4, 4, 1.4, 6.56),
            (44, -3.63, 3.63, 1.94, 5.86),
            (51, -2, 2, 2.55, 4.81),
        ],
        BLUE,
        deck=IRON,
    )
    k.mast(0, 18, 6.7, 3.45)
    plow(k)
    for s in (-1, 1):
        k.hull(
            "Scoop cheek",
            [(-43, 5, 7.95, -1.42, 0.2), (-32, 5, 8.91, -1.68, 1.49), (-20, 5, 9.28, -1.57, 1.52)],
            IRON,
            s=s,
            side=BLUE,
        )
        k.hull(
            "Cargo shoulders",
            [
                (-23, 6.3, 10.4, 0.31, 4.78),
                (-20, 5, 12, 0.04, 6.41),
                (16, 5, 12, 0.04, 6.41),
                (21, 5, 11, 0.55, 5.8),
            ],
            BLUE,
            s=s,
            side=LIGHT,
            cut=0.37,
            pitch=3,
        )
        for i in range(4):
            y = -15.8 + i * 9.1
            hopper(k, s, y)
            k.group = "Cargo frames"
            for d in (-1, 1):
                # Outer posts turn in over the roof on both sides of each hold.
                a = y + d * 3.46
                k.loft(
                    LIGHT,
                    [
                        [
                            (s * (u + h * dx), a + j, v + h * dz)
                            for j, h in ((-0.89, -1), (0.89, -1), (0.89, 1), (-0.89, 1))
                        ]
                        for u, v, dx, dz in (
                            (11.97, 1.25, 0.35, 0),
                            (11.97, 4.03, 0.4, 0.11),
                            (10.68, 6.39, 0.24, 0.39),
                            (7.94, 6.67, 0.02, 0.41),
                        )
                    ],
                    0.075,
                )
            k.box(DARK, (s * 12.11, y, 2.69), (0.24, 4.45, 1.2), 0.09)
            if fine:
                for j in range(7):
                    k.box(IRON, (s * 12.28, y - 1.82 + j * 0.61, 2.7), (0.17, 0.27, 1.06))
                k.box(LIGHT, (s * 9.37, y, 6.59), (2.4, 3.98, 0.24), 0.06)
                k.box(IRON, (s * 9.43, y, 6.75), (1.68, 3.07, 0.18), 0.045)
        k.hull(
            "Engine sponson",
            [
                (16, 4, 12.1, -1.7, 5.95),
                (23, 3, 15.2, -4.22, 6.3),
                (29, 2, 15.3, -5.14, 6.55),
                (43, 2, 12.85, -3.73, 5.86),
                (50, 3, 12.28, -2.86, 4.81),
            ],
            IRON,
            s=s,
            deck=BLUE,
            cheek=LIGHT,
            cut=0.43,
            pitch=3.1,
        )
        k.hull(
            "Drive skid",
            [
                (18, 7, 11, -5.07, -1),
                (23, 6, 13, -8.3, -1),
                (31, 6, 12, -7.7, -2),
                (44, 7, 11, -3.96, -2),
            ],
            BLUE,
            s=s,
            side=IRON,
        )
        k.group = "Stabilizers"
        k.plate(
            IRON,
            [(s * x, y) for x, y in ((10, 21), (14, 23), (26, 35), (26, 36.48), (11, 29))],
            -6.83,
            -6.12,
            0.13,
        )
        k.beam(BLUE, (s * 12, 22.03, -6.4), (s * 25.98, 35.05, -6.4), 0.8, 0.96, 0.1)
        k.motor(s * 9, 53, 1, 3.65, 0.78)
        if fine:
            k.group = "Radiator banks"
            for i in range(8):
                y = 23 + i * 2
                r = 15.3 - max(y - 29, 0) * 0.175
                k.beam(
                    BLUE, (s * (r - 0.08), y, 1.94), (s * (r - 2.09), y + 1, 5.56), 0.53, 0.55, 0.06
                )
            for i in range(3):
                y = 29 + i * 5.25
                z = 6.79 - (y - 29) * 0.049
                k.box(DARK, (s * 7.35, y, z - 0.23), (5.17, 3.76, 0.59), 0.14)
                for j in range(6):
                    k.box(IRON, (s * 7.35, y + j * 0.55 - 1.4, z + 0.1), (4.82, 0.3, 0.28), 0.055)
            for i in range(8):
                k.beam(
                    LIGHT,
                    (s * 13, 24.4 + i * 0.29, -6.08),
                    (s * (15.5 + i * 0.92), 26.4 + i * 0.79, -6.08),
                    0.24,
                    0.24,
                )
    return k

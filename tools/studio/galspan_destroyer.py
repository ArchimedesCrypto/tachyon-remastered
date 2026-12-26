"""GalSpan destroyer. Split prow, recessed axial deck and stepped dorsal rudder."""

from .capital import BLUE, DARK, IRON, LIGHT, Dock, dress_hull

TILING = {"Titanium": 0.087, "Ceramic": 0.095, "Lagoon": 0.11, "Signal": 1 / 64}


def dress(paints):
    dress_hull(paints, 916, 22, -2, 5.3, 64, 0.74, bora=False)


def build(fine):
    k = Dock(fine, 916, heavy=True)
    k.hull(
        "Keel",
        [
            (-66, -3, 3, -3, -1.6),
            (-49, -9, 9, -6, 1),
            (-23, -13, 13, -8, 4.5),
            (4, -14, 14, -9, 5.6),
            (36, -10, 10, -6, 6),
            (66, -4, 4, -1, 5),
        ],
        IRON,
        side=BLUE,
        pitch=4,
    )
    k.hull(
        "Trench",
        [
            (-67, -3.4, 3.4, -2.2, -1),
            (-43, -5, 5, -1.3, 2.8),
            (-25, -6, 6, 1, 5.9),
            (-12, -6, 6, 3.6, 6.8),
        ],
        DARK,
        cut=0.12,
    )
    k.hull(
        "Bridge",
        [
            (-28, -5, 5, 3, 5.9),
            (-23.5, -6, 6, 4.2, 8.9),
            (-11, -7.6, 7.6, 4.2, 9.2),
            (-4, -8, 8, 4.3, 12.2),
            (11, -7, 7, 4, 11.9),
            (31, -4, 4, 4, 9),
            (53, -3, 3, 4, 7.4),
        ],
        BLUE,
        deck=IRON,
        cut=0.26,
    )
    k.windows(0, -25.25, 7.94, 8.7, 0.74)
    for i in range(3):
        k.box(
            LIGHT,
            (0, -27.6 + i * 0.75, 6.42 + i * 0.5),
            (7.6 + i * 0.32, 0.58, 0.27),
            0.06,
        )
    k.hull(
        "Sail",
        [
            (22, -3, 3, 5, 7.7),
            (42, -3.6, 3.6, 4, 11),
            (54, -3, 3, 4, 15.5),
            (69, -1, 1, 11.5, 17),
        ],
        BLUE,
        deck=IRON,
        cut=0.31,
    )
    k.hull(
        "Tailplane",
        [
            (33, -5, 5, 2.8, 6.8),
            (51, -7, 7, 3.2, 8.6),
            (65, -5, 5, 4, 9),
            (70, -2, 2, 6.1, 8.6),
        ],
        IRON,
        side=BLUE,
    )
    for s in (-1, 1):
        k.hull(
            "Forewing",
            [
                (-70, 3, 4, -2.4, -1.7),
                (-58, 3.4, 10, -3.7, 0.85),
                (-42, 4.7, 17, -5.5, 3.5),
                (-25, 5.7, 24, -6.5, 6),
                (-7, 5, 28, -6, 6.4),
                (9, 6, 26, -5, 6),
                (32, 5, 19, -4, 5.2),
                (51, 5, 13, -2, 4),
            ],
            LIGHT,
            s=s,
            cut=0.35,
            cheek=BLUE,
            side=BLUE,
            pitch=4.8,
        )
        k.hull(
            "Trench coaming",
            [
                (-68, 2.8, 4.1, -2.1, -1.28),
                (-43, 4.4, 6.6, 1, 4.1),
                (-25, 5.4, 8.8, 3.3, 6.9),
                (-16, 5.2, 9.8, 4.2, 7.3),
            ],
            IRON,
            s=s,
            side=DARK,
        )
        k.battery(s * 14.7, -24, 6.09, 3.1)
        # A second, lower intake aft of the cheek feeds the swept outboard drive.
        k.hull(
            "Intake lip",
            [
                (-26, 22, 23, -4, -3),
                (-14, 19, 29, -6.6, -4.4),
                (3, 17, 33, -7.3, -4.8),
                (26, 16, 31, -6.9, -4),
            ],
            IRON,
            s=s,
            side=BLUE,
        )
        k.hull(
            "Diffuser",
            [(-13, 22, 26, -5, 0.4), (6, 17, 32, -6, 2.1), (24, 17, 30, -5, 2)],
            DARK,
            s=s,
        )
        k.hull(
            "Intake brow",
            [
                (-21, 21, 23, -0.4, 1),
                (-10, 17, 29, -0.7, 3.8),
                (5, 15, 33, -0.5, 4.6),
                (23, 14, 31, -1.5, 3.5),
                (36, 14, 29, -2, 2),
            ],
            LIGHT,
            s=s,
            deck=IRON,
            cut=0.31,
        )
        k.hull(
            "Nacelle",
            [
                (9, 15, 32, -7, 1.6),
                (26, 12, 31, -7.5, 3.5),
                (49, 13, 29, -6.9, 3.5),
                (61, 15, 28, -6.5, 2),
            ],
            IRON,
            s=s,
            side=BLUE,
            cut=0.34,
        )
        k.hull(
            "Engine fairing",
            [
                (17, 13, 22, 1, 4.6),
                (34, 12, 25, 1, 5.4),
                (48, 13, 24, 1, 5.3),
                (56, 16, 24, 0, 3.5),
            ],
            LIGHT,
            s=s,
            cheek=BLUE,
        )
        k.group = "Cooling vanes"
        k.box(DARK, (s * 18, 26, 5.02), (7.8, 7.5, 0.62), 0.2)
        for i in range(6):
            k.beam(
                IRON,
                (s * (14.9 + i * 1.23), 22.5, 5.46),
                (s * (15.6 + i * 1.23), 29.4, 5.62),
                0.41,
                0.76,
                0.06,
            )
        k.motor(s * 22, 66, -2, 5.3, 0.74)
        for i in range(7):
            k.beam(
                IRON,
                (s * (26.9 + i * 0.88), -12 + i * 3, -5.4),
                (s * (26.9 + i * 0.88), -11 + i * 3, 0.25),
                0.56,
                0.62,
                0.06,
            )
        if fine:
            for i in range(9):
                y = 30 + i * 2
                k.box(IRON, (s * 18, y, 5.24), (6, 1, 0.84), 0.06)
            for i in range(4):
                k.beam(
                    LIGHT,
                    (s * (8 + i * 0.65), -12, 6.55),
                    (s * (12 + i * 0.65), 12, 6.13),
                    0.33,
                    0.28,
                )
            for i in range(6):
                k.box(
                    IRON,
                    (s * 3.25, 41 + i * 1.8, 9.1 + i * 0.18),
                    (0.5, 0.54, 2.1),
                    0.05,
                )
    if fine:
        for i in range(18):
            y = -62 + i * 1.9
            z = -1 + (y + 67) * 0.162
            k.box(IRON, (0, y, z), (3.2 + i * 0.22, 0.26, 0.23))
        for i in range(3):
            k.beam(
                LIGHT,
                (-4.6, -20 + i * 1.5, 9.03),
                (4.6, -20 + i * 1.5, 9.03),
                0.6,
                0.34,
            )
    return k

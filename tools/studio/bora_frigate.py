"""Bora frigate. Short, low engine outriggers beneath the swept shoulder decks."""

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE, Dock, dress_hull

TILING = {
    "Titanium": 0.115,
    "Ceramic": 0.13,
    "Brass": 0.09,
    "Ochre": 0.12,
    "Signal": 1 / 48,
}


def dress(paints):
    dress_hull(paints, 914, 19, -4, 2.95, 48)


def build(fine):
    k = Dock(fine, 914)
    k.hull(
        "Keel",
        [
            (-40, -2, 2, -2, 0.5),
            (-34, -6, 6, -3.4, 2.7),
            (-23, -8, 8, -4.4, 4.6),
            (-11, -9, 9, -5.5, 5.1),
            (7, -9, 9, -5.4, 5.6),
            (25, -7, 7, -3.6, 4.7),
            (38, -3.7, 3.7, -1.5, 3.4),
            (40, -2.4, 2.4, -0.7, 2.7),
        ],
        cut=0.33,
        side=OXIDE,
    )
    k.shell(GOLD, [(-40.2, 1.8, -1.4, 0.52), (-38, 3.2, -1.2, 1.4)], 0.08)
    k.hull(
        "Dorsal trunk",
        [
            (-24, -4, 4, 3.5, 4.7),
            (-14, -5, 5, 4, 5.7),
            (8, -5.5, 5.5, 4.7, 6.5),
            (29, -3, 3, 3.2, 5.2),
            (36, -2, 2, 2.7, 4),
        ],
        OXIDE,
        deck=IRON,
    )
    k.hull(
        "Conning tower",
        [
            (-7, -4, 4, 4, 6),
            (-3, -3.4, 3.4, 4, 8.2),
            (4, -3, 3, 4, 8.2),
            (7, -2, 2, 4, 6.7),
        ],
        LIGHT,
    )
    k.shell(
        IRON, [(-4.2, 3.1, 7.45, 8.6), (1, 3.5, 7.2, 9.2), (4, 2.3, 7.6, 9.1)], 0.13
    )
    k.windows(0, -4.22, 8.05, 4.9, 0.74)
    k.box(LIGHT, (0, 0.7, 9.12), (4, 3.9, 0.72), 0.16)
    k.mast(0, 1, 9.4, 5.2)
    for s in (-1, 1):
        k.hull(
            "Bow blisters",
            [
                (-33, 4, 6, -1.7, 0.5),
                (-28, 4, 8.7, -2.3, 1.3),
                (-20, 5, 9.5, -2, 2.2),
                (-18, 6, 9, -1, 1.6),
            ],
            LIGHT,
            s=s,
        )
        for z in (-0.85, 0.1):
            k.drum(DARK, (s * 6.7, -31, z), 0.49, 6.5, "y", count=16)
            k.drum(IRON, (s * 6.7, -34, z), 0.56, 1.3, "y", count=16)
        # The slit between the upper and lower plates remains open at the leading edge.
        wing = [(-24, 10, 11), (-17, 7, 15.5), (-3, 6, 22), (9, 6, 23), (16, 6, 20)]
        k.hull(
            "Lower chine",
            [(y, a, b, -3.7 if y > -20 else -2, -0.82) for y, a, b in wing],
            OXIDE,
            s=s,
        )
        k.hull(
            "Flight deck",
            [
                (-24, 10, 11, 0.18, 0.9),
                (-17, 7, 15.5, 0.72, 2.6),
                (-3, 6, 22, 1.1, 4.3),
                (9, 6, 23, 0.1, 3.9),
                (16, 6, 20, -0.5, 2.3),
            ],
            s=s,
            cut=0.31,
        )
        k.hull(
            "Casemate",
            [
                (-19, 9, 12, -1.25, 1.4),
                (-4, 6, 20.5, -2, 2.5),
                (10, 6, 22, -2.2, 2),
                (15, 6, 20, -2, 1.5),
            ],
            DARK,
            s=s,
        )
        for i in range(2):
            k.drum(IRON, (s * (12 + i * 2.7), -13 + i * 4.8, 0), 0.57, 9, "y", count=16)
            k.drum(
                DARK, (s * (12 + i * 2.7), -17.6 + i * 4.8, 0), 0.36, 0.5, "y", count=16
            )
        k.hull(
            "Shoulder belt",
            [(5, 7.6, 22.9, 2.65, 4.2), (8.7, 7.6, 23, 2.5, 4.07)],
            GOLD,
            s=s,
            cut=0.12,
        )
        for i in range(2):
            y = -12 + i * 6
            edge = 15.5 + (y + 17) * 6.5 / 14
            k.beam(
                IRON,
                (s * (edge - 2), y, 0),
                (s * (edge + 0.25), y - 2, 0),
                0.87,
                0.92,
                0.1,
            )
            k.drum(DARK, (s * (edge + 0.12), y - 2, 0), 0.36, 0.84, "y", count=12)
        k.hull(
            "Drive saddle",
            [
                (-2, 14, 21, -6.1, 1),
                (6, 12, 22, -7.5, 2),
                (16, 12, 22, -6.9, 1),
                (21, 14, 21, -5.8, -0.5),
            ],
            OXIDE,
            s=s,
            deck=IRON,
        )
        k.hull(
            "Outrigger",
            [
                (-6, 18, 20, -5.1, -3.3),
                (-1, 15, 22, -7.2, -1.5),
                (7, 14.8, 23.2, -8, 0.2),
                (20, 14.8, 23.2, -8, 0.1),
                (23, 15, 23, -7.8, 0),
            ],
            s=s,
            side=OXIDE,
        )
        k.motor(s * 19, 26, -4, 2.95)
        k.battery(s * 12, -5, 4.1, 1.65)
        k.battery(s * 4, 16, 5.25, 1.38)
        if fine:
            for i in range(12):
                y = 8 + i * 1.16
                k.box(IRON, (s * 23.22, y, -4), (0.29, 0.41, 3.8), 0.07)
            for i in range(7):
                k.box(OXIDE, (s * (8.6 + i * 2.05), 2.8, 4.31), (0.45, 4, 0.26), 0.05)
            for i in range(5):
                k.box(
                    IRON, (s * 3, 10 + i * 4, 6.34 - i * 0.24), (1.8, 2.5, 0.54), 0.09
                )
            k.beam(LIGHT, (s * 10, -23.9, 0.82), (s * 8, -16, 2.82), 0.27, 0.32)
            k.beam(IRON, (s * 8, -16, 2.8), (s * 7, -3, 4.52), 0.38, 0.34)
    return k

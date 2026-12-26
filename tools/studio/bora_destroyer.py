"""Bora destroyer. Twin hanging hulls, armoured galleries and three command islands."""

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE, Dock, dress_hull

TILING = {
    "Titanium": 0.092,
    "Ceramic": 0.11,
    "Brass": 0.083,
    "Ochre": 0.096,
    "Signal": 1 / 64,
}


def dress(paints):
    dress_hull(paints, 915, 21, -5, 6.45, 64)


def build(fine):
    k = Dock(fine, 915, heavy=True)
    k.hull(
        "Spine",
        [
            (-68, -4, 4, -3, 3.6),
            (-61, -8, 8, -5.4, 6.9),
            (-49, -11, 11, -6, 9.2),
            (-24, -12, 12, -7, 9.4),
            (37, -11, 11, -8, 9.2),
            (61, -7, 7, -6, 7.5),
        ],
        OXIDE,
        deck=IRON,
        cut=0.29,
        pitch=4.7,
    )
    k.hull(
        "Bridge visor",
        [(-66, -5, 5, 2.3, 4.5), (-60, -7.6, 7.6, 2.5, 6.5), (-53, -8, 8, 3, 8.6)],
        IRON,
        cut=0.16,
    )
    k.windows(0, -68.1, 2.8, 8, 0.95)
    k.group = "Stern lock"
    k.box(DARK, (0, 61.16, 0.7), (9, 0.6, 8), 0.24)
    for s in (-1, 1):
        k.box(IRON, (s * 2, 61.45, 0.7), (3.84, 0.4, 7.2), 0.16)
        if fine:
            for i in range(7):
                k.box(OXIDE, (s * 2, 61.69, -2.25 + i * 0.97), (3.6, 0.22, 0.38), 0.05)
            k.box(GOLD, (s * 4.68, 61.28, 0.7), (0.46, 0.52, 6))
    for s in (-1, 1):
        k.group = "Foredeck markings"
        k.beam(GOLD, (s * 1.7, -68.05, 3.81), (s * 2.7, -61, 7.13), 1.24, 0.28)
        k.beam(GOLD, (s * 2.7, -61, 7.13), (s * 3.8, -49, 9.46), 1.24, 0.28)
        # Stacked frames: tapered bilge, ochre belt, recessed gun deck, roof.
        stations = [
            (-60, 16, 22),
            (-54, 12, 28),
            (-38, 10, 31),
            (-18, 9, 31),
            (-7, 8, 28),
            (36, 8, 28),
            (55, 10, 26),
            (60, 13, 25),
        ]
        k.hull(
            "Bilge",
            [
                (y, a + 0.7, b - 0.7, -12 if y in (-60, 60) else -16, -6)
                for y, a, b in stations
            ],
            OXIDE,
            s=s,
            cut=0.33,
            pitch=4.8,
        )
        for run, color in (
            (stations[:5], GOLD),
            ([(-6.8, 8, 28)] + stations[5:], OXIDE),
        ):
            k.hull(
                "Belt",
                [(y, a, b, -9, -3.1) for y, a, b in run],
                color,
                s=s,
                cut=0.11,
                pitch=5,
            )
        k.hull(
            "Waterline",
            [
                (-7, 8, 28.2, -4.7, -3.1),
                (36, 8, 28.2, -4.7, -3.1),
                (55, 10, 26.2, -4.7, -3.1),
            ],
            GOLD,
            s=s,
            cut=0.1,
            pitch=6,
        )
        k.hull(
            "Battery deck",
            [(y, a + 0.8, b - 1, -4, 2.9) for y, a, b in stations],
            DARK,
            s=s,
            cut=0.14,
            pitch=6,
        )
        k.hull(
            "Forecastle",
            [
                (-60, 16, 22, -3.3, -0.4),
                (-54, 12, 28, -1.3, 2.2),
                (-38, 7, 31, 0.15, 5.8),
                (-18, 7, 31, 0.2, 5.6),
                (-9, 7, 28, 0, 4.5),
            ],
            s=s,
            cut=0.29,
            pitch=4.4,
        )
        k.hull(
            "Hangar",
            [
                (-13, 7, 28, 0.1, 4.5),
                (11, 7, 28, 1.1, 5.8),
                (34, 7, 28, 1, 5.4),
                (55, 10, 26, 0.4, 3.8),
                (60, 13, 25, 0.2, 3.5),
            ],
            LIGHT,
            s=s,
            cut=0.21,
            deck=IRON,
            pitch=5,
        )
        k.hull(
            "Flying buttress",
            [
                (-49, 6, 13, -3, 6),
                (-36, 6, 21, -4, 8.4),
                (-22, 6, 22, -3, 8),
                (36, 5, 20, -3, 7.7),
                (53, 6, 19, -3, 6),
            ],
            OXIDE,
            s=s,
            deck=IRON,
            pitch=4.5,
        )
        k.motor(s * 21, 66, -5, 6.45)
        k.plate(
            IRON,
            [(s * x, y) for x, y in [(24, 33), (32, 47), (32, 53), (23, 51)]],
            -10,
            -8,
            0.25,
        )
        k.battery(s * 23, -30, 5.6, 2.85)
        k.battery(s * 23, 18, 5.55, 2.5)
        k.group = "Braces"
        for y in (-28, 0, 28):
            k.box(OXIDE, (s * 13, y, 6), (5.5, 2.4, 5.6), 0.24)
        k.group = "Gun ports"
        for y in (-48, -40, -32, -24, -16, -4, 4, 12, 20, 28, 36, 44, 52):
            edge = (
                min(31, 28 + (y + 54) * 0.1875)
                if y < -18
                else 28 + min(3, max(0, (-y - 7) * 0.27)) - max(0, y - 36) * 0.103
            )
            k.box(IRON, (s * (edge - 0.76), y, -1.52), (1.4, 1.3, 4.1), 0.12)
            if fine:
                for dy in (-1, 0, 1):
                    k.box(
                        OXIDE,
                        (s * (edge - 1.14), y + dy * 1.95, -11.7),
                        (1.2, 0.66, 4.65),
                    )
                for dz in (-2.6, -0.25):
                    k.box(IRON, (s * (edge - 0.81), y + 3.7, dz), (0.7, 6.1, 0.32))
                k.drum(
                    IRON, (s * (edge - 0.34), y + 3.25, -1.4), 0.65, 2, "x", count=12
                )
                k.drum(
                    DARK, (s * (edge + 0.66), y + 3.25, -1.4), 0.44, 0.12, "x", count=12
                )
        if fine:
            for i in range(11):
                y = -10 + i * 5.7
                z = (
                    5.93
                    - max(0, y - 11) * 0.018
                    - max(0, y - 34) * 0.072
                    + min(0, y - 11) * 0.055
                )
                k.box(IRON, (s * 23, y, z - 0.42), (5.4, 4.8, 1.1), 0.07)
                k.box(DARK, (s * 23, y, z + 0.16), (4, 3.5, 0.08))
                for j in range(7):
                    k.box(
                        IRON, (s * 23, y - 1.5 + j * 0.5, z + 0.23), (3.8, 0.24, 0.12)
                    )
            for i in range(4):
                k.box(IRON, (s * (16.9 + i * 1.38), -60.13, -10.35), (0.4, 0.42, 2.6))
    for y, w, h in ((-29, 10, 14), (-1, 9.5, 13.6), (26, 9, 13.4)):
        k.hull(
            "Citadel",
            [
                (y - 12, -w, w, 7.6, 9.7),
                (y - 7, -w, w, 7.5, h - 0.5),
                (y + 7, -w, w, 7.6, h),
                (y + 10, -w, w, 7, 10),
            ],
            s=1,
            side=OXIDE,
            pitch=3.9,
        )
        k.hull(
            "Upper bunker",
            [
                (y - 6, -6, 6, h - 1.3, h + 0.1),
                (y - 4, -6, 6, h - 1.2, h + 1.5),
                (y + 5, -6, 6, h - 1.1, h + 1.6),
            ],
            OXIDE,
            deck=IRON,
        )
        k.mast(0, y + 2, h + 1.5, 5.2)
        for s in (-1, 1):
            k.box(DARK, (s * 9.45, y, 10.65), (1.9, 13, 1.48), 0.1)
            if fine:
                for i in range(7):
                    k.box(LIGHT, (s * 10.45, y - 6 + i * 2, 10.6), (0.26, 0.27, 1.75))
                k.box(IRON, (s * 10, y, 11.65), (1.6, 14, 0.44), 0.09)
    return k

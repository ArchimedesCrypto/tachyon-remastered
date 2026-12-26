"""Research frigate with a deep instrument bay and two low, ribbed observatories."""

from math import cos, sin, tau

from .capital import BLUE, DARK, GOLD, IRON, LIGHT, Dock, dress_hull

TILING = {IRON: 0.096, LIGHT: 0.085, BLUE: 0.09, GOLD: 0.09, "Signal": 1 / 32}


def dress(paints):
    # Reuse the worn silver substrate, with slate blue bands and a colder plasma core.
    dress_hull(
        paints,
        923,
        0,
        0,
        3.48,
        32,
        0.74,
        bora=False,
        tint={LIGHT: 1.07, IRON: 0.91, BLUE: (1.23, 0.78, 0.91), GOLD: (1.24, 1.39, 0.93)},
        plume=("d5ecff", "659bff", "214dff", "1426f6", "0b0eb4"),
    )


def instruments(k, s):
    k.group = "Sounding probes"
    for x, y, length in ((5.55, -43, 12.8), (3.55, -34.6, 9.75)):
        k.box(IRON, (s * x, y, -11.23), (4.35, 4.68, 1.34), 0.24)
        k.lathe(
            LIGHT,
            (s * x, y, -11.5),
            "z",
            [
                (-length, 0.12),
                (-0.52 * length, 0.41),
                (-0.32 * length, 0.89),
                (-2.2, 0.93),
                (-1.3, 1.84),
                (0, 1.86),
            ],
            count=16,
            loop=False,
        )
        k.drum(BLUE, (s * x, y, -13.02), 1.81, 0.65, count=16)
        if k.fine:
            for i in range(3):
                k.drum(IRON, (s * x, y, -13.95 - 0.53 * i), 1.07, 0.26, count=16)
            k.drum(DARK, (s * x, y, -11.5 - length * 0.69), 0.44, 0.42, count=12)
            k.drum("Drive", (s * x, y, -11.5 - length), 0.12, 0.25, count=8)
    k.group = "Suspended spectrometer"
    for y in (-19, -10):
        k.beam(IRON, (s * 5, y, -9), (s * 3.64, y, -16.02), 0.81, 1.1, 0.08)
        k.beam(LIGHT, (s * 4.83, y, -10.6), (s * 4.2, y, -13.38), 1.21, 1.56, 0.1)
    k.box(BLUE, (s * 4, -14.5, -16.13), (1.24, 13.25, 1.27), 0.22)
    if k.fine:
        for i in range(8):
            k.box(IRON, (s * 4.67, -19.8 + i * 1.5, -16.17), (0.31, 0.63, 0.85), 0.06)


def flank(k, s):
    k.group = "Laboratory framing"

    def facing(material, outline, depth):
        k.panel(material, [(s * 9.77, y, z) for y, z in outline], (s, 0, 0), depth, 0.065)

    # A broad blue frame follows the down-slope of the pressure hull. The gold
    # slash occupies only the lower aft corner of the inset field.
    facing(BLUE, [(-46, 7.63), (-1, 4.74), (-1, -4.38), (-18, -9.01), (-46, -9.01)], 0.37)
    outline = [(-43.55, 4.76), (-4, 2.33), (-4, -2.45), (-18.23, -6.84), (-43.55, -6.84)]
    facing(LIGHT, outline, 0.56)
    facing(GOLD, [(-25, -6.81), (-14, -3.98), (-4, -2.02), (-4, -3.54), (-17.88, -7.08)], 0.72)
    if k.fine:
        for i in range(9):
            y = -43.47 + i * 4.37
            top = 4.69 - (y + 43.47) * 0.0615
            bottom = -6.76 + max(0, y + 27) * 0.266
            for z, h in (
                (bottom, (top - bottom) * 0.47),
                (bottom + (top - bottom) * 0.47, (top - bottom) * 0.53),
            ):
                if h < 0.9:
                    continue
                facing(
                    LIGHT,
                    [
                        (y, z + 0.05),
                        (y + 4.26, z + 0.05),
                        (y + 4.26, z + h - 0.31),
                        (y, z + h - 0.05),
                    ],
                    0.68,
                )
            if i < 6:
                for z in (top - 1.13, top - 4.9):
                    k.box(IRON, (s * 10.52, y + 1, z), (0.21, 1.05, 0.4), 0.045)
                    k.box(DARK, (s * 10.59, y + 1, z), (0.19, 0.74, 0.16))
            if i in (0, 1, 3, 4):
                k.box(IRON, (s * 10.22, y + 2.1, 7.11 - i * 0.21), (0.69, 0.44, 7.01), 0.05)
                k.box(DARK, (s * 10.51, y + 2.1, 5 - i * 0.21), (0.36, 0.55, 0.66))
        for i in range(7):
            k.box(LIGHT, (s * 10.16, -41 + i * 5.92, 5.95 - i * 0.41), (0.23, 1.25, 0.31), 0.045)


def observatory(k, x):
    k.group = "Observatory drums"
    y = 26.5
    k.drum(IRON, (x, y, 4.58), 8.03, 1.94, count=48)
    k.drum(DARK, (x, y, 6.43), 7.47, 2.62, count=48)
    k.drum(BLUE, (x, y, 7.65), 7.91, 0.99, count=48)
    k.drum(LIGHT, (x, y, 8.26), 7.81, 0.48, count=48)
    # Ellipsoidal caps on continuous pressure rings. Ribs follow the meridians.
    n = 14 if k.fine else 5
    angles = [i * 1.54 / n for i in range(n + 1)]
    k.lathe(
        IRON, (x, y, 8.44), "z", [(4.41 * sin(a), 7.78 * cos(a)) for a in angles], 48, loop=False
    )
    k.drum(LIGHT, (x, y, 12.84), 1.26, 0.32, count=24)
    if k.fine:
        for i in range(24):
            a = tau * i / 24
            k.box(IRON, (x + 7.48 * cos(a), y + 7.48 * sin(a), 6.32), (0.51, 0.46, 1.97), 0.05, a)
            if i % 2:
                k.box(
                    "Glass",
                    (x + 7.45 * cos(a + 0.13), y + 7.45 * sin(a + 0.13), 6.34),
                    (0.15, 1.36, 0.88),
                    0.035,
                    a + 0.13,
                )
                continue
            k.loft(
                LIGHT,
                [
                    [
                        (
                            x + (7.8 + h) * cos(t) * cos(a) - w * sin(a),
                            y + (7.8 + h) * cos(t) * sin(a) + w * cos(a),
                            8.45 + (4.43 + h) * sin(t),
                        )
                        for w, h in ((-0.107, -0.15), (0.107, -0.15), (0.107, 0.12), (-0.107, 0.12))
                    ]
                    for t in angles[:-1]
                ],
            )
        k.ring(IRON, (x, y, 10.61), 6.97, 6.51, 0.29, count=48)


def build(fine):
    k = Dock(fine, 923, heavy=True)
    k.hull(
        "Laboratories",
        [
            (-51, -7.9, 7.9, -9.58, 10.82),
            (-47, -9.8, 9.8, -11, 13),
            (-29, -9.8, 9.8, -11, 12.17),
            (-17, -9.8, 9.8, -11, 11),
            (0, -9.8, 9.8, -6.7, 8.5),
            (6, -7, 7, -4.7, 6.9),
        ],
        LIGHT,
        cut=0.094,
        cheek=IRON,
        pitch=3.1,
    )
    k.group = "Forward airlock"
    k.box(IRON, (0, -51.09, 0.66), (7.96, 0.69, 18.55), 0.4)
    k.box(DARK, (0, -51.46, 0.46), (6.68, 0.41, 16.34), 0.17)
    k.windows(0, -51.72, 7, 5.82, 0.84)
    for s in (-1, 1):
        k.group = "Airlock doors"
        k.box(IRON, (s * 1.59, -51.76, -0.83), (2.99, 0.46, 12.48), 0.18)
        k.box(BLUE, (s * 5.78, -51.16, 0.73), (2.74, 0.49, 16.03), 0.12)
        k.box(LIGHT, (s * 5.79, -51.42, 0.7), (1.89, 0.36, 11.09), 0.13)
        if fine:
            for i in range(6):
                k.box(DARK, (s * 1.58, -52, -5.74 + i * 1.98), (1.88, 0.25, 0.39), 0.045)
            for i in range(4):
                k.box(IRON, (s * 5.78, -51.69, -3.28 + i * 2.63), (1.36, 0.33, 0.92), 0.065)
        k.group = "Collar shields"
        k.hull(
            "Collar shields",
            [(-2, 6, 9.68, -5.33, 7.5), (5, 6, 9.19, -3.3, 6.1), (14, 6, 10.62, -2.44, 4.7)],
            IRON,
            s=s,
            side=BLUE,
        )
        k.hull(
            "Heat sinks",
            [
                (-20, 3, 9.4, 7, 11.14),
                (-17, 3, 10.04, 6.8, 11.52),
                (-1, 3, 10.04, 5.46, 9.17),
                (3, 3, 8.37, 4.92, 7.48),
            ],
            IRON,
            s=s,
            cut=0.19,
        )
        if fine:
            for i in range(11):
                y = -17 + i * 1.48
                z = 11.51 - i * 0.215
                k.box(DARK, (s * 10.18, y, z - 1.8), (0.19, 1.17, 1.76), 0.042)
                for j in range(3):
                    k.box(IRON, (s * 10.29, y, z - 2.49 + j * 0.62), (0.19, 1.07, 0.25), 0.044)
            for z in (-7.5, 7.5):
                k.box(LIGHT, (s * 5.72, -51.61, z), (2.66, 0.5, 1.18), 0.12)
        flank(k, s)
        instruments(k, s)
    k.hull(
        "Instrument sled",
        [
            (-21, -3.64, 3.64, -16.81, -15.6),
            (-18, -4.12, 4.12, -17.53, -15.2),
            (-9, -4.12, 4.12, -17.53, -15.2),
            (-8, -3.6, 3.6, -16.91, -15.5),
        ],
        IRON,
        deck=LIGHT,
    )
    k.group = "Reactor collar"
    k.drum(DARK, (0, 7, 0.8), 8.06, 17, "y", count=32, squash=0.87)
    for i in range(8):
        y = 0.49 + 1.88 * i
        k.drum(IRON, (0, y, 0.8), 8.83, 1.18, "y", count=32, squash=0.9)
        if fine:
            k.ring(LIGHT, (0, y - 0.43, 0.8), 8.93, 8.57, 0.22, "y", count=32, squash=0.9)
    k.hull(
        "Research deck",
        [
            (10, -8.6, 8.6, -3.7, 4.81),
            (17, -16.7, 16.7, -4.73, 4.79),
            (33, -17.35, 17.35, -4.48, 4.48),
            (43, -14.7, 14.7, -3.74, 3.86),
            (48, -6, 6, -3.66, 3.36),
        ],
        IRON,
        side=BLUE,
        deck=LIGHT,
        cut=0.23,
        pitch=3.4,
    )
    k.hull(
        "Keel",
        [
            (12, -1.82, 1.82, -5.6, -3),
            (19, -1.71, 1.71, -9.35, -3),
            (37, -1.43, 1.43, -12.14, -2.7),
            (40, -1.35, 1.35, -4.49, -2.55),
        ],
        IRON,
        cut=0.12,
        side=BLUE,
    )
    for s in (-1, 1):
        observatory(k, s * 8.48)
        k.mast(s * 11.21, 38.2, 4, 8.41)
        k.group = "Keel fairlead"
        k.beam(LIGHT, (s * 1.73, 19, -8.58), (s * 1.54, 37, -11.48), 0.38, 1.13, 0.07)
        k.group = "Deck galleries"
        k.beam(BLUE, (s * 16.72, 17, 1.68), (s * 17.41, 33, 1.68), 0.64, 2.46, 0.12)
        if fine:
            for i in range(18):
                k.box(
                    IRON,
                    (s * (17.11 + i * 0.036), 17.64 + i * 0.86, 1.74),
                    (0.33, 0.39, 1.52),
                    0.04,
                )
            for i in range(7):
                k.box(IRON, (s * 5.76, -17 + i * 2.14, 11.52 - i * 0.31), (5.24, 0.63, 0.94), 0.11)
    k.mast(0, 15, 4.65, 9.1)
    k.motor(0, 51, 0, 3.48, 0.74)
    return k

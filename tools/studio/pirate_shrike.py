"""Red Pirate Shrike. Forward-swept scythes on a single-engine interceptor."""

from .raiders import DARK, GOLD, PLATE, RED, RUST, SLATE, TILING as TILING, Yard, weather

DRIVE = (0, 14, 111)
CRIMSON = ((RED, 0.89), (SLATE, 0.08), (RUST, 0.03))


def dress(paints):
    weather(
        paints,
        91210,
        DRIVE,
        (0.77, 0.79, 0.83),
        (0.35, 0.34, 0.36),
        (1.21, 0.52, 0.69),
        (1.08, 1.34, 3.8),
    )


def build(fine):
    k = Yard(fine)
    f = k.body(
        "Lance",
        [
            (-711, 0, 32, -54, -7),
            (-491, 0, 86, -78, 43),
            (-255, 0, 111, -89, 64),
            (14, 0, 126, -98, 101),
            (312, 0, 162, -127, 142),
            (631, 0, 126, -107, 135),
        ],
        lambda j, i: DARK if i in (2, 4, 6) else CRIMSON,
    )
    k.band(GOLD, f[0, 0], (0.06, 0.21, 0.94, 0.39))
    k.radiator(f[4, 0], (0.17, 0.14, 0.83, 0.92), 14)
    k.canopy(
        [(-439, 35, 43, 58), (-260, 57, 61, 133), (-132, 55, 76, 144), (22, 44, 94, 130)],
        (-198, 111),
        RED,
    )
    k.body(
        "Spine", [(-117, 0, 54, 77, 142), (166, 0, 59, 94, 169), (393, 0, 29, 122, 149)], CRIMSON
    )
    k.tail(0, 138, 539, 131, 352, 199, 0, 1, RED)
    k.body(
        "Autocannon cradle",
        [(-478, 0, 46, -152, -51), (-245, 0, 59, -164, -61), (122, 0, 42, -133, -67)],
        DARK,
    )
    k.barrel(0, -802, -113, 381, 24)
    k.muzzle(RUST, 0, -815, -113, 34, 31, 86)
    for s in (-1, 1):
        wing = k.blade(
            "Hook",
            [
                (86, 15, 546, -11, 53),
                (281, -77, 412, 4, 36),
                (547, -346, 27, 42, 22),
                (739, -582, -463, 101, 11),
            ],
            s,
            lambda j, i: DARK if i in (0, 3, 5) else CRIMSON,
        )
        for j in (1, 2):
            face = wing[j, 1]
            for t, w in ((0.11, 0.055), (0.23, 0.18)):
                k.paint(
                    GOLD,
                    face,
                    [(t, 0.01), (t + w, 0.01), (t + w + 0.29, 0.99), (t + 0.29, 0.99)],
                    count=4,
                )
        k.stripes(wing[1, 2], count=5)
        k.slots(wing[0, 1], (0.05, 0.48, 0.89, 0.88), 9)
        k.lamp(wing[2, 1], 0.37, 0.91, "Drive", 22, 6)
        duct = k.body(
            "Ram scoop",
            [
                (-132, 173, 45, -54, 61),
                (13, 176, 68, -81, 103),
                (254, 178, 74, -73, 92),
                (529, 141, 48, -46, 67),
            ],
            lambda j, i: PLATE if i in (2, 6) else CRIMSON,
            s,
        )
        k.muzzle(SLATE, 173 * s, -193, 5, 48, 57, 83)
        k.radiator(duct[1, 0], (0.09, 0.12, 0.91, 0.89), 10)
        k.band(GOLD, duct[0, 0], (0, 0.21, 1, 0.39))
        k.port_ring(duct[2, 0], 0.48, 0.29, 19)
        k.bus(duct[1, 1], 0.18, 0.06, 0.62, 0.87)
        k.slots(f[1, 1 if s == 1 else 7], (0.14, 0.09, 0.81, 0.41), 6, False)
        k.lamp(f[0, 2 if s == 1 else 6], 0.5, 0.33, "Drive", 9, 26)
    k.drive(0, 792, *DRIVE[1:])
    return k

"""Independent Merc Piranha. Short armoured citadel between two overslung turbines."""

from math import cos, sin, tau

from .raiders import DARK, GOLD, IRON, PLATE, RED, RUST, SLATE, TILING as TILING, Yard, weather

DRIVE = (435, 44, 142)


def dress(paints):
    weather(paints, 93109, DRIVE, (0.78, 0.85, 0.97), (0.35, 0.41, 0.49))


def compressor(k, x):
    """Canted fan blades behind the fixed six-spoke foreign object guard."""
    k.group = "Compressors"
    k.muzzle(SLATE, x, -533, 44, 142, 156, 164)
    k.ring(GOLD, (x, -461, 44), 154, 138, 27, "y", count=36)
    if not k.fine:
        return
    k.lathe(RUST, (x, -533, 44), "y", [(-17, 9), (2, 25), (43, 35)], loop=False)
    k.ring(IRON, (x, -537, 44), 24, 19, 6, "y")
    k.ring(SLATE, (x, -517, 44), 85, 81, 9, "y")
    for i in range(22):
        a = tau * i / 22
        rings = []
        for r, rake in ((29, 0), (102, 0.34)):
            rings.append(
                [
                    (x + r * cos(a + rake + t), y, 44 + r * sin(a + rake + t))
                    for t, y in ((0, -507), (0.2, -490), (0.2, -484), (0, -501))
                ]
            )
        k.loft(IRON, rings)
        k.drum(RUST, (x + 128 * cos(a), -535, 44 + 128 * sin(a)), 3.4, 7, "y", count=8)


def build(fine):
    k = Yard(fine)
    f = k.body(
        "Citadel",
        [
            (-726, 0, 115, -113, 10),
            (-556, 0, 174, -166, 87),
            (-226, 0, 212, -191, 106),
            (193, 0, 221, -154, 158),
            (496, 0, 186, -118, 97),
            (571, 0, 144, -95, 71),
        ],
        lambda j, i: DARK if i in (2, 4, 6) else PLATE,
        size=89,
        cut=0.22,
    )
    k.box(SLATE, (0, -728, -51), (127, 11, 46), 0.025)
    for i in range(-5, 6):
        k.box(IRON, (i * 10, -735, -51), (4, 8, 34), 0.008)
    k.band(GOLD, f[0, 0], (0.03, 0.49, 0.97, 0.79))
    k.radiator(f[3, 0], (0.13, 0.12, 0.87, 0.91), 12)
    k.canopy(
        [(-594, 96, 56, 92), (-474, 114, 81, 185), (-314, 112, 93, 197), (-201, 101, 97, 173)],
        (-401, 146),
        GOLD,
    )
    bridge = k.body(
        "Bridge roof",
        [(-335, 0, 123, 107, 199), (-152, 0, 136, 96, 204), (197, 0, 109, 115, 173)],
        DARK,
        size=79,
    )
    k.hatch(bridge[0, 0], (0.21, 0.18, 0.79, 0.76), IRON)
    k.port_ring(bridge[1, 0], 0.5, 0.47, 51)
    for s in (-1, 1):
        k.bus(bridge[1, 0], 0.02 if s == 1 else 0.82, 0.09, 0.16, 0.79)
        k.lamp(f[0, 1 if s == 1 else 7], 0.5, 0.34, "Drive", 38, 12)
        k.body(
            "Recoil sled",
            [
                (-643, 172, 41, -149, -42),
                (-344, 201, 61, -161, -12),
                (49, 222, 65, -132, 14),
            ],
            lambda j, i: GOLD if i == 1 else DARK,
            s,
            88,
        )
        k.barrel(174 * s, -818, -97, 215, 23, IRON)
        k.blade(
            "Carry through spar",
            [(124, -298, 479, -15, 102), (448, -143, 487, -5, 81)],
            s,
            PLATE,
            size=99,
        )
        pod = k.body(
            "Turbine housings",
            [
                (-389, 435, 144, -102, 188),
                (-219, 435, 179, -121, 231),
                (167, 435, 185, -125, 242),
                (432, 435, 172, -117, 221),
                (621, 435, 146, -98, 189),
            ],
            lambda j, i: GOLD if j == 0 and i in (0, 1, 7) else DARK if i in (0, 2, 6) else PLATE,
            s,
            102,
        )
        compressor(k, s * 435)
        k.radiator(pod[1, 0], (0.08, 0.07, 0.92, 0.91), 16)
        k.stripes(pod[2, 1], count=4)
        k.bus(pod[1, 1], 0.19, 0.09, 0.57, 0.83)
        k.hatch(pod[2, 0], (0.16, 0.14, 0.84, 0.67), IRON)
        k.band(GOLD, pod[3, 0], (0, 0.39, 1, 0.74))
        k.slots(pod[3, 1], (0.14, 0.08, 0.86, 0.87), 7, False)
        k.drive(s * DRIVE[0], 832, *DRIVE[1:])
        rack = k.blade(
            "Weapons rack",
            [
                (519, -219, 346, -32, 64),
                (704, -176, 299, -72, 53),
                (894, -69, 211, -104, 37),
            ],
            s,
            lambda j, i: GOLD if i == 0 else PLATE,
            size=92,
        )
        k.stripes(rack[1, 1], count=4)
        for i, x in enumerate((681, 834)):
            y = -267 + i * 98
            z = -134 - i * 27
            k.body(
                "Hardpoint",
                [
                    (y, x, 51, z - 51, z + 62),
                    (y + 224, x, 58, z - 59, z + 69),
                    (y + 433, x, 39, z - 23, z + 57),
                ],
                DARK,
                s,
                102,
            )
            k.barrel(s * x, y - 170, z, 198, 17)
            k.drum(RED, (s * x, y - 27, z), 26, 32, "y")
        k.body("Tip rail", [(-138, 876, 26, -108, -44), (159, 876, 27, -117, -32)], SLATE, s, 96)
        k.box("Drive", (s * 876, -140, -74), (25, 7, 9))
    return k

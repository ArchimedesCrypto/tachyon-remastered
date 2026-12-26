"""Demon Pirate Fighter. Incurved tusks with chin guns and diverging rudders."""

from .raiders import DARK, GOLD, IRON, PLATE, RED, RUST, TILING as TILING, Yard, weather

DRIVE = (168, 1, 114)


def dress(paints):
    weather(
        paints,
        90909,
        DRIVE,
        (0.65, 0.64, 0.63),
        (0.31, 0.31, 0.32),
        (1.17, 0.59, 0.6),
        (1.23, 0.69, 0.42),
    )


def build(fine):
    k = Yard(fine)
    f = k.body(
        "Mask",
        [
            (-481, 0, 78, -62, 18),
            (-295, 0, 142, -127, 72),
            (-64, 0, 174, -149, 76),
            (172, 0, 218, -131, 144),
            (474, 0, 201, -91, 108),
            (679, 0, 74, -67, 39),
        ],
        lambda j, i: RED if j == 0 and i in (1, 7) else DARK,
        size=75,
    )
    k.slots(f[0, 0], (0.16, 0.23, 0.84, 0.81), 8)
    k.canopy(
        [(-314, 76, 59, 83), (-191, 102, 69, 158), (-38, 82, 73, 175), (91, 56, 111, 155)],
        (-112, 128),
        RED,
    )
    k.body(
        "Crest",
        [(-35, 0, 77, 94, 171), (187, 0, 91, 96, 198), (561, 0, 43, 65, 111)],
        DARK,
        size=72,
    )
    for s in (-1, 1):
        tusk = k.body(
            "Mandibles",
            [
                (-866, 185, 15, 24, 62),
                (-624, 228, 51, -47, 74),
                (-355, 257, 84, -118, 104),
                (-69, 249, 109, -129, 139),
                (213, 209, 123, -96, 111),
            ],
            lambda j, i: (GOLD if j == 0 else RED) if i in (1, 7) else DARK,
            s,
            83,
        )
        for j in (1, 2):
            for i in (0, 2):
                k.paint(
                    GOLD if i == 0 else RED,
                    tusk[j, i],
                    [(0.02, 0.03), (0.15, 0.05), (0.76, 0.95), (0.12, 0.69)],
                    count=3,
                )
        k.bus(tusk[2, 0], 0.63, 0.06, 0.32, 0.72)
        k.radiator(tusk[3, 0], (0.09, 0.07, 0.91, 0.81), 11)
        k.lamp(tusk[1, 2], 0.41, 0.67, "Drive", 11, 42)
        k.barrel(258 * s, -633, -98, 343, 17, IRON)
        k.drum(RUST, (258 * s, -385, -97), 38, 157, "y")
        wing = k.blade(
            "Barbed vanes",
            [
                (238, -151, 578, 4, 82),
                (405, 12, 525, -6, 53),
                (615, 267, 571, -77, 32),
                (713, 185, 346, -142, 14),
            ],
            s,
            lambda j, i: RED if i == 0 or j == 2 and i == 1 else DARK,
            size=82,
        )
        k.stripes(wing[1, 0], GOLD, 3)
        k.paint(RED, wing[1, 1], [(0, 0), (0.17, 0), (0.79, 0.92), (0.22, 0.34)], count=3)
        k.port_ring(wing[1, 1], 0.74, 0.32, 26)
        k.radiator(wing[1, 2], (0.11, 0.07, 0.88, 0.88), 9)
        pod = k.body(
            "Drive vault",
            [
                (51, 192, 95, -91, 107),
                (241, 193, 130, -146, 167),
                (497, 169, 147, -152, 146),
                (659, 168, 123, -117, 116),
            ],
            lambda j, i: PLATE if i == 1 else DARK,
            s,
            85,
        )
        k.radiator(pod[1, 1], (0.11, 0.07, 0.88, 0.88), 10)
        k.band(RED, pod[2, 0], (0, 0.32, 1, 0.67))
        k.tail(175, 133, 548, 137, 335, 237, 113, s, RED)
        k.drive(s * DRIVE[0], 834, *DRIVE[1:])
    return k

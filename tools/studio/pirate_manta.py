"""Skav Pirate Manta. Broken gull shoulders, scavenged wing skins and flared gun tubs."""

from .raiders import DARK, GOLD, PLATE, RED, RUST, TILING as TILING, Yard, weather

DRIVE = (141, 2, 88)


def dress(paints):
    weather(paints, 90413, DRIVE, (0.72, 0.78, 0.56), (0.37, 0.39, 0.34), (1.05, 1.22, 0.71))


def build(fine):
    k = Yard(fine)
    hull = k.body(
        "Carapace",
        [
            (-544, 0, 59, -38, 22),
            (-440, 0, 125, -91, 62),
            (-240, 0, 174, -128, 78),
            (35, 0, 213, -112, 119),
            (272, 0, 196, -87, 86),
            (447, 0, 85, -56, 47),
        ],
        lambda j, i: DARK if i in (2, 4, 6) else PLATE,
    )
    k.band(GOLD, hull[0, 0], (0.06, 0.12, 0.94, 0.51))
    k.canopy(
        [(-448, 58, 54, 70), (-310, 98, 67, 160), (-183, 92, 78, 172), (-61, 59, 95, 128)],
        (-249, 132),
        RUST,
    )
    k.body("Turtleback", [(-154, 0, 84, 92, 162), (8, 0, 112, 88, 147), (398, 0, 46, 39, 79)], DARK)
    for s in (-1, 1):
        wing = k.blade(
            "Scavenged foil",
            [
                (115, -390, 377, 0, 72),
                (315, -291, 343, 29, 54),
                (552, -92, 306, -26, 36),
                (804, 181, 414, -76, 21),
            ],
            s,
            lambda j, i: (RUST if j == 1 else GOLD) if i == 0 else DARK if i in (2, 4) else PLATE,
        )
        for j in (1, 2):
            f = wing[j, 1]
            k.paint(
                GOLD if s > 0 or j == 2 else RED,
                f,
                [(0, 0.04), (0.51, 0.03), (0.12, 0.86), (0, 0.67)],
                count=4,
            )
            k.paint(RUST, f, [(0.6, 0.04), (0.76, 0.04), (0.27, 0.74), (0.22, 0.78)], count=3)
        k.port_ring(wing[1, 1], 0.71, 0.39, 35)
        k.bus(wing[1, 1], 0.81, 0.11, 0.16, 0.77)
        k.slots(wing[2, 1], (0.48, 0.26, 0.91, 0.45), 6)
        k.stripes(wing[2, 2], count=5)
        k.radiator(wing[1, 2], (0.12, 0.08, 0.86, 0.91), 9)
        pod = k.body(
            "Wingtip blisters",
            [
                (58, 788, 48, -114, -32),
                (164, 797, 72, -135, 1),
                (341, 809, 84, -147, -13),
                (470, 850, 37, -97, -39),
            ],
            lambda j, i: RED if j == 1 and i in (1, 7) else PLATE,
            s,
            72,
        )
        k.stripes(pod[1, 0], count=3)
        k.lamp(pod[0, 0], 0.5, 0.64, "Drive", 29, 9)
        for d in (-20, 20):
            k.barrel(s * (788 + d), -94, -74, 183, 13)
        vent = k.body(
            "Dorsal ducts",
            [
                (-168, 170, 60, 14, 81),
                (-63, 166, 81, -34, 139),
                (219, 154, 102, -79, 122),
                (405, 141, 98, -89, 94),
            ],
            lambda j, i: RUST if i in (1, 7) else PLATE,
            s,
        )
        k.radiator(vent[1, 0], (0.05, 0.05, 0.95, 0.95), 14)
        k.slots(vent[0, 0], (0.1, 0.22, 0.9, 0.82), 5)
        k.band(GOLD, vent[2, 0], (0, 0.62, 1, 0.79))
        k.bus(vent[1, 1], 0.19, 0.06, 0.61, 0.86)
        k.slots(vent[2, 1], (0.15, 0.13, 0.83, 0.85), 8, False)
        k.lamp(hull[0, 1 if s == 1 else 7], 0.5, 0.45, "Drive", 19, 6)
        k.drive(s * DRIVE[0], 554, *DRIVE[1:])
    return k

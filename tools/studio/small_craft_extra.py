"""Original E09 encounter studies, using the project's plated fighter kit.

Dimensions below are centimetres. Candidate package bounds and broad colour
families inform these designs. CBIN headers alone don't establish bindings.
There is no distinct Manta package to establish a second retail livery, nor
a named Valiant package to establish its composite. Keep these as studies.

Approximate main-part envelopes (beam, height, length in metres) for the
candidate packages are CLAW 8.81/2.52/13.17, MANTA 9.72/2.13/14.73,
RIPPER 8.55/4.37/15.74 and SHUTTLE 11.66/7.33/27.30. The launch uses
60 percent of the generic shuttle envelope as an assumed small variant.
The CLAWX exile assignment and the Valiant patrol role remain provisional.
"""

from collections.abc import Callable
from dataclasses import dataclass

from .capital import dress_hull, lamp
from .raiders import BLACK, DARK, GOLD, IRON, PLATE, RED, RUST, SLATE, Yard
from .raiders import TILING as FIGHTER_TILING


@dataclass(frozen=True)
class Study:
    build: Callable[[bool], Yard]
    seed: int
    nozzle: tuple
    tint: dict
    lights: str = "ffad42"
    TILING = FIGHTER_TILING

    def dress(self, paints):
        x, z, radius = self.nozzle
        dress_hull(
            paints,
            self.seed,
            x / 100,
            z / 100,
            radius / 100,
            1 / self.TILING["Signal"],
            plume=("fff6c5", "ffbb43", "ed7918", "c14b0c", "862606"),
            tint=self.tint,
        )
        lamp(paints["Drive"], self.lights, 3.4)
        # The narrow safety markings share the resolution of their wear map.
        # Keep the full hull maps and both LODs inside a single SHP1 packet.
        stripe = paints[GOLD].node_tree.nodes["Principled BSDF"].inputs["Base Color"]
        image = stripe.links[0].from_node.image
        image.scale(512, 512)
        image.pack()
        paints["Glass"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.72


def chevrons(k, face, color):
    for t, width in ((0.12, 0.065), (0.26, 0.23)):
        k.paint(
            color,
            face,
            [(t, 0.04), (t + width, 0.04), (t + width + 0.33, 0.96), (t + 0.33, 0.96)],
            count=4,
        )


def claw(fine):
    """Teal mantle, low-slung lance cradles and a long exposed forebody."""
    k = Yard(fine)
    deck = k.body(
        "Arrowhead",
        [
            (-655, 0, 17, -38, -24),
            (-487, 0, 58, -60, 11),
            (-283, 0, 80, -72, 42),
            (-92, 0, 108, -84, 66),
            (146, 0, 141, -96, 89),
            (399, 0, 146, -85, 72),
            (554, 0, 115, -64, 51),
        ],
        lambda j, i: DARK if i in (2, 4, 6) else PLATE,
        size=49,
    )
    k.band(GOLD, deck[0, 0], (0, 0.28, 1, 0.38))
    k.canopy(
        [(-512, 27, 4, 16), (-372, 55, 22, 93), (-276, 60, 32, 113), (-158, 43, 48, 78)],
        (-315, 78),
        IRON,
    )
    k.radiator(deck[4, 0], (0.24, 0.13, 0.76, 0.87), 13)
    k.port_ring(deck[3, 0], 0.5, 0.57, 42)
    for s in (-1, 1):
        wing = k.blade(
            "Mantle",
            [
                (61, -238, 531, 22, 61),
                (172, -106, 598, 38, 67),
                (313, -28, 561, 20, 52),
                (430, -136, 347, -9, 23),
            ],
            s,
            lambda j, i: PLATE if i in (0, 5) else DARK,
            51,
        )
        k.bus(wing[0, 1], 0.12, 0.08, 0.35, 0.8)
        k.radiator(wing[1, 1], (0.12, 0.21, 0.89, 0.8), 12)
        k.band(RED, wing[2, 1], (0, 0.61, 1, 0.71), count=4)
        k.stripes(wing[2, 2], GOLD, 3)
        pod = k.body(
            "Talon",
            [
                (-408, 366, 23, -88, -43),
                (-213, 384, 47, -104, 6),
                (8, 377, 61, -121, 32),
                (271, 361, 68, -101, 47),
                (478, 341, 32, -60, 3),
            ],
            lambda j, i: RED if j == 1 and i == 0 else PLATE,
            s,
            50,
        )
        k.barrel(s * 366, -593, -66, 214, 13)
        k.muzzle(RUST, s * 366, -605, -66, 17, 19, 43)
        k.lamp(pod[0, 0], 0.5, 0.32, "Drive", 21, 7)
        k.slots(pod[1, 0], (0.12, 0.2, 0.88, 0.86), 8, False)
        k.muzzle(IRON, s * 184, -178, -58, 43, 61, 134)
        k.body(
            "Chin ducts",
            [(-55, 184, 62, -119, 3), (246, 174, 79, -91, 35), (472, 147, 53, -63, 41)],
            DARK,
            s,
        )
        k.drive(s * 63, 655, -4, 52)
    return k


def manta(fine):
    """Independent courier with a bronze lens-shaped wing and two long drive pods."""
    k = Yard(fine)
    bronze = ((RUST, 0.74), (IRON, 0.2), (SLATE, 0.06))
    hull = k.body(
        "Pressure hull",
        [
            (-731, 0, 36, -27, 1),
            (-632, 0, 89, -45, 25),
            (-399, 0, 133, -69, 38),
            (-121, 0, 148, -91, 54),
            (216, 0, 125, -77, 76),
            (442, 0, 82, -44, 43),
            (536, 0, 37, -21, 18),
        ],
        lambda j, i: DARK if i in (2, 6) else bronze,
        size=55,
    )
    k.canopy(
        [(-596, 35, 24, 31), (-459, 62, 30, 91), (-345, 68, 34, 111), (-205, 51, 45, 67)],
        (-399, 75),
        RUST,
    )
    k.port_ring(hull[3, 0], 0.5, 0.37, 48)
    k.radiator(hull[4, 0], (0.17, 0.18, 0.83, 0.86), 14)
    for s in (-1, 1):
        wing = k.blade(
            "Ray",
            [
                (82, -597, 406, 4, 42),
                (212, -445, 356, 19, 50),
                (345, -246, 347, 4, 46),
                (454, 16, 333, -28, 24),
                (483, 166, 302, -49, 11),
            ],
            s,
            lambda j, i: PLATE if i in (2, 4) else bronze,
            57,
        )
        k.band(GOLD, wing[1, 0], (0.16, 0.03, 0.34, 0.97), count=4)
        k.band(RED, wing[2, 0], (0.06, 0.12, 0.93, 0.41), count=4)
        k.lamp(wing[3, 1], 0.62, 0.52, "Drive", 14, 8)
        k.slots(wing[0, 1], (0.23, 0.2, 0.89, 0.42), 7, False)
        pod = k.body(
            "Outrigger",
            [
                (-147, 287, 24, -34, 18),
                (36, 279, 69, -70, 75),
                (223, 267, 85, -96, 92),
                (482, 221, 92, -93, 89),
                (643, 205, 78, -79, 73),
            ],
            lambda j, i: DARK if i in (2, 6) else bronze,
            s,
            52,
        )
        k.radiator(pod[2, 0], (0.12, 0.1, 0.88, 0.88), 12)
        k.bus(pod[2, 1], 0.14, 0.08, 0.72, 0.83)
        k.band(GOLD, pod[3, 0], (0.04, 0.3, 0.96, 0.44))
        k.barrel(s * 287, -431, 8, 172, 10)
        k.lamp(hull[0, 1 if s > 0 else 7], 0.5, 0.62, "Drive", 14, 6)
        k.drive(s * 205, 734, -3, 68)
    return k


def ripper(fine):
    """Ventral cannon, deep keel and a split pair of swept armoured outriggers."""
    k = Yard(fine)
    oxide = ((RED, 0.7), (RUST, 0.22), (IRON, 0.08))
    hull = k.body(
        "Spear",
        [
            (-727, 0, 26, -83, -36),
            (-513, 0, 64, -95, 17),
            (-290, 0, 105, -118, 47),
            (-9, 0, 130, -139, 67),
            (226, 0, 164, -162, 94),
            (454, 0, 155, -147, 115),
            (628, 0, 122, -112, 92),
        ],
        lambda j, i: oxide if i in (0, 1, 7) else DARK,
        size=60,
    )
    k.canopy(
        [(-465, 36, 19, 37), (-288, 58, 42, 125), (-152, 62, 52, 143), (-24, 44, 63, 96)],
        (-228, 102),
        RED,
    )
    k.band(GOLD, hull[0, 0], (0, 0.61, 1, 0.72))
    k.radiator(hull[4, 0], (0.16, 0.13, 0.84, 0.86), 11)
    k.body(
        "Magazine",
        [
            (-423, 0, 43, -207, -77),
            (-163, 0, 87, -249, -83),
            (175, 0, 92, -276, -96),
            (391, 0, 59, -196, -116),
        ],
        lambda j, i: RUST if i in (3, 5) else PLATE,
    )
    k.barrel(0, -780, -154, 401, 29)
    k.muzzle(IRON, 0, -789, -154, 37, 42, 81)
    for s in (-1, 1):
        arm = k.blade(
            "Scissor arm",
            [
                (98, -29, 532, -12, 91),
                (222, -123, 450, 22, 76),
                (354, -357, 212, 24, 53),
                (423, -485, -218, 3, 26),
            ],
            s,
            lambda j, i: RUST if i in (0, 1, 5) else oxide,
            54,
        )
        chevrons(k, arm[2, 1], GOLD)
        k.bus(arm[0, 1], 0.34, 0.11, 0.48, 0.78)
        k.slots(arm[1, 1], (0.23, 0.21, 0.85, 0.74), 8, False)
        pod = k.body(
            "Missile fairing",
            [
                (-551, 356, 32, -58, 5),
                (-379, 348, 63, -88, 63),
                (-147, 343, 78, -98, 97),
                (81, 304, 69, -93, 76),
                (337, 242, 52, -59, 63),
            ],
            lambda j, i: oxide if i in (1, 7) else RUST,
            s,
            58,
        )
        k.muzzle(IRON, s * 356, -579, -24, 27, 32, 48)
        k.band(RED, pod[1, 0], (0.03, 0.09, 0.97, 0.4))
        k.radiator(pod[2, 0], (0.1, 0.12, 0.9, 0.91), 9)
        k.lamp(pod[0, 0], 0.5, 0.58, "Drive", 23, 9)
        k.tail(113, 241, 586, 44, 236, 111, 72, s, RED)
        k.muzzle(IRON, s * 175, -164, -54, 53, 68, 169)
        k.body(
            "Ram duct",
            [(-9, 175, 69, -124, 28), (275, 171, 78, -129, 49), (511, 135, 56, -97, 35)],
            DARK,
            s,
            73,
        )
    k.drive(0, 782, -14, 103)
    return k


def valiant(fine):
    """Patrol concept. Raised cockpit spine, linked cranked wings and twin fins."""
    k = Yard(fine)
    silver = ((SLATE, 0.87), (IRON, 0.13))
    hull = k.body(
        "Patrol fuselage",
        [
            (-829, 0, 14, -36, -18),
            (-673, 0, 49, -51, 19),
            (-465, 0, 84, -73, 49),
            (-236, 0, 117, -95, 72),
            (18, 0, 147, -107, 86),
            (339, 0, 138, -98, 81),
            (684, 0, 37, -34, 31),
        ],
        lambda j, i: IRON if i in (2, 4, 6) else silver,
        size=55,
    )
    k.canopy(
        [(-564, 32, 31, 44), (-396, 63, 49, 127), (-235, 68, 64, 146), (-89, 55, 73, 117)],
        (-311, 105),
        RED,
    )
    k.body(
        "Sensor tunnel", [(-152, 0, 51, 71, 126), (64, 0, 65, 73, 123), (313, 0, 32, 60, 93)], IRON
    )
    k.band(RED, hull[1, 0], (0.28, 0, 0.72, 1))
    for s in (-1, 1):
        wing = k.blade(
            "Double delta",
            [
                (86, -324, 604, -2, 65),
                (257, -113, 624, -7, 54),
                (403, 114, 489, -19, 37),
                (562, 266, 538, -9, 25),
                (707, 521, 633, 48, 12),
            ],
            s,
            lambda j, i: RED if i == 0 else IRON if i == 2 else silver,
            58,
        )
        chevrons(k, wing[2, 1], RED)
        k.stripes(wing[3, 1], SLATE, 3)
        k.lamp(wing[3, 0], 0.43, 0.95, "Drive", 13, 8)
        k.radiator(wing[1, 1], (0.14, 0.11, 0.85, 0.82), 9)
        boom = k.body(
            "Turbine housing",
            [
                (-246, 176, 41, -83, 14),
                (-39, 198, 68, -108, 76),
                (228, 195, 95, -125, 101),
                (537, 183, 97, -117, 92),
                (706, 173, 77, -93, 69),
            ],
            lambda j, i: IRON if i in (0, 2, 6) else silver,
            s,
            61,
        )
        k.muzzle(RUST, s * 176, -276, -32, 39, 43, 45)
        k.slots(boom[0, 0], (0.07, 0.28, 0.93, 0.87), 6, False)
        k.radiator(boom[1, 0], (0.12, 0.11, 0.88, 0.86), 11)
        k.bus(boom[2, 1], 0.12, 0.06, 0.72, 0.86)
        k.tail(188, 274, 661, 65, 271, 199, 87, s, RED)
        k.drive(s * 173, 812, -12, 69)
        k.body(
            "Rail mount",
            [(-123, 336, 27, -63, -1), (127, 341, 42, -79, 38), (351, 352, 25, -64, 7)],
            IRON,
            s,
        )
        k.barrel(336 * s, -349, -32, 257, 13)
        k.band(GOLD, hull[1, 1 if s > 0 else 7], (0.04, 0.11, 0.96, 0.2))
        k.lamp(hull[0, 1 if s > 0 else 7], 0.5, 0.7, "Drive", 11, 6)
    return k


def shuttle(fine):
    """Short-haul station launch with transfer locks and folding shock shoes."""
    k = Yard(fine)
    shell = k.body(
        "Cabin",
        [
            (-813, 0, 73, -86, -12),
            (-685, 0, 119, -132, 49),
            (-452, 0, 155, -141, 155),
            (-307, 0, 162, -144, 174),
            (256, 0, 162, -144, 174),
            (509, 0, 141, -126, 135),
            (643, 0, 104, -75, 83),
        ],
        lambda j, i: RED if i in (3, 5) else PLATE if i in (0, 1, 7) else DARK,
        size=69,
        cut=0.19,
    )
    k.canopy(
        [(-726, 79, 22, 48), (-551, 108, 100, 159), (-464, 112, 139, 181), (-383, 94, 154, 170)],
        (-525, 137),
        SLATE,
    )
    k.band(RED, shell[0, 0], (0.02, 0.21, 0.98, 0.46))
    k.port_ring(shell[3, 0], 0.5, 0.31, 75)
    k.hatch(shell[3, 0], (0.17, 0.53, 0.83, 0.86), IRON)
    k.radiator(shell[4, 0], (0.12, 0.12, 0.88, 0.91), 12)
    for s in (-1, 1):
        k.lamp(shell[0, 1 if s > 0 else 7], 0.51, 0.5, "Drive", 32, 12)
        k.group = "Passenger ports"
        for y in (-42, 31, 104, 177):
            k.box(BLACK, (s * 163, y, 69), (9, 59, 59), 0.03)
            k.box("Glass", (s * 168, y, 69), (5, 48, 48), 0.02)
            k.box("Drive", (s * 171, y, 84), (2, 36, 4))
        k.group = "Pressure doors"
        k.drum(BLACK, (s * 166, -193, 0), 91, 18, "x")
        k.ring(IRON, (s * 178, -193, 0), 87, 69, 15, "x")
        k.ring(GOLD, (s * 185, -193, 0), 79, 73, 7, "x")
        k.drum(SLATE, (s * 178, -193, 0), 65, 9, "x")
        k.box(BLACK, (s * 183, -193, 0), (4, 4, 128))
        for dy in (-26, 26):
            k.drum(BLACK, (s * 184, -193 + dy, 23), 14, 7, "x")
            k.drum("Glass", (s * 188, -193 + dy, 23), 11, 4, "x")
        k.blade(
            "Load spar",
            [(121, -186, 592, -61, 54), (295, 38, 594, -74, 43)],
            s,
            lambda j, i: RED if i == 0 else PLATE,
            71,
        )
        pod = k.body(
            "Lift nacelle",
            [
                (-66, 274, 38, -112, -27),
                (82, 268, 77, -139, 44),
                (371, 265, 81, -139, 64),
                (684, 242, 77, -111, 52),
            ],
            lambda j, i: DARK if i in (2, 6) else PLATE,
            s,
            65,
        )
        k.stripes(pod[0, 0], GOLD, 3)
        k.radiator(pod[1, 0], (0.11, 0.14, 0.89, 0.86), 11)
        k.bus(pod[2, 1], 0.12, 0.06, 0.71, 0.88)
        k.drive(s * 242, 816, -31, 69)
        k.group = "Shock shoes"
        for y in (-441, 373):
            x = (103 if y < 0 else 264) * s
            for dy in (-57, 57):
                k.beam(RUST, (x, y + dy, -102), (x, y + dy - 24, -226), 24, 31, 0.024)
            k.shell(
                SLATE,
                [
                    (y - 162, 14, -218, -205, x),
                    (y - 82, 27, -247, -213, x),
                    (y + 83, 25, -247, -214, x),
                ],
                0.035,
            )
    return k


STUDIES = {
    "shuttle_small": Study(
        shuttle,
        17105,
        (242, -31, 69),
        {
            IRON: (0.86, 0.91, 1.11),
            SLATE: (0.39, 0.42, 0.52),
            RUST: (0.7, 0.77, 0.87),
            GOLD: (1.07, 1.01, 0.94),
            RED: (0.8, 0.58, 0.75),
        },
        "ffce8a",
    ),
    "ripper_fighter": Study(
        ripper,
        17103,
        (0, -14, 103),
        {
            IRON: (0.55, 0.57, 0.62),
            SLATE: (0.28, 0.29, 0.33),
            RUST: (0.79, 0.59, 0.51),
            GOLD: (0.81, 0.67, 0.83),
            RED: (0.78, 0.64, 0.59),
        },
    ),
    "valiant_fighter": Study(
        valiant,
        17104,
        (173, -12, 69),
        {
            IRON: (0.33, 0.48, 0.69),
            SLATE: (1.07, 1.15, 1.26),
            RUST: (0.76, 0.86, 1.08),
            GOLD: (1.06, 1.15, 1.33),
            RED: (1.31, 1.21, 0.96),
        },
        "7ae2ff",
    ),
    "claw_fighter": Study(
        claw,
        17101,
        (63, -4, 52),
        {
            IRON: (0.89, 0.97, 1.08),
            SLATE: (0.36, 0.56, 0.64),
            RUST: (0.84, 0.9, 0.98),
            GOLD: (1.12, 1.36, 2.21),
            RED: (0.44, 1.61, 2.34),
        },
        "fff2a6",
    ),
    "manta_fighter": Study(
        manta,
        17102,
        (205, -3, 68),
        {
            IRON: (0.52, 0.46, 0.46),
            SLATE: (0.23, 0.24, 0.29),
            RUST: (0.73, 0.69, 0.63),
            GOLD: (0.91, 0.81, 1.15),
            RED: (0.71, 0.75, 0.95),
        },
    ),
}

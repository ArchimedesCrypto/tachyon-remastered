"""Original E09 capital and transport concepts. Bow points along negative Y."""

from dataclasses import dataclass
from math import cos, sin, tau
from typing import Callable

from . import capital
from .campaign import BLUE, DARK, GOLD, PALE, STEEL, Ship, lamp

OXIDE = capital.OXIDE
UNIT = 0.375  # 160 layout units span 60 m within the SHP1 reader's +/-32 range.
SIDES = (-1, 1)


@dataclass(frozen=True)
class Study:
    layout: Callable
    seed: int
    pitch: float
    engine_x: float
    engine_radius: float
    stripe: str
    lights: str

    @property
    def TILING(self):
        rates = {STEEL: 0.09, PALE: 0.11, self.stripe: 0.1, "Signal": 1 / (2 * self.engine_x)}
        return {name: rate / UNIT for name, rate in rates.items()}

    def dress(self, paints):
        capital.dress_hull(
            paints,
            self.seed,
            self.engine_x,
            0,
            self.engine_radius,
            2 * self.engine_x,
            bora=self.stripe == OXIDE,
        )
        lamp(paints, self.lights, 5)
        if self.stripe == BLUE:
            # Keep full albedo detail and fit the raw packet by reducing only
            # the four packed metallic/roughness maps before export.
            for name in (PALE, BLUE, STEEL, GOLD):
                shader = paints[name].node_tree.nodes["Principled BSDF"]
                split = shader.inputs["Roughness"].links[0].from_node
                image = split.inputs[0].links[0].from_node.image
                image.scale(512, 512)
                image.pack()
        windows = paints["Pearl"].node_tree.nodes["Principled BSDF"]
        windows.inputs["Emission"].default_value = (0.95, 0.72, 0.42, 1)
        windows.inputs["Emission Strength"].default_value = 2.4

    def build(self, fine):
        k = Ship(fine, self.seed, self.pitch)
        self.layout(k)
        k.group = "Drive bells"
        for s in SIDES:
            k.burner(s * self.engine_x, 80, 0, self.engine_radius)
        for body in k.bodies.values():
            body.points = [(x * UNIT, y * UNIT, z * UNIT) for x, y, z in body.points]
        return k


def bridge(k, x, y, z, w, coat):
    """Cantilevered bridge with a recessed observation strip and radar mast."""
    k.group = "Operations"
    k.armour(
        [
            (y, w, z - 3, z + 2, x),
            (y + 4, w * 1.24, z - 5, z + 4, x),
            (y + 13, w * 0.85, z - 6, z + 3, x),
        ],
        coat,
        deck=PALE,
    )
    k.box(DARK, (x, y - 0.26, z), (1.72 * w, 0.7, 2.6))
    k.box("Glass", (x, y - 0.67, z), (1.67 * w, 0.22, 2))
    k.box("Pearl", (x, y - 0.81, z), (1.55 * w, 0.12, 0.61))
    k.box(GOLD, (x, y - 0.5, z + 1.4), (1.73 * w, 1.22, 0.48))
    k.drum(STEEL, (x, y + 8, z + 4), 2.3, 1.8)
    k.drum(DARK, (x, y + 8, z + 8), 0.35, 7)
    k.box(PALE, (x, y + 8, z + 9), (6.3, 0.72, 1))
    k.drum("Drive", (x, y + 8, z + 11.6), 0.39, 0.75)
    if k.fine:
        for i in range(-7, 8):
            k.box(STEEL, (x + i * w * 0.11, y - 0.92, z), (0.22, 0.42, 2.35))
        for s in SIDES:
            k.beam(STEEL, (x + s * 2.4, y + 8, z + 4), (x, y + 8, z + 9), 0.36, 0.36)
            for i in range(9):
                k.box("Pearl", (x + s * w * (1.26 - 0.043 * i), y + 4 + i, z), (0.48, 0.55, 0.45))


def battery(k, x, y, z):
    k.group = "Twin cannons"
    k.drum(DARK, (x, y, z), 5.4, 1.7)
    k.drum(GOLD, (x, y, z + 0.92), 4.97, 0.44)
    k.shell(STEEL, [(y - 4, 3.6, z, z + 3.6, x), (y, 5, z, z + 5, x), (y + 5, 3, z, z + 4, x)])
    for s in SIDES:
        k.barrel(x + 1.6 * s, z + 2, y - 19, y - 3, 0.68)


def leviathan(k):
    k.group = "Keel"
    k.armour(
        [(-80, 9, -7, 5), (-68, 18, -12, 10), (-35, 19, -14, 12), (29, 16, -12, 12), (68, 12, -8, 7)],
        OXIDE,
        deck=STEEL,
        shoulder=PALE,
    )
    k.armour([(0, 6, 10, 13), (21, 13, 8, 24), (42, 11, 5, 23), (57, 6, 5, 11)], STEEL, side=OXIDE)
    bridge(k, 0, 19, 25, 10, OXIDE)
    battery(k, 0, -45, 11.7)
    battery(k, 0, -17, 12)
    for s in SIDES:
        k.group = "Flank armour"
        x = 20 * s
        k.armour(
            [(-59, 3, -4, 4, 17 * s), (-39, 9, -9, 8, x), (32, 10, -10, 8, x), (56, 7, -8, 7, x)],
            STEEL,
            side=OXIDE,
        )
        for i in range(5):
            y = -41 + 15 * i
            k.armour(
                [(y, 7, -9, 9, x), (y + 4, 10.7, -12, 14, x), (y + 13, 11, -11, 14, x)],
                OXIDE,
                deck=GOLD if i == 1 else STEEL,
            )
            k.box(DARK, (s * 31, y + 8, 0), (0.58, 9, 6))
            for h in (-1, 1):
                k.box("Drive", (s * 31.34, y + 8, h), (0.22, 6, 0.43))
            if k.fine:
                k.grille(x, y + 8, 14.25, 9, 6, 7)
                for j in range(6):
                    k.box(PALE, (s * 31.45, y + 4.3 + 1.5 * j, 0), (0.36, 0.46, 6.3))
        k.group = "Reactor housings"
        k.armour(
            [(30, 7, -8, 8, x), (49, 14, -13, 15, 16 * s), (71, 11, -11, 11, 16 * s)],
            OXIDE,
            deck=STEEL,
            shoulder=GOLD,
        )
        for z in (-3, 2):
            k.box(DARK, (8 * s, -69, z), (2, 24, 2.8))
            k.box("Drive", (8 * s, -81.1, z), (1.3, 0.3, 1.4))


def tycho(k):
    k.group = "Laboratory spine"
    k.armour(
        [
            (-80, 3, -3, 2),
            (-68, 9, -7, 6),
            (-52, 12, -8, 7),
            (-36, 6, -5, 5),
            (35, 6, -5, 5),
            (57, 14, -9, 10),
            (69, 13, -7, 7),
        ],
        PALE,
        shoulder=BLUE,
        side=STEEL,
    )
    bridge(k, 0, -55, 8, 7, BLUE)
    for s in SIDES:
        k.group = "Spectrometers"
        k.beam(STEEL, (s * 5, -45, 0), (s * 19, -38, 0), 5, 3)
        k.armour(
            [
                (-63, 1.8, -2, 2, s * 19),
                (-54, 4, -4, 4, s * 19),
                (-34, 4, -4, 4, s * 19),
                (-30, 2, -2, 2, s * 19),
            ],
            BLUE,
            deck=PALE,
        )
        k.drum(GOLD, (s * 19, -64, 0), 1.8, 3, "y")
        k.drum("Drive", (s * 19, -65.6, 0), 1.24, 0.42, "y")
        k.group = "Propulsion"
        k.armour(
            [(30, 3, -3, 3, s * 7), (49, 9, -9, 8, s * 13), (71, 9, -9, 9, s * 14)],
            BLUE,
            deck=PALE,
            shoulder=STEEL,
        )
    # Paired centrifuges with spokes offset by half a sector.
    for n, y in enumerate((-11, 15)):
        k.group = f"Habitat {n + 1}"
        k.ring(STEEL, (0, y, 0), 30, 25, 8, "y", count=96)
        for d in SIDES:
            k.ring(BLUE, (0, y + d * 4, 0), 30.6, 24.6, 1, "y", count=96)
            k.ring("Drive", (0, y + d * 4.55, 0), 28, 27.6, 0.17, "y", count=96)
        for i in range(24):
            a = (i + 3 * n) * tau / 24
            u, v = cos(a), sin(a)
            if i % 6 == 0:
                k.beam(STEEL, (4 * u, y, 4 * v), (27 * u, y, 27 * v), 4, 4)
                k.beam(GOLD, (7 * u, y - 2, 7 * v), (25 * u, y - 2, 25 * v), 1, 1)
            if k.fine or i % 3 == 0:
                k.loft(
                    GOLD if i % 6 == 0 else PALE,
                    [
                        [
                            (r * cos(a + t), y + b, r * sin(a + t))
                            for r, b in ((29, -4.2), (31, -4.2), (32, -3), (32, 3), (31, 4.2), (29, 4.2))
                        ]
                        for t in (-0.122, 0.122)
                    ],
                )
            if k.fine:
                for j in range(5):
                    t = a + (j - 2) * 0.04
                    k.box("Pearl", (26 * cos(t), y - 4.52, 26 * sin(t)), (0.48, 0.3, 0.48))
        k.drum(BLUE, (0, y, 0), 8.5, 11, "y", count=48)
        k.ring(GOLD, (0, y - 5, 0), 8.7, 8, 1, "y", count=48)


def zeus(k):
    k.group = "Hangar keel"
    k.shell(BLUE, [(-74, 6, -3, 0), (-68, 10, -4, 3), (-42, 12, -6, 2)])
    k.armour(
        [(-80, 4, -4, -1), (-48, 14, -10, 0), (7, 19, -12, 1), (54, 24, -10, 3), (69, 17, -6, 2)],
        STEEL,
        shoulder=BLUE,
        deck=PALE,
    )
    for s in SIDES:
        x = 23 * s
        k.group = "Outer sponsons"
        k.armour(
            [
                (-75, 2, -3, 1, 15 * s),
                (-49, 9, -7, 7, 19 * s),
                (-18, 13, -9, 9, x),
                (38, 15, -10, 10, x),
                (71, 10, -9, 8, x),
            ],
            PALE,
            shoulder=BLUE,
            side=STEEL,
        )
        k.armour(
            [(-25, 3, -2, 2, 34 * s), (16, 6, -6, 6, 36 * s), (49, 3, -3, 3, 34 * s)],
            BLUE,
            shoulder=PALE,
        )
        for j in range(3):
            y = -6 + 13 * j
            k.box(DARK, (s * 35, y, 0), (6, 9, 6))
            k.box(GOLD, (s * 35, y, 3), (6, 9, 0.42))
            if k.fine:
                for i in range(6):
                    k.box("Pearl", (s * 38, y - 4 + i * 1.5, 0), (0.44, 0.65, 0.33))
        k.group = "Flight deck"
        k.box(DARK, (s * 5, -3, 1.5), (10, 130, 3.8))
        k.box(STEEL, (s * 5, -3, 3.42), (9.85, 130, 0.25))
        for dx in (1, 9):
            k.box("Drive", (s * dx, -3, 3.6), (0.24, 129, 0.17))
        for i in range(16):
            y = -64 + 8 * i
            k.box(PALE, (s * 5, y, 3.6), (0.45, 4.7, 0.22))
            if k.fine:
                k.box(DARK, (s * 5, y - 3, 3.57), (8, 0.18, 0.11))
                for dx in (2, 8):
                    k.box(GOLD, (s * dx, y, 3.6), (0.59, 1.6, 0.16))
        for i in range(3):
            k.beam(
                GOLD,
                (s * 13, -43 + i * 5, 7.7 + i * 0.32),
                (s * 24, -37 + i * 5, 8.1 + i * 0.32),
                2.1,
                0.54,
            )
    k.group = "Recovery arch"
    k.armour([(36, 17, 8, 11), (43, 19, 8, 14), (55, 17, 7, 11)], BLUE, deck=PALE)
    k.box(DARK, (0, 48, 6), (22, 2, 6))
    k.box("Drive", (0, 35.9, 9), (19, 0.33, 0.55))
    k.armour([(7, 4, 8, 10, 18), (23, 9, 8, 17, 18), (37, 6, 8, 13, 18)], BLUE, deck=STEEL)
    bridge(k, 18, 18, 16, 7, PALE)


def deliverance(k):
    k.group = "Sanctuary"
    k.armour(
        [
            (-80, 5, -10, 4),
            (-67, 11, -15, 10),
            (-42, 14, -16, 16),
            (-10, 12, -12, 15),
            (40, 8, -10, 9),
            (67, 6, -5, 6),
        ],
        PALE,
        shoulder=OXIDE,
        side=STEEL,
    )
    bridge(k, 0, -49, 17, 9, OXIDE)
    for s in SIDES:
        k.group = "Bow galleries"
        k.armour(
            [
                (-77, 2, -6, 2, s * 7),
                (-52, 6, -9, 10, s * 13),
                (-25, 5, -7, 8, s * 16),
                (9, 3, -6, 5, s * 13),
            ],
            OXIDE,
            deck=GOLD,
        )
        for j in range(2):
            a, b = (s * 19, -51, j * 2), (s * 21, -25, j * 2)
            k.beam(DARK, a, b, 1, 1.7)
            k.beam("Pearl", (s * 19.5, -51, j * 2), (s * 21.5, -25, j * 2), 0.3, 0.53)
        if k.fine:
            for j in range(16):
                k.box(STEEL, (s * (19.65 + j * 0.13), -50 + j * 1.6, 1), (0.5, 0.54, 4))
        k.group = "Flying buttresses"
        for z in (-1, 1):
            k.beam(OXIDE, (s * 5, -5, z * 10), (s * 27, 29, z * 5), 6, 7)
            k.beam(GOLD, (s * 6, -5, z * 13.5), (s * 27, 29, z * 8.5), 2, 1)
            k.beam(STEEL, (s * 5, 58, z * 3), (s * 24, 39, z * 4), 7, 5)
        k.group = "Outrigger"
        x = s * 25
        k.armour(
            [(-8, 1.8, -4, 5, x), (18, 6, -7, 8, x), (46, 10, -10, 11, x), (71, 9, -9, 9, x)],
            OXIDE,
            shoulder=PALE,
            deck=STEEL,
        )
        k.drum("Drive", (x, -8.3, 0), 1.35, 0.7, "y")
        for z in SIDES:
            k.group = "Vaned radiators"
            k.armour(
                [
                    (17, 1, z * 6 - 1, z * 6 + 1, x),
                    (43, 3, min(z * 6, z * 23), max(z * 6, z * 23), x),
                    (59, 2, min(z * 6, z * 30), max(z * 6, z * 30), x),
                    (66, 1, min(z * 6, z * 30), max(z * 6, z * 30), x),
                ],
                PALE,
                side=GOLD,
                cut=0.13,
            )
            k.beam(OXIDE, (x, 43, z * 23), (x, 59, z * 30), 2.2, 1)
            if k.fine:
                for j in range(7):
                    k.beam(
                        STEEL,
                        (x + s * 2.8, 47 + j * 2, z * 11),
                        (x + s * 2.5, 51 + j * 2, z * 21),
                        0.9,
                        0.85,
                    )
        k.group = "Aft docking banks"
        for j in range(5):
            y = 8 + j * 8
            k.drum(STEEL, (s * 9, y, 0), 3.6, 19, count=20)
            k.drum(GOLD, (s * 9, y, 9.5), 3.7, 1, count=20)
            k.drum(DARK, (s * 9, y, 10), 2.7, 1, count=20)
            k.drum("Drive", (s * 9, y, 10.5), 1.5, 0.4, count=20)


def armon(k):
    k.group = "Freight truss"
    k.armour(
        [
            (-80, 4, -4, 2),
            (-62, 10, -9, 6),
            (-37, 9, -7, 7),
            (42, 7, -7, 7),
            (59, 17, -10, 9),
            (70, 16, -9, 7),
        ],
        STEEL,
        deck=OXIDE,
        shoulder=GOLD,
    )
    k.armour(
        [(-69, 3, -5, 3, -9), (-55, 10, -8, 8, -12), (-39, 10, -7, 7, -12), (-30, 5, -5, 4, -9)],
        OXIDE,
        deck=PALE,
    )
    bridge(k, -12, -56, 9, 7, GOLD)
    k.group = "Salvage boom"
    k.beam(STEEL, (6, -48, 0), (23, -55, 0), 5, 5)
    k.drum(GOLD, (22, -58, 0), 4, 16, "y")
    for z in SIDES:
        k.beam(OXIDE, (22, -63, 0), (22, -72, 6 * z), 2.7, 2.7)
        k.beam(STEEL, (22, -72, 6 * z), (22, -79, 3 * z), 2, 2)
    for s in SIDES:
        k.group = "Tow motors"
        k.armour(
            [(33, 4, -4, 4, s * 14), (52, 12, -11, 11, s * 17), (71, 10, -9, 9, s * 17)],
            OXIDE,
            deck=STEEL,
            shoulder=PALE,
        )
        for j in range(3):
            k.box(GOLD, (s * 17, 54 + j * 3, 10.9 - j * 0.31), (13, 1.6, 0.6))
        k.group = "Loading rails"
        for z in SIDES:
            k.beam(STEEL, (s * 10, -32, z * 8), (s * 10, 50, z * 8), 3, 3)
        for i in range(4):
            k.group = f"Container {s:+d} / {i + 1}"
            y = -23 + 19 * i
            x = s * (20 if i != 2 else 22)
            color = (GOLD, OXIDE, PALE, STEEL)[(i + s + 1) % 4]
            k.armour([(y + dy, 11, -11, 12, x) for dy in (-8.5, 8.5)], color, shoulder=STEEL, cut=0.17)
            for d in SIDES:
                k.shell(
                    DARK, [(y + d * 7 + a, 11.45, -11.45, 12.45, x) for a in (-0.7, 0.7)], chamfer=0.17
                )
                k.box(STEEL, (x, y + d * 7, 12.65), (19, 1.6, 0.62))
                k.box("Drive", (x + s * 11.58, y + d * 7, 5), (0.35, 0.54, 2.5))
            k.box(DARK, (x, y, 12.15), (10, 10, 0.44))
            k.digits(f"{i + 1:02}", (x, y, 12.4), 5.7, PALE)
            if k.fine:
                for j in range(8):
                    k.box(color, (x + s * 11.31, y - 5.25 + j * 1.5, 0), (0.7, 0.78, 13.7))
                for d in SIDES:
                    k.grille(x + d * 7, y, 12.31, 3, 9, 9)


STUDIES = {
    "bora_leviathan": Study(leviathan, 1701, 6.2, 16, 8, OXIDE, "64ff96"),
    "tycho_brahe": Study(tycho, 1702, 3.4, 14, 6.4, BLUE, "55ddff"),
    "zeus_carrier": Study(zeus, 1703, 5.6, 23, 7, BLUE, "58bfff"),
    "deliverance": Study(deliverance, 1704, 5.2, 25, 7, OXIDE, "89ffcb"),
    "armon_patroli": Study(armon, 1705, 5, 17, 7, OXIDE, "ff5837"),
}

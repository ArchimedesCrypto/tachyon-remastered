"""Native-frame, standalone kit. Run python -m tools.studio.cap_subsystems build [ids].

No assembly transform is baked into a study. The measured limits are design
dimensions, never a post-export fit. CAD coordinates are Blender X, -Z, Y.
"""

from math import sin, cos, tau
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools.studio import library, sat2_spy_probe  # noqa: E402
from tools.studio.parts import Kit, axis_point  # noqa: E402


def module(stem, instances, bounds, *sockets):
    return dict(
        reference=stem + ".PAK",
        instances=instances,
        blender_units_per_game_unit=1,
        origin_preserved=True,
        bounds=tuple(n / 65536 for n in bounds),
        sockets=[(0, y / 65536, z / 65536) for y, z in sockets],
    )


RACE = (-197324, -113902, -191068, 201812)
PINS = ((-114056, 1), (-22990, 1))
STUDIES = {
    "cap_turret_single": module("FRGTRT", 239, (*RACE, 70529, 636766), *PINS),
    "cap_turret_double": module("FRGTRTD", 91, (*RACE, 55715, 396735), *PINS),
    **{
        "cap_beam_" + suffix.lower(): module(
            "FRGTRTB" + suffix, count, (*RACE, 67649, 374083), *PINS
        )
        for suffix, count in zip("ACD", (4, 8, 12))
    },
    "cap_weapon_gen": module(
        "WGENTR", 16, (-251712, -52700, -378342, 257202, 56416, 404930), (-52239, 0)
    ),
    "cap_shield_gen": module(
        "SGENTR", 23, (-407464, -77592, -177450, 401384, 117942, 181016), (-76290, 0)
    ),
    "cap_power_gen": module(
        "GENRTR", 48, (-392542, -69570, -366696, 407654, 125606, 374280), (-70302, 0)
    ),
    "cap_tycho_tower": module(
        "FRIGTWR", 3, (-497906, -639876, -83960, 472776, 808108, 76578), (-637373, 0)
    ),
}
ALL = {**STUDIES, **sat2_spy_probe.STUDIES}

FRAME, EDGE, DARK, ARMOR, WHITE = "Gunmetal", "Nickel", "Recess", "Slate", "Porcelain"
AMBER, CYAN, POWER, LAMP, OPTIC = "Capacitor", "Field", "Reactor", "Telemetry", "Optic"
PALETTE = {
    FRAME: ("3e4955", 0.60, 0.53),
    EDGE: ("a9b8c3", 0.64, 0.42),
    DARK: ("101922", 0.42, 0.60),
    ARMOR: ("65788c", 0.55, 0.48),
    WHITE: ("e8efee", 0.34, 0.48),
    AMBER: ("f1a332", 0.32, 0.46),
    CYAN: ("48c1e7", 0.30, 0.42),
    POWER: ("e56335", 0.43, 0.49),
    LAMP: ("ffad39", 0.25, 0.44),
    OPTIC: ("5deaff", 0.25, 0.42),
}


class Hardware(Kit):
    def __init__(self, fine, bounds):
        super().__init__(fine)
        self.left, self.low, a, self.right, self.high, b = bounds
        self.front, self.back = -b, -a
        self.cx = (self.left + self.right) / 2
        self.cy = (self.front + self.back) / 2

    def lathe(
        self, finish, center, axis, profile, count=32, bevel=0, loop=True, squash=1
    ):
        # Keep cardinal edges on both levels, even on a thin muzzle.
        n = count if self.fine else (16 if count >= 40 else 12 if count >= 28 else 8)
        self.loft(
            finish,
            [
                [
                    axis_point(
                        center,
                        axis,
                        r * cos(tau * i / n),
                        r * sin(tau * i / n) * squash,
                        d,
                    )
                    for i in range(n)
                ]
                for d, r in profile
            ],
            bevel,
            loop,
        )

    def pan(self, finish, x, y, w, d, cut, lo, hi, bevel=0, taper=1):
        a, b = w / 2, d / 2
        outline = [
            (-a + cut, -b),
            (a - cut, -b),
            (a, -b + cut),
            (a, b - cut),
            (a - cut, b),
            (-a + cut, b),
            (-a, b - cut),
            (-a, -b + cut),
        ]
        self.loft(
            finish,
            [
                [(x + s * u, y + s * v, z) for u, v in outline]
                for z, s in [(lo, 1), (hi, taper)]
            ],
            bevel,
        )

    def vents(self, x, y, z, n, w, pitch):
        self.box(DARK, (x, y, z), (w, n * pitch, 0.045), 0.009)
        if self.fine:
            for i in range(n):
                self.box(
                    ARMOR,
                    (x, y + pitch * (i - (n - 1) / 2), z + 0.033),
                    (w * 0.89, pitch * 0.44, 0.047),
                    0.009,
                )

    def skirt(self, finish, rows):
        # Open underneath where the flange beds against the parent hull.
        n = len(rows[0])
        faces = [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        faces.append(tuple(range(n, 2 * n)))
        self.raw(finish, rows[0] + rows[1], faces)

    def race(self, double, beam):
        self.group = "Azimuth bearing"
        r = (self.right - self.left) / 2
        self.skirt(
            FRAME,
            [
                [
                    (self.cx + u, 0.002 + v, h)
                    for u, v in [
                        (-a + c, -b),
                        (a - c, -b),
                        (a, -b + c),
                        (a, b - c),
                        (a - c, b),
                        (-a + c, b),
                        (-a, b - c),
                        (-a, -b + c),
                    ]
                ]
                for a, b, c, h in [
                    (r, self.back - 0.002, 0.34, self.low),
                    (2.72, 2.59, 0.38, -1.03),
                ]
            ],
        )
        self.drum(DARK, (0, 0, -0.93), 2.56, 0.13, count=40)
        self.ring(EDGE, (0, 0, -1.005), 2.685, 2.55, 0.13, count=40)
        if beam and not self.fine:
            for i in range(4):
                a = tau * i / 4
                self.drum(
                    DARK,
                    (2.615 * cos(a), 2.615 * sin(a), -0.934),
                    0.061,
                    0.024,
                    count=8,
                )
        if self.fine:
            for i in range(16):
                a = tau * i / 16
                self.drum(
                    DARK,
                    (2.615 * cos(a), 2.615 * sin(a), -0.934),
                    0.042,
                    0.024,
                    count=8,
                )
                distance = min(
                    2.86 / max(abs(cos(a)), 0.01),
                    2.72 / max(abs(sin(a)), 0.01),
                    5.23 / (abs(cos(a)) + abs(sin(a))),
                )
                self.box(
                    ARMOR,
                    (self.cx + distance * cos(a), distance * sin(a), -1.32),
                    (0.20, 0.42, 0.15),
                    0.025,
                    a,
                )
        self.group = "Trunnion"
        r = 1.79 if double else 2.51
        cap = 0.607 if beam else self.high - 0.16
        self.lathe(
            FRAME,
            (0, -0.26 if double else 0, 0),
            "z",
            [
                (-0.93, r),
                (-0.58, r * 0.98),
                (cap - 0.15, r * (0.68 if beam else 0.76)),
                (cap, r * 0.65),
            ],
            40,
            0,
            False,
            1.13 if double else 1,
        )
        self.drum(DARK, (0, 0, cap + 0.015), r * 0.59, 0.065, count=32)
        self.lathe(
            ARMOR,
            (0, 0, 0),
            "z",
            [
                (cap + 0.035, r * 0.55),
                (self.high - 0.036, r * (0.26 if beam else 0.48)),
            ],
            32,
            0,
            False,
        )
        self.ring(EDGE, (0, 0, cap + 0.075), r * 0.585, r * 0.54, 0.072, count=24)
        self.vents(
            0,
            0,
            self.high - (0.0565 if self.fine else 0.0225),
            5,
            r * (0.39 if beam else 0.58),
            0.132,
        )
        for side in (-1, 1):
            x = side * r * (0.625 if beam else 0.68)
            self.shell(
                ARMOR,
                [
                    (
                        -r * (0.55 if beam else 0.82),
                        0.24,
                        -0.76,
                        -0.12 if beam else 0.08,
                        x,
                    ),
                    (
                        -r * 0.36,
                        0.24 if beam else 0.34,
                        0.17 if beam else -0.84,
                        cap + 0.04,
                        x,
                    ),
                    (
                        0.57,
                        0.24 if beam else 0.34,
                        0.16 if beam else -0.77,
                        cap + 0.04,
                        x,
                    ),
                    (r * 0.68, 0.24, -0.74, 0.03, x),
                ],
                0.052,
            )
            self.box(EDGE, (x, -0.26, cap + 0.05), (0.31, 1.04, 0.062), 0.02)
            self.box(LAMP, (x, -0.61, cap + 0.087), (0.2, 0.18, 0.026))
            if self.fine:
                for y in (0.03, 0.22):
                    self.box(DARK, (x, y, cap + 0.085), (0.32, 0.063, 0.016))
                for j in range(5):
                    self.box(
                        DARK,
                        (x, -0.11 + j * 0.111, cap + 0.043),
                        (0.39, 0.057, 0.022),
                        0.005,
                    )
        if not beam:
            self.recoil(double)
        else:
            self.emitter(beam)

    def recoil(self, double):
        self.group = "Recoil sled"
        h = -0.43
        for x in (-0.59, 0.59) if double else (0,):
            self.shell(
                DARK,
                [
                    (-3.86, 0.34, -0.735, -0.115, x),
                    (-3.39, 0.45, -0.79, -0.04, x),
                    (-1.26, 0.49, -0.81, 0.28, x),
                ],
                0.045,
            )
            for side in (-1, 1):
                self.box(
                    EDGE, (x + side * 0.31, -2.91, -0.116), (0.122, 1.86, 0.155), 0.025
                )
            self.box(ARMOR, (x, -2.69, -0.046), (0.38, 1.86, 0.26), 0.047)
            r = 0.19 if double else 0.235
            self.drum(
                FRAME,
                (x, (self.front - 3.45) / 2, h),
                r,
                -self.front - 3.45,
                "y",
                count=24,
            )
            for y, w in [(-3.86, 0.37), (self.front + 0.34, 0.62)]:
                self.drum(ARMOR, (x, y, h), r * 1.27, w, "y", 0.018, 16)
            self.ring(
                EDGE, (x, self.front + 0.07, h), r * 1.29, r * 0.76, 0.14, "y", count=24
            )
            self.drum(DARK, (x, self.front + 0.021, h), r * 0.78, 0.026, "y", count=24)
            if self.fine:
                for i in range(5):
                    self.drum(
                        EDGE if i == 0 else ARMOR,
                        (x, -4.13 - i * 0.125, h),
                        r * 1.16,
                        0.068,
                        "y",
                        0,
                        12,
                    )
                for i in range(6):
                    self.box(
                        DARK, (x, -3.41 + i * 0.178, 0.084), (0.27, 0.074, 0.023), 0.006
                    )
                for y in (self.front + 0.54, self.front + 0.65):
                    self.drum(DARK, (x, y, h), r * 1.3, 0.054, "y", count=24)

    def emitter(self, variant):
        self.group = "Split focus yoke"
        h = -0.075
        self.drum(DARK, (0, -3.466, h), 0.413, 3.878, "y", count=24)
        for s in (-1, 1):
            x = s * 0.443
            self.shell(
                ARMOR,
                [
                    (-5.32, 0.095, -0.42, 0.24, x),
                    (-4.86, 0.16, -0.47, 0.285, x),
                    (-3.81, 0.132, -0.42, 0.343, x),
                    (-2.23, 0.176, -0.47, 0.23, x),
                    (-1.98, 0.22, -0.55, 0.34, x),
                ],
                0.036,
            )
            self.box(EDGE, (x, -3.77, 0.345), (0.16, 0.73, 0.064), 0.018)
            if variant == "d":
                for j in range(6):
                    self.box(
                        POWER if j in (0, 5) else EDGE,
                        (s * 0.607, -4.92 + j * 0.257, -0.094),
                        (0.21, 0.136, 0.42),
                        0.021,
                    )
            if self.fine:
                for j in range(4):
                    self.box(DARK, (x, -4.08 + j * 0.17, 0.38), (0.136, 0.095, 0.016))
        self.group = "Lens cartridge"
        self.drum(FRAME, (0, -5.02, h), 0.568, 0.88, "y", 0.032, 32)
        self.ring(EDGE, (0, self.front + 0.173, h), 0.602, 0.469, 0.346, "y", 0.018, 32)
        self.drum(DARK, (0, -5.485, h), 0.491, 0.105, "y", count=24)
        self.ring(CYAN, (0, -5.553, h), 0.406, 0.297, 0.048, "y", count=24)
        self.drum(OPTIC, (0, -5.564, h), 0.218, 0.084, "y", 0.022, 24)
        if self.fine:
            for y in (-5.31, -5.18, -5.05):
                self.ring(DARK, (0, y, h), 0.591, 0.55, 0.062, "y", count=24)
            for y in (-3.78, -3.38, -2.98):
                self.drum(CYAN, (0, y, h), 0.437, 0.105, "y", 0.016, 16)
        if variant == "c":
            for s in (-1, 1):
                self.shell(
                    WHITE,
                    [
                        (self.front, 0.44, h + s * 0.54 - 0.076, h + s * 0.54 + 0.076),
                        (-5.15, 0.526, h + s * 0.536 - 0.104, h + s * 0.536 + 0.104),
                        (-4.24, 0.465, h + s * 0.467 - 0.09, h + s * 0.467 + 0.09),
                    ],
                    0.027,
                )
        if variant == "a":
            self.ring(CYAN, (0, -4.72, h), 0.62, 0.52, 0.17, "y", 0.02, 24)

    def open_base(self):
        for body in self.bodies.values():
            body.faces[:] = [
                face
                for face in body.faces
                if max(body.points[i][2] for i in face) > self.low + 0.001
            ]

    def weapon(self):
        self.group = "Bus and isolators"
        x, y = self.cx, self.cy
        self.pan(FRAME, x, y, 2.48, 10.19, 0.46, -0.68, -0.1, 0.06)
        self.pan(DARK, x, y, 1.62, 9.9, 0.35, -0.16, 0.11, 0.04)
        self.pan(ARMOR, x, y + 2.98, 1.18, 4.09, 0.32, 0.06, 0.48, 0.05, 0.78)
        self.vents(x, y + 2.8, 0.48, 9, 0.68, 0.25)
        for s in (-1, 1):
            self.group = "Capacitor bank " + str(s)

            def row(w):
                return [
                    (x + s * u, y + w, h)
                    for u, h in [
                        (0.91, -0.77),
                        (0.91, 0.05),
                        (1.35, -0.12),
                        (1.35, -0.77),
                    ]
                ]

            self.loft(FRAME, [row(-(self.back - y)), row((self.back - y))], 0.025)
            # Inclined outboard armor with a shallow step at each end.
            self.loft(
                FRAME,
                [
                    [
                        (x + s * u, y + v, h)
                        for u, h in [
                            (1, self.low),
                            (1, top),
                            (edge, lip),
                            (edge, self.low),
                        ]
                    ]
                    for v, edge, top, lip in [
                        (-(self.back - y), 2.68, 0.07, -0.61),
                        (-2, (self.right - x), 0.83, -0.71),
                        (2, (self.right - x), 0.83, -0.71),
                        ((self.back - y), 2.68, 0.07, -0.61),
                    ]
                ],
            )
            for i in range(6):
                v = y + (i - 2.5) * 1.65
                top = self.high - 0.075 * max(0, abs(v - y) - 2) ** 2
                outer = 3.14 - 0.25 * max(0, abs(v - y) - 1.6)
                self.loft(
                    AMBER,
                    [
                        [
                            (x + s * u, v + d, h)
                            for u, h in [
                                (0.95, -0.52),
                                (0.95, top),
                                (1.33, top),
                                (outer, top - (outer - 1.33) * 0.56),
                                (outer, -0.59),
                            ]
                        ]
                        for d in (-0.74, 0.74)
                    ],
                    0.05,
                )
                self.box(
                    EDGE,
                    (x + s * 1.13, v - 0.46, top - 0.0305),
                    (0.29, 0.194, 0.061),
                    0.009,
                )
                if self.fine:
                    for j in range(4):
                        self.box(
                            DARK,
                            (x + s * 0.948, v - 0.33 + j * 0.226, top - 0.245),
                            (0.038, 0.119, 0.31),
                            0.012,
                        )
                    self.box(
                        ARMOR,
                        (x + s * 1.16, v + 0.57, top - 0.029),
                        (0.31, 0.15, 0.058),
                        0.01,
                    )
            self.box(LAMP, (x + s * 0.49, y - 2.43, 0.126), (0.154, 3.58, 0.058), 0.019)
            self.box(EDGE, (x + s * 0.66, y - 2.43, 0.11), (0.096, 4.07, 0.12), 0.018)

        self.open_base()

    def shield(self):
        self.group = "Laminated plinth"
        x, y = self.cx, self.cy
        self.loft(
            FRAME,
            [
                [
                    (x + u, y + v, z)
                    for u, z in [
                        (self.left - x, self.low),
                        (-2.69, 1.21),
                        (2.69, 1.21),
                        (self.right - x, self.low),
                    ]
                ]
                for v in (-2, 2)
            ],
        )
        self.pan(ARMOR, x, y, 5.45, 3.94, 0.35, 1.12, 1.34, 0.037)
        self.drum(DARK, (x, y, 1.35), 1.57, 0.15, count=40)
        self.ring(CYAN, (x, y, 1.47), 1.41, 1.12, 0.144, count=40, bevel=0.023)
        self.ring(EDGE, (x, y, 1.46), 0.95, 0.74, 0.13, count=32, bevel=0.018)
        self.drum(FRAME, (x, y, 1.449), 0.68, 0.13, count=24)
        self.drum(OPTIC, (x, y, 1.53), 0.39, 0.06, count=24, bevel=0.015)
        for s in (-1, 1):
            self.group = "Projector arch " + str(s)
            a = x + s * 2.748
            for side in (-1, 1):
                self.pan(
                    DARK, a, y + side * 2.21, 0.87, 0.98, 0.17, -0.68, 0.4, 0.044, 0.82
                )
                self.box(
                    EDGE,
                    (a, y + side * (self.back - y - 0.1535), -0.33),
                    (0.65, 0.307, 0.54),
                    0.042,
                )
            for mat, w, offset in [(DARK, 0.85, -0.235), (CYAN, 0.59, 0)]:
                self.loft(
                    mat,
                    [
                        [
                            (a + u, y + v, h + offset + z)
                            for u, z in [
                                (-w / 2, -0.325),
                                (w / 2, -0.325),
                                (w / 2, 0),
                                (-w / 2, 0),
                            ]
                        ]
                        for v, h in [
                            (-2.563, 0.26),
                            (-2.36, 1.44),
                            (-1.78, self.high),
                            (1.78, self.high),
                            (2.36, 1.44),
                            (2.563, 0.26),
                        ]
                    ],
                    0.036,
                )
            self.box(EDGE, (a, y, self.high - 0.045), (0.839, 0.53, 0.089), 0.02)
            self.box(OPTIC, (a, y, self.high - 0.013), (0.52, 0.098, 0.026))
            for side in (-1, 1):
                self.box(
                    ARMOR,
                    (x + s * 4.72, y + side * 1.42, -0.347),
                    (1.06, 0.63, 0.58),
                    0.07,
                )
            if self.fine:
                for j in range(9):
                    self.beam(
                        ARMOR,
                        (x + s * 3.66, y - 1 + j * 0.25, 0.577),
                        (x + s * 5.84, y - 1 + j * 0.25, -0.921),
                        0.145,
                        0.115,
                        0.02,
                    )
                for j in range(8):
                    theta = tau * j / 8
                    self.drum(
                        EDGE,
                        (x + s * 1.48 * cos(theta), y + 1.48 * sin(theta), 1.439),
                        0.05,
                        0.059,
                        count=8,
                    )

        self.open_base()

    def power(self):
        self.group = "Octagonal containment"
        x, y = self.cx, self.cy
        w = self.right - self.left
        self.pan(FRAME, x, y, w, 7.24, 0.54, self.low, -0.84)
        self.bodies[self.group, FRAME, 0].faces.pop(
            1
        )  # leave the flange open to the sloped housing
        self.skirt(
            FRAME,
            [
                [
                    (x + u, y + v, z)
                    for u, v in [(-w / 2, -b), (w / 2, -b), (w / 2, b), (-w / 2, b)]
                ]
                for b, z in [(3.61, -0.91), (1.27, 1.72)]
            ],
        )
        for s in (-1, 1):
            self.shell(
                ARMOR,
                [
                    (y + s * (self.back - y), 1.41, self.low, -0.89, x),
                    (y + s * 3.49, 3.65, self.low, 0.06, x),
                    (y + s * 2.36, 1.56, 0.22, 0.68, x),
                ],
            )
            self.box(EDGE, (x, y + s * 4.68, -0.48), (2.32, 0.23, 0.123), 0.025)
            for i in range(3):
                self.box(
                    POWER,
                    (x + (i - 1) * 0.54, y + s * 4.07, -0.18),
                    (0.32, 0.42, 0.175),
                    0.032,
                )
        for i in (-1, 0, 1):
            self.group = "Reactor " + str(i + 2)
            a = x + 3.96 * i
            self.drum(DARK, (a, y, 1.50), 1.94, 0.46, count=40)
            self.drum(POWER, (a, y, 1.475), 1.807, 0.754, count=40, bevel=0.056)
            self.ring(EDGE, (a, y, 1.85), 1.382, 1.265, 0.117, count=32, bevel=0.018)
            self.drum(DARK, (a, y, 1.844), 1.248, 0.098, count=32)
            self.vents(a, y, self.high - 0.0565, 8, 1.86, 0.194)
            self.box(POWER, (a, y, self.high - 0.04), (0.24, 2.46, 0.08), 0.018)
            if self.fine:
                for j in range(16):
                    t = tau * j / 16
                    self.box(
                        DARK,
                        (a + 1.805 * cos(t), y + 1.805 * sin(t), 1.52),
                        (0.057, 0.185, 0.395),
                        0,
                        t,
                    )
                    self.drum(
                        FRAME,
                        (a + 1.322 * cos(t), y + 1.322 * sin(t), 1.909),
                        0.042,
                        0.015,
                        count=8,
                    )

        self.open_base()

    def tower(self):
        self.group = "Command spine"
        x, y = self.cx, self.cy
        self.drum(
            FRAME, (x, y, (self.low - 4.74) / 2), 1.154, -4.74 - self.low, count=40
        )
        self.pan(ARMOR, x, y, 2.46, self.back - self.front, 0.65, -5.23, -4.36)
        self.pan(FRAME, x, y, 2.1, 2.02, 0.47, -4.46, 2.36, 0.077, 0.33)
        self.pan(DARK, x, y, 1.16, 0.89, 0.2, 1.96, 5.97, 0.035, 0.62)
        self.pan(WHITE, x, y, 0.51, 0.46, 0.102, 5.58, self.high, 0, 0.29)
        for z, r in [
            (-8.81, 1.18),
            (-5.82, 1.19),
            (-3.47, 1.03),
            (-1.67, 0.88),
            (0.1, 0.72),
            (1.69, 0.57),
            (5.48, 0.46),
        ]:
            self.drum(EDGE, (x, y, z), r, 0.23, bevel=0.032, count=24)
        for side in (-1, 1):
            self.group = "Sensor fork " + str(side)
            self.loft(
                ARMOR,
                [
                    [
                        (x + side * u, y + v, z)
                        for v, z in [(-b, low), (b, low), (b, h), (-b, h)]
                    ]
                    for u, b, low, h in [
                        (0.68, 0.836, -4.78, -2.67),
                        (4.76, 0.135, -3.18, -2.53),
                    ]
                ],
                0.047,
            )
            self.box(DARK, (x + side * 3.64, y, 3.82), (7.1, 0.34, 0.57), 0.047)
            self.box(EDGE, (x + side * 3.64, y, 4.08), (7.1, 0.387, 0.18), 0.03)
            a = x + side * ((self.right - self.left) / 2 - 0.245)
            end = 6.23 if side < 0 else 7.13
            self.box(
                WHITE,
                (a, y, 2.38 if side > 0 else 2.76),
                (0.216, 0.245, 2.52 if side > 0 else 1.54),
                0.03,
            )
            self.box(ARMOR, (a, y, 3.83), (0.49, 0.61, 1.53), 0.067)
            for d in (-1, 1):
                self.box(
                    WHITE,
                    (a + d * 0.158, y, (3.97 + end) / 2),
                    (0.173, 0.32, end - 3.97),
                    0.032,
                )
            self.box(LAMP, (a, y - 0.312, 3.92), (0.32, 0.056, 0.39))
            if self.fine:
                for i in range(8):
                    self.box(
                        ARMOR,
                        (x + side * (1 + i * 0.73), y, 3.78),
                        (0.37, 0.43, 0.46),
                        0.031,
                    )
                for i in range(5):
                    self.box(
                        DARK,
                        (x + side * 0.81, y - 0.61, -3.3 + i * 0.46),
                        (0.24, 0.26, 0.181),
                        0.029,
                    )
        self.beam(EDGE, (x, y, 8.22), (x + 1.72, y, 5.98), 0.195, 0.23, 0.024)
        self.box(ARMOR, (x + 0.84, y, 5.96), (1.98, 0.36, 0.274), 0.05)


def build(name, fine):
    kit = Hardware(fine, ALL[name]["bounds"])
    if name in sat2_spy_probe.STUDIES:
        sat2_spy_probe.build(kit)
    elif name.startswith(("cap_beam", "cap_turret")):
        kit.race(name.endswith("double"), name[-1] if "beam" in name else None)
    else:
        {
            "cap_weapon_gen": kit.weapon,
            "cap_shield_gen": kit.shield,
            "cap_power_gen": kit.power,
            "cap_tycho_tower": kit.tower,
        }[name]()
    return kit


def instances(entries):
    """Yield rest-pose target identities once per OCF regardless of DES aliases."""
    from tools.studio import ocf_probe as probe

    # Study 50-2 Appendix B. Several DES files repeat group labels, including
    # SCBARGE, and cannot be read by the ordinary OCF parser.
    ocfs = """BFLAT01 BFLAT02 BFLAT03 BFLAT04 BORADEST BORAFRIG BORCARRI BORCRUIS
        BORMINEL DELIVER EDDIE GALCARRI GALCRUIS GALDEST GALFRIG GALMINE GENMINEL
        GENMINET GMINE1 GMINE2 GMINE3 HVYFRTR LTEFRGHT LUXLINER MARSBB MEDFRIG
        SCBARGE SCIVESS THREGATON TYCHO VALIANT""".split()
    # EDDIE's manifest uses the short thruster alias.
    archive = {**entries, "TRENG.PAK": entries["TRENGN.PAK"]}
    for stem in ocfs:
        ocf = stem + ".OCF"
        names = {
            row[0].upper(): row[1].upper()
            for _, row in probe.config(entries[ocf])["PAKS"]
        }
        parts = probe.assemble(archive, ocf)
        for i, part in enumerate(parts.values()):
            fields = part["fields"]
            kind = fields["TYPE"][0]
            if kind not in (2, 3, 4, 5, 9, 12):
                continue
            parent, a, b = fields["ATTACH"]
            yield dict(
                ocf=ocf,
                index=i,
                type=kind,
                sub_type=fields.get("SUB_TYPE", [None])[0],
                reference=names[part["key"]],
                attach=(parent, a, b),
                origin=part["origin"],
                matrix=part["matrix"],
                parent_socket=parts[parent.upper()]["sockets"][a],
            )


def specification(name):
    meta = ALL[name]
    bounds = np.array(meta["bounds"]).reshape(2, 3)
    anchors = {"pivot": [0, 0, 0]}
    for i, (x, y, z) in enumerate(meta["sockets"]):
        anchors[f"socket.{i}"] = [x, -z, y]
    return dict(
        **meta,
        id=name,
        revision="r01",
        schema=1,
        type="scenery-study",
        units="m",
        axes=dict(up="+Y", forward="+Z"),
        anchors=anchors,
        max_texture=1024,
        bounds_m=(
            np.maximum(np.ptp(bounds, 0), np.abs(bounds).max(0) / 0.75) + 0.08
        ).tolist(),
        required_materials=sorted({key for _, key, _ in build(name, False).bodies}),
        levels=[
            dict(id="near", triangles=14000, min_height_px=140),
            dict(id="far", triangles=1400, min_height_px=0),
        ],
    )


def paint(materials):
    from tools.studio.finishes import brushed, texture, rgb

    mat = materials[FRAME]
    tree = mat.node_tree
    node = tree.nodes.new("ShaderNodeTexImage")
    node.location = (-520, 320)
    y, x = np.mgrid[:512, :512]
    # Staggered armor joints, machined lips and paired fasteners.
    u = (x + 128 * (y // 128)) % 256
    v = y % 128
    seam = np.minimum(u, v)
    gain = 1 + brushed(512) * 0.082
    gain[seam < 3] = 0.52
    gain[seam == 3] = 1.36
    gain[
        ((u - 13) ** 2 + (v - 12) ** 2 < 11) | ((u - 25) ** 2 + (v - 12) ** 2 < 11)
    ] = 0.51
    node.image = texture("Gunmetal mill", gain * np.array(rgb(PALETTE[FRAME][0])))
    tree.links.new(
        node.outputs["Color"], tree.nodes["Principled BSDF"].inputs["Base Color"]
    )
    for key in (OPTIC, LAMP):
        if key in materials:
            shader = materials[key].node_tree.nodes["Principled BSDF"]
            shader.inputs["Emission"].default_value = materials[key].diffuse_color
            shader.inputs["Emission Strength"].default_value = 2.7


def worker(action, tmp, *names):
    import bpy
    from tools.studio import author, finishes, ocf_probe, ocf_starbases_b as studio

    finishes.FINISHES.update(PALETTE)
    bpy.context.preferences.filepaths.save_version = 0
    for name in names:
        spec = specification(name)
        folder = library.location(spec, library.BUNDLED)
        folder.mkdir(parents=True, exist_ok=True)
        if action != "render":
            author.make_source(spec, lambda fine: build(name, fine), {}, paint)
            bpy.context.preferences.filepaths.save_version = 0
            for level in ("near", "far"):
                author.export_level(spec, level, folder / (level + ".glb"))
            for level in ("near", "far"):
                bpy.data.collections[level].hide_viewport = level == "far"
            bpy.context.view_layer.update()
        else:
            bpy.ops.wm.open_mainfile(
                filepath=str(folder / "source.blend"), use_scripts=False
            )
        tris = ocf_probe.glb_triangles(folder / "near.glb")
        hero = (0.82, 0.64, 1)
        if "turret" in name:
            hero = (1, 0.73, 0.69)
        if "tower" in name:
            hero = (0.37, 0.21, 1)
        if "probe" in name:
            hero = (0.78, 0.78, -1)
        if "_gen" in name:
            hero = (0.52, 1.13, 1)
        if action != "render":
            studio.stage(tris, hero, 3840, 32)
            bpy.ops.wm.save_as_mainfile(
                filepath=str(folder / "source.blend"), compress=True
            )
        if action != "mesh":
            for view, vector in dict(
                review=hero,
                plan=(0, 1, 0),
                front=(0, 0, 1),
                side=(1, 0, 0),
                rear=(0, 0, -1),
                port=(-1, 0, 0),
            ).items():
                large = view in ("review", "plan")
                scene = studio.stage(
                    tris, vector, 3840 if large else 1920, 24 if large else 10
                )
                studio.render(scene, Path(tmp) / (name + "_" + view + ".png"))


def boards(name, tmp):
    from PIL import Image, ImageDraw, ImageFont

    dest = library.location(specification(name), library.BUNDLED)

    def frame(key):
        with Image.open(Path(tmp) / (name + "_" + key + ".png")) as f:
            img = f.convert("RGB")
            img.info.clear()
            return img

    for key in ("review", "plan"):
        frame(key).save(dest / (key + ".png"))
    for key, views in [
        ("sheet", ("review", "plan", "front", "side")),
        ("turnaround", ("front", "side", "rear", "port")),
    ]:
        board = Image.new("RGB", (3840, 2160), "#101923")
        draw = ImageDraw.Draw(board)
        for i, view in enumerate(views):
            x, y = 1920 * (i % 2), 1080 * (i // 2)
            board.paste(
                frame(view).resize((1904, 1071), Image.Resampling.LANCZOS),
                (x + 8, y + 5),
            )
            draw.text(
                (x + 44, y + 29),
                view.upper(),
                font=ImageFont.load_default(size=32),
                fill="#98ddf0",
            )
            draw.text(
                (x + 44, y + 995),
                ALL[name]["reference"] + "   /   R01",
                font=ImageFont.load_default(size=24),
                fill="#9aacbf",
            )
        board.save(dest / (key + ".png"))


def main(action="build", *names):
    import subprocess
    import tempfile
    from tools.probe import blender_path
    from tools.studio import scrub

    names = names or tuple(ALL)
    if action not in ("build", "mesh", "render") or not set(names) <= ALL.keys():
        raise ValueError("Expected build|mesh|render and optional study ids")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [
                blender_path(),
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "--python",
                __file__,
                "--",
                action,
                tmp,
                *names,
            ],
            check=True,
        )
        for name in names:
            dest = library.location(specification(name), library.BUNDLED)
            if action != "render":
                scrub.clean(dest / "source.blend")
            if action != "mesh":
                boards(name, tmp)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main(*sys.argv[1:])

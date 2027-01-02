"""Independent parametric station kit.

Run python -m tools.studio.ocf_starbases_b build [study ...] for the bundled
sources, exports and reviews. Use compare for the private four-view sheets.
Both actions require a local retail installation and Blender 3.3 with OptiX.
CASARRAY.DES names the Cassitor Control Array. RIPSTAR.DES is standalone cargo.

The local probe supplies placement frames and size gauges, never surface data
for export. Reference previews are rendered in a separate, unsaved scene.
"""

from math import cos, sin, tau
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tools.studio import ocf_probe as probe  # noqa: E402
from tools.studio.launch_bay import bulkheads, deck_finish, runway  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402

STATIONS = {
    "colony_station": "COLONY1",
    "frontier_starbase": "SBASE_F",
    "mystery_starbase": "SBASE_M",
    "singularity_array": "CASARRAY",
}
PRIVATE = ROOT / ".local" / "starbase-review"
# Keep the same gauge for the whole set within shape.h's +/-32 range.
SCALE = 160
STEEL, DARK, FACIA, TRIM, PAINT = "Titanium", "Ink", "Ceramic", "Pearl", "Lagoon"


ROCK = "Asteroid Rock"


class Station(Kit):
    polished = False
    campaign = False

    def mullion(self, a, b, width, normal):
        if self.fine:
            self.beam(DARK, a, b, width, width)
            return
        # A single outward-facing strip per brace at distance.
        a, b = np.array(a), np.array(b)
        side = np.cross(normal, b - a)
        side *= width / (2 * np.linalg.norm(side))
        self.raw(DARK, [a - side, b - side, b + side, a + side], [(0, 1, 2, 3)])

    def dome(self, profile, count, angle=0):
        self.turn("Glass", profile, count, angle=angle)
        # Follow each glass facet, including the octagonal casino crowns.
        width = 4 if count == 8 else 5
        rings = [
            [
                np.array([(r + 1) * cos(a), h + 1, (r + 1) * sin(a)])
                for a in angle + np.arange(count) * tau / count
            ]
            for h, r in profile
        ]
        for j, (lower, upper) in enumerate(zip(rings, rings[1:])):
            for i in range(count):
                a, b, c, d = lower[i - 1], lower[i], upper[i], upper[i - 1]
                normal = np.cross(d - a, b - a)
                self.mullion(a, b, width, normal)
                self.mullion(a, d, width, normal)
                if j < 2:
                    u, v = (a, c) if (i + j) % 2 else (b, d)
                    self.mullion(u, v, width, normal)
        self.turn(
            DARK,
            [
                (profile[-1][0], profile[-1][1] + 3),
                (profile[-1][0] + 3, profile[-1][1] + 2),
            ],
            count,
            angle=angle,
        )

    def canopy(self, rows, divisions):
        for i in range(divisions):

            def point(row, k):
                z, w, h = row
                return ((2 * k / divisions - 1) * w, h + 1, z)

            a, b = (point(rows[0], k) for k in (i, i + 1))
            d, c = (point(rows[1], k) for k in (i, i + 1))
            for u, v in [(a, b), (d, c), (a, d), (a, c) if i % 2 else (b, d)]:
                self.mullion(u, v, 4, (0, 1, 0))
        self.mullion(b, c, 4, (0, 1, 0))

    def raw(self, finish, vertices, faces, bevel=0):
        points = np.asarray(vertices) @ self.matrix.T + self.origin
        super().raw(finish, (points[:, [0, 2, 1]] * [1, -1, 1] / SCALE).tolist(), faces)

    def turn(self, material, profile, n=8, center=(0, 0, 0), angle=0, loop=False):
        x, y, z = center
        self.loft(
            material,
            [
                [
                    (
                        x + r * cos(tau * i / n + angle),
                        y + h,
                        z + r * sin(tau * i / n + angle),
                    )
                    for i in range(n)
                ]
                for h, r in profile
            ],
            loop=loop,
        )

    def square(self, material, profile):
        self.loft(
            material,
            [
                [(i * r, h, j * r) for i, j in [(-1, -1), (-1, 1), (1, 1), (1, -1)]]
                for h, r in profile
            ],
        )

    def conduit(self, length, half):
        # Twin enclosed service galleries with daylight between the decks.
        for sign in [1] if half else [-1, 1]:
            section = [(-22.8, 9), (22.8, 9), (9.4, 22.8), (-9.4, 22.8)]
            self.loft(
                STEEL if self.colony or sign == -1 else PAINT,
                [
                    [(x, y * sign, z) for x, y in section]
                    for z in (-length / 2, length / 2)
                ],
            )
            if self.fine:
                for z in range(24, length, 64):
                    self.box(DARK, (0, sign * 16, z - length / 2), (22, 15, 5))
                self.box(TRIM, (0, sign * 23, 0), (4, 1, length * 0.94))
        if not half and (self.fine or not self.campaign):
            count = 1 if length < 300 or not self.fine and not self.array else 2
            for i in range(count):
                z = length * ((i + 1) / (count + 1) - 0.5)
                self.box(DARK, (0, 0, z), (44, 19, 6))
                if self.fine:
                    self.box("Drive", (0, 0, z), (45, 4, 3))

    def relay(self, key):
        if key == "INODE1":
            self.turn(
                STEEL, [(-69, 31), (-28, 74.5), (28, 74.5), (69, 31)], 8, angle=tau / 16
            )
            if self.fine:
                for y in (-23, 23):
                    self.turn(DARK, [(y - 3, 76), (y + 3, 76)], 8, angle=tau / 16)
                self.turn(FACIA, [(-10, 75.5), (10, 75.5)], 8, angle=tau / 16)
                for i in range(8):
                    a = i * tau / 8
                    self.box("Signal", (70 * cos(a), 0, 70 * sin(a)), (4, 5, 5))
        elif key == "ARENAANT":
            self.turn(
                PAINT, [(-174, 6), (-98, 13), (-13, 15), (0, 7)], 8 if self.fine else 5
            )
            for i in range(4):
                a = i * tau / 4

                def span(r, h, w):
                    return [
                        (
                            r * cos(a) - s * w * sin(a),
                            -99 + t * h,
                            r * sin(a) + s * w * cos(a),
                        )
                        for s, t in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                    ]

                self.loft(STEEL, [span(7, 6, 14), span(100, 0.5, 2)])
                self.box(
                    TRIM,
                    (85 * cos(a), -99, 85 * sin(a)),
                    (6 if i % 2 == 0 else 62, 1, 62 if i % 2 == 0 else 6),
                )
            self.box("Signal", (0, -172, 0), (10, 6, 10))
            if self.fine:
                for y in (-93, -34):
                    self.turn(DARK, [(y - 3, 16), (y + 3, 16)])
        elif key == "ICOMARAY":
            self.turn(DARK, [(0, 26), (10, 20), (12, 9), (41, 9)])
            # Folded receiver with an inclined reflector and a rear keel.
            self.loft(
                FACIA,
                [
                    [(-w, h, z), (w, h, z), (w, h + 2, z - 3), (-w, h + 2, z - 3)]
                    for w, h, z in [(39, 10, 59), (66, 26, 43), (46, 140, 13)]
                ],
            )
            self.loft(
                STEEL,
                [
                    [(-w, h, z), (w, h, z), (w, h, b), (-w, h, b)]
                    for w, h, z, b in [
                        (14, 26, 43, 40),
                        (15, 37, 39, -29),
                        (46, 141, 13, 11),
                    ]
                ],
            )
            self.box("Glass", (0, 41, -9), (29, 18, 36))
            if self.fine:
                for x in range(-4, 5):
                    self.beam(DARK, (x * 15, 26, 44), (x * 11, 141, 13), 2.5, 3)
                for i in range(1, 5):
                    self.box(TRIM, (0, 26 + i * 22, 44 - i * 5.8), (128 - 8 * i, 2, 3))
                self.box("Drive", (0, 141, 12), (88, 3, 4))
        else:
            self.turn(
                STEEL, [(0, 26), (74, 24), (82, 16), (185, 10), (250, 5), (395, 2)]
            )
            for s in (-1, 1):
                self.beam(TRIM, (0, 249, 0), (s * 108, 269, 0), 12, 10)
                self.box(DARK, (s * 108, 265, 0), (7, 62, 6))
                self.box("Signal", (s * 108, 297, 0), (6, 6, 6))
                self.beam(STEEL, (0, 70, 0), (0, 132, s * 145), 9, 20)
                self.beam(PAINT, (0, 80, 0), (s * 128, 134, 0), 8, 22)
                for side in (-1, 1):
                    self.loft(
                        FACIA,
                        [
                            [
                                (side * x, h, s * z)
                                for x, z in [(5, 141), (117, 6), (128, 64)]
                            ]
                            for h in (130, 135)
                        ],
                    )
            self.box("Drive", (0, 394, 0), (5, 5, 5))
            self.turn("Glass", [(77, 17), (93, 17)])
            if self.fine:
                for h in range(15, 235, 28):
                    r = max(7, 29 - h * 0.09)
                    self.turn(DARK, [(h, r), (h + 4, r)])
                self.beam(PAINT, (0, 203, 0), (0, 232, 88), 15, 23)
                self.beam(PAINT, (0, 170, 0), (0, 209, -52), 12, 18)
                self.box(FACIA, (0, 265, 0), (200, 6, 6))

    def habitat(self, key):
        if key == "IHABMAIN":

            def deck(material, lo, hi, lip):
                self.loft(
                    material,
                    [
                        [
                            (i * (w + lip), y, z)
                            for i, w, z in [
                                (-1, 191, -111 - lip),
                                (1, 191, -111 - lip),
                                (1, 283, 111 + lip),
                                (-1, 283, 111 + lip),
                            ]
                        ]
                        for y in (lo, hi)
                    ],
                )

            deck(FACIA, -94, 138, 0)
            for s in (-1, 1):
                self.loft(
                    DARK,
                    [
                        [
                            (s * 170, y, z),
                            (s * w, y, z),
                            (s * w, y + 40, z),
                            (s * 170, y + 40, z),
                        ]
                        for z, w in [(-111, 191), (111, 283)]
                        for y in [-134]
                    ],
                )
            if self.fine:
                # Recess fittings on the two campaign hubs. Other users of
                # this shared module retain their original projection.
                inset = self.campaign and self.faction == "mystery"
                wall = 111 if self.campaign else 114
                for y in (-89, 36, 119):
                    deck(STEEL, y, y + 9, 0.4 if inset else 3)
                deck("Glass", 45, 65, 0.6 if inset else 2)
                for s in (-1, 1):
                    for x in range(-156, 157, 26):
                        self.box(
                            "Drive" if x % 3 else "Signal",
                            (x, 54, s * wall),
                            (15, 4, 2),
                        )
                    for x in (-178, 178):
                        self.box(DARK, (x, 10, s * wall), (12, 215, 10))
                        if s == 1:
                            self.box(STEEL, (x, 138, 0), (23, 4, 189))
                    for x in range(-128, 129, 32):
                        self.box(DARK, (x, 139, s * 72), (21, 5, 41))
                        self.box(STEEL, (x, 142, s * 72), (15, 2, 35))
                    self.drum(DARK, (0, -17, s * wall), 49, 8, axis="z", count=16)
                    self.ring(
                        STEEL,
                        (0, -17, s * (113 if self.campaign else 119)),
                        47,
                        34,
                        7,
                        axis="z",
                        count=16,
                    )
                    self.drum(
                        "Glass",
                        (0, -17, s * (114 if self.campaign else 120)),
                        28,
                        5,
                        axis="z",
                        count=16,
                    )
        elif key == "IHABTOP":
            self.loft(
                "Glass" if self.polished else DARK,
                [
                    [(-w, 0, z), (w, 0, z), (w * 0.88, h, z), (-w * 0.88, h, z)]
                    for z, w, h in [(-111, 191, 66), (111, 283, 38)]
                ],
            )
            if self.polished:
                self.canopy([(-111, 168, 66), (111, 249, 38)], 5 if self.fine else 3)
            elif self.fine:
                for x in (-1, 1):
                    for i in range(3):
                        self.beam(
                            STEEL,
                            (x * i * 79, 40, 109),
                            (x * (i + 1) * 54, 68, -110),
                            5,
                            5,
                        )
                        self.beam(
                            STEEL,
                            (x * (i + 1) * 79, 40, 109),
                            (x * i * 54, 68, -110),
                            5,
                            5,
                        )
        elif key == "IHABEDGE":
            self.box(STEEL, (0, 16, 1), (180, 217, 90))
            if self.fine:
                for y in (-80, 88):
                    self.box(DARK, (0, y, 1), (182, 17, 93))
                self.box(PAINT, (0, 100, 1), (178, 5, 94))
        else:
            self.loft(
                "Glass" if self.polished else PAINT,
                [
                    [(-90, 0, z), (90, 0, z), (90, h, z), (-90, h, z)]
                    for z, h in [(-44, 69), (46, 33)]
                ],
            )

            if self.polished:
                self.canopy([(-44, 90, 69), (46, 90, 33)], 2)

    def hub(self):
        # Four open throats between the sill and canopy. Taper the jambs
        # from the outer apron to the narrower internal guide channel.
        self.origin = self.origin + self.matrix @ np.array([1.8, 0, 1.33])
        # The apron is a shell around the inner pad. A solid cap across
        # the plenum would bisect the descending New Vegas runway.
        frontier = self.faction == "frontier"
        self.loft(
            STEEL,
            [
                [
                    (x * r, h, z * (575 if frontier and z < 0 and r == 397 else r))
                    for x, z in ((-1, -1), (-1, 1), (1, 1), (1, -1))
                ]
                for h, r in [
                    (-1, 472),
                    (159, 630),
                    (232.77, 637.65),
                    (232.77, 397),
                    (105, 397),
                    (-1, 397),
                ]
            ],
            loop=True,
        )
        self.square(DARK, [(-1, 398), (102 if frontier else 230, 398)])
        self.square(
            FACIA,
            [
                (397, 660),
                (500, 378),
                (606, 349),
                (710, 266),
                (899, 189),
            ],
        )
        # In section the canopy slopes back from the lip. Keep the
        # recess open above each of the four ramps.
        self.loft(
            FACIA,
            [
                [(x * r, h, z * r) for x, z in [(-1, -1), (-1, 1), (1, 1), (1, -1)]]
                for h, r in [(305.1, 645.27), (397, 660), (397, 564), (394.3, 567)]
            ],
            loop=True,
        )
        # Leave a skylight over the lateral pads and observation gallery.
        self.loft(
            STEEL,
            [
                [(x * r, h, z * r) for x, z in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
                for h, r in [
                    (276.5, 587.23),
                    (330, 567),
                    (397, 567),
                    (397, 530),
                    (276.5, 530),
                ]
            ],
            loop=True,
        )
        self.box(STEEL, (0, 279.5, 464), (200, 6, 138))
        for i in (-1, 1):
            for j in (-1, 1):

                def corner(h, r, w, d, b, c):
                    # Flare both side rooms behind the approach jambs.
                    throat = 399 if not frontier else 100
                    return [
                        (i * x, h, j * z)
                        for x, z in [
                            (throat, throat),
                            (w, throat),
                            (w, d),
                            (c, d),
                            (b, r),
                            (r, r),
                            (r, b),
                            (d, c),
                            (d, 119 if not frontier else w),
                            (throat, 119 if not frontier else w),
                        ]
                    ]

                self.loft(
                    DARK,
                    [
                        corner(232.77, 637.65, 88.02, 602.96, 121.23, 129.37),
                        corner(276.5, 642, 57.37, 587.23, 102.96, 116.0),
                        corner(304.84, 645.27, 57.25, 577, 90.72, 107),
                        corner(397, 660, 57.25, 567, 91, 96),
                    ],
                )
        # The +Z approach shares this plenum on Frontier and Outworlds.
        runway(self, self.faction, 399, 637, 232.87, 86, 8)
        bulkheads(self, self.faction, 401, 585, 233, 276.23, 87.84, 57.45, 6)
        if self.fine:
            for h, r in [
                (493, 402),
                (592, 356),
                (705, 275),
            ]:
                self.square(DARK, [(h, r), (h + 7, r)])
            for s in (-1, 1):
                for j in (-1, 1):
                    self.beam(
                        STEEL, (s * 365, 500, j * 365), (s * 635, 406, j * 635), 26, 21
                    )
                    self.beam(
                        DARK, (s * 188, 895, j * 188), (s * 349, 604, j * 349), 22, 22
                    )
                    self.beam(
                        PAINT, (s * 115, 499, j * 375), (s * 169, 405, j * 642), 12, 11
                    )
                    self.box(TRIM, (s * 146, 352, j * 654), (14, 31, 12))
                for k in range(-5, 6):
                    if abs(k) < 2:
                        continue
                    for x, z in [(k * 105, s * 655), (s * 655, k * 105)]:
                        self.box("Signal", (x, 392, z), (16, 5, 16))
                for x in (-98, 98):
                    self.box("Drive", (x, 231, s * 638), (8, 4, 8))
            for y in (513, 553):
                self.square(PAINT, [(y, 530 - y * 0.27), (y + 10, 528 - y * 0.27)])

    def module(self, key, lo, hi):
        if key.startswith("X"):
            key = "I" + key[1:]
        center = (lo + hi) / 2
        size = np.maximum(hi - lo, 1)
        if key in ("ICOMTWR", "ICOMARAY", "ARENAANT", "INODE1"):
            self.relay(key)
        elif key.startswith("ICHUN"):
            self.conduit({"A": 196, "B": 392, "C": 784}[key[-1]], key[5] == "1")
        elif key.startswith("IHAB"):
            self.habitat(key)
        elif key == "IBDMAIN":
            self.hub()
        elif key in ("IVGBAY", "IBDBAY"):
            self.origin = np.zeros(3)
            if key == "IVGBAY":
                # Long section from the pad through the core to the apron.
                profile = [(-567, 121), (-280, 121), (110, 197), (397, 232)]
                self.loft(
                    "Deck",
                    [
                        [
                            (x, y + dy, z)
                            for x, dy in [(-135, -7), (135, -7), (135, 0), (-135, 0)]
                        ]
                        for z, y in profile
                    ],
                )
                for (a, h), (b, t) in zip(profile, profile[1:]):
                    for side in (-1, 1):
                        self.beam(
                            "Drive",
                            (side * 111, h + 1, a),
                            (side * 111, t + 1, b),
                            2,
                            1,
                        )
            else:
                self.box("Deck", (0, 231, 0), (794, 3, 794))
                for side in (-1, 1):
                    self.box("Drive", (side * 181, 233, 0), (2, 1, 620))
            self.box("Glass", (0, 299, -522), (420, 44, 6))
            self.box(TRIM, (0, 322, -522), (420, 6, 6))
            if self.fine:
                for i in range(-9, 10):
                    self.box("Signal", (i * 21, 299, -518), (12, 2, 1))
        elif key == "IBDOCK":
            self.box(STEEL, (0, -2.48, 0), (350, 75, 421))
            runway(self, "mystery", -205, 210, 35.14, 119, 10)
            bulkheads(self, "mystery", -125, 202, 35.32, 150.08, 175.36, 114.6, 7)
            for s in (-1, 1):
                self.loft(
                    FACIA,
                    [
                        [
                            (s * (r + offset), h, z)
                            for r, h, offset in [
                                (base, 35.32, 0),
                                (base, 35.32, 5),
                                (top, ceiling, 5),
                                (top, ceiling, 0),
                            ]
                        ]
                        for z, base, top, ceiling in [
                            (-203, 121, 90.72, 107),
                            (-170, 144.24, 95.82, 122.75),
                            (-142, 164.18, 109.05, 140.19),
                            (-126.22, 175.66, 114.86, 150.36),
                            (210, 175.66, 114.86, 150.36),
                        ]
                    ],
                )
                self.box("Signal", (s * 170, 39, 220), (7, 5, 120))
            self.loft(
                DARK,
                [
                    [(-w, y, z), (w, y, z), (w, y + 5, z), (-w, y + 5, z)]
                    for z, w, y in [
                        (-195.28, 92, 107),
                        (-126.22, 116, 150.36),
                        (210, 116, 150.36),
                    ]
                ],
            )
            self.box("Amber", (0, 153.6, 207), (211, 7, 6))
            if self.fine:
                for z in (-95, -12, 71, 154):
                    for side in (-1, 1):
                        self.box(STEEL, (side * 76, 156, z), (106, 6, 55))
                        self.box("Signal", (side * 81, 160, z), (90, 4, 33))
                        self.beam(
                            STEEL, (side * 120, 150, z), (side * 181, 37, z), 8, 18
                        )
                        self.beam(
                            "Signal", (side * 125, 150, z), (side * 170, 71, z), 5, 15
                        )
                self.box(STEEL, (0, 158, 36), (32, 10, 317))
        elif key == "VSTRIP":
            for i in range(4):
                a = tau * i / 4
                for s in (-1, 1):
                    self.beam(
                        PAINT,
                        (
                            s * 131 * cos(a) + 385 * sin(a),
                            -135,
                            385 * cos(a) - s * 131 * sin(a),
                        ),
                        (
                            s * 78 * cos(a) + 195 * sin(a),
                            357,
                            195 * cos(a) - s * 78 * sin(a),
                        ),
                        15,
                        12,
                    )
        elif key == "IVGNEK":
            self.square(STEEL, [(-204, 189), (-84, 227), (-20, 567), (0, 567)])
            if self.fine:
                self.square(PAINT, [(-18, 568), (-10, 568)])
                self.square(DARK, [(-2, 236), (5, 236)])
                for i in (-1, 1):
                    for j in (-1, 1):
                        self.beam(
                            DARK, (i * 181, 3, j * 181), (i * 517, 3, j * 517), 12, 120
                        )
                        for offset in (-47, 47):
                            self.beam(
                                PAINT,
                                (i * (181 + offset), 9, j * (181 - offset)),
                                (i * (517 + offset), 9, j * (517 - offset)),
                                5,
                                10,
                            )
                        for r in (280, 340, 400, 460):
                            self.beam(
                                STEEL,
                                (i * (r - 34), 12, j * (r + 34)),
                                (i * (r + 34), 12, j * (r - 34)),
                                6,
                                19,
                            )
                        self.box(STEEL, (i * 395, 6, j * 395), (158, 20, 158))
                        self.turn(DARK, [(12, 94), (24, 75)], 8, (i * 395, 0, j * 395))
        elif key == "IVGTHX":
            self.square(DARK, [(-144, 302), (144, 302)])
            if self.fine:
                for y in range(-130, 144, 45):
                    self.square(STEEL, [(y, 305), (y + 28, 305)])
                for s in (-1, 1):
                    for j in (-1, 1):
                        self.box(PAINT, (s * 290, 0, j * 290), (36, 289, 36))
        elif key == "IVGTWR":
            self.turn(STEEL, [(20, 28), (497, 28), (623, 1)], 8, (167, 0, 0))
            for y in range(513, 575, 30) if self.fine else ():
                self.turn(PAINT, [(y, 55), (y + 1, 55)], 8, (167, 0, 0))
            self.box("Signal", (167, 618, 0), (9, 14, 9))
        elif key == "VTOP" and self.fine:
            self.turn(DARK, [(-74, 6), (-4, 47), (0, 180)], 8, angle=tau / 16)
        elif key == "IPLATFM" and self.fine:
            self.box(STEEL, center, size)
            for s in [-1, 1]:
                self.box(DARK, (center[0], 0, s * 67), (size[0], 24, 8))
                self.box(TRIM, (center[0], 12, s * 67), (size[0] * 0.65, 1, 2))
        elif key == "IVGTV":
            self.beam(PAINT, (0, 55, 80), (0, -56, -80), 126, 16)
        elif key == "IVGBIL":
            # Inclined guide lights on both sides of the approach.
            for z, offset in [(726, 0.19), (882, 14.2), (977, 14.2), (1072, 14.2)]:
                for sign in (-1, 1):
                    self.loft(
                        STEEL,
                        [
                            [
                                (13 + sign * (offset + x + inset), y, z + dz)
                                for x, y in [
                                    (75.7, -12.5),
                                    (85, -6),
                                    (55.85, 26.2 - 1.7 * inset),
                                    (53.8, 18.7),
                                ]
                            ]
                            for dz, inset in [(-33, 4), (-23, 0), (23, 0), (33, 4)]
                        ],
                    )
                    if self.fine:
                        # Recess the large guide casings behind twin sodium slits.
                        for dz in (-16, 16):
                            self.loft(
                                "Signal",
                                [
                                    [
                                        (13 + sign * (offset + x + dx), y, z + dz + d)
                                        for dx, d in [
                                            (0, -1.5),
                                            (2, -1.5),
                                            (2, 1.5),
                                            (0, 1.5),
                                        ]
                                    ]
                                    for x, y in [(73.42, -9.5), (55.88, 15.5)]
                                ],
                            )
        elif key == "VBLDG":
            self.turn(
                FACIA,
                [(-67, 198), (32, 198), (34, 181), (67, 181)]
                if self.fine
                else [(-67, 198), (67, 191)],
                8,
                angle=tau / 16,
            )
            if self.fine:
                for y, m in [(-64, DARK), (-9, "Glass"), (21, PAINT)]:
                    self.turn(m, [(y, 200), (y + 10, 200)], 8, angle=tau / 16)
                for i in range(8):
                    a = tau * i / 8
                    self.box("Signal", (185 * cos(a), -4, 185 * sin(a)), (7, 5, 7))
        elif key in ("IDOME", "CFDOME") and self.polished:
            self.dome(
                [(-2, 300), (68, 263), (125, 156), (151, 12)], 30 if self.fine else 10
            )
        elif key in ("IDOME", "CFDOME"):
            self.turn(
                "Glass",
                [(-2, 300), (68, 263), (125, 156), (151, 12)],
                30 if self.fine else 10,
            )
            if self.fine:
                for i in range(12):
                    a = tau * i / 12
                    self.beam(
                        STEEL,
                        (300 * cos(a), 0, 300 * sin(a)),
                        (264 * cos(a), 69, 264 * sin(a)),
                        6,
                        6,
                    )
                    self.beam(
                        STEEL,
                        (264 * cos(a), 69, 264 * sin(a)),
                        (156 * cos(a), 125, 156 * sin(a)),
                        6,
                        6,
                    )
                    self.beam(
                        STEEL, (156 * cos(a), 125, 156 * sin(a)), (0, 151, 0), 6, 6
                    )
        elif key == "IDOMESHL":
            self.turn(STEEL, [(-68, 393), (-30, 345), (12, 342)], 10)
            for i in range(10):
                a = tau * i / 10
                self.turn(
                    FACIA, [(0, 67), (54, 54)], 6, (308 * cos(a), 0, 308 * sin(a))
                )
            if self.fine:
                self.turn(DARK, [(-34, 359), (-20, 353)])
                self.turn(PAINT, [(11, 341), (19, 341)])
        elif key == "DOMEROID":
            rng = np.random.default_rng(72)
            self.loft(
                ROCK if self.polished else PAINT,
                [
                    [
                        (15 + r * cos(a), h + rng.uniform(-23, 23), -38 + r * sin(a))
                        for a in np.arange(16) * tau / 16
                        for r in [radius * rng.uniform(0.91, 1.07)]
                    ]
                    for h, radius in [(-399, 261), (-293, 379), (-170, 425), (-63, 351)]
                ],
            )
        elif key == "IRESRCH":
            self.box(FACIA, (0, 30, 0), (414, 453, 419))
            self.box(DARK, (-401, -124, 0), (360, 112, 275))
            self.box(STEEL, (0, 3, -270), (410, 42, 224))
            self.box(PAINT, (0, 128, 262), (180, 101, 135))
        elif key.startswith("INODE"):
            self.turn(
                STEEL,
                [
                    (lo[1], size[0] * 0.54),
                    (hi[1], size[0] * (0.23 if key == "INODE1A" else 0.5)),
                ],
                8,
                angle=tau / 16,
            )
        elif key == "IUMBIL":
            self.box(STEEL, (0, 0, 0), (80, 81, 184))
            self.box(DARK, (0, 0, 0), (26, 126, 130))
        elif key.startswith(("IJNT", "IJOINT")):
            self.beam(
                STEEL,
                (-22, 0, -35) if key.endswith("45") else (-20, 0, -19),
                (9, 0, 39) if key.endswith("45") else (11, 0, 17),
                44,
                44,
            )
        elif key.startswith("BEACN"):
            self.box("Signal", center, size * [0.38, 1, 1])
        elif key == "IGENTOP" and not self.campaign:
            self.box(STEEL, (0, -55, 0), (268, 190, 255))
            self.box(DARK, (0, 41, 0), (90, 18, 405))
        elif key == "IGENTOP":
            self.loft(
                STEEL,
                [
                    [(i * w, y, j * d) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
                    for w, y, d in [
                        (136, -150, 125),
                        (136, 0, 125),
                        (136, 134, 78),
                        (75, 239, 75),
                        (75, 262, 42),
                    ]
                ],
            )
            self.box(DARK, (0, 25, 30), (150, 50, 410))
        elif key == "ILPLTFRM" and self.campaign:
            self.turn(STEEL, [(0, 190), (32, 190)], 8, angle=tau / 16)
            for i in (-1, 1):
                for j in (-1, 1):
                    self.beam(PAINT, (i * 140, 4, j * 208), (i * 208, 4, j * 140), 7, 7)
        else:
            self.box(PAINT if key.startswith("V") else STEEL, center, size)
            if self.fine:
                self.box(DARK, center, size * [1.03, 0.15, 1.03])


def build(parts, fine):
    kit = Station(fine)
    kit.faction = "mystery" if any("IBDOCK" in key for key in parts) else "frontier"
    kit.colony = any("COL-" in name for name in parts)
    kit.polished = kit.colony
    kit.campaign = any("DOCK" in part["fields"] for part in parts.values())
    kit.array = any("CRY-" in name for name in parts)
    for part in parts.values():
        key = part["key"].split("-")[1].split(".")[0]
        if key == "SBASECBB" or (not fine and key == "CHNCAP1"):
            continue
        kit.group = key
        kit.origin = part["origin"]
        kit.matrix = part["matrix"]
        points = np.concatenate([mesh[0] for mesh in part["meshes"]])
        kit.module(key, points.min(0), points.max(0))
    return kit


# Only glazed living areas and observation galleries. In particular CFDOME
# is the wreck, and the ICOM equipment shares Glass with the habitat kit.
PANE_GROUPS = {
    "sol_starbase": {"AGTAHUBC2"},
    "bora_station": {"BMB-BORATWR"},
    "galspan_station": {"GALSTA1"},
    "frontier_starbase": {"IHABMAIN", "IVGBAY", "VBLDG"},
    "mystery_starbase": {"IDOME", "IHABMAIN", "XHABMAIN", "IBDBAY"},
    "colony_station": {"IDOME", "IHABMAIN", "IHABPENT", "IHABTOP"},
    "medical_facility": {"MEDIHABMAIN"},
    "cassitor_station": {"CASS_IDOME"},
    "atlantic_casino": {"IHABMAIN", "IHABTOP", "VDOME", "VBLDG", "ILANDBAY"},
    "ganymede_station": {"IHABMAIN", "IHABTOP", "ILANDBAY"},
    "baron_hajod_station": {"DOMEB_H", "IDOME", "IHABMAIN", "IHABPENT", "IHABTOP", "ILANDBAY"},
    "halley_research": {"IDOME", "IHABMAIN", "IHABTOP"},
}


def station_glass(name):
    """Study 55-3. Keep both LODs in the contract's single blended batch."""
    if name not in PANE_GROUPS:
        return
    import bpy
    from tools.studio.finishes import linear, rgb, texture

    glass = bpy.data.materials["Glass"]
    tree = glass.node_tree
    inputs = tree.nodes["Principled BSDF"].inputs
    panes = {
        obj: obj.name.split(" |")[0] in PANE_GROUPS[name]
        for level in ("near", "far")
        for obj in bpy.data.collections[level].objects
        if obj.active_material == glass
    }
    if not any(panes.values()):
        raise ValueError(f"{name}: missing habitat glazing")

    tint, metal, rough, alpha = "80acda", 0.04, 0.22, 0.92
    light = (0.028, 0.050, 0.109)
    if name == "halley_research":
        # Static low-light endpoint, independent of lightning and beacon power.
        light = (0.017, 0.035, 0.074)
    elif name == "sol_starbase":
        tint, metal, rough, alpha = "bcc4c0", 0.03, 0.24, 0.90
        light = (0.025, 0.028, 0.030)
    color = linear(rgb(tint))
    glass.diffuse_color = (*color, alpha)
    inputs["Alpha"].default_value = alpha
    inputs["Emission Strength"].default_value = 1
    if not all(panes.values()):
        # Two wide swatches in UV0 separate the pane and equipment finishes.
        # Keep the original UV seams and leave all non-glass maps untouched.
        for obj, pane in panes.items():
            uvs = obj.data.uv_layers.active.data
            low, high = min(p.uv.x for p in uvs), max(p.uv.x for p in uvs)
            for p in uvs:
                p.uv.x = (0.2 if pane else 0.7) + 0.1 * (p.uv.x - low) / max(high - low, 1)

        def swatches(label, pane, other, y, *, srgb=True):
            node = tree.nodes.new("ShaderNodeTexImage")
            node.location = (-850, y)
            values = np.repeat([[pane, other]], 8, axis=1)
            node.image = texture("Glass " + label, values, color=srgb)
            return node.outputs["Color"]

        # Mystery already uses 15 of SHP1's 16 maps. A single blackout
        # mask keeps the wreck's OBLKGLSH dark in both colour and emission.
        blackout = None
        if name == "mystery_starbase":
            blackout = swatches("blackout", (1, 1, 1), (0, 0, 0), 0)

        for slot, factor, y in (("Base Color", color, 420), ("Emission", light, -420)):
            # glTF multiplies the linear factor by a decoded sRGB texture.
            image = blackout
            if image is None:
                ratio = np.array(inputs[slot].default_value[:3]) / factor
                mask = np.where(
                    ratio <= 0.0031308, 12.92 * ratio, 1.055 * ratio ** (1 / 2.4) - 0.055
                )
                image = swatches(slot, (1, 1, 1), mask, y)
            mix = tree.nodes.new("ShaderNodeMixRGB")
            mix.location = (-420, y)
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1
            mix.inputs[1].default_value = (*factor, 1)
            tree.links.new(image, mix.inputs[2])
            tree.links.new(mix.outputs[0], inputs[slot])

        if blackout is None:
            original = (1, inputs["Roughness"].default_value, inputs["Metallic"].default_value)
            split = tree.nodes.new("ShaderNodeSeparateColor")
            split.location = (-420, 0)
            mr = swatches("MR", (1, rough, metal), original, 0, srgb=False)
            tree.links.new(mr, split.inputs[0])
            tree.links.new(split.outputs[1], inputs["Roughness"])
            tree.links.new(split.outputs[2], inputs["Metallic"])
    inputs["Base Color"].default_value = (*color, 1)
    inputs["Metallic"].default_value = metal
    inputs["Roughness"].default_value = rough
    inputs["Emission"].default_value = (*light, 1)


def twilight_pads():
    """Separate just the three existing cap faces for planar guidance UVs."""
    import bmesh
    import bpy
    from tools.studio import alpha_starbase_maps as maps, alpha_starbase_pads as pads
    from tools.studio.finishes import texture

    # Study 54-B, calibrated GLB X/Z, yaw. IL and XL share the octagon
    # geometry but the latter carries cyan paint. Leave IBDBAY alone.
    frames = {
        "ILPLTFRM": [(-7.179919877, 10.382871901, 135), (7.209875568, 10.382585436, 225)],
        "XLPLTFRM": [(-12.771636856, 10.211288780, 117)],
    }
    deck = maps.pad()
    for group, placements in frames.items():
        cyan = group == "XLPLTFRM"
        mat = bpy.data.materials.new("Cyan Pad" if cyan else "Pad")
        mat.use_nodes = mat.use_backface_culling = True
        shader = mat.node_tree.nodes["Principled BSDF"]
        base = mat.node_tree.nodes.new("ShaderNodeTexImage")
        base.location = (-560, 300)
        base.image = texture(mat.name, maps.half(pads.paint(deck, cyan))[::-1] / 255)
        mat.node_tree.links.new(base.outputs["Color"], shader.inputs["Base Color"])
        pads.illuminate(mat, cyan)
        for level in ("near", "far"):
            collection = bpy.data.collections[level]
            body = collection.objects[f"{group} | Titanium | {level}"]
            bm = bmesh.new()
            bm.from_mesh(body.data)
            caps = sorted((f for f in bm.faces if f.normal.z > 0.99),
                          key=lambda f: f.calc_center_median().x)
            if len(caps) != len(placements):
                raise ValueError(f"Unexpected platform count for {group}")
            for index, (face, frame) in enumerate(zip(caps, placements)):
                obj = body.copy()
                obj.name = f"{group} | {mat.name} | {level} {index}"
                obj.data = bpy.data.meshes.new(obj.name)
                obj.data.from_pydata([v.co[:] for v in face.verts], [], [list(range(len(face.verts)))])
                obj.data.materials.append(mat)
                obj.data.uv_layers.new(name=body.data.uv_layers.active.name)
                collection.objects.link(obj)
                pads.project(obj.data, body.matrix_world, frame, (159.983541, 160))
            bmesh.ops.delete(bm, geom=caps, context="FACES_ONLY")
            bm.to_mesh(body.data)
            bm.free()


def asteroid(materials):
    """Periodic fractured strata and impact bowls, shared by both LODs."""
    import bpy
    from tools.studio.finishes import texture

    n = 1024
    rng = np.random.default_rng(21317)

    def noise(count):
        field = rng.standard_normal((count, count))
        pos = np.arange(n) * count / n
        i = pos.astype(int)
        t = pos - i
        t = t * t * (3 - 2 * t)
        for axis, weight in [(1, t), (0, t[:, None])]:
            field = (1 - weight) * field.take(i, axis) + weight * field.take(
                (i + 1) % count, axis
            )
        return field

    minerals = noise(7)
    height = np.zeros((n, n))
    for k in range(3, 10):
        field = noise(2**k)
        height += (0.55 * field - abs(field)) * 0.65 ** (k - 3)
    for _ in range(340):
        x, y = rng.integers(n, size=2)
        radius = min(38, 3 + rng.exponential(6))
        d = np.arange(-int(radius * 1.4), int(radius * 1.4) + 1)
        r = np.hypot(d[:, None], d) / radius
        bowl = np.maximum(0, 1 - r * r)
        lip = np.exp(-(((r - 0.94) / 0.16) ** 2))
        height[np.ix_((y + d) % n, (x + d) % n)] += (0.32 * lip - bowl) * radius**0.35
    # SHP1 supports vertex normals only. Bake fine relief into the mineral
    # colour too, so the pits and ridges survive in the flight renderer.
    dy, dx = [np.roll(height, 2, axis) - np.roll(height, -2, axis) for axis in (0, 1)]
    light = np.clip(1 + 0.29 * (height - height.mean()) + 1.32 * (dy - dx), 0.19, 1.85)
    ore = np.clip(0.5 + 0.3 * minerals + 0.17 * noise(39), 0, 1)
    colour = [0.27, 0.19, 0.15] + ore[..., None] * [0.26, 0.14, 0.045]
    rock = materials[ROCK] = bpy.data.materials.new(ROCK)
    rock.use_nodes = True
    rock.use_backface_culling = True
    nodes, links = rock.node_tree.nodes, rock.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Metallic"].default_value = 0
    shader.inputs["Roughness"].default_value = 0.93
    albedo = nodes.new("ShaderNodeTexImage")
    albedo.image = texture("Ochre breccia", 0.81 * colour * light[..., None])
    albedo.location = (-600, 300)
    links.new(albedo.outputs[0], shader.inputs["Base Color"])
    pits = nodes.new("ShaderNodeTexImage")
    pits.image = texture(
        "Impact relief",
        np.repeat((0.72 + 0.13 * height)[..., None], 3, axis=2),
        color=False,
    )
    pits.location = (-850, -180)
    bump = nodes.new("ShaderNodeBump")
    bump.location = (-430, -180)
    bump.inputs["Distance"].default_value = 0.12
    bump.inputs["Strength"].default_value = 0.78
    links.new(pits.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs[0], shader.inputs["Normal"])


def polish(materials, name, trim):
    from tools.studio.finishes import linear, rgb, texture

    if name in {"baron_hajod_station", "halley_research", "colony_station"}:
        asteroid(materials)
    for key, tint, metallic, roughness in [
        ("Glass", "101923", 0.12, 0.11),
        (DARK, "495056", 0.76, 0.35),
        (TRIM, trim, 0.67, 0.4),
    ]:
        shader = materials[key].node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*linear(rgb(tint)), 1)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
    glass = materials["Glass"].node_tree.nodes["Principled BSDF"]
    glass.inputs["Alpha"].default_value = 0.95
    glass.inputs["Emission"].default_value = (0.004, 0.008, 0.012, 1)
    for key, tint in [("Drive", "96b6c4"), ("Signal", "df9650")]:
        lamp = materials[key].node_tree.nodes["Principled BSDF"]
        lamp.inputs["Base Color"].default_value = (*linear(rgb(tint)), 1)
        lamp.inputs["Emission"].links[0].from_node.image = texture(
            key + " lamps", np.full((32, 32, 3), rgb(tint))
        )
        lamp.inputs["Emission Strength"].default_value = 1.5


def dress(materials, name, palette=None):
    """Tiled hull plates, fasteners, vents and recessed cabin lights."""
    from tools.studio.finishes import brushed, rgb, texture
    import bpy

    if "Deck" in materials:
        deck_finish(materials["Deck"], name.split("_")[0])
    if name == "colony_station":
        palette = ("605b52", "827662", "736049", "ada086")
    if palette:
        steel, facia, accent, trim = palette
        polish(materials, name, trim)
    else:
        steel, facia = "585754", "767266"
        accent = {
            "frontier_starbase": "76562d",
            "mystery_starbase": "667171",
            "singularity_array": "756e5e",
        }[name]
    y, x = np.mgrid[:1024, :1024]
    grain = brushed(1024)[:, :, 0]
    rng = np.random.default_rng(311)
    p = x % 128
    q = y % 64
    edge = np.minimum.reduce([p, q, 127 - p, 63 - q])
    rivet = ((p % 112 - 8) ** 2 + (q % 48 - 8) ** 2) < 6
    for key, tint, metal in [
        (STEEL, steel, 0.68),
        (FACIA, facia, 0.42),
        (PAINT, accent, 0.5),
    ]:
        mat = materials[key]
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        shader = nodes["Principled BSDF"]
        selector = rng.random((16, 8))[y // 64, x // 128]
        window = (p % 16 > 4) & (p % 16 < 14) & (q > 25) & (q < 33) & (selector < 0.44)
        vent = (
            (p > 16) & (p < 85) & (q > 13) & (q < 51) & (q % 6 < 4) & (selector > 0.79)
        )
        tone = 0.8 + selector * 0.34 + grain * 0.105
        if palette:
            tone *= 0.96 + 0.16 * grain - 0.12 * np.exp(-edge / 5)
        tone[edge == 0] *= 0.34
        tone[edge == 1] *= 1.24
        tone[rivet] *= 0.46
        tone[vent] *= 0.41
        tone[window] = 0.18
        tone[(p > 91) & (p < 119) & (q > 45) & (q < 50) & (selector > 0.53)] *= 1.38
        albedo = tone[:, :, None] * rgb(tint)
        shader.inputs["Base Color"].links[0].from_node.image = texture(
            key + " panels", albedo
        )
        mr = nodes.new("ShaderNodeTexImage")
        mr.location = (-860, -90)
        mr.image = texture(
            key + " surface",
            np.stack(
                [
                    np.ones_like(tone),
                    0.52 + grain * 0.12 + 0.1 * (1 - tone),
                    metal + 0.1 * (tone - 1),
                ],
                axis=2,
            )[::2, ::2],
            color=False,
        )
        split = nodes.new("ShaderNodeSeparateColor")
        split.location = (-430, -60)
        links.new(mr.outputs[0], split.inputs[0])
        links.new(split.outputs[1], shader.inputs["Roughness"])
        links.new(split.outputs[2], shader.inputs["Metallic"])
        if key == FACIA:
            lights = nodes.new("ShaderNodeTexImage")
            lights.location = (-550, -320)
            lit = window & (rng.random((16, 64))[y // 64, x // 16] > 0.42)
            lamps = np.where(
                (selector < 0.17)[:, :, None], rgb("ffc672"), rgb("a6ddd5")
            )
            lights.image = texture("Occupied decks", lamps * lit[:, :, None])
            links.new(lights.outputs[0], shader.inputs["Emission"])
            shader.inputs["Emission Strength"].default_value = 1.6
    if name == "mystery_starbase":
        guide = materials["Amber"].node_tree
        diode = guide.nodes.new("ShaderNodeTexImage")
        diode.image = texture("Threshold lights", np.full((32, 32, 3), rgb("ff9c26")))
        shader = guide.nodes["Principled BSDF"]
        guide.links.new(diode.outputs[0], shader.inputs["Emission"])
        shader.inputs["Emission Strength"].default_value = 2.8
        lamp = materials["Signal"].node_tree.nodes["Principled BSDF"]
        lamp.inputs["Emission"].links[0].from_node.image = texture(
            "Approach beacons", np.full((32, 32, 3), rgb("ff1610"))
        )
        lamp.inputs["Emission Strength"].default_value = 2.2
    for img in list(bpy.data.images):
        if not img.users:
            bpy.data.images.remove(img)


def stage(triangles, direction, width, samples):
    import bpy
    from mathutils import Vector, Matrix
    from tools.studio.author import item

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    if not any(d.use for d in prefs.devices):
        raise RuntimeError("OptiX required")
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_adaptive_sampling = False
    scene.render.resolution_x = width
    scene.render.resolution_y = width * 9 // 16
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    basis, center, span = probe.frame(triangles, direction)

    def xyz(v):
        return Vector((v[0], -v[2], v[1]))

    if not scene.camera:
        cam = bpy.data.cameras.new("Survey")
        scene.camera = item("Survey", cam, scene.collection)
        cam.type = "ORTHO"
        cam.clip_end = 50000
        for label, v, power, color in [
            ("Key", (-0.45, 0.85, 0.65), 4.25, (1, 0.88, 0.72)),
            ("Fill", (1, 0.32, 0.1), 1.65, (0.61, 0.76, 1)),
            ("Rim", (0.1, 0.42, -1), 6, (0.66, 0.85, 1)),
        ]:
            lamp = bpy.data.lights.new(label, "SUN")
            lamp.energy = power
            lamp.angle = 0.15
            lamp.color = color
            obj = item(label, lamp, scene.collection)
            obj.rotation_euler = xyz(v).to_track_quat("Z", "Y").to_euler()
        scene.world = bpy.data.worlds.new("Midnight")
        scene.world.use_nodes = True
        nodes = scene.world.node_tree.nodes
        links = scene.world.node_tree.links
        mix = nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = (0.225, 0.28, 0.35, 1)
        mix.inputs[2].default_value = (0.009, 0.015, 0.028, 1)
        links.new(nodes.new("ShaderNodeLightPath").outputs[0], mix.inputs[0])
        links.new(mix.outputs[0], nodes["Background"].inputs[0])
    scene.camera.data.ortho_scale = span
    scene.camera.location = xyz(center + 2 * span * basis[2])
    scene.camera.rotation_euler = (
        Matrix([xyz(v) for v in basis]).transposed().to_euler()
    )
    return scene


def render(scene, dest):
    import bpy

    scene.render.filepath = str(dest)
    bpy.ops.render.render(write_still=True)


def prepare_export():
    """Keep Cycles bump in the saved source. SHP1 uses the shaded albedo."""
    import bpy

    rock = bpy.data.materials.get(ROCK)
    if rock:
        tree = rock.node_tree
        normal = tree.nodes["Principled BSDF"].inputs["Normal"]
        tree.links.remove(normal.links[0])


def worker(name, action):
    import bpy
    from tools.studio import author, library

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    out.mkdir(parents=True, exist_ok=True)
    with probe.retail() as entries:
        parts = probe.assemble(entries, spec["reference"], textured=action == "compare")
    ref = probe.triangles(parts)
    if action == "compare":
        for side in ("retail", "study"):
            if side == "retail":
                probe.preview(parts)
                geometry = ref
            else:
                bpy.ops.wm.open_mainfile(
                    filepath=str(out / "source.blend"), use_scripts=False
                )
                geometry = ref / SCALE
            for key, direction in probe.VIEWS.items():
                scene = stage(geometry, direction, 1280, 12)
                render(scene, PRIVATE / f"{name}_{side}_{key}.png")
        return
    from tools.studio.finishes import FINISHES

    FINISHES["Amber"] = ("ff9c26", 0.15, 0.24)
    FINISHES["Deck"] = ("788796", 0.49, 0.63)
    author.make_source(
        spec,
        lambda fine: build(parts, fine),
        {m: SCALE / 32 if m == "Deck" else 0.63 for m in spec["required_materials"]},
        lambda mats: dress(mats, name),
    )
    station_glass(name)
    if name == "mystery_starbase":
        twilight_pads()
    if name == "frontier_starbase":
        from tools.studio.starbase_docks import register

        register(name, parts)
    view = {
        "frontier_starbase": (1, 0.46, 0.39),
        "mystery_starbase": (0.24, 0.51, 1),
        "colony_station": (0.91, 0.66, 0.56),
        "singularity_array": (0.84, 0.58, 0.41),
    }[name]
    scene = stage(ref / SCALE, view, 3840, 128)
    if action == "draft":
        render(stage(ref / SCALE, view, 1280, 8), PRIVATE / (name + ".png"))
        return
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    render(scene, out / "review.png")
    prepare_export()
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))


def compare(name):
    from PIL import Image, ImageDraw, ImageFont

    sheet = Image.new("RGB", (2560, 3040), "#101926")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=30)
    for col, side in enumerate(("retail", "study")):
        label = ("Decoded Retail", "4K Remaster")[col]
        draw.text(
            (col * 1280 + 30, 16),
            label + "   /   " + name.replace("_", " ").title(),
            font=font,
        )
        for i, key in enumerate(probe.VIEWS):
            with Image.open(PRIVATE / f"{name}_{side}_{key}.png") as frame:
                y = 72 + i * 742
                sheet.paste(frame, (1280 * col, y))
                draw.text(
                    (1280 * col + 30, y + 15), key.upper(), font=font, fill="#80c6cb"
                )
    sheet.save(PRIVATE / f"wave20b_{name}_compare.png")


def clean_review(path):
    from PIL import Image

    with Image.open(path) as image:
        clean = Image.frombytes("RGB", image.size, image.tobytes())
    clean.save(path)


def main(action, *names):
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub, library

    if action not in ("draft", "build", "compare"):
        raise ValueError(action)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    for name in names or STATIONS:
        spec = library.specification(name)
        with (PRIVATE / f"{name}_{action}.log").open("w") as log:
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
                    name,
                    action,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        if action == "compare":
            compare(name)
        if action == "build":
            out, _ = library.audited(spec, library.BUNDLED)
            scrub.clean(out / "source.blend")
            clean_review(out / "review.png")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        import argparse

        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("action", choices=("draft", "build", "compare"))
        parser.add_argument(
            "names", nargs="*", metavar="STUDY", help=", ".join(STATIONS)
        )
        args = parser.parse_args()
        for name in args.names:
            if name not in STATIONS:
                parser.error(f"Unknown study {name!r}")
        main(args.action, *args.names)

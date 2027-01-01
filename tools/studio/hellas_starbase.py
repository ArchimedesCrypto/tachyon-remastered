"""Hellas. Run python -m tools.studio.hellas_starbase build or score."""

from math import cos, sin, tau
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.liberty_starbase import Disputed, main, probe


class Hellas(Disputed):
    def place(self, part):
        super().place(dict(part, key=part["key"].removeprefix("GD")))

    def hub(self, middle):
        rows = (
            [(-110, 308, 85), (0, 392, 82), (110, 278, 158)]
            if middle
            else [(-122, 190, 130), (-48, 328, 238), (0, 368, 240), (122, 278, 158)]
        )

        # Eight separate casings around the hollow transfer chamber.
        def corners(y, r, w):
            return [
                (x, y, z)
                for x, z in [
                    (-r, -w),
                    (-w, -r),
                    (w, -r),
                    (r, -w),
                    (r, w),
                    (w, r),
                    (-w, r),
                    (-r, w),
                ]
            ]

        for i in range(8):
            if i == 2 and not middle and self.origin[1] < 0:
                # Negative-Z leg runs into the lower hub on the diagonal.
                continue

            def sector(y, r, w):
                a = corners(y, r, w)
                b = corners(y, r - 35, w * 0.88)
                j = (i + 1) % 8
                return [a[i], a[j], b[j], b[i]]

            self.loft(
                "Titanium" if middle else "Ceramic", [sector(*row) for row in rows]
            )
            if self.fine:
                for a, b in zip(rows, rows[1:]):
                    self.beam("Pearl", sector(*a)[0], sector(*b)[0], 4, 4)
                for j in range(10):
                    a, b = map(np.array, sector(*rows[1])[:2])
                    d = (b - a) / 10
                    self.beam(
                        "Drive" if j % 3 else "Ink",
                        a + (j + 0.1) * d,
                        a + (j + 0.8) * d,
                        6,
                        6,
                    )
        self.turn("Ink", [(-110, 188), (110, 225)], 8)
        self.turn("Lagoon", [(50, 225), (78, 262), (90, 261)], 8)

    def leg(self, opened):
        if not opened:
            self.matrix = self.matrix @ probe.rotation((45, 0, 0))
        # Heel, knee and diagonal toe. The runway version splits the heel
        # around a clear 144 unit aisle with two stowed shutters.
        profile = [
            (-344, 187, 85),
            (-222, 65, 90),
            (-75, 97, 80),
            (11, 123, 37),
            (-1, 187, 87),
        ]
        if opened:
            for side in (-1, 1):
                self.loft(
                    "Ceramic",
                    [
                        [
                            (side * (w - 11 * d), y, z)
                            for z, y, w in [
                                (-362, 73, 86),
                                (-222, 65, 90),
                                (68, 99, 87),
                                (0, 187, 87),
                                (-344, 187, 85),
                            ]
                        ]
                        for d in [0, 1]
                    ],
                )
            self.housing("Ceramic", [(161, 85, -360, 7), (187, 85, -344, -1)])
            self.housing("Deck", [(64, 86, -362, 67), (73, 86, -362, 67)])
            self.box("Ink", (0, 116, -360), (165, 86, 4))
            for side in (-1, 1):
                self.box("Drive", (side * 52, 74, -146), (2, 1, 412))
                self.box("Lagoon", (side * 73, 117, 12), (7, 84, 19))
                if self.fine:
                    for i in range(14):
                        z = -341 + i * 29
                        self.box("Pearl", (side * 69, 117, z), (4, 86, 3))
                        self.box("Signal", (side * 66, 122, z), (2, 23, 2))
                        self.box("Pearl", (side * 42, 74, z), (7, 1, 3))
                        self.box("Titanium", (side * 38, 159, z), (72, 3, 7))
        else:
            self.loft(
                "Ceramic", [[(s * x, y, z) for z, y, x in profile] for s in (-1, 1)]
            )
        self.housing("Lagoon", [(186, 87, -147, -1), (238, 55, -121, -28)])
        self.box("Glass", (0, 226, -72), (120, 7, 80))
        root = (
            [(-75, 80, 52, 63), (0, 87, 51, 64), (67, 87, 3, 74)]
            if opened
            else [(-75, 80, 97, 184), (0, 87, 51, 187)]
        )
        self.loft(
            "Titanium",
            [
                [(-w, b, z), (w, b, z), (w, t, z), (-w, t, z)]
                for z, w, b, t in root + [(389, 33, -233, -217), (396, 32, -238, -231)]
            ],
        )
        if self.fine:
            for side in (-1, 1):
                self.beam("Pearl", (side * 85, 184, 0), (side * 33, -217, 389), 4, 5)
                self.beam("Ink", (side * 89, 116, -214), (side * 89, 116, -5), 6, 21)
                for i in range(11):
                    f = i / 11
                    self.box("Drive", (side * 92, 116, -204 + i * 18), (2, 5, 9))
                    self.beam(
                        "Lagoon",
                        (side * (86 - 53 * f), 171 - 398 * f, 8 + 381 * f),
                        (side * (85 - 53 * f), 70 - 292 * f, 9 + 380 * f),
                        6,
                        9,
                    )
                self.box("Signal", (side * 49, 239, -77), (6, 2, 54))

    def module(self, key):
        if key in ("GDMID", "GDMAIN"):
            self.hub(key == "GDMID")
        elif key in ("GDLEGC", "GDLEGO"):
            self.leg(key == "GDLEGO")
        elif key == "GDARM":
            self.loft(
                "Titanium",
                [
                    [
                        (x, y, z)
                        for x, y in [(-431, -4), (431, -21), (408, 21), (-431, 21)]
                        for z in [s * (27 if x < 0 else 65)]
                    ]
                    for s in (-1, 1)
                ],
            )
            if self.fine:
                for j in range(20):
                    x = -410 + j * 42
                    self.box("Lagoon", (x, 21, 0), (32, 3, 46 + 3.7 * j))
                    self.box("Drive", (x, 23, 0), (18, 2, 4))
        elif key == "GDPLT":
            self.turn(
                "Ceramic",
                [(-47, 67), (-24, 60), (2, 96), (3, 133), (47, 133)],
                8,
                angle=tau / 16,
            )
            self.turn("Lagoon", [(0, 129), (7, 133)], 8, angle=tau / 16)
            if self.fine:
                for i in range(8):
                    a = i * tau / 8
                    self.beam(
                        "Pearl",
                        (122 * cos(a), 6, 122 * sin(a)),
                        (122 * cos(a), 46, 122 * sin(a)),
                        4,
                        6,
                    )
                    for j in range(-3, 4):
                        self.box(
                            "Drive",
                            (
                                123 * cos(a) + j * 11 * sin(a),
                                34,
                                123 * sin(a) - j * 11 * cos(a),
                            ),
                            (5, 3, 5),
                        )
        elif key == "GDTWR":
            for x, z, y in [
                (-27, -8, -29),
                (12, -27, -106),
                (-11, 23, -63),
                (24, 15, 45),
            ]:
                self.turn("Titanium", [(y, 6), (y + 8, 15), (106, 18)], 6, (x, 0, z))
                if self.fine:
                    self.turn("Lagoon", [(y + 12, 16), (y + 21, 16)], 6, (x, 0, z))
        elif key.startswith("BCN"):
            self.box("Drive" if "WNP" in key else "Signal", (0, 0, 0), (30, 30, 1))
        elif key == "GDRNWY":
            for i in range(4):
                x = 80 - i * 7
                for j in (-1, 1):
                    self.beam(
                        "Signal",
                        (x + j * 10, 72 + i * 10, -x + j * 10),
                        (x, 76 + i * 10, -x),
                        2,
                        2,
                    )
        else:
            raise ValueError(key)


if __name__ == "__main__":
    main("hellas_starbase", Hellas, ("435367", "a7b6ba", "197c81", "dfd9bc"), __file__)

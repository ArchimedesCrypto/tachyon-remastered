"""Industrial and Hera exteriors. Run python -m tools.studio.ocf_wave55_bases_a [study ...].

Only part frames and dimensional measurements cross into the CAD recipes.
Retail triangles and palette samples are transient survey data.
"""

from math import cos, sin, tau
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tools.studio import library, ocf_probe as probe  # noqa: E402
from tools.studio import ocf_industrial_stations as industrial  # noqa: E402
from tools.studio import ocf_sol_extra_stations as sol  # noqa: E402
from tools.studio import ocf_starbases_a, ocf_starbases_b as base  # noqa: E402
from tools.studio.ocf_starbases_b import DARK, FACIA, PAINT, SCALE, STEEL, TRIM  # noqa: E402

STATIONS = {
    "independent_shipyard": ("SHIPYRD3", 101, ("58544d", "81796c", "967245", "c3b597")),
    "independent_construction": (
        "CONSTRC1",
        119,
        ("555352", "827d73", "898158", "c5b69b"),
    ),
    "pirate_landing_platform": ("PLTFRM1", 1, ("444449", "686968", "95805a", "a2a6a4")),
    "galspan_space_station": ("GSTATN1", 31, ("50505a", "737983", "696e80", "c0c9d8")),
}
DECK = 31.867462158
FINISHES = [STEEL, FACIA, PAINT, DARK, TRIM, "Drive", "Signal", "Glass"]


def specification(name):
    # Standalone contract until the shared catalog incorporates this set.
    stem = STATIONS[name][0]
    anchors = {
        "SHIPYRD3": {"origin": (0, 0, 0)},
        "CONSTRC1": {"launch": (497.044189, 560.567108, -121.316727)},
        "GSTATN1": {"berth": (0, 334.042664, 0)},
        "PLTFRM1": {"berth": (0, 31.206055, 0)},
    }[stem]
    return dict(
        library.specification("orbital_shipyard"),
        id=name,
        label=name.replace("_", " ").title(),
        reference=stem + ".OCF",
        required_materials=FINISHES,
        anchors={k: [x / SCALE for x in v] for k, v in anchors.items()},
    )


def construction(entries):
    """Study 55-1: retain each BJOINT90 parent and use the sole panel foot."""
    config = probe.config(entries["CONSTRC1.OCF"])
    models = {}
    for _, (alias, file, palette, *_) in config["PAKS"]:
        pak = entries[file.upper()]
        models[alias.upper()] = probe.model(pak, {})
    parts = {}
    for i in range(119):
        fields = dict(config[f"PART_{i:02d}"])
        key = fields["PAK"][0].upper()
        meshes, sockets, textures = models[key]
        matrix = probe.rotation(fields["ANGLES"]) * fields["SCALE"][0]
        origin = np.zeros(3)
        if "ATTACH" in fields:
            parent, a, b = fields["ATTACH"]
            source = parts[parent.upper()]
            if i in (22, 25, 28, 31):
                if (source["key"], key, a, b, len(sockets)) != (
                    "BCON_BJOINT90",
                    "BCON_IPANEL",
                    1,
                    1,
                    1,
                ):
                    raise ValueError("Unexpected panel link")
                b = 0
            origin = source["sockets"][a] - matrix @ sockets[b]
        parts[fields["NAME"][0].upper()] = dict(
            key=key,
            fields=fields,
            origin=origin,
            matrix=matrix,
            meshes=meshes,
            sockets=origin + sockets @ matrix.T,
            textures=textures,
        )
    ref = probe.triangles(parts).reshape(-1, 3)
    if not np.allclose(
        [ref.min(0), ref.max(0)],
        [[-964.781, -466.407, -1625.138], [985.36, 1468.938, 495.829]],
        atol=0.002,
    ):
        raise ValueError("Unexpected construction envelope")
    return parts


def survey(name, textured=False):
    stem, count, _ = STATIONS[name]
    with probe.retail() as entries:
        parts = (
            construction(entries)
            if stem == "CONSTRC1"
            else probe.assemble(entries, stem + ".OCF")
        )
        if len(parts) != count:
            raise ValueError("Unexpected assembly")
        if textured:
            # Only survey placed aliases. GSTATN1 also lists unused prototype
            # GALSTA03 with an overlong texture stream.
            used = {p["key"] for p in parts.values()}
            for _, (alias, file, palette, *_) in probe.config(entries[stem + ".OCF"])[
                "PAKS"
            ]:
                if alias.upper() in used:
                    pal = entries[palette.upper()]
                    maps = probe.pixels(
                        entries[file.upper()], pal.read(pal.size - 768, 768)
                    )
                    samples = [im.reshape(-1, 3) for _, im in maps]
                    if samples:
                        print(
                            alias,
                            "median RGB",
                            np.median(np.concatenate(samples), axis=0),
                        )
    return parts


def corners():
    """Study 54-B platform A and B. Partition each elbow into two flush bars."""
    for left, right, back, front, widths, depths in sol.PLATFORM:
        for (x, end_x), width in zip((left, right), widths):
            for (z, end_z), depth in zip((back, front), depths):
                bend_x = x + np.sign(end_x - x) * width
                bend_z = z + np.sign(end_z - z) * depth
                yield x, z, end_x, bend_z
                yield x, bend_z, bend_x, end_z


class Yard(sol.Sol):
    def hera(self, key):
        if key == "GALSTA4":
            ocf_starbases_a.galspan(self, key)
            self.loft(
                "Glass",
                [
                    [
                        (r * sin(a), y, 252.9 - r * cos(a))
                        for y, r in [(-1, 333), (15, 333), (15, 328), (-1, 328)]
                    ]
                    for a in np.linspace(-0.30, 0.30, 9 if self.fine else 5)
                ],
            )
        elif key == "GALSTA1B":
            self.turn(
                FACIA,
                [
                    (-109, 81),
                    (-90, 116),
                    (-70, 116),
                    (-19, 67),
                    (19, 67),
                    (70, 116),
                    (90, 116),
                    (109, 81),
                ],
                12,
            )
            for sign in (-1, 1):
                self.turn("Glass", [(sign * 73, 116.5), (sign * 87, 116.5)], 12)
                if self.fine:
                    for y, r in [(69, 116), (90, 117), (103, 94)]:
                        self.turn(TRIM, [(sign * (y - 1), r), (sign * (y + 1), r)], 12)
                    for i in range(12):
                        a = tau * i / 12
                        self.beam(
                            STEEL,
                            (67 * cos(a), sign * 16, 67 * sin(a)),
                            (116 * cos(a), sign * 73, 116 * sin(a)),
                            5,
                            5,
                        )
                        self.box(
                            "Drive", (116 * cos(a), sign * 81, 116 * sin(a)), (3, 6, 3)
                        )
            self.turn(DARK, [(-15, 68), (15, 68)], 12)
        elif key == "GALRM2":
            self.loft(
                STEEL,
                [
                    [
                        (x, y, z)
                        for y, z in [
                            (-h, -w * 0.72),
                            (-h, w * 0.72),
                            (0, w),
                            (h, w * 0.72),
                            (h, -w * 0.72),
                            (0, -w),
                        ]
                    ]
                    for x, h, w in [
                        (-453, 34, 41),
                        (-254, 47, 52),
                        (0, 51, 68),
                        (254, 47, 52),
                        (453, 34, 41),
                    ]
                ],
            )
            for s in (-1, 1):
                self.beam(PAINT, (0, s * 61, 0), (235, s * 50, 0), 12, 9)
                self.beam(PAINT, (0, s * 61, 0), (-235, s * 50, 0), 12, 9)
                if self.fine:
                    for x in range(-390, 391, 30):
                        w = 68 - abs(x) * 0.06
                        self.box(DARK, (x, 0, s * w), (24, 11, 3))
                        self.box("Drive", (x, 0, s * (w + 2)), (17, 3, 2))
                        self.box(TRIM, (x, 0, 0), (3, 97 - abs(x) * 0.06, 2 * w))
        elif key == "GALSTA5B":
            self.turn(STEEL, [(-23, 121), (8, 132), (29, 132)], 12)
            for i in range(6):
                a = tau * (i + 0.5) / 6

                def fork(r, y, w):
                    return (r * cos(a) - w * sin(a), y, r * sin(a) + w * cos(a))

                self.loft(
                    FACIA,
                    [
                        [
                            fork(r, y, w)
                            for y, w in [(h, -b), (h, b), (h + 22, b), (h + 22, -b)]
                        ]
                        for r, h, b in [(90, -11, 55), (126, 7, 41), (248, 123, 21)]
                    ],
                )
                if self.fine:
                    for w in (-14, 14):
                        self.beam(TRIM, fork(124, 28, w), fork(247, 144, w), 6, 6)
                    self.beam("Drive", fork(137, 41, 0), fork(231, 130, 0), 4, 4)
        elif key in ("GALSTA4B", "GALSTA45"):
            self.turn(
                STEEL,
                [
                    (-205, 73),
                    (-192, 67),
                    (-176, 40),
                    (-162, 40),
                    (-158, 52),
                    (-116, 52),
                    (-99, 34),
                    (-22, 34),
                    (-2, 67),
                    (84, 53),
                    (99, 40),
                ],
                6,
            )
            self.turn("Glass", [(-151, 53), (-123, 53)], 6)
            self.turn(FACIA, [(9, 66), (68, 57)], 6)
            if self.fine:
                for h, r in [
                    (-196, 71),
                    (-164, 42),
                    (-152, 54),
                    (-124, 54),
                    (-91, 35),
                    (-33, 35),
                    (8, 67),
                    (67, 58),
                ]:
                    self.turn(TRIM, [(h, r), (h + 3, r)], 6)
                for i in range(6):
                    a = i * tau / 6
                    self.beam(
                        PAINT,
                        (65 * cos(a), 5, 65 * sin(a)),
                        (55 * cos(a), 79, 55 * sin(a)),
                        5,
                        5,
                    )
                    for j in range(7):
                        r = 66 - j * 1.4
                        self.box(
                            "Drive", (r * cos(a), 13 + 8 * j, r * sin(a)), (4, 3, 4)
                        )
            if key == "GALSTA4B":
                for i in range(6):
                    a = tau * i / 6
                    self.loft(
                        PAINT,
                        [
                            [
                                (r * cos(b), h, r * sin(b))
                                for r, h in [
                                    (100, -48),
                                    (143, -61),
                                    (184, -36),
                                    (184, -17),
                                    (143, 42),
                                    (100, 12),
                                ]
                            ]
                            for b in (a - 0.408, a + 0.408)
                        ],
                    )
            else:
                # Independent aerials on the three paired outer spires.
                for x, z, h, r in [
                    (-17, 9, 188, 10),
                    (-9, -13, 206, 8),
                    (18, 2, 180, 12),
                    (1, 22, 120, 4),
                ]:
                    self.turn(PAINT, [(96, r), (h - 5, r), (h, 0.6 * r)], 6, (x, 0, z))
                    self.turn(
                        TRIM,
                        [(h, 2), (h + (0.42 * h if x == 18 else 20), 0.9)],
                        6,
                        (x, 0, z),
                    )
                    if self.fine:
                        self.turn(DARK, [(h - 12, r + 1), (h - 7, r + 1)], 8, (x, 0, z))
                self.box("Signal", (18, 256, 2), (4, 3, 4))
        elif key == "BEACNRED":
            self.box(STEEL, (0, 8, 0), (1.5, 16, 1))
            self.box("Signal", (0, 17, 0), (4, 4, 1))
        elif key == "GLPD01":
            self.turn(DARK, [(-0.18, 39.7), (0, 39.7)], 6)
            # Study 54-B, six banks of four cyan approach lamps.
            for x, z, dx, dz in [
                (-0.075, -21.190, 0, -3.565),
                (-19.123, -11.062, -3.103, -1.755),
                (-19.256, 10.675, -3.148, 1.674),
                (-0.122, 21.201, -0.031, 3.565),
                (19.042, 11.234, 3.087, 1.782),
                (18.933, -11.364, 3.087, -1.782),
            ]:
                for j in range(4):
                    a, b = x + j * dx, z + j * dz
                    self.loft(
                        "Drive",
                        [
                            [
                                (a + u * dz + v * dx, y, b - u * dx + v * dz)
                                for u, v in [
                                    (-0.71, -0.39),
                                    (0.71, -0.39),
                                    (0.71, 0.39),
                                    (-0.71, 0.39),
                                ]
                            ]
                            for y in (-0.05, 0.030548)
                        ],
                    )
            if self.fine:
                self.turn(
                    TRIM,
                    [(-0.1, 18), (0.02, 18), (0.02, 17), (-0.1, 17)],
                    24,
                    loop=True,
                )
        else:
            raise ValueError(key)

    def runway(self, green):
        # Inlaid top skin. The emissive faces share edges with the asphalt.
        self.square(STEEL, [(-0.006, 175), (DECK - 0.2, 165)])
        bars = list(corners())
        xs = sorted({-60, 60, *(v for bar in bars for v in bar[::2])})
        zs = sorted({-60, 60, *(v for bar in bars for v in bar[1::2])})
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(zs, zs[1:]):
                lit = any(
                    min(x, u) <= a
                    and b <= max(x, u)
                    and min(z, v) <= c
                    and d <= max(z, v)
                    for x, z, u, v in bars
                )
                self.raw(
                    "Signal" if lit else DARK,
                    [(a, DECK, c), (a, DECK, d), (b, DECK, d), (b, DECK, c)],
                    [(0, 1, 2, 3)],
                )
        for i in range(4):
            angle = i * tau / 4

            def local(x, y, z):
                return (
                    x * cos(angle) - z * sin(angle),
                    y,
                    z * cos(angle) + x * sin(angle),
                )

            self.loft(
                FACIA,
                [
                    [local(x, y, z) for x, z in outline]
                    for y, outline in [
                        (
                            0,
                            [
                                (67, 174),
                                (134, 210.32),
                                (161, 190),
                                (145, 148),
                                (190, 161),
                                (210.32, 134),
                                (174, 67),
                            ],
                        ),
                        (
                            DECK,
                            [
                                (69, 162),
                                (117, 148),
                                (134, 130),
                                (128, 128),
                                (130, 134),
                                (148, 117),
                                (162, 69),
                            ],
                        ),
                    ]
                ],
            )
            self.beam(TRIM, local(-65, 30.3, 65), local(65, 30.3, 65), 3, 3)
            self.beam(PAINT, local(75, 29.35, 80), local(137, 29.35, 80), 5, 5)
            if self.fine:
                for j in range(11):
                    x = 76 + j * 5
                    self.beam(DARK, local(x, 30.9, 78), local(x + 4, 30.9, 82), 2, 2)
                self.beam("Glass", local(-110, 16, 170.5), local(110, 16, 170.5), 3, 3)
                for s in (-1, 1):
                    for j in range(6):
                        self.beam(
                            TRIM,
                            local(s * (20 + j * 6), 31, 97),
                            local(s * (20 + j * 6), 31, 154),
                            1.2,
                            1.5,
                        )
        self.turn("Glass", [(29, 92), (31.8, 92), (31.8, 88), (29, 88)], 48, loop=True)
        for sign in (-1, 1):
            for z in (103.69, 114.58, 125.49, 136.42, 147.37, 158.46):
                self.box(
                    "Signal" if green else "Drive",
                    (-0.15, 31.8, sign * z - 0.011),
                    (16.49, 0.2576, 8.53),
                )
            self.box("Drive", (sign * 110, 31.8, 0), (3, 0.2, 34))
        if self.fine:
            for j in range(80):
                a = tau * j / 80
                r = 96
                self.beam(
                    TRIM,
                    (r * cos(a), 31.3, r * sin(a)),
                    ((r + 3) * cos(a), 31.3, (r + 3) * sin(a)),
                    1.1,
                    1.1,
                )
            for r in (70, 85, 151):
                self.turn(
                    DARK,
                    [(31, r), (31.8, r), (31.8, r - 1), (31, r - 1)],
                    96,
                    loop=True,
                )

    def works(self, key, lo, hi):
        if key.startswith(("BCHUN", "BJOINT", "BNODE", "BGEN", "BFLAP")):
            key = "I" + key[1:]
        if key in ("ILPLTFR2", "BPLTFRM1"):
            self.runway(key == "ILPLTFR2")
        elif key == "BINDRING":
            self.turn(
                STEEL,
                [(-260, 618), (-230, 618), (-230, 584), (-260, 584)],
                5,
                angle=-tau / 4,
                loop=True,
            )
            for i in range(5):
                a = i * tau / 5 - tau / 4

                def pt(r, y, w):
                    return (r * cos(a) - w * sin(a), y, r * sin(a) + w * cos(a))

                self.loft(
                    FACIA,
                    [
                        [pt(r, y, w) for r, w in ((s, -39), (t, -39), (t, 39), (s, 39))]
                        for y, s, t in ((-251, 496, 558), (0, 216, 270))
                    ],
                )
                self.beam(STEEL, pt(525, -243, 0), pt(595, -243, 0), 23, 23)
                if self.fine:
                    for w in (-32, 32):
                        self.beam(TRIM, pt(547, -241, w), pt(266, 0, w), 10, 10)
                    self.box("Drive", pt(575, -231, 0), (10, 5, 10))
            if self.fine:
                self.turn(
                    PAINT,
                    [(-255, 619), (-248, 619), (-248, 608), (-255, 608)],
                    5,
                    angle=-tau / 4,
                    loop=True,
                )
        elif key == "BORATWR":
            self.turn(
                STEEL,
                [(0, 28), (219, 52), (230, 317.6), (310, 297), (382, 110), (433, 90)],
                5,
                angle=-tau / 4,
            )
            self.turn("Glass", [(260, 312), (294, 303)], 5, angle=-tau / 4)
            if self.fine:
                for y, r in ((220, 55), (241, 317), (306, 301), (387, 111)):
                    self.turn(TRIM, [(y, r), (y + 5, r - 1)], 5, angle=-tau / 4)
                for i in range(5):
                    a = tau * i / 5 - tau / 4
                    self.beam(
                        PAINT,
                        (298 * cos(a), 310, 298 * sin(a)),
                        (110 * cos(a), 384, 110 * sin(a)),
                        13,
                        13,
                    )
                    self.box("Signal", (300 * cos(a), 308, 300 * sin(a)), (9, 7, 9))
        elif key == "GIRDER":
            self.loft(
                STEEL,
                [[(-7.6, 9, z), (8.6, 9, z), (0.5, -7.7, z)] for z in (-196.7, 195.2)],
            )
            if self.fine:
                for z in range(-180, 181, 24):
                    self.beam(TRIM, (-8, 9, z), (8, 9, z + 17), 2, 2)
        elif key == "HBCRANE":
            self.box(STEEL, (0, 2, 0), (14.5, 4, 8.4))
            self.box(DARK, (0, -3, 0), (6, 8, 8))
            self.loft(
                STEEL,
                [[(-7, 3, z), (6, 3, z), (6, 6, z), (-7, 16, z)] for z in (-2, 2)],
            )
            self.beam(STEEL, (-6, 15, 0), (-6, 3, 0), 2, 4)
            self.beam(PAINT, (4, 4, 0), (18, 41, 0), 1.55, 1.55)
            self.box("Signal", (18, 39, 0), (2, 4, 2))
            if self.fine:
                self.beam(TRIM, (17, 38, 0), (17, 32, 0), 0.6, 0.6)
                self.box(DARK, (17, 32, 0), (3, 3, 3))
        elif key == "CRANE1":
            self.turn(STEEL, [(-5.3, 1), (-2, 2.7), (0, 2.7)], 8)
            if self.fine:
                self.box(PAINT, (0, -2, 0), (5.4, 1, 2))
        elif key == "IPANEL":
            self.loft(
                PAINT,
                [
                    [
                        (x + w, y, z)
                        for w, z in [(-r, 4 - d), (r, 4 - d), (r, 4 + d), (-r, 4 + d)]
                    ]
                    for x, y, r, d in [
                        (-5, -5, 0.65, 16),
                        (4, 6, 2, 22),
                        (10, 18, 5, 26),
                        (19, 30, 5, 26),
                        (28, 39, 2, 22),
                        (34, 51, 0.65, 14),
                    ]
                ],
            )
            if self.fine:
                for z in (-13, 4, 21):
                    self.beam(TRIM, (-4, -4, z), (34, 51, z), 2, 2)
                self.beam("Drive", (12, 16, 4), (22, 29, 4), 2, 31)
        elif key == "IRACK":
            self.box(STEEL, (0, 3, 4), (3.6, 6, 52))
            for z in (-17, 25):
                self.box(TRIM, (0, 19, z), (3, 37, 5))
                if self.fine:
                    self.box(DARK, (0, 9, z), (4, 8, 9))
        elif key == "IGENMID":
            self.box(STEEL, (0, 0, 12), (251, 59, 182))
            self.loft(
                PAINT,
                [
                    [
                        (x, y, z)
                        for x, y in [
                            (-79, -30),
                            (-16, -66),
                            (16, -66),
                            (79, -30),
                            (79, 30),
                            (16, 66),
                            (-16, 66),
                            (-79, 30),
                        ]
                    ]
                    for z in (103, 133)
                ],
            )
            self.box("Drive", (0, 0, 136), (19, 96, 6))
            if self.fine:
                for x in range(-105, 106, 21):
                    self.box(DARK, (x, 0, 6), (6, 62, 159))
        elif key == "GENCAP":
            self.loft(
                STEEL,
                [
                    [
                        (cx + rx * cos(a * tau / 10), y, cz + rz * sin(a * tau / 10))
                        for a in range(10)
                    ]
                    for y, cx, cz, rx, rz in [
                        (-302, -53, 35, 92, 130),
                        (-265, -34, 8, 137, 162),
                        (-207, 0, -23, 189, 197),
                        (-142, 0, 9, 142, 165),
                    ]
                ],
            )
            for s in (-1, 1):
                self.turn(
                    PAINT,
                    [(-332.7 if s == 1 else -313, 4), (-271, 52)],
                    6,
                    (s * 53 - 42, 0, 49),
                )
            if self.fine:
                for y, r in [(-221, 183), (-200, 189)]:
                    self.turn(DARK, [(y, r), (y + 7, r)], 8, (0, 0, -20))
        elif key == "IPLATFM":
            self.box(STEEL, (lo + hi) / 2, hi - lo)
            if self.fine:
                for z in (-67, 67):
                    self.box(DARK, (-6, 0, z), (120, 24, 8))
                    self.box(TRIM, (-6, 12, z), (80, 1, 2))
                for x in range(-55, 50, 14):
                    self.box(PAINT, (x, 11, 0), (6, 2, 119))
        elif key == "IGENTOP":
            self.box(STEEL, (0, -75, 0), (271, 150, 250))
            self.loft(
                FACIA,
                [
                    [(x, y, z) for x, z in [(-w, -d), (w, -d), (w, d), (-w, d)]]
                    for y, w, d in [(0, 136, 125), (134, 136, 78), (166, 136, 8)]
                ],
            )
            for s in (-1, 1):
                self.loft(
                    PAINT,
                    [
                        [
                            (s * 55 + x, y, z)
                            for x, z in [(-20, -d), (20, -d), (20, d), (-20, d)]
                        ]
                        for y, d in [(0, 175), (185, 98), (239, 75), (262, 41)]
                    ],
                )
                if self.fine:
                    for y in range(-120, 0, 21):
                        self.box(TRIM, (s * 136, y, 0), (4, 5, 215))
                    self.box("Drive", (s * 55, 262, 0), (8, 3, 56))
            self.loft(
                STEEL,
                [
                    [(x, y, z) for y, z in [(0, 95), (0, 235), (28, 220), (104, 85)]]
                    for x in (-14, 14)
                ],
            )
            self.box(DARK, (0, 171, 0), (145, 61, 71))
        elif key == "IRESRCH":
            self.box(FACIA, (34, 73, 23), (344, 268, 342))
            self.box(STEEL, (0, -130, -21), (412, 138, 440))
            self.box(STEEL, (-316, -144, -9), (232, 110, 280))
            self.box(DARK, (-390, -74, -9), (385, 27, 280))
            self.loft(
                STEEL,
                [
                    [
                        (x, y, z)
                        for y, z in [
                            (-11, -148),
                            (-11, -382),
                            (23, -382),
                            (57, -278),
                            (57, -148),
                        ]
                    ]
                    for x in (-206, 206)
                ],
            )
            self.box(FACIA, (0, 90, -210), (412, 68, 138))
            self.box(PAINT, (0, 194, 261), (412, 34, 150))
            self.box(FACIA, (13, -115, 243), (182, 169, 49))
            self.box(FACIA, (13, 125, 230), (182, 103, 75))
            self.box(STEEL, (236, 64, -14), (75, 294, 177))
            self.box(STEEL, (-225, 126, 19), (50, 102, 153))
            self.box(PAINT, (-132, 237, 137), (148, 55, 287))
            self.box(STEEL, (-103, 193, -175), (206, 34, 72))
            self.box(STEEL, (-169, 128, 24), (84, 81, 125))
            self.turn(TRIM, [(175, 18), (205, 12), (264, 5)], 8, (-228, 0, -27))
            self.box("Signal", (-228, 281, -27), (11, 42, 11))
            if self.fine:
                for y in range(10, 171, 47):
                    self.box(DARK, (34, y, 23), (348, 14, 345))
                    self.box("Glass", (34, y, 23), (350, 9, 347))
                for x in range(-190, 191, 20):
                    self.box(TRIM, (x, 23, -324), (6, 4, 106))
        elif key == "INODE3":
            industrial.Industrial.works(self, key, lo, hi)
        else:
            self.module(key, lo, hi)


def measurements(parts):
    for label, part in parts.items():
        key, origin, matrix, lo, hi = next(industrial.measure({label: part}))
        world = probe.triangles({label: part}).reshape(-1, 3)
        yield label, key, origin, matrix, lo, hi, world.min(0), world.max(0)


def build(rows, fine):
    kit = Yard(fine)
    for label, key, kit.origin, kit.matrix, lo, hi, low, high in rows:
        kit.group = label
        if key.startswith("GAL1_"):
            kit.hera(key[5:])
        else:
            kit.works(
                key.removeprefix("SP2")
                .removeprefix("SP3")
                .removeprefix("BCON_")
                .removeprefix("LPD"),
                lo,
                hi,
            )
        # Register the independent CAD modules to measured assembly envelopes.
        # Dock surfaces are dimensioned directly in socket space.
        if key.endswith(("BPLTFRM1", "ILPLTFR2", "GLPD01")):
            continue
        bodies = [b for (group, _, _), b in kit.bodies.items() if group == label]
        points = np.concatenate([b.points for b in bodies])[:, [0, 2, 1]] * [
            SCALE,
            SCALE,
            -SCALE,
        ]
        gain = (high - low) / np.ptp(points, axis=0)
        fit = ((points - points.min(0)) * gain + low)[:, [0, 2, 1]] * [1, -1, 1] / SCALE
        start = 0
        for body in bodies:
            end = start + len(body.points)
            body.points = fit[start:end].tolist()
            start = end
    return kit


def dress(materials, name):
    from tools.studio.finishes import linear, rgb, texture

    base.dress(materials, name, palette=STATIONS[name][2])
    hera = name == "galspan_space_station"
    glass = materials["Glass"].node_tree.nodes["Principled BSDF"]
    glass.inputs["Base Color"].default_value = (
        *linear(rgb("86c7ec" if hera else "547687")),
        1,
    )
    glass.inputs["Emission"].default_value = (
        *linear(rgb("488dba" if hera else "173242")),
        1,
    )
    glass.inputs["Alpha"].default_value = 0.93
    for key, tint in [
        (
            "Signal",
            "24e418"
            if name == "pirate_landing_platform"
            else "ff4632"
            if hera
            else "f8b414",
        ),
        ("Drive", "3cfcfc" if hera else "99d8ed"),
    ]:
        lamp = materials[key].node_tree.nodes["Principled BSDF"]
        lamp.inputs["Base Color"].default_value = (*linear(rgb(tint)), 1)
        lamp.inputs["Emission"].links[0].from_node.image = texture(
            key + " guidance", np.full((32, 32, 3), rgb(tint))
        )
        lamp.inputs["Emission Strength"].default_value = 1.8


def worker(name):
    import bpy
    from tools.studio import author

    spec = specification(name)
    out = library.location(spec, library.BUNDLED)
    out.mkdir(parents=True, exist_ok=True)
    parts = survey(name, True)
    rows = list(measurements(parts))
    ref = probe.triangles(parts) / SCALE
    author.make_source(
        spec,
        lambda fine: build(rows, fine),
        {m: 0.63 for m in FINISHES},
        lambda mats: dress(mats, name),
    )
    view = {
        "pirate_landing_platform": (0.52, 0.78, 1),
        "independent_shipyard": (0.95, 0.48, 0.46),
        "independent_construction": (0.82, 0.45, 0.73),
        "galspan_space_station": (0.32, 0.51, 1),
    }[name]
    scene = base.stage(ref, view, 3840, 48)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))
    industrial.render_plates(scene, ref, out)


def main(*names):
    from tools.probe import blender_path
    from tools.studio import scrub

    base.PRIVATE.mkdir(parents=True, exist_ok=True)
    for name in names or STATIONS:
        spec = specification(name)
        with (base.PRIVATE / (name + ".log")).open("w") as log:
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
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        out, _ = library.audited(spec, library.BUNDLED)
        scrub.clean(out / "source.blend")
        industrial.finish_plates(out)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(sys.argv[-1])
    else:
        main(*sys.argv[1:])

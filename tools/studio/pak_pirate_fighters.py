"""Run python -m tools.studio.pak_pirate_fighters stock|build|compare|sheet [study ...].

Only dimensions and station profiles cross into the CAD builder.
Decoded imagery stays in the private review directory.
"""

from pathlib import Path
import sys
from math import tau
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools.studio import library, ocf_probe as probe, ocf_starbases_b as base  # noqa: E402
from tools.studio.ocf_starbases_b import STEEL, DARK, FACIA, TRIM, PAINT, PRIVATE  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402


FIGHTERS = {
    "pirate_manta": "MANTA",
    "pirate_shrike": "RIPPER",
    "ripper_fighter": "PIR2",
    "pirate_demon": "DEMON",
    "void_pirate": "PIRATE",
    "claw_fighter": "CLAW",
}


def reference(entries, stem, textured=False):
    entry = entries[stem + ".PAK"]
    meshes, _, textures = probe.model(
        entry, dict(probe.pixels(entry, None)) if textured else {}
    )
    return {
        stem: dict(
            key=stem,
            meshes=meshes,
            textures=textures,
            origin=np.zeros(3),
            matrix=np.eye(3),
        )
    }


# Longitudinal design stations in centimetres. Each spar has a survey
# window (inboard, outboard, keel, deck) to isolate its local section.
PLANS = {
    "MANTA": [
        (
            STEEL,
            (0, 111, -120, 120),
            [
                -451,
                -414,
                -388,
                -295,
                -264,
                -200,
                -105,
                -48,
                0,
                55,
                115,
                160,
                205,
                245,
                265,
            ],
        ),
        (
            PAINT,
            (110, 333, -110, 125),
            [-401, -372, -330, -270, -183, -115, -33, -23, 10, 67, 95, 145, 222, 248],
        ),
        (FACIA, (0, 328, -80, 40), [243, 258, 283, 324, 373, 480, 630, 674, 699, 717]),
        (STEEL, (325, 510, -110, 80), [-190, -150, -89, -43, -15, 45, 83, 103, 119]),
    ],
    "RIPPER": [
        (
            STEEL,
            (0, 212, -82, 170),
            [
                -486,
                -462,
                -427,
                -390,
                -330,
                -290,
                -230,
                -150,
                -95,
                -55,
                -30,
                -8,
                30,
                90,
                145,
                191,
                222,
                249,
            ],
        ),
        (PAINT, (207, 329, -160, 90), [-249, -221, -175, -117, -85, -70]),
        (
            PAINT,
            (322, 440, -300, -65),
            [
                -271,
                -252,
                -221,
                -175,
                -117,
                -71,
                -52,
                -20,
                20,
                78,
                130,
                203,
                255,
                280,
                347,
                405,
                420,
            ],
        ),
        (DARK, (0, 58, -160, -78), [-50, -32, -7, 28, 69, 105, 152, 194, 217]),
    ],
    "PIR2": [
        (
            STEEL,
            (0, 211, -38, 140),
            [
                -264,
                -231,
                -221,
                -215,
                -203,
                -176,
                -110,
                -42,
                0,
                28,
                85,
                147,
                202,
                258,
                268,
                294,
                332,
                383,
                439,
                479,
                530,
                584,
                628,
                646,
            ],
        ),
        (
            PAINT,
            (209, 580, -80, 140),
            [-405, -372, -335, -301, -265, -231, -210, -162, -123, -110],
        ),
        (PAINT, (209, 399, -44, 140), [-122, -99, -57, -19, 10, 46, 98]),
        (FACIA, (200, 330, -30, 120), [-648, -593, -548, -509, -465, -399, -361, -315]),
        (
            STEEL,
            (400, 560, -140, 40),
            [-133, -92, -40, -15, 12, 64, 122, 167, 181, 202, 229, 269, 347, 409, 445],
        ),
        (DARK, (0, 50, -140, -35), [402, 438, 491, 524, 561, 579]),
    ],
    "DEMON": [
        (
            STEEL,
            (0, 192, -98, 203),
            [
                -446,
                -393,
                -337,
                -289,
                -229,
                -179,
                -119,
                -55,
                0,
                48,
                108,
                179,
                229,
                275,
                310,
                324,
            ],
        ),
        (
            PAINT,
            (190, 500, 20, 400),
            [
                -325,
                -304,
                -271,
                -235,
                -200,
                -147,
                -108,
                -54,
                0,
                85,
                160,
                244,
                304,
                402,
                460,
                528,
                609,
                669,
                704,
            ],
        ),
        (
            FACIA,
            (0, 200, -470, -155),
            [
                -334,
                -292,
                -235,
                -190,
                -142,
                -86,
                -44,
                0,
                78,
                160,
                245,
                319,
                426,
                502,
                583,
                675,
                721,
            ],
        ),
    ],
    "PIRATE": [
        (
            STEEL,
            (0, 231, -160, 185),
            [
                -583,
                -552,
                -505,
                -458,
                -390,
                -330,
                -270,
                -181,
                -126,
                -79,
                0,
                54,
                93,
                150,
                235,
                308,
                349,
                411,
                466,
                514,
                562,
                605,
            ],
        ),
        (
            PAINT,
            (229, 360, -70, 0),
            [-507, -469, -420, -369, -320, -273, -200, -152, -113, -80, -40, -9],
        ),
        (
            FACIA,
            (0, 144, 100, 180),
            [-808, -758, -694, -632, -577, -516, -408, -354, -296, -208, -132, -86],
        ),
    ],
    "CLAW": [
        (
            FACIA,
            (0, 178, -90, 140),
            [
                -444,
                -413,
                -368,
                -315,
                -241,
                -162,
                -85,
                0,
                92,
                160,
                242,
                293,
                351,
                402,
                434,
                469,
                538,
                585,
                641,
                685,
                731,
                780,
                815,
                840,
            ],
        ),
        (
            PAINT,
            (176, 354, -95, 110),
            [
                -417,
                -371,
                -302,
                -246,
                -202,
                -168,
                -119,
                -55,
                0,
                77,
                122,
                157,
                191,
                241,
                281,
                319,
                360,
                381,
            ],
        ),
        (
            STEEL,
            (352, 460, -140, 20),
            [-217, -188, -145, -95, -51, 0, 70, 116, 167, 234, 301, 386, 500, 602, 612],
        ),
    ],
}


GAUGES = (0, 0.18, 0.38, 0.57, 0.75, 0.9, 1)


def measure(ref, stem):
    """Read only spar widths and vertical gauges at fixed design stations."""
    profiles = []
    for finish, (left, right, low, high), stations in PLANS[stem]:
        rows = []
        for z in stations:
            a = ref * 100
            b = np.roll(a, 1, axis=1)
            cut = (a[:, :, 2] < z) != (b[:, :, 2] < z)
            a, b = a[cut], b[cut]
            lines = (
                a + (b - a) * ((z - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]
            ).reshape(-1, 2, 3)
            # Clip the gauge to the selected spar.
            for axis, bound, sign in [
                (0, left, 1),
                (0, right, -1),
                (1, low, 1),
                (1, high, -1),
            ]:
                inside = (lines[:, :, axis] - bound) * sign >= 0
                i, j = np.where(~inside & inside[:, ::-1])
                a, b = lines[i, j], lines[i, 1 - j]
                lines[i, j] = (
                    a
                    + (b - a)
                    * ((bound - a[:, axis]) / (b[:, axis] - a[:, axis]))[:, None]
                )
                lines = lines[inside.any(1)]
            if not len(lines):
                continue
            inner, outer = lines[:, :, 0].min(), lines[:, :, 0].max()
            if outer - inner < 2:
                continue
            bottom, top = [], []
            for fraction in GAUGES:
                x = inner + (outer - inner) * fraction
                # Measure local heights, allowing for open intake sections.
                a, b = lines[:, 0], lines[:, 1]
                dx = b[:, 0] - a[:, 0]
                ratio = np.clip(
                    (x - a[:, 0]) / np.where(abs(dx) < 1e-6, 1e-6, dx), 0, 1
                )
                sample = a + (b - a) * ratio[:, None]
                dist = abs(sample[:, 0] - x)
                h = sample[dist <= dist.min() + 1.5, 1]
                bottom.append(round(h.min()))
                top.append(max(bottom[-1] + 3, round(h.max())))
            if stem == "PIRATE" and not profiles:
                if z < -100:
                    top = [
                        min(a, b) for a, b in zip(top, [122, 123, 122, 97, 50, 10, 0])
                    ]
                    top = [max(a, b + 4) for a, b in zip(top, bottom)]
            if stem == "RIPPER" and len(profiles) == 1:
                top = [6, 0, -10, -26, -42, -72, -90]
                bottom = [-23, -22, -29, -42, -64, -100, -124]
            if stem == "RIPPER" and len(profiles) == 0:
                if -150 <= z <= -55:
                    bottom[0] = -38
                    top[-3:] = [26, 14, 7]
                if -50 <= z <= 0:
                    bottom = [max(v, -44) for v in bottom]
            if stem == "RIPPER" and len(profiles) == 2 and -240 < z < 90:
                inner = min(inner, 314)
                bottom[0] = max(bottom[0], -134)
            if stem == "RIPPER" and len(profiles) == 3:
                outer = min(outer, 54)
            if stem == "PIRATE" and len(profiles) == 2:
                bottom = [h - 4 for h in top]
            if stem == "DEMON" and len(profiles) == 2 and z < 240:
                top = [
                    max(a, b)
                    for a, b in zip(top, [-185, -188, -195, -206, -226, -235, -248])
                ]
            rows.append((z, round(inner), round(outer), bottom, top))
        profiles.append((finish, rows))
    return profiles


class Fighter(Kit):
    def raw(self, finish, vertices, faces, bevel=0):
        # Close each cambered end in strips to avoid concave cap triangulation.
        if self.group.startswith("Spar") and len(faces[0]) == 14:
            faces = faces[2:] + [
                (k + i, k + i + 1, k + 12 - i, k + 13 - i)
                for k in [0, len(vertices) - 14]
                for i in range(6)
            ]
        points = np.asarray(vertices)[:, [0, 2, 1]] * [0.01, -0.01, 0.01]
        super().raw(finish, list(map(tuple, points.tolist())), faces, bevel * 0.01)

    def ship(self, profiles, stem):
        for i, (finish, rows) in enumerate(profiles):
            for s in [-1, 1]:
                self.group = f"Spar {i + 1} {s:+d}"
                rings = []
                for z, inner, outer, bottom, top in rows:
                    xs = [s * (inner + (outer - inner) * f) for f in GAUGES]
                    # Seat the glazing below the deck shoulders. Preserve a solid
                    # keel even where the canopy tapers down to the nose.
                    if i == 0:
                        stations, widths, sills, crowns = zip(*FITTINGS[stem][2])
                        if stations[0] <= z <= stations[-1]:
                            width = np.interp(z, stations, widths)
                            sill = np.interp(z, stations, sills)
                            crown = np.interp(z, stations, crowns)
                            top = [
                                max(
                                    low + 3,
                                    min(
                                        high,
                                        round(
                                            sill
                                            + (crown - sill)
                                            * (0.26 + 0.44 * abs(x) / width)
                                        ),
                                    ),
                                )
                                if abs(x) < width * 0.94
                                else high
                                for x, low, high in zip(xs, bottom, top)
                            ]
                    rings.append(
                        [(x, h, z) for x, h in zip(xs, top)]
                        + [(x, h, z) for x, h in zip(xs, bottom)][::-1]
                    )
                self.loft(finish, rings, 0.65)
                self.plating(rings)
        if stem == "RIPPER":
            self.box(DARK, (0, -62, 5), (29, 71, 44), 3)
        if stem == "DEMON":
            self.box(DARK, (0, -142, -265), (123, 122, 174), 4)
            self.beam(STEEL, (0, -22, -408), (0, -224, -295), 102, 92, 5)
        if stem == "PIRATE":
            for s in [-1, 1]:
                self.loft(
                    PAINT,
                    [
                        [
                            (s * x, y, z)
                            for x, y in [
                                (121, 52),
                                (209, 0),
                                (286, 123),
                                (279, 133),
                                (179, 76),
                            ]
                        ]
                        for z in [-456, -291]
                    ],
                )
        self.outfit(stem)
        return self

    def turn(self, finish, x, y, z, r, profile):
        self.lathe(
            finish, (x, y, z), "z", [(a * r, b * r) for a, b in profile], 32, 0, False
        )

    def outfit(self, stem):
        engines, guns, frames = FITTINGS[stem]
        self.group = "Propulsion"
        for x, y, z, r in engines:
            for s in [-1, 1] if x else [1]:
                self.turn(
                    DARK, s * x, y, z, r, [(0, 0.94), (0.24, 1), (1, 0.99), (2.3, 0.61)]
                )
                self.turn("Drive", s * x, y, z, r, [(-0.02, 0.76), (0.02, 0.76)])
                self.ring(STEEL, (s * x, y, z), r, r * 0.8, r * 0.24, "z", 0.4)
                if self.fine:
                    for i in range(16):
                        a = i * tau / 16
                        self.beam(
                            TRIM,
                            (s * x + r * 0.96 * np.cos(a), y + r * 0.96 * np.sin(a), z),
                            (s * x + r * np.cos(a), y + r * np.sin(a), z + r * 0.86),
                            r * 0.1,
                            r * 0.08,
                            0.38,
                        )
                    for f in [0.4, 0.7, 0.95]:
                        self.ring(
                            PAINT,
                            (s * x, y, z + f * r),
                            r * 1.04,
                            r * 0.97,
                            r * 0.1,
                            "z",
                        )
        self.group = "Ram ducts"
        x, y, z, w, h = {
            "MANTA": (202, 41, -22, 71, 23),
            "RIPPER": (111, -39, -28, 42, 16),
            "PIR2": (128, 43, 261, 32, 28),
            "DEMON": (356, 215, 285, 40, 42),
            "PIRATE": (120, 67, -116, 32, 17),
            "CLAW": (227, -18, 269, 32, 28),
        }[stem]
        for s in [-1, 1]:

            def throat(depth, scale):
                return [
                    (s * x + w * a * scale, y + h * b * scale, z + depth)
                    for a, b in [
                        (-1, 0.76),
                        (-0.8, 1),
                        (0.8, 1),
                        (1, 0.76),
                        (0.78, -1),
                        (-0.78, -1),
                    ]
                ]

            self.loft(
                STEEL,
                [throat(-73, 0.85), throat(0, 1), throat(1, 0.87), throat(-15, 0.78)],
                loop=True,
            )
            self.loft(DARK, [throat(-24, 0.86), throat(-1, 0.86)])
            if self.fine:
                for a in range(-3, 4):
                    self.box(
                        TRIM, (s * x + a * w * 0.18, y, z), (0.9, 1.4 * h, 3), 0.13
                    )
        self.group = "Artillery"
        for x, y, z, end, r in guns:
            for s in [-1, 1] if x else [1]:
                barrel = (end - z) / r
                self.turn(
                    DARK,
                    s * x,
                    y,
                    z,
                    r,
                    [
                        (-6, 2.7),
                        (2, 2.5),
                        (barrel * 0.35, 1.7),
                        (barrel * 0.36, 1),
                        (barrel, 1),
                    ],
                )
                self.turn("Signal", s * x, y, end, r, [(-0.1, 0.61), (0.04, 0.61)])
                self.ring(TRIM, (s * x, y, end - 2 * r), 1.21 * r, 0.95 * r, 4 * r, "z")
                if self.fine:
                    for i in range(5):
                        self.ring(
                            STEEL,
                            (s * x, y, z + i * 1.27 * r),
                            r * (2.8 - 0.13 * i),
                            r * 1.4,
                            r * 0.67,
                            "z",
                            0.3,
                        )
        self.group = "Flight deck"
        hoops = []
        for z, w, h, c in frames:
            hoops.append(
                [
                    (x * w, h + (c - h) * f, z)
                    for x, f in [
                        (-1, 0),
                        (-0.83, 0.56),
                        (-0.4, 0.97),
                        (0, 1),
                        (0.4, 0.97),
                        (0.83, 0.56),
                        (1, 0),
                    ]
                ]
            )
        self.loft("Glass", hoops)
        for i in [0, 1, 4]:
            for a, b in zip(hoops[i], hoops[i][1:]):
                self.beam(DARK, a, b, 4, 4, 0.6)
        for i in [2, 4]:
            for a, b in zip(hoops, hoops[1:]):
                self.beam(STEEL, a[i], b[i], 2, 2, 0.3)
        if stem == "RIPPER":
            for s in [-1, 1]:
                self.loft(
                    FACIA,
                    [
                        [(s * x, y, z) for x, y in [(94, 61), (171, 43), (99, 111)]]
                        for z in [-140, -44]
                    ],
                )
                self.loft(
                    PAINT,
                    [
                        [
                            (s * x, y, z)
                            for x, y in [
                                (288, -59),
                                (319, -159),
                                (347, -211),
                                (335, -119),
                            ]
                        ]
                        for z in [-195, -101]
                    ],
                )
                self.box(STEEL, (s * 113, -56, -270), (49, 36, 76), 5)

    def plating(self, rings):
        # Follow the spar camber with raised armour and contrasting pinstripes.
        for j, (a, b) in enumerate(zip(rings, rings[1:])):
            if b[0][2] - a[0][2] < 24 or abs(a[-1][0] - a[6][0]) < 56:
                continue
            for k, finish in [(4, TRIM), (2, DARK)]:
                if k == 2 and (not self.fine or j % 3):
                    continue

                def point(t, u, v):
                    p, q = [
                        np.array(r[k]) * (1 - u) + np.array(r[k + 1]) * u
                        for r in (a, b)
                    ]
                    return tuple(p * (1 - t) + q * t + [0, v, 0])

                self.loft(
                    finish,
                    [
                        [
                            point(t, u, v)
                            for u, v in [
                                (0.08, -1),
                                (0.08, 1.2),
                                (0.48, 1.2),
                                (0.48, -1),
                            ]
                        ]
                        for t in [0.045, 0.955]
                    ],
                    0.26,
                )
                if self.fine and k == 2:
                    for t in [0.19, 0.36, 0.53, 0.7, 0.87]:
                        self.beam(
                            STEEL, point(t, 0.07, 1.6), point(t, 0.5, 1.6), 2, 1.3, 0.2
                        )


# Nozzle centres, gun mounts and canopy frames (z, half-span, sill, crown).
FITTINGS = {
    "MANTA": (
        [(199, -19, -438, 37)],
        [(383, -27, 96, 278, 4), (445, -40, 96, 278, 4)],
        [
            (-40, 43, 54, 109),
            (0, 48, 40, 91),
            (53, 41, 30, 82),
            (116, 31, 10, 55),
            (176, 16, 3, 17),
        ],
    ),
    "RIPPER": (
        [(98, -12, -489, 25), (371, -171, -275, 30)],
        [(363, -173, 374, 487, 4)],
        [
            (-91, 64, 112, 156),
            (-27, 78, 89, 155),
            (75, 68, 79, 145),
            (150, 52, 64, 130),
            (209, 28, 60, 100),
        ],
    ),
    "PIR2": (
        [(262, 39, -551, 35)],
        [(459, -36, 394, 566, 5), (0, -115, 503, 680, 5)],
        [
            (251, 41, 69, 126),
            (310, 54, 70, 133),
            (401, 51, 68, 125),
            (472, 34, 63, 111),
            (537, 22, 43, 89),
        ],
    ),
    "DEMON": (
        [(352, 223, -331, 76), (0, -307, -333, 62)],
        [(64, 1, 161, 300, 6)],
        [
            (-62, 74, 78, 172),
            (0, 82, 67, 192),
            (92, 71, 54, 167),
            (173, 53, 47, 124),
            (238, 26, 20, 80),
        ],
    ),
    "PIRATE": (
        [(76, 22, -667, 56), (163, -20, -634, 19)],
        [(258, -22, -50, 292, 5), (300, -22, -80, 199, 5)],
        [
            (-68, 41, 70, 119),
            (27, 48, 54, 120),
            (113, 43, 51, 106),
            (206, 35, 34, 86),
            (265, 19, 25, 62),
        ],
    ),
    "CLAW": (
        [(49, 28, -470, 42), (123, 28, -463, 30)],
        [(376, -45, 543, 712, 4)],
        [
            (443, 52, 41, 87),
            (511, 56, 28, 80),
            (615, 48, 12, 53),
            (682, 36, 1, 33),
            (746, 17, -17, 2),
        ],
    ),
}


def dress(materials, name):
    """Brushed armour with staggered access panels and worn seam edges."""
    import bpy
    from tools.studio.finishes import brushed, rgb, texture

    colors = {
        "MANTA": ("584736", "b99e6c", "b86d27"),
        "RIPPER": ("483c3b", "bdac92", "922f29"),
        "PIR2": ("6a4634", "a43c37", "c48a40"),
        "DEMON": ("492828", "7f2425", "a52c28"),
        "PIRATE": ("615848", "ad9e86", "783b2c"),
        "CLAW": ("4a6477", "287b99", "c4d0d0"),
    }
    y, x = np.mgrid[:1024, :1024]
    grain = brushed(1024)[:, :, 0]
    for key, tint, metal in zip(
        [STEEL, FACIA, PAINT], colors[FIGHTERS[name]], [0.72, 0.45, 0.52]
    ):
        shader = materials[key].node_tree.nodes["Principled BSDF"]
        nodes = materials[key].node_tree.nodes
        links = materials[key].node_tree.links
        u = (x + 64 * (y // 128)) % 1024
        p, q = u % 256, y % 128
        seam = np.minimum.reduce([p, q, 255 - p, 127 - q])
        tile = np.random.default_rng(381).random((8, 4))[y // 128, u // 256]
        tone = 0.9 + 0.22 * tile + 0.13 * grain
        tone[seam < 2] *= 0.39
        tone[seam == 2] *= 1.34
        tone[((p % 231 - 12) ** 2 + (q % 103 - 12) ** 2) < 9] *= 0.31
        tone[
            (p > 146) & (p < 226) & (q > 26) & (q < 94) & (q % 10 < 6) & (tile > 0.83)
        ] *= 0.43
        tone[(p > 24) & (p < 58) & (q > 23) & (q < 30) & (tile < 0.45)] *= 1.65
        shader.inputs["Base Color"].links[0].from_node.image = texture(
            key + " panels", tone[:, :, None] * rgb(tint)
        )
        mr = nodes.new("ShaderNodeTexImage")
        mr.image = texture(
            key + " surface",
            np.stack(
                [
                    np.ones_like(tone),
                    0.41 + 0.13 * grain + 0.1 * (1 - tone),
                    metal + 0.15 * (tone - 1),
                ],
                2,
            )[::2, ::2],
            color=False,
        )
        split = nodes.new("ShaderNodeSeparateColor")
        links.new(mr.outputs[0], split.inputs[0])
        links.new(split.outputs[1], shader.inputs["Roughness"])
        links.new(split.outputs[2], shader.inputs["Metallic"])
    for image in list(bpy.data.images):
        if not image.users:
            bpy.data.images.remove(image)


def worker(name, action):
    import bpy
    from tools.studio import author

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)

    with probe.retail() as entries:
        parts = reference(entries, FIGHTERS[name], textured=action == "stock")
    ref = probe.triangles(parts)
    if action in ("stock", "compare"):
        if action == "stock":
            probe.preview(parts)
        else:
            bpy.ops.wm.open_mainfile(
                filepath=str(out / "source.blend"), use_scripts=False
            )

        for key, direction in probe.VIEWS.items():
            if action == "compare" and key == "hero":
                # The published 128-sample plate already uses this camera.
                continue
            base.render(
                base.stage(ref, direction, 960, 8),
                PRIVATE / f"{name}_{action}_{key}.png",
            )
        return
    measurements = measure(ref, FIGHTERS[name])
    author.make_source(
        spec,
        lambda fine: Fighter(fine).ship(measurements, FIGHTERS[name]),
        {m: 0.34 for m in spec["required_materials"]},
        lambda mats: dress(mats, name),
    )
    scene = base.stage(ref, probe.VIEWS["hero"], 3840, 128)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))
    base.render(scene, out / "review.png")


def sheet():
    """Two rows per assembly, with matched cameras side by side."""
    from PIL import Image, ImageDraw, ImageFont

    board = Image.new("RGB", (4 * 960, len(FIGHTERS) * 1220), "#0a1420")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=28)
    for row, name in enumerate(FIGHTERS):
        for column, key in enumerate(probe.VIEWS):
            x = column % 2 * 1920
            y = row * 1220 + column // 2 * 610
            draw.text(
                (x + 22, y + 21),
                f"{name.replace('_', ' ').title()}  /  {key.upper()}",
                font=font,
                fill="#a5d8e6",
            )
            for index, (mode, label) in enumerate(
                [("stock", "Decoded reference"), ("compare", "4K remaster")]
            ):
                top = y + 70
                left = x + index * 960
                path = PRIVATE / f"{name}_{mode}_{key}.png"
                if mode == "compare" and key == "hero":
                    out = library.location(library.specification(name), library.BUNDLED)
                    path = out / "review.png"
                with Image.open(path) as frame:
                    frame.thumbnail((960, 540), Image.Resampling.LANCZOS)
                    board.paste(frame, (left, top))
                draw.text((left + 618, y + 21), label, font=font, fill="#ffffff")
    board.save(PRIVATE / "wave21f1_pirate_fighters_compare.png")


def main(action, *names):
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    if action == "sheet":
        return sheet()
    for name in names or FIGHTERS:
        if name not in FIGHTERS or action not in ("stock", "compare", "build"):
            raise ValueError((name, action))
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
        if action == "build":
            out, _ = library.audited(library.specification(name), library.BUNDLED)
            scrub.clean(out / "source.blend")
            base.clean_review(out / "review.png")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main(*sys.argv[1:])

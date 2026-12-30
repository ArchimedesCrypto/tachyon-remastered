"""Baron Hajod Barracuda. Generate with python -m tools.studio.hajod_barracuda_v2."""

import argparse
from math import cos, sin, tau
from pathlib import Path
import subprocess
import sys
import tempfile

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.studio import library
from tools.studio.parts import Kit

NAME = "hajod_barracuda"
H, M, A, D = "Titanium", "Ceramic", "Ochre", "Ink"
L, G, E, S = "Pearl", "Glass", "Drive", "Signal"

# Studio y, half breadth, keel, crown. The waist is behind the scoop lip.
STATIONS = [
    (-8.96, 0.225, -2.70, -2.21),
    (-8.21, 0.71, -2.89, 0.18),
    (-6.72, 1.24, -3.17, 0.85),
    (-5.23, 1.645, -3.45, 1.34),
    (-4.48, 1.915, -1.65, 1.66),
    (-2.99, 2.405, -1.84, 1.82),
    (-1.49, 2.895, -1.30, 1.92),
    (0, 3.32, -3.652, 2.08),
    (1.49, 3.745, -3.32, 2.03),
    (2.24, 3.18, -3.16, 2.75),
    (2.99, 3.88, -2.87, 3.02),
    (3.73, 4.27, -2.67, 3.25),
    (4.48, 4.436, -2.50, 3.45),
    (5.23, 4.436, -2.34, 3.652),
    (5.97, 4.436, -2.18, 3.19),
    (6.72, 4.436, -2.01, 1.89),
    (7.47, 2.56, -1.81, 1.89),
    (8.21, 2.56, -0.53, 1.75),
    (8.96, 2.35, 0.36, 1.53),
]


def sample(rows, y):
    for a, b in zip(rows, rows[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            return [u + (v - u) * t for u, v in zip(a[1:], b[1:])]
    raise ValueError(y)


def finish(paints):
    from tools.studio import ocf_civilian_kit as yard
    from tools.studio.finishes import linear, rgb

    coats = {
        H: ("505862", "232830", 0.48, False, 1024),
        M: ("3d454e", "232830", 0.56, False, 1024),
        A: ("3f5c84", "314a6b", 0.68, True, 1024),
    }
    yard.LIVERY[NAME] = coats, "646d78", "232830", "314a6b"
    yard.dress(paints, NAME)
    for mat, code in [
        (G, "1b2a3c"),
        (D, "1e2228"),
        (L, "646d78"),
        (E, "232830"),
        (S, "314a6b"),
    ]:
        tree = paints[mat].node_tree
        shader = tree.nodes["Principled BSDF"]
        if mat in (S, E):
            shader.inputs["Emission Strength"].default_value = 0.32
            continue
        for link in list(shader.inputs["Emission"].links):
            tree.links.remove(link)
        shader.inputs["Emission Strength"].default_value = 0
        shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        shader.inputs["Metallic"].default_value = 0.58
        shader.inputs["Roughness"].default_value = 0.14 if mat == G else 0.42


def symmetric(y, half):
    return [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in reversed(half)]


def forebody(k):
    k.group = "Mandible and pressure hull"
    rings = []
    for y, w, low, top in STATIONS[:9]:
        bottom = max(low, -1.18) if y >= -1.49 else low
        if y <= -5.23:
            bottom = max(
                low,
                sample(
                    [(-8.96, -2.70), (-8.21, -1.96), (-6.72, -1.48), (-5.23, -1.29)], y
                )[0],
            )
        h = top - bottom
        w = min(w, 2.51)
        rings.append(
            symmetric(
                y,
                [
                    (0.13 * w, top - min(0.13, 0.12 * h)),
                    (0.43 * w, top - 0.18 * h),
                    (0.91 * w, top - 0.42 * h),
                    (w, top - 0.54 * h),
                    (0.96 * w, top - 0.66 * h),
                    (0.51 * w, bottom + 0.07 * h),
                    (0.22 * w, bottom),
                ],
            )
        )
    for y, w, lo, hi in [
        (2.24, 2.44, -1.26, 1.83),
        (5.97, 2.42, -1.4, 1.73),
        (7.47, 2.56, -1.31, 1.84),
        (7.94, 2.56, -0.61, 1.76),
    ]:
        rings.append(
            symmetric(
                y,
                [
                    (0.45, hi),
                    (1.38, hi - 0.12),
                    (w - 0.21, hi - 0.47),
                    (w, 0.63),
                    (w, -0.14),
                    (1.87, lo + 0.19),
                    (0.68, lo),
                ],
            )
        )
    # Narrow foredeck immediately aft of the point.
    rings.insert(
        2,
        [
            (x * 0.93, y, z + 0.23)
            for x, y, z in [
                (x + 0.22 * (u - x), -7.885, z + 0.22 * (v - z))
                for (x, _, z), (u, _, v) in zip(rings[1], rings[2])
            ]
        ],
    )
    k.loft(H, rings)

    # A separate cutting edge permits an undercut behind the chin.
    for rows in [
        [
            (-8.96, 0.16, -2.70, -2.36),
            (-8.21, 0.52, -2.89, -0.9),
            (-6.72, 0.74, -3.17, -0.58),
            (-5.23, 0.85, -3.45, -0.39),
            (-4.73, 0.78, -3.29, -0.51),
            (-4.51, 0.48, -1.42, -0.66),
        ],
        [
            (-2.97, 0.81, -1.84, -0.54),
            (-1.58, 0.71, -1.73, -0.43),
            (-1.49, 0.67, -1.3, -0.43),
            (-0.56, 1.19, -1.85, -0.21),
            (0, 1.65, -3.652, -0.14),
            (1.49, 1.66, -3.32, -0.18),
            (2.24, 1.62, -3.16, -0.2),
            (2.99, 1.56, -2.87, -0.26),
            (3.73, 1.51, -2.67, -0.31),
            (4.48, 1.47, -2.50, -0.35),
            (5.23, 1.39, -2.34, -0.37),
            (6.72, 1.21, -2.01, -0.49),
            (7.47, 0.94, -1.81, -0.54),
            (7.89, 0.77, -1.77, -0.44),
            (8.18, 0.61, -0.5, -0.31),
        ],
    ]:
        k.loft(
            M,
            [
                symmetric(
                    y,
                    [
                        (0.89 * w, hi),
                        (w, hi - 0.28 * (hi - lo)),
                        (0.72 * w, lo + 0.18 * (hi - lo)),
                        (0.44 * w, lo),
                    ],
                )
                for y, w, lo, hi in rows
            ],
        )
        for s in (-1, 1):
            k.loft(
                A,
                [
                    [
                        (s * w * x, y, lo + t * (hi - lo))
                        for x, t in [
                            (0.37, 0.016),
                            (0.46, 0),
                            (0.78, 0.205),
                            (0.72, 0.24),
                        ]
                    ]
                    for y, w, lo, hi in rows
                ],
            )
    k.group = "Chin scutes"
    for s in (-1, 1):
        for j in range(4):
            a = -8.16 + j * 0.7

            def scute(y, lip):
                w, lo, hi = sample(
                    [
                        (-8.21, 0.52, -2.89, -0.9),
                        (-6.72, 0.74, -3.17, -0.58),
                        (-5.23, 0.85, -3.45, -0.39),
                    ],
                    y,
                )
                return [
                    (s * w * x, y + skew, lo + t * (hi - lo))
                    for x, t, skew in [
                        (0.84, 0.68, 0),
                        (1.04 + lip, 0.69, 0),
                        (0.91 + lip, 0.33, 0.23),
                        (0.71, 0.27, 0.27),
                    ]
                ]

            k.loft(
                H, [scute(a, 0), scute(a + 0.37, 0.045), scute(a + 0.45, 0.01)], 0.012
            )
    k.group = "Chines"
    # Continuous chine running out into the shoulder.
    for s in (-1, 1):
        rows = [
            (-8.91, 0.25, -2.29),
            (-8.21, 0.71, -0.81),
            (-7.885, 0.77, -0.68),
            (-6.72, 1.24, -0.29),
            (-5.23, 1.645, 0.03),
            (-4.48, 1.915, 0.11),
            (-2.99, 2.405, 0.16),
            (-2.43, 2.935, 0.18),
            (-1.62, 2.94, 0.24),
            (-1.49, 2.938, 0.18),
            (-0.49, 3.02, -1.19),
            (0, 3.32, -1.33),
            (1.49, 3.745, -1.12),
            (2.24, 3.18, -0.79),
        ]
        for mat, section in [
            (M, [(0.56, 0.15), (0.9, 0.08), (1, 0), (0.94, -0.13), (0.55, -0.31)]),
            (A, [(0.71, 0.12), (0.88, 0.115), (0.991, 0.025), (0.84, 0.011)]),
            (L, [(0.98, 0.025), (1, 0.003), (0.985, -0.044), (0.958, -0.012)]),
        ]:
            k.loft(
                mat,
                [
                    [(s * w * x, y, z + d * min(2.4, w)) for x, d in section]
                    for y, w, z in rows
                ],
            )


def carapace(k):
    k.group = "Vertebral shields"

    def crown(y, scale, drop):
        w, _, z = sample(STATIONS, y)
        w = min(0.98, w * 0.51) * scale
        return symmetric(
            y,
            [
                (0.23 * w, z - drop),
                (0.70 * w, z - drop - 0.11 * scale),
                (w, z - drop - 0.38 * scale),
                (0.91 * w, z - drop - 0.49 * scale),
                (0.20 * w, z - drop - 0.24 * scale),
            ],
        )

    for a, b in [
        (-8.21, -7.49),
        (-7.49, -6.72),
        (-6.72, -5.85),
        (-2.59, -1.87),
        (-1.87, -1.12),
        (-1.12, -0.31),
        (-0.31, 0.55),
        (0.55, 1.46),
    ]:
        k.loft(D, [crown(a, 0.8, 0.09), crown(b, 0.94, 0.07)])
        k.loft(
            H,
            [crown(a, 0.73, 0.085), crown(b - 0.15, 1, 0.014), crown(b, 0.98, 0.06)],
            0.012,
        )
        k.loft(
            A,
            [
                crown(b - 0.21, 0.99, 0.008),
                crown(b - 0.11, 1.025, 0),
                crown(b - 0.07, 1.02, 0.015),
            ],
            0.008,
        )
        if k.fine:
            for s in (-1, 1):
                for j in range(3):
                    y = a + 0.15 + j * 0.093
                    w, _, z = sample(STATIONS, y)
                    x = min(0.98, w * 0.51) * 0.4
                    k.beam(
                        D,
                        (s * x * 0.64, y, z - 0.05),
                        (s * x * 1.32, y + 0.026, z - 0.095),
                        0.039,
                        0.043,
                        0.005,
                    )
    k.group = "Armored sight"
    rows = [(-5.93, 0.19), (-5.37, 0.53), (-4.48, 0.77), (-3.41, 0.8), (-2.49, 0.52)]

    def visor(y, w, d):
        z = sample(STATIONS, y)[2] - d
        return symmetric(
            y,
            [
                (0.17 * w, z),
                (0.67 * w, z - 0.088),
                (w, z - 0.30),
                (0.86 * w, z - 0.48),
                (0.17 * w, z - 0.31),
            ],
        )

    k.loft(D, [visor(y, w * 1.13, 0.06) for y, w in rows])
    k.loft(G, [visor(y, w, 0.012) for y, w in rows])
    for s in (-1, 1):
        for (a, w), (b, v) in zip(rows, rows[1:]):
            for x, d, r, mat in [(1, 0.29, 0.083, A), (0.13, 0.018, 0.042, M)]:
                k.beam(
                    mat,
                    (s * w * x, a, sample(STATIONS, a)[2] - d),
                    (s * v * x, b, sample(STATIONS, b)[2] - d),
                    r,
                    r,
                    0.009,
                )
    for y in (-5.36, -3.42, -2.65):
        w = sample(rows, y)[0]
        k.loft(M, [visor(y - 0.046, w * 1.04, 0), visor(y + 0.046, w * 1.04, 0)], 0.009)


def wings(k, s):
    k.group = "Recurved wing"
    # Each strip follows the twist of the wing from root to knife edge.
    rows = [
        (1.16, 3.94, -0.38, 0.67),
        (1.49, 3.745, -0.73, 0.23),
        (2.24, 3.18, -1.14, 0.21),
        (2.99, 3.88, -1.59, 0.16),
        (3.73, 4.27, -1.85, 0.09),
        (4.48, 4.436, -1.99, -0.06),
        (5.23, 4.436, -2.04, -0.29),
        (5.97, 4.436, -2, -0.66),
        (6.72, 4.436, -1.82, -1.35),
        (6.87, 3.11, -1.49, -0.81),
        (7.41, 2.94, -1.31, -0.64),
        (7.47, 2.56, -1.13, -0.25),
    ]

    def strip(y, w, lo, hi, section):
        return [(s * (2 + (w - 2) * u), y, lo + (hi - lo) * v) for u, v in section]

    for mat, section in [
        (
            M,
            [
                (0, 1.37),
                (0.52, 1.16),
                (0.96, 0.77),
                (1, 0.57),
                (0.89, 0.23),
                (0.48, -0.09),
                (0, 0.06),
            ],
        ),
        (H, [(0.07, 1.34), (0.56, 1.18), (0.81, 0.95), (0.75, 0.7), (0.09, 0.95)]),
        (A, [(0.55, 1.2), (0.75, 1.03), (0.94, 0.82), (0.85, 0.67), (0.59, 0.89)]),
        (L, [(0.93, 0.83), (1, 0.6), (0.993, 0.51), (0.9, 0.76)]),
    ]:
        k.loft(mat, [strip(*row, section) for row in rows])
    # Ventral swept fences continue the keel into the wing roots.
    for x, rows in [
        (
            1.87,
            [
                (-0.41, -1.18),
                (0.44, -3.46),
                (1.49, -3.31),
                (3.73, -2.64),
                (6.72, -1.72),
                (7.4, -1.16),
            ],
        ),
        (
            2.85,
            [
                (1.29, -1.14),
                (2.24, -1.54),
                (3.73, -2.21),
                (5.23, -2.22),
                (6.71, -1.68),
                (7.12, -1.19),
            ],
        ),
    ]:
        k.loft(
            M,
            [
                [
                    (s * (x + dx), y, z)
                    for dx, z in [
                        (-0.65, -0.49),
                        (0.15, -0.24),
                        (0.2, lo + 0.29),
                        (0.085, lo),
                        (-0.09, lo + 0.06),
                        (-0.47, lo + 0.57),
                    ]
                ]
                for y, lo in rows
            ],
        )
        k.loft(
            A,
            [
                [
                    (s * (x + dx), y, lo + dz)
                    for dx, dz in [(0.21, 0.31), (0.19, 0.16), (0.084, 0), (0.04, 0.26)]
                ]
                for y, lo in rows
            ],
        )
    k.group = "Crest vanes"
    # Root, shoulder and tip coordinates. The broad upper fold tapers into the hood.
    ridges = [
        (1.04, 1.18, 1.76, 2.36, 2.61),
        (1.49, 1.08, 2.03, 2.52, 2.78),
        (2.24, 1.00, 2.75, 2.71, 3.12),
        (2.99, 0.95, 3.02, 2.84, 3.45),
        (3.73, 0.92, 3.25, 2.92, 3.62),
        (4.48, 0.90, 3.45, 2.96, 3.74),
        (5.23, 0.93, 3.652, 2.96, 3.78),
        (5.97, 1.24, 3.19, 2.83, 3.67),
        (6.32, 1.42, 3.04, 2.68, 3.56),
        (6.72, 1.67, 1.89, 2.54, 3.24),
        (7.39, 1.72, 1.53, 2.32, 2.53),
    ]

    def vane(row, section):
        y, x, z, b, c = row
        nodes = [
            (0, x - 0.32, 1.13),
            (1, x, z - 0.06),
            (2, x + 0.28, z),
            (3, x + 0.99, z - 0.26),
            (4, b, z * 0.61),
            (5, c, -0.22),
            (6, c - 0.26, -1.09),
            (7, 1.82, -0.87),
        ]
        return [
            (s * u, y, v + lift)
            for index, lift in section
            for u, v in [sample(nodes, index)]
        ]

    k.loft(H, [vane(row, [(i, 0) for i in range(8)]) for row in ridges])
    for mat, section in [
        (A, [(1, 0.008), (2, 0), (2.47, 0.021), (2.39, -0.09), (1.1, -0.1)]),
        (M, [(3.02, 0.025), (3.82, 0.04), (4.07, 0.036), (3.94, -0.15), (3.18, -0.09)]),
        (A, [(4.09, 0.05), (4.27, 0.08), (4.4, 0.06), (4.34, -0.14), (4.13, -0.08)]),
    ]:
        k.loft(mat, [vane(row, section) for row in ridges])
    for i, (a, b) in enumerate(zip(ridges[1:], ridges[2:])):
        start, end = a[0], b[0]

        def panel(t):
            y = start + (end - start) * t
            return (y, *sample(ridges, y))

        k.loft(
            A if i in (0, 5) else H,
            [
                vane(
                    panel(t),
                    [
                        (2.48, 0.046),
                        (3, 0.046),
                        (3.82, 0.071),
                        (3.7, -0.04),
                        (2.56, -0.06),
                    ],
                )
                for t in (0.045, 0.91)
            ],
            0.009,
        )
        if k.fine:
            for j in range(4):
                t = 0.18 + j * 0.16
                k.loft(
                    D,
                    [
                        vane(
                            panel(d),
                            [(3.18, 0.087), (3.61, 0.095), (3.57, 0.028), (3.21, 0.03)],
                        )
                        for d in (t, t + 0.071)
                    ],
                    0.006,
                )


def scoops(k, s):
    k.group = "Ram ducts"
    # Forward lip and returning inner wall around a recessed blind plenum.
    section = [
        (-0.55, 0.85),
        (0.27, 0.74),
        (0.6, 0.31),
        (0.48, -0.56),
        (0.11, -0.93),
        (-0.55, -0.7),
    ]

    def duct(y, x, z, w, h):
        return [(s * (x + w * u), y + 0.31 * u, z + h * v) for u, v in section]

    k.loft(
        A,
        [
            duct(-0.15, 2.73, 0.09, 0.93, 1.15),
            duct(0.13, 2.75, 0.09, 1.06, 1.26),
            duct(0.42, 2.78, 0.09, 1.03, 1.21),
            duct(0.42, 2.78, 0.09, 0.77, 0.85),
            duct(-0.15, 2.73, 0.09, 0.72, 0.88),
        ],
        0.025,
        loop=True,
    )
    k.loft(
        M,
        [
            duct(0.37, 2.78, 0.09, 1, 1.19),
            duct(1.49, 2.91, 0.14, 1.28, 1.38),
            duct(2.24, 2.53, 0.08, 1, 1.15),
            duct(3.62, 2.56, 0.22, 0.84, 1.02),
        ],
        0.025,
    )
    k.loft(
        D,
        [
            duct(-0.12, 2.73, 0.09, 0.74, 0.91),
            duct(0.38, 2.78, 0.09, 0.78, 0.9),
            duct(0.38, 2.78, 0.09, 0.67, 0.81),
            duct(-0.12, 2.73, 0.09, 0.66, 0.807),
        ],
        loop=True,
    )
    k.loft(D, [duct(0.26, 2.76, 0.09, 0.82, 0.97), duct(0.41, 2.76, 0.09, 0.82, 0.97)])
    for i in range(7):
        z = -0.47 + i * 0.17
        k.beam(
            L,
            (s * 2.42, -0.06, z),
            (s * (3.05 - 0.04 * abs(i - 3)), 0.11, z),
            0.093,
            0.062,
            0.01,
        )


def engines(k, s):
    k.group = "Vector bells"
    center = (1.15 * s, 8.60, 0.55)
    for mat, profile in [
        (M, [(-0.72, 1.01), (-0.27, 1.04), (0, 0.95), (0, 0.79), (-0.71, 0.59)]),
        (D, [(-0.67, 0.66), (-0.03, 0.82), (-0.03, 0.74), (-0.67, 0.46)]),
        (H, [(-0.1, 0.995), (0, 0.96), (0, 0.91), (-0.1, 0.93)]),
    ]:
        k.lathe(mat, center, "y", profile, 42)
    k.drum(D, (1.15 * s, 8.01, 0.55), 0.66, 0.1, "y", count=36)
    if k.fine:
        for j in range(28):
            a = tau * j / 28

            def point(r, y):
                return (1.15 * s + r * cos(a), y, 0.55 + r * sin(a))

            k.beam(H, point(1.04, 8.25), point(0.97, 8.56), 0.095, 0.06, 0.009)
            k.beam(M, point(0.51, 8.08), point(0.762, 8.52), 0.04, 0.037, 0.004)
        for r in (0.29, 0.47):
            k.ring(M, (1.15 * s, 8.082, 0.55), r, r - 0.043, 0.05, "y", count=42)
    k.group = "Engine cheek"
    k.loft(
        M,
        [
            [
                (s * x, y, z)
                for x, z in [
                    (w - 0.41, hi),
                    (w, hi - 0.36),
                    (w, lo + 0.2),
                    (w - 0.26, lo),
                    (w - 0.46, lo + 0.26),
                ]
            ]
            for y, w, lo, hi in [
                (7.41, 2.55, -1.11, 1.52),
                (8.21, 2.56, -0.49, 1.48),
                (8.96, 2.35, 0.36, 1.45),
            ]
        ],
    )


def assemble(fine):
    k = Kit(fine)
    forebody(k)
    carapace(k)
    for s in (-1, 1):
        wings(k, s)
        scoops(k, s)
        engines(k, s)
    k.group = "Cowl"
    rows = [
        (5.71, 1.63, 1.83),
        (6.72, 2.23, 1.89),
        (7.47, 2.53, 1.89),
        (8.21, 2.53, 1.75),
        (8.96, 2.35, 1.53),
    ]
    k.loft(
        H,
        [
            symmetric(
                y,
                [
                    (0.31 * w, z),
                    (0.82 * w, z - 0.06),
                    (w, z - 0.21),
                    (0.94 * w, z - 0.34),
                    (0.25 * w, z - 0.17),
                ],
            )
            for y, w, z in rows
        ],
    )
    for s in (-1, 1):
        k.loft(
            A,
            [
                [
                    (s * w * u, y, z + v)
                    for u, v in [
                        (0.63, -0.033),
                        (0.83, -0.05),
                        (0.95, -0.16),
                        (0.68, -0.12),
                    ]
                ]
                for y, w, z in rows
            ],
        )
    k.box(E, (0, 1.81, 1.87), (0.37, 0.06, 0.057))
    k.box(D, (0, 4.02, 1.806), (1.04, 4.15, 0.13))
    for i in range(16):
        k.box(
            S if i % 4 == 0 else M,
            (0, 2.11 + i * 0.251, 1.89),
            (1.02, 0.154, 0.107),
            0.022,
        )
    return k


def blender(action, out, device):
    import bpy
    from tools.studio import author, picture

    spec = library.specification(NAME)
    if action == "build":
        author.make_source(spec, assemble, {H: 0.24, M: 0.29, A: 0.32}, finish)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
        for level in ("near", "far"):
            author.export_level(spec, level, out / (level + ".glb"))
    else:
        picture.ANGLES["hero"] = (19, -11, 9)
        for file, view, w, h in [
            ("review", "hero", 3840, 2160),
            ("catalog", "catalog", 490, 375),
            ("loadout", "loadout", 780, 1195),
            ("plan", "top", 1280, 1280),
        ]:
            picture.render(
                out / "near.glb", out / (file + ".png"), view, w, 32, device, h
            )


def verify(out):
    import numpy as np
    from tools.studio import ocf_probe

    pair = []
    for level in ("near", "far"):
        tris = ocf_probe.glb_triangles(out / (level + ".glb"))
        pair.append(tris)
        a = tris.reshape(-1, 3)
        d = np.roll(tris, 1, axis=1).reshape(-1, 3) - a
        worst = 0
        for y, w, lo, hi in STATIONS:
            t = np.divide(
                -y - a[:, 2],
                d[:, 2],
                out=np.full_like(d[:, 2], np.inf),
                where=d[:, 2] != 0,
            )
            mask = (t >= -1e-5) & (t <= 1.00001)
            p = a[mask] + d[mask] * t[mask, None]
            limits = [p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()]
            # The design is symmetric. Compare against the rounded port and
            # starboard measurements independently at asymmetric stations.
            shift = -0.005 if y in (-8.96, -5.23, -4.48, -2.99, -1.49, 1.49) else 0
            error = max(abs(np.array(limits) - [shift - w, shift + w, lo, hi]))
            worst = max(worst, error)
            if error > 0.14:
                print(level, y, limits)
        print(level, len(tris), "triangles, maximum station deviation", worst)
        if worst > 0.15:
            raise ValueError("Station tolerance exceeded")
    scores = ocf_probe.scores(*pair, width=2048)
    camera = ocf_probe.frame(pair[0], (-0.65, 0.39, -1))
    a, b = (ocf_probe.mask(t, camera, 2048) for t in pair)
    scores["aft"] = float((a & b).sum() / (a | b).sum())
    print(scores)
    if min(scores.values()) < 0.98:
        raise ValueError("Silhouette mismatch")


def main():
    from tools.probe import blender_path
    from tools.studio import scrub

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="CPU")
    parser.add_argument("--only", choices=["build", "render", "verify"])
    args = parser.parse_args()
    spec = library.specification(NAME)
    out = library.location(spec, library.BUNDLED)
    if args.only == "verify":
        return verify(out)
    for action in [args.only] if args.only else ["build", "render"]:
        with tempfile.TemporaryDirectory() as work:
            tmp = Path(work)
            if action == "render":
                (tmp / "near.glb").write_bytes((out / "near.glb").read_bytes())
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
                    work,
                    args.device,
                ],
                check=True,
            )
            if action == "build":
                library.verify_pair(tmp, spec)
                verify(tmp)
                scrub.clean(tmp / "source.blend")
            else:
                (tmp / "near.glb").unlink()
                for path in tmp.glob("*.png"):
                    scrub.clean(path)
            for path in tmp.iterdir():
                path.replace(out / path.name)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        action, work, device = sys.argv[sys.argv.index("--") + 1 :]
        blender(action, Path(work), device)
    else:
        main()

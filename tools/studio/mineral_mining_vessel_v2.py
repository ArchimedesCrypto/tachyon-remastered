"""Burkhart 4192. Run python -m tools.studio.mineral_mining_vessel_v2 --device OPTIX."""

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

NAME = "mineral_mining_vessel"
STEEL, POD, GOLD = "Titanium", "Ceramic", "Ochre"
DARK, EDGE, GLASS, INDICATOR, LIGHT = "Ink", "Pearl", "Glass", "Drive", "Signal"
SIDES = (-1, 1)
END = 92.4465
WIDTH = 25.229
HEIGHT = 23.374


def paint(materials):
    from tools.studio import ocf_civilian_kit as yard
    from tools.studio.finishes import linear, rgb

    coats = {
        STEEL: ("484a4d", "383a3d", 0.64, False, 1024),
        POD: ("3c3f44", "24262a", 0.79, False, 1024),
        GOLD: ("9c7d36", "785e26", 0.74, True, 1024),
    }
    yard.LIVERY[NAME] = coats, "5e6063", "eaaa52", "ffb752"
    yard.dress(materials, NAME)
    for mat, color in [(EDGE, "5e6063"), (DARK, "1a1d22"), (GLASS, "304655")]:
        sockets = materials[mat].node_tree.nodes["Principled BSDF"].inputs
        sockets["Base Color"].default_value = (*linear(rgb(color)), 1)
        sockets["Emission Strength"].default_value = 0
        if mat != GLASS:
            sockets["Metallic"].default_value = 0.58
            sockets["Roughness"].default_value = 0.49


def bridge(k):
    k.group = "01 Command"
    k.shell(
        STEEL,
        [
            (-END, 4.09, -8.6, 3.33, -0.04),
            (-84.74, 6.84, -9.84, 4.25, -0.09),
            (-83.2, 8, -9.8, 4.3, -0.1),
            (-77.04, 8.7, -10, 5.4),
            (-73, 9.065, -10, 5.5, -0.025),
            (-69, 9.065, -10, 5.5, -0.025),
            (-61.36, 8.9, -9, 5.5),
        ],
        chamfer=0.22,
    )
    k.shell(
        POD,
        [
            (-82.8, 2, -11.85, -7),
            (-77.2, 4, -12.54, -7),
            (-69.2, 4, -12.54, -7),
            (-64, 2, -9, -6),
        ],
        0.08,
    )
    k.shell(DARK, [(-82, 2.4, 4, 6.58), (-77, 3.9, 4, 6.82), (-70, 4, 4, 7)], 0.08)
    k.shell(
        STEEL,
        [
            (-75.3, 2.35, 5.4, 7, -0.15),
            (-69.33, 2.35, 5.4, 13.5, -0.15),
            (-65, 2.35, 5.4, 15.36, -0.15),
            (-61.7, 2.35, 5.4, 15.36, -0.15),
        ],
        0.07,
        0.13,
    )
    k.box(GLASS, (0, -END + 0.04, -1.7), (5.5, 0.08, 1.3))
    for s in SIDES:
        k.box(GLASS, (s * 2.32, -67, 10.7), (0.4, 6.6, 1.25), 0.08)
        k.box(GOLD, (s * 2.36, -66.9, 8.65), (0.38, 6.9, 0.65), 0.05)
        k.drum(EDGE, (s * 1.6, -67.25, 14.8), 0.14, 2.9)
        k.box(LIGHT, (s * 1.6, -67.25, 16.28), (0.3, 0.3, 0.28))
        # Forward swept mounting horns supporting the collar.
        k.beam(STEEL, (s * 7, -69, -5), (s * 13.5, -65, -10.9), 1.7, 1.9, 0.09)
        k.beam(POD, (s * 13.5, -65, -10.9), (s * 7, -61, -6), 1.7, 1.9, 0.09)
        for j in range(2):
            y = -82.6 + j * 2.35
            x = 8 + (y + 83.2) * 0.114 - s * 0.08
            for d in SIDES:
                k.beam(
                    GOLD,
                    (s * x, y, -2),
                    (s * (x + 0.18), y + 1.5, -2 + d * 4.6),
                    0.48,
                    1.1,
                    0.04,
                )
        if k.fine:
            for j in range(7):
                k.box(
                    EDGE, (s * 2.51, -69.8 + j * 0.94, 10.7), (0.22, 0.16, 1.5), 0.035
                )
            k.box(DARK, (s * 8.94, -70, -2.1), (0.28, 9, 6), 0.08)
            for j in range(11):
                k.box(EDGE, (s * 9.035, -74 + j * 0.8, -2.1), (0.14, 0.31, 5.45), 0.045)
            k.beam(EDGE, (s * 4, -87, 3.56), (s * 5.3, -73, 5.5), 0.55, 0.52, 0.06)
    for i in range(3):
        k.box(GLASS, (0, -73.7 + i * 1.31, 8.54 + i * 1.42), (3.8, 0.69, 0.63), 0.07)
    if k.fine:
        k.vent((0, -79, 6.57), 3.2, 2.3, 6)
        for i in range(6):
            k.box(EDGE, (-2.5 + i, -END + 0.08, -1.7), (0.09, 0.16, 1.6))
        k.digits("4192", (0, -88, 3.91), 1.45, EDGE)


def shoulder(k):
    k.group = "02 Shoulder"
    k.shell(
        STEEL,
        [
            (-62.3, 8.9, -1.7, 10),
            (-55, 15.6, -1.7, 14.2),
            (-51.4, 16.75, -1.7, 14.2, -0.15),
        ],
        0.1,
        0.23,
    )
    k.shell(
        POD, [(-66.3, 2.8, 6, 16.7), (-61.63, 4.7, 6, 18.07), (-52, 6.6, 6, 18.7)], 0.08
    )
    for s in SIDES:
        k.beam(GOLD, (s * 6, -61, 9), (s * 12, -52, 13), 1.5, 1.35, 0.08)
        k.beam(EDGE, (s * 6, -54, 9), (s * 15, -50, 3), 1.7, 2, 0.1)
    for title, x, r in [
        ("03 Shield generator", -9.28, 4.42),
        ("04 Generator", 9.215, 6.175),
    ]:
        k.group = title
        k.box(INDICATOR, (x, -51.33, -3.1), (1.1, 0.14, 0.36))
        k.box(DARK, (x, -50, -7.5), (r * 0.54, 2.6, 13), 0.16)
        for z in (-13.85, -1.86):
            k.box(STEEL, (x, -49.9, z), (2 * r, 2.94, 1.06), 0.1)
        for s in SIDES:
            cx = x + s * (r - 1.5)
            k.drum(EDGE, (cx, -49.9, -7.5), 1.26, 13.3)
            for i in range(12 if k.fine else 2):
                k.drum(GOLD if i in (1, 10) else STEEL, (cx, -49.9, -13 + i), 1.5, 0.49)
            k.beam(EDGE, (cx, -49.9, -13), (x, -45, -8), 0.58, 0.58)
        if k.fine:
            for j in range(16):
                k.box(EDGE, (x, -51.32, -12.7 + j * 0.7), (1.7, 0.16, 0.26))


def pod(k, index, x, start, z, w, h):
    k.group = f"{index:02} Ore canister"
    y = start + 12

    # Broad corner cuts leave a continuous service alley under the keel.
    def ring(d, inset):
        a, b = w - inset, h - inset
        c = (0.385 if z < 0 else 0.52) * a
        side = (0.33 if z < 0 else 0.43) * b
        return [
            (x + u, y + d, z + v)
            for u, v in [
                (-c, b),
                (c, b),
                (a, side),
                (a, -side),
                (c, -b),
                (-c, -b),
                (-a, -side),
                (-a, side),
            ]
        ]

    k.loft(
        POD,
        [ring(-11.94, 0.79), ring(-10.7, 0.31), ring(10.7, 0.31), ring(11.94, 0.79)],
        0.09,
    )
    for s in SIDES:
        if z < 0:
            k.box(STEEL, (x + s * 2.7, y, z - h + 0.29), (1.3, 22, 0.56), 0.065)
        # Hollow lip stands proud of the inset end plate.
        k.loft(
            STEEL,
            [
                ring(s * d, i)
                for d, i in [(10.4, 0.67), (10.4, 0), (12, 0), (12, 1.38), (11.7, 1.38)]
            ],
            0.06,
            True,
        )
        k.loft(GOLD, [ring(s * 8.15, 0.23), ring(s * 9.96, 0.23)])
        k.box(EDGE, (x + s * (w - 0.49), y, z), (0.96, 5.2, 4.7), 0.15)
        k.box(DARK, (x + s * (w - 0.15), y, z), (0.29, 4.6, 3.7))
        if k.fine:
            k.loft(DARK, [ring(s * 11.93, 2), ring(s * 11.97, 2)])
            k.drum(STEEL, (x, y + s * 11.96, z), 3, 0.08, "y", count=12)
            k.ring(EDGE, (x, y + s * 11.97, z), 2.8, 2.4, 0.06, "y", count=12)
            for j in range(8):
                k.box(
                    GOLD if j < 2 else EDGE,
                    (x + s * (w - 0.06), y - 1.96 + 0.56 * j, z),
                    (0.12, 0.23, 3.15),
                )
            for j in range(3):
                k.box(
                    EDGE,
                    (x + s * (w - 0.48), y - 5 + j * 5, z + 3),
                    (0.66, 4.6, 0.4),
                    0.04,
                )
    if k.fine:
        for d in (-7.6, -5.35, -3.1, 3.1, 5.35, 7.6):
            k.loft(
                STEEL,
                [
                    ring(d + v, i)
                    for v, i in [
                        (-0.47, 0.49),
                        (-0.28, 0.02),
                        (0.28, 0.02),
                        (0.47, 0.49),
                    ]
                ],
            )
        k.box(DARK, (x, y, z + h - 0.24), (9.2, 5.45, 0.25), 0.06)
        k.digits(str(index - 6).zfill(2), (x, y, z + h - 0.1), 3.65, GOLD)
        for s in SIDES:
            k.box(EDGE, (x + s * 4, y, z + h - 0.12), (0.48, 5, 0.23))
            for j in range(4):
                k.box(
                    GOLD,
                    (x + s * (3.4 - j * 0.55), y + 6, z + h - 0.24),
                    (0.28, 1.25, 0.23),
                    yaw=-0.28,
                )


def carrier(k):
    k.group = "05 Keel"
    k.shell(
        POD,
        [
            (-62.3, 8, -8.65, 5.4),
            (-53, 11.65, -14.7, 5.4, -0.15),
            (49, 11.65, -14.7, 5.4, -0.15),
            (54.68, 6.5, -8.3, 3.3),
        ],
        0.12,
        0.35,
    )
    k.group = "06 Gantry"
    # Longitudinal sweeps have rectangular sections in the station plane.
    # Four chords per side carry loads through both sloping end frames.
    frames = [
        (-62.72, 9.1, -8.6, 17.7),
        (-61.63, 10.21, -9.09, 18.07),
        (-53.93, 21.16, -16.96, 21.68),
        (-46, WIDTH, -21.9, HEIGHT),
        (38, WIDTH, -21.9, HEIGHT),
        (46.22, 20.33, -18.91, 17.38),
        (48.812, 19.1, -18.3, 16.9),
        (53.93, 12.56, -13.52, 9.4),
        (54.68, 6.5, -8.3, 3.3),
    ]
    for s in SIDES:
        for chord in range(4):
            rows = []
            for y, w, b, t in frames:
                x, z, a, h = [
                    (0.32 * w, t - 0.86, 1.22, 0.86),
                    (0.637 * w, 0.23 * t, 0.83, 0.89),
                    (w - 0.75, 0.52 * b, 0.75, 1.14),
                    (0.62 * w, b + 0.84, 1.05, 0.84),
                ][chord]
                rows.append(
                    [
                        (s * (x + u * a), y, z + v * h)
                        for u, v in [(-1, 1), (1, 1), (1, -1), (-1, -1)]
                    ]
                )
            k.loft(STEEL, rows, 0.09)
        for y in (-14.5, 12):
            k.box(EDGE, (s * 15.62, y, -22.39), (1.8, 3.4, 1.96), 0.08)
        for y, w, bottom, top in (frames[1], frames[-2]):
            k.beam(
                EDGE,
                (s * 0.32 * w, y, top - 1),
                (s * (w - 1), y, bottom * 0.52),
                1.15,
                1.15,
                0.07,
            )
            k.beam(
                STEEL,
                (s * (w - 1), y, bottom * 0.52),
                (s * 0.62 * w, y, bottom + 1),
                1.1,
                1.1,
                0.07,
            )
        for y0, y1 in [(-44, -14.5), (-14.5, 12), (12, 41.5)]:
            mid = (y0 + y1) / 2
            for end in (y0, y1):
                k.beam(
                    STEEL,
                    (s * 16, end, 5.4),
                    (s * 23.95, mid, -7.15),
                    1.03,
                    1.17,
                    0.085,
                )
                k.beam(EDGE, (s * 8, end, 22.4), (s * 16, mid, 5.45), 0.85, 0.92, 0.065)
                if k.fine:
                    k.beam(
                        DARK, (s * 15.3, end, 4.3), (s * 23.3, mid, -7.9), 0.59, 0.65
                    )
            k.box(EDGE, (s * 24.17, mid, -9.6), (1.92, 1.82, 5.9), 0.11)
            k.box(GOLD, (s * 24.17, mid, -7.15), (2.08, 2.06, 1.13), 0.08)
            k.box(GOLD, (s * 16, mid, 5.4), (2.2, 3, 2.4), 0.13)
            if k.fine:
                k.drum(DARK, (s * 16, mid, 6.6), 0.8, 0.18, count=12)
                k.drum(EDGE, (s * 16, mid, 6.7), 0.5, 0.16, count=8)
                for j in range(6):
                    k.box(
                        EDGE,
                        (s * 8.1, mid - 10 + j * 4, 23.15),
                        (1.73, 2.9, 0.44),
                        0.04,
                    )
    for y in (-44, -14.5, 12, 41.5):
        for s in SIDES:
            points = [
                (0, 22.44),
                (8.1, 22.44),
                (16, 5.5),
                (24.23, -7.8),
                (24.23, -15.1),
                (16, -20.9),
                (10, -20.9),
                (4, -13.7),
                (0, -13.7),
            ]
            for i, ((x, z), (u, v)) in enumerate(zip(points, points[1:])):
                k.beam(
                    GOLD if i in (1, 4) else STEEL,
                    (s * x, y, z),
                    (s * u, y, v),
                    1.64,
                    1.74,
                    0.1,
                )
            k.box(GOLD, (s * 24.17, y, -11.3), (2.08, 2.12, 5.4), 0.11)
            k.box(EDGE, (s * 8.1, y, 21.8), (3.05, 2.27, 3.1), 0.11)
            if k.fine:
                for x, z in points[1:-1]:
                    k.drum(DARK, (s * x, y, z), 0.93, 1.94, "y", count=12)
                    k.drum(EDGE, (s * x, y, z), 0.64, 2.08, "y", count=8)
                for x, z in [(8.1, 22.43), (24.23, -11.3), (16, 5.4)]:
                    for d in SIDES:
                        k.box(GOLD, (s * x, y + d * 1.76, z), (1.97, 0.52, 1.86), 0.035)
    for bay, start in enumerate((-39.84, -13.09, 13.35)):
        pod(k, 7 + bay, -0.09, start, 13.68, 11.12, 7.95)
        pod(k, 10 + bay, -14.88, start, -12.682, 10.33, 10.692)
        pod(k, 13 + bay, 14.9, start, -12.682, 10.329, 10.692)


def engine(k):
    k.group = "16 Coupling"
    k.shell(DARK, [(54, 6.7, -8.3, 3.3, -0.2), (60, 6.7, -8.3, 3.3, -0.2)], 0.08)
    for x in (-4, 0, 4):
        k.box(EDGE, (x, 56.6, 2.6), (1.48, 5.2, 1.36), 0.1)
    k.group = "17 Propulsion"
    k.shell(
        STEEL,
        [(58.5, 6.5, -8.3, 3.3), (63, 9, -9, 7), (74, 10, -10, 10), (89, 9, -10, 9)],
        0.15,
        0.26,
    )
    for s in SIDES:
        for d in SIDES:
            # Each blade blends into a drive saddle with an outboard chisel edge.
            def blade(y, scale=1):
                w = 17.06 if s < 0 else 16.69
                h = 16.17 if d > 0 else 13.08
                if y == 58.5:
                    w, h = 6.35, 3.2 if d > 0 else 8
                elif y == 61.63:
                    w, h = 14.17 if s < 0 else 13.8, 12.21 if d > 0 else 12.01
                return [
                    (s * w * u * scale, y, d * h * v * scale)
                    for u, v in [
                        (0.15, 0.17),
                        (0.22, 0.64),
                        (0.59, 1),
                        (0.83, 1),
                        (1, 0.63),
                        (1, 0.32),
                        (0.68, 0.22),
                    ]
                ]

            k.loft(STEEL, [blade(y) for y in (58.5, 61.63, 65, 88)], 0.075)
            k.loft(
                STEEL,
                [
                    [blade(y)[i] for i in (2, 3, 4, 5)]
                    + [
                        (s * 15.57, y, d * 8.6),
                        (s * 12.85, y, d * (14.7 if d > 0 else 12.05)),
                    ]
                    for y in (87, END)
                ],
            )
            for y, length in [(69, 4.6), (74.6, 1.25), (85.2, 1.7)]:
                k.loft(GOLD, [blade(y, 1.004), blade(y + length, 1.004)])
            x, z = s * 10, d * (8.45 if d > 0 else 6.65)
            k.drum(DARK, (x, 87, z), 5.12, 5.8, "y", count=36)
            k.lathe(
                EDGE,
                (x, END, z),
                "y",
                [(-3, 5.1), (-1.3, 4.73), (0, 5.04), (0, 4.42), (-3, 3.3)],
                count=36,
            )
            k.drum(DARK, (x, END - 2.68, z), 4.05, 0.29, "y", count=36)
            if k.fine:
                for j in range(16):
                    a = tau * j / 16
                    k.beam(
                        STEEL,
                        (x + 4.96 * cos(a), 89, z + 4.96 * sin(a)),
                        (x + 4.95 * cos(a), 92.33, z + 4.95 * sin(a)),
                        0.33,
                        0.38,
                    )
                for r in (2.6, 3.4, 4.1):
                    k.ring(DARK, (x, 91.64 - (4.1 - r), z), r, r - 0.26, 0.28, "y")
                top = d * (16.17 if d > 0 else 13.08)
                k.box(DARK, (s * 11.9, 80, top - d * 0.09), (3, 7, 0.31), 0.06)
                for j in range(10):
                    k.box(
                        EDGE, (s * 11.9, 77 + j * 0.66, top), (2.8, 0.33, 0.37), 0.035
                    )
                k.box(
                    DARK,
                    (s * (16.51 if s < 0 else 16.15), 80, d * 7),
                    (1, 7, 3.6),
                    0.08,
                )
                for j in range(8):
                    k.box(
                        EDGE,
                        (s * (16.62 if s < 0 else 16.25), 77 + j * 0.84, d * 7),
                        (0.84, 0.42, 3.26),
                        0.035,
                    )
    k.drum(DARK, (0, 89.9, 0), 6.25, 4.1, "y", count=36)
    k.ring(EDGE, (0, 91.42, 0), 6.45, 5.43, 2.05, "y", count=36)


def assemble(fine):
    k = Kit(fine)
    bridge(k)
    shoulder(k)
    carrier(k)
    engine(k)
    return k


def generate(action, out, device):
    import bpy
    from tools.studio import author, picture

    spec = library.specification(NAME)
    if action == "build":
        author.make_source(
            spec, assemble, {STEEL: 0.042, POD: 0.055, GOLD: 0.052}, paint
        )
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
        for level in ("near", "far"):
            author.export_level(spec, level, out / (level + ".glb"))
    else:
        picture.ANGLES["hero"] = (19, -12, 10)
        for file, view, w, h in [
            ("review", "hero", 3840, 2160),
            ("catalog", "catalog", 490, 375),
            ("loadout", "loadout", 780, 1195),
            ("plan", "top", 1280, 1280),
        ]:
            picture.render(
                out / "near.glb", out / (file + ".png"), view, w, 32, device, h
            )


def check_exports(folder):
    """Intersect exported triangles in glTF space, where the bow is +Z."""
    import numpy as np
    from tools.studio.ocf_probe import frame, glb_triangles, mask, VIEWS

    stations = [
        (-END, -4.13, 4.05, -8.6, 3.33),
        (-84.74, -6.93, 6.75, -9.84, 4.25),
        (-77.04, -8.75, 8.65, -12.54, 6.82),
        (-69.33, -9.09, 9.04, -12.54, 13.5),
        (-61.63, -10.34, 10.08, -9.09, 18.07),
        (-53.93, -21.18, 21.14, -16.96, 21.68),
        *(
            (y, -25.23, 25.23, -23.37, 23.37)
            for y in (
                -38.52,
                -30.82,
                -23.11,
                -16,
                -15.41,
                -7.7,
                0,
                7.7,
                12,
                15.41,
                23.11,
                36.98,
            )
        ),
        (46.22, -20.38, 20.28, -18.91, 17.38),
        (53.93, -12.61, 12.51, -13.52, 9.4),
        (61.63, -14.17, 13.8, -12.01, 12.21),
        *((y, -17.06, 16.69, -13.08, 16.17) for y in (69.33, 77.04, 84.74, END)),
    ]
    pair = []
    for level in ("near", "far"):
        tris = glb_triangles(folder / (level + ".glb"))
        pair.append(tris)
        a = tris.reshape(-1, 3)
        b = np.roll(tris, 1, axis=1).reshape(-1, 3)
        lo, hi = np.minimum(a[:, 2], b[:, 2]), np.maximum(a[:, 2], b[:, 2])
        worst = 0
        for y, *target in stations:
            cross = (lo <= -y) & (hi >= -y) & (lo < hi)
            start = a[cross]
            delta = b[cross] - start
            points = start + delta * ((-y - start[:, 2]) / delta[:, 2])[:, None]
            limits = np.column_stack((points.min(axis=0), points.max(axis=0)))[:2]
            error = np.max(abs(limits.ravel() - target))
            if error >= 1:
                raise ValueError((level, y, limits, target))
            worst = max(worst, error)
        print(level, len(stations), "stations, maximum deviation (m)", round(worst, 4))
    for view, direction in {**VIEWS, "rear quarter": (-0.8, 0.46, -1)}.items():
        camera = frame(pair[0], direction)
        near, far = (mask(tris, camera, 2048) for tris in pair)
        score = (near & far).sum() / (near | far).sum()
        print(view, "IoU", round(score, 7))
        if score < 0.98:
            raise ValueError((view, score))


def main():
    from tools.probe import blender_path
    from tools.studio import scrub

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="CPU")
    parser.add_argument("--only", choices=("build", "render"))
    args = parser.parse_args()
    spec = library.specification(NAME)
    out = library.location(spec, library.BUNDLED)
    out.mkdir(parents=True, exist_ok=True)
    for action in [args.only] if args.only else ["build", "render"]:
        with tempfile.TemporaryDirectory(dir=out) as directory:
            tmp = Path(directory)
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
                    directory,
                    args.device,
                ],
                check=True,
            )
            if action == "build":
                stats = library.verify_pair(tmp, spec)
                check_exports(tmp)
                print([v["triangles"] for v in stats.values()])
                scrub.clean(tmp / "source.blend")
            else:
                (tmp / "near.glb").unlink()
                for path in tmp.glob("*.png"):
                    scrub.clean(path)
            for path in tmp.iterdir():
                path.replace(out / path.name)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        action, directory, device = sys.argv[sys.argv.index("--") + 1 :]
        generate(action, Path(directory), device)
    else:
        main()

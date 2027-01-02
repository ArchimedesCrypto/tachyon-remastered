"""Factory-startup Blender -P tools/studio/ocf_starbases_a.py -- stock|study [id ...].

Run stock for transient references and study for original CAD and full renders.
The build and draft modes also replace the source and GLBs, skipping full renders.
Run python -m tools.studio.ocf_starbases_a sheet after stock and study to scrub
the sources, publish clean reviews and create private comparisons. Only poses
and module identifiers feed the CAD recipes. All module dimensions are metres.
"""

import sys
from math import cos, sin, tau
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import ocf_probe as probe, library  # noqa: E402
from tools.studio.launch_bay import bulkheads, deck_finish, runway  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402

PRIVATE = ROOT / ".local/starbase-review"
STATIONS = {
    "sol_starbase": ("SBASE_E", "EARTH_STARBASE", 28),
    "bora_station": ("SBASE_B", "BORA_STARBASE", 154),
    "galspan_station": ("SBASE_G", "GALSPAN_STARBASE", 62),
}
# Camera positions and outward directions in assembly coordinates.
DOCK = {
    "sol_starbase": ((0, 1, 505), (0, 0, 1)),
    "bora_station": ((-876, 379, -1205), (sin(tau * 0.6), 0, cos(tau * 0.6))),
    "galspan_station": ((0, 284, -825), (0, 0, -1)),
}


def rim(k, material, profile, sides=8, axis="y", hole=False, phase=0):
    """Revolve the (height, circumradius) section, closing hollow collars."""
    rings = []
    for h, r in profile:
        ring = []
        for i in range(sides):
            a = tau * (i + phase) / sides
            u, v = r * sin(a), -r * cos(a)
            ring.append((u, h, v) if axis == "y" else (u, v, h))
        rings.append(ring)
    k.loft(material, rings, loop=hole)


def slab(k, mat, rows, bevel=0):
    """Horizontal courses of a tapered rectangular casting."""
    k.loft(
        mat,
        [
            [(s * w, y, z) for s, z in [(-1, a), (1, a), (1, b), (-1, b)]]
            for y, w, a, b in rows
        ],
        bevel,
    )


def flight_deck(k):
    """Dock-local +Z points out. Keep even the lamps below the retail sill."""
    k.box("Deck", (0, -16.4, -57.5), (78, 4, 475))
    k.box("Deck", (0, 33, -74), (78, 4, 440))
    for s in (-1, 1):
        k.box("Wall", (s * 42, 8, -74), (6, 50, 440))
        k.box("Slot", (s * 19, -14.37, -14), (0.32, 0.08, 386))
        k.box("Ceramic", (s * 18.4, -14.37, -14), (0.12, 0.08, 386))
        k.box("Slot", (s * 29, -14.37, -14), (2.5, 0.08, 386))
        for j in range(20):
            z = 169 - j * 19
            k.box("Drive", (s * 32, -14.34, z), (0.85, 0.14, 5))
            k.box("Signal", (s * 26, -14.34, z), (0.45, 0.14, 2))
            if not k.fine:
                continue
            for i in range(5):
                a = z - 8 + i * 3.8
                k.beam(
                    "Ceramic",
                    (s * 27.98, -14.31, a),
                    (s * 30.02, -14.31, a + 1.5),
                    0.06,
                    1.18,
                )
            k.box("Ink", (s * 32, -14.39, z), (1.5, 0.1, 6))
            if z > 140:
                continue
            # A recessed service hatch between paired diagonal braces.
            x = s * 37
            k.box("Wall", (s * 38.6, 0, z), (1, 29, 17.8))
            k.box("Ink", (s * 37.9, -1, z), (0.6, 13, 10))
            for i in range(9):
                k.box("Wall", (s * 37.55, -6 + i * 1.25, z), (0.32, 0.92, 9.6))
            for d in (-1, 1):
                k.beam("Ink", (x, -11, z + d * 8), (x, 9, z + d * 5), 1.3, 1.1)
                k.box("Brass", (s * 36.2, -7, z + d * 7.4), (0.5, 2, 1.3))
                k.box("Drive", (x, 6.6, z + d * 2.3), (0.5, 0.28, 4))
            k.box("Ink", (s * 35.8, 0, z - 9), (4, 29, 1.2))
            k.box("Signal", (s * 33.7, 3, z - 9), (0.3, 1.8, 0.38))
            k.box("Deck", (s * 36, -12, z), (4, 4, 17.5))
            k.box("Ceramic", (s * 33.9, -10.6, z), (0.3, 0.45, 17))
            k.beam("Ink", (s * 35, 10, z - 9), (s * 33.7, 15, z - 9), 1.2, 1.2)
            k.box("Ink", (s * 17, 30, z - 9), (34, 1.65, 1.4))
            k.beam("Ink", (s * 5, 30, z - 9), (s * 25, 30, z + 9), 1, 1)
            k.box("Ink", (s * 13, 29.9, z), (2.6, 1.6, 14))
            k.box("Drive", (s * 13, 29.08, z), (1.2, 0.16, 12))
    for j in range(20):
        z = 169 - j * 19
        k.box("Drive", (2.52, -14.37, z - 3), (0.55, 0.08, 10))
        for s in (-1, 1):
            for x in (2.52, -22, 22):
                k.beam(
                    "Ceramic",
                    (x, -14.34, z + 7),
                    (x + s * 2.4, -14.34, z + 4),
                    0.08,
                    0.85,
                )


def sol(k, key):
    if key in ("AGTAHUBC2", "AGTAHUBC"):
        # The rear cap's local axis is Y. Both share the same service waist.
        axis = "z" if key == "AGTAHUBC2" else "y"

        def drum(m, profile, hole=True):
            rim(k, m, [(h, r / cos(tau / 16)) for h, r in profile], 8, axis, hole, 0.5)

        drum(
            "Ceramic",
            [(-136.84, 145.48), (89, 145.48), (91, 143), (91, 118), (-136.84, 118)],
        )
        drum("Titanium", [(90, 120.2), (135, 120.2), (135, 117), (90, 117)])
        drum(
            "Ceramic",
            [(134.5, 145.48), (197, 145.48), (199.26, 143), (199.26, 97), (134.5, 97)],
        )
        drum("Brass", [(199, 97.2), (176.3, 73.7), (174, 73.7), (197, 97.2)])
        drum("Titanium", [(176.3, 74), (176.3, 57), (155, 57), (155, 98)])
        if k.fine:
            for h in (-127, -120, -42, 43, 84, 140, 192):
                drum("Titanium", [(h, 145), (h, 146.6), (h + 2, 146.6), (h + 2, 145)])
            for h in (97, 116, 128):
                drum("Brass", [(h, 120), (h, 122), (h + 2, 122), (h + 2, 120)])
        if axis == "y":
            drum("Ceramic", [(140, 65), (176, 65)], False)
            return
        # Convert the octagonal bezel to a rectangular open runway.
        octagon = [
            (
                58 * sin((i + 0.5) * tau / 8) / cos(tau / 16),
                -58 * cos((i + 0.5) * tau / 8) / cos(tau / 16),
                176,
            )
            for i in range(8)
        ]

        # Match the perimeter order, including short returns on both sides.
        def port(w, h, z):
            return [
                (x - 0.37, y - 0.17, z)
                for x, y in [
                    (w, -h),
                    (w, -h * 0.55),
                    (w, h * 0.55),
                    (w, h),
                    (-w, h),
                    (-w, h * 0.55),
                    (-w, -h * 0.55),
                    (-w, -h),
                ]
            ]

        k.loft(
            "Wall",
            [
                octagon,
                port(42, 18, 176),
                port(42, 18, 169),
                [(x, y, 169) for x, y, z in octagon],
            ],
            loop=True,
        )
        k.loft(
            "Ink",
            [
                port(42, 18, 179.4),
                port(37.8, 14.3, 179.4),
                port(37.8, 14.3, 145.9),
                port(42, 18, 145.9),
            ],
            loop=True,
        )
        from tools.studio import sol_starbase

        sol_starbase.flight_deck(k)
        for s in (-1, 1):
            k.box("Signal", (s * 40, 0, 180), (1, 24, 1))
            k.box("Drive", (0, s * 16, 180), (65, 0.8, 1))
            k.box("Glass", (s * 50, 0, 177), (8, 16, 2))
            if k.fine:
                for i in range(8):
                    a = tau * i / 8
                    for j in range(-4, 5):
                        u = 10 * j
                        k.box(
                            "Ink",
                            (
                                145.5 * cos(a) - u * sin(a),
                                145.5 * sin(a) + u * cos(a),
                                -70 + s * 19,
                            ),
                            (2, 8, 9),
                            yaw=a,
                        )
                        k.box(
                            "Drive",
                            (
                                146.6 * cos(a) - u * sin(a),
                                146.6 * sin(a) + u * cos(a),
                                -70 + s * 19,
                            ),
                            (1, 6, 2),
                            yaw=a,
                        )
        if k.fine:
            for j in range(8):
                a = j * tau / 8
                for r in (65, 101, 138):
                    for u in (-0.28, 0.28):
                        k.box(
                            "Ink",
                            (
                                r * cos(a) - u * r * sin(a),
                                r * sin(a) + u * r * cos(a),
                                176.5 if r < 90 else 199.5,
                            ),
                            (2.8, 3.8, 1.6),
                            0.25,
                            yaw=a,
                        )
                k.box(
                    "Titanium", (52 * cos(a), 52 * sin(a), 176.5), (8, 7, 2), 0.5, yaw=a
                )
                k.box("Signal", (52 * cos(a), 52 * sin(a), 178), (2, 5, 1), yaw=a)
        k.box("Ink", (0, 0, -300), (110, 72, 10))
    elif key == "AGTAHBTWR":
        k.box("Titanium", (0, 0, 0), (25, 44, 78), 1)
    elif key == "AGTAARM2":
        k.loft(
            "Titanium",
            [
                [(s * w, y, z) for s, y in [(-1, b), (1, b), (1, 45), (-1, 45)]]
                for z, w, b in [
                    (-204, 28.7, 17),
                    (34, 37, -9),
                    (65, 37, -45),
                    (90, 37, -45),
                ]
            ],
            1,
        )
        if k.fine:
            for j in range(9):
                k.box("Ceramic", (0, 45, -186 + 25 * j), (59 + 1.7 * j, 3, 22), 0.5)
            k.box("Brass", (0, 47, -66), (10, 2, 224), 0.4)
    elif key == "AGTANODE":
        slab(
            k,
            "Ceramic",
            [(-288.4, 78, -142, -64.3), (124.6, 78, -142, 142), (280.5, 78, -142, 142)],
            2,
        )
        k.box("Brass", (0, 284, -18), (72, 8, 106), 1)
        k.box("Titanium", (0, 288, -18), (48, 3, 83), 1)
        k.box("Glass", (0, 290, -18), (38, 2, 68))
        if k.fine:
            for s in (-1, 1):
                for j, z in enumerate((-102, -22, 58)):
                    y = -247 + 116 * j
                    k.box(
                        "Titanium",
                        (s * 78, y + (275 - y) / 2, z),
                        (3, 275 - y, 69),
                        0.9,
                    )
                    for i in range(7):
                        b = y + (i + 0.5) * (275 - y) / 7
                        k.box("Ink", (s * 80, b, z), (1.4, 12, 38))
                        k.box("Drive", (s * 81, b, z), (1, 2, 27))
                k.box("Brass", (s * 66, 281, -34), (5, 2, 194))
            for j in range(6):
                k.box("Drive", (0, 291, -42 + j * 10), (28, 1, 2))
    elif key == "AGTAPNL":
        k.box("Titanium", (81.4, 5, 439), (19, 11, 41), 1)
        k.box("Lagoon", (81.4, 5, 573), (65.8, 4, 228), 0.6)
        if k.fine:
            for i in range(9):
                k.box("Ceramic", (81.4, 5, 459 + 28.5 * i), (66, 5, 1))
            for i in range(3):
                k.box("Ceramic", (48.5 + i * 32.9, 5, 573), (1, 5, 228))
    else:
        raise ValueError(key)


def radial(k, material, rows, count, bevel=0):
    """Repeat tapered, sloped rectangular spars around Y."""
    for i in range(count):
        a = tau * i / count
        k.loft(
            material,
            [
                [
                    (s * w * cos(a) - r * sin(a), y, -r * cos(a) - s * w * sin(a))
                    for s, y in [(-1, lo), (1, lo), (1, hi), (-1, hi)]
                ]
                for r, w, lo, hi in rows
            ],
            bevel,
        )


def bora(k, key):
    key = key.removeprefix("BMB-")
    if key == "BHABMAIN":

        def cell(mat, x0, x1, lo, hi):
            k.loft(
                mat,
                [
                    [(s * w, y, z) for s, y in [(-1, lo), (1, lo), (1, hi), (-1, hi)]]
                    for w, z in [(x0, -111), (x1, 111)]
                ],
                2,
            )

        cell("Ceramic", 191, 283, -94, 137.6)
        for s in (-1, 1):
            k.loft(
                "Titanium",
                [
                    [
                        (s * x, y, z)
                        for x, y in [(170, -133.5), (w, -133.5), (w, -93), (170, -93)]
                    ]
                    for z, w in [(-111, 191), (111, 283)]
                ],
                1,
            )
        if k.fine:
            for s in (-1, 1):
                for z, w in [(-111, 191), (111, 283)]:
                    k.box("Titanium", (s * (w - 44), 9, z), (78, 227, 6))
                    k.box("Ink", (s * (w - 44), 31, z * 1.035), (50, 148, 4))
                    for j in range(6):
                        k.box(
                            "Drive" if j in (1, 4) else "Brass",
                            (s * (w - 44), -26 + j * 22, z * 1.057),
                            (37, 4, 2),
                        )
                k.box("Brass", (s * 152, 138, 0), (9, 4, 218))
            # Heat exchangers sit between the projecting service bays.
            for side in (-1, 1):
                for h in (-56, 90):
                    k.box("Ink", (0, h, 112 * side), (272, 21, 4))
                    for x in range(-120, 121, 32):
                        k.box("Titanium", (x, h, 115 * side), (17, 14, 3))
            for j in range(4):
                k.box("Titanium", (0, 139, -80 + 53 * j), (260, 6, 47))
    elif key == "BORAMAIN":
        slab(
            k,
            "Ceramic",
            [(0, 250, 800, 1318), (200, 250, 650, 1318), (400, 250, 500, 1140)],
            3,
        )
        if k.fine:
            for s in (-1, 1):
                for j in range(6):
                    k.box("Titanium", (s * 250, 200, 802 + j * 57), (8, 388, 51), 1)
                for y in (42, 162):
                    k.box("Ink", (s * 112, y, 1318), (200, 41, 7), 1)
                    for i in range(9):
                        k.box("Drive", (s * (28 + i * 21), y, 1322), (12, 6, 3))
                k.box("Brass", (s * 232, 102, 1319), (13, 196, 7))
    elif key == "BAYOPEN":
        # Aperture at the 45 degree sill. Keep the two cheek plates separate.
        slab(k, "Titanium", [(0, 100, -390, 200), (20, 100, -390, 180)])
        slab(k, "Ink", [(80.6, 100, -390, 119.4), (100, 100, -390, 100)])
        for s in (-1, 1):
            k.loft(
                "Ceramic",
                [
                    [
                        (s * x, y, z)
                        for x, z in [
                            (92.5, -390),
                            (100, -390),
                            (100, 200 - y),
                            (70.5, 200 - y),
                            (70.5, -110),
                            (92.5, -110),
                        ]
                    ]
                    for y in (20, 80)
                ],
            )
            k.box("Signal", (s * 75, 21, 180), (6, 2, 4))
            if k.fine:
                for x in (81, 93):
                    k.loft(
                        "Brass",
                        [
                            [
                                (s * (x + dx), y, 200 - y + d)
                                for dx, d in [(-2, -1), (2, -1), (2, 2), (-2, 2)]
                            ]
                            for y in (17, 83)
                        ],
                    )
        runway(k, "bora", -206, 179, 20.16, 69, 12)
        bulkheads(k, "bora", -206, -110, 20.3, 80.2, 92, 92, 3)
        bulkheads(k, "bora", -110, 119, 20.3, 80.2, 70.1, 70.1, 6)
        k.box("Ink", (0, 50, -210), (180, 60, 7))
        if k.fine:
            for s in (-1, 1):
                for j in range(8):
                    k.box("Deck", (s * 32, 24 + j * 7, -206), (62, 6.6, 1))
                k.box("Brass", (s * 3, 49, -205), (2, 55, 1))
                k.box("Drive", (s * 36, 72, -205), (35, 1, 1))
    elif key == "BAYCLSD":
        slab(k, "Titanium", [(0, 100, -390, 200), (100, 100, -390, 100)])
    elif key == "HATCH":
        for s in (-1, 1):
            k.loft(
                "Titanium",
                [
                    [
                        (s * x, y, z)
                        for x, y in [(120, 0), (174, 0), (120, 168), (100, 168)]
                    ]
                    for z in (-107, 0)
                ],
                2,
            )
        slab(
            k,
            "Ceramic",
            [(102, 117, -300, 8), (189, 113, -376, 10), (337, 65, -520, -488)],
            3,
        )
        if k.fine:
            k.box("Ink", (0, 147, 10), (185, 55, 7), 1)
            for i in range(11):
                k.box("Brass", ((i - 5) * 16, 147, 14), (7, 43, 3))
    elif key == "BINDRING":
        rim(
            k,
            "Titanium",
            [(-260, 618), (-230, 618), (-230, 536), (-260, 536)],
            5,
            hole=True,
        )
        radial(k, "Ceramic", [(244, 36, -15, 0), (520, 38, -255, -225)], 5)
    elif key == "BINDER":
        k.loft(
            "Titanium",
            [
                [
                    (x, y, z + dz)
                    for y, dz in [(-40, -26), (40, -26), (40, 26), (-40, 26)]
                ]
                for x, z in [(-172, -112), (154, 112)]
            ],
            2,
        )
        k.box("Brass", (0, 0, 0), (95, 118, 94), 3)
    elif key == "REACTORA":
        rim(k, "Titanium", [(-70, 270), (0, 180), (30, 80), (430, 11)], 5)
        rim(k, "Drive", [(26, 80), (32, 80)], 5)
    elif key == "BORATWR":
        rim(
            k,
            "Ceramic",
            [(0, 28), (219, 52), (230, 318), (310, 297), (382, 110), (433, 90)],
            5,
        )
        rim(k, "Glass", [(260, 312), (286, 306)], 5)
        if k.fine:
            for y, r in [(234, 317), (300, 301), (386, 110)]:
                rim(k, "Brass", [(y, r), (y + 6, r)], 5)
    elif key == "IUMBILCH":
        k.box("Titanium", (0, 0, 0), (80, 80, 400), 3)
    elif key == "IUMBIL":
        k.box("Ceramic", (0, 0, 0), (80, 80, 207), 3)
        k.box("Brass", (0, 0, 0), (26, 126, 102), 2)
    elif key == "BCOMTWR":
        rim(k, "Titanium", [(0, 26), (290, 12), (390, 4)])
        for y, r in [(106, 78), (169, 146), (297, 54)]:
            rim(
                k,
                "Ceramic",
                [(y - 50, 14), (y, r), (y + 8, r), (y - 32, 16)],
                8,
                hole=True,
            )
        k.box("Brass", (0, 325, 0), (256, 10, 14))
    elif key == "BREFANT":
        k.box("Titanium", (0, 61, 0), (309, 18, 26), 1)
        k.box("Titanium", (0, 54, 0), (30, 109, 27))
    elif key.startswith("BEACN"):
        k.box("Signal", (0, 25, 0), (6, 50, 6))
    else:
        raise ValueError(key)


def galspan(k, key):
    if key == "GALSTA1":
        rim(
            k,
            "Titanium",
            [(-90, 116), (-70, 116), (-19, 67), (19, 67), (70, 116), (90, 116)],
            12,
        )
        rim(k, "Glass", [(-12, 68), (12, 68)], 12)
        if k.fine:
            for h in (-70, -17, 15, 68):
                r = 117 if abs(h) > 20 else 68
                rim(k, "Brass", [(h, r), (h + 2, r)], 12)
    elif key == "GALSTA2":
        rim(
            k,
            "Ceramic",
            [
                (-257, 121),
                (-205, 126),
                (-178, 40),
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
        radial(k, "Titanium", [(106, 38, -255, -205), (244, 21, -110, -90)], 6, 1)
        rim(
            k,
            "Ceramic",
            [(-61, 143), (-36, 185), (-17, 185), (42, 143), (12, 101), (-48, 101)],
            6,
            hole=True,
        )
        rim(
            k,
            "Titanium",
            [(-36, 186), (-18, 186), (-18, 181), (-36, 181)],
            6,
            hole=True,
        )
        for x, z, h in [(-17, 8, 257), (18, 1, 205), (-9, -13, 178), (1, 21, 130)]:
            k.box("Titanium", (x, h / 2 + 32, z), (12, h - 64, 12), 0.8)
            k.box("Signal", (x, h, z), (4, 5, 4))
        if k.fine:
            for h, r in [(-243, 127), (-217, 129), (-155, 54), (-118, 54), (57, 60)]:
                rim(k, "Titanium", [(h, r), (h + 4, r)], 6)
            for h in (-28, -21):
                rim(
                    k,
                    "Drive",
                    [(h, 186.5), (h + 1, 186.5), (h + 1, 184), (h, 184)],
                    6,
                    hole=True,
                )
    elif key in ("GALSTA9", "GALSTA3"):
        # The port arm uses its own socket origin. Measure from the tower face.
        port = key == "GALSTA3"
        z = -218.347 if port else -559.44
        y = -24.45 if port else -115.4
        slab(
            k,
            "Titanium",
            [(y - 50, 56.9, z + 18.6, z + 37.4), (y, 58.88, z, z + 93.3)],
            1,
        )
        slab(
            k,
            "Ceramic",
            [
                (y + 83, 54, z, z + 131),
                (y + 149, 52.4, z, z + 75),
                (y + 332, 49, z, z + 55),
                (y + 664.6, 28.1, z, z + 18.6),
            ],
            1,
        )
        if port:
            # Continuous splayed jambs from the lip past the docking locator.
            slab(k, "Titanium", [(y, 58.85, z, z + 76), (-9.95, 58.7, z, z + 76)])
            k.box("Titanium", (0, y + 7.1, z + 134), (74, 14.78, 120))
            k.box("Ceramic", (0, y + 77, z + 65), (110, 18.7, 130))
            k.box("Titanium", (0, y + 77, z + 160), (76, 18.7, 62))
            for s in (-1, 1):
                k.loft(
                    "Ceramic",
                    [
                        [
                            (s * x, h, z + d)
                            for x, d in [(w, 0), (56, 0), (37, 195), (w, 195)]
                        ]
                        for h, w in [(-9.95, 36.9), (10.61, 29.6), (42.66, 29.6)]
                    ],
                )
                k.box("Drive", (s * 38, 18, z - 0.4), (2, 36, 1))
                k.box("Signal", (s * 40, -5, z - 0.4), (5, 2, 1))
            runway(k, "galspan", z + 338, z, -9.82, 36, 10)
            bulkheads(k, "galspan", z + 184, z + 4, -9.65, 42.74, 36.4, 29.1, 10)
            k.box("Deck", (0, 43.6, z + 94), (58.8, 1, 180))
            k.box("Ink", (0, 18, z + 343), (80, 58, 6))
            if k.fine:
                for s in (-1, 1):
                    k.box("Deck", (s * 14, 16, z + 340), (27, 51, 1))
                    k.box("Drive", (s * 16, 8, z + 339), (18, 0.5, 1))
                    k.box("Brass", (s * 2, 10, z + 339), (0.8, 39, 1))
        else:
            slab(k, "Ceramic", [(y, 58.88, z, z + 94), (y + 83, 55, z, z + 131)], 1)
            for s in (-1, 1):
                k.box("Titanium", (s * 20, y - 12, z - 2), (34, 82, 7), 1)
        if k.fine:
            # Glazing and utility raceways on the rear of each spire.
            for j in range(11):
                dy = 163 + j * 43
                d = 75 - (dy - 149) * 0.11
                w = 48 - (dy - 160) * 0.046
                k.box("Titanium", (0, y + dy, z + d), (w * 1.85, 31, 6), 0.7)
                for row in (-7, 7):
                    k.box("Ink", (0, y + dy + row, z + d + 3), (w * 1.52, 9, 3))
                    for i in range(-3, 4):
                        k.box(
                            "Drive",
                            (i * w * 0.21, y + dy + row, z + d + 5),
                            (w * 0.13, 2.2, 1.5),
                        )
        # Cantilever and angled root.
        k.loft(
            "Titanium",
            [
                [(s * w, y + dy, z + d) for s, dy in [(-1, sill), (1, sill), (1, h), (-1, h)]]
                for d, w, h, sill in [
                    (190 if port else 89, 42 if port else 49, 78, 55 if port else 0),
                    (280, 29, 50, 46 if port else 0),
                    (407, 16, 116, 42 if port else 0),
                    (530, 3, 49, 0),
                ]
            ],
            1,
        )
        if k.fine:
            for j in range(12):
                dy = 102 + 46 * j
                w = 55 - max(0, dy - 110) * 0.048
                k.box("Titanium", (0, y + dy, z - 1), (w * 1.86, 42, 3), 0.6)
                k.box("Ink", (0, y + dy, z - 2.7), (w * 1.3, 19, 1.2))
                for i in range(-3, 4):
                    k.box("Drive", (i * w * 0.175, y + dy, z - 3.5), (w * 0.109, 3, 1))
                k.box("Brass", (0, y + dy - 16, z - 2.7), (w * 1.2, 1.3, 1))
            for s in (-1, 1):
                k.box("Signal", (s * 24, y + 665, z + 8), (4, 3, 4))
    elif key == "GALSTBAY":
        # Recessed header over the 72.45 to 57.97 m tapered entrance.
        k.box("Titanium", (0, 26.65, -216.5), (58, 32.08, 3.7))
        for sign, level in [(1, 29), (-1, -40)]:
            k.loft(
                "Brass",
                [
                    [(x, level + sign * h, d) for x, h in [(-9, 5), (0, -7), (9, 5)]]
                    for d in (-219, -218)
                ],
            )
            k.box("Brass", (0, level + sign * 8, -218.6), (22, 1.6, 1))

    elif key == "GALSTA4":
        # Sweep a curved radial vane, narrowing at its root and keel.
        def sector(material, profile, bevel=0):
            k.loft(
                material,
                [
                    [(r * sin(a), h, 252.9 - r * cos(a)) for h, r in profile]
                    for a in np.linspace(-tau / 20, tau / 20, 9 if k.fine else 5)
                ],
                bevel,
            )

        sector(
            "Ceramic",
            [(-103, 150), (-82, 216), (-49, 276), (-4, 328), (19, 329), (103, 224)],
            1,
        )
        sector("Titanium", [(-5, 327), (-5, 331), (19, 332), (19, 327)])
        if k.fine:
            for j in range(-2, 3):
                a = j * 0.112
                k.loft(
                    "Titanium",
                    [
                        [
                            (r * sin(a + t), h + dh, 252.9 - r * cos(a + t))
                            for t, dh in [
                                (-0.018, -2),
                                (0.018, -2),
                                (0.018, 2),
                                (-0.018, 2),
                            ]
                        ]
                        for h, r in [
                            (-87, 200),
                            (-49, 276),
                            (-5, 328),
                            (20, 329),
                            (96, 233),
                        ]
                    ],
                )
            for a in np.linspace(-0.288, 0.288, 23):
                k.box("Drive", (332 * sin(a), 7, 252.9 - 332 * cos(a)), (4, 9, 2))
            for y, r in [(34, 311), (64, 274)]:
                sector(
                    "Titanium",
                    [(y - 2, r - 4), (y - 2, r + 5), (y + 2, r + 1), (y + 2, r - 8)],
                )
    elif key == "GALSTA5":
        # The two folded leaves hinge to the underside of the dock. Their
        # local Y axis extends out along the ship approach after attachment.
        k.loft(
            "Titanium",
            [
                [
                    (x, d, h)
                    for d, h in [(206, -539), (255, -572.3), (319, -568), (257, -565.4)]
                ]
                for x in (3, 37)
            ],
            0.55,
        )
        if k.fine:
            for x in (5, 35):
                k.loft(
                    "Brass",
                    [
                        [
                            (x + u, d, h + v)
                            for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                        ]
                        for d, h in [(206, -539), (257, -565.4), (318, -568)]
                    ],
                )
            k.box("Drive", (20, 317, -568), (24, 1.4, 1.2))
    elif key == "BEACNRED":
        k.box("Signal", (0, 9, 0), (2, 19, 2))
    elif key.startswith("CRATE"):
        k.box("Brass", (0, 1.5, 0), (3, 3, 3), 0.2)
    elif key == "CRANE1":
        k.box("Titanium", (0, -2, 0), (4, 4, 4), 0.2)
    else:
        raise ValueError(key)


def build(name, parts, fine):
    kit = Kit(fine)
    templates = {}
    poses = set()
    recipe = {"sol_starbase": sol, "bora_station": bora, "galspan_station": galspan}[
        name
    ]
    for part in parts.values():
        if part["fields"]["TYPE"] == [11]:
            continue
        key = part["key"]
        pose = (key, *part["origin"].round(2), *part["matrix"].round(5).flat)
        if pose in poses:
            continue
        poses.add(pose)
        if key not in templates:
            template = Kit(fine)
            recipe(template, key)
            templates[key] = template
        for (_, finish, r), body in templates[key].bodies.items():
            # Keep the contract's nine batches. Reserve a small paint swatch
            # on each sheet for the neutral lining and recessed runway slots.
            kit.group = finish if finish in ("Wall", "Slot") else key
            finish = {"Wall": "Titanium", "Slot": "Deck"}.get(finish, finish)
            points = np.array(body.points) @ part["matrix"].T + part["origin"]
            kit.raw(finish, (points[:, [0, 2, 1]] * [1, -1, 1]).tolist(), body.faces, r)
    return kit


PALETTE = {
    "sol_starbase": ("aeb3b8", "787f87", "b58931", "f8f8f8", "ff8d23"),
    "bora_station": ("726353", "55575a", "b57d3b", "ffcf83", "ef5122"),
    "galspan_station": ("73788f", "494e64", "d8b544", "bee3ff", "ff3321"),
}


def weather(materials, faction="sol"):
    """Staggered armour cassettes with scored edges, heat vents and runoff."""
    if "Deck" in materials:
        deck_finish(materials["Deck"], faction)
    for key in ("Ceramic", "Titanium", "Lagoon", "Brass"):
        if key not in materials:
            continue
        shader = materials[key].node_tree.nodes["Principled BSDF"]
        image = shader.inputs[0].links[0].from_node.image
        w, h = image.size
        y, x = np.mgrid[:h, :w]
        rng = np.random.default_rng(137)
        u = (x + 64 * (y // 64)) % 128
        v = y % 64
        edge = np.minimum.reduce([u, v, 127 - u, 63 - v])
        grime = rng.normal(0, 0.035, (h, w)) + rng.normal(0, 0.038, (1, w))
        grime += rng.normal(0, 0.09, (8, 4))[y // 64, ((x + 64 * (y // 64)) // 128) % 4]
        grime[edge < 2] -= 0.36
        grime[edge == 3] += 0.26
        grime[
            (np.minimum(u, 127 - u) - 8) ** 2 + (np.minimum(v, 63 - v) - 8) ** 2 < 6
        ] -= 0.64
        grille = (
            (v > 14) & (v < 49) & (u > 80) & (u < 116) & ((x // 128 + y // 64) % 3 == 0)
        )
        grime[grille] -= 0.23
        grime[grille & (v % 5 < 3)] -= 0.39
        if key == "Brass":
            # Hammered foil on the thermal shields, including the port face.
            from tools.studio.finishes import brushed

            grime = 0.34 * brushed(w)[:, :, 0] + 0.09 * grime
        if key == "Lagoon":
            grime = (
                (x % 32 == 0) * 0.45 + (y % 8 == 0) * 0.21 + rng.normal(0, 0.06, (h, w))
            )
        data = np.array(image.pixels[:], dtype="f").reshape(h, w, 4)
        data[:, :, :3] *= np.clip(0.98 + grime, 0.1, 1.45)[:, :, None]
        image.pixels.foreach_set(data.ravel())
        image.update()
        image.pack()


def sol_paint(materials):
    """Calibrate weathered sRGB paint while preserving seam and scuff contrast."""
    from tools.studio.finishes import texture
    import bpy

    targets = {
        "Deck": (56, 68, 76),
        "Ceramic": (174, 179, 184),
        "Titanium": (120, 127, 135),
        "Brass": (181, 137, 49),
    }
    for role, rgb in targets.items():
        node = (
            materials[role]
            .node_tree.nodes["Principled BSDF"]
            .inputs[0]
            .links[0]
            .from_node
        )
        old = node.image
        # The generated byte buffers hold display-space RGB.
        paint = np.array(old.pixels[:]).reshape(512, 512, 4)[:, :, :3]
        paint *= np.array(rgb) / (255 * np.median(paint, axis=(0, 1)))
        if role == "Deck":
            paint[:16, :16] = np.array((32, 46, 59)) / 255
        elif role == "Titanium":
            paint[:16, :16] = np.array((132, 128, 128)) / 255
        name = old.name
        node.image = texture(name + " calibrated", paint)
        bpy.data.images.remove(old)
        node.image.name = name


def station_finishes(name):
    """Keep the station material roles independently editable in both LODs."""
    import bpy

    if name == "sol_starbase":
        for level in ("near", "far"):
            for obj in bpy.data.collections[level].objects:
                if obj.name.startswith(("Wall |", "Slot |")):
                    for loop in obj.data.uv_layers.active.data:
                        loop.uv = (8 / 512, 8 / 512)
        return
    # Start from the matching alloy or coating and share its baked paint.
    if name == "bora_station":
        variants = [
            ("BMB-BORAMAIN", "Ceramic", "Pearl"),
            ("BMB-BINDER", "Brass", "Ochre"),
        ]
    else:
        variants = [("GALSTA4", "Ceramic", "Lagoon")]
        bpy.data.materials["Brass"].name = "Pearl"
    for group, base, role in variants:
        paint = bpy.data.materials[base].copy()
        paint.name = role
        for level in ("near", "far"):
            for obj in bpy.data.collections[level].objects:
                if (
                    obj.name.startswith(group + " |")
                    and obj.active_material.name == base
                ):
                    obj.active_material = paint
    for level in ("near", "far"):
        for obj in bpy.data.collections[level].objects:
            group = obj.name.split(" |")[0]
            obj.name = f"{group} | {obj.active_material.name} | {level}"


def metal_maps(design):
    """Pack the constant Cycles factors and fine scuffs into SHP1's G/B channels."""
    import bpy
    from tools.studio.finishes import brushed, texture

    wear = brushed(512)
    for role in design["required_materials"]:
        mat = bpy.data.materials[role]
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes["Principled BSDF"]
        metal, rough = shader.inputs["Metallic"], shader.inputs["Roughness"]
        if metal.is_linked or not shader.inputs["Base Color"].is_linked:
            continue
        amount = 0.09 if role in ("Lagoon", "Ochre") else 0.05
        values = np.concatenate(
            [
                np.ones_like(wear),
                rough.default_value + amount * wear,
                metal.default_value - 0.03 * wear,
            ],
            axis=2,
        )
        image = nodes.new("ShaderNodeTexImage")
        image.location = (-840, -55)
        image.image = texture(role + " wear", values, color=False)
        separate = nodes.new("ShaderNodeSeparateRGB")
        separate.location = (-455, -35)
        links.new(image.outputs["Color"], separate.inputs[0])
        links.new(separate.outputs["G"], rough)
        links.new(separate.outputs["B"], metal)


def create(name, parts):
    import bpy
    from tools.studio import author
    from tools.studio.finishes import FINISHES
    from tools.studio.ocf_starbases_b import station_glass

    paint, alloy, trim, light, beacon = PALETTE[name]
    FINISHES.update(
        Ink=("27303a", 0.74, 0.34),
        Deck=("788796", 0.49, 0.63),
        Ceramic=(paint, 0.33, 0.45),
        Titanium=(alloy, 0.64, 0.47),
        Brass=(trim, 0.68, 0.37),
        Lagoon=("364383", 0.4, 0.26),
        Drive=(light, 0.15, 0.24),
        Signal=(beacon, 0.15, 0.24),
    )
    if name == "sol_starbase":
        FINISHES.update(
            Deck=("38444c", 0.24, 0.66),
            Ceramic=(paint, 0.12, 0.62),
            Titanium=(alloy, 0.55, 0.52),
            Brass=(trim, 0.68, 0.49),
            Ink=("0c141c", 0.42, 0.58),
        )
    design = library.specification(name)
    folder = library.location(design, library.BUNDLED)
    folder.mkdir(parents=True, exist_ok=True)
    scale = 0.006 if name == "bora_station" else 0.014
    author.make_source(
        design,
        lambda fine: build(name, parts, fine),
        {
            m: 1 / 16 if m == "Deck" else scale
            for m in FINISHES
            if m in ("Ceramic", "Titanium", "Brass")
            or m == "Deck"
            or (name == "sol_starbase" and m == "Lagoon")
        },
        lambda mats: weather(mats, name.split("_")[0]),
    )
    if name == "sol_starbase":
        from tools.studio.capital import export_channels

        paints = {role: bpy.data.materials[role] for role in design["required_materials"]}
        sol_paint(paints)
        metal_maps(design)
        export_channels(paints)
    station_finishes(name)
    if name != "sol_starbase":
        station_wear(design)
    from tools.studio.starbase_docks import register

    register(name, parts)
    station_glass(name)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    export(design, folder)


def station_wear(design):
    import bpy
    from tools.studio.capital import export_channels

    paints = {role: bpy.data.materials[role] for role in design["required_materials"]}
    # The trim variants inherit alloy defaults from their shared base paint.
    for role in ("Ceramic", "Lagoon", "Ochre", "Pearl"):
        if role in paints:
            paints[role].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.14
    metal_maps(design)
    export_channels(paints)


def export(design, folder):
    import bpy
    from tools.studio import author

    # The 74 repeated habitat castings use a single chamfer in the flight mesh.
    # Retain the rounded second segment in the source and Cycles review.
    for obj in bpy.data.collections["near"].objects:
        if obj.name.startswith("BMB-BHABMAIN |"):
            for modifier in obj.modifiers:
                if modifier.type == "BEVEL":
                    modifier.segments = 1
    for level in ("far", "near"):
        author.export_level(design, level, folder / (level + ".glb"))
    # Render the editable source, without the flight-only bevel simplification.
    bpy.ops.wm.open_mainfile(filepath=str(folder / "source.blend"), use_scripts=False)


def render(name, reference, prefix, views, width, samples):
    import bpy
    from mathutils import Vector

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    if not any(d.use for d in prefs.devices):
        raise RuntimeError("OptiX required")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    if name == "galspan_station" and prefix == "study":
        scene.cycles.denoiser = "OPTIX"
    scene.cycles.max_bounces = 3
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = width
    scene.render.resolution_y = width * 9 // 16
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.file_format = "PNG"
    scene.world = bpy.data.worlds.new("Cold fill")
    scene.world.color = (0.36, 0.42, 0.54)
    scene.world.use_nodes = True
    nodes = scene.world.node_tree.nodes
    links = scene.world.node_tree.links
    bg = nodes["Background"]
    mix = nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (0.38, 0.45, 0.58, 1)
    mix.inputs[2].default_value = (0.002, 0.004, 0.009, 1)
    links.new(nodes.new("ShaderNodeLightPath").outputs[0], mix.inputs[0])
    links.new(mix.outputs[0], bg.inputs[0])
    scene.view_settings.look = "Medium High Contrast"
    for direction, power, color in [
        ((-3, 4, 2), 6, (1, 0.88, 0.72)),
        ((2, 1, -3), 5, (0.52, 0.72, 1)),
        ((1, -2, 3), 1.4, (0.76, 0.84, 1)),
    ]:
        bpy.ops.object.light_add(type="SUN")
        lamp = bpy.context.object
        lamp.rotation_euler = (
            Vector((direction[0], -direction[2], direction[1]))
            .to_track_quat("Z", "Y")
            .to_euler()
        )
        lamp.data.energy = power
        lamp.data.color = color
        lamp.data.angle = 0.14
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.data.clip_end = 100000
    cam.data.clip_start = 0.5
    for view in views:
        if view == "dock":
            cam.data.type = "PERSP"
            cam.data.lens = 46
            pos, normal = map(np.array, DOCK[name])

        else:
            basis, center, span = probe.frame(reference, probe.VIEWS[view])
            normal = basis[2]
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = span
            pos = center + normal * 25000
        cam.location = pos[[0, 2, 1]] * [1, -1, 1]
        cam.rotation_euler = (
            Vector(normal[[0, 2, 1]] * [1, -1, 1]).to_track_quat("Z", "Y").to_euler()
        )
        scene.render.filepath = str(PRIVATE / f"{name}-{prefix}-{view}.png")
        bpy.ops.render.render(write_still=True)


def comparison(name, reference):
    """Only the study hero is published. Keep all reference imagery private."""
    from PIL import Image, ImageDraw, ImageFont
    from tools.studio import scrub

    spec = library.specification(name)
    folder, stats = library.audited(spec, library.BUNDLED)
    values = probe.scores(reference, probe.glb_triangles(folder / "near.glb"))
    if min(values.values()) < 0.90:
        raise ValueError(values)
    print(name, values)
    canvas = Image.new("RGB", (3264, 5024), "#111821")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, text, size=32, color="#eef3f8"):
        font = ImageFont.truetype("segoeui.ttf", size)
        draw.text((x, y), text, font=font, fill=color)

    label(32, 14, spec["label"].upper(), 52)
    label(
        1648,
        27,
        f"{spec['retail']['assembly']}     /     {spec['retail']['parts']} PARTS",
        33,
    )
    label(32, 99, "DECODED RETAIL     /     LOD 0", 33, "#e6bf86")
    label(
        1648,
        99,
        "4K REMASTER     /     CYCLES OPTIX     /     128 SAMPLES",
        33,
        "#91e0d9",
    )
    for i, view in enumerate(("hero", "dock", "front", "side", "top")):
        y = 165 + i * 965
        caption = (
            "DOCK 01     /     APPROACH"
            if view == "dock"
            else f"{view.upper()}     /     IoU   {values[view]:.6f}"
        )
        label(32, y, caption, 30)
        for x, mode in [(32, "stock"), (1648, "study")]:
            with Image.open(PRIVATE / f"{name}-{mode}-{view}.png") as img:
                if mode == "study" and (img.size, img.mode) != ((3840, 2160), "RGB"):
                    raise ValueError("Expected RGB UHD study")
                canvas.paste(
                    img.resize((1584, 891), Image.Resampling.LANCZOS), (x, y + 53)
                )
                if mode == "study" and view == "hero":
                    img.convert("RGB").save(folder / "review.png")
    label(
        32, 4975, "2048 × 1152 SILHOUETTE MASKS     /     SHARED FRAMING", 26, "#99b0c5"
    )
    label(
        1648,
        4975,
        f"{stats['near']['triangles']:,} NEAR     /     {stats['far']['triangles']:,} FAR     /     {stats['near']['batches']} BATCHES",
        26,
        "#99b0c5",
    )
    canvas.save(PRIVATE / f"wave20a_{name}_compare.png")
    scrub.clean(folder / "source.blend")


def main(mode, *names):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    for name in names or STATIONS:
        stem, title, count = STATIONS[name]
        with probe.retail() as entries:
            obj, ocf, *_, found = probe.summary(entries, stem)
            if (obj, ocf, found) != (title, stem + ".OCF", count):
                raise ValueError(stem)
            parts = probe.assemble(entries, ocf, mode == "stock")
        reference = probe.triangles(parts)
        views = [*probe.VIEWS, "dock"]
        if mode == "stock":
            probe.preview(parts)
            render(name, reference, mode, views, 1600, 12)
        elif mode == "sheet":
            comparison(name, reference)
        elif mode in ("study", "draft", "build"):
            create(name, parts)
            if mode == "study":
                render(name, reference, mode, views, 3840, 128)
            elif mode == "draft":
                render(name, reference, mode, ["hero", "dock"], 1280, 6)
        else:
            raise ValueError(mode)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:])

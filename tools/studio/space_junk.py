"""A burst pressure hull, unrolled in metres before bending into a drifting section."""

from math import cos, sin, tau
from random import Random

from .parts import Kit
from .rubble import patina

TILING = {"Titanium": 0.26, "Ink": 0.3, "Ceramic": 0.27, "Brass": 0.39, "Ochre": 0.32}


def dress(paints):
    patina(
        paints,
        {
            "Titanium": ("747e85", 0.48, 0.75),
            "Ceramic": ("a39e91", 0.55, 0.46),
            "Brass": ("633b2b", 0.67, 0.6),
            "Ink": ("272427", 0.76, 0.32),
            "Ochre": ("b58640", 0.63, 0.32),
        },
        145,
    )


def build(fine):
    kit = Kit(fine)
    rng = Random(105)
    kit.group = "Fractured hull"
    # Each belt has lost a different length of deck to the blast.
    belts = [(-5.6, 1.4), (-6.1, 3.6), (-4.7, 5.9), (-5.3, 4.1), (-3.6, 5.7), (-2.2, 3.3)]
    for j, (left, right) in enumerate(belts):
        y = -4.5 + 1.5 * j
        for side, end in [(-1, left), (1, right)]:
            # Trace the torn lip in section so the cut exposes the sandwich.
            sections = []
            for k in range(9):
                tip = end + side * rng.uniform(-0.47, 0.94)
                lift = rng.uniform(-0.27, 0.64)
                sections.append((y + 1.5 * k / 8, tip, lift))
            for mat, z, thick, trim in [
                ("Ink", 0.82, 0.29, 0),
                ("Brass", 1.1, 0.08, 0.11),
                ("Ink" if (j + side) % 3 else "Titanium", 1.17, 0.14, 0.22),
            ]:
                rings = []
                for t, x, dz in sections:
                    tip = x - trim * side
                    p = end - side * 0.86
                    rings.append(
                        [(p, t, z), (tip, t, z + dz), (tip, t, z + dz + thick), (p, t, z + thick)]
                    )
                kit.loft(mat, rings)
        lo, hi = left + 0.84, right - 0.84
        kit.box("Ink", ((lo + hi) / 2, y + 0.75, 0.95), (hi - lo, 1.49, 0.33))
        count = max(1, round((hi - lo) / 2.6))
        for k in range(count):
            w = (hi - lo) / count
            x = lo + w * (k + 0.5)
            tone = "Ceramic" if (j + k) % 4 == 0 else "Titanium"
            kit.box(tone, (x, y + 0.75, 1.19), (w - 0.048, 1.44, 0.23), 0.031)
            if j == 1:
                kit.box("Ochre", (x, y + 0.73, 1.313), (w - 0.055, 0.91, 0.024))
                for a in range(3):
                    b = x - w / 2 + 0.22 + w * a / 3
                    kit.plate(
                        "Ink",
                        [
                            (b, y + 0.28),
                            (b + 0.26, y + 0.28),
                            (b + 0.66, y + 1.18),
                            (b + 0.4, y + 1.18),
                        ],
                        1.32,
                        1.336,
                    )
            elif fine:
                kit.box(tone, (x - 0.12, y + 0.74, 1.33), (w * 0.7, 1.08, 0.08), 0.031)
                for s in (-1, 1):
                    kit.box("Ink", (x + s * w * 0.39, y + 0.71, 1.31), (0.055, 0.44, 0.022))
                if (k + 2 * j) % 4 == 0:
                    kit.box("Ink", (x, y + 0.75, 1.38), (w * 0.49, 0.82, 0.06))
                    for i in range(8):
                        kit.box(
                            "Titanium", (x, y + 0.41 + 0.095 * i, 1.42), (w * 0.46, 0.045, 0.09)
                        )
            if fine:
                for s in (-1, 1):
                    for t in (0.14, 1.35):
                        kit.drum("Ink", (x + s * (w / 2 - 0.14), y + t, 1.32), 0.058, 0.06, count=8)

    # I sections with separate flanges and a kink beyond the last intact frame.
    for j, (left, right) in enumerate(
        [(-7.7, 3.4), (-6, 7), (-5.5, 8.4), (-4.8, 5.6), (-3.9, 7.4)]
    ):
        y = -4.36 + 1.88 * j
        for material, z, w, h in [
            ("Titanium", 0.69, 0.43, 0.12),
            ("Brass", 0.31, 0.11, 0.73),
            ("Titanium", -0.07, 0.43, 0.12),
        ]:
            rings = []
            for x, dy, dz in [
                (left, -0.45, 0.25 - j * 0.18),
                (left + 1.9, 0, 0),
                (right - 2, 0, 0),
                (right, 0.25 * (-1) ** j, -1.8 if j == 2 else 0.47 - j * 0.25),
            ]:
                rings.append(
                    [
                        (x + (0.25 * b if dy else 0), y + dy + a * w / 2, z + dz + b * h / 2)
                        for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))
                    ]
                )
            kit.loft(material, rings, 0.016)
        if fine:
            for k in range(-5, 6):
                kit.box("Ink", (k * 0.52, y, 0.32), (0.072, 0.39, 0.62), 0.016)
    for x in (-3.35, -0.6, 2.15):
        for z in (-0.19, -1.64):
            kit.loft(
                "Titanium",
                [
                    [
                        (x + s * 0.18, y, z + t * 0.1)
                        for s, t in ((1, 1), (-1, 1), (-1, -1), (1, -1))
                    ]
                    for y in range(-5, 6)
                ],
            )
        for k in range(-5, 5):
            kit.beam(
                "Brass" if k % 3 else "Titanium",
                (x, k, -0.2 if k % 2 else -1.65),
                (x, k + 1, -1.65 if k % 2 else -0.2),
                0.18,
                0.22,
            )
            if fine:
                kit.box("Ink", (x, k, -0.89), (0.16, 0.14, 1.48), 0.016)
                kit.drum("Titanium", (x, k, -1.76), 0.12, 0.12, count=8)

    # Hollow feed lines. Paired inner and outer rings follow the same split rim.
    for i, (y, z, r, length, droop) in enumerate(
        [
            (-4.1, -0.61, 0.41, 6.9, -1.35),
            (-3.33, -0.54, 0.23, 5.7, 0.18),
            (-3.68, -1.18, 0.18, 7.7, -2.12),
            (0.49, -0.74, 0.52, 6.1, -0.67),
            (1.39, -0.63, 0.28, 4.5, -1.6),
            (2, -0.72, 0.18, 6.3, -0.4),
        ]
    ):
        n = 24 if fine else 9
        angles = [tau * k / n for k in range(n)]
        cut = [0.45 * r * sin(3 * a + i) + 0.22 * r * cos(7 * a) for a in angles]
        rings = []
        for radius in (r, 0.79 * r):
            for x, fall in [(-5 + i * 0.28, 0), (2.6, 0), (length, droop)]:
                rings.append(
                    [
                        (x + (d if fall else 0), y + radius * cos(a), z + fall + radius * sin(a))
                        for a, d in zip(angles, cut)
                    ]
                )
        kit.loft("Titanium" if i % 2 == 0 else "Brass", rings[:3] + rings[3:][::-1], loop=True)
        for x in (-3.35, -0.6, 2.15):
            kit.ring(
                "Ochre" if i == 4 else "Ink", (x, y, z), 1.26 * r, 0.95 * r, 0.27, "x", count=18
            )
            if fine:
                for dx in (-0.14, 0.14):
                    kit.ring(
                        "Ochre" if i % 2 else "Ceramic",
                        (x + dx, y, z),
                        1.29 * r,
                        0.96 * r,
                        0.079,
                        "x",
                        count=18,
                    )

    # Cable looms bent away from their last clamps by decompression.
    for i in range(7 if fine else 3):
        rings = []
        radius = 0.048 + 0.008 * (i % 3)
        count = 18 if fine else 9
        for k in range(count + 1):
            t = k / count
            x = 2.1 + (4.3 + 0.31 * i) * t
            y = -3.1 + i * 0.11 + t * sin(6 * t + i * 0.45)
            z = -1.2 - (0.45 + i * 0.42) * t**2 + 0.35 * sin(8 * t + i * 0.3)
            rings.append(
                [
                    (x, y + radius * cos(a * tau / 6), z + radius * sin(a * tau / 6))
                    for a in range(6)
                ]
            )
        kit.loft("Ink" if i % 2 else "Brass", rings)

    # Roll the deck around the old ship's spine, then cant the whole fragment.
    for body in kit.bodies.values():
        for i, (x, y, z) in enumerate(body.points):
            a = y / 7.8 - 0.28
            y, z = (7.8 + z) * sin(a) + 2, (7.8 + z) * cos(a) - 7.15
            body.points[i] = (x * cos(0.32) - z * sin(0.32), y, x * sin(0.32) + z * cos(0.32))
    return kit

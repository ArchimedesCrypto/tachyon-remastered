"""Star Patrol picket frigate. Broadside launch galleries flank a stepped citadel."""

from . import capital
from .campaign import Ship, BLUE, DARK, GOLD, PALE, STEEL, lamp

TILING = {STEEL: 0.097, BLUE: 0.103, GOLD: 0.115, PALE: 0.12, "Signal": 1 / 20}


def dress(paints):
    capital.dress_hull(
        paints,
        672,
        10,
        0,
        4.68,
        20,
        bora=False,
        tint={PALE: (0.6, 0.66, 0.73), STEEL: (0.76, 0.83, 0.92), BLUE: (0.58, 0.41, 0.67)},
        plume=("fff3ab", "ffbe54", "ff8110", "fa3206", "d60601"),
    )
    import bpy

    lamp(paints, "1744ff", 6)
    lens = paints["Copper"].node_tree.nodes["Principled BSDF"]
    lens.inputs["Base Color"].default_value = (0.36, 0.003, 0.001, 1)
    lens.inputs["Emission"].default_value = (1, 0.004, 0.001, 1)
    slit = paints["Pearl"].node_tree.nodes["Principled BSDF"]
    slit.inputs["Emission"].default_value = (0.89, 0.64, 0.34, 1)
    slit.inputs["Emission Strength"].default_value = 2.35
    # Both lamps are visible on the static export frame. Alternate double flashes in source.
    for mat, phase in (("Drive", 0), ("Copper", 12)):
        power = paints[mat].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        for frame in range(1, 26):
            tick = (frame - 1 - phase) % 24
            power.default_value = 5 if frame in (1, 25) else 11 if tick in (1, 2, 5, 6) else 0.05
            power.keyframe_insert(data_path="default_value", frame=frame)
    bpy.context.scene.frame_end = 24
    bpy.context.scene.frame_set(1)


def turret(k, y, s):
    k.drum(DARK, (0, y, s * 6.17), 4.17, 1.24, count=40)
    k.ring(PALE, (0, y, s * 6.68), 4.28, 3.67, 0.56, count=40)
    k.drum(BLUE, (0, y, s * 7.34), 3.56, 1.93, count=16)
    k.shell(
        STEEL,
        [
            (y + d, w, *sorted((s * 7, s * h)))
            for d, w, h in ((-3.68, 2.44, 8.62), (-1.7, 3.52, 9.57), (2.67, 3.22, 9.36))
        ],
    )
    for x in (-1.19, 1.19):
        k.barrel(x, s * 8.11, y - 13.4, y - 2.32, 0.49)
        k.box(DARK, (x, y - 3.6, s * 8.14), (1.71, 1.57, 1.86))
        if k.fine:
            for i in range(5):
                k.box(BLUE, (x, y - 0.75 + i * 0.6, s * (9.55 - i * 0.026)), (1.54, 0.31, 0.21))


def build(fine):
    k = Ship(fine, 672, 4)
    k.armour(
        [
            (-49, 5, -2.3, 1.18),
            (-41, 9, -4.1, 3.87),
            (-30, 11, -5.97, 5.97),
            (-11, 11, -5.97, 5.97),
            (14, 10, -5.48, 6.45),
            (34, 10, -5, 5.48),
            (43, 6, -3.64, 3.69),
        ],
        STEEL,
        shoulder=BLUE,
        cut=0.22,
    )
    turret(k, -21, 1)
    turret(k, -17, -1)
    # Command tower and overhanging armoured brow.
    k.armour(
        [(-8, 3.8, 5.15, 6.76), (-1, 6.7, 5.2, 11.7), (11, 6.97, 5.08, 13.7), (21, 4.3, 5.12, 8.08)],
        BLUE,
        deck=STEEL,
        side=PALE,
    )
    k.armour(
        [(1.7, 6.49, 11.47, 14.56), (4, 8.49, 10, 15.79), (11, 7.27, 10, 15.22), (15, 4.48, 10, 13.45)],
        STEEL,
        shoulder=BLUE,
    )
    for y, z, w in ((1.33, 13.14, 12.28), (-49.38, -0.65, 6.78)):
        k.box(DARK, (0, y, z), (w, 0.86, 1.54))
        k.box("Glass", (0, y - 0.44, z), (w * 0.96, 0.18, 1.05))
        k.box(PALE, (0, y - 0.49, z + 0.67), (w, 0.29, 0.23))
        k.box("Pearl", (0, y - 0.53, z), (w * 0.93, 0.15, 0.44))
        if fine:
            for j in range(13):
                k.box(STEEL, ((j - 6) * w / 13, y - 0.62, z), (0.18, 0.27, 1.12))
    k.drum(DARK, (0, 8, 15.7), 2.61, 1.12)
    k.drum(PALE, (0, 8, 16.42), 2.24, 0.61)
    k.drum(STEEL, (0, 8, 18.25), 0.27, 3.71)
    k.box(BLUE, (0, 8, 18.16), (6.11, 0.67, 0.87))
    k.drum("Signal", (0, 8, 20.18), 0.25, 0.35)
    for s in (-1, 1):
        x = 10 * s
        k.armour(
            [
                (9, 2.65, -3.66, 3.41, x),
                (20, 6.42, -6.68, 6.57, x),
                (35, 7.66, -7.24, 7.11, x),
                (43, 5.73, -5.72, 5.46, x),
            ],
            BLUE,
            deck=STEEL,
            side=PALE,
            pitch=1.18,
        )
        k.burner(x, 49, 0, 4.68)
        # Paired casemates form the roof and sill of an open launch well.
        for z in (-4.4, 4.4):
            k.armour(
                [
                    (-26, 1.38, z * 0.65 - 1.28, z * 0.65 + 1.28, 10 * s),
                    (-10, 3.51, z - 1.96, z + 1.96, 12.55 * s),
                    (12, 3.86, z - 2.29, z + 2.29, 12.62 * s),
                    (24, 2.7, z - 1.6, z + 1.6, 14 * s),
                ],
                STEEL,
                side=BLUE,
                deck=BLUE,
                pitch=1.16,
            )
        k.box(DARK, (11.31 * s, 1, 0), (3.21, 29, 6.49))
        for y in (-12, 13):
            k.box(STEEL, (13.24 * s, y, 0), (4.29, 3.37, 6.2))
            k.box(GOLD, (15.42 * s, y, 0), (0.28, 1.42, 5.3))
        for z in (-2.28, 2.28):
            k.box(PALE, (15.29 * s, 0, z), (0.53, 21.3, 0.52))
            k.box("Signal", (15.61 * s, 0, z), (0.18, 20.9, 0.16))
        if fine:
            for i in range(17):
                k.box(STEEL, (13.16 * s, -10 + i * 1.25, 0), (0.58, 0.27, 4.93))
                k.box("Pearl", (14.52 * s, -10 + i * 1.25, -1.96), (0.57, 0.29, 0.19))
            k.box(BLUE, (x, 27, 6.81), (8.31, 9.54, 0.77))
            for j in range(9):
                k.box(DARK, (x, 23 + j, 7.17), (7.81, 0.68, 0.33))
                k.box(PALE, (x, 23 + j, 7.39), (7.4, 0.28, 0.31))
        # Stacked patrol chevrons across the foredeck and down each flank.
        for y in (-39, -35.72):
            k.loft(
                GOLD,
                [
                    [
                        (s * u, y + 0.53 * u + d, 4.1 + 0.191 * (y + 41 + 0.53 * u + d) + h)
                        for d, h in ((0, -0.5), (1.48, -0.5), (1.48, 0), (0, 0))
                    ]
                    for u in (0.05, 7.14)
                ],
            )
        for y in (-29.37, -26.67, -23.97):
            for z in (-1, 1):
                k.loft(
                    GOLD,
                    [
                        [
                            (s * u, y + v + f * 1.74, z * f * 2.91)
                            for u, v in ((10.92, 0), (11.21, 0), (11.21, 1.29), (10.92, 1.29))
                        ]
                        for f in (0.012, 1)
                    ],
                )
        if fine:
            # Access caps, bolt circles and armoured cable runs along the gallery roof.
            for j in range(4):
                y = -6 + j * 4.7
                z = 6.53 + 0.015 * (y + 10)
                k.drum(DARK, (s * 12.34, y, z), 1.28, 0.26)
                k.drum(STEEL, (s * 12.34, y, z + 0.19), 1.08, 0.22, count=12)
                for dx in (-0.61, 0.61):
                    for dy in (-0.61, 0.61):
                        k.drum(PALE, (s * 12.34 + dx, y + dy, z + 0.32), 0.114, 0.13, count=6)
            for j in range(3):
                k.beam(
                    STEEL,
                    (s * (9.23 + j * 0.43), -7, 6.16),
                    (s * (9.23 + j * 0.43), 10, 6.51),
                    0.26,
                    0.38,
                )
            for j in range(7):
                k.box(DARK, (s * 11.18, -17.9 + j * 1.14, 0), (0.39, 0.66, 4.8))
        for y, z in ((-10, 6.59), (12, -6.93)):
            k.drum(DARK, (s * 13.06, y, z), 0.97, 0.62)
            k.drum("Drive" if s * z > 0 else "Copper", (s * 13.06, y, z * 1.063), 0.66, 0.66)
    return k

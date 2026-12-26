"""Baronial courier. A flared armoured cabin, swept landing skegs and three inline bells."""

from .npc import ALLOY, BLACK, PAINT, RED, STEEL, Slipway, patina

ENGINE = (2.72, 0, 1.01, 2.72, 0.92)
TILING = {"Signal": 1 / ENGINE[3], STEEL: 0.22, ALLOY: 0.23, PAINT: 0.36, RED: 0.31}


def dress(paints):
    patina(
        paints, 404, ENGINE, (0.74, 0.67, 0.62), (0.55, 0.5, 0.47), "a6793a", "5c1c25", lens="ffd68c"
    )


def build(fine):
    k = Slipway(fine, 404, 1.57)
    roof = k.fuselage(
        [
            (-14, 1.84, -0.74, 0.35),
            (-12.8, 2.63, -1.13, 0.79),
            (-9.2, 3.21, -1.38, 1.74),
            (-2, 4.23, -1.69, 2.24),
            (7.4, 5.11, -1.94, 2.51),
            (11.94, 4.14, -1.57, 1.65),
        ],
        {0: ALLOY, 1: RED, 7: RED, 3: ALLOY, 5: ALLOY, (0, 0): RED, (4, 0): RED},
        0.31,
    )
    # The inset wheelhouse is shaded by the overhanging brow.
    k.shell(BLACK, [(-13.26, 2.14, 0.24, 1.24), (-10, 2.71, 0.61, 1.98)])
    k.shell("Glass", [(-13.38, 1.99, 0.45, 1.17), (-10.1, 2.81, 0.91, 1.86)], chamfer=0.19)
    k.shell(RED, [(-13.53, 2.11, 1.12, 1.31), (-10.21, 2.88, 1.66, 2.09), (-6.2, 2.21, 1.79, 2.04)])
    for i in (-2, -1, 0, 1, 2):
        k.beam(PAINT, (i * 0.78, -13.41, 0.49), (i * 0.74, -13.42, 1.19), 0.062, 0.085)
    k.box(PAINT, (0, -13.54, 1.22), (3.14, 0.08, 0.084))
    for s in (-1, 1):
        for j in range(5):
            for i in (1 if s > 0 else 7, 2 if s > 0 else 6):
                u = 0.84 if s > 0 else 0.07
                k.flash(
                    roof[j, i], PAINT, [(u, 0.005), (u + 0.09, 0.005), (u + 0.09, 0.995), (u, 0.995)]
                )
        # Split gold chevrons on the passenger deck.
        for y in (0.09, 0.28, 0.47):
            k.flash(
                roof[3, 0],
                PAINT,
                [
                    (0.5 + s * 0.01, y),
                    (0.5 + s * 0.31, y + 0.15),
                    (0.5 + s * 0.28, y + 0.19),
                    (0.5 + s * 0.01, y + 0.08),
                ],
            )
        k.grille(roof[4, 0], (0.5 + s * 0.26, 0.23, 0.5 + s * 0.42, 0.8), 10)
        # Outboard fairings wrap around the undercarriage.
        rail = k.fuselage(
            [
                (-7.6, 0.22, -0.77, -0.16, s * 3.29),
                (-1, 0.84, -1.42, 0.66, s * 4.31),
                (7.18, 1.23, -1.74, 0.99, s * 5.11),
                (10.5, 0.66, -1.01, 0.35, s * 4.81),
            ],
            {0: RED, 1: PAINT, 7: PAINT, 4: RED, 2: ALLOY, 6: ALLOY},
        )
        k.grille(rail[1, 0], (0.18, 0.51, 0.82, 0.91), 11)
        fin = k.foil(
            s,
            [
                (-0.94, -6.31, 7.56, 3.66, 0.54),
                (-3.05, -1, 9.04, 4.96, 0.39),
                (-4.81, 3.77, 9.72, 5.71, 0.18),
            ],
            {0: RED, 2: PAINT, 3: RED, 5: ALLOY, (1, 1): RED},
            vertical=True,
        )
        k.flash(fin[1, 1], PAINT, [(0, 0.68), (1, 0.68), (1, 0.78), (0, 0.78)])
        k.shell(
            BLACK,
            [
                (3.54, 0.17, -4.86, -4.54, s * 5.71),
                (4.52, 0.39, -4.99, -4.54, s * 5.71),
                (9.93, 0.31, -4.99, -4.66, s * 5.71),
            ],
        )
        for j in (2, 3):
            wall = roof[j, 2 if s > 0 else 6]
            k.flash(wall, BLACK, [(0.33, 0.04), (0.66, 0.04), (0.66, 0.96), (0.33, 0.96)])
            for i in range(8 if fine else 3):
                v = 0.07 + i * (0.11 if fine else 0.29)
                k.flash(wall, "Glass", [(0.37, v), (0.62, v), (0.62, v + 0.09), (0.37, v + 0.09)], 0.08)
                if fine:
                    k.flash(
                        wall,
                        "Drive",
                        [(0.46, v), (0.51, v), (0.51, v + 0.056), (0.46, v + 0.056)],
                        0.074,
                    )
    # Protective crash panel below the panoramic windows.
    k.shell(ALLOY, [(-14.17, 1.6, -0.65, 0.31), (-13.95, 1.79, -0.7, 0.35)], chamfer=0.29)
    k.box(BLACK, (0, -14.21, -0.13), (1.66, 0.14, 0.56))
    if fine:
        for i in range(-5, 6):
            k.box(STEEL, (0.14 * i, -14.3, -0.13), (0.056, 0.09, 0.5))
        for i in range(-2, 2):
            k.box("Drive", ((i + 0.5) * 0.72, -13.36, 0.87), (0.23, 0.048, 0.032))
        for s in (-1, 1):
            k.beam(PAINT, (s * 1.38, -13.49, 1.29), (s * 1.83, -10.21, 2.06), 0.081, 0.083)
            k.beam(PAINT, (s * 1.83, -10.22, 2.06), (s * 1.32, -6.31, 2.03), 0.081, 0.083)
            for i in range(4):
                k.box(STEEL, (s * 4.81, 10.52, -0.61 + i * 0.19), (0.8, 0.13, 0.072))
    k.optics(1.09, -14.18, 0.048, 0.154, -1)
    k.optics(1.34, 11.95, -0.95, 0.19, 1)
    k.engines(ENGINE, 13, True)
    return k

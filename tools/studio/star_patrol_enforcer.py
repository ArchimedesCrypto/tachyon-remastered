"""Star Patrol Enforcer. Forward-swept arrestor wings and outboard gun booms."""

from .capital import BLUE, DARK, GOLD, IRON, LIGHT
from .traffic import Slipway, finish

TILING = {IRON: 0.32, LIGHT: 0.29, BLUE: 0.34, GOLD: 0.42, "Signal": 1 / 8}


def dress(paints):
    finish(
        paints,
        2109,
        (2.4, 0, 1, 8),
        {
            LIGHT: (0.73, 0.81, 0.88),
            IRON: (0.81, 0.88, 0.94),
            BLUE: (0.78, 0.54, 0.84),
            GOLD: (1.1, 1.26, 0.88),
        },
        "ffad38",
    )
    # Keep the first frame lit for the static flight profile.
    for mat, color, phase in (
        ("Copper", (0.001, 0.046, 1, 1), 5),
        ("Vermilion", (1, 0.008, 0.003, 1), 0),
        ("Drive", (1, 0.32, 0.04, 1), 10),
    ):
        shader = paints[mat].node_tree.nodes["Principled BSDF"]
        if mat != "Drive":
            shader.inputs["Emission"].default_value = color
        strength = shader.inputs["Emission Strength"]
        for frame in range(1, 252):
            strength.default_value = (
                7 if frame == 1 or (frame - phase) % 18 in (0, 1, 4, 5) else 0.24
            )
            strength.keyframe_insert("default_value", frame=frame)
    import bpy

    bpy.context.scene.frame_set(1)


def build(fine):
    k = Slipway(fine, 21)
    k.fuselage(
        "Command spine",
        [
            (-8.5, 0.36, -0.32, 0.03),
            (-6.2, 0.97, -0.59, 0.48),
            (-3.8, 1.32, -0.77, 0.78),
            (-0.4, 1.68, -1.03, 1.02),
            (3.6, 1.76, -1.09, 1.02),
            (6.6, 0.85, -0.65, 0.45),
        ],
        LIGHT,
        BLUE,
        IRON,
    )
    k.cockpit(
        [
            (-5.62, 0.42, 0.47, 0.69),
            (-3.42, 0.88, 0.69, 1.79),
            (-1.66, 0.92, 0.82, 1.93),
            (-0.25, 0.68, 0.85, 1.12),
        ]
    )
    k.group = "Scanner"
    k.box(DARK, (0, -8.54, -0.14), (0.49, 0.1, 0.16), 0.034)
    k.box("Drive", (0, -8.6, -0.14), (0.32, 0.05, 0.054))
    k.vent((0, 2.34, 1.06), 1.35, 1.9, 12)
    k.box(DARK, (0, 0.34, 1.15), (2.12, 0.54, 0.24), 0.085)
    for s, light in ((-1, "Vermilion"), (1, "Copper")):
        k.box(light, (s * 0.64, 0.34, 1.32), (0.71, 0.47, 0.22), 0.055)
        k.box("Drive", (s * 0.16, 0.34, 1.32), (0.21, 0.46, 0.17), 0.03)
        k.wing(
            s,
            (1.22, -0.54, 5.99, -0.24, 0.45),
            (7.7, -3.81, -0.38, 0.17, 0.16),
            [(0.44, LIGHT), (0.64, BLUE), (0.68, GOLD), (0.89, LIGHT), (1, BLUE)],
        )
        x = s * 2.4
        k.fuselage(
            "Turbine shroud",
            [
                (-1.96, 0.69, -0.52, 0.49, x),
                (0.25, 1.21, -1.12, 1.12, x),
                (4.7, 1.36, -1.24, 1.21, x),
                (7.16, 1.17, -1.11, 1.08, x),
            ],
            IRON,
            LIGHT,
            BLUE,
        )
        k.group = "Ram intakes"
        k.box(DARK, (x, -2.02, -0.02), (1.11, 0.13, 0.76), 0.062)
        if fine:
            for i in range(6):
                k.box(IRON, (x, -2.1, -0.31 + i * 0.115), (0.97, 0.08, 0.042), 0.009)
        k.motor(x, 8.2, 0, 1)
        k.group = "Swept rudders"
        k.loft(
            BLUE,
            [
                [
                    (x + u, y, z)
                    for u, y in ((-0.13, a), (0.13, a), (0.13, b), (-0.13, b))
                ]
                for a, b, z in ((2.9, 6.28, 0.96), (5.79, 6.94, 2.95))
            ],
            0.05,
        )
        k.beam("Pearl", (x, 5.75, 2.95), (x, 6.94, 2.95), 0.28, 0.12, 0.022)
        k.box(light, (x, 6.83, 3.04), (0.18, 0.31, 0.1), 0.028)
        k.vent((x, 1.8, 1.18), 1.1, 1.52, 9)
        x = 6.24 * s
        k.fuselage(
            "Interdiction booms",
            [
                (-5.39, 0.42, -0.31, 0.35, x),
                (-3.42, 0.73, -0.53, 0.7, x),
                (0.87, 0.61, -0.41, 0.65, x),
                (2.33, 0.26, -0.19, 0.33, x),
            ],
            BLUE,
            LIGHT,
            IRON,
            0.81,
        )
        k.laser(x, -7.04, 0.02, 0.202)
        k.box(light, (7.61 * s, -2.13, 0.39), (0.19, 1.21, 0.13), 0.036)
        for y in (-3.17, -2.81):
            k.box(GOLD, (x, y, 0.725), (0.99, 0.17, 0.067), 0.012)
        k.box(BLUE, (x, -1.54, 0.697), (0.97, 1.05, 0.049), 0.012)
        k.digits("21", (x, -1.54, 0.724), 0.66)
        if fine:
            for i in range(7):
                k.box(
                    DARK,
                    (x, 0.06 + i * 0.145, 0.689 - i * 0.0018),
                    (0.68, 0.083, 0.045),
                )
            for i in range(4):
                k.box(
                    GOLD,
                    (s * (1.46 + 0.04 * i), -2.1 + 0.23 * i, 0.37),
                    (0.12, 0.13, 0.28),
                    0.018,
                )
    return k

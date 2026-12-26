"""TRAINING_COMBAT_BEACON / ARENA_BOUY1 • four double-sided range targets."""

from math import cos, sin, tau
from .capital import export_channels, lamp
from .instruments import BLACK, STEEL, AMBER, cladding
from .parts import Kit


def dress(paints):
    cladding(
        paints,
        {STEEL: ("676972", 0.8), BLACK: ("29282a", 0.7), AMBER: ("d36b18", 0.45)},
    )
    export_channels(paints)
    for name, code in (("Drive", "ffae28"), ("Signal", "ff600a")):
        lamp(paints[name], code, 5)
        tree = paints[name].node_tree
        power = tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        for frame, value in ((1, 5), (5, 9), (13, 0.32), (21, 0.32), (25, 5)):
            power.default_value = value
            power.keyframe_insert(data_path="default_value", frame=frame)
        for curve in tree.animation_data.action.fcurves:
            curve.modifiers.new("CYCLES")


def build(fine):
    k = Kit(fine)
    k.group = "Armoured barrel"
    n = 8 if fine else 24
    k.drum(BLACK, (0, 0, 0), 1.69, 5.1, count=n, bevel=0.035)
    for s in (-1, 1):
        for mat, z, r, h in (
            (STEEL, 1.67, 1.83, 0.22),
            (AMBER, 2.08, 1.81, 0.57),
            (STEEL, 2.51, 1.88, 0.25),
            (BLACK, 2.76, 1.52, 0.29),
            (STEEL, 2.96, 1.34, 0.2),
        ):
            k.drum(mat, (0, 0, z * s), r, h, count=n, bevel=0.035)
        k.drum("Signal", (0, 0, 3.24 * s), 0.85, 0.41, count=36)
        k.drum(STEEL, (0, 0, 3.54 * s), 1.02, 0.22, bevel=0.035)
        k.drum(BLACK, (0, 0, 3.81 * s), 0.59, 0.51, bevel=0.035)
        k.ring(AMBER, (0, 0, 3.85 * s), 1.41, 1.15, 0.19, count=48, bevel=0.035)
        k.drum(STEEL, (0, 0, 4.1 * s), 0.68, 0.15, bevel=0.035)
        k.drum("Drive", (0, 0, 4.26 * s), 0.42, 0.22)
        k.drum(BLACK, (0, 0, 4.43 * s), 0.49, 0.14, bevel=0.035)
        k.drum(STEEL, (0, 0, 4.66 * s), 0.17, 0.45)
        for j in range(8):
            a = tau * j / 8
            k.box(
                STEEL,
                (0.88 * cos(a), 0.88 * sin(a), s * 3.85),
                (0.88, 0.16, 0.12),
                0.035,
                a,
            )
            if fine:
                k.box(
                    BLACK,
                    (0.855 * cos(a), 0.855 * sin(a), s * 3.24),
                    (0.15, 0.14, 0.48),
                    0.035,
                    a,
                )
                k.drum(
                    BLACK,
                    (1.29 * cos(a), 1.29 * sin(a), 3.95 * s),
                    0.064,
                    0.055,
                    count=8,
                )
    for j in range(8):
        a = tau * j / 8

        def panel(mat, r, t, z, d, w, h, bevel=0.035):
            k.box(
                mat,
                (r * cos(a) - t * sin(a), r * sin(a) + t * cos(a), z),
                (d, w, h),
                bevel,
                a,
            )

        panel(STEEL, 1.565, 0, 0, 0.22, 1.21, 2.98)
        panel(BLACK, 1.674, 0, 0, 0.1, 0.99, 2.4)
        for s in (-1, 1):
            panel(AMBER, 1.721, 0, s * 1.25, 0.13, 1.04, 0.43)
            if fine:
                for t in (-0.43, 0.43):
                    panel(BLACK, 1.795, t, 1.25 * s, 0.038, 0.078, 0.078, 0)
                    panel(STEEL, 1.69, t, 2.08 * s, 0.075, 0.135, 0.55, 0)
                for t in (-0.22, 0, 0.22):
                    panel(BLACK, 1.68, t, 2.08 * s, 0.045, 0.091, 0.38, 0)
        if j % 2:
            panel("Signal", 1.745, 0, 0, 0.08, 0.73, 0.29, 0)
            for s in (-1, 1):
                panel("Drive", 1.75, 0, s * 0.28, 0.08, 0.64, 0.11, 0)
                if fine:
                    for i in range(6):
                        panel(
                            STEEL, 1.76, 0, s * (0.44 + 0.104 * i), 0.14, 0.76, 0.052, 0
                        )
    k.group = "Impact plates"
    for j in range(4):
        a = tau * j / 4
        u, v = round(cos(a)), round(sin(a))
        axis = "x" if v else "y"

        def at(r, t, z=0):
            return (u * r - v * t, v * r + u * t, z)

        for s in (-1, 1):
            k.beam(
                STEEL, at(1.55, 0, 1.37 * s), at(3.37, 0, 1.02 * s), 0.36, 0.31, 0.035
            )
            k.drum(BLACK, at(1.94, 0, s * 1.31), 0.25, 0.56, axis, bevel=0.035)
            k.drum(AMBER, at(1.94, 0, s * 1.31), 0.15, 0.62, axis, bevel=0.035)
        k.box(BLACK, at(2.5, 0), (1.96, 0.42, 0.83), 0.035, a)
        k.drum(STEEL, at(3.57, 0), 1.52, 0.48, axis, 0.035, n)
        k.drum(AMBER, at(3.57, 0), 1.41, 0.6, axis, 0.035, n)
        k.drum(BLACK, at(3.57, 0), 1.15, 0.64, axis, count=48)
        k.drum("Drive", at(3.57, 0), 0.263, 0.69, axis, count=36)
        for s in (-1, 1):
            for mat, r, w in (
                (AMBER, 0.49, 0.136),
                (STEEL, 0.76, 0.137),
                (AMBER, 1.057, 0.17),
            ):
                k.ring(
                    mat,
                    at(3.57, s * 0.335),
                    r,
                    r - w,
                    0.062,
                    axis,
                    count=48 if fine else 30,
                )
            if fine:
                for i in range(16):
                    b = tau * i / 16
                    k.drum(
                        BLACK,
                        at(3.57 + 1.224 * cos(b), s * 0.31, 1.224 * sin(b)),
                        0.056,
                        0.061,
                        axis,
                        count=8,
                    )
                for i in range(4):
                    b = tau * i / 4
                    k.box(
                        BLACK,
                        at(3.57 + 0.95 * cos(b), s * 0.366, 0.95 * sin(b)),
                        (0.093, 0.028, 0.093),
                        yaw=a,
                    )
    return k

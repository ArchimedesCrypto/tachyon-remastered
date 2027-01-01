"""GENSPYF independent scout. Unlike SAT1, only the central bus has collision."""

from math import hypot, atan2

STUDIES = {
    "sat2_spy_probe": dict(
        reference="SAT2.PAK",
        blender_units_per_game_unit=1,
        origin_preserved=True,
        bounds=tuple(
            n / 65536 for n in (-182299, -53158, -105569, 181931, 51576, 210363)
        ),
        sockets=[],
    )
}


def build(k):
    from tools.studio.cap_subsystems import ARMOR, FRAME, DARK, EDGE, LAMP, OPTIC, CYAN

    k.group = "Trihedral bus"
    k.drum(FRAME, (0, 0, -0.012), 0.308, 1.52, count=32, bevel=0.023)
    for side in (-1, 1):
        k.lathe(
            DARK,
            (0, 0, 0),
            "z",
            [(side * 0.64, 0.329), (k.high if side == 1 else k.low, 0.255)],
            32,
            0,
            False,
        )
        k.ring(EDGE, (0, 0, side * 0.728), 0.31, 0.253, 0.048, count=24, bevel=0.007)
    # Radial spars and folded receiver membranes share a vertical hinge line.
    for i, (a, b) in enumerate(
        [
            ((0, -1.26), (0, k.front)),
            ((-1.09, 0.62), (k.left, 1.576)),
            ((1.09, 0.62), (k.right, k.back - 0.0229672)),
        ]
    ):
        k.group = "Receiver " + str(i + 1)
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dy)
        ux, uy = dx / length, dy / length
        angle = atan2(dy, dx)

        def panel(mat, t, depth, z, w, h, offset=0, bevel=0):
            k.box(
                mat,
                (a[0] + t * ux - offset * uy, a[1] + t * uy + offset * ux, z),
                (depth, w, h),
                bevel,
                angle,
            )

        k.loft(
            FRAME,
            [
                [
                    (u * ux - v * uy, u * uy + v * ux, z)
                    for v, z in [(-w, -h), (w, -h), (w, h), (-w, h)]
                ]
                for u, w, h in [
                    (0.16, 0.249, 0.716),
                    (0.54, 0.126, 0.694),
                    (1.273, 0.059, 0.637),
                ]
            ],
            0.014,
        )
        k.drum(ARMOR, (*a, 0), 0.078, 1.361, count=16, bevel=0.011)
        for side in (-1, 1):
            k.drum(EDGE, (*a, side * 0.535), 0.088, 0.128, count=16, bevel=0.01)
        end = length - (0.0395 * abs(dy / dx) if i else 0)
        panel(DARK, end * 0.5, end, 0, 0.046, 1.282)
        for side in (-1, 1):
            panel(ARMOR, end * 0.5, end, side * 0.63, 0.077, 0.067)
            panel(FRAME, end * 0.51, 0.053, 0, 0.066, 1.23)
            if k.fine:
                for j in range(8):
                    panel(
                        FRAME,
                        end * (j + 0.5) / 8,
                        end * 0.112,
                        0,
                        0.005,
                        1.127,
                        side * 0.025,
                    )
                    for z in (-0.39, 0, 0.39):
                        panel(
                            DARK,
                            end * (j + 0.5) / 8,
                            end * 0.112,
                            z,
                            0.007,
                            0.025,
                            side * 0.028,
                        )
        panel(EDGE, end - 0.052, 0.104, 0, 0.079, 1.28)
        panel(LAMP, end - 0.048, 0.081, 0.417, 0.084, 0.103)
        if k.fine:
            for j in range(6):
                panel(
                    DARK,
                    -0.33 - 0.114 * j,
                    0.059,
                    0.005,
                    0.212 + j * 0.029,
                    1.21,
                    bevel=0.007,
                )
    k.group = "Optical head"
    k.drum(DARK, (0, 0.25, 0.055), 0.281, 0.267, "y", 0.014, 32)
    k.ring(EDGE, (0, 0.383, 0.055), 0.277, 0.217, 0.069, "y", 0.009, 32)
    k.lathe(
        CYAN,
        (0, 0.38, 0.055),
        "y",
        [(0, 0.227), (0.079, 0.21), (0.154, 0.147), (0.178, 0.084)],
        32,
        0,
        False,
    )
    k.drum(OPTIC, (0, 0.56, 0.055), 0.079, 0.019, "y", count=24)
    k.box(LAMP, (0, 0.289, 0.51), (0.196, 0.067, 0.061), 0.011)

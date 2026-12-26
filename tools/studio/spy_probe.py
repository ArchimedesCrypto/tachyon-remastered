"""SPY_PROBE • folding three-baseline listening array and a single optical port."""

from .capital import export_channels, lamp
from .instruments import BLACK, STEEL, cladding, reflector
from .parts import Kit

GRAPHITE = "Ceramic"
TILING = {STEEL: 0.78, GRAPHITE: 0.72, BLACK: 0.64}


def dress(paints):
    cladding(
        paints,
        {BLACK: ("20232b", 0.68), STEEL: ("686d71", 0.81), GRAPHITE: ("3e444d", 0.58)},
    )
    export_channels(paints)
    lamp(paints["Signal"], "c52409", 1.85)
    lamp(paints["Drive"], "ff721a", 4.2)


def build(fine):
    k = Kit(fine)
    k.group = "Recon bus"
    k.shell(
        BLACK,
        [
            (-1.29, 0.32, -0.26, 0.26),
            (-0.49, 0.85, -0.61, 0.61),
            (0.72, 0.86, -0.62, 0.62),
            (1.28, 0.53, -0.36, 0.36),
        ],
        0.018,
    )
    for s in (-1, 1):
        # Splayed shoulder shields over a deep, transverse radiator cut.
        k.shell(
            GRAPHITE,
            [
                (-1.18, 0.07, -0.21, 0.21, 0.38 * s),
                (-0.42, 0.23, -0.52, 0.52, 0.72 * s),
                (0.66, 0.24, -0.54, 0.54, 0.73 * s),
                (1.22, 0.1, -0.33, 0.33, 0.54 * s),
            ],
            0.018,
        )
        k.box(BLACK, (s * 0.966, 0.09, 0), (0.048, 0.93, 0.28), 0.018)
        for t in (-1, 1):
            k.beam(
                STEEL,
                (0.68 * s, 0.29 + t * 0.33, -0.08),
                (1.83 * s, 0.34 + t * 0.08, -0.39),
                0.105,
                0.115,
                0.018,
            )
            k.beam(
                BLACK,
                (0.68 * s, 0.28 + t * 0.31, 0.12),
                (1.46 * s, 0.35 + t * 0.16, -0.28),
                0.074,
                0.08,
                0.018,
            )
            if fine:
                k.drum(
                    STEEL, (s * 0.95, t * 0.43, t * 0.24), 0.055, 0.035, "x", count=8
                )
        if fine:
            # Flush service hatch follows the taper of each cheek.
            def hatch(mat, start, end, half, lift):
                k.loft(
                    mat,
                    [
                        [
                            (s * (0.45 + 0.625 * (y + 1.18) + d), y, z)
                            for d, z in ((0, -h), (lift, -h), (lift, h), (0, h))
                        ]
                        for y, h in ((start, half * 0.51), (end, half))
                    ],
                )

            hatch(BLACK, -1.06, -0.51, 0.204, 0.014)
            hatch(STEEL, -1.032, -0.537, 0.177, 0.023)
            for y, h in ((-0.97, 0.061), (-0.61, 0.113)):
                for t in (-1, 1):
                    k.drum(
                        BLACK,
                        (s * (0.474 + 0.625 * (y + 1.18)), y, t * h),
                        0.021,
                        0.033,
                        "x",
                        count=8,
                    )
        for i in range(11 if fine else 4):
            k.box(
                STEEL,
                (s * 0.991, -0.3 + i * (0.078 if fine else 0.26), 0),
                (0.032, 0.025, 0.227),
                yaw=s * 0.29,
            )
        k.drum(BLACK, (s * 1.81, 0.29, -0.38), 0.19, 0.39, "y", count=24)
        reflector(k, (1.89 * s, 0.08, -0.37), 0.84, 0.48 * s, 0.23, GRAPHITE, STEEL)
        k.beam(STEEL, (s * 0.39, 0.44, 0.38), (s * 0.12, 0.55, 1.38), 0.13, 0.12, 0.018)
        # Telescoping trailing picks and locking sleeves.
        for j in range(3 if fine else 1):
            x, z = s * (0.67 - 0.11 * j), 0.125 - 0.135 * j
            length = 1.85 - 0.35 * j
            k.drum(
                STEEL,
                (x, 0.88 + length / 2, z),
                0.019 - 0.003 * j,
                length,
                "y",
                count=12,
            )
            k.drum(BLACK, (x, 1.19, z), 0.064, 0.66, "y", count=12)
            k.drum(STEEL, (x, 1.48, z), 0.068, 0.055, "y", count=12)
        for t in (-1, 1):
            k.beam(
                GRAPHITE,
                (s * 0.21, -1.17, t * 0.29),
                (s * 0.26, -0.39, t * 0.602),
                0.345,
                0.07,
                0.018,
            )
            k.box(GRAPHITE, (s * 0.24, 0.12, t * 0.607), (0.452, 0.95, 0.078), 0.018)
            if fine:
                k.box(BLACK, (s * 0.243, 0.15, t * 0.65), (0.32, 0.64, 0.024))
                for i in range(9):
                    k.box(
                        STEEL,
                        (s * 0.243, -0.12 + i * 0.067, t * 0.665),
                        (0.29, 0.025, 0.032),
                    )
    reflector(k, (0, 0.27, 1.37), 0.88, -0.12, 0.34, GRAPHITE, STEEL)
    # Lens cassette and recessed aft diagnostic strip.
    k.lathe(
        STEEL,
        (0, -1.27, 0),
        "y",
        [(-0.2, 0.29), (-0.14, 0.36), (0.25, 0.39), (0.23, 0.24), (-0.2, 0.24)],
        48,
    )
    k.drum(BLACK, (0, -1.39, 0), 0.252, 0.14, "y", count=48)
    k.ring("Signal", (0, -1.464, 0), 0.195, 0.121, 0.023, "y", count=48)
    k.drum("Drive", (0, -1.464, 0), 0.105, 0.018, "y", count=36)
    k.lathe(
        "Glass",
        (0, -1.46, 0),
        "y",
        [(-0.062, 0.045), (-0.046, 0.147), (-0.01, 0.223), (0.02, 0.23)],
        48,
        loop=False,
    )
    k.box("Glass", (0, 1.286, 0), (0.68, 0.046, 0.15))
    for s, mat in ((-1, "Drive"), (1, "Signal")):
        k.box(mat, (s * 0.23, 1.312, 0), (0.061, 0.019, 0.024))
    if fine:
        for r in (0.071, 0.151, 0.213):
            k.ring(BLACK, (0, -1.504, 0), r, r - 0.011, 0.035, "y", count=48)
        for i in range(6):
            k.ring(
                BLACK,
                (0, -1.385 + 0.047 * i, 0),
                0.375 + i * 0.004,
                0.33,
                0.017,
                "y",
                count=48,
            )
        for s in (-1, 1):
            for i in range(6):
                k.box(STEEL, (0, 1.285, s * (0.116 + 0.034 * i)), (0.66, 0.05, 0.015))
    return k

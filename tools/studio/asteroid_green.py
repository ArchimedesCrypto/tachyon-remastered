"""Olivine seams in basalt (ROID_XL_GREEN / ROID_MED_GREEN)."""

from .scenery import mineral, project as project, rock

SEED = 839


def build(fine):
    return rock(
        fine,
        SEED,
        (22, 16, 14),
        [
            ((0.52, -0.86, 0.42), 0.31),
            ((-0.44, -0.65, 0.72), 0.18),
            ((-0.74, 0.8, 0.1), 0.38),
            ((0.7, 0.45, -0.3), 0.24),
        ],
    )


def dress(paints):
    mineral(paints, SEED, green=True)

"""Ferric silicate (ROID_SM_BROWN / ROID_SM_BROWN2)."""

from .scenery import mineral, project as project, rock

SEED = 126


def build(fine):
    return rock(
        fine,
        SEED,
        (13.7, 11, 9.6),
        [
            ((0.8, -0.3, 0.16), 0.26),
            ((0.13, -0.75, 0.6), 0.36),
            ((-0.6, 0.3, 0.4), 0.3),
            ((0.28, 0.81, -0.42), 0.16),
        ],
    )


def dress(paints):
    mineral(paints, SEED, green=False)

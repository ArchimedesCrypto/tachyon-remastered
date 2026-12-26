"""MP_CREDIT_CRYSTAL_100 through 1000 • twinned citrine in a salvage clamp."""

from math import cos, sin, tau
from random import Random

from .capital import export_channels, lamp
from .instruments import BLACK, STEEL, AMBER, cladding, apply_maps
from .parts import Kit

ORE = "Brass"
TILING = {ORE: 0.49, STEEL: 0.66, BLACK: 0.67}


def dress(paints):
    import numpy as np
    from .finishes import texture, rgb

    cladding(paints, {BLACK: ("27272a", 0.72), STEEL: ("625e58", 0.84)})
    export_channels(paints)
    lamp(paints["Drive"], "ff810a", 0.24)
    # Interleaved growth bands and irregular inclusions, with a thin luminous
    # vein along some fractures. Preserve a polished specular break at each facet.
    inputs = paints[ORE].node_tree.nodes["Principled BSDF"].inputs
    y, x = np.mgrid[:512, :512] * tau / 512
    rng = np.random.default_rng(1138)

    def strata():
        return sum(
            np.sin(i * x + j * y + rng.uniform(0, tau)) / i**0.55
            for i, j in (
                (1, 3),
                (3, 2),
                (5, 7),
                (9, 17),
                (18, 26),
                (42, 97),
                (95, 171),
                (127, 237),
            )
        )

    vein = strata()
    cracks = np.exp(-32 * abs(vein))
    bands = np.sin(37 * y + 4 * x + 3.6 * vein)
    body = np.clip(0.48 + 0.17 * strata() + 0.016 * bands + 0.42 * cracks, 0, 1)[
        :, :, None
    ]
    colour = rgb("652809") * (1 - body) + rgb("ffbd42") * body
    wear = np.stack(
        (np.ones_like(x), 0.244 + 0.018 * bands + 0.12 * cracks, 0.56 - 0.12 * vein),
        axis=2,
    )
    # Share both maps across the cooler outer shell and warmer internal seams.
    base = texture("Citrine", colour)
    surface = texture("Cleavage", wear, color=False)
    for name in (ORE, "Drive"):
        apply_maps(paints[name], base, surface)
    inputs["Emission"].default_value = (1, 0.21, 0.006, 1)
    inputs["Emission Strength"].default_value = 0.095


def crystals(k):
    rng = Random(541)

    def spear(a, d, r, height, lean, sign, mat):
        x, y = d * cos(a), d * sin(a)
        phase = rng.uniform(0, tau)
        angles = [phase + tau * (i + rng.uniform(-0.09, 0.09)) / 6 for i in range(6)]

        def section(t, w, cut):
            ring = []
            for b in angles:
                z = t + cut * cos(b - phase)
                spread = lean * z
                ring.append(
                    (
                        x + spread * cos(a) + r * w * cos(b),
                        y + spread * sin(a) + r * w * sin(b),
                        sign * height * z,
                    )
                )
            return ring

        k.loft(
            mat,
            [
                section(0, 0.85, 0),
                section(0.69, 1, 0.105),
                section(0.91, 0.49, -0.04),
                section(1, 0.08, 0),
            ],
        )

    for sign in (1, -1):
        h = 1 if sign > 0 else 0.66
        spear(0.56, 0.07, 0.86, 3.76 * h, 0.64, sign, ORE)
        for i in range(9):
            a = tau * i / 9 + 0.27 * sign
            spear(
                a,
                0.81,
                rng.uniform(0.44, 0.68),
                h * rng.uniform(2.16, 3.47),
                rng.uniform(0.65, 1.55),
                sign,
                ORE,
            )
            spear(a + 0.31, 1.08, 0.32, h * rng.uniform(1.7, 2.46), 1.06, sign, "Drive")
        if k.fine:
            for i in range(41):
                a = tau * i / 41
                spear(
                    a,
                    rng.uniform(0.91, 1.52),
                    rng.uniform(0.095, 0.29),
                    rng.uniform(0.9, 2.08) * h + 0.32,
                    rng.uniform(0.46, 1.08),
                    sign,
                    ORE,
                )


def build(fine):
    k = Kit(fine)
    k.group = "Mineral"
    crystals(k)
    k.group = "Split collar"
    k.ring(BLACK, (0, 0, 0), 2.17, 1.32, 1.07, count=48)
    for s in (-1, 1):
        k.ring(STEEL, (0, 0, 0.53 * s), 2.31, 1.65, 0.16, bevel=0.026, count=48)
        k.ring(AMBER, (0, 0, 0.62 * s), 2.14, 2.035, 0.05, count=48)
    for i in range(12):
        a = tau * i / 12

        def at(r, t, z):
            return (r * cos(a) - t * sin(a), r * sin(a) + t * cos(a), z)

        def block(mat, r, t, z, d, w, h):
            k.box(mat, at(r, t, z), (d, w, h), 0.026, a)

        block(STEEL, 2.15, 0, 0, 0.29, 1.098, 0.79)
        block(BLACK, 2.29, 0, 0, 0.084, 0.88, 0.51)
        for s in (-1, 1):
            block(BLACK, 1.75, 0, 0.633 * s, 0.55, 0.59, 0.225)
            block(STEEL, 1.54, 0, 0.695 * s, 0.45, 0.42, 0.29)
            if fine:
                for t in (-0.41, 0.41):
                    k.drum(BLACK, at(1.924, t, 0.625 * s), 0.083, 0.061, count=8)
                    k.drum(STEEL, at(1.924, t, 0.657 * s), 0.047, 0.047, count=6)
                block(AMBER, 2.308, 0, 0.324 * s, 0.056, 0.84, 0.082)
        if i % 3 == 0:
            block(STEEL, 2.41, 0, 0, 0.58, 0.66, 0.62)
            k.ring(STEEL, at(2.934, 0, 0), 0.468, 0.24, 0.38, bevel=0.026, count=36)
            k.ring(AMBER, at(2.934, 0, 0), 0.335, 0.226, 0.417, count=36)
            for t in (-0.43, 0.43):
                block(BLACK, 2.36, t, 0, 0.28, 0.14, 0.88)
        else:
            for j in (-1, 0, 1):
                block(AMBER, 2.346, j * 0.24, 0, 0.082, 0.126, 0.35)
            if fine:
                for t in (-0.49, 0.49):
                    for s in (-1, 1):
                        block(BLACK, 2.314, t, 0.285 * s, 0.073, 0.081, 0.087)
    return k

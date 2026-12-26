"""Chondrite with overlapping generations of impacts and exposed breccia."""

from math import dist, exp, sin, tau
from random import Random

from .parts import Kit
from .rubble import crust, patina, splinter, unit

TILING = {"Titanium": 0.082, "Ceramic": 0.31, "Ink": 0.29}


def dress(paints):
    patina(
        paints,
        {
            "Titanium": ("757476", 0.88, 0.03),
            "Ceramic": ("bdb8ac", 0.66, 0.09),
            "Ink": ("484449", 0.91, 0.04),
        },
        331,
    )


def build(fine):
    kit = Kit(fine)
    rng = Random(233)
    impacts = []
    for center, r in [
        ((0.27, -0.94, 0.46), 0.345),
        ((-0.59, -0.75, 0.08), 0.235),
        ((0.91, -0.38, -0.13), 0.19),
        ((0.11, 0.43, 0.93), 0.28),
        ((-1, 0.6, -0.3), 0.32),
    ]:
        impacts.append((unit(center), r))
    for _ in range(245):
        center = unit([rng.uniform(-1, 1) for _ in range(3)])
        r = rng.uniform(0.052, 0.18)
        if all(dist(center, p) > 0.88 * (r + w) for p, w in impacts):
            impacts.append((center, r))

    def surface(direction):
        x, y, z = direction
        strata = 4 * x - 2 * y + 14 * z + sin(6 * y + 3 * z)
        r = 1 + 0.12 * sin(3 * x + 2 * y) * sin(4 * z - y) + 0.078 * sin(5 * y - 3 * z + 2 * x)
        r += 0.028 * sin(11 * x + 4 * y) * sin(9 * z + 2 * x) + 0.021 * abs(sin(strata))
        grit = sin(38 * x - 51 * y + 9 * z) * sin(41 * z - 17 * x)
        r += (
            0.017 * sin(23 * x + 14 * z) * sin(21 * y + 7 * z)
            + 0.013 * grit
            + 0.009 * sin(3 * strata + 7 * x)
        )
        for center, size in impacts:
            d = dist(direction, center) / size
            if d < 1.65:
                d *= 1 + 0.048 * grit
                # Breached terraces around a bowl with a flattened floor.
                r += size * (
                    0.207 * exp(-(((d - 1) / 0.18) ** 2)) - 0.57 * max(0, 1 - d * d) ** 1.35
                )
        return (23 * r * x + 2 * z, 17 * r * y, 15 * r * z - 1.6 * x)

    kit.group = "Excavated mantle"
    crust(kit, "Titanium", 58 if fine else 24, surface)
    kit.group = "Ejecta"
    for i in range(295 if fine else 36):
        center, size = rng.choice(impacts)
        n = unit([c + size * rng.uniform(-1.3, 1.3) for c in center])
        w = rng.uniform(0.14, 0.72) if i < 36 else rng.uniform(0.06, 0.33)
        splinter(
            kit,
            rng,
            "Ink" if i % 3 else "Ceramic",
            surface(n),
            n,
            w,
            0.63 * w,
            0.55 * w,
            rng.random() * tau,
        )
    return kit

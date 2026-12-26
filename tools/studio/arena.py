"""Shared steelwork for the transit tunnels, race gates and ore collectors."""

from math import cos, pi

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE, export_channels, lamp
from .dock import weather
from .relay import block, point


def dress_steel(paints, seed, guide="ffac38"):
    # Same panel wear model as Haven, with heavier pitting and oxide blooms.
    weather(
        paints,
        seed,
        {
            IRON: ("777978", 0.68, 0.72, 0.24, 0.73, 0.46),
            LIGHT: ("aba79a", 0.55, 0.49, 0.25, 0.58, 0.43),
            OXIDE: ("755137", 0.64, 0.67, 0.4, 0.65, 0.48),
            GOLD: ("d69724", 0.54, 0.44, 0.65, 0.35, 0.45),
        },
        [],
        1,
    )
    export_channels(paints)
    lamp(paints["Drive"], guide, 6)
    lamp(paints["Signal"], "ff730c", 4)


def sleeve(k, finish, profile, sides=8, bevel=0):
    """Closed sleeve specified by (depth toward the viewer, apothem) pairs."""
    k.lathe(
        finish,
        (0, 0, 0),
        "y",
        [(-d, r / cos(pi / sides)) for d, r in profile],
        sides if k.fine else 3 * sides,
        bevel,
    )


def bolts(k, a, radius, span, depth, count, size):
    for j in range(count):
        t = span * (j / (count - 1) - 0.5)
        center = point(a, radius, t, depth)
        k.drum(DARK, center, size * 1.48, size * 0.58, "y", count=8)
        k.drum(LIGHT, center, size, size, "y", count=6)


def grille(k, a, r, t, d, length, width, rows):
    block(k, a, DARK, r, t, d, length, width, 0.14)
    for i in range(rows):
        v = t + width * ((i + 0.5) / rows - 0.5)
        block(
            k, a, IRON, r, v, d + (0.09 if d > 0 else -0.09), length * 0.87, width * 0.41 / rows, 0.16
        )


def chevron(k, a, finish, r, t, d, length, width, thickness):
    """Two swept vanes pointing toward the flight axis."""
    for s in (-1, 1):
        face = [
            (r + u, t + s * v)
            for u, v in ((0, 0.01), (thickness, 0.01), (length + thickness, width), (length, width))
        ]
        k.loft(finish, [[point(a, x, y, z) for x, y in face] for z in (d - 0.04, d + 0.04)])

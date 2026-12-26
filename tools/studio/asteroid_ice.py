"""Pressure-ridged glacial fragment with dark trapped material between floes."""

from math import sin
from random import Random

from .parts import Kit
from .rubble import crust, patina, splinter, unit

TILING = {"Titanium": 0.082, "Lagoon": 0.093, "Ceramic": 0.14, "Ink": 0.22}


def dress(paints):
    patina(
        paints,
        {
            "Titanium": ("719cb6", 0.37, 0.02),
            "Lagoon": ("34556c", 0.25, 0.01),
            "Ceramic": ("c9e0e6", 0.62, 0),
            "Ink": ("34353a", 0.8, 0.09),
        },
        794,
        ice=True,
    )
    glass = paints["Glass"].node_tree.nodes["Principled BSDF"]
    glass.inputs["Base Color"].default_value = (0.062, 0.15, 0.23, 1)
    glass.inputs["Metallic"].default_value = 0.04
    glass.inputs["Alpha"].default_value = 0.68


def build(fine):
    kit = Kit(fine)
    rng = Random(142)

    def surface(n):
        x, y, z = n
        fault = sin(7 * x + 3 * y - 4 * z + 0.5 * sin(6 * y))
        r = 0.91 + 0.11 * sin(4 * x + 2 * y) * sin(4 * z - 2 * x) + 0.09 * sin(5 * y + z)
        r += 0.105 * abs(fault) + 0.033 * sin(13 * x + 9 * z) * sin(12 * y - 6 * z)
        return (18 * x * r + 3 * z, 12 * y * r, 11 * z * r + 2 * x)

    kit.group = "Blue ice"
    crust(kit, "Lagoon", 31 if fine else 14, surface)
    kit.group = "Compression ridges"
    for i in range(190):
        n = unit([rng.uniform(-1, 1) for _ in range(3)])
        width = rng.uniform(2.1, 5.4)
        depth = rng.uniform(1.3, 3.3)
        height = rng.uniform(1.2, 4.1)
        tone = rng.choice(["Titanium"] * 6 + ["Ceramic", "Glass", "Lagoon", "Ink"])
        if tone == "Ink":
            height *= 0.61
            width *= 0.7
        angle = 0.45 + rng.uniform(-0.38, 0.38)
        splinter(kit, rng, tone, surface(n), n, width, depth, height, angle)
    if fine:
        kit.group = "Frost and inclusions"
        for i in range(580):
            n = unit([rng.uniform(-1, 1) for _ in range(3)])
            w = rng.uniform(0.24, 1.9)
            tone = rng.choice(["Ceramic", "Ceramic", "Glass", "Titanium", "Ink"])
            splinter(kit, rng, tone, surface(n), n, w, w * 0.4, rng.uniform(0.65, 2.35), 0.55)
    return kit

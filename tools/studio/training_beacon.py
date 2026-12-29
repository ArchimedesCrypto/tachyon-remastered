"""Combat training spindle with a faceted signal lantern and trailing aerial."""

from math import cos, sin, tau

from .capital import export_channels, lamp
from .instruments import BLACK, STEEL, AMBER, cladding
from .parts import Kit, scaled


def dress(paints):
    cladding(
        paints,
        {STEEL: ("757982", 0.8), BLACK: ("222531", 0.7), AMBER: ("cb781d", 0.45)},
    )
    export_channels(paints)
    lamp(paints["Drive"], "abff97", 4)
    lamp(paints["Signal"], "38ed55", 3)


def build(fine):
    k = Kit(fine)
    k.group = "Range spindle"

    def shell(material, *profile, sides=6, phase=0):
        angles = [tau * (i + phase) / sides for i in range(sides)]
        k.loft(material, [
            [(r * cos(a), r * sin(a), z) for a in angles] for z, r in profile
        ], bevel=0.012)

    # Hexagonal mast, counterweight and a tapered receiving tip.
    shell(STEEL, (-7.6, 0.009), (-4.7, 0.12), (-4.0, 0.45), (-3.32, 0.91),
          (-2.2, 0.51), (-1.66, 0.51), (-1.15, 0.91), (3.1, 0.61),
          (4.92, 0.61), (6.36, 0.91), (6.98, 0.46), (7.6, 0.15))
    shell(BLACK, (-2.25, 0.54), (-1.69, 0.54))
    shell(BLACK, (-1.17, 0.92), (-1.02, 0.92), (2.93, 0.64), (3.08, 0.64))
    shell(BLACK, (5.14, 0.68), (6.27, 0.92))
    for z, radius in ((-3.32, 0.923), (-1.1, 0.94), (2.9, 0.67), (6.36, 0.93)):
        shell(AMBER, (z - 0.045, radius), (z + 0.045, radius))
    for mat, z, r in (("Drive", -2.08, 0.55), ("Signal", -1.89, 0.55)):
        shell(mat, (z - 0.036, r), (z + 0.036, r))

    # Two rows of green lenses separated by a white-green equatorial strip.
    shell("Signal", (2.87, 1.02), (4, 1.62), (5.16, 1.02), sides=8, phase=0.5)
    for z, r, h, mat in ((2.89, 1.07, 0.1, STEEL), (3.99, 1.63, 0.13, "Drive"),
                         (5.13, 1.07, 0.1, STEEL)):
        shell(mat, (z - h / 2, r), (z + h / 2, r), sides=8, phase=0.5)
    for i in range(8):
        a = tau * (i + 0.5) / 8
        for z in (2.91, 5.11):
            k.beam(BLACK, (1.035 * cos(a), 1.035 * sin(a), z),
                   (1.615 * cos(a), 1.615 * sin(a), 4), 0.075, 0.075, 0.012)

    for i in range(6):
        a = tau * (i + 0.5) / 6
        u, v = cos(a), sin(a)
        k.beam(STEEL, (0.79 * u, 0.79 * v, -1.03), (0.55 * u, 0.55 * v, 2.86),
               0.22, 0.06, 0.012)
        if fine:
            for j in range(10):
                z = -0.68 + j * 0.35
                r = 0.76 - 0.062 * z
                k.box(BLACK, (r * u, r * v, z), (0.038, 0.16, 0.06), 0.012, a)
            for z in (-3.46, 6.22):
                k.box(STEEL, (0.76 * u, 0.76 * v, z), (0.08, 0.32, 0.15), 0.012, a)

    # Stay within the study's 11 m budget. The renderer fits the bounding
    # diagonal to the measured world span with one uniform scale.
    for body in k.bodies.values():
        body.points = [scaled(p, 2 / 3) for p in body.points]
    return k

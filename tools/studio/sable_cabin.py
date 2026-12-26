"""Sable 18 courier cabin. Render with Blender in factory-startup background mode.

The pilot sits inside two hoops: a riveted bronze coaming around the feet and a
matching ribbed arch overhead. One instrument column stands in front of them.
"""

from math import cos, pi, sin
from pathlib import Path
from random import Random
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.cabin import (
    PIXEL,
    Plane,
    area,
    bolt,
    collection,
    cut,
    finish,
    frame,
    lamp,
    loft,
    options,
    palette,
    render,
    slab,
    studio,
    tube,
)


class Hoop:
    """A band swept around a vertical axis ahead of the pilot.

    The angle is zero dead ahead and grows to starboard. Across runs from the
    first point of the (radius, height) profile to its last.
    """

    def __init__(self, center, profile, offset=0.0):
        self.center = center
        self.offset = offset
        self.profile = profile
        spans = [((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in zip(profile, profile[1:])]
        self.stops = [sum(spans[:i]) / sum(spans) for i in range(len(profile))]

    def at(self, angle, across, lift=0.0):
        i = 0
        while i < len(self.stops) - 2 and across > self.stops[i + 1]:
            i += 1
        t = (across - self.stops[i]) / (self.stops[i + 1] - self.stops[i])
        a, b = self.profile[i : i + 2]
        r, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        size = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        nr, ny = (b[1] - a[1]) / size, (a[0] - b[0]) / size
        # The working face of each hoop looks in toward the pilot.
        if nr > 0:
            nr, ny = -nr, -ny
        r, y = r + nr * lift * PIXEL, y + ny * lift * PIXEL
        a = angle * pi / 180
        return Vector((self.offset + r * sin(a), y, -self.center - r * cos(a)))

    def plate(self, name, material, corners, thick=2.0, width=0.5, lift=0.0):
        """A curved plate from (angle, across) corners, clockwise from the outer left."""
        p, q, r, s = corners
        # Follow each fold of the profile between the two edges.
        folds = [
            0.0,
            *((k - p[1]) / (s[1] - p[1]) for k in self.stops[1:-1] if p[1] + 0.02 < k < s[1] - 0.02),
            1.0,
        ]
        count = max(2, int(max(abs(q[0] - p[0]), abs(r[0] - s[0])) / 3) + 1)
        rings = []
        for i in range(count + 1):
            t = i / count
            a, b = (tuple(m + (n - m) * t for m, n in zip(*pair)) for pair in ((p, q), (s, r)))
            line = [tuple(m + (n - m) * k for m, n in zip(a, b)) for k in folds]
            rings.append(
                [self.at(*v, lift) for v in line] + [self.at(*v, lift - thick) for v in reversed(line)]
            )
        return loft(name, material, rings, width)

    def rivet(self, angle, across, r=0.55, lift=0.0):
        center = self.at(angle, across, lift)
        a = (self.at(angle + 0.4, across, lift) - center).normalized()
        b = (self.at(angle, across + 0.01, lift) - center).normalized()
        n = self.at(angle, across, lift + 1) - center
        rings = []
        for size, rise in ((1, -0.4), (1, 0.12), (0.8, 0.36), (0.36, 0.5)):
            rings.append(
                [
                    center
                    + (a * cos(k * pi / 5) + b * sin(k * pi / 5)) * r * size * PIXEL
                    + n * rise * r * 1.3
                    for k in range(10)
                ]
            )
        return loft("Rivet", "Raw steel", rings)


# Bottom hoop: rolled edge, plated band, then the foot well behind the column.
COAMING = Hoop(0.895, [(0.405, -0.2505), (0.322, -0.303)])
EDGE = Hoop(0.895, [(0.417, -0.262), (0.4165, -0.2495), (0.409, -0.2435), (0.3875, -0.2565)])
WELL = Hoop(0.895, [(0.334, -0.306), (0.326, -0.47), (0.300, -0.66)])
ARCH = Hoop(0.723, [(0.462, 0.351), (0.362, 0.452)])
LIP = Hoop(0.723, [(0.482, 0.355), (0.4795, 0.3455), (0.471, 0.3430), (0.4555, 0.3545)])


def hoop(band, edge, reach, teeth, rng, outward):
    """Lay tan armor and interlocking grey teeth on one band."""
    band.plate(
        "Hoop core", "Seal", [(-reach, -0.02), (reach, -0.02), (reach, 1.02), (-reach, 1.02)], 9, 0, -2.2
    )
    count = 9
    for i in range(count):
        a, b = (-reach + 2 * reach * (i + k) / count for k in (0.004, 0.996))
        edge.plate("Rolled edge", "Violet steel", [(a, 0), (b, 0), (b, 1), (a, 1)], 4, 0.6)
    step = 2 * reach / teeth
    narrow, wide = (0.235, 0.43) if outward else (0.245, 0.42)
    for i in range(teeth):
        middle = -reach + step * (i + 0.5)
        shift = rng.uniform(-0.03, 0.03) * step
        # The teeth narrow toward the rolled edge. Bronze fills the gaps between them.
        n, w = narrow * step, wide * step
        top, foot = (0.39 if outward else 0.17) + rng.uniform(-0.03, 0.03), 0.97
        left, right = middle - step / 2, middle + step / 2
        band.plate(
            "Bronze plate",
            rng.choice(("Bronze", "Bronze", "Bronze worn")),
            [(left + 0.12, 0.0), (right - 0.12, 0.0), (right - 0.12, 1.0), (left + 0.12, 1.0)],
            2.4,
            0.45,
            -0.4,
        )
        x = middle + shift
        band.plate(
            "Chipped surround",
            "Chips",
            [
                (x - n - 0.5, top - 0.04),
                (x + n + 0.5, top - 0.04),
                (x + w + 0.5, foot + 0.02),
                (x - w - 0.5, foot + 0.02),
            ],
            2.2,
            0.35,
            0.6,
        )
        band.plate(
            "Grey tooth",
            rng.choice(("Weathered", "Weathered", "Weathered dark")),
            [(x - n, top), (x + n, top), (x + w, foot), (x - w, foot)],
            2.6,
            0.5,
            1.25,
        )
        kind = i % 3
        band.plate(
            "Pressed stiffener",
            "Weathered dark",
            [(x + n * 0.62, top + 0.09), (x + n * 0.86, top + 0.09), (x + n * 1.2, 0.9), (x + n * 0.92, 0.9)],
            1.2,
            0.45,
            1.9,
        )
        if kind == 1:
            for k in range(4):
                t = 0.52 + 0.085 * k
                band.plate(
                    "Vent slot",
                    "Well",
                    [
                        (x - n * 0.7, t),
                        (x + n * 0.3, t),
                        (x + n * 0.32, t + 0.045),
                        (x - n * 0.72, t + 0.045),
                    ],
                    0.6,
                    0.1,
                    1.4,
                )
        elif kind == 2:
            band.plate(
                "Access cover",
                "Weathered dark",
                [(x - n * 0.7, 0.55), (x + n * 0.3, 0.55), (x + n * 0.36, 0.78), (x - n * 0.76, 0.78)],
                1.2,
                0.35,
                1.75,
            )
        for s in (-1, 1):
            for t in (0.08, 0.29, 0.5, 0.71, 0.92):
                across = top + (foot - top) * t
                band.rivet(x + s * (n + (w - n) * t - 0.034 * step), across, 0.5, 1.25)
        for k in (-1, 1):
            for across in (0.42, 0.56, 0.7):
                band.rivet(right + k * 0.075 * step * (1.5 - across), across, 0.4, -0.4)
        for k in (-0.4, -0.24, -0.08, 0.08, 0.24, 0.4):
            edge.rivet(middle + k * step, 0.9, 0.42)


def foot_well():
    collection("03  |  Foot well")
    WELL.plate("Well core", "Seal", [(-112, 0), (112, 0), (112, 1), (-112, 1)], 5, 0, -3)
    seams = [-112, -84, -58, -34, -13, 13, 34, 58, 84, 112]
    for i, (a, b) in enumerate(zip(seams, seams[1:])):
        if a == -13:
            continue
        WELL.plate(
            "Kick plate",
            "Well steel",
            [(a + 0.7, 0.03), (b - 0.7, 0.03), (b - 0.7, 1), (a + 0.7, 1)],
            2.5,
            0.8,
        )
        middle = (a + b) / 2
        WELL.plate(
            "Pressed panel",
            "Well steel",
            [(middle - 6.5, 0.12), (middle + 6.5, 0.12), (middle + 6.5, 0.9), (middle - 6.5, 0.9)],
            1.5,
            0.7,
            0.9 if i % 2 else 0.6,
        )
        for angle in (a + 2.1, b - 2.1):
            for across in (0.08, 0.27, 0.46):
                WELL.rivet(angle, across, 0.5)
    for angle in (-34, 34, -58, 58):
        # Dark trunking stands proud of the seams.
        WELL.plate(
            "Seam trunking",
            "Charcoal",
            [(angle - 1.1, 0.01), (angle + 1.1, 0.01), (angle + 1.1, 1), (angle - 1.1, 1)],
            4,
            0.6,
            2.2,
        )


def column():
    collection("04  |  Instrument column")
    rng = Random(18)
    face = Plane((320, 371, 1.10), (420, 371, 1.10), (320, 480, 0.985))
    outline = [(261, 371), (376, 371), (380, 376), (383, 500), (254, 500), (257, 376)]
    slab("Column core", "Column steel", face, outline, 46, 1.7)
    slab("Head cover", "Weathered dark", face, cut(266, 373.4, 105, 4.6, 1.2), 2, 0.5, 1.0)
    for x in (260.6, 379):
        slab(
            "Corner post",
            "Column steel",
            face,
            [(x - 3, 380), (x + 3, 380), (x + 3.4, 500), (x - 3.4, 500)],
            3,
            0.8,
            1.8,
        )
    for x in (261.2, 378.4):
        for y in (386, 408, 430, 452, 473):
            bolt(face, x, y, 0.72, 1.8)
    opening = cut(269, 381.5, 100, 95, 2.2)
    frame("Column bezel", "Charcoal", face, cut(265.5, 379, 107, 100, 3), opening, 4, 0.7, 2.6)
    slab("Column recess", "Well", face, opening, 2, 0, 0.3)

    # A dim phosphor plotter sits behind the live hull and shield readout.
    glass = cut(278, 388, 62, 82, 3)
    frame("Plotter bezel", "Weathered dark", face, cut(273.5, 384, 71, 90, 4), glass, 3, 0.7, 2.8)
    slab("Plotter glass", "Phosphor", face, glass, 1, 0, 0.7)
    for i in range(1, 6):
        y = 388 + 82 * i / 6
        slab(
            "Plotter line",
            "Trace low",
            face,
            [(279, y), (339, y), (339, y + 0.32), (279, y + 0.32)],
            0.2,
            0,
            0.85,
        )
    for i in range(1, 5):
        x = 278 + 62 * i / 5
        slab(
            "Plotter line",
            "Trace low",
            face,
            [(x, 389), (x + 0.32, 389), (x + 0.32, 469), (x, 469)],
            0.2,
            0,
            0.85,
        )
    for path in (
        [(280, 396), (296, 412), (309, 430), (323, 438), (338, 452)],
        [(280, 450), (293, 444), (307, 431), (321, 415), (338, 402)],
        [(279, 460), (339, 458.6)],
    ):
        tube("Plotter trace", "Trace", [face.at(*p, 1.0) for p in path], 0.32)

    # Dense electronics fill the slot on its starboard side.
    slab("Module rack", "Charcoal", face, cut(347.4, 384, 19, 90, 1), 2, 0.3, 1.2)
    y = 386.0
    while y < 470:
        h = rng.choice((3.2, 4.4, 6.0))
        kind = rng.randrange(4)
        slab(
            "Circuit module",
            "Column steel" if kind % 2 else "Charcoal",
            face,
            cut(348.6, y, 16.6, h, 0.5),
            2,
            0.25,
            2.6,
        )
        for i in range(5):
            x = 349.8 + i * 2.95
            tone = rng.choice(
                (
                    "Pip violet",
                    "Pip green",
                    "Pip amber",
                    "Well",
                    "Well",
                    "Weathered dark",
                    "Well",
                    "Weathered",
                    "Well",
                )
            )
            slab(
                "Circuit cell",
                tone,
                face,
                cut(x, y + h * 0.26, rng.choice((1.4, 2.1)), h * 0.42, 0.2),
                0.7,
                0,
                3.0,
            )
        y += h + 0.9


def shoulder(side):
    """Side hoops for the 16:9 wings. They pass behind the main coaming and arch.

    Each repeats the main profiles on a wider ring centered beyond the picture.
    """

    def ring(center, x, grow, rise, source):
        return Hoop(center, [(r + grow, y + rise) for r, y in source.profile], side * x)

    rng = Random(29 if side < 0 else 47)
    collection("05  |  Port 16:9 hoops" if side < 0 else "06  |  Starboard 16:9 hoops")
    hoop(ring(0.80, 1.062, 0.138, 0.054, ARCH), ring(0.80, 1.062, 0.138, 0.054, LIP), 100, 10, rng, False)
    place = (0.90, 1.073, 0.195, -0.1095)
    hoop(ring(*place, COAMING), ring(*place, EDGE), 100, 10, rng, True)
    well = ring(*place, WELL)
    well.plate("Well core", "Seal", [(-100, 0), (100, 0), (100, 1), (-100, 1)], 5, 0, -3)
    # Angles below run from the outer edge of the picture in toward the main hoop.
    for i in range(6):
        a, b = 18 * i - 36, 18 * i - 18

        def panel(name, material, corners, *shape):
            if side > 0:
                corners = [(-corners[k][0], corners[k][1]) for k in (1, 0, 3, 2)]
            well.plate(name, material, corners, *shape)

        def box(a, b, top, foot):
            return [(a, top), (b, top), (b, foot), (a, foot)]

        panel("Kick plate", "Well steel", box(a + 0.5, b - 0.5, 0.03, 1), 2.5, 0.8)
        panel("Seam trunking", "Charcoal", box(b - 0.8, b + 0.8, 0.01, 1), 4, 0.6, 2.2)
        panel("Switch rack", "Charcoal", box(a + 3.2, b - 3.2, 0.07, 0.33), 2, 0.5, 1.4)
        for row in range(3):
            top = 0.095 + 0.077 * row
            panel("Circuit module", "Column steel", box(a + 4, b - 4, top, top + 0.062), 2, 0.25, 2.8)
            for k in range(6):
                tone = rng.choice(("Pip violet", "Pip green", "Pip amber", "Weathered", "Well", "Well"))
                x = a + 4.6 + 1.55 * k
                panel("Circuit cell", tone, box(x, x + 0.95, top + 0.016, top + 0.045), 0.7, 0, 3.2)
        for angle in (a + 1.9, b - 1.9):
            for across in (0.08, 0.2, 0.32):
                well.rivet(-side * angle, across, 0.5)
    # Narrow lamps face outward so the shared center keeps its original light.
    tone = (1, 0.80, 0.64) if side < 0 else (0.80, 0.72, 1)
    for name, y, target, power in (
        ("Side coaming light", 0.05, (1.0 * side, -0.40, -1.42), 7),
        ("Side arch light", 0.08, (1.0 * side, 0.46, -1.34), 3.5),
    ):
        area(name, tone, (0.72 * side, y, -1.02), target, power, 0.16).spread = 2.1


def assemble(aspect="4:3"):
    palette()
    finish("Bronze", (0.200, 0.146, 0.098), 0.5, 0.46, 0.75, 0.75)
    finish("Bronze worn", (0.25, 0.188, 0.132), 0.5, 0.45, 0.8, 0.8)
    finish("Chips", (0.36, 0.305, 0.255), 0.45, 0.45, 0.8, 0.8)
    finish("Weathered", (0.105, 0.093, 0.082), 0.48, 0.46, 0.85, 0.75)
    finish("Weathered dark", (0.058, 0.052, 0.049), 0.48, 0.46, 0.8, 0.7)
    finish("Violet steel", (0.110, 0.098, 0.108), 0.55, 0.42, 0.7, 0.55)
    finish("Column steel", (0.036, 0.032, 0.030), 0.55, 0.42, 0.75, 0.6)
    finish("Well steel", (0.19, 0.165, 0.152), 0.6, 0.42, 0.7, 0.4)
    lamp("Phosphor", (0.21, 0.32, 0.012), 0.005)
    lamp("Trace", (0.46, 0.60, 0.04), 0.036)
    lamp("Trace low", (0.30, 0.44, 0.03), 0.012)
    lamp("Pip violet", (0.55, 0.10, 0.50), 0.05)
    lamp("Pip green", (0.08, 0.55, 0.12), 0.05)
    lamp("Pip amber", (0.75, 0.30, 0.04), 0.06)
    rng = Random(5)
    collection("01  |  Canopy arch")
    hoop(ARCH, LIP, 90, 9, rng, False)
    collection("02  |  Coaming")
    hoop(COAMING, EDGE, 126, 9, rng, True)
    foot_well()
    column()
    studio("Sable 18", (0.058, 0.044, 0.062), 0.45, -0.68, aspect)
    # Warm sun from port. The starboard side falls away into violet shade.
    area("Port sun", (1, 0.80, 0.62), (0.52, 0.52, -0.62), (-0.34, -0.26, -0.95), 38, 0.22, 0.16)
    area("Column key", (1, 0.86, 0.74), (-0.34, 0.36, -0.3), (0.0, -0.3, -1.1), 1.1, 0.3)
    for side in (-1, 1):
        tone = (1, 0.80, 0.66) if side < 0 else (0.86, 0.76, 0.95)
        area("Well light", tone, (0.2 * side, -0.1, -1.09), (0.3 * side, -0.46, -1.13), 0.7, 0.14)
    area("Violet shade", (0.62, 0.52, 1), (-0.5, 0.46, -0.6), (0.36, -0.26, -0.95), 5, 0.4)
    area("Arch return", (1, 0.78, 0.62), (-0.12, -0.02, -0.55), (-0.24, 0.40, -0.98), 2.4, 0.4, 0.1)
    area("Arch shade", (0.6, 0.5, 1), (0.2, 0.0, -0.55), (0.2, 0.40, -1.0), 1.2, 0.4, 0.1)
    if aspect == "16:9":
        # Last, so earlier parts keep their names and the batch tones derived from them.
        for side in (-1, 1):
            shoulder(side)


if __name__ == "__main__":
    values, shape = options(sys.argv[sys.argv.index("--") + 1 :])
    render(*values, builder=assemble, aspect=shape)

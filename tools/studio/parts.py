"""Small CAD primitives for the original studies. Coordinates are metres in Blender."""

from collections import defaultdict
from dataclasses import dataclass, field
from math import cos, sin, tau


@dataclass
class Body:
    points: list = field(default_factory=list)
    faces: list = field(default_factory=list)


def offset(p, v):
    return tuple(a + b for a, b in zip(p, v))


def scaled(p, size):
    return tuple(v * size for v in p)


def axis_point(center, axis, a, b, along):
    """Map two radial coordinates and an axial one to the chosen cylinder axis."""
    return offset(center, {"x": (along, a, b), "y": (a, along, b), "z": (a, b, along)}[axis])


class Kit:
    def __init__(self, fine):
        self.fine = fine
        self.group = "Frame"
        self.bodies = defaultdict(Body)

    def raw(self, finish, vertices, faces, bevel=0):
        body = self.bodies[self.group, finish, bevel if self.fine else 0]
        start = len(body.points)
        body.points.extend(vertices)
        body.faces.extend(tuple(start + i for i in f) for f in faces)

    def loft(self, finish, rings, bevel=0, loop=False):
        """Closed sections of equal point count. A loop also joins the last to first."""
        n = len(rings[0])
        if n < 3 or len(rings) < 2 or not all(len(r) == n for r in rings):
            raise ValueError("Bad loft sections")
        last = n * (len(rings) - 1)
        faces = [] if loop else [tuple(range(n - 1, -1, -1)), tuple(range(last, last + n))]
        for j in range(len(rings) if loop else len(rings) - 1):
            a, b = j * n, ((j + 1) % len(rings)) * n
            for i in range(n):
                k = (i + 1) % n
                faces.append((a + i, a + k, b + k, b + i))
        self.raw(finish, [v for ring in rings for v in ring], faces, bevel)

    def plate(self, finish, outline, low, high, bevel=0):
        self.loft(finish, [[(x, y, z) for x, y in outline] for z in (low, high)], bevel)

    def box(self, finish, center, dimensions, bevel=0, yaw=0):
        x, y, z = center
        a, b, c = (v / 2 for v in dimensions)
        self.plate(
            finish,
            [
                (x + u * cos(yaw) - v * sin(yaw), y + u * sin(yaw) + v * cos(yaw))
                for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))
            ],
            z - c,
            z + c,
            bevel,
        )

    def shell(self, finish, rows, bevel=0, chamfer=0.36):
        """Faceted longitudinal hull. Each row gives y, half-width, keel, deck, optional x."""

        def section(row):
            y, w, bottom, top, *shift = row
            x = shift[0] if shift else 0.0
            d = (top - bottom) * chamfer
            h = w * (1 - chamfer)
            return [
                (x + u, y, z)
                for u, z in (
                    (-h, top),
                    (h, top),
                    (w, top - d),
                    (w, bottom + d),
                    (h, bottom),
                    (-h, bottom),
                    (-w, bottom + d),
                    (-w, top - d),
                )
            ]

        self.loft(finish, [section(r) for r in rows], bevel)

    def lathe(self, finish, center, axis, profile, count=32, bevel=0, loop=True, squash=1):
        """Turn a sequence of (axial distance, radius) pairs into a solid or a sleeve."""
        n = count if self.fine else max(6, min(24, count // 3))
        angles = [tau * (i + 0.5) / n for i in range(n)]
        self.loft(
            finish,
            [
                [axis_point(center, axis, r * cos(a), r * sin(a) * squash, d) for a in angles]
                for d, r in profile
            ],
            bevel,
            loop,
        )

    def drum(self, finish, center, radius, length, axis="z", bevel=0, count=24, squash=1):
        self.lathe(
            finish, center, axis, [(-length / 2, radius), (length / 2, radius)], count, bevel, False, squash
        )

    def ring(self, finish, center, outer, inner, length, axis="z", bevel=0, count=32, squash=1):
        d = length / 2
        self.lathe(
            finish,
            center,
            axis,
            [(-d, outer), (d, outer), (d, inner), (-d, inner)],
            count,
            bevel,
            True,
            squash,
        )

    def beam(self, finish, a, b, width, height, bevel=0):
        """An arbitrary rectangular brace with a stable side direction."""

        def unit(v):
            return scaled(v, sum(c * c for c in v) ** -0.5)

        def cross(a, b):
            x, y, z = a
            u, v, w = b
            return (y * w - z * v, z * u - x * w, x * v - y * u)

        axis = unit(tuple(v - u for u, v in zip(a, b)))
        side = scaled(unit(cross(axis, (0, 0, 1) if abs(axis[2]) < 0.98 else (0, 1, 0))), width / 2)
        up = scaled(unit(cross(side, axis)), height / 2)
        self.loft(
            finish,
            [
                [
                    offset(offset(c, scaled(side, i)), scaled(up, j))
                    for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                ]
                for c in (a, b)
            ],
            bevel,
        )

    def vent(self, center, width, length, rows, yaw=0):
        x, y, z = center
        self.box("Ink", (x, y, z), (width, length, 0.032), 0.012, yaw)
        if self.fine:
            for i in range(rows):
                d = length * ((i + 0.5) / rows - 0.5)
                self.box(
                    "Titanium",
                    (x - d * sin(yaw), y + d * cos(yaw), z + 0.02),
                    (width * 0.89, length * 0.39 / rows, 0.035),
                    0.008,
                    yaw,
                )

    def digits(self, label, position, height, finish="Pearl", yaw=0.0):
        """Original, straight-sided seven-segment industrial stencils."""
        if not self.fine:
            return
        atlas = {
            "0": "abcdef",
            "1": "bc",
            "2": "abdeg",
            "3": "abcdg",
            "4": "bcfg",
            "5": "acdfg",
            "6": "acdefg",
            "7": "abc",
            "8": "abcdefg",
            "9": "abcdfg",
        }
        spec = {
            "a": (0, 0.45, 0.4, 0.09),
            "b": (0.22, 0.23, 0.09, 0.33),
            "c": (0.22, -0.23, 0.09, 0.33),
            "d": (0, -0.45, 0.4, 0.09),
            "e": (-0.22, -0.23, 0.09, 0.33),
            "f": (-0.22, 0.23, 0.09, 0.33),
            "g": (0, 0, 0.4, 0.09),
        }
        x, y, z = position
        for index, num in enumerate(label):
            for key in atlas[num]:
                u, v, w, h = spec[key]
                u += 0.66 * (index - (len(label) - 1) / 2)
                self.box(
                    finish,
                    (
                        x + height * (u * cos(yaw) - v * sin(yaw)),
                        y + height * (u * sin(yaw) + v * cos(yaw)),
                        z,
                    ),
                    (w * height, h * height, 0.008),
                    0,
                    yaw,
                )


def finish_set(kits, repeats):
    """A provisional paint can be present without being mandatory on import."""
    used = set()
    for index, kit in enumerate(kits):
        names = {name for _, name, _ in kit.bodies}
        missing = sorted(set(repeats) - names)
        if missing:
            raise ValueError(f"Level {index} has no finish " + ", ".join(missing))
        used.update(names)
    return used

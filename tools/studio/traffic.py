"""Small craft plating, flight hardware and lights for the independent traffic studies."""

from math import dist
from .capital import DARK, GOLD, IRON, Dock, dress_hull, mix
from .parts import offset, scaled


def finish(paints, seed, nozzle, tint, lamp="ffc080", plume=None):
    """dress_hull also rewires every packed MR map through Separate Color for Blender 3.3."""
    import bpy
    import numpy as np
    from .finishes import rgb, linear, texture

    dress_hull(paints, seed, *nozzle, bora=False, tint=tint, plume=plume)
    shader = paints["Drive"].node_tree.nodes["Principled BSDF"]
    node = shader.inputs["Emission"].links[0].from_node
    old = node.image
    node.image = texture("Lamp diffuser", np.tile(rgb(lamp), (32, 32, 1)))
    bpy.data.images.remove(old)
    shader.inputs["Base Color"].default_value = (*linear(rgb(lamp)), 1)
    shader.inputs["Emission Strength"].default_value = 3.2


class Slipway(Dock):
    def tiles(self, mat, quad, normal, pitch, depth):
        """Fit staggered plates, fasteners and cooling slots to a trapezoidal bay."""
        a, b, c, d = quad
        width = (dist(a, b) + dist(c, d)) / 2
        length = (dist(a, c) + dist(b, d)) / 2
        nx, ny = max(1, round(width / pitch)), max(1, round(length / pitch))
        for i in range(nx):
            cuts = (
                [0]
                + [(j + self.rng.uniform(-0.16, 0.16)) / ny for j in range(1, ny)]
                + [1]
            )
            for lo, hi in zip(cuts, cuts[1:]):

                def patch(color, left, front, right, back, height, bevel=0):
                    face = []
                    for u, v in (
                        (left, front),
                        (right, front),
                        (right, back),
                        (left, back),
                    ):
                        t = lo + (hi - lo) * v
                        face.append(mix(mix(a, c, t), mix(b, d, t), (i + u) / nx))
                    self.loft(
                        color,
                        [
                            [offset(p, scaled(normal, h)) for p in face]
                            for h in (-depth, height)
                        ],
                        bevel,
                    )

                h = depth * self.rng.uniform(0.8, 1.12)
                patch(
                    mat,
                    0.009,
                    0.009,
                    0.991,
                    0.991,
                    h,
                    depth * 0.28 if self.rng.random() < 0.28 else 0,
                )
                if min(width / nx, length / ny) < pitch * 0.57:
                    continue
                r = self.rng.random()
                if r < 0.12:
                    patch(DARK, 0.14, 0.21, 0.86, 0.78, h * 1.25)
                    for j in range(5):
                        patch(
                            IRON, 0.17, 0.25 + 0.1 * j, 0.83, 0.29 + 0.1 * j, h * 1.72
                        )
                elif r < 0.52:
                    for x in (0.055, 0.91):
                        for y in (0.06, 0.9):
                            patch(DARK, x, y, x + 0.034, y + 0.036, h * 1.15)
                elif r < 0.7:
                    patch(mat, 0.11, 0.09, 0.88, 0.57, h * 1.36)
                    for x in (0.63, 0.71, 0.79):
                        patch(DARK, x, 0.65, x + 0.043, 0.81, h * 1.18)

    def fuselage(
        self, name, rows, mat=IRON, cheek=None, side=None, pitch=1.05, cut=0.27
    ):
        """Armour a longitudinal shell. Stations give y, half width, floor, roof and optional x."""
        self.group = name
        rings = []
        for y, w, low, high, *shift in rows:
            x = shift[0] if shift else 0
            f = (high - low) * cut
            e = w * (1 - cut)
            rings.append(
                [
                    (x + u, y, z)
                    for u, z in (
                        (-e, high),
                        (e, high),
                        (w, high - f),
                        (w, low + f),
                        (e, low),
                        (-e, low),
                        (-w, low + f),
                        (-w, high - f),
                    )
                ]
            )
        self.loft(DARK if self.fine else mat, rings, 0.024 * pitch)
        depth = 0.022 * pitch
        for i, (dx, dz, color) in enumerate(
            (
                (0, 1, mat),
                (1, 1, cheek),
                (1, 0, side),
                (1, -1, mat),
                (0, -1, mat),
                (-1, -1, mat),
                (-1, 0, side),
                (-1, 1, cheek),
            )
        ):
            normal = (dx, 0, dz)
            j = (i + 1) % 8
            if self.fine:
                for a, b in zip(rings, rings[1:]):
                    self.tiles(
                        color or mat, (a[i], a[j], b[i], b[j]), normal, pitch, depth
                    )
            elif color and color != mat:
                self.loft(
                    color,
                    [
                        [
                            offset(r[k], scaled(normal, h))
                            for k, h in (
                                (i, -depth),
                                (j, -depth),
                                (j, depth),
                                (i, depth),
                            )
                        ]
                        for r in rings
                    ],
                )
        if self.fine:
            for ring, s in ((rings[0], -1), (rings[-1], 1)):
                center = tuple(sum(axis) / 8 for axis in zip(*ring))
                self.panel(
                    mat,
                    [mix(center, p, 0.92) for p in ring],
                    (0, s, 0),
                    depth * 1.6,
                    depth * 0.4,
                )

    def wing(self, s, root, tip, bands):
        """Span stations are x, leading and trailing edges, height, half thickness."""
        self.group = "Wing skins"

        def point(u, v, face):
            x, a, b, z, h = mix(root, tip, u)
            return s * x, a + v * (b - a), z + h * face

        self.loft(
            DARK,
            [
                [point(u, v, f) for v, f in ((0, 1), (1, 1), (1, -1), (0, -1))]
                for u in (0, 1)
            ],
            0.035,
        )
        start = 0
        for end, mat in bands:
            for face in (1, -1):
                quad = [point(u, v, face) for u in (start, end) for v in (0, 1)]
                if self.fine:
                    self.tiles(mat, quad, (0, 0, face), 1, 0.024)
                else:
                    self.panel(
                        mat, [quad[i] for i in (0, 1, 3, 2)], (0, 0, face), 0.024
                    )
            start = end
        self.beam(IRON, point(0, 0, 0), point(1, 0, 0), 0.13, 0.19, 0.035)

    def cockpit(self, rows):
        self.group = "Pressure canopy"
        self.shell("Glass", rows, 0.025, 0.34)
        self.shell(
            DARK,
            [(y, w * 0.91, a - 0.04, b - 0.095) for y, w, a, b in rows],
            0.018,
            0.34,
        )
        for y, w, a, b in rows if self.fine else rows[1:2]:
            self.shell(
                IRON,
                [(y + d, w + 0.034, a - 0.03, b + 0.04) for d in (-0.046, 0.046)],
                0.014,
                0.34,
            )
        for s in (-1, 1):
            edges = [(s * w, y, a + 0.04) for y, w, a, b in rows]
            for p, q in zip(edges, edges[1:]):
                self.beam(IRON, p, q, 0.1, 0.13, 0.025)

    def laser(self, x, y, z, r):
        self.group = "Accelerators"
        self.lathe(
            IRON,
            (x, y, z),
            "y",
            [
                (d * r, w * r)
                for d, w in (
                    (0, 0.76),
                    (0.4, 0.9),
                    (2, 0.8),
                    (3, 0.58),
                    (7, 0.58),
                    (8, 1.3),
                    (10, 1.3),
                )
            ],
            24,
            loop=False,
        )
        self.drum(DARK, (x, y - 0.02, z), r * 0.61, 0.06, "y")
        self.drum("Drive", (x, y - 0.055, z), r * 0.29, 0.022, "y")
        for i in range(5 if self.fine else 1):
            self.drum(
                GOLD if i == 0 else DARK,
                (x, y + (1 + i * 1.35) * r, z),
                r * (0.97 if i == 0 else 0.79),
                r * 0.48,
                "y",
            )

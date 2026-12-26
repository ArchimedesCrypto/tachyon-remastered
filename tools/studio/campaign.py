"""Station-built armour and fittings shared by the campaign studies. Units are metres."""

from math import cos, dist, sin, tau
from random import Random

from .capital import mix
from .parts import Kit, offset, scaled

STEEL, DARK, PALE, BLUE = "Titanium", "Ink", "Ceramic", "Lagoon"
RED, GOLD = "Vermilion", "Ochre"


def lamp(paints, code, strength):
    """Tint the running lights independently of the exhaust map."""
    import bpy
    import numpy as np
    from .finishes import linear, rgb, texture

    shader = paints["Drive"].node_tree.nodes["Principled BSDF"]
    node = shader.inputs["Emission"].links[0].from_node
    old = node.image
    node.image = texture("Position lights", np.full((32, 32, 3), rgb(code)))
    bpy.data.images.remove(old)
    shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
    shader.inputs["Emission Strength"].default_value = strength


class Ship(Kit):
    def __init__(self, fine, seed, scale=1):
        super().__init__(fine)
        self.rng = Random(seed)
        self.scale = scale

    def skin(self, a, b, c, d, normal, color, pitch):
        """Tile a ruled facet. Cut the corners and turn a bevel on each plate."""
        w = (dist(a, b) + dist(c, d)) / 2
        h = (dist(a, c) + dist(b, d)) / 2
        nx, ny = max(1, round(w / pitch)), max(1, round(h / (pitch * 1.24)))
        for i in range(nx):
            cuts = [0] + [(k + self.rng.uniform(-0.18, 0.18)) / ny for k in range(1, ny)] + [1]
            for start, end in zip(cuts, cuts[1:]):
                size = min(w / nx, h * (end - start), self.scale)
                rise = size * self.rng.uniform(0.017, 0.029)

                def at(u, v, z):
                    x = (i + u) / nx
                    y = start + (end - start) * v
                    return offset(mix(mix(a, b, x), mix(c, d, x), y), scaled(normal, z * rise))

                def edge(inset, z):
                    x, y = inset * size * nx / w, inset * size / (h * (end - start))
                    t = 0.055
                    return [
                        at(u, v, z)
                        for u, v in (
                            (x + t, y),
                            (1 - x, y),
                            (1 - x, 1 - y - t),
                            (1 - x - t, 1 - y),
                            (x, 1 - y),
                            (x, y + t),
                        )
                    ]

                mat = color
                if color == STEEL and self.rng.random() < 0.13:
                    mat = self.accent
                self.loft(mat, [edge(0.009, -0.3), edge(0.009, 0.65), edge(0.018, 1)])
                if size < self.scale * 0.32:
                    continue

                def strip(mat, u, v, U, V):
                    self.loft(
                        mat,
                        [[at(x, m, z) for x, m in ((u, v), (U, v), (U, V), (u, V))] for z in (0.8, 1.32)],
                    )

                r = self.rng.random()
                if r < 0.09:
                    strip(DARK, 0.14, 0.15, 0.86, 0.85)
                    for k in range(6):
                        v = 0.19 + k * 0.105
                        self.beam(STEEL, at(0.18, v, 1.55), at(0.82, v, 1.55), 0.042 * size, 0.021 * size)
                elif r < 0.37:
                    for u in (0.72, 0.8):
                        strip(DARK, u, 0.13, u + 0.036, 0.37)
                elif r < 0.66:
                    for u, v in ((0.13, 0.12), (0.87, 0.88)):
                        self.loft(
                            DARK,
                            [
                                [
                                    at(u + 0.028 * cos(k * tau / 6), v + 0.021 * sin(k * tau / 6), z)
                                    for k in range(6)
                                ]
                                for z in (0.8, 1.28)
                            ],
                        )

    accent = PALE

    def armour(
        self, rows, base=STEEL, *, deck=None, shoulder=None, side=None, pitch=1, cut=0.28, transform=None
    ):
        """Sections (aft, half breadth, bottom, top, optional lateral offset).
        A local frame turns a longitudinal spar into a wing or a canted fin.
        """
        transform = transform or (lambda x, y, z: (x, y, z))
        rings = []
        for y, w, lo, hi, *shift in rows:
            x = shift[0] if shift else 0
            t = (hi - lo) * cut
            e = w * (1 - cut)
            rings.append(
                [
                    transform(x + u, y, z)
                    for u, z in (
                        (-e, hi),
                        (e, hi),
                        (w, hi - t),
                        (w, lo + t),
                        (e, lo),
                        (-e, lo),
                        (-w, lo + t),
                        (-w, hi - t),
                    )
                ]
            )
        self.loft(DARK if self.fine else base, rings)
        for j, (dx, dz, coat) in enumerate(
            (
                (0, 1, deck),
                (1, 1, shoulder),
                (1, 0, side),
                (1, -1, None),
                (0, -1, None),
                (-1, -1, None),
                (-1, 0, side),
                (-1, 1, shoulder),
            )
        ):
            normal = transform(dx, 0, dz)
            k = (j + 1) % 8
            if self.fine:
                for a, b in zip(rings, rings[1:]):
                    self.skin(a[j], a[k], b[j], b[k], normal, coat or base, pitch * self.scale)
            elif coat and coat != base:
                self.loft(
                    coat,
                    [
                        [
                            offset(row[i], scaled(normal, h * self.scale))
                            for i, h in ((j, -0.005), (k, -0.005), (k, 0.02), (j, 0.02))
                        ]
                        for row in rings
                    ],
                )
        if self.fine:
            for r, s in ((rings[0], -1), (rings[-1], 1)):
                center = tuple(sum(axis) / 8 for axis in zip(*r))
                self.loft(
                    base,
                    [
                        [offset(mix(center, p, t), transform(0, s * h * self.scale, 0)) for p in r]
                        for h, t in ((-0.01, 0.96), (0.02, 0.94))
                    ],
                )

    def burner(self, x, end, z, r):
        p = (x, end, z)
        self.lathe(
            STEEL,
            p,
            "y",
            [
                (a * r, b * r)
                for a, b in ((-2, 1.12), (-1.1, 1.34), (-0.35, 1.23), (0, 1.12), (0, 1), (-0.95, 0.83))
            ],
            48,
        )
        self.drum("Signal", (x, end - 0.29 * r, z), r, 0.2 * r, "y", count=48)
        self.ring(DARK, (x, end - 0.12 * r, z), 1.03 * r, 0.94 * r, 0.13 * r, "y", count=48)
        if self.fine:
            for i in range(4):
                self.ring(
                    DARK,
                    (x, end - (0.24 + i * 0.31) * r, z),
                    (1.24 + i * 0.049) * r,
                    r,
                    0.14 * r,
                    "y",
                    count=48,
                )
            # Tapered heat shield petals, leaving dark expansion joints.
            for i in range(24):
                a = i * tau / 24
                self.loft(
                    STEEL,
                    [
                        [
                            (
                                x + r * (rad + dr) * cos(a + t),
                                end - r * y,
                                z + r * (rad + dr) * sin(a + t),
                            )
                            for t, dr in ((-0.113, -0.13), (0.113, -0.13), (0.113, 0), (-0.113, 0))
                        ]
                        for y, rad in ((0.04, 1.18), (0.71, 1.38), (1.02, 1.43))
                    ],
                )
            for f in (0.52, 0.79):
                self.ring(STEEL, (x, end - 0.14 * r, z), f * r, (f - 0.025) * r, 0.08 * r, "y", count=48)

    def barrel(self, x, z, tip, root, r):
        self.lathe(
            STEEL,
            (x, tip, z),
            "y",
            [
                (0, r),
                (0.23 * r, 1.23 * r),
                (2.6 * r, 1.23 * r),
                (3 * r, 0.82 * r),
                ((root - tip) * 0.69, r),
                (root - tip, 1.68 * r),
                (root - tip, 0.58 * r),
                (0, 0.58 * r),
            ],
            24,
        )
        self.drum(DARK, (x, tip + r, z), 0.66 * r, r, "y")
        if self.fine:
            for i in range(9):
                self.ring(
                    DARK,
                    (x, root - (i + 1) * 0.059 * (root - tip), z),
                    (1.78 - i * 0.085) * r,
                    0.8 * r,
                    0.48 * r,
                    "y",
                    count=20,
                )
            self.ring(DARK, (x, tip + r, z), 1.28 * r, r, 0.48 * r, "y")

    def cockpit(self, rows, color):
        """Armoured sill, smoked glazing, transverse hoops and longitudinal rails."""
        self.shell(DARK, [(y, w * 1.08, sill - 0.2, sill + 0.11) for y, w, sill, h in rows])
        self.shell("Glass", rows)
        for y, w, sill, h in rows:
            self.shell(color, [(y + d, w + 0.034, sill - 0.03, h + 0.046) for d in (-0.059, 0.059)])
        for s in (-1, 1):
            for a, b in zip(rows, rows[1:]):
                for t in (0.64, 1):
                    self.beam(
                        color,
                        *[
                            (s * w * t, y, h if t < 1 else h - 0.36 * (h - sill))
                            for y, w, sill, h in (a, b)
                        ],
                        0.067,
                        0.066,
                    )
        y, w, sill, h = rows[-1]
        self.shell(color, [(y, w, sill - 0.16, h), (y + 1.58, w * 0.8, sill - 0.22, sill + 0.14)])
        # Flush downward-looking docking camera in the aft belly.
        self.drum(DARK, (0, 1, -1.02), 0.34, 0.22)
        self.drum("Glass", (0, 1, -1.14), 0.26, 0.05)

    def grille(self, x, y, z, w, h, n):
        self.box(DARK, (x, y, z), (w, h, 0.048))
        if self.fine:
            for j in range(n):
                self.box(
                    STEEL, (x, y + h * ((j + 0.5) / n - 0.5), z + 0.027), (w * 0.9, 0.42 * h / n, 0.039)
                )

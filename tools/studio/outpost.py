"""Station fabrication. Local y runs out along a pier, x across its deck."""

from math import cos, sin, pi, tan, hypot

from . import bora_heavy, capital, galspan
from .capital import DARK, IRON, LIGHT, GOLD

AMBER = "Signal"
GUIDE = "Drive"
HALF = tan(pi / 8)


def paint(paints, seed, guide, bora=False):
    """Scored plate seams and fasteners over the fleet's baked oxide and wear."""
    import bpy
    import numpy as np
    from .finishes import texture, rgb, linear

    if bora:
        bora_heavy.weather(paints, seed, [])
    else:
        galspan.weather(paints, seed)
    capital.export_channels(paints)

    y, x = np.mgrid[:1024, :1024]
    u = (x + (y // 256 % 2) * 128) % 512
    v = y % 256
    a, b = np.minimum(u, 511 - u), np.minimum(v, 255 - v)
    seam = np.minimum(np.minimum(a, b), (a + b - 10) * 0.71)
    bolt = np.hypot(a - 13, b - 13)
    wear = np.where(seam < 2, 0.31, np.where(seam < 4, 1.29, 1.0))
    wear[bolt < 6] = 0.25
    wear[bolt < 4] = 1.38
    wear[(a < 10) & (v > 64) & (v < 98)] *= 0.42

    for name, tint in (
        ("Titanium", 0.76),
        ("Ceramic", 0.79),
        ("Brass", 0.87),
        ("Ochre", 1.08),
        ("Lagoon", 0.68),
    ):
        if name not in paints:
            continue
        node = paints[name].node_tree.nodes["Principled BSDF"].inputs["Base Color"].links[0].from_node
        old = node.image
        pixels = np.empty(len(old.pixels), np.float32)
        old.pixels.foreach_get(pixels)
        color = pixels.reshape(1024, 1024, 4)[:, :, :3]
        node.image = texture(name + " cladding", color * wear[:, :, None] * tint)
        bpy.data.images.remove(old)

    for name, code, power in ((AMBER, "ffad56", 5.2), (GUIDE, guide, 3.5)):
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        node = shader.inputs["Emission"].links[0].from_node
        old = node.image
        node.image = texture(name + " lamps", np.tile(rgb(code), (32, 32, 1)))
        bpy.data.images.remove(old)
        shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        shader.inputs["Emission Strength"].default_value = power


class Yard(capital.Dock):
    def __init__(self, fine, seed):
        super().__init__(fine, seed, heavy=True)
        self.angle = 0
        self.axial = 0

    def raw(self, finish, vertices, faces, bevel=0):
        c, s = cos(self.angle), sin(self.angle)
        if self.axial:
            vertices = [(x, -z * self.axial, y * self.axial) for x, y, z in vertices]
        super().raw(finish, [(x * c - y * s, x * s + y * c, z) for x, y, z in vertices], faces, bevel)

    def octagon(self, mat, rows, bore=None, pitch=None):
        """Profile in height and apothem. Keep all eight flats at both distances."""

        def section(r):
            return [
                (r * cos(a) / cos(pi / 8), r * sin(a) / cos(pi / 8))
                for a in (pi / 8 + i * pi / 4 for i in range(8))
            ]

        profile = list(rows)
        if bore:
            profile.extend([(rows[-1][0], bore), (rows[0][0], bore)])
        self.loft(mat, [[(x, y, z) for x, y in section(r)] for z, r in profile], loop=bool(bore))
        if self.fine and pitch:
            for (z, r), (h, t) in zip(rows, rows[1:]):
                length = hypot(h - z, t - r)
                for i in range(8):
                    self.angle = i * pi / 4
                    self.skin(
                        mat,
                        (-r * HALF, r, z),
                        (r * HALF, r, z),
                        (-t * HALF, t, h),
                        (t * HALF, t, h),
                        (0, (h - z) / length, (r - t) / length),
                        pitch,
                    )
            self.angle = 0

    def gallery(self, r, z, width, height=3, spacing=2.5):
        """Light individual cabins behind a continuous shadow box and smoked glazing."""
        self.box(DARK, (0, r, z), (width, 1.1, height))
        self.box("Glass", (0, r + 0.54, z), (width * 0.97, 0.17, height * 0.76))
        n = int(width / spacing) if self.fine else 2
        for i in range(n):
            if self.fine and (i % 6 == 5 or self.rng.random() < 0.13):
                continue
            self.box(
                AMBER,
                (width * ((i + 0.5) / n - 0.5), r + 0.64, z),
                (width / n * (0.56 if self.fine else 0.72), 0.19, height * 0.32),
            )

    def grille(self, x, y, z, w, d):
        self.box(DARK, (x, y, z), (w, d, 0.48))
        if self.fine:
            for i in range(9):
                self.box(IRON, (x, y + d * (i - 4) / 10, z + 0.32), (w * 0.91, d * 0.043, 0.39))

    def aerial(self, x, y, base, height):
        for f, r in ((0.18, 0.059), (0.46, 0.035), (1, 0.012)):
            self.drum(IRON, (x, y, base + height * f / 2), abs(height) * r, abs(height) * f, count=12)
        self.drum(GUIDE, (x, y, base + height), 0.48, 1.1, count=12)
        if self.fine:
            for f in (0.41, 0.57, 0.73, 0.81):
                w = abs(height) * (1 - f) * 0.64
                self.box(LIGHT, (x, y, base + height * f), (w, 0.47, 0.43))
                for s in (-1, 1):
                    self.box(DARK, (x + s * w * 0.44, y, base + height * f), (0.35, 0.56, w * 0.3))

    def berth(self, end, accent, number):
        """Flared pressure tunnel with inset door, striped sill and approach rails."""

        def frame(mat, y, length, w, h, hole, gap):
            def loop(d, a, b):
                return [
                    (x, d, z)
                    for x, z in (
                        (-a + 4, b),
                        (a - 4, b),
                        (a, b - 4),
                        (a, 4 - b),
                        (a - 4, -b),
                        (4 - a, -b),
                        (-a, 4 - b),
                        (-a, b - 4),
                    )
                ]

            self.loft(
                mat,
                [
                    loop(y - length, w, h),
                    loop(y, w, h),
                    loop(y, hole, gap),
                    loop(y - length, hole, gap),
                ],
                loop=True,
            )

        frame(IRON, end - 1, 27, 28, 16, 21, 10)
        frame(accent, end, 5, 28.6, 16.6, 20.8, 9.8)
        frame(DARK, end + 0.3, 1, 23, 12, 20, 9)
        self.box(DARK, (0, end - 26, 0), (47, 2, 22))
        # Vertical shafts keep the apron inside the lip, clear of the comms array.
        apron = end - 9 if self.axial else end
        self.box(IRON, (0, apron - 2, -11), (38, 23, 3))
        self.box(AMBER, (0, end - 4, 8.9), (30, 1, 0.72))
        for s in (-1, 1):
            self.box(GUIDE, (s * 19.97, end + 0.4, 0), (0.66, 0.54, 9))
            self.box(AMBER, (s * 15, apron, -9.45), (0.55, 18, 0.22))
            if not self.fine:
                continue
            self.box(LIGHT, (s * 18, apron + 2, -9.36), (1.1, 15, 0.54))
            for j in range(7):
                self.box(GUIDE, (s * 17, apron + 8 - 2.4 * j, -9.42), (0.6, 0.62, 0.23))
            for j in range(4):
                self.box(AMBER, (s * 19.85, end - 4 - 5 * j, 0), (0.46, 0.72, 7.3))
            for j in range(8):
                self.box(IRON, (s * (1.3 + 2.45 * j), end - 25, 0), (2.2, 0.6, 17))
            for j in range(3):
                self.box(accent, (s * 25, end + 0.14, (j - 1) * 5), (3.3, 0.5, 4.4))
                self.box(AMBER, (s * 25, end + 0.5, (j - 1) * 5), (1.6, 0.34, 0.7))
        if not self.fine:
            return
        for i in range(4):
            frame(IRON, end - 3 - 5 * i, 0.92, 21.45, 10.6, 19.9, 8.8)
        for s in (-1, 1):
            for i in range(10):
                x = (i - 4.5) * 4.1
                self.beam(
                    DARK if accent == GOLD else LIGHT,
                    (x - 1, end + 0.08, s * 12.4),
                    (x + 1, end + 0.08, s * 16.3),
                    0.28,
                    1.6,
                )
            self.skin(
                IRON,
                (-23, end - 23, 16 * s),
                (23, end - 23, 16 * s),
                (-23, end - 5.4, 16 * s),
                (23, end - 5.4, 16 * s),
                (0, 0, s),
                5,
            )
            self.grille(s * 16, end - 14, 16.46, 8, 12)
            # Side airlocks recessed between two vertical crash bars.
            self.box(DARK, (s * 28, end - 16, 0), (0.8, 18, 19))
            for t in (-1, 1):
                self.box(LIGHT, (s * 28.6, end - 16 + t * 9, 0), (1.8, 1.6, 22))
                self.box(accent, (s * 28.5, end - 16, t * 8), (0.76, 16, 2))
                for j in range(6):
                    self.box(IRON, (s * 28.8, end - 16, t * (2 + j * 0.8)), (1, 14, 0.44))
                for j in range(4):
                    self.box(AMBER, (s * 28.53, end - 16 + t * (1.5 + 1.8 * j), 0), (0.49, 1.2, 0.77))
        self.box(DARK, (0, end - 14, 16.4), (15, 14, 0.54))
        self.digits(f"{number:02}", (0, end - 14, 16.68), 10, "Pearl", pi)

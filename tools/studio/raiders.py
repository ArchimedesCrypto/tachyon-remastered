"""Shared Fringe fighter fittings. All stations in cm relative to the flight origin."""

from .bora_heavy import Forge
from .capital import dress_hull

IRON, SLATE, BLACK, RUST, RED, GOLD = "Titanium", "Ceramic", "Ink", "Brass", "Vermilion", "Ochre"
PLATE = ((IRON, 0.76), (SLATE, 0.18), (RUST, 0.06))
DARK = ((SLATE, 0.78), (IRON, 0.19), (RUST, 0.03))
TILING = {IRON: 0.43, SLATE: 0.39, RUST: 0.48, RED: 0.42, GOLD: 0.5, "Signal": 0.0625}


def weather(paints, seed, drive, steel, slate, red=(1.12, 0.8, 0.76), gold=(1.08, 0.98, 0.88)):
    """dress_hull also rewires Separate RGB to ShaderNodeSeparateColor for Blender 3.3."""
    import bpy
    import numpy as np

    from .finishes import linear, rgb, texture

    x, z, radius = drive
    dress_hull(
        paints,
        seed,
        x / 100,
        z / 100,
        radius / 100,
        1 / TILING["Signal"],
        plume=("fff1b2", "ffaf36", "ff650e", "db3504", "9b1702"),
        tint={IRON: steel, SLATE: slate, RED: red, GOLD: gold, RUST: (1.19, 0.94, 0.73)},
    )
    paints["Glass"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.66
    # The instrument lamps share the Drive slot with the other studies.
    lamp = paints["Drive"].node_tree.nodes["Principled BSDF"]
    lamp.inputs["Base Color"].default_value = (*linear(rgb("c1490b")), 1)
    node = lamp.inputs["Emission"].links[0].from_node
    old = node.image
    y, x = np.mgrid[:32, :32]
    node.image = texture(
        "Filament", (0.9 + 0.1 * np.cos((x + y) * 1.57))[:, :, None] * rgb("ff6d13")
    )
    bpy.data.images.remove(old)


class Yard(Forge):
    unit = 0.01

    def __init__(self, fine):
        super().__init__(fine, (0, 0))

    def body(self, name, rows, paint=PLATE, side=1, size=61, cut=0.28):
        """Chamfered bulkheads. Rows give y, center x, half beam, keel and crown."""
        self.group = name
        rings = []
        for y, x, w, bottom, top in rows:
            h, a = (top - bottom) * cut, w * (1 - cut * 1.35)
            rings.append(
                [
                    (x + u, y, z)
                    for u, z in (
                        (-a, top),
                        (a, top),
                        (w, top - h),
                        (w, bottom + h),
                        (a, bottom),
                        (-a, bottom),
                        (-w, bottom + h),
                        (-w, top - h),
                    )
                ]
            )
        return self.hull(
            rings, name + str(side), paint, s=side, size=size, busy=0.49, ends=(True, True)
        )

    def blade(self, name, rows, side, paint, size=59):
        """Span stations give x, leading and trailing edges, height and half thickness."""
        self.group = name
        rings = []
        for x, fore, aft, z, h in rows:
            chord = aft - fore
            rings.append(
                [
                    (x, fore + chord * u, z + h * v)
                    for u, v in (
                        (0, 0.18),
                        (0.17, 1),
                        (0.70, 0.8),
                        (1, 0.1),
                        (1, -0.24),
                        (0.28, -1),
                        (0, -0.28),
                    )
                ]
            )
        return self.hull(
            rings, name + str(side), paint, s=side, size=size, busy=0.49, ends=(False, True)
        )

    def canopy(self, rows, pilot, trim):
        """Armoured sill and windshield hoops over a dark pressure tub."""
        self.group = "Flight deck"
        rings = []
        for y, w, sill, crown in rows:
            rings.append(
                [
                    (u * w, y, sill + v * (crown - sill))
                    for u, v in (
                        (-1, 0),
                        (-0.84, 0.65),
                        (-0.46, 1),
                        (0.46, 1),
                        (0.84, 0.65),
                        (1, 0),
                    )
                ]
            )
        self.loft("Glass", rings)
        for i, ring in enumerate(rings):
            for a, b in zip(ring, ring[1:]):
                self.beam(trim if i in (0, len(rows) - 1) else IRON, a, b, 6, 6, 0.009)
        for a, b in zip(rings, rings[1:]):
            for i in (0, 2, 3, 5):
                w = 11 if i in (0, 5) else 4
                self.beam(trim if w == 11 else SLATE, a[i], b[i], w, w, 0.012)
        self.crew(0, *pilot, size=1.5)
        self.box("Drive", (0, pilot[0] - 43, pilot[1] - 17), (34, 4, 3))

    def stripes(self, face, finish=GOLD, count=4):
        """Raked salvage yard warning marks."""
        for i in range(count):
            t = 0.08 + 0.68 * i / count
            w = 0.39 / count
            self.paint(
                finish,
                face,
                [(t, 0.06), (t + w, 0.06), (t + w + 0.15, 0.94), (t + 0.15, 0.94)],
                4.1,
            )

    def bus(self, face, u, v, width, length):
        """Parallel hydraulic lines under three saddle clamps."""
        if not self.fine:
            return
        for i, mat in enumerate((SLATE, RUST, IRON)):
            x = u + width * (0.21 + i * 0.29)
            self.beam(mat, face.at(x, v, 5), face.at(x, v + length, 5), 5, 5)
        for t in (0, 0.5, 1):
            y = v + length * t
            self.beam(IRON, face.at(u, y, 6), face.at(u + width, y, 6), 8, 9, 0.012)

    def radiator(self, face, box, n):
        self.louvre(face, box, n, SLATE, upright=False, high=6.5)
        self.frame(IRON, face, box, 4, 7)

    def tail(self, x, fore, aft, z, rake, rise, lean, side, trim):
        self.group = "Stabilizers"
        rings = []
        for h, w, y, end in (
            (0, 19, fore, aft),
            (0.78, 9, fore + rake * 0.8, aft + 32),
            (1, 6, fore + rake, aft + 42),
        ):
            rings.append(
                [
                    (x + lean * h + u * w, v, z + rise * h)
                    for u, v in ((-1, y), (1, y), (1, end), (-1, end))
                ]
            )
        faces = self.hull(
            rings, "rudder", lambda j, i: trim if j or not i else DARK, s=side, ends=(False, True)
        )
        self.band(trim, faces[0, 1], (0.13, 0.1, 0.22, 0.96))

    def drive(self, x, y, z, r):
        self.group = "Afterburners"
        self.drum(BLACK, (x, y - 1.38 * r, z), 1.08 * r, 1.1 * r, "y", count=32)
        for i, finish in enumerate((SLATE, RUST, IRON)):
            self.ring(finish, (x, y - (1.05 + i * 0.22) * r, z), 1.16 * r, r, 0.13 * r, "y")
        self.exhaust(x, y, z, r, long=1.18 * r)

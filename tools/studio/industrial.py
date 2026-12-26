"""Common metalwork and practical lights for orbital installations and ordnance."""

from math import cos, sin

from .capital import dress_armour
from .parts import Kit


def hardware(paints, seed, lamp, signal):
    """Keep the Bora wear maps and Blender 3.3 channel conversion, with steady lamps."""
    import bpy
    import numpy as np

    from .finishes import linear, rgb, texture

    dress_armour(
        paints,
        seed,
        tint={
            "Titanium": (0.68, 0.73, 0.81),
            "Ceramic": (0.86, 0.89, 0.94),
            "Brass": (0.94, 0.78, 0.7),
            "Ochre": 1.02,
        },
    )
    for name, code, strength in (("Drive", lamp, 3.6), ("Signal", signal, 4.2)):
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        shader.inputs["Emission Strength"].default_value = strength
        node = shader.inputs["Emission"].links[0].from_node
        old = node.image
        y, x = np.mgrid[:32, :32]
        grid = 0.91 + 0.09 * np.cos(x * np.pi / 2) * np.cos(y * np.pi / 2)
        node.image = texture(name + " diode array", grid[:, :, None] * rgb(code))
        bpy.data.images.remove(old)


class Fixture(Kit):
    """Build a subassembly in local axes, then pitch and yaw it into the parent kit."""

    def __init__(self, parent, name, yaw, pitch=0):
        super().__init__(parent.fine)
        self.group = name
        self.bodies = parent.bodies
        self.turn = cos(yaw), sin(yaw)
        self.tilt = cos(pitch), sin(pitch)

    def raw(self, finish, vertices, faces, bevel=0):
        c, s = self.turn
        u, v = self.tilt
        points = []
        for x, y, z in vertices:
            d = y * u - z * v
            points.append((x * c - d * s, x * s + d * c, y * v + z * u))
        super().raw(finish, points, faces, bevel)


def caution(k, x, y, z, width, height, count):
    """Striped fascia facing the approach (-Y)."""
    k.box("Ink", (x, y, z), (width, 0.08, height))
    step = width / count
    for i in range(count):
        left = x - width / 2 + i * step
        k.loft(
            "Ochre",
            [
                [
                    (left + step * u, d, z + height * v)
                    for u, v in (
                        (0.04, -0.46),
                        (0.52, -0.46),
                        (0.96, 0.46),
                        (0.48, 0.46),
                    )
                ]
                for d in (y - 0.055, y - 0.02)
            ],
        )

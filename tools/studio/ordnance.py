"""Common lathed hardware and worn finishes for small combat stores."""

from math import cos, sin, tau

from .dock import weather
from .parts import Kit, axis_point


def enamel(paints, seed, lamp, radius):
    # weather also routes each packed MR map through ShaderNodeSeparateColor on 3.3.
    coats = {
        "Titanium": ("70797e", 0.74, 0.47, 0.55, 0.78, 0.38),
        "Ochre": ("dc932a", 0.72, 0.54, 0.85, 0.42, 0.47),
        "Vermilion": ("b4371e", 0.65, 0.53, 0.75, 0.42, 0.46),
    }
    weather(paints, seed, coats, [(0, 0, radius)], 1, windows=lamp, glow=5)


TILING = {"Titanium": 0.83, "Ochre": 0.69, "Vermilion": 0.75, "Signal": 1, "Drive": 0.7}


class Store(Kit):
    def panel(self, material, axis, angle, outline, low, high, bevel=0):
        """Extrude a tangential outline (width, axial station) radially."""
        c, s = cos(angle), sin(angle)
        self.loft(
            material,
            [
                [axis_point((0, 0, 0), axis, r * c - w * s, r * s + w * c, d) for w, d in outline]
                for r in (low, high)
            ],
            bevel,
        )

    def tile(self, material, axis, angle, station, width, length, low, high, bevel=0):
        self.panel(
            material,
            axis,
            angle,
            [(i * width / 2, station + j * length / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
            low,
            high,
            bevel,
        )

    def studs(self, axis, station, pitch, size, count):
        if self.fine:
            for i in range(count):
                a = tau * i / count
                p = axis_point((0, 0, 0), axis, pitch * cos(a), pitch * sin(a), station)
                self.drum("Pearl", p, size, size, axis, count=6)

"""Shared construction for the Bora hulls: riveted armour, ducts, thrusters and weathering.

Every hull is drawn in the layout units of the Mako study, 1.104 cm each. X is the half-breadth
with port positive, Y runs aft and Z is up. A Forge places one layout point at the studio origin.
Hulls are closed core frames under separate plates, so the joints between plates stay open. The
distant level keeps the frame alone, in the main paint, and adds only the plates of another color.
"""

from collections import Counter
from math import cos, dist, pi, sin, tau
from random import Random

from .parts import Kit
from .sable import UNIT, Board, Face, cells, cross, flip, inset, minus, mix

# Tiles per metre. One flame tile covers four metres and holds a hot spot for every exhaust.
FLAME = 4.0
TILING = {"Titanium": 0.4, "Ceramic": 0.4, "Brass": 0.5, "Ochre": 0.45, "Signal": 1 / FLAME}

# A grey plate is now and then replaced by a paler or a rusted one, as on the originals.
STEEL = (("Titanium", 0.66), ("Ceramic", 0.27), ("Brass", 0.07))
RUST = (("Brass", 0.93), ("Titanium", 0.07))


def choose(rng, finish):
    """Pick one paint from a weighted table, or return a plain name."""
    if isinstance(finish, str):
        return finish
    at = rng.random() * sum(weight for _, weight in finish)
    for name, weight in finish:
        at -= weight
        if at <= 0:
            return name
    return finish[-1][0]


def main(finish):
    return finish if isinstance(finish, str) else finish[0][0]


def oval(x, y, z, rx, rz=None, count=8, turn=0.5):
    """A regular section across the thrust axis. A turn of one half puts a flat on top."""
    rz = rx if rz is None else rz
    k = 1 / cos(pi / count) if turn else 1
    return [
        (x + rx * k * cos(tau * (i + turn) / count), y, z + rz * k * sin(tau * (i + turn) / count))
        for i in range(count)
    ]


def lerp(rows, y):
    """Interpolate rows keyed by station."""
    for a, b in zip(rows, rows[1:]):
        if y <= b[0]:
            break
    t = max(0.0, min(1.0, (y - a[0]) / (b[0] - a[0])))
    return tuple(p + (q - p) * t for p, q in zip(a[1:], b[1:]))


def supple(rings):
    """Divide the spans whose facets twist, so a frame never rises through its plates."""
    result = [rings[0]]
    for a, b in zip(rings, rings[1:]):
        twist = 0.0
        for i in range(len(a)):
            k = (i + 1) % len(a)
            warp = [p - q + r - s for p, q, r, s in zip(a[i], a[k], b[k], b[i])]
            twist = max(twist, sum(c * c for c in warp) ** 0.5)
        steps = max(1, min(6, round(twist / 5)))
        result += [[mix(p, q, i / steps) for p, q in zip(a, b)] for i in range(1, steps + 1)]
    return result


class Forge(Board):
    """A board with its own origin, mixed plating and the common Bora fittings."""

    unit = UNIT  # Metres per layout unit. A larger hull can be drawn to a coarser scale.

    def __init__(self, fine, origin, *, idle=False):
        self.idle = idle
        super().__init__(fine)
        self.origin = origin
        self.walls = set()

    def raw(self, finish, vertices, faces, bevel=0):
        y0, z0 = self.origin
        m = self.unit
        placed = [(x * m, (y - y0) * m, (z - z0) * m) for x, y, z in vertices]

        def walls():
            return {(self.group, finish, bevel, *sorted(placed[i] for i in f)) for f in faces}

        if walls() & self.walls:
            # Pieces laid end to end keep a hairline gap, never one wall shared by two solids.
            middle = [sum(axis) / len(placed) for axis in zip(*placed)]
            placed = [tuple(m + (c - m) * 0.998 for c, m in zip(p, middle)) for p in placed]
        self.walls |= walls()
        Kit.raw(self, finish, placed, faces, bevel)

    def beam(self, finish, a, b, width, height, bevel=0):
        """Thin strips read the same without a machined edge."""
        super().beam(finish, a, b, width, height, bevel if min(width, height) >= 6 else 0)

    def stud(self, finish, face, u, v, radius=0.95, high=3.1, low=1.0):
        """A domed rivet, kept to one closed pyramid because a hull carries thousands."""
        a, b = radius / face.lengths[0], radius / face.lengths[1]
        foot = [face.at(u + a * i, v + b * j, low) for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        sides = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
        self.raw(finish, [*foot, face.at(u, v, high + 0.35)], [(3, 2, 1, 0), *sides])

    def lathe(self, finish, center, axis, profile, count=32, bevel=0, loop=True, squash=1):
        """Dark parts and narrow rings keep plain edges."""
        narrow = max(d for d, _ in profile) - min(d for d, _ in profile) < 13
        if finish == "Ink" or narrow:
            bevel = 0
        super().lathe(finish, center, axis, profile, count, bevel, loop, squash)

    def tile(self, finish, face, box, low=-0.6, high=2.4, bevel=0.007, gap=0.0):
        """Slats and other narrow strips stay unbevelled."""
        u0, v0, u1, v1 = box
        if min((u1 - u0) * face.lengths[0], (v1 - v0) * face.lengths[1]) < 9:
            bevel = 0
        super().tile(finish, face, box, low, high, bevel, gap)

    # --- Plating ------------------------------------------------------------------------------

    def skin(
        self, face, key, size=52, box=(0, 0, 1, 1), finish=STEEL, high=2.4, busy=0.4, bolts=True
    ):
        """Armour one facet with irregular plates of a mixed paint."""
        if not self.fine:
            self.tile(main(finish), face, box, -0.6, high, 0)
            return
        rng = Random(key)
        for cell in cells(rng, box, face.lengths, size * 1.5):
            paint = choose(rng, finish)
            top = high + rng.choice((-0.5, 0.0, 0.0, 0.45))
            self.tile(paint, face, cell, -0.6, top, 0.008, 1.0)
            u0, v0, u1, v1 = cell
            a, b = (u1 - u0) * face.lengths[0], (v1 - v0) * face.lengths[1]
            if min(a, b) < 16:
                continue
            if bolts and min(a, b) >= 25:
                du, dv = 4.2 / face.lengths[0], 4.2 / face.lengths[1]
                for u in (u0 + du, u1 - du):
                    for v in (v0 + dv, v1 - dv):
                        self.stud("Ink", face, u, v, 0.8, top + 0.35)
            if min(a, b) >= 20 and rng.random() <= busy:
                self.fitting(rng, face, cell, paint, top)

    def hull(
        self,
        rings,
        key,
        finish=STEEL,
        s=1,
        size=52,
        busy=0.3,
        bolts=True,
        high=2.4,
        base=None,
        skip=(),
        ends=(False, False),
        trim=(),
        sink=1.0,
        bevel=0.0,
    ):
        """Plate a loft of equal sections and return its facets by (row, side).

        Finish is a paint, a weighted table or a function of (row, side). Trim lists the corner
        lines that carry a rusted edge strip. Ends closes the first and last section with a plate.
        """
        rings = [flip(s, ring) for ring in rings]
        n, m = len(rings[0]), len(rings)
        paint = finish if callable(finish) else lambda j, i: finish
        # One sign, from the enclosed volume, turns every facet outward.
        volume = 0.0
        raw = {}
        middle = tuple(sum(p[c] for r in rings for p in r) / (n * m) for c in range(3))
        for j in range(m - 1):
            for i in range(n):
                k = (i + 1) % n
                quad = rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i]
                normal = cross(minus(quad[2], quad[0]), minus(quad[3], quad[1]))
                center = tuple(sum(p[c] for p in quad) / 4 - middle[c] for c in range(3))
                volume += sum(a * b for a, b in zip(center, normal))
                raw[j, i] = quad, normal
        turn = 1 if volume > 0 else -1
        faces = {
            at: Face(*quad, tuple(turn * c for c in normal)) for at, (quad, normal) in raw.items()
        }
        if base is None:
            base = Counter(main(paint(j, i)) for j, i in faces if (j, i) not in skip).most_common(1)[0][0]
        if not self.fine:
            self.loft(base, rings)
            for (j, i), face in faces.items():
                if (j, i) not in skip and main(paint(j, i)) != base:
                    self.tile(main(paint(j, i)), face, (0, 0, 1, 1), -0.6, 1.4, 0)
            return faces
        core = []
        for ring in rings:
            c = tuple(sum(p[i] for p in ring) / n for i in range(3))
            reach = max(1e-6, min(dist(p, c) for p in ring))
            core.append([mix(p, c, min(0.12, sink / reach)) for p in ring])
        self.loft("Ink", supple(core), bevel)
        for (j, i), face in faces.items():
            if (j, i) not in skip and min(face.lengths) > 2.0:
                self.skin(
                    face,
                    f"{key} {j} {i}",
                    size,
                    finish=paint(j, i),
                    high=high,
                    busy=busy,
                    bolts=bolts and min(face.lengths) > 22,
                )
        for i in trim:
            for a, b in zip(rings, rings[1:]):
                if dist(a[i], b[i]) > 3:
                    self.beam("Brass", a[i], b[i], 4.2, 4.2, 0.012)
        for wanted, ring, other in zip(ends, (rings[0], rings[-1]), (rings[1], rings[-2])):
            if wanted:
                name = wanted if isinstance(wanted, str) else base
                d = tuple(sum(p[i] - q[i] for p, q in zip(ring, other)) for i in range(3))
                size_ = sum(c * c for c in d) ** 0.5
                d = tuple(1.8 * c / size_ for c in d)
                lid = inset(ring, 1.6)
                self.loft(
                    name,
                    [[mix(p, q, 0.05) for p, q in zip(lid, other)], [tuple(a + b for a, b in zip(p, d)) for p in lid]],
                    0.006,
                )
        return faces

    def paint(self, finish, face, outline, high=3.3, count=1):
        """A painted marking over the plates. Long marks follow a twisted facet in short runs."""
        if not self.fine and finish not in ("Ochre", "Vermilion", "Ink"):
            return
        a, b, c, d = outline
        for i in range(count if self.fine else 1):
            n = count if self.fine else 1
            lo, hi = i / n, (i + (0.985 if n > 1 else 1)) / n
            spots = [mix(a, d, lo), mix(b, c, lo), mix(b, c, hi), mix(a, d, hi)]
            self.patch(finish, face, spots, 0.8, high, 0.004)

    def band(self, finish, face, box, high=3.3, count=1):
        u0, v0, u1, v1 = box
        self.paint(finish, face, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], high, count)

    def slots(self, face, box, count, upright=True, high=3.5):
        """Dark open slots with a pressed rim, as on the gun pods."""
        u0, v0, u1, v1 = box
        for i in range(count if self.fine else 1):
            t0, t1 = ((i + 0.18) / count, (i + 0.82) / count) if self.fine else (0.1, 0.9)
            a, b, c, d = (t0, 0, t1, 1) if upright else (0, t0, 1, t1)
            spot = (u0 + (u1 - u0) * a, v0 + (v1 - v0) * b, u0 + (u1 - u0) * c, v0 + (v1 - v0) * d)
            self.tile("Ink", face, spot, 0.6, high, 0)
            if self.fine:
                p, q = 1.6 / face.lengths[0], 1.6 / face.lengths[1]
                rim = spot[0] - p, spot[1] - q, spot[2] + p, spot[3] + q
                self.tile("Titanium", face, rim, 0.6, high - 0.5, 0)

    def frame(self, finish, face, box, wide=3.0, high=4.0):
        """A raised rectangular surround. It is too fine to matter at a distance."""
        if not self.fine:
            return
        u0, v0, u1, v1 = box
        p, q = wide / face.lengths[0], wide / face.lengths[1]
        for rail in ((u0, v0, u0 + p, v1), (u1 - p, v0, u1, v1), (u0 + p, v0, u1 - p, v0 + q), (u0 + p, v1 - q, u1 - p, v1)):
            self.tile(finish, face, rail, 0.6, high, 0.006)

    def hatch(self, face, box, finish="Brass", high=4.4):
        """A bolted cover standing proud of the plate inside a dark joint."""
        u0, v0, u1, v1 = box
        if not self.fine:
            self.tile(finish, face, box, 0.6, high, 0)
            return
        self.tile("Ink", face, box, 0.6, high - 1.5, 0)
        p, q = 2.0 / face.lengths[0], 2.0 / face.lengths[1]
        self.tile(finish, face, (u0 + p, v0 + q, u1 - p, v1 - q), 0.6, high, 0.014)
        for u in (u0 + 3.2 * p, u1 - 3.2 * p):
            for v in (v0 + 3.2 * q, v1 - 3.2 * q):
                self.stud("Ink", face, u, v, 1.0, high + 0.5)

    def port_ring(self, face, u, v, radius, high=4.2):
        """A round service coupling with a dark center."""
        a, b = radius / face.lengths[0], radius / face.lengths[1]
        n = 20 if self.fine else 8

        def ring(r, h):
            return [face.at(u + a * r * cos(tau * i / n), v + b * r * sin(tau * i / n), h) for i in range(n)]

        self.loft("Ink", [ring(0.94, 0.4), ring(0.94, high - 1.2)])
        if self.fine:
            wall = [ring(1.12, 0.4), ring(1.12, high), ring(0.80, high), ring(0.80, 0.4)]
            self.loft("Ceramic", wall, 0, True)
            wall = [ring(0.46, 0.4), ring(0.46, high + 0.4), ring(0.26, high + 0.4), ring(0.26, 0.4)]
            self.loft("Titanium", wall, 0, True)
            for i in range(8):
                q = tau * i / 8
                self.stud("Ink", face, u + a * 0.96 * cos(q), v + b * 0.96 * sin(q), 0.9, high + 0.4)

    def glazing(self, low, top, panes, frame="Titanium", thick=3.4):
        """A framed greenhouse between two outlines of equal length. Panes list its glass sides."""
        n = len(low)
        for i in panes:
            j = (i + 1) % n
            middle = tuple(sum(p[c] for p in low + top) / (2 * n) for c in range(3))
            quad = low[i], low[j], top[j], top[i]
            out = tuple(sum(p[c] for p in quad) / 4 - middle[c] for c in range(3))
            self.tile("Glass", Face(*quad, out), (0, 0, 1, 1), -0.8, 0.4, 0)
        for i in range(n):
            j = (i + 1) % n
            if i in panes:
                self.beam(frame, low[i], low[j], thick, thick, 0.008)
                self.beam(frame, top[i], top[j], thick, thick, 0.008)
            if i in panes or (i - 1) % n in panes:
                self.beam(frame, low[i], top[i], thick, thick, 0.008)

    def crew(self, x, y, z, size=1.0):
        """Seat, helmet and lit instruments behind the glass."""
        q = size
        if not self.fine:
            self.box("Pearl", (x, y, z), (13 * q, 14 * q, 14 * q))
            return
        self.box("Ink", (x, y + 17 * q, z - 6 * q), (22 * q, 8 * q, 40 * q), 0.02)
        self.box("Ochre", (x, y + 5 * q, z - 16 * q), (20 * q, 12 * q, 12 * q), 0.03)
        shell = [(-8, 4.5), (-4, 7.4), (1, 8.2), (5, 6.8), (8, 3)]
        self.lathe("Pearl", (x, y, z), "z", [(d * q, r * q) for d, r in shell], 20, 0, False)
        self.box("Ink", (x, y - 6 * q, z - 0.5), (11.5 * q, 6 * q, 5.4 * q), 0.02)
        self.box("Ink", (x, y - 34 * q, z - 14 * q), (30 * q, 10 * q, 12 * q), 0.02)
        for i in range(3):
            self.box("Drive", (x + (i - 1) * 8.4 * q, y - 28.6 * q, z - 12 * q), (5.4 * q, 1.4, 3 * q))

    # --- Machinery ----------------------------------------------------------------------------

    def exhaust(self, x, y, z, r, long=60, rim="Titanium", petals=16):
        """A thruster bell that opens aft at station y, with optional unlit liner and baffles."""
        throat = "Ink" if self.idle else "Signal"
        c = (x, 0, z)
        if not self.fine:
            self.lathe(rim, c, "y", [(y - long, r * 0.94), (y - 0.45 * r, r * 1.04), (y, r)], 40, 0, False)
            self.drum(throat, (x, y, z), r * 0.87, 1.6, "y", 0, 36)
            return
        self.lathe(
            rim,
            c,
            "y",
            [
                (y - long, r * 0.94),
                (y - 0.45 * r, r * 1.04),
                (y - 0.05 * r, r),
                (y, r * 0.97),
                (y, r * 0.87),
                (y - 0.5 * r, r * 0.80),
                (y - long, r * 0.74),
            ],
            32,
            0.006,
        )
        self.lathe(
            "Titanium" if self.idle else "Signal",
            c,
            "y",
            [
                (y - 0.75 * r, r * 0.80),
                (y - 0.10 * r, r * 0.885),
                (y - 0.10 * r, r * 0.84),
                (y - 0.55 * r, r * 0.70),
                (y - 0.75 * r, r * 0.66),
            ],
            32,
        )
        self.drum(throat, (x, y - 0.68 * r, z), r * 0.72, 0.2 * r, "y", 0, 32)
        self.ring("Brass", (x, y - 0.42 * r, z), r * 1.09, r * 0.95, 0.16 * r, "y", 0.006, 32)
        self.ring("Ink", (x, y - 0.80 * r, z), r * 1.07, r * 0.9, 0.08 * r, "y", 0.004, 32)
        self.ring("Ink", (x, y - 0.545 * r, z), r * 0.50, r * 0.43, 0.06 * r, "y", 0, 32)
        for i in range(petals):
            q = tau * (i + 0.5) / petals
            a, b = cos(q), sin(q)
            self.beam(
                "Ink",
                (x + r * 1.045 * a, y - 0.32 * r, z + r * 1.045 * b),
                (x + r * 0.99 * a, y - 0.06 * r, z + r * 0.99 * b),
                0.085 * r,
                0.05 * r,
            )
        for i in range(4):
            q = tau * (i + 0.5) / 4
            a, b = cos(q), sin(q)
            self.beam(
                "Ink",
                (x + r * 0.45 * a, y - 0.545 * r, z + r * 0.45 * b),
                (x + r * 0.78 * a, y - 0.5 * r, z + r * 0.78 * b),
                0.05 * r,
                0.05 * r,
            )

    def muzzle(self, finish, x, y, z, front, back, long, wall=0.72):
        """A tapered duct that opens forward at station y, with a dark bore."""
        c = (x, 0, z)
        bore = front * wall
        if not self.fine:
            self.lathe(finish, c, "y", [(y, front), (y + long, back)], 30, 0, False)
            self.drum("Ink", (x, y, z), bore, 1.6, "y", 0, 24)
            return
        self.lathe(
            finish,
            c,
            "y",
            [(y, front * 0.94), (y + 3, front), (y + long, back), (y + long, bore), (y, bore)],
            32,
            0.01,
        )
        self.lathe(
            "Ink",
            c,
            "y",
            [(y + 1.5, bore * 1.02), (y + long, bore * 1.02), (y + long, bore * 0.5), (y + 22, bore * 0.9)],
            32,
        )
        self.drum("Ink", (x, y + long * 0.7, z), bore * 0.98, 6, "y", 0, 32)
        self.ring("Titanium", (x, y + 2.6, z), front * 1.05, bore * 0.98, 5.2, "y", 0.008, 32)
        for i in range(6):
            q = tau * i / 6
            a, b = cos(q), sin(q)
            self.beam(
                "Titanium",
                (x + a * bore * 0.2, y + 14, z + b * bore * 0.2),
                (x + a * bore * 0.97, y + 10, z + b * bore * 0.97),
                2.2,
                7,
            )
        self.drum("Titanium", (x, y + 14, z), bore * 0.26, 8, "y", 0.01, 18)

    def barrel(self, x, y, z, long, r=4.6, finish="Titanium"):
        """A stepped gun barrel whose tip lies at station y."""
        c = (x, 0, z)
        if not self.fine:
            self.lathe(finish, c, "y", [(y, r * 0.95), (y + long, r * 1.35)], 18, 0, False)
            return
        self.lathe(
            finish,
            c,
            "y",
            [
                (y, r * 0.8),
                (y + long * 0.45, r * 0.9),
                (y + long * 0.46, r * 1.2),
                (y + long, r * 1.35),
                (y + long, r * 0.3),
                (y, r * 0.35),
            ],
            14,
        )
        self.ring("Ink", (x, y + 6, z), r * 1.15, r * 0.4, 12, "y", 0, 14)
        for i in range(3):
            self.ring("Ink", (x, y + long * 0.56 + 6 * i, z), r * 1.5, r, 2.8, "y", 0, 14)

    def pipe(self, finish, points, wide=4.0, s=1):
        """A run of conduit through a list of points."""
        if self.fine:
            run = flip(s, points)
            for a, b in zip(run, run[1:]):
                self.beam(finish, a, b, wide, wide, 0.012)

    def lamp(self, face, u, v, finish="Signal", wide=7, long=4):
        a, b = wide / 2 / face.lengths[0], long / 2 / face.lengths[1]
        self.tile("Ink", face, (u - 1.6 * a, v - 1.9 * b, u + 1.6 * a, v + 1.9 * b), 0.6, 3.4, 0.004)
        self.tile(finish, face, (u - a, v - b, u + a, v + b), 0.6, 4.2, 0)


def flames(origin, spots):
    """Exhaust centers and radii in metres, for the shared light map."""
    return [(x * UNIT, (z - origin[1]) * UNIT, r * UNIT) for x, z, r in spots]


def weather(paints, seed, spots=(), *, palette=None):
    """Smoked steel, umber oxide and chipped mustard for one hull. Runs inside Blender."""
    import bpy
    import numpy as np

    from .finishes import brushed, freight_paint, linear, rgb, texture

    size = 1024
    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(size) * size, np.fft.rfftfreq(size) * size, indexing="ij")

    def cloud(scale, power=1.6, stretch=1.0):
        """Seamless noise, limited to features smaller than one tile over scale."""
        reach = np.hypot(fx * stretch, fy)
        gain = np.where(reach < scale, 0, 1 / np.maximum(reach, 1) ** power)
        field = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(size, size))) * gain, s=(size, size))
        return ((field - field.mean()) / field.std())[:, :, None]

    def step(field, low, high):
        t = np.clip((field - low) / (high - low), 0, 1)
        return t * t * (3 - 2 * t)

    def blend(base, code, amount):
        return base * (1 - amount) + np.array(rgb(code)) * amount

    def swap(name, socket, values, color=True):
        """Replace a finish map, or add one where the stock finish has a plain value."""
        if name not in paints:
            return
        tree = paints[name].node_tree
        shader = tree.nodes["Principled BSDF"]
        if not shader.inputs[socket].is_linked:
            node = tree.nodes.new("ShaderNodeTexImage")
            node.image = texture(f"{name} wear", values, color=color)
            split = tree.nodes.new("ShaderNodeSeparateRGB")
            tree.links.new(node.outputs["Color"], split.inputs[0])
            tree.links.new(split.outputs["G"], shader.inputs["Roughness"])
            tree.links.new(split.outputs["B"], shader.inputs["Metallic"])
            return
        node = shader.inputs[socket].links[0].from_node
        while node.type != "TEX_IMAGE":
            node = node.inputs[0].links[0].from_node
        label, old = node.image.name, node.image
        old.name = label + " superseded"
        node.image = texture(label, values, color=color)
        bpy.data.images.remove(old)

    def surface(name, albedo, rough, metal):
        swap(name, "Base Color", albedo)
        # Microsurface detail is smooth enough for half the resolution.
        swap(name, "Roughness", np.concatenate([rough * 0 + 1, rough, metal], axis=2)[::2, ::2], False)

    grit = brushed(size)
    mottle, drift = cloud(2, 1.5), cloud(3, 1.9)
    streak = cloud(4, 1.35, 7.0)
    fleck = cloud(26, 0.9)
    soot = step(0.6 * drift + 0.6 * mottle + 0.4 * streak, 0.0, 2.6)
    rust = step(cloud(4, 1.6) + 0.5 * streak + 0.35 * fleck, 0.75, 2.4)
    bloom = step(cloud(9, 1.4) + 0.5 * fleck, 1.2, 2.6)
    bright = step(cloud(20, 1.1) + 0.3 * grit, 1.7, 2.6)

    def steel(name, code, dirt):
        base = np.array(rgb(code)) * (1 + 0.10 * mottle + 0.06 * streak + 0.05 * grit)
        base = blend(base, "241d18", (0.42 + dirt) * soot)
        base = blend(blend(base, "664a34", 0.70 * rust), "84583a", 0.40 * bloom)
        base = blend(base, "c4bcae", 0.55 * bright)
        rough = 0.48 + 0.05 * grit + 0.03 * mottle + 0.12 * soot + 0.16 * rust - 0.13 * bright
        surface(name, base, rough, 0.70 - 0.22 * soot - 0.42 * rust + 0.15 * bright)

    if palette:
        # Heavy fighters use the Ceramic slot for field paint, including Battleaxe olive.
        bronze, charcoal, field = palette
        oil = step(cloud(6, 1.6, 0.12) + 0.6 * drift, 0.8, 2.4)
        panels = np.repeat(np.repeat(rng.uniform(-0.08, 0.08, (8, 8, 1)), 128, 0), 128, 1)
        for name, code, metal in (("Titanium", charcoal, 0.68), ("Ceramic", field, 0.26),
                                  ("Brass", bronze, 0.51), ("Ochre", "956a27", 0.33),
                                  ("Vermilion", "82392b", 0.32)):
            if name not in paints:
                continue
            base = np.array(rgb(code)) * (1 + panels + 0.10 * mottle + 0.07 * grit + 0.05 * fleck)
            base = blend(base, "814928", 0.38 * rust)
            base = blend(base, "181512", 0.46 * soot + 0.38 * oil)
            base = blend(base, "aca08a", 0.56 * bright)
            rough = 0.57 + 0.06 * grit + 0.18 * rust + 0.10 * soot - 0.24 * oil - 0.19 * bright
            alloy = metal * (1 - 0.54 * rust - 0.24 * soot - 0.18 * oil)
            if name == "Vermilion":
                # Author the small trim texture at its native flight resolution.
                base = base.reshape(512, 2, 512, 2, 3).mean(axis=(1, 3))
                bpy.data.images["Vermilion base"].name = "Oxide trim"
            surface(name, base, rough, alloy + (0.88 - alloy) * bright)
    else:
        steel("Titanium", "857b6f", 0.10)
        steel("Ceramic", "aba192", 0.0)

        # Umber oxide armour: tan where it is rubbed, nearly black where oil collects.
        rub = step(0.7 * mottle + 0.5 * streak + 0.4 * fleck, 0.2, 2.4)
        umber = np.array(rgb("6c5641")) * (1 + 0.09 * mottle + 0.06 * grit + 0.05 * fleck)
        umber = blend(blend(umber, "ab8f6d", 0.55 * rub), "22160e", 0.62 * soot)
        umber = blend(umber, "85532f", 0.32 * bloom)
        surface("Brass", umber, 0.52 + 0.05 * grit + 0.14 * soot - 0.10 * rub, 0.52 - 0.2 * soot + 0.12 * rub)

        chips = step(0.8 * fleck + 0.5 * mottle + 0.4 * grit, 1.0, 2.0)
        grime = 0.55 * step(drift + 0.5 * streak + 0.3 * mottle, 0.1, 2.2)
        for name, code in (("Ochre", "bd8a24"), ("Vermilion", "8c342a")):
            if name not in paints:
                continue
            coat, wear = freight_paint(code)
            coat = coat * (1 + 0.06 * fleck)
            swap(name, "Base Color", blend(blend(coat, "5b4a38", 0.7 * chips), "2e2115", grime))
            swap(name, "Roughness", wear[::2, ::2], False)

    for name, code, metallic, roughness in (
        ("Ink", "1b1816", 1.0, 1.0),
        ("Glass", "1b2529", 0.3, 0.07),
        ("Pearl", "cfc8ba", 0.2, 0.42),
    ):
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
    paints["Glass"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.45

    if palette:
        return  # Keep the small navigation lamps independent of the unlit bells.

    # White-hot core, amber body and a red rim, wrapped round every exhaust axis.
    n = 512
    v, u = (np.mgrid[:n, :n] + 0.5) / n * FLAME
    radius = np.full((n, n), 9.0)
    for x, z, r in spots:
        dx = (u - x + FLAME / 2) % FLAME - FLAME / 2
        dz = (v - z + FLAME / 2) % FLAME - FLAME / 2
        radius = np.minimum(radius, np.hypot(dx, dz) / r)
    stops = [rgb(code) for code in ("ffe9a8", "ffc050", "ff8418", "f04c08", "c83404")]
    fire = np.stack([np.interp(radius, (0.1, 0.3, 0.5, 0.75, 1.0), c) for c in zip(*stops)], axis=2)
    swap("Signal", "Emission", fire)
    paints["Signal"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4.2


__all__ = ["Forge", "RUST", "STEEL", "TILING", "flames", "lerp", "oval", "weather"]

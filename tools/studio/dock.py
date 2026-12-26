"""Shared shop practice for the large traffic hulls: scaled plating, windows, clutter and grime.

A Dock is a Forge drawn at the scale of its ship. Every hull is laid out about 1,250 units long,
so plates, bolts and louvres keep the same density as on the fighters and read as larger parts.
X is the half-breadth with port positive, Y runs aft from the bow and Z is up.

Two paint names are aliases. OCHRE is stored as Brass and UMBER as Copper, which are the roles
that the three designs already declare. The shared Forge fittings therefore come out in umber.
"""

from math import cos, pi, sin, tau
from random import Random

from .bora_heavy import Forge, choose
from .sable import UNIT, Face, cells, flip

OCHRE, UMBER = "Ochre", "Brass"
ALIAS = {OCHRE: "Brass", UMBER: "Copper"}


def twin(face):
    """The facet on the other side, with the same surface coordinates."""
    x, y, z = face.normal
    return Face(*flip(-1, face.corners), (-x, y, z))


def raised(face, h):
    return Face(*(face.at(u, v, h) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))), face.normal)


def spin(points, turns, hub=0.0):
    """Roll points about the keel line. One turn is a third of a circle toward port."""
    c, s = cos(tau * turns / 3), sin(tau * turns / 3)
    return [(x * c + (z - hub) * s, y, hub - x * s + (z - hub) * c) for x, y, z in points]


class Dock(Forge):
    def __init__(self, fine, origin, unit):
        super().__init__(fine, origin)
        self.unit = unit

    def raw(self, finish, vertices, faces, bevel=0):
        super().raw(ALIAS.get(finish, finish), vertices, faces, bevel * self.unit / UNIT)

    def paint(self, finish, face, outline, high=3.3, count=1, far=True):
        """A marking over the plates. Distant hulls keep every mark that shows as color."""
        if self.fine:
            super().paint(finish, face, outline, high, count)
        elif far:
            self.patch(finish, face, outline, 0.6, high, 0)

    def band(self, finish, face, box, high=3.3, count=1, far=True):
        u0, v0, u1, v1 = box
        self.paint(finish, face, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], high, count, far)

    def windows(self, face, box, count, key, along=True, lit=0.8, high=3.3, fill=0.6, far=0.3):
        """A dark slot with separate lit ports. Along runs the row fore and aft."""
        u0, v0, u1, v1 = box
        self.tile("Ink", face, box, 0.6, high, 0)

        def spot(a, b, w):
            low, top = (1 - w) / 2, (1 + w) / 2
            i, j, m, n = (low, a, top, b) if along else (a, low, b, top)
            return u0 + (u1 - u0) * i, v0 + (v1 - v0) * j, u0 + (u1 - u0) * m, v0 + (v1 - v0) * n

        if not self.fine:
            if far:
                self.tile("Drive", face, spot(0.03, 0.97, far), 0.6, high + 0.6, 0)
            return
        rng = Random(key)
        count, fill = round(count * 1.6), fill * 0.72
        for i in range(count):
            if rng.random() < lit:
                self.tile("Drive", face, spot((i + 0.16) / count, (i + 0.84) / count, fill), 0.6, high + 0.5, 0)

    def clutter(self, face, box, key, size=20, low=2.5, high=10, finish=None, keep=0.82):
        """Exposed machinery in a recess: finned coolers, stepped housings, conduit and plain covers."""
        if not self.fine:
            return
        rng = Random(key)
        table = finish or (("Titanium", 0.6), (UMBER, 0.2), ("Ceramic", 0.2))
        a, b = face.lengths
        for u0, v0, u1, v1 in cells(rng, box, face.lengths, size):
            if rng.random() > keep:
                continue
            p, q = min(1.4 / a, 0.2 * (u1 - u0)), min(1.4 / b, 0.2 * (v1 - v0))
            paint, top = choose(rng, table), low + (high - low) * rng.random() ** 1.6
            box = (u0 + p, v0 + q, u1 - p, v1 - q)
            wide, long = (u1 - u0) * a, (v1 - v0) * b

            def spot(i, j, m, n, box=box):
                x0, y0, x1, y1 = box
                return x0 + (x1 - x0) * i, y0 + (y1 - y0) * j, x0 + (x1 - x0) * m, y0 + (y1 - y0) * n

            kind = rng.randrange(5) if min(wide, long) > 6 else 4
            if kind in (0, 1):
                # Fins over a shallow tray, set across the longer side.
                self.tile("Ink", face, box, 0.4, low, 0)
                n = max(3, min(8, round(max(wide, long) / 3.2)))
                for i in range(n):
                    t0, t1 = (i + 0.18) / n, (i + 0.78) / n
                    fin = spot(0.04, t0, 0.96, t1) if long > wide else spot(t0, 0.04, t1, 0.96)
                    self.tile(paint, face, fin, 0.4, max(top, low + 1.2), 0)
            elif kind == 2:
                self.tile(paint, face, box, 0.4, low + 0.45 * (top - low), 0.006)
                i, j = rng.uniform(0.08, 0.3), rng.uniform(0.08, 0.3)
                self.tile(choose(rng, table), face, spot(i, j, i + 0.6, j + 0.55), 0.6, top + 0.8, 0.006)
            elif kind == 3:
                self.tile("Ink", face, box, 0.4, low, 0)
                for t in (0.10, 0.42, 0.74):
                    run = spot(t, 0.0, t + 0.16, 1.0) if long > wide else spot(0.0, t, 1.0, t + 0.16)
                    self.tile(choose(rng, table), face, run, 0.4, max(top * 0.7, low + 1), 0)
            else:
                self.tile(paint, face, box, 0.4, low + 0.6 * (top - low), 0.006)

    def ribs(self, face, box, count, finish="Ceramic", along=False, high=7.0, fill=0.55, back="Titanium"):
        """Corrugated plating: heavy upright frames over a darker web."""
        u0, v0, u1, v1 = box
        self.tile(back, face, box, 0.4, 2.0, 0)
        for i in range(count if self.fine else max(2, count // 3)):
            n = count if self.fine else max(2, count // 3)
            a, b = (i + 0.5 - fill / 2) / n, (i + 0.5 + fill / 2) / n
            spot = (
                (u0 + (u1 - u0) * a, v0, u0 + (u1 - u0) * b, v1)
                if along
                else (u0, v0 + (v1 - v0) * a, u1, v0 + (v1 - v0) * b)
            )
            self.tile(finish, face, spot, 0.6, high if self.fine else 3.0, 0.02 if self.fine else 0)

    def edging(self, finish, rings, lines, wide=4.5):
        """A plain strip along chosen corner lines of a loft."""
        if not self.fine:
            return
        for i in lines:
            for a, b in zip(rings, rings[1:]):
                self.beam(finish, a[i], b[i], wide, wide)

    def dome(self, finish, center, radius, height, squash=1.0, count=32, steps=6, top=0.12):
        """A closed cap standing on the deck. Squash changes its fore and aft reach."""
        steps = steps if self.fine else 3
        rows = []
        for i in range(steps + 1):
            q = (pi / 2 - top) * i / steps
            rows.append((height * sin(q), radius * cos(q)))
        self.lathe(finish, center, "z", rows, count, 0, False, squash)

    def mast(self, x, y, z, length, radius=1.6, s=1, lamp=True):
        """A whip aerial with a stepped foot. A negative direction hangs it from the keel."""
        k = 1.0 if s > 0 else -1.0
        self.lathe(
            "Titanium",
            (x, y, z),
            "z",
            [(-4 * k, radius * 4.4), (length * 0.10 * k, radius * 3.4), (length * 0.13 * k, radius * 1.7), (length * k, radius * 0.6)],
            12,
            0,
            False,
        )
        if self.fine:
            for t in (0.36, 0.62):
                self.box("Titanium", (x, y, z + k * t * length), (radius * 9, radius * 1.4, radius * 1.4))
            if lamp:
                self.box("Signal", (x, y, z + k * (length + 1.5)), (3, 3, 3))


def weather(paints, seed, coats, spots, period, windows="ffe8c4", glow=3.2):
    """Worn finishes for one large hull. Runs inside Blender.

    Coats maps a finish to its color and to the strength of soot, rust and chipping. Spots lists
    each exhaust as x, z and radius in metres. One light map spans the period, also in metres.
    """
    import bpy
    import numpy as np

    from .finishes import brushed, linear, rgb, texture

    size = 1024
    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(size) * size, np.fft.rfftfreq(size) * size, indexing="ij")

    def cloud(scale, power=1.6, stretch=1.0, upright=1.0):
        """Seamless noise, limited to features smaller than one tile over scale."""
        reach = np.hypot(fx * stretch, fy * upright)
        gain = np.where(reach < scale, 0, 1 / np.maximum(reach, 1) ** power)
        field = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(size, size))) * gain, s=(size, size))
        return ((field - field.mean()) / field.std())[:, :, None]

    def step(field, low, high):
        t = np.clip((field - low) / (high - low), 0, 1)
        return t * t * (3 - 2 * t)

    def blend(base, code, amount):
        return base * (1 - amount) + np.array(rgb(code)) * amount

    def panels(count):
        """Small service panels too fine to model: a tone for each and a dark joint between."""
        tone, joint = np.zeros((size, size, 1)), np.zeros((size, size, 1))
        stack = [(0, 0, size, size)]
        while len(stack) < count:
            stack.sort(key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
            a, b, c, d = stack.pop()
            t = rng.choice((0.34, 0.42, 0.5, 0.58, 0.66))
            if (c - a) * rng.uniform(0.75, 1.3) > d - b:
                m = int(a + (c - a) * t)
                stack += [(a, b, m, d), (m, b, c, d)]
            else:
                m = int(b + (d - b) * t)
                stack += [(a, b, c, m), (a, m, c, d)]
        for a, b, c, d in stack:
            tone[a:c, b:d] = rng.normal()
            joint[a : a + 2, b:d] = joint[a:c, b : b + 2] = 1
            if min(c - a, d - b) > 60 and rng.random() < 0.3:
                h, w = (c - a) // 5, (d - b) // 4
                for i in range(3):
                    top = a + h + i * max(9, h // 2)
                    joint[top : top + 4, b + w : b + 2 * w] = 0.8
        return tone, joint

    grit = brushed(size)
    mottle, drift = cloud(2, 1.5), cloud(3, 1.9)
    streak = cloud(4, 1.35, 7.0)
    fleck = cloud(26, 0.9)
    tone, joint = panels(90)
    soot = step(0.6 * drift + 0.6 * mottle + 0.4 * streak + 0.2 * tone, -0.1, 2.5)
    rust = step(cloud(4, 1.6) + 0.5 * streak + 0.35 * fleck, 0.8, 2.4)
    bright = step(cloud(20, 1.1) + 0.3 * grit, 1.6, 2.6)
    chips = step(0.8 * fleck + 0.5 * mottle + 0.4 * grit, 0.9, 2.0)

    def tree(name):
        nodes = paints[name].node_tree
        return nodes, nodes.nodes["Principled BSDF"]

    def feed(name, socket, label, values, color=True):
        """Give one input its own map and drop the stock image that it replaces."""
        graph, shader = tree(name)
        links = shader.inputs[socket].links
        if links:
            node = links[0].from_node
            while node.type != "TEX_IMAGE":
                node = node.inputs[0].links[0].from_node
            old = node.image
            label, old.name = old.name, old.name + " superseded"
            node.image = texture(label, values, color=color)
            bpy.data.images.remove(old)
        else:
            node = graph.nodes.new("ShaderNodeTexImage")
            node.image = texture(label, values, color=color)
        return node

    for name, (code, dirt, oxide, wear, metal, rough) in coats.items():
        base = np.array(rgb(code)) * (1 + 0.07 * mottle + 0.05 * streak + 0.045 * grit + 0.055 * tone)
        base = blend(base, "8d8a86", wear * chips)
        base = blend(blend(base, "231f1d", dirt * soot), "65432b", oxide * rust)
        base = blend(blend(base, "d6d5d0", 0.35 * bright), "17161a", 0.62 * joint)
        gloss = rough + 0.05 * grit + 0.03 * mottle + 0.02 * tone + 0.14 * soot + 0.14 * oxide * rust
        shine = metal - 0.2 * soot - 0.4 * oxide * rust + 0.3 * wear * chips + 0.1 * bright
        packed = np.concatenate([grit * 0 + 1, gloss - 0.1 * bright, shine], axis=2)[::2, ::2]
        graph, shader = tree(name)
        node = feed(name, "Base Color", name + " base", base)
        graph.links.new(node.outputs["Color"], shader.inputs["Base Color"])
        node = feed(name, "Roughness", name + " wear", packed, False)
        # The glTF exporter reads this splitter. It skips the older Separate RGB node.
        split = graph.nodes.new("ShaderNodeSeparateColor")
        graph.links.new(node.outputs["Color"], split.inputs[0])
        graph.links.new(split.outputs[1], shader.inputs["Roughness"])
        graph.links.new(split.outputs[2], shader.inputs["Metallic"])
        for old in [n for n in graph.nodes if n.type == "SEPRGB"]:
            graph.nodes.remove(old)

    for name, code, metallic, roughness in (
        ("Ink", "17181a", 0.9, 0.85),
        ("Glass", "10181d", 0.4, 0.07),
        ("Pearl", "d9d7d0", 0.2, 0.45),
    ):
        _, shader = tree(name)
        shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
    tree("Glass")[1].inputs["Alpha"].default_value = 0.62

    # Cabin light instead of the stock cyan, a little uneven from port to port.
    y, x = np.mgrid[:32, :32] / 32
    lamp = 0.86 + 0.14 * np.cos(tau * 4 * x) * np.cos(tau * 4 * y)
    feed("Drive", "Emission", "Drive phosphor", lamp[:, :, None] * np.array(rgb(windows)))
    tree("Drive")[1].inputs["Emission Strength"].default_value = glow

    # White-hot core, amber body and a red rim, wrapped round every exhaust axis.
    n = 512
    v, u = (np.mgrid[:n, :n] + 0.5) / n * period
    radius = np.full((n, n), 9.0)
    for x, z, r in spots:
        dx = (u - x + period / 2) % period - period / 2
        dz = (v - z + period / 2) % period - period / 2
        radius = np.minimum(radius, np.hypot(dx, dz) / r)
    stops = [rgb(code) for code in ("ffbe58", "ff8c1e", "ff640c", "de3c04", "a82602")]
    fire = np.stack([np.interp(radius, (0.1, 0.3, 0.5, 0.75, 1.0), c) for c in zip(*stops)], axis=2)
    feed("Signal", "Emission", "Signal phosphor", fire)
    tree("Signal")[1].inputs["Emission Strength"].default_value = 3.6

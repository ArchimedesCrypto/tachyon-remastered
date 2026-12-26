"""Shared shop practice for the Bora fighters: plated hulls, burners and weathering.

A recipe gives its stations in plan units measured by eye from reference screenshots: X is
the half-breadth, Y runs aft from the foremost point and Z is up. Deck scales them to the
layout units used by Sable, 1.104 cm each, so plates, bolts and louvres keep one real size
on every hull. All geometry, panel layouts and finishes are original.
"""

from math import cos, dist, sin, tau

from .parts import Kit
from .sable import UNIT, Board, Face, drape, flip, mix


def weather(paints, *, seed, steel, oxide, ochre, flame, wear=1.0):
    """Age the shared finishes for one hull. Runs inside Blender.

    Flame is the center of the hot spot and the radius of the nozzle around it, all in tile
    fractions matched by the recipe's TILING.
    """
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

    def tone(code):
        return np.array(rgb(code))

    def blend(under, over, amount):
        return under * (1 - amount) + over * amount

    def swap(name, socket, values, color=True):
        if name not in paints:
            return
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        node = shader.inputs[socket].links[0].from_node
        while node.type != "TEX_IMAGE":
            node = node.inputs[0].links[0].from_node
        label, old = node.image.name, node.image
        old.name = label + " superseded"
        node.image = texture(label, values, color=color)
        bpy.data.images.remove(old)

    def rewire(paint):
        """Split packed maps with the node the glTF exporter reads.

        It skips the older Separate RGB node of the shared finishes and writes a blank map.
        """
        tree = paint.node_tree
        for old in [n for n in tree.nodes if n.type == "SEPRGB"]:
            new = tree.nodes.new("ShaderNodeSeparateColor")
            new.location = old.location
            tree.links.new(old.inputs[0].links[0].from_socket, new.inputs[0])
            for a, b in zip(old.outputs, new.outputs):
                for target in [link.to_socket for link in a.links]:
                    tree.links.new(b, target)
            tree.nodes.remove(old)

    def pack(rough, metal):
        return np.concatenate([grit * 0 + 1, rough, metal], axis=2)

    for paint in paints.values():
        rewire(paint)
    grit = brushed(size)
    mottle, drift = cloud(2, 1.5), cloud(3, 1.9)
    streak = cloud(4, 1.35, 7.0)
    soot = step(0.6 * drift + 0.6 * mottle + 0.4 * streak, 0.1, 2.5)
    rust = step(cloud(4, 1.6) + 0.45 * streak, 1.0, 2.3)
    bright = step(cloud(20, 1.1) + 0.3 * grit, 1.7, 2.5)

    # Warm bare steel under oil smoke, brown oxide bloom and small rubbed edges.
    metal = tone(steel) * (1 + 0.1 * mottle + 0.07 * streak + 0.06 * grit)
    metal = blend(metal, tone("231e1a"), 0.52 * soot)
    metal = blend(metal, tone(oxide), 0.68 * rust)
    metal = blend(metal, tone("a59d90"), 0.45 * bright)
    swap("Titanium", "Base Color", metal)
    rough = 0.74 + 0.05 * grit + 0.03 * mottle + 0.13 * soot + 0.16 * rust - 0.12 * bright
    swap("Titanium", "Roughness", pack(rough, 0.88 - 0.16 * soot - 0.3 * rust + 0.1 * bright), False)

    # Smoke-blackened slate for the spine and shaded panels.
    slate = blend(metal, tone("2c2723"), 0.66) * (1 + 0.08 * mottle + 0.05 * streak)
    swap("Ceramic", "Base Color", slate)

    # Burnt replacement plates: heavy brown scale, black oil and a little fresh orange.
    burn = step(0.7 * drift + 0.5 * cloud(5, 1.5), 0.1, 1.9)
    fresh = step(cloud(6, 1.45) + 0.5 * streak, 0.9, 2.3)
    scale = tone(oxide) * (1 + 0.16 * mottle + 0.12 * streak + 0.1 * grit)
    scale = blend(scale, tone("21150f"), 0.62 * burn)
    scale = blend(scale, tone("8c5426"), 0.45 * fresh)
    scale = blend(scale, tone("8a7c6c"), 0.3 * bright)
    swap("Vermilion", "Base Color", scale)
    swap("Vermilion", "Roughness", pack(0.8 + 0.06 * grit + 0.08 * burn, 0.72 - 0.2 * burn), False)

    # Ochre stripes, rubbed through to primer and steel along the airflow.
    enamel, lustre = freight_paint(ochre)
    bare = wear * step(cloud(5, 1.4) + 0.6 * streak, 0.75, 1.7)
    grime = 0.55 * step(drift + 0.5 * streak, 0.1, 2.1)
    paint = blend(enamel, tone("33261a"), grime)
    paint = blend(paint, blend(metal, tone(oxide), 0.45), 0.85 * bare)
    swap("Ochre", "Base Color", paint)
    lustre[:, :, 1:2] = blend(lustre[:, :, 1:2] + 0.38, 0.72, bare)
    lustre[:, :, 2:3] += 0.3
    swap("Ochre", "Roughness", lustre, False)

    bronze = tone("7d5423") * (1 + 0.09 * mottle + 0.06 * grit) * (1 - 0.45 * soot)
    swap("Brass", "Base Color", bronze)
    for name, code, metallic, roughness in (
        ("Ink", "1a1715", 1.0, 0.95),
        ("Ceramic", "2c2723", 0.6, 0.72),
        ("Glass", "0d1317", 0.25, 0.09),
        ("Brass", "7d5423", 0.7, 0.47),
        ("Copper", "8e2f22", 0.2, 0.55),
    ):
        if name not in paints:
            continue
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        if not shader.inputs["Base Color"].is_linked:
            shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
    paints["Glass"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.7

    # White-hot core, amber body and a red rim.
    v, u = (np.mgrid[:128, :128] + 0.5) / 128
    radius = np.hypot((u - flame[0] + 0.5) % 1 - 0.5, (v - flame[1] + 0.5) % 1 - 0.5)
    stops = [rgb(code) for code in ("ffc868", "ff8c22", "f85a08", "c83203", "7a1601")]
    fire = np.stack(
        [np.interp(radius / flame[2], (0.08, 0.3, 0.56, 0.84, 1.1), c) for c in zip(*stops)], axis=2
    )
    swap("Signal", "Emission", fire)
    paints["Signal"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.8


RUST = "Vermilion"  # The shared red enamel, dressed here as burnt plate.


def level(y, *points):
    """One side of a level cross-section, listed from deck to keel."""
    return [(x, y, z) for x, z in points]


def sunk(ring, depth):
    """Draw a section toward its middle by a fixed distance."""
    middle = tuple(sum(p[i] for p in ring) / len(ring) for i in range(3))
    return [mix(p, middle, min(0.3, depth / max(dist(p, middle), 0.01))) for p in ring]


class Deck(Board):
    """Lay out a hull in plan units. Facet thicknesses stay in layout units, bevels in metres."""

    def __init__(self, fine, scale, station, datum, patina=0.1):
        super().__init__(fine)
        self.scale, self.station, self.datum, self.patina = scale, station, datum, patina

    def raw(self, finish, vertices, faces, bevel=0):
        y0, z0 = self.station * self.scale, self.datum * self.scale
        Kit.raw(
            self,
            finish,
            [(x * UNIT, (y - y0) * UNIT, (z - z0) * UNIT) for x, y, z in vertices],
            faces,
            bevel,
        )

    def coat(self, rng, finish):
        return RUST if finish == "Titanium" and rng.random() < self.patina else finish

    def tile(self, finish, face, box, low=-0.6, high=2.4, bevel=0.007, gap=0.0):
        # Neighbors on the far hull keep a hairline joint, so no two plates share a face.
        super().tile(finish, face, box, low, high, bevel, gap if self.fine else max(gap, 0.3))

    def up(self, points):
        return [tuple(c * self.scale for c in p) for p in points]

    def solid(self, finish, rings, bevel=0.012, loop=False, s=1):
        self.loft(finish, [self.up(flip(s, ring)) for ring in rings], bevel, loop)

    def facet(self, a, b, c, d, out, s=1):
        return Face(*self.up((a, b, c, d)), out, s)

    def bar(self, finish, a, b, width, height, bevel=0.008, s=1):
        a, b = self.up(flip(s, (a, b)))
        # Rounded edges are lost on anything thinner than about a hand.
        bevel = bevel if min(width, height) * self.scale > 5.6 else 0
        self.beam(finish, a, b, width * self.scale, height * self.scale, bevel)

    def pipe(self, finish, points, width, bevel=0.01, s=1):
        for a, b in zip(points, points[1:]):
            self.bar(finish, a, b, width, width, bevel, s)

    def block(self, finish, center, size, bevel=0.012, yaw=0):
        (center,), (size,) = self.up([center]), self.up([size])
        self.box(finish, center, size, bevel, yaw)

    def turn(self, finish, center, profile, axis="y", count=24, bevel=0.006, loop=False, squash=1):
        (center,) = self.up([center])
        self.lathe(finish, center, axis, self.up(profile), count, bevel, loop, squash)

    def disc(self, finish, center, radius, length, axis="y", count=20, bevel=0):
        d = length / 2
        self.turn(finish, center, [(-d, radius), (d, radius)], axis, count, bevel)

    def hoop(self, finish, center, outer, inner, length, axis="y", count=24, bevel=0):
        d = length / 2
        profile = [(-d, outer), (d, outer), (d, inner), (-d, inner)]
        self.turn(finish, center, profile, axis, count, bevel, True)

    def mantle(self, rings, key, paint=None, s=1, size=52, busy=0.35, centered=False, steps=6, bolts=True):
        """Armour a loft facet by facet over a dark core.

        A skin option of patina overrides the hull's share of burnt replacement plates.

        A paint table maps a facet, or a facet and span, to a finish, skin options or None for
        bare core. With centered, a ring lists one side from deck to keel, "deck" and "keel"
        name the facets across the centerline and both sides are plated alike.
        Returns the port facets, or those of the requested side, for further fittings.
        """
        paint = paint or {}
        full = [r + [(-x, y, z) for x, y, z in reversed(r)] for r in rings] if centered else rings
        # The core sits a little under the plates, clear of any twist in them.
        core = [sunk(ring, 4.5 / self.scale) for ring in full]
        core = drape(core, steps) if self.fine else core
        self.solid("Ink", core, 0, s=s)
        faces = {}
        n = len(rings[0])
        spans = [(i, i, (i + 1) % n) for i in range(n - 1 if centered else n)]
        for span, (r0, r1) in enumerate(zip(rings, rings[1:])):
            f0, f1 = full[span], full[span + 1]
            middle = [sum(p[i] for p in f0 + f1) / 2 / len(f0) for i in range(3)]
            quads = [(name, r0[i], r0[j], r1[j], r1[i]) for name, i, j in spans]
            if centered:
                for name, i in (("deck", 0), ("keel", -1)):
                    a, b = r0[i], r1[i]
                    if min(a[0], b[0]) > 0.05:
                        quads.append((name, (-a[0], *a[1:]), a, b, (-b[0], *b[1:])))
            for name, a, b, c, d in quads:
                out = [(a[i] + b[i] + c[i] + d[i]) / 4 - middle[i] for i in range(3)]
                spec = paint.get((name, span), paint.get(name, "Titanium"))
                sides = (1, -1) if centered and name not in ("deck", "keel") else (s,)
                for side in sides:
                    face = self.facet(a, b, c, d, out, side)
                    faces[(name, span, side) if len(sides) > 1 else (name, span)] = face
                    if spec is None:
                        continue
                    finish, options = (spec, {}) if isinstance(spec, str) else spec
                    options = {"size": size, "busy": busy, "bolts": bolts, **options}
                    usual, self.patina = self.patina, options.pop("patina", self.patina)
                    self.skin(face, f"{key} {name} {span}", finish=finish, **options)
                    self.patina = usual
        return faces

    def flash(self, face, corners, finish="Ochre", high=3.4, count=3):
        """Paint a tapering stripe in short lengths that follow a twisted facet."""
        a0, b0, b1, a1 = corners
        count = count if self.fine else 1
        for i in range(count):
            lo, hi = i / count, (i + 0.994) / count
            outline = [mix(a0, a1, lo), mix(b0, b1, lo), mix(b0, b1, hi), mix(a0, a1, hi)]
            self.patch(finish, face, outline, 1, high, 0.004)

    def grille(self, face, box, across, along, finish="Titanium", high=3.4):
        """A dark opening behind a woven guard."""
        self.tile("Ink", face, box, -0.2, high - 1.2, 0)
        if not self.fine:
            return
        u0, v0, u1, v1 = box
        a, b = 1.1 / face.lengths[0], 1.1 / face.lengths[1]
        for i in range(1, across):
            u = u0 + (u1 - u0) * i / across
            self.tile(finish, face, (u - a, v0, u + a, v1), 0.4, high, 0)
        for i in range(1, along):
            v = v0 + (v1 - v0) * i / along
            self.tile(finish, face, (u0, v - b, u1, v + b), 0.4, high - 0.4, 0)

    def frame(self, face, finish="Brass", wide=4.0, high=4.4, box=(0, 0, 1, 1)):
        """Raised edging round one facet."""
        a, b = wide / face.lengths[0], wide / face.lengths[1]
        u0, v0, u1, v1 = box
        for strip in (
            (u0, v0, u1, v0 + b),
            (u0, v1 - b, u1, v1),
            (u0, v0 + b, u0 + a, v1 - b),
            (u1 - a, v0 + b, u1, v1 - b),
        ):
            self.tile(finish, face, strip, 0, high, 0.007)

    def crew(self, y, z):
        """Seated pilot, instruments and harness. Y and Z place the center of the helmet."""
        (point,) = self.up([(0, y, z)])
        _, y, z = point
        self.box("Ink", (0, y + 17, z - 9), (23, 10, 34), 0.03)
        self.lathe(
            "Pearl", (0, y, z), "z", [(-8, 4.5), (-4, 7.4), (1, 8.2), (5, 6.8), (8, 3)], 20, 0, False
        )
        if not self.fine:
            return
        self.box("Ink", (0, y - 6, z - 0.5), (11.5, 6, 5.4), 0.025)
        self.box("Ochre", (0, y + 4, z - 13), (22, 11, 11), 0.03)
        for i in range(3):
            self.box("Drive", ((i - 1) * 9, y - 36, z - 13), (4, 1.4, 1.6))

    def burner(self, center, r, depth=1.0, cuffs=2, count=36):
        """A thruster bell. The reference point is the center of the exit plane."""
        x, y, z = center
        k = depth * r

        def bell(finish, profile, bevel=0.006, loop=True):
            self.turn(finish, center, [(a * k, b * r) for a, b in profile], "y", count, bevel, loop)

        bell("Titanium", [(-0.9, 0.86), (-0.45, 1.0), (0, 0.97), (0, 0.85), (-0.5, 0.72), (-0.9, 0.66)])
        for i in range(cuffs if self.fine else 0):
            self.hoop("Brass", (x, y - (0.2 + 0.26 * i) * k, z), 1.05 * r, 0.9 * r, 0.1 * k, count=count)
        bell("Signal", [(-0.88, 0.76), (-0.07, 0.855), (-0.07, 0.8), (-0.6, 0.62), (-0.88, 0.6)], 0)
        self.disc("Signal", (x, y - 0.72 * k, z), 0.68 * r, 0.2 * k, count=count)
        for i in range(16 if self.fine else 0):
            a = tau * i / 16

            def polar(d, radius, a=a):
                return x + cos(a) * r * radius, y + d * k, z + sin(a) * r * radius

            self.bar("Ink", polar(-0.75, 0.84), polar(-0.3, 1.0), 0.1 * r, 0.09 * r, 0)

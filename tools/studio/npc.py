"""Small-craft construction in metres. All skins, seams and fittings are closed solids."""

from math import cos, sin, tau
from random import Random

from .capital import dress_hull, lamp, mix
from .galspan import Surface, Yard, grid
from .parts import offset, scaled

STEEL, ALLOY, BLACK = "Titanium", "Ceramic", "Ink"
PAINT, GOLD, RED = "Lagoon", "Ochre", "Vermilion"


def patina(paints, seed, engine, steel, alloy, paint, trim, *, plume=None, lens="ffb15e"):
    """Recolour the worn enamel by luminance, retaining bright exposed chips."""
    import bpy
    import numpy as np

    from .finishes import rgb, texture

    x, z, radius, pitch, squash = engine
    dress_hull(
        paints,
        seed,
        x,
        z,
        radius,
        pitch,
        squash,
        bora=False,
        tint={STEEL: steel, ALLOY: alloy},
        plume=plume,
    )
    lamp(paints["Drive"], lens, 3.5)
    for name, code in ((PAINT, paint), (RED if RED in paints else GOLD, trim)):
        node = paints[name].node_tree.nodes["Principled BSDF"].inputs["Base Color"].links[0].from_node
        old = node.image
        pixels = np.empty(len(old.pixels), np.float32)
        old.pixels.foreach_get(pixels)
        base = pixels.reshape(*reversed(old.size), 4)[:, :, :3]
        wear = np.clip((0.36 - np.ptp(base, axis=2, keepdims=True)) * 3.5, 0, 1)
        brightness = base.mean(axis=2, keepdims=True)
        coat = np.array(rgb(code)) * brightness / brightness.mean()
        node.image = texture(name + " chipped enamel", coat * (1 - wear) + base * wear)
        bpy.data.images.remove(old)


def region(u, v):
    return u, v


class Slipway(Yard):
    """One editable mesh per finish. Chamfers are modelled in the plate sections."""

    def __init__(self, fine, seed, pitch):
        super().__init__(fine)
        self.rng = Random(seed)
        self.pitch = pitch

    def bolt(self, surface, u, v, lift):
        p, a, b, n = surface.frame(u, v)
        r = self.pitch * 0.018
        base = offset(p, scaled(n, lift - 0.002))
        foot = [offset(base, scaled(d, k * r)) for d, k in ((a, 1), (b, 1), (a, -1), (b, -1))]
        self.raw(
            BLACK,
            foot + [offset(base, scaled(n, r * 0.7))],
            [(3, 2, 1, 0), *((i, (i + 1) % 4, 4) for i in range(4))],
        )

    def skin_quad(self, finish, a, b, c, d, hint, pitch):
        """Follow a ruled facet from a-b to c-d, with a gutter between courses."""
        surface = Surface(lambda u, v: mix(mix(a, b, u), mix(c, d, u), v), hint)
        if self.fine:
            self.plating(
                finish,
                surface,
                region,
                self.rng.getrandbits(32),
                size=pitch,
                grain=pitch * 1.5,
                busy=0.29,
            )
        return surface

    def armour(self, rings, colors, pitch=None):
        """Skin a convex section loft, allowing a different livery on each span."""
        self.loft(BLACK if self.fine else STEEL, rings)
        surfaces = {}
        for j, (start, end) in enumerate(zip(rings, rings[1:])):
            center = tuple(sum(axis) / len(start) for axis in zip(*start))
            for i, a in enumerate(start):
                k = (i + 1) % len(start)
                color = colors.get((j, i), colors.get(i, STEEL))
                if color is None:
                    continue
                hint = tuple(x - y for x, y in zip(mix(a, start[k], 0.5), center))
                face = self.skin_quad(color, a, start[k], end[i], end[k], hint, pitch or self.pitch)
                surfaces[j, i] = face
                if not self.fine and color != STEEL:
                    self.sheet(color, face, grid(region, 1, 1), 0.024)
        return surfaces

    def fuselage(self, rows, colors, cut=0.26, pitch=None):
        """Station, half beam, keel, roof and optional lateral offset."""
        rings = []
        for y, w, lo, hi, *shift in rows:
            x = shift[0] if shift else 0
            h, r = w * (1 - cut), (hi - lo) * cut
            rings.append(
                [
                    (x + u, y, z)
                    for u, z in (
                        (-h, hi),
                        (h, hi),
                        (w, hi - r),
                        (w, lo + r),
                        (h, lo),
                        (-h, lo),
                        (-w, lo + r),
                        (-w, hi - r),
                    )
                ]
            )
        return self.armour(rings, colors, pitch)

    def foil(self, s, rows, colors, vertical=False):
        """Span stations give leading and trailing edges, centre line and half thickness."""
        rings = []
        for span, lead, trail, center, t in rows:
            chord = trail - lead
            rings.append(
                [
                    (s * (center + h), lead + v * chord, span)
                    if vertical
                    else (s * span, lead + v * chord, center + h)
                    for v, h in (
                        (0, 0),
                        (0.19, t),
                        (0.79, 0.65 * t),
                        (1, 0),
                        (0.7, -t * 0.6),
                        (0.16, -t * 0.78),
                    )
                ]
            )
        return self.armour(rings, colors)

    def flash(self, face, finish, uv, height=0.052):
        a, b, c, d = uv
        self.sheet(
            finish,
            face,
            grid(
                lambda u, v: mix(mix(a, b, u), mix(d, c, u), v),
                2 if self.fine else 1,
                4 if self.fine else 1,
            ),
            height,
            depth=0.043,
            edge=0.005,
        )

    def grille(self, face, bounds, n):
        u, v, U, V = bounds
        self.sheet(BLACK, face, grid(region, 1, 1, bounds), 0.048)
        if self.fine:
            for i in range(n):
                y = v + (V - v) * (i + 0.2) / n
                self.sheet(
                    ALLOY,
                    face,
                    grid(region, 1, 1, (u, y, U, y + 0.38 * (V - v) / n)),
                    0.075,
                    edge=0.009,
                )

    def optics(self, x, y, z, r, direction):
        """Paired approach cameras with a metal rim, smoked lens and adjacent running light."""
        for s in (-1, 1):

            def at(d, dx=0):
                return s * (x + dx * r), y + direction * d * r, z

            self.drum(BLACK, at(0), r * 1.32, r * 1.8, "y", count=16)
            self.ring("Pearl", at(0.9), r * 1.1, r * 0.86, r * 0.32, "y", count=16)
            self.drum("Signal", at(0.95), r * 0.82, r * 0.1, "y", count=16)
            self.drum("Glass", at(1.06), r * 0.88, r * 0.12, "y", count=16)
            self.box("Drive", at(0.94, 1.35), (r * 0.75, r * 0.22, r * 0.45))

    def engines(self, layout, y, triple=False):
        x, z, r, _, squash = layout
        for s in (-1, 0, 1) if triple else (-1, 1):
            center = (s * x, y, z)
            self.lathe(
                STEEL,
                center,
                "y",
                [
                    (d * r, w * r)
                    for d, w in (
                        (-1.6, 1.12),
                        (-0.68, 1.34),
                        (-0.12, 1.2),
                        (0, 1.14),
                        (0, 1),
                        (-1, 0.91),
                    )
                ],
                36,
                squash=squash,
            )
            self.drum("Signal", (s * x, y - 0.29 * r, z), r, 0.17 * r, "y", count=48, squash=squash)
            if self.fine:
                for i in range(6):
                    self.ring(
                        BLACK if i % 2 else ALLOY,
                        (s * x, y - r * (0.16 + 0.15 * i), z),
                        (1.26 + 0.03 * min(i, 4)) * r,
                        r * 1.1,
                        0.09 * r,
                        "y",
                        count=36,
                        squash=squash,
                    )
                for i in range(18):
                    a = tau * i / 18

                    def point(d, w):
                        return s * x + w * r * cos(a), y - d * r, z + w * r * squash * sin(a)

                    self.beam(STEEL, point(0.08, 1.17), point(0.94, 1.34), r * 0.1, r * 0.09)
                self.ring(
                    BLACK,
                    (s * x, y - 0.14 * r, z),
                    0.86 * r,
                    0.83 * r,
                    0.08 * r,
                    "y",
                    count=48,
                    squash=squash,
                )

    def cockpit(self, rows, trim):
        self.shell("Glass", rows, chamfer=0.4)
        for s in (-1, 1):
            for a, b in zip(rows, rows[1:]):
                for f, mat in ((0.6, STEEL), (1, trim)):

                    def point(row):
                        y, w, lo, hi = row
                        return s * w * f, y, hi - (f - 0.6) * (hi - lo)

                    self.beam(mat, point(a), point(b), 0.052, 0.055)
        for y, w, lo, hi in rows[1:-1]:
            self.beam(BLACK, (-w * 0.62, y, hi), (w * 0.62, y, hi), 0.052, 0.05)
        if self.fine:
            y, w, lo, hi = rows[-2]
            self.box(BLACK, (0, y, hi - 0.34), (w, 0.35, 0.55))
            for i in range(-3, 4):
                self.box("Drive", (i * 0.083, y - 0.19, hi - 0.24), (0.041, 0.03, 0.022))

    def cannon_pod(self, x, y, z, r, length, trim):
        """Armoured breech and a stepped barrel with a recessed bore. Y marks the muzzle."""

        def at(d):
            return x, y + d * length, z

        self.drum(BLACK, at(0.7), r, length * 0.6, "y")
        self.drum(STEEL, at(0.31), r * 0.51, length * 0.53, "y")
        self.ring(ALLOY, at(0.09), r * 0.67, r * 0.4, length * 0.18, "y")
        self.drum(BLACK, at(0.04), r * 0.45, length * 0.026, "y")
        self.ring(trim, at(0.48), r * 1.04, r * 0.9, length * 0.07, "y")
        if self.fine:
            for i in range(12):
                self.ring(
                    ALLOY, at(0.19 + i * 0.017), r * 0.62, r * 0.49, 0.009 * length, "y", count=20
                )
            for i in range(6):
                self.ring(STEEL, at(0.56 + i * 0.072), r * 1.05, r * 0.95, 0.046 * length, "y")

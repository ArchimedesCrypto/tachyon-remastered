"""Sable 18. A like-for-like modern rebuild of the Mako, authored from scratch.

The silhouette follows proportions measured by eye from reference screenshots:
a shark-nosed hull over a slung chin gun, shoulder cowlings, two intake
nacelles, a hollow anhedral wing duct on each side, a ventral keel and a
hazard-striped beaver tail above three thrusters. All meshes, panel layouts and
finishes are original. Nothing is read from an installed game.

Stations are given in layout units, 1.104 cm each. X is the half-breadth, Y runs
aft from the muzzle datum and Z is up. Board converts them to studio metres, where
negative Y is forward, the gun tip lies at -6.92 and the thruster rims at 6.32.
"""

from math import cos, dist, sin, tau
from random import Random

from .parts import Kit

UNIT = 0.01104
AFT = 1270.0  # Layout station of the thruster rims, placed at Y = 6.32.
AXIS = 75.0  # Layout height of the thrust line, placed at Z = 0.11.

# Tiles per metre. The weathered hull map carries stains up to a metre across. One flame
# tile spans the pitch between thrusters, so its hot spot lands on every nozzle axis.
PITCH = 57.0
BURN = 80.0
TILING = {"Titanium": 0.4, "Brass": 0.54, "Signal": 1 / (PITCH * UNIT)}


def dress(paints):
    """Age the shared finishes for this hull only. Runs inside Blender."""
    import bpy
    import numpy as np

    from .finishes import brushed, freight_paint, linear, rgb, texture

    size = 1024
    rng = np.random.default_rng(18031)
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

    def swap(name, socket, values, color=True):
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        node = shader.inputs[socket].links[0].from_node
        while node.type != "TEX_IMAGE":
            node = node.inputs[0].links[0].from_node
        label, old = node.image.name, node.image
        old.name = label + " superseded"
        node.image = texture(label, values, color=color)
        bpy.data.images.remove(old)

    grit = brushed(size)
    mottle, drift = cloud(2, 1.5), cloud(3, 1.9)
    streak = cloud(4, 1.35, 7.0)
    soot = step(0.6 * drift + 0.6 * mottle + 0.4 * streak, 0.3, 2.9)
    rust = step(cloud(4, 1.7) + 0.45 * streak, 1.35, 2.5)
    bright = step(cloud(20, 1.1) + 0.3 * grit, 1.9, 2.6)

    # Warm bare steel under smoke, brown oxide bloom and small rubbed edges.
    steel = np.array(rgb("978a78")) * (1 + 0.085 * mottle + 0.05 * streak + 0.05 * grit)
    steel = steel * (1 - 0.4 * soot) + np.array(rgb("2b2520")) * 0.4 * soot
    steel = steel * (1 - 0.6 * rust) + np.array(rgb("7a4d28")) * 0.6 * rust
    steel = steel * (1 - 0.55 * bright) + np.array(rgb("b9b2a6")) * 0.55 * bright
    swap("Titanium", "Base Color", steel)
    rough = 0.47 + 0.05 * grit + 0.03 * mottle + 0.13 * soot + 0.16 * rust - 0.12 * bright
    metal = 0.70 - 0.22 * soot - 0.42 * rust + 0.15 * bright
    swap("Titanium", "Roughness", np.concatenate([grit * 0 + 1, rough, metal], axis=2), False)

    ochre, _ = freight_paint("d0901c")
    grime = 0.4 * step(drift + 0.5 * streak, 0.4, 2.2)
    swap("Ochre", "Base Color", ochre * (1 - grime) + np.array(rgb("3a2a16")) * grime)

    bronze = np.array(rgb("77501f")) * (1 + 0.07 * mottle + 0.05 * grit) * (1 - 0.4 * soot)
    swap("Brass", "Base Color", bronze)
    for name, code, metallic, roughness in (
        ("Ink", "1b1816", 1.0, 1.0),
        ("Glass", "26343a", 0.25, 0.07),
        ("Brass", "77501f", 0.7, 0.47),
    ):
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        if not shader.inputs["Base Color"].is_linked:
            shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
    paints["Glass"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.38

    # White-hot core, amber body and a red rim, centered on each thruster by TILING.
    v, u = (np.mgrid[:128, :128] + 0.5) / 128
    axis = ((BURN - AXIS) * UNIT + 0.11) * TILING["Signal"]
    radius = np.hypot((u + 0.5) % 1 - 0.5, (v - axis + 0.5) % 1 - 0.5)
    stops = [rgb(code) for code in ("ffe9a8", "ffc050", "ff8418", "f04c08", "a82404")]
    fire = np.stack([np.interp(radius, (0.04, 0.12, 0.24, 0.37, 0.48), c) for c in zip(*stops)], axis=2)
    swap("Signal", "Emission", fire)
    paints["Signal"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4.2


def unit(v):
    size = sum(c * c for c in v) ** 0.5
    return tuple(c / size for c in v)


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def minus(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def flip(s, points):
    return [(s * x, y, z) for x, y, z in points]


def shift(points, y):
    return [(a, b + y, c) for a, b, c in points]


def drape(rings, steps=3):
    """Subdivide a loft along its length, so its skin follows twisted facets closely."""
    result = [rings[0]]
    for a, b in zip(rings, rings[1:]):
        result += [[mix(p, q, i / steps) for p, q in zip(a, b)] for i in range(1, steps + 1)]
    return result


def both(half):
    """Close a cross-section given from deck to keel by reflecting it."""
    return [(x, y, z) for x, y, z in half] + [(-x, y, z) for x, y, z in reversed(half)]


def inset(ring, amount):
    """Offset a convex, nearly planar 3D outline toward its interior."""
    middle = tuple(sum(p[i] for p in ring) / len(ring) for i in range(3))
    normal = (0.0, 0.0, 0.0)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        normal = tuple(u + v for u, v in zip(normal, cross(minus(a, middle), minus(b, middle))))
    normal = unit(normal)
    e = unit(minus(ring[1], ring[0]))
    f = cross(normal, e)

    def flat(p):
        d = minus(p, middle)
        return tuple(sum(a * b for a, b in zip(d, axis)) for axis in (e, f, normal))

    points = [flat(p) for p in ring]
    lines = []
    for a, b in zip(points, points[1:] + points[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        size = (dx * dx + dy * dy) ** 0.5
        lines.append((-dy / size, dx / size, (-dy * a[0] + dx * a[1]) / size + amount))
    result = []
    for i, p in enumerate(points):
        a, b, c = lines[i - 1]
        u, v, w = lines[i]
        det = a * v - b * u
        x, y = (c * v - b * w) / det, (a * w - c * u) / det
        result.append(tuple(middle[j] + e[j] * x + f[j] * y + normal[j] * p[2] for j in range(3)))
    return result


class Face:
    """A four-cornered hull facet with surface coordinates and an outward side."""

    def __init__(self, a, b, c, d, out, s=1):
        self.corners = flip(s, (a, b, c, d))
        out = (out[0] * s, out[1], out[2])
        a, b, c, d = self.corners
        n = unit(cross(minus(c, a), minus(d, b)))
        self.normal = n if sum(x * y for x, y in zip(n, out)) > 0 else tuple(-x for x in n)
        self.lengths = (dist(a, b) + dist(d, c)) / 2, (dist(a, d) + dist(b, c)) / 2

    def at(self, u, v, h=0.0):
        a, b, c, d = self.corners
        p = mix(mix(a, b, u), mix(d, c, u), v)
        return tuple(x + n * h for x, n in zip(p, self.normal))


def cells(rng, box, lengths, size):
    """Split a rectangle into irregular service panels no longer than about size."""
    u0, v0, u1, v1 = box
    a, b = (u1 - u0) * lengths[0], (v1 - v0) * lengths[1]
    if max(a, b) <= size * rng.uniform(0.85, 1.35):
        return [box]
    t = rng.choice((0.36, 0.42, 0.5, 0.58, 0.64))
    if a > b:
        m = u0 + (u1 - u0) * t
        parts = [(u0, v0, m, v1), (m, v0, u1, v1)]
    else:
        m = v0 + (v1 - v0) * t
        parts = [(u0, v0, u1, m), (u0, m, u1, v1)]
    return [cell for part in parts for cell in cells(rng, part, lengths, size)]


class Board(Kit):
    """Work in layout units. Bevel radii stay in metres."""

    def raw(self, finish, vertices, faces, bevel=0):
        placed = [
            (x * UNIT, (y - AFT) * UNIT + 6.32, (z - AXIS) * UNIT + 0.11) for x, y, z in vertices
        ]
        super().raw(finish, placed, faces, bevel)

    def patch(self, finish, face, outline, low=-0.6, high=2.4, bevel=0.007):
        """A closed plate over a surface polygon with one machined chamfer round its top."""
        base, top = ([face.at(u, v, h) for u, v in outline] for h in (low, high))
        if not (self.fine and bevel):
            self.loft(finish, [base, top])
            return
        shortest = min(dist(a, b) for a, b in zip(top, top[1:] + top[:1]))
        cut = min(bevel / UNIT, 0.24 * shortest)
        waist = [face.at(u, v, high - cut) for u, v in outline]
        self.loft(finish, [base, waist, inset(top, cut)])

    def tile(self, finish, face, box, low=-0.6, high=2.4, bevel=0.007, gap=0.0):
        u0, v0, u1, v1 = box
        a, b = gap / 2 / face.lengths[0], gap / 2 / face.lengths[1]
        self.patch(
            finish,
            face,
            [(u0 + a, v0 + b), (u1 - a, v0 + b), (u1 - a, v1 - b), (u0 + a, v1 - b)],
            low,
            high,
            bevel,
        )

    def stud(self, finish, face, u, v, radius=0.85, high=3.1, low=1.0):
        a, b = radius / face.lengths[0], radius / face.lengths[1]
        self.patch(
            finish,
            face,
            [(u + a * cos(tau * i / 4), v + b * sin(tau * i / 4)) for i in range(4)],
            low,
            high,
            0,
        )

    def louvre(self, face, box, count, finish="Titanium", upright=True, fill=0.52, high=3.6):
        """A dark recess bridged by separate blades, set along V when upright."""
        self.tile("Ink", face, box, -0.4, high - 1.0, 0)
        u0, v0, u1, v1 = box
        for i in range(count if self.fine else 0):
            t0, t1 = (i + 0.5 - fill / 2) / count, (i + 0.5 + fill / 2) / count
            a, b, c, d = (t0, 0.05, t1, 0.95) if upright else (0.05, t0, 0.95, t1)
            blade = (u0 + (u1 - u0) * a, v0 + (v1 - v0) * b, u0 + (u1 - u0) * c, v0 + (v1 - v0) * d)
            self.tile(finish, face, blade, 0.6, high, 0.005)

    def coat(self, rng, finish):
        """Finish for one service panel. A sister ship can scatter replacement plates here."""
        return finish

    def skin(
        self, face, key, size=52, box=(0, 0, 1, 1), finish="Titanium", high=2.4, busy=0.5, bolts=True
    ):
        """Armour one facet. The dark frame underneath shows through the panel joints."""
        if not self.fine:
            self.tile(finish, face, box, -0.6, high, 0)
            return
        rng = Random(key)
        for cell in cells(rng, box, face.lengths, size * 1.2):
            top = high + rng.choice((-0.5, 0.0, 0.0, 0.45))
            self.tile(self.coat(rng, finish), face, cell, -0.6, top, 0.008, 1.0)
            u0, v0, u1, v1 = cell
            a, b = (u1 - u0) * face.lengths[0], (v1 - v0) * face.lengths[1]
            if min(a, b) < 16 or not bolts:
                continue
            du, dv = 4.2 / face.lengths[0], 4.2 / face.lengths[1]
            for u in (u0 + du, u1 - du):
                for v in (v0 + dv, v1 - dv):
                    self.stud("Ink", face, u, v, 0.8, top + 0.35)
            if min(a, b) >= 20 and rng.random() <= busy:
                self.fitting(rng, face, cell, finish, top)

    def fitting(self, rng, face, cell, finish, top):
        """A bolted hatch, a small grille, a pair of slots or a bare repair plate."""
        u0, v0, u1, v1 = cell
        w, h = rng.uniform(0.3, 0.46), rng.uniform(0.26, 0.42)
        cu, cv = rng.uniform(0.4, 0.6), rng.uniform(0.4, 0.6)

        def spot(x0, y0, x1, y1):
            return (
                u0 + (u1 - u0) * (cu + w * (x0 - 0.5)),
                v0 + (v1 - v0) * (cv + h * (y0 - 0.5)),
                u0 + (u1 - u0) * (cu + w * (x1 - 0.5)),
                v0 + (v1 - v0) * (cv + h * (y1 - 0.5)),
            )

        kind = rng.randrange(4)
        if kind == 0:
            self.tile("Ink", face, spot(0, 0, 1, 1), 1, top + 0.18, 0)
            self.tile(finish, face, spot(0.06, 0.08, 0.94, 0.92), 1, top + 0.75, 0.006)
        elif kind == 1:
            self.tile("Ink", face, spot(0, 0, 1, 1), 1, top + 0.25, 0)
            for i in range(5):
                self.tile(finish, face, spot(0.08, 0.1 + 0.17 * i, 0.92, 0.2 + 0.17 * i), 1, top + 0.8, 0)
        elif kind == 2:
            self.tile("Ink", face, spot(0.1, 0.3, 0.9, 0.44), 1, top + 0.3, 0)
            self.tile("Ink", face, spot(0.1, 0.56, 0.9, 0.7), 1, top + 0.3, 0)
        else:
            self.tile("Brass", face, spot(0.2, 0.2, 0.8, 0.8), 1, top + 0.3, 0.004)

    def bezel(self, finish, ring, wide, back, front, bevel=0.01):
        """A picture-frame collar, extruded along Y. Returns its opening."""
        hole = inset(ring, wide)
        self.loft(
            finish,
            [shift(ring, back), shift(ring, front), shift(hole, front), shift(hole, back)],
            bevel,
            True,
        )
        return hole


# --- Hull -------------------------------------------------------------------------------------

LIP, BROW = (63, 181, 30), (58, 218, 81)
DECK, SILL = (80, 425, 76), (88, 425, 8)


def forebody(k):
    k.group = "01 shark nose"
    k.loft(
        "Ink",
        [
            both([BROW, LIP]),
            both([DECK, SILL]),
            both([(74, 479, 85), (92, 500, 2)]),
            both([(66, 615, 110), (94, 640, -4)]),
        ],
        0.02,
    )
    # The chin undercuts the brow and narrows to a knife edge.
    k.loft(
        "Ink",
        [
            both([(50, 191, 29), (5, 231, -63)]),
            both([(84, 425, 9), (13, 440, -94)]),
            both([(88, 505, 6), (14, 505, -102)]),
            both([(92, 600, 4), (22, 598, -76)]),
            both([(92, 740, 0), (46, 740, -56)]),
            both([(92, 900, 20), (44, 900, -30)]),
            both([(88, 1075, 72), (38, 1150, 34)]),
        ],
        0.02,
    )
    front = Face((-63, 181, 30), LIP, BROW, (-58, 218, 81), (0, -1, 0.4))
    k.skin(front, "brow", 46, busy=0)
    if k.fine:
        # One painted corner and three tow points, as on the original.
        k.tile("Ochre", front, (0.86, 0.04, 0.985, 0.44), 1, 3.1, 0.004)
        for u in (0.09, 0.28, 0.72):
            k.stud("Ink", front, u, 0.72, 1.6, 3.4)
    k.tile("Ink", front, (0.476, 0.05, 0.524, 0.2), 1, 3.1, 0.004)
    k.tile("Drive", front, (0.487, 0.085, 0.513, 0.165), 1, 3.7, 0)

    k.group = "02 chin intake"
    # Raked slats run from the lip to the knife edge between two pale cheeks.
    maw = [(-50, 190, 27), (50, 190, 27), (5, 231, -65), (-5, 231, -65)]
    k.loft("Ink", [shift(maw, -1), [(x * 0.9, y + 14, z) for x, y, z in maw]], 0.01)
    for i in range(-4, 5) if k.fine else ():
        reach = 1 - abs(i) / 5.6
        k.beam(
            "Titanium",
            (i * 9.7, 189.5, 25),
            (i * (9.7 - 8.95 * reach), 189.5 + 41 * reach, 25 - 90 * reach),
            2.3,
            4.6,
            0.006,
        )
    for s in (-1, 1):
        k.beam("Titanium", (s * 51, 190, 27), (s * 4.5, 232, -66), 5, 7, 0.012)
        side = Face(BROW, DECK, SILL, LIP, (1, 0, 0.1), s)
        k.skin(side, "flank", 48)
        if k.fine:
            k.louvre(side, (0.60, 0.3, 0.8, 0.66), 6, high=5)
            k.tile("Ochre", side, (0.015, 0.62, 0.075, 0.95), 1, 3.0, 0.005)
        for name, size, out, corners in (
            ("jaw", 58, -0.5, ((58, 200, 26), (84, 425, 7), (13, 440, -94), (6, 240, -64))),
            ("jaw aft", 60, -0.5, ((84, 425, 7), (88, 505, 4), (14, 505, -102), (13, 440, -94))),
            ("gut", 60, -0.5, ((88, 505, 4), (92, 600, 2), (22, 598, -76), (14, 505, -102))),
            ("gut mid", 60, -0.6, ((92, 600, 2), (92, 740, -2), (46, 740, -56), (22, 598, -76))),
            ("gut aft", 60, -0.6, ((92, 740, -2), (92, 900, 18), (44, 900, -30), (46, 740, -56))),
            ("stern", 60, -0.6, ((92, 900, 18), (88, 1075, 70), (38, 1150, 34), (44, 900, -30))),
        ):
            k.skin(Face(*corners, (1, 0, out), s), name, size, bolts=name[:3] == "jaw")
        # Deck either side of the cockpit.
        deck = Face((40, 219, 82), (57, 219, 81.5), (78, 425, 76.5), (50, 425, 80), (0, 0, 1), s)
        k.skin(deck, "deck", 66, busy=0.2)
        if k.fine:
            k.tile("Ochre", deck, (0.5, 0.79, 0.94, 0.94), 1, 2.95, 0.004)
        deck = Face((50, 425, 80), (78, 425, 76.5), (66, 478, 86), (40, 478, 87), (0, 0, 1), s)
        k.skin(deck, "deck aft", 60, busy=0)
    for y0, z0, x0, y1, z1, x1 in (
        (233, -63.5, 5, 440, -94, 13),
        (440, -94, 13, 505, -102, 14),
        (505, -102, 14, 598, -76, 22),
        (598, -76, 22, 740, -56, 46),
        (740, -56, 46, 900, -30, 44),
        (900, -30, 44, 1150, 34, 38),
    ):
        belly = Face((-x0, y0, z0), (x0, y0, z0), (x1, y1, z1), (-x1, y1, z1), (0, 0, -1))
        k.skin(belly, f"belly {y0}", 58, bolts=False)


def canopy(k):
    k.group = "03 cockpit"
    # Tub, instrument coaming, seat and pilot. The panes are separate, single sheets.
    k.loft(
        "Ink",
        [
            both([(37, 221, 86), (38, 221, 76)]),
            both([(48, 345, 86), (49, 345, 76)]),
            both([(46, 432, 88), (48, 432, 76)]),
            both([(37, 476, 88), (39, 476, 78)]),
        ],
        0.012,
    )
    k.loft(
        "Ink", [both([(24, 256, 101), (30, 256, 84)]), both([(26, 281, 104), (32, 285, 84)])], 0.012
    )
    k.box("Ink", (0, 352, 100), (25, 13, 34), 0.03)
    k.lathe(
        "Pearl", (0, 333, 104), "z", [(-8, 4.5), (-4, 7.4), (1, 8.2), (5, 6.8), (8, 3)], 20, 0, False
    )
    if k.fine:
        k.box("Ink", (0, 327, 103.5), (11.5, 6, 5.4), 0.025)
        k.box("Ochre", (0, 338, 91), (22, 11, 11), 0.03)
        k.box("Titanium", (0, 347, 113), (17, 4, 8), 0.012)
        for i in range(5):
            k.box("Drive" if i % 2 else "Signal", ((i - 2) * 8.4, 281.6, 100), (5.4, 1.4, 3))
        for s in (-1, 1):
            k.box("Titanium", (s * 17, 322, 92), (4, 28, 5), 0.012)
    low = [(0, 220, 88), (36, 224, 86), (46, 345, 86)]
    top = [(0, 263, 118), (12, 258, 121), (30, 371, 121)]
    for s in (-1, 1):
        # Two broad windscreen facets meet on the centerline, as on the original.
        for a, b, out in ((0, 1, (0.1, -1, 0.6)), (1, 2, (1, -0.3, 0.5))):
            pane = Face(low[a], low[b], top[b], top[a], out, s)
            k.tile("Glass", pane, (0, 0, 1, 1), -0.8, 0.5, 0)
        for a, b, w in (
            (low[0], low[1], 3.6),
            (low[1], low[2], 3.6),
            (low[2], top[2], 4.6),
            (top[1], top[2], 3.4),
            (low[1], top[1], 2.4),
            (top[0], top[1], 3.4),
        ):
            k.beam("Titanium", *flip(s, (a, b)), w, 3.4, 0.008)
        # Rear fairing, shared with the pressure door.
        cheek = Face((46, 345, 86), (47, 432, 87), (28, 433, 124), (30, 371, 121), (1, 0, 0.5), s)
        k.skin(cheek, "cheek", 60, busy=0)
        cheek = Face((47, 432, 87), (37, 476, 88), (27, 438, 123), (28, 433, 124), (1, 0.6, 0.5), s)
        k.tile("Titanium", cheek, (0, 0, 1, 1), -1, 2, 0.008)
        # Overhead windows.
        roof = Face((0, 268, 119), (13, 268, 121.5), (28, 367, 122), (0, 367, 124), (0, 0, 1), s)
        k.tile("Glass", roof, (0.04, 0.05, 0.94, 0.95), -0.6, 0.9, 0)
        k.beam("Titanium", (s * 13, 262, 121.5), (s * 29, 368, 122), 3.8, 3.2, 0.008)
    k.beam("Titanium", (0, 220, 88), (0, 263, 119), 2.6, 3.4, 0.008)
    k.beam("Titanium", (0, 265, 120), (0, 368, 124.5), 2.6, 3.0, 0.008)
    k.beam("Titanium", (-13, 266, 120.5), (13, 266, 120.5), 4.6, 3.2, 0.008)
    k.beam("Titanium", (-29, 369, 123), (29, 369, 123), 5.4, 3.6, 0.01)
    k.loft(
        "Ink",
        [
            both([(29, 370, 121), (43, 371, 86)]),
            both([(27, 431, 123), (44, 431, 86)]),
            both([(24, 437, 121), (35, 473, 86)]),
        ],
        0.01,
    )
    back = Face((-27, 438, 123), (27, 438, 123), (37, 477, 88), (-37, 477, 88), (0, 1, 0.8))
    k.tile("Titanium", back, (0, 0, 1, 1), -1, 1.6, 0.008)
    roof = Face((-29, 372, 122), (29, 372, 122), (27, 433, 124), (-27, 433, 124), (0, 0, 1))
    k.skin(roof, "roof", 90, busy=0)
    for u in (0.27, 0.73):
        for v in (0.12, 0.54):
            k.louvre(roof, (u - 0.16, v, u + 0.16, v + 0.34), 4, upright=False, high=3.9)


def chin_gun(k):
    k.group = "04 chin gun"

    def web(z):
        t = (-60 - z) / 68
        fore, aft = 268 + 44 * t, 392 - 8 * t
        half = [(8, fore + 16, z), (8, aft - 12, z), (4, aft, z)]
        return [(0, fore, z), *half, *((-x, y, z) for x, y, z in reversed(half))]

    k.loft("Ochre", [web(-60), web(-127)], 0.012)
    for s in (-1, 1):
        side = Face((8, 298, -64), (8, 380, -64), (8, 372, -120), (8, 326, -120), (1, 0, 0), s)
        k.tile("Ink", side, (0.3, 0.02, 0.44, 0.98), -0.5, 1.0, 0.004)
        k.tile("Titanium", side, (0.52, 0.03, 0.98, 0.95), -0.5, 1.3, 0.006)
        if k.fine:
            k.louvre(side, (0.6, 0.45, 0.9, 0.75), 4, high=2.6)

    def pod(y, top, w, keel):
        return [(-w, y, top), (w, y, top), (w + 1, y + 1, top - 7), (0, y + 5, keel), (-w - 1, y + 1, top - 7)]

    k.loft("Ink", [pod(203, -117, 11, -146), pod(340, -122, 14, -158), pod(408, -125, 15, -138)], 0.014)
    deck = Face((-11, 204, -117), (11, 204, -117), (15, 408, -125), (-15, 408, -125), (0, 0, 1))
    k.skin(deck, "gun deck", 46, busy=0.4, high=1.8)
    for s in (-1, 1):
        flank = Face((12, 205, -125), (15, 341, -130), (0.6, 345, -158), (0.6, 208, -147), (1, 0, -0.5), s)
        k.skin(flank, "gun flank", 40, (0.02, 0.02, 1, 0.97), busy=0.6, high=1.8)
        flank = Face((15, 341, -130), (16, 408, -133), (0.6, 412, -139), (0.6, 345, -158), (1, 0, -0.5), s)
        k.skin(flank, "gun tail", 40, busy=0, high=1.8)
        if k.fine:
            k.beam("Brass", (s * 13.5, 214, -121), (s * 17, 398, -129), 2.6, 3, 0.006)
    axis = (0, 0, -127)
    k.lathe("Titanium", axis, "y", [(196, 9.6), (214, 10.4), (214, 3), (196, 3)], 20, 0.01)
    # A slender stepped barrel ends on the forward datum.
    k.lathe(
        "Titanium",
        axis,
        "y",
        [(98, 4.4), (150, 5.0), (151, 5.9), (164, 6.2), (165, 4.8), (200, 5.8), (200, 1), (98, 1)],
        20,
        0.004,
    )
    k.lathe(
        "Ink", axis, "y", [(70.5, 4.6), (72, 5.4), (97, 5.6), (99, 4.6), (99, 2), (70.5, 2.6)], 20, 0.003
    )
    k.ring("Brass", (0, 157, -127), 7.1, 4, 4.4, "y", 0.004, 20)
    if k.fine:
        for i in range(4):
            k.ring("Ink", (0, 171 + 6.5 * i, -127), 6.6, 4, 2.6, "y", 0.004, 20)
        for i in range(3):
            k.ring("Titanium", (0, 77 + 7 * i, -127), 6.2, 3, 2.6, "y", 0.003, 20)


def shoulders(k):
    k.group = "05 dorsal radiator"
    ramp = Face((-66, 480, 87), (66, 480, 87), (66, 618, 112), (-66, 618, 112), (0, 0, 1))
    k.tile("Ink", ramp, (0, 0, 1, 1), -2, 0.6, 0)
    rows = 10 if k.fine else 5
    for i in range(rows):
        k.tile("Brass", ramp, (0.01, (i + 0.19) / rows, 0.99, (i + 0.81) / rows), -0.4, 3.4, 0.014)
    if k.fine:
        for u in (0.16, 0.84):
            k.tile("Titanium", ramp, (u - 0.012, 0.01, u + 0.012, 0.99), 1, 4.8, 0.006)
    k.box("Ink", (0, 640, 112), (100, 44, 50), 0.02)
    for s in (-1, 1):
        k.group = "06 cowling port" if s > 0 else "07 cowling starboard"
        a = [(76, 394, 47), (135, 377, 50), (139, 381, 34), (84, 394, 20)]
        b = [(66, 479, 86), (149, 474, 74), (153, 474, 40), (84, 479, 8)]
        c = [(98, 624, 140), (168, 626, 110), (173, 612, 52), (88, 618, 14)]
        # The frame sits low enough to clear the twist in the armour above it.
        k.loft("Ink", [[(s * x, y, z - 5 * (i < 2)) for i, (x, y, z) in enumerate(r)] for r in (a, b, c)])
        # Inner cheek, folding down from the crest to the radiator.
        cheek = flip(s, [b[0], (64, 616, 111), c[0], (100, 620, 60)])
        k.raw("Titanium", cheek, [(0, 1, 2), (0, 3, 1), (1, 3, 2), (0, 2, 3)], 0.01)
        nose = Face(a[0], a[1], b[1], b[0], (0, -0.4, 1), s)
        back = Face(b[0], b[1], c[1], c[0], (0, -0.4, 1), s)
        k.skin(nose, "cowl nose", 50, (0.16, 0, 1, 1), busy=0.2)
        k.skin(back, "cowl back", 56, busy=0.25)
        # Twin yellow flashes grow from a point around one black centerline.
        for face, flash, rule in (
            (
                nose,
                ((0.33, 0.06), (0.37, 0.06), (0.67, 1), (0.34, 1)),
                ((0.345, 0.03), (0.36, 0.03), (0.53, 1), (0.48, 1)),
            ),
            (
                back,
                ((0.34, 0), (0.67, 0), (0.72, 1), (0.02, 1)),
                ((0.48, 0), (0.53, 0), (0.39, 1), (0.30, 1)),
            ),
        ):
            # Short lengths follow the twist in the panel underneath.
            count = 6 if k.fine else 2
            for (a0, b0, b1, a1), finish, high in (
                ((flash[0], rule[0], rule[3], flash[3]), "Ochre", 3.9),
                ((rule[1], flash[1], flash[2], rule[2]), "Ochre", 3.9),
                (rule, "Ink", 3.5),
            ):
                for i in range(count):
                    lo, hi = i / count, (i + 0.996) / count
                    k.patch(
                        finish,
                        face,
                        [mix(a0, a1, lo), mix(b0, b1, lo), mix(b0, b1, hi), mix(a0, a1, hi)],
                        1,
                        high,
                        0.004 if finish == "Ochre" else 0,
                    )
        if k.fine:
            k.tile("Brass", back, (0.8, 0.3, 0.95, 0.47), 1, 3.1, 0.004)
        k.tile("Titanium", Face(*a, (0, -1, 0), s), (0.1, 0.05, 0.99, 0.95), -0.5, 1.8, 0.01)
        for first, last, key in ((a, b, "cowl side"), (b, c, "cowl side aft")):
            wall = Face(first[1], last[1], last[2], first[2], (1, 0, 0), s)
            k.skin(wall, key, 46, high=2.0)
            sole = Face(first[2], last[2], last[3], first[3], (0.2, 0, -1), s)
            k.skin(sole, key + " sole", 52, high=1.8, bolts=False)
        nacelle(k, s)


# Stripe positions across a nacelle lid. They continue the flashes on the cowling ahead.
LANES = (
    (0, 0.185, "Titanium"),
    (0.185, 0.35, "Ochre"),
    (0.35, 0.41, "Ink"),
    (0.41, 0.575, "Ochre"),
    (0.575, 1, "Titanium"),
)


def nacelle(k, s):
    k.group = "08 nacelle port" if s > 0 else "09 nacelle starboard"
    fore = [(46, 619, 151), (67, 617, 163), (209, 627, 130), (228, 616, 87), (207, 634, 36), (94, 626, 7)]
    aft = [(46, 916, 150), (67, 908, 162), (209, 822, 130), (230, 822, 86), (208, 820, 37), (94, 880, 9)]
    ring = flip(s, fore)
    k.loft("Ink", [shift(inset(ring, 1), 17), flip(s, aft)], 0.014)
    # A pale collar, then a rounded black intake behind heavy crossbars.
    hole = k.bezel("Titanium", [(x, 622 + (y - 622) * 0.35, z) for x, y, z in ring], 13, 0, 24, 0.014)
    k.bezel("Ink", hole, 5, 4, 22, 0.012)
    if k.fine:
        # Bars stop on the sloping roof and floor of the opening.
        for i in range(8):
            z = 26 + 15.2 * i
            inner, outer = 58 + max(0, 44 - z), min(210 - abs(z - 87) * 0.36, 67 + (148 - z) / 0.232)
            k.beam("Titanium", (s * inner, 632, z), (s * outer, 632, z), 3.4, 3.2, 0.006)
        for i in range(8):
            x = 72 + 17.5 * i
            low, high = max(20, 22 + (x - 95) * 0.25), 150 - (x - 67) * 0.232
            k.beam("Ink", (s * x, 635, low), (s * x, 635, high), 4.2, 5, 0.006)
    lid = Face(fore[1], fore[2], aft[2], aft[1], (0, 0, 1), s)
    for u0, u1, finish in LANES:
        if finish == "Ink":
            k.tile("Ink", lid, (u0, 0.01, u1, 0.99), -0.6, 1.9, 0)
        elif finish == "Ochre" and k.fine:
            for v0, v1 in ((0, 0.4), (0.4, 0.72), (0.72, 1)):
                k.tile("Ochre", lid, (u0, v0, u1, v1), -0.6, 2.7, 0.008, 1.4)
                for v in (v0 + 0.03, v1 - 0.03):
                    k.stud("Ink", lid, (u0 + u1) / 2, v, 0.9, 3.0)
        else:
            k.skin(lid, f"lid {u0}", 62, (u0, 0, u1, 1), finish, busy=0)
    # The black cooling hatch outboard of the stripes.
    k.tile("Ink", lid, (0.655, 0.07, 0.95, 0.67), 0, 3.1, 0.008)
    if k.fine:
        k.louvre(lid, (0.68, 0.09, 0.805, 0.65), 14, "Ink", False, high=4.4)
        k.louvre(lid, (0.825, 0.09, 0.93, 0.40), 7, "Ink", False, high=4.4)
        k.tile("Titanium", lid, (0.807, 0.085, 0.822, 0.655), 1, 4.6, 0.004)
        k.tile("Titanium", lid, (0.835, 0.43, 0.925, 0.52), 1, 4.4, 0.006)
        k.tile("Brass", lid, (0.835, 0.54, 0.925, 0.645), 1, 4.2, 0.006)
    for i, key, out, busy in (
        (0, "chamfer", (-0.6, 0, 1), 0),
        (2, "shoulder", (1, 0, 0.5), 0.6),
        (3, "turn", (1, 0, -0.5), 0.6),
        (4, "underside", (0.2, 0, -1), 0.5),
    ):
        face = Face(fore[i], fore[i + 1], aft[i + 1], aft[i], out, s)
        k.skin(face, "nacelle " + key, 64, busy=busy)
        if key == "shoulder":
            k.tile("Ink", face, (0.4, 0.1, 0.6, 0.18), 1, 3.2, 0.004)
            k.tile("Signal", face, (0.45, 0.12, 0.55, 0.16), 1, 3.7, 0)
    # The stripes fold over the raked rear bulkhead.
    tail = Face(aft[1], aft[2], aft[4], aft[5], (0, 1, 0), s)
    for u0, u1, finish in LANES:
        if finish == "Ink":
            k.tile("Ink", tail, (u0, 0.01, u1, 0.6), -0.6, 1.9, 0)
        else:
            k.skin(tail, f"bulkhead {u0}", 60, (u0, 0, u1, 0.6), finish, busy=0.2)
    k.skin(tail, "bulkhead low", 60, (0, 0.6, 1, 1))
    cap = Face(aft[2], aft[3], aft[4], mix(aft[2], aft[4], 0.5), (0.2, 1, 0), s)
    k.tile("Titanium", cap, (0.03, 0.03, 0.95, 0.95), -0.6, 1.8, 0.008)


# --- Spine, tail and drive --------------------------------------------------------------------


def spine(k):
    k.group = "10 dorsal spine"
    toe, crown, heel = (26, 537, 149), (57, 722, 202), (37, 1131, 158)
    k.loft(
        "Ink",
        [
            both([(23, 541, 147), (42, 594, 122)]),
            both([(53, 722, 201), (58, 722, 116)]),
            both([(35, 1131, 157), (42, 1131, 112)]),
        ],
        0.014,
    )
    for a, b, ends, count in ((toe, crown, (0.42, 0.20), 3), (crown, heel, (0.20, 0.30), 6)):
        lid = Face((-a[0], *a[1:]), a, b, (-b[0], *b[1:]), (0, -0.2, 1))
        count = count if k.fine else 1
        e = 0.7 / lid.lengths[1] if k.fine else 0
        # A raised yellow strake between black rails and bare metal shoulders.
        for n in range(count):
            v0, v1 = n / count + e, (n + 1) / count - e
            w0, w1 = (ends[0] + (ends[1] - ends[0]) * v for v in (v0, v1))
            k.patch(
                "Ochre", lid, [(0.5 - w0, v0), (0.5 + w0, v0), (0.5 + w1, v1), (0.5 - w1, v1)], -0.6, 3.7, 0.01
            )
            for s in (-1, 1):
                x0, x1, rim = 0.5 + s * (w0 + 0.045), 0.5 + s * (w1 + 0.045), 0.5 + s * 0.5
                k.patch("Titanium", lid, [(x0, v0), (rim, v0), (rim, v1), (x1, v1)], -0.6, 2.2, 0.008)
                if k.fine:
                    k.stud("Ink", lid, 0.5 + s * w0 * 0.76, v0 + 5 / lid.lengths[1], 0.9, 4.1)
    for s in (-1, 1):
        k.skin(Face(toe, crown, (62, 722, 118), (46, 592, 122), (1, -0.2, 0), s), "spine fore", 56)
        k.skin(Face(crown, heel, (44, 1131, 114), (62, 722, 118), (1, 0, 0), s), "spine aft", 58)
    sole = Face((-26, 538, 148), (26, 538, 148), (46, 592, 121), (-46, 592, 121), (0, -1, -1))
    k.tile("Titanium", sole, (0.04, 0.04, 0.96, 0.96), -0.5, 1.6, 0.008)
    k.louvre(sole, (0.25, 0.2, 0.75, 0.8), 6)

    k.group = "11 aft radiators"
    k.loft(
        "Ink",
        [
            both([(40, 800, 133), (156, 800, 122), (156, 800, 78), (86, 800, 0)]),
            both([(40, 900, 131), (154, 885, 119), (152, 885, 74), (86, 900, 10)]),
            both([(36, 1078, 125), (109, 1070, 111), (109, 1070, 73), (80, 1078, 55)]),
        ],
        0.014,
    )
    rows = 12 if k.fine else 6
    for s in (-1, 1):
        vane = Face((44, 902, 130), (153, 887, 119), (108, 1070, 111), (38, 1077, 125), (0, 0, 1), s)
        for i in range(rows):
            k.tile("Brass", vane, (0.02, (i + 0.18) / rows, 0.99, (i + 0.8) / rows), -0.4, 3.0, 0.012)
        k.beam("Titanium", (s * 62, 922, 133), (s * 60, 1086, 126), 3.4, 3.4, 0.01)
        wall = Face((154, 885, 119), (109, 1070, 111), (109, 1070, 73), (152, 885, 74), (1, 0, 0), s)
        k.skin(wall, "radiator wall", 54)
        sole = Face((152, 885, 74), (109, 1070, 73), (80, 1078, 55), (86, 900, 10), (0.5, 0, -1), s)
        k.skin(sole, "radiator sole", 60, bolts=False)
        end = Face((36, 1078, 125), (109, 1070, 111), (109, 1070, 73), (44, 1078, 62), (0, 1, 0), s)
        k.tile("Titanium", end, (0.05, 0.03, 0.97, 0.97), -0.6, 1.6, 0.008)
        if k.fine:
            for z in (66, 82, 98):
                k.beam("Brass", (s * 73, 1064, z), (s * 84, 1168, z + 3), 6, 6, 0.018)
    # A short throat ties the radiator block to the thruster carrier.
    k.loft(
        "Ink",
        [both([(70, 1060, 118), (70, 1060, 50)]), both([(80, 1190, 130), (80, 1190, 50)])],
        0.014,
    )


HAZARD = (1131, 1192, 1222, 1266, 1297, 1341, 1373, 1415, 1447)
FOLD, WINGTIP, TIP = (37, 1131, 158), (134, 1195, 127), (48, 1447, 166)


def crest(y):
    """Fold line between the flat crown of the tail and its sloping sides."""
    return mix(FOLD, TIP, (y - 1131) / 316)


def rim(y):
    if y <= 1195:
        return mix(FOLD, WINGTIP, (y - 1131) / 64)
    return mix(WINGTIP, TIP, (y - 1195) / 252)


def hem(y, carrier):
    """Lower edge of the painted side: the thruster carrier, then the thin overhang."""
    x, _, top = rim(y)
    return (x, y, 77 if carrier else top - 18 + 13 * (y - 1255) / 192)


def tail(k):
    k.group = "12 hazard tail"
    k.loft(
        "Ink",
        [
            both([FOLD, WINGTIP, (134, 1195, 77), (40, 1150, 36)]),
            both([crest(1240), rim(1240), hem(1240, True), (42, 1240, 36)]),
        ],
        0.012,
    )
    # The paddle is a separate wedge that reaches well past the thruster rims.
    k.loft(
        "Ink",
        [
            both([crest(1238), rim(1238), (*rim(1238)[:2], 118), (44, 1238, 126)]),
            both([(46.5, 1446, 165.5), (47.8, 1445.5, 165), (47.6, 1445.5, 162), (46, 1446, 161.5)]),
        ],
        0.006,
    )
    gap = 0.8 if k.fine else 0.2
    for i, (y0, y1) in enumerate(zip(HAZARD, HAZARD[1:])):
        finish, high = ("Ink", 1.5) if i % 2 else ("Ochre", 2.5)
        a, b = max(y0 + gap, 1139), y1 - gap
        p, q = crest(y0 + gap), crest(b)
        k.tile(finish, Face((-p[0], *p[1:]), p, q, (-q[0], *q[1:]), (0, 0, 1)), (0, 0, 1, 1), -0.6, high, 0.007)
        # The first dark band turns the shoulder. Keep its corner on the outline.
        cuts = [a, 1195, b] if a < 1195 < b else [a, b]
        wings = [
            Face(crest(u), rim(u), rim(v), crest(v), (0.3, 0, 1)).corners for u, v in zip(cuts, cuts[1:])
        ]
        start = max(a, 1196)
        for s in (-1, 1):
            for points in wings:
                k.tile(finish, Face(*points, (0.3, 0, 1), s), (0, 0, 1, 1), -0.6, high, 0.007, gap)
            if b > start:
                cuts = [start, 1255, b] if start < 1255 < b else [start, b]
                for u, v in zip(cuts, cuts[1:]):
                    low = v <= 1255
                    side = Face(rim(u), rim(v), hem(v, low), hem(u, low), (1, 0.3, 0), s)
                    k.tile(finish, side, (0, 0, 1, 1), -0.6, high, 0.007, gap)
            if k.fine and finish == "Ochre":
                face = Face(*wings[-1], (0.3, 0, 1), s)
                for u in (0.2, 0.8):
                    for v in (0.16, 0.84):
                        k.stud("Ink", face, u, v, 1.0, 2.95)
    # Twin mesh inlets either side of the spine, swept with the leading bulkhead.
    for s in (-1, 1):
        inlet = Face((40, 1133, 154), (133, 1194, 126), (133, 1194, 78), (42, 1147, 46), (0, -1, 0), s)
        k.tile("Titanium", inlet, (0, 0, 1, 1), -1, 1.8, 0.012)
        k.tile("Ink", inlet, (0.08, 0.13, 0.93, 0.86), 0, 2.3, 0.02)
        if k.fine:
            for i in range(7):
                v = 0.18 + 0.1 * i
                k.tile("Titanium", inlet, (0.1, v, 0.91, v + 0.022), 1, 3.6, 0)
            for i in range(10):
                u = 0.14 + 0.082 * i
                k.tile("Titanium", inlet, (u, 0.15, u + 0.012, 0.84), 1, 3.1, 0)
        sole = Face((134, 1195, 77), hem(1240, True), (42, 1240, 36), (40, 1150, 36), (0.5, 0, -1), s)
        k.skin(sole, "carrier sole", 60, bolts=False)
    sole = Face((-40, 1150, 36), (40, 1150, 36), (42, 1240, 36), (-42, 1240, 36), (0, 0, -1))
    k.skin(sole, "carrier belly", 60, bolts=False)
    # Heat-proof blades line the underside of the paddle.
    under = Face((-88, 1262, 121), (88, 1262, 121), (44, 1436, 160), (-44, 1436, 160), (0, 0, -1))
    k.louvre(under, (0.12, 0.05, 0.88, 0.9), 9, upright=False, high=3)


def thrusters(k):
    k.group = "13 triple drive"
    frame = [
        (-113, 1240, 77),
        (-42, 1240, 36),
        (42, 1240, 36),
        (113, 1240, 77),
        (113, 1240, 117),
        (0, 1240, 128),
        (-113, 1240, 117),
    ]
    k.bezel("Titanium", frame, 6, -4, 22, 0.02)
    hole = k.bezel("Brass", inset(frame, 6.3), 2.2, -3, 17, 0.008)
    if k.fine:
        k.bezel("Ink", hole, 1.8, -3, 12, 0.006)
    plug = inset(frame, 3)
    k.loft("Titanium", [shift(plug, -4), shift(plug, 4)])
    for x, r in ((-PITCH, 20.5), (0, 24.5), (PITCH, 20.5)):
        c = (x, 0, BURN)
        # Bell, luminous liner, bright throat and burner rings for each engine.
        k.lathe(
            "Titanium",
            c,
            "y",
            [(1242, r * 0.8), (1256, r * 0.97), (1270, r), (1270, r * 0.86), (1254, r * 0.7), (1242, r * 0.66)],
            36,
            0.008,
        )
        k.ring("Brass", (x, 1262, BURN), r * 1.045, r * 0.93, 3.6, "y", 0.006, 36)
        k.lathe(
            "Signal",
            c,
            "y",
            [(1243, r * 0.75), (1268, r * 0.875), (1268, r * 0.82), (1250, r * 0.62), (1243, r * 0.6)],
            36,
        )
        k.drum("Signal", (x, 1248, BURN), r * 0.68, 7, "y", 0, 36)
        if not k.fine:
            continue
        def polar(y, radius, turn, x=x, r=r):
            return x + cos(tau * turn) * r * radius, y, BURN + sin(tau * turn) * r * radius

        for i in range(18):
            k.beam("Ink", polar(1246, 0.86, i / 18), polar(1259, 1.0, i / 18), 2.6, 2.0)


# --- Keel and wing ducts ----------------------------------------------------------------------


def keel(k):
    k.group = "14 ventral keel"

    def row(z, fore, mid, w, aft, e):
        rise = 34 if z > -100 else 0
        return [(0, fore, z), (w, mid, z), (e, aft, z + rise), (-e, aft, z + rise), (-w, mid, z)]

    rows = [
        row(-48, 566, 680, 34, 960, 20),
        row(-112, 600, 694, 27, 866, 17),
        row(-173, 631, 704, 16, 757, 11),
        row(-202, 645, 703, 5, 716, 4),
    ]
    k.loft("Ink", rows, 0.008)
    for s in (-1, 1):
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            blade = Face(a[0], a[1], b[1], b[0], (1, -0.7, 0), s)
            # Yellow leading edge, one black rule and bare metal behind it.
            k.tile("Ochre", blade, (0, 0, 0.6, 1), -0.6, 1.8, 0.007, 1.2)
            k.tile("Ink", blade, (0.6, 0, 0.72, 1), -0.6, 1.3, 0)
            k.tile("Titanium", blade, (0.72, 0, 1, 1), -0.6, 1.8, 0.007, 1.2)
            flank = Face(a[1], a[2], b[2], b[1], (1, 0.1, 0), s)
            if i < 2:
                k.skin(flank, f"keel {i}", 56, high=1.8)
            else:
                k.tile("Titanium", flank, (0, 0, 1, 1), -0.6, 1.8, 0.007, 1.2)
            if i == 0 and k.fine:
                k.louvre(flank, (0.56, 0.2, 0.84, 0.66), 7, high=4.6)
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        k.skin(Face(a[2], a[3], b[3], b[2], (0, 1, 0)), f"keel heel {i}", 70, high=1.8, busy=1)


POD = [
    # Apex, outer crest, outer hem and inner hem at four stations.
    [(214, 688, -33), (325, 667, -104), (351, 618, -149), (180, 620, -105)],
    [(204, 849, -63), (324, 838, -110), (350, 850, -147), (178, 849, -122)],
    [(186, 1090, -112), (228, 1088, -128), (250, 1100, -156), (177, 1090, -141)],
    [(180, 1165, -127), (201, 1163, -137), (217, 1165, -153), (177, 1165, -146)],
]


def wing(k, s):
    k.group = "15 pylon port" if s > 0 else "16 pylon starboard"
    # The arm droops from the belly to the inner wall of its duct.
    root = [(60, 704, -52), (84, 690, -26), (92, 724, -12), (88, 806, -14), (72, 822, -38), (52, 780, -54)]
    end = [
        (184, 734, -101),
        (199, 726, -74),
        (204, 744, -52),
        (198, 806, -58),
        (190, 822, -84),
        (182, 784, -104),
    ]
    k.loft("Ink", [flip(s, root), flip(s, end)], 0.014)
    outs = [(0, -1, 0), (0, -0.5, 1), (0.4, 0, 1), (0, 1, 0.4), (0, 1, -1), (-0.4, 0, -1)]
    for i, out in enumerate(outs):
        j = (i + 1) % 6
        face = Face(root[i], root[j], end[j], end[i], out, s)
        k.skin(face, f"arm {i}", 46, high=2.0, busy=0.7 if i == 2 else 0)
        if i == 2 and k.fine:
            k.tile("Ochre", face, (0.04, 0.1, 0.96, 0.17), 1, 2.8, 0.004)
            k.tile("Brass", face, (0.1, 0.88, 0.9, 0.95), 1, 3.4, 0.006)
    if k.fine:
        for a, b in (((78, 836, -30), (188, 836, -78)), ((74, 842, -37), (186, 842, -85))):
            k.beam("Brass", *flip(s, (a, b)), 4.4, 4.4, 0.012)
        k.beam("Ink", *flip(s, ((150, 828, -58), (150, 846, -66))), 7, 14, 0.01)

    k.group = "17 wing duct port" if s > 0 else "18 wing duct starboard"
    outer = [flip(s, r) for r in POD]
    walls = [10, 9, 6, 4.2]
    seam = [inset(r, w * 0.62) for r, w in zip(outer, walls)]
    bore = [inset(r, w) for r, w in zip(outer, walls)]
    # A machined outer wall sleeves a dark liner. The duct is open right through.
    k.loft("Titanium", [*drape(outer), *drape(seam)[::-1]], 0.012, True)
    for rings in (seam, bore):
        rings[0] = [mix(p, q, 0.06) for p, q in zip(rings[0], rings[1])]
        rings[3] = [mix(p, q, 0.94) for p, q in zip(rings[2], rings[3])]
    k.loft("Ink", [*drape(seam), *drape(bore)[::-1]], 0, True)
    roofs = []
    for i, (name, out) in enumerate(
        (("roof", (0.6, 0, 1)), ("blade", (1, 0, 0.4)), ("floor", (0, 0, -1)), ("inboard", (-1, 0, -0.1)))
    ):
        j = (i + 1) % 4
        for n, (a, b) in enumerate(zip(POD, POD[1:])):
            face = Face(a[i], a[j], b[j], b[i], out, s)
            if i < 2:
                roofs.append(face)
            if n == 2:
                k.tile("Titanium", face, (0, 0, 1, 1), -0.4, 1.6, 0.006, 1.4 if k.fine else 0)
            else:
                box = (0, 0 if n else 0.075, 1, 1)
                k.skin(face, f"{name} {n}", 66 if n else 58, box, high=1.9, busy=0.55 if i else 0)
    k.louvre(roofs[1], (0.2, 0.28, 0.72, 0.5), 6, upright=False, high=4.4)
    blade = roofs[4]
    k.tile("Ink", blade, (0.3, 0.05, 0.7, 0.13), 1, 3.1, 0.006)
    k.tile("Signal", blade, (0.4, 0.07, 0.6, 0.11), 1, 3.8, 0)
    if k.fine:
        # A short hazard band behind the lip.
        for i in range(9):
            u = 0.05 + 0.095 * i
            band = [(u, 0.1), (u + 0.094, 0.1), (u + 0.144, 0.19), (u + 0.05, 0.19)]
            k.patch("Ink" if i % 2 else "Ochre", roofs[0], band, 1, 2.8 if i % 2 else 3.1, 0)
        for i in range(3):
            k.tile("Pearl", roofs[1], (0.2 + 0.05 * i, 0.08, 0.225 + 0.05 * i, 0.17), 1, 2.75, 0)
        k.tile("Pearl", roofs[1], (0.4, 0.11, 0.66, 0.14), 1, 2.75, 0)
        k.tile("Brass", roofs[1], (0.8, 0.02, 0.97, 0.16), 1, 2.6, 0.004)
        # Stator vanes set back inside the throat.
        for t in (0.25, 0.5, 0.75):
            a = mix(bore[0][0], bore[0][1], t)
            b = mix(bore[0][3], bore[0][2], t * 0.9)
            k.beam("Titanium", (a[0], a[1] + 54, a[2] - 4), (b[0], b[1] + 54, b[2]), 3, 22, 0.006)
    # Weapon socket in the lower lip.
    x, y, z = s * 262, 621, -126.5
    k.box("Ink", (x, y + 8, z), (15, 18, 9), 0.02)
    k.drum("Titanium", (x, y, z), 3.8, 14, "y", 0.01, 18)
    k.ring("Brass", (x, y - 6, z), 4.5, 3, 3.4, "y", 0.005, 18)
    k.drum("Ink", (x, y - 7, z), 2.4, 1.6, "y", 0, 18)


def service(k):
    k.group = "19 fittings"
    if not k.fine:
        return
    for s in (-1, 1):
        # Hydraulic runs tucked where the cowling meets the belly.
        points = [(100, 424, 6), (106, 500, 4), (104, 600, -4), (99, 690, -8)]
        for drop, finish in ((0, "Titanium"), (7, "Brass")):
            run = [(s * x, y, z - drop) for x, y, z in points]
            for a, b in zip(run, run[1:]):
                k.beam(finish, a, b, 3.6, 3.6, 0.012)
        for x, y, z in points[1:3]:
            k.box("Ink", (s * x, y + 20, z - 4), (8, 7, 14), 0.01)
        # Three small steering jets beside the brow.
        for i in range(3):
            y = 246 + 12 * i
            x = 62.3 + (y - 181) * 0.083
            k.drum("Ink", (s * (x + 1.6), y, 50), 3.6, 4, "x", 0.006, 14)
            k.drum("Brass", (s * (x + 2.6), y, 50), 2.0, 4, "x", 0.004, 12)
    k.drum("Titanium", (0, 470, -103), 9, 6, "z", 0.012, 20)
    k.drum("Glass", (0, 470, -106), 6.5, 6, "z", 0.02, 20)


def build(fine):
    k = Board(fine)
    forebody(k)
    canopy(k)
    chin_gun(k)
    shoulders(k)
    spine(k)
    tail(k)
    thrusters(k)
    keel(k)
    for sign in (-1, 1):
        wing(k, sign)
    service(k)
    return k

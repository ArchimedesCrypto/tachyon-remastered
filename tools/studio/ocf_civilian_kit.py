"""Hull cladding, machinery and liveries shared by the civilian capital studies.

Coordinates are probe space: x to port, y up and z towards the bow, in metres.
"""

import numpy as np

from tools.studio import ocf_probe as probe
from tools.studio.ocf_bora_fleet import Yard

# The material names are fixed by the study contract. Each hull paints them its
# own way in LIVERY, so Lagoon is blue on one ship and hazard red on another.
IRON, LIGHT, DARK = "Titanium", "Ceramic", "Ink"
GOLD, BLUE, RED, RUST = "Ochre", "Lagoon", "Vermilion", "Brass"
LAMP, GEM, DRIVE, GLASS = "Pearl", "Signal", "Drive", "Glass"


def flat(w, high, low):
    """Half section of a plain rectangle."""
    return [(w, high), (w, low)]


def run(start, end, section):
    return [(start, section), (end, section)]


class Shell:
    """Rings of one skin, addressable by station, edge and fraction across the edge."""

    def __init__(self, rings, half, turn, lift):
        self.rings, self.half, self.turn, self.lift = rings, half, turn, lift
        self.z = rings[:, :, 2].mean(1)

    def edges(self, edge):
        n = len(self.rings[0])
        if self.half and 0 <= edge < self.half - 1:
            return [(edge, False), (n - 2 - edge, True)]
        return [(edge % n, False)]

    def at(self, edge, z, u):
        i = int(np.clip(np.searchsorted(self.z, z) - 1, 0, len(self.z) - 2))
        t = np.clip((z - self.z[i]) / (self.z[i + 1] - self.z[i]), 0, 1)
        start, end = self.rings[i], self.rings[i + 1]
        j = (edge + 1) % len(start)
        a, b = ((1 - t) * start[k] + t * end[k] for k in (edge, j))
        along = (end[edge] + end[j]) - (start[edge] + start[j])
        normal = np.cross(b - a, along) * self.turn
        return a + (b - a) * u, normal / np.linalg.norm(normal)


class Slip(Yard):
    def __init__(self, fine, pitch):
        super().__init__(fine, pitch)
        self.depth = pitch * 0.022

    # Structure -----------------------------------------------------------

    def skin(self, name, rows, paint=IRON, side=0, bare=(), smooth=False, caps=False):
        """Clad a loft. Half sections run deck to keel and mirror; with a side they are closed."""
        self.group = name
        rings = []
        for z, points in rows:
            ring = [(p[0], p[1], z + (p[2] if len(p) > 2 else 0)) for p in points]
            if side:
                rings.append([(side * x, y, w) for x, y, w in ring])
            else:
                rings.append(ring + [(-x, y, w) for x, y, w in reversed(ring)])
        rings = np.array(rings, float)
        x, y = rings[:, :, 0], rings[:, :, 1]
        turn = np.sign((x * np.roll(y, -1, 1) - y * np.roll(x, -1, 1)).sum())
        shell = Shell(rings, 0 if side else len(rows[0][1]), turn, self.depth)
        if not self.fine or smooth:
            self.loft(paint, rings.tolist())
            return shell
        # A ruled bay can twist. Subdivide the backing so it stays below its plates.
        backing = [rings[0]]
        for a, b in zip(rings, rings[1:]):
            steps = 8 if np.ptp(b[:, :2] - a[:, :2], axis=0).max() > self.pitch * 0.1 else 1
            backing.extend(a + (b - a) * t for t in np.linspace(0, 1, steps + 1)[1:])
        self.loft(DARK, [ring.tolist() for ring in backing])
        for a, b in zip(rings, rings[1:]):
            for i in range(len(a)):
                j = (i + 1) % len(a)
                edge = min(i, 2 * shell.half - 2 - i) if shell.half else i
                if edge not in bare:
                    self.plates(a[i], a[j], b[i], b[j], turn, paint)
        if caps:
            for ring, out in ((rings[0], -1), (rings[-1], 1)):
                inset = ring.mean(0) + (ring - ring.mean(0)) * 0.97
                self.loft(paint, [inset + [0, 0, out * self.depth * t] for t in (-0.5, 0.5)])
        return shell

    def plates(self, a, b, c, d, turn, paint):
        """Chamfered armour in staggered courses, with louvres, hatches and conduit."""
        width = (np.linalg.norm(b - a) + np.linalg.norm(d - c)) / 2
        length = np.linalg.norm((c + d) - (a + b)) / 2
        if min(width, length) < self.pitch * 0.09:
            return
        normal = np.cross((b - a) + (d - c), (c + d) - (a + b)) * turn
        size = np.linalg.norm(normal)
        if not size:
            return
        lift = normal / size * min(self.depth, width * 0.05, length * 0.05)
        nx = max(1, round(width / self.pitch))
        for i in range(nx):
            ny = max(1, round(length / (self.pitch * self.rng.uniform(1.15, 1.7))))
            cuts = [0] + [(j + self.rng.uniform(-0.2, 0.2)) / ny for j in range(1, ny)] + [1]
            for lo, hi in zip(cuts, cuts[1:]):

                def patch(left, top, right, bottom):
                    out = []
                    for u, v in ((left, top), (right, top), (right, bottom), (left, bottom)):
                        x, y = (i + u) / nx, lo + (hi - lo) * v
                        out.append((a * (1 - x) + b * x) * (1 - y) + (c * (1 - x) + d * x) * y)
                    return np.array(out)

                def pad(finish, area, low, high):
                    self.loft(finish, [patch(*area) + lift * low, patch(*area) + lift * high])

                roll = self.rng.random()
                tone = paint
                if paint in (IRON, LIGHT) and roll > 0.86:
                    tone = LIGHT if paint == IRON else IRON
                self.loft(
                    tone,
                    [
                        patch(0.01, 0.008, 0.99, 0.992) - lift * 0.4,
                        patch(0.035, 0.026, 0.965, 0.974) + lift,
                    ],
                )
                if min(width / nx, length * (hi - lo)) < self.pitch * 0.6:
                    continue
                if roll < 0.09:
                    pad(DARK, (0.18, 0.16, 0.82, 0.76), 0.8, 1.2)
                    for n in range(4):
                        y = 0.21 + n * 0.135
                        pad(IRON, (0.21, y, 0.79, y + 0.07), 1.1, 1.8)
                elif roll < 0.24:
                    pad(tone, (0.09, 0.08, 0.7, 0.5), 0.9, 1.6)
                    pad(DARK, (0.78, 0.14, 0.85, 0.44), 0.9, 1.4)
                    pad(IRON, (0.14, 0.62, 0.24, 0.72), 0.9, 1.9)
                elif roll < 0.33:
                    for x in (0.2, 0.34, 0.48):
                        pad(IRON, (x, 0.06, x + 0.06, 0.94), 0.9, 1.7)
                elif roll < 0.4:
                    pad(DARK, (0.55, 0.55, 0.9, 0.9), 0.9, 1.2)
                    pad(LIGHT, (0.6, 0.6, 0.72, 0.85), 1.1, 1.9)

    def mark(self, shell, edge, z0, z1, u0, u1, paint, lift=2.1):
        """Raised livery panel. Fractions may be (aft, bow) pairs to rake its sides."""
        pair = [(u, u) if np.isscalar(u) else u for u in (u0, u1)]
        stations = [z0] + [z for z in shell.z if z0 + 1e-3 < z < z1 - 1e-3] + [z1]
        high = shell.lift * (lift if self.fine else 0.4)
        for index, flip in shell.edges(edge):
            rings = []
            for z in stations:
                t = (z - z0) / (z1 - z0)
                lo, hi = (a + (b - a) * t for a, b in pair)
                if flip:
                    lo, hi = 1 - hi, 1 - lo
                (a, n), (b, _) = shell.at(index, z, lo), shell.at(index, z, hi)
                rings.append([a - n * high * 0.4, b - n * high * 0.4, b + n * high, a + n * high])
            self.loft(paint, rings)

    def ports(self, shell, edge, z0, z1, u, count, paint=LAMP, tall=0.1, fill=0.55, lift=2.8):
        """A row of windows or hazard blocks. The distant model keeps none of them."""
        if not self.fine:
            return
        step = (z1 - z0) / count
        for i in range(count):
            z = z0 + (i + 0.5 - fill / 2) * step
            self.mark(shell, edge, z, z + step * fill, u - tall / 2, u + tall / 2, paint, lift)

    # Machinery -----------------------------------------------------------

    def bell(self, x, y, z, r, length, paint=IRON, throat=0.72):
        """Exhaust nozzle opening aft, its mouth at z."""
        self.group = "Exhaust bells"
        neck = r * throat
        self.lathe(
            paint,
            (x, y, z),
            "z",
            [(0, r), (length, neck), (length, neck * 0.6), (length * 0.55, neck * 0.85), (0, r * 0.9)],
            24,
        )
        self.drum(DRIVE, (x, y, z + length * 0.55), neck * 0.94, length * 0.14, count=24)
        if self.fine:
            for i in range(4):
                t = 0.14 + i * 0.2
                outer = r * (1 + (throat - 1) * t)
                self.ring(
                    DARK, (x, y, z + length * t), outer * 1.03, outer * 0.93, length * 0.06, count=24
                )
            for a in np.arange(6) * np.pi / 3:
                tip = (x + np.cos(a) * neck, y + np.sin(a) * neck, z + length * 0.4)
                self.beam(LIGHT, (x, y, z + length * 0.4), tip, r * 0.07, r * 0.07)

    def duct(self, outline, z0, z1, paint=DARK, wall=0.8):
        """Hollow exhaust duct with a lit grille. The outline must be convex."""
        self.group = "Exhaust ducts"
        ring = np.array(outline, float)
        middle = ring.mean(0)
        inner = middle + (ring - middle) * wall
        core = middle + (inner - middle) * 0.998
        depth = z0 + (z1 - z0) * 0.6

        def section(points, z):
            return [(x, y, z) for x, y in points]

        self.loft(
            paint,
            [section(ring, z0), section(ring, z1), section(inner, z1), section(inner, z0)],
            loop=True,
        )
        self.loft(DRIVE, [section(core, depth), section(core, z1 - (z1 - z0) * 0.02)])
        if self.fine:
            low, high = inner.min(0), inner.max(0)
            w, h = high - low
            count = max(3, round(w / h * 5))
            for x in np.linspace(low[0], high[0], count + 2)[1:-1]:
                self.box(
                    IRON,
                    (x, (low[1] + high[1]) / 2, (z0 + depth) / 2),
                    (w * 0.018, h * 0.8, (depth - z0) * 0.9),
                )
            for y in np.linspace(low[1], high[1], 5)[1:-1]:
                self.box(
                    DARK,
                    ((low[0] + high[0]) / 2, y, depth - (depth - z0) * 0.12),
                    (w * 0.9, h * 0.03, (depth - z0) * 0.18),
                )

    def spire(self, x, y0, y1, z, foot, arm=0, at=0.58, fin=0, paint=IRON, deep=None):
        """Tapered mast with level yards and end plates."""
        self.group = "Masts"
        deep = foot if deep is None else deep
        rise = y1 - y0

        def square(w, d, y):
            return [(x - w, y, z - d), (x + w, y, z - d), (x + w, y, z + d), (x - w, y, z + d)]

        self.loft(
            paint,
            [
                square(foot, deep, y0),
                square(foot * 0.36, deep * 0.4, y0 + rise * 0.55),
                square(foot * 0.06, deep * 0.08, y1),
            ],
        )
        if self.fine:
            for i in range(4):
                t = 0.1 + i * 0.1
                w, d = foot * (1.12 - t * 1.1), deep * (1.12 - t * 1.1)
                self.box(LIGHT, (x, y0 + rise * t, z), (2 * w, rise * 0.012, 2 * d))
        if not arm:
            return
        level = y0 + rise * at
        for s in (-1, 1):
            rings = []
            for u, drop in ((0, 0.083), (0.55, 0.056), (1, 0.034)):
                a, w = x + s * arm * u, deep * 0.24 * (1.2 - u)
                low = level - rise * drop
                rings.append([(a, low, z - w), (a, level, z - w), (a, level, z + w), (a, low, z + w)])
            self.loft(LIGHT, rings)
            if fin:
                a = x + s * (arm - foot * 0.13)
                self.box(paint, (a, level, z), (foot * 0.26, fin, deep * 0.45))

    def pipe(self, paint, x, y, z0, z1, r, rings=0):
        self.group = "Service mains"
        self.drum(paint, (x, y, (z0 + z1) / 2), r, z1 - z0, count=18)
        if self.fine and rings:
            for z in np.linspace(z0, z1, rings + 2)[1:-1]:
                self.ring(DARK, (x, y, z), r * 1.09, r * 0.9, (z1 - z0) * 0.3 / rings, count=18)

    def slab(self, name, rings, paint):
        """Loft through free three-dimensional sections, for wings and offset towers."""
        self.group = name
        self.loft(paint, rings)

    def fittings(self, parts):
        """New guns and field emitters within each small equipment envelope."""
        super().fittings({k: p for k, p in parts.items() if "TURET" in p["key"] or "BEAM" in p["key"]})
        # Gun rings are bare metal here; Ochre is a livery colour on these hulls.
        for name in [n for n in self.bodies if n[:2] == ("Point defence", GOLD)]:
            self.bodies[(name[0], LIGHT, *name[2:])] = self.bodies.pop(name)
        for part in parts.values():
            if "GEN" not in part["key"] and "SHIELD" not in part["key"]:
                continue
            tris = probe.triangles({0: part})
            low, high = tris.min((0, 1)), tris.max((0, 1))
            dims, middle = high - low, (low + high) / 2
            up = int(dims.argmin())
            outward = np.sign(middle[up]) or 1
            self.group = "Field emitters"
            for paint, cover, floor, top in ((IRON, 1, 0, 0.45), (LIGHT, 0.72, 0.4, 0.7), (GEM, 0.42, 0.6, 1)):
                size = dims * cover
                size[up] = dims[up] * (top - floor)
                centre = middle.copy()
                centre[up] += outward * dims[up] * ((top + floor) / 2 - 0.5)
                self.box(paint, centre, size)


# Display colour, grime colour, grime strength, enamelled, map size.
LIVERY = {
    "haven": (
        {
            LIGHT: ("d9d7cf", "77736a", 0.5, True, 1024),
            IRON: ("6b6d6b", "34383a", 0.6, False, 1024),
            RED: ("a3191c", "43100f", 0.5, True, 1024),
            GOLD: ("c98a22", "5d4015", 0.6, True, 512),
            BLUE: ("4d8f9c", "1f3b43", 0.4, True, 512),
            RUST: ("8a6547", "2f2119", 0.7, False, 512),
        },
        "ffe3b8",
        "ffb070",
        "46ff7a",
    ),
    "science_vessel": (
        {
            IRON: ("68625d", "2b2a2a", 0.75, False, 1024),
            LIGHT: ("b8b3a2", "5d584b", 0.8, True, 1024),
            BLUE: ("2c4a93", "141d38", 0.6, True, 1024),
            GOLD: ("c99a26", "5e4714", 0.6, True, 1024),
        },
        "fff0cf",
        "c8f1ff",
        "46ff5a",
    ),
    "luxury_liner": (
        {
            LIGHT: ("a9c4d2", "50656f", 0.6, True, 1024),
            IRON: ("5f6263", "26292b", 0.7, False, 1024),
            GOLD: ("a0752a", "3f2b0e", 0.65, False, 1024),
            BLUE: ("8b9ba4", "39444a", 0.6, False, 1024),
        },
        "ffeccb",
        "bfe9ff",
        "46ff5a",
    ),
    "light_freighter": (
        {
            IRON: ("4d504e", "1c1f20", 0.8, False, 1024),
            LIGHT: ("7d746c", "37322e", 0.8, False, 1024),
            GOLD: ("a07f3c", "42321a", 0.75, True, 1024),
            BLUE: ("923f3a", "3a1a17", 0.7, True, 1024),
        },
        "ffe2b0",
        "ffab66",
        "46ff5a",
    ),
    "heavy_freighter": (
        {
            IRON: ("555b5c", "202424", 0.85, False, 1024),
            LIGHT: ("7c8c94", "39444a", 0.75, False, 1024),
            GOLD: ("b8562a", "3a2118", 1.0, True, 1024),
            RUST: ("cc9a2c", "4b3916", 0.7, True, 1024),
        },
        "ffe2b0",
        "ffa65a",
        "46ff5a",
    ),
    "tycho_brahe": (
        {
            IRON: ("55585a", "1f2123", 0.8, False, 1024),
            LIGHT: ("7a706a", "322d2a", 0.8, False, 1024),
            GOLD: ("a98546", "49371a", 0.7, True, 1024),
            BLUE: ("a62a2c", "3d1413", 0.6, True, 1024),
        },
        "fff3dc",
        "ffc68a",
        "3bff52",
    ),
    "deliverance": (
        {
            IRON: ("6d6a68", "33231c", 0.95, False, 1024),
            RUST: ("7c5236", "2e1a11", 0.95, False, 1024),
            LIGHT: ("8d8a86", "433a35", 0.9, False, 1024),
            GOLD: ("a88a24", "433312", 0.9, True, 1024),
        },
        "fff3dc",
        "46ff86",
        "ffcf7a",
    ),
}


def panelling(size=1024, seed=2104):
    """Tileable plate layout: tone, seams, recessed slots, stains, drips and grain."""
    rng = np.random.default_rng(seed)
    tone, seam, slot = (np.zeros((size, size)) for _ in range(3))

    def cut(x, y, w, h):
        if (w > 230 or h > 230 or rng.random() < 0.62) and max(w, h) > 70:
            t = rng.uniform(0.34, 0.66)
            if w * rng.uniform(0.7, 1.3) > h:
                a = int(w * t)
                cut(x, y, a, h)
                cut(x + a, y, w - a, h)
            else:
                a = int(h * t)
                cut(x, y, w, a)
                cut(x, y + a, w, h - a)
            return
        # Slices are views, so the plate below edits the full maps in place.
        area = slice(y, y + h), slice(x, x + w)
        lines, holes = seam[area], slot[area]
        tone[area] = rng.normal(0, 1)
        lines[:2] = lines[:, :2] = 1
        lines[2, 2:] = lines[2:, 2] = -0.7
        if min(w, h) < 26:
            return
        for px in (6, w - 8):
            for py in (6, h - 8):
                holes[py : py + 2, px : px + 2] = 0.8
        roll = rng.random()
        if roll < 0.18:
            for i in range(9, h - 9, 6):
                holes[i : i + 3, 9:-9] = 0.85
        elif roll < 0.42:
            for _ in range(rng.integers(2, 6)):
                a, b = rng.integers(8, w - 12), rng.integers(8, h - 10)
                holes[b : b + 4, a : min(w - 6, a + rng.integers(6, 22))] = 0.95
        elif roll < 0.55:
            for i in (8, -9):
                lines[i, 8:-8] = lines[8:-8, i] = 0.8

    cut(0, 0, size, size)
    # Periodic value noise at falling scales supplies the stains.
    stain = np.zeros((size, size))
    for n in (3, 6, 12, 27, 64, 160):
        a = rng.normal(0, 1, (n, n))
        c = np.arange(size) * n / size
        i, t = c.astype(int), c % 1
        t = t * t * (3 - 2 * t)
        a = a[i] * (1 - t[:, None]) + a[(i + 1) % n] * t[:, None]
        stain += (a[:, i] * (1 - t) + a[:, (i + 1) % n] * t) / n**0.42
    stain = (stain - stain.mean()) / stain.std()
    # Two passes let the drips wrap over the border.
    drip, streak = np.zeros(size), np.zeros((size, size))
    feed = rng.random((size, size)) < 0.05
    for row in list(range(size)) * 2:
        drip = np.maximum(drip * 0.975, (seam[row] > 0.5) * feed[row])
        streak[row] = drip
    return tone, seam, slot, stain, streak, rng.normal(0, 1, (size, size))


def dress(paints, key):
    """Replace the stock maps with this hull's livery. All coats share two wear maps."""
    import bpy
    from tools.studio.capital import lamp
    from tools.studio.finishes import linear, rgb, texture

    coats, windows, plume, gem = LIVERY[key]
    tone, seam, slot, stain, streak, grain = panelling()
    dirt = np.clip(0.36 + 0.3 * stain + 0.1 * grain + 0.55 * streak, 0, 1)
    chips = np.clip((stain * 0.5 + grain * 0.55 + (seam != 0) * 1.3 - 2.05) * 1.7, 0, 0.8)

    def halve(values):
        return values.reshape(512, 2, 512, 2, 3).mean((1, 3))

    wear = {}
    for enamel, label in ((True, "Enamel wear"), (False, "Alloy wear")):
        if not any(coat[3] == enamel for coat in coats.values()):
            continue
        rough = 0.44 + 0.13 * (dirt - 0.4) + 0.03 * tone + 0.16 * slot - 0.08 * chips
        metal = (0.26 + 0.5 * chips if enamel else 0.6 - 0.18 * dirt) * (1 - slot * 0.6)
        wear[enamel] = texture(label, halve(np.stack([np.ones_like(tone), rough, metal], 2)), color=False)
    shade = 1 + 0.07 * tone + 0.03 * grain
    shade *= (1 - 0.52 * np.maximum(seam, 0)) * (1 + 0.16 * (seam < 0)) * (1 - 0.74 * slot)
    for name, (coat, grime, amount, enamel, size) in coats.items():
        soil, bare = (dirt * amount * 0.72)[:, :, None], (chips * amount)[:, :, None]
        albedo = np.array(rgb(coat)) * (1 - soil) + np.array(rgb(grime)) * soil
        albedo = (albedo * (1 - bare) + np.array([0.36, 0.34, 0.31]) * bare) * shade[:, :, None]
        tree = paints[name].node_tree
        shader = tree.nodes["Principled BSDF"]
        for node in list(tree.nodes):
            if node.type not in ("BSDF_PRINCIPLED", "OUTPUT_MATERIAL"):
                tree.nodes.remove(node)
        plating = tree.nodes.new("ShaderNodeTexImage")
        plating.image = texture(name + " plating", halve(albedo) if size == 512 else albedo)
        tree.links.new(plating.outputs[0], shader.inputs["Base Color"])
        surface = tree.nodes.new("ShaderNodeTexImage")
        surface.image = wear[enamel]
        split = tree.nodes.new("ShaderNodeSeparateColor")
        tree.links.new(surface.outputs[0], split.inputs[0])
        tree.links.new(split.outputs[1], shader.inputs["Roughness"])
        tree.links.new(split.outputs[2], shader.inputs["Metallic"])
    ink = paints[DARK].node_tree.nodes["Principled BSDF"]
    ink.inputs["Base Color"].default_value = (*linear(rgb("1c1f21")), 1)
    ink.inputs["Metallic"].default_value = 0.5
    ink.inputs["Roughness"].default_value = 0.52
    glow = paints[LAMP].node_tree.nodes["Principled BSDF"]
    for socket in ("Base Color", "Emission"):
        glow.inputs[socket].default_value = (*linear(rgb(windows)), 1)
    glow.inputs["Emission Strength"].default_value = 1.6
    lamp(paints[DRIVE], plume, 5)
    lamp(paints[GEM], gem, 4)
    for image in list(bpy.data.images):
        if not image.users:
            bpy.data.images.remove(image)

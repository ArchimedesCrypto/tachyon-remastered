"""Capital ship plating, machinery and drive finishes. Layout dimensions in metres."""

from math import dist
from random import Random

from . import bora_heavy, galspan
from .parts import Kit, offset, scaled

IRON = "Titanium"
LIGHT = "Ceramic"
DARK = "Ink"
OXIDE = "Brass"
GOLD = "Ochre"
BLUE = "Lagoon"


def export_channels(paints):
    # Blender 3.3 glTF reads Separate Color but silently drops Separate RGB.
    for paint in paints.values():
        tree = paint.node_tree
        for old in [n for n in tree.nodes if n.type == "SEPRGB"]:
            new = tree.nodes.new("ShaderNodeSeparateColor")
            new.location = old.location
            tree.links.new(old.inputs[0].links[0].from_socket, new.inputs[0])
            for a, b in zip(old.outputs, new.outputs):
                for target in [link.to_socket for link in a.links]:
                    tree.links.new(b, target)
            tree.nodes.remove(old)


def lamp(paint, code, strength):
    """Set both the unlit lens colour and the phosphor grid on a small emitter."""
    import bpy
    import numpy as np

    from .finishes import linear, rgb, texture

    shader = paint.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
    shader.inputs["Emission Strength"].default_value = strength
    node = shader.inputs["Emission"].links[0].from_node
    old = node.image
    y, x = np.mgrid[:64, :64]
    grid = 0.88 + 0.12 * np.cos(x * np.pi / 2) * np.cos(y * np.pi / 2)
    node.image = texture(paint.name + " grid", grid[:, :, None] * rgb(code))
    bpy.data.images.remove(old)


def dress_armour(paints, seed, bora=True, tint=None):
    """Weather the cladding and wire packed metal and roughness for Blender 3.3."""
    import bpy
    import numpy as np

    from .finishes import texture

    if bora:
        bora_heavy.weather(paints, seed, [])
    else:
        galspan.weather(paints, seed)

    # The capital ships have darker, more weathered armour than the fighter fleet.
    tint = tint or (
        {"Titanium": 0.76, "Ceramic": 0.74, "Brass": 0.81, "Ochre": 0.89}
        if bora
        else {"Ceramic": 0.81, "Titanium": 0.74, "Lagoon": (0.65, 0.62, 0.58)}
    )
    for name, factor in tint.items():
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        node = shader.inputs["Base Color"].links[0].from_node
        old = node.image
        pixels = np.empty(len(old.pixels), np.float32)
        old.pixels.foreach_get(pixels)
        values = pixels.reshape(*reversed(old.size), 4)[:, :, :3]
        node.image = texture(name + " armour", values * factor)
        bpy.data.images.remove(old)

    export_channels(paints)


def dress_hull(paints, seed, x, z, radius, pitch, squash=1, bora=True, *, plume=None, tint=None):
    """Register the burn pattern on the two aft-facing UV projections."""
    import bpy
    import numpy as np

    from .finishes import rgb, texture

    dress_armour(paints, seed, bora, tint)
    colors = (
        ("effff3", "bfffe2", "32ff78", "0de859", "027638")
        if bora else ("fff4bd", "ffd066", "ff8b18", "ff5004", "c42e02")
    )
    v, u = (np.mgrid[:512, :512] + 0.5) / 512 * pitch

    def wrap(a):
        return (a + pitch / 2) % pitch - pitch / 2

    d = (
        np.hypot(np.minimum(abs(wrap(u - x)), abs(wrap(u + x))), wrap(v - z) / squash)
        / radius
    )
    fire = np.stack(
        [np.interp(d, (0, 0.36, 0.68, 0.9, 1), c) for c in zip(*map(rgb, plume or colors))],
        axis=2,
    )
    shader = paints["Signal"].node_tree.nodes["Principled BSDF"]
    node = shader.inputs["Emission"].links[0].from_node
    old = node.image
    node.image = texture("Reactor plume", fire)
    bpy.data.images.remove(old)
    shader.inputs["Emission Strength"].default_value = 7


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class Dock(Kit):
    def __init__(self, fine, seed, heavy=False):
        super().__init__(fine)
        self.rng = Random(seed)
        self.heavy = heavy

    def panel(self, finish, corners, normal, depth=0.13, bevel=0):
        self.loft(
            finish,
            [[offset(p, scaled(normal, h)) for p in corners] for h in (-0.035, depth)],
            bevel,
        )

    def skin(self, finish, a, b, c, d, normal, pitch):
        """Lay staggered strakes on a ruled surface. Keep a narrow rebate around each tile."""
        w, length = (dist(a, b) + dist(c, d)) / 2, (dist(a, c) + dist(b, d)) / 2
        pitch *= 1.22 if self.heavy else 1
        nx = max(1, round(w / pitch))
        ny = max(1, round(length / (pitch * 1.35)))

        def patch(u, v, U, V):
            return [
                mix(mix(a, b, x), mix(c, d, x), y)
                for x, y in ((u, v), (U, v), (U, V), (u, V))
            ]

        for i in range(nx):
            cuts = (
                [0]
                + [(j + self.rng.uniform(-0.22, 0.22)) / ny for j in range(1, ny)]
                + [1]
            )
            for lo, hi in zip(cuts, cuts[1:]):
                u, U = i / nx + 0.04 / w, (i + 1) / nx - 0.04 / w
                v, V = lo + 0.05 / length, hi - 0.05 / length
                color = finish
                if finish in (IRON, LIGHT) and self.rng.random() < 0.21:
                    color = LIGHT if finish == IRON else IRON
                h = self.rng.uniform(0.09, 0.17)
                quad = patch(u, v, U, V)
                self.panel(
                    color,
                    quad,
                    normal,
                    h,
                    0.025 if not self.heavy and self.rng.random() < 0.21 else 0,
                )
                if min(w / nx, length / ny) < 1.45:
                    continue
                r = self.rng.random()

                def detail(mat, x, y, X, Y, depth):
                    face = patch(
                        u + (U - u) * x,
                        v + (V - v) * y,
                        u + (U - u) * X,
                        v + (V - v) * Y,
                    )
                    self.panel(mat, face, normal, h + depth)

                if r < 0.12 and finish != GOLD:
                    detail(DARK, 0.16, 0.18, 0.84, 0.8, 0.03)
                    for k in range(6):
                        detail(IRON, 0.19, 0.2 + k * 0.1, 0.81, 0.24 + k * 0.1, 0.09)
                elif r < 0.5:
                    detail(color, 0.06, 0.08, 0.67, 0.62, 0.065)
                    detail(DARK, 0.76, 0.12, 0.81, 0.42, 0.018)
                    detail(DARK, 0.86, 0.12, 0.91, 0.42, 0.018)
                elif r < 0.8:
                    for x in (0.06, 0.88):
                        detail(IRON, x, 0.07, x + 0.06, 0.16, 0.055)

    def hull(
        self,
        name,
        rows,
        finish=IRON,
        *,
        s=1,
        cut=0.24,
        cheek=None,
        side=None,
        deck=None,
        pitch=3.5,
    ):
        """Stations are (aft, inner edge, outer edge, bottom, top), mirrored by s."""
        self.group = name
        rings = []
        for y, left, right, low, high in rows:
            e = (right - left) * cut * 0.5
            f = (high - low) * cut
            rings.append(
                [
                    (s * x, y, z)
                    for x, z in (
                        (left + e, high),
                        (right - e, high),
                        (right, high - f),
                        (right, low + f),
                        (right - e, low),
                        (left + e, low),
                        (left, low + f),
                        (left, high - f),
                    )
                ]
            )
        self.loft(DARK if self.fine else finish, rings, 0 if self.heavy else 0.07)
        for i, (dx, dz, mat) in enumerate(
            (
                (0, 1, deck),
                (1, 1, cheek),
                (1, 0, side),
                (1, -1, None),
                (0, -1, None),
                (-1, -1, None),
                (-1, 0, side),
                (-1, 1, cheek),
            )
        ):
            normal = (s * dx, 0, dz)
            j = (i + 1) % 8
            hidden = i in (5, 6, 7) and rows[0][1] > 0
            if self.fine and not (self.heavy and (hidden or finish == DARK)):
                for a, b in zip(rings, rings[1:]):
                    self.skin(mat or finish, a[i], a[j], b[i], b[j], normal, pitch)
            elif (mat and mat != finish) or (self.fine and hidden and finish != DARK):
                # A continuous strip has no coincident bulkheads at station changes.
                self.loft(
                    mat or finish,
                    [
                        [
                            offset(r[k], scaled(normal, h))
                            for k, h in ((i, -0.035), (j, -0.035), (j, 0.13), (i, 0.13))
                        ]
                        for r in rings
                    ],
                )
        # Armoured end bulkheads set inside the black structural reveal.
        if self.fine:
            for ring, direction in ((rings[0], -1), (rings[-1], 1)):
                center = tuple(sum(axis) / 8 for axis in zip(*ring))
                self.panel(
                    finish,
                    [mix(center, p, 0.94) for p in ring],
                    (0, direction, 0),
                    0.09,
                    0.04,
                )

    def motor(self, x, y, z, r, squash=1):
        self.group = "Impulse bells"
        center = (x, y, z)
        self.lathe(
            IRON,
            center,
            "y",
            [
                (a * r, b * r)
                for a, b in ((-1.5, 1.12), (-0.5, 1.29), (0, 1.17), (0, 1), (-1, 0.95))
            ],
            36,
            squash=squash,
        )
        self.drum(
            DARK, (x, y - 0.37 * r, z), 1.02 * r, 0.11 * r, "y", count=48, squash=squash
        )
        self.drum(
            "Signal", (x, y - 0.22 * r, z), r, 0.18 * r, "y", count=48, squash=squash
        )
        if self.fine:
            for i in range(6):
                self.ring(
                    DARK if i % 2 else LIGHT,
                    (x, y - r * (0.09 + i * 0.15), z),
                    r * (1.24 + min(i, 3) * 0.03),
                    r * 1.1,
                    r * 0.082,
                    "y",
                    count=36,
                    squash=squash,
                )
            self.ring(
                IRON,
                (x, y - 0.1 * r, z),
                0.87 * r,
                0.84 * r,
                0.09 * r,
                "y",
                count=48,
                squash=squash,
            )

    def mast(self, x, y, z, h):
        self.group = "Aerials"
        for k in (-1, 0, 1):
            height = h * (1 if not k else 0.48)
            p = x + k * h * 0.16
            self.drum(IRON, (p, y, z + height * 0.5), h * 0.023, height, count=12)
            self.drum(
                LIGHT, (p, y, z + height * 0.13), h * 0.054, height * 0.4, count=12
            )
        if self.fine:
            for f in (0.55, 0.76, 0.89):
                self.box(IRON, (x, y, z + h * f), (h * (1 - f), 0.12, 0.12))
            self.drum("Drive", (x, y, z + h), 0.075, 0.14, count=8)

    def windows(self, x, y, z, w, h):
        self.group = "Observation gallery"
        self.box(DARK, (x, y, z), (w, 0.48, h))
        self.box("Glass", (x, y - 0.245, z), (0.95 * w, 0.14, h * 0.83))
        self.box("Pearl", (x, y - 0.26, z + h * 0.51), (w, 0.29, h * 0.12))
        n = round(w / 0.65) if self.fine else 3
        for i in range(n):
            self.box(
                "Drive",
                (x + w * ((i + 0.5) / n - 0.5) * 0.92, y - 0.33, z),
                (0.48 * w / n, 0.08, h * 0.29),
            )

    def battery(self, x, y, z, r):
        self.group = "Rotary batteries"
        self.drum(DARK, (x, y, z), r, 0.52, count=36)
        self.ring(IRON, (x, y, z + 0.26), r * 1.05, r * 0.83, 0.33, count=36)
        self.drum(LIGHT, (x, y, z + 0.38), r * 0.61, 0.61, count=24, bevel=0.1)
        for s in (-1, 1):
            self.drum(
                IRON,
                (x + s * r * 0.18, y - r * 0.74, z + 0.45),
                r * 0.095,
                r * 1.16,
                "y",
                count=12,
            )
            if self.fine:
                self.drum(
                    DARK,
                    (x + s * r * 0.18, y - r * 1.29, z + 0.45),
                    r * 0.128,
                    r * 0.23,
                    "y",
                    count=12,
                )
                self.box(
                    IRON,
                    (x + s * r * 0.44, y, z + 0.66),
                    (0.18 * r, 0.62 * r, 0.27),
                    0.05,
                )

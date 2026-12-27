"""Restage Job Board illustrations 7-11 with the project's independent geometry.

Every scene repeats the framing of the card it replaces: subject, pose, extent within
the picture, light side and the position of each cloud. Positions are fractions of the
frame measured from its lower left corner. No retail data is read.

blender -b --factory-startup --python-exit-code 1 \
    -P tools/studio/briefings_faithful_b.py -- OUTPUT [names...]
The destination is a new or empty staging directory. Use --samples 8 for proofs.
"""

import argparse
from math import cos, pi, radians, sin
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.glide.briefings import PICTURES
from tools.studio import briefing, briefings_faithful_a as cards, celestial, stage
from tools.studio.briefings_faithful_a import dim, fit_out, frame, hull_plates, linear, model, repaint
from tools.studio.briefings_faithful_a import Sky, slim, sun, turn
from tools.studio.parts import Kit
from tools.studio.scrub import strip_png_text


# Placement


def spot(scene, x, y, depth=0.0):
    return celestial.plane(scene, x, y, depth)[0]


def width(scene, depth=0.0):
    """World length of the picture's lower edge at a depth."""
    return celestial.plane(scene, 0.5, 0.5, depth)[1]


def aim(away):
    """Turn a model so that its Y axis points along `away`, with Z kept upright."""
    y = Vector(away).normalized()
    x = y.cross(Vector((0, 0, 1))).normalized()
    return Matrix((x, y, x.cross(y))).transposed().to_quaternion()


def place(root, where, size, rotation):
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = rotation
    root.location = where
    root.scale = (size,) * 3


def finish(part):
    return part.data.materials[0].name.partition(".")[0]


def twin(scene, name, meshes, swap=None):
    """Another placement of shared geometry. `swap` replaces materials by name."""
    root = stage.item(name, None, scene.collection)
    for mesh in meshes:
        copy = mesh.copy()
        scene.collection.objects.link(copy)
        copy.parent = root
        copy.matrix_local = mesh.matrix_local
        if swap and finish(mesh) in swap:
            copy.material_slots[0].link = "OBJECT"
            copy.material_slots[0].material = swap[finish(mesh)]
    return root


def build(scene, kit, lamps=None):
    """Realize a kit under one empty. `lamps` maps a finish to (colour, power)."""
    root = stage.item(kit.group, None, scene.collection)
    parts = fit_out(scene, root, kit)
    for name, (code, power) in (lamps or {}).items():
        glow = lamp(name, code, power)
        for part in parts:
            if finish(part) == name:
                part.data.materials[0] = glow
    return root, parts


# Shaders


def lamp(name, code, power=1.0):
    mat = bpy.data.materials.new(name)
    g = celestial.Shader(mat)
    g.wire(g.node("OutputMaterial").inputs[0], g.glow((*linear(code), 1), power))
    return mat


def unlit(obj):
    """Painted light belongs to the picture only and never falls on other parts."""
    for kind in ("shadow", "diffuse", "glossy", "transmission"):
        setattr(obj, "visible_" + kind, False)


class Cover(Sky):
    """The sky's cloud tools on a card that stands inside the scene."""

    def __init__(self, scene, name, box, depth, seed):
        left, bottom, right, top = box
        corners = [
            spot(scene, x, y, depth)
            for x, y in ((left, bottom), (right, bottom), (right, top), (left, top))
        ]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(corners, [], [(0, 1, 2, 3)])
        unlit(stage.item(name, mesh, scene.collection))
        mat = bpy.data.materials.new(name)
        mesh.materials.append(mat)
        celestial.Shader.__init__(self, mat)
        rng = Random(seed)
        window = self.node("TexCoord").outputs["Window"]
        self.flat = self.vector("MULTIPLY", window, (1, cards.HEIGHT / cards.WIDTH, 0))
        self.point = self.vector("ADD", self.flat, (rng.uniform(-9, 9), rng.uniform(-9, 9), 0))
        warp = self.node("TexNoise")
        self.wire(warp.inputs["Vector"], self.point)
        for socket, value in (("Scale", 9), ("Detail", 6), ("Roughness", 0.6)):
            warp.inputs[socket].default_value = value
        curl = self.vector("SUBTRACT", warp.outputs["Color"], (0.5, 0.5, 0.5))
        self.curl = self.vector("MULTIPLY", curl, (0.16, 0.16, 0))
        self.color = self.rgb("000000")

    def show(self, alpha):
        """Blend the painted colour over what lies behind."""
        clear = self.node("BsdfTransparent").outputs[0]
        self.wire(self.node("OutputMaterial").inputs[0], self.mix(alpha, clear, self.glow(self.color)))

    def add(self, power=1.0):
        join = self.node("AddShader")
        self.wire(join.inputs[0], self.node("BsdfTransparent").outputs[0])
        self.wire(join.inputs[1], self.glow(self.color, power))
        self.wire(self.node("OutputMaterial").inputs[0], join.outputs[0])


def spark(scene, where, energy, tint, size):
    data = bpy.data.lights.new("Local light", "POINT")
    data.energy, data.color, data.shadow_soft_size = energy, tint, size
    stage.item("Local light", data, scene.collection).location = where


def flare(scene, x, y, radius, depth, energy):
    """Drive bloom: a white core, a yellow shell and a wide, dark gold fringe."""
    ratio = cards.WIDTH / cards.HEIGHT
    box = (x - radius, y - radius * ratio, x + radius, y + radius * ratio)
    g = Cover(scene, "Drive bloom", box, depth, 5)
    reach = g.pool(x, y, radius, radius * ratio, soft=1.7, ragged=0.06)
    # The fringe is slightly streaked, so it reads as gas instead of a drawn disc.
    streak = g.op("ADD", 0.62, g.op("MULTIPLY", 0.76, g.noise(g.point, 42, 6, 0.7, 0.6)))
    heat = g.op("MULTIPLY", reach, streak)
    g.color = g.ramp(
        heat,
        [
            (0.0, linear("1c1002")),
            (0.14, linear("4c2e06")),
            (0.32, linear("a0680e")),
            (0.50, linear("e0a020")),
            (0.66, linear("ffd45c")),
            (0.80, linear("fff4d4")),
            (1.0, (1.12, 1.12, 1.1)),
        ],
    )
    g.show(g.op("MULTIPLY", heat, 3.0, True))
    spark(scene, spot(scene, x, y, depth - 0.8), energy, (1, 0.8, 0.5), 0.5)


def globe(scene, xy, diameter, depth, sunward, paint, night, haze, slope=1.25, lift=0.1):
    """A painted world. It is flattened towards the camera, but shaded as a true sphere."""
    centre, wide = celestial.plane(scene, *xy, depth)
    radius = diameter * wide / 2
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=1, location=centre)
    body = bpy.context.object
    body.name = "World"
    body.scale = (radius, radius * 0.2, radius)
    bpy.ops.object.shade_smooth()
    unlit(body)
    mat = bpy.data.materials.new("World")
    body.data.materials.append(mat)
    g = celestial.Shader(mat)
    normal = g.vector("NORMALIZE", g.node("TexCoord").outputs["Object"], (0, 0, 0))
    toward = g.vector("DOT_PRODUCT", normal, Vector(sunward).normalized())
    day = g.op("ADD", g.op("MULTIPLY", toward, slope), lift, True)
    facing = g.vector("DOT_PRODUCT", normal, (0, -1, 0))
    edge = g.op("POWER", g.op("SUBTRACT", 1, facing, True), 3.2)
    ground = paint(g, normal)
    dark = g.blend("MULTIPLY", ground, (*linear(night), 1))
    color = g.blend("MIX", dark, ground, day)
    color = g.blend("ADD", color, (*linear(haze), 1), g.op("MULTIPLY", edge, day))
    g.wire(g.node("OutputMaterial").inputs[0], g.glow(color))
    return centre, radius


def patches(g, point, scale, low, high, detail=9, roughness=0.62, twist=0.5):
    n = g.noise(point, scale, detail, roughness, twist)
    return g.op("DIVIDE", g.op("SUBTRACT", n, low), high - low, True)


# Slot 7: the ring course


def gate():
    """Twelve-sided training gate. Pairs of long tubes sit between four short lamps."""
    k = Kit(True)
    k.group = "Training gate"

    def at(degrees, r, y):
        return r * cos(radians(degrees)), y, r * sin(radians(degrees))

    def band(name, a, b, outer, inner, front, back, bevel=0.03, start=0.0, stop=1.0):
        rows = []
        for t in (start, stop):
            section = []
            for r, y in ((outer, front), (inner, front), (inner, back), (outer, back)):
                section.append(tuple(Vector(at(a, r, y)).lerp(Vector(at(b, r, y)), t)))
            rows.append(section)
        k.loft(name, rows, bevel)

    for i in range(12):
        a, b = 30 * i - 15, 30 * i + 15
        band("Rust brown", a, b, 10.2, 9.72, -0.5, 1.2, 0.06)
        band("Rust dark", a, b, 9.8, 8.8, -0.3, 0.9, 0.04)
        band("Rust brown", a, b, 8.9, 8.55, -0.42, 0.5, 0.04)
        # The sleeve behind the face carries a second, dimmer rim.
        band("Rust dark", a, b, 9.5, 9.1, 0.4, 2.9, 0.04)
        band("Rust brown", a, b, 9.6, 8.7, 2.5, 3.1, 0.06)
        for t in (0.0, 0.5):
            band("Rust brown", a, b, 9.2, 8.95, 0.6, 2.7, 0.03, t - 0.02, t + 0.05)
        if i % 3:
            start = 0.14 if i % 3 == 1 else 0.0
            stop = 0.86 if i % 3 == 2 else 1.0
            band("Lens", a, b, 9.5, 9.08, -0.72, -0.2, 0.06, start, stop)
            band("Spot lamp", a, b, 8.9, 8.56, 2.35, 3.0, 0.05, start, stop)
            for t in (0.33, 0.67):
                band("Rust bone", a, b, 10.28, 9.62, -0.58, 0.2, 0.03, t - 0.02, t + 0.02)
            continue
        band("Lens", a, b, 9.44, 9.12, -0.72, -0.2, 0.05, 0.31, 0.69)
        for t in (0.22, 0.78):
            band("Charred", a, b, 9.7, 8.85, -0.55, 0, 0.03, t - 0.04, t + 0.04)
        # Mitred clamps close the gap between the long tubes and the short lamp.
        for corner, d in ((a, -1), (b, 1)):
            block = ((10.3, -0.9), (8.5, -0.8), (8.5, 0.8), (10.3, 0.9))
            k.loft("Rust bone", [[at(corner + d * w, r, y) for r, y in block] for w in (-3.4, 2.6)], 0.08)
            for r0, r1 in ((10.1, 8.7), (8.7, 10.1)):
                k.beam(
                    "Rust dark", at(corner - 2.6 * d, r0, -0.93), at(corner + 1.8 * d, r1, -0.93), 0.2, 0.2, 0.03
                )
    return k


# Centre, outer radius, axis turned right, axis turned up. Nearest first.
COURSE = (
    (0.247, 0.569, 0.2450, 17, 0),
    (0.387, 0.527, 0.1100, 16, -5),
    (0.417, 0.513, 0.0640, 18, -10),
    (0.446, 0.488, 0.0430, 24, -18),
    (0.473, 0.462, 0.0345, 34, -26),
    (0.498, 0.440, 0.0330, 44, -30),
    (0.525, 0.415, 0.0310, 50, -32),
    (0.553, 0.390, 0.0290, 50, -30),
    (0.582, 0.363, 0.0258, 46, -26),
    (0.611, 0.342, 0.0250, 38, -20),
    (0.643, 0.325, 0.0242, 28, -10),
    (0.682, 0.320, 0.0236, 14, 0),
    (0.727, 0.321, 0.0230, 10, 4),
    (0.776, 0.331, 0.0220, 22, 10),
    (0.823, 0.347, 0.0212, 30, 18),
    (0.868, 0.370, 0.0204, 34, 24),
    (0.907, 0.400, 0.0196, 32, 28),
    (0.940, 0.440, 0.0188, 26, 30),
    (0.962, 0.484, 0.0180, 18, 30),
    (0.973, 0.530, 0.0168, 6, 28),
    (0.950, 0.500, 0.0100, -20, 0),
    (0.925, 0.452, 0.0092, -26, 0),
    (0.898, 0.412, 0.0088, -30, 0),
    (0.868, 0.378, 0.0084, -32, 0),
    (0.838, 0.343, 0.0080, -30, 0),
    (0.812, 0.314, 0.0076, -26, 0),
    (0.792, 0.288, 0.0074, -24, 0),
    (0.776, 0.262, 0.0070, -20, 0),
    (0.758, 0.236, 0.0068, -20, 0),
    (0.739, 0.212, 0.0066, -20, 0),
    (0.718, 0.194, 0.0064, -22, 0),
    (0.695, 0.181, 0.0062, -24, 0),
    (0.672, 0.169, 0.0060, -24, 0),
    (0.649, 0.154, 0.0058, -24, 0),
    (0.627, 0.136, 0.0056, -24, 0),
    (0.605, 0.117, 0.0054, -24, 0),
    (0.583, 0.098, 0.0053, -24, 0),
    (0.561, 0.077, 0.0052, -24, 0),
    (0.539, 0.056, 0.0050, -24, 0),
    (0.518, 0.036, 0.0049, -24, 0),
    (0.498, 0.017, 0.0048, -24, 0),
    (0.480, 0.000, 0.0046, -24, 0),
)


def halo(scene, centre, radius, lean, tilt):
    """The planet's ring system, drawn from radius fractions with real gaps."""
    s, c, fall = sin(radians(lean)), cos(radians(lean)), sin(radians(tilt))
    across, up = Vector((c, 0, s)), Vector((-s * fall, 0.2, c * fall))
    mat = bpy.data.materials.new("Ring ice")
    g = celestial.Shader(mat)
    split = g.node("SeparateXYZ")
    g.wire(split.inputs[0], g.node("TexCoord").outputs["UV"])
    line = g.node("CombineXYZ")
    g.wire(line.inputs[0], split.outputs[0])
    fine = g.noise(line.outputs[0], 26, 5, 0.75)
    color = g.ramp(
        fine,
        [
            (0.30, linear("2c2022")),
            (0.46, linear("54433c")),
            (0.58, linear("6e5a4e")),
            (0.74, linear("846c5c")),
        ],
    )
    # The left end lies further from the sun.
    shade = g.ramp(split.outputs[1], [(0.0, (0.62,) * 3), (0.42, (0.72,) * 3), (0.7, (1.05,) * 3)])
    color = g.blend("MULTIPLY", color, shade)
    alpha = g.op("ADD", 0.72, g.op("MULTIPLY", fine, 0.45), True)
    clear = g.node("BsdfTransparent").outputs[0]
    g.wire(g.node("OutputMaterial").inputs[0], g.mix(alpha, clear, g.glow(color)))
    count = 512
    for inner, outer in ((1.50, 1.58), (1.59, 2.20), (2.37, 2.56), (2.62, 2.66), (2.70, 2.78)):
        points, faces, coords = [], [], []
        for j in range(count):
            a = 2 * pi * j / count
            for r in (inner, outer):
                points.append(centre + (across * cos(a) + up * sin(a)) * r * radius)
                coords.append((r, 0.5 + 0.5 * cos(a)))
            i = 2 * j
            faces.append((i, i + 1, (i + 3) % (2 * count), (i + 2) % (2 * count)))
        mesh = bpy.data.meshes.new("Ring")
        mesh.from_pydata(points, [], faces)
        layer = mesh.uv_layers.new(name="Radius")
        for loop in mesh.loops:
            layer.data[loop.index].uv = coords[loop.vertex_index]
        mesh.materials.append(mat)
        unlit(stage.item("Ring", mesh, scene.collection))


def europa(scene):
    scene.camera.location.y = -34
    scene.camera.data.lens = 40
    scene.camera.data.clip_end = 20000
    sky = Sky(scene, 44, "04031c")
    sky.cloud((0.55, 0.92, 0.40, 0.30), "12164a", 0.6, 6, (0.36, 0.68))
    sky.cloud((0.24, 0.62, 0.34, 0.50), "0a0a34", 0.6, 5)
    sky.cloud((0.62, 0.72, 0.30, 0.34), "141a50", 0.7, 7, (0.38, 0.68))
    sky.cloud((0.42, 0.14, 0.30, 0.26), "181850", 0.7, 7, (0.38, 0.68))
    sky.cloud((0.70, 0.10, 0.44, 0.24), "080a30", 0.6, 5)
    sky.veil((0.93, 0.80, 0.18, 0.34), "010108", 1.3, 4, (0.2, 0.5))
    sky.veil((0.10, 0.08, 0.20, 0.22), "010108", 1.1, 5, (0.25, 0.55))
    sky.stars(15, 0.032, 0.32, 0.8, "a8a890")
    sky.finish("54483c", 0.5)

    def bands(g, normal):
        axis = Vector((-sin(radians(11.5)), -0.3, cos(radians(11.5)))).normalized()
        line = g.node("CombineXYZ")
        g.wire(line.inputs[2], g.vector("DOT_PRODUCT", normal, axis))
        wisp = g.vector("ADD", line.outputs[0], g.vector("MULTIPLY", normal, (0.04, 0.04, 0.04)))
        tones = ((0.28, "c89a48"), (0.45, "d8ac54"), (0.58, "e0b664"), (0.75, "e6c47c"))
        return g.ramp(g.noise(wisp, 7, 6, 0.6), [(at, linear(code)) for at, code in tones])

    centre, radius = globe(
        scene, (0.515, 0.508), 0.4, 6000, (0.80, -0.36, 0.48), bands, "15120c", "fff4d4", 1.35, -0.13
    )
    halo(scene, centre + Vector((0, 0, -0.13 * radius)), radius, 11.5, 15.2)
    # One small moon crosses the lit face.
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=48, ring_count=24, radius=width(scene, 2500) * 0.0145, location=spot(scene, 0.622, 0.53, 2500)
    )
    bpy.ops.object.shade_smooth()
    bpy.context.object.data.materials.append(stage.surface("Slate worn"))

    _, parts = build(scene, gate(), {"Lens": ("fff0a4", 2.3), "Spot lamp": ("b8947a", 0.65)})
    repaint(parts, {"Rust dark": ((1.0, 0.95, 0.9), 0.7, 1.0), "*": ((1.0, 0.94, 0.88), 0.7, 0.9)})
    middle = {"Lens": lamp("Mid tube", "fff0b4", 1.5), "Spot lamp": lamp("Mid rim", "8a7258", 0.6)}
    faded = {"Lens": lamp("Far tube", "b8a878", 0.55), "Spot lamp": lamp("Far rim", "6a5a48", 0.5)}
    distant = {"Rust brown": lamp("Distant gate", "a08a6c", 0.6)}
    eye = -scene.camera.location.y
    for i, (x, y, r, right, up) in enumerate(COURSE):
        depth = eye * COURSE[0][2] / r - eye
        root = twin(scene, f"Gate {i}", parts, None if i == 0 else middle if i == 1 else faded if i < 20 else distant)
        right, up = radians(right), radians(up)
        away = (sin(right), cos(right) * cos(up), sin(up))
        place(root, spot(scene, x, y, depth), r * width(scene, depth) / 10.2, aim(away))
    for part in parts:
        bpy.data.objects.remove(part)
    sun(scene, "Key", (0.6, -0.8, 0.5), 3.0, (1, 0.88, 0.72))
    sun(scene, "Fill", (-0.6, -0.7, 0.2), 1.2, (0.9, 0.85, 1))


# Slot 8: the training flight


def slab(k, name, outline, low, high, bevel=0.0, inset=1.0):
    """Plate between two height lists. `inset` draws its underside in."""
    cx, cy = (sum(p[i] for p in outline) / len(outline) for i in (0, 1))
    under = [(cx + (x - cx) * inset, cy + (y - cy) * inset, z) for (x, y), z in zip(outline, low)]
    k.loft(name, [under, [(x, y, z) for (x, y), z in zip(outline, high)]], bevel)


def boomcraft():
    """Flat, faceted fighter. Two detached blades reach far ahead of the nose.

    Drawn with the nose lamp at the origin and the drive at y = 1, then enlarged tenfold.
    """
    k = Kit(True)
    k.group = "Boom fighter"
    rng = Random(45)
    greebles = ("Pod shade", "Pod light", "Ash", "Pod steel")

    def deck(x, y):
        return 0.012 - 0.05 * abs(x) + 0.045 * y

    def sweep(x, y):
        return -0.03 - 0.10 * max(0, abs(x) - 0.5) - 0.03 * (y - 0.2)

    for s in (-1, 1):

        def tile(name, points, lift, bevel=0.002):
            low, high = ([deck(*p) + d for p in points] for d in (-0.02, lift))
            slab(k, name, [(s * x, y) for x, y in points], low, high, bevel)

        def blade(name, points, lift, thick, bevel=0.004):
            low, high = ([sweep(*p) + d for p in points] for d in (-thick, lift))
            slab(k, name, [(s * x, y) for x, y in points], low, high, bevel, 0.94)

        # Lower hull, then the deck with its white border, grille and stripe.
        rim = [(0.03, 0.0), (0.404, 0.296), (0.285, 0.715), (0.165, 0.83), (0.03, 0.86)]
        rim = [(s * x, y) for x, y in rim]
        edge = [-0.005, -0.02, 0.02, 0.03, 0.03]
        slab(k, "Pod shade", rim, [-0.09, -0.11, -0.10, -0.08, -0.09], edge, 0.006, 0.86)
        slab(k, "Hull white", rim, edge, [z + 0.012 for z in edge], 0.003)
        tile("Charred", [(0.05, 0.075), (0.36, 0.312), (0.27, 0.655), (0.13, 0.70), (0.10, 0.52)], 0.006)
        # The white stripe runs from the nose to the shoulder of the drive.
        tile("Hull white", [(0.04, 0.05), (0.13, 0.12), (0.195, 0.60), (0.125, 0.70), (0.09, 0.5)], 0.016)
        tile("Hull white", [(0.315, 0.29), (0.38, 0.312), (0.275, 0.69), (0.23, 0.675)], 0.014)
        tile("Hull white", [(0.17, 0.665), (0.28, 0.63), (0.262, 0.72), (0.17, 0.80)], 0.017)
        for i in range(17):
            y = 0.21 + 0.025 * i
            t = (y - 0.2) / 0.42
            near, far = 0.14 + 0.045 * t, 0.325 - 0.075 * t
            fin = [(near, y), (far, y + 0.012), (far, y + 0.023), (near, y + 0.011)]
            tile("Mono dark" if i % 3 else "Pod steel", fin, 0.012, 0)
        for _ in range(16):
            x, y = rng.uniform(0.17, 0.27), rng.uniform(0.24, 0.6)
            size = (rng.uniform(0.012, 0.04), rng.uniform(0.012, 0.05), 0.014)
            k.box(rng.choice(greebles), (s * x, y, deck(x, y) + 0.012), size, 0.002)
        # Side wall of the blunt wing.
        k.beam("Drum charcoal", (s * 0.05, 0.0, -0.03), (s * 0.395, 0.29, -0.045), 0.02, 0.05, 0.004)
        k.beam("Drum bright", (s * 0.03, -0.004, 0.0), (s * 0.404, 0.292, -0.012), 0.014, 0.014, 0.003)

        # Blade: a needle, a pale cap, a dark plated middle and a broad pale heel.
        k.beam("Pod light", (s * 0.724, -0.525, -0.045), (s * 0.68, -0.23, -0.04), 0.013, 0.013, 0.003)
        blade("Drum bright", [(0.655, -0.29), (0.70, -0.285), (0.722, 0.05), (0.565, 0.08)], 0.012, 0.03)
        blade("Pod steel", [(0.572, 0.06), (0.722, 0.03), (0.716, 0.38), (0.47, 0.40)], 0.008, 0.045)
        heel = [(0.49, 0.36), (0.715, 0.34), (0.70, 0.45), (0.56, 0.655), (0.40, 0.645), (0.435, 0.49)]
        blade("Drum bright", heel, 0.018, 0.06)
        blade("Hull white", [(0.545, 0.12), (0.585, 0.09), (0.515, 0.42), (0.47, 0.42)], 0.018, 0.02)
        for (x0, y0), (x1, y1) in (((0.62, 0.40), (0.55, 0.57)), ((0.68, -0.20), (0.665, 0.02)), ((0.50, 0.50), (0.60, 0.44))):
            # Seams follow the taper of the blade.
            z0, z1 = sweep(x0, y0) + 0.02, sweep(x1, y1) + 0.02
            k.beam("Mono dark", (s * x0, y0, z0), (s * x1, y1, z1), 0.008, 0.006, 0.001)
        for _ in range(26):
            x, y = rng.uniform(0.59, 0.69), rng.uniform(0.09, 0.33)
            w, d = rng.uniform(0.01, 0.035), rng.uniform(0.01, 0.05)
            blade(rng.choice(greebles), [(x, y), (x + w, y), (x + w, y + d), (x, y + d)], 0.014, 0.0, 0.001)
        # A short pylon ties the heel to the hull.
        k.beam("Charred", (s * 0.26, 0.56, -0.05), (s * 0.45, 0.58, -0.05), 0.12, 0.03, 0.006)

    # Sunken centre trench, then the drive barrel that rises from its end.
    trench = [(-0.05, 0.03), (0.05, 0.03), (0.10, 0.56), (-0.10, 0.56)]
    slab(k, "Mono dark", trench, [-0.02] * 4, [0.004, 0.004, 0.032, 0.032], 0.002)
    for i in range(12):
        y = 0.14 + 0.034 * i
        size = (0.08 + 0.09 * y, 0.02, 0.02)
        k.box("Rust plate" if i % 4 == 1 else "Charred", (0, y, 0.02 + 0.025 * y), size, 0.003)
    k.beam("Trim bone", (-0.018, 0.06, 0.018), (-0.03, 0.25, 0.026), 0.018, 0.016, 0.003)
    cradle = ((0.52, 0.09, 0.0, 0.05, 0.10), (0.93, 0.15, -0.05, 0.06, 0.03))
    k.loft("Pod shade", [[(-w, y, low), (w, y, low), (v, y, top), (-v, y, top)] for y, w, low, v, top in cradle], 0.01)

    def tube(name, rows, bevel=0.003):
        rings = []
        for y, r in rows:
            # The barrel dips towards the nozzle.
            z = 0.13 - 0.24 * (y - 0.5)
            turns = [2 * pi * i / 28 for i in range(28)]
            rings.append([(r * cos(a), y, z + r * sin(a)) for a in turns])
        k.loft(name, rings, bevel)

    tube("Drum bright", [(0.47, 0.012), (0.5, 0.034), (0.62, 0.058), (0.74, 0.07)])
    tube("Violet light", [(0.72, 0.072), (0.94, 0.076), (0.985, 0.066)])
    for y in (0.735, 0.86):
        tube("Pod steel", [(y, 0.077), (y + 0.012, 0.077)])
    k.box("Violet light", (0, 0.0, 0.0), (0.085, 0.03, 0.04), 0.008)
    k.box("Badge cross", (0, -0.014, 0.004), (0.058, 0.03, 0.036), 0.006)
    # Work in tens of units, where the shared finishes have their intended grain.
    for body in k.bodies.values():
        body.points[:] = [tuple(10 * v for v in p) for p in body.points]
    k.bodies = {(group, name, 10 * bevel): body for (group, name, bevel), body in k.bodies.items()}
    return k


# Poses solved from mirrored landmarks on the card. Rows give screen right and screen
# up in craft axes, then the scale in quarter widths, the nose lamp and the depth.
FLIGHT = (
    ((0.6056, 0.7768, 0.1731), (-0.5834, 0.2854, 0.7604), 1.5362, (0.3378, 0.3382), 0),
    ((0.2024, 0.9132, 0.3537), (-0.7548, -0.0846, 0.6505), 0.8239, (0.2255, 0.8171), 8),
    ((0.8945, 0.3309, 0.3006), (-0.1397, -0.3400, 0.9300), 0.8043, (0.7150, 0.8120), 16),
)


def combat(scene):
    sky = Sky(scene, 26, "000003")
    sky.cloud((0.24, 0.62, 0.62, 0.95), "13004c", 1.0, 2, (0.0, 0.35), ragged=0.4)
    sky.cloud((0.04, 0.70, 0.34, 0.50), "0c1058", 0.6, 4, (0.2, 0.7))
    sky.veil((0.10, 0.02, 0.34, 0.24), "000004", 0.9, 4, (0.1, 0.5))
    sky.stars(21, 0.06, 0.85, 0.8, "b4b4b4")
    sky.stars(8, 0.028, 0.45, 1.5, "b4b4ff")
    sky.finish("48484e", 0.55)

    def ground(g, normal):
        point = g.vector("ADD", normal, (3.1, 1.7, 5.2))
        rough = g.noise(point, 3.6, 10, 0.68, 0.5)
        tones = ((0.3, "4a4c4a"), (0.45, "747a74"), (0.58, "98a096"), (0.75, "c4cabc"))
        stone = g.ramp(rough, [(at, linear(code)) for at, code in tones])
        # The seas lie on the sunlit side, as on the card.
        sea = patches(g, g.vector("ADD", point, (1.4, 0, 2.6)), 2.6, 0.5, 0.56, 9, 0.62, 0.7)
        side = g.vector("DOT_PRODUCT", normal, (0.72, -0.2, -0.1))
        side = g.op("ADD", 0.1, g.op("MULTIPLY", 1.9, side), True)
        stone = g.blend("MIX", stone, (*linear("2a6474"), 1), g.op("MULTIPLY", sea, side))
        dust = patches(g, point, 5.5, 0.6, 0.7)
        stone = g.blend("MIX", stone, (*linear("a8946c"), 1), g.op("MULTIPLY", dust, 0.4))
        cloud = patches(g, g.vector("MULTIPLY", point, (1, 1, 1.7)), 4.2, 0.55, 0.78, 10, 0.68, 1.3)
        return g.blend("MIX", stone, (*linear("d4dcd2"), 1), g.op("MULTIPLY", cloud, 0.5))

    x, y, across = 0.730, 0.428, 0.499
    globe(scene, (x, y), across, 400, (0.78, -0.5, -0.36), ground, "444444", "b8c8c0", 1.15, 0.0)
    # Thin violet air shows beyond the lit limb only.
    air = Cover(scene, "Air", (0.35, -0.1, 1.05, 0.95), 700, 3)
    ratio = cards.WIDTH / cards.HEIGHT
    reach = across * 0.522
    shell = air.pool(x + 0.004, y - 0.004, reach, reach * ratio, soft=0.55, ragged=0)
    side = air.vector("DOT_PRODUCT", air.vector("SUBTRACT", air.flat, (x, y / ratio, 0)), (0.9, -0.4, 0))
    side = air.op("ADD", 0.15, air.op("MULTIPLY", 3, side), True)
    air.color = air.blend("MULTIPLY", air.rgb("4a34d0"), air.op("MULTIPLY", shell, side))
    air.add(2.0)

    _, parts = build(scene, boomcraft(), {"Badge cross": ("e01408", 1.0)})
    hull_plates([p for p in parts if finish(p) not in ("Badge cross", "Charred")], 1.6, 0.2)
    cream = (1.0, 0.985, 0.94)
    repaint(
        parts,
        {
            "Violet light": ((0.88, 1.0, 1.12), 0.5, 1.8),
            "Hull white": (cream, 0.45, 1.75),
            "Drum bright": (cream, 0.45, 1.5),
            "*": (cream, 0.45, 1.1),
        },
    )
    # The third craft shows its unlit belly, with light along the upper edges only.
    shade = {name: stage.surface("Oil black") for name in ("Pod shade", "Hull white", "Charred", "Mono dark")}
    for i, (right, up, size, nose, depth) in enumerate(FLIGHT):
        right, up = Vector(right).normalized(), Vector(up)
        up = (up - right * up.dot(right)).normalized()
        # Rows are screen right, away from the viewer and screen up.
        pose = Matrix((right, up.cross(right), up)).to_quaternion()
        root = twin(scene, f"Fighter {i}", parts, shade if i == 2 else None)
        place(root, spot(scene, *nose, depth), size * width(scene, depth) / 40, pose)
    for part in parts:
        bpy.data.objects.remove(part)
    flare(scene, 0.642, 0.497, 0.150, 5.5, 160)
    flare(scene, 0.408, 0.795, 0.062, 12, 30)
    flare(scene, 0.780, 0.710, 0.062, 24, 30)
    sun(scene, "Key", (-0.35, -0.6, 0.9), 3.6, (1, 0.98, 0.94))
    sun(scene, "Bounce", (0.7, -0.5, -0.2), 0.5, (0.8, 0.95, 1))
    sun(scene, "Rim", (0.45, 0.6, 0.8), 1.2, (1, 0.98, 0.94))


# Slot 9: the mine field


def bar(k, name, a, b, across, deep, bevel=0.0):
    """A strut measured across the picture and in depth, whatever its direction."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    side = axis.cross(Vector((0, 1, 0))).normalized() * across / 2
    back = side.cross(axis).normalized() * deep / 2
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    k.loft(name, [[tuple(p + side * i + back * j) for i, j in corners] for p in (a, b)], bevel)


def pane(k, name, points, thick, lift=0.0, bevel=0.0):
    """A thin plate through given points, facing the camera."""
    k.loft(name, [[(x, y - lift + d, z) for x, y, z in points] for d in (0, thick)], bevel)


def nearer(depth):
    return Vector((0, -depth, 0))


def vane(k, rng, points, face, u, trim=0.16, ribs=7):
    """Armoured sail: dark plate, metal edging and a ribbed blue absorber face."""
    sides = list(zip(points, points[1:] + points[:1]))
    pane(k, "Slate paint", points, 0.24 * u, 0, 0.03 * u)
    for a, b in sides:
        bar(k, "Violet steel", a + nearer(0.05 * u), b + nearer(0.05 * u), trim * u, 0.34 * u, 0.02 * u)
    pane(k, "Badge blue", face, 0.2 * u, 0.1 * u, 0.03 * u)
    p, q, r, s = face
    for i in range(ribs):
        t = (i + 0.5) / ribs
        a, b = p.lerp(q, t) + nearer(0.14 * u), s.lerp(r, t) + nearer(0.14 * u)
        bar(k, "Badge blue" if i % 2 else "Slate worn", a.lerp(b, 0.03), a.lerp(b, 0.97), 0.09 * u, 0.1 * u, 0.012 * u)
    centre = sum(points, Vector()) / len(points)
    for _ in range(46):
        # Small access boxes gather between the edge and the absorber.
        a, b = rng.choice(sides)
        start = a.lerp(b, rng.uniform(0.08, 0.92)).lerp(centre, rng.uniform(0.08, 0.3)) + nearer(0.06 * u)
        size = rng.uniform(0.05, 0.2) * u
        end = start + (b - a).normalized() * size * rng.uniform(1, 2.4)
        name = rng.choice(("Violet steel", "Slate worn", "Pod shade", "Mono dark"))
        bar(k, name, start, end, size, 0.16 * u, 0.01 * u)


def beamline(k, a, b, thick, name="Lens"):
    """A laser rail: a lit tube seated in a dark channel."""
    bar(k, "Slate worn", a, b, thick * 1.5, thick * 1.5, thick * 0.2)
    lift = nearer(thick * 0.5)
    bar(k, name, a.lerp(b, 0.03) + lift, b.lerp(a, 0.03) + lift, thick * 0.95, thick, thick * 0.2)


def mines(scene):
    sky = Sky(scene, 9, "000001")
    sky.stars(18, 0.05, 0.62, 1.2, "bccad0")
    # The cloud bank fills the upper right. Its lower edge falls from left to right.
    sky.cloud((0.30, 0.97, 0.24, 0.20), "2c3498", 1.1, 7, (0.28, 0.62), ragged=0.8)
    sky.cloud((0.35, 0.93, 0.10, 0.12), "9aa0ff", 0.8, 13, (0.36, 0.64), ragged=0.8)
    sky.cloud((0.14, 0.92, 0.06, 0.08), "7c88ff", 1.0, 17, (0.38, 0.62), ragged=0.8)
    sky.cloud((0.84, 0.76, 0.42, 0.44), "5654a4", 1.0, 7, (0.24, 0.66), ragged=0.7)
    sky.cloud((0.80, 0.70, 0.36, 0.34), "4c4c88", 0.8, 19, (0.38, 0.66), ragged=0.7)
    sky.cloud((0.68, 0.80, 0.22, 0.32), "8e6ea8", 0.85, 9, (0.28, 0.66), ragged=0.7)
    sky.cloud((0.68, 0.97, 0.16, 0.19), "ffcce8", 1.1, 9, (0.22, 0.62), ragged=0.6)
    sky.cloud((0.63, 0.63, 0.14, 0.13), "7c84f0", 0.8, 11, (0.3, 0.64), ragged=0.7)
    sky.cloud((0.95, 0.64, 0.09, 0.18), "a0a0ff", 0.9, 13, (0.34, 0.64), ragged=0.7)
    sky.cloud((0.95, 0.95, 0.10, 0.12), "7c84d8", 0.8, 11, (0.3, 0.62), ragged=0.7)
    sky.cloud((0.86, 0.84, 0.10, 0.28, 32), "a46a68", 1.2, 12, (0.32, 0.62), ragged=0.6)
    sky.veil((0.60, 0.51, 0.24, 0.08, -8), "02020e", 1.7, 9, (0.24, 0.52), ragged=0.7)
    sky.veil((0.83, 0.54, 0.20, 0.07, 12), "1a0c1c", 2.3, 12, (0.3, 0.58), ragged=0.7)
    sky.veil((0.91, 0.80, 0.09, 0.10, -30), "241830", 1.2, 12, (0.34, 0.6), ragged=0.7)
    sky.veil((0.78, 0.80, 0.34, 0.36), "1c1838", 0.7, 24, (0.52, 0.72), ragged=0.7)
    sky.cloud((0.80, 0.36, 0.36, 0.19, -20), "2834a0", 1.35, 7, (0.2, 0.58), ragged=0.6)
    sky.cloud((0.90, 0.38, 0.20, 0.15, -10), "6c74d4", 1.0, 11, (0.3, 0.64), ragged=0.7)
    sky.cloud((0.77, 0.43, 0.12, 0.09), "9098f8", 0.9, 17, (0.36, 0.64), ragged=0.7)
    sky.veil((0.80, 0.36, 0.34, 0.16, -20), "0c1048", 0.8, 21, (0.5, 0.7), ragged=0.7)
    for x, y, r, tone in (
        (0.89, 0.45, 0.034, "b4b4ff"),
        (0.95, 0.455, 0.028, "b4b4ff"),
        (0.96, 0.56, 0.036, "ffffff"),
        (0.145, 0.915, 0.026, "b4b4ff"),
        (0.68, 0.985, 0.09, "fff0ff"),
        (0.79, 0.53, 0.02, "b0b0ff"),
    ):
        sky.cloud((x, y, 1.4 * r, 1.9 * r), tone, 1.1, 24, (0.2, 0.6), soft=2.4, ragged=0.5)
    # Keep the lower left free of cloud, with a ragged diagonal boundary.
    sky.veil((0.36, 0.44, 0.24, 0.36), "000001", 2.2, 5, (0.05, 0.3), ragged=0.5)
    sky.veil((0.56, 0.02, 0.44, 0.26, -14), "000001", 2.4, 5, (0.0, 0.25), ragged=0.5)
    bank = sky.pool(0.85, 0.70, 0.5, 0.66, soft=0.3, ragged=0.2)
    sky.stars(13, 0.045, 0.4, 1.0, "bccad0", mask=sky.op("SUBTRACT", 1, bank, True))
    sky.finish("4c5070", 0.6)

    rng = Random(9)
    k = Kit(True)
    k.group = "Laser mine"

    def at(x, y, depth=0.0):
        return spot(scene, x, y, depth)

    def sheet(points, depth):
        return [at(x, y, depth) for x, y in points]

    # Big mine. Four frames leave the hub, and the two upper ones carry armoured sails.
    hub = at(0.377, 0.405)
    a, b = at(0.371, 0.764, -2), at(0.148, 0.352, -4)
    c, d, e = at(0.193, 0.230, -4), at(0.444, 0.186, -4), at(0.494, 0.243, -1)
    for tip in (a, b, c, d, e):
        bar(k, "Violet light", tip, hub, 0.2, 0.2, 0.03)
        # Each strut thickens where it joins the hub.
        bar(k, "Violet steel", hub, hub.lerp(tip, 0.3), 0.34, 0.34, 0.05)
        for t in (0.42, 0.56, 0.7, 0.84):
            bar(k, "Slate worn", hub.lerp(tip, t), hub.lerp(tip, t + 0.02), 0.27, 0.3, 0.02)
    beamline(k, a, a.lerp(b, 0.42), 0.26)
    bar(k, "Badge blue", a.lerp(b, 0.4), b, 0.34, 0.3, 0.04)
    bar(k, "Violet light", a.lerp(b, 0.42) + nearer(0.18), a.lerp(b, 0.75) + nearer(0.18), 0.1, 0.1, 0.02)
    beamline(k, b, c, 0.27)
    beamline(k, d, e, 0.22, "Spot lamp")

    def swept(points, lift):
        return [at(x, y, -lift - 9 * (0.377 - x)) for x, y in points]

    outline = (
        (0.243, 0.580),
        (0.283, 0.618),
        (0.318, 0.560),
        (0.336, 0.520),
        (0.368, 0.470),
        (0.377, 0.410),
        (0.340, 0.413),
        (0.272, 0.447),
        (0.200, 0.392),
        (0.165, 0.372),
        (0.205, 0.488),
    )
    face = ((0.241, 0.572), (0.290, 0.592), (0.300, 0.455), (0.186, 0.402))
    vane(k, rng, swept(outline, 1.4), swept(face, 1.5), 1, 0.13, 6)
    pane(k, "Badge blue", sheet(((0.290, 0.505), (0.355, 0.462), (0.372, 0.420), (0.305, 0.448)), -1.5), 0.2, 0.1, 0.03)
    bar(k, "Violet light", at(0.262, 0.512, -2.6), at(0.318, 0.462, -2.2), 0.14, 0.2, 0.03)
    # Right pair: a bright near sail over a second one that turns away into the dark.
    outline = (
        (0.415, 0.662),
        (0.440, 0.632),
        (0.468, 0.598),
        (0.497, 0.545),
        (0.516, 0.480),
        (0.517, 0.395),
        (0.498, 0.418),
        (0.485, 0.440),
        (0.455, 0.550),
    )
    face = ((0.455, 0.590), (0.488, 0.545), (0.505, 0.462), (0.478, 0.460))
    vane(k, rng, sheet(outline, 1.6), sheet(face, 1.5), 1, 0.12, 4)
    outline = (
        (0.411, 0.640),
        (0.427, 0.612),
        (0.462, 0.545),
        (0.482, 0.460),
        (0.476, 0.352),
        (0.446, 0.392),
        (0.425, 0.418),
        (0.392, 0.425),
        (0.374, 0.475),
        (0.357, 0.540),
        (0.364, 0.596),
    )
    face = ((0.366, 0.585), (0.430, 0.590), (0.474, 0.425), (0.388, 0.432))
    vane(k, rng, sheet(outline, -1.2), sheet(face, -1.3), 1, 0.13, 9)
    bar(k, "Violet light", at(0.415, 0.664, -1.6), at(0.462, 0.570, -1.6), 0.16, 0.2, 0.03)
    for name, y, r, size in (("Violet steel", -1.7, 0.42, 0.5), ("Slate worn", -1.95, 0.3, 0.5), ("Badge cross", -2.25, 0.1, 0.1)):
        k.drum(name, (hub.x, y, hub.z), r, size, "y", 0.03, 20)

    # Second mine, against the bright cloud, so its sails read as dark shapes.
    v = 0.52
    hub = at(0.747, 0.665)
    a, b, c = at(0.638, 0.647, -1), at(0.726, 0.541, -2), at(0.770, 0.598, -1)
    for tip in (a, b, c):
        bar(k, "Mono dark", hub, tip, 0.24 * v, 0.24 * v, 0.03 * v)
        bar(k, "Slate paint", hub, hub.lerp(tip, 0.4), 0.46 * v, 0.4 * v, 0.05 * v)
    beamline(k, a, b, 0.24 * v, "Tube")
    beamline(k, b, c, 0.22 * v, "Tube")
    outline = (
        (0.644, 0.728),
        (0.702, 0.788),
        (0.746, 0.795),
        (0.745, 0.700),
        (0.757, 0.665),
        (0.746, 0.655),
        (0.716, 0.695),
        (0.702, 0.728),
    )
    face = ((0.660, 0.734), (0.704, 0.780), (0.738, 0.782), (0.730, 0.708))
    vane(k, rng, sheet(outline, -0.6), sheet(face, -0.7), v, 0.18, 5)
    bar(k, "Charred", at(0.7435, 0.785, -1.1), at(0.7425, 0.705, -1.1), 0.42 * v, 0.2, 0.02)
    outline = (
        (0.752, 0.690),
        (0.766, 0.736),
        (0.804, 0.742),
        (0.818, 0.712),
        (0.818, 0.640),
        (0.800, 0.590),
        (0.786, 0.620),
        (0.770, 0.628),
        (0.755, 0.655),
    )
    face = ((0.764, 0.727), (0.808, 0.730), (0.812, 0.640), (0.764, 0.640))
    vane(k, rng, sheet(outline, -0.9), sheet(face, -1.0), v, 0.18, 6)
    bar(k, "Mono dark", at(0.788, 0.735), at(0.798, 0.772), 0.1 * v, 0.1 * v)

    # Third mine, far off at the edge of the cloud.
    w = 0.26
    hub = at(0.8195, 0.200)
    for x, y in ((0.7705, 0.205), (0.8195, 0.295), (0.866, 0.205), (0.795, 0.177), (0.845, 0.182)):
        bar(k, "Mono steel", hub, at(x, y), 0.2 * w, 0.3 * w, 0.02 * w)
    beamline(k, at(0.764, 0.190, -1), at(0.773, 0.158, -1), 0.2 * w, "Spot lamp")
    outline = ((0.767, 0.203), (0.796, 0.262), (0.817, 0.298), (0.812, 0.262), (0.819, 0.224), (0.8195, 0.196), (0.803, 0.212), (0.785, 0.213))
    face = ((0.784, 0.225), (0.800, 0.255), (0.814, 0.218), (0.806, 0.214))
    vane(k, rng, sheet(outline, 0), sheet(face, -0.1), w, 0.2, 3)
    outline = ((0.868, 0.203), (0.846, 0.257), (0.822, 0.298), (0.829, 0.262), (0.821, 0.224), (0.8195, 0.196), (0.836, 0.212), (0.853, 0.212))
    face = ((0.834, 0.250), (0.842, 0.250), (0.854, 0.220), (0.828, 0.215))
    vane(k, rng, sheet(outline, 0), sheet(face, -0.1), w, 0.2, 3)

    lamps = {
        "Lens": ("c4fff0", 1.15),
        "Spot lamp": ("8cc8c0", 0.8),
        "Tube": ("eaffff", 1.3),
        "Badge cross": ("c03060", 0.5),
    }
    _, parts = build(scene, k, lamps)
    hull_plates([p for p in parts if finish(p) not in (*lamps, "Charred")], 0.8, 0.45)
    blue = (0.8, 0.96, 1.2)
    repaint(
        parts,
        {
            "Badge blue": ((0.95, 1.12, 1.25), 0.95, 1.7),
            "Violet light": ((1.0, 0.94, 1.05), 1.0, 1.7),
            "Violet steel": ((1.0, 0.95, 1.0), 0.9, 1.3),
            "*": (blue, 0.8, 1.3),
        },
    )
    sun(scene, "Key", (-0.2, -0.8, 0.5), 3.4, (0.9, 0.95, 1))
    sun(scene, "Cloud", (0.8, 0.2, 0.6), 2.0, (0.75, 0.72, 1))


# Slot 10: the shipyard


def girder(k, rng, a, b, across, deep, name="Mono steel", plates=60):
    """Box beam with proud plates on the face towards the camera."""
    a, b = Vector(a), Vector(b)
    bar(k, name, a, b, across, deep, 0.05)
    axis = (b - a).normalized()
    side = axis.cross(Vector((0, 1, 0))).normalized()
    length = (b - a).length
    front = nearer(deep / 2)
    for s in (-0.46, 0.46):
        shift = side * across * s + front
        bar(k, "Mono light", a + shift, b + shift, across * 0.09, 0.14, 0.02)
    for _ in range(plates):
        size = rng.uniform(0.25, 1.5)
        wide = rng.uniform(0.08, 0.3) * across
        off = rng.uniform(-0.42, 0.42) * (across - wide)
        p = a + axis * rng.uniform(0, max(length - size, 0.1)) + side * off + front
        tone = rng.choice((name, name, name, "Ash", "Mono under"))
        bar(k, tone, p, p + axis * size, wide, rng.uniform(0.04, 0.14), 0.02)


def strip(k, a, b, across, count, gap, lines=2):
    """Broken rows of tube lights."""
    a, b = Vector(a), Vector(b)
    side = (b - a).normalized().cross(Vector((0, 1, 0))).normalized() * across
    for i in range(count):
        p, q = a.lerp(b, (i + gap / 2) / count), a.lerp(b, (i + 1 - gap / 2) / count)
        bar(k, "Charred", p, q, across * 1.6 * lines, 0.12, 0.02)
        pieces = max(2, int((q - p).length / 0.55))
        for j in range(lines):
            off = side * (j - (lines - 1) / 2) * 1.3 + nearer(0.1)
            for n in range(pieces):
                start, stop = p.lerp(q, n / pieces) + off, p.lerp(q, (n + 0.86) / pieces) + off
                bar(k, "Lens", start, stop, across * 0.62, 0.1, 0.02)


def tower(k, rng, scene, roof, base, depth, facade="Mono light", lift=1.6):
    """Extrude a roof outline downwards. Points higher in the picture lie further away."""
    low = min(y for _, y in roof)
    tall = width(scene, depth) * cards.HEIGHT / cards.WIDTH
    top, bottom = [], []
    for x, y in roof:
        # The point moves back along its line of sight, so its picture position holds.
        far = depth + (y - low) * tall * lift
        point = spot(scene, x, y, far)
        top.append(point)
        bottom.append(Vector((point.x, far, spot(scene, x, base + y - low, far).z)))
    k.loft("Mono dark", [[tuple(p) for p in row] for row in (bottom, top)], 0.04)
    n = len(roof)
    centre = sum(top, Vector()) / n

    def block(name, corners, z0, z1, bevel=0.02):
        k.loft(name, [[(p.x, p.y, p.z + z) for p in corners] for z in (z0, z1)], bevel)

    for i in range(n):
        a, b = top[i], top[(i + 1) % n]
        out = (b - a).cross(Vector((0, 0, 1))).normalized()
        if out.dot((a + b) / 2 - centre) < 0:
            out = -out
        if out.y > 0.1:
            continue
        drop = (a - bottom[i]).length
        # Left faces catch the light, right faces stay dark.
        light = out.x < 0.35
        columns = max(2, int((b - a).length / 0.34))
        along = (b - a) / columns
        for j in range(columns):
            style = rng.choice(("fin", "window", "window", "plain"))
            p = a + along * (j + 0.5)
            half = along * (0.31 if style == "fin" else 0.43)
            tone = "Mono under"
            if light:
                tone = facade if rng.random() < 0.72 else "Mono steel"
            proud = out * rng.uniform(0.05, 0.3)
            block(tone, [p - half + proud, p + half + proud, p + half - out * 0.05, p - half - out * 0.05], -drop, -0.05 - 0.2 * rng.random())
            if style != "window":
                continue
            half = half * 0.62
            for row in range(int(drop / 0.3)):
                z = -0.3 - 0.3 * row
                mark = "Frosted" if rng.random() < (0.10 if light else 0.03) else "Charred"
                skin = p + proud + out * 0.01
                block(mark, [skin - half, skin + half, skin + half - out * 0.05, skin - half - out * 0.05], z - 0.08, z + 0.05, 0)
        # Cornice and two lower string courses.
        for z, h in ((-0.02, 0.16), (-0.34 * drop, 0.1), (-0.68 * drop, 0.1)):
            block("Mono steel", [a + out * 0.36, b + out * 0.36, b - out * 0.1, a - out * 0.1], z - h, z + h)
    grain = max((b - a for a, b in zip(top, top[1:] + top[:1])), key=lambda v: v.length).normalized()
    for _ in range(46):
        # Roof plant lies in the plane of the roof and follows its longest side.
        i = rng.randrange(n)
        p = centre.lerp(top[i].lerp(top[(i + 1) % n], rng.random()), rng.uniform(0.05, 0.9))
        q = p + grain * rng.uniform(0.3, 1.8) * (1 if grain.dot(centre - p) > 0 else -1)
        tone = rng.choice(("Mono dark", "Mono under", "Mono steel", "Ash dark"))
        k.beam(tone, tuple(p), tuple(q), rng.uniform(0.1, 0.6), rng.uniform(0.06, 0.16), 0.02)


def dish(k, rng, centre, radius, squash=0.62):
    """Dished habitat seen almost edge on, with a stepped underside."""
    x, y, z = centre
    count = 40

    def ring(name, rows):
        rings = []
        for h, r in rows:
            turns = [2 * pi * i / count for i in range(count)]
            rings.append([(x + r * radius * cos(a), y + r * radius * sin(a), z + h * radius * squash) for a in turns])
        k.loft(name, rings, 0.03)

    ring("Mono under", [(-0.36, 0.55), (-0.12, 0.72), (0.0, 1.0)])
    ring("Mono steel", [(0.0, 1.0), (0.05, 1.0), (0.15, 0.74)])
    ring("Mono dark", [(0.15, 0.72), (0.24, 0.5), (0.29, 0.2)])
    for i in range(34):
        a = 2 * pi * (i + rng.random() * 0.5) / 34
        size = (0.34, 0.34, rng.uniform(0.2, 0.5) * squash)
        tone = rng.choice(("Mono light", "Mono dark", "Mono steel"))
        k.box(tone, (x + 0.98 * radius * cos(a), y + 0.98 * radius * sin(a), z - 0.02), size, 0.02, a)
    for i in range(26):
        a, r = rng.uniform(1.05 * pi, 1.95 * pi), rng.uniform(0.45, 0.72)
        top = z + (0.29 - 0.19 * r) * radius * squash
        k.box("Glow teal" if i % 3 else "Mono light", (x + r * radius * cos(a), y + r * radius * sin(a), top), (0.2, 0.2, 0.08), 0.01)


def lattice(k, rng, a, b, across, deep, bays):
    """Open truss with four chords and loose cargo on its near side."""
    a, b = Vector(a), Vector(b)
    side = (b - a).normalized().cross(Vector((0, 1, 0))).normalized() * across / 2
    back = nearer(-deep / 2)
    for i in (-1, 1):
        for j in (-1, 1):
            shift = side * i + back * j
            bar(k, "Mono steel", a + shift, b + shift, across * 0.16, across * 0.16)
    for n in range(bays):
        p, q = a.lerp(b, n / bays), a.lerp(b, (n + 1) / bays)
        s = side if n % 2 else -side
        bar(k, "Mono under", p + s - back, q - s - back, across * 0.13, across * 0.13)
        bar(k, "Mono under", p - s + back, q + s + back, across * 0.13, across * 0.13)
        if rng.random() < 0.6:
            tone = rng.choice(("Mono steel", "Mono dark", "Mono light"))
            stop = p.lerp(q, rng.uniform(0.4, 0.9))
            bar(k, tone, p - back, stop - back, across * rng.uniform(0.4, 1.1), across * 0.7, 0.02)


def fireball(scene, x, y, depth):
    """Rolling flame, brightest at the lower left, wrapped in rust-coloured smoke."""
    g = Cover(scene, "Fireball", (x - 0.16, y - 0.26, x + 0.17, y + 0.26), depth, 71)
    puff = g.noise(g.point, 26, 9, 0.66, 0.9)
    crisp = g.noise(g.point, 60, 6, 0.7, 0.4)
    lumps = g.op("ADD", g.op("MULTIPLY", puff, 0.65), g.op("MULTIPLY", crisp, 0.35))
    # Three overlapping lobes give the lopsided teardrop outline.
    body = 0.0
    for dx, dy, rx, ry, angle in (
        (0.000, -0.010, 0.108, 0.160, 28),
        (-0.035, -0.050, 0.080, 0.110, 10),
        (0.060, 0.035, 0.066, 0.100, 0),
    ):
        body = g.op("MAXIMUM", body, g.pool(x + dx, y + dy, rx, ry, turn=angle, soft=0.55, ragged=0.3))
    heat = g.op("ADD", g.op("MULTIPLY", body, 1.15), g.op("MULTIPLY", g.op("SUBTRACT", lumps, 0.53), 3.0))
    heat = g.op("MULTIPLY", heat, g.op("MULTIPLY", body, 5, True), True)
    core = g.pool(x - 0.022, y - 0.022, 0.088, 0.13, turn=30, soft=0.7, ragged=0.5)
    heat = g.op("ADD", g.op("MULTIPLY", heat, 0.72), g.op("MULTIPLY", core, 0.36), True)
    tones = (
        (0.0, "0c0604"),
        (0.18, "301810"),
        (0.34, "7c3c12"),
        (0.48, "c8641c"),
        (0.60, "f09428"),
        (0.73, "f4c838"),
        (0.88, "f2e864"),
        (1.0, "f0f4a8"),
    )
    g.color = g.ramp(heat, [(at, linear(code)) for at, code in tones])
    g.show(g.op("MULTIPLY", g.op("SUBTRACT", heat, 0.07, True), 6, True))
    jet = Cover(scene, "Jet", (0.22, 0.42, 0.36, 0.60), depth - 0.2, 72)
    streak = jet.pool(0.292, 0.508, 0.036, 0.022, turn=4, soft=0.8, ragged=0.25)
    jet.color = jet.blend("MULTIPLY", jet.rgb("c89cc0"), streak)
    jet.add(0.9)
    spark(scene, spot(scene, x + 0.02, y - 0.02, depth - 2.5), 1500, (1, 0.5, 0.16), 1.5)


def hangar(k, rng, at):
    """Block at the crown: a rusty lower face with deep bays under a louvred, lit roof."""
    front = [at(0.721, 0.886, -3), at(0.9336, 0.700, -6), at(0.988, 0.755, -5), at(0.738, 0.998, -2)]
    p, q, r, s = front
    pane(k, "Mono rust", front, 1.6, 0, 0.05)

    def on(u, v, out=0.0):
        return p.lerp(q, u).lerp(s.lerp(r, u), v) + nearer(out)

    for t0, t1 in ((0.05, 0.22), (0.27, 0.40), (0.50, 0.72), (0.76, 0.93)):
        pane(k, "Charred", [on(t0, 0.2, 0.05), on(t1, 0.2, 0.05), on(t1, 0.8, 0.05), on(t0, 0.8, 0.05)], 0.1)
        for v in (0.17, 0.83):
            bar(k, "Rust brown", on(t0 - 0.015, v, 0.15), on(t1 + 0.015, v, 0.15), 0.16, 0.3, 0.03)
        for u in (t0 - 0.01, t1 + 0.01):
            bar(k, "Rust brown", on(u, 0.15, 0.15), on(u, 0.85, 0.15), 0.14, 0.3, 0.03)
        for _ in range(16):
            u, v = rng.uniform(t0 + 0.01, t1 - 0.04), rng.uniform(0.24, 0.66)
            tone = rng.choice(("Mono steel", "Mono dark", "Rust brown", "Rust dark"))
            stop = on(u + 0.004, v + rng.uniform(0.06, 0.16), 0.2)
            bar(k, tone, on(u, v, 0.2), stop, rng.uniform(0.12, 0.5), 0.25, 0.02)
    for a, b, tone in ((p, q, "Rust brown"), (s, r, "Rust plate"), (p, s, "Rust plate"), (q, r, "Rust plate")):
        bar(k, tone, a + nearer(0.3), b + nearer(0.3), 0.42, 0.7, 0.05)
    roof = ((0.738, 0.998), (0.981, 0.782), (0.976, 0.905), (0.890, 1.0), (0.86, 1.06), (0.74, 1.06))
    pane(k, "Mono dark", [at(x, y, -1.4) for x, y in roof], 0.5)
    bar(k, "Mono steel", at(0.981, 0.775, -3.4), at(0.976, 0.905, -2), 0.36, 0.6, 0.04)
    bar(k, "Mono under", at(0.976, 0.905, -2), at(0.885, 1.01, -2), 0.3, 0.6, 0.04)
    # Louvres fan out from the crown, and light spills between them.
    for i in range(23):
        t = i / 22
        start = at(0.755 + 0.135 * t, 1.055, -1.9)
        stop = at(0.775 + 0.198 * t, 0.965 - 0.165 * t + 0.6 * max(0, t - 0.86), -3.2)
        bar(k, "Mono under", start, stop, 0.13, 0.5, 0.02)
    for x0, y0, x1, y1 in ((0.795, 1.02, 0.868, 0.925), (0.880, 1.0, 0.930, 0.89)):
        for i in range(8):
            start = at(x0 + 0.0095 * i, y0 - 0.0015 * i, -2.6)
            stop = at(x1 + 0.0072 * i, y1 + 0.003 * i, -3.6)
            # The streaks are longest in the middle of each group.
            reach = 0.62 + 0.36 * sin(pi * (i + 0.5) / 8)
            bar(k, "Bay lamp", start, start.lerp(stop, reach), 0.05 + 0.04 * sin(pi * i / 7), 0.08)
    k.box("Rust dark", tuple(at(0.780, 0.790, -1)), (1.5, 1.4, 1.0), 0.05)


# Roof outline, height of the base in the picture and depth of the nearest corner.
TOWERS = (
    (((0.392, 0.262), (0.412, 0.322), (0.598, 0.318), (0.606, 0.292), (0.545, 0.252), (0.420, 0.258)), 0.115, 9),
    (((0.424, 0.130), (0.424, 0.150), (0.545, 0.150), (0.545, 0.095), (0.478, 0.090)), -0.12, 8.5),
    (
        ((0.542, 0.205), (0.548, 0.250), (0.605, 0.290), (0.790, 0.275), (0.820, 0.240), (0.655, 0.152), (0.602, 0.196)),
        -0.12,
        5,
    ),
    (
        ((0.600, 0.085), (0.605, 0.140), (0.785, 0.200), (0.786, 0.168), (0.862, 0.145), (0.862, 0.085), (0.690, 0.050)),
        -0.14,
        2,
    ),
    (((0.682, 0.010), (0.700, 0.060), (0.862, 0.078), (0.935, 0.000), (0.760, -0.070)), -0.2, 0),
)


def convoy(scene):
    sky = Sky(scene, 10, "000002")
    sky.cloud((0.10, 0.62, 0.30, 0.50), "22387c", 0.9, 3.5, (0.1, 0.62), ragged=0.6)
    sky.cloud((0.24, 0.92, 0.20, 0.30), "26306c", 0.7, 3, (0.1, 0.6), ragged=0.6)
    sky.cloud((0.05, 0.30, 0.30, 0.34), "101c48", 0.9, 3, (0.1, 0.6), ragged=0.5)
    sky.veil((0.00, 0.99, 0.30, 0.31, 24), "6c5068", 1.4, 4, (0.05, 0.5), ragged=0.6)
    sky.veil((0.00, 1.02, 0.25, 0.29, 24), "bc8848", 1.7, 5, (0.05, 0.45), ragged=0.6)
    sky.stars(17, 0.03, 0.34, 1.5, "e0e0e0", mask=sky.pool(0.75, 0.45, 0.62, 0.9, soft=0.25, ragged=0.1))
    sky.finish("44403c", 0.45)

    rng = Random(10)
    k = Kit(True)
    k.group = "Shipyard"

    def at(x, y, depth=0.0):
        return spot(scene, x, y, depth)

    # Open gantry. All members meet at the joint behind the fireball.
    girder(k, rng, at(0.408, 1.06, -4), at(0.480, 0.585), 1.75, 2.2, plates=90)
    strip(k, at(0.383, 1.05, -5.4), at(0.446, 0.655, -1.4), 0.17, 7, 0.06)
    girder(k, rng, at(0.505, 0.575, 1), at(0.722, 0.895, 1), 2.5, 2.0, plates=110)
    girder(k, rng, at(0.755, 0.875, 5), at(0.525, 0.345, 5), 1.05, 1.2, "Mono under", 80)
    girder(k, rng, at(0.462, 0.565, -0.5), at(0.985, 0.182, -5), 2.35, 2.2, plates=170)
    strip(k, at(0.482, 0.512, -2.2), at(0.972, 0.148, -6.6), 0.2, 5, 0.13)
    girder(k, rng, at(0.530, 1.02, 3), at(0.700, 0.955, 3), 0.8, 1.0, "Mono under", 30)
    strip(k, at(0.545, 1.003, 2), at(0.670, 0.962, 2), 0.11, 5, 0.2)
    girder(k, rng, at(0.690, 0.970, 2), at(0.728, 0.885), 1.2, 1.6, plates=20)
    # The right column widens below its shoulder.
    column = (
        (0.899, 0.725),
        (0.940, 0.725),
        (0.943, 0.625),
        (0.972, 0.585),
        (0.988, 0.150),
        (0.955, 0.165),
        (0.905, 0.255),
    )
    pane(k, "Mono steel", [at(x, y, -4) for x, y in column], 2.4, 1.5, 0.06)
    girder(k, rng, at(0.923, 0.72, -4.2), at(0.930, 0.26, -5), 0.9, 2.6, plates=40)
    girder(k, rng, at(0.962, 0.57, -4.2), at(0.970, 0.20, -5), 0.75, 2.6, "Mono steel", 40)
    bar(k, "Mono light", at(0.9035, 0.72, -5.2), at(0.908, 0.27, -5.8), 0.3, 0.5, 0.03)
    girder(k, rng, at(0.770, 0.815, -1), at(0.905, 0.645, -3.5), 0.75, 1.0, plates=40)
    strip(k, at(0.797, 0.775, -2.2), at(0.888, 0.652, -4.4), 0.17, 2, 0.12)
    hangar(k, rng, at)

    # City deck below the gantry.
    for roof, base, depth in TOWERS:
        tower(k, rng, scene, roof, base, depth)
    strip(k, at(0.542, 0.258, 7), at(0.606, 0.290, 9), 0.1, 3, 0.12)
    strip(k, at(0.655, 0.157, 3.6), at(0.820, 0.238, 6.5), 0.1, 6, 0.12)
    # Lower pier with two blocks, a hanging cable truss and slender masts.
    girder(k, rng, at(0.205, 0.008, 7), at(0.475, 0.088, 10), 1.25, 1.4, "Mono under", 90)
    for roof, base in (
        (((0.192, 0.036), (0.200, 0.045), (0.255, 0.056), (0.262, 0.040), (0.215, 0.030)), -0.05),
        (((0.300, 0.075), (0.306, 0.086), (0.392, 0.108), (0.404, 0.092), (0.318, 0.068)), 0.02),
    ):
        tower(k, rng, scene, roof, base, 5, "Mono steel")
    lattice(k, rng, at(-0.02, 0.070, 14), at(0.430, 0.200, 16), 0.32, 0.5, 60)
    for x, y in ((0.036, 0.087), (0.095, 0.104), (0.160, 0.122), (0.225, 0.141), (0.280, 0.157), (0.380, 0.186)):
        k.box("Mono under", tuple(at(x, y, 13)), (0.44, 0.5, 0.5), 0.03)
    for a, b in (((0.090, 0.095), (0.078, 0.0)), ((0.366, 0.170), (0.355, 0.105)), ((0.330, 0.155), (0.332, 0.0))):
        lattice(k, rng, at(*a, 13), at(*b, 12), 0.24, 0.3, 12)
    # Two dishes on their arms.
    dish(k, rng, at(0.140, 0.293, 24), 0.142 * width(scene, 24))
    dish(k, rng, at(0.560, 0.358, 22), 0.125 * width(scene, 22))
    lattice(k, rng, at(0.185, 0.268, 22), at(0.258, 0.220, 18), 0.9, 1.2, 9)
    lattice(k, rng, at(0.250, 0.224, 17), at(0.420, 0.262, 14), 1.15, 1.2, 20)
    lattice(k, rng, at(0.470, 0.340, 18), at(0.680, 0.335, 18), 0.95, 1.2, 20)

    lamps = {
        "Lens": ("f4f8c8", 1.15),
        "Bay lamp": ("eef8a4", 1.5),
        "Frosted": ("e0e0c8", 0.7),
        "Glow teal": ("3c84c8", 0.9),
    }
    _, parts = build(scene, k, lamps)
    hull_plates([p for p in parts if finish(p) not in (*lamps, "Charred")], 2.6, 0.35)
    warm = (1.0, 0.99, 0.95)
    repaint(
        parts,
        {
            "Mono light": ((1.0, 0.96, 0.84), 0.6, 2.1),
            "Mono rust": (warm, 0.7, 0.75),
            "Rust brown": (warm, 0.6, 1.0),
            "*": (warm, 0.15, 0.8),
        },
    )

    fireball(scene, 0.383, 0.552, -7)
    dark = ((1.0, 0.85, 0.7), 0.4, 0.55)
    brown = ((1.0, 0.82, 0.62), 0.55, 0.9)
    for key, view, roll, box, depth, grade in (
        ("sable", (2, -1.2, 14), 96, (0.394, 0.50, 0.436, 0.64), -10, dark),
        ("cutlass", (-9, -4, 12), 14, (0.126, 0.60, 0.206, 0.69), -6, brown),
        ("cutlass", (-12, -3, 7), 2, (0.119, 0.46, 0.180, 0.52), -5, brown),
        ("cutlass", (-8, 9, 5), 0, (0.049, 0.45, 0.087, 0.50), -5, brown),
    ):
        root, meshes = model(key)
        repaint(meshes, {"*": grade})
        dim(meshes, ("Signal", "Drive"), 0.3)
        frame(scene, root, meshes, turn(scene, view, roll), box, depth)

    def water(g, normal):
        tones = ((0.38, "1c4c9c"), (0.52, "4c8cd8"), (0.62, "d8e8f4"))
        return g.ramp(g.noise(normal, 2.4, 7, 0.6, 0.8), [(at, linear(code)) for at, code in tones])

    globe(scene, (0.018, 0.413), 0.020, 60, (0.5, -0.7, 0.3), water, "304060", "80b0e0")
    sun(scene, "Key", (-0.75, -0.6, 0.35), 3.0, (1, 0.96, 0.86))
    sun(scene, "Top", (0.3, -0.3, 0.9), 0.9, (0.85, 0.92, 1))


# Slot 11: the hospital frigate

PALE = ((0.95, 0.97, 0.98), 0.15, 0.8)
RUST = ((1.0, 0.88, 0.76), 0.4, 0.42)
# Wreckage that can be told apart on the card: model, finish, centre and width.
WRECKAGE = (
    ("space_junk", PALE, 0.143, 0.220, 0.050),
    ("space_junk", PALE, 0.048, 0.245, 0.024),
    ("space_junk", PALE, 0.186, 0.385, 0.036),
    ("space_junk", PALE, 0.193, 0.330, 0.032),
    ("space_junk", RUST, 0.142, 0.365, 0.018),
    ("space_junk", RUST, 0.290, 0.342, 0.032),
    ("space_junk", RUST, 0.370, 0.268, 0.056),
    ("space_junk", PALE, 0.408, 0.178, 0.024),
    ("space_junk", PALE, 0.348, 0.315, 0.020),
    ("space_junk", PALE, 0.030, 0.300, 0.026),
    ("space_junk", RUST, 0.095, 0.224, 0.012),
    ("space_junk", PALE, 0.262, 0.166, 0.011),
    ("space_junk", RUST, 0.295, 0.055, 0.064),
    ("space_junk", RUST, 0.350, 0.045, 0.052),
    ("space_junk", RUST, 0.240, 0.058, 0.018),
    ("space_junk", RUST, 0.500, 0.060, 0.060),
    ("space_junk", RUST, 0.455, 0.145, 0.046),
    ("space_junk", PALE, 0.822, 0.476, 0.040),
    ("space_junk", PALE, 0.845, 0.400, 0.030),
    ("space_junk", RUST, 0.768, 0.320, 0.040),
    ("space_junk", PALE, 0.856, 0.292, 0.028),
    ("asteroid_brown", RUST, 0.900, 0.298, 0.044),
    ("space_junk", PALE, 0.922, 0.222, 0.050),
    ("asteroid_brown", RUST, 0.880, 0.188, 0.046),
    ("asteroid_brown", RUST, 0.955, 0.275, 0.050),
    ("asteroid_brown", RUST, 0.915, 0.098, 0.062),
    ("space_junk", RUST, 0.905, 0.040, 0.070),
    ("asteroid_brown", RUST, 0.985, 0.160, 0.060),
    ("space_junk", RUST, 0.990, 0.265, 0.042),
    ("space_junk", RUST, 0.965, 0.070, 0.056),
    ("asteroid_brown", RUST, 0.845, 0.020, 0.040),
    ("space_junk", PALE, 0.800, 0.160, 0.024),
    ("space_junk", RUST, 0.725, 0.020, 0.036),
)


def debris(scene):
    rng = Random(4)
    pieces = list(WRECKAGE)
    for i in range(16):
        # A thin line of scrap trails off to the left of the drives.
        t = i / 15
        y = 0.525 + 0.05 * t + rng.uniform(-0.012, 0.012)
        pieces.append(("space_junk", RUST, 0.016 + 0.122 * t, y, rng.uniform(0.008, 0.017)))
    for _ in range(60):
        x = rng.choice((rng.uniform(0.0, 0.5), rng.uniform(0.76, 1.0)))
        y = rng.uniform(0.0, 0.30 if x < 0.5 else 0.42) ** 1.15
        key = rng.choice(("space_junk", "asteroid_brown"))
        grade = RUST if key != "space_junk" or rng.random() < 0.66 else PALE
        pieces.append((key, grade, x, y, rng.uniform(0.003, 0.010)))
    stock = {}
    for i, (key, grade, x, y, size) in enumerate(pieces):
        if (key, grade) not in stock:
            root, meshes = model(key)
            repaint(meshes, {"*": grade})
            dim(meshes, ("Signal", "Drive"), 0.0)
            stock[key, grade] = root, meshes
        copy = twin(scene, f"Scrap {i}", stock[key, grade][1])
        view = tuple(rng.uniform(-1, 1) for _ in range(3))
        pose = turn(scene, view, rng.uniform(-180, 180))
        frame(scene, copy, list(copy.children), pose, (x - size / 2, y, x + size / 2, y), rng.uniform(16, 40))
    for root, meshes in stock.values():
        for part in (*meshes, root):
            bpy.data.objects.remove(part)
    # A burst ring frame and one blue beacon tumble below the ship.
    k = Kit(True)
    k.group = "Ring frame"
    for i in range(18):
        a = 2 * pi * i / 18
        k.beam("Rail tan", (3 * cos(a), 0, 3 * sin(a)), (4 * cos(a + 0.1), 0, 4 * sin(a)), 0.4, 0.4, 0.05)
        b = a + 0.35
        k.beam("Rust brown", (3.1 * cos(a), 0.2, 3.1 * sin(a)), (3.1 * cos(b), 0.2, 3.1 * sin(b)), 0.2, 0.3, 0.03)
    root, parts = build(scene, k)
    repaint(parts, {"*": ((1, 0.85, 0.7), 0.6, 0.5)})
    frame(scene, root, parts, turn(scene, (0.3, -1, 0.3), 0), (0.128, 0.05, 0.178, 0.05), 14)
    size = width(scene, 14)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=size * 0.0045,
        minor_radius=size * 0.0012,
        location=spot(scene, 0.811, 0.190, 14),
        rotation=(pi / 2, 0, 0),
    )
    bpy.context.object.data.materials.append(lamp("Beacon", "3850d8", 1.2))


def rescue(scene):
    sky = Sky(scene, 11, "000002")
    sky.cloud((0.01, 0.68, 0.24, 0.36), "464478", 0.85, 5, (0.25, 0.66), ragged=0.7)
    sky.cloud((0.00, 0.76, 0.14, 0.12, -14), "8480bc", 0.7, 7, (0.28, 0.64), ragged=0.7)
    sky.cloud((0.04, 0.96, 0.22, 0.14), "4a3850", 0.6, 7, (0.25, 0.64), ragged=0.7)
    sky.cloud((0.30, 0.96, 0.30, 0.18, 10), "2c2a52", 0.9, 5, (0.25, 0.64), ragged=0.7)
    sky.cloud((0.40, 0.91, 0.16, 0.05, 26), "5c5894", 0.7, 7, (0.28, 0.64), ragged=0.5)
    sky.cloud((0.22, 0.48, 0.26, 0.22), "12184a", 0.8, 5, (0.25, 0.64), ragged=0.7)
    sky.stars(16, 0.03, 0.32, 1.7, "f0f0ff")
    sky.finish("34343c", 0.28)

    # A closer camera swells the bow, as in the old picture.
    scene.camera.location.y = -44
    scene.camera.data.lens = 39.8
    root, meshes = model("haven")
    # Three blast hoods stand over the engine block.
    k = Kit(True)
    k.group = "Blast hoods"
    for x, y, size in ((-2.4, 20.0, 0.78), (-2.6, 17.2, 0.85), (0.8, 18.4, 0.95)):
        rows = [(0.0, 2.0), (0.9, 1.86), (1.9, 1.4), (2.6, 0.8), (2.85, 0.25)]
        k.lathe("Drum bright", (x, y, 4.2), "z", [(h * size, r * size) for h, r in rows], 40, 0.02, False)
    meshes += fit_out(scene, root, k)
    slim(meshes, 1.22, 1, 1.32)
    repaint(
        meshes,
        {
            "Vermilion": ((0.95, 0.42, 0.4), 1.0, 0.75),
            "Ochre": ((1, 0.8, 0.5), 1.0, 0.8),
            "Drum bright": ((1.0, 0.99, 0.95), 0.35, 0.8),
            "*": ((1.0, 0.99, 0.95), 0.35, 1.15),
        },
    )
    dim(meshes, ("Signal", "Drive"), 0.15)
    frame(scene, root, meshes, turn(scene, (-18, -15, 9), 4), (0.115, 0.055, 0.800, 0.925))
    debris(scene)
    sun(scene, "Key", (-0.72, -0.72, -0.05), 5.4, (1, 0.98, 0.94), 1)
    sun(scene, "Top", (0.3, 0.2, 0.9), 0.35, (0.8, 0.85, 1))


# Shared parts. The later briefing and news builders import these.


def paint(name, color, metallic=0.5, power=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    inputs = mat.node_tree.nodes["Principled BSDF"].inputs
    inputs["Base Color"].default_value = (*color, 1)
    inputs["Metallic"].default_value = metallic
    inputs["Roughness"].default_value = 0.32
    inputs["Emission"].default_value = (*color, 1)
    inputs["Emission Strength"].default_value = power
    return mat


def beam(collection, a, b, width, height, material, rotation=None):
    """Box section along a local Y axis, with chamfered edges."""
    a, b = Vector(a), Vector(b)
    mesh = bpy.data.meshes.new(material.name)
    w, h, d = width / 2, height / 2, (a - b).length / 2
    mesh.from_pydata(
        [(x, y, z) for z in (-h, h) for y in (-d, d) for x in (-w, w)],
        [],
        [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)],
    )
    obj = stage.item(material.name, mesh, collection)
    obj.location = (a + b) / 2
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rotation or (b - a).to_track_quat("Y", "Z")
    mesh.materials.append(material)
    obj.modifiers.new("Edge", "BEVEL").width = min(w, h, d) * 0.18
    return obj


def fleet(key):
    """Import once, sharing geometry and embedded maps between all instances."""
    root, meshes = briefing.model(key)
    bpy.context.view_layer.update()
    if key == "kite":
        for anchor in list(root.children):
            if anchor.name.startswith("anchor.exhaust."):
                briefing.plume(anchor, 2.6, 0.43)
    group = bpy.data.collections.new(key)
    points = [obj.matrix_world @ v.co for obj in meshes for v in obj.data.vertices]
    extent = max(max(p[i] for p in points) - min(p[i] for p in points) for i in range(3))
    for obj in [root, *root.children_recursive]:
        group.objects.link(obj)
        for owner in list(obj.users_collection):
            if owner != group:
                owner.objects.unlink(obj)
    return group, extent


def instance(scene, asset, xy, diameter, depth, view, roll):
    group, extent = asset
    obj = stage.item(group.name, None, scene.collection)
    obj.instance_type = "COLLECTION"
    obj.instance_collection = group
    obj.location, span = celestial.plane(scene, *xy, depth)
    obj.scale = (span * diameter / extent,) * 3
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = (
        Quaternion((0, 1, 0), radians(roll))
        @ scene.camera.rotation_euler.to_quaternion()
        @ (-Vector(view)).to_track_quat("-Z", "Y").inverted()
    )
    return obj


def tint(names, color, amount):
    """Keep the surface maps and adjust their paint for the lighting of the shot."""
    for name in names:
        mat = bpy.data.materials[name]
        graph = mat.node_tree
        socket = next(n for n in graph.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
        node = graph.nodes.new("ShaderNodeMixRGB")
        node.inputs[0].default_value = amount
        node.inputs[2].default_value = (*color, 1)
        if socket.links:
            graph.links.new(socket.links[0].from_socket, node.inputs[1])
        else:
            node.inputs[1].default_value = socket.default_value
        graph.links.new(node.outputs[0], socket)


def burst(scene, xy, diameter, depth, energy, orange=False):
    """Ragged plasma front with radial ejecta and a local light on nearby hulls."""
    center, span = celestial.plane(scene, *xy, depth)
    bpy.ops.mesh.primitive_plane_add(size=span * diameter, location=center, rotation=(pi / 2, 0, 0))
    face = bpy.context.object
    face.visible_shadow = False
    mat = paint("Detonation", (1, 0.2, 0.01))
    face.data.materials.append(mat)
    g = celestial.Shader(mat)
    p = g.vector("SUBTRACT", g.node("TexCoord").outputs["UV"], (0.5, 0.5, 0))
    length = g.node("VectorMath")
    length.operation = "LENGTH"
    g.wire(length.inputs[0], p)
    r = length.outputs["Value"]
    direction = g.vector("NORMALIZE", p, (0, 0, 0))
    rays = g.op("POWER", g.noise(direction, 24 if orange else 14, 3, 0.65), 6)
    fire = g.noise(p, 14 if orange else 8, 7, 0.69, 0.42)
    edge = g.op("ADD", g.op("MULTIPLY", fire, 0.37), g.op("MULTIPLY", rays, 1.2))
    heat = g.op("SUBTRACT", edge, r, True)
    rgb = g.ramp(
        heat,
        [
            (0, (0, 0, 0)),
            (0.025, (0.16, 0.006, 0)),
            (0.084, (1, 0.135, 0.002)),
            (0.14, (1, 0.55, 0.04)),
            (0.21, (1, 0.96, 0.62)),
        ],
    )
    if orange:
        rgb = g.blend("MULTIPLY", rgb, (1, 0.38, 0.12, 1))
    fade = g.op("SUBTRACT", 1, g.op("MULTIPLY", 2, r), True)
    add = g.node("AddShader")
    g.wire(add.inputs[0], g.node("BsdfTransparent").outputs[0])
    g.wire(add.inputs[1], g.glow(rgb, g.op("MULTIPLY", 12, fade)))
    g.wire(g.node("OutputMaterial").inputs[0], add.outputs[0])
    lamp = bpy.data.lights.new("Flash", "POINT")
    lamp.color = (1, 0.24, 0.028)
    lamp.energy = energy
    lamp.shadow_soft_size = 1.2
    stage.item("Flash", lamp, scene.collection).location = center


def gantry(scene, a, b, width, count):
    """A pair of plated rails with alternating braces, service lights and clamps."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    up = axis.cross(Vector((0, -1, 0))).normalized()
    c = scene.collection
    steel, dark, trim, lamp = [bpy.data.materials[k] for k in ("Steel", "Graphite", "Safety", "Strip")]
    for s in (-1, 1):
        offset = up * (s * width * 0.46)
        beam(c, a + offset, b + offset, width * 0.21, width * 0.21, steel)
    for j in range(count):
        p = a.lerp(b, j / count)
        q = a.lerp(b, (j + 1) / count)
        offset = up * ((-1) ** j * width * 0.46)
        beam(c, p + offset, q - offset, width * 0.115, width * 0.115, dark)
        for s in (-1, 1):
            anchor = p + offset * s
            beam(
                c,
                anchor - axis * 0.14,
                anchor + axis * 0.14,
                width * 0.29,
                width * 0.29,
                trim if j % 4 == 0 else dark,
            )
            rail = anchor - Vector((0, width * 0.115, 0))
            beam(c, rail + axis * 0.18, rail + axis * 0.56, 0.056, 0.056, lamp)


SCENES = {f.__name__: f for f in (europa, combat, mines, convoy, rescue)}


def render(key, folder, samples):
    output = folder / (key + ".png")
    if output.exists():
        raise FileExistsError(output)
    _, cards.WIDTH, cards.HEIGHT = next(spec for spec in PICTURES.values() if spec[0] == key)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, cards.WIDTH, samples, "OPTIX")
    scene.render.resolution_y = cards.HEIGHT
    scene.render.use_stamp = False
    scene.cycles.transparent_max_bounces = 24
    # Palettes are given as display colours, so keep the display transform neutral.
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    camera = scene.camera
    camera.location = (0, -74, 0)
    camera.data.lens = 67
    camera.data.shift_y = 0
    camera.data.clip_end = 2048
    SCENES[key](scene)
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)
    output.write_bytes(strip_png_text(output.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--samples", type=int, default=80)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.folder.mkdir(parents=True, exist_ok=True)
    for key in args.names or SCENES:
        if key not in SCENES:
            parser.error("Unknown plate " + key)
        render(key, args.folder.resolve(), args.samples)

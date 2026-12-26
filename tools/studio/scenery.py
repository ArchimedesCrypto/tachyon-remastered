"""E11 industrial coatings and fractured, octahedrally mapped stone."""

from math import copysign, dist, exp, hypot, sin
from random import Random

from .capital import export_channels
from .parts import Kit, offset, scaled


def industrial(paints):
    import bpy
    import numpy as np
    from .finishes import freight_paint, linear, rgb, texture

    export_channels(paints)
    for name, code in (
        ("Titanium", "696c6a"),
        ("Ochre", "bf8426"),
        ("Vermilion", "626041"),
    ):
        if name not in paints:
            continue
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        base = shader.inputs["Base Color"].links[0].from_node
        channels = shader.inputs["Metallic"].links[0].from_node
        mr = channels.inputs[0].links[0].from_node
        coat, wear = freight_paint(code)
        # Build up burnt oxide in the roughest patches of paint.
        rust = np.clip((wear[:, :, 1:2] - 0.43) * 4, 0, 0.9)
        coat = coat * (1 - rust) + rust * np.array(rgb("503727"))
        if name == "Titanium":
            wear[:, :, 2] = 0.84 - rust[:, :, 0] * 0.5
        for node, values, color in ((base, coat, True), (mr, wear, False)):
            old = node.image
            node.image = texture(
                name + (" patina" if color else " wear"), values, color=color
            )
            bpy.data.images.remove(old)

    for key, code in (("Drive", "28ed76"), ("Signal", "ff930e")):
        if key not in paints:
            continue
        shader = paints[key].node_tree.nodes["Principled BSDF"]
        lamp = shader.inputs["Emission"].links[0].from_node
        old = lamp.image
        y, x = np.mgrid[:32, :32]
        cells = 0.82 + 0.18 * np.cos(x * np.pi / 2) * np.cos(y * np.pi / 2)
        lamp.image = texture(key + " lens", cells[:, :, None] * rgb(code))
        bpy.data.images.remove(old)
        shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        strength = shader.inputs["Emission Strength"]
        strength.default_value = 5
        if "Signal" in paints:
            # Opposed flashes in the editable scene. Static profile exports frame one.
            for frame, value in ((1, 5), (4, 10), (8, 0.3), (21, 0.3), (25, 5)):
                strength.default_value = value if key == "Signal" else 10.3 - value
                strength.keyframe_insert(data_path="default_value", frame=frame)
            for curve in paints[key].node_tree.animation_data.action.fcurves:
                curve.modifiers.new("CYCLES")
                for point in curve.keyframe_points:
                    point.interpolation = "LINEAR"


def unit(p):
    return scaled(p, 1 / hypot(*p))


def rock(fine, seed, radii, impacts):
    """Share edge midpoints, including across the UV cuts. Far is a subset of near."""
    points = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    faces = [(i, (i + 1) % 4, 4) for i in range(4)] + [
        ((i + 1) % 4, i, 5) for i in range(4)
    ]
    rng = Random(seed)
    for _ in range(6 if fine else 5):
        edges = {}

        def split(i, j):
            key = tuple(sorted((i, j)))
            if key not in edges:
                t = rng.uniform(0.41, 0.59)
                edges[key] = len(points)
                points.append(
                    unit(offset(scaled(points[i], t), scaled(points[j], 1 - t)))
                )
            return edges[key]

        refined = []
        for i, j, k in faces:
            a, b, c = split(i, j), split(j, k), split(k, i)
            refined.extend(((i, a, c), (a, j, b), (c, b, k), (a, b, c)))
        faces = refined

    rng = Random(seed)
    waves = [
        (
            rng.uniform(-f, f),
            rng.uniform(-f, f),
            rng.uniform(-f, f),
            rng.uniform(0, 6.28),
            h,
        )
        for f, h in (
            (4, 0.11),
            (7, 0.072),
            (10, 0.048),
            (18, 0.032),
            (28, 0.021),
            (45, 0.014),
            (76, 0.009),
            (117, 0.006),
        )
        for _ in range(3)
    ]
    bowls = [(unit(p), width) for p, width in impacts]

    def fracture(p):
        x, y, z = p
        r = 1.0
        for a, b, c, d, h in waves:
            r += h * (abs(sin(a * x + b * y + c * z + d)) - 0.64)
        # Fault scarps along tilted bedding planes, interrupted by impact bowls.
        bedding = 11 * (z + 0.38 * x - 0.15 * y) + sin(6 * y + 3 * x)
        r -= 0.065 * exp(-24 * sin(bedding) ** 2)
        for center, width in bowls:
            t = dist(p, center) / width
            if t < 1.4:
                r += width * (
                    0.17 * exp(-48 * (t - 0.92) ** 2) - 0.54 * max(0, 1 - t * t) ** 2
                )
        return tuple(v * r * s for v, s in zip(p, radii))

    kit = Kit(fine)
    kit.group = "Fractured mantle"
    kit.raw("Stone", [fracture(p) for p in points], faces)
    return kit


def project(point, center):
    """Fold the southern hemisphere onto the corners. Pick seam sides by face."""
    x, y, z = scaled(point, 1 / sum(map(abs, point)))
    if z < 0:
        x, y = copysign(1 - abs(y), center.x), copysign(1 - abs(x), center.y)
    return (0.5 + 0.5 * x, 0.5 + 0.5 * y)


def mineral(paints, seed, green):
    import bpy
    import numpy as np
    from .finishes import rgb, texture

    rng = np.random.default_rng(seed)
    # Invert the octahedral unwrap for a continuous 3D field across all eight faces.
    y, x = (np.mgrid[:1024, :1024] + 0.5) / 512 - 1
    z = 1 - abs(x) - abs(y)
    x, y = (
        np.where(z < 0, np.sign(x) * (1 - abs(y)), x),
        np.where(z < 0, np.sign(y) * (1 - abs(x)), y),
    )
    length = np.sqrt(x * x + y * y + z * z)
    x, y, z = x / length, y / length, z / length

    def grain(freq):
        grid = rng.normal(size=(64, 64, 64))
        coords = [v * freq for v in (x, y, z)]
        i, j, k = [np.floor(v).astype(int) for v in coords]
        u, v, w = [a - b for a, b in zip(coords, (i, j, k))]

        def layer(d):
            def row(e):
                a = grid[i % 64, (j + e) % 64, (k + d) % 64]
                b = grid[(i + 1) % 64, (j + e) % 64, (k + d) % 64]
                return a + u * (b - a)

            return row(0) * (1 - v) + row(1) * v

        return layer(0) * (1 - w) + layer(1) * w

    broad = grain(4)
    dust = (
        grain(29) * 0.5
        + grain(74) * 0.4
        + grain(195) * 0.32
        + rng.normal(0, 0.16, z.shape)
    )
    fissure = abs(grain(6) + 0.27 * grain(17) + 0.11 * dust)
    vein = np.clip((0.16 - fissure) * 9, 0, 1) * np.clip(
        0.68 + broad + 0.4 * dust, 0, 1
    )
    shade = np.clip(
        0.92 + 0.23 * broad + 0.48 * dust - 0.46 * np.exp(-30 * fissure), 0.19, 1.8
    )
    base = rgb("52504b" if green else "784c33")
    ore = rgb("74944c" if green else "443b33")
    albedo = shade[:, :, None] * (base + (np.subtract(ore, base)) * vein[:, :, None])
    wear = np.stack(
        (
            np.ones_like(z),
            0.84 - 0.47 * vein + 0.16 * dust,
            0.055 + (0.34 if green else 0.87) * vein,
        ),
        axis=2,
    )
    mat = paints["Stone"] = bpy.data.materials.new("Stone")
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes["Principled BSDF"]
    for values, name, color in (
        (albedo, "Regolith", True),
        (wear, "Mineral reflectance", False),
    ):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.location = (-780, 300 if color else -60)
        node.image = texture(name, values, color=color)
        if color:
            tree.links.new(node.outputs[0], shader.inputs["Base Color"])
        else:
            channels = tree.nodes.new("ShaderNodeSeparateColor")
            channels.location = (-420, -60)
            tree.links.new(node.outputs[0], channels.inputs[0])
            tree.links.new(channels.outputs[1], shader.inputs["Roughness"])
            tree.links.new(channels.outputs[2], shader.inputs["Metallic"])

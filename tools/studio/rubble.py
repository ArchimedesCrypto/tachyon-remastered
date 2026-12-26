"""Shared geology, fracture and packed surface tools for inert scenery."""

from itertools import product
from math import cos, hypot, sin, tau

from .parts import offset, scaled


def unit(p):
    return scaled(p, 1 / hypot(*p))


def crust(kit, finish, resolution, surface):
    """Sample a radial surface on six patches sharing integer seam vertices."""
    vertices, faces, lookup = [], [], {}
    n = resolution
    for axis, sign in product(range(3), (-1, 1)):
        patch = {}
        for i, j in product(range(n + 1), repeat=2):
            key = [2 * i - n, 2 * j - n]
            key.insert(axis, sign * n)
            key = tuple(key)
            if key not in lookup:
                lookup[key] = len(vertices)
                vertices.append(surface(unit(key)))
            patch[i, j] = lookup[key]
            if i and j:
                a, b, c, d = (patch[i - 1, j - 1], patch[i, j - 1], patch[i, j], patch[i - 1, j])
                faces.extend([(a, b, c), (c, d, a)] if (i + j) % 2 else [(b, c, d), (d, a, b)])
    kit.raw(finish, vertices, faces)


def splinter(kit, rng, finish, center, direction, width, depth, height, twist):
    """Cleaved prism embedded along the surface normal, with an oblique broken crown."""
    x, y, z = direction
    u = unit((-y, x, 0))
    v = (-z * u[1], z * u[0], hypot(x, y))
    rings = [[], [], []]
    slope = rng.uniform(-0.6, 0.6)
    lean = rng.uniform(-0.45, 0.45)
    for i in range(6):
        angle = tau * (i + rng.uniform(-0.18, 0.18)) / 6
        a, b = cos(angle) * width, sin(angle) * depth
        lateral = offset(
            scaled(u, a * cos(twist) - b * sin(twist)), scaled(v, a * sin(twist) + b * cos(twist))
        )
        for ring, r, h in zip(
            rings,
            (0.74, 1, rng.uniform(0.38, 0.95)),
            (-1, 0, 1 + slope * cos(angle) + rng.uniform(-0.12, 0.12)),
        ):
            p = offset(scaled(direction, h * height), scaled(u, lean * h * height))
            ring.append(offset(center, offset(p, scaled(lateral, r))))
    kit.loft(finish, rings)


def patina(paints, palette, seed, ice=False):
    """Bake periodic mineral grain or oxide, microfractures and packed PBR channels."""
    import bpy
    import numpy as np
    from .finishes import linear, rgb, texture

    rng = np.random.default_rng(seed)
    for name, (tone, rough, metal) in palette.items():
        tree = paints[name].node_tree
        shader = tree.nodes["Principled BSDF"]
        paints[name].diffuse_color = (*linear(rgb(tone)), 1)
        # Blender 3.3 drops Separate RGB on glTF export. Rewire the packed map.
        for old in [node for node in tree.nodes if node.type == "SEPRGB"]:
            tree.nodes.remove(old)
        size = 1024 if name == "Titanium" else 512

        def band(n, m):
            field = rng.standard_normal((m, n))
            for axis, count in enumerate((m, n)):
                p = np.arange(size) * count / size
                i = p.astype(int)
                t = p - i
                t = t * t * (3 - 2 * t)
                if axis == 0:
                    t = t[:, None]
                field = (
                    np.take(field, i, axis) * (1 - t) + np.take(field, (i + 1) % count, axis) * t
                )
            return field

        field = sum(0.73**i * band(4 << i, 6 << i) for i in range(7))
        grit = band(size, size)
        veins = np.exp(-24 * abs(band(6, 9) + 0.21 * band(19, 23) + field * 0.07))
        pits = np.clip((field + 0.46 * grit - 1.65) * 1.3, 0, 1)
        shade = 1 + 0.11 * field + 0.09 * grit - 0.4 * pits
        if ice:
            shade += 0.44 * veins + 0.1 * band(17, 160)
        else:
            shade += 0.16 * (field - np.roll(field, 2, 0)) - 0.29 * veins
        base = shade[:, :, None] * np.array(rgb(tone))
        if name == "Ochre":
            base = base * (1 - pits[:, :, None]) + 0.16 * pits[:, :, None]
        mr = np.stack(
            [np.ones_like(field), rough + 0.08 * field + 0.06 * grit, metal * (1 - 0.5 * pits)],
            axis=2,
        )
        for node in [n for n in tree.nodes if n.type == "TEX_IMAGE"]:
            bpy.data.images.remove(node.image)
            tree.nodes.remove(node)
        diffuse = tree.nodes.new("ShaderNodeTexImage")
        diffuse.location = (-560, 300)
        diffuse.image = texture(name + " grain", base)
        tree.links.new(diffuse.outputs[0], shader.inputs["Base Color"])
        packed = tree.nodes.new("ShaderNodeTexImage")
        packed.location = (-840, -55)
        packed.image = texture(name + " MR", mr, color=False)
        split = tree.nodes.new("ShaderNodeSeparateColor")
        split.location = (-455, -35)
        tree.links.new(packed.outputs[0], split.inputs[0])
        tree.links.new(split.outputs[1], shader.inputs["Roughness"])
        tree.links.new(split.outputs[2], shader.inputs["Metallic"])

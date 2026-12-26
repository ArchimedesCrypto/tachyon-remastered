"""Common survey hardware. The reflector is built in units of aperture radius."""

from math import cos, sin, tau

from .parts import Kit

STEEL = "Titanium"
BLACK = "Ink"
AMBER = "Ochre"


def apply_maps(paint, albedo, surface):
    """Wire albedo and packed G/B roughness and metallic maps to a finish."""
    import bpy

    tree = paint.node_tree
    inputs = tree.nodes["Principled BSDF"].inputs
    for socket, image in (("Base Color", albedo), ("Metallic", surface)):
        target = inputs[socket]
        if target.is_linked:
            node = target.links[0].from_node
            if socket == "Metallic":
                node = node.inputs[0].links[0].from_node
            bpy.data.images.remove(node.image)
        else:
            node = tree.nodes.new("ShaderNodeTexImage")
            node.location = (-800, 300 if socket == "Base Color" else -340)
            if socket == "Base Color":
                tree.links.new(node.outputs[0], target)
            else:
                split = tree.nodes.new("ShaderNodeSeparateColor")
                split.location = (-450, -340)
                tree.links.new(node.outputs[0], split.inputs[0])
                tree.links.new(split.outputs[1], inputs["Roughness"])
                tree.links.new(split.outputs[2], target)
        node.image = image


def cladding(paints, palette):
    """Bake worn enamel or exposed alloy and its matching packed surface map."""
    import numpy as np
    from .finishes import freight_paint, texture

    for name, (code, metal) in palette.items():
        coat, wear = freight_paint(code)
        wear[:, :, 2] = np.maximum(wear[:, :, 2], metal)
        apply_maps(
            paints[name],
            texture(name + " coat", coat[::2, ::2]),
            texture(name + " wear", wear[::2, ::2], color=False),
        )


def reflector(kit, center, radius, azimuth, elevation, face, trim):
    """Paraboloid, reinforcing ribs, rim clamp and tripod-mounted feed horn."""
    k = Kit(kit.fine)
    n = 72 if k.fine else 30
    steps = 10 if k.fine else 3
    curve = [(0.31 * (i / steps) ** 2, i / steps) for i in range(1, steps + 1)]
    hub = (0, 0, 0)
    k.lathe(face, hub, "z", curve + [(h - 0.052, r) for h, r in reversed(curve)], n)
    k.ring(trim, (0, 0, 0.286), 1.018, 0.963, 0.074, count=n)
    k.drum(BLACK, hub, 0.38, 0.103, count=36)
    k.drum(STEEL, (0, 0, -0.12), 0.26, 0.22, count=36)
    k.drum(trim, (0, 0, 0.06), 0.175, 0.047, count=30)
    k.lathe(
        BLACK, hub, "z", [(0.64, 0.112), (0.71, 0.065), (0.86, 0.065)], 24, loop=False
    )
    k.drum(trim, (0, 0, 0.845), 0.085, 0.074, count=24)
    for i in range(12):
        a = tau * i / 12

        def at(r, h):
            return (r * cos(a), r * sin(a), h)

        if i % 4 == 1:
            k.beam(STEEL, at(0.89, 0.235), at(0.045, 0.77), 0.026, 0.032)
        if k.fine:
            for j in range(1, 6):
                r, s = j / 6, (j + 1) / 6
                k.beam(
                    BLACK,
                    at(r, 0.31 * r * r - 0.004),
                    at(s, 0.31 * s * s - 0.004),
                    0.007,
                    0.012,
                )
                k.beam(
                    STEEL,
                    at(r, 0.31 * r * r - 0.074),
                    at(s, 0.31 * s * s - 0.074),
                    0.032,
                    0.062,
                )
            k.box(BLACK, at(0.995, 0.285), (0.065, 0.072, 0.1), yaw=a)
            k.drum(STEEL, at(0.995, 0.337), 0.019, 0.014, count=8)
    if k.fine:
        for r in (0.38, 0.68, 0.91):
            k.ring(STEEL, (0, 0, 0.31 * r * r), r + 0.005, r - 0.005, 0.012, count=n)
    ca, sa = cos(azimuth), sin(azimuth)
    ce, se = cos(elevation), sin(elevation)

    def place(p):
        x, y, z = p
        d = z * ce - y * se
        return (
            center[0] + radius * (x * ca + d * sa),
            center[1] + radius * (x * sa - d * ca),
            center[2] + radius * (y * ce + z * se),
        )

    for (_, mat, _), body in k.bodies.items():
        kit.raw(mat, [place(p) for p in body.points], body.faces)

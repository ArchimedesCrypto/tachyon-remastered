"""Flush guidance paint for the independent octagonal platforms (Study 54-B)."""

import numpy as np

from tools.studio.alpha_starbase_kit import turn

# Calibrated GLB X/Z and module yaw, in the design's pad order. The slight
# asymmetry of the catalog fit matters even between nominally identical pads.
ALPHA = (
    (-8.827965945, 8.445096632, 90),
    (-8.827965945, 4.242206614, 90),
    (-5.222498275, -12.848839355, 90),
    (-2.583329593, -16.663695182, 0),
    (-2.583151377, -9.034259852, 180),
    (2.589869408, -16.663895233, 0),
    (2.590047624, -9.034459903, 180),
    (5.224915808, -12.849364287, 270),
    (-22.926054592, -1.435367362, 225),
    (-26.110372838, 10.058638051, 180),
    (-20.237207195, 0.240297562, 225),
    (-24.253183090, 14.528871945, 180),
    (22.817273913, 1.614631880, 270),
    (14.141141619, -3.084697131, 180),
    (16.541629638, -8.015963307, 0),
    (20.743269055, -3.084697131, 180),
    (23.143757074, -8.015963307, 0),
    (28.057854347, -5.550411028, 270),
)
ALPHA_SCALE = (166.610195, 166.548892)
SPAN = 360


def project(mesh, world, frame, scale):
    """Project the measured chart onto the existing face, ignoring height."""
    x, z, yaw = frame
    basis = turn((yaw, 0, 0))[::2, ::2]
    uv = mesh.uv_layers.active.data
    for loop in mesh.loops:
        p = world @ mesh.vertices[loop.vertex_index].co
        local = ((np.array([p.x, -p.y]) - (x, z)) * scale) @ basis
        uv[loop.index].uv = 0.5 + local * (1, -1) / SPAN


def coverage(n):
    """Exact box-filtered coverage of the seam-clipped Ls in module X/Z."""
    edge = (np.arange(n) - n / 2) * SPAN / n

    def interval(lo, hi):
        return np.clip((np.minimum(edge + SPAN / n, hi) - np.maximum(edge, lo)) * n / SPAN, 0, 1)

    # Bounds and stroke widths from the two mirrored pairs on each axis.
    # Split the union into disjoint rectangles before filtering. The full
    # deck surrounding the central markings is a black emission gutter.
    mask = np.zeros((n, n))
    for sign, ax, bx, inner, width in ((-1, 26.6379, 51.66131, 31.64257, 6.672912),
                                       (1, 26.53666, 51.465, 31.52233, 6.647556)):
        def horizontal(lo, hi):
            return interval(lo, hi) if sign > 0 else interval(-hi, -lo)

        for side, az, end, depth, bz, bar in ((-1, 51.28532, 30.75465, 6.415834, 15.35665, 2.566334),
                                               (1, 50.91744, 30.53404, 6.369812, 15.24649, 2.547925)):
            def vertical(lo, hi):
                return interval(lo, hi) if side > 0 else interval(-hi, -lo)

            mask += np.outer(vertical(az - depth, az), horizontal(0, ax))
            mask += np.outer(vertical(end, az - depth), horizontal(ax - width, ax))
            mask += np.outer(vertical(0, bar), horizontal(inner, bx))
            mask += np.outer(vertical(bar, bz), horizontal(bx - width, bx))
    return mask[..., None]


def paint(deck, cyan=False):
    """Opaque paint plus an independent steady, linear-light emission map."""
    tint = (21, 157, 178) if cyan else (36, 190, 24)
    mask = coverage(len(deck))
    return deck * (1 - mask) + mask * tint


def illuminate(material, cyan=False):
    from tools.studio.finishes import texture

    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Metallic"].default_value = 0
    shader.inputs["Roughness"].default_value = 0.7
    rgb = (0.01, 0.76, 0.95) if cyan else (0.018, 0.95, 0.012)
    linear = coverage(512) * rgb
    srgb = np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)
    node = material.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = texture(material.name + " guidance", srgb[::-1])
    node.location = (-560, -180)
    material.node_tree.links.new(node.outputs["Color"], shader.inputs["Emission"])

"""Jump gate. A segmented armature around a clear transit bore, viewed along -Y."""

from math import cos, pi, sin, tau

from .parts import Kit

TILING = {"Ceramic": 0.79, "Lagoon": 0.93, "Titanium": 0.63}


def dress(paints):
    """Bake scuffed cladding, cold-rolled ribs and the two lamp spectra locally."""
    import bpy
    import numpy as np

    from .finishes import brushed, freight_paint, linear, rgb, texture

    def replace(name, socket, pixels, color=True):
        node = (
            paints[name]
            .node_tree.nodes["Principled BSDF"]
            .inputs[socket]
            .links[0]
            .from_node
        )
        if node.type == "SEPRGB":
            node = node.inputs[0].links[0].from_node
        old = node.image
        label = old.name
        bpy.data.images.remove(old)
        node.image = texture(label, pixels, color=color)

    coat, wear = freight_paint("77756b")
    grit = brushed(1024)
    oxide = np.clip((wear[:, :, 1:2] - 0.47) * 3, 0, 0.65)
    replace("Ceramic", "Base Color", coat * (1 - oxide) + oxide * rgb("503a29"))
    replace("Lagoon", "Base Color", coat * (0.58 + 0.12 * grit) * (0.91, 1, 1.14))
    replace("Titanium", "Base Color", coat * (1.23 + 0.15 * grit) * (0.95, 1, 1.07))
    wear[:, :, 2] = 0.78 - 0.46 * oxide[:, :, 0]
    replace("Titanium", "Roughness", wear, False)
    for name, code in (
        ("Ink", "201f20"),
        ("Copper", "b58b37"),
        ("Pearl", "bfb79a"),
        ("Glass", "312d49"),
        ("Drive", "6662c2"),
        ("Signal", "ffcf69"),
    ):
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        if name == "Glass":
            shader.inputs["Alpha"].default_value = 0.44
        if name in ("Drive", "Signal"):
            y, x = np.mgrid[:64, :64]
            grid = 0.9 + 0.1 * np.cos(x * pi / 2) * np.cos(y * pi / 2)
            replace(name, "Emission", grid[:, :, None] * rgb(code))
            shader.inputs["Emission Strength"].default_value = (
                3.6 if name == "Drive" else 2.8
            )


def point(angle, radius, offset, depth):
    """Radial, tangential and axial coordinates. Positive depth faces the approach."""
    return (
        radius * cos(angle) - offset * sin(angle),
        -depth,
        radius * sin(angle) + offset * cos(angle),
    )


def panel(k, angle, finish, outline, back, front, bevel=0):
    k.loft(
        finish,
        [[point(angle, r, t, d) for r, t in outline] for d in (back, front)],
        bevel,
    )


def block(k, angle, finish, radius, offset, depth, length, width, height, bevel=0):
    u, v = length / 2, width / 2
    outline = [
        (radius + x, offset + y) for x, y in ((-u, -v), (u, -v), (u, v), (-u, v))
    ]
    panel(k, angle, finish, outline, depth - height / 2, depth + height / 2, bevel)


def bore(k):
    k.group = "01 Field coils"
    # Two stepped lips stand proud of the inlaid windings on both faces.
    k.ring("Ink", (0, 0, 0), 3.21, 2.36, 0.91, "y", count=72)
    for side in (-1, 1):
        for mat, radius, width, depth, height in (
            ("Titanium", 2.43, 0.12, 0.46, 0.19),
            ("Drive", 2.54, 0.075, 0.463, 0.055),
            ("Lagoon", 2.65, 0.082, 0.49, 0.184),
            ("Copper", 2.68, 0.032, 0.58, 0.033),
            ("Drive", 2.39, 0.092, 0.22, 0.102),
        ):
            k.ring(
                mat, (0, side * depth, 0), radius, radius - width, height, "y", count=72
            )
    if k.fine:
        for j in range(72):
            a = j * tau / 72
            block(k, a, "Titanium", 2.35, 0, 0, 0.07, 0.163, 0.31)
            for sign in (-1, 1):
                block(k, a, "Ink", 2.51, 0, sign * 0.5, 0.204, 0.036, 0.044)
                block(k, a, "Ceramic", 2.395, 0, sign * 0.555, 0.11, 0.17, 0.025)


def casing(k, a):
    k.group = "02 Armoured race"
    # Twelve mitred housings alternate with four pole shoes. Leave the joint faces exposed.
    panel(
        k,
        a,
        "Lagoon",
        [(2.66, -0.525), (3.36, -0.66), (3.36, 0.66), (2.66, 0.525)],
        -0.56,
        0.56,
        0.037,
    )
    block(k, a, "Ink", 3.38, 0, 0, 0.11, 1.25, 0.86, 0.023)
    for s in (-1, 1):
        block(k, a, "Titanium", 3.405, 0, s * 0.414, 0.134, 1.29, 0.147, 0.023)
        block(k, a, "Ceramic", 3.05, 0, s * 0.57, 0.51, 1.065, 0.13, 0.039)
        block(k, a, "Ink", 3.03, 0, s * 0.64, 0.204, 0.954, 0.062, 0.019)
        block(k, a, "Signal", 3.03, 0, s * 0.673, 0.067, 0.857, 0.028)
        if k.fine:
            for j in range(-3, 4):
                block(k, a, "Lagoon", 3.03, j * 0.124, s * 0.689, 0.156, 0.024, 0.022)
            for r in (2.86, 3.23):
                for t in (-0.45, 0.45):
                    k.drum("Ink", point(a, r, t, s * 0.634), 0.028, 0.025, "y", count=8)
    if k.fine:
        # Clamp the radiator louvres to two longitudinal stringers.
        for s in (-1, 1):
            block(k, a, "Copper", 3.458, 0, s * 0.262, 0.054, 1.13, 0.042)
            for t in (-0.54, 0.54):
                block(k, a, "Titanium", 3.02, t, s * 0.584, 0.59, 0.078, 0.134, 0.014)
        for j in range(-5, 6):
            block(k, a, "Titanium", 3.432, j * 0.106, 0, 0.055, 0.041, 0.615)
        for t in (-0.57, 0.57):
            block(k, a, "Ceramic", 3.47, t, 0, 0.09, 0.112, 1.04, 0.015)


def pier(k, a):
    k.group = "03 Pole shoes"
    # Broad heel over the race, tapering to an octagonal outboard terminal.
    outline = [
        (2.29, -0.338),
        (2.78, -0.69),
        (3.65, -0.69),
        (4.16, -0.44),
        (4.16, 0.44),
        (3.65, 0.69),
        (2.78, 0.69),
        (2.29, 0.338),
    ]
    panel(k, a, "Ink", outline, -0.806, 0.806, 0.058)
    block(k, a, "Titanium", 4.15, 0, 0, 0.237, 0.96, 1.72, 0.067)
    block(k, a, "Lagoon", 4.275, 0, 0, 0.178, 0.68, 1.34, 0.037)
    for s in (-1, 1):
        block(k, a, "Copper", 4.34, 0, s * 0.475, 0.068, 0.696, 0.092)
        block(k, a, "Signal", 4.365, 0, s * 0.35, 0.035, 0.365, 0.049)
        for t in (-1, 1):
            # Swept buttresses flank a recessed axial projector.
            fin = [
                (2.58, 0.37),
                (3.85, 0.29),
                (4.11, 0.44),
                (3.52, 0.754),
                (2.97, 1.11),
                (2.93, 0.745),
            ]
            panel(
                k,
                a,
                "Ceramic",
                [(r, t * u) for r, u in fin],
                s * 0.48,
                s * 0.968,
                0.037,
            )
            block(
                k, a, "Titanium", 3.34, t * 0.337, s * 0.925, 1.05, 0.128, 0.282, 0.026
            )
            block(k, a, "Copper", 3.65, t * 0.337, s * 1.066, 0.141, 0.132, 0.015)
            if k.fine:
                for j in range(6):
                    block(
                        k,
                        a,
                        "Lagoon",
                        3.02 + j * 0.085,
                        t * 0.535,
                        s * 0.968,
                        0.045,
                        0.315 - j * 0.027,
                        0.032,
                    )
        panel(
            k,
            a,
            "Pearl",
            [(2.35, 0), (2.72, -0.272), (2.72, 0.272)],
            s * 0.8,
            s * 0.855,
            0.018,
        )
        panel(
            k,
            a,
            "Signal",
            [(2.405, 0), (2.669, -0.18), (2.669, 0.18)],
            s * 0.85,
            s * 0.87,
        )
        center = point(a, 3.23, 0, s * 0.936)
        k.ring("Titanium", center, 0.345, 0.242, 0.366, "y", count=24)
        k.drum("Drive", center, 0.248, 0.172, "y", count=24)
        k.drum("Glass", point(a, 3.23, 0, s * 1.044), 0.244, 0.032, "y", count=24)
        if k.fine:
            k.ring(
                "Copper",
                point(a, 3.23, 0, s * 1.115),
                0.309,
                0.275,
                0.033,
                "y",
                count=32,
            )
            # Nested aperture stop above the smoked projector window.
            k.ring(
                "Ink", point(a, 3.23, 0, s * 1.073), 0.25, 0.183, 0.032, "y", count=32
            )
            k.ring(
                "Drive", point(a, 3.23, 0, s * 1.09), 0.206, 0.188, 0.012, "y", count=32
            )
            for j in range(12):
                b = j * tau / 12
                center = point(a, 3.23 + 0.326 * cos(b), 0.326 * sin(b), s * 1.121)
                k.drum("Ink", center, 0.014, 0.014, "y", count=8)
            block(k, a, "Lagoon", 3.86, 0, s * 0.912, 0.112, 0.56, 0.228, 0.016)
            for j in range(8):
                block(
                    k,
                    a,
                    "Titanium",
                    3.86,
                    0,
                    s * (0.849 + j * 0.025),
                    0.28 - j * 0.027,
                    0.47,
                    0.016,
                )
    if k.fine:
        # Diagonal caution paint on both exposed flanks of the end casting.
        for t in (-1, 1):
            block(k, a, "Lagoon", 4.14, t * 0.48, 0, 0.155, 0.044, 1.46, 0.012)
            for j in range(-4, 5):
                k.beam(
                    "Copper",
                    point(a, 4.07, t * 0.505, j * 0.152 - 0.047),
                    point(a, 4.21, t * 0.505, j * 0.152 + 0.047),
                    0.012,
                    0.063,
                )
        for j in range(-4, 5):
            block(k, a, "Ink", 4.363, 0, j * 0.066, 0.028, 0.569, 0.035)


def build(fine):
    k = Kit(fine)
    bore(k)
    for i in range(16):
        a = tau * i / 16
        if i % 4:
            casing(k, a)
        else:
            pier(k, a)
    return k

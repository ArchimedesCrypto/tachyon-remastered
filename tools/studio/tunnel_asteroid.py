"""MP_TUNNEL_ROID / MP_TUNNEL_CITY_ROID. A straight adit through fractured basalt."""

from math import cos, sin, tau
from random import Random

from .arena import bolts, dress_steel, grille, sleeve
from .capital import DARK, GOLD, IRON, LIGHT, OXIDE
from .parts import Kit
from .relay import block, panel

TILING = {"Stone": 0.026, IRON: 0.064, LIGHT: 0.07, GOLD: 0.076, OXIDE: 0.085}


def dress(paints):
    import bpy
    import numpy as np
    from .finishes import rgb, texture

    dress_steel(paints, 1193, "ffb443")
    # Periodic crushed stone with dark fracture seams and occasional iron inclusions.
    rng = np.random.default_rng(1181)
    n = 1024
    f = np.fft.fftfreq(n) * n
    radius = np.hypot(f[:, None], f[None, :])

    def noise(lo, hi):
        field = np.fft.fft2(rng.normal(size=(n, n)))
        field *= np.where((radius >= lo) & (radius <= hi), 1 / np.maximum(1, radius), 0)
        a = np.fft.ifft2(field).real
        return a / a.std()

    grit = noise(63, 475)
    grains = noise(8, 80)
    seam = abs(noise(2, 11) + grains * 0.31 + grit * 0.075)
    iron = np.clip((grains + 0.51 * grit - 1.54) * 1.7, 0, 1)
    tone = 1 + 0.16 * grains + 0.21 * grit - 0.58 * np.exp(-14 * seam)
    coat = tone[:, :, None] * rgb("555452") + iron[:, :, None] * rgb("43270e")
    wear = np.stack((np.ones_like(iron), 0.8 + 0.093 * grit - 0.36 * iron, 0.06 + 0.6 * iron), axis=2)
    mat = paints["Stone"] = bpy.data.materials.new("Stone")
    mat.use_nodes = True
    tree = mat.node_tree
    inputs = tree.nodes["Principled BSDF"].inputs
    base = tree.nodes.new("ShaderNodeTexImage")
    base.location = (-620, 300)
    base.image = texture("Basalt", coat)
    tree.links.new(base.outputs[0], inputs["Base Color"])
    mr = tree.nodes.new("ShaderNodeTexImage")
    mr.location = (-840, -60)
    mr.image = texture("Basalt mineral wear", wear, color=False)
    split = tree.nodes.new("ShaderNodeSeparateColor")
    split.location = (-420, -60)
    tree.links.new(mr.outputs[0], split.inputs[0])
    tree.links.new(split.outputs[1], inputs["Roughness"])
    tree.links.new(split.outputs[2], inputs["Metallic"])


def basalt(k):
    # Sweep a closed profile from one portal around the outside and back down
    # the shaft. Refinement shares every edge midpoint, including both seams.
    k.group = "Basalt"
    rng = Random(8017)
    sides, rows = 48, 32
    vertices, faces = [], []
    for j in range(rows):
        for i in range(sides):
            a = tau * (i + rng.uniform(-0.27, 0.27)) / sides
            if j <= 24:
                u = (j + rng.uniform(-0.22, 0.22)) / 24
                h = 2.34 * (u - 0.5)
                weight = min(1, j / 5, (24 - j) / 5)
                relief = (
                    5.8 * sin(3 * a + 2 * h)
                    + 3.9 * cos(5 * a - 4 * h)
                    + 2.9 * sin(8 * a + 7 * h)
                    + rng.uniform(-3.8, 3.8)
                )
                r = 64 * cos(h) + weight * relief
                d = 41 * sin(h) + weight * (relief * sin(h) + 5 * cos(2 * a - h))
                x = r * cos(a) + weight * (5 * sin(h) + 1.3)
                z = r * sin(a) * (1 - 0.16 * weight)
            else:
                d = 38 - (j - 24) * 9.5
                r = rng.uniform(23.7, 26.1)
                x, z = r * cos(a), r * sin(a)
            vertices.append((x, -d, z))
            p = j * sides + i
            q = j * sides + (i + 1) % sides
            u, v = (p + sides) % (rows * sides), (q + sides) % (rows * sides)
            faces.extend(((p, q, v), (p, v, u)) if rng.random() < 0.5 else ((p, q, u), (u, q, v)))

    for scale in (1.79, 0.87) if k.fine else ():
        midpoints = {}

        def split(i, j):
            key = tuple(sorted((i, j)))
            if key not in midpoints:
                midpoints[key] = len(vertices)
                t = rng.uniform(0.34, 0.66)
                vertices.append(
                    tuple(
                        a + (b - a) * t + rng.uniform(-scale, scale)
                        for a, b in zip(vertices[i], vertices[j])
                    )
                )
            return midpoints[key]

        refined = []
        for i, j, m in faces:
            a, b, c = split(i, j), split(j, m), split(m, i)
            refined.extend(((i, a, c), (a, j, b), (c, b, m), (a, b, c)))
        faces = refined
    k.raw("Stone", vertices, faces)


def portal(k, s):
    k.group = "Collar and hazard boards"
    sleeve(
        k,
        IRON,
        [
            (s * d, r)
            for d, r in ((30, 27), (39.8, 30), (41.8, 28.8), (41.8, 20.7), (39, 19.9), (30, 20.2))
        ],
        16,
        0.17,
    )
    sleeve(
        k, DARK, [(s * d, r) for d, r in ((41.4, 27.89), (42, 27.89), (42, 21.12), (41.4, 21.12))], 16
    )
    for i in range(16):
        a = tau * i / 16
        panel(
            k,
            a,
            GOLD,
            [(21.32, -4.18), (27.66, -5.4), (27.66, 5.4), (21.32, 4.18)],
            s * 41.94,
            s * 42.42,
            0.11,
        )
        for t in (-2.23, 1.94):
            panel(
                k,
                a,
                DARK,
                [(21.42, t - 1.72), (21.42, t - 0.02), (27.54, t + 2.64), (27.54, t + 0.94)],
                s * 42.39,
                s * 42.48,
            )
        if k.fine:
            bolts(k, a, 28.41, 10.1, s * 41.86, 6, 0.207)
            bolts(k, a, 21.79, 7.22, s * 42.53, 5, 0.148)
        if i % 2 == 0:
            block(k, a, OXIDE, 30.2, 0, s * 37.4, 9.6, 6.9, 9.94, 0.36)
            block(k, a, LIGHT, 29.69, 0, s * 42.15, 8.05, 6.29, 1.88, 0.25)
            block(k, a, DARK, 26.6, 0, s * 43.12, 2.44, 5.37, 0.68)
            block(k, a, "Glass", 26.6, 0, s * 43.49, 1.84, 4.92, 0.19)
            block(k, a, "Signal", 26.6, 0, s * 43.61, 1.03, 4.38, 0.21)
            block(k, a, "Pearl", 28.43, 0, s * 43.12, 0.36, 5.61, 0.12)
            if k.fine:
                grille(k, a, 30.95, 0, s * 43.15, 3.2, 4.82, 9)
                bolts(k, a, 33.22, 5.34, s * 43.15, 4, 0.21)


def build(fine):
    k = Kit(fine)
    basalt(k)
    for s in (-1, 1):
        portal(k, s)
    k.group = "Adit supports"
    for j in range(-3, 4):
        d = j * 10.6
        sleeve(
            k,
            IRON,
            [(d + h, r) for h, r in ((-1.17, 27), (1.17, 27), (1.17, 19.66), (-1.17, 19.66))],
            16,
            0.16,
        )
        if fine:
            for s in (-1, 1):
                sleeve(
                    k,
                    LIGHT,
                    [(d + s * h, r) for h, r in ((0.83, 22), (1.45, 22), (1.45, 19.46), (0.83, 19.46))],
                    16,
                )
        for i in range(8):
            a = tau * i / 8
            block(k, a, DARK, 19.89, 0, d, 1.69, 4.58, 2.97, 0.16)
            block(k, a, "Drive", 19.04, 0, d, 0.39, 3.64, 1.57)
            if fine:
                for s in (-1, 1):
                    bolts(k, a + tau / 16, 20.33, 6.6, d + s * 1.47, 3, 0.16)
                    block(k, a, IRON, 18.94, s * 1.03, d, 0.38, 0.13, 2.16)
    for j in range(16):
        a = tau * j / 16
        block(k, a, OXIDE, 22, 0, 0, 2.44, 2.31, 76, 0.24)
        if fine:
            for t in (-1, 1):
                block(k, a, LIGHT, 20.92, t * 0.8, 0, 0.69, 0.55, 75.8)
    return k

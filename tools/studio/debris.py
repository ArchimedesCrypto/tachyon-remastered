"""Small procedural fragments for the independent rescue illustrations."""

from random import Random

import bpy
from mathutils import Vector, noise

from . import celestial
from .parts import Kit


def regolith():
    """Dark, layered rock with fresh silicate flecks on the fracture faces."""
    mat = bpy.data.materials.new("Silicate fragments")
    g = celestial.Shader(mat)
    tex = g.node("TexCoord").outputs["Object"]
    sample = g.vector("MULTIPLY", tex, (5.1, 1.4, 1.1))
    ridges = g.noise(sample, 3.91, 6, 0.71, 0.43)
    pits = g.noise(tex, 36.61, 5, 0.697, 0.091)
    surface = g.op("ADD", g.op("MULTIPLY", ridges, 0.611), g.op("MULTIPLY", pits, 0.389))
    paint = g.ramp(
        surface,
        [
            (0.251, (0.014, 0.012, 0.021)),
            (0.457, (0.061, 0.052, 0.047)),
            (0.569, (0.199, 0.157, 0.119)),
            (0.704, (0.404, 0.349, 0.262)),
        ],
    )
    bump = g.node("Bump")
    g.wire(bump.inputs["Strength"], 0.744)
    g.wire(bump.inputs["Distance"], 0.072)
    g.wire(bump.inputs["Height"], surface)
    stone = g.node("BsdfPrincipled")
    g.wire(stone.inputs["Base Color"], paint)
    g.wire(stone.inputs["Roughness"], 0.826)
    g.wire(stone.inputs["Normal"], bump.outputs[0])
    g.wire(g.node("OutputMaterial").inputs[0], stone.outputs[0])
    return mat


def fragment(scene, rng, mat, x, y, width, depth):
    position, span = celestial.plane(scene, x, y, depth)
    detail = 5 if width > 0.15 else 4 if width > 0.054 else 3 if width > 0.023 else 2
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1, location=position)
    obj = bpy.context.object
    obj.name = "Loose aggregate"
    radius = width * span * 0.5
    obj.scale = (radius, radius * rng.uniform(0.631, 0.982), radius * rng.uniform(0.627, 0.944))
    obj.rotation_euler = tuple(rng.uniform(-3.14, 3.14) for _ in range(3))
    offset = Vector(tuple(rng.uniform(-18, 18) for _ in range(3)))
    # Displace the surface itself so that the broken edges survive backlighting.
    for vertex in obj.data.vertices:
        v = vertex.co
        shear = noise.noise(offset + v * 1.35, noise_basis="PERLIN_NEW")
        crack = abs(noise.noise(offset + v * 3.84, noise_basis="PERLIN_ORIGINAL"))
        high = noise.fractal(offset + v * 7.1, 0.919, 2.439, 3, noise_basis="PERLIN_NEW")
        v *= 1 + 0.432 * shear - 0.181 * crack + 0.153 * high
    obj.data.update()
    obj.data.materials.append(mat)


def field(scene, seed, large):
    rng = Random(seed)
    mat = regolith()
    for x, y, width, depth in large:
        fragment(scene, rng, mat, x, y, width, depth)
    for _ in range(46):
        x = rng.random()
        y = 0.1 + 0.842 * x + rng.uniform(-0.205, 0.205)
        width = 0.009 + 0.049 * rng.random() ** 3
        fragment(scene, rng, mat, x, y, width, rng.uniform(17, 59))


def panel():
    k = Kit(True)
    k.group = "Broken sun collector"
    for j in range(3):
        x = (j - 1) * 1.074
        length = (3.418, 4.843, 4.262)[j]
        y = length * 0.5 - 2.391
        k.box("Nickel", (x, y, 0), (0.991, length, 0.171), 0.023)
        k.box("Glass", (x, y, 0.121), (0.87, length - 0.249, 0.137), 0.022)
        for i in range(int(length / 0.493)):
            k.box("Steel", (x, -2.07 + 0.492 * i, 0.191), (0.875, 0.049, 0.054), 0.01)
        k.box("Copper", (x, y, -0.138), (0.711, length * 0.881, 0.143), 0.016)
    k.box("Charcoal", (0, -2.429, 0), (3.396, 0.418, 0.443), 0.041)
    k.box("Ochre", (0, -2.59, 0.044), (2.314, 0.464, 0.539), 0.036)
    for sign in (-1, 1):
        k.beam(
            "Steel", (sign * 1.603, -2.479, -0.067), (sign * 1.773, 2.176, 0.231), 0.158, 0.161, 0.018
        )
        k.drum("Iron", (sign * 1.608, -2.44, 0), 0.414, 0.607, "x", 0.035)
    return k

"""Procedural Blender skies and worlds for the original briefing miniatures."""

from math import pi, tan
from random import Random

import bpy
from mathutils import Vector


class Shader:
    """Small socket helpers for the emission and surface node graphs."""

    def __init__(self, owner):
        owner.use_nodes = True
        self.tree = owner.node_tree
        self.tree.nodes.clear()
        self.slot = 0

    def node(self, kind):
        n = self.tree.nodes.new("ShaderNode" + kind)
        n.location = (224 * (self.slot // 4), 340 - 345 * (self.slot % 4))
        self.slot += 1
        return n

    def wire(self, dst, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, dst)
        else:
            dst.default_value = value

    def op(self, code, a, b, clip=False):
        n = self.node("Math")
        n.operation = code
        n.use_clamp = clip
        self.wire(n.inputs[0], a)
        self.wire(n.inputs[1], b)
        return n.outputs[0]

    def blend(self, code, a, b, f=1):
        n = self.node("MixRGB")
        n.blend_type = code
        for i, src in enumerate((f, a, b)):
            self.wire(n.inputs[i], src)
        return n.outputs[0]

    def ramp(self, source, colors):
        n = self.node("ValToRGB")
        self.wire(n.inputs[0], source)
        elements = n.color_ramp.elements
        elements.remove(elements[1])
        for j, (x, rgb) in enumerate(colors):
            stop = elements.new(x) if j else elements[0]
            stop.position = x
            stop.color = (*rgb, 1)
        return n.outputs[0]

    def noise(self, point, size, detail, roughness, distortion=0):
        n = self.node("TexNoise")
        self.wire(n.inputs["Vector"], point)
        for name, value in (("Scale", size), ("Detail", detail), ("Roughness", roughness), ("Distortion", distortion)):
            n.inputs[name].default_value = value
        return n.outputs["Fac"]

    def glow(self, color, power=1):
        n = self.node("Emission")
        self.wire(n.inputs[0], color)
        self.wire(n.inputs[1], power)
        return n.outputs[0]

    def mix(self, f, a, b):
        n = self.node("MixShader")
        for i, source in enumerate((f, a, b)):
            self.wire(n.inputs[i], source)
        return n.outputs[0]

    def vector(self, op, u, v):
        n = self.node("VectorMath")
        n.operation = op
        self.wire(n.inputs[0], u)
        self.wire(n.inputs[1], v)
        return n.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]


def space(scene, seed, mid, high):
    rng = Random(seed)
    scene.world = bpy.data.worlds.new("Filaments")
    g = Shader(scene.world)
    window = g.node("TexCoord").outputs["Window"]
    flat = g.vector("MULTIPLY", window, (1, scene.render.resolution_y / scene.render.resolution_x, 0))
    point = g.vector("ADD", flat, (rng.uniform(-9, 9), rng.uniform(-9, 9), 0))
    gas = g.noise(point, 2.2, 9, 0.649, 0.51)
    dust = g.noise(point, 5.7, 8, 0.71, 0.83)
    core = g.op("MULTIPLY", gas, dust)
    glow = g.ramp(
        core,
        [
            (0.228, (0.0002, 0.0003, 0.001)),
            (0.272, (0.0007, 0.001, 0.003)),
            (0.32, tuple(v * 0.075 for v in mid)),
            (0.414, mid),
            (0.56, high),
        ],
    )
    # Vary the scale, temperature and density of two independent star populations.
    for rate, radius, tone in ((74, 0.039, (0.53, 0.94, 1.5)), (26, 0.025, (7.2, 6.9, 6.5))):
        dots = g.node("TexVoronoi")
        dots.voronoi_dimensions = "2D"
        dots.inputs["Scale"].default_value = rate
        g.wire(dots.inputs["Vector"], point)
        star = g.ramp(dots.outputs["Distance"], [(0, tone), (radius, (0, 0, 0))])
        glow = g.blend("ADD", glow, star, dots.outputs["Color"])
    fill = g.glow((0.037, 0.056, 0.104, 1))
    f = g.node("LightPath").outputs["Is Camera Ray"]
    g.wire(g.node("OutputWorld").inputs[0], g.mix(f, fill, g.glow(glow)))


def plane(scene, x, y, depth=0):
    """Place by a percentage of the frame width and height, starting at lower left."""
    camera = scene.camera
    ratio = scene.render.resolution_y / scene.render.resolution_x
    span = 2 * (depth - camera.location.y) * tan(camera.data.angle_x / 2)
    return Vector((span * (x - 0.5), depth, span * ratio * (y - 0.5))), span


def globe(scene, seed, x, y, diameter, depth, sea, land, ice, rim, bands=False):
    """A sunlit, shaded body with an atmosphere, viewed by a perspective camera."""
    center, width = plane(scene, x, y, depth)
    radius = diameter * width / 2
    bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=radius, location=center)
    body = bpy.context.object
    body.name = f"World {seed}"
    body.rotation_euler = (0.16, -0.34, seed * 0.02)
    bpy.ops.object.shade_smooth()
    mat = bpy.data.materials.new("Haze and weather")
    body.data.materials.append(mat)
    g = Shader(mat)
    co = g.node("TexCoord").outputs["Generated"]
    point = g.vector("ADD", co, (seed / 23, seed / 7, seed / 47))
    if bands:
        point = g.vector("MULTIPLY", point, (0.51, 0.51, 6.7))
    broad = g.noise(point, 6.5, 9, 0.71, 0.173 if bands else 0.66)
    cover = g.noise(point, 19.65, 10, 0.68, 0.35)
    pigment = g.ramp(broad, [(0.29, sea), (0.484, sea), (0.54, land), (0.674, ice)])
    weather = g.ramp(cover, [(0.454, (0, 0, 0)), (0.65, (0.89, 0.89, 0.89))])
    clouds = g.blend("MIX", pigment, (*ice, 1), weather)
    geo = g.node("NewGeometry")
    normal = geo.outputs["Normal"]
    view = geo.outputs["Incoming"]
    facing = g.vector("DOT_PRODUCT", normal, view)
    sun = g.vector("DOT_PRODUCT", normal, Vector((-0.714, 0.42, 0.665)).normalized())
    day = g.op("ADD", g.op("MULTIPLY", 2.13, sun), 0.095, True)
    dark = g.blend("MULTIPLY", clouds, (0.019, 0.032, 0.046, 1))
    color = g.blend("MIX", dark, clouds, day)
    sky = g.ramp(facing, [(0.012, tuple(v * 2.7 for v in rim)), (0.218, rim),
                          (0.386, tuple(v * 0.142 for v in rim)), (0.86, (0, 0, 0))])
    signal = g.blend("ADD", color, sky, g.op("ADD", 0.055, day, True))
    rays = g.node("LightPath")
    shader = g.mix(rays.outputs["Is Camera Ray"], g.node("BsdfTransparent").outputs[0], g.glow(signal, 0.185))
    g.wire(g.node("OutputMaterial").inputs[0], shader)
    return body, radius


def belt(world, radius, seed, hue):
    """A stack of thin, independently sized orbital bands with actual gaps."""
    rng = Random(seed)
    world.rotation_euler = (0.16, -0.29, 0)
    for i, (outer, depth) in enumerate(((1.28, 0.052), (1.384, 0.068), (1.52, 0.108), (1.694, 0.125),
                                       (1.76, 0.039), (1.825, 0.014), (1.849, 0.01))):
        from math import cos, sin

        points = []
        faces = []
        for j in range(256):
            angle = 2 * pi * j / 256
            for r in (outer - depth, outer):
                points.append((cos(angle) * r * radius, sin(angle) * r * radius, 0))
            a = 2 * j
            faces.append((a, a + 1, (a + 3) % 512, (a + 2) % 512))
        mesh = bpy.data.meshes.new("Orbital band")
        mesh.from_pydata(points, [], faces)
        obj = bpy.data.objects.new("Ring " + str(i), mesh)
        world.users_collection[0].objects.link(obj)
        obj.parent = world
        mat = bpy.data.materials.new("Glacial debris")
        mesh.materials.append(mat)
        g = Shader(mat)
        normal = g.node("TexCoord").outputs["Object"]
        size = g.node("VectorMath")
        size.operation = "LENGTH"
        g.wire(size.inputs[0], normal)
        d = g.noise(size.outputs["Value"], 2.6, 5, 0.76)
        value = g.op("MULTIPLY", d, rng.uniform(0.17, 0.58))
        plane_color = g.glow((*hue, 1), value)
        inverse = g.node("BsdfTransparent").outputs[0]
        f = g.node("LightPath").outputs["Is Camera Ray"]
        g.wire(g.node("OutputMaterial").inputs[0], g.mix(f, inverse, plane_color))

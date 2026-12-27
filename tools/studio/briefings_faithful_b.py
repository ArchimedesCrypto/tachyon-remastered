"""Original Cycles plates for Job Board slots 7 through 11.

blender -b --factory-startup -P tools/studio/briefings_faithful_b.py -- OUTPUT [names...]
The destination is a new or empty staging directory. Use --samples 4 for proofs.
"""

import argparse
from math import pi, radians
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.glide.briefings import PICTURES
from tools.studio import briefing, celestial, stage
from tools.studio.scrub import strip_png_text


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


def sky(scene, seed, mid, high, stops):
    celestial.space(scene, seed, mid, high)
    # Remap only the gas density, leaving both stellar populations intact.
    for node in scene.world.node_tree.nodes:
        if node.type == "VALTORGB" and len(node.color_ramp.elements) == 5:
            for stop, value in zip(node.color_ramp.elements, stops):
                stop.position = value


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


def europa(scene):
    sky(scene, 801, (0.012, 0.038, 0.144), (0.046, 0.122, 0.36), (0.04, 0.09, 0.16, 0.34, 0.55))
    planet, radius = celestial.globe(
        scene,
        106,
        0.645,
        0.678,
        0.32,
        320,
        (1.22, 0.48, 0.072),
        (2.8, 1.34, 0.32),
        (5, 3.3, 1.5),
        (3.6, 1.81, 0.36),
        bands=True,
    )
    celestial.belt(planet, radius, 231, (3.8, 2.13, 0.67))
    ring = fleet("accelerator_ring")
    tint(("Titanium", "Ceramic", "Ochre"), (0.82, 0.44, 0.085), 0.54)
    path = [
        (0.268, 0.454, 0.596, -0.62),
        (0.477, 0.33, 0.332, -0.53),
        (0.63, 0.245, 0.211, -0.48),
        (0.742, 0.207, 0.14, -0.38),
        (0.826, 0.209, 0.096, -0.22),
        (0.886, 0.235, 0.071, 0.12),
        (0.926, 0.28, 0.054, 0.41),
        (0.946, 0.334, 0.041, 0.68),
        (0.948, 0.39, 0.033, 0.8),
        (0.936, 0.437, 0.027, 0.9),
        (0.917, 0.474, 0.022, 1),
        (0.893, 0.502, 0.018, 1.2),
        (0.868, 0.522, 0.014, 1.3),
        (0.845, 0.536, 0.011, 1.4),
    ]
    for i, (x, y, size, yaw) in enumerate(path):
        instance(scene, ring, (x, y), size, -18 + 15 * i, (yaw, -1, 0.19), 12 + 4 * i)
    briefing.light(scene, (1, 0.72, 0.31), (1, 0.55, 0.14))


def combat(scene):
    sky(scene, 26, (0.037, 0.065, 0.16), (0.096, 0.184, 0.32), (0.073, 0.135, 0.219, 0.342, 0.49))
    celestial.globe(
        scene,
        113,
        1.067,
        0.401,
        0.92,
        156,
        (0.011, 0.156, 0.53),
        (0.084, 1.07, 0.682),
        (1.82, 2.74, 2.69),
        (0.125, 1.11, 2.65),
    )
    fighter = fleet("kite")
    tint(("Lagoon", "Ceramic", "Titanium"), (0.51, 0.56, 0.63), 0.59)
    instance(scene, fighter, (0.428, 0.48), 0.54, -10, (-16, 11, 12), 9)
    instance(scene, fighter, (0.197, 0.773), 0.324, 15, (-16, 10, 10), 14)
    instance(scene, fighter, (0.166, 0.195), 0.283, 19, (-16, 11, 13), 4)
    burst(scene, (0.738, 0.593), 0.474, 5, 6100)
    briefing.light(scene, (0.97, 0.988, 1), (1, 0.545, 0.217))


def mines(scene):
    sky(scene, 145, (0.64, 0.51, 0.89), (3.3, 3.05, 4.2), (0.068, 0.105, 0.146, 0.235, 0.333))
    mine = fleet("laser_mine")
    tint(("Brass", "Ochre", "Titanium", "Ceramic"), (0.49, 0.54, 0.62), 0.64)
    alloy = paint("Radiator", (0.6, 0.65, 0.74), 0.38)
    inset = paint("Cooling channels", (0.09, 0.116, 0.15))
    for i in range(4):
        q = Quaternion((0, 1, 0), pi / 4 + i * pi / 2)
        for x, y, start, end, w, h, material in [
            (0, 0, 1.32, 3.54, 0.69, 0.245, inset),
            (0, 0, 1.8, 3.39, 0.84, 0.32, alloy),
            (0, 0, 3.39, 3.91, 0.37, 0.24, alloy),
            *[(0, -0.16, t, t + 0.056, 0.69, 0.033, inset) for t in (2, 2.16, 2.32, 3.12)],
        ]:
            beam(
                mine[0],
                q @ Vector((x, y, start)),
                q @ Vector((x, y, end)),
                w,
                h,
                material,
                q @ Quaternion((1, 0, 0), pi / 2),
            )
    instance(scene, mine, (0.317, 0.566), 0.387, -7, (0.35, -1, 0.26), -11)
    instance(scene, mine, (0.765, 0.517), 0.205, 24, (-0.56, -1, 0.35), 12)
    instance(scene, mine, (0.892, 0.165), 0.065, 65, (0.61, -1, -0.1), 30)
    briefing.light(scene, (0.92, 0.927, 1), (0.65, 0.68, 1))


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


def convoy(scene):
    sky(scene, 997, (0.086, 0.066, 0.188), (1.75, 0.65, 0.154), (0.04, 0.092, 0.152, 0.25, 0.373))
    paint("Steel", (0.35, 0.39, 0.49))
    paint("Graphite", (0.112, 0.13, 0.167))
    paint("Safety", (0.89, 0.35, 0.025))
    paint("Strip", (1, 0.59, 0.2), power=5)
    station = fleet("bora_station")
    instance(scene, station, (0.099, 0.484), 0.65, 6, (0.48, -1, -0.37), -12)
    gate = fleet("mega_gate")
    instance(scene, gate, (0.691, 0.45), 0.63, 17, (-0.76, -1, -0.25), -12)
    apex = (6, 2, 11)
    gantry(scene, (-2, 6, -14), apex, 2.08, 18)
    gantry(scene, apex, (22, -7, -10), 2.8, 16)
    gantry(scene, (-24, -4, -1), (4, 4, 5), 2.3, 19)
    # Tie both sides of the arch together at the crown.
    for z, w, h, material in [
        (10.86, 3.62, 1.52, "Graphite"),
        (11.63, 3.25, 0.32, "Steel"),
        (10.21, 3.34, 0.21, "Safety"),
    ]:
        beam(scene.collection, (6, 0.42, z), (6, 3.55, z), w, h, bpy.data.materials[material])
    for i in range(7):
        x = 4.8 + i * 0.4
        beam(scene.collection, (x, 0.37, 10.91), (x, 0.44, 10.91), 0.19, 0.32, bpy.data.materials["Strip"])
    burst(scene, (0.333, 0.564), 0.51, -11, 17900, orange=True)
    escort = fleet("kite")
    for x, y, size in ((0.187, 0.169, 0.142), (0.337, 0.235, 0.092), (0.415, 0.288, 0.062)):
        instance(scene, escort, (x, y), size, -17, (-11, 18, 9), -4)
    briefing.light(scene, (1, 0.73, 0.44), (0.58, 0.51, 1))


def rescue(scene):
    sky(scene, 418, (0.008, 0.014, 0.032), (0.045, 0.062, 0.103), (0.15, 0.21, 0.28, 0.37, 0.48))
    ship = fleet("haven")
    tint(("Vermilion",), (0.86, 0.01, 0.018), 0.69)
    tint(("Ceramic",), (0.892, 0.924, 0.963), 0.36)
    # Raised insignia along the sloped ward plating.
    red = paint("Rescue red", (0.57, 0.003, 0.009), 0)
    red.node_tree.nodes["Principled BSDF"].inputs["Specular"].default_value = 0
    for side in (-1, 1):
        q = Quaternion((0, 1, 0), side * 0.808)
        center = Vector((side * 4.51, -11.1, 2.48))
        for length, width in ((4.89, 1.44), (1.44, 4.45)):
            delta = Vector((0, length / 2, 0))
            beam(ship[0], center - delta, center + delta, width, 0.08 + width * 0.004, red, q)
    instance(scene, ship, (0.465, 0.544), 1.01, 0, (-19, -14, 9), 5)
    rock = fleet("asteroid_grey")
    rng = Random(144)
    for i in range(205):
        xy = (rng.random(), rng.random())
        size = 0.008 + 0.059 * rng.random() ** 3
        view = tuple(rng.uniform(-1, 1) for _ in range(3))
        instance(scene, rock, xy, size, rng.uniform(29, 145), view, rng.uniform(-180, 180))
    for xy, size in [((0.038, 0.089), 0.193), ((0.94, 0.867), 0.156), ((0.718, 0.956), 0.108)]:
        instance(scene, rock, xy, size, -29, (rng.random(), 1, 0.54), rng.uniform(-180, 180))
    briefing.light(scene, (1, 0.921, 0.838), (0.605, 0.782, 1))


SCENES = {f.__name__: f for f in (europa, combat, mines, convoy, rescue)}


def render(key, folder, samples):
    output = folder / (key + ".png")
    if output.exists():
        raise FileExistsError(output)
    _, width, height = next(spec for spec in PICTURES.values() if spec[0] == key)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, width, samples, "OPTIX")
    scene.render.resolution_y = height
    scene.view_settings.exposure = -0.64
    camera = scene.camera
    camera.location = (0, -74, 0)
    camera.data.lens = 67
    camera.data.shift_y = 0
    camera.data.clip_end = 1024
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

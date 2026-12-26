"""Build still illustrations in Blender, using only the project's independent models."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import celestial, course, debris, picture, stage

STUDIES = Path(__file__).resolve().parents[2] / "assets/studies"
PELAGIC = ((0.009, 0.047, 0.158), (0.077, 0.354, 0.41), (0.789, 0.899, 0.948), (0.042, 0.41, 1.02))
OCHRE = ((0.327, 0.145, 0.084), (0.663, 0.396, 0.207), (0.88, 0.711, 0.485), (0.814, 0.536, 0.317))


def model(key):
    old = set(bpy.data.objects)
    source = STUDIES / key / "r01" / "near.glb"
    result = bpy.ops.import_scene.gltf(filepath=str(source))
    if "FINISHED" not in result:
        raise RuntimeError("Cannot read " + key)
    objects = set(bpy.data.objects) - old
    (root,) = [obj for obj in objects if obj.parent is None]
    return root, sorted((o for o in objects if o.type == "MESH"), key=lambda o: o.name)


def place(scene, root, meshes, angle, roll, xy, fraction, depth):
    # Frame the actual projected vertices, including the near end of a long ship.
    root.rotation_mode = "QUATERNION"
    view = (-Vector(angle)).to_track_quat("-Z", "Y")
    root.rotation_quaternion = (
        Quaternion((0, 1, 0), radians(roll))
        @ scene.camera.rotation_euler.to_quaternion()
        @ view.inverted()
    )
    bpy.context.view_layer.update()
    points = []
    for mesh in meshes:
        world = mesh.matrix_world
        points.extend(world @ v.co for v in mesh.data.vertices)
    center, span = celestial.plane(scene, *xy, depth)
    size = span * fraction / (max(v.x for v in points) - min(v.x for v in points))
    shift = Vector((center.x, depth, center.z))
    eye = scene.camera.location.y
    for _ in range(4):
        left, bottom = 1e8, 1e8
        right, top = -1e8, -1e8
        for v in points:
            perspective = (depth - eye) / (shift.y + size * v.y - eye)
            x = (shift.x + v.x * size) * perspective
            z = (shift.z + v.z * size) * perspective
            left, right = min(x, left), max(x, right)
            bottom, top = min(z, bottom), max(z, top)
        shift.x += center.x - (right + left) / 2
        shift.z += center.z - (top + bottom) / 2
        size *= span * fraction / (right - left)
    root.scale = (size,) * 3
    root.location = shift
    bpy.context.view_layer.update()
    return root


def plume(anchor, length, radius):
    """Fade from a hot throat to transparent amber along the ship's local +Y axis."""
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=radius, radius2=radius * 0.4, depth=length)
    jet = bpy.context.object
    jet.name = "Afterburner"
    jet.parent = anchor
    jet.rotation_euler.x = radians(-90)
    jet.location.y = length / 2 - 0.05
    jet.visible_shadow = False
    bpy.ops.object.shade_smooth()
    material = bpy.data.materials.new("Ion plume")
    jet.data.materials.append(material)
    g = celestial.Shader(material)
    coords = g.node("SeparateXYZ")
    g.wire(coords.inputs[0], g.node("TexCoord").outputs["Generated"])
    t = coords.outputs["Z"]
    color = g.ramp(t, [(0, (1, 0.51, 0.09)), (0.24, (1, 0.16, 0.009)), (1, (1, 0.025, 0))])
    fade = g.op("POWER", g.op("SUBTRACT", 1, t), 3)
    geo = g.node("NewGeometry")
    facing = g.vector("DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"])
    intensity = g.op("MULTIPLY", fade, g.op("POWER", facing, 5))
    jet_light = g.mix(intensity, g.node("BsdfTransparent").outputs[0], g.glow(color, 24))
    g.wire(g.node("OutputMaterial").inputs[0], jet_light)


def ship(scene, key, angle, roll, xy, fraction, depth=0, burn=0):
    root = place(scene, *model(key), angle, roll, xy, fraction, depth)
    if burn:
        for anchor in root.children:
            if anchor.name.startswith("anchor.exhaust."):
                plume(anchor, burn, 0.68 if "center" in anchor.name else 0.39)
    return root


def light(scene, warm=(1, 0.85, 0.68), cold=(0.41, 0.69, 1)):
    # Parallel rays keep the same key across widely separated flights.
    sun = bpy.data.lights.new("Main sequence", "SUN")
    sun.energy = 8.4
    sun.angle = radians(3)
    sun.color = warm
    obj = stage.item(sun.name, sun, scene.collection)
    obj.location = (-19, -9, 24)
    picture.look(obj, Vector())
    picture.light(scene, "Blue limb", 47000, (14, 24, 12), 11, cold)
    picture.light(scene, "Sky bounce", 4800, (32, -15, 9), 22, (0.649, 0.816, 1))
    picture.light(scene, "Lower edge", 9000, (-12, 2, -19), 15, (0.244, 0.538, 1))


def hub(scene):
    celestial.space(scene, 17, (0.088, 0.101, 0.251), (0.77, 0.297, 0.144))
    celestial.globe(scene, 317, 1.087, 0.056, 1.142, 128, *PELAGIC)
    ship(scene, "sable", (13, -15, 10), 3, (0.544, 0.486), 0.666, burn=3)
    ship(scene, "cutlass", (14, -13, 7), -5, (0.2, 0.8), 0.28, 14, burn=3)
    light(scene)


def security(scene):
    celestial.space(scene, 6, (0.081, 0.144, 0.196), (0.269, 0.517, 0.792))
    celestial.globe(scene, 66, 0.095, 0.025, 0.55, 144, *PELAGIC)
    ship(scene, "kite", (10, -16, 12), 12, (0.465, 0.411), 0.71, burn=3)
    ship(scene, "phoenix", (10, -14, 9), 6, (0.792, 0.837), 0.278, 14, burn=4)
    light(scene, (0.84, 0.91, 1), (1, 0.545, 0.217))


def span(scene):
    celestial.space(scene, 89, (0.264, 0.083, 0.038), (0.94, 0.644, 0.234))
    planet, radius = celestial.globe(scene, 14, 0.738, 0.504, 0.559, 132, *OCHRE, bands=True)
    celestial.belt(planet, radius, 451, (0.914, 0.677, 0.423))
    ship(scene, "ibis", (-21, 14, 8), -7, (0.49, 0.55), 0.78)
    ship(scene, "poseidon", (-16, 16, 10), -7, (0.21, 0.83), 0.27, 12, burn=3)
    ship(scene, "pegasus", (-13, 16, 7), -9, (0.767, 0.196), 0.288, 23, burn=4)
    light(scene, (1, 0.765, 0.507), (0.986, 0.613, 0.27))


def prop(scene, kit, angle, roll, xy, fraction, depth):
    old = set(scene.objects)
    stage.realize(scene, kit)
    meshes = sorted(set(scene.objects) - old, key=lambda o: o.name)
    root = stage.item(kit.group, None, scene.collection)
    for mesh in meshes:
        mesh.parent = root
    return place(scene, root, meshes, angle, roll, xy, fraction, depth)


def mines(scene):
    celestial.space(scene, 145, (0.184, 0.059, 0.299), (0.735, 0.309, 0.928))
    celestial.globe(scene, 606, 0.931, 0.075, 0.746, 121, *PELAGIC)
    ship(scene, "kite", (11, 14, 10), 16, (0.601, 0.644), 0.552, burn=3)
    for i, (x, y, w) in enumerate(
        (
            (0.226, 0.31, 0.346),
            (0.69, 0.175, 0.212),
            (0.134, 0.781, 0.139),
            (0.69, 0.898, 0.068),
            (0.465, 0.177, 0.08),
        )
    ):
        prop(scene, course.mine(), (8 - 3 * i, -6, 8 + i % 3), -17 + 21 * i, (x, y), w, i * 6)
    light(scene, (0.907, 0.787, 1), (0.158, 0.618, 1))


def training(scene, sol):
    if sol:
        celestial.space(scene, 801, (0.073, 0.097, 0.321), (0.44, 0.49, 1))
        planet, radius = celestial.globe(scene, 106, 0.923, 0.934, 0.318, 144, *OCHRE, bands=True)
        celestial.belt(planet, radius, 231, (0.747, 0.575, 0.401))
        ship(scene, "kite", (16, 13, 9), 9, (0.683, 0.693), 0.423, -12, burn=3)
        series = [
            (0.301, 0.536, 0.456),
            (0.563, 0.383, 0.257),
            (0.731, 0.248, 0.148),
            (0.837, 0.185, 0.088),
            (0.914, 0.158, 0.051),
        ]
    else:
        celestial.space(scene, 99, (0.512, 0.149, 0.051), (1.3, 0.62, 0.134))
        celestial.globe(scene, 26, 0.028, 0.006, 0.961, 144, *PELAGIC)
        ship(scene, "mace", (-14, 14, 8), -5, (0.252, 0.785), 0.361, -12, burn=3.4)
        series = [
            (0.674, 0.536, 0.532),
            (0.348, 0.471, 0.25),
            (0.221, 0.337, 0.147),
            (0.14, 0.217, 0.082),
            (0.1, 0.124, 0.04),
        ]
    for i, (x, y, w) in enumerate(series):
        prop(
            scene,
            course.checkpoint("White" if sol else "Amber", not sol),
            ((18 if sol else -11) + 0.31 * i, 6 - i * 1.1, 16),
            (22 if sol else -12) + 5 * i,
            (x, y),
            w,
            i * 11,
        )
    light(scene)


def letzer(scene):
    training(scene, False)


def europa(scene):
    training(scene, True)


def pulse(source, target, radius, start, end):
    vector = target - source
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=12,
        radius=radius,
        depth=(end - start) * vector.length,
        location=source + vector * ((start + end) / 2),
    )
    beam = bpy.context.object
    beam.name = "Practice bolt"
    beam.rotation_mode = "QUATERNION"
    beam.rotation_quaternion = vector.to_track_quat("Z", "Y")
    material = bpy.data.materials.new("Phosphor")
    shader = celestial.Shader(material)
    shader.wire(shader.node("OutputMaterial").inputs[0], shader.glow((1, 0.285, 0.018, 1), 22))
    beam.data.materials.append(material)


def combat(scene):
    celestial.space(scene, 26, (0.109, 0.054, 0.176), (0.512, 0.19, 0.063))
    celestial.globe(scene, 113, 0.923, -0.192, 0.864, 122, *PELAGIC)
    fighter = ship(scene, "kite", (-11, 16, 11), 4, (0.37, 0.394), 0.55, burn=2.5)
    opponent = ship(scene, "sable", (14, -13, 7), -12, (0.803, 0.806), 0.263, 13, burn=3)
    for anchor in fighter.children:
        if anchor.name.startswith("anchor.muzzle."):
            a = anchor.matrix_world.translation
            b = opponent.matrix_world.translation
            pulse(a, b, 0.076, 0.22, 0.393)
            pulse(a, b, 0.064, 0.55, 0.675)
    light(scene)


def blockade(scene):
    celestial.space(scene, 334, (0.011, 0.248, 0.271), (0.403, 0.89, 0.842))
    celestial.globe(scene, 315, -0.05, 0.183, 0.895, 152, *OCHRE)
    ship(scene, "cutlass", (-11, -14, 10), -14, (0.461, 0.42), 0.674, burn=4)
    ship(scene, "battleaxe", (-16, -14, 7), 4, (0.798, 0.8), 0.294, 11, burn=4)
    light(scene, (0.994, 0.825, 0.708), (0.431, 0.947, 0.968))


def convoy(scene):
    celestial.space(scene, 997, (0.069, 0.105, 0.284), (0.837, 0.372, 0.561))
    celestial.globe(scene, 97, 0.094, 1.027, 0.625, 144, *OCHRE)
    ship(scene, "tern", (-21, 14, 9), 2, (0.556, 0.519), 0.764, 10)
    ship(scene, "warhammer", (-16, 15, 9), 2, (0.804, 0.197), 0.29, -8, burn=3.2)
    ship(scene, "claymore", (-12, 14, 8), -8, (0.241, 0.14), 0.232, -13, burn=3)
    ship(scene, "sable", (-9, 17, 5), -14, (0.321, 0.868), 0.178, 28, burn=6)
    light(scene, (1, 0.789, 0.625), (0.312, 0.568, 1))


def hospital(scene):
    celestial.space(scene, 269, (0.049, 0.201, 0.193), (0.318, 0.865, 0.745))
    debris.field(
        scene,
        73,
        [
            (0.074, 0.902, 0.279, 17),
            (0.898, 0.079, 0.26, -16),
            (0.941, 0.839, 0.123, 19),
            (0.278, 0.081, 0.056, 9),
            (0.425, 0.898, 0.094, 29),
            (0.027, 0.341, 0.121, 5),
        ],
    )
    ship(scene, "haven", (19, -14, 9), -6, (0.459, 0.516), 0.73)
    ship(scene, "archangel", (12, -15, 13), -6, (0.417, 0.183), 0.237, -8, burn=3)
    ship(scene, "kite", (13, -16, 9), -9, (0.645, 0.868), 0.192, 12, burn=3)
    prop(scene, course.pod(), (11, -16, 14), 21, (0.681, 0.204), 0.204, -8)
    prop(scene, debris.panel(), (13, -3, 15), 42, (0.875, 0.566), 0.106, 17)
    light(scene, (1, 0.878, 0.776), (0.482, 1, 0.733))


def rescue(scene):
    celestial.space(scene, 418, (0.143, 0.085, 0.298), (0.769, 0.444, 0.329))
    debris.field(
        scene,
        148,
        [
            (0.009, 0.067, 0.128, 26),
            (-0.014, 0.911, 0.295, -11),
            (0.593, 0.892, 0.074, 23),
            (0.977, 0.113, 0.236, -14),
            (0.481, 0.028, 0.161, 15),
            (0.894, 0.929, 0.123, 21),
        ],
    )
    ship(scene, "haven", (-19, 13, 7), 5, (0.576, 0.494), 0.706, 8)
    ship(scene, "pegasus", (-11, 16, 10), 5, (0.736, 0.844), 0.197, 18, burn=3.7)
    ship(scene, "mace", (-10.8, 13, 10), -11, (0.266, 0.177), 0.239, -12, burn=3)
    prop(scene, course.pod(), (-11, -15, 16), -26, (0.325, 0.771), 0.185, 16)
    prop(scene, debris.panel(), (7, -8, 15), 24, (0.662, 0.151), 0.096, -13)
    light(scene, (1, 0.73, 0.497), (0.829, 0.689, 1))


SCENES = {
    "hub": hub,
    "security": security,
    "span": span,
    "mines": mines,
    "letzer": letzer,
    "europa": europa,
    "combat": combat,
    "blockade": blockade,
    "convoy": convoy,
    "hospital": hospital,
    "rescue": rescue,
}


def render(key, destination, width, height, samples, device):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Start a fresh background Blender process")
    output = Path(destination).resolve()
    if output.suffix != ".png" or output.exists() or output.with_suffix(".blend").exists():
        raise FileExistsError("Choose an unused name for a PNG and Blender scene")
    width, height, samples = int(width), int(height), int(samples)
    if not 1 <= samples <= 512 or not 256 <= height <= width <= 4096:
        raise ValueError("Invalid render dimensions or samples")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, width, samples, device)
    scene.render.resolution_y = height
    scene.view_settings.exposure = -0.89
    camera = scene.camera
    camera.location = (0, -74, 0)
    camera.data.lens = 67.0
    camera.data.shift_y = 0
    camera.data.clip_end = 1024
    SCENES[key](scene)
    scene.render.filepath = str(output)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output.with_suffix(".blend")), compress=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :])

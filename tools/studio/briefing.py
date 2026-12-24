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


def model(key, level):
    old = set(bpy.data.objects)
    source = STUDIES / key / "r01" / (level + ".glb")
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


def ship(scene, key, angle, roll, xy, fraction, depth=0, level="near"):
    return place(scene, *model(key, level), angle, roll, xy, fraction, depth)


def light(scene, warm=(1, 0.85, 0.68), cold=(0.41, 0.787, 1)):
    picture.light(scene, "Main sequence", 40100, (-19, -17, 26), 8, warm)
    picture.light(scene, "Blue limb", 45700, (11, 19, 14), 7, cold)
    picture.light(scene, "Sky bounce", 18600, (32, -15, 9), 22, (0.649, 0.816, 1))
    picture.light(scene, "Lower edge", 19000, (-12, 2, -19), 15, (0.244, 0.538, 1))


def hub(scene):
    celestial.space(scene, 17, (0.088, 0.101, 0.251), (0.77, 0.297, 0.144))
    celestial.globe(scene, 317, 1.087, 0.056, 1.142, 128, *PELAGIC)
    ship(scene, "tern", (14, -13, 7.2), 2, (0.49, 0.486), 0.876)
    ship(scene, "sable", (16, -14, 6), -6, (0.244, 0.789), 0.271, -7)
    light(scene)


def security(scene):
    celestial.space(scene, 6, (0.081, 0.144, 0.196), (0.269, 0.517, 0.792))
    celestial.globe(scene, 66, 0.14, 0.041, 0.65, 144, *PELAGIC)
    ship(scene, "relay", (8, -6, 13), -39, (0.478, 0.482), 0.56)
    ship(scene, "relay", (11, -8, 6), -15, (0.865, 0.786), 0.164, 10)
    ship(scene, "relay", (13, -5, 5), -58, (0.108, 0.584), 0.112, 21)
    light(scene, (0.735, 0.81, 1), (1, 0.545, 0.217))


def span(scene):
    celestial.space(scene, 89, (0.264, 0.083, 0.038), (0.94, 0.644, 0.234))
    planet, radius = celestial.globe(scene, 14, 0.738, 0.504, 0.559, 132, *OCHRE, bands=True)
    celestial.belt(planet, radius, 451, (0.914, 0.677, 0.423))
    ship(scene, "tern", (-19, 16, 5.8), -10, (0.477, 0.49), 0.82)
    ship(scene, "tern", (-18, 16, 4), -11, (0.757, 0.194), 0.25, 33)
    light(scene, (1, 0.765, 0.507), (0.986, 0.613, 0.27))
    scene.objects["Blue limb"].location.x = -4
    picture.look(scene.objects["Blue limb"], Vector())
    for material in bpy.data.materials:
        if material.name.startswith("Copper"):
            bs = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bs.inputs["Base Color"].default_value = (0.042, 0.145, 0.184, 1)
        if material.name.startswith("Ceramic"):
            bs = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bs.inputs["Base Color"].default_value = (0.931, 0.648, 0.228, 1)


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
    for i, (x, y, w) in enumerate(
        (
            (0.339, 0.496, 0.544),
            (0.728, 0.688, 0.228),
            (0.814, 0.332, 0.139),
            (0.579, 0.897, 0.068),
            (0.517, 0.082, 0.08),
            (0.899, 0.763, 0.066),
        )
    ):
        prop(scene, course.mine(), (8 - 3 * i, -6, 8 + i % 3), -17 + 21 * i, (x, y), w, i * 6)
    light(scene, (0.907, 0.787, 1), (0.158, 0.618, 1))


def training(scene, sol):
    if sol:
        celestial.space(scene, 801, (0.073, 0.097, 0.321), (0.44, 0.49, 1))
        planet, radius = celestial.globe(scene, 106, 0.869, 0.791, 0.419, 144, *OCHRE, bands=True)
        celestial.belt(planet, radius, 231, (0.747, 0.575, 0.401))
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
            course.checkpoint("Ice" if sol else "Amber", not sol),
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


def pulse(source, target, color, radius, start, end):
    vector = target - source
    center = source + vector * ((start + end) / 2)
    for scale, power, fraction in ((1.0, 22, 1), (0.5, 54, 0.95)):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=12,
            radius=radius * scale,
            depth=(end - start) * fraction * vector.length,
            location=center,
        )
        beam = bpy.context.object
        beam.name = "Practice bolt"
        beam.rotation_mode = "QUATERNION"
        beam.rotation_quaternion = vector.to_track_quat("Z", "Y")
        material = bpy.data.materials.new("Phosphor")
        shader = celestial.Shader(material)
        shader.wire(shader.node("OutputMaterial").inputs[0], shader.glow((*color, 1), power))
        beam.data.materials.append(material)


def combat(scene):
    celestial.space(scene, 26, (0.109, 0.054, 0.176), (0.512, 0.19, 0.063))
    celestial.globe(scene, 113, 0.881, -0.117, 0.864, 122, *PELAGIC)
    fighter = ship(scene, "kite", (-11, 16, 11), 7, (0.327, 0.334), 0.577)
    opponent = ship(scene, "sable", (14, -13, 7), -12, (0.793, 0.775), 0.278, 13)
    for s in (-1, 1):
        a = fighter.matrix_world @ Vector((s * 3.36, -4.72, -0.20))
        b = opponent.matrix_world @ Vector((s * 1.08, 0, 0.18))
        pulse(a, b, (0.048, 0.74, 1), 0.095, 0.18, 0.401)
        pulse(a, b, (0.088, 0.774, 1), 0.077, 0.55, 0.684)
        lamp = bpy.data.lights.new("Muzzle spill", "POINT")
        lamp.energy = 87
        lamp.color = (0.045, 0.764, 1)
        lamp.shadow_soft_size = 0.65
        light_obj = stage.item(lamp.name, lamp, scene.collection)
        light_obj.location = a + (b - a) * 0.045
    light(scene)


def blockade(scene):
    celestial.space(scene, 334, (0.011, 0.248, 0.271), (0.403, 0.89, 0.842))
    celestial.globe(scene, 315, -0.05, 0.183, 0.895, 152, *OCHRE)
    ship(scene, "ibis", (-16, -14, 8), 5, (0.489, 0.475), 0.788)
    ship(scene, "sable", (-16, -14, 7), -2, (0.817, 0.791), 0.196, 11)
    light(scene, (0.994, 0.825, 0.708), (0.431, 0.947, 0.968))


def convoy(scene):
    celestial.space(scene, 997, (0.069, 0.105, 0.284), (0.837, 0.372, 0.561))
    celestial.globe(scene, 97, 0.094, 1.027, 0.625, 144, *OCHRE)
    cargo = ship(scene, "tern", (-16, 15, 5), -6, (0.692, 0.551), 0.552, 15)
    escort = ship(scene, "sable", (-6, 14, 7), -12, (0.207, 0.299), 0.364, -13)
    ship(scene, "sable", (-4, 17, 4), -19, (0.593, 0.842), 0.137, 28)
    for s in (-1, 1):
        muzzle = escort.matrix_world @ Vector((s * 2.46, -4.39, -0.39))
        goal = escort.matrix_world @ Vector((s * 2.46, -26, -0.39))
        pulse(muzzle, goal, (0.067, 0.746, 1), 0.057, 0.097, 0.346)
    horizon = celestial.plane(scene, 1.083, 1.169, 40)[0]
    pulse(horizon, cargo.location + Vector((0, 0, 3)), (1, 0.078, 0.029), 0.054, 0.367, 0.681)
    light(scene, (1, 0.789, 0.625), (0.312, 0.568, 1))


def hospital(scene):
    celestial.space(scene, 269, (0.049, 0.201, 0.193), (0.318, 0.865, 0.745))
    debris.field(
        scene,
        73,
        [
            (0.074, 0.902, 0.279, 17),
            (0.862, 0.107, 0.289, -16),
            (0.941, 0.839, 0.123, 19),
            (0.278, 0.081, 0.056, 9),
            (0.425, 0.898, 0.094, 29),
            (0.027, 0.341, 0.121, 5),
        ],
    )
    ship(scene, "haven", (14, -15, 11.6), -3, (0.486, 0.498), 0.756)
    prop(scene, debris.panel(), (13, -3, 15), 42, (0.777, 0.314), 0.106, 17)
    light(scene, (1, 0.878, 0.776), (0.482, 1, 0.733))


def rescue(scene):
    celestial.space(scene, 418, (0.143, 0.085, 0.298), (0.769, 0.444, 0.329))
    debris.field(
        scene,
        148,
        [
            (0.024, 0.099, 0.137, 26),
            (-0.014, 0.911, 0.295, -11),
            (0.593, 0.892, 0.074, 23),
            (0.977, 0.113, 0.236, -14),
            (0.481, 0.028, 0.161, 15),
            (0.894, 0.929, 0.123, 21),
        ],
    )
    ship(scene, "haven", (-11, 16, 7), 5, (0.669, 0.581), 0.552, 8)
    ship(scene, "sable", (-10.8, 13, 10), -11, (0.212, 0.328), 0.318, -12)
    prop(scene, debris.panel(), (7, -8, 15), 24, (0.662, 0.151), 0.096, -13)
    prop(scene, debris.panel(), (-2, 3, 7), -25, (0.282, 0.815), 0.087, 18)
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
    scene.view_settings.exposure = -0.47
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

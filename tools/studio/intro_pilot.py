"""Build the opening battle pass with Blender 3.3.1 in factory background mode."""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import briefing, celestial, stage

FIRST, HERO, OUT = 503, 533, 659


def sky(scene):
    scene.world = bpy.data.worlds.new("Red limb")
    g = celestial.Shader(scene.world)
    ray = g.node("TexCoord").outputs["Normal"]
    point = g.vector("MULTIPLY", ray, (-2, -2, -2))
    delta = g.vector("SUBTRACT", point, (0.59, 1.88, 0.34))
    radius = g.vector("DOT_PRODUCT", delta, delta)
    dust = g.noise(point, 4, 7, 0.64, 0.28)
    gas = g.ramp(
        radius,
        [
            (0, (0.27, 0.008, 0.001)),
            (0.09, (0.07, 0.002, 0.001)),
            (0.32, (0.009, 0.0004, 0.001)),
            (0.57, (0.0002, 0.0003, 0.0005)),
        ],
    )
    color = g.blend("MULTIPLY", gas, dust)
    for rate, size, power in [(67, 0.032, 0.44), (27, 0.023, 1.4)]:
        stars = g.node("TexVoronoi")
        stars.voronoi_dimensions = "2D"
        stars.inputs["Scale"].default_value = rate
        plane = g.node("SeparateXYZ")
        g.wire(plane.inputs[0], point)
        uv = g.node("CombineXYZ")
        g.wire(uv.inputs[0], plane.outputs["X"])
        g.wire(uv.inputs[1], plane.outputs["Z"])
        g.wire(stars.inputs["Vector"], uv.outputs[0])
        dot = g.ramp(stars.outputs["Distance"], [(0, (power,) * 3), (size, (0, 0, 0))])
        color = g.blend("ADD", color, dot, stars.outputs["Color"])
    fill = g.glow((0.055, 0.065, 0.10, 1))
    camera = g.node("LightPath").outputs["Is Camera Ray"]
    fade = g.node("Value").outputs[0]
    for frame, strength in [(FIRST, 0.025), (508, 1)]:
        fade.default_value = strength
        fade.keyframe_insert("default_value", frame=frame)
    g.wire(g.node("OutputWorld").inputs[0], g.mix(camera, fill, g.glow(color, fade)))


def prototype(name):
    """Share the packed meshes and engine materials across the formation."""
    root, meshes = briefing.model(name)
    group = bpy.data.collections.new(name)
    if name == "pegasus":
        for anchor in root.children:
            if anchor.name.startswith("anchor.exhaust.") and ".pod" not in anchor.name:
                briefing.plume(anchor, 10, 0.48)
                material = bpy.context.object.active_material
                material.node_tree.nodes["Emission"].inputs[
                    "Strength"
                ].default_value = 6
    for obj in [root, *root.children_recursive]:
        for collection in obj.users_collection:
            collection.objects.unlink(obj)
        group.objects.link(obj)
    return group, meshes


def flight(scene, rig, model, angle, roll, depth, marks):
    """Key the projected center and width in 640 by 480 plate coordinates."""
    group, meshes = model
    ship = stage.item(group.name, None, scene.collection)
    ship.instance_type = "COLLECTION"
    ship.instance_collection = group
    _, span = celestial.plane(scene, 0.5, 0.5, depth)
    # The template lives outside the scene. Project its vertices in the instance basis.

    view = (-Vector(angle)).to_track_quat("-Z", "Y")
    ship.rotation_mode = "QUATERNION"
    ship.rotation_quaternion = (
        Quaternion((0, 1, 0), radians(roll))
        @ scene.camera.rotation_euler.to_quaternion()
        @ view.inverted()
    )
    vertices = [
        ship.rotation_quaternion @ (mesh.matrix_world @ v.co)
        for mesh in meshes
        for v in mesh.data.vertices
    ]
    low = Vector(tuple(min(v[i] for v in vertices) for i in range(3)))
    high = Vector(tuple(max(v[i] for v in vertices) for i in range(3)))
    ship.parent = rig
    for frame, x, y, size in marks:
        scale = span * size / (640 * (high.x - low.x))
        center = celestial.plane(scene, x / 640, 1 - y / 480, depth)[0]
        ship.location = center - (low + high) * (scale / 2) - rig.location
        ship.scale = (scale,) * 3
        ship.keyframe_insert("location", frame=frame)
        ship.keyframe_insert("scale", frame=frame)
    for curve in ship.animation_data.action.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = "LINEAR"


def squadron(scene):
    rig = stage.item("Pan", None, scene.collection)
    rig.location = scene.camera.location
    bpy.context.view_layer.update()
    scene.camera.parent = rig
    scene.camera.matrix_parent_inverse = rig.matrix_world.inverted()
    pegasus = prototype("pegasus")
    for x, y, width, depth, speed, elevation in [
        (330, 224, 210, 40, 26, 11),
        (394, 322, 324, 0, 37, 16),
    ]:
        marks = [(HERO + n, x + n * speed, y + n * 2, width) for n in (-23, 0, 22)]
        flight(scene, rig, pegasus, (-60, -9, elevation), 2, depth, marks)
    flight(
        scene,
        rig,
        pegasus,
        (-48, 10, 15),
        9,
        -16,
        [(537, -510, 252, 350), (555, 310, 320, 460), (569, 1050, 425, 520)],
    )
    flight(
        scene,
        rig,
        pegasus,
        (-12, 21, 10),
        10,
        -8,
        [
            (575, -180, 200, 92),
            (590, 262, 243, 150),
            (606, 528, 351, 328),
            (616, 853, 550, 460),
        ],
    )
    for name, x, y, size, depth in [
        ("galspan_carrier", 264, 201, 172, 160),
        ("galspan_cruiser", 464, 232, 216, 108),
    ]:
        flight(
            scene,
            rig,
            prototype(name),
            (-9, -24, 10),
            4,
            depth,
            [
                (536, -155, 165, 6),
                (553, 90 + x / 6, 166, size / 9),
                (589, x / 2, 195, size / 3),
                (646, x, y, size),
                (658, x * 1.25, y, size * 1.32),
            ],
        )
    for i in range(6):
        x, y = 180 + i * 46, 277 + (i % 3) * 29
        flight(
            scene,
            rig,
            pegasus,
            (-7, 18, 9),
            12,
            64 + i,
            [
                (549, -155, 188, 3),
                (580, x / 2, 220, 7),
                (646, x, y, 22),
                (658, x * 1.2, y + 36, 30),
            ],
        )
    for frame, yaw in [
        (FIRST, -0.08),
        (519, -0.075),
        (HERO, 0),
        (569, 0.53),
        (658, 0.61),
    ]:
        rig.rotation_euler.z = yaw
        rig.keyframe_insert("rotation_euler", frame=frame)


def build(draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, 960 if draft else 2880, 4 if draft else 64, "OPTIX")
    scene.cycles.use_adaptive_sampling = False
    scene.frame_start, scene.frame_end = FIRST, OUT - 1
    scene.render.fps = 15
    scene.render.fps_base = 1
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.045
    scene.view_settings.exposure = -0.65
    camera = scene.camera
    camera.name = camera.data.name = "Squadron pass"
    camera.location = (0, -74, 0)
    camera.data.lens = 72
    camera.data.shift_y = 0
    camera.data.clip_end = 1024
    sky(scene)
    briefing.light(scene, (1, 0.85, 0.82), (0.92, 0.42, 0.24))
    briefing.picture.light(
        scene, "Silver card", 16000, (-10, -22, 4), 14, (1, 0.91, 0.88)
    )
    squadron(scene)
    for frame, label in [
        (FIRST, "Fade up"),
        (HERO, "Pair"),
        (555, "Wingman"),
        (646, "Fleet"),
        (OUT, "Cut to attack"),
    ]:
        scene.timeline_markers.new(label, frame=frame)
    scene.frame_set(HERO)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        parser.error("Use Blender -b --factory-startup")
    directory = args.directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    scene = build(args.draft)
    scene.render.filepath = ""
    bpy.ops.file.pack_all()
    for image in bpy.data.images:
        if image.source == "FILE" and not image.packed_file:
            raise RuntimeError("Unpacked image " + image.name)
        image.filepath_raw = ""
    # The factory Shading workspace remembers the OS Documents directory.
    # Overwrite its fixed-size buffer before clearing the visible string.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "FILE_BROWSER":
                params = area.spaces.active.params
                params.directory = b"_" * 1023
                params.directory = b""
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(directory / "intro_shot.blend"), relative_remap=False
    )
    for aspect, width in (("4x3", 2880), ("16x9", 3840)):
        scene.render.resolution_x = width // 3 if args.draft else width
        scene.camera.data.sensor_width = 36 * width / 2880
        scene.render.filepath = str(directory / f"intro_shot_{aspect}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()

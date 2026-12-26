"""Produce diagnostic and review views from an actual GLB in factory-startup Blender."""

from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ANGLES = {
    "broadside": (15, -14, 9),
    "low": (15, -15, 3.8),
    "bow": (0, -20, 0),
    "loadout": (0, -0.001, 25),
    "catalog": (8, -13, 11.7),
    "front": (11, -16, 11),
    "quarter": (12.4, -15.6, 7.6),
    "rear": (-10, 16, 5.2),
    "top": (0, -0.001, 25),
    "side": (20, 0, 1.3),
    "belly": (-12, -11, -10),
    "chase": (3, 17, 4.6),
    "relay": (9, -16, 5.8),
}


def look(obj, point):
    obj.rotation_euler = (point - obj.location).to_track_quat("-Z", "Y").to_euler()


def reach(scene):
    """How far the light rig stands back. Fighters keep the original stand, large hulls scale it."""
    spots = [m.matrix_world @ v.co for m in scene.objects if m.type == "MESH" for v in m.data.vertices]
    longest = max(max(axis) - min(axis) for axis in zip(*spots))
    return longest / 14 if longest > 20 else 1.0


def light(scene, label, power, direction, size, color, scale=1.0):
    data = bpy.data.lights.new(label, "AREA")
    data.shape = "DISK"
    data.size = size * scale
    data.color = color
    data.energy = power * scale**2
    node = bpy.data.objects.new(label, data)
    scene.collection.objects.link(node)
    node.location = Vector(direction) * scale
    look(node, Vector())


def environment(scene):
    world = bpy.data.worlds.new("Deep field")
    world.use_nodes = True
    scene.world = world
    tree = world.node_tree
    nodes, link = tree.nodes, tree.links.new
    bg = nodes.get("Background")
    bg.inputs["Color"].default_value = (0.052, 0.081, 0.145, 1)
    bg.inputs["Strength"].default_value = 0.55
    coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexVoronoi")
    noise.inputs["Scale"].default_value = 142
    link(coord.outputs["Window"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.014
    ramp.color_ramp.elements[0].color = (0.36, 0.49, 0.56, 1)
    ramp.color_ramp.elements[1].position = 0.093
    ramp.color_ramp.elements[1].color = (0.0027, 0.0051, 0.0113, 1)
    link(noise.outputs["Distance"], ramp.inputs["Fac"])
    dark = nodes.new("ShaderNodeBackground")
    link(ramp.outputs["Color"], dark.inputs["Color"])
    path = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    link(path.outputs["Is Camera Ray"], mix.inputs[0])
    link(bg.outputs[0], mix.inputs[1])
    link(dark.outputs[0], mix.inputs[2])
    link(mix.outputs[0], nodes.get("World Output").inputs["Surface"])
    scale = reach(scene)
    light(scene, "Key", 5240, (-9, -6, 11), 5, (1, 0.886, 0.75), scale)
    light(scene, "Rim", 7300, (2, 11, 7), 6, (0.52, 0.79, 1.0), scale)
    light(scene, "Strip", 1380, (10, -5, 2.3), 7, (0.67, 0.805, 1.0), scale)
    light(scene, "Earth bounce", 1020, (-4, -1, -8), 7, (0.58, 0.70, 1.0), scale)
    light(scene, "Backlight", 1950, (-9, 5, -1), 4, (1, 0.47, 0.19), scale)
    scene.use_nodes = True
    tree = scene.node_tree
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 2.0
    glare.size = 8 if scene.render.resolution_x > 2200 else 6
    glare.mix = -0.58
    tree.links.new(tree.nodes.get("Render Layers").outputs[0], glare.inputs[0])
    tree.links.new(glare.outputs[0], tree.nodes.get("Composite").inputs[0])


def camera(scene, view):
    data = bpy.data.cameras.new("Inspection")
    obj = bpy.data.objects.new("Inspection", data)
    scene.collection.objects.link(obj)
    scene.camera = obj
    obj.location = Vector(ANGLES[view]).normalized() * 38
    look(obj, Vector())
    # Negative Y is the bow. Put it at the top of both ship equipment screens.
    if view == "loadout":
        obj.rotation_euler.rotate_axis("Z", pi)
    data.type = "ORTHO"
    bpy.context.view_layer.update()
    inv = obj.matrix_world.inverted()
    points = []
    for mesh in scene.objects:
        if mesh.type == "MESH":
            transform = inv @ mesh.matrix_world
            points.extend(transform @ v.co for v in mesh.data.vertices)
    x, y, _ = zip(*points)
    width, height = max(x) - min(x), max(y) - min(y)
    aspect = scene.render.resolution_x / scene.render.resolution_y
    if view == "catalog":
        data.ortho_scale = max(width, height * aspect) * 1.21
    elif view == "loadout":
        data.ortho_scale = max(width / aspect, height) * 1.045
    else:
        data.ortho_scale = max(width, height * aspect) * 1.147
    obj.location += obj.matrix_world.to_3x3() @ Vector(((max(x) + min(x)) / 2, (max(y) + min(y)) / 2, 0))


def render(source, output, view, width, samples, device, height):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Start the review tool from a fresh Blender process")
    if Path(output).exists():
        raise FileExistsError(output)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(filepath=str(source))
    if "FINISHED" not in result:
        raise RuntimeError("Cannot open GLB")
    scene = bpy.context.scene
    # The fixed inspection lights and camera are laid out for fighter-sized models.
    # Fit large hulls inside that rig without changing source dimensions or UVs.
    span = max(max(obj.dimensions) for obj in scene.objects if obj.type == "MESH")
    if span > 60:
        for obj in scene.objects:
            if obj.parent is None:
                obj.scale *= 18 / span
        bpy.context.view_layer.update()
    scene.render.engine = "CYCLES"
    if device != "CPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = device
        prefs.get_devices()
        if not any(card.type == device for card in prefs.devices):
            raise RuntimeError(f"No {device} device")
        for card in prefs.devices:
            card.use = card.type == device
        scene.cycles.device = "GPU"
    scene.cycles.samples = int(samples)
    scene.cycles.max_bounces = 5
    scene.cycles.use_denoising = True
    scene.cycles.seed = 7
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = int(width)
    plate = view in ("loadout", "catalog")
    scene.render.resolution_y = int(height)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if plate else "RGB"
    scene.render.film_transparent = plate
    scene.render.filepath = str(Path(output).resolve())
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = -0.4
    environment(scene)
    camera(scene, view)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :])

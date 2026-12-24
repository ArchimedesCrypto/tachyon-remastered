"""Build the editable station scenes and render their independent plate art."""

from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.studio import concourse, europa
from tools.studio.author import item, normals, part_mesh

ROOT = Path(__file__).resolve().parents[2]
SURFACES = {
    # Linear albedo, metal, roughness
    "Charcoal": ((0.026, 0.041, 0.064), 0.42, 0.38),
    "Rubber": ((0.008, 0.013, 0.022), 0.07, 0.46),
    "Deck": ((0.119, 0.15, 0.168), 0.64, 0.28),
    "Iron": ((0.064, 0.087, 0.121), 0.69, 0.39),
    "Steel": ((0.156, 0.195, 0.247), 0.72, 0.31),
    "Nickel": ((0.289, 0.352, 0.407), 0.82, 0.265),
    "Aluminium": ((0.481, 0.548, 0.583), 0.55, 0.345),
    "Copper": ((0.611, 0.225, 0.054), 0.67, 0.282),
    "Ochre": ((0.643, 0.254, 0.048), 0.39, 0.326),
    "Ivory": ((0.729, 0.781, 0.76), 0.18, 0.328),
    "Glass": ((0.012, 0.066, 0.083), 0.56, 0.146),
    "Screen": ((0.002, 0.008, 0.016), 0.025, 0.495),
    "Gold": ((0.895, 0.56, 0.068), 0.57, 0.28),
}
LAMPS = {
    "White": ((1.0, 0.862, 0.68), 5.7),
    "Ice": ((0.23, 0.846, 1.0), 4.7),
    "Azure": ((0.056, 0.4, 1.0), 3.7),
    "Amber": ((1.0, 0.278, 0.045), 5.4),
    "Frost": ((0.698, 0.842, 0.877), 1.12),
}


def surface(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    if name in LAMPS:
        tint, power = LAMPS[name]
        bs.inputs["Base Color"].default_value = (*tint, 1)
        bs.inputs["Emission"].default_value = (*tint, 1)
        bs.inputs["Emission Strength"].default_value = power
        if hasattr(mat.cycles, "use_multiple_importance_sampling"):
            mat.cycles.use_multiple_importance_sampling = False
        return mat
    albedo, metal, rough = SURFACES[name]
    mat.diffuse_color = (*albedo, 1)
    bs.inputs["Base Color"].default_value = (*albedo, 1)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    if name in ("Glass", "Screen"):
        bs.inputs["Clearcoat"].default_value = 0.38 if name == "Glass" else 0.0
        if name == "Screen":
            bs.inputs["Specular"].default_value = 0.13
        return mat
    coord = nodes.new("ShaderNodeTexCoord")
    # Break up broad reflections with scuffed metal, brushed across each panel.
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 3.94
    grain.inputs["Detail"].default_value = 6.0
    grain.inputs["Roughness"].default_value = 0.72
    link(coord.outputs["Object"], grain.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = (rough * 0.556,) * 3 + (1,)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (rough * 1.61,) * 3 + (1,)
    link(grain.outputs["Fac"], ramp.inputs[0])
    link(ramp.outputs[0], bs.inputs["Roughness"])
    fine = nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 161
    fine.inputs["Detail"].default_value = 2.6
    link(coord.outputs["Object"], fine.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.187 if name == "Deck" else 0.109
    bump.inputs["Distance"].default_value = 0.00076
    link(fine.outputs[0], bump.inputs["Height"])
    link(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


def realize(scene, kit):
    mats = {}
    sections = {}
    for (section, finish, bevel), body in kit.bodies.items():
        if section not in sections:
            sections[section] = bpy.data.collections.new(section)
            scene.collection.children.link(sections[section])
        if finish not in mats:
            mats[finish] = surface(finish)
        name = section + " | " + finish
        mesh = part_mesh(name, body, mats[finish], 0.37)
        obj = item(name, mesh, sections[section])
        if bevel:
            mod = obj.modifiers.new("Edge radius", "BEVEL")
            mod.width = bevel
            mod.segments = 3
            mod.limit_method = "ANGLE"
            mod.angle_limit = 0.67
            mod.harden_normals = True
        normals(obj)


def light(scene, name, position, focus, power, tint, size, depth=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = tint
    data.shape = "RECTANGLE" if depth else "DISK"
    data.size = size
    if depth:
        data.size_y = depth
    obj = item(name, data, scene.collection)
    obj.location = Vector(position)
    obj.rotation_euler = (
        (Vector(focus) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


def studio(scene):
    scene.world = bpy.data.worlds.new("Ambient")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.087, 0.157, 0.323, 1)
    bg.inputs[1].default_value = 0.37
    light(
        scene,
        "Skylight",
        (0, 12.57, 4.23),
        (-1, 3.7, 0.87),
        1533,
        (0.271, 0.585, 1),
        4.91,
        2.2,
    )
    light(
        scene,
        "Chart lamp",
        (-0.4, 5.44, 5.49),
        (-0.4, 5.83, 1.2),
        463,
        (0.949, 0.944, 1),
        1.715,
    )
    light(
        scene,
        "Warm bounce",
        (-4.6, 3.12, 3.14),
        (-0.4, 5.8, 0.8),
        476,
        (1, 0.375, 0.138),
        1.45,
        3.136,
    )
    light(
        scene,
        "Pilot fill",
        (2.93, 1.79, 3.02),
        (1.8, 3.62, 1.15),
        105,
        (0.537, 0.757, 1),
        1.78,
        1.0,
    )
    light(
        scene,
        "Table reflection",
        (-0.45, 5.71, 2.12),
        (-0.45, 5.75, 1.4),
        42,
        (0.156, 0.869, 1),
        0.67,
    )
    light(
        scene,
        "Ambient bounce",
        (0, 0.3, 4.2),
        (0, 12.97, 2.6),
        316,
        (0.401, 0.58, 0.799),
        3.61,
    )
    for s in (-1, 1):
        x = 5.1 * s
        light(
            scene,
            "Door header",
            (x, 12.28, 3.89),
            (x, 13.67, 0.382),
            387,
            (1, 0.318, 0.09) if s < 0 else (0.215, 0.671, 1),
            1.68,
            0.29,
        )
        light(
            scene,
            "Aisle light",
            (4.48 * s, 8.36, 5.35),
            (3.93 * s, 10, 1.37),
            410,
            (0.789, 0.85, 1),
            2.8,
            0.86,
        )
        light(
            scene,
            "Reflector",
            (x, 11.93, 0.46),
            (x, 9.45, 0.08),
            62,
            (1, 0.44, 0.09) if s < 0 else (0.215, 0.63, 1),
            2.18,
            0.16,
        )


def daylight(scene):
    scene.world = bpy.data.worlds.new("Jovian reflected light")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.129, 0.189, 0.309, 1)
    bg.inputs[1].default_value = 0.418
    light(
        scene,
        "Window key",
        (5.49, 15.66, 4.85),
        (-1.33, 3.4, 1.14),
        2590,
        (1, 0.533, 0.24),
        4.76,
        3.73,
    )
    light(
        scene,
        "Truss lamps",
        (-1.68, 8.92, 6.32),
        (0, 6.51, 0.46),
        878,
        (0.625, 0.796, 1),
        5.6,
        1.92,
    )
    light(
        scene,
        "Desk canopy",
        (-0.81, 4.53, 4.96),
        (-0.79, 4.15, 1.2),
        422,
        (0.843, 0.954, 1),
        1.841,
        1.55,
    )
    light(
        scene,
        "Dial bounce",
        (-0.17, 4.08, 1.799),
        (-0.21, 4.65, 2.27),
        19,
        (0.11, 0.774, 1),
        0.646,
    )
    light(
        scene,
        "Floor return",
        (2.1, 0.36, 2.39),
        (-0.61, 4.37, 0.91),
        192,
        (0.477, 0.694, 1),
        2.284,
    )
    light(
        scene,
        "Warm return",
        (-2.94, 2.21, 1.32),
        (-0.68, 3.589, 1.21),
        77,
        (1, 0.414, 0.16),
        1.315,
        1.14,
    )
    light(
        scene,
        "Pressure seal",
        (-3.3, 12.6, 5.18),
        (-3.2, 14.759, 2.87),
        237,
        (0.215, 0.71, 1),
        2.91,
        0.387,
    )
    light(
        scene,
        "Transit header",
        (-6.19, 10.91, 3.371),
        (-6.31, 12.25, 0.67),
        254,
        (1, 0.415, 0.11),
        1.447,
        0.245,
    )
    light(
        scene,
        "Sign rake",
        (-3.82, 7.278, 5.911),
        (-6.106, 12.33, 3.696),
        416,
        (0.695, 0.87, 1),
        2.611,
        2.054,
    )
    light(
        scene,
        "Concourse fill",
        (4.312, 6.357, 5.089),
        (4, 10, 1.317),
        371,
        (0.315, 0.651, 1),
        3.14,
    )


def backdrop(sol=False):
    # Both maps belong to this project. The star field is on a distant card.
    # The planet has its own spherical geometry, UVs and grazing glow.
    maps = ("night", "giant") if sol else ("spire", "ocean")
    for name in maps:
        sky = name == maps[0]
        if sky:
            bpy.ops.mesh.primitive_plane_add(
                size=2, location=(0, 181, 3), rotation=(pi / 2, 0, 0)
            )
            obj = bpy.context.object
            obj.scale = (147, 147, 1)
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(
                segments=160,
                ring_count=96,
                radius=16.54 if sol else 29.2,
                location=(16.23, 84, 6.92) if sol else (-13.5, 80, -15.6),
            )
            obj = bpy.context.object
            obj.rotation_euler = (0.196, 0.29, -1.426) if sol else (0.45, -0.76, 0.28)
            for face in obj.data.polygons:
                face.use_smooth = True
        obj.name = "Star field" if sky else "Horizon"
        m = bpy.data.materials.new("Observation window | " + name)
        m.use_nodes = True
        n, link = m.node_tree.nodes, m.node_tree.links.new
        image = n.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(
            str(ROOT / "assets/studies/orbit/r01" / (name + ".png"))
        )
        emit = n.new("ShaderNodeEmission")
        if sky:
            emit.inputs["Strength"].default_value = 8.2
            link(image.outputs["Color"], emit.inputs[0])
        else:
            layer = n.new("ShaderNodeLayerWeight")
            layer.inputs["Blend"].default_value = 0.32
            ramp = n.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0
            ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
            ramp.color_ramp.elements[1].position = 0.88
            ramp.color_ramp.elements[1].color = (0.145, 0.394, 0.848, 1)
            ramp.color_ramp.elements.new(0.996).color = (0.55, 1.092, 1.683, 1)
            if sol:
                ramp.color_ramp.elements[1].color = (0.823, 0.388, 0.074, 1)
                ramp.color_ramp.elements[2].color = (1.428, 0.962, 0.465, 1)
            link(layer.outputs["Facing"], ramp.inputs[0])
            add = n.new("ShaderNodeMixRGB")
            add.blend_type = "ADD"
            add.inputs[0].default_value = 0.88
            link(image.outputs[0], add.inputs[1])
            link(ramp.outputs[0], add.inputs[2])
            link(add.outputs[0], emit.inputs[0])
            emit.inputs["Strength"].default_value = 1.59 if sol else 1.88
        link(emit.outputs[0], n.get("Material Output").inputs[0])
        obj.data.materials.append(m)
        obj.visible_diffuse = False
        obj.visible_shadow = False


def markings(scene, sol=False):
    path = ROOT / ".local/glide/sources/type/BarlowSemiCondensed-SemiBold.ttf"
    if not path.is_file():
        raise FileNotFoundError(
            "Prepare the Barlow face with the local renderer build first"
        )
    face = bpy.data.fonts.load(str(path))
    pigment = surface("Frost")
    signs = (
        [(msg, concourse.point(x, y, d), size) for msg, x, y, d, size in europa.SIGNS]
        if sol
        else [
            ("TRANSIT    01", (-5.12, 12.968, 4.24), 0.427),
            ("HANGAR    02", (5.12, 12.968, 4.24), 0.427),
        ]
    )
    for msg, position, size in signs:
        txt = bpy.data.curves.new(msg, "FONT")
        txt.font = face
        txt.body = msg
        txt.align_x = "CENTER"
        txt.align_y = "CENTER"
        txt.space_character = 1.28
        txt.size = size
        txt.extrude = 0.001
        txt.materials.append(pigment)
        sign = item(msg, txt, scene.collection)
        sign.location = position
        sign.rotation_euler = (pi / 2, 0, 0)


def settings(scene, width, samples, device):
    cam = bpy.data.cameras.new("Concourse")
    cam.sensor_fit = "HORIZONTAL"
    cam.sensor_width = 36
    cam.lens = 36 * concourse.FOCAL / 640
    cam.shift_y = (concourse.HORIZON - 240) / 640
    cam.clip_end = 400
    obj = item(cam.name, cam, scene.collection)
    obj.location = (0, 0, concourse.EYE)
    obj.rotation_euler = (pi / 2, 0, 0)
    scene.camera = obj
    scene.render.engine = "CYCLES"
    if device != "CPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = device
        prefs.get_devices()
        if not any(card.type == device for card in prefs.devices):
            raise RuntimeError("No " + device + " device")
        for card in prefs.devices:
            card.use = card.type == device
        scene.cycles.device = "GPU"
    scene.cycles.samples = int(samples)
    scene.cycles.max_bounces = 5
    scene.cycles.sample_clamp_indirect = 4
    scene.cycles.use_denoising = True
    scene.cycles.seed = 137
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(width) * 3 // 4
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = -0.753
    scene.use_nodes = True
    tree = scene.node_tree
    glow = tree.nodes.new("CompositorNodeGlare")
    glow.glare_type = "FOG_GLOW"
    glow.quality = "HIGH"
    glow.threshold = 1.3
    glow.size = 8 if int(width) >= 2000 else 7
    glow.mix = -0.67
    tree.links.new(tree.nodes.get("Render Layers").outputs[0], glow.inputs[0])
    tree.links.new(glow.outputs[0], tree.nodes.get("Composite").inputs[0])


def render(destination, width, samples, device, room="alpha"):
    if room not in ("alpha", "europa"):
        raise ValueError("Unknown station")
    sol = room == "europa"
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use a fresh background Blender session")
    output = Path(destination).resolve()
    if int(width) not in (960, 1280, 1920, 2880, 3840) or not 1 <= int(samples) <= 512:
        raise ValueError("Invalid render settings")
    if (
        output.suffix.lower() != ".png"
        or output.exists()
        or output.with_suffix(".blend").exists()
    ):
        raise ValueError("Select a new PNG and Blender output name")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    settings(scene, width, samples, device)
    realize(scene, europa.departures() if sol else concourse.alpha())
    if sol:
        daylight(scene)
    else:
        studio(scene)
    markings(scene, sol)
    backdrop(sol)
    scene.render.filepath = str(output)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(output.with_suffix(".blend")), compress=True, relative_remap=True
    )
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :])

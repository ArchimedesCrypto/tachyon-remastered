"""Build and review the four special story mission studies.

    python -m tools.studio.special_mission_props paint NAME
    python -m tools.studio.special_mission_props build NAME [--replace]
    python -m tools.studio.special_mission_props review NAME [--samples 256] [--replace]

Maps are painted on the host, then a factory-startup Blender process assembles the
editable source and exports both detail levels. Reviews are rendered from the exported
GLB, never from the source file.
"""

import argparse
import json
from math import radians
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

NAMES = ("malkar_sistine_chapel", "mars_billboard", "sol_shuttle_exile", "boo_special_object")
WORK = ROOT / ".local" / "special-missions"
PLATE = (3840, 2160)

# Linear factors. A finish without a map uses its display color.
# name: (map or display color, metallic, roughness, extra)
FINISHES = {
    "malkar_sistine_chapel": {
        **{f"Fresco {i}": (f"Fresco {i}", 0.0, 0.86, {"wear": "Plaster MR"}) for i in range(1, 9)},
        "Roof tile": ("Roof tile", 0.0, 0.82, {}),
        "Stucco": ("Stucco", 0.0, 0.90, {}),
        "Masonry": ("Masonry", 0.0, 0.93, {}),
        "Gilt": ("dba63c", 0.92, 0.27, {}),
    },
    "mars_billboard": {
        **{f"Mars {i}": (f"Mars {i}", 0.0, 0.95, {"glow": 0.32}) for i in range(1, 5)},
        "Atmosphere": ("Atmosphere", 0.0, 1.0, {"glow": 0.55}),
    },
    "sol_shuttle_exile": {
        "Hull": ("Hull", 0.22, 0.42, {"wear": "Plating MR"}),
        "Navy": ("Navy", 0.22, 0.42, {"wear": "Plating MR"}),
        "Alloy": ("Alloy", 0.72, 0.38, {}),
        "Machinery": ("Machinery", 0.60, 0.48, {}),
        "Badge": ("Badge", 0.18, 0.36, {}),
        "Ink": ("14161c", 0.35, 0.46, {}),
        "Pearl": ("eceef6", 0.15, 0.30, {}),
        "Copper": ("a8703f", 0.85, 0.34, {}),
        "Glass": ("16263f", 0.40, 0.09, {"alpha": 0.86}),
        "Drive": ("Drive", 0.0, 1.0, {"glow": 5.0}),
        "Signal": ("Signal", 0.0, 0.30, {"glow": 3.4}),
    },
    "boo_special_object": {
        "Shell": ("Shell", 0.04, 0.24, {}),
        "Face": ("Face", 0.0, 0.62, {}),
        "Suit": ("Suit", 0.0, 0.85, {}),
        "Trim": ("35373c", 0.25, 0.42, {}),
        "Pack": ("Pack", 0.45, 0.45, {}),
        "Lamp": ("Lamp", 0.0, 0.30, {"glow": 2.2}),
        "Glass": ("5f6f7a", 0.0, 0.04, {"alpha": 0.10}),
    },
}
# Metres covered by one tile are the reciprocals of these projection rates.
TILING = {
    "sol_shuttle_exile": {"Hull": 1 / 5.2, "Navy": 1 / 5.2, "Alloy": 1 / 2.6, "Machinery": 1 / 2.4},
    "boo_special_object": {"Suit": 1 / 0.92, "Shell": 0.6, "Pack": 1 / 0.7},
}


# Host ------------------------------------------------------------------------
def paint(name, density=56):
    from tools.studio import special_mission_maps

    folder = WORK / name / "maps"
    folder.mkdir(parents=True, exist_ok=True)
    painter = special_mission_maps.PAINTERS[name]
    if name == "malkar_sistine_chapel":
        maps = painter(density, lambda text: print(text, flush=True))
    else:
        maps = painter()
    for key, pixels in maps.items():
        np.save(folder / (key + ".npy"), pixels)
    print(name, "painted", len(maps), "maps", flush=True)


def blender(action, *params):
    from tools.probe import blender_path

    subprocess.run(
        [str(blender_path()), "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
         "--python", str(Path(__file__).resolve()), "--", action, *map(str, params)],
        cwd=WORK, check=True, timeout=3600, stdout=None if os.environ.get("STUDIO_VERBOSE") else subprocess.DEVNULL,
    )


def install(source, target, replace):
    if target.exists() and not replace:
        raise FileExistsError(f"{target.relative_to(ROOT)} exists. Pass --replace to rebuild it.")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(source, target)


def build(name, replace=False):
    from tools.studio import library, scrub
    from tools.studio.contract import verify_pair

    spec = library.specification(name)
    maps = WORK / name / "maps"
    if not maps.is_dir():
        paint(name)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        blender("author", name, maps, folder)
        stats = verify_pair(folder, spec)
        scrub.clean(folder / "source.blend")
        for product in ("source.blend", "near.glb", "far.glb"):
            install(folder / product, library.location(spec, library.BUNDLED) / product, replace)
    for level, row in stats.items():
        print(name, level, row["triangles"], "triangles", row["batches"], "batches", row["bytes"], "bytes")


def review(name, samples=256, replace=False):
    from PIL import Image
    from tools.studio import library, scrub

    spec = library.specification(name)
    target = library.location(spec, library.BUNDLED)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        plate = Image.new("RGB", PLATE)
        area = 0
        for shot, (_, (left, top, width, height)) in SHOTS[name].items():
            out = folder / (shot + ".png")
            blender("render", name, target / "near.glb", out, shot, samples)
            with Image.open(out) as image:
                if image.size != (width, height):
                    raise RuntimeError("Unexpected panel size")
                plate.paste(image.convert("RGB"), (left, top))
            area += width * height
        if area != PLATE[0] * PLATE[1]:
            raise RuntimeError("Review panels do not fill the plate")
        plate.save(folder / "review.png", optimize=True)
        scrub.clean(folder / "review.png")
        install(folder / "review.png", target / "review.png", replace)


# Blender ---------------------------------------------------------------------
def kits(name):
    from tools.studio import sistine_chapel, special_mission_shapes as shapes

    maker = {
        "malkar_sistine_chapel": sistine_chapel.build,
        "mars_billboard": shapes.mars,
        "sol_shuttle_exile": shapes.shuttle,
        "boo_special_object": shapes.boo,
    }[name]
    return [maker(True), maker(False)]


def finish(name, row, folder, images):
    import bpy
    from tools.studio.finishes import linear, rgb, texture

    base, metal, rough, extra = row
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough

    def picture(key, color=True):
        if key not in images:
            pixels = np.load(folder / (key + ".npy"))
            images[key] = texture(key, pixels[::-1].astype(np.float32) / 255, color=color)
        node = nodes.new("ShaderNodeTexImage")
        node.image = images[key]
        return node

    if (folder / (base + ".npy")).is_file():
        diffuse = picture(base)
        diffuse.location = (-560, 300)
        link(diffuse.outputs["Color"], shader.inputs["Base Color"])
        mat.diffuse_color = (0.6, 0.6, 0.6, 1)
        if "glow" in extra:
            link(diffuse.outputs["Color"], shader.inputs["Emission"])
            shader.inputs["Emission Strength"].default_value = extra["glow"]
    else:
        mat.diffuse_color = (*linear(rgb(base)), 1)
        shader.inputs["Base Color"].default_value = mat.diffuse_color
    if "wear" in extra:
        wear = picture(extra["wear"], False)
        wear.location = (-840, -55)
        # Blender 3.3's glTF exporter recognizes Separate Color for packed MR.
        split = nodes.new("ShaderNodeSeparateColor")
        split.location = (-455, -35)
        link(wear.outputs["Color"], split.inputs[0])
        link(split.outputs["Green"], shader.inputs["Roughness"])
        link(split.outputs["Blue"], shader.inputs["Metallic"])
    if "alpha" in extra:
        shader.inputs["Alpha"].default_value = extra["alpha"]
        mat.blend_method = "BLEND"
        mat.show_transparent_back = False
    return mat


def skin_mesh(name, points, faces, uvs, material):
    """An authored surface keeps its winding and its painted coordinates."""
    import bmesh
    import bpy

    data = bpy.data.meshes.new(name)
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("Surface")
    verts = [bm.verts.new(p) for p in points]
    for face, chart in zip(faces, uvs):
        made = bm.faces.new([verts[i] for i in face])
        made.smooth = True
        for loop, uv in zip(made.loops, chart):
            loop[layer].uv = uv
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # Coincident rows, such as a chart's repeated column, share smooth normals.
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
    bm.normal_update()
    bm.to_mesh(data)
    bm.free()
    data.materials.append(material)
    data.use_auto_smooth = True
    data.auto_smooth_angle = radians(38)
    return data


def author(name, maps, folder):
    import bpy
    from tools.studio.author import export_level, item, normals, part_mesh

    folder, maps = Path(folder), Path(maps)
    design = json.loads((ROOT / "art" / (name + ".json")).read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    images = {}
    materials = {key: finish(key, row, maps, images) for key, row in FINISHES[name].items()}
    root = item(design["id"], None, scene.collection)
    root["contract"], root["revision"] = design["schema"], design["revision"]
    anchors = bpy.data.collections.new("Anchors")
    scene.collection.children.link(anchors)
    for key, position in design["anchors"].items():
        locator = item("anchor." + key, None, anchors, root)
        locator.location = position
        locator.empty_display_type = "ARROWS"
    for index, (level, kit) in enumerate(zip(design["levels"], kits(name))):
        group = bpy.data.collections.new(level["id"])
        scene.collection.children.link(group)
        merged = {}
        for part, paint_name, points, faces, uvs in kit.skins:
            row = merged.setdefault((part, paint_name), ([], [], []))
            start = len(row[0])
            row[0].extend(map(tuple, points))
            row[1].extend(tuple(start + i for i in f) for f in faces)
            row[2].extend(uvs)
        for (part, paint_name), (points, faces, uvs) in merged.items():
            label = f"{part} | {paint_name} | {level['id']} chart"
            obj = item(label, skin_mesh(label, points, faces, uvs, materials[paint_name]), group, root)
            normals(obj)
        for (part, paint_name, radius), body in getattr(kit, "bodies", {}).items():
            label = f"{part} | {paint_name} | {level['id']} {radius}"
            rate = TILING[name].get(paint_name, 1.0)
            obj = item(label, part_mesh(label, body, materials[paint_name], rate), group, root)
            if radius:
                bevel = obj.modifiers.new("Edge radius", "BEVEL")
                bevel.width, bevel.segments = radius, 2
                bevel.limit_method, bevel.angle_limit = "ANGLE", radians(22)
                bevel.harden_normals = True
            normals(obj)
        group.hide_render = group.hide_viewport = index > 0
    bpy.context.view_layer.update()
    if bpy.data.libraries or bpy.data.texts or any(image.packed_file is None for image in bpy.data.images):
        raise RuntimeError("Expected a self-contained source with packed maps")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    for level in design["levels"]:
        export_level(design, level["id"], folder / (level["id"] + ".glb"))


def lamp(scene, power, position, target, size, color, kind="AREA"):
    import bpy
    from mathutils import Vector

    data = bpy.data.lights.new("Key", kind)
    data.energy, data.color = power, color
    if kind == "AREA":
        data.shape, data.size = "DISK", size
    else:
        data.angle = size
    obj = bpy.data.objects.new("Key", data)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
    return obj


def deep_field(scene, ambient, strength, stars=0.9):
    """A dark star field for the camera with a separate soft fill for the model."""
    import bpy

    world = bpy.data.worlds.new("Deep field")
    world.use_nodes = True
    scene.world = world
    nodes, link = world.node_tree.nodes, world.node_tree.links.new
    fill = nodes.get("Background")
    fill.inputs["Color"].default_value = (*ambient, 1)
    fill.inputs["Strength"].default_value = strength
    coord = nodes.new("ShaderNodeTexCoord")
    cells = nodes.new("ShaderNodeTexVoronoi")
    cells.inputs["Scale"].default_value = 150
    link(coord.outputs["Generated"], cells.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = (stars, stars, stars * 1.08, 1)
    ramp.color_ramp.elements[1].position = 0.075
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    link(cells.outputs["Distance"], ramp.inputs["Fac"])
    cloud = nodes.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value = 2.2
    cloud.inputs["Detail"].default_value = 9
    link(coord.outputs["Generated"], cloud.inputs["Vector"])
    haze = nodes.new("ShaderNodeValToRGB")
    haze.color_ramp.elements[0].position = 0.42
    haze.color_ramp.elements[0].color = (0.0012, 0.0018, 0.0042, 1)
    haze.color_ramp.elements[1].position = 0.82
    haze.color_ramp.elements[1].color = (0.017, 0.022, 0.045, 1)
    link(cloud.outputs["Fac"], haze.inputs["Fac"])
    add = nodes.new("ShaderNodeMixRGB")
    add.blend_type = "ADD"
    add.inputs[0].default_value = 1
    link(ramp.outputs["Color"], add.inputs[1])
    link(haze.outputs["Color"], add.inputs[2])
    back = nodes.new("ShaderNodeBackground")
    link(add.outputs[0], back.inputs["Color"])
    path = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    link(path.outputs["Is Camera Ray"], mix.inputs[0])
    link(fill.outputs[0], mix.inputs[1])
    link(back.outputs[0], mix.inputs[2])
    link(mix.outputs[0], nodes.get("World Output").inputs["Surface"])


def aim(scene, position, target, lens, up="Y", ortho=None):
    import bpy
    from mathutils import Vector

    data = bpy.data.cameras.new("Inspection")
    data.lens = lens
    data.clip_end = 20000
    if ortho:
        data.type, data.ortho_scale = "ORTHO", ortho
    obj = bpy.data.objects.new("Inspection", data)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", up).to_euler()
    scene.camera = obj
    return obj


def exterior(scene, root):
    """The chapel block stood upright, seen from the finial gable."""
    upright(root)
    deep_field(scene, (0.35, 0.46, 0.72), 0.42)
    lamp(scene, 4.3, (-120, -150, 130), (0, 0, 0), 0.02, (1, 0.90, 0.76), "SUN")
    lamp(scene, 1.5, (160, 120, 40), (0, 0, 0), 0.06, (0.50, 0.68, 1), "SUN")
    lamp(scene, 0.5, (-60, -80, -140), (0, 0, 0), 0.2, (0.72, 0.78, 1), "SUN")
    aim(scene, (-206, -200, 26), (-3, 21.0, 24.5), 67)


def gallery_light(scene, root):
    """Even museum light on the vault, without a film curve over the pigments."""
    upright(root)
    deep_field(scene, (0.86, 0.90, 1.0), 0.26)
    for y in (-10, 30, 70):
        lamp(scene, 27000, (-14, y - 8, -62), (0, y, 15), 30, (1, 0.965, 0.91))
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium Contrast"


def ceiling(scene, root):
    """Straight up into the vault, with the length of the nave across the plate."""
    from mathutils import Matrix

    gallery_light(scene, root)
    camera = aim(scene, (0, 30, -150), (0, 30, 0), 39.5)
    # Screen right follows +Y and screen up follows +X, as when walking toward Jonah.
    basis = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, -1))).to_4x4()
    camera.matrix_world = Matrix.Translation(camera.location) @ basis


def creation(scene, root):
    """The central history, upright as painted."""
    from mathutils import Matrix

    gallery_light(scene, root)
    camera = aim(scene, (0, 40.2, -60), (0, 40.2, 0), 114)
    basis = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1))).to_4x4()
    camera.matrix_world = Matrix.Translation(camera.location) @ basis


def upright(root):
    """Undo the mission attitude, only for inspection."""
    from mathutils import Matrix, Vector
    from tools.studio.sistine_chapel import RECENTER, RETAIL, ROLL

    turn = Matrix([list(row) for row in ROLL.T]).to_4x4()
    root.matrix_world = turn @ Matrix.Translation(-Vector(RETAIL + RECENTER))


def planet(scene, root):
    deep_field(scene, (0.5, 0.6, 0.9), 0.05)
    lamp(scene, 2.6, (-350, 900, 260), (0, 0, 0), 0.01, (1, 0.96, 0.9), "SUN")
    # The card faces +Y. Slightly off its axis shows the domed relief.
    aim(scene, (-190, 1650, 60), (0, 0, 0), 52)


def shuttle_view(scene, root):
    deep_field(scene, (0.30, 0.40, 0.70), 0.45)
    lamp(scene, 9500, (-16, -20, 24), (0, 0, 0), 9, (1, 0.93, 0.84))
    lamp(scene, 5200, (22, 6, 12), (0, 2, 0), 10, (0.62, 0.76, 1))
    lamp(scene, 3000, (4, -26, -6), (0, -4, 0), 9, (0.8, 0.86, 1))
    lamp(scene, 5200, (2, 30, 12), (0, 4, 0), 8, (0.62, 0.60, 1))
    aim(scene, (-21.5, -27.5, 16.5), (0.2, 1.6, -0.6), 53)


def boo_view(scene, root):
    import bpy

    deep_field(scene, (0.45, 0.55, 0.78), 0.45)
    # A second copy turned away documents the life support pack.
    for obj in list(scene.objects):
        if obj.type == "MESH":
            twin = bpy.data.objects.new("Rear view", obj.data)
            scene.collection.objects.link(twin)
            twin.location = (1.95, 0.95, 0)
            twin.rotation_mode = "XYZ"
            twin.rotation_euler = (0, 0, radians(152))
    root.rotation_mode = "XYZ"
    root.rotation_euler = (0, 0, radians(-14))
    root.location = (-1.25, -0.1, 0)
    lamp(scene, 520, (-4.5, -5.5, 5.5), (0, 0, 0.3), 2.6, (1, 0.94, 0.86))
    lamp(scene, 380, (5.5, 1.5, 4.0), (0.6, 0, 0.3), 2.4, (0.62, 0.78, 1))
    lamp(scene, 160, (1.0, -6.5, -0.5), (0, 0, 0.2), 3.5, (0.88, 0.92, 1))
    lamp(scene, 340, (-1.5, 5.5, 3.5), (0, 0, 0.5), 2.0, (0.75, 0.82, 1))
    aim(scene, (0.15, -9.6, 1.35), (0.33, 0, 0.42), 53)


# Camera setup and its rectangle on the review plate.
SHOTS = {
    "malkar_sistine_chapel": {
        "exterior": (exterior, (0, 0, 2040, 810)),
        "creation": (creation, (2040, 0, 1800, 810)),
        "ceiling": (ceiling, (0, 810, 3840, 1350)),
    },
    "mars_billboard": {"planet": (planet, (0, 0, *PLATE))},
    "sol_shuttle_exile": {"hero": (shuttle_view, (0, 0, *PLATE))},
    "boo_special_object": {"hero": (boo_view, (0, 0, *PLATE))},
}


def render(name, source, output, shot, samples):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(source)):
        raise RuntimeError("Cannot open GLB")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    if not any(card.type == "OPTIX" for card in prefs.devices):
        raise RuntimeError("No OPTIX device")
    for card in prefs.devices:
        card.use = card.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples = int(samples)
    scene.cycles.max_bounces = 6
    scene.cycles.use_denoising = True
    scene.cycles.seed = 11
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    setup, (_, _, width, height) = SHOTS[name][shot]
    setup(scene, scene.objects[name])
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.use_nodes = True
    tree = scene.node_tree
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.glare_type, glare.quality, glare.threshold, glare.size, glare.mix = "FOG_GLOW", "HIGH", 2.0, 8, -0.72
    tree.links.new(tree.nodes.get("Render Layers").outputs[0], glare.inputs[0])
    tree.links.new(glare.outputs[0], tree.nodes.get("Composite").inputs[0])
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("paint", "build", "review"))
    parser.add_argument("names", nargs="+", choices=NAMES)
    parser.add_argument("--samples", type=int, default=256)
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    for name in args.names:
        if args.action == "paint":
            paint(name)
        elif args.action == "build":
            build(name, args.replace)
        else:
            review(name, args.samples, args.replace)


if __name__ == "__main__":
    if "--" in sys.argv and "bpy" in sys.modules:
        action, *rest = sys.argv[sys.argv.index("--") + 1 :]
        {"author": author, "render": render}[action](*rest)
    else:
        main()

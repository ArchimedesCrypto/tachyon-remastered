"""Build and review the Alpha Starbase study.

    python -m tools.studio.alpha_starbase paint
    python -m tools.studio.alpha_starbase build [--replace]
    python -m tools.studio.alpha_starbase review [--samples 256] [--replace]
    python -m tools.studio.alpha_starbase score

Modules are modelled in retail units and placed by the table in art/alpha_starbase.json.
Maps are painted on the host, then a factory-startup Blender process assembles the source
and exports both levels. Reviews are rendered from the exported near GLB. `score` compares
both GLBs with the installed game and needs its files. See docs/starbase-workflow.md.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

NAME = "alpha_starbase"
WORK = ROOT / ".local" / "alpha-starbase"
PLATE = (3840, 2160)
# Retail axes to Blender axes. The glTF exporter undoes this turn.
AXES = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)

# name: (map or display color, metallic, roughness, extra). "MR" names a metal-rough map.
FINISHES = {
    "Hull": ("Hull", 0.2, 0.6, {"wear": "Hull MR"}),
    "Works": ("Works", 0.6, 0.6, {"wear": "Works MR"}),
    "Truss": ("Truss", 0.6, 0.55, {"wear": "Truss MR"}),
    "Pad": ("Pad", 0.0, 0.7, {}),
    "Steel": ("Steel", 0.80, 0.42, {}),
    "Ink": ("08090b", 0.10, 0.80, {}),
    "Glass": ("8a7a58", 0.0, 0.06, {"alpha": 0.16}),
    "Drive": ("Drive", 0.0, 1.0, {"glow": 5.0}),
    "Signal": ("Signal", 0.0, 0.32, {"glow": 3.6}),
}


def design():
    return json.loads((ROOT / "art" / (NAME + ".json")).read_text(encoding="utf-8"))


# Host ------------------------------------------------------------------------
def paint():
    from tools.studio import alpha_starbase_maps

    folder = WORK / "maps"
    folder.mkdir(parents=True, exist_ok=True)
    maps = alpha_starbase_maps.paint()
    for key, pixels in maps.items():
        np.save(folder / (key + ".npy"), pixels)
    print("painted", len(maps), "maps", flush=True)


def blender(action, *params):
    from tools.probe import blender_path

    subprocess.run(
        [str(blender_path()), "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
         "--python", str(Path(__file__).resolve()), "--", action, *map(str, params)],
        cwd=WORK, check=True, timeout=3600, stdout=None if os.environ.get("STUDIO_VERBOSE") else subprocess.DEVNULL,
    )


def build(replace=False):
    from tools.studio import library, scrub
    from tools.studio.contract import verify_pair
    from tools.studio.special_mission_props import install

    spec = library.specification(NAME)
    paint()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        blender("author", WORK / "maps", folder)
        stats = verify_pair(folder, spec)
        scrub.clean(folder / "source.blend")
        for product in ("source.blend", "near.glb", "far.glb"):
            install(folder / product, library.location(spec, library.BUNDLED) / product, replace)
    for level, row in stats.items():
        print(level, row["triangles"], "triangles", row["batches"], "batches", row["bytes"], "bytes")


def review(samples=256, replace=False):
    from PIL import Image
    from tools.studio import library, scrub
    from tools.studio.special_mission_props import install

    target = library.location(library.specification(NAME), library.BUNDLED)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        plate = Image.new("RGB", PLATE)
        area = 0
        for shot, (_, (left, top, width, height)) in SHOTS.items():
            out = folder / (shot + ".png")
            blender("render", target / "near.glb", out, shot, samples)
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


def score():
    """Silhouette overlap of each exported level with the decoded retail assembly."""
    from tools.studio import library, ocf_probe

    spec = library.specification(NAME)
    folder, scale = library.location(spec, library.BUNDLED), spec["retail"]["m_per_unit"]
    with ocf_probe.retail() as entries:
        reference = ocf_probe.triangles(ocf_probe.assemble(entries))
    return {
        level: ocf_probe.scores(reference, ocf_probe.glb_triangles(folder / (level + ".glb")) / scale)
        for level in ("near", "far")
    }


# Blender ---------------------------------------------------------------------
def author(maps, folder):
    import bpy
    from mathutils import Matrix
    from tools.studio.alpha_starbase_modules import build as module, place
    from tools.studio import alpha_starbase_pads as pads
    from tools.studio.author import export_level, item, normals
    from tools.studio.special_mission_props import finish, skin_mesh

    folder, maps, spec = Path(folder), Path(maps), design()
    scale = spec["retail"]["m_per_unit"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    images = {}
    materials = {key: finish(key, row, maps, images) for key, row in FINISHES.items()}
    pads.illuminate(materials["Pad"])
    root = item(spec["id"], None, scene.collection)
    root["contract"], root["revision"] = spec["schema"], spec["revision"]
    anchors = bpy.data.collections.new("Anchors")
    scene.collection.children.link(anchors)
    for key, position in spec["anchors"].items():
        locator = item("anchor." + key, None, anchors, root)
        locator.location = position
        locator.empty_display_type = "ARROWS"
    for index, level in enumerate(spec["levels"]):
        group = bpy.data.collections.new(level["id"])
        scene.collection.children.link(group)
        for name, row in spec["modules"].items():
            shape = module(name, index == 0)
            for paint_name, (points, faces, uvs) in shape.skins.items():
                label = f"{name} | {paint_name} | {level['id']}"
                corners = np.asarray(points) @ AXES.T * scale
                data = skin_mesh(label, corners.tolist(), faces, uvs, materials[paint_name])
                # Share each mesh except the individually registered pad charts.
                for number, at in enumerate(row["at"], 1):
                    matrix, origin = place(at)
                    world = np.eye(4)
                    world[:3, :3], world[:3, 3] = AXES @ matrix @ AXES.T, AXES @ origin * scale
                    obj = item(f"{label} {number:02}", data, group, root)
                    transform = Matrix(world.tolist())
                    obj.matrix_local = transform
                    if paint_name == "Pad":
                        if number > 1:
                            obj.data = data.copy()
                        pads.project(obj.data, transform, pads.ALPHA[number - 1], pads.ALPHA_SCALE)
                    normals(obj)
        group.hide_render = group.hide_viewport = index > 0
    bpy.context.view_layer.update()
    if bpy.data.libraries or bpy.data.texts or any(image.packed_file is None for image in bpy.data.images):
        raise RuntimeError("Expected a self-contained source with packed maps")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    for level in spec["levels"]:
        export_level(spec, level["id"], folder / (level["id"] + ".glb"))


def look(scene, position, target, lens=50, ortho=None):
    """Aim a camera given in retail units, with retail up on screen."""
    from tools.studio.special_mission_props import aim

    scale = design()["retail"]["m_per_unit"]
    a, b = (AXES @ np.array(p, float) * scale for p in (position, target))
    return aim(scene, a.tolist(), b.tolist(), lens, ortho=ortho and ortho * scale)


def daylight(scene, key=6.0, fill=0.55):
    from tools.studio.special_mission_props import deep_field, lamp

    deep_field(scene, (0.42, 0.52, 0.78), fill)
    lamp(scene, key, (-60, -90, 85), (0, 0, 0), 0.012, (1, 0.91, 0.78), "SUN")
    lamp(scene, 1.5, (90, 40, 30), (0, 0, 0), 0.05, (0.50, 0.68, 1), "SUN")
    lamp(scene, 0.45, (10, -60, -70), (0, 0, 0), 0.2, (0.72, 0.78, 1), "SUN")


def hero(scene):
    daylight(scene)
    look(scene, (5000, 4100, 10000), (60, 210, 0), 47)


def dock(scene):
    daylight(scene, 3.4, 0.5)
    look(scene, (34, 300, 1190), (2, 281, 560), 40)


def pads(scene):
    daylight(scene)
    look(scene, (3000, 1500, 1500), (3580, 230, -520), 40)


def reactors(scene):
    daylight(scene)
    look(scene, (-2150, 760, 3500), (-1090, 250, 2130), 44)


# Camera setup and its rectangle on the review plate.
SHOTS = {
    "hero": (hero, (0, 0, 3840, 1440)),
    "dock": (dock, (0, 1440, 1280, 720)),
    "pads": (pads, (1280, 1440, 1280, 720)),
    "reactors": (reactors, (2560, 1440, 1280, 720)),
}


def open_model(source, samples):
    """Load a GLB into an empty Cycles scene on the OptiX device."""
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
    return scene


def capture(scene, output, width, height):
    import bpy

    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if not scene.use_nodes:
        scene.use_nodes = True
        tree = scene.node_tree
        glare = tree.nodes.new("CompositorNodeGlare")
        glare.glare_type, glare.quality, glare.threshold, glare.size, glare.mix = "FOG_GLOW", "HIGH", 1.6, 7, -0.78
        tree.links.new(tree.nodes.get("Render Layers").outputs[0], glare.inputs[0])
        tree.links.new(glare.outputs[0], tree.nodes.get("Composite").inputs[0])
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)


def render(source, output, shot, samples):
    scene = open_model(source, samples)
    setup, (_, _, width, height) = SHOTS[shot]
    setup(scene)
    capture(scene, output, width, height)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("paint", "build", "review", "score"))
    parser.add_argument("--samples", type=int, default=256)
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if args.action == "paint":
        paint()
    elif args.action == "build":
        build(args.replace)
    elif args.action == "review":
        review(args.samples, args.replace)
    else:
        for level, row in score().items():
            print(level, {key: round(value, 4) for key, value in row.items()})


if __name__ == "__main__":
    if "--" in sys.argv and "bpy" in sys.modules:
        action, *rest = sys.argv[sys.argv.index("--") + 1 :]
        {"author": author, "render": render}[action](*rest)
    else:
        main()

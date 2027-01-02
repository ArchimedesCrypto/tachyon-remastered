"""Run in factory-startup Blender only. Build an editable source and self-contained GLBs."""

import json
from math import radians
from pathlib import Path
import sys

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import (
    accelerator_ring,
    deployed_mines,
    archangel,
    asteroid_brown,
    asteroid_green,
    asteroid_grey,
    asteroid_ice,
    baronial_shuttle,
    battleaxe,
    bora_carrier,
    bora_cruiser,
    bora_dagger,
    bora_destroyer,
    bora_frigate,
    bora_miner,
    bora_station,
    cargo_crate,
    cargo_medical,
    cassitor_drone,
    claymore,
    colony_station,
    comms_satellite,
    credit_crystal,
    credit_dropoff,
    cutlass,
    galspan_carrier,
    galspan_cruiser,
    galspan_destroyer,
    galspan_miner,
    galspan_station,
    gun_platform,
    hajod_fighter,
    haven,
    hero_capitals,
    ibis,
    kite,
    laser_mine,
    light_freighter,
    luxury_liner,
    mace,
    medical_facility,
    mega_gate,
    merc_corvus,
    merc_dart,
    merc_piranha,
    nav_buoy,
    orbital_shipyard,
    pegasus,
    phoenix,
    pirate_demon,
    pirate_manta,
    pirate_shrike,
    poseidon,
    powerup_core,
    relay,
    remaining_3d_kit,
    repair_platform,
    sable,
    science_vessel,
    shuttle_medium,
    small_craft_extra,
    singularity_array,
    space_junk,
    space_mine,
    space_torpedo,
    specialty_stations,
    spy_probe,
    star_patrol_capital,
    star_patrol_enforcer,
    tern,
    tns_inquirer,
    training_beacon,
    tunnel_asteroid,
    void_pirate,
    warhammer,
    worker_drone,
)
from tools.studio.finishes import finishes
from tools.studio.parts import finish_set


def item(name, mesh, collection, parent=None):
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = parent
    return obj


def part_mesh(name, body, material, repeat, project=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(body.points, [], body.faces)
    data.materials.append(material)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    layer = bm.loops.layers.uv.new("Surface")
    for face in bm.faces:
        axis = max(range(3), key=lambda i: abs(face.normal[i]))
        side = 1 if face.normal[axis] > 0 else -1
        u, v = [(1, 2), (0, 2), (0, 1)][axis]
        if project:
            center = face.calc_center_median()
        for loop in face.loops:
            point = loop.vert.co
            if project:
                loop[layer].uv = project(point, center)
            else:
                loop[layer].uv = (point[u] * side * repeat, point[v] * repeat)
        face.smooth = True
    bm.to_mesh(data)
    bm.free()
    if data.validate(verbose=True):
        raise RuntimeError("Blender repaired invalid geometry in " + name)
    data.update()
    data.use_auto_smooth = True
    data.auto_smooth_angle = radians(38)
    return data


def normals(obj):
    modifier = obj.modifiers.new("Panel normals", "WEIGHTED_NORMAL")
    modifier.keep_sharp = True
    modifier.weight = 75


FLIGHT_WEAR = {
    "archangel", "battleaxe", "claymore", "kite", "pegasus", "phoenix",
    "poseidon", "warhammer", "relay", "comms_satellite", "spy_probe", "tns_inquirer",
}


def flight_wear(paints):
    """Keep the authored scratches, with a dielectric base under intact paint."""
    import numpy as np
    from tools.studio.capital import export_channels

    for role in ("Ceramic", "Lagoon", "Ochre", "Vermilion"):
        if role not in paints:
            continue
        shader = paints[role].node_tree.nodes["Principled BSDF"]
        metal = shader.inputs["Metallic"]
        if not metal.is_linked or metal.links[0].from_node.type != "SEPRGB":
            continue
        # Legacy finishes used different alloy baselines for each livery.
        # Shift intact paint toward 0.14 while retaining exposed-metal peaks.
        image = metal.links[0].from_node.inputs[0].links[0].from_node.image
        pixels = np.empty(len(image.pixels), dtype=np.float32)
        image.pixels.foreach_get(pixels)
        blue = pixels[2::4]
        base = np.median(blue)
        blue[:] = np.interp(blue, [0, base, 1], [0.05, 0.14, 0.9])
        image.pixels.foreach_set(pixels)
        image.update()
        image.pack()
    export_channels(paints)


def make_source(design, assemble, repeats, dress=None, project=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    kits = [assemble(index == 0) for index in range(len(design["levels"]))]
    materials = finishes(finish_set(kits, repeats))
    if dress:
        dress(materials)
    if design["id"] in FLIGHT_WEAR:
        flight_wear(materials)
    root = item(design["id"], None, scene.collection)
    root["contract"] = design["schema"]
    root["revision"] = design["revision"]
    root.empty_display_size = 0.5
    anchors = bpy.data.collections.new("Anchors")
    scene.collection.children.link(anchors)
    for name, position in design["anchors"].items():
        locator = item("anchor." + name, None, anchors, root)
        locator.location = position
        locator.empty_display_type = "ARROWS"
        locator.empty_display_size = 0.23
        locator.show_in_front = True
    for index, level in enumerate(design["levels"]):
        group = bpy.data.collections.new(level["id"])
        scene.collection.children.link(group)
        for (assembly, finish, radius), body in kits[index].bodies.items():
            name = f"{assembly} | {finish} | {level['id']}"
            obj = item(
                name, part_mesh(name, body, materials[finish], repeats.get(finish, 0.37), project),
                group, root
            )
            if radius:
                bevel = obj.modifiers.new("Edge radius", "BEVEL")
                bevel.width = radius
                bevel.segments = 2
                bevel.limit_method = "ANGLE"
                bevel.angle_limit = radians(22)
                bevel.harden_normals = True
            normals(obj)
        group.hide_render = index > 0
        group.hide_viewport = index > 0
    bpy.context.view_layer.update()


def export_level(design, level, path):
    """Combine evaluated geometry by finish, keeping the source assemblies editable."""
    root = bpy.data.objects[design["id"]]
    for entry in design["levels"]:
        group = bpy.data.collections[entry["id"]]
        group.hide_viewport = entry["id"] != level
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    packed = {}
    for obj in bpy.data.collections[level].objects:
        finish = obj.active_material.name
        if finish not in packed:
            packed[finish] = bmesh.new()
        bm = packed[finish]
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh(preserve_all_data_layers=True, depsgraph=deps)
        try:
            mesh.transform(root.matrix_world.inverted() @ ev.matrix_world)
            bm.from_mesh(mesh)
        finally:
            ev.to_mesh_clear()
    exported = []
    bpy.ops.object.select_all(action="DESELECT")
    for finish, bm in packed.items():
        data = bpy.data.meshes.new(level + "." + finish)
        data.materials.append(bpy.data.materials[finish])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        # Trim zero-area bevel slivers before converting back to a rendering mesh.
        bad = [face for face in bm.faces if face.calc_area() < 1e-10]
        if bad:
            bmesh.ops.delete(bm, geom=bad, context="FACES")
        bm.to_mesh(data)
        bm.free()
        data.update()
        data.use_auto_smooth = True
        data.auto_smooth_angle = radians(38)
        obj = item(level + "." + finish, data, bpy.context.scene.collection, root)
        normals(obj)
        exported.append(obj)
        obj.select_set(True)
    root.select_set(True)
    for child in bpy.data.collections["Anchors"].objects:
        child.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.context.view_layer.update()
    result = bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_extras=True,
        export_materials="EXPORT",
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_cameras=False,
        export_lights=False,
    )
    if "FINISHED" not in result or not path.is_file():
        raise RuntimeError(f"GLB export failed for {level}")
    for obj in exported:
        bpy.data.objects.remove(obj, do_unlink=True)


def main(design_path, directory, mode="create", tiling="{}"):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use the studio command to author a model")
    folder = Path(directory)
    design = json.loads(Path(design_path).read_text(encoding="utf-8"))
    if [entry["id"] for entry in design["levels"]] != ["near", "far"]:
        raise ValueError("Expected two detail levels named near and far")
    products = ["near.glb", "far.glb"]
    products.append("source.blend")
    for target in products:
        if (folder / target).exists():
            raise FileExistsError(folder / target)
    if mode == "create":
        recipes = {
            **deployed_mines.RECIPES,
            **hero_capitals.STUDIES,
            **small_craft_extra.STUDIES,
            **specialty_stations.RECIPES,
            **remaining_3d_kit.RECIPES,
            "kite": kite,
            "laser_mine": laser_mine,
            "light_freighter": light_freighter,
            "relay": relay,
            "repair_platform": repair_platform,
            "sable": sable,
            "science_vessel": science_vessel,
            "singularity_array": singularity_array,
            "space_junk": space_junk,
            "space_mine": space_mine,
            "space_torpedo": space_torpedo,
            "spy_probe": spy_probe,
            "star_patrol_enforcer": star_patrol_enforcer,
            "shuttle_medium": shuttle_medium,
            "luxury_liner": luxury_liner,
            "merc_dart": merc_dart,
            "tern": tern,
            "tns_inquirer": tns_inquirer,
            "training_beacon": training_beacon,
            "void_pirate": void_pirate,
            "ibis": ibis,
            "haven": haven,
            "pirate_demon": pirate_demon,
            "pirate_manta": pirate_manta,
            "pirate_shrike": pirate_shrike,
            "poseidon": poseidon,
            "merc_piranha": merc_piranha,
            "nav_buoy": nav_buoy,
            "orbital_shipyard": orbital_shipyard,
            "powerup_core": powerup_core,
            "pegasus": pegasus,
            "credit_dropoff": credit_dropoff,
            "cutlass": cutlass,
            "galspan_carrier": galspan_carrier,
            "galspan_destroyer": galspan_destroyer,
            "galspan_miner": galspan_miner,
            "galspan_station": galspan_station,
            "gun_platform": gun_platform,
            "mace": mace,
            "medical_facility": medical_facility,
            "mega_gate": mega_gate,
            "merc_corvus": merc_corvus,
            "phoenix": phoenix,
            "accelerator_ring": accelerator_ring,
            "archangel": archangel,
            "asteroid_brown": asteroid_brown,
            "asteroid_green": asteroid_green,
            "asteroid_grey": asteroid_grey,
            "asteroid_ice": asteroid_ice,
            "baronial_shuttle": baronial_shuttle,
            "battleaxe": battleaxe,
            "bora_carrier": bora_carrier,
            "bora_destroyer": bora_destroyer,
            "bora_frigate": bora_frigate,
            "bora_miner": bora_miner,
            "bora_station": bora_station,
            "bora_dagger": bora_dagger,
            "hajod_fighter": hajod_fighter,
            "cassitor_drone": cassitor_drone,
            "star_patrol_capital": star_patrol_capital,
            "cargo_crate": cargo_crate,
            "cargo_medical": cargo_medical,
            "claymore": claymore,
            "colony_station": colony_station,
            "comms_satellite": comms_satellite,
            "credit_crystal": credit_crystal,
            "tunnel_asteroid": tunnel_asteroid,
            "warhammer": warhammer,
            "worker_drone": worker_drone,
            "bora_cruiser": bora_cruiser,
            "galspan_cruiser": galspan_cruiser,
        }
        recipe = recipes[design["id"]]
        defaults = getattr(recipe, "TILING", {})
        make_source(
            design, recipe.build, {**defaults, **json.loads(tiling)},
            getattr(recipe, "dress", None), getattr(recipe, "project", None),
        )
    elif mode == "export":
        if design["id"] in FLIGHT_WEAR:
            flight_wear({key: bpy.data.materials[key] for key in design["required_materials"]})
    else:
        raise ValueError("Unknown author action")
    if bpy.data.libraries or bpy.data.texts or any(img.packed_file is None for img in bpy.data.images):
        raise RuntimeError(
            "Use a self-contained study with packed maps and no linked libraries or scripts"
        )
    bpy.context.preferences.filepaths.save_version = 0
    result = bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    if "FINISHED" not in result:
        raise RuntimeError("Cannot save source")
    for entry in design["levels"]:
        export_level(design, entry["id"], folder / (entry["id"] + ".glb"))


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :])

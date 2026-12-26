"""E14 loading plates and TNS stills. Run from the repository root with Blender 3.3.1.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/stills.py -- out all
Replace all with one or more picture names. Use --draft for small lighting proofs.
"""

import argparse
from math import tau
from pathlib import Path
from random import Random
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import briefing, celestial, stage
from tools.studio.briefing import light, ship


def transit(scene, angle, roll, xy, width):
    gate = ship(scene, "mega_gate", angle, roll, xy, width, 34)
    # A turbulent light sheet inside the 45.4 m throat of the transit coil.
    bpy.ops.mesh.primitive_circle_add(vertices=160, radius=45.6, fill_type="NGON")
    field = bpy.context.object
    field.parent = gate
    field.rotation_euler.x = tau / 4
    field.visible_shadow = False
    mat = bpy.data.materials.new("Fold")
    field.data.materials.append(mat)
    g = celestial.Shader(mat)
    uv = g.node("TexCoord").outputs["Generated"]
    radius = g.node("VectorMath")
    radius.operation = "DISTANCE"
    g.wire(radius.inputs[0], g.vector("MULTIPLY", uv, (1, 1, 0)))
    g.wire(radius.inputs[1], (0.5, 0.5, 0))
    turbulence = g.noise(uv, 5, 8, 0.68, 1.5)
    phase = g.op("ADD", radius.outputs["Value"], g.op("MULTIPLY", 0.12, turbulence))
    waves = g.noise(phase, 16, 7, 0.61)
    tint = g.ramp(
        phase,
        [
            (0.07, (14, 11, 22)),
            (0.14, (0.38, 0.91, 3.8)),
            (0.28, (0.035, 0.024, 0.31)),
            (0.48, (0.22, 0.035, 0.55)),
            (0.56, (3.2, 0.79, 5)),
        ],
    )
    g.wire(g.node("OutputMaterial").inputs[0], g.glow(tint, g.op("POWER", g.op("MULTIPLY", 2, waves), 4)))


def belt(scene, seed, outcrops):
    """Instance both mineral GLBs across the belt, including the near framing rocks."""
    rng = Random(seed)
    rocks = []
    for key in ("asteroid_green", "asteroid_brown"):
        root, meshes = briefing.model(key)
        group = bpy.data.collections.new(key)
        for obj in [root, *root.children_recursive]:
            for collection in obj.users_collection:
                collection.objects.unlink(obj)
            group.objects.link(obj)
        rocks.append((group, max(abs(v.co.x) for mesh in meshes for v in mesh.data.vertices) * 2))
    targets = []
    distant = [
        (x, 0.89 - 0.67 * x + rng.gauss(0, 0.095), rng.uniform(0.065, 0.212) ** 2, rng.uniform(54, 92))
        for x in (rng.random() for _ in range(80))
    ]
    for i, (x, y, width, depth) in enumerate(outcrops + distant):
        group, diameter = rocks[i % 2]
        rock = stage.item(group.name, None, scene.collection)
        rock.instance_type = "COLLECTION"
        rock.instance_collection = group
        rock.location, span = celestial.plane(scene, x, y, depth)
        rock.rotation_euler = tuple(rng.random() * tau for _ in range(3))
        rock.scale = (span * width / diameter,) * 3
        if i < len(outcrops):
            targets.append(rock)
    return targets


def loading_sol(scene):
    celestial.space(scene, 334, (0.014, 0.14, 0.086), (0.35, 0.65, 0.28))
    celestial.globe(scene, 14, 1.13, -0.45, 1.74, 180, *briefing.OCHRE, bands=True)
    transit(scene, (-12, -19, 4), 27, (0.771, 0.328), 0.278)
    ship(scene, "kite", (-16, 12, 6), 4, (0.351, 0.315), 0.475, burn=4)
    light(scene, (0.8, 1, 0.72), (0.16, 1, 0.69))


def loading_bora(scene):
    celestial.space(scene, 99, (0.22, 0.045, 0.009), (0.8, 0.29, 0.056))
    belt(
        scene,
        47,
        [(0.04, 0.08, 0.23, -15), (0.895, 0.92, 0.29, 5), (0.03, 0.61, 0.14, 24), (0.96, 0.19, 0.13, 13)],
    )
    ship(scene, "bora_cruiser", (-23, -11, 6), -7, (0.228, 0.388), 0.34, 26)
    ship(scene, "sable", (17, 12, 6), -3, (0.659, 0.275), 0.439, burn=5)
    light(scene, (1, 0.67, 0.37), (1, 0.37, 0.092))


def loading_galspan(scene):
    celestial.space(scene, 418, (0.094, 0.018, 0.26), (0.52, 0.23, 0.62))
    celestial.globe(scene, 606, 0.92, -0.32, 1.46, 176, *briefing.PELAGIC)
    ship(scene, "galspan_carrier", (24, -13, 5), 8, (0.749, 0.387), 0.397, 29)
    ship(scene, "phoenix", (-15, 13, 6), 8, (0.315, 0.31), 0.391, burn=4)
    light(scene, (0.94, 0.76, 1), (0.22, 0.84, 1))


def nws_megagate(scene):
    celestial.space(scene, 145, (0.13, 0.036, 0.24), (0.55, 0.29, 0.86))
    transit(scene, (10, -18, 4), 18, (0.656, 0.547), 0.563)
    ship(scene, "kite", (-12, 18, 7), 1, (0.236, 0.226), 0.312, -9, burn=5)
    light(scene, (1, 0.78, 0.53), (0.52, 0.34, 1))


def nws_galspan_fleet(scene):
    celestial.space(scene, 6, (0.049, 0.11, 0.23), (0.33, 0.43, 0.9))
    celestial.globe(scene, 317, 1.06, 0.06, 1.14, 148, *briefing.PELAGIC)
    ship(scene, "galspan_carrier", (18, -14, 8), 5, (0.427, 0.548), 0.742, 12)
    ship(scene, "galspan_destroyer", (21, -14, 8), 6, (0.754, 0.836), 0.37, 19)
    ship(scene, "archangel", (13, -12, 8), -8, (0.629, 0.196), 0.37, -12, burn=3)
    light(scene)


def nws_bora_fleet(scene):
    celestial.space(scene, 89, (0.18, 0.052, 0.025), (0.77, 0.48, 0.16))
    belt(
        scene,
        912,
        [(0, 0.13, 0.28, -13), (0.99, 0.89, 0.22, -8), (0.046, 0.61, 0.127, 24), (0.86, 0.125, 0.14, 12)],
    )
    ship(scene, "bora_carrier", (-20, 14, 9), -5, (0.59, 0.554), 0.68, 10)
    ship(scene, "bora_cruiser", (-20, 14, 8), -6, (0.32, 0.836), 0.353, 37)
    ship(scene, "warhammer", (-17, 12, 9), -7, (0.384, 0.207), 0.373, -13, burn=4)
    light(scene, (1, 0.79, 0.52), (1, 0.46, 0.16))


def nws_medical(scene):
    celestial.space(scene, 269, (0.022, 0.16, 0.14), (0.28, 0.66, 0.56))
    celestial.globe(scene, 31, 0.897, 0.81, 0.54, 160, *briefing.OCHRE)
    ship(scene, "haven", (18, -14, 10), -7, (0.47, 0.574), 0.786)
    ship(scene, "worker_drone", (9, -16, 6), 17, (0.726, 0.238), 0.282, -15)
    briefing.prop(scene, briefing.course.pod(), (-12, -15, 8), -24, (0.274, 0.167), 0.14, 5)
    light(scene, (1, 0.9, 0.76), (0.41, 1, 0.83))


def nws_mining(scene):
    celestial.space(scene, 26, (0.14, 0.067, 0.034), (0.49, 0.26, 0.08))
    ore = belt(
        scene,
        513,
        [
            (0.114, 0.206, 0.405, 0),
            (0.919, 0.682, 0.322, 24),
            (0.15, 0.93, 0.19, 31),
            (0.74, 0.008, 0.14, -8),
        ],
    )
    bora = ship(scene, "bora_miner", (21, -12, 9), -7, (0.552, 0.363), 0.54)
    span = ship(scene, "galspan_miner", (-21, -10, 7), 3, (0.492, 0.749), 0.468, 24)
    for miner, rock in zip((bora, span), ore):
        bow = next(child for child in miner.children if child.name.startswith("anchor.bow"))
        briefing.pulse(bow.matrix_world.translation, rock.location, 0.045, 0, 1)
    ship(scene, "cargo_crate", (13, -18, 9), 31, (0.843, 0.151), 0.114, -10)
    ship(scene, "cargo_crate", (9, -18, 6), -13, (0.682, 0.163), 0.073, 5)
    light(scene, (1, 0.8, 0.58), (1, 0.59, 0.28))


def nws_science(scene):
    celestial.space(scene, 801, (0.038, 0.062, 0.19), (0.3, 0.47, 0.86))
    world, radius = celestial.globe(scene, 106, 0.796, 0.22, 0.71, 163, *briefing.OCHRE, bands=True)
    celestial.belt(world, radius, 231, (0.59, 0.39, 0.21))
    ship(scene, "science_vessel", (-18, -13, 9), -11, (0.379, 0.407), 0.644)
    ship(scene, "comms_satellite", (11, -16, 9), 21, (0.778, 0.758), 0.274, 15)
    light(scene, (0.85, 0.92, 1), (1, 0.57, 0.24))


SCENES = {
    f.__name__: f
    for f in (
        loading_sol,
        loading_bora,
        loading_galspan,
        nws_megagate,
        nws_galspan_fleet,
        nws_bora_fleet,
        nws_medical,
        nws_mining,
        nws_science,
    )
}


PHOSPHOR = {
    "loading_sol": (0.053, 1.0, 0.022),
    "loading_bora": (1.0, 0.37, 0.012),
    "loading_galspan": (0.31, 0.037, 1.0),
}


def terminal(scene, tint):
    """Draw the empty E13 apertures in 640 x 480 design coordinates, before bloom."""
    w, h = scene.render.resolution_x, scene.render.resolution_y
    x = (np.arange(w, dtype="f") + 0.5)[None, :] * (640 / w)
    y = 480 - (np.arange(h, dtype="f") + 0.5)[:, None] * (480 / h)

    def panel(cx, cy, width, height, radius):
        dx = np.abs(x - cx) - width / 2 + radius
        dy = np.abs(y - cy) - height / 2 + radius
        return np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - radius

    message = panel(320.5, 184.5, 489, 119, 10)
    tab = panel(209.5, 118, 231, 32, 9)
    bar = panel(321.5, 435.5, 251, 25, 8)
    outline = np.minimum(np.abs(message), np.abs(bar))
    outline = np.where(y < 125, np.minimum(outline, np.abs(tab)), outline)
    inside = np.minimum(np.minimum(message, tab), bar) < 0
    raster = 0.5 + 0.5 * np.cos(y * tau / 2.25)
    sweep = (0.5 + 0.5 * np.cos((x - y * 0.48) * tau / 54)) ** 3
    grid = ((x + 11) % 68 < 0.55) | ((y + 5) % 40 < 0.55)
    header = (message < 0) & (y < 144)
    power = (0.004 + 0.008 * sweep + 0.013 * grid) * (0.35 + raster)
    power *= np.where(inside, 0.34, 1)
    power += 0.025 * header + 0.16 * ((message < 0) & (np.abs(y - 144) < 0.4))
    power += 0.09 * np.exp(-outline / 3) + 1.66 * np.clip(1.13 - outline, 0, 1)
    pixels = np.empty((h, w, 4), dtype="f")
    pixels[:, :, :3] = power[:, :, None] * np.array(tint, dtype="f")
    pixels[:, :, 3] = np.where(inside, 0.968, 0.085 + 0.22 * raster)
    overlay = bpy.data.images.new("Phosphor", w, h, alpha=True, float_buffer=True)
    overlay.alpha_mode = "PREMUL"
    overlay.pixels.foreach_set(pixels.ravel())
    tree = scene.node_tree
    screen = tree.nodes.new("CompositorNodeImage")
    screen.image = overlay
    over = tree.nodes.new("CompositorNodeAlphaOver")
    tree.links.new(tree.nodes["Render Layers"].outputs[0], over.inputs[1])
    tree.links.new(screen.outputs[0], over.inputs[2])
    tree.links.new(over.outputs[0], tree.nodes["Glare"].inputs[0])


def render(key, directory, draft):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Start a fresh background Blender process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    width = 2880 if key.startswith("loading_") else 768
    stage.settings(scene, 640 if draft else width, 4 if draft else 64, "OPTIX")
    scene.cycles.use_adaptive_sampling = False
    scene.view_settings.exposure = -1.16
    scene.camera.location = (0, -74, 0)
    scene.camera.data.lens = 67
    scene.camera.data.shift_y = 0
    scene.camera.data.clip_end = 1024
    SCENES[key](scene)
    if key in PHOSPHOR:
        terminal(scene, PHOSPHOR[key])
    scene.render.filepath = str(directory / (key + ".png"))
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError("Failed to render " + key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("names", nargs="+", choices=["all", *SCENES])
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if "all" in args.names and len(args.names) > 1:
        parser.error("select all or individual picture names")
    for name in SCENES if args.names == ["all"] else args.names:
        render(name, args.directory.resolve(), args.draft)

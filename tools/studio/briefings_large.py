"""Wide Job Board illustrations from the independent study models.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/briefings_large.py
Append -- [STEM ...] [--proof] for individual renders or private framing proofs.
Positions are fractions of the visible aperture measured from its lower left.
"""

from math import pi, radians
import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
# Blender launches this script outside the package.
# ruff: noqa: E402
from tools.studio import briefing, celestial, stage
from tools.studio import briefings_faithful_a as hull
from tools.studio.briefings_faithful_b import burst, fleet, instance
from tools.studio.briefings_galspan import engines, grade, plasma
from tools.studio.briefings_story import bolt, rocks, sky
from tools.studio.scrub import strip_png_text

OUTPUT = ROOT / "assets/studies/briefings_large/r01"
PROOFS = ROOT / ".local/briefing-review/large"
BRONZE = (0.86, 0.61, 0.44)
SLATE = (0.63, 0.66, 0.73)
ICE = (0.58, 0.85, 0.96)
INDIGO = (0.018, 0.011, 0.14)
PURPLE = (0.134, 0.022, 0.26)
AMBER = (1.8, 0.59, 0.12)


def ship(s, model, x, y, width, view, roll, color, depth=0, scale=(1, 1, 1), bank=0):
    """Fit the silhouette after adjusting the beam, length and draft of the hull."""
    root, meshes = briefing.model(model)
    hull.slim(meshes, *scale)
    hull.repaint(meshes, {"*": (color, 0.43, 1.15)})
    hull.hull_plates(meshes, 0.66, 0.32)
    hull.dim(meshes, ("Drive", "Signal"), 0.43)
    box = (x - width / 2, y, x + width / 2, y)
    hull.frame(s, root, meshes, hull.turn(s, view, roll) @ Quaternion((0, 1, 0), radians(bank)), box, depth)
    return meshes


def drive_color(rgb, names=("Drive",)):
    for mat in bpy.data.materials:
        if mat.name.partition(".")[0] in names:
            g = celestial.Shader(mat)
            g.wire(g.node("OutputMaterial").inputs[0], g.glow((*rgb, 1), 4))


def world(s, *args):
    """Turn the terminator toward the lower right of the frame."""
    obj, _ = celestial.globe(s, *args)
    for node in obj.data.materials[0].node_tree.nodes:
        if node.type == "VECT_MATH" and node.operation == "DOT_PRODUCT" and not node.inputs[1].is_linked:
            node.inputs[1].default_value = Vector((0.95, -0.19, -0.34)).normalized()


def flare(s, x, y, width, height, angle, color, depth=-35):
    """Soft additive halo around a drive or a projectile, elongated along its path."""
    center, span = celestial.plane(s, x, y, depth)
    bpy.ops.mesh.primitive_plane_add(size=span, location=center, rotation=(pi / 2, radians(angle), 0))
    face = bpy.context.object
    face.scale = (width, height, 1)
    face.visible_shadow = False
    mat = bpy.data.materials.new("Exhaust bloom")
    face.data.materials.append(mat)
    g = celestial.Shader(mat)
    p = g.vector("SUBTRACT", g.node("TexCoord").outputs["UV"], (0.5, 0.5, 0))
    d = g.vector("DOT_PRODUCT", p, p)
    falloff = g.op("POWER", g.op("SUBTRACT", 1, g.op("MULTIPLY", d, 4), True), 7)
    add = g.node("AddShader")
    g.wire(add.inputs[0], g.node("BsdfTransparent").outputs[0])
    g.wire(add.inputs[1], g.glow((*color, 1), falloff))
    g.wire(g.node("OutputMaterial").inputs[0], add.outputs[0])


def cargo_ship(s, view, roll, box, color, brightness, shoulder):
    """Taper the saddle containers and narrow the ram in this shot only."""
    root = hull.freighter(s, view, roll, box, color, brightness)
    for part in root.children:
        if part.type != "MESH":
            continue
        for vertex in part.data.vertices:
            v = vertex.co
            bow = min(1, max(0, (-v.y - 8) / 8))
            saddle = max(0, 1 - abs(v.y - .7) / 8)
            v.x *= 1 - .22*bow - .13*max(0, v.z/3.5)*saddle
            v.z *= 1 - .19*bow - shoulder*saddle
        part.data.update()


def escort(s):
    sky(
        s,
        30,
        (0.23, 0.77, 0.5, 0.8, INDIGO),
        (0.09, 0.18, 0.35, 0.41, PURPLE),
        (0.95, 0.48, 0.37, 0.86, AMBER),
        (0.94, 0.46, 0.22, 0.32, (5, 3, 1.3)),
        stars=0.18,
    )
    cargo_ship(s, (20, -7, 6), -10, (0.046, 0.21, 0.92, 0.83), (1, 0.75, 0.65), 1.4, .16)
    briefing.light(s, (0.91, 0.61, 0.57), (1, 0.45, 0.18))


def hub(s):
    sky(s, 101, stars=0.52)
    cargo_ship(s, (-19, -9, 5), 15, (0.13, 0.12, 0.88, 0.83), BRONZE, 0.89, .26)
    briefing.light(s, (1, 0.84, 0.66), (0.69, 0.61, 0.53))


def flight(s):
    sky(
        s,
        603,
        (0.62, 0.59, 0.57, 0.58, (0.043, 0.008, 0.161)),
        (0.35, 0.32, 0.46, 0.24, (0.058, 0.052, 0.15)),
        stars=1.2,
    )
    world(s, 15, 0.49, 1.13, 0.48, 183, *briefing.PELAGIC)
    world(
        s,
        6,
        0.19,
        0.70,
        0.14,
        131,
        (0.062, 0.055, 0.056),
        (0.23, 0.23, 0.26),
        (0.44, 0.44, 0.5),
        (0.1, 0.1, 0.13),
    )
    group = fleet("cutlass")
    engines(group[0], 1.25, 0.54, (0.8, 0.77, 1))
    for x, y, size, depth, roll in (
        (0.504, 0.503, 0.482, 0, 14),
        (0.22, 0.24, 0.25, 20, -4),
        (0.86, 0.16, 0.155, 34, 14),
    ):
        instance(s, group, (x, y), size, depth, (-15, 11, -7), roll)
    briefing.light(s, (1, 0.69, 0.61), (0.62, 0.45, 1))


def departure(s):
    sky(
        s,
        192,
        (0.56, 0.76, 0.46, 0.82, (0.36, 0.032, 0.008)),
        (0.63, 0.76, 0.23, 0.41, (2.2, 0.75, 0.48)),
        stars=0.19,
    )
    ship(
        s,
        "bora_carrier",
        0.59,
        0.49,
        0.71,
        (-18, 16, 0),
        15,
        (0.44, 0.32, 0.32),
        scale=(0.44, 1, 0.83),
        bank=90,
    )
    drive_color((1, 0.54, 0.06))
    for x, y in ((0.334, 0.754), (0.278, 0.415)):
        flare(s, x - 0.062, y + 0.021, 0.32, 0.083, 11, (9, 3.2, 0.04))
        flare(s, x, y, 0.134, 0.113, 11, (18, 10, 3), -36)
    hull.sun(s, "Drive reflection", (-1, -1, 0), 4, (1, 0.77, 0.59))
    briefing.light(s, (0.73, 0.48, 0.41), (1, 0.4, 0.19))


def fog(s):
    sky(s, 25, (0.17, 0.2, 0.65, 1, (0.016, 0.23, 0.23)), base=(0.011, 0.24, 0.25), stars=0.18)
    ship(s, "galspan_carrier", -0.005, 0.65, 1.08, (-15, 14, -13), -28, (0.13, 0.34, 0.32))
    ship(s, "bora_station", 0.576, 0.54, 0.266, (8, -11, -4), -12, ICE, 74)
    for x, y, w, d in ((0.74, 0.21, 0.31, -8), (0.84, 0.36, 0.15, 9), (0.94, 0.26, 0.078, 27)):
        ship(s, "galspan_destroyer", x, y, w, (-9, 15, -6), -14, ICE, d)
    flare(s, 0.174, 0.927, 0.79, 0.132, -10, (0.06, 3.8, 5))
    for x, y in ((0.734, 0.36), (0.779, 0.73), (0.814, 0.92)):
        bolt(s, (x, y), (x + 0.02, y + 0.17), (1, 0.038, 0.085))
    burst(s, (0.092, 0.224), 0.276, -32, 950)
    briefing.light(s, (0.11, 0.34, 0.33), (0.06, 0.3, 0.28))
    drive_color((0.02, 1, 0.74), ("Drive", "Signal"))
    grade(s, (0.66, 0.96, 0.87), (0, 0.014, 0.017))


def blockade(s):
    sky(s, 102, (0.29, 0.05, 0.43, 0.29, (0.055, 0.072, 0.19)), stars=0.22)
    ship(s, "orbital_shipyard", 0.438, 0.715, 0.829, (12, -15, -8), -17, (0.25, 0.28, 0.31), 42)
    meshes = ship(s, "ibis", 0.68, 0.327, 0.537, (16, 14, -3), 4, ICE, scale=(1, 1, 1.38))
    for y in (-6, 2, 6):
        hull.stripe(meshes, (0.34, 0.013, 0.007), ((-10, y, -10), (10, y + 1.5, 10)))
    briefing.light(s, (0.78, 0.92, 1), (0.61, 0.78, 0.89))


def pursuit(s):
    sky(s, 21, stars=0.85)
    ship(s, "archangel", 0.713, 0.642, 0.47, (14, 9, 3), -9, SLATE, bank=68)
    for i, y in enumerate((0.616, 0.648, 0.68, 0.712)):
        flare(s, 0.912, y, 0.432, 0.083, -14, (0.14, 0.42, 1.09), -25 - i)
    ship(s, "galspan_destroyer", 0.153, 0.145, 0.18, (12, 6, 6), 12, ICE, 53)
    for x, y in ((0.253, 0.37), (0.359, 0.31), (0.413, 0.504)):
        bolt(s, (x, y), (x + 0.055, y + 0.037), (0.55, 0.025, 1))
    burst(s, (0.246, 0.089), 0.124, 27, 480)
    briefing.light(s, (0.84, 0.86, 0.9), (0.26, 0.61, 1))


def patrol(s):
    sky(
        s,
        71,
        (0.463, 0.69, 0.47, 0.39, (0.095, 0.113, 0.19)),
        (0.58, 0.32, 0.175, 0.36, (0.64, 0.33, 0.16)),
        stars=0.35,
    )
    group = fleet("claymore")
    engines(group[0], 1.5, 0.29, (0.26, 1, 0.27))
    for x, y, scale, view, roll, depth in (
        (0.327, 0.31, 0.56, (14, 11, 8), -24, 0),
        (0.342, 0.766, 0.35, (18, 9, 6), 11, 17),
        (0.774, 0.627, 0.31, (-13, 9, 8), -9, 35),
    ):
        instance(s, group, (x, y), scale, depth, view, roll)
    hull.sun(s, "Patrol fill", (1, -3, 3), 3.2, (.86, .89, 1))
    briefing.light(s, (1, 0.75, 0.49), (0.64, 0.6, 0.56))


def ambush(s):
    sky(s, 5, (0.73, 0.48, 0.59, 0.9, INDIGO), (0.52, 0.61, 0.35, 0.38, PURPLE), stars=0.6)
    ship(s, "light_freighter", 0.341, 0.304, 0.592, (-17, 13, 8), 24, SLATE)
    ship(s, "ibis", 0.72, 0.785, 0.446, (15, 13, 7), -23, (0.36, 0.36, 0.35), 27)
    for x, y, color in ((0.38, 0.74, (0.41, 0.36, 1)), (0.394, 0.903, (1, 0.36, 0.01))):
        bolt(s, (x - 0.27, y + 0.18), (x, y), color)
        burst(s, (x, y), 0.062, -9, 95)
    plasma(s, (0.823, 0.16), 0.344, -13)
    for node in bpy.data.materials["Ion front"].node_tree.nodes:
        if node.type == "VALTORGB":
            node.color_ramp.elements[0].color = (0.1, 0.02, 0.001, 1)
    burst(s, (0.81, 0.163), 0.23, -17, 1800, orange=True)
    briefing.light(s, (0.81, 0.81, 0.89), (0.59, 0.63, 1))


def carrier(s):
    sky(
        s,
        810,
        (0.64, 0.68, 0.33, 0.49, (0.067, 0.08, 0.16)),
        (0.57, 0.825, 0.2, 0.33, (0.47, 0.092, 0.012)),
        stars=0.39,
    )
    rocks(s, 11, 14, 0.069, (0.1, 0.06, 0.84, 0.96), [(0.402, 0.825, 0.063), (0.415, 0.045, 0.105)])
    ship(s, "bora_carrier", 0.424, 0.485, 0.66, (18, -13, 9), -4, BRONZE)
    burst(s, (0.744, 0.54), 0.214, 13, 2200, orange=True)
    briefing.light(s, (0.93, 0.73, 0.55), (1, 0.47, 0.16))


def cruiser(s):
    sky(s, 4, (0.53, 0.72, 0.52, 0.75, (0.004, 0.011, 0.084)), stars=0.24)
    ship(s, "galspan_cruiser", 0.483, 0.528, 0.952, (-16, 7, 11), 37, ICE)
    flare(s, 0.255, 0.701, 0.073, 0.113, 35, (6, 3.2, 0.51))
    briefing.light(s, (0.98, 1, 1), (0.51, 0.7, 1))


def rift(s, seed):
    sky(s, seed, (0.77, 0.27, 0.295, 0.99, (0.052, 0.003, 0.024)), stars=0.39)


def bora_destroyer(s):
    rift(s, 57)
    ship(s, "bora_destroyer", 0.51, 0.497, 0.903, (16, -12, 9), 11, BRONZE, scale=(1.26, 1, 1.1))
    flare(s, 0.944, 0.475, 0.113, 0.118, 0, (0.72, 4, 0.57), 29)
    briefing.light(s, (1, 0.79, 0.58), (0.89, 0.86, 0.78))


def destroyer(s):
    rift(s, 58)
    ship(s, "galspan_destroyer", 0.52, 0.51, 0.894, (16, -12, 12), -2, ICE, scale=(1.24, 1, 1))
    briefing.light(s, (0.84, 0.92, 1), (1, 0.77, 0.59))


def frigate(s):
    sky(s, 89, (0.57, 0.57, 0.628, 0.76, PURPLE), (0.8, 0.715, 0.46, 0.44, INDIGO), stars=0.08)
    ship(s, "ibis", 0.526, 0.507, 0.823, (-17, -9, 6), 4, ICE)
    briefing.light(s, (0.94, 0.99, 1), (0.68, 0.61, 1))


def span_carrier(s):
    sky(s, 50, (0.245, 0.61, 0.29, 0.92, (0.013, 0.004, 0.065)), stars=0.45)
    ship(s, "galspan_carrier", 0.461, 0.536, 0.751, (-8, -14, 5), 2, ICE, scale=(1, 1, 0.86))
    briefing.light(s, (0.76, 0.87, 0.93), (0.39, 0.72, 0.96))


def burke(s):
    sky(s, 13, (0.32, 0.85, 0.4, 0.58, INDIGO), (0.86, 0.137, 0.48, 0.36, INDIGO), stars=0.56)
    world(
        s,
        25,
        0.695,
        0.683,
        0.346,
        131,
        (0.139, 0.05, 0.012),
        (0.6, 0.29, 0.08),
        (0.96, 0.53, 0.23),
        (0.71, 0.25, 0.04),
    )
    meshes = ship(s, "tern", 0.51, 0.436, 0.873, (-16, -11, 7), 1, (0.99, 0.98, 0.94))
    hull.stripe(meshes, (0.62, 0.285, 0.016), ((-12, -12, 0.25), (12, 13, 0.64)))
    briefing.light(s, (1, 0.89, 0.72), (0.5, 0.65, 1))


SCENES = {
    "JOBI03": escort,
    "JOBI06": flight,
    "JOBI19": departure,
    "JOBI25": fog,
    "JPC_I02": blockade,
    "JPC_I21": pursuit,
    "JOBBC01": patrol,
    "JOBBC05": ambush,
    "JOBI01B": hub,
    "JOBGC01": carrier,
    "JOBGC04": cruiser,
    "JOB_BDST": bora_destroyer,
    "JOB_GDST": destroyer,
    "JOB_GFRG": frigate,
    "JOB_GSCV": span_carrier,
    "JPICBURK": burke,
}


def render(stem, proof):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, 1280, 4 if proof else 64, "OPTIX")
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.denoiser = "OPTIX"
    scene.render.resolution_y = 805
    scene.render.resolution_percentage = 40 if proof else 100
    scene.view_settings.exposure = -0.82
    scene.camera.location = (0, -74, 0)
    scene.camera.data.lens = 67
    scene.camera.data.shift_y = 0
    scene.camera.data.clip_end = 1024
    SCENES[stem](scene)
    hull.sun(scene, "Reflected light", (0.24, -1, 0.38), 1.85 if stem != "JOBI25" else 0.1, (0.91, 0.9, 1))
    output = (PROOFS if proof else OUTPUT) / (stem + ".png")
    output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output)
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(stem)
    output.write_bytes(strip_png_text(output.read_bytes()))


if __name__ == "__main__":
    if bpy.app.version != (3, 3, 1):
        raise RuntimeError("Use Blender 3.3.1")
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    parser.add_argument("--proof", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    for name in args.names or SCENES:
        render(name, args.proof)

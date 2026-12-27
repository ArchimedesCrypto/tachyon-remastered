"""Arena and freelance board plates, Blender 3.3.1 with host Python/Pillow.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/briefings_arena.py -- all
Pass individual stems or add --draft for private composition proofs.
Only the project's near GLBs and procedural effects enter the renders.
"""

import argparse
from functools import partial
from math import pi
from pathlib import Path
from random import Random
import subprocess
import sys

import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import briefing, celestial, stage  # noqa: E402
from tools.studio.briefings_faithful_b import beam, burst, fleet, instance, paint  # noqa: E402
from tools.studio.briefings_galspan import engines, gate_projectors, plasma  # noqa: E402
from tools.studio.briefings_story import NIGHT, STEEL, bolt, craft, rocks, sky  # noqa: E402
from tools.studio.scrub import strip_png_text  # noqa: E402

WORK = ROOT / ".local/briefing-review"
OUTPUT = briefing.STUDIES / "briefings_arena/r01"

# Projector orientation and the background's direction of increasing brightness.
ROUTES = {
    "JOBDI08T": (
        (0.53, 0.50),
        (-1.11, -1, 0.06),
        -2,
        (0.32, -0.73, 0.68),
        [
            (0, (0.002, 0.022, 0.011)),
            (0.54, (0.041, 0.104, 0.056)),
            (1, (0.12, 0.48, 0.44)),
        ],
    ),
    "JOBDI09T": (
        (0.506, 0.49),
        (1.08, -1, -0.08),
        57,
        (-0.28, -1, 1.08),
        [(0.22, NIGHT), (0.53, (0.08, 0.045, 0.001)), (0.91, (0.92, 0.78, 0.01))],
    ),
    "JOBDI10T": (
        (0.506, 0.51),
        (0.84, -1, -0.07),
        52,
        (0.8, -0.74, 0.442),
        [
            (0, (0.12, 0.027, 0.001)),
            (0.34, (0.74, 0.32, 0.029)),
            (0.49, (1.86, 1.14, 0.27)),
            (0.71, (0.48, 0.115, 0.006)),
            (1, (0.104, 0.014, 0.001)),
        ],
    ),
    "JOBFR25T": (
        (0.502, 0.486),
        (1.42, -1, 0.06),
        128,
        (0.38, 0.84, -0.12),
        [
            (0.34, (0.001, 0.031, 0.041)),
            (0.54, (0.23, 0.18, 0.16)),
            (0.70, (3.8, 0.85, 0.28)),
            (1, (0.56, 0.09, 0.004)),
        ],
    ),
    "JOBFR27T": (
        (0.46, 0.51),
        (1.14, -1, 0.05),
        -7,
        (0.75, -0.71, 0.52),
        [
            (0.19, NIGHT),
            (0.42, (0.181, 0.036, 0.008)),
            (0.64, (1.2, 0.47, 0.14)),
            (0.94, (0.22, 0.041, 0.012)),
        ],
    ),
}


def transit(s, name):
    xy, view, roll, (dx, dy, offset), stops = ROUTES[name]
    s.world = bpy.data.worlds.new("Border skies")
    g = celestial.Shader(s.world)
    uv = g.node("TexCoord").outputs["Window"]
    axis = g.vector("DOT_PRODUCT", uv, (dx, dy, 0))
    dust = g.noise(uv, 3.2, 8, 0.66, 0.44)
    turbulence = 0.93 if name == "JOBFR27T" else 0.34
    drift = g.op("MULTIPLY", g.op("SUBTRACT", dust, 0.5), turbulence)
    color = g.ramp(g.op("ADD", g.op("ADD", axis, offset), drift), stops)
    camera = g.node("LightPath").outputs["Is Camera Ray"]
    fill = g.glow((0.023, 0.03, 0.068, 1))
    g.wire(g.node("OutputWorld").inputs[0], g.mix(camera, fill, g.glow(color)))
    projectors = gate_projectors()
    # Free-standing banks have no central ring across the face of the vortex.
    for obj in projectors[0].objects:
        if obj.type != "MESH":
            continue
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        rim = []
        for vertex in mesh.verts:
            x, _, z = obj.matrix_world @ vertex.co
            if x * x + z * z < 49**2:
                rim.append(vertex)
        bmesh.ops.delete(mesh, geom=rim, context="VERTS")
        mesh.to_mesh(obj.data)
        mesh.free()
    instance(s, projectors, xy, 0.581, 0, view, roll)
    # Occlude the sky behind the translucent discharge.
    center, span = celestial.plane(s, *xy, -1)
    bpy.ops.mesh.primitive_circle_add(
        vertices=128,
        radius=0.14 * span,
        fill_type="NGON",
        location=center,
        rotation=(pi / 2, 0, 0),
    )
    disk = bpy.context.object
    disk.data.materials.append(paint("Throat", NIGHT, 0))
    plasma(s, xy, 0.383, -2, True)
    briefing.light(s, (0.72, 0.74, 0.88), (0.56, 0.44, 0.93))


PURPLE = (0.136, 0.014, 0.49)
INDIGO = (0.039, 0.017, 0.167)
RED = (0.48, 0.039, 0.019)
AMBER = (1, 0.23, 0.008)
LIME = (0.43, 1, 0.04)


def arena(s, number, *clouds):
    sky(s, number, *clouds, stars=0.155)
    briefing.light(s, (1, 0.946, 0.864), (0.54, 0.41, 0.55))


def sparks(s, seed, center, spread, count):
    rng = Random(seed)
    dust = paint("Scattered fragments", (1, 0.76, 0.37), power=12)
    for _ in range(count):
        x, y = (rng.gauss(c, r) for c, r in zip(center, spread))
        pos, span = celestial.plane(s, x, y, rng.uniform(-10, 9))
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=1, radius=span * rng.uniform(0.001, 0.006), location=pos
        )
        bpy.context.object.data.materials.append(dust)


def tower(s, x, y, w):
    """Stack a docking hub, service deck and beacon on the same axis."""
    craft(s, "galspan_station", (x, y - 0.09), w, (3, -19, 3), 2, 52, STEEL)
    craft(s, "nav_buoy", (x, y + 0.072), w * 0.565, (1, -14, 3), 2, 57, STEEL)
    craft(s, "gun_platform", (x, y + 0.059), w * 0.62, (2, -17, 3), 2, 48, STEEL)


def qualifier(s):
    arena(s, 34, (0.18, 0.98, 0.65, 0.73, PURPLE), (0.52, 0.4, 0.93, 1.15, INDIGO))
    craft(s, "bora_station", (0.25, 0.64), 0.477, (1, -15, 16), -17, 46, STEEL)
    for x, y, w, angle, roll, depth in [
        (0.634, 0.344, 0.49, (-14, -11, 9), 8, 0),
        (0.756, 0.773, 0.372, (-16, -13, 10), -47, 21),
    ]:
        craft(s, "poseidon", (x, y), w, angle, roll, depth, (0.29, 0.287, 0.102))
    for x, y, length in [
        (0.02, 0.09, 0.065),
        (0.716, 0.514, 0.047),
        (0.88, 0.68, 0.023),
    ]:
        bolt(s, (x, y), (x + length, y + length * 0.81), AMBER, 10)
    bolt(s, (0.1, 0), (0.26, 0.178), LIME)
    bolt(s, (0.14, 0), (0.43, 0.25), LIME)
    burst(s, (0.428, 0.25), 0.035, -19, 17)


def tournament(s):
    arena(s, 35, (0.26, 0.56, 0.61, 1.04, PURPLE), (0.73, 0.41, 0.76, 1.22, INDIGO))
    for x, y, w, view, roll, depth in [
        (0.33, 0.4, 0.59, (10, -14, 8), 15, -6),
        (0.213, 0.879, 0.317, (10, -14, 6), 18, 22),
        (0.807, 0.202, 0.302, (2, -14, 12), -8, 15),
    ]:
        craft(s, "mace", (x, y), w, view, roll, depth, (0.434, 0.389, 0.267))
    for x, y, w, depth in [
        (0.709, 0.55, 0.532, 31),
        (0.729, 0.778, 0.24, 33),
        (0.91, 0.831, 0.26, 35),
    ]:
        burst(s, (x, y), w, depth, 4800 * w)
    sparks(s, 35, (0.764, 0.718), (0.155, 0.151), 81)


def tier_one(s):
    arena(s, 36, (0.25, 0.79, 0.71, 0.56, PURPLE), (0.679, 0.38, 0.39, 0.91, INDIGO))
    craft(s, "merc_dart", (0.411, 0.309), 0.743, (17, -11, 9), 1, 0, STEEL, 3)
    craft(s, "bora_station", (0.024, 0.648), 0.135, (0, -11, 1), 0, 84, STEEL)
    for x, y, w, depth in [
        (0.47, 0.666, 0.183, 21),
        (0.76, 0.579, 0.518, 23),
        (0.72, 0.65, 0.259, 25),
    ]:
        burst(s, (x, y), w, depth, 4300 * w)
    sparks(s, 36, (0.33, 0.625), (0.213, 0.047), 39)
    bolt(s, (0.128, 0.568), (0.252, 0.574), (0.65, 0.05, 1))


def tier_two(s):
    arena(
        s, 37, (0.809, 0.184, 0.43, 0.53, PURPLE), (0.696, 0.671, 0.284, 0.33, INDIGO)
    )
    tower(s, 0.241, 0.518, 0.376)
    craft(s, "pirate_manta", (0.616, 0.332), 0.524, (12, -16, 9), 19, 0, RED, 3)
    craft(s, "pirate_manta", (0.619, 0.835), 0.295, (12, -12, 9), 5, 18, RED, 3)
    for x, y in [(0.142, 0.31), (0.464, 0.78), (0.385, 0.889)]:
        bolt(s, (x, y), (x + 0.085, y + (0.035 if y < 0.5 else 0)), AMBER)


def tier_three(s):
    arena(s, 38, (0.465, 0.816, 0.412, 0.77, PURPLE), (0.86, 0.52, 0.4, 1, INDIGO))
    tower(s, 0.807, 0.368, 0.38)
    for x, y, w, roll, depth in [
        (0.47, 0.204, 0.783, 12, -8),
        (0.255, 0.758, 0.334, -36, 24),
        (0.619, 0.736, 0.283, 39, 18),
        (0.631, 0.876, 0.245, -16, 42),
    ]:
        craft(s, "pirate_manta", (x, y), w, (-3, -20, 3), roll, depth, RED)
    for i in range(8):
        x, y = 0.053 + i * 0.047, 0.414 + (i % 4) * 0.082
        bolt(s, (x, y), (x + 0.035, y + 0.016), AMBER if i % 3 else LIME, 10)


def tier_four(s):
    arena(s, 39, (0.36, 0.071, 0.87, 0.58, PURPLE), (0.036, 0.621, 0.391, 0.85, INDIGO))
    tower(s, 0.754, 0.723, 0.38)
    for x, y, w, roll, depth in [
        (0.446, 0.35, 0.621, 43, 0),
        (0.291, 0.81, 0.311, 70, 18),
    ]:
        craft(s, "kite", (x, y), w, (10, -13, 22), roll, depth, (1.14, 0.395, 0.029), 2)
    bolt(s, (0.704, 0.694), (1.01, 0.582), LIME)
    burst(s, (0.704, 0.694), 0.179, -18, 490)


def champion(s):
    arena(s, 40)
    craft(s, "bora_station", (0.263, 0.351), 0.431, (3, -9, 12), 13, 29, STEEL)
    craft(s, "pegasus", (0.717, 0.327), 0.553, (-13, -15, 11), 4, 0, STEEL)
    craft(s, "pegasus", (0.752, 0.817), 0.393, (-13, 16, 14), -6, 18, STEEL, 2)
    burst(s, (0.39, 0.504), 0.359, 5, 1900)
    sparks(s, 40, (0.297, 0.596), (0.19, 0.224), 72)


def bonus(s):
    arena(s, 41)
    craft(s, "pirate_demon", (0.487, 0.698), 0.538, (15, -15, 13), 16, 0, RED, 2)
    craft(s, "pirate_demon", (0.874, 0.441), 0.216, (10, -14, 12), -19, 19, RED, 2)
    for y, x2, y2, radius, depth in [
        (0.89, 0.67, 0.328, 0.026, -22),
        (0.75, 0.755, 0.268, 0.018, -23),
        (0.581, 0.665, 0.389, 0.009, -24),
        (0.112, 0.655, 0.236, 0.004, -25),
    ]:
        start, span = celestial.plane(s, -0.02, y, -21)
        end, _ = celestial.plane(s, x2, y2, -21)
        beam(
            s.collection,
            start,
            end,
            radius * span,
            radius * span,
            paint("Salvo", AMBER, 0, 48),
        )
        burst(s, (x2, y2), radius * 2 + 0.107, depth, 390)
    burst(s, (0.875, 0.274), 0.069, -26, 90)


def mining_run(s):
    sky(
        s,
        505,
        (0.147, 0.509, 0.44, 0.86, (0.58, 0.172, 0.018)),
        (0.086, 0.383, 0.297, 0.315, (1.71, 0.53, 0.022)),
        stars=0.35,
    )
    rocks(
        s,
        501,
        83,
        0.057,
        (0.05, 0, 0.75, 1),
        [(0.55, 0.682, 0.224), (0.66, 0.396, 0.139), (0.351, 0.49, 0.071)],
    )
    center, span = celestial.plane(s, 1.023, 0.716, 115)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=span * 0.063, location=center)
    bpy.context.object.data.materials.append(paint("Limb", (1, 0.82, 0.56), power=5))
    craft(s, "colony_station", (1.013, 0.501), 0.568, (2, -14, 12), 19, 17, STEEL)
    for x, w in [(0.208, 0.153), (0.533, 0.105)]:
        craft(
            s, "light_freighter", (x, 0.249), w, (17, -3, 2), 1, 3, (0.038, 0.347, 0.31)
        )
    briefing.light(s, (0.94, 0.852, 0.683), (0.53, 0.344, 0.21))


def carrier(s):
    sky(
        s,
        509,
        (0.193, 0.817, 0.466, 0.46, (1.18, 0.461, 0.118)),
        (0.214, 0.822, 0.197, 0.231, (2.92, 1.62, 0.452)),
        (0.211, 0.477, 0.508, 0.683, (0.022, 0.067, 0.25)),
        stars=1.12,
    )
    hull = fleet("bora_carrier")
    engines(hull[0], 42, 7, (0.063, 1, 0.183))
    instance(s, hull, (0.483, 0.486), 0.873, 0, (16, -14, 14), 4)
    briefing.light(s, (1, 0.856, 0.758), (0.56, 0.622, 0.83))


def outer_patrol(s):
    sky(
        s,
        707,
        (0.373, 0.295, 0.463, 0.574, (0.271, 0.37, 0.416)),
        (0.395, 0.294, 0.281, 0.351, (1.28, 0.946, 0.514)),
        (0.562, 0.64, 0.622, 0.348, (0.42, 0.123, 0.028)),
        (0.106, 0.078, 0.287, 0.21, (1.402, 0.514, 0.149)),
        stars=0.25,
    )
    planet, _ = celestial.globe(s, 711, 0.709, 0.132, 0.253, 132, *briefing.PELAGIC)
    for node in planet.active_material.node_tree.nodes:
        if (
            node.type == "VECT_MATH"
            and node.operation == "DOT_PRODUCT"
            and not node.inputs[1].is_linked
        ):
            node.inputs[1].default_value = (-0.9, -0.29, 0.22)
    for x, y, w, depth in [(0.368, 0.436, 0.282, 32), (0.729, 0.648, 0.434, 0)]:
        craft(s, "star_patrol_enforcer", (x, y), w, (-6, -15, 6), 8, depth, STEEL)
    for x, y in [(0.081, 0.472), (0.192, 0.616), (0.408, 0.587), (0.503, 0.844)]:
        bolt(s, (x - 0.06, y + 0.025), (x, y), (0.16, 0.36, 1), 12)
    briefing.light(s, (0.56, 0.481, 0.43), (0.472, 0.53, 0.834))


SCENES = {
    "JOBI34T": qualifier,
    "JOBI35T": tournament,
    "JOBI36T": tier_one,
    "JOBI37T": tier_two,
    "JOBI38T": tier_three,
    "JOBI39T": tier_four,
    "JOBI40T": champion,
    "JOBI41T": bonus,
    **{name: partial(transit, name=name) for name in ROUTES},
    "JOBB05T": mining_run,
    "JOBB09T": carrier,
    "JOBG07T": outer_patrol,
}


def render(stem, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    stage.settings(s, 384 if draft else 3840, 4 if draft else 64, "OPTIX")
    s.cycles.use_adaptive_sampling = False
    s.cycles.denoiser = "OPTIX"
    s.cycles.use_auto_tile = False
    s.view_settings.exposure = -0.93
    s.camera.location = (0, -74, 0)
    s.camera.data.lens = 67
    s.camera.data.shift_y = 0
    s.camera.data.clip_end = 1024
    SCENES[stem](s)
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / (stem + (".draft.png" if draft else ".png"))
    s.render.filepath = str(path)
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(stem)
    path.write_bytes(strip_png_text(path.read_bytes()))
    if not draft:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "python",
                "-c",
                "from PIL import Image; import sys; im=Image.open(sys.argv[1]).convert('RGB'); "
                "im.info.clear(); im.resize((768,576),Image.Resampling.LANCZOS).save(sys.argv[2])",
                str(path),
                str(OUTPUT / path.name),
            ],
            check=True,
        )


if __name__ == "__main__":
    if bpy.app.version != (3, 3, 1):
        raise RuntimeError("Use Blender 3.3.1")
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use background Blender with --factory-startup")
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+", choices=["all", *SCENES])
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for name in SCENES if "all" in args.names else args.names:
        render(name, args.draft)

"""GalSpan campaign thumbnails. The render process needs only project assets.

    blender -b --factory-startup --python-exit-code 1 -P tools/studio/briefings_galspan.py
    python -m tools.studio.briefings_galspan --archive PATH [--compare]

Pass -- [STEM ...] [--folder PATH] [--samples N] to Blender for proofs.
Only the host-side key and comparison commands read retail data.
"""

import argparse
from io import BytesIO
from math import pi, radians
from pathlib import Path
from random import Random
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUTPUT = ROOT / "assets/studies/briefings_galspan/r01"
HEADER = ROOT / "tools/glide/briefing_galspan_keys.h"
SHEET = ROOT / ".local/briefing-review/wave13d_galspan_compare.png"

if "bpy" in sys.modules:
    import bpy
    from mathutils import Quaternion, Vector
    from tools.studio import briefing, celestial, stage
    from tools.studio.briefings_faithful_b import beam, burst, fleet, instance, paint, gantry, tint
    from tools.studio.scrub import strip_png_text


def distance(g, p):
    node = g.node("VectorMath")
    node.operation = "LENGTH"
    g.wire(node.inputs[0], p)
    return node.outputs["Value"]


def clouds(scene, seed, center, radius, colors, turbulence=0.42, stars=1):
    """Place a turbulent stellar nursery around a focus in frame coordinates."""
    celestial.space(scene, seed, colors[1], colors[-1])
    tree = scene.world.node_tree
    gas = next(n for n in tree.nodes if n.type == "VALTORGB" and len(n.color_ramp.elements) == 5)
    for node in tree.nodes:
        if node.type == "TEX_VORONOI":
            node.inputs["Scale"].default_value *= stars

    # Reuse the window noise and the star layers, changing the gas distribution.
    class SkyLayer(celestial.Shader):
        def __init__(self):
            self.tree, self.slot = tree, len(tree.nodes)

    g = SkyLayer()
    window = next(n for n in tree.nodes if n.type == "TEX_COORD").outputs["Window"]
    offset = g.vector("SUBTRACT", window, (*center, 0))
    r = distance(g, g.vector("MULTIPLY", offset, (1 / radius, 0.75 / radius, 0)))
    noise = g.op("SUBTRACT", gas.inputs[0].links[0].from_socket, 0.25)
    density = g.op("ADD", g.op("SUBTRACT", 1, r), g.op("MULTIPLY", noise, turbulence * 5))
    g.wire(gas.inputs[0], density)
    for i, (stop, color) in enumerate(zip(gas.color_ramp.elements, colors)):
        stop.position = i / 4
        stop.color = (*color, 1)


def plasma(scene, xy, diameter, depth, gate=False):
    """A turbulent blue-white aperture or an expanding orange shock ring."""
    center, span = celestial.plane(scene, *xy, depth)
    bpy.ops.mesh.primitive_plane_add(size=span * diameter, location=center, rotation=(pi / 2, 0, 0))
    obj = bpy.context.object
    obj.visible_shadow = False
    if not gate:
        obj.scale.x = 0.38
        obj.rotation_euler.y = radians(17)
    mat = bpy.data.materials.new("Ion front")
    obj.data.materials.append(mat)
    g = celestial.Shader(mat)
    p = g.vector("SUBTRACT", g.node("TexCoord").outputs["UV"], (0.5, 0.5, 0))
    n = g.noise(p, 8, 7, 0.68, 0.31)
    r = g.op("ADD", distance(g, p), g.op("MULTIPLY", g.op("SUBTRACT", n, 0.5), 0.09))
    if gate:
        ramp = [
            (0, (12, 17, 32)),
            (0.10, (5, 6, 26)),
            (0.18, (0.029, 0.015, 1.4)),
            (0.24, (0.001, 0.001, 0.014)),
            (0.318, (1.4, 0.06, 3.2)),
            (0.353, (7, 5, 11)),
            (0.374, (2, 0.06, 2.9)),
            (0.425, (0, 0, 0)),
        ]
    else:
        ramp = [
            (0, (16, 8, 1)),
            (0.28, (0.05, 0.009, 0)),
            (0.385, (0.1, 0.017, 0)),
            (0.4, (5, 1.8, 0.26)),
            (0.425, (0, 0, 0)),
        ]
    add = g.node("AddShader")
    g.wire(add.inputs[0], g.node("BsdfTransparent").outputs[0])
    g.wire(add.inputs[1], g.glow(g.ramp(r, ramp), g.op("MULTIPLY", n, 3)))
    g.wire(g.node("OutputMaterial").inputs[0], add.outputs[0])


BLACK = (0.0003, 0.0005, 0.001)
RED = (BLACK, (0.09, 0.002, 0.004), (0.51, 0.014, 0.012), (0.91, 0.127, 0.08), (2.8, 1.65, 0.84))


def pass_gate(scene, route):
    center, radius, colors, xy, size, roll = {
        7: (
            (0.9, 0.04),
            1.25,
            (
                (0.025, 0.002, 0.054),
                (0.09, 0.011, 0.095),
                (0.17, 0.074, 0.24),
                (0.98, 0.34, 0.11),
                (2, 1.37, 0.71),
            ),
            (0.49, 0.51),
            0.49,
            170,
        ),
        8: ((1, 0.13), 1.12, RED, (0.46, 0.46), 0.51, 13),
        9: (
            (1, 0.39),
            0.99,
            (BLACK, (0.001, 0.002, 0.028), (0.004, 0.009, 0.085), (0.011, 0.023, 0.17), (0.019, 0.046, 0.25)),
            (0.51, 0.49),
            0.51,
            17,
        ),
    }[route]
    clouds(scene, route, center, radius, colors, 0.19, 0.72)
    instance(scene, gate_projectors(), xy, size * 1.1, 0, (0.11, -1, 0.09), roll)
    plasma(scene, xy, 0.39 if route == 8 else 0.36, -11, True)
    briefing.light(scene, (0.74, 0.76, 0.92), (0.79, 0.43, 1))


def independence(scene):
    celestial.space(scene, 371, BLACK, BLACK)
    briefing.ship(scene, "bora_frigate", (-13, -18, 7), -4, (0.36, 0.4), 0.62)
    briefing.ship(scene, "bora_destroyer", (-16, -17, 12), -2, (0.41, 0.78), 0.31, 31)
    briefing.ship(scene, "galspan_station", (1, -2, 1), -10, (1.085, 1.015), 0.62, 55)
    briefing.ship(scene, "battleaxe", (8, -12, 5), -17, (0.66, 0.9), 0.11, 18)
    burst(scene, (0.79, 0.5), 0.55, -7, 2900)
    plasma(scene, (0.79, 0.5), 0.46, -12)
    briefing.light(scene, (0.59, 0.49, 0.37), (0.83, 0.58, 0.31))


def stone(scene):
    clouds(
        scene,
        283,
        (0.79, 0.62),
        0.39,
        (BLACK, (0.011, 0.006, 0.004), (0.11, 0.045, 0.015), (0.061, 0.089, 0.14), (0.48, 0.21, 0.047)),
        0.68,
    )
    fighter = fleet("battleaxe")
    engines(fighter[0], 3.64, 0.42, (0.4, 1, 0.29))
    for x, y, scale, roll in ((0.286, 0.414, 0.465, 26), (0.34, 0.79, 0.261, 52), (0.74, 0.13, 0.157, 17)):
        instance(scene, fighter, (x, y), scale, 0, (-0.45, 1, 0.21), roll)
    rocks = fleet("asteroid_brown")
    rng = Random(225)
    for i in range(22):
        instance(
            scene,
            rocks,
            (rng.uniform(0.44, 1), rng.random()),
            rng.uniform(0.015, 0.075),
            25 + i,
            (rng.random(), 1, 0.6),
            i * 53,
        )
    for x, y, size in ((0.55, 0.26, 0.15), (0.74, 0.48, 0.09), (0.825, 0.35, 0.062), (0.88, 0.47, 0.05)):
        burst(scene, (x, y), size, 6, 100, True)
    briefing.light(scene, (0.86, 0.78, 0.61), (0.55, 0.8, 1))


def virtue(scene):
    celestial.space(scene, 33, BLACK, BLACK)
    briefing.ship(scene, "galspan_cruiser", (16, -13, 10), 3, (0.5, 0.5), 0.84, burn=12)
    briefing.light(scene, (0.94, 1, 1), (0.7, 0.89, 1))


def crystals(scene):
    clouds(scene, 185, (0.45, 0.56), 0.59, RED, 0.37, 0.69)
    rock, ice = fleet("asteroid_brown"), fleet("asteroid_ice")
    for obj in ice[0].objects:
        if obj.type == "MESH":
            for mat in obj.data.materials:
                shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                shader.inputs["Emission"].default_value = (0.32, 0.58, 0.97, 1)
                shader.inputs["Emission Strength"].default_value = 0.84
    for x, y, size, depth, roll in (
        (0.23, 0.37, 0.41, -5, 42),
        (0.62, 0.84, 0.29, 24, 4),
        (0.85, 0.44, 0.19, 51, 17),
    ):
        instance(scene, rock, (x, y), size, depth, (0.4, -1, 0.25), roll)
        instance(
            scene, ice, (x + 0.195 * size, y + 0.082 * size), size * 0.34, depth - 6, (0.4, -1, 0.7), roll
        )
    instance(scene, ice, (0.129, 0.288), 0.095, -10, (1, -1, 0.3), 32)
    briefing.light(scene, (0.94, 0.71, 0.57), (1, 0.49, 0.18))


def grade(scene, color, haze):
    """Colour the entire view through the local gas, including illuminated surfaces."""
    tree = scene.node_tree
    output = tree.nodes.get("Composite").inputs[0]
    source = output.links[0].from_socket
    for op, value in (("MULTIPLY", color), ("ADD", haze)):
        node = tree.nodes.new("CompositorNodeMixRGB")
        node.blend_type = op
        node.inputs[0].default_value = 1
        node.inputs[2].default_value = (*value, 1)
        tree.links.new(source, node.inputs[1])
        source = node.outputs[0]
    tree.links.new(source, output)


def girder(scene, a, b, width, depth, material):
    start, span = celestial.plane(scene, *a, depth)
    end, _ = celestial.plane(scene, *b, depth)
    beam(scene.collection, start, end, span * width, span * width, material)


def spindle(scene, asset, x, y, height, depth, steel):
    for offset, scale in ((0, 0.27), (0.34, 0.17), (-0.34, 0.17)):
        instance(scene, asset, (x, y + offset * height), height * scale, depth, (0.6, -1, 0.08), 0)
    girder(scene, (x, y - height / 2), (x, y + height / 2), height * 0.039, depth, steel)


def hunter(scene):
    clouds(
        scene,
        901,
        (0.54, 0.55),
        0.58,
        (BLACK, (0.01, 0.001, 0.021), (0.21, 0.007, 0.16), (0.052, 0.041, 0.34), (0.42, 0.19, 0.73)),
        1,
    )
    steel = paint("Nickel", (0.23, 0.22, 0.29))
    hub = fleet("nav_buoy")
    tint(("Ochre", "Titanium"), (0.295, 0.277, 0.326), 0.88)
    for x, y, height, depth in ((0.22, 0.57, 0.78, -4), (0.64, 0.43, 0.87, -9), (0.54, 0.75, 0.43, 29)):
        spindle(scene, hub, x, y, height, depth, steel)
        girder(scene, (x, y), (0.5, 0.52), 0.038, depth + 5, steel)
    briefing.ship(scene, "bora_station", (0.7, -1, 0.53), 12, (0.5, 0.52), 0.397, 0)
    for x, y in ((0.22, 0.57), (0.64, 0.43)):
        instance(scene, hub, (x, y + 0.103), 0.117, -8, (0.6, -1, 0.12), 0)
        instance(scene, hub, (x, y - 0.103), 0.117, -8, (0.6, -1, 0.12), 0)
    briefing.light(scene, (0.76, 0.72, 0.79), (0.77, 0.46, 1))


def abduction(scene):
    clouds(
        scene,
        320,
        (0.94, 0.43),
        1.08,
        (BLACK, (0.14, 0.03, 0.6), (0.27, 0.008, 1), (0.51, 0.02, 1.62), (0.19, 0.03, 2.3)),
        0.38,
        0.14,
    )
    hub = fleet("gun_platform")
    steel = paint("Spine", (0.085, 0.09, 0.14))
    for x, y, size, depth in ((0.61, 0.74, 0.32, -8), (0.29, 0.44, 0.173, 35)):
        instance(scene, hub, (x, y), size, depth, (0.1, -1, 1.59), 0)
        girder(scene, (x, y), (x, 0.06), size * 0.153, depth, steel)
        instance(scene, hub, (x, 0.27 if depth < 0 else 0.19), size * 0.75, depth, (0, -1, 0.04), 0)
        for end in ((1.22, 0.86), (0.28, 0.44)) if depth < 0 else ((-0.2, 0.56), (0.29, 1.12)):
            girder(scene, (x, y), end, size * 0.24, depth + 4, steel)
    briefing.ship(scene, "comms_satellite", (0.65, -1, 0.5), 37, (0.25, 0.85), 0.29, 36)
    briefing.light(scene)
    grade(scene, (0.164, 0.082, 0.92), (0.072, 0.042, 0.48))


def identity(scene):
    celestial.space(scene, 407, BLACK, BLACK)
    briefing.ship(scene, "orbital_shipyard", (1, -1, 0.2), -3, (0.53, 0.44), 0.59, 5)
    tint(("Ochre", "Brass"), (0.27, 0.157, 0.112), 0.74)
    pad = fleet("repair_platform")
    for x, y, roll in ((0.16, 0.206, 0), (0.84, 0.094, 1)):
        instance(scene, pad, (x, y), 0.43, -24, (1, -0.57, 0.139), roll)
    steel = paint("Service pylons", (0.22, 0.166, 0.143))
    hub = fleet("nav_buoy")
    for x, y, height in ((0.82, 0.65, 0.67), (0.95, 0.55, 0.51), (0.66, 0.49, 0.3)):
        spindle(scene, hub, x, y, height, -7, steel)
    gantry_materials()
    gantry(scene, (-1, 6, -1), (-1, 6, 14), 2.4, 9)
    gantry(scene, (-16, 6, 12), (10, 6, 11), 1.64, 15)
    briefing.light(scene, (0.8, 0.63, 0.59), (0.92, 0.63, 0.56))


def chase(scene):
    celestial.space(scene, 208, BLACK, BLACK)
    briefing.ship(scene, "cargo_crate", (0.4, -1, 0.68), -32, (0.73, 0.33), 1.89, 70)
    for material in bpy.data.materials:
        if material.use_nodes:
            for node in material.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    node.inputs["Emission Strength"].default_value = 0.03
    tint(("Titanium",), (0.026, 0.053, 0.041), 0.76)
    briefing.ship(scene, "archangel", (-1, 1.36, 0.92), -6, (0.4, 0.33), 0.69, -10, burn=3.2)
    tint(("Ceramic", "Lagoon"), (0.43, 0.57, 0.58), 0.39)
    briefing.ship(scene, "pirate_demon", (0.79, 1, 0.68), 8, (0.79, 0.82), 0.23, 6, burn=9)
    briefing.light(scene, (0.71, 1, 0.68), (0.59, 1, 0.74))
    grade(scene, (0.432, 0.94, 0.53), (0.009, 0.094, 0.032))


def final_plan(scene):
    clouds(
        scene,
        521,
        (0.37, 0.71),
        1.21,
        ((0.53, 0.038, 0.02), (1, 0.15, 0.066), (1.86, 0.26, 0.12), (2.6, 0.43, 0.4), (3, 0.62, 0.38)),
        0.59,
        0.12,
    )
    carrier = briefing.ship(scene, "bora_carrier", (1, -0.56, 0.53), 31, (0.52, 0.5), 0.87)
    # Extend the transverse frames into paired heat sinks on the campaign variant.
    panel = paint("Radiators", (0.135, 0.089, 0.071))
    rib = paint("Cooling fins", (0.33, 0.21, 0.16))
    for y in (-38, 7, 52):
        for side in (-1, 1):
            for sign in (-1, 1):
                for offset in (0, -5, 5):
                    start = (side * 16, y + offset, sign * 8)
                    end = (side * 39, y + offset + 4, sign * 29)
                    fin = beam(
                        scene.collection,
                        start,
                        end,
                        10 if not offset else 1.6,
                        3 if not offset else 4,
                        rib if offset else panel,
                    )
                    fin.parent = carrier
    briefing.light(scene, (1, 0.32, 0.24), (0.95, 0.21, 0.12))
    grade(scene, (1.67, 0.097, 0.019), (0.074, 0.001, 0.001))


def enclosure(scene):
    clouds(
        scene,
        261,
        (0.42, 0.63),
        0.54,
        (BLACK, (0.023, 0.008, 0.003), (0.11, 0.038, 0.004), (0.012, 0.063, 0.022), (0.064, 0.21, 0.042)),
        0.97,
    )
    pad = briefing.ship(scene, "repair_platform", (1, -0.85, 0.376), 0, (0.53, 0.32), 0.79, 1)
    pad.scale.z *= 0.23
    tint(("Ochre", "Brass"), (0.225, 0.25, 0.29), 0.85)
    alloy = paint("Blast shield", (0.22, 0.265, 0.33))
    seam = paint("Recesses", (0.049, 0.06, 0.076))
    q = Quaternion((0, 0, 1), radians(29))

    def shield(a, b, w, h, mat):
        offset = Vector((0.95, 0, 0))
        beam(scene.collection, q @ Vector(a) + offset, q @ Vector(b) + offset, w, h, mat)

    shield((0, -7, -7.16), (0, 7, -7.16), 24, 1.2, seam)
    for side in (-1, 1):
        for i in range(4):
            x = side * (7.9 - 0.31 * i)
            z = -5.65 + i * 2.3
            shield((x, -6, z), (x, 6, z), 7.5, 2.29, alloy)
            shield((x, -6.12, z), (x, -5.99, z), 5.9, 0.13, seam)
            for k in (-2, 0, 2):
                v = x + side * 3.76
                shield((v, k - 0.8, z), (v, k + 0.8, z), 0.09, 1.94, alloy)
            for u in (-1, 1):
                shield((x + u * 2.04, -6.14, z + 0.81), (x + u * 2.04, -6, z + 0.81), 0.27, 0.18, seam)
        for u in (-1, 1):
            x = side * 7.9 + u * 2.77
            shield((x, -6.25, -6.1), (x - side * 0.93, -6.25, 2.3), 0.24, 0.29, seam)
        for y in (-5, 5):
            start = Vector((side * 7, y, 2.28))
            bend = start + Vector((-side * 1.4, 0, 5.4))
            shield(start, bend, 1.24, 1.1, alloy)
            shield(bend, bend + Vector((-side * 2.7, 0, 2.9)), 0.88, 0.78, alloy)
    briefing.light(scene, (0.86, 0.89, 0.95), (0.65, 0.8, 1))


def bargain(scene):
    """The small GC51 portrait has spectacles and swept hair, unlike the wide still."""
    import numpy as np
    from tools.studio import comm_kit, relief
    from tools.studio.wingmen_portraits import Pilot

    rig = relief.Rig(scene, -0.6, ambient=(0.025, 0.032, 0.04))
    rig.camera.data.dof.aperture_fstop = 2.8
    comm_kit.wall(rig, (0.047, 0.078, 0.117), 51, lines=[([(60, 90), (123, 250), (728, 250)], 5)])
    for x, y, w, h in ((12, 84, 258, 172), (775, 88, 165, 208), (733, 464, 141, 451), (34, 632, 267, 285)):
        comm_kit.beam(
            rig,
            [(x, y), (x + w, y - 15), (x + w, y + h), (x - 36, y + h)],
            (0.25, 0.34, 0.43),
            lines=[[(x, y + 35), (x + w, y + 26)], [(x + 23, y), (x + 23, y + h)]],
        )
    screen = relief.Sheet([(798, 134), (920, 121), (920, 248), (785, 256)], relief.plane(-190))
    screen.coat((0.058, 0.31, 0.69), 0.25, 0.27, glow=1)
    rig.add(screen, "Monitor", glow=2)
    comm_kit.suit(
        rig,
        [(113, 868), (157, 643), (318, 580), (354, 512), (515, 505), (567, 573), (746, 637), (794, 871)],
        relief.ellipsoid(443, 791, 406, 405, 198, -174),
        (0.56, 0.64, 0.63),
        151,
        folds=1.3,
        lines=[[(438, 499), (449, 880)]],
    )
    pilot = Pilot(rig, 6)
    pilot.origin = np.array([437, 359])
    pilot.k = 5.89
    pilot.turn = 0
    skin = (0.42, 0.183, 0.084)
    pilot.face()
    for side in (-1, 1):
        ear = pilot.plate(
            [(side * x, y) for x, y in ((18, 0), (23, -1), (22, 8), (19, 11), (17, 9))], 6, skin, 1, 4, 0.04
        )
        rig.add(ear, "Ear")
    hair = pilot.plate(
        [
            (-20, 0),
            (-23, -17),
            (-19, -28),
            (-10, -33),
            (4, -34),
            (17, -32),
            (22, -23),
            (20, 0),
            (16, -12),
            (11, -16),
            (0, -14),
            (-12, -16),
            (-17, -10),
        ],
        17,
        (0.053, 0.017, 0.006),
        3,
        7,
        0.06,
    )
    hair.h += hair.noise(519, 14, 4, 2) * 8
    rig.add(hair, "Brushed hair")
    rng = Random(112)
    strands = []
    for i in range(1450):
        x = rng.uniform(-18, 18)
        y = rng.uniform(-16, -13) + abs(x / 18) ** 5 * 5
        strands.append(
            [
                (*pilot.p((x + dx, y + dy)), z)
                for dx, dy, z in ((0, 0, 93), (-2, -5, 120), (-2, -12, 121), (rng.uniform(0, 5), -18, 72))
            ]
        )
    rig.hair(strands, 0.97, rig.finish((0.067, 0.024, 0.009), 0, 0.46))
    for side in (-1, 1):
        pilot.tube(
            [
                (side * x, y, z)
                for x, y, z in (
                    (2, -2, 21),
                    (8, -3, 22),
                    (17, -3, 19),
                    (16, 3, 19),
                    (10, 5, 21),
                    (4, 4, 22),
                    (2, -2, 21),
                )
            ],
            0.57,
        )
        pilot.tube([(side * 17, -2, 19), (side * 19, -2, 12), (side * 21, -1, 5)], 0.55)
    pilot.tube([(-2, -1, 21), (0, -1.5, 22), (2, -1, 21)], 0.52)
    target = (437, 359, 90)
    rig.lamp((-635, 384, 487), target, (1, 0.87, 0.72), 2010, 375)
    rig.lamp((522, 250, 1630), target, (0.78, 0.86, 1), 181, 510, gloss=False)
    rig.lamp((1420, 610, 35), target, (0.58, 0.8, 1), 195, 284)


def retail(archive, compare):
    from PIL import Image, ImageDraw
    from tachyon.archive import Region, directory
    from tools.studio.cargo_icons import draw_key

    board = HEADER.with_name("job_board.h").read_text(encoding="utf-8")
    seen = {int(v, 16) for v in re.findall(r"0x([0-9a-fA-F]{16})", board)}
    aliases = {"JOBGAL8T": "JOBMYS9T", "JOBGAL9T": "JOBBOR9T"}
    lines = [
        "// Generated by tools.studio.briefings_galspan --archive PATH.",
        "// FNV-1a over the complete 128x128 little-endian ARGB1555 upload.",
        "#pragma once",
        "#include <cstdint>",
        "",
        "namespace briefing_galspan_keys {",
        "struct Card { const char* stem; std::uint64_t tag; };",
        "constexpr Card cards[] = {",
    ]
    if compare:
        sheet = Image.new("RGB", (3072, 604 * ((len(SCENES) + 1) // 2)), "#151c24")
        pen = ImageDraw.Draw(sheet)
    with archive.open("rb") as stream:
        _, entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))
        names = {n[:-4] for n in entries if re.fullmatch(r"JOBG(?:C|AL).*T[.]PCX", n)}
        if names != SCENES.keys():
            raise ValueError("Campaign inventory mismatch: " + str(names ^ SCENES.keys()))
        for i, name in enumerate(SCENES):
            entry = entries[name + ".PCX"]
            data = entry.read(0, entry.size)
            comment = ""
            if name in aliases:
                alias = entries[aliases[name] + ".PCX"]
                if data != alias.read(0, alias.size):
                    raise ValueError("Expected identical uploads for " + name)
                comment = " // Also " + aliases[name]
            with Image.open(BytesIO(data)) as pcx:
                tag = draw_key(pcx)
                if tag in seen:
                    raise ValueError("Duplicate draw key for " + name)
                seen.add(tag)
                lines.append(f'    {{"{name}", 0x{tag:016x}ULL}},{comment}')
                if compare:
                    x, y = 1536 * (i % 2), 604 * (i // 2)
                    pen.text((x + 8, y + 7), f"{name}    retail    0x{tag:016x}", "white")
                    pen.text((x + 776, y + 7), "Cycles    768 x 576", "white")
                    crop = pcx.convert("RGB").crop((0, 0, 126, 94))
                    sheet.paste(crop.resize((768, 576), Image.Resampling.LANCZOS), (x, y + 28))
                    with Image.open(OUTPUT / (name + ".png")) as plate:
                        sheet.paste(plate, (x + 768, y + 28))
    lines.extend(["};", "} // namespace briefing_galspan_keys", ""])
    HEADER.write_text("\n".join(lines), encoding="ascii")
    if compare:
        SHEET.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(SHEET)


def gate_projectors():
    """Open the three spans between the projector houses on this regional gate."""
    import bmesh
    from math import atan2, cos

    group, extent = fleet("mega_gate")
    for obj in group.objects:
        if obj.type != "MESH":
            continue
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        remove = []
        for vertex in mesh.verts:
            x, _, z = obj.matrix_world @ vertex.co
            if x * x + z * z > (extent * 0.245) ** 2 and cos(3 * atan2(z, x)) < 0.38:
                remove.append(vertex)
        bmesh.ops.delete(mesh, geom=remove, context="VERTS")
        mesh.to_mesh(obj.data)
        mesh.free()
    return group, extent


def engines(group, length, width, color):
    """Tapered exhaust attached to each drive socket in local hull units."""
    material = bpy.data.materials.new("Hot gas")
    g = celestial.Shader(material)
    coords = g.node("SeparateXYZ")
    g.wire(coords.inputs[0], g.node("TexCoord").outputs["Generated"])
    strength = g.op("POWER", g.op("SUBTRACT", 1, coords.outputs["Z"]), 2)
    facing = g.node("LayerWeight").outputs["Facing"]
    fade = g.op("MULTIPLY", strength, g.op("SUBTRACT", 1, facing))
    surface = g.mix(fade, g.node("BsdfTransparent").outputs[0], g.glow((*color, 1), 25))
    g.wire(g.node("OutputMaterial").inputs[0], surface)
    for anchor in list(group.objects):
        if not anchor.name.startswith("anchor.exhaust"):
            continue
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=width, radius2=0.01, depth=length)
        jet = bpy.context.object
        jet.parent = anchor
        jet.rotation_euler.x = -pi / 2
        jet.location.y = length / 2
        jet.visible_shadow = False
        jet.data.materials.append(material)
        group.objects.link(jet)
        bpy.context.scene.collection.objects.unlink(jet)


def gantry_materials():
    paint("Steel", (0.31, 0.275, 0.266))
    paint("Graphite", (0.074, 0.058, 0.066))
    paint("Safety", (0.47, 0.14, 0.035))
    paint("Strip", (1, 0.65, 0.37), power=4)


SCENES = {
    "JOBGAL7T": lambda s: pass_gate(s, 7),
    "JOBGAL8T": lambda s: pass_gate(s, 8),
    "JOBGAL9T": lambda s: pass_gate(s, 9),
    "JOBGC01T": independence,
    "JOBGC02T": stone,
    "JOBGC03T": hunter,
    "JOBGC04T": virtue,
    "JOBGC05T": crystals,
    "JOBGC06T": abduction,
    "JOBGC07T": identity,
    "JOBGC08T": chase,
    "JOBGC10T": final_plan,
    "JOBGC41T": enclosure,
    "JOBGC51T": bargain,
}


def render():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    parser.add_argument("--folder", type=Path, default=OUTPUT)
    parser.add_argument("--samples", type=int, default=64)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    if bpy.app.version != (3, 3, 1):
        raise RuntimeError("Use Blender 3.3.1")
    args.folder.mkdir(parents=True, exist_ok=True)
    for name in args.names or SCENES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        stage.settings(scene, 768, args.samples, "OPTIX")
        scene.cycles.use_adaptive_sampling = False
        scene.cycles.denoiser = "OPTIX"
        scene.camera.location = (0, -74, 0)
        scene.camera.data.lens = 67
        scene.camera.data.shift_y = 0
        scene.camera.data.clip_end = 1024
        SCENES[name](scene)
        output = args.folder.resolve() / (name + ".png")
        scene.render.filepath = str(output)
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(name)
        output.write_bytes(strip_png_text(output.read_bytes()))


if __name__ == "__main__":
    if "bpy" in sys.modules:
        render()
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument("--archive", type=Path, required=True)
        parser.add_argument("--compare", action="store_true")
        args = parser.parse_args()
        retail(args.archive, args.compare)

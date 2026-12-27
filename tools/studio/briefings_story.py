"""Story card studies for Blender 3.3.1 Cycles.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/briefings_story.py -- all
Use individual PCX stems instead of all, or add --draft for private proofs.
Host Python with Pillow reduces each 3840x2880 master to the 768x576 board plate.
No game data is used at render time.
"""

import argparse
from pathlib import Path
from random import Random
import subprocess
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import briefing, celestial, stage, stills  # noqa: E402
from tools.studio.briefings_faithful_b import beam, burst, fleet, instance, paint, tint  # noqa: E402
from tools.studio.scrub import strip_png_text  # noqa: E402

WORK = ROOT / ".local/briefing-review"
OUTPUT = briefing.STUDIES / "briefings_story/r01"
VIOLET = (0.104, 0.023, 0.37)
RUST = (0.52, 0.128, 0.043)
GOLD = (1.64, 0.69, 0.24)
NIGHT = (0.0002, 0.0004, 0.0012)
STEEL = (0.29, 0.27, 0.27)


def sky(scene, seed, *clouds, base=NIGHT, stars=1):
    """Layer noisy elliptical gas clouds behind sparse stars in camera coordinates."""
    rng = Random(seed)
    scene.world = bpy.data.worlds.new("Drift")
    g = celestial.Shader(scene.world)
    uv = g.node("TexCoord").outputs["Window"]
    p = g.vector("MULTIPLY", uv, (1, 0.75, 0))
    p = g.vector("ADD", p, (rng.random() * 12, rng.random() * 12, 0))
    rgb = (*base, 1)
    if clouds:
        gas = g.noise(p, 3.1, 9, 0.68, 0.55)
        dust = g.noise(p, 8, 7, 0.72, 0.63)
        density = g.op("MULTIPLY", gas, dust)
        for x, y, rx, ry, color in clouds:
            delta = g.vector("SUBTRACT", uv, (x, y, 0))
            q = g.vector("MULTIPLY", delta, (1 / rx, 1 / ry, 0))
            radius = g.vector("DOT_PRODUCT", q, q)
            value = g.op("SUBTRACT", density, g.op("MULTIPLY", radius, 0.18))
            cloud = g.ramp(
                value,
                [
                    (0.049, (0, 0, 0)),
                    (0.16, tuple(c * 0.14 for c in color)),
                    (0.3, color),
                    (0.53, tuple(c * 5 for c in color)),
                ],
            )
            rgb = g.blend("ADD", rgb, cloud)
    if stars:
        for rate, radius, intensity in ((51, 0.036, 1.6), (17, 0.023, 7.2)):
            dots = g.node("TexVoronoi")
            dots.voronoi_dimensions = "2D"
            dots.inputs["Scale"].default_value = rate
            g.wire(dots.inputs["Vector"], p)
            v = intensity * stars
            dot = g.ramp(dots.outputs["Distance"], [(0, (v, v, v * 1.23)), (radius, (0, 0, 0))])
            rgb = g.blend("ADD", rgb, dot, dots.outputs["Color"])
    fill = g.glow((0.037, 0.046, 0.08, 1))
    camera = g.node("LightPath").outputs["Is Camera Ray"]
    g.wire(g.node("OutputWorld").inputs[0], g.mix(camera, fill, g.glow(rgb)))


def craft(scene, key, xy, width, view, roll=0, depth=0, color=None, burn=0):
    """Match the projected width, then glaze just this import's hull materials."""
    before = set(bpy.data.materials)
    root = briefing.ship(scene, key, view, roll, xy, width, depth, burn)
    if color:
        names = [
            m.name
            for m in set(bpy.data.materials) - before
            if m.use_nodes
            and any(
                n.type == "BSDF_PRINCIPLED"
                and not any(n.inputs["Emission"].default_value[:3])
                and not n.inputs["Emission"].is_linked
                for n in m.node_tree.nodes
            )
        ]
        tint(names, color, 0.34)
    return root


def rocks(scene, seed, count, size, rect=(0, 0, 1, 1), foreground=()):
    rng = Random(seed)
    rock = fleet("asteroid_brown")
    left, bottom, right, top = rect
    for i in range(count):
        xy = (rng.uniform(left, right), rng.uniform(bottom, top))
        view = tuple(rng.uniform(-1, 1) for _ in range(3))
        instance(
            scene,
            rock,
            xy,
            0.006 + size * rng.random() ** 4,
            rng.uniform(42, 156),
            view,
            rng.uniform(-180, 180),
        )
    for x, y, diameter in foreground:
        instance(scene, rock, (x, y), diameter, -23, (rng.random(), 1, 0.5), rng.uniform(-180, 180))


def bolt(scene, a, b, color, depth=-19):
    start, span = celestial.plane(scene, *a, depth)
    end, _ = celestial.plane(scene, *b, depth)
    width = span * 0.0033
    beam(scene.collection, start, end, width, width, paint("Tracer", color, 0, 28))


def pickup(s):
    sky(
        s,
        14,
        (0.17, 0.51, 0.46, 1.08, (0.064, 0.013, 0.42)),
        (-0.04, 0.47, 0.33, 0.98, (0.24, 0.013, 0.27)),
        stars=0.2,
    )
    rocks(
        s,
        224,
        128,
        0.043,
        (0.13, 0, 1, 1),
        [
            (0.31, 0.16, 0.126),
            (0.277, 0.22, 0.094),
            (0.32, 0.305, 0.085),
            (0.453, 0.908, 0.123),
            (0.568, 0.063, 0.129),
            (0.994, 0.83, 0.111),
        ],
    )
    briefing.light(s, (0.86, 0.86, 0.79), (0.45, 0.47, 0.64))


def broadside(s):
    sky(s, 19, (1.08, 0.51, 0.59, 0.84, (0.75, 0.081, 0.032)), (1.01, 0.46, 0.22, 0.31, GOLD), stars=0.17)
    # Paired long hulls with a common midship spine and exposed drive throats.
    for y, depth in [(0.555, 4), (0.489, 0)]:
        craft(s, "galspan_destroyer", (0.489, y), 0.628, (23, 3, 4), -2, depth, STEEL, 4)
        burst(s, (0.806, y + 0.008), 0.054, -4, 93)
    craft(s, "bora_frigate", (0.482, 0.525), 0.396, (24, 1, 3), -2, -3, STEEL)
    briefing.light(s, (1, 0.77, 0.68), (1, 0.23, 0.08))


def fog(s):
    sky(s, 25, (0.85, 0.23, 1.18, 1.07, (0.02, 1.1, 0.94)), base=(0.012, 0.29, 0.31), stars=0.3)
    craft(s, "galspan_carrier", (0.502, 0.594), 0.707, (-15, 15, -11), 0, color=(0.006, 0.086, 0.09))
    # Cool engine light against the amber impacts in the fog.
    for name in ("Signal", "Drive"):
        material = bpy.data.materials[name]
        g = celestial.Shader(material)
        g.wire(g.node("OutputMaterial").inputs[0], g.glow((0.012, 0.59, 1, 1), 5))
    craft(s, "kite", (0.263, 0.289), 0.225, (12, -17, 8), -10, 26)
    for i in range(3):
        bolt(s, (0.718 + i * 0.025, 0.22 + i * 0.34), (0.738 + i * 0.025, 0.37 + i * 0.34), (1, 0.09, 0.19))
    burst(s, (0.454, 0.351), 0.125, -15, 800)
    burst(s, (0.404, 0.876), 0.109, -15, 700)
    briefing.light(s, (0.16, 0.38, 0.37), (0.04, 0.36, 0.31))
    for lamp in s.objects:
        if lamp.type == "LIGHT" and lamp.data.type == "AREA":
            lamp.data.color = (0.025, 0.32, 0.29)


def bounty(s):
    sky(
        s,
        27,
        (0.742, 0.459, 0.367, 0.599, VIOLET),
        (0.889, 0.32, 0.35, 0.29, (0.29, 0.18, 0.57)),
        stars=0.14,
    )
    rocks(s, 27, 17, 0.057, foreground=[(0.072, 0.822, 0.151), (0.206, 0.33, 0.1)])
    for x, y, w, d in ((0.731, 0.246, 0.474, 0), (0.849, 0.552, 0.276, 19), (0.701, 0.747, 0.158, 41)):
        craft(s, "archangel", (x, y), w, (8, -17, 8), 10, d, STEEL)
    bolt(s, (0.676, 0.71), (0.25, 0.404), (0.23, 1, 0.017))
    burst(s, (0.229, 0.391), 0.434, -14, 5200)
    briefing.light(s, (1, 0.91, 0.79), (0.16, 0.13, 0.29))


def twins(s):
    sky(s, 28, (-0.035, 0.34, 0.36, 0.61, (0.085, 0.013, 0.14)), stars=0.15)
    for i, (x, y, size) in enumerate(((0.846, 0.859, 0.214), (0.605, 0.84, 0.068), (0.992, 0.91, 0.034))):
        celestial.globe(
            s,
            218 + i,
            x,
            y,
            size,
            148,
            (0.24, 0.17, 0.15),
            (0.8, 0.67, 0.63),
            (1.8, 1.72, 1.61),
            (0.26, 0.23, 0.44),
        )
    craft(s, "pegasus", (0.478, 0.68), 0.59, (-4, 20, 6), 4, color=(0.42, 0.026, 0.012), burn=1.8)
    craft(s, "pegasus", (0.688, 0.241), 0.447, (-5, 20, 7), 2, 18, (0.42, 0.026, 0.012), burn=1.8)
    briefing.light(s, (0.6, 0.26, 0.15), (0.32, 0.11, 0.04))


def blue_patrol(s):
    sky(s, 29, (0.35, 0.42, 0.98, 1, (0.018, 0.029, 0.32)), base=(0.011, 0.017, 0.24), stars=0)
    craft(s, "bora_station", (0.265, 0.272), 0.594, (-8, -17, 14), 14, 71, (0.02, 0.028, 0.2))
    # Blue atmospheric scattering over the distant base.
    for material in bpy.data.materials:
        if material.use_nodes:
            for node in material.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    node.inputs["Emission"].default_value = (0.008, 0.011, 0.19, 1)
                    node.inputs["Emission Strength"].default_value = 1
    craft(s, "archangel", (0.552, 0.475), 0.577, (-14, -16, 17), 1, color=(0.31, 0.146, 0.066), burn=2)
    briefing.light(s, (0.71, 0.49, 0.34), (0.41, 0.38, 1))


def sting(s):
    sky(
        s,
        30,
        (0.592, 0.23, 0.65, 0.73, RUST),
        (0.434, 0.01, 0.45, 0.33, GOLD),
        (0.288, 0.817, 0.32, 0.31, (0.029, 0.024, 0.084)),
        stars=0.28,
    )
    rocks(s, 30, 23, 0.077, (0.02, 0.719, 0.91, 1), [(0.101, 0.915, 0.219)])
    craft(s, "colony_station", (0.476, -0.241), 1.49, (6, -15, 4), 1, -24)
    craft(s, "merc_corvus", (0.546, 0.656), 0.557, (19, -8, 5), -11)
    briefing.light(s, (1, 0.82, 0.68), (1, 0.55, 0.22))


def duel(s):
    sky(s, 33, (0.664, 0.59, 0.55, 0.788, VIOLET), stars=0.28)
    craft(s, "galspan_station", (0.181, 0.326), 0.38, (0, -13, -2), -5, 32, STEEL)
    craft(s, "pegasus", (0.557, 0.515), 0.297, (2, -19, 9), -84, color=STEEL)
    craft(s, "pegasus", (0.339, 0.844), 0.176, (2, -19, 10), -84, 15, STEEL)
    for a, b in [
        ((0.511, 0.463), (0.297, 0.284)),
        ((0.219, 0.223), (-0.01, 0.04)),
        ((0.278, 0.731), (0.191, 0.655)),
        ((0.089, 0.533), (-0.01, 0.454)),
    ]:
        bolt(s, a, b, (1, 0.021, 0.229))
    burst(s, (0.779, 0.734), 0.175, 12, 1400, orange=True)
    burst(s, (0.706, 0.688), 0.084, 13, 380)
    briefing.light(s, (0.93, 0.91, 1), (0.71, 0.44, 1))


def strafing(s):
    sky(s, 12, base=(0.004, 0.004, 0.006), stars=0.55)
    # Separate deck plates with recessed seams and a reinforced sill.
    plate = paint("Deck", (0.207, 0.195, 0.209), 0.33)
    trim = paint("Sill", (0.094, 0.088, 0.097))
    for i in range(-6, 7):
        x = i * 3.72
        z = -3.51 - x * 0.075
        beam(s.collection, (x, -64, z), (x, -6, z), 3.72, 0.66, plate)
        beam(s.collection, (x, -11, z + 0.285), (x, -10.64, z + 0.285), 3.72, 0.18, trim)
    beam(s.collection, (-21, -6, -1.18), (21, -6, -4.33), 1.42, 1.25, plate)
    craft(s, "bora_station", (0.463, 0.815), 0.497, (0, -18, 1), 3, 56, STEEL)
    craft(s, "bora_station", (0.674, 0.736), 0.316, (-7, -18, 2), 2, 79, STEEL)
    # Spaced retaining arches along the far edge of the flight deck.
    alloy = paint("Deck rails", (0.26, 0.245, 0.25))
    safety = paint("Hazard bands", (1, 0.46, 0.02), power=0.38)
    lamp = paint("Approach", (0.05, 0.84, 1), power=3)
    plate.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.72
    for i in range(5):
        x = -0.064 + i * 0.26
        y = 0.596 - i * 0.03
        points = [(x, y - 0.205), (x + 0.055, y), (x + 0.17, y), (x + 0.229, y - 0.205)]
        for a, b in zip(points, points[1:]):
            beam(
                s.collection,
                celestial.plane(s, *a, -7)[0],
                celestial.plane(s, *b, -7)[0],
                0.64,
                0.65,
                alloy,
            )
        beam(
            s.collection,
            celestial.plane(s, x + 0.03, y - 0.143, -6)[0],
            celestial.plane(s, x + 0.204, y - 0.143, -6)[0],
            1.55,
            4.16,
            alloy,
        )
        for j in range(4):
            level = y - 0.084 - j * 0.018
            a = celestial.plane(s, x + 0.17, level, -7)[0]
            b = celestial.plane(s, x + 0.192, level, -7)[0]
            beam(s.collection, a, b, 0.135, 0.153, safety)
        bolt_start = celestial.plane(s, x + 0.074, y - 0.102, -7)[0]
        beam(s.collection, bolt_start, celestial.plane(s, x + 0.15, y - 0.102, -7)[0], 0.156, 0.162, lamp)
    briefing.light(s, (0.68, 0.59, 0.59), (0.17, 0.17, 0.21))


def training_bora(s):
    sky(
        s,
        47,
        (0.62, 0.48, 0.359, 0.534, RUST),
        (0.63, 0.37, 0.274, 0.33, GOLD),
        (0.261, 0.73, 0.39, 0.31, (0.034, 0.033, 0.12)),
        stars=0.26,
    )
    craft(s, "pegasus", (0.55, 0.477), 0.653, (7, -16, 9), -13, color=(0.044, 0.043, 0.045))
    briefing.light(s, (0.39, 0.37, 0.42), (0.62, 0.41, 0.24))


def training_span(s):
    sky(
        s,
        48,
        (0.55, 0.34, 0.659, 0.838, (0.026, 0.042, 0.111)),
        (0.657, 0.163, 0.399, 0.554, RUST),
        (0.62, 0.23, 0.242, 0.272, GOLD),
        (0.095, 0.094, 0.367, 0.409, (0.116, 0.063, 0.145)),
        stars=0.31,
    )
    craft(s, "warhammer", (0.314, 0.721), 0.52, (-15, -17, 12), 3)
    craft(s, "merc_corvus", (0.622, 0.324), 0.631, (2, -20, 3), 11, -11, (0.089, 0.082, 0.076))
    for i in range(2):
        bolt(s, (0.476 + i * 0.031, 0.614), (0.535 + i * 0.031, 0.581), (0.34, 1, 0.04), -1)
    briefing.light(s, (0.81, 0.66, 0.47), (0.24, 0.14, 0.065))


def magellan(s):
    sky(
        s,
        6,
        (0.502, 0.79, 0.605, 0.826, (0.22, 0.138, 0.229)),
        (0.424, 0.777, 0.354, 0.396, (1.1, 0.77, 0.64)),
        stars=0.83,
    )
    burst(s, (0.554, 0.756), 0.527, 67, 7800)
    burst(s, (0.343, 0.605), 0.254, 55, 3700)
    craft(s, "singularity_array", (0.535, 0.483), 0.359, (2, -13, 9), 4, -6, STEEL)
    alloy = paint("Pipeline", (0.23, 0.21, 0.226))
    beam(s.collection, (-13, 5, -0.32), (13, 5, -0.32), 1.42, 1.53, alloy)
    tower = fleet("colony_station")
    for x in (0.185, 0.828):
        center, span = celestial.plane(s, x, 0.49, -11)
        for z, r, h in [
            (0, 0.066, 0.97),
            (0.334, 0.111, 0.215),
            (-0.337, 0.093, 0.23),
            (0.123, 0.093, 0.146),
            (-0.12, 0.097, 0.134),
            *[(i, 0.141, 0.027) for i in (-0.174, -0.105, 0.076, 0.163)],
        ]:
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=16, radius=r * span, depth=h * span, location=(center.x, center.y, z * span)
            )
            obj = bpy.context.object
            obj.data.materials.append(alloy)
            obj.modifiers.new("Lip", "BEVEL").width = 0.118
        for sign in (-1, 1):
            for i in range(9):
                z = sign * (0.231 + 0.027 * i) * span
                bpy.ops.mesh.primitive_cylinder_add(
                    vertices=16, radius=span * 0.115, depth=0.162, location=(center.x, center.y, z)
                )
                bpy.context.object.data.materials.append(alloy)
        for y in (0.31, 0.683):
            instance(s, tower, (x, y), 0.317, -11, (0, -11, 1), 0)
    briefing.light(s, (0.9, 0.79, 0.73), (1, 0.63, 0.51))


def quarantine(s):
    sky(s, 101, stars=1.8)
    earth, _ = celestial.globe(
        s,
        112,
        -0.057,
        0.469,
        0.677,
        152,
        (0.055, 0.177, 0.66),
        (0.65, 0.8, 1.84),
        (4.07, 4.1, 4.7),
        (0.89, 1.3, 3.34),
    )
    for node in earth.active_material.node_tree.nodes:
        if node.type == "VECT_MATH" and node.operation == "DOT_PRODUCT" and not node.inputs[1].is_linked:
            node.inputs[1].default_value = (0.65, -0.702, 0.29)
    craft(s, "galspan_station", (0.57, 0.431), 1.012, (6, -20, 3), 2, 14, STEEL)
    craft(s, "gun_platform", (0.427, 0.751), 0.291, (4, -13, 1), 5, 14, STEEL)
    hull = paint("Brushed strut", (0.369, 0.37, 0.419))
    for x, y in [(0.207, 0.426), (0.277, 0.412), (0.644, 0.437), (0.703, 0.421)]:
        a, _ = celestial.plane(s, 0.435, 0.779, 14)
        b, _ = celestial.plane(s, x, y, 14)
        beam(s.collection, a, b, 0.83, 0.91, hull)
    briefing.light(s, (1, 0.962, 0.88), (0.21, 0.27, 0.4))


def kuiper(s):
    sky(s, 113, stars=1.31)
    craft(s, "bora_carrier", (0.286, 0.288), 0.995, (-16, -18, 9), -29, color=(0.203, 0.207, 0.193))
    craft(s, "galspan_station", (1.003, 0.887), 0.244, (12, -14, 8), -19, 83, STEEL)
    for x, y, w in [
        (0.113, 0.789, 0.057),
        (0.28, 0.852, 0.09),
        (0.793, 0.906, 0.064),
        (0.915, 0.414, 0.057),
    ]:
        craft(s, "star_patrol_enforcer", (x, y), w, (8, 17, 6), -18, 28, STEEL, burn=3)
    briefing.light(s, (0.64, 0.62, 0.6), (0.51, 0.49, 0.44))


def hub_pass(s):
    sky(
        s,
        124,
        (0.721, 0.678, 0.521, 0.664, (0.077, 0.039, 0.227)),
        (0.708, 0.047, 0.982, 0.563, RUST),
        (1.043, 0.263, 0.36, 0.822, RUST),
        (0.863, 0.081, 0.366, 0.29, (3.48, 1.819, 0.39)),
        stars=0.24,
    )
    stills.transit(s, (-3, -18, 4), 8, (0.523, 0.512), 0.562)
    for node in bpy.data.materials["Fold"].node_tree.nodes:
        if node.type == "VALTORGB":
            core, halo = node.color_ramp.elements[:2]
            halo.position = 0.22
            core.position = 0.159
            core.color = (27, 24, 48, 1)
            halo.color = (1, 1.9, 8, 1)
    briefing.light(s, (1, 0.895, 0.826), (0.675, 0.333, 1))


def frigate(s):
    sky(s, 201, stars=0.1)
    craft(s, "orbital_shipyard", (0.476, 0.494), 1.77, (20, 3, 5), 9, 49, (0.071, 0.069, 0.058))
    craft(s, "tern", (0.534, 0.51), 1.018, (18, 13, 12), 5, color=STEEL)
    briefing.light(s, (0.691, 0.693, 0.68), (0.42, 0.499, 0.614))


SCENES = {
    "JOBI12T": strafing,
    "JOBI14T": pickup,
    "JOBI19T": broadside,
    "JOBI25T": fog,
    "JOBI27T": bounty,
    "JOBI28T": twins,
    "JOBI29T": blue_patrol,
    "JOBI30T": sting,
    "JOBI33T": duel,
    "JOBI47T": training_bora,
    "JOBI48T": training_span,
    "JPC_I06T": magellan,
    "JPICHALY": quarantine,
    "JPICKUIP": kuiper,
    "JOBFR24T": hub_pass,
    "JPICFRIG": frigate,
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
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use background Blender with --factory-startup")
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+", choices=["all", *SCENES])
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for name in SCENES if "all" in args.names else args.names:
        render(name, args.draft)
